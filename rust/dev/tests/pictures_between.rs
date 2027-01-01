//! Pictures that are read between two looks change nothing that is recorded, counted, decided or told.
//!
//! The real `leafpeek run` goes through the same looks at the same made times: with looks alone, and with pictures between them that are as wrong as can be
//! (`story.rs`). After each look, and at the end, everything that it leaves must be the same, byte for byte. That such pictures do not move the looks is shown
//! by `engine/tests/schedule.rs`: here their times are given.
//!
//! Then the same wrong pictures are given as looks, which must change all of it. Else the comparison could not see a fault.
//!
//! Compared look by look: what each plugin was told (states and events) and sent, and the files with their contents. Compared at the end: all files with the
//! recordings, the report and the logs. A line that says the same as the line before it counts once, since the host steps by the computer's own clock too.
//!
//! Not compared: the line of the settings with the pace. What a display is shown is held against its rules instead (`wrongly_shown`).
//!
//! How long a value from between lasts is held here against the second since it was read. `engine/tests/glance.rs` shows that the second counts from the look
//! before it. One rest is not looked at: while a look waits for a picture that does not come, for 1 second at most, nothing is let go. So a value whose time
//! ends in that wait can stay for up to about a second more. Views are taken here only once a look has its answer.
//!
//! These rows of class C in `pace-rules.md` have no wrong picture of their own here:
//!
//! - `whereabouts.rs:292`, `learning.rs:527` and `reading.ts:60`: they are for a browser's pictures, and a browser has none between two looks.
//! - `samples.rs:191`: nothing in the story makes a sample of letters. It is kept while a look is read, by a function that takes no picture between.
//! - The two of Party Quester's stacks, now in `plugins/party_quester/stacks.ts`: it is a file for Node, which does not run here.
//! - `hovers.rs:703`: a description at the window's edge whose dot is hidden while a page turns.
//! - `clips.rs:23`, `:24` and `:29`, `waiting.rs:10` and `collecting/mod.rs:26`: limits on memory, disk and time. That the recordings are the same shows that no
//!   picture between comes there.
//!
//! No picture can make a real reader break down. Here the capture does so between two looks; `engine/tests/glance.rs` does it with a reader.
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

#[path = "../../leafpeek/tests/common/mod.rs"]
mod common;
#[path = "pictures_between/made.rs"]
mod made;
#[path = "pictures_between/scenes.rs"]
mod scenes;
#[allow(dead_code)] // its manifest is a file in a folder here
#[path = "../src/shows_everything.rs"]
mod shows_everything;
#[path = "pictures_between/story.rs"]
mod story;

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use made::{ALONE_5, AUTO, DEVELOPMENT, Left, NO_LIMIT, RECORDER, TWENTY, Told, run};
use types::{Json, Object};

/// The parts of a display's view that may differ: the values, the pace, the settings with it, and the size that the test itself sends.
const MAY_DIFFER: [&str; 4] = ["values", "reading", "settings", "text_size"];
/// Letters of a difference that are printed.
const SAID: usize = 400;

/// Where two lists of lines part, in words.
fn parts(what: &str, one: &Told, other: &Told) -> Option<String> {
    let at = (0..one.len().max(other.len())).find(|at| one.get(*at) != other.get(*at))?;
    let (one, other) = (one.get(at), other.get(at));
    let text = |line: Option<&(usize, String)>| line.map(|(_, line)| line.clone()).unwrap_or_default();
    let same = text(one).chars().zip(text(other).chars()).take_while(|(one, other)| one == other).count().saturating_sub(120);
    let said = |line: Option<&(usize, String)>| {
        let text: String = text(line).chars().skip(same).take(SAID).collect();
        format!("after look {:?}: …{text}", line.map(|(look, _)| look))
    };
    Some(format!("{what}, line {at}\n    alone   {}\n    between {}", said(one), said(other)))
}

/// The lines of the core's log in an order of their own, since several threads write them, without LeafPeek's word on a picture between that broke it off.
fn log(left: &Left) -> (Vec<String>, usize) {
    let text = String::from_utf8(left.all["logs/core.log"].clone()).unwrap();
    let (broke, mut lines): (Vec<_>, Vec<_>) = text.lines().map(str::to_owned).partition(|line| line.contains("a picture between two looks could not be handled"));
    for line in lines.iter_mut().filter(|line| line.ends_with(" was saved")) {
        *line = line.split_once(" INFO ").map_or_else(|| line.clone(), |(_, said)| said.to_owned()); // when the disk was done with it
    }
    lines.sort();
    (lines, broke.len())
}

