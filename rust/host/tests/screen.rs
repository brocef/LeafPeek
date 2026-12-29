//! What the overlay's toolbar says of reading, drawn as the program draws it.

#![allow(clippy::unwrap_used)]

use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use leafpeek_host::given::{CoreLog, Line};
use leafpeek_host::screen::{Around, Opens, Screen, Tells};
use leafpeek_host::targets::Answer;
use overlay::{Ask, NO_FPS, settings::OverlaySettings};
use system::desktop::Target;
use system::{Action, Button, Event, Shape};
use types::Json;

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

/// The text in the toolbar's handle, and the texts of the buttons beside it.
fn toolbar(screen: &mut Screen, view: &Json) -> (Option<String>, Vec<String>) {
    let ask = Ask { measure: &|text, size, _, _| text.len() as f64 * size, pointer: &|| None };
    let shapes = screen.shapes(view, &[], &ask).unwrap();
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
        let around = Around {
            send: Box::new(|_| ()),
            capture: None,
            opens: Box::new(Nobody),
            pixels: None,
            log: Arc::new(Nobody),
            clock: Arc::new(move || clock.load(Ordering::SeqCst) as f64 / 10.0),
            time: Arc::new(|| 0.0),
            ahead: Box::new(|_| Some(0)),
        };
        let mut screen = Screen::new(around, OverlaySettings::unkept());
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
