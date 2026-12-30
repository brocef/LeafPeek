//! Every element, field and word of `elements.json` has a case that the check accepts, and every field, limit and rule one that it refuses; and the check
//! keeps to what the description says of each field. The cases are `tests/ui_parts/valid.json` and `refused.json`, which the web library reads too.

#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod described;

use std::collections::BTreeSet;

use described::{Description, Step, at, read, text, under, with};
use leafpeek_types::ui::check::{At, Checked, Count, check_grouped, check_panel, check_shape};
use leafpeek_types::{Json, Object};

/// Step 2 of the item gives these to every plugin, and brings their cases.
const LATER: &str = "follows";

fn cases(file: &str) -> Vec<Json> {
    read(&format!("../../tests/ui_parts/{file}.json")).get("cases").and_then(Json::list).unwrap().to_vec()
}

fn message(case: &Json) -> &Json {
    case.get("message").unwrap()
}

/// What the message holds, or why the check refuses it. The limits of a whole drawing are the caller's.
fn counted(message: &Json, groups: &[&str]) -> Checked<Count> {
    let mut count = Count::default();
    for (number, shape) in (1..).zip(message.get("shapes").and_then(Json::list).unwrap_or_default()) {
        let place = At::top("shape", number);
        check_grouped(shape, &place, &mut count, Some(groups), |shape, count| check_shape(shape, &place, count))?;
    }
    check_panel(message.get("panel").unwrap_or(&Json::Null), &mut count, "panel", Some(groups), &|_| None)?;
    for (list, called) in [("web_panel", "web panel"), ("overview", "overview")] {
        if let Some(parts) = message.get(list).filter(|parts| !parts.is_null()) {
            check_panel(parts, &mut count, called, None, &|_| None)?;
        }
    }
    Ok(count)
}

fn passes(message: &Json) -> bool {
    counted(message, &[]).is_ok()
}

/// The limits of a whole drawing that this one is beyond.
fn beyond(description: &Description, count: &Count) -> Vec<&'static str> {
    let most = |name: &str| usize::try_from(description.element(&format!("limits.{name}")).get("is").and_then(Json::whole).unwrap()).unwrap();
    let all = [
        ("most_drawn", count.shapes + count.today),
        ("most_panel", count.entries),
        ("most_points", count.points),
        ("most_letters", count.letters),
        ("most_ids", count.ids),
        ("most_buttons", count.row_buttons),
    ];
    all.into_iter().filter(|(name, found)| *found > most(name)).map(|(name, _)| name).collect()
}

/// Each element, "element.field", and "element.field: word" that a message has.
fn held(description: &Description, message: &Json) -> BTreeSet<String> {
    let mut found = BTreeSet::new();
    for one in description.found_in(message) {
        let here = at(message, &one.path);
        for (name, field) in description.fields(&one.element) {
            let Some(value) = here.get(name) else { continue };
            found.insert(format!("{}.{name}", one.element));
            if let Some(word) = value.text().filter(|_| text(field, "holds") == "word") {
                found.insert(format!("{}.{name}: {word}", one.element));
                found.insert(format!("words.{}: {word}", text(field, "of")));
            }
        }
        found.insert(one.element);
    }
    found
}

/// What of the description these valid messages do not have. A word counts once for its list, wherever it stands.
fn without_a_valid_case(description: &Description, messages: &[&Json]) -> Vec<String> {
    let held: BTreeSet<String> = messages.iter().flat_map(|message| held(description, message)).collect();
    let mut wanted = Vec::new();
    for element in description.elements().into_iter().filter(|element| !element.contains(LATER)) {
        let fields: Vec<(&str, &Json)> = description.fields(&element).filter(|(name, _)| *name != LATER).collect();
        wanted.extend(fields.iter().map(|(name, _)| format!("{element}.{name}")));
        for list in fields.iter().filter(|(_, field)| text(field, "holds") == "word").map(|(_, field)| text(field, "of")) {
            wanted.extend(description.words(list).map(|word| format!("words.{list}: {word}")));
        }
        wanted.push(element);
    }
    wanted.sort();
    wanted.dedup();
    wanted.into_iter().filter(|one| !held.contains(one)).collect()
}

/// The fields whose own value is what is wrong with a refused message: with a good one, or with one where it is missing, the check accepts it.
fn faults(description: &Description, message: &Json) -> Vec<String> {
    if passes(message) {
        return Vec::new();
    }
    let mut found = Vec::new();
    for one in description.found_in(message) {
        let here = at(message, &one.path);
        for (name, field) in description.fields(&one.element) {
            if here.get(name).is_none() && field.get("needed").is_none() {
                continue; // it may be left out
            }
            let good = description.good(field);
            let mended = [Some(good), (text(field, "holds") == "list").then(|| Json::List(Vec::new()))];
            if mended.iter().flatten().any(|good| passes(&with(message, &under(&one.path, name), Some(good)))) {
                found.push(format!("{}.{name}", one.element));
            }
        }
    }
    found
}

