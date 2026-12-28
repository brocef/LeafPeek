//! What Rust has and Python never had: the window "To sell", with its panel, reader and value of one name. The answer books are Python's, so the name is taken out of
//! Rust's answers before the two are compared, and the comparison says so once.

use std::sync::Once;

use types::{Json, Object};

const NAME: &str = "to_sell";
/// What a report's file `readings.json` has of it: no picture of the books shows the window.
const READING: &str = ",\n  \"to_sell\": {\n   \"value\": null,\n   \"reason\": \"not_open\"\n  }";
/// Such a report says how many values were not read, and counts this one.
const COUNTED: (&str, &str) = (" values read, ", " not read");

/// Rust's answer as it would be without the window: without the name in a list, a field of this name, the name where a sentence lists the panels, and what a report
/// has of it.
pub fn taken_out(answer: Json) -> Json {
    let reported = in_a_text(&answer, &|text| text.contains(READING));
    let found = without(&answer, reported);
    if found.written() != answer.written() {
        static SAID: Once = Once::new();
        SAID.call_once(|| println!("`{NAME}` is taken out of Rust's answers first: Python never had it"));
    }
    found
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
            let text = text.replace(READING, "").replace(&format!(", {NAME}"), "");
            one_less(&text).filter(|_| reported).unwrap_or(text).into()
        }
        Json::List(all) => all.iter().filter(|one| one.text() != Some(NAME)).map(|one| without(one, reported)).collect(),
        Json::Object(fields) => fields.iter().filter(|(name, _)| *name != NAME).map(|(name, value)| (name, without(value, reported))).collect::<Object>().into(),
        _ => answer.clone(),
    }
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

    #[test]
    fn only_the_new_name_is_taken_out() -> Result<(), String> {
        compared(r#"[["shop", "to_sell"], {"to_sell": null, "shop": 1}, "to_sell_other"]"#, r#"[["shop"], {"shop": 1}, "to_sell_other"]"#)?;
        compared(r#""read: shop, to_sell; not read: none""#, r#""read: shop; not read: none""#)
    }

    #[test]
    fn a_report_counts_one_less_only_where_it_has_the_window() -> Result<(), String> {
        let said = |count: usize, file: &str| Json::from(vec![Json::from(format!("saved x: 1 values read, {count} not read")), Json::from(file.to_owned())]).written();
        compared(&said(3, &format!("{{\"a\"{READING}}}")), &said(2, "{\"a\"}"))?;
        compared(&said(3, "{}"), &said(3, "{}"))
    }
}
