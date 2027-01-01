//! Drawing on top of the game's window (docs/design.md, section 12.8). Follows the class `Overlay` in `leafpeek/overlay.py`.
//!
//! A program gives a function that returns shapes, placed in pixels of the game's picture. The overlay follows the game's window. It lets every click and
//! key through to the game, except clicks on its own buttons and inside a `Dialog`, never takes the keyboard, and is not in LeafPeek's own pictures.

use std::cell::RefCell;
use std::collections::BTreeMap;
use std::io;
use std::panic::{AssertUnwindSafe, catch_unwind, resume_unwind};
use std::sync::Arc;
use std::time::Duration;

use look::{Face, Tone};
use system::{Canvas, Cover, Event, GameWindow, Shape, Text, WindowFinder, canvas_scale};
use types::broke::caught;

use crate::Measure;
use crate::ink::ink_of;

/// Seconds between searches for the game's window.
const SEARCH: f64 = 2.0;
/// Seconds after which the canvas is asked again to look at the game while the shapes and the place stay the same, so that it stays above the game and goes when
/// the game does. It draws them again only where it has to. New ones are handed over at once.
const SAME: f64 = 0.1;
/// The longest rest after a drawing for how long it took, in seconds.
const LONGEST_REST: f64 = 0.1;
/// Seconds before the log tells again that LeafPeek's own code broke at a place where it also worked meanwhile.
const TELL_AGAIN: f64 = 60.0;

/// What a drawing function can ask of the canvas.
pub struct Ask<'a> {
    /// How wide a text is drawn, at the scale of the drawing under way.
    pub measure: Measure<'a>,
    /// Where the mouse pointer is, in pixels of the game's picture as it is drawn now; None when that is not known. It is read on this computer only, and only
    /// read: the pointer is never moved and nothing is sent.
    pub pointer: &'a dyn Fn() -> Option<(f64, f64)>,
}

/// Why the shapes could not be made.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Mistake {
    /// Python's name for this kind of error.
    pub kind: String,
    /// What it says. It can hold what was to be drawn.
    pub text: String,
    /// Where it was, for a log that must not have its text.
    pub at: String,
}

impl Mistake {
    fn of_value(text: impl Into<String>, at: &str) -> Self {
        Self { kind: "ValueError".to_string(), text: text.into(), at: at.to_string() }
    }
}

/// For shapes that are placed in another picture than the game's own, as one that a browser shares. Before each drawing it gets the game's window and how
/// many pixels its screen has for one unit of the window's places (None when that is not known), and gives the window with that picture's place and size, and how much of it
/// the overlay may cover.
pub type Place<'a> = &'a mut dyn FnMut(&GameWindow, Option<f64>) -> (GameWindow, Cover);

/// Makes the shapes of one drawing.
pub type Draw<'a> = &'a mut dyn FnMut(&Ask) -> Result<Vec<Shape>, Mistake>;

/// The program round an overlay that runs on its own.
pub trait Program {
    /// The time in seconds from any fixed moment.
    fn now(&self) -> f64;

    /// Whether the overlay is to end; asked before each drawing.
    fn ends(&mut self) -> bool;

    /// The time from one drawing to the next; asked at each, since it can change while the overlay runs.
    fn pace(&self) -> Duration;

    fn shapes(&mut self, ask: &Ask) -> Result<Vec<Shape>, Mistake>;

    /// The player pressed, dragged or scrolled something.
    fn act(&mut self, event: Event);

    /// As `Place`: the game's own window, unless the shapes are placed in another picture.
    fn place(&mut self, window: &GameWindow, _backing_scale: Option<f64>) -> (GameWindow, Cover) {
        (window.clone(), Cover::Game)
    }

    /// Writes an error to the log.
    fn log(&mut self, text: &str);
}

/// Where LeafPeek's own code broke, so that the log is not filled by what breaks at every drawing: a place is told once until the work went well again,
/// and even then not twice within a minute, for work that goes well and breaks by turns.
#[derive(Default)]
struct Broken(BTreeMap<String, LastTold>);

struct LastTold {
    at: f64,
    went_well: bool,
}

impl Broken {
    /// Whether the log is to be told of this place now.
    fn tells(&mut self, place: &str, now: f64) -> bool {
        let tells = self.0.get(place).is_none_or(|last| last.went_well && now - last.at >= TELL_AGAIN);
        if tells {
            self.0.insert(place.to_owned(), LastTold { at: now, went_well: false });
        }
        tells
    }

    fn went_well(&mut self) {
        self.0.values_mut().for_each(|last| last.went_well = true);
    }
}

pub struct Overlay {
    windows: Arc<dyn WindowFinder>,
    canvas: RefCell<Box<dyn Canvas>>,
    /// Whether the log gets what an error in the drawing says, which can hold what was to be drawn; else it gets the error's kind and where it was.
    log_words: bool,
    window: Option<GameWindow>,
    /// As last drawn, with the picture's place and size when those are not the game's own.
    shown: Option<GameWindow>,
    /// How much of the game it might cover then.
    cover: Cover,
    /// The shapes that the canvas was last handed, and when it last looked at the game. None while it is hidden.
    drawn: Option<(Vec<Shape>, f64)>,
    search_at: f64,
    /// The last error that was logged.
    error: String,
    /// In a drawing, and in what a button does.
    broken_drawings: Broken,
    broken_buttons: Broken,
}

impl Overlay {
    /// `canvas` is what the platform's `overlay` made, on the program's main thread, where everything here must be called.
    pub fn new(windows: Arc<dyn WindowFinder>, canvas: Box<dyn Canvas>, log_words: bool) -> Self {
        let (broken_drawings, broken_buttons) = Default::default();
        Self {
            windows,
            canvas: RefCell::new(canvas),
            log_words,
            window: None,
            shown: None,
            cover: Cover::default(),
            drawn: None,
            search_at: 0.0,
            error: String::new(),
            broken_drawings,
            broken_buttons,
        }
    }