/// What of the description this refused case breaks: fields, a limit of a whole drawing, or a rule, whose case has its name.
fn broken(description: &Description, case: &Json) -> BTreeSet<String> {
    match counted(message(case), &[]) {
        Err(_) => faults(description, message(case)).into_iter().chain([format!("rules.{}", text(case, "name"))]).collect(),
        Ok(count) => match beyond(description, &count)[..] {
            [one] => [format!("limits.{one}")].into(),
            _ => BTreeSet::new(),
        },
    }
}

/// What of the description none of these breaks.
fn without_a_refused_case<'a>(description: &Description, broken: impl Iterator<Item = &'a BTreeSet<String>>) -> Vec<String> {
    let broken: BTreeSet<&String> = broken.flatten().collect();
    let elements = description.elements().into_iter().filter(|element| !element.contains(LATER));
    let fields = elements.flat_map(|element| description.fields(&element).filter(|(name, _)| *name != LATER).map(|(name, _)| format!("{element}.{name}")).collect::<Vec<_>>());
    let drawn = ["most_drawn", "most_panel", "most_points", "most_letters", "most_ids", "most_buttons"].map(|name| format!("limits.{name}"));
    let rules = description.element("rules").object().unwrap().names().map(|name| format!("rules.{name}"));
    fields.chain(drawn).chain(rules).filter(|one| !broken.contains(one)).collect()
}

#[test]
fn every_element_field_and_word_has_a_case_that_is_accepted() {
    let (description, cases) = (Description::read(), cases("valid"));
    for case in &cases {
        assert_eq!(counted(message(case), &[]).err().map(|wrong| wrong.text), None, "{}", text(case, "name"));
    }
    assert_eq!(without_a_valid_case(&description, &cases.iter().map(message).collect::<Vec<_>>()), Vec::<String>::new(), "these have no case in tests/ui_parts/valid.json");
}

#[test]
fn every_field_limit_and_rule_has_a_case_that_is_refused() {
    let (description, cases) = (Description::read(), cases("refused"));
    assert_eq!(
        without_a_refused_case(&description, cases.iter().map(|case| broken(&description, case)).collect::<Vec<_>>().iter()),
        Vec::<String>::new(),
        "these have no case in tests/ui_parts/refused.json"
    );
}

#[test]
fn each_refusal_names_its_place_and_nothing_that_was_sent() {
    let (description, cases) = (Description::read(), cases("refused"));
    for case in &cases {
        let (name, place, marker) = (text(case, "name"), text(case, "place"), text(case, "marker"));
        match counted(message(case), &[]) {
            Err(wrong) if place.is_empty() => assert!(!wrong.text.contains(':') && !wrong.text.contains(marker), "{name}: {}", wrong.text),
            Err(wrong) => assert!(wrong.text.starts_with(&format!("{place}: ")) && (marker.is_empty() || !wrong.text.contains(marker)), "{name}: {}", wrong.text),
            Ok(count) => assert_eq!((place, beyond(&description, &count).len()), ("", 1), "{name} is accepted"),
        }
    }
}

/// So that a case that goes is missed: each thing that only one case has is named without it.
#[test]
fn a_case_that_is_taken_out_is_missed() {
    let description = Description::read();
    let valid = cases("valid");
    let of_each: Vec<BTreeSet<String>> = valid.iter().map(|case| held(&description, message(case))).collect();
    let mut alone = 0;
    for (number, own) in of_each.iter().enumerate() {
        let others: BTreeSet<&String> = of_each.iter().enumerate().filter(|(at, _)| *at != number).flat_map(|(_, held)| held).collect();
        let rest: Vec<&Json> = valid.iter().enumerate().filter(|(at, _)| *at != number).map(|(_, case)| message(case)).collect();
        let missed = without_a_valid_case(&description, &rest);
        let only: Vec<&String> = own.iter().filter(|one| !others.contains(one) && !(one.contains(": ") && one.starts_with(['p', 'o', 's']))).collect();
        assert!(only.iter().all(|one| missed.contains(one)), "{}: {only:?}, but {missed:?}", text(&valid[number], "name"));
        alone += only.len();
    }
    assert!(alone > 20, "{alone}");
    // Two cases can break one field in different ways, and then one of them can go without a word
    let refused = cases("refused");
    let of_each: Vec<BTreeSet<String>> = refused.iter().map(|case| broken(&description, case)).collect();
    let mut noticed = 0;
    for (number, case) in refused.iter().enumerate() {
        let missed = without_a_refused_case(&description, of_each.iter().enumerate().filter(|(at, _)| *at != number).map(|(_, broken)| broken));
        assert!(missed.iter().all(|one| of_each[number].contains(one)), "{}: {missed:?}", text(case, "name"));
        noticed += usize::from(!missed.is_empty());
    }
    assert!(noticed > 110, "{noticed} of {}", refused.len());
}

