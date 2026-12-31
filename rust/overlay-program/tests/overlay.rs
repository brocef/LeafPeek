//! The overlay's program with a made-up canvas and a page of the test's own: no window opens, and what would be drawn is only noted. The page's cases of what were
//! the tests of the command that the overlay was up to version 0.4.0.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod made;

use std::io::Write;
use std::net::{Ipv4Addr, TcpListener};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};

use made::page::{PAGE, Page, code_in};
use made::{Folder, Given, PATIENCE, Run, run, run_on, words};
use system::{Cover, GameWindow, Rect, Size, WindowFinder};

const WORDS: [&str; 4] = ["--page", PAGE, "--port", "0"];
const VIEW: &str = r#"{"scale": 1, "picture": [1366, 768], "text_size": null, "plugins": [{"name": "tracker", "title": "Tracker", "on": true, "problem": "it stopped", "panel": [], "shapes": []}]}"#;

#[test]
fn a_page_is_waited_for_with_a_code_and_the_player_ends_it() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &WORDS, Given { opens: false, ..Given::default() });
    let said = run.line();
    assert!(said.starts_with("Your browser opens example.org: press Connect the overlay there."), "{said}");
    assert!(said.contains(" It works once, and for 10 minutes. Ctrl+C stops the overlay.\nhttps://example.org/#/overlay/"), "{said}");
    run.screen.sees("Your browser could not be opened.");
    assert!(folder.0.join("overlay-join.html").is_file());
    run.stop();
    assert!(!folder.0.join("overlay-join.html").exists());
    let log = folder.text("logs/overlay.log");
    assert!(!log.contains("#/overlay/"), "the code is in the log");
    assert!(log.contains("LeafPeek's overlay") && log.trim_end().ends_with("LeafPeek's overlay ended"), "{log}");
    assert!(log.contains("Your browser could not be opened: a test opens nothing"), "{log}");
}

/// Criterion 5 of the spec: started without a word, as by a double click.
#[test]
fn without_a_word_it_draws_for_the_page_that_it_was_built_for_and_else_ends_with_an_error() {
    let folder = Folder::new();
    // At another port than the usual one, at which the player's own overlay may listen
    let run = run_on(&folder.0, &["--port", "0"], Given { site: Some("https://play.example/"), ..Given::default() });
    assert!(run.line().contains("\nhttps://play.example/#/overlay/"));
    run.stop();

    let folder = Folder::new();
    let (code, said, errors) = made::run(&folder.0, &[]).ended();
    assert!(code == 2 && said.is_empty() && errors.contains("it needs --page"), "{code} {said} {errors}");
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0, "nothing starts");
}

#[test]
fn the_version_and_the_help_start_nothing() {
    for (word, part) in [("--version", concat!("leafpeek-overlay ", env!("CARGO_PKG_VERSION"), "\n")), ("--help", "usage: leafpeek-overlay ")] {
        let folder = Folder::new();
        let (code, said, errors) = run(&folder.0, &[word]).ended();
        assert!(code == 0 && said.starts_with(part) && errors.is_empty(), "{said}{errors}");
        assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
    }
}

