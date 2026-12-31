//! The book `plugin-protocol`: what a plugin draws, writes and declares, and what it is sent.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;

use files::{Files, Memory};
use host::plugins::{Collector, Drawing, Events, Given, Intake, LONGEST, Manifest, News, Plugins, Run, Start, Starts, VERSION, find};
use host::settings::{self, Group, Value};
use types::protocol::send;
use types::{Json, Object};

use super::super::running;
use super::super::settings::{texts, truth};
use super::super::{locked, text};
use super::{Warnings, as_book, content, declared, group, one};

pub const BOOK: &str = "plugin-protocol";

pub fn draw(message: &Json, given: &Json) -> Result<Json, String> {
    let as_text = message.object().filter(|fields| fields.len() == 1).and_then(|fields| fields.get("json_text")).and_then(Json::text);
    let read = as_text.map(Json::parse).transpose()?;
    let named = |name: &str| Group { name: name.to_owned(), description: "made up".to_owned(), shown: true };
    let groups: Vec<Group> = given.get("groups").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(named).collect();
    let drawing = match Drawing::of(read.as_ref().unwrap_or(message), &groups) {
        Err(why) => return Ok(one("refused", why)),
        Ok(drawing) => drawing,
    };
    let mut answer = Object::new().with("view", drawing.to_json());
    let mut told: Vec<(String, Json)> = Vec::new();
    for (part, found) in &drawing.explains {
        let one = |(reader, part, code, facts): &host::plugins::Told| {
            let facts = facts.as_ref().map(|facts| Json::Object(facts.iter().map(|(name, fact)| (name.as_str(), fact.clone())).collect()));
            Json::List([reader, part, code].into_iter().map(|word| Json::from(word.as_str())).chain(facts).collect())
        };
        let mut found: Vec<Json> = found.iter().map(one).collect();
        found.sort_by_key(Json::written);
        told.push((part.to_string(), found.into()));
    }
    if !told.is_empty() {
        answer.set("told", Json::Object(told.into_iter().collect()));
    }
    if !drawing.items.is_empty() {
        answer.set("items", drawing.items.iter().copied().map(Json::Whole).collect::<Json>());
    }
    Ok(answer.into())
}

/// Puts something else at one place of the message, or takes away what stands there. None when there is no such place.
fn alter(message: &mut Json, at: &[Json], put: Option<&Json>) -> Option<()> {
    let (place, rest) = at.split_first()?;
    match (message, place) {
        (Json::Object(fields), Json::Text(name)) if rest.is_empty() => match put {
            Some(put) => fields.set(name, put.clone()),
            None => _ = fields.remove(name),
        },
        (Json::Object(fields), Json::Text(name)) => alter(fields.get_mut(name)?, rest, put)?,
        (Json::List(items), Json::Whole(number)) => {
            let number = usize::try_from(*number).ok().filter(|number| *number < items.len())?;
            match (rest.is_empty(), put) {
                (true, None) => _ = items.remove(number),
                (true, Some(put)) => *items.get_mut(number)? = put.clone(),
                (false, _) => alter(items.get_mut(number)?, rest, put)?,
            }
        }
        _ => return None,
    }
    Some(())
}

pub fn changed(given: &Json, base: &Json) -> Result<Json, String> {
    let mut message = base.get("message").ok_or("no message")?.clone();
    let first = draw(&message, base)?;
    alter(&mut message, given.get("at").and_then(Json::list).ok_or("no place")?, given.get("put")).ok_or("there is no such place")?;
    let mut found = draw(&message, base)?;
    if let Json::Object(found) = &mut found
        && let Some(Json::Object(view)) = found.get("view")
    {
        let other = |(name, value): &(&str, &Json)| first.get("view").and_then(|first| first.get(name)).map(Json::written) != Some(value.written());
        let view: Object = view.iter().filter(other).map(|(name, value)| (name, value.clone())).collect();
        found.set("view", view);
    }
    Ok(found)
}

