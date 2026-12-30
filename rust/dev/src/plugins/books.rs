//! The books that `tools/answers_host.py` writes: settings files, what plugins are sent and send, and whole sessions of `host-process`. That file says what their
//! lines hold; the functions here answer as those of the same name there.

pub mod protocol;
mod sessions;

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::Files;
use host::given::{CoreLog, Level, Line};
use host::held::Shelf;
use host::plugins::find;
use host::settings::{self, Group, Setting, Value};
use types::{Json, Object};
use yaml::{Data, Id, Item};

use super::settings::{Shaky, texts, truth};
use super::{locked, text};
use crate::json_book::same_here;
use crate::newer;
use crate::recorded::differences::put_from;
use crate::through_overlay::some_views_went;

const BOOKS: [&str; 3] = ["settings", protocol::BOOK, "host-process"];
/// Stands in the books for what Python itself says, whose words differ between its versions.
const PYTHONS_WORDS: &str = "{Python's words}";
/// Begins what Rust says of the YAML that it does not read on purpose (rust/yaml/src/lib.rs).
const NOT_READ: &str = "LeafPeek does not read";
/// The book sets a value that does not fit, for which Python then keeps None. The host refuses such a value before (`Host::set`), and Rust has no None there.
const NOT_FITTING: &str = "the value does not fit";

/// Words of the plugins' settings that are others since version 0.3: its own, those of now, and why.
const SINCE: [(&str, &str, &str); 2] = [
    (
        "Each row's price and what the item sold for; in your own shop also what shops ask for it.",
        "Each row's price and what the item sold for; in your shop also what others ask and an NPC shop pays, and at \"To sell\".",
        "the Market Analyzer's group \"values\" hides what an NPC shop pays too, and what stands beside the window \"To sell\"",
    ),
    (
        "In others' shops, the last price you listed that item for in your own shop, and how long ago.",
        "In others' shops and beside the window \"To sell\", the last price you listed that item for, and how long ago.",
        "its group \"own_prices\" hides that price beside the window too",
    ),
];

/// Whether the answers are the same: as text, with the order of the fields, and with any words where Python's own stand.
fn same(python: &Json, rust: &Json) -> bool {
    match (python, rust) {
        (Json::Text(python), Json::Text(rust)) => match python.split_once(PYTHONS_WORDS) {
            Some((before, after)) => rust.strip_prefix(before).is_some_and(|rest| rest.ends_with(after)),
            None => python == rust || same_here(python, rust) || SINCE.iter().any(|(before, now, _)| (before, now) == (&python.as_str(), &rust.as_str())),
        },
        (Json::List(python), Json::List(rust)) => python.len() == rust.len() && python.iter().zip(rust).all(|(python, rust)| same(python, rust)),
        (Json::Object(python), Json::Object(rust)) => {
            python.len() == rust.len() && python.iter().zip(rust.iter()).all(|((name, python), (own, rust))| name == own && same(python, rust))
        }
        _ => python.written() == rust.written(),
    }
}

/// The first place at which two answers differ, with what stands there.
fn first_difference(python: &Json, rust: &Json, place: &str) -> String {
    match (python, rust) {
        (Json::List(one), Json::List(other)) if one.len() == other.len() => {
            let found = one.iter().zip(other).enumerate().find(|(_, (one, other))| !same(one, other));
            found.map_or(place.to_owned(), |(number, (one, other))| first_difference(one, other, &format!("{place}[{number}]")))
        }
        (Json::Object(one), Json::Object(other)) if one.iter().map(|(name, _)| name).eq(other.iter().map(|(name, _)| name)) => {
            let found = one.iter().zip(other.iter()).find(|((_, one), (_, other))| !same(one, other));
            found.map_or(place.to_owned(), |((name, one), (_, other))| first_difference(one, other, &format!("{place}.{name}")))
        }
        _ => format!("{place}\n    Python {}\n    Rust   {}", python.written(), rust.written()),
    }
}

