//! A host that is driven step by step, with a stand-in for what the engine shows and a plugin that says what it is told to. Follows
//! `tools/answers_host_evenings.py`, which explains the steps.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::observation::CaptureReason;
use engine::reading_status::ReadingStatus;
use engine::subscriptions::Subscriptions;
use engine::view::{Looked, Shown};
use files::{Files, Memory};
use host::core::{Icons, Options, Page, Reads, Refused, Reporting, Reports, Subscribed, locked};
use host::driven::{Driven, InProgram, Speaks, Steps};
use host::given::Clock;
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::plugins::{Collector, find};
use host::settings::{AUTO, Setting, core_declarations, declared_in_the_file};
use telling::logs::Moment;
use types::{Accepted, Data, Event, Fact, Json, MapTitle, Object, ReadArea, Snapshot, UnreadPart, Value};

/// This LeafPeek's, for which the book has the word VERSION.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");

pub type Heard = Arc<Mutex<Vec<Json>>>;

/// It keeps what it is sent, and says what somebody hands it to say.
pub struct Echo {
    name: String,
    each: Vec<Json>,
    heard: Heard,
    around: plugin::Around,
}

impl Echo {
    pub fn new(name: &str, heard: &Heard, around: plugin::Around) -> Self {
        Self { name: name.to_owned(), each: Vec::new(), heard: heard.clone(), around }
    }
}

impl Speaks for Echo {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        let kind = message.get("type").and_then(Json::text).unwrap_or_default();
        let kept = if kind == "goodbye" { Json::from("goodbye") } else { message.clone() };
        locked(&self.heard).push(vec![Json::from(self.name.as_str()), kept].into());
        let said = |from: &Json, name: &str| from.get(name).and_then(Json::list).map(<[Json]>::to_vec);
        match kind {
            "state" => Ok(self.each.clone()),
            "handed" => {
                let Some(told) = message.get("data") else { return Ok(Vec::new()) };
                if let Some(each) = said(told, "each") {
                    self.each = each;
                }
                if let Some(text) = told.get("print").and_then(Json::text) {
                    let times = told.get("times").and_then(Json::whole).and_then(|times| usize::try_from(times).ok()).unwrap_or(1);
                    text.repeat(times).split('\n').for_each(|line| (self.around.log)(line));
                }
                match told.get("die").and_then(Json::text) {
                    Some(why) => Err(why.to_owned()),
                    None => Ok(said(told, "say").unwrap_or_default()),
                }
            }
            _ => Ok(Vec::new()),
        }
    }

    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

struct Sent(Arc<engine::subscriptions::Subscription>);

impl Subscribed for Sent {
    fn poll(&self) -> Vec<Event> {
        self.0.poll()
    }

    fn end(&self) {
        self.0.end();
    }
}

/// What an engine shows, as a step says.
struct Shows {
    shown: Mutex<Shown>,
    news: Subscriptions,
    asked: Mutex<Vec<Json>>,
    rates: Mutex<Vec<Json>>,
}

impl Reads for Shows {
    fn now(&self) -> Shown {
        locked(&self.shown).clone()
    }

    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        Arc::new(Sent(self.news.subscribe(kinds.iter().cloned())))
    }

    fn need(&self, panels: Option<BTreeSet<String>>) {
        locked(&self.asked).push(panels.map(|panels| panels.into_iter().collect::<Vec<_>>()).into());
    }

    fn set_rate(&self, pictures: i64) {
        locked(&self.rates).push(pictures.into());
    }

    fn start(&self) -> Result<(), String> {
        Ok(())
    }

    fn stop(&self) {}
}

impl Steps for Shows {
    fn open(&self) {}

    fn take(&self) {}
}

type Noted = Arc<Mutex<Vec<Json>>>;

fn note(noted: &Noted, what: &str, more: Option<Json>) {
    locked(noted).push(std::iter::once(Json::from(what)).chain(more).collect());
}