/// The lines of a plugin, those of the Development plugin before the first look in an order of their own: the answers to what it asks at its start come from another thread than the
/// states, before or after them.
fn at_its_start(name: &str, lines: &Told) -> Told {
    let mut lines = lines.clone();
    let begun = lines.iter().take_while(|(looks, _)| *looks == 0).count();
    if name == DEVELOPMENT {
        lines[..begun].sort();
    }
    lines
}

#[test]
fn only_what_the_development_plugin_is_told_before_the_first_look_may_come_in_another_order() {
    let lines = |order: [(usize, &str); 3]| -> Told { order.into_iter().map(|(looks, line)| (looks, line.to_owned())).collect() };
    let (one, other) = (lines([(0, "a state"), (0, "an answer"), (1, "a state")]), lines([(0, "an answer"), (0, "a state"), (1, "a state")]));
    let differ = |name: &str, one: &Told, other: &Told| parts("told", &at_its_start(name, one), &at_its_start(name, other)).is_some();
    assert!(!differ(DEVELOPMENT, &one, &other) && differ(RECORDER, &one, &other));
    let (one, other) = (lines([(0, "a state"), (1, "a state"), (1, "an answer")]), lines([(0, "a state"), (1, "an answer"), (1, "a state")]));
    assert!(differ(DEVELOPMENT, &one, &other), "after a look the order counts");
    assert!(differ(DEVELOPMENT, &one, &lines([(0, "another state"), (1, "a state"), (1, "an answer")])), "and before it what is told");
}

/// Everything in which the two runs differ.
fn differences(alone: &Left, between: &Left) -> Vec<String> {
    let mut found = Vec::new();
    assert_eq!(alone.looks, between.looks);
    for (what, one, other) in [("told", &alone.told, &between.told), ("sent by", &alone.sent, &between.sent)] {
        assert!(one.keys().eq(other.keys()));
        found.extend(one.iter().filter_map(|(name, lines)| parts(&format!("{what} {name}"), &at_its_start(name, lines), &at_its_start(name, &other[name]))));
    }
    for (look, (one, other)) in alone.files.iter().zip(&between.files).enumerate() {
        let names: BTreeSet<_> = one.keys().chain(other.keys()).filter(|name| one.get(*name) != other.get(*name)).collect();
        if !names.is_empty() {
            found.push(format!("files after look {look}: {names:?}"));
            break;
        }
    }
    let names: BTreeSet<_> = alone.all.keys().chain(between.all.keys()).filter(|name| *name != "logs/core.log" && alone.all.get(*name) != between.all.get(*name)).collect();
    if !names.is_empty() {
        found.push(format!("files at the end: {names:?}"));
    }
    let (one, other) = (log(alone).0, log(between).0);
    if one != other {
        let only = |one: &[String], other: &[String]| one.iter().filter(|line| !other.contains(line)).cloned().collect::<Vec<_>>();
        found.push(format!("the core's log\n    alone   {:?}\n    between {:?}", only(&one, &other), only(&other, &one)));
    }
    found
}

/// The plugins in a view, without what they drew: that can come a step late, and is compared as they sent it.
fn undrawn(view: &Object) -> Vec<Object> {
    let mut plugins: Vec<Object> = view.get("plugins").and_then(Json::list).unwrap().iter().map(|plugin| plugin.object().unwrap().clone()).collect();
    for plugin in &mut plugins {
        ["shapes", "panel", "overview", "web_panel", "explains", "data"].iter().for_each(|drawn| _ = plugin.remove(drawn));
    }
    plugins
}

/// All that the plugins draw on the game, in an order of its own.
fn shapes(view: &Object) -> Vec<String> {
    let plugins = view.get("plugins").and_then(Json::list).unwrap();
    let mut shapes: Vec<_> = plugins.iter().filter_map(|plugin| plugin.get("shapes")?.list()).flatten().map(Json::written).collect();
    shapes.sort();
    shapes
}

