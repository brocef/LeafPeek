//! What Rust has and Python never had: the window "To sell", with its panel, reader and value of one name. The answer books are Python's, so the name is taken out of
//! Rust's answers before the two are compared, and the comparison says so once.
//!
//! Only the name in a list of panels or readers goes, and what says that the window was not found or not looked for. Were the window found in a picture of the books,
//! which none of them shows, the comparison would tell a difference.

use std::sync::Once;

use reader::analysis;
use types::{Json, Object};

const NAME: &str = "to_sell";
const NOT_FOUND: [&str; 3] = ["not_open", "not_needed", "not_looked_for"];
/// The host's two sentences that list panels, by their words before the lists.
const SENTENCES: [&str; 2] = ["what is read: ", "must be `all` or a list of "];
/// Before the panels that are not read, in the first of them.
const LEFT_OUT: &str = "needs it: ";
/// A report counts the values that were not read.
const COUNTED: (&str, &str) = (" values read, ", " not read");

/// Rust's answer as it would be without the window.
pub fn taken_out(answer: Json) -> Json {
    let reported = in_a_text(&answer, &|text| NOT_FOUND.iter().any(|reason| text.contains(&in_a_report(reason))));
    let found = without(&answer, reported);
    if found.written() != answer.written() {
        static SAID: Once = Once::new();
        SAID.call_once(|| println!("`{NAME}` is taken out of Rust's answers first: Python never had it"));
    }
    found
}

/// What a report's file `readings.json` has of it then.
fn in_a_report(reason: &str) -> String {
    format!(",\n  \"{NAME}\": {{\n   \"value\": null,\n   \"reason\": \"{reason}\"\n  }}")
}

fn in_a_text(answer: &Json, is: &dyn Fn(&str) -> bool) -> bool {
    match answer {
        Json::Text(text) => is(text),
        Json::List(all) => all.iter().any(|one| in_a_text(one, is)),
        Json::Object(fields) => fields.iter().any(|(_, value)| in_a_text(value, is)),
        _ => false,
    }
}

fn without(answer: &Json, reported: bool) -> Json {
    match answer {
        Json::Text(text) => {
            let text = NOT_FOUND.iter().fold(text.clone(), |text, reason| text.replace(&in_a_report(reason), ""));
            let text = if SENTENCES.iter().any(|words| text.contains(words)) { unlisted(&text) } else { text };
            one_less(&text).filter(|_| reported).unwrap_or(text).into()
        }
        Json::List(all) if all.iter().all(|one| one.text().is_some_and(is_listed)) => all.iter().filter(|one| one.text() != Some(NAME)).cloned().collect(),
        Json::List(all) => all.iter().map(|one| without(one, reported)).collect(),
        Json::Object(fields) => {
            fields.iter().filter(|(name, value)| *name != NAME || !not_found(value)).map(|(name, value)| (name, without(value, reported))).collect::<Object>().into()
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

/// A sentence that lists panels, without the name. It is the last of the panels, so a comma stands before it, or it is the only one that is not read.
fn unlisted(text: &str) -> String {
    let text = text.replace(&format!("{LEFT_OUT}{NAME}"), &format!("{LEFT_OUT}nothing"));
    let listed = format!(", {NAME}");
    let mut pieces = text.split(&listed);
    let mut found = pieces.next().unwrap_or_default().to_owned();
    for piece in pieces {
        if piece.starts_with(|next: char| next.is_alphanumeric() || next == '_') {
            found += &listed; // another, longer name
        }
        found += piece;
    }
    found
}

/// `saved x: 11 values read, 13 not read` with 12 for 13.
fn one_less(text: &str) -> Option<String> {
    let (before, count) = text.strip_suffix(COUNTED.1)?.rsplit_once(COUNTED.0)?;
    Some(format!("{before}{}{}{}", COUNTED.0, count.parse::<usize>().ok()?.checked_sub(1)?, COUNTED.1))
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
        compared(r#"{"readers": ["shop", "to_sell"], "not_needed": ["to_sell"]}"#, r#"{"readers": ["shop"], "not_needed": []}"#)?;
        compared(
            r#"["what is read: shop, to_sell; not read, since no plugin that is on needs it: nothing", "x must be `all` or a list of shop, to_sell, not 5"]"#,
            r#"["what is read: shop; not read, since no plugin that is on needs it: nothing", "x must be `all` or a list of shop, not 5"]"#,
        )?;
        compared(
            r#""what is read: shop; not read, since no plugin that is on needs it: to_sell""#,
            r#""what is read: shop; not read, since no plugin that is on needs it: nothing""#,
        )?;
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
    fn a_report_counts_one_less_only_where_it_has_the_window() -> Result<(), String> {
        let said = |count: usize, file: &str| Json::from(vec![Json::from(format!("saved x: 1 values read, {count} not read")), Json::from(file.to_owned())]).written();
        compared(&said(3, &format!("{{\"a\"{}}}", in_a_report("not_open"))), &said(2, "{\"a\"}"))?;
        stays(&said(3, &format!("{{\"a\"{}}}", in_a_report("off_screen"))))?;
        stays(&said(3, "{}"))
    }
}