/// Has the icons of these items, and notes what it is asked.
struct SomeIcons {
    there: Vec<i64>,
    noted: Noted,
    on: Mutex<bool>,
}

impl Icons for SomeIcons {
    fn turn(&self, on: bool) {
        *locked(&self.on) = on;
        note(&self.noted, "turn", Some(on.into()));
    }

    fn want(&self, ids: &[i64]) {
        note(&self.noted, "want", Some(ids.to_vec().into()));
    }

    fn versions(&self, ids: &BTreeSet<i64>) -> Option<Vec<(i64, String)>> {
        locked(&self.on).then(|| ids.iter().filter(|id| self.there.contains(id)).map(|id| (*id, "v".to_owned())).collect())
    }

    fn png(&self, _: i64, _: &str) -> Option<Arc<[u8]>> {
        None
    }

    fn close(&self) {
        note(&self.noted, "close", None);
    }
}

/// Answers at once, and notes what it is asked.
struct Answers {
    folder: PathBuf,
    noted: Noted,
}

impl Collector for Answers {
    fn ask(&self, message: &Json, answer: Arc<dyn Fn(Json) + Send + Sync>) {
        note(&self.noted, "ask", Some(message.clone()));
        let of = |name: &str| message.get(name).cloned().unwrap_or_else(|| "".into());
        let found = Object::new().with("type", "collected").with("task", of("task")).with("kind", of("kind")).with("status", "saved");
        answer(found.with("name", "").with("text", "done").into());
    }

    fn folder(&self) -> PathBuf {
        self.folder.clone()
    }

    fn pictures_from(&self) -> Option<String> {
        None
    }

    fn end(&self) {
        note(&self.noted, "end", None);
    }
}

impl Reporting for Answers {
    fn hear(&self, _: Reports) {}

    fn close(&self) {
        note(&self.noted, "closing", None);
    }

    fn join(&self, seconds: f64) {
        note(&self.noted, "join", Some(seconds.into()));
    }
}

/// The names in a book live as long as the program that compares them.
fn lasting(text: &str) -> &'static str {
    Box::leak(text.to_owned().into_boxed_str())
}

fn named(json: Option<&Json>) -> &'static str {
    json.and_then(Json::text).map_or("", lasting)
}

fn whole(json: Option<&Json>) -> i64 {
    json.and_then(Json::whole).unwrap_or_default()
}

fn wholes(json: &Json) -> Vec<i64> {
    json.list().unwrap_or_default().iter().filter_map(Json::whole).collect()
}

fn place(json: &Json) -> Option<[i64; 4]> {
    wholes(json).try_into().ok()
}

fn value(kind: &str, content: &Json) -> Option<Value> {
    if kind == "title" {
        let text = |name: &str| content.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        return Some(Value::MapTitle(MapTitle { street: text("street"), name: text("name"), ids: content.get("ids").map(wholes).unwrap_or_default(), id: () }));
    }
    match content {
        Json::Whole(number) => Some(Value::Whole(*number)),
        Json::Fraction(number) => Some(Value::Fraction(*number)),
        Json::Text(text) => Some(Value::Text(text.clone())),
        _ => None,
    }
}

fn list<'a>(json: Option<&'a Json>, name: &str) -> &'a [Json] {
    json.and_then(|json| json.get(name)).and_then(Json::list).unwrap_or_default()
}

