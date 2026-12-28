//! What is said of a hovered item of which something does not read. The answers are Python's, of `numbers_unread`, `codes`, `not_read` and `every_code` in
//! leafpeek/plugins/market_analyzer/under_mouse.py; no book asks these functions alone.
#![allow(clippy::unwrap_used)]

use leafpeek_market::under_mouse::{codes, every_code, not_read, numbers_unread};
use types::protocol::{Fact, Unread};

fn part(reader: &str, part: &str, code: &str, facts: &[(&str, Fact)]) -> Unread {
    Unread { reader: reader.into(), part: part.into(), code: code.into(), facts: facts.iter().map(|(name, fact)| ((*name).to_owned(), fact.clone())).collect(), place: None }
}

fn in_box(which: i64, name: &str, code: &str) -> Unread {
    part("descriptions", name, code, &[("box", Fact::Whole(which)), ("line", Fact::Whole(4))])
}

fn said(unread: &[Unread]) -> (Vec<String>, Vec<String>, Vec<String>) {
    let numbers = numbers_unread(unread);
    let short = |codes: Vec<(String, String, String)>| codes.into_iter().map(|(_, part, code)| format!("{part} {code}")).collect::<Vec<_>>();
    (short(codes(&numbers)), not_read(&numbers), short(every_code(unread)))
}

#[test]
fn only_the_numbers_of_the_hovered_item_are_told() {
    let unread = [
        in_box(2, "stat", "value_unread"),                                 // the worn item's
        part("player_shop", "stat", "unread", &[("box", Fact::Whole(1))]), // another reader's
        in_box(1, "name", "covered"),                                      // no number
        in_box(1, "stat", "word_unread"),                                  // the numbers do without it
        in_box(1, "box", "no_name"),                                       // the box itself
        part("descriptions", "stats", "no_type", &[]),                     // of no box
        in_box(1, "stat", "sum_differs"),
        in_box(1, "stat", "sum_differs"),
    ];
    let (codes, words, every) = said(&unread);
    assert_eq!(codes, ["stat sum_differs"]);
    assert_eq!(words, ["Line 4 of its stats", "Line 4 of its stats"]);
    assert_eq!(every, ["name covered", "stat word_unread", "stat sum_differs"]);
}

#[test]
fn where_only_some_lines_were_not_found_their_code_alone_is_told() {
    let (codes, words, _) = said(&[in_box(1, "stats", "no_last_line"), in_box(1, "jobs", "unread")]);
    assert_eq!(codes, ["stats no_last_line"]);
    assert_eq!(words, ["Some lines of its stats", "The row of its jobs"]);
    // Another part is named first, so each code is told
    let (codes, words, _) = said(&[in_box(1, "stats", "no_last_line"), in_box(1, "stat", "unread")]);
    assert_eq!(codes, ["stats no_last_line", "stat unread"]);
    assert_eq!(words, ["Line 4 of its stats", "Some lines of its stats"]);
}
