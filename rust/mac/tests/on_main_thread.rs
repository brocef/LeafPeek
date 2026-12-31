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
    use std::collections::BTreeMap;
    use std::process::ExitCode;
    use std::rc::Rc;
    use std::sync::atomic::{AtomicBool, Ordering};
    use std::time::{Duration, Instant};

    use leafpeek_mac as mac;
    use mac::canvas::Shown;
    use mac::choose::WindowInfo;
    use mac::keeping::{LASTS, Why};
    use mac::views::{Events, View};
    use mac::{Content, MacCanvas};
    use objc2::rc::Retained;
    use objc2::{MainThreadMarker, MainThreadOnly};
    use objc2_app_kit::{NSBackingStoreType, NSPanel, NSWindow, NSWindowNumberListOptions, NSWindowStyleMask};
    use objc2_foundation::{NSPoint, NSRect, NSSize};
    use system::{
        Action, Button, Canvas, Colour, Cover, Dialog, Dot, Drag, Dragged, Event, Face, GameWindow, Line, Outline, Picture, Rect, RoundedBox, ScrollArea, Shape, Size, Text, Wheel,
    };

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

    const TESTS: [Test; 22] = [
        ("a_button_tells_of_the_press_and_the_drag_it_had_when_pressed", None, a_button_tells),
        ("a_drag_that_is_ended_for_the_player_ends_where_it_was", None, a_drag_is_let_go),
        ("a_dialog_and_the_drawing_do_nothing_with_the_mouse", None, others_do_nothing),
        ("a_scroll_area_hands_on_the_wheel", None, a_scroll_area_hands_on_the_wheel),
        ("a_picture_of_nothing_is_clear", None, nothing_is_clear),
        ("the_part_that_is_covered_holds_all_that_is_drawn_on_the_same_pixels", None, a_part_holds_all),
        ("widths_do_not_change_when_asked_again", None, widths_stay),
        ("the_overlay_s_windows_lie_in_their_order", WINDOWS, windows_in_order),
        ("what_is_not_shown_is_put_away", WINDOWS, put_away),
        ("the_overlay_hides_with_the_game", WINDOWS, hides_with_the_game),
        ("the_drawing_covers_no_more_than_its_shapes_while_it_is_told_so", WINDOWS, covers_its_shapes),
        ("a_drawing_that_covers_a_part_is_kept_and_follows_a_drag", WINDOWS, a_part_is_kept),
        ("measures_are_kept_in_points", WINDOWS, measures),
        ("what_is_kept_is_not_drawn_again_until_the_safety_drawing", WINDOWS, kept_is_not_drawn),
        ("a_window_that_came_to_the_front_is_put_back_in_its_order", WINDOWS, kept_in_order),
        ("a_window_that_was_moved_has_all_shown_again", WINDOWS, moved_is_shown_again),
        ("a_window_that_was_taken_away_has_all_shown_again", WINDOWS, taken_away_is_shown_again),
        ("what_is_kept_goes_below_a_window_that_covers_the_game_and_back", WINDOWS, kept_below_a_cover),
        ("with_the_game_gone_what_was_kept_hides_and_a_drag_ends", WINDOWS, gone_hides),
        ("what_has_not_drawn_yet_is_not_kept", WINDOWS, not_drawn_is_not_kept),
        ("what_lacked_something_is_not_kept", WINDOWS, lacking_is_not_kept),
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
        for content in [Content::Nothing, Content::Shapes(vec![Text::new(0.0, 0.0, "a").into()], (0.0, 0.0)), Content::Dialog(Dialog::new(0.0, 0.0, 9.0, 9.0, Vec::new()))] {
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

    /// One of every kind that is drawn, each with a colour of its own that is not see-through, at places with fractions.
    fn one_of_each(x: f64, y: f64) -> Vec<Shape> {
        let red = Colour::new(255, 0, 0);
        let pixels = std::sync::Arc::new(picture::Pixels::by_rows(4, 4, |_, row| row.fill([9, 99, 199, 255])));
        let text = |text: &str| Text { colour: red, ..Text::new(x, y, text) };
        vec![
            RoundedBox { fill: Some(red), large: 6.0, small: 2.0, border: Some(Colour::WHITE), ..RoundedBox::new(x, y, 40.3, 20.7) }.into(),
            Outline::new(x, y, 30.4, 12.2).into(),
            Outline { thickness: Some(3.0), dash: 4.0, ..Outline::new(x, y, 30.4, 12.2) }.into(),
            Line::new(x, y, x + 25.0, y).into(),
            Line { thickness: Some(5.0), ..Line::new(x + 25.0, y, x, y + 14.0) }.into(),
            Dot { fill: Some(red), ring: Some(Colour::WHITE), ..Dot::new(x, y, 11.3) }.into(),
            Picture::new(x, y, 9.5, 9.5, pixels).into(),
            text("WjÅg|").into(),
            Text { backed: false, face: Face::System, weight: 700, size: 17.0, ..text("fjÅgW") }.into(),
            Text { right: true, ..text("WjÅg|") }.into(),
            Text { line: 24.0, background: Some(red), ..text("WjÅg|") }.into(),
            Text { line: 5.0, ..text("WjÅg|") }.into(), // higher than its line
        ]
    }

    /// The letters' sizes are macOS' own here. Each shape is drawn over a whole game and in its part alone: beside the part nothing is drawn, and in it the same.
    fn a_part_holds_all() -> Done {
        const GAME: (usize, usize) = (240, 160);
        for scale in [1.0, 1.5, 2.0 / 3.0] {
            for shape in one_of_each(60.35 / scale, 50.6 / scale) {
                let shapes = vec![shape.clone()];
                let part = mac::covering::part(&shapes, (GAME.0 as f64, GAME.1 as f64), scale, |text| mac::text_size(text, scale));
                let (left, top, width, height) = (part.x as usize, part.y as usize, part.width as usize, part.height as usize);
                check!(width * height < GAME.0 * GAME.1 / 4);
                let whole = mac::in_memory(Content::Shapes(shapes.clone(), (0.0, 0.0)), GAME, scale, 2).ok_or("nothing was drawn")?;
                let alone = mac::in_memory(Content::Shapes(shapes, (part.x, part.y)), (width, height), scale, 2).ok_or("nothing was drawn")?;
                let mut drawn = 0;
                for (y, row) in whole.view().rows().enumerate() {
                    for (x, pixel) in row.iter().enumerate() {
                        let inside = (2 * left..2 * (left + width)).contains(&x) && (2 * top..2 * (top + height)).contains(&y);
                        let wanted = if inside { alone.view().row(y - 2 * top).get(x - 2 * left).copied().unwrap_or_default() } else { [0; 4] };
                        if pixel.iter().zip(&wanted).any(|(one, other)| one.abs_diff(*other) > 1) {
                            return Err(format!("scale {scale}, {shape:?}: at {x}, {y} the game has {pixel:?} and the part {part:?} {wanted:?}"));
                        }
                        drawn += usize::from(pixel[3] > 0);
                    }
                }
                check!(drawn > 0);
            }
        }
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

    /// Whether they lie so, from front to back: the dialog's buttons, the dialog, the buttons, the scroll area, the drawing. Of the buttons the first is in
    /// front.
    fn in_order(state: &[Shown]) -> bool {
        let order: Vec<_> = ["dialog button", "dialog", "button", "scroll", "drawing"].iter().flat_map(|kind| of(state, kind)).map(|shown| shown.from_front).collect();
        order.len() == 8 && order.iter().all(Option::is_some) && order.is_sorted()
    }

    fn windows_in_order() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        for _ in 0..2 {
            canvas.show(&game(), &settings(true)); // every drawing puts them in order again
            let state = canvas.state();
            check!(in_order(&state));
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

    /// From the shapes' part to the whole game and back, with the same shapes.
    fn covers_its_shapes() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        let place = |canvas: &MacCanvas| of(&canvas.state(), "drawing").first().map(|shown| shown.place);
        for _ in 0..2 {
            canvas.cover(Cover::Shapes);
            canvas.show(&game(), &settings(true));
            same!(place(&canvas), Some(Rect { x: 198.0, y: 198.0, width: 204.0, height: 228.0 }));
            check!(in_order(&canvas.state()));
            canvas.cover(Cover::Game);
            canvas.show(&game(), &settings(true));
            same!(place(&canvas), Some(game().screen));
        }
        canvas.cover(Cover::Shapes);
        canvas.show(&game(), &[]);
        same!(place(&canvas), Some(Rect { x: 100.0, y: 100.0, width: 1.0, height: 1.0 }));
        canvas.close();
        Ok(())
    }

    fn a_part_is_kept() -> Done {
        let mut canvas = MacCanvas::over(uncovered)?;
        canvas.cover(Cover::Shapes);
        // The game is drawn at 1.25. The third has the size of the second at another place; for the last the game itself has moved
        for (x, moved, left, width) in [(100.0, 0.0, 123.0, 104.0), (103.4, 0.0, 127.0, 105.0), (250.0, 0.0, 310.0, 105.0), (250.0, 40.0, 310.0, 105.0)] {
            let mut game = between_points();
            game.screen.x += moved;
            canvas.show(&game, &[RoundedBox { fill: Some(Colour::WHITE), ..RoundedBox::new(x, 50.0, 80.0, 20.0) }.into()]);
            let place = of(&canvas.state(), "drawing").first().map(|shown| shown.place).ok_or("no drawing")?;
            // macOS may put a window on whole points
            let near = |one: f64, other: f64| (one - other).abs() <= 1.0;
            check!(near(place.x, game.screen.x + left) && near(place.y, game.screen.y + 60.0) && near(place.width, width) && near(place.height, 30.0));
            let begun = Instant::now();
            while !canvas.keep(&game) {
                check!(canvas.why() == Some(Why::NotDrawn) && begun.elapsed() < Duration::from_secs(1));
                canvas.wait(Duration::from_millis(5), &mut |_| {});
            }
        }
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

    /// The made-up game at a place with fractions and at a scale, so that nearly no window stands on whole points.
    fn between_points() -> GameWindow {
        GameWindow { screen: Rect { x: 100.3, y: 100.6, width: 1000.0, height: 750.0 }, ..game() }
    }

    /// A canvas that shows the settings window, once every window in use has drawn. A wait lets macOS draw; the limit only makes the test fail.
    fn drawn(look: mac::canvas::Look) -> Result<MacCanvas, String> {
        let mut canvas = MacCanvas::over(look)?;
        canvas.show(&between_points(), &settings(true));
        let begun = Instant::now();
        while !canvas.keep(&between_points()) {
            if canvas.why() != Some(Why::NotDrawn) || begun.elapsed() > Duration::from_secs(1) {
                return Err(format!("not kept: {:?}", canvas.why()));
            }
            canvas.wait(Duration::from_millis(5), &mut |_| {});
        }
        Ok(canvas)
    }

    fn kept_is_not_drawn() -> Done {
        let begun = Instant::now();
        let mut canvas = drawn(uncovered)?;
        let before = canvas.drawings();
        same!(before.len(), 8);
        let mut took = Vec::new();
        for _ in 0..20 {
            let asked = Instant::now();
            let keeps = canvas.keep(&between_points());
            took.push(asked.elapsed());
            check!(keeps);
            canvas.wait(Duration::from_millis(5), &mut |_| {}); // here macOS would draw
        }
        same!(canvas.drawings(), before);
        check!(begun.elapsed() < LASTS);
        while canvas.keep(&between_points()) {
            check!(begun.elapsed() < LASTS * 2);
            canvas.wait(Duration::from_millis(50), &mut |_| {});
        }
        same!(canvas.why(), Some(Why::Old));
        check!(begun.elapsed() >= LASTS);
        let asked = Instant::now();
        canvas.show(&between_points(), &settings(true));
        let shown = asked.elapsed();
        canvas.wait(Duration::from_millis(1), &mut |_| {});
        took.sort();
        println!(
            "8 windows: the middle keep took {:?}, one show {shown:?}, and with a wait of 1 ms in which macOS draws {:?}",
            took.get(10).copied().unwrap_or_default(),
            asked.elapsed()
        );
        canvas.close();
        check!(!canvas.keep(&between_points()));
        Ok(())
    }

    fn kept_in_order() -> Done {
        let mut canvas = drawn(uncovered)?;
        check!(in_order(&canvas.state()));
        for number in 0..canvas.state().len() {
            canvas.bring_to_front(number);
            check!(in_order(&canvas.state()) == (number == 6)); // the first button of the dialog lies in front as it is
            check!(canvas.keep(&between_points()));
            check!(in_order(&canvas.state()));
        }
        canvas.close();
        Ok(())
    }

    fn moved_is_shown_again() -> Done {
        for number in 0..8 {
            let mut canvas = drawn(uncovered)?;
            let before = canvas.state();
            canvas.nudge(number, 3.0);
            check!(canvas.state() != before);
            check!(!canvas.keep(&between_points()));
            same!(canvas.why(), Some(Why::Elsewhere));
            canvas.show(&between_points(), &settings(true));
            same!(canvas.state(), before);
            canvas.close();
        }
        Ok(())
    }

    fn taken_away_is_shown_again() -> Done {
        let mut canvas = drawn(uncovered)?;
        let before = canvas.state();
        for number in 0..before.len() {
            canvas.take_away(number);
            check!(!canvas.keep(&between_points()));
            same!(canvas.why(), Some(Why::NotVisible));
            canvas.show(&between_points(), &settings(true));
            check!(canvas.state() == before);
        }
        canvas.close();
        Ok(())
    }

    /// The layer of the two windows of `kept_below_a_cover`. It is above the ordinary one, so that an overlay that forgets it lies below the game.
    const LAYER: i64 = 3;
    static COVERED: AtomicBool = AtomicBool::new(false);

    fn covered_or_not(_id: u64) -> Option<(WindowInfo, bool)> {
        Some((WindowInfo { on_screen: true, layer: Some(LAYER), ..WindowInfo::default() }, COVERED.load(Ordering::SeqCst)))
    }

    /// A small window of the test's own, in front of the others of its layer.
    fn own_window(main: MainThreadMarker) -> Retained<NSPanel> {
        let (style, place) = (NSWindowStyleMask::Borderless | NSWindowStyleMask::NonactivatingPanel, NSRect::new(NSPoint::new(100.0, 100.0), NSSize::new(40.0, 40.0)));
        let window = NSPanel::initWithContentRect_styleMask_backing_defer(NSPanel::alloc(main), place, style, NSBackingStoreType::Buffered, false);
        // SAFETY: with false, closing the window does not let go of it a second time; `Retained` does that alone.
        unsafe { window.setReleasedWhenClosed(false) };
        window.setHidesOnDeactivate(false);
        window.setLevel(LAYER as isize);
        window.orderFrontRegardless();
        window
    }

    /// Uncovered, all of the overlay lies above both windows. Covered, it lies above the game and below what covers it. `keep` alone does both.
    fn kept_below_a_cover() -> Done {
        let main = MainThreadMarker::new().ok_or("not the main thread")?;
        let (own_game, cover) = (own_window(main), own_window(main));
        let over = GameWindow { id: own_game.windowNumber() as u64, ..between_points() };
        COVERED.store(false, Ordering::SeqCst);
        let mut canvas = MacCanvas::over(covered_or_not)?;
        canvas.show(&over, &settings(true));
        canvas.wait(Duration::from_millis(5), &mut |_| {});
        for covered in [false, true, false, true] {
            COVERED.store(covered, Ordering::SeqCst);
            let begun = Instant::now();
            while !canvas.keep(&over) {
                check!(canvas.why() == Some(Why::NotDrawn) && begun.elapsed() < Duration::from_secs(1));
                canvas.wait(Duration::from_millis(5), &mut |_| {});
            }
            let state = canvas.state();
            check!(in_order(&state));
            let from_front = |window: &NSWindow| {
                let numbers = NSWindow::windowNumbersWithOptions(NSWindowNumberListOptions(0), main)?;
                numbers.iter().position(|number| number.as_isize() == window.windowNumber())
            };
            let (below, above) = (from_front(&own_game).ok_or("no game")?, from_front(&cover).ok_or("no cover")?);
            check!(state.iter().filter_map(|shown| shown.from_front).all(|at| at < below && (at > above) == covered));
        }
        canvas.close();
        cover.close();
        own_game.close();
        Ok(())
    }

    static THERE: AtomicBool = AtomicBool::new(true);

    /// The made-up game while `THERE` says so.
    fn sometimes(id: u64) -> Option<(WindowInfo, bool)> {
        uncovered(id).filter(|_| THERE.load(Ordering::SeqCst))
    }

    fn gone_hides() -> Done {
        THERE.store(true, Ordering::SeqCst);
        let mut canvas = MacCanvas::over(sometimes)?;
        let shapes = [Button { drag: Some(card("one")), ..button(10.0, 10.0, 60.0, 20.0, "one") }.into()];
        canvas.show(&between_points(), &shapes);
        canvas.press(1);
        THERE.store(false, Ordering::SeqCst);
        check!(canvas.keep(&between_points()));
        check!(canvas.state().iter().all(|shown| !shown.visible));
        let mut events = Vec::new();
        canvas.wait(Duration::ZERO, &mut |event| events.push(event));
        check!(matches!(events.as_slice(), [Event::Pressed(_), Event::Dragged { done: true, .. }]));
        THERE.store(true, Ordering::SeqCst);
        check!(!canvas.keep(&between_points()));
        same!(canvas.why(), Some(Why::NotShown));
        canvas.show(&between_points(), &shapes);
        check!(canvas.state().iter().all(|shown| shown.visible));
        canvas.close();
        Ok(())
    }

    fn not_drawn_is_not_kept() -> Done {
        let mut canvas = drawn(uncovered)?;
        canvas.show(&between_points(), &settings(true));
        check!(!canvas.keep(&between_points())); // macOS draws only in a wait
        same!(canvas.why(), Some(Why::NotDrawn));
        canvas.close();
        Ok(())
    }

    fn lacking_is_not_kept() -> Done {
        let mut canvas = drawn(uncovered)?;
        canvas.lack();
        check!(!canvas.keep(&between_points()));
        same!(canvas.why(), Some(Why::Lacked));
        // The note of an earlier drawing does not count for a new one
        canvas.lack();
        canvas.show(&between_points(), &settings(true));
        check!(!canvas.keep(&between_points()));
        same!(canvas.why(), Some(Why::NotDrawn));
        canvas.close();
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

    /// Shows a button and a card over the real game for half a minute, and prints what was done with them. As the overlay's loop does, it shows them again only
    /// when the canvas cannot keep them. How often that was, and why, comes at the end: a `keep` that always says false looks right, and spares nothing.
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
        let begun = Instant::now();
        let (mut shown, mut counts) = (None, BTreeMap::<String, usize>::new());
        while begun.elapsed() < Duration::from_secs(30) {
            if let Some(now) = system::WindowFinder::refresh(&finder, &window).map_err(|error| error.to_string())? {
                let same = shown.as_ref() == Some(&now);
                let keeps = same && canvas.keep(&now);
                let what = if keeps { "kept".to_owned() } else { canvas.why().filter(|_| same).map_or("shown: a new place".to_owned(), |why| format!("shown: {why:?}")) };
                *counts.entry(what).or_default() += 1;
                if !keeps {
                    canvas.show(&now, &shapes);
                }
                shown = Some(now);
            }
            canvas.wait(Duration::from_millis(100), &mut |event| println!("{event:?}"));
        }
        canvas.close();
        println!("{counts:?}");
        check!(counts.contains_key("kept"));
        Ok(())
    }
}