/// A value as the view has it: of a map only its name.
fn plainly(name: &str, value: &Json) -> String {
    value.get("name").filter(|_| name == "map").unwrap_or(value).written()
}

/// What was shown, step by step: a display's view of the same moment with looks alone and with pictures between.
fn wrongly_shown(alone: &Left, between: &Left) -> Vec<String> {
    let (mut found, mut parts, mut late_before) = (Vec::new(), BTreeSet::new(), false);
    // What each picture between gave, as the plugin that shows everything was shown it
    let mut read: Vec<(f64, String, String)> = Vec::new();
    for (_, shown) in &between.showings {
        for (name, value) in shown.get("values").and_then(Json::object).unwrap().iter() {
            let at = value.get("read_at").and_then(Json::number).unwrap_or_default();
            read.push((at, name.to_owned(), plainly(name, value.get("value").unwrap())));
        }
    }
    assert_eq!(alone.views.len(), between.views.len());
    for ((at, one), (its, other)) in alone.views.iter().zip(&between.views) {
        assert!((at - its).abs() < 1e-9);
        let (one, other) = (one.object().unwrap(), other.object().unwrap());
        assert!(one.iter().map(|(name, _)| name).eq(other.iter().map(|(name, _)| name)));
        let differs = |name: &str| if name == "plugins" { undrawn(one) != undrawn(other) } else { one.get(name) != other.get(name) };
        parts.extend(one.iter().map(|(name, _)| name).filter(|name| differs(name)).map(str::to_owned));
        // LeafPeek finds out that a second has passed when it has an answer of the capture. The looks that come late in the story are as after a computer's sleep
        let newest = between.answers.iter().map(|(_, answered)| *answered).filter(|answered| answered <= at).fold(0.0, f64::max);
        let last_read = between.read.iter().filter(|when| *when <= at).copied().fold(0.0, f64::max);
        // A drawing can come to the view a step late, so only one that stays counts
        let late = newest - last_read >= 1.0 && shapes(one) != shapes(other);
        if late && late_before {
            found.push(format!("at {at} the shapes differ, {} seconds after the last picture between", at - last_read));
        }
        late_before = late;
        let state = other.get("reading").and_then(|reading| reading.get("state")).and_then(Json::text);
        let values = |of: &Object| of.get("values").and_then(Json::object).unwrap().clone();
        let (one, shown) = (values(one), values(other));
        if state == Some("no_picture") && one != shown {
            found.push(format!("at {at} no picture comes, and the values are not those of the last look"));
        }
        for (name, value) in shown.iter().filter(|(name, value)| one.get(name) != Some(value)) {
            let own = one.get(name).and_then(|own| own.get("value"));
            let (own, value) = (own.map(Json::written).unwrap_or_default(), value.get("value").unwrap().written());
            let since = if own == value {
                last_read
            } else {
                read.iter().filter(|(when, which, what)| when <= at && which == name && *what == value).map(|(when, ..)| *when).fold(0.0, f64::max)
            };
            if newest - since >= 1.0 {
                found.push(format!("at {at} {name} is {value}, not {own}, {} seconds after that was read", at - since));
            }
            if ["level", "character_name", "character_name_folded"].contains(&name) && own != value || name == "exp" && value.parse::<f64>().ok() < own.parse::<f64>().ok() {
                found.push(format!("at {at} {name} is {value}, not {own}"));
            }
        }
    }
    found.extend(parts.iter().filter(|part| !MAY_DIFFER.contains(&part.as_str())).map(|part| format!("another {part} in the view")));
    found
}

/// What was not read, shown or stepped as planned.
fn uncounted(left: &Left) -> Vec<String> {
    let mut found = Vec::new();
    if left.given < left.looks.len() / 2 || left.read.len() * 10 < left.given * 8 || left.shown != left.read.len() {
        found.push(format!("{} pictures between, {} read, {} shown", left.given, left.read.len(), left.shown));
    }
    let broke = log(left).1;
    if broke != 1 {
        found.push(format!("{broke} lines in the log on the picture between that broke off"));
    }
    // The host steps by the computer's own clock too: at most each 0.1 seconds, and once more when it begins and ends. And it can step when it is woken before a look
    let most = left.asked + left.woken + (left.lasted / 0.1) as usize + 2;
    found.extend(
        left.stepped.iter().filter(|(name, times)| *name != shows_everything::NAME && **times > most).map(|(name, times)| format!("{name} was stepped {times} times, not {most}")),
    );
    found
}

