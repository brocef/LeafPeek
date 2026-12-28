//! `leafpeek overlay` and `leafpeek run --overlay` with a made canvas: no window opens, and what would be drawn is only noted.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::{BufReader, Write};
use std::sync::atomic::Ordering;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, mpsc};
use std::time::Duration;

use common::{Folder, Given, PATIENCE, Run, run_on, run_with};
use look::Face;
use system::{Action, Button, Canvas, Child, CommandLine, Event, GameWindow, OpenError, Opener, Place, Shape, Started};

/// What the only canvas shows, and the button that is to be pressed next. The tests take turns with it.
struct Shown {
    shapes: Vec<Shape>,
    press: Option<String>,
}

static TURN: Mutex<()> = Mutex::new(());
static SHOWN: Mutex<Shown> = Mutex::new(Shown { shapes: Vec::new(), press: None });
static CHANGED: Condvar = Condvar::new();

fn turn() -> MutexGuard<'static, ()> {
    let turn = TURN.lock().unwrap_or_else(|broken| broken.into_inner());
    *shown() = Shown { shapes: Vec::new(), press: None };
    turn
}

fn shown() -> MutexGuard<'static, Shown> {
    SHOWN.lock().unwrap_or_else(|broken| broken.into_inner())
}

fn flat(shapes: &[Shape]) -> Vec<&Shape> {
    shapes.iter().flat_map(|shape| if let Shape::Dialog(dialog) = shape { flat(&dialog.contents) } else { vec![shape] }).collect()
}

fn button<'a>(shapes: &'a [Shape], text: &str) -> Option<&'a Button> {
    flat(shapes).into_iter().find_map(|shape| if let Shape::Button(button) = shape { (button.text == text).then_some(button) } else { None })
}

fn words(shapes: &[Shape]) -> String {
    let word = |shape: &Shape| match shape {
        Shape::Text(text) => Some(text.text.clone()),
        Shape::Button(button) => Some(button.text.clone()),
        _ => None,
    };
    flat(shapes).into_iter().filter_map(word).collect::<Vec<_>>().join(" ")
}

struct Noted;

impl Canvas for Noted {
    fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
        shown().shapes = shapes.to_vec();
        CHANGED.notify_all();
    }

    fn hide(&mut self) {}

    fn wait(&mut self, _: Duration, act: &mut dyn FnMut(Event)) {
        let mut now = shown();
        let action: Option<Action> = now.press.as_ref().and_then(|text| Some(button(&now.shapes, text)?.action.clone()));
        if let Some(action) = action {
            now.press = None;
            drop(now);
            act(Event::Pressed(action));
            CHANGED.notify_all();
        } else {
            _ = CHANGED.wait_timeout(now, Duration::from_millis(5)).unwrap();
        }
    }

    fn close(&mut self) {}

    fn measure(&mut self, text: &str, size: f64, _: Face, _: u16, _: f64) -> f64 {
        text.chars().count() as f64 * size * 0.6
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        None
    }
}

fn until(what: &str, fits: impl Fn(&Shown) -> bool) {
    let (shown, late) = CHANGED.wait_timeout_while(shown(), PATIENCE, |shown| !fits(shown)).unwrap();
    let words = words(&shown.shapes);
    drop(shown);
    assert!(!late.timed_out(), "{what}: {words}");
}

fn sees(part: &str) {
    until(&format!("{part:?} is not drawn"), |shown| words(&shown.shapes).contains(part));
}

fn press(text: &str) {
    shown().press = Some(text.to_owned());
    until(&format!("{text:?} cannot be pressed"), |shown| shown.press.is_none());
}

fn ended(run: Run) {
    assert_eq!(run.ended.join().unwrap(), 0, "{}", run.errors.lock().unwrap());
}

const VIEW: &str = r#"{"scale": 1, "picture": [1366, 768], "text_size": null, "plugins": [{"name": "tracker", "title": "Tracker", "on": true, "problem": "it stopped", "panel": [], "shapes": []}]}"#;

#[test]
fn it_draws_what_comes_on_standard_input_and_says_what_is_clicked() {
    let _turn = turn();
    let folder = Folder::new();
    let (from, mut to) = std::io::pipe().unwrap();
    let run = run_with(&folder.0, &["overlay"], Box::new(BufReader::new(from)), || Ok(Box::new(Noted)));
    writeln!(to, "{VIEW}").unwrap();
    sees("Settings");
    assert_eq!(run.lines.recv_timeout(PATIENCE).unwrap(), "{\"type\": \"text_size\", \"size\": 1.0}\n");
    press("Settings");
    sees("Tracker");
    press("Open logs");
    sees("The logs are on the computer that runs LeafPeek's core.");
    drop(to); // the host at the other end stopped
    ended(run);
    let log = std::fs::read_to_string(folder.0.join("logs/overlay.log")).unwrap();
    assert!(log.contains("LeafPeek's overlay") && log.trim_end().ends_with("LeafPeek's overlay ended"), "{log}");
}

#[test]
fn a_view_that_cannot_be_read_ends_it() {
    let _turn = turn();
    let folder = Folder::new();
    ended(run_with(&folder.0, &["overlay"], Box::new(&b"no view\n"[..]), || Ok(Box::new(Noted))));
}