    /// Finds or follows the game's window, and draws. Gives what is to be written in the log as an error: a mistake in the drawing, once until another one
    /// comes or a drawing goes well. A drawing that breaks in LeafPeek's own code (a panic) is shown and told in the same way, by its place in the code: its own
    /// words can hold what was being drawn. What the canvas shows already is not drawn again: each `SAME` it is asked to look at the game, and is handed the shapes only
    /// when it says that it has to be. The error is the finder's, when the system refuses to measure windows.
    pub fn step(&mut self, now: f64, place: Option<Place>, draw: Draw) -> io::Result<Option<String>> {
        if let Some(window) = &self.window {
            self.window = self.windows.refresh(window)?;
        } else if now >= self.search_at || self.search_at - now > SEARCH {
            // the second after a clock that went back
            self.window = self.windows.find_game_window()?;
            self.search_at = now + SEARCH;
        }
        let Some(window) = &self.window else {
            (self.shown, self.drawn) = (None, None);
            self.canvas.borrow_mut().hide();
            return Ok(None);
        };
        let (shown, cover) = place.map_or_else(|| (window.clone(), Cover::Game), |place| place(window, self.windows.backing_scale(window)));
        let scale = canvas_scale(&shown);
        let measure = |text: &str, size: f64, face: Face, weight: u16| self.canvas.borrow_mut().measure(text, size, face, weight, scale);
        let pointer = || {
            let (x, y) = self.canvas.borrow().pointer()?;
            Some(((x - shown.screen.x) / scale, (y - shown.screen.y) / scale))
        };
        let made = caught(|| draw(&Ask { measure: &measure, pointer: &pointer }).and_then(checked));
        let (shapes, log) = match made {
            Ok(Ok(shapes)) => {
                self.error.clear();
                self.broken_drawings.went_well();
                (shapes, None)
            }
            Ok(Err(mistake)) => self.told(&mistake),
            Err(broke) => {
                let tells = self.broken_drawings.tells(&broke, now);
                (in_red(format!("LeafPeek: {broke}")), tells.then(|| format!("{NOT_MADE}{broke}")))
            }
        };
        let same = self.shown.as_ref() == Some(&shown) && self.cover == cover;
        if let Some((_, looked)) = self.drawn.as_mut().filter(|(drawn, _)| same && *drawn == shapes) {
            if !(0.0..SAME).contains(&(now - *looked)) {
                *looked = now;
                let canvas = self.canvas.get_mut();
                if !canvas.keep(&shown) {
                    canvas.show(&shown, &shapes);
                }
            }
        } else {
            let canvas = self.canvas.get_mut();
            canvas.cover(cover);
            canvas.show(&shown, &shapes);
            (self.shown, self.cover, self.drawn) = (Some(shown), cover, Some((shapes, now)));
        }
        Ok(log)
    }

    /// Shows the overlay until the program ends it, with a drawing at each `Program::pace`. The canvas is hidden and closed in any case, also when LeafPeek's own code
    /// breaks outside a drawing or a button, which goes on to the caller after that. Hiding ends a drag that is still under way, and the program is told so: a
    /// card would else not keep its place.
    pub fn run(&mut self, program: &mut dyn Program) -> io::Result<()> {
        let done = catch_unwind(AssertUnwindSafe(|| self.draw_until_it_ends(program)));
        let hidden = catch_unwind(AssertUnwindSafe(|| {
            self.canvas.get_mut().hide();
            self.wait_and_act(Duration::ZERO, program);
        }));
        self.close();
        self.tell_troubles(program);
        let done = done.unwrap_or_else(|broke| resume_unwind(broke));
        hidden.unwrap_or_else(|broke| resume_unwind(broke));
        done
    }

    fn draw_until_it_ends(&mut self, program: &mut dyn Program) -> io::Result<()> {
        while !program.ends() {
            let now = program.now();
            let program = RefCell::new(&mut *program);
            let mut place = |window: &GameWindow, scale: Option<f64>| program.borrow_mut().place(window, scale);
            let log = self.step(now, Some(&mut place), &mut |ask| program.borrow_mut().shapes(ask))?;
            let program = program.into_inner();
            if let Some(text) = log {
                program.log(&text);
            }
            let took = program.now() - now;
            self.wait_and_act(rest(program.pace(), took), program);
            self.tell_troubles(program); // after the wait, in which a canvas can draw too
        }
        Ok(())
    }

    /// Waits while the system draws, and has the program do what the player asks. What breaks in that does not end the overlay. Follows `Button._safely`.
    fn wait_and_act(&mut self, time: Duration, program: &mut dyn Program) {
        let broken = &mut self.broken_buttons;
        self.canvas.get_mut().wait(time, &mut |event| match caught(|| program.act(event)) {
            Ok(()) => broken.went_well(),
            Err(broke) => {
                if broken.tells(&broke, program.now()) {
                    program.log(&format!("a button of the overlay failed: {broke}"));
                }
            }
        });
    }

    /// Hands what the canvas says of its own troubles to the log: on standard error nobody sees it after a double click.
    fn tell_troubles(&mut self, program: &mut dyn Program) {
        for trouble in self.canvas.get_mut().troubles() {
            program.log(&trouble);
        }
    }

    /// Waits while the system draws, and hands on what the player does.
    pub fn wait(&mut self, time: Duration, act: &mut dyn FnMut(Event)) {
        self.canvas.get_mut().wait(time, act);
    }

    pub fn close(&mut self) {
        self.canvas.get_mut().close();
    }

    /// The window as last drawn, with the picture's place and size; None while there is none.
    pub fn shown(&self) -> Option<&GameWindow> {
        self.shown.as_ref()
    }

