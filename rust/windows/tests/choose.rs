//! Which window is the game's, with made-up windows as the survey of 2026-12-12 saw them. Follows `tests/test_win_windows.py`.

use leafpeek_windows::choose::{GAME_CLASS, Seen, choose, reason, refreshed, window_from};
use system::{CaptureReason, GameWindow, Rect, Size};

fn rect(x: f64, y: f64, width: f64, height: f64) -> Rect {
    Rect { x, y, width, height }
}

fn game() -> Seen {
    Seen {
        handle: 0x207BC,
        class: GAME_CLASS.to_owned(),
        title: "MapleStory".to_owned(),
        visible: true,
        minimized: false,
        cloaked: false,
        inside: rect(0.0, 0.0, 2560.0, 1440.0),
        on_screen: true,
        frame: None,
    }
}

fn inside(width: f64, height: f64) -> Seen {
    Seen { inside: rect(0.0, 0.0, width, height), ..game() }
}

fn is_chosen(seen: Seen) -> bool {
    choose(vec![seen], GAME_CLASS).is_some()
}

#[test]
fn only_a_visible_window_of_the_game_s_class_and_size_is_chosen() {
    assert!(is_chosen(game()) && is_chosen(inside(800.0, 600.0)));
    let discord = Seen { class: "Chrome_WidgetWin_1".to_owned(), title: "MapleStory Classic World - Discord".to_owned(), ..game() };
    for wrong in [Seen { visible: false, ..game() }, Seen { minimized: true, ..game() }, inside(799.0, 600.0), inside(800.0, 599.0), discord.clone()] {
        assert!(!is_chosen(wrong.clone()), "{wrong:?}");
    }
    assert_eq!(choose(vec![discord.clone(), game()], GAME_CLASS), Some(game()));
    assert_eq!(choose(vec![game(), discord.clone()], "Chrome_WidgetWin_1"), Some(discord)); // a test's own window
    assert_eq!(choose(Vec::new(), GAME_CLASS), None);
}

#[test]
fn the_largest_wins_and_the_first_of_equal_ones() {
    let numbered = |handle, seen: Seen| Seen { handle, ..seen };
    let (small, large, equal) = (numbered(1, inside(1366.0, 768.0)), numbered(2, game()), numbered(3, game()));
    for order in [vec![small.clone(), large.clone(), equal.clone()], vec![large.clone(), equal, small]] {
        assert_eq!(choose(order, GAME_CLASS), Some(large.clone()));
    }
}

#[test]
fn the_reasons_for_no_picture_in_their_order() {
    let why = |seen: Seen| reason(Some(&seen), GAME_CLASS);
    assert_eq!(reason(None, GAME_CLASS), Some((CaptureReason::WindowGone, "")));
    let all = Seen { minimized: true, cloaked: true, on_screen: false, ..game() };
    assert_eq!(why(Seen { class: "Another".to_owned(), ..all.clone() }), Some((CaptureReason::WindowGone, ""))); // Windows gave its number to a new one
    assert_eq!(why(all.clone()), Some((CaptureReason::Minimized, "")));
    assert_eq!(why(Seen { minimized: false, ..all }), Some((CaptureReason::OffScreen, "hidden by Windows")));
    assert_eq!(why(Seen { on_screen: false, ..game() }), Some((CaptureReason::OffScreen, "")));
    assert_eq!(why(game()), None);
}

#[test]
fn a_window_is_followed_and_keeps_its_place_while_minimized() {
    let frame = Some(rect(-2561.0, 0.0, 1368.0, 800.0));
    let seen = Seen { inside: rect(-2560.0, 31.0, 1366.0, 768.0), frame, ..game() };
    let window = window_from(&seen);
    let (screen, drawing) = (rect(-2560.0, 31.0, 1366.0, 768.0), Size { width: 1366, height: 768 });
    assert_eq!(window, GameWindow { id: 0x207BC, owner: GAME_CLASS.to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame });
    let small = Seen { minimized: true, inside: rect(0.0, 0.0, 0.0, 0.0), frame: Some(rect(-32000.0, -32000.0, 160.0, 28.0)), title: "other".to_owned(), ..game() };
    assert_eq!(refreshed(&window, Some(&small), GAME_CLASS), Some(GameWindow { title: "other".to_owned(), ..window.clone() }));
    assert_eq!(refreshed(&window, Some(&game()), GAME_CLASS), Some(window_from(&game())));
    assert_eq!(refreshed(&window, Some(&Seen { class: "Notepad".to_owned(), ..game() }), GAME_CLASS), None);
    assert_eq!(refreshed(&window, None, GAME_CLASS), None);
}
