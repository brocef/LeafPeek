//! The plain types: a frame has the size of its window, and the words that recordings and collection tasks hold are Python's. The tests of
//! `tests/test_platform_base.py` and `test_platform_here.py`, written again.

use std::sync::Arc;

use leafpeek_system as system;
use picture::Pixels;
use system::{Action, Button, CaptureReason, Colour, Event, Frame, FromPlugin, GameWindow, Line, Outline, Picture, Rect, Shape, Size, System};

fn window(width: u32, height: u32) -> GameWindow {
    let screen = Rect { x: 10.0, y: 20.0, width: 8.0, height: 6.0 };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing: Size { width, height }, frame: None }
}

#[test]
fn a_frame_must_have_the_size_of_the_drawing() {
    let made = Frame::new(Pixels::by_rows(6, 8, |_, _| ()), 1.5, window(8, 6));
    assert_eq!(made.as_ref().map(|frame| (frame.time(), frame.pixels().height(), frame.window().id)), Ok((1.5, 6, 7)));
    let wrong = Frame::new(Pixels::by_rows(5, 8, |_, _| ()), 0.0, window(8, 6)).map_err(|error| error.to_string());
    assert_eq!(wrong, Err("frame pixels are (5, 8, 3) uint8, but the drawing size needs (6, 8, 3) uint8".to_owned()));
}

#[test]
fn the_reasons_have_the_words_of_the_design() {
    let words = CaptureReason::ALL.map(CaptureReason::word);
    assert_eq!(words, ["window_gone", "minimized", "off_screen", "permission_missing", "timed_out", "failed", "stream_lost"]);
}

#[test]
fn only_mac_and_windows_have_a_name_in_collection_tasks() {
    assert_eq!([System::Mac, System::Windows, System::Other].map(System::word), [Some("mac"), Some("windows"), None]);
    assert_eq!((System::Mac.name(), System::Windows.name()), ("mac", "windows"));
    assert_eq!(System::HERE.word().is_some(), cfg!(any(target_os = "macos", windows)));
}

#[test]
fn shapes_have_python_s_defaults_and_are_compared_by_what_they_hold() {
    let outline = Outline::new(1.0, 2.0, 3.0, 4.0);
    assert_eq!((outline.colour, outline.thickness, outline.dash, outline.opacity), (Colour::GREEN, None, 0.0, 1.0));
    let icon = |value| Picture::new(0.0, 0.0, 2.0, 2.0, Arc::new(Pixels::by_rows(2, 2, |_, row| row.fill([value; 4]))));
    assert_eq!(icon(1), icon(1)); // two pictures with the same pixels
    assert_ne!(icon(1), icon(2));
    assert!(Shape::from(Line::new(0.0, 0.0, 1.0, 1.0)).draws());
    let button = Button::new(0.0, 0.0, 1.0, 1.0, "a", Action::Nothing);
    assert!(!Shape::from(button.clone()).draws());
    assert_eq!(Event::Pressed(button.action), Event::Pressed(Action::Nothing));
    assert_eq!("#0a0B0c".parse().map(|colour: Colour| colour.to_string()), Ok("#0a0b0c".to_owned()));
}

/// Whatever a plugin draws, a press on it tells that plugin which element it was, and does nothing else. The match names every kind and has no line for the rest: a
/// new kind stops the build here until somebody has asked what a page in the browser could do with it on the player's computer.
#[test]
fn what_a_plugin_draws_can_only_be_clicked() {
    let what = |does: &FromPlugin| match does {
        FromPlugin::Click { plugin, id } => format!("tells {plugin} of {id}"),
    };
    assert_eq!(what(&FromPlugin::Click { plugin: "tracker".to_owned(), id: "reset".to_owned() }), "tells tracker of reset");
}