fn shown(given: &Json) -> Result<Shown, String> {
    let look = given.get("looked");
    let mut looked = Looked::default();
    for area in list(look, "areas") {
        let Some([name, at, reason, scale]) = area.list() else { return Err("an area has four parts".to_owned()) };
        let [x, y, width, height] = place(at).ok_or("a place has four numbers")?;
        let area = ReadArea { x, y, width, height, reason: named(Some(reason)), scale: whole(Some(scale)), down: 0, across: 0, browser: false, exact: false };
        looked.areas.push((named(Some(name)), area));
    }
    for part in list(look, "unread") {
        let Some([reader, part, code, facts, at]) = part.list() else { return Err("a part has five parts".to_owned()) };
        let fact = |fact: &Json| match fact.list() {
            Some([name, Json::Whole(number)]) => Some((named(Some(name)), Fact::Whole(*number))),
            Some([name, word]) => Some((named(Some(name)), Fact::Word(named(Some(word))))),
            _ => None,
        };
        let facts = facts.list().unwrap_or_default().iter().filter_map(fact).collect();
        looked.unread.push(UnreadPart { reader: named(Some(reader)), part: named(Some(part)), code: named(Some(code)), facts, place: place(at).map(Into::into) });
    }
    looked.picture = match look.and_then(|look| look.get("picture")).map(wholes).as_deref() {
        Some([width, height]) => Some((*width, *height)),
        _ => None,
    };
    looked.surface = look.and_then(|look| look.get("surface")).and_then(Json::text).map(Arc::from);
    let whether = |name: &str| look.and_then(|look| look.get(name)).and_then(Json::truth);
    looked.taken = whether("taken").unwrap_or(true);
    looked.over = whether("over").unwrap_or(false);
    looked.time = look.and_then(|look| look.get("time")).and_then(Json::number);
    looked.before_play = look.and_then(|look| look.get("before_play")) == Some(&Json::Bool(true));
    let mut values = Vec::new();
    for one in list(Some(given), "values") {
        let Some([name, kind, content, at, visible]) = one.list() else { return Err("a value has five parts".to_owned()) };
        let accepted = Accepted { value: value(kind.text().unwrap_or_default(), content), read_at: at.number().unwrap_or_default(), visible: *visible == Json::Bool(true) };
        values.push((named(Some(name)), accepted));
    }
    let reading = match given.get("reading").and_then(Json::list) {
        Some([Json::Text(state), _, per_second]) if state == "reading" => ReadingStatus::Reading { per_second: per_second.whole() },
        Some([Json::Text(state), reason, _]) if state == "no_picture" => {
            let reason = CaptureReason::ALL.into_iter().find(|one| Some(one.word()) == reason.text()).ok_or("no such reason")?;
            ReadingStatus::NoPicture { reason }
        }
        _ => ReadingStatus::Waiting,
    };
    let time = |name: &str| given.get(name).and_then(Json::number);
    Ok(Shown {
        values: Arc::new(Snapshot(values)),
        looked: Arc::new(looked),
        reading,
        picture_time: time("picture_time"),
        new_picture_time: time("new_picture_time"),
        letters: None,
    })
}

fn data(json: &Json) -> Data {
    match json {
        Json::Whole(number) => Data::Whole(*number),
        Json::Fraction(number) => Data::Fraction(*number),
        Json::Text(text) => Data::Text(text.clone()),
        Json::Bool(truth) => Data::Truth(*truth),
        Json::List(_) => Data::Numbers(wholes(json)),
        _ => Data::Nothing,
    }
}

pub fn put(files: &Memory, top: &Path, given: Option<&Json>) -> Result<(), String> {
    for (name, content) in given.and_then(Json::object).into_iter().flat_map(Object::iter) {
        let path = top.join(name);
        let done = match content.text() {
            None if files.is_folder(&path) => files.remove_all(&path),
            None => files.remove(&path),
            Some(content) => files.make_folders(path.parent().unwrap_or(top)).and_then(|()| files.write(&path, refused_by_both_in(content).as_bytes())),
        };
        done.map_err(|error| format!("a step cannot be prepared: {}", files::said(&error, &path)))?;
    }
    Ok(())
}

/// The first line of a run names the system.
pub fn without_the_rest(line: &str) -> String {
    line.split_once(" started, on ").map_or_else(|| line.to_owned(), |(what, _)| format!("{what} started"))
}

