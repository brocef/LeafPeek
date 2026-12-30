//! Where the Market Analyzer's values are otherwise than Python's on purpose: a value needs 3 shops that are left once prices far too low or too high were left out,
//! and says how many those are. Python counted the shops before that, so that a value could rest on two of three.
//!
//! The books' cases in which that shows are named here, and only such differences may be there.

use std::cell::RefCell;
use std::collections::BTreeSet;

use types::Json;

/// The runs of `market-store` and the evening of `market`. In the first two a price of -5, or one far too high, is among four shops' or more; in those by chance prices
/// for one lie from below 1 to 100,000.
const RUNS: [&str; 7] = [
    "test_market_overview.py::test_only_a_percent_that_reaches_its_threshold_is_marked_and_as_many_as_the_overlay_counts[0-10] (1)",
    "test_market_page.py::test_a_wrong_field_in_the_store_refuses_no_drawing[update listings set price = -5] (2)",
    "test_market_page.py::test_the_player_s_last_price[rows3-60-cell3] (1)",
    "hovered by chance 2457",
    "hovered by chance 4061",
    "hovered by chance 4069",
    "hovered by chance 5188",
];
const EVENINGS: [&str; 1] = ["hovered by chance 20085"];

/// The book's cases that may differ so, and which of them did.
pub struct ShopsLeft {
    may: &'static [&'static str],
    did: RefCell<BTreeSet<&'static str>>,
}

impl ShopsLeft {
    pub fn in_the_store() -> Self {
        Self { may: &RUNS, did: RefCell::default() }
    }

    pub fn in_the_evenings() -> Self {
        Self { may: &EVENINGS, did: RefCell::default() }
    }

    /// Takes these differences out of what differs in this case.
    pub fn taken_out(&self, case: &str, found: &mut Vec<(String, String)>) {
        let Some(name) = self.may.iter().find(|name| **name == case) else { return };
        let all = found.len();
        found.retain(|(at, why)| !is_so(at, why));
        if found.len() < all {
            self.did.borrow_mut().insert(name);
        }
    }

    /// Says how many cases differed so. An error where one did not: then its name is here for nothing.
    pub fn told(&self) -> Result<(), String> {
        let did = self.did.borrow();
        println!("{} cases are otherwise on purpose: a value needs 3 shops that are left after the leaving out", did.len());
        match self.may.iter().find(|name| !did.contains(**name)) {
            Some(name) => Err(format!("{name} was to differ from Python, and does not")),
            None => Ok(()),
        }
    }
}

/// How many shops a value's words name: "listed by 4 shops", "sold in 3 shops, last seen today".
fn shops(said: &Json) -> Option<(&str, usize)> {
    let (what, rest) = said.text()?.split_once(" shops").map(|(before, _)| before)?.rsplit_once(' ')?;
    ["sold in", "listed by"].contains(&what).then_some((what, rest.parse().ok()?))
}

/// Whether a difference is one of fewer shops behind the same value, or of a value that is gone with all that rests on it.
fn is_so(at: &str, why: &str) -> bool {
    let Some((python, rust)) = why.strip_prefix("Python ").and_then(|why| why.split_once(", Rust ")) else { return false };
    let (Ok(python), Ok(rust)) = (Json::parse(python), Json::parse(rust)) else { return false };
    let field = at.rsplit('.').next().unwrap_or(at);
    let none = |of: &Json| of.text() == Some("–");
    match field {
        "price" | "number" => python.number().is_some() && matches!(rust, Json::Null),
        "decimals" => python.whole() == Some(2) && matches!(rust, Json::Null),
        "text" => matches!(python, Json::Null) && none(&rust),
        // The lines of the values in a chart
        "references" => {
            let stays = |line: &&Json| line.get("name").and_then(Json::text).is_some_and(|name| !name.starts_with("Sold ") && !name.starts_with("Listed "));
            let lines = |of: &Json| of.list().map(|all| all.iter().map(Json::written).collect::<Vec<_>>());
            let (Some(before), Some(now), Some(kept)) = (lines(&python), lines(&rust), python.list().map(|all| all.iter().filter(stays).map(Json::written).collect::<Vec<_>>()))
            else {
                return false;
            };
            now.len() < before.len() && now.iter().all(|line| before.contains(line)) && kept.iter().all(|line| now.contains(line))
        }
        "note" if rust.text().is_some_and(|said| ["too few seen sold", "too few prices yet"].contains(&said)) => shops(&python).is_some(),
        // A percent against a sold value that is gone
        _ if field.starts_with("cells[") => python.get("chip").and_then(Json::truth) == Some(true) && none(&rust),
        _ => shops(&python).zip(shops(&rust)).is_some_and(|((what, before), (same, left))| what == same && (3..before).contains(&left)),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_fewer_shops_and_what_is_gone_with_a_value_may_differ() {
        for (at, why) in [
            ("answer[1][1]", r#"Python "listed by 4 shops", Rust "listed by 3 shops""#),
            ("a.cells[0].note", r#"Python "sold in 3 shops, last seen today", Rust "too few seen sold""#),
            ("a.cells[0].price", "Python 4558.0, Rust null"),
            ("a.cells[0].text", "Python null, Rust \"–\""),
            ("a.references", r#"Python [{"name": "Highest 5"}, {"name": "Sold 4"}], Rust [{"name": "Highest 5"}]"#),
            ("a.rows[0].cells[2]", r#"Python {"text": "-9%", "chip": true}, Rust "–""#),
        ] {
            assert!(is_so(at, why), "{at}: {why}");
        }
        for (at, why) in [
            ("answer[1][1]", r#"Python "listed by 4 shops", Rust "listed by 2 shops""#),
            ("answer[1][1]", r#"Python "listed by 4 shops", Rust "listed by 5 shops""#),
            ("answer[1][1]", r#"Python "listed by 4 shops", Rust "sold in 3 shops""#),
            ("answer[1][0]", "Python 600.0, Rust 500.0"),
            ("a.cells[0].price", "Python 4558.0, Rust 4500.0"),
            ("a.cells[0].price", "Python null, Rust 4500.0"),
            ("a.references", r#"Python [{"name": "Highest 5"}, {"name": "Sold 4"}], Rust [{"name": "Sold 4"}]"#),
            ("a.rows[0].cells[2]", r#"Python {"text": "-9%", "chip": true}, Rust {"text": "-8%", "chip": true}"#),
        ] {
            assert!(!is_so(at, why), "{at}: {why}");
        }
    }
}
