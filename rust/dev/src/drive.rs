//! Runs plugins as programs under the Rust host, as `tests/both_ways.py` does under Python's: one line of JSON on standard input is a step or something that a player did,
//! and each step is answered with what every plugin shows. The settings and the events are given by the caller.

#[cfg(not(unix))]
use std::path::Path;

#[cfg(not(unix))]
pub fn serve(_python: &Path, _plugins: &Path, _folder: &Path) -> Result<(), String> {
    Err("only on a Mac and on Linux yet".to_string())
}

#[cfg(unix)]
pub use unix::serve;

#[cfg(unix)]
mod unix {
    use std::collections::BTreeMap;
    use std::io::{BufRead, Write};
    use std::path::{Path, PathBuf};
    use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
    use std::time::Instant;

    use files::{Disk, Files};
    use host::given::{CoreLog, Level, Line, PluginLog};
    use host::plugins::{Events, Given, News, Plugins, Programs, Run, Start, Starts, find};
    use host::settings::{self, Value};
    use types::Json;

    /// Seconds for a program to answer one step: a safety net.
    const ANSWER_WAIT: f64 = 30.0;

    fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
        what.lock().unwrap_or_else(PoisonError::into_inner)
    }

    struct OnError;

    impl CoreLog for OnError {
        fn take(&self, line: Line) {
            if line.level >= Level::Warning {
                eprintln!("{}", line.text);
            }
        }
    }

    struct Log(PathBuf);

    impl PluginLog for Log {
        fn line(&self, text: &str, _theirs: bool, _cut: bool) {
            let folder = self.0.parent().unwrap_or(Path::new("/"));
            // The time is left out when the logs are compared; it takes 30 letters
            if let Err(error) = Disk.make_folders(folder).and_then(|()| Disk.append(&self.0, format!("{:30}{text}\n", "").as_bytes())) {
                eprintln!("{}: {error}", self.0.display());
            }
        }
        fn path(&self) -> PathBuf {
            self.0.clone()
        }
        fn close(&self) {}
    }

    /// The settings of each plugin, by its name.
    type Own = Arc<Mutex<BTreeMap<String, Vec<(String, Value)>>>>;
    type Queue = Arc<Mutex<Vec<(Vec<String>, Vec<Json>)>>>;

    /// One plugin's subscription, by its place in the queue.
    struct Waiting(usize, Queue);

    impl Events for Waiting {
        fn poll(&self) -> Vec<News> {
            let found = locked(&self.1).get_mut(self.0).map(|(_, news)| std::mem::take(news)).unwrap_or_default();
            found.into_iter().map(|message| News { kind: message.get("kind").and_then(Json::text).unwrap_or_default().to_owned(), message }).collect()
        }
        fn end(&self) {}
    }

    /// How many lines each plugin's newest run owes.
    type Due = Arc<Mutex<BTreeMap<String, (Arc<dyn Run>, usize)>>>;

    struct Kept(Programs, Due);

    impl Starts for Kept {
        fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
            let name = start.manifest.name.clone();
            let run = self.0.start(start)?;
            locked(&self.1).insert(name, (run.clone(), 0));
            Ok(run)
        }
    }

    fn value(given: &Json) -> Option<Value> {
        Some(match given {
            Json::Bool(value) => Value::Bool(*value),
            Json::Whole(value) => Value::Whole((*value).into()),
            Json::Fraction(value) => Value::Float(*value),
            Json::Text(value) => Value::Text(value.clone()),
            _ => return None,
        })
    }

    pub fn serve(python: &Path, plugins: &Path, folder: &Path) -> Result<(), String> {
        let log: host::given::Log = Arc::new(OnError);
        let manifests = find(&Disk, &[plugins.to_path_buf()], python, &log);
        let own = |one: &host::plugins::Manifest| {
            let declared = settings::declarations(&one.settings.0, one.settings.1, &one.name, false).0;
            let own = settings::for_plugin(true, declared).into_iter().map(|setting| (setting.name, setting.default));
            (one.name.clone(), own.collect::<Vec<_>>())
        };
        let own: Own = Arc::new(Mutex::new(manifests.iter().map(own).collect()));
        let (queue, due, begun) = (Queue::default(), Due::default(), Instant::now());
        let programs = Programs { processes: Arc::new(mac::posix::PosixProcesses), files: Arc::new(Disk), environment: std::env::vars_os().collect(), own: Arc::new(|_| None) };
        let (subscribed, settings, logs) = (queue.clone(), own.clone(), folder.join("logs").join("plugins"));
        let given = Given {
            subscribe: Arc::new(move |kinds| {
                let mut queue = locked(&subscribed);
                queue.push((kinds.to_vec(), Vec::new()));
                Arc::new(Waiting(queue.len() - 1, subscribed.clone()))
            }),
            settings: Arc::new(move |name| locked(&settings).get(name).cloned().unwrap_or_default()),
            plugin_log: Arc::new(move |name| Some(Arc::new(Log(logs.join(format!("{name}.log")))))),
            collector: None,
            hide: None,
            starts: Arc::new(Kept(programs, due.clone())),
            files: Arc::new(Disk),
            log,
            clock: Arc::new(move || begun.elapsed().as_secs_f64()),
            shown: Arc::new(|path| path.display().to_string()),
        };
        let plugins = Plugins::new(manifests, folder, given, false);
        let done = answer(&plugins, &own, &queue, &due);
        plugins.close();
        done
    }

    fn answer(plugins: &Plugins, own: &Mutex<BTreeMap<String, Vec<(String, Value)>>>, queue: &Queue, due: &Due) -> Result<(), String> {
        let mut now = 0.0;
        for line in std::io::stdin().lock().lines() {
            let line = Json::parse(&line.map_err(|error| error.to_string())?)?;
            if let Some(state) = line.get("state").and_then(Json::object) {
                for event in line.get("events").and_then(Json::list).unwrap_or_default() {
                    let kind = event.get("kind").and_then(Json::text).unwrap_or_default();
                    locked(queue).iter_mut().filter(|(kinds, _)| kinds.iter().any(|one| one == kind)).for_each(|(_, news)| news.push(event.clone()));
                }
                now += 100.0; // far more than any work, so that every step renews the limits on reading and checking
                plugins.step(now, state.clone());
                let running = |name: &String| plugins.all.iter().any(|plugin| plugin.manifest().name == *name && plugin.on());
                for (name, (run, lines)) in locked(due).iter_mut().filter(|(name, _)| running(name)) {
                    *lines += 1;
                    if !run.intake().answered(*lines, ANSWER_WAIT) {
                        return Err(format!("{name} did not give {lines} drawings in {ANSWER_WAIT} seconds"));
                    }
                }
                let shown =
                    plugins.all.iter().map(|one| Json::List(vec![one.manifest().name.as_str().into(), one.on().into(), one.shown_problem().into(), one.drawing().to_json()]));
                let mut out = std::io::stdout().lock();
                writeln!(out, "{}", shown.collect::<Json>().written()).and_then(|()| out.flush()).map_err(|error| error.to_string())?;
                continue;
            }
            let text = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default();
            let plugin = plugins.all.iter().find(|one| one.manifest().name == text("plugin")).ok_or("no such plugin")?;
            match text("type") {
                "turn" => plugin.turn(line.get("on") == Some(&Json::Bool(true))),
                "setting" => {
                    let given = line.get("value").and_then(value).ok_or("no value")?;
                    if let Some(known) = locked(own).get_mut(text("plugin")).and_then(|own| own.iter_mut().find(|(name, _)| name == text("name"))) {
                        known.1 = given;
                    }
                    plugin.configure();
                }
                kind => {
                    if let Some((_, lines)) = locked(due).get_mut(text("plugin")) {
                        *lines += 1; // it draws again after each of these, once it was given a state
                    }
                    match kind {
                        "click" => plugin.click(text("id")),
                        "input" => plugin.input(text("id"), text("text")),
                        "page" => plugin.page(text("id"), line.get("offset").and_then(Json::whole).unwrap_or_default()),
                        _ => return Err(format!("no message {kind}")),
                    }
                }
            }
        }
        Ok(())
    }
}