/// Without what differs from system to system and from version to version, and with Python's limits of the pace.
pub fn without_the_changing(outcome: Vec<Json>) -> Result<Json, String> {
    let outcome = super::collecting::without_numbers(&Json::List(outcome))?;
    Json::parse(&with_python_s_pace(outcome.written().replace(VERSION, "VERSION"))?)
}

const PACE: &str = "pictures_per_second";
/// The most pictures a second that Python takes.
const PYTHON_S_MOST: i64 = 5;
const RUST_S_MOST: i64 = 20;
/// What is asked in place of a larger number is so many times as large, since Rust takes some that Python refuses.
const FAR_BEYOND: i64 = 1000;
/// Before the size of the core's settings file.
const SIZE: &str = "[\"settings/core.yaml\", ";

/// Rust takes up to 20 pictures a second and -1, and says so in the setting's words. Python stays at 5 (`host::settings::declared_in_the_file`). This one
/// declaration, wherever it is shown, written or told, gets Python's words and limits back, so that everything round it is still compared.
fn with_python_s_pace(written: String) -> Result<String, String> {
    let of = |(found, _): (Vec<Setting>, Vec<String>)| found.into_iter().find(|one| one.name == PACE).ok_or("no pace is declared");
    let (rust, python) = (of(core_declarations())?, of(declared_in_the_file())?);
    let limits = |most: i64| format!("\"minimum\": 1, \"maximum\": {most}");
    let mut written = written.replace(&rust.description, &python.description).replace(&rust.allowed(), &python.allowed());
    written = written.replace(&limits(RUST_S_MOST), &limits(PYTHON_S_MOST)).replace(", \"no_limit\": -1", "");
    for number in PYTHON_S_MOST + 1..=RUST_S_MOST {
        let told = |number: i64| {
            [format!("{PACE}: {number}\\n"), format!("{PACE} must be {}, not {number}", python.allowed()), format!("{PACE} must be {}, or {AUTO}, not {number}", python.allowed())]
        };
        for (ours, theirs) in told(number * FAR_BEYOND).iter().zip(&told(number)) {
            written = written.replace(ours, theirs);
        }
    }
    // The browser's steps tell only how many bytes the file has
    let longer = rust.comment().len() as i64 - python.comment().len() as i64;
    let mut parts = written.split(SIZE);
    let mut found = parts.next().unwrap_or_default().to_owned();
    for part in parts {
        let (size, rest) = part.split_at(part.find(|letter: char| !letter.is_ascii_digit()).unwrap_or(part.len()));
        let size: i64 = size.parse().map_err(|_| "a file's size is no number")?;
        found += &format!("{SIZE}{}{rest}", size - longer);
    }
    Ok(found)
}

/// The same in a settings file that a step writes.
fn refused_by_both_in(file: &str) -> String {
    let line = |line: &str| {
        let number: Option<i64> = line.strip_prefix(PACE).and_then(|rest| rest.strip_prefix(": ")?.trim_end().parse().ok());
        number.filter(|number| *number > PYTHON_S_MOST).map_or_else(|| line.to_owned(), |number| format!("{PACE}: {}\n", number * FAR_BEYOND))
    };
    file.split_inclusive('\n').map(line).collect()
}

/// What a display sends, with a number of pictures a second that Python alone refuses made one that both refuse.
fn refused_by_both(message: &Json) -> Json {
    let sets = message.get("name").and_then(Json::text) == Some(PACE);
    match (message.object(), message.get("value").and_then(Json::whole)) {
        (Some(message), Some(value)) if sets && value > PYTHON_S_MOST => Json::Object(message.clone().with("value", value * FAR_BEYOND)),
        _ => message.clone(),
    }
}

/// The new lines of a log, without their times.
struct Log {
    path: PathBuf,
    read: usize,
}

