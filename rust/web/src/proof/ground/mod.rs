//! What a plugin draws, for the book that Python wrote (`tools/answers_ground.py`): the host's check, the displays' reader and formats, and the kit.
//!
//! Here an answer is equal when it is the same text, so the order of the fields counts too, and 1 is not 1.0: it is JSON as LeafPeek sends it.

mod messages;
mod recipes;

use std::path::Path;

use files::{Files, Memory};
use types::protocol::Fact;
use types::ui::check::{self, At, Checked, Count, Told};
use types::ui::{self, Number, format};
use types::{FromJson, Json, Object, ToJson, Value};

/// The functions that this book asks for.
pub const FUNCTIONS: [&str; 12] =
    ["check_panel", "with_texts", "check_shape", "check_explains", "read", "numbers", "times", "plugin", "same_name", "set_aside", "value", "message"];

pub fn answer(function: &str, given: &Json) -> Result<Json, String> {
    let get = |name: &str| given.get(name).unwrap_or(&Json::Null);
    let groups = || get("groups").list().map(|groups| groups.iter().filter_map(Json::text).collect::<Vec<_>>());
    Ok(match function {
        "check_panel" => {
            let called = given.get("called").and_then(Json::text).unwrap_or("panel");
            counted(|count| {
                let found = check::check_panel(get("panel"), count, called, groups().as_deref(), &an_icon)?;
                let items: Json = check::items_in(&found).into_iter().map(Json::from).collect();
                let panel: Json = found.into_iter().map(Json::from).collect();
                Ok(Object::new().with("panel", panel).with("items", items).into())
            })
        }
        "with_texts" => check::with_texts(get("entry"), &|text| format!("<{text}>")),
        "check_shape" => counted(|count| {
            let place = At::top("shape", 1);
            check::check_grouped(get("shape"), &place, count, groups().as_deref(), |shape, count| check::check_shape(shape, &place, count)).map(Json::from)
        }),
        "check_explains" => {
            let parts = get("parts").whole().and_then(|parts| usize::try_from(parts).ok()).ok_or("no parts")?;
            counted(|count| {
                let found = check::check_explains(get("given"), parts, count)?;
                Ok(found.iter().map(|(at, told)| Json::List(vec![(*at as i64).into(), sorted(told.iter().map(told_json).collect())])).collect())
            })
        }
        "read" => {
            let plugin = get("plugin");
            let groups = ui::groups_of(plugin).into_iter().map(|group| Json::List(vec![group.name.into(), group.description.into(), group.shown.into()]));
            let found = ui::read(plugin, &|name| get("chosen").get(name).and_then(Json::truth));
            Object::new().with("read", found.to_json()).with("groups", groups.collect::<Json>()).into()
        }
        "numbers" => numbers(number(get("number"))?),
        "times" => {
            let (time, ahead) = (number(get("time"))?, get("ahead").whole().ok_or("no ahead")?);
            let ahead = |_| Some(ahead);
            let clocks = [format::Zone::Utc, format::Zone::Unknown, format::Zone::Ahead(&ahead)].map(|zone| format::clock_text(time, zone));
            [format::age_text(time)].into_iter().chain(clocks).map(Json::from).collect()
        }
        "plugin" => recipes::plugin(given)?,
        "same_name" => plugin::same_name(get("name").text(), get("folded").text()).to_json(),
        "set_aside" => set_aside(given)?,
        "value" => value(get("kind").text().unwrap_or_default(), get("json"))?.written().into(),
        "message" => messages::message(given)?.written().into(),
        _ => return Err("Rust does not know this function".to_owned()),
    })
}

/// A reader's value made from Python's JSON, and written again.
fn value(kind: &str, json: &Json) -> Result<Json, String> {
    fn read<T: FromJson>(json: &Json) -> Result<T, String> {
        T::from_json(json).ok_or_else(|| "it cannot be made of Python's JSON".to_owned())
    }
    let value = match kind {
        "ChannelWindow" => Value::ChannelWindow(read(json)?),
        "Descriptions" => Value::Descriptions(read(json)?),
        "EquipmentNumbers" => Value::EquipmentNumbers(read(json)?),
        "Gains" => Value::Gains(read(json)?),
        "Inventory" => Value::Inventory(read(json)?),
        "Map" => Value::Map(read(json)?),
        "MapTitle" => Value::MapTitle(read(json)?),
        "PlayerShop" => Value::PlayerShop(read(&super::newer::with_newer(json))?),
        "Shop" => Value::Shop(read(json)?),
        _ => return Err("Rust has no such value".to_owned()),
    };
    let mut told = value.to_json();
    if let Json::Object(fields) = &mut told {
        super::newer::NEWER.iter().for_each(|(name, _)| drop(fields.remove(name)));
    }
    Ok(told)
}

