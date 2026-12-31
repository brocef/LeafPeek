//! The overlay's check of a view keeps to every line of `view` in elements.json: with the least, with the most, and one step beyond each. The views are made
//! from the lines, so a new line has its cases without anybody writing them. Then the drawings: a refused one takes nothing from the others.

#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod described;

use described::{Description, Path, Step, at, read, text, under, with};
use leafpeek_types::ui::check::{Count, Drawn, MOST_ENTRIES_TOGETHER, MOST_LETTERS_TOGETHER, MOST_SHAPES_TOGETHER, Taken, check_panel, check_view};
use leafpeek_types::ui::read as read_as_drawn;
use leafpeek_types::{Json, Object};

/// A text that a refusal must never hold.
const MARKER: &str = "MARKER";

fn json(text: &str) -> Json {
    Json::parse(text).unwrap()
}

fn number(description: &Description, field: &Json, name: &str) -> Json {
    description.limit(field, name).unwrap_or(Json::Whole(0))
}

fn many(description: &Description, field: &Json, name: &str) -> usize {
    number(description, field, name).whole().unwrap().try_into().unwrap()
}

/// An object of a view with every field, each with something that it may hold. `number` makes its name another than that of the next.
fn whole(description: &Description, object: &str, number: usize) -> Json {
    let fields = description.fields(&format!("view.{object}"));
    fields.map(|(name, field)| (name, some(description, field, number))).collect::<Object>().into()
}

/// The same as a list in the fields' order.
fn in_order(description: &Description, object: &str) -> Json {
    whole(description, object, 0).object().unwrap().iter().map(|(_, value)| value.clone()).collect()
}