impl Log {
    fn added(&mut self, files: &Memory) -> Vec<String> {
        let text = files.read(&self.path).map(|data| String::from_utf8_lossy(&data).into_owned()).unwrap_or_default();
        let lines: Vec<&str> = text.lines().collect();
        let new = lines.get(self.read..).unwrap_or_default().iter().filter_map(|line| line.get(30..));
        let found = new.map(without_the_rest).collect();
        self.read = lines.len();
        found
    }
}

fn settings(files: &Memory, top: &Path) -> Object {
    let mut found: Vec<PathBuf> = super::collecting::below(files, &top.join("host/settings")).into_iter().filter(|path| files.is_file(path)).collect();
    found.sort();
    let text = |path: &Path| String::from_utf8_lossy(&files.read(path).unwrap_or_default()).into_owned();
    found.iter().map(|path| (path.strip_prefix(top).unwrap_or(path).display().to_string(), Json::from(text(path)))).collect()
}

fn asked(host: &Driven, call: &str, given: &Json) -> Json {
    let refused = |why: String| Json::from(format!("ValueError: {why}"));
    match call {
        "send" => host.host().send(&refused_by_both(given)).map_or_else(refused, |()| Json::Null),
        "begin" => host.host().begin().map_or_else(refused, |()| Json::Null),
        "hand" => {
            let Some([name, what]) = given.list() else { return Json::Null };
            let written = what.text().map_or_else(|| what.written(), str::to_owned);
            host.hand(name.text().unwrap_or_default(), &written).into()
        }
        _ => match given.text().and_then(|name| host.host().page(name)) {
            None => "None".into(),
            Some(Ok(Page::Panel)) => "the panel".into(),
            Some(Ok(Page::Own(path))) => path.display().to_string().into(),
            Some(Err(error)) => error.to_string().into(),
        },
    }
}

