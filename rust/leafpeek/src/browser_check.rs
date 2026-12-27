//! `leafpeek browser-check`: what LeafPeek reads from a browser's screen sharing of the game. Follows `leafpeek/tools/browser_check.py`.
//!
//! It shows a page in the player's own browser, or asks `leafpeek browser-share`, reads the pictures that come, and says what came through. Everything stays
//! on this computer; the first and every fifth picture are kept in the data folder.

use std::collections::BTreeMap;
use std::io;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use engine::png_files::handed_over;
use files::Files;
use host::core::locked;
use picture::LetterSet;
use reader::analysis::{ALL, Asked, analyse_in_steps};
use reader::display_mode::DisplayModeCount;
use server::http::{Answer, Request, TEXT};
use server::quiet_server::{Place, QuietServer, Site, own_host, own_post};
use telling::logs::Moment;
use types::ui::format::exact_price;
use types::{Json, Object, Reading, ToJson, Value};

use crate::around::{Around, Done, Ended};
use crate::events::said;
use crate::share::{LOOK, is_png, open, sent};
use crate::shared_input::{Failure, REFUSED, latest, why};

const PAGE: &str = include_str!("../../../leafpeek/tools/browser_check.html");
/// The first picture and every fifth one are kept.
const KEPT_EVERY: usize = 5;
/// What the page tells of a picture. "again": sent again unchanged.
const ABOUT: [&str; 5] = ["browser", "format", "color_space", "png_ms", "again"];
const VALUES: [&str; 9] = ["level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max", "character_name", "job"];
const NOT_TOLD: &str = "not told by this browser";

/// What LeafPeek reads from one picture: each value, or why it was not read.
fn read(png: &[u8]) -> Result<Object, String> {
    let pixels = handed_over(png)?;
    let asked = Asked { browser: true, letters: LetterSet::Crossover, kept: None, panels: ALL };
    let analysis = analyse_in_steps(&pixels, &asked, &mut |_| ());
    let mut readings = analysis.readings;
    // One picture alone: the count that would call a setting unsupported needs 20 in a row
    DisplayModeCount::default().seen(&mut readings, (pixels.height(), pixels.width()));
    let size: Json = [pixels.width(), pixels.height()].iter().map(|side| Json::from(*side as i64)).collect();
    let largest = analysis.areas.values().map(|area| area.scale).max();
    let mut found = Object::new().with("size", size).with("double_size", largest.map_or(Json::Null, |scale| (scale == 2).into()));
    for name in VALUES {
        found.set(name, readings.get(name).and_then(|reading| reading.value.as_ref()).map_or_else(|| unread(&readings, name), ToJson::to_json));
    }
    let mut mesos = None;
    found.set("inventory", unread(&readings, "inventory"));
    found.set("shop", unread(&readings, "shop"));
    if let Some(Value::Inventory(inventory)) = readings.get("inventory").and_then(|reading| reading.value.as_ref()) {
        let filled: Vec<_> = inventory.slots.iter().filter(|slot| !slot.empty).collect();
        let named = filled.iter().filter_map(|slot| slot.name.as_ref().filter(|name| !name.is_empty()).map(|name| (name, slot.count)));
        let named: Vec<String> = named.map(|(name, count)| count.map_or_else(|| name.clone(), |count| format!("{name} {count}"))).collect();
        let tab = inventory.tab.unwrap_or("tab not read");
        let names = if named.is_empty() { String::new() } else { format!(": {}", grouped(&named)) };
        found.set("inventory", format!("{tab} tab, {} filled slots, {} left unnamed{names}", filled.len(), filled.len() - named.len()));
        mesos = inventory.mesos;
    }
    if let Some(Value::Shop(shop)) = readings.get("shop").and_then(|reading| reading.value.as_ref()) {
        let rows: Vec<_> = shop.stock.iter().chain(&shop.own).collect();
        let texts: Vec<String> =
            rows.iter().map(|row| row.as_ref().map_or_else(|| "(not read)".to_owned(), |row| format!("{} {}", row.name, exact_price(row.price)))).collect();
        let (read, tab) = (rows.iter().filter(|row| row.is_some()).count(), shop.own_tab.unwrap_or("tab not read"));
        let buy_back = said(&shop.buy_back.map_or(Json::Null, Json::from));
        found.set("shop", format!("{read} of {} rows read, {tab} tab, buy-back {buy_back}: {}", rows.len(), grouped(&texts)));
        mesos = mesos.or(shop.mesos);
    }
    found.set("mesos", mesos.map_or_else(|| Json::from("not read"), Json::from));
    Ok(found)
}