fn some(description: &Description, field: &Json, number: usize) -> Json {
    let of = text(field, "of");
    match text(field, "holds") {
        "number" | "whole" => description.limit(field, "least").unwrap(),
        "truth" => true.into(),
        "word" => description.words(of).next().unwrap().into(),
        "text" => "x".into(),
        "name" => format!("n{number}").into(),
        "object" => whole(description, of, 0),
        "in order" => in_order(description, of),
        "list" => vec![whole(description, of, 0)].into(),
        "lists by name" => Object::new().with("one", in_order(description, of)).into(),
        "places" => json("[[0]]"),
        "earlier" => json(r#"{"core": {"text_size": 1}, "n0": {"shown": false}}"#),
        other => panic!("a field of a view holds {other}, which this test does not know"),
    }
}

/// What a field takes at its least and its most, and what lies beyond or is of another kind.
fn edges(description: &Description, field: &Json) -> (Vec<Json>, Vec<Json>) {
    let of = text(field, "of");
    let (mut good, mut bad) = (Vec::new(), vec![Json::from(Object::new().with(MARKER, 1))]);
    if field.get("or_null").is_some() {
        good.push(Json::Null)
    } else {
        bad.push(Json::Null)
    }
    let letters = |count: usize| Json::from("é".repeat(count));
    match text(field, "holds") {
        holds @ ("number" | "whole") => {
            let (least, most) = (number(description, field, "least"), number(description, field, "most"));
            let step = if holds == "whole" { 1.0 } else { 0.001 };
            let moved = |from: &Json, by: f64| if holds == "whole" { Json::Whole(from.whole().unwrap() + by as i64) } else { Json::Fraction(from.number().unwrap() + by) };
            bad.extend([moved(&least, -step), moved(&most, step), true.into(), "1".into(), Json::Huge("9".repeat(400))]);
            if holds == "whole" {
                bad.push(1.5.into());
            }
            good.extend([least, most]);
        }
        "truth" => {
            good.extend([true.into(), false.into()]);
            bad.push(1.into());
        }
        "word" => {
            good.extend(description.words(of).map(Json::from));
            bad.extend([MARKER.into(), "".into()]);
        }
        "text" => {
            let (least, most) = (many(description, field, "least"), many(description, field, "most"));
            good.extend([letters(least), letters(most)]);
            bad.extend([letters(most + 1), 7.into(), Json::HalfLetter(vec![0xD800])]);
            if least > 0 {
                bad.push(letters(least - 1));
            }
        }
        "name" => {
            let most = many(description, &json(r#"{"most": "longest_name"}"#), "most");
            good.extend(["n".into(), "a-z_09".into(), "n".repeat(most).into()]);
            bad.extend(["".into(), "n".repeat(most + 1).into(), "../n".into(), MARKER.into(), "é".into(), "a b".into(), 7.into()]);
        }
        "object" => bad.extend([7.into(), json("[]")]),
        "in order" => {
            let one = in_order(description, of);
            let all = one.list().unwrap();
            bad.extend([all[1..].to_vec().into(), [all, all].concat().into(), 7.into()]);
            for ((name, inner), place) in description.fields(&format!("view.{of}")).zip(0..) {
                let (its_good, its_bad) = edges(description, inner);
                assert!(!name.is_empty());
                good.extend(its_good.iter().map(|value| with(&one, &[Step::At(place)], Some(value))));
                bad.extend(its_bad.iter().map(|value| with(&one, &[Step::At(place)], Some(value))));
            }
        }
        "list" => {
            let (least, most) = (many(description, field, "least"), many(description, field, "most"));
            let of_so_many = |count: usize| (0..count).map(|number| whole(description, of, number)).collect::<Json>();
            good.extend([of_so_many(least), of_so_many(most)]);
            bad.extend([of_so_many(most + 1), 7.into()]);
            assert_eq!(least, 0, "a list that may not be empty needs a case of its own");
        }
        "lists by name" => {
            let (least, most) = (many(description, field, "least"), many(description, field, "most"));
            let of_so_many = |count: usize| (0..count).map(|number| (format!("n{number}"), in_order(description, of))).collect::<Object>().into();
            good.extend([of_so_many(least), of_so_many(most)]);
            bad.extend([of_so_many(most + 1), json("[]")]);
            let longest = "n".repeat(many(description, &json(r#"{"most": "longest_name"}"#), "most"));
            let one = |name: &str| Json::from(Object::new().with(name, in_order(description, of)));
            good.push(one(&longest));
            bad.extend(["", MARKER, "a-b", &(longest + "n")].map(one));
            let (its_good, its_bad) = edges(description, &json(&format!(r#"{{"holds": "in order", "of": "{of}"}}"#)));
            good.extend(its_good.into_iter().map(|value| Object::new().with("one", value).into()));
            bad.extend(its_bad.into_iter().map(|value| Object::new().with("one", value).into()));
        }
        "places" => {
            let most = many(description, field, "most");
            let numbers = |count: usize| (0..count).map(|number| Json::Whole((number % 7) as i64)).collect::<Json>();
            good.extend([json("[]"), vec![Json::from(vec![Json::Whole(0), Json::Whole(most as i64)])].into(), vec![numbers(most)].into()]);
            bad.extend([
                json("[1]"),
                json("[[-1]]"),
                vec![Json::from(vec![Json::Whole(most as i64 + 1)])].into(),
                vec![numbers(most), numbers(1)].into(),
                json("[[1.5]]"),
                7.into(),
            ]);
        }
        "earlier" => bad.extend([7.into(), json("[]")]),
        other => panic!("a field of a view holds {other}, which this test does not know"),
    }
    (good, bad)
}

/// Each object of a view, and where it stands in the whole one.
fn places(description: &Description, object: &str, path: &Path, found: &mut Vec<(String, Path)>) {
    found.push((object.to_owned(), path.clone()));
    for (name, field) in description.fields(&format!("view.{object}")) {
        match text(field, "holds") {
            "object" => places(description, text(field, "of"), &under(path, name), found),
            "list" => places(description, text(field, "of"), &[under(path, name), vec![Step::At(0)]].concat(), found),
            "earlier" => found.push(("earlier_core".to_owned(), under(&under(path, name), "core"))),
            _ => {}
        }
    }
}

fn taken(view: &Json) -> Taken {
    check_view(view).unwrap_or_else(|wrong| panic!("{wrong}: {}", view.written().chars().take(300).collect::<String>()))
}

#[test]
fn every_line_keeps_to_its_least_and_its_most() {
    let description = Description::read();
    let view = whole(&description, "view", 0);
    let as_it_is = taken(&view).view;
    let mut objects = Vec::new();
    places(&description, "view", &Vec::new(), &mut objects);
    let (mut lines, all) = (0, description.element("view").object().unwrap().len());
    let in_order = ["picture", "area"]; // these stand in lists, and are tried with the field that holds them
    assert_eq!(objects.iter().map(|(object, _)| object).collect::<std::collections::BTreeSet<_>>().len() + in_order.len(), all, "{objects:?}");
    for (object, path) in &objects {
        for (name, field) in description.fields(&format!("view.{object}")) {
            lines += 1;
            let place = under(path, name);
            let (good, bad) = edges(&description, field);
            for value in &good {
                let found = taken(&with(&view, &place, Some(value))).view;
                if text(field, "holds") != "list" && text(field, "holds") != "name" {
                    assert_eq!(at(&found, &place), value, "{object}.{name}");
                } else if let Some(all) = value.list() {
                    assert_eq!(at(&found, &place).list().map(<[Json]>::len), Some(all.len()), "{object}.{name}");
                }
            }
            for value in &bad {
                let said = format!("{object}.{name}: {}", value.written().chars().take(80).collect::<String>());
                let sent = with(&view, &place, Some(value));
                let found = check_view(&sent);
                match text(field, "beyond") {
                    "refused" => {
                        let wrong = found.err().unwrap_or_else(|| panic!("{said} is taken")).text;
                        assert!(wrong.contains(name) && !wrong.contains(MARKER), "{said}: {wrong}");
                    }
                    beyond => {
                        let found = found.unwrap_or_else(|wrong| panic!("{said} refuses the view: {wrong}")).view;
                        let now = at(&found, &place);
                        let most = || many(&description, field, "most");
                        match (value, beyond) {
                            (Json::Text(text), "cut") if text.chars().count() > most() => assert_eq!(now.text().map(|now| now.chars().count()), Some(most()), "{said}"),
                            (Json::List(all), "first") if all.len() > most() => assert_eq!(now.list().map(<[Json]>::len), Some(most()), "{said}"),
                            // An object with nothing in it that is known
                            (Json::Object(_), _) if text(field, "holds") == "earlier" => assert_eq!(now, &Object::new().into(), "{said}"),
                            // What needs the field goes with it
                            _ if field.get("needed").is_some() => assert_eq!(at(&found, path), &Json::Null, "{said}"),
                            _ => assert_eq!(now, field.get("missing").unwrap_or(&Json::Null), "{said}"),
                        }
                    }
                }
            }
            // Without it
            let found = check_view(&with(&view, &place, None));
            match (field.get("needed").is_some(), text(field, "beyond")) {
                (true, "refused") => assert!(found.unwrap_err().text.contains(name), "{object}.{name}"),
                (true, _) => assert_eq!(at(&found.unwrap().view, path), &Json::Null, "{object}.{name}"),
                (false, _) if name == "from" => assert!(found.unwrap_err().text.contains("no from")),
                (false, _) => assert_eq!(at(&found.unwrap().view, &place), field.get("missing").unwrap_or(&Json::Null), "{object}.{name}"),
            }
        }
        // A key that is not listed is dropped unread
        let more = with(&view, &under(path, MARKER), Some(&json(r#"{"a": [1, "MARKER"]}"#)));
        assert_eq!(taken(&more).view, as_it_is, "{object}");
    }
    let in_all: usize = objects.iter().map(|(object, _)| description.fields(&format!("view.{object}")).count()).sum();
    assert!(lines == in_all && lines >= 40, "{lines} of {in_all}");
}

#[test]
fn a_view_of_0_4_0_says_neither_a_version_nor_where_its_plugins_come_from() {
    let old = taken(&json(r#"{"scale": 1, "plugins": [{"name": "a", "title": "A", "on": true}]}"#)).view;
    assert_eq!(at(&old, &[Step::Key("elements".to_owned())]), &Json::Whole(1));
    assert_eq!(text(&old.get("plugins").unwrap().list().unwrap()[0], "from"), "leafpeek");
    let refused = check_view(&json(r#"{"elements": 1, "scale": 1, "plugins": [{"name": "a", "title": "A", "on": true}]}"#)).unwrap_err();
    assert_eq!(refused.text, "plugin 1: no from");
}

#[test]
fn a_title_that_names_nobody_or_steers_the_writing_refuses_the_view() {
    let view = |title: &str, short: &str, group: &str| {
        let groups = vec![Json::from(Object::new().with("name", "g").with("description", group).with("shown", true))];
        let plugin = Object::new().with("name", "a").with("title", title).with("short_title", short).with("on", true).with("from", "file").with("groups", groups);
        check_view(&Object::new().with("elements", 1).with("scale", 1).with("plugins", vec![Json::from(plugin)]).into())
    };
    for wrong in ["  ", "\u{3164}", "a\nb", "\u{202e}kaePfaeL", "Leaf\u{200b}Peek"] {
        assert_eq!(view(wrong, "A", "").unwrap_err().text, "plugin 1: a title that nobody sees, or with a sign that steers the writing", "{wrong:?}");
        // The title stands in the place of such a short one
        let found = view("A", wrong, "").unwrap().view;
        assert_eq!(found.get("plugins").unwrap().list().unwrap()[0].get("short_title"), Some(&Json::Null), "{wrong:?}");
    }
    assert_eq!(view("A", "A", "the \u{202e}prices").unwrap_err().text, "plugin 1: a group's description with a sign that steers the writing");
    assert!(view("Zähler", "עוזר", "a shop's\u{a0}prices").is_ok());
}

#[test]
fn two_plugins_with_one_name_and_one_named_core_refuse_the_view() {
    let two = r#"{"scale": 1, "plugins": [{"name": "a", "title": "A", "on": true}, {"name": "a", "title": "B", "on": true}]}"#;
    assert_eq!(check_view(&json(two)).unwrap_err().text, "plugin 2: two plugins with one name");
    // The core's settings stand under its name in `earlier`, and those of the overlay's window in its file
    let core = r#"{"scale": 1, "earlier": {"core": {"shown": false}}, "plugins": [{"name": "core", "title": "A", "on": true}]}"#;
    assert_eq!(check_view(&json(core)).unwrap_err().text, "plugin 1: a plugin with the name of the core's own settings");
    for none in ["null", "[]", "7", "\"x\"", "{}"] {
        assert!(check_view(&json(none)).is_err(), "{none}");
    }
}

#[test]
fn what_was_chosen_earlier_is_for_listed_plugins_alone_and_has_an_end() {
    let most = 1000;
    let plugin = |name: &str| Object::new().with("name", name).with("title", "x").with("on", true);
    let choices = |count: usize| (0..count).map(|number| (format!("show_g{number}"), Json::Bool(false))).collect::<Object>();
    let longest = format!("show_{}", "g".repeat(40));
    let mixed = Object::new().with("shown", false).with(longest.as_str(), true).with(format!("{longest}g"), true).with("show_x", 1).with("other", true);
    let earlier = Object::new()
        .with("core", json(r#"{"text_size": 9, "capture_delay": 3, "other": 1}"#))
        .with("a", mixed)
        .with("b", choices(most + 5))
        .with("nobody", choices(1))
        .with("c", 7);
    let view = Object::new().with("scale", 1).with("plugins", ["a", "b", "c"].map(|name| Json::from(plugin(name))).to_vec()).with("earlier", earlier);
    let found = taken(&view.into()).view;
    let found = found.get("earlier").and_then(Json::object).unwrap();
    assert_eq!(found.names().collect::<Vec<_>>(), ["core", "a", "b"]);
    assert_eq!(found.get("core"), Some(&json(r#"{"capture_delay": 3}"#)));
    assert_eq!(found.get("a").and_then(Json::object).unwrap().names().collect::<Vec<_>>(), ["shown", longest.as_str()]);
    assert_eq!(found.get("b").and_then(Json::object).unwrap().len(), most - 2);
}

// ------------------------------------------------------------------------------------------------------------------------------------------------- drawings

const GOOD: &str = r#"{"panel": [{"type": "notice", "text": "good"}], "shapes": [{"shape": "label", "x": 1, "y": 2, "text": "good"}]}"#;

fn plugin(name: &str, drawing: &Json) -> Json {
    let mut found =
        json(r#"{"title": "x", "on": true, "from": "file", "groups": [{"name": "prices", "description": "", "shown": true}]}"#).object().unwrap().clone().with("name", name);
    for list in ["panel", "shapes"] {
        if let Some(value) = drawing.get(list) {
            found.set(list, value.clone());
        }
    }
    found.into()
}

fn view_of(drawings: &[&Json]) -> Json {
    let plugins: Json = drawings.iter().enumerate().map(|(number, drawing)| plugin(&format!("n{number}"), drawing)).collect();
    Object::new().with("elements", 1).with("scale", 1).with("plugins", plugins).into()
}

fn sizes(view: &Json) -> Vec<(usize, usize)> {
    let many = |plugin: &Json, list: &str| plugin.get(list).and_then(Json::list).unwrap().len();
    view.get("plugins").and_then(Json::list).unwrap().iter().map(|plugin| (many(plugin, "panel"), many(plugin, "shapes"))).collect()
}

/// A drawing beside two good ones: they are drawn, and what becomes of it is told.
fn beside_two(drawing: &Json) -> Drawn {
    let good = json(GOOD);
    let found = taken(&view_of(&[&good, drawing, &good]));
    let [Drawn::Taken, its, Drawn::Taken] = &found.drawings[..] else { panic!("{:?}", found.drawings) };
    let sizes = sizes(&found.view);
    assert_eq!((sizes[0], sizes[2]), ((1, 1), (1, 1)));
    if *its != Drawn::Taken {
        assert_eq!(sizes[1], (0, 0));
    }
    its.clone()
}

fn cases(file: &str) -> Vec<Json> {
    read(&format!("../../tests/ui_parts/{file}.json")).get("cases").and_then(Json::list).unwrap().to_vec()
}

#[test]
fn a_refused_drawing_takes_nothing_from_the_others() {
    let (mut refused, mut not_sent) = (0, 0);
    for case in cases("refused") {
        let (place, name) = (text(&case, "place"), text(&case, "name"));
        if place.starts_with("web panel") || place.starts_with("overview") || name.ends_with("web pages that are not a list") || name.starts_with("a card") {
            not_sent += 1; // the overlay never gets these parts
            continue;
        }
        match beside_two(case.get("message").unwrap()) {
            // A marker with half a letter in it reads as empty
            Drawn::Refused(wrong) => assert!(text(&case, "marker").is_empty() || !wrong.text.contains(text(&case, "marker")), "{name}: {wrong}"),
            // From a plugin it is refused, but the core gives this form to a row without a type whose colour is no tone's
            Drawn::Taken if name == "a typed row with a colour" => {}
            other => panic!("{name}: {other:?}"),
        }
        refused += 1;
    }
    assert!(refused > 170 && not_sent == 6, "{refused}, {not_sent}");
}

#[test]
fn what_the_core_makes_of_every_good_case_is_taken_as_it_is() {
    for case in cases("valid") {
        // The core puts a shape that follows something in its place, and takes the field out
        let mut made = case.get("view").unwrap().clone();
        for number in 0..made.get("shapes").and_then(Json::list).unwrap().len() {
            made = with(&made, &[Step::Key("shapes".to_owned()), Step::At(number), Step::Key("follows".to_owned())], None);
        }
        let made = &made;
        assert_eq!(beside_two(made), Drawn::Taken, "{}", text(&case, "name"));
        let found = taken(&view_of(&[made])).view;
        for list in ["panel", "shapes"] {
            assert_eq!(at(&found, &[Step::Key("plugins".to_owned()), Step::At(0), Step::Key(list.to_owned())]), made.get(list).unwrap(), "{}", text(&case, "name"));
        }
    }
}

#[test]
fn the_overlay_takes_only_the_new_forms() {
    let old = [
        r##"{"panel": [{"parts": [{"text": "MARKER"}], "colour": "#ffe060"}], "shapes": []}"##,
        r##"{"panel": [{"parts": [], "colour": "#ffe060"}], "shapes": []}"##,
        r##"{"panel": [{"type": "section", "title": "s", "parts": [{"type": "row", "pieces": [], "colour": "#123456"}]}], "shapes": []}"##,
        r##"{"panel": [{"type": "notice", "text": "s", "colour": "#123456"}], "shapes": []}"##,
        r#"{"panel": [{"type": "section", "title": "s", "parts": [{"parts": [{"text": "x"}], "colour": "MARKER"}]}], "shapes": []}"#,
        r##"{"panel": [{"type": "section", "title": "s", "parts": [{"parts": [{"text": "x", "MARKER": 1}], "colour": "#ffe060"}]}], "shapes": []}"##,
        r#"{"panel": [], "shapes": [{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4}]}"#,
        r#"{"panel": [], "shapes": [{"shape": "text", "x": 1, "y": 2, "text": "MARKER"}]}"#,
        r#"{"panel": [], "shapes": [{"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "follows": {"panel": "descriptions", "read_at": 1}}]}"#,
        r#"{"panel": [{"type": "row", "pieces": [], "colour": "MARKER"}], "shapes": []}"#,
        r##"{"panel": [{"type": "row", "pieces": [], "colour": "#123456", "tone": "good"}], "shapes": []}"##,
        r#"{"panel": "MARKER", "shapes": []}"#,
        r#"{"panel": [], "shapes": 7}"#,
    ];
    for drawing in old {
        let Drawn::Refused(wrong) = beside_two(&json(drawing)) else { panic!("{drawing} is taken") };
        assert!(!wrong.text.contains(MARKER), "{wrong}");
        let of_the_core = ["box", "text\", \"x", "follows"].iter().any(|form| drawing.contains(form));
        assert_eq!(wrong.text == "shape 1: a form that only the core takes", of_the_core, "{drawing}: {wrong}");
    }
    let hidden = r#"{"panel": [{"type": "notice", "text": "x", "when": {"prices": false}}], "shapes": []}"#;
    assert_eq!(beside_two(&json(hidden)), Drawn::Taken);
    assert_ne!(beside_two(&json(&hidden.replace("prices", "MARKER"))), Drawn::Taken);
}

/// The core moves what follows something and takes the field out. A page that leaves it in would have the shape stand still in a place that is wrong by now.
#[test]
fn a_shape_that_still_says_what_it_follows_is_refused() {
    let cases = read("../../tests/ui_parts/valid.json");
    let shapes = cases.get("cases").and_then(Json::list).unwrap().iter().flat_map(|case| case.get("message").unwrap().get("shapes").and_then(Json::list).unwrap());
    let mut kinds = Vec::new();
    for shape in shapes.filter(|shape| shape.get("follows").is_some()) {
        let drawing = |shape: &Json| Object::new().with("panel", Vec::<Json>::new()).with("shapes", vec![shape.clone()]).into();
        let Drawn::Refused(wrong) = beside_two(&drawing(shape)) else { panic!("{} is taken", shape.written()) };
        assert_eq!(wrong.text, "shape 1: a form that only the core takes");
        let kind = text(shape, "shape");
        let without = with(shape, &[Step::Key("follows".to_owned())], None);
        assert_eq!(beside_two(&drawing(&without)) == Drawn::Taken, !["box", "text"].contains(&kind), "{kind}");
        kinds.push(kind.to_owned());
    }
    assert_eq!(kinds, ["outline", "label", "line", "box", "text"]);
}

/// The core gives a row without a type its new form, in which it keeps a colour that is no tone's. A plugin may not send that form.
#[test]
fn a_row_keeps_the_colour_that_the_core_left_in_it() {
    let old = json(r##"{"parts": [{"text": "x"}], "colour": "#123456"}"##);
    let made = check_panel(&vec![old].into(), &mut Count::default(), "panel", None, &|_| None).unwrap();
    let drawing: Json = Object::new().with("panel", made.iter().cloned().map(Json::from).collect::<Json>()).with("shapes", Vec::<Json>::new()).into();
    assert_eq!(made[0].get("colour").and_then(Json::text), Some("#123456"));
    let found = taken(&view_of(&[&drawing]));
    assert_eq!(found.drawings, [Drawn::Taken]);
    let first = [Step::Key("plugins".to_owned()), Step::At(0), Step::Key("panel".to_owned()), Step::At(0)];
    assert_eq!(at(&found.view, &first).object(), Some(&made[0]));
    let again = check_panel(drawing.get("panel").unwrap(), &mut Count::default(), "panel", None, &|_| None);
    assert!(again.unwrap_err().text.contains("a colour on a row with a type"));
}

/// The core checks a row without a type inside another part, and sends it as it came. It costs its own place, and nothing else of the drawing.
#[test]
fn a_row_without_a_type_inside_another_part_is_one_line() {
    let row = r##"{"parts": [{"text": "x"}, {"button": "y", "id": "z"}], "colour": "#ffe060"}"##;
    let section = format!(r#"{{"panel": [{{"type": "section", "title": "s", "parts": [{row}, {{"type": "notice", "text": "beside it"}}]}}], "shapes": []}}"#);
    let table = format!(r#"{{"panel": [{{"type": "table", "columns": ["c"], "rows": [{{"cells": ["x"], "id": "r", "detail": [{row}]}}]}}], "shapes": []}}"#);
    for drawing in [section, table] {
        let found = taken(&view_of(&[&json(&drawing)]));
        assert_eq!(found.drawings, [Drawn::Taken]);
        let plugin = at(&found.view, &[Step::Key("plugins".to_owned()), Step::At(0)]);
        assert_eq!(plugin.get("panel"), json(&drawing).get("panel"));
        assert_eq!(format!("{:?}", read_as_drawn(plugin, &|_| None)).matches("Needs a newer LeafPeek").count(), 1);
    }
    // Its pieces count with the shapes, so that they are not without an end
    let many = |count: usize| {
        json(&format!(r##"{{"panel": [{{"type": "section", "title": "s", "parts": [{}]}}], "shapes": []}}"##, vec![r##"{"parts": [], "colour": "#ffe060"}"##; count].join(",")))
    };
    assert_eq!(taken(&view_of(&[&many(2000), &many(MOST_SHAPES_TOGETHER - 2000)])).drawings, [Drawn::Taken, Drawn::Taken]);
    assert_eq!(taken(&view_of(&[&many(2000), &many(MOST_SHAPES_TOGETHER - 1999)])).drawings, [Drawn::Taken, Drawn::TooMuch]);
}

/// One that is higher can have been made for the scale of a moment ago. It is drawn as high as may be, and the drawing stays.
#[test]
fn a_label_is_drawn_at_most_forty_times_as_high_as_the_scale() {
    let label = |size: &str| json(&format!(r#"{{"panel": [], "shapes": [{{"shape": "label", "x": 1, "y": 2, "text": "x", "size": {size}}}]}}"#));
    let place = ["plugins", "shapes", "size"].map(|name| Step::Key(name.to_owned()));
    let place = [place[0].clone(), Step::At(0), place[1].clone(), Step::At(0), place[2].clone()];
    let drawn = |scale: &str, size: &str| {
        let found = taken(&with(&view_of(&[&label(size)]), &[Step::Key("scale".to_owned())], Some(&json(scale))));
        (found.drawings[0] == Drawn::Taken).then(|| at(&found.view, &place).number().unwrap())
    };
    for (scale, size, wanted) in
        [("1", "4", 4.0), ("1", "40", 40.0), ("1", "40.01", 40.0), ("1", "20000", 40.0), ("2", "80", 80.0), ("2", "81", 80.0), ("0.25", "10", 10.0), ("0.25", "11", 10.0)]
    {
        assert_eq!(drawn(scale, size), Some(wanted), "{size} at {scale}");
    }
    assert_eq!([drawn("1", "3.99"), drawn("1", "20001")], [None, None]);
}

/// The other tests take the numbers from elements.json, so they would follow a wrong one. These are written by hand from section 4 of the spec of
/// "The overlay only draws what a fixed, checked description says".
#[test]
fn the_numbers_of_a_view_are_those_of_the_spec() {
    let description = Description::read();
    let of_a_view = [
        ("view.elements", 1.0, 1.0),
        ("view.scale", 0.25, 16.0),
        ("view.status_bar", -32_768.0, 32_768.0),
        ("view.minimap_right", -32_768.0, 32_768.0),
        ("view.minimap_bottom", -32_768.0, 32_768.0),
        ("view.areas", 0.0, 100.0),
        ("view.text_size", 0.6, 2.5),
        ("view.notices", 0.0, 50.0),
        ("view.now", 0.0, 50.0),
        ("view.plugins", 0.0, 50.0),
        ("picture.width", 1.0, 16_384.0),
        ("picture.height", 1.0, 16_384.0),
        ("area.left", -32_768.0, 32_768.0),
        ("area.top", -32_768.0, 32_768.0),
        ("area.width", 0.0, 32_768.0),
        ("area.height", 0.0, 32_768.0),
        ("reading.reason", 1.0, 40.0),
        ("reading.per_second", 0.0, 1000.0),
        ("notice.text", 0.0, 500.0),
        ("now.unread", 0.0, 50.0),
        ("unread.short", 0.0, 500.0),
        ("unread.do", 0.0, 500.0),
        ("unread.told_by", 0.0, 50.0),
        ("teller.at", 0.0, 1500.0),
        ("plugin.title", 1.0, 40.0),
        ("plugin.short_title", 1.0, 16.0),
        ("plugin.problem", 0.0, 500.0),
        ("plugin.groups", 0.0, 8.0),
        ("group.description", 0.0, 120.0),
        ("earlier_core.text_size", 0.6, 2.5),
        ("earlier_core.capture_delay", 0.0, 30.0),
    ];
    let mut found = Vec::new();
    for object in description.element("view").object().unwrap().names() {
        for (name, field) in description.fields(&format!("view.{object}")).filter(|(_, field)| field.get("least").or(field.get("most")).is_some()) {
            let end = |name: &str| description.limit(field, name).and_then(|limit| limit.number()).unwrap();
            found.push((format!("{object}.{name}"), end("least"), end("most")));
        }
    }
    assert_eq!(found, of_a_view.map(|(name, least, most)| (name.to_owned(), least, most)));
    let limits = [
        ("most_shapes_together", 3000),
        ("most_entries_together", 3000),
        ("most_letters_together", 40_000),
        ("longest_name", 40),
        ("most_choices", 1000),
        ("smallest_label", 4),
        ("largest_label", 40),
    ];
    for (name, is) in limits {
        assert_eq!(description.element(&format!("limits.{name}")).get("is"), Some(&Json::Whole(is)), "{name}");
    }
}

#[test]
fn the_plugins_are_drawn_in_their_order_as_long_as_they_fit_together() {
    let of = |entry: &str, count: usize| (0..count).map(|_| json(entry)).collect::<Json>();
    let drawing = |list: &str, all: Json| json(r#"{"panel": [], "shapes": []}"#).object().unwrap().clone().with(list, all).into();
    let shapes = |count| drawing("shapes", of(r#"{"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4}"#, count));
    let rows = |count| drawing("panel", of(r#"{"type": "row", "pieces": []}"#, count));
    let letters = |count: usize| {
        let notice = |letters: usize| Json::from(Object::new().with("type", "notice").with("text", "x".repeat(letters)));
        drawing("panel", (0..count.div_ceil(500)).map(|number| notice(500.min(count - number * 500))).collect::<Json>())
    };
    let (nothing, small) = (json(r#"{"panel": [], "shapes": []}"#), json(GOOD));
    for (most, one, two, over) in [
        (MOST_SHAPES_TOGETHER, shapes(2000), shapes(MOST_SHAPES_TOGETHER - 2000), shapes(MOST_SHAPES_TOGETHER - 1999)),
        (MOST_ENTRIES_TOGETHER, rows(1500), rows(MOST_ENTRIES_TOGETHER - 1500), rows(MOST_ENTRIES_TOGETHER - 1500)),
        (MOST_LETTERS_TOGETHER, letters(20_000), letters(MOST_LETTERS_TOGETHER - 20_000), letters(MOST_LETTERS_TOGETHER - 20_000)),
    ] {
        assert_eq!(taken(&view_of(&[&one, &two])).drawings, [Drawn::Taken, Drawn::Taken], "{most}");
        // The third is one too many, or the second is already, and what comes after it is not drawn either, though it would fit
        let found = taken(&view_of(&[&one, &nothing, &over, &two, &small, &nothing]));
        assert_eq!(found.drawings.iter().filter(|drawn| **drawn == Drawn::TooMuch).count(), if over == two { 2 } else { 3 }, "{most}: {:?}", found.drawings);
        assert_eq!((&found.drawings[0], &found.drawings[1], &found.drawings[4], &found.drawings[5]), (&Drawn::Taken, &Drawn::Taken, &Drawn::TooMuch, &Drawn::Taken), "{most}");
        assert_eq!(sizes(&found.view)[4], (0, 0));
    }
}

/// A view at every limit is checked in less than 50 ms. With `--release` and `-- timing_ --nocapture` it prints the time that stands in docs/plugins.md.
#[test]
fn timing_a_view_at_every_limit() {
    let description = Description::read();
    let mut view = whole(&description, "view", 0).object().unwrap().clone();
    for (name, field) in description.fields("view.view") {
        let (good, _) = edges(&description, field);
        if let Some(largest) = good.into_iter().max_by_key(|value| value.written().len()) {
            view.set(name, largest);
        }
    }
    view.set("scale", 1);
    // The room that is left of the 1 MB of a message goes to the longest lists of numbers
    let teller = Json::from(Object::new().with("plugin", "n0").with("at", vec![Json::from(vec![Json::Whole(1500); 1500])]));
    let unread = Json::from(Object::new().with("short", "x").with("told_by", vec![teller; 25]));
    view.set("now", vec![Json::from(Object::new().with("unread", vec![unread]))]);
    // Two plugins with 1,500 entries, 1,500 shapes and 20,000 letters each: the most of one, and of all together. A row and its
    // piece are two entries, and the name of a group counts among the letters.
    let row = |number: usize| format!(r#"{{"type": "row", "pieces": [{{"text": "{}"}}], "when": {{"n0": true}}}}"#, "é".repeat(if number < 500 { 9 } else { 8 }));
    let label = |number: usize| {
        format!(r#"{{"shape": "label", "x": {number}, "y": 2.5, "text": "{}", "tone": "good", "strength": 2, "style": "chip", "size": 12, "when": {{"n0": true}}}}"#, "é".repeat(6))
    };
    let list = |count: usize, of: &dyn Fn(usize) -> String| json(&format!("[{}]", (0..count).map(of).collect::<Vec<_>>().join(",")));
    let plugins: Json = view
        .get("plugins")
        .and_then(Json::list)
        .unwrap()
        .iter()
        .enumerate()
        .map(|(number, plugin)| {
            let mut plugin = plugin.object().unwrap().clone();
            if number < 2 {
                plugin.set("panel", list(MOST_ENTRIES_TOGETHER / 4, &row));
                plugin.set("shapes", list(MOST_SHAPES_TOGETHER / 2, &label));
            }
            Json::from(plugin)
        })
        .collect();
    let text = Json::from(view.with("plugins", plugins)).written();
    assert!((900_000..1_000_000).contains(&text.len()), "{}", text.len());
    let mut times = Vec::new();
    for _ in 0..50 {
        let sent = Json::parse_text_strictly(&text).unwrap();
        let start = std::time::Instant::now();
        let found = taken(&sent);
        times.push(start.elapsed());
        assert!(found.drawings.iter().all(|drawn| *drawn == Drawn::Taken), "{:?}", found.drawings);
    }
    times.sort();
    println!("{} bytes; the check: {:?} at best, {:?} in the middle, {:?} at worst", text.len(), times[0], times[25], times[49]);
    assert!(times[25] < std::time::Duration::from_millis(50), "{:?}", times[25]);
}
