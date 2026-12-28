//! Tests of the overlay on a Mac. AppKit works on a program's main thread alone, where Rust's own test runner does not run tests, so this file has a small
//! runner of its own that follows the same words: a filter, and `--ignored` for the tests that a person starts.
//!
//! Those put windows on the desktop for a moment: `cargo test -p leafpeek-mac --test on_main_thread -- --ignored`. The others only draw in memory and call
//! what AppKit would call.

#[cfg(target_os = "macos")]
fn main() -> std::process::ExitCode {
    here::run()
}

#[cfg(not(target_os = "macos"))]
fn main() {}

#[cfg(target_os = "macos")]
mod here {
    use std::process::ExitCode;
    use std::rc::Rc;
    use std::time::Duration;

    use leafpeek_mac as mac;
    use mac::canvas::Shown;
    use mac::choose::WindowInfo;
    use mac::views::{Events, View};
    use mac::{Content, MacCanvas};
    use objc2::MainThreadMarker;
    use objc2_foundation::NSPoint;
    use system::{Action, Button, Canvas, Dialog, Drag, Dragged, Event, Face, GameWindow, Rect, RoundedBox, ScrollArea, Shape, Size, Text, Wheel};

    type Done = Result<(), String>;

    macro_rules! check {
        ($what:expr) => {
            if !$what {
                return Err(format!("line {}: {}", line!(), stringify!($what)));
            }
        };
    }

    macro_rules! same {
        ($one:expr, $other:expr) => {
            let (one, other) = ($one, $other);
            if one != other {
                return Err(format!("line {}: {one:?} is not {other:?}", line!()));
            }
        };
    }

    /// A name, the reason why a person must start it, if so, and the test.
    type Test = (&'static str, Option<&'static str>, fn() -> Done);

    const TESTS: [Test; 11] = [
        ("a_button_tells_of_the_press_and_the_drag_it_had_when_pressed", None, a_button_tells),
        ("a_drag_that_is_ended_for_the_player_ends_where_it_was", None, a_drag_is_let_go),
        ("a_dialog_and_the_drawing_do_nothing_with_the_mouse", None, others_do_nothing),
        ("a_scroll_area_hands_on_the_wheel", None, a_scroll_area_hands_on_the_wheel),
        ("a_picture_of_nothing_is_clear", None, nothing_is_clear),
        ("widths_do_not_change_when_asked_again", None, widths_stay),
        ("the_overlay_s_windows_lie_in_their_order", WINDOWS, windows_in_order),
        ("what_is_not_shown_is_put_away", WINDOWS, put_away),
        ("the_overlay_hides_with_the_game", WINDOWS, hides_with_the_game),
        ("measures_are_kept_in_points", WINDOWS, measures),
        ("a_person_tries_the_buttons_over_the_game", Some("needs the game open, and a person who clicks"), by_hand),
    ];
    const WINDOWS: Option<&str> = Some("puts windows on the desktop for a moment");

    pub fn run() -> ExitCode {
        let words: Vec<String> = std::env::args().skip(1).collect();
        let has = |word: &str| words.iter().any(|given| given == word);
        let filters: Vec<_> = words.iter().filter(|word| !word.starts_with("--")).collect();
        let asked = |name: &str| filters.is_empty() || filters.iter().any(|filter| name.contains(filter.as_str()));
        let mut failed = 0;
        for (name, reason, test) in TESTS.into_iter().filter(|(name, ..)| asked(name)) {
            if has("--list") {
                println!("{name}: test");
                continue;
            }
            let wanted = has("--include-ignored") || has("--ignored") == reason.is_some();
            let result = match (wanted, reason) {
                (false, Some(reason)) => format!("ignored, {reason}"),
                (false, None) => continue,
                (true, _) => test().map_or_else(
                    |why| {
                        failed += 1;
                        format!("FAILED: {why}")
                    },
                    |()| "ok".to_owned(),
                ),
            };
            println!("test {name} ... {result}");
        }
        if failed == 0 { ExitCode::SUCCESS } else { ExitCode::FAILURE }
    }

    fn view() -> Result<(Rc<Events>, objc2::rc::Retained<View>), String> {
        let events = Rc::<Events>::default();
        let view = View::new(MainThreadMarker::new().ok_or("not on the main thread")?, &events);
        Ok((events, view))
    }

    fn taken(events: &Events) -> Vec<Event> {
        events.borrow_mut().drain(..).collect()
    }

    fn button(x: f64, y: f64, width: f64, height: f64, name: &str) -> Button {
        Button::new(x, y, width, height, name, Action::Fold(name.to_owned()))
    }

    fn card(name: &str) -> Drag {
        Drag { what: Dragged::Card(name.to_owned()), x: 0.0, y: 0.0, scale: 1.0 }
    }

