//! What Rust has and Python never had: the window "To sell", the dragged item and the window "Character Info", each with its panel, reader and value of one name. The answer books are Python's, so
//! these names are taken out of Rust's answers before the two are compared, and the comparison says so once.
//!
//! Only the name in a list of panels or readers goes, and what says that the panel was not found or not looked for. Were one read in a picture of the books, the
//! comparison would tell a difference.

use std::sync::Once;

use host::settings::{Setting, Value, core_declarations};
use reader::analysis;
use types::ui::check::ELEMENTS;
use types::{Json, Object};
use web::proof::newer::{SMALL_LABELS, TOO_SMALL};

use crate::recorded::differences::{Difference, Rust};

const NAMES: [&str; 3] = ["to_sell", "dragged_item", "character_info"];
const NOT_FOUND: [&str; 3] = ["not_open", "not_needed", "not_looked_for"];
/// What a report's file names as left out of it, beside what Python names.
const WITHHELD: [&str; 2] = ["player_shop.seller_letters", "character_info.seller"];
/// The host's two sentences that list panels, by their words before the lists.
const SENTENCES: [&str; 2] = ["what is read: ", "must be `all` or a list of "];
/// In a report's `readings.json` and in a line of the events: of which sort the pictures are. Python knew one sort alone.
const PICTURES: &str = "\"pictures\": \"exact\"";
/// In the list of a task file's fields.
const NEW_FIELD: &str = ", pictures";
/// Before the panels that are not read, in the first of them.
const LEFT_OUT: &str = "needs it: ";
/// A report counts the values that were not read.
const COUNTED: (&str, &str) = (" values read, ", " not read");

/// What the Market Analyzer's page says while nothing is recorded. Python's sentence ends after "the seller's name": it recorded no shop without one, which Rust
/// does by the shop's title.
const NOTHING_YET: &str = "Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name";

/// What `leafpeek/host/settings.yaml` said of the pictures a second while LeafPeek was in Python.
const PACE_SAID: &str = "The most pictures read each second (up to 8 while you pick a channel, except in a browser). Without a choice: 4, or 2 when a browser reads the game. \
                         More shows changes sooner; fewer misses messages.";

/// The core's settings as Python declared them: at most 5 pictures a second, and no way to have no limit.
pub fn python_s_core_settings() -> Vec<Setting> {
    let mut found = core_declarations().0;
    if let Some(pace) = found.iter_mut().find(|one| one.name == "pictures_per_second") {
        (pace.maximum, pace.no_limit, pace.description) = (Some(Value::Whole(5.into())), None, PACE_SAID.to_owned());
    }
    found
}

const SMALLEST_LABEL: &str = "Nobody can read smaller letters, and none of LeafPeek's plugins draws them";
const TODAY_S: &str = r#"{"refused": "shape 5, text: size is below 4"}"#;
const NEW: &str = r#"{"refused": "shape 5, label: size is below 4"}"#;

const OLD_ROWS: &str = "Rows without a type count among the panel's entries too, as the rows that they become, since the overlay counts them so";
const TOO_MANY: &str = r#"{"refused": "too much to draw: more than 1,500 panel entries"}"#;

/// Where Rust refuses what Python takes: a label whose letters are less than 4 pixels high, in the book `ground` and in `plugin-protocol`, and there too many rows without a type.
pub fn in_ground() -> [Difference; 3] {
    SMALL_LABELS.map(|case| (case, "", Rust::Is(TOO_SMALL), SMALLEST_LABEL))
}
pub const DEVELOPMENT: &str = "A plugin is told of development mode, in which it is asked for a report";

/// Since 2026-12-31.
pub const TITLES: &str = "Two plugins that do not come with LeafPeek have one title: each is shown with its name behind it, so that a player can tell them apart";
pub const IN_PROTOCOL: &[Difference] = &[
    ("sent: sent, it may collect", "0|0", Rust::And("development", "true"), DEVELOPMENT),
    ("sent: sent, it may collect, from an unknown computer", "0|0", Rust::And("development", "true"), DEVELOPMENT),
    ("draw: limit, old rows of one piece, reached", "", Rust::Is(TOO_MANY), OLD_ROWS),
    ("draw: limit, an old row of many pieces, reached", "", Rust::Is(TOO_MANY), OLD_ROWS),
    ("draw: limit, old rows without pieces, reached", "", Rust::Is(TOO_MANY), OLD_ROWS),
    ("draw: limit, shapes with old rows, reached", "", Rust::Is(TOO_MANY), OLD_ROWS),
    ("changed: today's shapes: box, text and line: shapes.4.size, other 3", "", Rust::Is(TODAY_S), SMALLEST_LABEL),
    ("changed: today's shapes: box, text and line: shapes.4.size, other 4", "", Rust::Is(TODAY_S), SMALLEST_LABEL),
    ("changed: today's shapes: box, text and line: shapes.4.size, other 5", "", Rust::Is(TODAY_S), SMALLEST_LABEL),
    ("changed: new shapes: shapes.4.size, other 3", "", Rust::Is(NEW), SMALLEST_LABEL),
    ("changed: new shapes: shapes.4.size, other 4", "", Rust::Is(NEW), SMALLEST_LABEL),
    ("changed: new shapes: shapes.4.size, other 5", "", Rust::Is(NEW), SMALLEST_LABEL),
];

