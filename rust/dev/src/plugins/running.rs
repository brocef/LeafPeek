//! Plugins: what a plugin.yaml says, a drawing checked as a whole, and plugins that run, crash and are turned off. Here a run is no program: it does
//! what the case says, and writes down what it is told, as `Made` in `tools/answers_host_running.py` does.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;

use files::{Files, Memory};
use host::given::{CoreLog, Level, Line, PluginLog};
use host::plugins::{Collector, Drawing, Events, Given, Intake, Manifest, News, Plugins, Run, Start, Starts, find};
use host::settings::{self, Group, Value};
use types::{Json, Object};

use super::settings::{of_content, texts, truth};
use super::{locked, text};

/// A place where things are written down in their order.
type Told = Arc<Mutex<Vec<Json>>>;

struct Lines(Told);

impl CoreLog for Lines {
    fn take(&self, line: Line) {
        let level = match line.level {
            Level::Debug => "DEBUG",
            Level::Info => "INFO",
            Level::Warning => "WARNING",
            Level::Error => "ERROR",
            Level::Critical => "CRITICAL",
        };
        locked(&self.0).push(vec![Json::from(level), line.text.into()].into());
    }
}

fn taken(told: &Told) -> Json {
    std::mem::take(&mut *locked(told)).into()
}

fn list(items: impl IntoIterator<Item = impl Into<Json>>) -> Json {
    items.into_iter().map(Into::into).collect()
}

fn numbers(items: impl IntoIterator<Item = i64>) -> Json {
    items.into_iter().map(Json::Whole).collect()
}

/// Python took any folder name, and Rust takes 1 to 40 plain letters. The cases' two other names are played as these, which sort in the same place, and are
/// put back in the answer, so that all the rest of such a case is still compared. `rust/host/tests/plugin_folders.rs` looks at the names themselves.
const PLAYED_AS: [(&str, &str); 2] = [("Three", "0-played-as-three"), ("é", "z-played-as-e-acute")];

/// `manifests`: what `find` makes of a folder.
pub fn manifests(given: &Json) -> Result<Json, String> {
    let (files, root) = (Memory::new(|| 0.0), Path::new("<folder>/plugins"));
    let said = |error: std::io::Error| error.to_string();
    for (name, content) in given.get("plugins").and_then(Json::object).ok_or("no plugins")?.iter() {
        let name = PLAYED_AS.iter().find(|(its, _)| *its == name).map_or(name, |(_, played)| played);
        if name.ends_with(".txt") {
            files.make_folders(root).and_then(|()| files.write(&root.join(name), b"no plugin")).map_err(said)?;
            continue;
        }
        files.make_folders(&root.join(name)).map_err(said)?;
        if !content.is_null() {
            files.write(&root.join(name).join("plugin.yaml"), &of_content(Some(content))?).map_err(said)?;
        }
    }
    let told = Told::default();
    let log: host::given::Log = Arc::new(Lines(told.clone()));
    let found = find(&files, &[root.to_path_buf(), PathBuf::from("<folder>/missing")], Path::new("/python"), &log);
    let one = |one: Manifest| -> Json {
        let groups: Json = one.groups.iter().map(|group| Json::List(vec![group.name.as_str().into(), group.description.as_str().into(), group.shown.into()])).collect();
        let (declared, problems) = settings::declarations(&one.settings.0, one.settings.1, &one.name, false);
        let made = Object::new().with("name", one.name).with("title", one.title).with("command", one.command).with("events", one.events).with("on", one.on);
        let made = made.with("short_title", one.short_title).with("groups", groups).with("group_problems", texts(one.group_problems));
        let made = made.with("reads", one.reads.map(list)).with("says_reads", one.says_reads);
        made.with("settings", vec![list(declared.into_iter().map(|setting| setting.name)), texts(problems)]).into()
    };
    let found: Json = found.into_iter().map(one).collect();
    let answer = Json::from(Object::new().with("found", found).with("log", taken(&told))).written();
    Json::parse(&PLAYED_AS.iter().fold(answer, |answer, (its, played)| answer.replace(played, its)))
}