pub fn run(given: &Json) -> Result<Json, String> {
    let top = PathBuf::from("/data");
    let time = Arc::new(Mutex::new(1000.0));
    let ticks = |time: &Arc<Mutex<f64>>| -> Clock {
        let time = time.clone();
        Arc::new(move || *locked(&time))
    };
    let changed = ticks(&time);
    let files = Arc::new(Memory::new(move || changed()));
    let shared: Arc<dyn Files> = files.clone();
    files.make_folders(&top).map_err(|error| error.to_string())?;
    put(&files, &top, given.get("files"))?;
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: -300 });
    let places = Places { files: shared.clone(), now, clock: ticks(&time), home: None, version: VERSION.to_owned(), system: "a book".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let core: host::given::Log = logs.clone();
    let heard = Heard::default();
    let shows = Arc::new(Shows { shown: Mutex::default(), news: Subscriptions::new(engine::Log::default()), asked: Mutex::default(), rates: Mutex::default() });
    let option = |name: &str| given.get("options").and_then(|options| options.get(name));
    let (echoes, plugin_logs, folder, slept, made) = (heard.clone(), logs.clone(), top.join("host"), time.clone(), shows.clone());
    let noted = Noted::default();
    let development = option("development").and_then(Json::text).map(|name| top.join(name));
    let folders: Vec<PathBuf> = std::iter::once(top.join("plugins")).chain(development.clone()).collect();
    let collector = (option("collects") == Some(&Json::Bool(true))).then(|| Arc::new(Answers { folder: top.join("tasks"), noted: noted.clone() }) as Arc<dyn Reporting>);
    let icons = option("icons").map(|there| Arc::new(SomeIcons { there: wholes(there), noted: noted.clone(), on: Mutex::default() }) as Arc<dyn Icons>);
    let options = Options {
        folder: folder.clone(),
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests: find(files.as_ref(), &folders, Path::new("python"), &core),
        development,
        browser: option("browser") == Some(&Json::Bool(true)),
        local: option("local") == Some(&Json::Bool(true)),
        checking: option("checking") == Some(&Json::Bool(true)),
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: option("reads").and_then(Json::list).map(|reads| reads.iter().filter_map(|name| name.text().map(str::to_owned)).collect()),
        hide: None,
        collector,
        icons,
        starts: Arc::new(InProgram {
            makes: Box::new(move |manifest, around| Some(Box::new(Echo::new(&manifest.name, &echoes, around)))),
            version: VERSION.to_owned(),
            files: shared.clone(),
            time: Arc::new(|| 1.8e9),
        }),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&folder.join("logs"), name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Err("the driven host puts its own here".to_owned())),
        shelf: Shelf::plain(shared, Arc::new(|| "20261208-140312".to_owned())),
        log: core,
        logs,
        clock: ticks(&time),
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(move |seconds| *locked(&slept) += seconds),
    };
    let names: Vec<String> = options.manifests.iter().map(|manifest| manifest.name.clone()).collect();
    let host = match Driven::with_everything(options, Box::new(move |_| Ok(made))) {
        Err(Refused::Wrong(why) | Refused::StillHeld(_, why)) => return Ok(Object::new().with("refused", why).into()),
        Ok(host) => host,
    };
    locked(&shows.asked).clear(); // what was asked while it was made is not in the book either
    locked(&shows.rates).clear();
    host.start()?;
    let log = |name: &str| Log { path: top.join("host/logs").join(name), read: 0 };
    let mut core = log("core.log");
    let mut others: Vec<(String, Log)> = names.iter().map(|name| (name.clone(), log(&format!("plugins/{name}.log")))).collect();
    others.sort_by(|(one, _), (other, _)| one.cmp(other));
    let (mut told, mut kept) = (None, None);
    let mut outcome = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        *locked(&time) += step.get("later").and_then(Json::number).unwrap_or(0.25);
        put(&files, &top, step.get("files"))?;
        if let Some(what) = step.get("shown") {
            *locked(&shows.shown) = shown(what)?;
        }
        let now = *locked(&time);
        let event = |(number, one): (i64, &Json)| {
            let [kind, told] = one.list()? else { return None };
            let told = told.object()?.iter().map(|(name, value)| (lasting(name), data(value))).collect();
            Some(Event { kind: named(Some(kind)), stint: 1, time: now, sequence: number, data: told, frequent: false })
        };
        shows.news.publish(&(0..).zip(list(Some(step), "events")).filter_map(event).collect::<Vec<_>>());
        let mut answers = Vec::new();
        for one in list(Some(step), "do") {
            let Some([call, what]) = one.list() else { return Err("a call has two parts".to_owned()) };
            answers.push(asked(&host, call.text().unwrap_or_default(), what));
        }
        if step.get("stop").is_some() {
            host.stop()
        } else {
            host.step(false)?
        }
        let view = Json::Object(host.host().view());
        crate::through_overlay::take_view(&view)?;
        // As text, since the order of the fields counts too
        let written = view.written();
        let new = (told.as_ref() != Some(&written)).then_some(view);
        told = Some(written);
        let files_now = settings(&files, &top);
        let new_files = (kept.as_ref() != Some(&files_now)).then(|| files_now.clone());
        kept = Some(files_now);
        let lines: Object = others.iter_mut().map(|(name, log)| (name.clone(), Json::from(log.added(&files)))).collect();
        let taken = |from: &Mutex<Vec<Json>>| Json::List(std::mem::take(&mut *locked(from)));
        let found = Object::new().with("answers", answers).with("view", new).with("heard", taken(&heard)).with("log", core.added(&files)).with("logs", lines);
        let mut found = found.with("asked", taken(&shows.asked)).with("rates", taken(&shows.rates)).with("settings", new_files.map(Json::Object));
        let noted = taken(&noted);
        if noted.list().is_some_and(|noted| !noted.is_empty()) {
            found.set("noted", noted);
        }
        outcome.push(found.into());
    }
    host.stop();
    without_the_changing(outcome)
}
