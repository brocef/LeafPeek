//! What a drawing may hold is counted over its panel, its parts for web pages and its card together. Follows `test_the_limits_count_both_together` in
//! `tests/test_web_panel.py`, and `test_the_limits_count_the_three_together` and `test_its_items_are_gathered_too` in `tests/test_overview_parts.py`.

use leafpeek_host::following::Follows;
use leafpeek_host::plugins::Drawing;
use leafpeek_host::settings::Group;
use types::Json;

/// A drawing whose three lists have these parts.
fn of(lists: [&[String]; 3]) -> Result<Drawing, String> {
    let [panel, web, card] = lists.map(|parts| parts.join(","));
    Drawing::of(&Json::parse(&format!(r#"{{"type": "draw", "shapes": [], "panel": [{panel}], "web_panel": [{web}], "overview": [{card}], "data": null}}"#))?, &[])
}

fn notices(count: usize, letters: usize) -> Vec<String> {
    vec![format!(r#"{{"type": "notice", "text": "{}"}}"#, "x".repeat(letters)); count]
}

fn joined(count: usize, one: impl Fn(usize) -> String) -> String {
    (0..count).map(one).collect::<Vec<_>>().join(",")
}

fn chart(points: usize) -> Vec<String> {
    vec![format!(r#"{{"type": "chart", "series": [{{"name": "s", "points": [{}]}}]}}"#, joined(points, |n| format!("[{n}, 1]")))]
}

fn chips(first: &str, count: usize) -> Vec<String> {
    vec![format!(r#"{{"type": "chips", "choices": [{}]}}"#, joined(count, |n| format!(r#"{{"id": "{first}{n}", "text": "x"}}"#)))]
}

fn buttons(first: &str, count: usize) -> Vec<String> {
    vec![format!(r#"{{"type": "row", "pieces": [{}]}}"#, joined(count, |n| format!(r#"{{"button": "x", "id": "{first}{n}"}}"#)))]
}

fn old_rows(count: usize) -> Vec<String> {
    vec![r##"{"parts": [], "colour": "#ffffff"}"##.to_owned(); count]
}

/// Some parts, whose ids begin with this text.
type Makes = Box<dyn Fn(&str) -> Vec<String>>;

#[test]
fn the_limits_count_all_three_together() -> Result<(), String> {
    // What is counted, a fifth of what is allowed (whose second and third fifths stand twice), and the least more of it
    let limits: [(&str, Makes, Vec<String>); 6] = [
        ("1,500 panel entries", Box::new(|_| notices(300, 0)), notices(1, 0)),
        ("4,000 chart points", Box::new(|_| chart(800)), chart(1)),
        ("20,000 letters", Box::new(|_| notices(8, 500)), notices(1, 1)),
        ("200 ids", Box::new(|first| chips(first, 40)), chips("more", 1)),
        ("30 buttons in rows", Box::new(|first| buttons(first, 6)), buttons("more", 1)),
        ("2,000 shapes and pieces of today's rows together", Box::new(|_| old_rows(400)), old_rows(1)),
    ];
    for (what, fifth, more) in limits {
        let lists = [fifth("a"), [fifth("b"), fifth("c")].concat(), [fifth("d"), fifth("e")].concat()];
        let [panel, web, card] = &lists;
        of([panel, web, card]).map_err(|why| format!("{what}: {why}"))?;
        for place in 0..3 {
            let mut lists = lists.clone();
            lists.iter_mut().skip(place).take(1).for_each(|list| list.extend(more.clone()));
            let [panel, web, card] = &lists;
            assert_eq!(of([panel, web, card]).err(), Some(format!("too much to draw: more than {what}")), "in list {place}");
        }
    }
    Ok(())
}

/// An entry of `explains` counts as many entries as it tells, and one that tells nothing counts one.
#[test]
fn an_explanation_that_tells_nothing_counts_too() -> Result<(), String> {
    let explained = |empty: usize, told: usize| {
        let all = [vec![r#"{"at": 0, "of": []}"#; empty], vec![r#"{"at": 0, "of": [["shop", "price", "unread"]]}"#; told]].concat().join(",");
        Drawing::of(&Json::parse(&format!(r#"{{"type": "draw", "shapes": [], "panel": [{{"type": "notice", "text": "x"}}], "explains": [{all}], "data": null}}"#))?, &[])
    };
    explained(1499, 0)?;
    explained(1000, 499)?;
    for (empty, told) in [(1500, 0), (1000, 500)] {
        assert_eq!(explained(empty, told).err().as_deref(), Some("too much to draw: more than 1,500 panel entries"), "{empty} and {told}");
    }
    Ok(())
}

/// Rows without a type go to the overlay as parts, and it counts each with its pieces. Those for web pages it never gets.
#[test]
fn old_rows_of_the_panel_count_as_the_parts_that_they_become() -> Result<(), String> {
    of([&old_rows(1500), &old_rows(400), &old_rows(100)])?;
    assert_eq!(of([&old_rows(1501), &[], &[]]).err().as_deref(), Some("too much to draw: more than 1,500 panel entries"));
    of([&[old_rows(1000), notices(500, 0)].concat(), &old_rows(1000), &[]])?;
    assert!(of([&[old_rows(1000), notices(501, 0)].concat(), &[], &[]]).is_err());
    of([&[], &old_rows(2000), &[]])?;
    Ok(())
}

#[test]
fn the_items_of_all_three_are_gathered() -> Result<(), String> {
    let table = |item: &str| vec![format!(r#"{{"type": "table", "columns": ["Item"], "rows": [{{"cells": [{{"text": "x", "item": {item}}}]}}]}}"#)];
    let drawing = of([&table("2000000"), &table("\"Blue Potion\""), &table("2000001")])?;
    assert_eq!(drawing.items.into_iter().collect::<Vec<_>>(), [2000000, 2000001, 2000003]);
    Ok(())
}

/// A drawing with an outline that follows a row, a line that follows a description, and a label that follows nothing.
const FOLLOWING: &str = r#"{"type": "draw", "panel": [], "shapes": [
    {"shape": "outline", "x": 10, "y": 20.5, "width": 3, "height": 4, "when": {"deals": true}, "follows": {"panel": "player_shop", "row": 2, "read_at": 812.4}},
    {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "tone": "good", "follows": {"panel": "descriptions", "read_at": 812.4}},
    {"shape": "label", "x": 5, "y": 6, "text": "here"}]}"#;

fn deals() -> Vec<Group> {
    vec![Group { name: "deals".to_owned(), description: "Deals".to_owned(), shown: true }]
}

#[test]
fn what_cannot_be_followed_is_refused_with_its_place() -> Result<(), String> {
    assert_eq!(Drawing::of(&Json::parse(FOLLOWING)?, &deals())?.shapes.len(), 3);
    for (right, wrong, why) in [
        (r#""panel": "descriptions""#, r#""panel": "inventory""#, "a panel that no shape can follow"),
        (r#""row": 2"#, r#""row": -1"#, "row is not a whole number from 0"),
        (r#""row": 2"#, r#""row": 2, "seller": "Somebody""#, "a field LeafPeek does not know"),
    ] {
        let refused = Drawing::of(&Json::parse(&FOLLOWING.replace(right, wrong))?, &deals()).err().unwrap_or_default();
        assert!(refused.starts_with("shape ") && refused.contains(why) && !refused.contains("Somebody"), "{refused}");
    }
    Ok(())
}

#[test]
fn a_shape_is_moved_or_hidden_and_no_display_is_told_what_it_follows() -> Result<(), String> {
    let drawing = Drawing::of(&Json::parse(FOLLOWING)?, &deals())?;
    let row = Follows::Row { row: 2, read_at: 812.4 };
    let shown = |of: &dyn Fn(&Follows) -> Option<(i64, i64)>| -> String { drawing.in_place(of, |_| true).get("shapes").map(Json::written).unwrap_or_default() };
    let label = r#"{"shape": "label", "x": 5, "y": 6, "text": "here"}"#;
    assert_eq!(
        shown(&|follows| Some(if *follows == row { (3, -40) } else { (0, 7) })),
        format!(
            r#"[{{"shape": "outline", "x": 13, "y": -19.5, "width": 3, "height": 4, "when": {{"deals": true}}}}, {{"shape": "line", "x1": 1, "y1": 9, "x2": 3, "y2": 11, "tone": "good"}}, {label}]"#
        )
    );
    assert_eq!(shown(&|_| None), format!("[{label}]"));
    // One that would stand beyond the farthest place is left out alone: the outline begins at 10, 20.5 and the line at 1, 2
    let outline = |by| shown(&|follows| (*follows == row).then_some(by)).contains("outline");
    assert_eq!([(19_990, 0), (19_991, 0), (0, 19_979), (0, 19_980), (-20_010, 0), (-20_011, 0), (i64::MAX, 0)].map(outline), [true, false, true, false, true, false, false]);
    assert!(shown(&|_| Some((19_998, 0))).ends_with(&format!("{label}]")));
    // In its old place each is as it was drawn, to the letter
    let here = shown(&|_| Some((0, 0)));
    let plain =
        FOLLOWING.replace(r#", "follows": {"panel": "player_shop", "row": 2, "read_at": 812.4}"#, "").replace(r#", "follows": {"panel": "descriptions", "read_at": 812.4}"#, "");
    assert_eq!(here, Drawing::of(&Json::parse(&plain)?, &deals())?.to_json().get("shapes").map(Json::written).unwrap_or_default());
    Ok(())
}

#[test]
fn a_report_stands_beside_the_data_and_no_display_gets_it() -> Result<(), String> {
    let of = |fields: &str| Drawing::of(&Json::parse(&format!(r#"{{"type": "draw", "shapes": [], "panel": [], {fields}}}"#))?, &[]);
    let beside = of(r#""data": {"kills": 1}, "report": {"code": "a"}"#)?;
    assert_eq!((beside.report.written(), beside.data.written()), (r#"{"code": "a"}"#.to_owned(), r#"{"kills": 1}"#.to_owned()));
    assert!(!beside.to_json().written().contains("code"), "{}", beside.to_json().written());
    // The plugins in Rust have it in their data. Where both are there, the one beside counts
    assert_eq!(of(r#""data": {"report": 5}"#)?.report, Json::Whole(5));
    assert_eq!(of(r#""data": {"report": 5}, "report": 6"#)?.report, Json::Whole(6));
    for none in [r#""data": null"#, r#""data": null, "report": null"#, r#""data": [1]"#, r#""data": {"report": 5}, "report": null"#] {
        assert!(of(none)?.report.is_null(), "{none}");
    }
    assert_eq!(of(&format!(r#""data": null, "report": "{}""#, "x".repeat(300_000))).err().as_deref(), Some("too large a report"));
    Ok(())
}