fn unread(readings: &BTreeMap<&'static str, Reading>, name: &str) -> Json {
    format!("not read: {}", readings.get(name).map_or("unknown", |reading| reading.reason)).into()
}

/// The texts in order, with a run of the same one written once with how many there are.
fn grouped(texts: &[String]) -> String {
    let runs = texts.chunk_by(|one, next| one == next).filter_map(|run| {
        let first = run.first()?;
        Some(if run.len() == 1 { first.clone() } else { format!("{first} x{}", run.len()) })
    });
    runs.collect::<Vec<_>>().join(", ")
}

/// As Python's `json.dumps` with an indent of 1.
fn indented(value: &Json, depth: usize) -> String {
    let (inner, outer) = (" ".repeat(depth + 1), " ".repeat(depth));
    let around = |parts: Vec<String>, [open, close]: [char; 2]| format!("{open}\n{inner}{}\n{outer}{close}", parts.join(&format!(",\n{inner}")));
    match value {
        Json::Object(object) if !object.is_empty() => {
            let part = |(name, value): (&str, &Json)| format!("{}: {}", Json::from(name).written(), indented(value, depth + 1));
            around(object.iter().map(part).collect(), ['{', '}'])
        }
        Json::List(list) if !list.is_empty() => around(list.iter().map(|one| indented(one, depth + 1)).collect(), ['[', ']']),
        plain => plain.written(),
    }
}

/// A short text to send back: what the browser delivered, and how often each value was read.
fn summary(results: &[Object], now: Moment) -> String {
    let Some(first) = results.first() else { return "No pictures arrived from the browser.".to_owned() };
    let text = |of: &Object, name: &str| of.get(name).map(said);
    let or_not_told = |told: Option<String>| told.filter(|told| !told.is_empty()).unwrap_or_else(|| NOT_TOLD.to_owned());
    let all = |of: &dyn Fn(&Object) -> String| {
        let mut found: Vec<String> = results.iter().map(of).collect();
        found.sort_unstable();
        found.dedup();
        found.join(", ")
    };
    let size = |of: &Object| of.get("size").and_then(Json::list).unwrap_or_default().iter().map(said).collect::<Vec<_>>().join("x");
    let count = |fits: &dyn Fn(&Object) -> bool| results.iter().filter(|one| fits(one)).count();
    let again = match count(&|one| one.get("again").and_then(Json::text) == Some("True")) {
        0 => String::new(),
        again => format!(" ({again} of them sent again because the game's window did not change)"),
    };
    let time = now.iso();
    let mut lines = vec![
        format!("LeafPeek browser check, {}{}", python::start(&time, 16), time.get(19..).unwrap_or_default()),
        format!("browser: {}", text(first, "browser").unwrap_or_else(|| "unknown".to_owned())),
        format!("pixel format: {}", all(&|one| or_not_told(text(one, "format")))),
        format!("colour space: {}", or_not_told(text(first, "color_space"))),
        format!("picture size: {}", all(&size)),
        format!("pictures read: {}{again}", results.len()),
        format!("double-size interface recognised: {} of {}", count(&|one| one.get("double_size").and_then(Json::truth) == Some(true)), results.len()),
    ];
    for name in VALUES.into_iter().chain(["mesos", "inventory", "shop"]) {
        // The most frequent before the others, and else in the order in which they first came
        let mut values: Vec<(String, usize)> = Vec::new();
        for value in results.iter().filter_map(|one| text(one, name)) {
            match values.iter_mut().find(|(known, _)| *known == value) {
                Some((_, count)) => *count += 1,
                None => values.push((value, 1)),
            }
        }
        values.sort_by_key(|(_, count)| std::cmp::Reverse(*count));
        let several = values.len() > 1;
        let shown = values.iter().take(3).map(|(value, count)| if several { format!("{value} ({count})") } else { value.clone() });
        lines.push(format!("{name}: {}", shown.collect::<Vec<_>>().join("; ")));
    }
    lines.join("\n")
}

/// Why a picture was not taken.
enum Refused {
    /// It is no picture that can be read.
    Unreadable(String),
    /// It could not be kept, for example on a full disk.
    NotKept(io::Error),
}