#[test]
fn a_page_that_joined_is_drawn_and_hears_what_is_clicked() {
    let folder = Folder::new();
    let run = run(&folder.0, &WORDS);
    let mut page = Page::joins(run.port(), "code", &code_in(&run.line()));
    run.screen.sees("Share the game on example.org to start.");
    page.views(VIEW);
    assert_eq!(page.hears().written(), r#"{"type": "text_size", "size": 1.0}"#);
    run.screen.press("Settings");
    let shapes = run.screen.sees("Close overlay");
    let shown = words(&shapes);
    assert!(!["Capture", "View screenshots", "Shut down"].iter().any(|of_the_core| shown.contains(of_the_core)), "{shown}");
    run.screen.press("Open logs");
    run.screen.sees("LeafPeek's log is on its page in your browser: Save the log.");
    run.screen.press("Close overlay");
    run.screen.press("Click again to close");
    let (code, said, errors) = run.ended();
    assert!(code == 0 && said.is_empty(), "{said}{errors}");
    assert_eq!(page.rest(), [r#"{"type": "send", "message": {"type": "text_size", "size": null}}"#], "it says that it goes");
}

/// While no game is read the player has to be able to pick its window for the browser, and on a Mac they pick the topmost window under the mouse.
#[test]
fn it_covers_the_whole_game_only_while_the_page_reads_it() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &WORDS, Given { windows: Arc::new(Shared), ..Given::default() });
    let covers = |part: &str| run.screen.sees_covering(part);
    let code = code_in(&run.line());
    assert_eq!(covers("Finish in your browser"), Cover::Shapes, "it waits for the page");
    let mut page = Page::joins(run.port(), "code", &code);
    assert_eq!(covers("Share the game on example.org to start."), Cover::Shapes, "the page shares nothing yet");
    page.views(&shared("window", "one"));
    assert_eq!(covers("one"), Cover::Game);
    page.sends(r#"{"type": "nothing"}"#);
    assert_eq!(covers("Share the game on example.org to start."), Cover::Shapes, "the share has ended");
    page.views(&shared("monitor", "two"));
    assert_eq!(covers("not the whole screen"), Cover::Shapes, "the wrong thing is shared");
    page.views(&shared("window", "three"));
    assert_eq!(covers("three"), Cover::Game);
    drop(page);
    assert_eq!(covers("Is its tab still open?"), Cover::Shapes, "the page is gone");
    run.stop();
}

/// A view of a picture that fits the window of `Shared`, with a plugin of this title.
fn shared(surface: &str, title: &str) -> String {
    format!(
        r#"{{"scale": 1, "picture": [2732, 1592], "text_size": 1, "share": {{"surface": "{surface}"}}, "plugins": [{{"name": "tracker", "title": "{title}", "on": true, "problem": "", "panel": [], "shapes": []}}]}}"#
    )
}

/// The overlay is only being asked to stop at the very moment from which it listens for that: one that never listens does not end.
#[test]
fn it_hears_ctrl_c() {
    let folder = Folder::new();
    let (code, _, errors) = run_on(&folder.0, &WORDS, Given { stopped_at_once: true, ..Given::default() }).ended();
    assert_eq!(code, 0, "{errors}");
}

#[test]
fn where_nothing_can_be_drawn_it_says_so_and_nothing_starts() {
    let (folder, why) = (Folder::new(), "drawing over the game is not supported on this system yet");
    let (code, _, errors) = run_on(&folder.0, &WORDS, Given { nothing_drawn: Some(why), ..Given::default() }).ended();
    assert_eq!((code, errors), (1, format!("{why}\n")));
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
}

#[test]
fn a_port_that_is_taken_ends_the_overlay_in_one_line_and_leaves_the_first_ones_file() {
    let folder = Folder::new();
    let taken = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = taken.local_addr().unwrap().port().to_string();
    std::fs::write(folder.0.join("overlay-join.html"), "the first overlay's").unwrap();
    let (code, _, errors) = run(&folder.0, &["--page", PAGE, "--port", &port]).ended();
    assert_eq!((code, errors), (1, format!("Port {port} is taken: LeafPeek's overlay already runs, or another program uses it.\n")));
    assert_eq!(folder.text("overlay-join.html"), "the first overlay's");
}

/// The program itself, with words at which nothing starts: no window, no browser and no port.
#[test]
fn the_finished_program_ends_at_such_words_with_their_exit_code() {
    let folder = Folder::new();
    let started = |word: &str| {
        let mut program = Command::new(env!("CARGO_BIN_EXE_leafpeek-overlay"));
        let done = program.arg(word).env("LEAFPEEK_DATA", &folder.0).stdin(Stdio::null()).output().unwrap();
        (done.status.code(), String::from_utf8(done.stdout).unwrap(), String::from_utf8(done.stderr).unwrap())
    };
    assert_eq!(started("--version"), (Some(0), concat!("leafpeek-overlay ", env!("CARGO_PKG_VERSION"), "\n").to_owned(), String::new()));
    let (code, said, errors) = started("--fly");
    assert!(code == Some(2) && said.is_empty() && errors.contains("leafpeek-overlay: error: one of the words is not known"), "{said}{errors}");
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
}

/// The game's window on a screen with two pixels for each point, with its title bar.
struct Shared;

impl WindowFinder for Shared {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        let (screen, frame) = (Rect { x: 50.0, y: 128.0, width: 1366.0, height: 768.0 }, Rect { x: 50.0, y: 100.0, width: 1366.0, height: 796.0 });
        Ok(Some(GameWindow { id: 7, owner: "wine".to_owned(), title: String::new(), screen, drawing: Size { width: 1366, height: 768 }, frame: Some(frame) }))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }

    fn backing_scale(&self, _: &GameWindow) -> Option<f64> {
        Some(2.0)
    }
}

/// The overlay played line by line, for `tests/browser/overlay.test.mjs`, which has a real browser at the other end. It is left out unless asked for by name.
/// In: `press <button>`, and `stop`. Out, each in a line of its own behind `|`, with what follows as JSON: `drawn` (all words, whenever they change), `opens` and `says`.
#[test]
#[ignore = "played by tests/browser/overlay.test.mjs"]
fn played_by_lines() {
    let named = |name: &str| std::env::var(name).unwrap_or_else(|_| panic!("{name} is not set: this is played by tests/browser/overlay.test.mjs"));
    let (folder, page, port) = (named("LEAFPEEK_PLAYED_FOLDER"), named("LEAFPEEK_PLAYED_PAGE"), named("LEAFPEEK_PLAYED_PORT"));
    let tell = |what: &str, more: &str| {
        let mut out = std::io::stdout().lock();
        writeln!(out, "|{what} {}", python::json::quoted(more, true)).unwrap();
        out.flush().unwrap();
    };
    let given = Given { windows: Arc::new(Shared), ..Given::default() };
    let Run { lines, errors, opened, screen, asked, code, thread, .. } = run_on(std::path::Path::new(&folder), &["--page", &page, "--port", &port], given);
    let (over, tell, screen) = (AtomicBool::new(false), &tell, &screen);
    std::thread::scope(|scope| {
        scope.spawn(move || opened.iter().for_each(|at| tell("opens", &at)));
        scope.spawn(move || lines.iter().for_each(|line| tell("says", &line)));
        scope.spawn(|| {
            let mut last = String::new();
            while !over.load(Ordering::SeqCst) {
                if let Some(words) = screen.other_than(&last) {
                    tell("drawn", &words);
                    last = words;
                }
            }
        });
        for line in std::io::stdin().lines() {
            match line.unwrap().split_once(' ') {
                Some(("press", text)) => screen.press(text),
                _ => break,
            }
        }
        asked.store(true, Ordering::SeqCst);
        let code = code.recv_timeout(PATIENCE).expect("the overlay does not end");
        thread.join().unwrap();
        over.store(true, Ordering::SeqCst);
        assert_eq!(code, 0, "{}", errors.lock().unwrap());
    });
}