/// `drawing`: a drawing checked as a whole.
pub fn drawing(given: &Json) -> Result<Json, String> {
    let mut message = given.get("message").ok_or("no message")?.clone();
    let mut repeated = false;
    for more in given.get("times").and_then(Json::list).unwrap_or_default() {
        let [Json::Text(name), entry, Json::Whole(times)] = more.list().unwrap_or_default() else { return Err("no times".to_string()) };
        if let Json::Object(message) = &mut message
            && let Some(Json::List(entries)) = message.get_mut(name)
        {
            entries.extend((0..*times).map(|_| entry.clone()));
        }
        repeated = true;
    }
    if let Some([Json::Text(text), Json::Whole(times)]) = given.get("letters").and_then(Json::list) {
        if let Json::Object(message) = &mut message {
            message.set("data", text.repeat(usize::try_from(*times).unwrap_or_default()));
        }
        repeated = true;
    }
    let group = |name: &str| Group { name: name.to_owned(), description: name.to_owned(), shown: true };
    let groups: Vec<Group> = given.get("groups").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(group).collect();
    Ok(match Drawing::of(&message, &groups) {
        Err(why) => why.into(),
        Ok(_) if repeated => "accepted".into(),
        Ok(found) => {
            let one = |(at, told): (&usize, &Vec<host::plugins::Told>)| {
                let told = told.iter().map(|(reader, part, code, facts)| {
                    let facts = facts.as_ref().map(|facts| facts.iter().map(|(name, fact)| Json::List(vec![name.as_str().into(), fact.clone()])).collect::<Json>());
                    Json::List([reader, part, code].into_iter().map(|word| Json::from(word.as_str())).chain(facts).collect())
                });
                let mut told: Vec<Json> = told.collect();
                told.sort_by_key(Json::written);
                Json::List(vec![i64::try_from(*at).unwrap_or(-1).into(), told.into()])
            };
            let explains: Json = found.explains.iter().map(one).collect();
            Object::new().with("checked", found.to_json()).with("items", numbers(found.items.iter().copied())).with("explains", explains).into()
        }
    })
}

/// What the runs of a case do from now on.
#[derive(Default)]
struct State {
    fails: String,
    stuck: bool,
    stopped: Option<i64>,
    waiting: usize,
    forced: bool,
    runs: Vec<Arc<Made>>,
}

/// What all made-up things of a case share.
#[derive(Clone, Default)]
struct Case {
    state: Arc<Mutex<State>>,
    did: Told,
    news: Arc<Mutex<Vec<Json>>>,
}

impl Case {
    fn tell(&self, what: Vec<Json>) {
        locked(&self.did).push(what.into());
    }
}

struct Made {
    name: String,
    case: Case,
    intake: Intake,
}

impl Starts for Case {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        {
            let mut state = locked(&self.state);
            if !state.fails.is_empty() {
                return Err(state.fails.clone());
            }
            (state.stuck, state.stopped) = (false, None);
        }
        let name = start.manifest.name.clone();
        let own: Object = start.settings.iter().map(|(name, value)| (name.as_str(), host::core::as_json(value))).collect();
        let tasks = start.tasks_folder.map(|folder| folder.display().to_string());
        self.tell(vec![name.as_str().into(), "start".into(), own.into(), tasks.into(), start.pictures_from.into()]);
        (start.started)();
        let run = Arc::new(Made { name, case: self.clone(), intake: Intake::new(start.manifest, start.on_collect, start.hide, start.core_log, start.clock) });
        let mut state = locked(&self.state);
        state.runs.retain(|one| one.name != run.name);
        state.runs.push(run.clone());
        Ok(run)
    }
}

impl Made {
    fn tell(&self, what: &str, more: Option<Json>) {
        self.case.tell([self.name.as_str().into(), what.into()].into_iter().chain(more).collect());
    }
}

impl Run for Made {
    fn intake(&self) -> &Intake {
        &self.intake
    }
    fn running(&self) -> bool {
        locked(&self.case.state).stopped.is_none()
    }
    fn stuck(&self) -> bool {
        locked(&self.case.state).stuck
    }
    fn waiting(&self) -> usize {
        locked(&self.case.state).waiting
    }
    fn send(&self, message: &Json) {
        self.tell("send", Some(message.clone()));
    }
    fn send_state(&self, line: &Arc<Vec<u8>>) {
        self.tell("state", Some(String::from_utf8_lossy(line).into_owned().into()));
    }
    fn stepped(&self, now: f64) {
        self.intake.stepped(now);
    }
    fn silence(&self) {
        self.tell("silence", None);
    }
    fn output_ended(&self, _longest: f64) -> bool {
        true
    }
    fn how_it_ended(&self) -> String {
        format!("stopped with exit code {}", locked(&self.case.state).stopped.map_or("None".to_string(), |code| code.to_string()))
    }
    fn ask_to_end(&self) {
        self.tell("ask to end", None);
    }
    fn end(&self, until: f64) -> bool {
        self.tell("end", Some(until.into()));
        locked(&self.case.state).forced
    }
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _name: String) -> Option<JoinHandle<()>> {
        work();
        None
    }
}

