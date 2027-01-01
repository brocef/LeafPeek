//! What the Debugger is told in each run of its book of pictures between two looks.

use std::path::Path;

use types::{Json, Object};

use super::made::{Picture, description, inventory, player_shop};
use super::{Run, is_state, older};

pub fn all(top: &Path) -> Result<Vec<Run>, String> {
    let mut found = of_the_older_book(top)?;
    found.extend(lacking()?);
    found.extend(of_the_tests());
    found.push(the_scene(top)?);
    Ok(found)
}

/// A state as the message for a plugin that gets every picture.
fn as_now(state: &Json, look: bool) -> Json {
    let fields = state.object().into_iter().flat_map(Object::iter);
    let mut now: Object = fields.map(|(name, value)| (name, if name == "type" { "now".into() } else { value.clone() })).collect();
    now.set("look", look);
    now.into()
}

/// Each state as a picture between and then as a look. A run's first state is a look alone, since nothing is drawn before one.
fn of_the_older_book(top: &Path) -> Result<Vec<Run>, String> {
    let mut found: Vec<Run> = Vec::new();
    for (name, message) in older(top)? {
        if found.last().is_none_or(|run| run.name != name) {
            found.push(Run { name, messages: Vec::new() });
        }
        let Some(run) = found.last_mut() else { continue };
        if !is_state(&message) {
            run.messages.push(message);
            continue;
        }
        if run.messages.iter().any(is_state) {
            run.messages.push(as_now(&message, false));
        }
        run.messages.push(as_now(&message, true));
    }
    Ok(found)
}

/// The message with these values as they were read at that time, and not in this picture.
fn not_read(message: &Json, names: &[&str], read_at: f64) -> Json {
    let mut message = message.object().cloned().unwrap_or_default();
    if let Some(Json::Object(values)) = message.get_mut("values") {
        for name in names {
            if let Some(Json::Object(value)) = values.get_mut(name) {
                value.set("read_at", read_at);
                value.set("visible", false);
            }
        }
    }
    message.into()
}

