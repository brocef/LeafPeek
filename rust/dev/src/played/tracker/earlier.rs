//! The runs of the whole plugin that `rust/books/tracker.jsonl` has in the form for single functions, as the host's messages. What a message left out there gets
//! the value with which the host says "nothing".

use std::path::Path;

use types::protocol::send;
use types::{Json, Object};
use web::proof::tracker::changed;

use super::settings;
use crate::played::messages::{as_sent, hello};
use crate::played::playing::Of;
use crate::played::{Beside, Click, Run, Step};

/// The day of every run in that book, until one sets another (`plugin` in `rust/web/src/proof/tracker.rs`).
const DATE: &str = "2026-12-27T19:58:07-05:00";
const SIZE: [i64; 2] = [1366, 768];

/// Each of that book's lines about this function: its name, what was asked and what was answered.
pub fn lines(function: &str) -> Result<Vec<(String, Json, Json)>, String> {
    let text = crate::gzip::text(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/tracker.jsonl"))?;
    let mut found = Vec::new();
    for line in text.lines().filter(|line| !line.is_empty()) {
        let line = Json::parse(line)?;
        if line.get("function").and_then(Json::text) == Some(function) {
            let of = |name: &str| line.get(name).cloned().unwrap_or_default();
            found.push((of("case").text().unwrap_or_default().to_owned(), of("arguments"), of("answer")));
        }
    }
    Ok(found)
}

/// Its runs of the whole plugin.
pub fn cases() -> Result<Vec<(String, Json, Json)>, String> {
    lines("tracker")
}

pub fn runs() -> Result<Vec<Run>, String> {
    let cases = cases()?;
    cases.iter().map(|(name, arguments, _)| run(arguments, name).ok_or(format!("{name}: a step has another form than is known here"))).collect()
}

fn completed(value: &Json, missing: &[(&str, Json)]) -> Option<Object> {
    let mut value = value.object()?.clone();
    for (name, missing) in missing {
        if !value.has(name) {
            value.set(*name, missing.clone());
        }
    }
    Some(value)
}

fn value(name: &str, value: &Json) -> Option<Json> {
    let none = || Json::Null;
    let empty = || Json::List(Vec::new());
    let whole = match name {
        "map" => {
            // The runs name a map by a word. Only whether it is another one matters to the plugin
            let word = value.text()?;
            let id = 100_000_000 + word.bytes().fold(0, |sum, byte| (sum * 31 + i64::from(byte)) % 1_000_000);
            Object::new().with("id", id).with("name", word).with("street", "Victoria Road").with("region", "Victoria Island").with("town", true)
        }
        "inventory" => {
            let mut inventory = completed(value, &[])?;
            let slot = |slot: &Json| completed(slot, &[("id", none()), ("place", none()), ("could_be", empty())]).map(Json::from);
            inventory.set("slots", value.get("slots")?.list()?.iter().map(slot).collect::<Option<Json>>()?);
            inventory
        }
        "player_shop" => {
            let mut missing = ["title", "seller", "first_row_visible", "last_row_visible", "scroll_position", "own_open", "seller_unread"].map(|name| (name, none())).to_vec();
            missing.extend(["rows", "covered", "price_end_covered", "text_in_view", "seller_letters"].map(|name| (name, empty())));
            missing.extend(["buy_item", "seller_info"].map(|name| (name, false.into())));
            completed(value, &missing)?
        }
        _ => return as_sent(name, value),
    };
    as_sent(name, &whole.into())
}

fn state(state: &Json) -> Option<Json> {
    let of = |name: &str| state.get(name).cloned().unwrap_or_default();
    let mut values = Object::new();
    for (name, current) in state.get("values")?.object()?.iter() {
        let mut current = current.object()?.clone();
        let sent = value(name, current.get("value")?)?;
        current.set("value", sent);
        values.set(name, current);
    }
    let found = Object::new().with("type", "state").with("time", of("time")).with("picture_time", of("picture_time")).with("new_picture_time", of("new_picture_time"));
    let found = found.with("values", values).with("areas", of("areas")).with("scale", of("scale")).with("text_size", of("text_size"));
    Some(found.with("unread", Json::List(Vec::new())).into())
}

/// What the events told so far, for the sums that `exp_progress` carries.
#[derive(Default)]
struct Sums {
    gained: i64,
    lost: i64,
}

/// The event with all that the engine tells in one of its kind.
fn event(event: &Json, sums: &mut Sums) -> Option<Json> {
    let data = event.get("data")?;
    let of = |name: &str| data.get(name).cloned().unwrap_or_default();
    let or = |name: &str, other: Json| Some(of(name)).filter(|value| !value.is_null()).unwrap_or(other);
    let size = || or("size", SIZE.into_iter().map(Json::from).collect());
    let data = match event.get("kind")?.text()? {
        "exp_progress" => {
            let amount = of("amount").whole().unwrap_or(0);
            sums.gained = sums.gained.saturating_add(amount.max(0));
            sums.lost = sums.lost.saturating_sub(amount.min(0));
            let data = Object::new().with("amount", of("amount")).with("estimated", false).with("reason", Json::Null).with("across_gap", or("across_gap", false.into()));
            data.with("gained", sums.gained).with("lost", sums.lost).with("net", sums.gained.saturating_sub(sums.lost))
        }
        "exp_received" => Object::new().with("amount", of("amount")).with("party_bonus", or("party_bonus", false.into())),
        "mesos_gained" => Object::new().with("amount", of("amount")),
        "item_gained" => {
            let ids: Json = of("id").whole().map(Json::from).into_iter().collect();
            Object::new().with("item", of("item")).with("count", of("count")).with("category", or("category", "".into())).with("id", of("id")).with("ids", ids)
        }
        "item_not_in_table" => Object::new().with("item", or("item", "Lwaf".into())).with("count", or("count", 1.into())).with("category", or("category", "Etc".into())),
        "died" => Object::new().with("exp_lost", of("exp_lost")).with("across_gap", false),
        "death_updated" => Object::new().with("exp_lost", of("exp_lost")),
        "stint_started" | "game_window_found" => Object::new().with("size", size()),
        "game_window_lost" => Object::new(),
        "capture_paused" => Object::new().with("reason", of("reason")),
        "capture_resumed" => Object::new().with("reason", of("reason")).with("length", or("length", Json::Fraction(1.0))),
        _ => return None,
    };
    let mut event = event.object()?.clone();
    event.set("data", data);
    Some(Object::new().with("type", "event").with("event", event).into())
}

fn whole_settings(given: &Json) -> Option<Object> {
    let mut whole = settings(true, 2);
    whole.update(given.object()?.clone());
    Some(whole)
}

fn run(arguments: &Json, name: &str) -> Option<Run> {
    let mut beside = Beside { date: Some(DATE.to_owned()), clock: None, laid: arguments.get("files")?.object()?.clone() };
    let (mut last, mut sums, mut steps, mut folders) = (Json::from(Object::new()), Sums::default(), Vec::new(), Vec::new());
    for step in arguments.get("steps")?.list()? {
        let (what, given) = step.list()?.split_first()?;
        let message = match (what.text()?, given) {
            ("hello", [given]) => hello(Of::Tracker, whole_settings(given)?),
            ("state", [change]) => {
                last = changed(&last, change)?;
                state(&last)?
            }
            ("event", [given]) => event(given, &mut sums)?,
            ("click", [id]) => send::click(id.text()?),
            ("settings", [given]) => send::settings(whole_settings(given)?),
            ("goodbye", []) => send::goodbye(),
            ("date", [date]) => {
                beside.date = Some(date.text()?.to_owned());
                continue;
            }
            // In that book a file never takes the place of a folder
            ("file", [name, text]) => {
                if !folders.contains(&name.text()?) {
                    beside.laid.set(name.text()?, text.clone());
                }
                continue;
            }
            ("folder", [name, there]) => {
                folders.retain(|folder| Some(*folder) != name.text());
                folders.extend(name.text().filter(|_| there.truth() == Some(true)));
                beside.laid.set(name.text()?, if there.truth()? { Object::new().with("folder", true).into() } else { Json::Null });
                continue;
            }
            _ => return None,
        };
        // Its clicks are those of Python's tests, which also click what is not there
        steps.push(Step { click: Click::Meant, ..Step::new(Of::Tracker, std::mem::take(&mut beside), &message) });
    }
    Some(Run { name: name.to_owned(), web: arguments.get("web")?.truth()?, steps })
}