struct OneLog(String, Case);

impl PluginLog for OneLog {
    fn line(&self, text: &str, theirs: bool, cut: bool) {
        self.1.tell(vec![self.0.as_str().into(), "log".into(), text.into(), theirs.into(), cut.into()]);
    }
    fn path(&self) -> PathBuf {
        Path::new("/logs").join(format!("{}.log", self.0))
    }
    fn close(&self) {
        self.1.tell(vec![self.0.as_str().into(), "log closed".into()]);
    }
}

struct Waiting(Json, Case);

impl Events for Waiting {
    fn poll(&self) -> Vec<News> {
        std::mem::take(&mut *locked(&self.1.news))
            .into_iter()
            .map(|message| News { kind: message.get("kind").and_then(Json::text).unwrap_or_default().to_string(), message })
            .collect()
    }
    fn end(&self) {
        self.1.tell(vec!["events".into(), "ended".into(), self.0.clone()]);
    }
}

impl Collector for Case {
    fn ask(&self, message: &Json, answer: Arc<dyn Fn(Json) + Send + Sync>) {
        self.tell(vec!["collector".into(), "ask".into(), message.clone()]);
        answer(Object::new().with("type", "collected").into());
    }
    fn folder(&self) -> PathBuf {
        "/tasks".into()
    }
    fn pictures_from(&self) -> Option<String> {
        Some("mac".to_string())
    }
    fn end(&self) {
        self.tell(vec!["collector".into(), "end".into()]);
    }
}

pub(super) fn value(given: &Json) -> Option<Value> {
    Some(match given {
        Json::Bool(value) => Value::Bool(*value),
        Json::Whole(value) => Value::Whole((*value).into()),
        Json::Fraction(value) => Value::Float(*value),
        Json::Text(value) => Value::Text(value.clone()),
        _ => return None,
    })
}

fn words(given: Option<&Json>) -> Vec<String> {
    given.and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(str::to_owned).collect()
}