/// What was read of the pictures so far.
struct Results {
    folder: PathBuf,
    files: Arc<dyn Files>,
    found: Mutex<Vec<Object>>,
}

impl Results {
    fn new(around: &Around) -> Result<Self, Ended> {
        let stamp: String = (around.now)().iso().chars().take(19).filter(char::is_ascii_digit).collect();
        let (day, time) = stamp.split_at_checked(8).unwrap_or((&stamp, ""));
        let folder = around.data_folder(true)?.join("browser-check").join(format!("{day}-{time}"));
        Ok(Self { folder, files: around.shelf.files.clone(), found: Mutex::default() })
    }

    fn add(&self, png: &[u8], about: &Json) -> Result<Object, Refused> {
        let mut found = read(png).map_err(Refused::Unreadable)?;
        for name in ABOUT {
            if let Some(told) = about.get(name) {
                found.set(name, python::start(&said(told), 200));
            }
        }
        let number = {
            let mut all = locked(&self.found);
            all.push(found.clone());
            all.len()
        };
        if number == 1 || number.is_multiple_of(KEPT_EVERY) {
            self.keep(number, png, &found).map_err(Refused::NotKept)?;
        }
        Ok(found)
    }

    fn keep(&self, number: usize, png: &[u8], found: &Object) -> io::Result<()> {
        self.files.make_folders(&self.folder)?;
        self.files.write(&self.folder.join(format!("{number:03}.png")), png)?;
        self.files.write(&self.folder.join(format!("{number:03}.json")), format!("{}\n", indented(&Json::Object(found.clone()), 0)).as_bytes())
    }

    /// Prints what came, and gives the exit code.
    fn told(&self, around: &Around) -> i32 {
        let found = locked(&self.found);
        around.out.line("");
        around.out.line(summary(&found, (around.now)()));
        if found.is_empty() {
            return 1;
        }
        let folder = self.folder.display();
        around.out.line(format!("\nPictures and readings kept in {folder}. They show other players' names and chat: share them only with care."));
        0
    }
}

/// The page, served to this computer only.
struct Check {
    results: Results,
    now: Arc<dyn Fn() -> Moment + Send + Sync>,
    done: AtomicBool,
}

impl Check {
    fn post(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Answer> {
        if !own_post(request.header("Host"), request.header("Origin"), place.port, None) {
            return Ok(Answer::empty(403));
        }
        let body = match sent(request, body)? {
            Ok(body) => body,
            Err(refused) => return Ok(refused),
        };
        if request.path == "/done" {
            let told = summary(&locked(&self.results.found), (self.now)());
            self.done.store(true, Ordering::SeqCst);
            return Ok(Answer::new(200, told, TEXT));
        }
        if request.path != "/picture" || !is_png(&body) {
            return Ok(Answer::new(400, "a PNG picture is needed", TEXT));
        }
        let about = match Json::parse(request.header("X-About").unwrap_or("{}")) {
            Ok(about) => about,
            Err(why) => return Ok(Answer::new(400, why, TEXT)),
        };
        Ok(match self.results.add(&body, &about) {
            Ok(found) => Answer::new(200, Json::Object(found).written(), "application/json; charset=utf-8"),
            Err(Refused::Unreadable(why)) => Answer::new(400, why, TEXT),
            Err(Refused::NotKept(error)) => Answer::new(500, format!("the picture could not be read or kept: {}", files::reason(&error)), TEXT),
        })
    }
}

impl Site for Check {
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        let answer = match (request.method.as_str(), request.path.split('?').next()) {
            ("GET", _) if !own_host(request.header("Host"), place.port, None) => Answer::empty(403),
            ("GET", Some("/")) => Answer::new(200, PAGE, "text/html; charset=utf-8"), // the page is opened with ?seconds=
            ("GET", Some("/look.css")) => Answer::new(200, LOOK, "text/css; charset=utf-8"),
            ("GET", _) => Answer::empty(404),
            ("POST", _) => self.post(request, place, body)?,
            _ => return Ok(None),
        };
        Ok(Some(answer.with("Content-Security-Policy", "frame-ancestors 'none'")))
    }
}