/// A value that this kind of field never holds, and those just inside and just beyond its limits.
fn edges(description: &Description, field: &Json) -> (Vec<Json>, Vec<Json>) {
    let (mut good, mut bad) = (Vec::new(), vec![Json::Object(leafpeek_types::Object::new().with("MARKER", 1))]);
    if field.get("or_null").is_none() {
        bad.push(Json::Null);
    } else {
        good.push(Json::Null);
    }
    let whole = |name: &str| description.limit(field, name).and_then(|limit| limit.whole());
    let letters = |count: i64| Json::Text("é".repeat(count.try_into().unwrap()));
    match text(field, "holds") {
        holds @ ("text" | "button text" | "id") => {
            let name = [("text", "longest_text"), ("button text", "longest_button"), ("id", "longest_id")].into_iter().find(|(kind, _)| *kind == holds).unwrap().1;
            let most = description.element(&format!("limits.{name}")).get("is").and_then(Json::whole).unwrap();
            good.push(letters(most));
            bad.extend([letters(most + 1), 7.into()]);
        }
        "number" | "whole" => {
            let biggest = description.element("limits.biggest").get("is").and_then(Json::whole).unwrap();
            for (name, one) in [("least", -1), ("most", 1)] {
                match whole(name) {
                    Some(limit) => {
                        good.push(limit.into());
                        bad.push(if limit.abs() < biggest { (limit + one).into() } else { Json::parse("9007199254740992").unwrap() });
                    }
                    None if text(field, "holds") == "number" && field.get("above").is_none() => {
                        good.push((one * biggest).into());
                        bad.push((one * (biggest + 1)).into());
                    }
                    None => {}
                }
            }
            if let Some(above) = field.get("above").and_then(Json::whole) {
                good.push((above as f64 + 0.001).into());
                bad.push(above.into());
            }
            bad.extend([true.into(), "7".into(), f64::INFINITY.into()]);
            if text(field, "holds") == "whole" {
                bad.push(1.5.into());
            }
        }
        "place" => {
            let farthest = description.element("limits.farthest").get("is").and_then(Json::whole).unwrap();
            let least = whole("least").unwrap_or(-farthest);
            good.extend([farthest.into(), least.into()]);
            bad.extend([(farthest + 1).into(), (least - 1).into(), true.into()]);
        }
        "word" => {
            good.extend(description.words(text(field, "of")).map(Json::from));
            bad.extend(["MARKER".into(), "".into()]);
        }
        "truth" => {
            good.extend([true.into(), false.into()]);
            bad.extend([0.into(), "true".into()]);
        }
        "colour" => {
            good.push("#aBcDeF".into());
            bad.extend(["#abcde".into(), "red".into(), "#abcdeg".into()]);
        }
        "list" => {
            bad.push("x".into());
            let of = |many: i64| {
                let one = description.good(field).list().unwrap()[0].clone();
                (0..many).map(|_| one.clone()).collect::<Json>()
            };
            if let Some(least) = whole("least") {
                good.push(of(least));
                bad.push(of(least - 1));
            }
            if let Some(most) = whole("most") {
                good.push(of(most));
                bad.push(of(most + 1));
            }
        }
        "numbers" => bad.extend([vec![Json::Whole(1)].into(), vec![Json::Whole(1); 3].into()]),
        "item" => {
            good.extend([1.into(), "x".into()]);
            bad.extend([0.into(), 1.5.into(), true.into()]);
        }
        _ => bad.push(7.into()),
    }
    (good, bad)
}

/// Fields that a rule binds to others, so that not every value inside their limits can stand in a case.
const BOUND: [&str; 2] = ["parts.chips.chosen", "parts.table.offset"];

#[test]
fn the_check_keeps_to_the_limits_that_the_description_gives_each_field() {
    let (description, cases) = (Description::read(), cases("valid"));
    let places: Vec<(&Json, described::Found)> = cases.iter().map(message).flat_map(|message| description.found_in(message).into_iter().map(move |one| (message, one))).collect();
    for element in description.elements().into_iter().filter(|element| !element.contains(LATER)) {
        let here: Vec<_> = places.iter().filter(|(_, one)| one.element == element).collect();
        for (name, field) in description.fields(&element).filter(|(name, _)| *name != LATER) {
            let holding: Vec<_> = here.iter().filter(|(message, one)| at(message, &one.path).get(name).is_some()).collect();
            let set = |(message, one): &(&Json, described::Found), value: &Json| passes(&with(message, &under(&one.path, name), Some(value)));
            let (good, bad) = edges(&description, field);
            for value in good.iter().filter(|_| !BOUND.contains(&format!("{element}.{name}").as_str())) {
                assert!(holding.iter().any(|place| set(place, value)), "{element}.{name}: {} is refused", value.written());
            }
            for value in bad {
                assert!(holding.iter().all(|place| !set(place, &value)), "{element}.{name}: {} is accepted", value.written());
            }
        }
        // A field that the description does not have, and one that it needs and that is not there
        for (message, one) in here {
            let whole = at(message, &one.path);
            if whole.object().is_some() {
                assert!(!passes(&with(message, &under(&one.path, "MARKER"), Some(&1.into()))), "{element} takes any field");
            }
            for (name, _) in description.fields(&element).filter(|(name, field)| field.get("needed").is_some() && whole.get(name).is_some()) {
                assert!(!passes(&with(message, &under(&one.path, name), None)), "{element} without its {name} is accepted");
            }
        }
    }
}