/// The Development plugin's request for the message `tasks`. Python's read the disk itself.
pub fn asks_for_tasks(asked: &Json) -> bool {
    asked.object().is_some_and(|fields| fields.len() == 2) && asked.get("type").and_then(Json::text) == Some("collect") && asked.get("kind").and_then(Json::text) == Some("tasks")
}

/// The message `tasks` with what Python's plugin had read by then. It read the task files, and looked for results without one, only at its start; and after an answer it counted that answer's task
/// alone, and that not after each. `now` tells of everything as it is.
pub fn as_python_read(before: &Json, now: &Json, answer: &Json) -> Json {
    let word = |name: &str| answer.get(name).and_then(Json::text).unwrap_or_default();
    let (kind, status, task) = (word("kind"), word("status"), word("task"));
    let counts = kind == "discard" || kind != "report" && matches!(status, "saved" | "failed");
    let now = now.get("tasks").and_then(Json::list).unwrap_or_default();
    each_task(before, |id, listed| {
        if counts
            && id == task
            && let Some(newer) = now.iter().find(|one| one.get("id").and_then(Json::text) == Some(id))
        {
            ["count", "newest"].iter().for_each(|&name| listed.set(name, newer.get(name).cloned().unwrap_or(Json::Null)));
        }
    })
}

/// The message with what the results that it offers hold now, as `about` says of a task's result: Python's plugin looked into one when Discard Last was pressed.
pub fn as_python_looked(before: &Json, about: impl Fn(&str, &str) -> String) -> Json {
    each_task(before, |id, listed| {
        if let Some(Json::Object(newest)) = listed.get_mut("newest")
            && let Some(name) = newest.get("name").and_then(Json::text).map(str::to_owned)
        {
            newest.set("about", about(id, &name));
        }
    })
}

fn each_task(before: &Json, change: impl Fn(&str, &mut Object)) -> Json {
    let mut told = before.clone();
    if let Json::Object(told) = &mut told
        && let Some(Json::List(tasks)) = told.get_mut("tasks")
    {
        for listed in tasks {
            if let Json::Object(listed) = listed
                && let Some(id) = listed.get("id").and_then(Json::text).map(str::to_owned)
            {
                change(&id, listed);
            }
        }
    }
    told
}

/// What the plugin answers to an answer of the host and to the message `tasks` right after it, with the last drawing alone: Python's drew once, with both. A wrong drawing in between is not
/// noticed here; the plugin's own tests look at it.
pub fn last_drawing(mut first: Vec<Json>, then: Vec<Json>) -> Vec<Json> {
    let draws = |one: &Json| one.get("type").and_then(Json::text) == Some("draw");
    if then.iter().any(draws) {
        first.retain(|one| !draws(one));
    }
    first.extend(then);
    first
}

/// Leaves out the differences that are this sentence's alone, and says once that it did.
pub fn but_for_nothing_yet(found: &mut Vec<(String, String)>) {
    let wanted = format!("Python \"{NOTHING_YET}.\", Rust \"{NOTHING_YET} or the shop's title.\"");
    let all = found.len();
    found.retain(|(_, why)| *why != wanted);
    if found.len() < all {
        static SAID: Once = Once::new();
        SAID.call_once(|| println!("the page's words for an empty list are otherwise on purpose: a shop is recorded by its title too"));
    }
}

/// Rust's answer as it would be without them.
pub fn taken_out(answer: Json) -> Json {
    let reported = reports().filter(|report| in_a_text(&answer, &|text| text.contains(report.as_str()))).count();
    let found = without(&answer, reported);
    if found.written() != answer.written() {
        static SAID: Once = Once::new();
        SAID.call_once(|| println!("`{}` and the view's `elements` and `from` are taken out of Rust's answers first: Python never had them", NAMES.join("` and `")));
    }
    found
}

/// What a report's file `readings.json` has of one of them then, with its name.
fn in_a_report(name: &str, reason: &str) -> String {
    format!(",\n  \"{name}\": {{\n   \"value\": null,\n   \"reason\": \"{reason}\"\n  }}")
}