#[test]
fn a_page_is_waited_for_with_a_code_and_the_player_ends_it() {
    let _turn = turn();
    let folder = Folder::new();
    let run = run_with(&folder.0, &["overlay", "--page", "https://example.org", "--port", "0"], Box::new(std::io::empty()), || Ok(Box::new(Noted)));
    let said = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(said.starts_with("Your browser opens example.org: press Connect the overlay there."), "{said}");
    assert!(said.contains(" It works once, and for 10 minutes. Ctrl+C stops the overlay.\nhttps://example.org/#/overlay/"), "{said}");
    sees("Your browser could not be opened."); // a test opens none
    assert!(folder.0.join("overlay-join.html").is_file());
    run.asked.store(true, Ordering::SeqCst);
    ended(run);
    assert!(!folder.0.join("overlay-join.html").exists());
    let log = std::fs::read_to_string(folder.0.join("logs/overlay.log")).unwrap();
    assert!(!log.contains("#/overlay/"), "the code is in the log");
}

#[test]
fn leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window() {
    let _turn = turn();
    let folder = Folder::new();
    let run = run_with(&folder.0, &["run", "--overlay", "--port", "0"], Box::new(std::io::empty()), || Ok(Box::new(Noted)));
    let running = run.lines.recv_timeout(PATIENCE).unwrap();
    assert!(running.ends_with(" Ctrl+C, or Shut down in the settings window (the Settings button at the top of the game), stops it.\n"), "{running}");
    press("Settings");
    sees("Market Analyzer");
    press("Shut down");
    let twice = |shown: &Shown| flat(&shown.shapes).iter().any(|shape| matches!(shape, Shape::Button(button) if button.text.starts_with("Click again")));
    until("the button does not ask", twice);
    let text =
        flat(&shown().shapes).iter().find_map(|shape| if let Shape::Button(button) = shape { button.text.starts_with("Click again").then(|| button.text.clone()) } else { None });
    shown().press = text;
    ended(run);
}

#[test]
fn where_nothing_can_be_drawn_it_says_so_and_nothing_starts() {
    for words in [&["run", "--overlay", "--port", "0"][..], &["overlay", "--page", "https://example.org", "--port", "0"]] {
        let folder = Folder::new();
        let run = run_with(&folder.0, words, Box::new(std::io::empty()), || Err("drawing over the game is not supported on this system yet".to_owned()));
        assert_eq!(run.ended.join().unwrap(), 1);
        let errors = run.errors.lock().unwrap();
        assert!(errors.contains("drawing over the game is not supported on this system yet") && errors.lines().count() == 1, "{errors}");
        assert!(!folder.0.join("overlay-join.html").exists() && !folder.0.join("plugin-data").exists());
    }
}

/// Opens nothing, and says what it was asked for.
struct Asked(Mutex<mpsc::Sender<(Place, String)>>);

impl Opener for Asked {
    fn open(&self, place: Place, at: &str, _: &mut dyn FnMut(CommandLine) -> Result<Box<dyn Child>, OpenError>) -> Result<Option<Started>, OpenError> {
        self.0.lock().unwrap().send((place, at.to_owned())).unwrap();
        Ok(None)
    }
}

#[test]
fn open_web_ui_opens_the_very_page_that_is_served() {
    let _turn = turn();
    let (folder, (send, asked)) = (Folder::new(), mpsc::channel());
    let given = Given { overlay: || Ok(Box::new(Noted)), opener: Some(Arc::new(Asked(Mutex::new(send)))), ..Given::default() };
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], given);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let served = run.lines.recv_timeout(PATIENCE).unwrap();
    press("Settings");
    press("Open web UI");
    let (place, at) = asked.recv_timeout(PATIENCE).unwrap();
    assert!(place == Place::Web && served.trim().ends_with(at.trim_end_matches('/')) && at.starts_with("http://127.0.0.1:"), "{at}, but {served}");
    run.asked.store(true, Ordering::SeqCst);
    ended(run);
}

const CLICKED: &str = "LeafPeek runs while this window is open. To end it, use Shut down in its settings, press Ctrl+C here, or close this window.\n";

/// Without a word, with a canvas or none, alone in its window or not: what is printed first, and whether something is drawn.
#[test]
fn a_double_click_runs_leafpeek_over_the_game_or_without_an_overlay_and_a_terminal_gets_the_help() {
    let _turn = turn();
    let begun = |overlay, alone| {
        let folder = Folder::new();
        let run = run_on(&folder.0, &[], Given { overlay, alone, ..Given::default() });
        (folder, run)
    };
    let line = |run: &Run| run.lines.recv_timeout(PATIENCE).unwrap();
    let (_folder, run) = begun(|| Ok(Box::new(Noted)), true);
    assert_eq!(line(&run), CLICKED);
    assert!(line(&run).contains("in the settings window"));
    sees("Settings");
    run.asked.store(true, Ordering::SeqCst);
    ended(run);

    let (_folder, run) = begun(|| Err("drawing over the game is not supported on this system yet".to_owned()), true);
    assert_eq!(line(&run), CLICKED);
    assert_eq!(line(&run), "LeafPeek draws nothing over the game here, and shows everything on its page: drawing over the game is not supported on this system yet.\n");
    assert!(line(&run).contains("on the page's Controls"));
    assert!(line(&run).starts_with("The plugins are at http://127.0.0.1:"));
    run.asked.store(true, Ordering::SeqCst);
    ended(run);

    let (folder, run) = begun(|| Ok(Box::new(Noted)), false);
    assert!(line(&run).starts_with("usage: leafpeek"));
    ended(run);
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0, "the help starts nothing");
}

#[test]
fn only_no_word_in_a_window_of_its_own_is_a_double_click() {
    let words = ["run".to_owned()];
    for (words, alone, clicked) in [(&words[..0], true, true), (&words[..0], false, false), (&words[..], true, false), (&words[..], false, false)] {
        assert_eq!(commands::program::is_clicked(words, alone), clicked, "{words:?} {alone}");
    }
}
