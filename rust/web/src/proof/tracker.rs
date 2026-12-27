//! The Progression Tracker's sequences (`tools/answers_tracker.py`): after each step what it says, as far as that differs from the step before.
//!
//! They are read with `types::Json`, which keeps the order of names in an object, as the plugin's own messages are.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use serde_json::Value;
use tracker::bag::{Bag, Name, Part, Place, SLOTS, Thing};
use tracker::looks::TABS;
use tracker::tracker::{Outside, Tracker};
use types::protocol::ToPlugin;
use types::{FromJson, Json, Object, ToJson};

/// What the function of this name gives in Rust for a line of the book, in the book's form.
pub fn answer(function: &str, line: &str) -> Result<Value, String> {
    let line = Json::parse(line)?;
    let arguments = line.get("arguments").ok_or("no arguments")?;
    let found = match function {
        "tracker_bag" => bag(arguments),
        "tracker" => plugin(arguments),
        _ => return Err(format!("Rust has no function {function} for the book")),
    };
    let found = found.ok_or("a step has another form than Rust knows")?;
    serde_json::from_str(&found.written()).map_err(|error| error.to_string())
}

/// As the books write a number with a fraction: by its bits.
fn fraction(number: f64) -> Json {
    Object::new().with("f64", format!("{:016x}", number.to_bits())).into()
}

/// What differs from the step before; null for what is gone.
fn changes(before: &Object, now: &Object) -> Object {
    let new = now.iter().filter(|(name, value)| before.get(name) != Some(*value)).map(|(name, value)| (name.to_owned(), value.clone()));
    new.chain(before.names().filter(|name| !now.has(name)).map(|name| (name.to_owned(), Json::Null))).collect()
}

/// null when it was not read, 0 for an empty place, "?" for a thing without a name, else the name and the count.
fn place(told: &Json) -> Option<Option<Place>> {
    Some(match told {
        Json::Null => None,
        Json::Whole(_) => Some(Place::Empty),
        Json::Text(_) => Some(Place::Unnamed),
        told => match told.list()? {
            [name, count] => Some(Place::Thing(Thing { name: name.text()?.into(), count: count.whole()? })),
            _ => return None,
        },
    })
}

fn said(bag: &Bag) -> Object {
    let mut found = Object::new();
    for name in bag.names() {
        let (gained, used) = bag.count(&name);
        found.set(format!("={name}"), Json::List(vec![gained.into(), used.into(), bag.checked(&name).into(), bag.told_of(&name).into()]));
    }
    let looked = bag.looked().map(|(part, at)| {
        let part = match part {
            Part::Whole => Json::from("whole"),
            Part::Row(row) => (row as i64).into(),
        };
        Json::List(vec![part, fraction(at)])
    });
    found.with("looked", looked.collect::<Json>()).with("seen", bag.was_seen()).with("unnamed", bag.unnamed()).with("from_the_start", bag.from_the_start())
}

/// The counting rule for one tab alone.
fn bag(arguments: &Json) -> Option<Json> {
    let tab = TABS.into_iter().find(|tab| arguments.get("tab").and_then(Json::text) == Some(tab))?;
    let mut bag = Bag::new(tab, arguments.get("start")?.number()?);
    let (mut places, mut before, mut answers) = (vec![None; SLOTS], Object::new(), Vec::new());
    for step in arguments.get("steps")?.list()? {
        let (what, given) = step.list()?.split_first()?;
        let name = |at: usize| given.get(at).and_then(Json::text).map(Name::from);
        let whole = |at: usize| given.get(at).and_then(Json::whole);
        match what.text()? {
            "look" => {
                for (i, told) in given.get(2)?.object()?.iter() {
                    *places.get_mut(i.parse::<usize>().ok()?)? = place(told)?;
                }
                let part = given.get(1)?;
                let part = if part.text() == Some("whole") { Some(Part::Whole) } else { part.number().map(Part::Row) };
                bag.look(given.first()?.number()?, part, &places);
            }
            "told" => bag.told(given.first()?.number()?, &name(1)?, whole(2)?),
            "keep" => bag.keep(&name(0)?, whole(1)?, whole(2)?, whole(3)?),
            "closed" => bag.closed(),
            "forget" => bag.forget(given.first().and_then(Json::truth).unwrap_or(false)),
            "ending" => bag.ending = true,
            _ => return None,
        }
        let now = said(&bag);
        answers.push(changes(&before, &now).into());
        before = now;
    }
    Some(Json::List(answers))
}

/// The value after such a change as the tool's `difference` writes: in a list of one the new value; or an object with the changes by key, or by place
/// in a list, and with the keys that are gone under "-".
fn changed(before: &Json, change: &Json) -> Option<Json> {
    match (before, change) {
        (_, Json::Null) => Some(before.clone()),
        (_, Json::List(new)) => new.first().cloned(),
        (Json::List(before), change) => before.iter().enumerate().map(|(i, one)| changed(one, change.get(&i.to_string()).unwrap_or(&Json::Null))).collect(),
        (before, change) => {
            let mut now = before.object()?.clone();
            for gone in change.get("-").and_then(Json::list).unwrap_or_default() {
                now.remove(gone.text()?);
            }
            for (name, one) in change.object()?.iter().filter(|(name, _)| *name != "-") {
                let new = changed(now.get(name).unwrap_or(&Json::Null), one)?;
                now.set(name, new);
            }
            Some(now.into())
        }
    }
}