    fn a_button_tells() -> Done {
        let (events, view) = view()?;
        view.put(Content::Button(Button { drag: Some(card("one")), ..button(0.0, 0.0, 10.0, 10.0, "one") }), 2.0);
        view.dragged(NSPoint::new(1.0, 1.0), false); // not pressed yet
        same!(taken(&events), []);
        view.pressed(NSPoint::new(100.0, 100.0));
        same!(taken(&events), [Event::Pressed(Action::Fold("one".to_owned()))]);
        view.put(Content::Button(button(0.0, 0.0, 10.0, 10.0, "two")), 2.0); // another button takes its place while the mouse is down
        view.dragged(NSPoint::new(110.0, 96.0), false);
        view.dragged(NSPoint::new(90.0, 100.0), true);
        view.dragged(NSPoint::new(0.0, 0.0), true); // let go before
        let moved = |dx, dy, done| Event::Dragged { drag: card("one"), dx, dy, done };
        same!(taken(&events), [moved(5.0, 2.0, false), moved(-5.0, 0.0, true)]);
        view.pressed(NSPoint::new(0.0, 0.0));
        view.dragged(NSPoint::new(5.0, 5.0), true); // this one cannot be dragged
        same!(taken(&events), [Event::Pressed(Action::Fold("two".to_owned()))]);
        Ok(())
    }

    fn a_drag_is_let_go() -> Done {
        let (events, view) = view()?;
        view.put(Content::Button(Button { drag: Some(card("one")), ..button(0.0, 0.0, 10.0, 10.0, "one") }), 1.0);
        view.let_go(); // nothing is pressed
        same!(taken(&events), []);
        view.pressed(NSPoint::new(100.0, 100.0));
        view.dragged(NSPoint::new(110.0, 96.0), false);
        taken(&events);
        view.let_go();
        view.dragged(NSPoint::new(0.0, 0.0), true); // the mouse is let go later, and nothing is told a second time
        same!(taken(&events), [Event::Dragged { drag: card("one"), dx: 10.0, dy: 4.0, done: true }]);
        Ok(())
    }

    fn others_do_nothing() -> Done {
        let (events, view) = view()?;
        for content in [Content::Nothing, Content::Shapes(vec![Text::new(0.0, 0.0, "a").into()]), Content::Dialog(Dialog::new(0.0, 0.0, 9.0, 9.0, Vec::new()))] {
            view.put(content, 1.0);
            view.pressed(NSPoint::new(0.0, 0.0));
            view.dragged(NSPoint::new(5.0, 5.0), true);
            view.turned(1.0);
        }
        same!(taken(&events), []);
        Ok(())
    }

    fn wheel() -> Wheel {
        Wheel { card: "card".to_owned(), most: 9 }
    }

    fn a_scroll_area_hands_on_the_wheel() -> Done {
        let (events, view) = view()?;
        view.put(Content::Scroll(wheel()), 1.0);
        view.pressed(NSPoint::new(0.0, 0.0));
        view.dragged(NSPoint::new(5.0, 5.0), true);
        view.turned(1.0);
        view.turned(-0.25);
        let turned = |steps| Event::Turned { wheel: wheel(), steps };
        same!(taken(&events), [turned(-1.0), turned(0.25)]);
        Ok(())
    }

    fn nothing_is_clear() -> Done {
        let drawn = |content| mac::in_memory(content, (12, 8), 1.0, 2).ok_or("nothing was drawn");
        for content in [Content::Nothing, Content::Scroll(wheel())] {
            let pixels = drawn(content)?;
            same!((pixels.width(), pixels.height()), (24, 16));
            check!(pixels.view().rows().flatten().all(|pixel| *pixel == [0; 4]));
        }
        check!(drawn(Content::EmptyButton)?.view().rows().flatten().all(|&[.., opacity]| opacity > 0));
        Ok(())
    }

    /// Python found that macOS gives nothing for a font that was let go and is asked for again; without keeping them this failed after some hundred texts.
    fn widths_stay() -> Done {
        let sizes: Vec<f64> = (0..20).map(|step| 8.0 + f64::from(step) * 1.25).collect();
        let widths = |text: &str| mac::text_widths(sizes.iter().map(|&size| (text, Face::Mono, 400, size)));
        let first = widths("0");
        for number in 0..100 {
            let now = widths(&format!("{number:02}"));
            check!(now.iter().zip(&first).all(|(now, one)| (now - 2.0 * one).abs() < 1e-6 && *now > 0.0));
        }
        Ok(())
    }

    const GAME: u64 = 987_654;

    fn game() -> GameWindow {
        let screen = Rect { x: 100.0, y: 100.0, width: 800.0, height: 600.0 };
        GameWindow { id: GAME, owner: "nobody".to_owned(), title: "made up".to_owned(), screen, drawing: Size { width: 800, height: 600 }, frame: None }
    }

    /// A made-up game on the screen, which nothing covers.
    fn uncovered(_id: u64) -> Option<(WindowInfo, bool)> {
        Some((WindowInfo { on_screen: true, layer: Some(0), ..WindowInfo::default() }, false))
    }

