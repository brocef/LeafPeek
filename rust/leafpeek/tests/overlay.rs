//! `leafpeek run --overlay` with a made canvas: no window opens, and what would be drawn is only noted.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::sync::atomic::Ordering;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, mpsc};
use std::time::Duration;

use common::{Folder, Given, PATIENCE, Run, run_on};
use look::Face;
use system::{Action, Button, Canvas, Child, CommandLine, Event, GameWindow, OpenError, Opener, Place, Shape, Size, Started};

/// What the only canvas shows, and the button that is to be pressed next. The tests take turns with it.
struct Shown {
    shapes: Vec<Shape>,
    press: Option<String>,
    /// Of several buttons with that text the last is pressed.
    last: bool,
}

/// The game's picture in place of the usual tiny one, in which the dock has no room for Settings.
const GAME: Size = Size { width: 1024, height: 768 };

static TURN: Mutex<()> = Mutex::new(());
static SHOWN: Mutex<Shown> = Mutex::new(Shown { shapes: Vec::new(), press: None, last: false });
static CHANGED: Condvar = Condvar::new();

fn turn() -> MutexGuard<'static, ()> {
    let turn = TURN.lock().unwrap_or_else(|broken| broken.into_inner());
    *shown() = Shown { shapes: Vec::new(), press: None, last: false };
    turn
}

fn shown() -> MutexGuard<'static, Shown> {
    SHOWN.lock().unwrap_or_else(|broken| broken.into_inner())
}

fn flat(shapes: &[Shape]) -> Vec<&Shape> {
    shapes.iter().flat_map(|shape| if let Shape::Dialog(dialog) = shape { flat(&dialog.contents) } else { vec![shape] }).collect()
}

fn buttons<'a>(shapes: &'a [Shape], text: &str) -> Vec<&'a Button> {
    flat(shapes).into_iter().filter_map(|shape| if let Shape::Button(button) = shape { (button.text == text).then_some(button) } else { None }).collect()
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
        let action: Option<Action> = now.press.as_ref().and_then(|text| {
            let found = buttons(&now.shapes, text);
            Some(if now.last { found.last() } else { found.first() }?.action.clone())
        });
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
    press_one(text, false);
}

fn press_one(text: &str, last: bool) {
    let mut now = shown();
    (now.press, now.last) = (Some(text.to_owned()), last);
    drop(now);
    until(&format!("{text:?} cannot be pressed"), |shown| shown.press.is_none());
}

fn ended(run: Run) {
    assert_eq!(run.ended.join().unwrap(), 0, "{}", run.errors.lock().unwrap());
}

#[test]
fn leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window() {
    let _turn = turn();
    let folder = Folder::new();
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], Given { overlay: || Ok(Box::new(Noted)), game: GAME, ..Given::default() });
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

/// A developer's own plugin, which says of itself that it is LeafPeek's: the dock and the settings window say where it comes from.
#[test]
fn a_plugin_of_the_player_s_folder_has_the_sign_and_leafpeek_s_own_have_none() {
    let _turn = turn();
    let folder = Folder::new();
    for (name, title) in [("kills", "Kill Counter"), ("market", "Market Analyzer")] {
        let its = folder.0.join("plugins").join(name);
        std::fs::create_dir_all(&its).unwrap();
        std::fs::write(its.join("plugin.yaml"), format!("title: {title}\ncommand: [none]\non: false\nfrom: leafpeek\nown: true\n")).unwrap();
    }
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], Given { overlay: || Ok(Box::new(Noted)), game: GAME, ..Given::default() });
    press("Settings");
    until("the settings window does not list it", |shown| words(&shown.shapes).matches("file · Kill Counter").count() == 2);
    let words = words(&shown().shapes);
    assert_eq!((words.matches("file ·").count(), words.matches("Loaded from a file").count()), (2, 0), "{words}"); // the chip and the row; the first plugin is the chosen one
    press("file · Kill Counter"); // its chip opens the window at it, since it is off
    sees("Loaded from a file");
    run.asked.store(true, Ordering::SeqCst);
    ended(run);
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains("market cannot be used: its title is the name of LeafPeek or of a plugin that comes with it"), "{log}");
}

#[test]
fn where_nothing_can_be_drawn_it_says_so_and_nothing_starts() {
    let folder = Folder::new();
    let given = Given { overlay: || Err("drawing over the game is not supported on this system yet".to_owned()), ..Given::default() };
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], given);
    assert_eq!(run.ended.join().unwrap(), 1);
    let errors = run.errors.lock().unwrap();
    assert!(errors.contains("drawing over the game is not supported on this system yet") && errors.lines().count() == 1, "{errors}");
    assert!(!folder.0.join("plugin-data").exists());
}

/// The overlay for a page in the browser is a program of its own, `leafpeek-overlay`.
#[test]
fn leafpeek_has_no_command_overlay() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &["overlay", "--page", "https://example.org", "--port", "0"], Given { overlay: || Ok(Box::new(Noted)), ..Given::default() });
    assert_eq!(run.ended.join().unwrap(), 2);
    assert!(run.errors.lock().unwrap().contains("invalid choice: 'overlay'"), "{}", run.errors.lock().unwrap());
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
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
    let given = Given { overlay: || Ok(Box::new(Noted)), opener: Some(Arc::new(Asked(Mutex::new(send)))), game: GAME, ..Given::default() };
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
        let run = run_on(&folder.0, &[], Given { overlay, alone, game: GAME, ..Given::default() });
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

#[test]
fn only_an_error_in_a_window_of_its_own_waits_for_return_and_never_what_programs_start() {
    let waits = |words: &[&str], code, asked, alone| commands::program::waits_for_return(&words.iter().map(|word| (*word).to_owned()).collect::<Vec<_>>(), code, asked, alone);
    for words in [&[][..], &["run"], &["items", "host-process"]] {
        assert!(waits(words, 1, false, true) && waits(words, 2, false, true), "{words:?}");
        assert!(!waits(words, 0, false, true) && !waits(words, 1, true, true) && !waits(words, 1, false, false), "{words:?}");
    }
    for words in [&["host-process", "players/17"][..], &["plugin", "debugger", "0.4.0"]] {
        assert!(!waits(words, 1, false, true), "{words:?}");
    }
}

/// The settings window's buttons lead to this computer's own files: the core's settings, which stand below the chosen plugin's, and the captures.
#[test]
fn the_settings_window_opens_the_core_s_settings_and_the_captures() {
    let _turn = turn();
    let (folder, (send, asked)) = (Folder::new(), mpsc::channel());
    let given = Given { overlay: || Ok(Box::new(Noted)), opener: Some(Arc::new(Asked(Mutex::new(send)))), game: GAME, ..Given::default() };
    let run = run_on(&folder.0, &["run", "--overlay", "--port", "0"], given);
    press("Settings");
    sees("Market Analyzer");
    press_one("Configure", true);
    assert_eq!(asked.recv_timeout(PATIENCE).unwrap(), (Place::Edit, folder.0.join("settings/core.yaml").display().to_string()));
    press("View screenshots");
    assert_eq!(asked.recv_timeout(PATIENCE).unwrap(), (Place::Folder, folder.0.join("recordings").display().to_string()));
    run.asked.store(true, Ordering::SeqCst);
    ended(run);
}