fn tester(folder: &Path) -> Manifest {
    Manifest {
        name: "tester".to_owned(),
        title: "Tester".to_owned(),
        command: vec!["{python}".to_owned(), "main.py".to_owned()],
        folder: folder.to_path_buf(),
        events: Vec::new(),
        on: true,
        settings: Default::default(),
        collects: false,
        own: false,
        short_title: None,
        groups: Vec::new(),
        group_problems: Vec::new(),
        reads: None,
        names: None,
        says_reads: true,
        package: None,
    }
}

/// The answer with a word in place of LeafPeek's version.
fn placed(answer: Json) -> Result<Json, String> {
    Json::parse(&answer.written().replace(VERSION, "{version}"))
}

pub fn lines(given: &Json) -> Result<Json, String> {
    let collected: Arc<Mutex<Vec<Json>>> = Arc::default();
    let collects = collected.clone();
    let on_collect = Arc::new(move |message: &Json| locked(&collects).push(message.clone()));
    let intake = Intake::new(&tester(Path::new("/")), on_collect, None, Arc::new(Warnings::default()), Arc::new(|| 0.0));
    let panel_of = |drawing: Json| drawing.get("panel").cloned().unwrap_or(Json::Null);
    let (mut refused, mut panel, mut answers) = (String::new(), panel_of(intake.drawing().to_json()), Vec::new());
    for given in given.get("lines").and_then(Json::list).ok_or("no lines")? {
        match given.get("step").and_then(Json::number) {
            Some(now) => intake.stepped(now),
            None => {
                let mut line = content(given)?;
                line.push(b'\n');
                line.truncate(LONGEST);
                intake.read_line(&line);
            }
        }
        intake.check_once(false);
        let mut answer = Object::new();
        let (now, shown) = (intake.refused(), panel_of(intake.drawing().to_json()));
        if now != refused {
            answer.set("refused", now.as_str());
        }
        if shown != panel {
            answer.set("panel", shown.clone());
        }
        let collected = std::mem::take(&mut *locked(&collected));
        if !collected.is_empty() {
            answer.set("collect", as_book(collected.into()));
        }
        (refused, panel) = (now, shown);
        answers.push(Json::from(answer));
    }
    placed(answers.into())
}

pub fn manifest(given: &Json) -> Result<Json, String> {
    let (files, place, warnings) = (Memory::new(|| 0.0), Path::new("{folder}"), Arc::new(Warnings::default()));
    let (folder, data) = (place.join("tester"), content(given.get("file").ok_or("no file")?)?);
    files.make_folders(&folder).and_then(|()| files.write(&folder.join("plugin.yaml"), &data)).map_err(|error| error.to_string())?;
    let log: host::given::Log = warnings.clone();
    let answer = find(&files, &[place.to_path_buf()], Path::new("{python}"), &log).into_iter().next().map(|one| {
        let (own, problems) = settings::declarations(&one.settings.0, one.settings.1, &one.name, false);
        let answer = Object::new().with("title", one.title).with("short_title", one.short_title).with("command", texts(one.command)).with("events", texts(one.events));
        let answer = answer.with("on", one.on).with("reads", one.reads.map(|reads| texts(reads.into_iter().collect()))).with("says_reads", one.says_reads);
        let answer = answer.with("groups", one.groups.iter().map(group).collect::<Json>()).with("group_problems", texts(one.group_problems));
        Json::from(answer.with("settings", own.iter().map(|one| Json::from(declared(one))).collect::<Json>()).with("setting_problems", texts(problems)))
    });
    let log = std::mem::take(&mut *locked(&warnings.0));
    placed(Object::new().with("manifest", answer).with("log", texts(log)).into())
}

/// Runs without programs, all that were started: what each is sent waits until it is taken. Follows `Silent`.
#[derive(Clone, Default)]
pub struct AllSilent(pub Arc<Mutex<Vec<Arc<Silent>>>>);