    fn settings(with_dialog: bool) -> Vec<Shape> {
        let mut shapes: Vec<Shape> = (0..3).map(|n| button(110.0 + 10.0 * f64::from(n), 110.0, 30.0, 20.0, "b").into()).collect();
        shapes.push(RoundedBox::new(100.0, 100.0, 200.0, 224.0).into());
        shapes.push(ScrollArea { x: 100.0, y: 124.0, width: 200.0, height: 200.0, wheel: wheel() }.into());
        if with_dialog {
            let inside = vec![button(100.0, 100.0, 300.0, 20.0, "title").into(), Text::new(104.0, 130.0, "Plugins").into(), button(110.0, 160.0, 60.0, 20.0, "Stop").into()];
            shapes.push(Dialog::new(100.0, 100.0, 300.0, 200.0, inside).into());
        }
        shapes
    }

    fn of<'a>(state: &'a [Shown], kind: &str) -> Vec<&'a Shown> {
        state.iter().filter(|shown| shown.kind == kind).collect()
    }

    /// From front to back: the dialog's buttons, the dialog, the buttons, the scroll area, the drawing. Of the buttons the first is in front.
    fn windows_in_order() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        for _ in 0..2 {
            canvas.show(&game(), &settings(true)); // every drawing puts them in order again
            let state = canvas.state();
            let order: Vec<_> = ["dialog button", "dialog", "button", "scroll", "drawing"].iter().flat_map(|kind| of(&state, kind)).map(|shown| shown.from_front).collect();
            same!(order.len(), 8);
            check!(order.iter().all(Option::is_some) && order.is_sorted());
            check!(state.iter().all(|shown| shown.visible && shown.takes_mouse == (shown.kind != "drawing")));
            let place = |kind| of(&state, kind).first().map(|shown| shown.place);
            same!(place("dialog"), Some(Rect { x: 200.0, y: 200.0, width: 300.0, height: 200.0 }));
            same!(place("scroll"), Some(Rect { x: 200.0, y: 224.0, width: 200.0, height: 200.0 }));
            same!(place("drawing"), Some(game().screen));
        }
        canvas.close();
        check!(canvas.state().iter().all(|shown| !shown.visible));
        Ok(())
    }

    fn put_away() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        canvas.show(&game(), &settings(true));
        canvas.show(&game(), &settings(false));
        let state = canvas.state();
        check!(of(&state, "dialog").iter().chain(&of(&state, "dialog button")).all(|shown| !shown.visible));
        check!(of(&state, "button").iter().chain(&of(&state, "scroll")).all(|shown| shown.visible));
        canvas.show(&game(), &[]);
        same!(canvas.state().iter().filter(|shown| shown.visible).map(|shown| shown.kind).collect::<Vec<_>>(), ["drawing"]);
        canvas.hide();
        check!(canvas.state().iter().all(|shown| !shown.visible));
        canvas.close();
        Ok(())
    }

    fn hides_with_the_game() -> Done {
        for game_window in [|_| None, |_| Some((WindowInfo::default(), false))] as [mac::canvas::Look; 2] {
            let mut canvas = MacCanvas::over(game_window)?;
            canvas.show(&game(), &settings(true));
            check!(canvas.state().iter().all(|shown| !shown.visible));
            canvas.close();
        }
        Ok(())
    }

    fn measures() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        let points = mac::text_widths([("abc", Face::System, 400, 12.0)]).first().copied().unwrap_or_default();
        same!(canvas.measure("abc", 12.0, Face::System, 400, 1.0), points);
        same!(canvas.measure("abc", 8.0, Face::System, 400, 1.5), points / 1.5);
        check!(canvas.pointer().is_some());
        canvas.close();
        Ok(())
    }

    /// Shows a button and a card over the real game for half a minute, and prints what was done with them.
    fn by_hand() -> Done {
        let finder = mac::MacWindowFinder;
        let window = system::WindowFinder::find_game_window(&finder).map_err(|error| error.to_string())?.ok_or("open the game first")?;
        let mut canvas = MacCanvas::new()?;
        println!("Click \"Press me\", drag it, turn the wheel over the box, and click beside them into the game. This ends after 30 seconds.");
        let shapes = [
            Button { drag: Some(card("Press me")), ..button(60.0, 60.0, 90.0, 24.0, "Press me") }.into(),
            RoundedBox { fill: Some(system::Colour::new(32, 48, 64)), large: 10.0, small: 2.0, ..RoundedBox::new(60.0, 100.0, 200.0, 100.0) }.into(),
            ScrollArea { x: 60.0, y: 100.0, width: 200.0, height: 100.0, wheel: wheel() }.into(),
        ];
        let begun = std::time::Instant::now();
        while begun.elapsed() < Duration::from_secs(30) {
            if let Some(now) = system::WindowFinder::refresh(&finder, &window).map_err(|error| error.to_string())? {
                canvas.show(&now, &shapes);
            }
            canvas.wait(Duration::from_millis(100), &mut |event| println!("{event:?}"));
        }
        canvas.close();
        Ok(())
    }
}
