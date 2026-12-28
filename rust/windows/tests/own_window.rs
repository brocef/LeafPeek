//! Pictures of a window that these tests make themselves. It is shown on the screen, without taking the keyboard, so they run only with LEAFPEEK_LIVE=1. They
//! need no game. Follows `tests/platform_contract/test_win_own_window.py`.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]

mod made;

use std::sync::Arc;
use std::time::{Duration, Instant};

use leafpeek_windows::{WinWindowFinder, frame_source};
use system::{CaptureReason, Clock, FrameSource, GameWindow, WindowFinder};

use made::{BACKGROUND, Do, LONG, MARK, Own, may_show};

fn clock() -> Clock {
    let began = Instant::now();
    Arc::new(move || began.elapsed().as_secs_f64())
}

/// Runs a test with a window of its own, unless nobody asked for windows on the screen.
fn with_window(class: &'static str, test: impl FnOnce(&Own, &WinWindowFinder, &dyn FrameSource)) {
    if !may_show() {
        return;
    }
    let own = Own::new(class);
    let source = frame_source(clock());
    test(&own, &WinWindowFinder { class: class.to_owned() }, &source);
    source.close();
}

/// The marker in the corner, and the background nearly everywhere else: Windows 11 rounds the lower corners.
fn is_whole(source: &dyn FrameSource, window: &GameWindow, (width, height): (usize, usize)) {
    let frame = source.grab(window, LONG).unwrap();
    let view = frame.pixels().view();
    assert_eq!((view.width(), view.height()), (width, height));
    let found = [(0, 0), (9, 9), (10, 10), (0, width - 1), (height - 20, width - 20), (height - 1, width / 2)].map(|(row, column)| view.pixel(row, column).unwrap());
    assert_eq!(found, [MARK, MARK, BACKGROUND, BACKGROUND, BACKGROUND, BACKGROUND]);
}

#[test]
fn the_inside_is_pictured_also_after_a_move_and_another_size() {
    with_window("LeafPeekOwnPlace", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        assert_eq!((window.screen.x, window.screen.y, window.drawing.width, window.drawing.height), (300.0, 200.0, 1000, 700));
        is_whole(source, &window, (1000, 700));
        for (x, y, width, height) in [(340, 230, 1000, 700), (340, 230, 1200, 800), (100, 100, 801, 603)] {
            own.does(Do::Place(x, y, width, height));
            let window = finder.refresh(&window).unwrap().unwrap();
            assert_eq!((window.screen.x, window.screen.y), (f64::from(x), f64::from(y)));
            is_whole(source, &window, (width as usize, height as usize));
        }
    });
}

#[test]
fn a_minimized_window_comes_back_and_a_closed_one_is_gone() {
    with_window("LeafPeekOwnEnd", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        is_whole(source, &window, (1000, 700));
        own.does(Do::Minimize);
        assert_eq!(finder.find_game_window().unwrap(), None);
        assert_eq!(finder.refresh(&window).unwrap(), Some(window.clone()));
        assert_eq!(source.grab(&window, LONG).unwrap_err().reason, CaptureReason::Minimized);
        own.does(Do::Restore);
        is_whole(source, &window, (1000, 700));
        own.does(Do::Close);
        assert_eq!((source.grab(&window, LONG).unwrap_err().reason, finder.refresh(&window).unwrap()), (CaptureReason::WindowGone, None));
    });
}

#[test]
fn how_long_a_picture_takes_and_that_closing_is_quick() {
    with_window("LeafPeekOwnTime", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        is_whole(source, &window, (1000, 700));
        let took = |what: &dyn Fn()| {
            let began = Instant::now();
            what();
            began.elapsed()
        };
        let again: Vec<Duration> = (0..20).map(|_| took(&|| drop(source.grab(&window, LONG).unwrap()))).collect();
        eprintln!("a picture of 1000 x 700 again: {:?} at best, {:?} at worst", again.iter().min().unwrap(), again.iter().max().unwrap());
        own.does(Do::Place(340, 230, 1000, 700));
        assert!(took(&|| source.close()) < Duration::from_secs(1));
        assert_eq!(source.grab(&window, LONG).unwrap_err().detail, "the frame source is closed");
    });
}
