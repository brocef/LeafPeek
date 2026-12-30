//! `leafpeek host-process` in Rust, for comparing it with Python's (`tools/answers_host_process.py`): as a program that Python's own tests start, and
//! message by message, on a host that was never started.

use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};
use std::sync::atomic::AtomicBool;
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Instant, SystemTime};

use engine::asking::Asking;
use engine::inputs::{MOST_WAITING, PushInput};
use engine::seen::Around as Files;
use engine::{Engine, Options as Reading};
use files::Disk;
use host::core::{Host, Options};
use host::driven::Steps;
use host::given::{Clock, Log, Pause};
use host::joining::{CoreLogs, Places, Prints, Reader, Sentences, for_engine};
use host::plugins::{Programs, Starts, find};
use host::process::{Over, Process, With};
use system::StopRequests;
use telling::logs::Moment;
use types::{Json, Object, ToJson};

use crate::own::{OwnProcesses, OwnStopRequests, shelf};

static ASKED_TO_STOP: AtomicBool = AtomicBool::new(false);

/// The program's words, as Python's `_arguments` names them. It is for tests, so a wrong one only ends it.
#[derive(Default)]
struct Words {
    folder: PathBuf,
    plugins: Vec<PathBuf>,
    browser: bool,
    checking: bool,
    less: bool,
    log_file_kb: Option<i64>,
    log_files_kept: Option<i64>,
    /// Answers one line of standard input after the other instead of running: see `steps`.
    steps: bool,
    /// Nothing waits between two tries.
    no_pause: bool,
}

impl Words {
    fn read(words: &[String]) -> Result<Self, String> {
        let (mut found, mut words) = (Self::default(), words.iter());
        while let Some(word) = words.next() {
            let mut value = || words.next().ok_or(format!("{word} needs a value"));
            let whole = |text: &String| text.parse().map_err(|_| format!("{text} is no whole number"));
            match word.as_str() {
                "--plugins" => found.plugins.push(value()?.into()),
                "--browser" => found.browser = true,
                "--checking" => found.checking = true,
                "--less" => found.less = true,
                "--steps" => found.steps = true,
                "--log-file-kb" => found.log_file_kb = Some(whole(value()?)?),
                "--log-files-kept" => found.log_files_kept = Some(whole(value()?)?),
                option if option.starts_with("--") => return Err(format!("unknown option {option}")),
                _ => found.folder = word.into(),
            }
        }
        Ok(found)
    }
}

struct Made {
    host: Arc<Host>,
    reader: Arc<Reader<PushInput>>,
    process: Arc<Process>,
}

/// The words that start a plugin of LeafPeek's: this program again. With `LEAFPEEK_PYTHON` it is the one in Python, by the words of its plugin.yaml, for the tests of
/// Python that run with this host.
fn in_rust(name: &str) -> Result<Option<Vec<std::ffi::OsString>>, String> {
    if std::env::var_os("LEAFPEEK_PYTHON").is_some() || !crate::plugin_program::NAMES.contains(&name) {
        return Ok(None);
    }
    let program = std::env::current_exe().map_err(|error| error.to_string())?;
    Ok(Some(vec![program.into(), "plugin".into(), name.into()]))
}

/// Whether a plugin's folder is one of LeafPeek's own, by its place and not by the order in which the folders are looked through.
fn is_ours(folder: &Path) -> bool {
    let ours = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/plugins").canonicalize();
    ours.is_ok_and(|ours| folder.canonicalize().is_ok_and(|folder| folder.parent() == Some(&*ours)))
}

/// Where the lines go that LeafPeek prints: warnings and worse.
type Printed = Arc<dyn Fn(&str) + Send + Sync>;

fn on_error() -> Printed {
    Arc::new(|line| eprintln!("{line}"))
}

