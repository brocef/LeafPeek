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
use system::{Canvas, Event, GameWindow, Shape, Text, WindowFinder, canvas_scale};
use types::broke::caught;

use crate::Measure;
use crate::ink::ink_of;

/// Seconds between searches for the game's window.
const SEARCH: f64 = 2.0;
/// Seconds after which the same shapes at the same place are handed to the canvas again, so that it stays above the game and goes when the game does. New
/// ones are handed over at once.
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
/// many pixels its screen has for one unit of the window's places (None when that is not known), and gives the window with that picture's place and size.
pub type Place<'a> = &'a mut dyn FnMut(&GameWindow, Option<f64>) -> GameWindow;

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
    fn place(&mut self, window: &GameWindow, _backing_scale: Option<f64>) -> GameWindow {
        window.clone()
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
    /// The shapes that the canvas was last handed, and when. None while it is hidden.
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
        Self { windows, canvas: RefCell::new(canvas), log_words, window: None, shown: None, drawn: None, search_at: 0.0, error: String::new(), broken_drawings, broken_buttons }
    }

    /// Finds or follows the game's window, and draws. Gives what is to be written in the log as an error: a mistake in the drawing, once until another one
    /// comes or a drawing goes well. A drawing that breaks in LeafPeek's own code (a panic) is shown and told in the same way, by its place in the code: its own
    /// words can hold what was being drawn. What the canvas shows already is not drawn again, but for a look at the game each `SAME`. The error is the finder's, when the system refuses to measure windows.
    pub fn step(&mut self, now: f64, place: Option<Place>, draw: Draw) -> io::Result<Option<String>> {
        if let Some(window) = &self.window {
            self.window = self.windows.refresh(window)?;
        } else if now >= self.search_at {
            self.window = self.windows.find_game_window()?;
            self.search_at = now + SEARCH;
        }
        let Some(window) = &self.window else {
            (self.shown, self.drawn) = (None, None);
            self.canvas.borrow_mut().hide();
            return Ok(None);
        };
        let shown = place.map_or_else(|| window.clone(), |place| place(window, self.windows.backing_scale(window)));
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
        let same = self.shown.as_ref() == Some(&shown) && self.drawn.as_ref().is_some_and(|(drawn, at)| *drawn == shapes && (0.0..SAME).contains(&(now - at)));
        if !same {
            self.canvas.borrow_mut().show(&shown, &shapes);
            (self.shown, self.drawn) = (Some(shown), Some((shapes, now)));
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

    use system::{Dot, Drag, Dragged, Rect, Size};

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
        fn keep(&self, what: &'static str, text: Option<String>) {
            if let Ok(mut kept) = self.0.lock() {
                kept.0.extend(text);
                kept.1.push(what);
            }
        }
    }

    impl Canvas for Dragging {
        fn show(&mut self, _: &GameWindow, shapes: &[Shape]) {
            self.keep("show", shapes.iter().find_map(|shape| if let Shape::Text(text) = shape { Some(text.text.clone()) } else { None }));
        }

        fn hide(&mut self) {
            self.keep("hide", None);
        }

        fn wait(&mut self, _: Duration, act: &mut dyn FnMut(Event)) {
            self.keep("wait", None);
            act(Event::Dragged { drag: Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 }, dx: 1.0, dy: 2.0, done: true });
        }

        fn close(&mut self) {
            self.keep("close", None);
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

    /// Milliseconds on a clock that only the canvas' waits and the drawings move, and what the canvas was handed when.
    #[derive(Clone, Default)]
    struct Timed(Arc<Mutex<(u64, Vec<u64>)>>);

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