/// Prints how many cases of the book are equal, and each that differs. True when none does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let book = crate::gzip::text(file)?;
    let head = Json::parse(book.lines().next().unwrap_or_default())?;
    let named = head.get("book").and_then(Json::text).filter(|name| BOOKS.contains(name));
    if named.is_none() || head.get("format").and_then(Json::whole) != Some(1) {
        return Err(format!("this is none of the books {} of format 1", BOOKS.join(", ")));
    }
    let cases: Vec<Json> = book.split('\n').skip(1).filter(|line| !line.is_empty()).map(Json::parse).collect::<Result<_, _>>()?;
    let word = |case: &'_ Json, name: &str| case.get(name).and_then(Json::text).unwrap_or_default().to_owned();
    let drawings: HashMap<String, &Json> = cases.iter().filter(|case| word(case, "do") == "draw").filter_map(|case| Some((word(case, "case"), case.get("given")?))).collect();
    let mut counts: std::collections::BTreeMap<String, [usize; 3]> = Default::default();
    let otherwise = if named == Some(protocol::BOOK) { newer::IN_PROTOCOL } else { &[] };
    let (mut equal, mut met) = (true, 0);
    for case in &cases {
        let (Some(given), Some(python), what) = (case.get("given"), case.get("answer"), word(case, "do")) else { return Err("a case without its parts".to_string()) };
        let mut python = python.clone();
        met += put_from(otherwise, &format!("{what}: {}", word(case, "case")), given, &mut python)?;
        let rust = newer::taken_out(answer(&what, given, &drawings).unwrap_or_else(|why| format!("could not be asked: {why}").into()));
        let [good, wanted, wrong] = counts.entry(what.clone()).or_default();
        if same(&python, &rust) || broke_down(&python, &rust) {
            *good += 1;
        } else if [NOT_READ, NOT_FITTING].iter().any(|why| rust.written().contains(why)) {
            *wanted += 1;
        } else {
            *wrong += 1;
            equal = false;
            if show {
                println!("{what}, {}: {}", word(case, "case"), first_difference(&python, &rust, ""));
            }
            if first {
                break;
            }
        }
    }
    for (before, _, why) in SINCE.iter().filter(|(before, ..)| book.contains(before)) {
        println!("words that are others since version 0.3, since {why}: {before}");
    }
    let none = counts.values().all(|[good, ..]| *good == 0);
    for (what, [good, wanted, wrong]) in counts {
        let wanted = if wanted > 0 { format!(", {wanted} that Rust refuses on purpose (YAML, or a value that does not fit)") } else { String::new() };
        println!("{what}: {good} equal{wanted}{}", if wrong > 0 { format!(", {wrong} DIFFERENT") } else { String::new() });
    }
    if !otherwise.is_empty() {
        println!("{met} answers are to differ from Python's and do");
        if met != otherwise.len() && !first {
            return Err(format!("{} answers are to differ from Python's, and the book has {met} of them", otherwise.len()));
        }
    }
    if none {
        println!("no case is equal, so nothing was compared");
    }
    // Only the sessions of `host-process` have whole views
    let seen = named != Some("host-process") || some_views_went();
    Ok(seen && equal && !none)
}

/// Python ended with an error of its own there. Rust says that the file cannot be read, or reads it; only the steps before are compared.
fn broke_down(python: &Json, rust: &Json) -> bool {
    if python.get("raises").is_some() {
        return rust.get("values").is_some();
    }
    let steps = |answer: &Json| answer.get("steps").and_then(Json::list).map(<[Json]>::to_vec);
    let (Some(python), Some(rust)) = (steps(python), steps(rust)) else { return false };
    let Some((last, before)) = python.split_last() else { return false };
    last.get("raises").is_some() && before.iter().zip(&rust).all(|(python, rust)| same(python, rust))
}

fn answer(what: &str, given: &Json, drawings: &HashMap<String, &Json>) -> Result<Json, String> {
    match what {
        "parse" => parse(given),
        "declarations" => declarations(given),
        "groups" => groups(given),
        "file" => file(given),
        "draw" => protocol::draw(given.get("message").ok_or("no message")?, given),
        "changed" => protocol::changed(given, drawings.get(text(given, "of")?).ok_or("no such drawing")?),
        "lines" => protocol::lines(given),
        "manifest" => protocol::manifest(given),
        "sent" => protocol::sent(given),
        "session" => sessions::session(given),
        "program" => sessions::program(given),
        _ => Err("Rust does not know this".to_string()),
    }
}

fn content(given: &Json) -> Result<Vec<u8>, String> {
    if given.get("hex").is_some() {
        return super::settings::of_content(Some(given));
    }
    if let Some(times) = given.get("times").and_then(Json::whole) {
        return Ok(format!("{}{}{}", text(given, "start")?, text(given, "fill")?.repeat(times.try_into().unwrap_or_default()), text(given, "end")?).into_bytes());
    }
    Ok(text(given, "text")?.as_bytes().to_vec())
}

/// A value in words of its own: `{"int": …}`, or JSON that a book cannot hold as `{"json_text": …}`.
fn one(name: &str, value: impl Into<Json>) -> Json {
    Object::new().with(name, value).into()
}

fn as_bytes(data: Vec<u8>) -> Json {
    match String::from_utf8(data) {
        Ok(text) => one("text", text),
        Err(error) => one("hex", error.as_bytes().iter().map(|byte| format!("{byte:02x}")).collect::<String>()),
    }
}

/// The value, or its JSON as text where a book cannot hold it.
fn as_book(value: Json) -> Json {
    if value.is_plain() { value } else { one("json_text", value.written()) }
}