pub struct Silent {
    pub name: String,
    pub intake: Intake,
    waiting: Mutex<Sending>,
}

#[derive(Default)]
struct Sending {
    messages: Vec<Json>,
    state: Option<Json>,
    ending: bool,
}

impl Silent {
    /// What it was sent, in the order in which a program gets it.
    pub fn taken(&self) -> Vec<Json> {
        let mut waiting = locked(&self.waiting);
        let state = waiting.state.take().filter(|_| !waiting.ending);
        std::mem::take(&mut waiting.messages).into_iter().chain(state).map(as_book).collect()
    }
}

impl Starts for AllSilent {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let hello = start.hello();
        (start.started)();
        let intake = Intake::new(start.manifest, start.on_collect, start.hide, start.core_log, start.clock);
        let run = Arc::new(Silent { name: start.manifest.name.clone(), intake, waiting: Mutex::default() });
        run.send(&hello);
        locked(&self.0).push(run.clone());
        Ok(run)
    }
}

impl Run for Silent {
    fn intake(&self) -> &Intake {
        &self.intake
    }
    fn running(&self) -> bool {
        !locked(&self.waiting).ending
    }
    fn stuck(&self) -> bool {
        false
    }
    fn waiting(&self) -> usize {
        locked(&self.waiting).messages.len()
    }
    fn send(&self, message: &Json) {
        let mut waiting = locked(&self.waiting);
        if !waiting.ending {
            waiting.messages.push(message.clone());
        }
    }
    fn send_state(&self, line: &Arc<Vec<u8>>) {
        locked(&self.waiting).state = Json::parse_bytes(line).ok();
    }
    fn stepped(&self, now: f64) {
        self.intake.stepped(now);
    }
    fn silence(&self) {}
    fn output_ended(&self, _longest: f64) -> bool {
        true
    }
    fn how_it_ended(&self) -> String {
        "stopped with exit code 0".to_owned()
    }
    fn ask_to_end(&self) {
        self.send(&send::goodbye());
        locked(&self.waiting).ending = true;
    }
    fn end(&self, _until: f64) -> bool {
        locked(&self.waiting).ending = true;
        false
    }
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _name: String) -> Option<JoinHandle<()>> {
        work();
        None
    }
}

/// The events that wait for each subscription, with the kinds it asked for.
type Queue = Arc<Mutex<Vec<(Vec<String>, Vec<Json>)>>>;

struct Waiting(Queue, usize);

impl Events for Waiting {
    fn poll(&self) -> Vec<News> {
        let found = locked(&self.0).get_mut(self.1).map(|(_, news)| std::mem::take(news)).unwrap_or_default();
        found.into_iter().map(|message| News { kind: message.get("kind").and_then(Json::text).unwrap_or_default().to_owned(), message }).collect()
    }
    fn end(&self) {
        if let Some((kinds, _)) = locked(&self.0).get_mut(self.1) {
            kinds.clear();
        }
    }
}

struct Answers(Option<String>);

impl Collector for Answers {
    fn ask(&self, message: &Json, answer: Arc<dyn Fn(Json) + Send + Sync>) {
        answer(Object::new().with("type", "collected").with("asked", message.clone()).into());
    }
    fn folder(&self) -> PathBuf {
        "{folder}/tasks".into()
    }
    fn pictures_from(&self) -> Option<String> {
        self.0.clone()
    }
    fn end(&self) {}
}

fn values(given: Option<&Json>) -> Vec<(String, Value)> {
    let given = given.and_then(Json::object);
    given.map(|given| given.iter().filter_map(|(name, one)| Some((name.to_owned(), running::value(one)?))).collect()).unwrap_or_default()
}