    /// The error as the only shape, and what the log gets of it.
    fn told(&mut self, mistake: &Mistake) -> (Vec<Shape>, Option<String>) {
        let text = format!("{}: {}", mistake.kind, mistake.text);
        let logged = if self.log_words { text.clone() } else { format!("{} at {}", mistake.kind, mistake.at) };
        let log = (logged != self.error).then(|| format!("{NOT_MADE}{logged}"));
        self.error = logged;
        (in_red(text), log)
    }
}

/// How long to wait after a drawing that took so many seconds: what is left of the pace, but at least as long as the drawing took. So drawing never takes more
/// than half of the time, until one takes longer than `LONGEST_REST`.
fn rest(pace: Duration, took: f64) -> Duration {
    let took = Duration::try_from_secs_f64(took).unwrap_or_default(); // none for a clock that went back
    pace.saturating_sub(took).max(took.min(Duration::from_secs_f64(LONGEST_REST)))
}

/// What the log says before an error in the drawing.
const NOT_MADE: &str = "the overlay's shapes could not be made: ";

/// An error as the only shape of a drawing.
fn in_red(text: String) -> Vec<Shape> {
    vec![Text { colour: ink_of(Tone::Bad), ..Text::new(8.0, 8.0, text) }.into()]
}

/// The shapes, when all of them can be drawn. Python refuses a wrong shape where it is made.
fn checked(shapes: Vec<Shape>) -> Result<Vec<Shape>, Mistake> {
    for shape in &shapes {
        shape.check().map_err(|wrong| Mistake::of_value(wrong.to_string(), "Shape::check"))?;
    }
    if shapes.iter().filter(|shape| matches!(shape, Shape::Dialog(_))).count() > 1 {
        return Err(Mistake::of_value("only one Dialog can be drawn at a time", "Overlay::step"));
    }
    Ok(shapes)
}

#[cfg(test)]
mod tests {
    use std::sync::Mutex;

    use picture::Pixels;
    use system::{Action, Button, Colour, Dialog, Dot, Drag, Dragged, Line, Outline, Picture, Rect, RoundedBox, ScrollArea, Size, Wheel};

    use super::*;

    /// Finds the game's window once. After that it refuses, or finds it for ever.
    struct NoWindow {
        stays: bool,
    }

    impl WindowFinder for NoWindow {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            Ok(Some(GameWindow {
                id: 1,
                owner: String::new(),
                title: String::new(),
                screen: Rect { x: 0.0, y: 0.0, width: 10.0, height: 10.0 },
                drawing: Size { width: 10, height: 10 },
                frame: None,
            }))
        }

        fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
            if self.stays { Ok(Some(window.clone())) } else { Err(io::Error::other("no measuring")) }
        }
    }

    struct Gone;

    impl WindowFinder for Gone {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            Ok(None)
        }

        fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
            Ok(None)
        }
    }

    /// Notes what it is asked. While it is hidden for the first time a drag ends, as in the Windows canvas; and it has a trouble with its first drawing.
    #[derive(Clone, Default)]
    struct Told(Arc<Mutex<Vec<&'static str>>>);

    impl Told {
        fn tell(&self, what: &'static str) {
            if let Ok(mut told) = self.0.lock() {
                told.push(what);
            }
        }
    }

    impl Canvas for Told {
        fn show(&mut self, _: &GameWindow, _: &[Shape]) {
            self.tell("show");
        }

        fn hide(&mut self) {
            self.tell("hide");
        }

        fn wait(&mut self, _: Duration, act: &mut dyn FnMut(Event)) {
            let ended = self.0.lock().is_ok_and(|told| told.last() == Some(&"hide"));
            self.tell("wait");
            if ended {
                act(Event::Dragged { drag: Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 }, dx: 1.0, dy: 2.0, done: true });
            }
        }

        fn troubles(&mut self) -> Vec<String> {
            let first = self.0.lock().is_ok_and(|told| *told == ["show", "wait"]);
            self.tell("troubles");
            first.then(|| "no picture could be made".to_string()).into_iter().collect()
        }

        fn close(&mut self) {
            self.tell("close");
        }

        fn measure(&mut self, _: &str, _: f64, _: Face, _: u16, _: f64) -> f64 {
            0.0
        }

        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }

    /// Ends after so many drawings, and notes what it is to log and what the player did.
    struct Short(u32, Vec<String>);

    impl Program for Short {
        fn now(&self) -> f64 {
            5.0
        }

        fn ends(&mut self) -> bool {
            self.0 = self.0.saturating_sub(1);
            self.0 == 0
        }

        fn pace(&self) -> Duration {
            Duration::ZERO
        }

        fn shapes(&mut self, _: &Ask) -> Result<Vec<Shape>, Mistake> {
            Err(Mistake { kind: "ValueError".to_string(), text: "a secret".to_string(), at: "here".to_string() })
        }

        fn act(&mut self, event: Event) {
            if let Event::Dragged { dx, dy, done, .. } = event {
                self.1.push(format!("dragged by {dx} and {dy}, done: {done}"));
            }
        }

        fn log(&mut self, text: &str) {
            self.1.push(text.to_string());
        }
    }

    fn run(drawings: u32) -> (io::Result<()>, Vec<&'static str>, Vec<String>) {
        let (canvas, mut program) = (Told::default(), Short(drawings + 1, Vec::new()));
        let ended = Overlay::new(Arc::new(NoWindow { stays: false }), Box::new(canvas.clone()), false).run(&mut program);
        let told = canvas.0.lock().map(|told| told.clone()).unwrap_or_default();
        (ended, told, program.1)
    }

    /// Counts the searches for a game that is not there.
    #[derive(Default)]
    struct Searched(Mutex<u32>);

    impl WindowFinder for Searched {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            self.0.lock().map(|mut count| *count += 1).map_err(|_| io::Error::other("another test broke"))?;
            Ok(None)
        }

        fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
            Ok(None)
        }
    }

    #[test]
    fn a_clock_that_goes_back_does_not_hold_up_the_search_for_the_game() {
        let finder = Arc::new(Searched::default());
        let mut overlay = Overlay::new(Arc::clone(&finder) as Arc<dyn WindowFinder>, Box::new(Told::default()), false);
        let searches = [100.0, 101.0, 102.0, 50.0, 51.0, 52.0].map(|now| {
            assert!(overlay.step(now, None, &mut |_| Ok(Vec::new())).is_ok());
            finder.0.lock().map(|count| *count).unwrap_or_default()
        });
        assert_eq!(searches, [1, 1, 2, 3, 3, 4]);
    }

    #[test]
    fn it_ends_and_closes_its_canvas() {
        let (ended, told, log) = run(1);
        assert!(ended.is_ok());
        assert_eq!(told, ["show", "wait", "troubles", "hide", "wait", "close", "troubles"]);
        // The mistake without its words, which can hold what was to be drawn; the canvas's trouble; and the end of a drag that was under way.
        assert_eq!(log, ["the overlay's shapes could not be made: ValueError at here", "no picture could be made", "dragged by 1 and 2, done: true"]);
    }

    #[test]
    fn a_system_that_does_not_measure_ends_it_and_the_canvas_is_closed() {
        let (ended, told, log) = run(2);
        assert!(ended.is_err());
        assert_eq!(told, ["show", "wait", "troubles", "hide", "wait", "close", "troubles"]);
        assert_eq!(log.last().map(String::as_str), Some("dragged by 1 and 2, done: true"));
    }

    /// What breaks in LeafPeek's own code, and when.
    struct Breaks {
        drawing: fn(u32) -> bool,
        button: bool,
        ends: bool,
        drawings: u32,
        log: Vec<String>,
    }

    impl Program for Breaks {
        fn now(&self) -> f64 {
            f64::from(self.drawings)
        }

        fn ends(&mut self) -> bool {
            assert!(!self.ends, "a secret");
            self.drawings += 1;
            self.drawings > 200
        }

        fn pace(&self) -> Duration {
            Duration::ZERO
        }

        fn shapes(&mut self, ask: &Ask) -> Result<Vec<Shape>, Mistake> {
            (ask.measure)("a", 1.0, Face::System, 500);
            assert!(!(self.drawing)(self.drawings), "a secret");
            Ok(Vec::new())
        }

        fn act(&mut self, _: Event) {
            assert!(!self.button, "a secret");
        }

        fn log(&mut self, text: &str) {
            self.log.push(format!("{}: {text}", self.drawings));
        }
    }

    /// A canvas on which something is dragged in every wait. It keeps the texts that are shown, and the last things that it was asked.
    #[derive(Clone, Default)]
    struct Dragging(Arc<Mutex<(Vec<String>, Vec<&'static str>)>>);

    impl Dragging {
        fn note(&self, what: &'static str, text: Option<String>) {
            if let Ok(mut kept) = self.0.lock() {
                kept.0.extend(text);
                kept.1.push(what);
            }
        }
    }

    impl Canvas for Dragging {
        fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
            self.note("show", shapes.iter().find_map(|shape| if let Shape::Text(text) = shape { Some(text.text.clone()) } else { None }));
        }

        fn hide(&mut self) {
            self.note("hide", None);
        }

        fn wait(&mut self, _: Duration, act: &mut dyn FnMut(Event)) {
            self.note("wait", None);
            act(Event::Dragged { drag: Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 }, dx: 1.0, dy: 2.0, done: true });
        }

        fn close(&mut self) {
            self.note("close", None);
        }

        fn measure(&mut self, _: &str, _: f64, _: Face, _: u16, _: f64) -> f64 {
            0.0
        }

        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }

    /// 200 drawings, one a second: whether it broke, the texts shown, the last three things that the canvas was asked, and the log.
    fn breaking(drawing: fn(u32) -> bool, button: bool, ends: bool) -> (bool, Vec<String>, Vec<&'static str>, Vec<String>) {
        let (canvas, mut program) = (Dragging::default(), Breaks { drawing, button, ends, drawings: 0, log: Vec::new() });
        let mut overlay = Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(canvas.clone()), true);
        let broke = catch_unwind(AssertUnwindSafe(|| overlay.run(&mut program))).is_err();
        let (texts, asked) = canvas.0.lock().map(|kept| kept.clone()).unwrap_or_default();
        (broke, texts, asked.into_iter().rev().take(3).rev().collect(), program.log)
    }

    #[test]
    fn a_drawing_that_breaks_is_shown_and_told_once_without_its_words() {
        let (broke, texts, last, log) = breaking(|_| true, false, false);
        assert!(!broke);
        assert_eq!(texts.len(), 200);
        assert!(texts.iter().all(|text| text.starts_with("LeafPeek: it broke at ") && text.contains("over_the_game.rs:") && !text.contains("secret")));
        assert_eq!(last, ["hide", "wait", "close"]);
        assert!(matches!(log.as_slice(), [one] if one.starts_with("1: the overlay's shapes could not be made: it broke at ") && !one.contains("secret")), "{log:?}");
    }

    #[test]
    fn drawings_that_break_by_turns_are_told_once_a_minute() {
        let (broke, texts, _, log) = breaking(|drawing| drawing % 2 == 0, false, false);
        assert!(!broke);
        assert_eq!(texts.len(), 100);
        let at: Vec<&str> = log.iter().filter_map(|line| line.split(':').next()).collect();
        assert_eq!(at, ["2", "62", "122", "182"]);
    }

    #[test]
    fn a_button_that_breaks_does_not_end_the_overlay() {
        let (broke, texts, last, log) = breaking(|_| false, true, false);
        assert!(!broke && texts.is_empty());
        assert_eq!(last, ["hide", "wait", "close"]);
        assert!(matches!(log.as_slice(), [one] if one.starts_with("1: a button of the overlay failed: it broke at ") && !one.contains("secret")), "{log:?}");
    }

    #[test]
    fn whatever_else_breaks_the_canvas_is_hidden_and_closed() {
        let (broke, _, last, _) = breaking(|_| false, true, true);
        assert!(broke);
        assert_eq!(last, ["hide", "wait", "close"]);
    }

    /// Milliseconds on a clock that only the canvas' waits and the drawings move, and what the canvas was handed when. `keeps` is what `keep` says.
    #[derive(Clone, Default)]
    struct Timed(Arc<Mutex<(u64, Vec<u64>)>>, bool);

    impl Timed {
        fn with<T: Default>(&self, act: impl FnOnce(&mut (u64, Vec<u64>)) -> T) -> T {
            self.0.lock().map(|mut kept| act(&mut kept)).unwrap_or_default()
        }

        fn at(&self) -> u64 {
            self.with(|kept| kept.0)
        }
    }

    impl Canvas for Timed {
        fn show(&mut self, _: &GameWindow, _: &[Shape]) {
            self.with(|kept| kept.1.push(kept.0));
        }

        fn keep(&mut self, _: &GameWindow) -> bool {
            self.1
        }

        fn hide(&mut self) {}

        fn wait(&mut self, time: Duration, _: &mut dyn FnMut(Event)) {
            self.with(|kept| kept.0 += time.as_millis() as u64);
        }

        fn close(&mut self) {}

        fn measure(&mut self, _: &str, _: f64, _: Face, _: u16, _: f64) -> f64 {
            0.0
        }

        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }

    /// Draws for a second at this pace. Each drawing takes `took` milliseconds, and there is something new each `new` milliseconds.
    struct Paced {
        time: Timed,
        pace: u64,
        took: u64,
        new: u64,
        drawings: usize,
    }

    impl Program for Paced {
        fn now(&self) -> f64 {
            self.time.at() as f64 / 1000.0
        }

        fn ends(&mut self) -> bool {
            self.time.at() >= 1000
        }

        fn pace(&self) -> Duration {
            Duration::from_millis(self.pace)
        }

        fn shapes(&mut self, _: &Ask) -> Result<Vec<Shape>, Mistake> {
            self.drawings += 1;
            let text = (self.time.at() / self.new).to_string();
            self.time.with(|kept| kept.0 += self.took);
            Ok(vec![Text::new(1.0, 1.0, text).into()])
        }

        fn act(&mut self, _: Event) {}

        fn log(&mut self, _: &str) {}
    }

    #[test]
    fn a_canvas_that_keeps_what_it_has_is_shown_the_same_once_and_another_one_as_often_as_ever() {
        let shown = |keeps| {
            let time = Timed(Arc::default(), keeps);
            let mut overlay = Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(time.clone()), true);
            for look in 0..100 {
                time.with(|kept| kept.0 = 50 * look);
                assert!(overlay.step(time.at() as f64 / 1000.0, None, &mut |_| Ok(vec![Text::new(1.0, 1.0, "a").into()])).is_ok());
            }
            time.with(|kept| kept.1.clone())
        };
        assert_eq!(shown(true), [0]);
        let again = shown(false);
        assert!((34..=50).contains(&again.len()) && again.is_sorted_by(|one, next| (100..=150).contains(&(next - one))), "{again:?}");
        // After a clock that went back the canvas is asked at once, not only when the old time comes again
        let time = Timed::default();
        let mut overlay = Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(time.clone()), true);
        for now in [5.0, 1.0, 1.05] {
            assert!(overlay.step(now, None, &mut |_| Ok(Vec::new())).is_ok());
        }
        assert_eq!(time.with(|kept| kept.1.len()), 2);
    }

    /// Notes how much of the game it might cover at each drawing.
    #[derive(Clone, Default)]
    struct Covering(Arc<Mutex<(Cover, Vec<Cover>)>>);

    impl Canvas for Covering {
        fn cover(&mut self, cover: Cover) {
            if let Ok(mut kept) = self.0.lock() {
                kept.0 = cover;
            }
        }

        fn show(&mut self, _: &GameWindow, _: &[Shape]) {
            if let Ok(mut kept) = self.0.lock() {
                let cover = kept.0;
                kept.1.push(cover);
            }
        }

        fn keep(&mut self, _: &GameWindow) -> bool {
            true
        }

        fn hide(&mut self) {}

        fn wait(&mut self, _: Duration, _: &mut dyn FnMut(Event)) {}

        fn close(&mut self) {}

        fn measure(&mut self, _: &str, _: f64, _: Face, _: u16, _: f64) -> f64 {
            0.0
        }

        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }

    #[test]
    fn how_much_may_be_covered_is_told_before_the_drawing_and_a_change_alone_is_drawn() {
        let canvas = Covering::default();
        let mut overlay = Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(canvas.clone()), true);
        let mut step = |now: f64, cover: Option<Cover>| {
            let mut place = |window: &GameWindow, _: Option<f64>| (window.clone(), cover.unwrap_or_default());
            let place: Option<Place> = if cover.is_some() { Some(&mut place) } else { None };
            assert!(overlay.step(now, place, &mut |_| Ok(vec![Text::new(1.0, 1.0, "a").into()])).is_ok());
        };
        step(0.0, Some(Cover::Shapes));
        step(0.01, Some(Cover::Shapes)); // nothing is new
        step(0.02, Some(Cover::Game));
        step(0.03, Some(Cover::Shapes));
        step(0.04, None); // shapes in the game's own picture
        assert_eq!(canvas.0.lock().map(|kept| kept.1.clone()).unwrap_or_default(), [Cover::Shapes, Cover::Game, Cover::Shapes, Cover::Game]);
    }

    /// The struct with each of its fields changed alone, by the field's name. Its fields are all named without `..`, so a new one does not compile until it
    /// stands here too.
    macro_rules! each_changed {
        ($of:expr, $kind:ident { $($field:ident: $other:expr),* $(,)? }) => {{
            let one: $kind = $of;
            let $kind { $($field: _),* } = &one;
            vec![$({
                let mut changed = one.clone();
                changed.$field = $other;
                assert!(changed != one, "{} is not changed", stringify!($field));
                (stringify!($field), changed)
            }),*]
        }};
    }

    /// A shape, and what it becomes when one field changes.
    type Changed = (Shape, Vec<(&'static str, Shape)>);

    fn each<T: Into<Shape>>(one: T, changed: Vec<(&'static str, T)>) -> Changed {
        (one.into(), changed.into_iter().map(|(field, shape)| (field, shape.into())).collect())
    }

    /// The other struct in one field of this one.
    fn within<T, U>(name: &'static str, inner: Vec<(&'static str, U)>, put: impl Fn(U) -> T) -> Vec<(&'static str, T)> {
        inner.into_iter().map(|(_, one)| (name, put(one))).collect()
    }

    /// Every kind of shape, with every one of its fields changed alone. A kind that is new does not compile until it stands in `is_here`.
    fn every_kind() -> Vec<Changed> {
        const RED: Colour = Colour::new(255, 0, 0);
        let pixels = |blue: u8| Arc::new(Pixels::by_rows(2, 2, |_, row| row.fill([blue, 2, 3, 255])));
        let wheel = Wheel { card: "a".to_owned(), most: 3 };
        let drag = Drag { what: Dragged::Dock, x: 1.0, y: 2.0, scale: 1.0 };
        let drags = each_changed!(drag.clone(), Drag { what: Dragged::SettingsWindow, x: 9.0, y: 9.0, scale: 2.0 });
        let wheels = each_changed!(wheel.clone(), Wheel { card: "b".to_owned(), most: 4 });

        let outline = Outline::new(1.0, 2.0, 3.0, 4.0);
        let outlines = each_changed!(outline.clone(), Outline { x: 9.0, y: 9.0, width: 9.0, height: 9.0, colour: RED, thickness: Some(2.0), dash: 2.0, opacity: 0.5 });
        let line = Line::new(1.0, 2.0, 3.0, 4.0);
        let lines = each_changed!(line.clone(), Line { x1: 9.0, y1: 9.0, x2: 9.0, y2: 9.0, colour: RED, thickness: Some(2.0), dash: 2.0, opacity: 0.5 });
        let text = Text::new(1.0, 2.0, "1,234");
        let texts = each_changed!(
            text.clone(),
            Text {
                x: 9.0,
                y: 9.0,
                text: "1,235".to_owned(),
                colour: RED,
                size: 13.0,
                right: true,
                background: Some(RED),
                face: Face::System,
                weight: 700,
                backed: false,
                line: 9.0,
                opacity: 0.5
            }
        );
        let surface = RoundedBox::new(1.0, 2.0, 3.0, 4.0);
        let surfaces = each_changed!(
            surface.clone(),
            RoundedBox {
                x: 9.0,
                y: 9.0,
                width: 9.0,
                height: 9.0,
                fill: Some(RED),
                opacity: 0.5,
                large: 1.0,
                small: 1.0,
                border: Some(RED),
                border_width: 2.0,
                border_opacity: 0.5
            }
        );
        let dot = Dot::new(1.0, 2.0, 3.0);
        let dots = each_changed!(dot.clone(), Dot { x: 9.0, y: 9.0, diameter: 9.0, fill: Some(RED), opacity: 0.5, ring: Some(RED), ring_width: 2.0 });
        let picture = Picture::new(1.0, 2.0, 3.0, 4.0, pixels(1));
        let pictures = each_changed!(picture.clone(), Picture { x: 9.0, y: 9.0, width: 9.0, height: 9.0, pixels: pixels(9), opacity: 0.5 });
        let button = Button { drag: Some(drag), ..Button::new(1.0, 2.0, 3.0, 4.0, "a", Action::Capture) };
        let mut buttons = each_changed!(
            button.clone(),
            Button {
                x: 9.0,
                y: 9.0,
                width: 9.0,
                height: 9.0,
                text: "b".to_owned(),
                action: Action::Nothing,
                size: 13.0,
                drag: None,
                detail: "c".to_owned(),
                face: Face::Mono,
                weight: 700,
                drawn: vec![text.clone().into()]
            }
        );
        buttons.extend(within("drag", drags, |drag| Button { drag: Some(drag), ..button.clone() }));
        let dialog = Dialog::new(1.0, 2.0, 3.0, 4.0, vec![text.clone().into()]);
        let mut dialogs = each_changed!(dialog.clone(), Dialog { x: 9.0, y: 9.0, width: 9.0, height: 9.0, contents: Vec::new(), framed: false });
        dialogs.extend(within("contents", texts.clone(), |text| Dialog { contents: vec![text.into()], ..dialog.clone() }));
        let area = ScrollArea { x: 1.0, y: 2.0, width: 3.0, height: 4.0, wheel };
        let other = Wheel { card: "b".to_owned(), most: 3 };
        let mut areas = each_changed!(area.clone(), ScrollArea { x: 9.0, y: 9.0, width: 9.0, height: 9.0, wheel: other.clone() });
        areas.extend(within("wheel", wheels, |wheel| ScrollArea { wheel, ..area.clone() }));
        let all = vec![
            each(outline, outlines),
            each(line, lines),
            each(text, texts),
            each(surface, surfaces),
            each(dot, dots),
            each(picture, pictures),
            each(button, buttons),
            each(dialog, dialogs),
            each(area, areas),
        ];
        let is_here = |shape: &Shape| match shape {
            Shape::Outline(_) => 0,
            Shape::Line(_) => 1,
            Shape::Text(_) => 2,
            Shape::RoundedBox(_) => 3,
            Shape::Dot(_) => 4,
            Shape::Picture(_) => 5,
            Shape::Button(_) => 6,
            Shape::Dialog(_) => 7,
            Shape::ScrollArea(_) => 8,
        };
        assert_eq!(all.iter().map(|(shape, _)| is_here(shape)).collect::<Vec<_>>(), (0..9).collect::<Vec<_>>());
        all
    }

    /// The game's window, with every one of its fields changed alone.
    fn every_window() -> (GameWindow, Vec<(&'static str, GameWindow)>) {
        let place = Rect { x: 10.0, y: 20.0, width: 300.0, height: 200.0 };
        let window = GameWindow { id: 1, owner: "a".to_owned(), title: "b".to_owned(), screen: place, drawing: Size { width: 300, height: 200 }, frame: Some(place) };
        let places = each_changed!(place, Rect { x: 11.0, y: 21.0, width: 301.0, height: 201.0 });
        let sizes = each_changed!(window.drawing, Size { width: 301, height: 201 });
        let elsewhere = Rect { x: 0.0, ..place };
        let mut windows = each_changed!(
            window.clone(),
            GameWindow { id: 2, owner: "c".to_owned(), title: "d".to_owned(), screen: elsewhere, drawing: Size { width: 1, height: 1 }, frame: None }
        );
        windows.extend(within("screen", places.clone(), |screen| GameWindow { screen, ..window.clone() }));
        windows.extend(within("drawing", sizes, |drawing| GameWindow { drawing, ..window.clone() }));
        windows.extend(within("frame", places, |frame| GameWindow { frame: Some(frame), ..window.clone() }));
        (window, windows)
    }

    /// The window that it is told; None while there is none.
    #[derive(Clone, Default)]
    struct Set(Arc<Mutex<Option<GameWindow>>>);

    impl Set {
        fn to(&self, window: Option<GameWindow>) {
            if let Ok(mut kept) = self.0.lock() {
                *kept = window;
            }
        }
    }

    impl WindowFinder for Set {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            Ok(self.0.lock().ok().and_then(|kept| kept.clone()))
        }

        fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
            self.find_game_window()
        }
    }

    #[test]
    fn whatever_changes_is_shown_at_that_very_look() {
        let (window, windows) = every_window();
        let (time, set) = (Timed(Arc::default(), true), Set::default());
        let mut overlay = Overlay::new(Arc::new(set.clone()), Box::new(time.clone()), true);
        let mut looks = 0;
        // How often the canvas was shown something, after a look a millisecond after the last one
        let mut shown = |window: &GameWindow, shape: &Shape| {
            looks += 1;
            set.to(Some(window.clone()));
            assert!(matches!(overlay.step(f64::from(looks) / 1000.0, None, &mut |_| Ok(vec![shape.clone()])), Ok(None)));
            time.with(|kept| kept.1.len())
        };
        let mut before = 0;
        for (one, changed) in every_kind() {
            for (field, other) in changed {
                for shape in [&one, &other] {
                    assert_eq!((shown(&window, shape), shown(&window, shape)), (before + 1, before + 1), "{field} of {one:?}");
                    before += 1;
                }
            }
        }
        let shape = Text::new(1.0, 2.0, "a").into();
        for (field, other) in windows {
            for window in [&window, &other] {
                assert_eq!((shown(window, &shape), shown(window, &shape)), (before + 1, before + 1), "{field} of the window");
                before += 1;
            }
        }
    }

    /// What stands on a screen.
    #[derive(Debug, Clone, Default, PartialEq)]
    enum OnScreen {
        #[default]
        Nothing,
        /// Not what was to be drawn.
        Spoiled,
        Drawn(GameWindow, Vec<Shape>),
    }

    /// What the sequence says of the system, the same for both canvases.
    #[derive(Default)]
    struct World {
        /// Whether the game is on the screen: a canvas that is asked hides when it is not.
        there: bool,
        /// Something is not given while new shapes are drawn at this look.
        fails: bool,
    }

    /// A made-up canvas with its screen. One that `keeps` looks at what the Mac's looks at; the other one draws always.
    #[derive(Clone)]
    struct Model {
        world: Arc<Mutex<World>>,
        screen: Arc<Mutex<(OnScreen, usize)>>,
        keeps: bool,
    }

    impl Model {
        fn world(&self) -> (bool, bool) {
            self.world.lock().map(|world| (world.there, world.fails)).unwrap_or_default()
        }

        fn put(&self, now: OnScreen, drawn: usize) {
            if let Ok(mut screen) = self.screen.lock() {
                *screen = (now, screen.1 + drawn);
            }
        }

        fn seen(&self) -> (OnScreen, usize) {
            self.screen.lock().map(|screen| screen.clone()).unwrap_or_default()
        }

        /// The system loses what stands in the windows.
        fn spoil(&self) {
            if self.seen().0 != OnScreen::Nothing {
                self.put(OnScreen::Spoiled, 0);
            }
        }
    }

    impl Canvas for Model {
        fn show(&mut self, window: &GameWindow, shapes: &[Shape]) {
            let now = match self.world() {
                (false, _) => return self.hide(),
                (true, true) => OnScreen::Spoiled,
                (true, false) => OnScreen::Drawn(window.clone(), shapes.to_vec()),
            };
            self.put(now, 1);
        }

        fn keep(&mut self, _: &GameWindow) -> bool {
            if !self.keeps || !matches!(self.seen().0, OnScreen::Drawn(..)) {
                return false;
            }
            if !self.world().0 {
                self.hide();
            }
            true
        }

        fn hide(&mut self) {
            self.put(OnScreen::Nothing, 0);
        }

        fn wait(&mut self, _: Duration, _: &mut dyn FnMut(Event)) {}

        fn close(&mut self) {}

        fn measure(&mut self, _: &str, _: f64, _: Face, _: u16, _: f64) -> f64 {
            0.0
        }

        fn pointer(&self) -> Option<(f64, f64)> {
            None
        }
    }

    /// Numbers by chance that are the same at each run.
    struct Chance(u64);

    impl Chance {
        fn below(&mut self, most: usize) -> usize {
            // The multiplier and the step of Knuth's MMIX; the upper bits are the good ones
            self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
            (self.0 >> 33) as usize % most.max(1)
        }

        fn once_in(&mut self, times: usize) -> bool {
            self.below(times) == 0
        }

        fn of<'a, T>(&mut self, all: &'a [T]) -> Option<&'a T> {
            all.get(self.below(all.len()))
        }
    }

    /// Two overlays, one sequence of looks by chance: with a canvas that draws always, and with one that keeps what it has. This is about `Overlay::step` alone,
    /// not about whether a system's own `keep` answers rightly.
    #[test]
    fn with_and_without_keep_the_same_stands_on_the_screen_at_every_look() {
        let (window, windows) = every_window();
        let kinds: Vec<Vec<Shape>> = every_kind().into_iter().map(|(one, changed)| [one].into_iter().chain(changed.into_iter().map(|(_, other)| other)).collect()).collect();
        let windows: Vec<GameWindow> = [window].into_iter().chain(windows.into_iter().map(|(_, other)| other)).collect();
        let (world, set) = (Arc::new(Mutex::new(World { there: true, fails: false })), Set::default());
        let canvases = [false, true].map(|keeps| Model { world: world.clone(), screen: Arc::default(), keeps });
        let mut overlays = canvases.clone().map(|canvas| Overlay::new(Arc::new(set.clone()), Box::new(canvas), true));
        let mut chance = Chance(20_261_229);
        let (mut shapes, mut at, mut now): (Vec<Shape>, _, f64) = (kinds.iter().filter_map(|kind| kind.first().cloned()).collect(), windows.first().cloned(), 0.0);
        let (mut found, mut there) = (true, true);
        for look in 0..100_000 {
            now += [0.0, 0.01, 0.05, 0.05, 0.05, 0.12, 2.5].get(chance.below(7)).copied().unwrap_or_default();
            if chance.once_in(2000) {
                now -= 5.0; // a clock that goes back
            }
            let mut new = false;
            if chance.once_in(12) {
                let kind = chance.below(kinds.len());
                if let (Some(shape), Some(other)) = (shapes.get_mut(kind), kinds.get(kind).and_then(|kind| chance.of(kind))) {
                    new = shape != other;
                    *shape = other.clone();
                }
            }
            if chance.once_in(40) {
                let other = chance.of(&windows).cloned();
                new |= at != other;
                at = other;
            }
            if chance.once_in(30) {
                found = !found; // the finder has no window for it
            }
            if chance.once_in(30) {
                there = !there; // the window is on another desktop
            }
            if chance.once_in(60) {
                canvases.iter().for_each(Model::spoil);
            }
            set.to(at.clone().filter(|_| found));
            if let Ok(mut world) = world.lock() {
                // Both draw what is new at this look, so what fails then fails for both
                *world = World { there, fails: new && chance.once_in(5) };
            }
            for overlay in &mut overlays {
                assert!(matches!(overlay.step(now, None, &mut |_| Ok(shapes.clone())), Ok(None)));
            }
            let [always, keeps] = canvases.each_ref().map(|canvas| canvas.seen().0);
            assert_eq!(always, keeps, "at look {look}");
        }
        let [always, keeps] = canvases.map(|canvas| canvas.seen().1);
        assert!(keeps > 1000 && always > 2 * keeps, "{always} drawings and {keeps}");
    }

    /// How many drawings were made in a second, and when the canvas was handed one.
    fn second(pace: u64, took: u64, new: u64) -> (usize, Vec<u64>) {
        let time = Timed::default();
        let mut program = Paced { time: time.clone(), pace, took, new, drawings: 0 };
        assert!(Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(time.clone()), true).run(&mut program).is_ok());
        (program.drawings, time.with(|kept| kept.1.clone()))
    }

    #[test]
    fn a_drawing_s_own_time_does_not_slow_the_pace_and_it_never_draws_without_a_rest() {
        assert_eq!([0, 10, 25].map(|took| second(50, took, 1).0), [20, 20, 20]);
        // As long as the drawing took, up to a tenth of a second
        assert_eq!([(50, 40), (50, 100), (50, 400)].map(|(pace, took)| second(pace, took, 1).0), [13, 5, 2]);
        assert_eq!(rest(Duration::from_millis(50), -3.0), Duration::from_millis(50), "a clock that went back");
    }

    #[test]
    fn the_canvas_is_handed_what_is_new_at_once_and_the_same_only_to_look_at_the_game() {
        assert_eq!(second(50, 0, 50).1.len(), 20);
        let (drawings, handed) = second(20, 0, 1000);
        assert_eq!((drawings, handed.first()), (50, Some(&0)));
        assert!(handed.is_sorted_by(|one, next| (100..=120).contains(&(next - one))) && handed.last() >= Some(&880), "{handed:?}");
        // The game's window went and came: what was drawn before is shown again
        let time = Timed::default();
        let mut overlay = Overlay::new(Arc::new(NoWindow { stays: true }), Box::new(time.clone()), true);
        let step = |overlay: &mut Overlay| overlay.step(0.05, None, &mut |_| Ok(vec![Text::new(1.0, 1.0, "a").into()])).is_ok();
        assert!(step(&mut overlay) && step(&mut overlay));
        assert_eq!(time.with(|kept| kept.1.len()), 1);
        overlay.windows = Arc::new(Gone);
        assert!(step(&mut overlay));
        overlay.windows = Arc::new(NoWindow { stays: true });
        overlay.search_at = 0.0;
        assert!(step(&mut overlay));
        assert_eq!(time.with(|kept| kept.1.len()), 2);
    }

    #[test]
    fn a_shape_with_a_wrong_size_is_a_mistake() {
        assert!(checked(vec![Dot::new(0.0, 0.0, -1.0).into()]).is_err());
        assert!(checked(vec![Dot::new(0.0, 0.0, 1.0).into()]).is_ok());
    }
}