/// With both line ends: a report is written with those of its system.
fn reports() -> impl Iterator<Item = String> {
    let told = NAMES.into_iter().flat_map(|name| NOT_FOUND.map(|reason| in_a_report(name, reason)));
    told.flat_map(|report| [report.replace('\n', "\r\n"), report])
}

fn in_a_text(answer: &Json, is: &dyn Fn(&str) -> bool) -> bool {
    match answer {
        Json::Text(text) => is(text),
        Json::List(all) => all.iter().any(|one| in_a_text(one, is)),
        Json::Object(fields) => fields.iter().any(|(_, value)| in_a_text(value, is)),
        _ => false,
    }
}

/// `reported`: how many of them a report names.
fn without(answer: &Json, reported: usize) -> Json {
    match answer {
        Json::Text(text) => {
            let withheld = WITHHELD.iter().flat_map(|field| [",\r\n  ", ",\n  ", ", "].map(|before| format!("{before}\"{field}\"")));
            let pictures = [", ", ",\n ", ",\r\n "].map(|before| format!("{before}{PICTURES}"));
            let withheld = withheld.chain(pictures).chain([NEW_FIELD.to_owned()]);
            let text = reports().chain(withheld).fold(text.clone(), |text, report| text.replace(&report, ""));
            let text = if SENTENCES.iter().any(|words| text.contains(words)) { unlisted(&text) } else { text };
            fewer(&text, reported).unwrap_or(text).into()
        }
        Json::List(all) if all.iter().all(|one| one.text().is_some_and(is_listed)) => {
            all.iter().filter(|one| !one.text().is_some_and(|one| NAMES.contains(&one))).cloned().collect()
        }
        Json::List(all) => all.iter().map(|one| without(one, reported)).collect(),
        Json::Object(fields) => {
            let newer = |name: &str, value: &Json| NAMES.contains(&name) && not_found(value) || name == "elements" && *value == ELEMENTS.into() && fields.has("minimap_right");
            let from = |name: &str, value: &Json| name == "from" && matches!(value.text(), Some("leafpeek" | "file")) && fields.has("short_title") && fields.has("problem");
            let pictures = |name: &str, value: &Json| name == "pictures" && value.text() == Some("exact") && fields.has("font_set");
            fields
                .iter()
                .filter(|(name, value)| !newer(name, value) && !from(name, value) && !pictures(name, value))
                .map(|(name, value)| (name, without(value, reported)))
                .collect::<Object>()
                .into()
        }
        _ => answer.clone(),
    }
}

/// Whether it is the name of a panel or a reader.
fn is_listed(name: &str) -> bool {
    analysis::ALL.iter().any(|panel| panel.name() == name || panel.readers().iter().any(|reader| reader.name() == name))
}

/// Whether a reading has no value, for one of these reasons.
fn not_found(reading: &Json) -> bool {
    let nothing = reading.get("value").is_some_and(|value| *value == Json::Null);
    nothing && reading.get("reason").and_then(Json::text).is_some_and(|reason| NOT_FOUND.contains(&reason))
}

/// A sentence that lists panels, without the names. They are the last of the panels, so a comma stands before each, or it is the first that is not read.
fn unlisted(text: &str) -> String {
    let mut text = text.to_owned();
    for name in NAMES {
        text = whole_word(&text, &format!(", {name}"), "");
        text = whole_word(&text, &format!("{LEFT_OUT}{name}, "), LEFT_OUT);
        text = whole_word(&text, &format!("{LEFT_OUT}{name}"), &format!("{LEFT_OUT}nothing"));
    }
    text
}

/// The text with `by` for `word`, but where a longer name goes on after it.
fn whole_word(text: &str, word: &str, by: &str) -> String {
    let mut pieces = text.split(word);
    let mut found = pieces.next().unwrap_or_default().to_owned();
    for piece in pieces {
        let goes_on = !word.ends_with(' ') && piece.starts_with(|next: char| next.is_alphanumeric() || next == '_');
        found += if goes_on { word } else { by };
        found += piece;
    }
    found
}