/// A look reads something, a picture between reads it anew, and the next look does not read it. Until a second after the first look the newer one is shown.
fn lacking() -> Result<Vec<Run>, String> {
    let exp = |exp: i64, percent: f64| {
        let mut picture = Picture::default();
        picture.values.set("exp", exp);
        picture.values.set("exp_percent", percent);
        picture.moved("exp_text", 300)
    };
    // In a list the newer one has the item in another place. It is not shown after the look: a list that no look reads is one of marks, and those go by looks
    let items = |slots: &[&str]| Picture::default().with("inventory", &inventory(slots));
    let npc = |top: i64| {
        let row = format!(r#"{{"name": "Leaf", "price": 11, "count": null, "id": null, "place": [4, {top}, 199, 36]}}"#);
        Picture::default().with("shop", &format!(r#"{{"stock": [{row}], "own": [], "own_tab": null, "buy_back": false, "mesos": null, "covered": [null]}}"#))
    };
    let player = |rows: &[&str]| Picture::default().with("player_shop", &player_shop(rows, 0));
    let cases: [(&str, &[&str], Picture, Picture); 5] = [
        ("the health", &["hp", "hp_max"], Picture::default().hp(800, ""), Picture::default().hp(500, "")),
        ("the EXP", &["exp", "exp_percent"], exp(1200, 12.0), exp(1350, 13.5)),
        ("an item in the inventory", &["inventory"], items(&["Leaf", ""]), items(&["", "Leaf"])),
        ("a row of an NPC's shop", &["shop"], npc(126), npc(166)),
        ("a row of a player's shop", &["player_shop"], player(&["Opal"]), player(&["Opal", "Leaf"])),
    ];
    let mut found = Vec::new();
    for (what, names, then, newer) in cases {
        for (when, late) in [("within the second", false), ("after it", true)] {
            let mut messages = vec![then.message(100.0, Some(true)), newer.message(100.25, Some(false))];
            let mut read_at = 100.25;
            if late {
                // The pictures between go on reading it, which does not begin the second anew
                messages.push(not_read(&then.message(100.5, Some(true)), names, 100.0));
                messages.push(newer.message(100.75, Some(false)));
                read_at = 100.75;
            }
            let time = if late { 101.25 } else { 100.5 };
            messages.push(not_read(&then.message(time, Some(true)), names, 100.0));
            // What is shown right after the look: as the engine has it, the newer one until its second ended
            let shown = if late { not_read(&then.message(time, Some(false)), names, 100.0) } else { not_read(&newer.message(time, Some(false)), names, read_at) };
            messages.push(shown);
            found.push(Run { name: format!("a look lacks {what}, {when}"), messages });
        }
    }
    Ok(found)
}

/// A run with a picture every 0.1 seconds, as the tests have it.
struct Told {
    time: f64,
    run: Run,
}

impl Told {
    fn new(name: &str) -> Self {
        Self { time: 100.0, run: Run { name: name.to_owned(), messages: Vec::new() } }
    }

    fn send(&mut self, picture: &Picture, look: bool) {
        self.time += 0.1;
        self.run.messages.push(picture.message(self.time, Some(look)));
    }

    fn look(&mut self, picture: &Picture) {
        self.send(picture, true);
    }

    fn between(&mut self, picture: &Picture) {
        self.send(picture, false);
    }
}

/// A run of these pictures, each a look or not.
fn told(name: &str, pictures: &[(&Picture, bool)]) -> Run {
    let mut told = Told::new(name);
    pictures.iter().for_each(|(picture, look)| told.send(picture, *look));
    told.run
}

/// The runs of the tests in `rust/debugger/tests/pictures_between.rs`, with their names, and then of those in `rust/dev/tests/pace.rs`.
fn of_the_tests() -> Vec<Run> {
    let empty = Picture::default;
    let mut found = Vec::new();

    let picture = empty().with("inventory", &inventory(&["Leaf", "?", ""])).with("player_shop", &player_shop(&["Opal", "?"], 0)).hp(500, "").unread_row(2);
    for (name, look) in [("a_look_is_drawn_as_a_state_is, looks", Some(true)), ("a_look_is_drawn_as_a_state_is, states", None)] {
        found.push(Run { name: name.to_owned(), messages: [1.0, 2.0].map(|time| picture.message(time, look)).into() });
    }

    let before = empty().with("inventory", &inventory(&["Leaf", ""])).with("descriptions", &description("Leaf", 10)).hp(800, "");
    let after = empty().with("inventory", &inventory(&["", "Leaf"])).with("descriptions", &description("Leaf", 50)).hp(500, "").moved("inventory", 130);
    found.push(told("outlines_and_labels_follow_a_picture_between_and_the_panel_does_not", &[(&before, true), (&after, false), (&after, true)]));

    let mut run = Told::new("an_event_is_listed_with_the_next_picture_and_its_age_goes_on");
    let picture = empty().hp(800, "");
    run.look(&picture);
    let event = Object::new().with("kind", "level_up").with("stint", 1).with("time", run.time).with("sequence", 1).with("data", Object::new().with("level", 41));
    run.run.messages.push(Object::new().with("type", "event").with("event", event).into());
    run.between(&picture);
    run.time += 3.0;
    run.between(&picture);
    run.time += 2.0;
    run.look(&picture);
    found.push(run.run);

    let (closed, open) = (empty().hp(800, ""), empty().hp(800, "").with("inventory", &inventory(&["Leaf", "?"])));
    found.push(told(
        "a_window_that_opens_or_closes_between_two_looks_is_drawn_or_gone_at_once",
        &[(&closed, true), (&open, false), (&open, true), (&closed, false), (&closed, true)],
    ));

    let slots = |name| empty().with("inventory", &inventory(&["Leaf", name]));
    let rows = |name| empty().with("player_shop", &player_shop(&["Opal", name], 0));
    let pairs = [(slots("Red Potion"), slots("?")), (rows("Garnet"), rows("?").unread_row(2)), (empty().hp(500, ""), empty().hp(500, "covered"))];
    for (number, (reads, does_not)) in (1..).zip(&pairs) {
        for (which, look, between) in [("looks read it", reads, does_not), ("pictures between read it", does_not, reads)] {
            let turns: Vec<_> = (0..10).flat_map(|_| [(look, true), (between, false)]).collect();
            found.push(told(&format!("a_part_that_reads_in_every_other_picture_changes_its_mark_with_looks_alone {number}, {which}"), &turns));
        }
    }

    let hp = |reason: &str, read_at: f64| Picture { hp_read_at: Some(read_at), ..empty().hp(500, reason) };
    let mut run = Told::new("a_label_s_colour_goes_by_looks_where_the_area_and_the_value_say_different_things");
    for _ in 0..5 {
        run.look(&hp("covered", 90.0));
        run.between(&hp("covered", run.time + 0.1));
        run.look(&hp("", 90.0));
        run.between(&hp("", run.time + 0.1));
        run.look(&empty().hp(500, ""));
        run.between(&hp("", run.time));
    }
    found.push(run.run);

    found.extend(a_look_and_what_is_shown_after_it());
    found.extend(a_row_is_sold_under_the_mouse());

    let shop =
        |stock: &str, buy_back: &str| empty().with("shop", &format!(r#"{{"stock": [{stock}], "own": [], "own_tab": null, "buy_back": {buy_back}, "mesos": null, "covered": []}}"#));
    let (read, unread) = (shop(r#"{"name": "Leaf", "price": 11, "count": null, "id": null, "place": [4, 126, 199, 36]}"#, "false"), shop("null", "null"));
    found.push(told("a_shop_s_rows_keep_their_outlines_while_none_reads_in_a_picture_between", &[(&read, true), (&unread, false), (&unread, true)]));

    let (look, page) = (empty().with("inventory", &inventory(&["Leaf", "?"])), |names: &[&str], position| empty().with("player_shop", &player_shop(names, position)));
    let (first, next) = (page(&["A", "B", "C", "D", "E", "F"], 0), page(&["G", "H", "I", "J", "K", "L"], 90));
    let covered = page(&["A", "?", "C", "D", "E", "F"], 0).unread_row(2);
    let moved = look.clone().moved("inventory", 120);
    found.push(told(
        "a_mark_goes_with_its_window_and_away_where_another_row_stands",
        &[(&look, true), (&moved, false), (&first, true), (&covered, true), (&first, false), (&next, false)],
    ));

    let first = empty().with("player_shop", &player_shop(&["A", "B", "C"], 0)).with("inventory", &inventory(&["Leaf", "Red Potion"]));
    let covered = empty().with("player_shop", &player_shop(&["A", "?", "C"], 0)).unread_row(2).with("inventory", &inventory(&["Leaf", "?"]));
    let other_shop = player_shop(&["X", "Y", "Z"], 0).replace("Somebody", "Another").replace("Wares", "Other wares");
    let wrong = [empty(), empty().with("player_shop", &other_shop).with("inventory", &inventory(&["Opal", "Opal"])), empty().hp(1, "covered")];
    let looks = [&first, &covered, &covered, &covered];
    let of_leafpeek = "a_wrong_picture_between_leaves_what_is_remembered_and_the_panel_as_they_were";
    let with_wrong: Vec<_> = looks.iter().flat_map(|look| std::iter::once((*look, true)).chain(wrong.iter().map(|picture| (picture, false)))).collect();
    found.push(told(&format!("{of_leafpeek}, looks alone"), &looks.map(|look| (look, true))));
    found.push(told(of_leafpeek, &with_wrong));

    found.push(told("nothing_is_drawn_before_the_first_look", &[(&empty().hp(5, ""), false)]));
    found.extend(of_pace());
    found
}

/// The mouse covers the second row of a shop and those below it, and the description that is open there names an item. Where it is another known one than the row's, the row was sold and
/// those below moved up, so nothing of them is drawn any more.
fn a_row_is_sold_under_the_mouse() -> Vec<Run> {
    let shop = |rows: &[&str]| Picture::default().with("player_shop", &player_shop(rows, 0));
    let read = shop(&["Red Potion", "Blue Potion", "White Potion", "Orange Potion"]);
    let under = |item: &str| {
        // So that the mouse is over the second row: `helpers::hovered_points`
        let described = description(item, 10).replace("[10, 0,", "[10, 252,");
        let numbers = format!(
            r#"[{{"stats": null, "enhancements": null, "type": null, "name": "{item}", "improved": 0, "gender": null, "place": [10, 252, 60, 14], "at_edge": false, "mouse": null}}]"#
        );
        let mut covered = shop(&["Red Potion", "?", "?", "?"])
            .unread_row(2)
            .unread_row(3)
            .unread_row(4)
            .with("descriptions", &described)
            .moved("descriptions", 600)
            .with("equipment_numbers", &numbers);
        covered.areas.remove("equipment_numbers"); // it has none of its own
        covered
    };
    let of = |(what, item): (&str, &str)| {
        let covered = under(item);
        told(&format!("a covered row, and the description names {what}"), &[(&read, true), (&covered, false), (&covered, true), (&covered, false), (&covered, true), (&read, true)])
    };
    [("another item", "White Potion"), ("the row's item", "Blue Potion"), ("what no item is called", "Whxte Potion")].map(of).into()
}

fn a_look_and_what_is_shown_after_it() -> [Run; 2] {
    let windows = || {
        let shop = player_shop(&["Opal", "?", "Leaf"], 0);
        Picture::default().with("inventory", &inventory(&["Leaf", "?", ""])).with("player_shop", &shop).unread_row(2).with("descriptions", &description("Leaf", 10))
    };
    let name = "a_look_and_what_is_shown_after_it_are_drawn_the_same";
    let (mut run, mut alone) = (Told::new(name), Told::new(&format!("{name}, the looks alone")));
    run.look(&windows().hp(800, ""));
    alone.look(&windows().hp(800, ""));
    let (first, read_at) = (run.time, run.time + 0.1);
    run.between(&windows().hp(500, ""));
    for number in 1..=12 {
        let time = read_at + 0.1 * f64::from(number);
        let look = Picture { hp_read_at: Some(first), ..windows().hp(800, "covered") };
        let shown = if time - first < 1.0 { Picture { hp_read_at: Some(read_at), ..windows().hp(500, "covered") } } else { look.clone() };
        run.run.messages.extend([look.message(time, Some(true)), shown.message(time, Some(false))]);
        alone.run.messages.push(look.message(time, Some(true)));
    }
    [run.run, alone.run]
}

/// The same kinds of pictures as the two tests have that look at the Debugger: a shop's window that moves, and its list that is scrolled by a row; and a look that misses the health.
fn of_pace() -> [Run; 2] {
    const ITEMS: [&str; 6] = ["Red Potion", "Blue Potion", "Leaf", "Tree Branch", "White Potion", "Orange Potion"];
    let list = |first: usize| Picture::default().with("player_shop", &player_shop(ITEMS.get(first..first + 5).unwrap_or_default(), first as i64 * 50));
    let (top, lower) = (list(0), list(1));
    let mut moved = top.clone().moved("player_shop", 517);
    if let Some(Json::Object(area)) = moved.areas.get_mut("player_shop") {
        area.set("y", 130);
    }
    let mut pictures = vec![(&top, true); 6];
    pictures.extend([(&moved, false), (&lower, false), (&lower, false)]);
    let goes = told("between_two_looks_the_labels_and_the_debugger_s_outlines_go_with_the_window_and_the_list", &pictures);

    let health = |hp: i64, read_at: f64, reason: &str| Picture { hp_read_at: Some(read_at), ..Picture::default().hp(hp, reason) };
    let (read, newer) = (health(800, 1000.0, ""), health(500, 1000.1, ""));
    let (missed, over) = (health(800, 1000.0, "covered"), health(500, 1000.1, "covered"));
    let whole = |picture: &Picture| Picture { hp_read_at: None, ..picture.clone() };
    let messages = vec![whole(&read).message(1000.0, Some(true)), newer.message(1000.1, Some(false)), missed.message(1000.2, Some(true)), over.message(1000.2, Some(false))];
    [goes, Run { name: "a_look_that_misses_a_number_does_not_bring_the_older_one_back_in_the_debugger_for_a_moment".to_owned(), messages }]
}

/// The Debugger's scene in the book of hidden groups.
fn the_scene(top: &Path) -> Result<Run, String> {
    let text = crate::gzip::text(&top.join("rust/books/hidden.jsonl.gz"))?;
    for line in text.lines().skip(1) {
        let scene = Json::parse(line)?;
        if scene.get("plugin").and_then(Json::text) != Some("debugger") {
            continue;
        }
        let steps = scene.get("steps").and_then(Json::list).unwrap_or_default();
        let messages = steps.iter().filter_map(|step| step.get("message").cloned()).collect();
        return Ok(Run { name: format!("hidden groups: {}", scene.get("scene").and_then(Json::text).unwrap_or_default()), messages });
    }
    Err("hidden.jsonl.gz has no scene of the Debugger".to_owned())
}