pub fn sent(given: &Json) -> Result<Json, String> {
    let own = Arc::new(Mutex::new(values(given.get("settings"))));
    let events: Vec<String> = given.get("events").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(str::to_owned).collect();
    let (runs, queue, collects) = (AllSilent::default(), Queue::default(), truth(given, "collects"));
    let (settings, subscribed) = (own.clone(), queue.clone());
    let pictures_from = given.get("pictures_from").and_then(Json::text).map(str::to_owned);
    let all = Given {
        loaded: None,
        subscribe: Arc::new(move |kinds| {
            let mut queue = locked(&subscribed);
            queue.push((kinds.to_vec(), Vec::new()));
            Arc::new(Waiting(subscribed.clone(), queue.len() - 1))
        }),
        settings: Arc::new(move |_| locked(&settings).clone()),
        plugin_log: Arc::new(|_| None),
        collector: collects.then(|| Arc::new(Answers(pictures_from)) as Arc<dyn Collector>),
        hide: None,
        starts: Arc::new(runs.clone()),
        files: Arc::new(Memory::new(|| 0.0)),
        log: Arc::new(Warnings::default()),
        clock: Arc::new(|| 0.0),
        shown: Arc::new(|path| path.display().to_string()),
    };
    let plugins = Plugins::new(vec![Manifest { events, collects, ..tester(Path::new("{folder}")) }], Path::new("{folder}/data"), all, false);
    let plugin = plugins.all().first().cloned().ok_or("no plugin")?;
    let taken = || locked(&runs.0).iter().flat_map(|run| run.taken()).collect::<Json>();
    let mut answers = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        let with = |number: usize| step.get("with").and_then(Json::list).and_then(|with| with.get(number)).unwrap_or(&Json::Null);
        let word = |number: usize| with(number).text().unwrap_or_default();
        for _ in 0..step.get("times").and_then(Json::whole).unwrap_or(1) {
            match text(step, "do")? {
                "state" => {
                    let at = step.get("at").ok_or("no time")?;
                    let more = step.get("state").and_then(Json::object).ok_or("no state")?;
                    let state = more.iter().fold(Object::new().with("time", at.clone()), |state, (name, value)| state.with(name, value.clone()));
                    plugins.step(at.number().ok_or("no time")?, state);
                }
                "event" => {
                    let event = step.get("event").and_then(Json::object).ok_or("no event")?;
                    let kind = event.get("kind").and_then(Json::text).unwrap_or_default();
                    let message: Object = event.iter().filter(|(name, _)| *name != "frequent").map(|(name, value)| (name, value.clone())).collect();
                    // `value_changed:level` asks for the changes of one value
                    let named = |one: &str| one.split_once(':').is_some_and(|(of, name)| of == kind && event.get("data").and_then(|data| data.get("new")?.get(name)).is_some());
                    locked(&queue).iter_mut().filter(|(kinds, _)| kinds.iter().any(|one| one == kind || named(one))).for_each(|(_, news)| news.push(message.clone().into()));
                }
                "settings" => {
                    for (name, value) in values(step.get("settings")) {
                        let mut own = locked(&own);
                        match own.iter_mut().find(|(known, _)| *known == name) {
                            Some(known) => known.1 = value,
                            None => own.push((name, value)),
                        }
                    }
                    plugin.configure();
                }
                "click" => plugin.click(word(0)),
                "input" => plugin.input(word(0), word(1)),
                "page" => plugin.page(word(0), with(1).whole().unwrap_or_default()),
                "hand" => _ = plugin.hand(with(0).clone()),
                "turn" => plugin.turn(truth(step, "on")),
                "line" => {
                    let line = [content(step.get("line").ok_or("no line")?)?, b"\n".to_vec()].concat();
                    let run = locked(&runs.0).last().cloned();
                    run.ok_or("nothing runs")?.intake.read_line(&line);
                }
                what => return Err(format!("no step {what}")),
            }
        }
        answers.push(if truth(step, "wait") { Json::List(Vec::new()) } else { taken() });
    }
    plugins.close();
    answers.push(taken());
    placed(answers.into())
}