/// `plugins`: plugins that run, step by step.
pub fn plugins(given: &Json) -> Result<Json, String> {
    let (case, told) = (Case::default(), Told::default());
    let (mut made, mut own) = (Vec::new(), Vec::new());
    for one in given.get("plugins").and_then(Json::list).ok_or("no plugins")? {
        let name = text(one, "name")?.to_owned();
        let settings: Vec<(String, Value)> =
            one.get("settings").and_then(Json::object).ok_or("no settings")?.iter().filter_map(|(name, given)| Some((name.to_owned(), value(given)?))).collect();
        own.push((name.clone(), settings));
        made.push(Manifest {
            title: text(one, "title")?.to_owned(),
            command: vec!["x".to_owned()],
            folder: Path::new("/plugins").join(&name),
            name,
            events: words(one.get("events")),
            on: truth(one, "on"),
            settings: Default::default(),
            collects: truth(one, "collects"),
            own: truth(one, "own"),
            short_title: None,
            groups: Vec::new(),
            group_problems: Vec::new(),
            reads: one.get("reads").filter(|reads| !reads.is_null()).map(|reads| words(Some(reads)).into_iter().collect()),
            names: None, // the book's steps hand over their states ready made
            says_reads: true,
            package: None,
        });
    }
    let own = Arc::new(Mutex::new(own));
    let (subscribing, settings, logging, logs) = (case.clone(), own.clone(), case.clone(), truth(given, "logs"));
    let hide: host::given::Hide = Arc::new(|text, theirs| text.replace("secret", if theirs { "theirs" } else { "ours" }));
    let all = Given {
        loaded: None,
        subscribe: Arc::new(move |kinds| {
            let kinds = list(kinds.iter().map(String::as_str));
            subscribing.tell(vec!["events".into(), "subscribed".into(), kinds.clone()]);
            Arc::new(Waiting(kinds, subscribing.clone()))
        }),
        settings: Arc::new(move |name| locked(&settings).iter().find(|(known, _)| known == name).map(|(_, own)| own.clone()).unwrap_or_default()),
        plugin_log: Arc::new(move |name| logs.then(|| Arc::new(OneLog(name.to_owned(), logging.clone())) as Arc<dyn PluginLog>)),
        collector: truth(given, "collector").then(|| Arc::new(case.clone()) as Arc<dyn Collector>),
        hide: truth(given, "hide").then_some(hide),
        starts: Arc::new(case.clone()),
        files: Arc::new(Memory::new(|| 0.0)),
        log: Arc::new(Lines(told.clone())),
        clock: Arc::new(|| 50.0),
        shown: Arc::new(|path| if path.as_os_str().is_empty() { ".".to_owned() } else { path.display().to_string() }),
    };
    let plugins = Plugins::new(made, Path::new("/data"), all, truth(given, "held"));
    let (mut answers, mut before) = (Vec::new(), Json::Null);
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        let step = step.list().unwrap_or_default();
        let (what, one, other) = (step.first().and_then(Json::text).ok_or("a step without a name")?, step.get(1).unwrap_or(&Json::Null), step.get(2).unwrap_or(&Json::Null));
        let named = || plugins.all().iter().find(|plugin| Some(plugin.manifest().name.as_str()) == one.text()).cloned().ok_or("no such plugin");
        let word = other.text().unwrap_or_default();
        let mut gave = Json::Null;
        match what {
            "step" => plugins.step(one.number().ok_or("no time")?, other.object().ok_or("no state")?.clone()),
            "state" => {
                let mut state = locked(&case.state);
                match one.text().unwrap_or_default() {
                    "fails" => state.fails = word.to_owned(),
                    "stuck" => state.stuck = *other == Json::Bool(true),
                    "forced" => state.forced = *other == Json::Bool(true),
                    "stopped" => state.stopped = other.whole(),
                    "waiting" => state.waiting = other.whole().and_then(|waiting| waiting.try_into().ok()).unwrap_or_default(),
                    name => return Err(format!("no state {name}")),
                }
            }
            "news" => locked(&case.news).push(one.clone()),
            "setting" => {
                let (name, given) = (one.text().unwrap_or_default(), step.get(3).and_then(value).ok_or("no value")?);
                let mut own = locked(&own);
                let own = own.iter_mut().find(|(known, _)| known == name).map(|(_, own)| own).ok_or("no such plugin")?;
                match own.iter_mut().find(|(known, _)| known == word) {
                    Some(known) => known.1 = given,
                    None => own.push((word.to_owned(), given)),
                }
            }
            "line" => {
                let run = locked(&case.state).runs.iter().find(|run| Some(run.name.as_str()) == one.text()).cloned();
                if let Some(run) = run {
                    run.intake.read_line(word.as_bytes());
                    gave = run.intake.check_once(false).into();
                }
            }
            "release" => plugins.release(),
            "close" => plugins.close(),
            "turn" => named()?.turn(*other == Json::Bool(true)),
            "configure" => named()?.configure(),
            "click" => named()?.click(word),
            "input" => named()?.input(word, step.get(3).and_then(Json::text).unwrap_or_default()),
            "page" => named()?.page(word, step.get(3).and_then(Json::whole).unwrap_or_default()),
            "hand" => gave = named()?.hand(other.clone()).into(),
            _ => return Err(format!("no step {what}")),
        }
        let one = |one: &Arc<host::plugins::Running>| Json::List(vec![one.on().into(), one.shown_problem().into(), one.drawing().to_json()]);
        let reports: Object = plugins.reports().into_iter().collect();
        let shown = Object::new().with("needed", plugins.needed().map(list)).with("silent", texts(plugins.silent())).with("reports", reports);
        let shown = Json::from(shown.with("plugins", plugins.all().iter().map(one).collect::<Json>()));
        let answer = Object::new().with("gave", gave).with("did", taken(&case.did)).with("log", taken(&told));
        answers.push(Json::from(answer.with("shown", if shown == before { "as before".into() } else { shown.clone() })));
        before = shown;
    }
    let answers = Json::from(answers).written().replace(env!("CARGO_PKG_VERSION"), "<version>");
    Json::parse(&answers)
}
