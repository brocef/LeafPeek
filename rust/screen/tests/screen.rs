//! What the overlay's toolbar says of reading, and what a press on something that a plugin drew does, drawn as the program draws it.

#![allow(clippy::unwrap_used, clippy::panic)]

use std::cell::RefCell;
use std::collections::BTreeSet;
use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use around::given::{CoreLog, Line};
use leafpeek_screen::{Answer, Around, Opens, Screen, Tells};
use overlay::{Ask, NO_FPS, settings::OverlaySettings};
use system::place::Target;
use system::{Action, Button, Event, Shape, WindowAction};
use types::{Json, Object};

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

impl Opens for Nobody {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nothing opens here".to_owned())
    }

    fn open(&self, _: Target, _: Tells) {}
}

fn view(reading: &str) -> Json {
    Json::parse(&format!(r#"{{"picture": [1366, 768], "scale": 1, "plugins": []{reading}}}"#)).unwrap()
}

fn reads(state: &str, per_second: &str) -> Json {
    view(&format!(r#", "reading": {{"state": "{state}", "reason": null, "per_second": {per_second}}}"#))
}

/// A screen with nothing kept and nothing to open.
fn screen(send: impl Fn(Json) + 'static, clock: impl Fn() -> f64 + Send + Sync + 'static) -> Screen {
    let around = Around {
        send: Box::new(send),
        capture: None,
        opens: Box::new(Nobody),
        pixels: None,
        log: Arc::new(Nobody),
        clock: Arc::new(clock),
        time: Arc::new(|| 0.0),
        ahead: Box::new(|_| Some(0)),
    };
    Screen::new(around, OverlaySettings::unkept())
}

fn drawn(screen: &mut Screen, view: &Json) -> Vec<Shape> {
    let ask = Ask { measure: &|text, size, _, _| text.len() as f64 * size, pointer: &|| None };
    screen.shapes(view, &[], &ask).unwrap()
}

/// The text in the toolbar's handle, and the texts of the buttons beside it.
fn toolbar(screen: &mut Screen, view: &Json) -> (Option<String>, Vec<String>) {
    let shapes = drawn(screen, view);
    let buttons: Vec<&Button> = shapes.iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect();
    let (handles, others): (Vec<&Button>, Vec<&Button>) = buttons.into_iter().partition(|button| button.drag.is_some());
    assert_eq!(handles.len(), 1);
    let text = handles.iter().flat_map(|handle| &handle.drawn).find_map(|shape| if let Shape::Text(text) = shape { Some(text.text.clone()) } else { None });
    (text, others.iter().map(|button| button.text.clone()).collect())
}

#[test]
fn the_handle_says_how_many_pictures_a_second_are_read_open_and_hidden() {
    for (hidden, buttons) in [(false, &["Settings", "Hide"][..]), (true, &["Show"])] {
        let ticks = Arc::new(AtomicU64::new(0)); // tenths of a second
        let clock = ticks.clone();
        let mut screen = screen(|_| (), move || clock.load(Ordering::SeqCst) as f64 / 10.0);
        if hidden {
            screen.act(&Event::Pressed(Action::ToggleDrawings));
        }
        // Each a tenth of a second after the one before. A stop and a start show at once; another number waits until the one before stood for a second
        let steps = [
            (reads("reading", "4"), Some("4 FPS")),
            (reads("reading", "9"), Some("4 FPS")),
            (reads("no_picture", "null"), Some(NO_FPS)),
            (reads("reading", "0"), Some("<1 FPS")),
            (reads("waiting", "null"), Some(NO_FPS)),
            (reads("reading", "null"), Some(NO_FPS)),
            (view(""), None),
        ];
        for (step, (view, says)) in steps.iter().enumerate() {
            let (text, others) = toolbar(&mut screen, view);
            assert_eq!(
                (text.as_deref(), others.as_slice()),
                (*says, buttons.iter().map(|text| (*text).to_owned()).collect::<Vec<_>>().as_slice()),
                "step {step}, hidden: {hidden}"
            );
            ticks.fetch_add(1, Ordering::SeqCst);
        }
    }
}

/// What the host hands on of each drawing in `tests/ui_parts/valid.json`, where every element that a plugin can draw occurs (`rust/types/tests/every_element.rs`).
fn all_that_a_plugin_can_draw(name: &str) -> Vec<Json> {
    let cases = Json::parse(include_str!("../../../tests/ui_parts/valid.json")).unwrap();
    let of = |case: &Json| case.get("view").and_then(|view| view.get(name)).and_then(Json::list).map(<[Json]>::to_vec).unwrap_or_default();
    cases.get("cases").and_then(Json::list).unwrap().iter().flat_map(of).collect()
}

fn with_a_plugin(panel: Vec<Json>, shapes: Vec<Json>) -> Json {
    let plugin = Object::new().with("name", "tracker").with("title", "Tracker").with("on", true).with("problem", "").with("groups", Vec::<Json>::new());
    let notice = Object::new().with("text", "a notice").with("tone", "warning");
    let view = Object::new().with("picture", vec![Json::from(1366), 768.into()]).with("scale", 1).with("notices", vec![Json::from(notice)]);
    view.with("plugins", vec![Json::from(plugin.with("panel", panel).with("shapes", shapes))]).into()
}

#[test]
fn a_press_on_what_a_plugin_drew_tells_the_plugin_and_does_nothing_else() {
    let mut pressed = BTreeSet::new();
    // Each part on a card of its own, so that none is behind "N more" or past the most buttons. The table with items in valid.json is longer than what a card shows of a table, and
    // the button and the row that can be clicked are at its end: so they are here once more, in a short one
    let short = r#"{"type": "table", "columns": ["Item", "Price"], "rows": [
        {"cells": [{"button": {"text": "Blue Potion", "id": "blue"}, "item": "Blue Potion"}, {"price": 50}]}, {"cells": ["Not read", ""], "id": "more"}]}"#;
    for part in all_that_a_plugin_can_draw("panel").into_iter().chain([Json::parse(short).unwrap()]) {
        let view = with_a_plugin(vec![part.clone()], Vec::new());
        let buttons = drawn(&mut screen(|_| (), || 0.0), &view).into_iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None });
        for button in buttons {
            let sent = Rc::new(RefCell::new(Vec::new()));
            let keeps = Rc::clone(&sent);
            let mut screen = screen(move |message| keeps.borrow_mut().push(message), || 0.0);
            drawn(&mut screen, &view);
            sent.borrow_mut().clear(); // the text size, which it says at its first view
            screen.act(&Event::Pressed(button.action.clone()));
            let sent = sent.borrow();
            let Action::FromPlugin(_) = &button.action else {
                // Only the power sign in the dock tells the host something, and that is no click
                let turns = matches!(button.action, Action::Window(WindowAction::Start { .. }));
                assert!(sent.len() == usize::from(turns) && sent.iter().all(|one| one.get("type").and_then(Json::text) == Some("setting")), "{:?} sent {sent:?}", button.text);
                continue;
            };
            assert_eq!(button.drag, None);
            let [click] = sent.as_slice() else { panic!("{:?} sent {sent:?}", button.text) };
            let id = click.get("id").and_then(Json::text).unwrap().to_owned();
            assert_eq!(*click, Object::new().with("type", "click").with("plugin", "tracker").with("id", id.as_str()).into());
            assert!(part.written().contains(&Json::from(id.as_str()).written()), "{id} is not in the drawing");
            pressed.insert(id);
        }
    }
    // Buttons in rows, in a pair and in a table's cell, and rows of a table. Chips, inputs and a table's paging are for web pages, and are no elements here
    assert_eq!(pressed.into_iter().collect::<Vec<_>>(), ["Reset", "blue", "buy", "go", "more", "opal"]);
}

#[test]
fn a_plugin_s_shapes_take_no_press_and_lie_below_all_that_leafpeek_draws() {
    let (panel, shapes) = (all_that_a_plugin_can_draw("panel"), all_that_a_plugin_can_draw("shapes"));
    // With the settings window closed and open
    for open in [false, true] {
        let mut screen = screen(|_| (), || 0.0);
        if open {
            screen.act(&Event::Pressed(Action::OpenSettings));
        }
        let without = drawn(&mut screen, &with_a_plugin(panel.clone(), Vec::new()));
        let mut lowest = drawn(&mut screen, &with_a_plugin(panel.clone(), shapes.clone()));
        let above = lowest.split_off(lowest.len() - without.len());
        assert_eq!(above, without); // the card, the notice, the dock and the window, as they are without any shape
        assert_eq!(without.iter().any(|shape| matches!(shape, Shape::Dialog(_))), open);
        assert!(lowest.len() >= shapes.len() && lowest.iter().all(Shape::draws), "{lowest:?}");
    }
}