/// The core's log from warnings up.
#[derive(Default)]
struct Warnings(Mutex<Vec<String>>);

impl CoreLog for Warnings {
    fn take(&self, line: Line) {
        let level = match line.level {
            Level::Warning => "WARNING",
            Level::Error => "ERROR",
            Level::Critical => "CRITICAL",
            Level::Debug | Level::Info => return,
        };
        locked(&self.0).push(format!("{level}: {}", line.text));
    }
}

/// LeafPeek's folder.
fn root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn typed(data: &Data, id: Id) -> Json {
    match data.get(id) {
        Item::Null => Json::Null,
        Item::Bool(value) => (*value).into(),
        Item::Text(value) => value.as_str().into(),
        Item::Whole(value) => one("int", value.to_string()),
        Item::Float(value) => one("float", python::json::repr_number(*value)),
        Item::Date(value) => one("date", value.to_string()),
        Item::DateTime(value) => one("time", value.to_string().replacen(' ', "T", 1)),
        Item::List(items) => items.iter().map(|&item| typed(data, item)).collect(),
        Item::Map(pairs) => one("map", pairs.iter().map(|&(name, value)| Json::List(vec![typed(data, name), typed(data, value)])).collect::<Json>()),
    }
}

fn plain(value: &Value) -> Json {
    let mut data = Data::default();
    let item = data.add(value.item());
    typed(&data, item)
}

/// A value as `tries` and `set` give it: a text, true, or a number in words of its own.
fn untyped(given: &Json) -> Result<Value, String> {
    let word = |kind: &str| given.get(kind).and_then(Json::text);
    let of_yaml = |text: &str| yaml::load(text).ok().and_then(|data| Value::of(data.root())).ok_or("no value".to_string());
    match (word("int"), word("float")) {
        (Some(whole), _) => of_yaml(whole),
        (_, Some("nan")) => of_yaml(".nan"),
        (_, Some("inf")) => of_yaml(".inf"),
        (_, Some("-inf")) => of_yaml("-.inf"),
        (_, Some(number)) => number.parse().map(Value::Float).map_err(|_| "no number".to_string()),
        _ => super::running::value(given).ok_or("no value of a setting".to_string()),
    }
}

fn parse(given: &Json) -> Result<Json, String> {
    let found = settings::parse(&content(given)?);
    let (values, why) = match &found {
        Ok(data) => (typed(data, data.root), ""),
        Err(why) => (Json::Null, why.as_str()),
    };
    Ok(Object::new().with("values", values).with("why", why).into())
}

fn declared(one: &Setting) -> Object {
    let kind = match one.kind {
        settings::Type::Boolean => "boolean",
        settings::Type::Integer => "integer",
        settings::Type::Number => "number",
        settings::Type::Text => "text",
    };
    let limit = |limit: &Option<Value>| limit.as_ref().map_or(Json::Null, plain);
    let found = Object::new().with("name", one.name.as_str()).with("type", kind).with("default", plain(&one.default)).with("description", one.description.as_str());
    found.with("minimum", limit(&one.minimum)).with("maximum", limit(&one.maximum)).with("restart", one.restart)
}

fn declarations(given: &Json) -> Result<Json, String> {
    let data = yaml::load(text(given, "yaml")?).map_err(|error| error.to_string())?;
    let (found, problems) = settings::declarations(&data, Some(data.root), text(given, "owner")?, truth(given, "core"));
    let tries = given.get("tries").and_then(Json::list).ok_or("no tries")?;
    let tried = |setting: &Setting| {
        let one = |given: &Json| untyped(given).ok().and_then(|value| setting.fit(&value)).map_or(Json::Null, |value| Json::List(vec![plain(&value)]));
        tries.iter().map(one).collect::<Json>()
    };
    let list = |of: &dyn Fn(&Setting) -> Json| found.iter().map(of).collect::<Json>();
    let local: Json = found.iter().filter(|one| one.local).map(|one| Json::from(one.name.as_str())).collect();
    let answer = Object::new().with("settings", list(&|one| declared(one).into())).with("local", local).with("comments", list(&|one| one.comment().into()));
    let answer = answer.with("problems", texts(problems));
    Ok(answer.with("tries", Json::Object(found.iter().map(|one| (one.name.as_str(), tried(one))).collect())).into())
}

fn group(one: &Group) -> Json {
    Object::new().with("name", one.name.as_str()).with("description", one.description.as_str()).with("shown", one.shown).into()
}

fn groups(given: &Json) -> Result<Json, String> {
    let data = yaml::load(text(given, "yaml")?).map_err(|error| error.to_string())?;
    let (found, problems) = settings::groups(&data, Some(data.root), text(given, "owner")?);
    Ok(Object::new().with("groups", found.iter().map(group).collect::<Json>()).with("problems", texts(problems)).into())
}