pub fn with_page(seconds: u32, around: &Around, server: QuietServer) -> Done {
    let url = format!("http://127.0.0.1:{}/?seconds={seconds}", server.port());
    let check = Arc::new(Check { results: Results::new(around)?, now: around.now.clone(), done: AtomicBool::new(false) });
    around.hear_stops();
    let serving = server.start(check.clone()).map_err(|error| Ended(files::reason(&error)))?;
    around.out.line(format!("Open {url} in the browser to check, if it did not open by itself."));
    around.out.line("Then press the button there and choose the game's window. Ctrl+C stops.");
    open(around, url);
    while !(check.done.load(Ordering::SeqCst) || around.is_asked()) {
        (around.pause)(0.5);
    }
    (around.pause)(0.2); // the page's last answer
    serving.stop();
    Ok(check.results.told(around))
}

/// Reads the share's pictures for `seconds`; false when it is not running. The error: it refuses this reader, whenever that is, or its first answer is
/// another status that gives no pictures. Any other error after a first answer is waited out, since the share may be started again.
fn followed(results: &Results, address: &str, seconds: u32, around: &Around) -> Result<Result<bool, Failure>, Ended> {
    let (mut share, mut number, end) = (None, 0, (around.clock)() + f64::from(seconds));
    while (around.clock)() < end {
        let found = match latest(address, number, (end - (around.clock)() + 2.5).clamp(0.5, 4.0)) {
            Ok(found) => found,
            Err(failure) if matches!(failure, Failure::Answered(status) if share.is_none() || status == REFUSED) => return Ok(Err(failure)),
            Err(_) if share.is_none() => return Ok(Ok(false)),
            Err(_) => {
                (around.pause)(1.0);
                continue;
            }
        };
        if share.as_ref() != Some(&found.share) || (found.number != 0 && found.number < number) {
            (share, number) = (Some(found.share), 0);
        }
        if found.number == 0 || (around.clock)() >= end {
            continue;
        }
        number = found.number;
        match results.add(&found.png, &found.about) {
            Ok(_) => {}
            Err(Refused::Unreadable(why)) => around.out.line(format!("A picture could not be read: {why}")),
            Err(Refused::NotKept(error)) => return Err(Ended(format!("a picture could not be kept: {}", files::reason(&error)))),
        }
    }
    Ok(Ok(true))
}

pub fn of_share(address: &str, seconds: u32, around: &Around) -> Done {
    let results = Results::new(around)?;
    around.out.line(format!("Reading the game from leafpeek browser-share at {address} for {seconds} seconds."));
    match followed(&results, address, seconds, around)? {
        Ok(true) => {}
        Ok(false) => {
            around.out.line(format!("Nothing answers at {address}. Start leafpeek browser-share first, and share the game's window on its page."));
            return Ok(1);
        }
        Err(failure) => {
            around.out.line(why(&failure, address));
            if locked(&results.found).is_empty() {
                return Ok(1);
            }
            // Refused after some pictures: what they gave is still told
        }
    }
    Ok(results.told(around))
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn runs_of_the_same_text_are_written_once() {
        assert_eq!(grouped(&["a 1", "a 1", "b", "a 1"].map(str::to_owned)), "a 1 x2, b, a 1");
    }

    #[test]
    fn a_reading_is_written_as_python_writes_it() {
        let found = Json::parse(r#"{"size": [1366, 768], "double_size": null, "shop": "é", "none": {}}"#).unwrap();
        assert_eq!(indented(&found, 0), "{\n \"size\": [\n  1366,\n  768\n ],\n \"double_size\": null,\n \"shop\": \"\\u00e9\",\n \"none\": {}\n}");
    }

    #[test]
    fn the_summary_counts_what_came() {
        let now = Moment { seconds: 1_800_000_000.0, offset: 60 };
        assert_eq!(summary(&[], now), "No pictures arrived from the browser.");
        let one = |level: i64| Object::new().with("size", [4, 3].map(Json::from).into_iter().collect::<Json>()).with("level", level).with("again", "True");
        let text = summary(&[one(40), one(41), one(41)], now);
        assert!(text.starts_with("LeafPeek browser check, 2027-01-15T09:00+01:00\nbrowser: unknown\npixel format: not told by this browser\n"), "{text}");
        assert!(text.contains("\npicture size: 4x3\npictures read: 3 (3 of them sent again because the game's window did not change)\n"), "{text}");
        assert!(text.contains("\nlevel: 41 (2); 40 (1)\n"), "{text}");
    }
}