/// `saved x: 11 values read, 13 not read` with 11 for 13, for two of them.
fn fewer(text: &str, by: usize) -> Option<String> {
    let (before, count) = text.strip_suffix(COUNTED.1)?.rsplit_once(COUNTED.0)?;
    Some(format!("{before}{}{}{}", COUNTED.0, count.parse::<usize>().ok()?.checked_sub(by)?, COUNTED.1))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn compared(answer: &str, expected: &str) -> Result<(), String> {
        assert_eq!(taken_out(Json::parse(answer)?).written(), Json::parse(expected)?.written());
        Ok(())
    }

    fn stays(answer: &str) -> Result<(), String> {
        compared(answer, answer)
    }

    #[test]
    fn the_name_goes_from_lists_of_panels_alone() -> Result<(), String> {
        compared(r#"{"readers": ["shop", "to_sell"], "not_needed": ["to_sell", "dragged_item"]}"#, r#"{"readers": ["shop"], "not_needed": []}"#)?;
        compared(
            r#"["what is read: shop, to_sell; not read, since no plugin that is on needs it: nothing", "x must be `all` or a list of shop, to_sell, not 5"]"#,
            r#"["what is read: shop; not read, since no plugin that is on needs it: nothing", "x must be `all` or a list of shop, not 5"]"#,
        )?;
        for left_out in ["to_sell", "dragged_item", "to_sell, dragged_item", "to_sell, dragged_item, character_info"] {
            let said = |names: &str| format!(r#""what is read: shop; not read, since no plugin that is on needs it: {names}""#);
            compared(&said(left_out), &said("nothing"))?;
            compared(&said(&format!("inventory, {left_out}")), &said("inventory"))?;
        }
        stays(r#"["an item", "to_sell"]"#)?;
        stays(r#"["what is read: shop, to_sell_other", "a sentence with shop, to_sell"]"#)
    }

    #[test]
    fn only_a_window_that_was_not_found_goes() -> Result<(), String> {
        for reason in NOT_FOUND {
            compared(&format!(r#"{{"to_sell": {{"value": null, "reason": "{reason}"}}, "shop": 1}}"#), r#"{"shop": 1}"#)?;
        }
        stays(r#"{"to_sell": {"value": {"bundle": true, "room": [1, 2]}, "reason": ""}}"#)?;
        stays(r#"{"to_sell": {"value": null, "reason": "off_screen"}}"#)?;
        stays(r#"{"areas": {"to_sell": [1, 2, 232, 142]}}"#)
    }

    #[test]
    fn a_view_s_number_goes_and_no_other_number() -> Result<(), String> {
        compared(r#"[{"view": {"elements": 1, "picture": null, "minimap_right": null}}]"#, r#"[{"view": {"picture": null, "minimap_right": null}}]"#)?;
        stays(r#"{"elements": 2, "minimap_right": null}"#)?;
        stays(r#"{"elements": 1, "plugins": []}"#)
    }

    #[test]
    fn where_a_plugin_comes_from_goes_and_no_other_from() -> Result<(), String> {
        for from in ["leafpeek", "file"] {
            compared(&format!(r#"[{{"name": "a", "short_title": null, "from": "{from}", "problem": ""}}]"#), r#"[{"name": "a", "short_title": null, "problem": ""}]"#)?;
        }
        stays(r#"[{"short_title": null, "from": "elsewhere", "problem": ""}]"#)?;
        stays(r#"{"from": "file", "to": 5}"#)
    }

    #[test]
    fn a_report_names_no_field_that_python_lacks() -> Result<(), String> {
        for end in ["\n", "\r\n"] {
            let file = |fields: &[&str]| Json::from(fields.iter().map(|field| format!("  \"{field}\"")).collect::<Vec<_>>().join(&format!(",{end}"))).written();
            let all = ["player_shop.title", "player_shop.seller", "player_shop.seller_letters", "character_info.seller"];
            compared(&file(&all), &file(&all[..2]))?;
        }
        compared(r#""[\"player_shop.seller\", \"player_shop.seller_letters\", \"character_info.seller\"]""#, r#""[\"player_shop.seller\"]""#)?;
        stays(r#""a sentence with player_shop.seller_letters""#)
    }

    #[test]
    fn a_report_counts_less_only_for_what_it_names() -> Result<(), String> {
        let said = |count: usize, file: &str| Json::from(vec![Json::from(format!("saved x: 1 values read, {count} not read")), Json::from(file.to_owned())]).written();
        compared(&said(3, &format!("{{\"a\"{}}}", in_a_report("to_sell", "not_open"))), &said(2, "{\"a\"}"))?;
        let both = in_a_report("to_sell", "not_open") + &in_a_report("dragged_item", "not_open");
        compared(&said(3, &format!("{{\"a\"{both}}}")), &said(1, "{\"a\"}"))?;
        compared(&said(3, &format!("{{\"a\"{}}}", both.replace('\n', "\r\n"))), &said(1, "{\"a\"}"))?; // as Windows writes it
        stays(&said(3, &format!("{{\"a\"{}}}", in_a_report("to_sell", "off_screen"))))?;
        stays(&said(3, "{}"))
    }
}