/// The settings of a file as the host declares them, and whether its plugin was turned off once.
fn owner(given: &Json) -> Result<(Vec<Setting>, bool), String> {
    if let Some(rate) = given.get("usual_rate").and_then(Json::whole) {
        let mut found = crate::newer::python_s_core_settings();
        for one in found.iter_mut().filter(|one| one.name == "pictures_per_second") {
            (one.default, one.automatic) = (Value::Whole(rate.into()), true);
        }
        return Ok((found, false));
    }
    if let Some(plugin) = given.get("plugin").and_then(Json::text) {
        let log: host::given::Log = Arc::new(Warnings::default());
        let all = find(&files::Disk, &[root().join("leafpeek/plugins")], Path::new("python"), &log);
        let one = all.iter().find(|one| one.name == plugin).ok_or("no such plugin")?;
        let found = settings::declarations(&one.settings.0, one.settings.1, &one.name, false).0;
        return Ok((settings::for_plugin(one.on, found), settings::TURNED_OFF_ONCE.contains(&plugin)));
    }
    let data = yaml::load(text(given, "yaml")?).map_err(|error| error.to_string())?;
    let found = settings::declarations(&data, Some(data.root), "tester", false).0;
    Ok((settings::for_plugin(truth(given, "on"), found), truth(given, "turned_off_once")))
}

fn file(given: &Json) -> Result<Json, String> {
    let (own, turned_off_once) = owner(given)?;
    let answer = Object::new().with("declared", own.iter().map(|one| Json::from(declared(one).with("comment", one.comment()))).collect::<Json>());
    let (folder, path) = (Path::new("/place"), Path::new("/place/tester.yaml"));
    let files = Arc::new(Shaky::new(path));
    let said = |error: std::io::Error| error.to_string();
    files.files.make_folders(folder).map_err(said)?;
    let shelf = Shelf { files: files.clone(), may_not_read: Arc::new(|_, _| false), stamp: Arc::new(|| "{time}".to_string()) };
    let mut file = settings::File::new(path, text(given, "label")?, text(given, "title")?, own, shelf, Arc::new(|_| ()), turned_off_once);
    let put = |given: &Json| files.files.write(path, &content(given)?).map_err(said);
    let first = given.get("file").cloned().unwrap_or(Json::Null);
    if !first.is_null() {
        put(&first)?;
    }
    let map = |pairs: &[(String, Value)]| Json::Object(pairs.iter().map(|(name, value)| (name.as_str(), plain(value))).collect());
    let mut before = Object::new().with("values", Json::Null).with("unsaved", Json::List(Vec::new())).with("held_back", false).with("file", first).with("beside", Object::new());
    let mut answers = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        let (mut changed, mut problems) = (Vec::new(), Vec::new());
        match text(step, "do")? {
            "open" => problems = file.open(host::held::TRIES, None),
            "check" => (changed, problems) = file.check(step.get("at").and_then(Json::number).ok_or("no time")?),
            "set" => {
                files.state().after_looks = step.get("meanwhile").map(|given| content(given).map(|given| (1, given))).transpose()?;
                let (name, value) = (text(step, "name")?, untyped(step.get("value").ok_or("no value")?)?);
                let value = file.setting(name).and_then(|setting| setting.fit(&value)).ok_or(NOT_FITTING)?;
                (changed, problems) = file.set(name, value);
                files.state().after_looks = None;
            }
            "finish" => problems = file.finish(None, None),
            "write" => put(step.get("file").ok_or("no file")?)?,
            "delete" => files.files.remove(path).map_err(said)?,
            what @ ("hold" | "let go") => files.state().held = if what == "hold" { i64::MAX } else { 0 },
            what @ ("refuse" | "allow") => files.state().refuses_replacing = what == "refuse",
            what => return Err(format!("no step {what}")),
        }
        let mut beside = Object::new();
        for one in files.files.list(folder).unwrap_or_default().iter().filter(|one| *one != path) {
            beside.set(one.file_name().unwrap_or_default().to_string_lossy(), as_bytes(files.files.read(one).map_err(said)?));
        }
        let after = Object::new().with("values", map(file.values())).with("unsaved", texts(file.unsaved().iter().cloned().collect())).with("held_back", file.held_back());
        let after = after.with("file", files.files.read(path).ok().map(as_bytes)).with("beside", beside);
        let mut answer = Object::new();
        if !changed.is_empty() {
            answer.set("changed", map(&changed));
        }
        if !problems.is_empty() {
            answer.set("problems", texts(problems));
        }
        for (name, value) in after.iter().filter(|(name, value)| before.get(name) != Some(*value)) {
            answer.set(name, value.clone());
        }
        answers.push(Json::from(answer));
        before = after;
    }
    Ok(answer.with("steps", answers).into())
}