/// As the generator's own `an_icon`.
fn an_icon(item: &Json) -> Option<i64> {
    match item.text() {
        Some(name) => (name == "Red Potion").then_some(2_000_000),
        None => item.whole().filter(|&id| id <= 5_000_000),
    }
}

fn counted(ask: impl FnOnce(&mut Count) -> Checked<Json>) -> Json {
    let mut count = Count::default();
    let found = match ask(&mut count) {
        Ok(found) => found,
        Err(why) => return Object::new().with("wrong", why.text).into(),
    };
    let counts = [
        ("entries", count.entries),
        ("today", count.today),
        ("points", count.points),
        ("letters", count.letters),
        ("ids", count.ids),
        ("row_buttons", count.row_buttons),
        ("shapes", count.shapes),
    ];
    let counts: Object = counts.into_iter().map(|(name, count)| (name, Json::from(count as i64))).collect();
    Object::new().with("found", found).with("count", counts).into()
}

fn told_json(told: &Told) -> Json {
    let mut found: Vec<Json> = [&told.reader, &told.part, &told.code].map(|word| word.as_str().into()).into();
    // A number too large for Rust is kept as its digits, and Python has the number.
    let fact = |fact: &Fact| match fact {
        Fact::Word(digits) if digits.len() > 19 && digits.bytes().all(|digit| digit.is_ascii_digit()) => Json::Huge(digits.clone()),
        fact => fact.to_json(),
    };
    found.extend(told.facts.as_ref().map(|facts| facts.iter().map(|(name, value)| Json::List(vec![name.as_str().into(), fact(value)])).collect::<Json>()));
    Json::List(found)
}

fn sorted(mut all: Vec<Json>) -> Json {
    all.sort_by_key(Json::written);
    Json::List(all)
}

fn number(value: &Json) -> Result<Number, String> {
    value.whole().map(Number::Whole).or_else(|| value.number().map(Number::Fraction)).ok_or_else(|| "no number".to_owned())
}

fn numbers(number: Number) -> Json {
    let last = [
        format::exact_price(number),
        format::short_price(number),
        format::price_text(number, true),
        format::price_range_text(number, number, true),
        format::price_range_text(number, number, false),
    ];
    (0..4).map(|decimals| format::number_text(number, decimals)).chain(last).map(Json::from).collect()
}

/// On the disk, where there is one, and in memory, which have to do the same.
fn set_aside(given: &Json) -> Result<Json, String> {
    let memory = Memory::new(|| 0.0);
    let folder = Path::new("/set-aside");
    memory.make_folders(folder).map_err(|error| error.to_string())?;
    let in_memory = set_aside_in(&memory, folder, given)?;
    #[cfg(not(target_family = "wasm"))]
    {
        let on_disk = set_aside_on_disk(given);
        if on_disk.as_ref() != Ok(&in_memory) {
            return Err(format!("the disk has {on_disk:?} and the memory {in_memory:?}"));
        }
    }
    Ok(in_memory)
}

#[cfg(not(target_family = "wasm"))]
fn set_aside_on_disk(given: &Json) -> Result<Json, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-set-aside-{}", std::process::id()));
    std::fs::create_dir_all(&folder).map_err(|error| error.to_string())?;
    let found = set_aside_in(&files::Disk, &folder, given);
    std::fs::remove_dir_all(&folder).map_err(|error| error.to_string())?;
    found
}

fn set_aside_in(files: &dyn Files, folder: &Path, given: &Json) -> Result<Json, String> {
    let said = |error: std::io::Error| error.to_string();
    for (name, content) in given.get("files").and_then(Json::object).ok_or("no files")?.iter() {
        match name.strip_suffix('/') {
            Some(name) => files.make_folder(&folder.join(name)).map_err(said)?,
            None => files.write(&folder.join(name), content.text().ok_or("no content")?.as_bytes()).map_err(said)?,
        }
    }
    let companions: Vec<&str> = given.get("companions").and_then(Json::list).ok_or("no companions")?.iter().filter_map(Json::text).collect();
    let path = folder.join(given.get("path").and_then(Json::text).ok_or("no path")?);
    let name_of = |path: &Path| path.file_name().unwrap_or_default().to_string_lossy().into_owned();
    let found = match plugin::set_aside(files, &path, &companions) {
        Ok(at) => Object::new().with("at", name_of(&at)),
        Err(error) => Object::new().with("error", files::kind(&error)),
    };
    let mut there = Object::new();
    for path in files.list(folder).map_err(said)? {
        let content = if files.is_file(&path) { Json::from(String::from_utf8_lossy(&files.read(&path).map_err(said)?).into_owned()) } else { Json::Null };
        there.set(name_of(&path), content);
    }
    Ok(found.with("files", there).into())
}