const FOLDER: &str = "/data";

/// The plugin as the host starts it, with files in memory.
struct Program {
    tracker: Tracker,
    settings: Object,
    state: Option<types::protocol::State>,
    /// The ids of the buttons in the last drawing, and what they do.
    buttons: Vec<(String, tracker::tracker::Action)>,
}

impl Program {
    /// The drawing that it answers a message with, if it does: each part, and each value of the data, under a key of its own.
    fn receive(&mut self, message: ToPlugin) -> Option<Object> {
        match message {
            ToPlugin::Hello(hello) => {
                self.settings = hello.settings;
                self.tracker.open(PathBuf::from(hello.data_folder));
                None
            }
            ToPlugin::Event(event) => {
                self.tracker.add(&event);
                None
            }
            ToPlugin::Settings(settings) => {
                self.settings = settings;
                None
            }
            ToPlugin::Click(id) => {
                if let Some((_, action)) = self.buttons.iter().find(|(one, _)| *one == id) {
                    self.tracker.act(*action);
                }
                self.drawing()
            }
            ToPlugin::State(state) => {
                self.state = Some(state);
                self.drawing()
            }
            _ => None,
        }
    }

    fn drawing(&mut self) -> Option<Object> {
        let state = self.state.as_ref()?;
        let mut found = Object::new();
        if let Json::Object(data) = self.tracker.data() {
            for (name, value) in data.iter() {
                found.set(format!("data {name}"), value.clone());
            }
        }
        let panel = self.tracker.rows(state, &self.settings);
        let overview = self.tracker.overview();
        self.buttons = tracker::kit::buttons(&panel, &overview);
        for (i, row) in panel.iter().enumerate() {
            found.set(format!("panel {i}"), row.message());
        }
        for (i, part) in overview.iter().enumerate() {
            found.set(format!("overview {i}"), part.message());
        }
        Some(found)
    }
}

/// The whole plugin. The states are changes too.
fn plugin(arguments: &Json) -> Option<Json> {
    let (files, folder) = (Memory::new(|| 0.0), Path::new(FOLDER));
    files.make_folders(folder).ok()?;
    for (name, text) in arguments.get("files")?.object()?.iter() {
        files.write(&folder.join(name), text.text()?.as_bytes()).ok()?;
    }
    let date = Arc::new(Mutex::new("2026-12-27T19:58:07-05:00".to_owned()));
    let (its, web_page) = (date.clone(), arguments.get("web")?.truth()?);
    let outside = Outside { files: Arc::new(files.clone()), date: Arc::new(move || its.lock().unwrap_or_else(PoisonError::into_inner).clone()), web_page };
    let (mut program, mut state, mut drawn, mut before, mut answers) = (None, Json::from(Object::new()), Object::new(), Object::new(), Vec::new());
    for step in arguments.get("steps")?.list()? {
        let (what, given) = step.list()?.split_first()?;
        let mut message = None;
        let of = |kind: &str, name: &str, value: &Json| Object::new().with("type", kind).with(name, value.clone());
        match (what.text()?, given) {
            ("hello", [settings]) => {
                program = Some(Program { tracker: Tracker::new(outside.clone()), settings: Object::new(), state: None, buttons: Vec::new() });
                drawn = Object::new();
                message = Some(of("hello", "settings", settings).with("data_folder", FOLDER));
            }
            ("state", [change]) => {
                state = changed(&state, change)?;
                message = Some(state.object()?.clone().with("type", "state"));
            }
            ("event", [event]) => message = Some(of("event", "event", event)),
            ("click", [id]) => message = Some(of("click", "id", id)),
            ("settings", [settings]) => message = Some(of("settings", "settings", settings)),
            ("goodbye", []) => program.as_mut()?.tracker.close(),
            ("date", [text]) => text.text()?.clone_into(&mut date.lock().unwrap_or_else(PoisonError::into_inner)),
            ("file", [name, text]) => {
                let path = folder.join(name.text()?);
                if files.is_file(&path) {
                    files.remove(&path).ok()?;
                }
                if let Some(text) = text.text().filter(|_| !files.exists(&path)) {
                    files.write(&path, text.as_bytes()).ok()?;
                }
            }
            ("folder", [name, there]) => {
                let path = folder.join(name.text()?);
                if there.truth()? {
                    _ = files.remove(&path);
                    files.make_folders(&path).ok()?;
                } else if files.is_folder(&path) {
                    files.remove_folder(&path).ok()?;
                }
            }
            _ => return None,
        }
        if let Some(message) = message
            && let Some(drawing) = program.as_mut()?.receive(ToPlugin::from_json(&message.to_json())?)
        {
            drawn = drawing;
        }
        let mut now = drawn.clone();
        for path in files.list(folder).ok()? {
            let text = files.read(&path).ok().map_or(Json::Whole(0), |data| String::from_utf8_lossy(&data).into_owned().into());
            now.set(format!("file {}", path.file_name()?.to_string_lossy()), text);
        }
        let mut answer = changes(&before, &now);
        let log = program.as_mut().map(|program| program.tracker.log()).unwrap_or_default();
        if !log.is_empty() {
            answer.set("log", log.iter().map(|line| format!("{line}\n")).collect::<String>());
        }
        answers.push(answer.into());
        before = now;
    }
    Some(Json::List(answers))
}
