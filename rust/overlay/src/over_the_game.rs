//! Drawing on top of the game's window (docs/design.md, section 12.8). Follows the class `Overlay` in `leafpeek/overlay.py`.
//!
//! A program gives a function that returns shapes, placed in pixels of the game's picture. The overlay follows the game's window. It lets every click and
//! key through to the game, except clicks on its own buttons and inside a `Dialog`, never takes the keyboard, and is not in LeafPeek's own pictures.

use std::cell::RefCell;
use std::io;
use std::sync::Arc;
use std::time::Duration;

use look::{Face, Tone};
use system::{Canvas, Event, GameWindow, Shape, Text, WindowFinder, canvas_scale};

use crate::Measure;
use crate::ink::ink_of;

/// Seconds between searches for the game's window.
const SEARCH: f64 = 2.0;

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

pub struct Overlay {
    windows: Arc<dyn WindowFinder>,
    canvas: RefCell<Box<dyn Canvas>>,
    /// Whether the log gets what an error in the drawing says, which can hold what was to be drawn; else it gets the error's kind and where it was.
    log_words: bool,
    window: Option<GameWindow>,
    /// As last drawn, with the picture's place and size when those are not the game's own.
    shown: Option<GameWindow>,
    search_at: f64,
    /// The last error that was logged.
    error: String,
}

impl Overlay {
    /// `canvas` is what the platform's `overlay` made, on the program's main thread, where everything here must be called.
    pub fn new(windows: Arc<dyn WindowFinder>, canvas: Box<dyn Canvas>, log_words: bool) -> Self {
        Self { windows, canvas: RefCell::new(canvas), log_words, window: None, shown: None, search_at: 0.0, error: String::new() }
    }

    /// Finds or follows the game's window, and draws. Gives what is to be written in the log as an error: a mistake in the drawing, once until another one
    /// comes or a drawing goes well. The error is the finder's, when the system refuses to measure windows.
    pub fn step(&mut self, now: f64, place: Option<Place>, draw: Draw) -> io::Result<Option<String>> {
        if let Some(window) = &self.window {
            self.window = self.windows.refresh(window)?;
        } else if now >= self.search_at {
            self.window = self.windows.find_game_window()?;
            self.search_at = now + SEARCH;
        }
        let Some(window) = &self.window else {
            self.shown = None;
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
        let made = draw(&Ask { measure: &measure, pointer: &pointer }).and_then(checked);
        let (shapes, log) = match made {
            Ok(shapes) => {
                self.error.clear();
                (shapes, None)
            }
            Err(mistake) => self.told(&mistake),
        };
        self.canvas.borrow_mut().show(&shown, &shapes);
        self.shown = Some(shown);
        Ok(log)
    }

    /// Shows the overlay until the program ends it, with a drawing each `interval`. The canvas is closed in any case. Before that it is hidden, which ends a
    /// drag that is still under way, and the program is told so: a card would else not keep its place.
    pub fn run(&mut self, interval: Duration, program: &mut dyn Program) -> io::Result<()> {
        let done = self.draw_until_it_ends(interval, program);
        self.canvas.get_mut().hide();
        self.wait(Duration::ZERO, &mut |event| program.act(event));
        self.close();
        self.tell_troubles(program);
        done
    }

    fn draw_until_it_ends(&mut self, interval: Duration, program: &mut dyn Program) -> io::Result<()> {
        while !program.ends() {
            let now = program.now();
            let program = RefCell::new(&mut *program);
            let mut place = |window: &GameWindow, scale: Option<f64>| program.borrow_mut().place(window, scale);
            let log = self.step(now, Some(&mut place), &mut |ask| program.borrow_mut().shapes(ask))?;
            let program = program.into_inner();
            if let Some(text) = log {
                program.log(&text);
            }
            self.wait(interval, &mut |event| program.act(event));
            self.tell_troubles(program); // after the wait, in which a canvas can draw too
        }
        Ok(())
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
        let log = (logged != self.error).then(|| format!("the overlay's shapes could not be made: {logged}"));
        self.error = logged;
        (vec![Text { colour: ink_of(Tone::Bad), ..Text::new(8.0, 8.0, text) }.into()], log)
    }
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

    struct NoWindow;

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

        fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
            Err(io::Error::other("no measuring"))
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
        let ended = Overlay::new(Arc::new(NoWindow), Box::new(canvas.clone()), false).run(Duration::ZERO, &mut program);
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

    #[test]
    fn a_shape_with_a_wrong_size_is_a_mistake() {
        assert!(checked(vec![Dot::new(0.0, 0.0, -1.0).into()]).is_err());
        assert!(checked(vec![Dot::new(0.0, 0.0, 1.0).into()]).is_ok());
    }
}