/// So much was told, recorded and learned.
fn counted(left: &Left) -> BTreeMap<&'static str, usize> {
    let told = |kind: &str| left.told[RECORDER].iter().filter(|(_, line)| line.contains("\"type\": \"event\"") && line.contains(&format!("\"kind\": \"{kind}\""))).count();
    let market = market::db::Db::open(Path::new(":memory:"), 0).unwrap().filled(&left.all["plugin-data/market_analyzer/scans.sqlite3"]).unwrap();
    let rows = |table: &str| market.rows(&format!("select count(*) from {table}"), &[], |line| line.whole(0)).unwrap()[0] as usize;
    let session = Json::parse(String::from_utf8_lossy(&left.all["plugin-data/progression_tracker/sessions.jsonl"]).lines().next().unwrap()).unwrap();
    let number = |name: &str| session.get(name).and_then(Json::number).unwrap() as usize;
    let files = |of: &str| left.all.keys().filter(|path| path.starts_with(of)).count();
    BTreeMap::from([
        ("levels", told("level_up")),
        ("deaths", told("died")),
        ("stints", told("stint_started")),
        ("messages with EXP", told("exp_received")),
        ("messages with mesos", told("mesos_gained")),
        ("messages with items", told("item_gained")),
        ("unknown items", told("item_not_in_table")),
        ("channels", told("whereabouts_changed")),
        ("the session's lost EXP", number("exp_lost")),
        ("the session's mesos", number("mesos")),
        ("visits", rows("visits")),
        ("listings", rows("listings")),
        ("sales", rows("sales")),
        ("learned pictures", files("items/")),
        ("debug pictures", files("debug/")),
        ("recorded pictures", files("recordings/")),
    ])
}

#[test]
fn pictures_between_two_looks_change_nothing_but_what_is_shown() {
    let (looks, own) = (story::story(), story::all_as_looks(&story::story()));
    let recorded: &[&str] = &["--record"];
    let develops: &[&str] = &[DEVELOPMENT];
    let runs = [
        (&looks, ALONE_5, recorded),
        (&looks, AUTO, recorded),
        (&looks, TWENTY, recorded),
        (&looks, NO_LIMIT, recorded),
        (&own, ALONE_5, recorded),
        (&looks, ALONE_5, develops),
        (&looks, AUTO, develops),
    ];
    let [alone, auto, twenty, no_limit, third, develops_alone, develops_auto] =
        std::thread::scope(|scope| runs.map(|(looks, pace, words)| scope.spawn(move || run(looks, pace, words))).map(|run| run.join().unwrap()));
    for (name, left) in [("auto", &auto), ("20", &twenty), ("-1", &no_limit), ("auto, in development mode", &develops_auto)] {
        println!(
            "{name}: {} looks, {} between of which {} read, {:.1} s, stepped {:?}, asked {}",
            left.looks.len(),
            left.given,
            left.read.len(),
            left.lasted,
            left.stepped,
            left.asked
        );
    }
    println!("the wrong ones as looks: {:.1} s\n    alone {:?}\n    third {:?}", third.lasted, counted(&alone), counted(&third));
    println!("{:?}", develops_auto.all.keys().filter(|path| !path.contains("/frames/")).collect::<Vec<_>>());

    let mut all = Vec::new();
    for (name, alone, left) in [("auto", &alone, &auto), ("20", &alone, &twenty), ("-1", &alone, &no_limit), ("auto, in development mode", &develops_alone, &develops_auto)] {
        let mut found = differences(alone, left);
        found.extend(wrongly_shown(alone, left));
        found.extend(uncounted(left));
        all.extend(found.into_iter().map(|one| format!("{name}: {one}")));
    }
    assert!(all.is_empty(), "{}", all.join("\n"));

    // The same wrong pictures as looks change all of it, so the comparison above would see them
    let (right, wrong) = (counted(&alone), counted(&third));
    let same: Vec<_> = right.iter().filter(|(what, many)| wrong[*what] <= **many).collect();
    assert!(same.is_empty(), "wrong pictures as looks do not change these: {same:?}");
}