/// `when` needs the plugin's groups, which the shared cases do not have as long as Python reads them too. Once Python is gone these can move there.
#[test]
fn a_shape_and_a_part_at_the_top_can_stand_and_fall_with_a_group() {
    let description = Description::read();
    assert_eq!(description.element("at_the_top.fields").object().unwrap().names().collect::<Vec<_>>(), ["when"]);
    let least = |element: &str, when: &str| {
        let mut entry = description.least(element).object().unwrap().clone();
        entry.set("when", Json::parse(when).unwrap());
        let list = if element.starts_with("shapes") { "shapes" } else { "panel" };
        with(&Json::parse(r#"{"shapes": [], "panel": []}"#).unwrap(), &[Step::Key(list.to_owned())], Some(&vec![Json::from(entry)].into()))
    };
    for element in description.elements().into_iter().filter(|element| element.starts_with("parts.") || element.starts_with("shapes.")) {
        for when in [r#"{"prices": true}"#, r#"{"prices": false, "names": true}"#] {
            assert_eq!(counted(&least(&element, when), &["prices", "names"]).err(), None, "{element}");
        }
        for (when, why) in [("{}", "does not name a group"), ("7", "does not name a group"), (r#"{"MARKER": true}"#, "does not declare"), (r#"{"prices": 1}"#, "not true or false")]
        {
            let refused = counted(&least(&element, when), &["prices"]).unwrap_err().text;
            assert!(refused.contains(why) && !refused.contains("MARKER"), "{element}: {refused}");
        }
    }
    let inner = r#"{"shapes": [], "panel": [{"type": "section", "title": "s", "parts": [{"type": "notice", "text": "x", "when": {"prices": true}}]}]}"#;
    assert!(counted(&Json::parse(inner).unwrap(), &["prices"]).is_err(), "only at the top");
}

/// What a display draws of a message, once the core has checked it.
fn drawn(message: &Json) -> Option<String> {
    let mut count = Count::default();
    let shapes = message.get("shapes")?.list()?.iter().map(|shape| check_shape(shape, &At::NOWHERE, &mut count).map(Json::from)).collect::<Checked<Json>>().ok()?;
    let mut view = Object::new().with("shapes", shapes);
    for list in ["panel", "web_panel", "overview"] {
        if let Some(parts) = message.get(list).filter(|parts| !parts.is_null()) {
            view.set(list, check_panel(parts, &mut count, list, None, &|_| None).ok()?.into_iter().map(Json::from).collect::<Json>());
        }
    }
    Some(format!("{:?}", leafpeek_types::ui::read(&view.into(), &|_| None)))
}

/// `default` is what is drawn without the field: with it the drawing is the same.
#[test]
fn what_the_description_gives_for_a_missing_field_is_what_is_drawn_without_it() {
    let (description, cases) = (Description::read(), cases("valid"));
    let (mut wanted, mut compared) = (BTreeSet::new(), BTreeSet::new());
    for element in description.elements() {
        wanted.extend(description.fields(&element).filter(|(_, field)| field.get("default").is_some()).map(|(name, _)| format!("{element}.{name}")));
    }
    for case in &cases {
        let message = message(case);
        for one in description.found_in(message) {
            for (name, field) in description.fields(&one.element) {
                let (place, Some(default)) = (under(&one.path, name), field.get("default")) else { continue };
                // A rule can forbid the field here, as `decimals` without a `number`
                let (Some(without_it), Some(with_it)) = (drawn(&with(message, &place, None)), drawn(&with(message, &place, Some(default)))) else { continue };
                assert_eq!(with_it, without_it, "{}.{name} in {}", one.element, text(case, "name"));
                compared.insert(format!("{}.{name}", one.element));
            }
        }
    }
    assert_eq!(wanted.difference(&compared).collect::<Vec<_>>(), Vec::<&String>::new(), "no case shows these");
    assert!(compared.len() > 30, "{}", compared.len());
}