fn make(words: Words, starts: Option<Arc<dyn Starts>>, clock: Clock, out: Box<dyn Write + Send>, printed: Printed) -> Result<Made, String> {
    let from = |name: &str| std::env::var_os(name).map(PathBuf::from).ok_or(format!("{name} is not set"));
    let python = from("LEAFPEEK_PYTHON").unwrap_or_else(|_| "python3".into());
    let own_plugins = from("LEAFPEEK_PLUGINS").unwrap_or_else(|_| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/plugins"));
    let home = std::env::var_os("HOME").map(PathBuf::from);
    let now = || Moment { seconds: SystemTime::UNIX_EPOCH.elapsed().map_or(0.0, |since| since.as_secs_f64()), offset: 0 };
    let places = Places {
        files: Arc::new(Disk),
        now: Arc::new(now),
        clock: clock.clone(),
        home: home.clone(),
        version: env!("CARGO_PKG_VERSION").to_string(),
        system: std::env::consts::OS.to_string(),
        hiding: None,
    };
    let logs = CoreLogs::new(places, Prints::OnError(printed));
    let log: Log = logs.clone();
    let folder = std::path::absolute(&words.folder).map_err(|error| error.to_string())?;
    let folders: Vec<PathBuf> = std::iter::once(own_plugins).chain(words.plugins).collect();
    let input = Arc::new(PushInput::new(clock.clone(), MOST_WAITING, None));
    let asking = words.less.then(|| Arc::new(Asking::default()));
    let reader: Arc<Mutex<Option<Arc<Reader<PushInput>>>>> = Arc::default();
    let (kept, frames, asked, engine_log, browser) = (reader.clone(), input.clone(), asking.clone(), for_engine(&logs), words.browser);
    let names: Vec<&str> = helpers::BUILT_IN.iter().map(|kind| kind.name).collect();
    let waits = !words.no_pause;
    let pause: Pause = Arc::new(move |seconds| {
        if waits {
            std::thread::sleep(std::time::Duration::from_secs_f64(seconds));
        }
    });
    let (starts_log, starts_folder) = (logs.clone(), folder.join("logs"));
    let options = Options {
        settings_folder: None,
        home: home.unwrap_or_default(),
        manifests: find(&Disk, &folders, &python, &log).into_iter().map(|one| host::plugins::Manifest { own: is_ours(&one.folder), ..one }).collect(),
        development: None,
        browser: words.browser,
        local: false,
        checking: words.checking,
        usual_rate: None,
        log_file_kb: words.log_file_kb,
        log_files_kept: words.log_files_kept,
        font_set: None,
        reads: (!words.steps).then(Vec::new),
        hide: None,
        collector: None,
        icons: None,
        starts: starts.unwrap_or_else(|| {
            let environment = std::env::vars_os().collect();
            Arc::new(Programs {
                processes: Arc::new(OwnProcesses),
                files: Arc::new(Disk),
                environment,
                own: Arc::new(|manifest| in_rust(&manifest.name)),
                barred: Arc::new(|_| None),
            })
        }),
        plugin_log: Box::new(move |name, sizes| Some(starts_log.plugin_log(&starts_folder, name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(move |wanted| {
            let around = Files { files: Arc::new(Disk), read: Arc::new(|path| std::fs::read(path)), now: Arc::new(move || now().iso()), log: engine_log };
            let reading = Reading {
                helpers: (helpers::BUILT_IN, &names),
                learn: Some(wanted.learn.clone()),
                font_set: wanted.font_set.clone(),
                browser,
                asking: asked,
                ..Reading::new(around)
            };
            let made = Arc::new(Reader { engine: Engine::new(frames.clone(), reading)?, input: frames });
            *kept.lock().unwrap_or_else(PoisonError::into_inner) = Some(made.clone());
            Ok(made)
        }),
        shelf: shelf(Arc::new(|| "20260102-030405".to_string())),
        log: log.clone(),
        logs,
        clock: clock.clone(),
        pause: pause.clone(),
        opening_pause: pause,
        folder,
    };
    let host = Host::new(options).map_err(|refused| format!("{refused:?}"))?;
    let reader = reader.lock().unwrap_or_else(PoisonError::into_inner).take().ok_or("no engine was made")?;
    let process = Process::new(With { host: host.clone(), frames: input, asking, files: Arc::new(Disk), clock, log }, out);
    Ok(Made { host, reader, process })
}

pub fn run(words: &[String]) -> Result<bool, String> {
    let words = Words::read(words)?;
    let sizes = [("log_file_kb", words.log_file_kb), ("log_files_kept", words.log_files_kept)];
    for (name, size) in sizes.into_iter().filter_map(|(name, size)| Some((name, size?))) {
        if host::settings::core_setting(name).is_none_or(|setting| setting.fit(&host::settings::Value::Whole(size.into())).is_none()) {
            return Err(format!("{name} cannot be {size}"));
        }
    }
    if words.steps {
        return steps(words).map(|()| true);
    }
    let begun = Instant::now();
    let Made { host, process, .. } = make(words, None, Arc::new(move || begun.elapsed().as_secs_f64()), Box::new(io::stdout()), on_error())?;
    OwnStopRequests.handle(&ASKED_TO_STOP).map_err(|error| error.to_string())?;
    host.start()?;
    let code = process.run(io::stdin(), &ASKED_TO_STOP);
    host.stop();
    _ = OwnStopRequests.ignore();
    std::process::exit(code);
}

/// What was written, for the answer to a step.
#[derive(Clone, Default)]
struct Written(Arc<Mutex<Vec<u8>>>);

impl Write for Written {
    fn write(&mut self, data: &[u8]) -> io::Result<usize> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).extend_from_slice(data);
        Ok(data.len())
    }
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

impl Written {
    fn take(&self) -> Result<Vec<Json>, String> {
        let data = std::mem::take(&mut *self.0.lock().unwrap_or_else(PoisonError::into_inner));
        let (mut rest, mut found) = (data.as_slice(), Vec::new());
        while let Some((kind, content)) = host::process::read_message(&mut rest).map_err(|over| format!("{over:?}"))? {
            found.push(Json::List(vec![char::from(kind).to_string().into(), Json::parse_bytes(&content)?]));
        }
        Ok(found)
    }
}

/// A host and its process that somebody drives by hand, with the time that is given.
pub struct Stepped {
    made: Made,
    pub process: Arc<Process>,
    time: Arc<Mutex<f64>>,
    out: Written,
    /// The warnings and errors of LeafPeek itself.
    #[cfg(test)]
    pub printed: Arc<Mutex<Vec<String>>>,
}

impl Stepped {
    pub fn new(words: &[String], starts: Arc<dyn Starts>) -> Result<Self, String> {
        let (time, out) = (Arc::new(Mutex::new(0.0)), Written::default());
        let (clock, printed) = (time.clone(), Arc::new(Mutex::new(Vec::new())));
        let lines = printed.clone();
        let kept: Printed = Arc::new(move |line| {
            eprintln!("{line}");
            crate::plugins::locked(&lines).push(line.to_owned());
        });
        let words = Words { no_pause: true, ..Words::read(words)? };
        let made = make(words, Some(starts), Arc::new(move || *clock.lock().unwrap_or_else(PoisonError::into_inner)), Box::new(out.clone()), kept)?;
        Ok(Self {
            process: made.process.clone(),
            made,
            time,
            out,
            #[cfg(test)]
            printed,
        })
    }

    pub fn set_time(&self, now: f64) {
        *self.time.lock().unwrap_or_else(PoisonError::into_inner) = now;
    }

    /// The engine reads the picture that waits, and the host goes one step on.
    pub fn step(&self) {
        self.made.reader.take();
        self.made.host.one_step();
    }

    /// The engine reads the picture that waits, and nothing else happens.
    #[cfg(test)]
    pub fn read(&self) {
        self.made.reader.take();
    }

    /// What the engine knows now.
    #[cfg(test)]
    pub fn shown(&self) -> engine::view::Shown {
        self.made.reader.engine.state().now()
    }

    pub fn view(&self) -> Object {
        self.made.host.view()
    }

    /// What was written since the last time.
    pub fn out(&self) -> Vec<u8> {
        std::mem::take(&mut *self.out.0.lock().unwrap_or_else(PoisonError::into_inner))
    }

    pub fn stop(&self) {
        self.made.host.stop();
    }
}

fn bytes(hex: &str) -> Option<Vec<u8>> {
    hex.as_bytes().chunks(2).map(|two| u8::from_str_radix(std::str::from_utf8(two).ok()?, 16).ok()).collect()
}

/// Each line of standard input is `{"now": …}` with a message (`kind`, `content` in hexadecimal digits), `"ask"`, or `"read"`, for which the engine reads the
/// next picture. The answer is `{"written": […]}`, with `over` when the message ends the process, and after `read` with what is known then.
fn steps(words: Words) -> Result<(), String> {
    let (time, out) = (Arc::new(Mutex::new(0.0)), Written::default());
    let clock = time.clone();
    let Made { host, reader, process } = make(words, None, Arc::new(move || *clock.lock().unwrap_or_else(PoisonError::into_inner)), Box::new(out.clone()), on_error())?;
    for line in io::stdin().lock().lines() {
        let line = Json::parse(&line.map_err(|error| error.to_string())?)?;
        if let Some(Json::Fraction(now)) = line.get("now") {
            *time.lock().unwrap_or_else(PoisonError::into_inner) = *now;
        }
        let mut answer = Object::new();
        if let Some(kind) = line.get("kind").and_then(Json::whole).and_then(|kind| u8::try_from(kind).ok()) {
            let content = line.get("content").and_then(Json::text).and_then(bytes).ok_or("no content")?;
            match process.handle(kind, &content) {
                Ok(()) => {}
                Err(Over::Broken(why)) => answer.set("over", why),
                Err(Over::Gone) => return Err("the output is gone".to_string()),
            }
        } else if line.get("ask").is_some() {
            process.ask().map_err(|error| error.to_string())?;
        } else {
            reader.take();
            let (view, shown) = (host.view(), reader.engine.state().now());
            for name in ["picture", "scale", "areas"] {
                answer.set(name, view.get(name).cloned().unwrap_or(Json::Null));
            }
            answer.set("values", shown.values.to_json());
            answer.set("times", vec![shown.picture_time, shown.new_picture_time].into_iter().map(Json::from).collect::<Json>());
        }
        answer.set("written", Json::List(out.take()?));
        let mut stdout = io::stdout().lock();
        writeln!(stdout, "{}", Json::from(answer).written()).and_then(|()| stdout.flush()).map_err(|error| error.to_string())?;
    }
    Ok(())
}
