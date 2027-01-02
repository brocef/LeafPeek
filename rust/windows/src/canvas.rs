//! The see-through windows over the game. Two lie on the area where the game draws. The lower one holds the drawing and lets every click through. The
//! upper one holds the buttons, the scroll areas and the dialog, and is clear everywhere else, so that Windows hands every other click to the game. Windows'
//! own picture of the game's window has neither in it. Follows `WinCanvas` in `leafpeek/platform/win/overlay.py`.
//!
//! The game's window, and those above it, are only asked about. What makes or changes a window is in `own.rs`.

use std::collections::{HashMap, VecDeque};
use std::rc::Rc;
use std::time::{Duration, Instant};

use system::{Canvas, Event, Face, GameWindow, Rect, Shape, canvas_scale};
use windows::Win32::Foundation::{HWND, LPARAM, POINT, RECT, WPARAM};
use windows::Win32::Graphics::Dwm::{DWMWA_CLOAKED, DWMWA_EXTENDED_FRAME_BOUNDS, DwmGetWindowAttribute};
use windows::Win32::UI::WindowsAndMessaging::{
    DispatchMessageW, GW_HWNDPREV, GWL_EXSTYLE, GetCursorPos, GetWindow, GetWindowLongPtrW, IsIconic, IsWindow, IsWindowVisible, MSG, MWMO_INPUTAVAILABLE,
    MsgWaitForMultipleObjectsEx, PM_REMOVE, PeekMessageW, PostQuitMessage, QS_ALLINPUT, TranslateMessage, WM_QUIT, WS_EX_TOPMOST, WS_EX_TRANSPARENT,
};

use crate::choose::reason;
use crate::letters::{Bitmap, GdiLetters};
use crate::look::{class_of, look, rect};
use crate::mouse::{Held, Meaning, button_at, halves, meaning, scroll_at, steps};
use crate::own::{After, CLASS, Inbox, Other, Own, Told};
use crate::paint::{Clip, Font, Letters, Painter, compare, font_pixels};
use crate::scaling::PhysicalPixels;
use crate::stacking::{Above, Contest, Move, moved, walk};

/// The time between two pictures of the overlay while something is dragged.
const SMOOTH: Duration = Duration::from_millis(30);

/// One of the two windows, its picture, and what that was painted from.
struct Layer {
    window: Own,
    picture: Option<Bitmap>,
    shapes: Vec<Shape>,
    /// Where each of them was painted.
    rects: Vec<Option<Clip>>,
    /// The window's place, the scale, and whether something was dragged. None when the whole has to be painted again.
    painted: Option<(Rect, f64, bool)>,
    /// The place and the scale of the last drawing, whether or not it succeeded. None before the first.
    place: Option<(Rect, f64)>,
}

impl Layer {
    fn new(inbox: Option<Rc<Inbox>>) -> Result<Self, String> {
        Ok(Self { window: Own::new(inbox)?, picture: None, shapes: Vec::new(), rects: Vec::new(), painted: None, place: None })
    }

    /// Paints again only the part whose shapes changed, and hands Windows that part. A window that only moved is handed over again without painting. After
    /// an error everything is painted at the next drawing.
    fn draw(&mut self, letters: &mut GdiLetters, shapes: Vec<Shape>, (area, scale, dragging): (Rect, f64, bool), takes_mouse: bool) -> Result<(), String> {
        let (width, height) = ((area.width as i32).max(1), (area.height as i32).max(1));
        let mut painted = self.painted.take();
        self.place = Some((area, scale));
        letters.failed();
        let picture = match self.picture.take().filter(|picture| (picture.width(), picture.height()) == (width, height)) {
            Some(picture) => self.picture.insert(picture),
            None => {
                painted = None;
                self.picture.insert(Bitmap::new(width, height)?)
            }
        };
        let (whole, old) = (Clip::new(0, 0, width, height), std::mem::replace(&mut self.shapes, shapes));
        let (changed, rects) = if painted.is_some_and(|(_, was, dragged)| (was, dragged) == (scale, dragging)) {
            compare(&old, &self.rects, &self.shapes, scale, letters)
        } else {
            (Some(whole), compare(&[], &[], &self.shapes, scale, letters).1)
        };
        self.rects = rects;
        let changed = changed.map(|changed| changed.within(whole)).filter(|changed| !changed.is_empty());
        if let Some(changed) = changed {
            let mut painter = Painter { pixels: picture.pixels(), width, height, scale, letters };
            if takes_mouse { painter.controls(&self.shapes, changed, dragging) } else { painter.drawing(&self.shapes, changed) }
        }
        if let Some(failed) = letters.failed() {
            return Err(failed);
        }
        let place = (area.x as i32, area.y as i32);
        let moved = painted.is_none_or(|(before, ..)| before != area) || self.window.stands_at().is_some_and(|stands| stands != place);
        if moved || changed.is_some() {
            self.window.paint(picture, place, changed.filter(|_| !moved))?;
        }
        self.painted = Some((area, scale, dragging));
        Ok(())
    }
}

struct Windows {
    drawing: Layer,
    controls: Layer,
}

pub struct WinCanvas {
    /// None once it is closed.
    windows: Option<Windows>,
    inbox: Rc<Inbox>,
    letters: GdiLetters,
    visible: bool,
    held: Held,
    /// Something was dragged since the last drawing.
    dragged: bool,
    /// What the player did, while there was nobody to tell it to.
    waiting: VecDeque<Event>,
    /// In pixels of the screen, by text, size in such pixels, face and weight, so that a width serves every scale with the same size of the font.
    widths: HashMap<(String, i32, Face, u16), i32>,
    /// What went wrong lately, and when it last did.
    trouble: HashMap<String, Instant>,
    /// What is still to be said in the log.
    troubles: Vec<String>,
    /// Whether it was said that the windows above the game could not all be read. Once is enough, since it can come and go.
    unread: bool,
    contest: Contest,
    /// How often the two windows were placed anew among the others.
    placed: usize,
}

/// How many widths of texts are kept.
const KEPT: usize = 2000;
/// How long a trouble must have been gone before it is told again.
const QUIET: Duration = Duration::from_secs(600);
/// How many different troubles are told within that time. Their words can hold numbers, so that there is no end to them.
const DIFFERENT: usize = 20;

impl WinCanvas {
    pub fn new() -> Result<Self, String> {
        let _pixels = PhysicalPixels::new().map_err(|error| error.to_string())?;
        let (inbox, letters) = (Rc::<Inbox>::default(), GdiLetters::new()?);
        let windows = Some(Windows { drawing: Layer::new(None)?, controls: Layer::new(Some(inbox.clone()))? });
        Ok(Self {
            windows,
            inbox,
            letters,
            visible: false,
            held: Held::default(),
            dragged: false,
            waiting: VecDeque::new(),
            widths: HashMap::new(),
            trouble: HashMap::new(),
            troubles: Vec::new(),
            unread: false,
            contest: Contest::default(),
            placed: 0,
        })
    }

    /// The numbers of its windows, for tests: the drawing's and the controls'.
    pub fn numbers(&self) -> Option<(isize, isize)> {
        self.windows.as_ref().map(|windows| (windows.drawing.window.number(), windows.controls.window.number()))
    }

    /// How often Windows was asked to place the two among the others, whether or not they stayed there: for tests.
    pub fn placed(&self) -> usize {
        self.placed
    }

    /// Says what went wrong at this time: once, and again only after it had been gone for `QUIET`, since it can come with every drawing.
    fn told(&mut self, wrong: String, now: Instant) {
        self.trouble.retain(|_, last| now.duration_since(*last) < QUIET);
        let many = self.trouble.len() >= DIFFERENT;
        if let Some(last) = self.trouble.get_mut(&wrong) {
            *last = now;
        } else if !many {
            self.trouble.insert(wrong.clone(), now);
            self.troubles.push(wrong);
        }
    }

    /// The same for a drawing of the controls between two of the host's. When it fails, both windows go until the next one: an old picture would still take
    /// clicks where it no longer should.
    fn painted(&mut self, done: Result<(), String>) {
        if let Err(wrong) = done {
            self.conceal();
            self.told(wrong, Instant::now());
        }
    }

    fn conceal(&mut self) {
        if let Some(windows) = self.windows.as_ref().filter(|_| self.visible) {
            windows.drawing.window.show(false);
            windows.controls.window.show(false);
        }
        self.visible = false;
    }

    /// Hands a message of the mouse to the upper window, as Windows does: for tests, which move no real mouse.
    pub fn hears(&self, message: u32, keys: usize, (x, y): (i32, i32)) {
        let Some(windows) = &self.windows else { return };
        let place = LPARAM((((y as u32 & 0xFFFF) << 16) | (x as u32 & 0xFFFF)) as isize);
        let message = MSG { hwnd: window(windows.controls.window.number()), message, wParam: WPARAM(keys), lParam: place, ..MSG::default() };
        // SAFETY: the message is for a window of this thread's own, and lives until the call is over.
        unsafe { DispatchMessageW(&message) };
    }

    fn show_now(&mut self, window: &GameWindow, shapes: &[Shape]) -> Result<(), String> {
        let _pixels = PhysicalPixels::new().map_err(|error| error.to_string())?;
        let game = HWND(window.id as usize as *mut _);
        if reason(look(game).as_ref(), &window.owner).is_some() {
            self.hide();
            return Ok(());
        }
        let Some(Windows { drawing, controls }) = &mut self.windows else { return Ok(()) };
        let (draws, takes_mouse): (Vec<Shape>, Vec<Shape>) = shapes.iter().cloned().partition(Shape::draws);
        let (area, scale) = (window.screen, canvas_scale(window));
        let done = drawing
            .draw(&mut self.letters, draws, (area, scale, false), false)
            .and_then(|()| controls.draw(&mut self.letters, takes_mouse, (area, scale, self.held.is_held()), true));
        if done.is_err() {
            self.hide(); // Python ends here; an old picture would stay with working buttons at an old place
            return done;
        }
        let stacked = stack(game, &area, &drawing.window, &controls.window, &mut self.contest);
        if !self.visible {
            drawing.window.show(true);
            controls.window.show(true);
            self.visible = true;
        }
        match stacked {
            Ok(anew) => self.placed += usize::from(anew),
            Err(unread) if !std::mem::replace(&mut self.unread, true) => self.troubles.push(unread),
            Err(_) => {}
        }
        Ok(())
    }

    /// Paints the controls again when a drag begins or ends: during one, the whole window takes the mouse.
    fn repaint_controls(&mut self) -> Result<(), String> {
        let _pixels = PhysicalPixels::new().map_err(|error| error.to_string())?;
        let Some(Windows { controls, .. }) = &mut self.windows else { return Ok(()) };
        let Some((area, scale)) = controls.place else { return Ok(()) };
        let shapes = controls.shapes.clone();
        controls.draw(&mut self.letters, shapes, (area, scale, self.held.is_held()), true)
    }

    /// The drag is over, and `last` is what is still said of it. The mouse is let go whatever else fails.
    fn end(&mut self, last: Option<Event>) {
        self.waiting.extend(last);
        if let Some(windows) = &self.windows {
            windows.controls.window.let_mouse_go();
        }
        let done = self.repaint_controls();
        self.painted(done);
    }

    /// Puts what a message of the mouse means for the player's buttons among what waits for the host. After a drawing that failed it still knows its place,
    /// so a button that is held is let go in any case.
    fn handle(&mut self, told: Told) {
        let Some(Windows { controls, .. }) = &self.windows else { return };
        let Some((area, scale)) = controls.place else { return };
        let (place, pointer) = (halves(told.place), halves(told.pointer));
        match meaning(told.message, told.keys, self.held.is_held()) {
            Meaning::Press => {
                let Some(button) = button_at(&controls.shapes, place.0, place.1, scale) else { return };
                self.waiting.extend(self.held.end()); // one that is still held, whose end was not heard
                self.waiting.push_back(self.held.press(button, pointer));
                controls.window.take_mouse();
                let done = self.repaint_controls();
                if done.is_err() {
                    let last = self.held.end();
                    self.end(last);
                }
                self.painted(done);
            }
            Meaning::Move => {
                self.dragged = true;
                self.waiting.extend(self.held.moved(pointer, scale));
            }
            Meaning::Release => {
                let last = self.held.release(pointer, scale);
                self.end(last);
            }
            Meaning::End => {
                let last = self.held.end();
                self.end(last);
            }
            Meaning::Turn => {
                // Its place is on the screen, and the window lies on the game's area.
                let turned = scroll_at(&controls.shapes, place.0 - area.x as i32, place.1 - area.y as i32, scale);
                self.waiting.extend(turned.map(|turned| Event::Turned { wheel: turned.wheel.clone(), steps: steps(told.keys) }));
            }
            Meaning::Nothing => {}
        }
    }

    /// Hands on what Windows told. Nothing is borrowed while the host acts.
    fn hand_on(&mut self, act: &mut dyn FnMut(Event)) {
        loop {
            while let Some(event) = self.waiting.pop_front() {
                act(event);
            }
            let Some(told) = self.inbox.borrow_mut().pop_front() else { return };
            self.handle(told);
        }
    }
}

fn number(window: HWND) -> isize {
    window.0 as isize
}

fn window(number: isize) -> HWND {
    HWND(number as *mut _)
}

fn is_topmost(window: HWND) -> bool {
    // SAFETY: Windows takes any number for a window here, and gives 0 when there is none.
    unsafe { GetWindowLongPtrW(window, GWL_EXSTYLE) as u32 & WS_EX_TOPMOST.0 != 0 }
}

/// A window above the game, from questions alone. Of a hidden one no more is asked: it covers nothing, and ours never go beneath it.
fn above(handle: HWND, own: bool) -> Above {
    let (mut cloaked, mut frame) = (0_u32, RECT::default());
    // SAFETY: Windows takes any number for a window here. The two calls that write do so in one value of the size that they are told.
    unsafe {
        let visible = IsWindowVisible(handle).as_bool();
        let nothing =
            Above { handle: number(handle), own, overlay: false, visible, minimized: false, cloaked: false, click_through: false, topmost: own && is_topmost(handle), rect: None };
        if own || !visible {
            return nothing;
        }
        let style = GetWindowLongPtrW(handle, GWL_EXSTYLE) as u32;
        if DwmGetWindowAttribute(handle, DWMWA_CLOAKED, (&raw mut cloaked).cast(), size_of::<u32>() as u32).is_err() {
            cloaked = 0;
        }
        let framed = DwmGetWindowAttribute(handle, DWMWA_EXTENDED_FRAME_BOUNDS, (&raw mut frame).cast(), size_of::<RECT>() as u32).is_ok();
        Above {
            overlay: class_of(handle) == CLASS,
            minimized: IsIconic(handle).as_bool(),
            cloaked: cloaked != 0,
            click_through: style & WS_EX_TRANSPARENT.0 != 0,
            topmost: style & WS_EX_TOPMOST.0 != 0,
            rect: framed.then(|| rect(frame)),
            ..nothing
        }
    }
}

/// Puts both windows where they belong among the others, and says whether they had to be placed. An error is for the log: they stay where they were, and the next drawing tries again.
fn stack(game: HWND, area: &Rect, drawing: &Own, controls: &Own, contest: &mut Contest) -> Result<bool, String> {
    // SAFETY: both only ask, and take any number for a window.
    let step = |from: isize| unsafe { GetWindow(window(from), GW_HWNDPREV) }.ok().map(number).filter(|&found| found != 0);
    // SAFETY: as above.
    let exists = |handle: isize| unsafe { IsWindow(Some(window(handle))) }.as_bool();
    let Some(found) = walk(number(game), step, exists) else {
        return Err("the windows above the game could not all be read; the overlay stays where it was until they can".to_owned());
    };
    let own = [drawing.number(), controls.number()];
    let found: Vec<Above> = found.into_iter().map(|handle| above(window(handle), own.contains(&handle))).collect();
    let decided = moved(&found, area, is_topmost(game), drawing.number(), controls.number());
    let eased = contest.eased(decided, &found, area, (drawing.number(), controls.number()), Instant::now());
    place(eased, number(game), drawing, controls);
    Ok(eased != Move::Stay)
}

fn place(decided: Move, game: isize, drawing: &Own, controls: &Own) {
    let (other, then_ordinary) = match decided {
        Move::Stay => return,
        Move::Topmost => {
            drawing.place(After::Topmost);
            controls.place(After::Topmost); // the last one placed lies highest
            return;
        }
        Move::Beneath(other) => (other, false),
        Move::BeneathThenOrdinary(other) => (other, true),
    };
    // When the other window has gone meanwhile, nothing more is moved.
    if Other::new(other, game).is_some_and(|other| controls.place(After::BeneathOther(&other))) {
        if then_ordinary {
            controls.place(After::Ordinary);
        }
        drawing.place(After::Beneath(controls));
    }
}

impl Canvas for WinCanvas {
    fn show(&mut self, window: &GameWindow, shapes: &[Shape]) {
        if let Err(wrong) = self.show_now(window, shapes) {
            self.told(wrong, Instant::now());
        }
    }

    fn hide(&mut self) {
        if self.held.is_held() {
            let last = self.held.end();
            self.end(last);
        }
        self.conceal();
    }

    /// Hands our windows' messages to them until the time is up, or a little after something was dragged, so that what is dragged follows the mouse.
    fn wait(&mut self, time: Duration, act: &mut dyn FnMut(Event)) {
        let begun = Instant::now();
        self.hand_on(act);
        loop {
            let longest = if self.dragged { SMOOTH.min(time) } else { time };
            let left = longest.saturating_sub(begun.elapsed());
            if left.is_zero() {
                self.dragged = false;
                return;
            }
            let mut message = MSG::default();
            // SAFETY: the calls concern this thread's own messages alone, and write one message into a place that lives until they are over.
            unsafe {
                MsgWaitForMultipleObjectsEx(None, left.as_millis() as u32 + 1, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
                while begun.elapsed() < time && PeekMessageW(&mut message, None, 0, 0, PM_REMOVE).as_bool() {
                    if message.message == WM_QUIT {
                        return PostQuitMessage(message.wParam.0 as i32); // not ours: put back for whoever it is meant for
                    }
                    let _ = TranslateMessage(&message);
                    DispatchMessageW(&message);
                    self.hand_on(act);
                }
            }
        }
    }

    fn troubles(&mut self) -> Vec<String> {
        std::mem::take(&mut self.troubles)
    }

    fn close(&mut self) {
        self.hide();
        self.windows = None;
    }

    fn measure(&mut self, text: &str, size: f64, face: Face, weight: u16, scale: f64) -> f64 {
        let pixels = font_pixels(size, scale);
        let key = (text.to_owned(), pixels, face, weight);
        if let Some(&width) = self.widths.get(&key) {
            return f64::from(width) / scale;
        }
        if self.widths.len() >= KEPT {
            self.widths.clear();
        }
        self.letters.failed();
        let (width, _) = self.letters.measure(text, Font::of(face, weight), pixels);
        match self.letters.failed() {
            None => drop(self.widths.insert(key, width)),
            Some(wrong) => self.told(wrong, Instant::now()), // measured again at the next drawing
        }
        f64::from(width) / scale
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        let _pixels = PhysicalPixels::new().ok()?;
        let mut place = POINT::default();
        // SAFETY: it writes one place, which lives until the call is over. It only asks, and never moves the pointer.
        unsafe { GetCursorPos(&mut place) }.ok()?;
        Some((place.x.into(), place.y.into()))
    }
}

/// These make the two windows and never show them.
#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use system::{Action, Button, Drag, Dragged};
    use windows::Win32::UI::WindowsAndMessaging::{
        GA_PARENT, GW_HWNDFIRST, GW_HWNDNEXT, GW_OWNER, GetAncestor, GetDesktopWindow, WM_CAPTURECHANGED, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEMOVE,
    };

    use super::*;

    const GAME: Rect = Rect { x: 0.0, y: 0.0, width: 200.0, height: 100.0 };
    /// Windows has no room for a picture of this size.
    const HUGE: Rect = Rect { x: 0.0, y: 0.0, width: 2_000_000.0, height: 2_000_000.0 };

    fn handle() -> Shape {
        let drag = Some(Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 });
        Button { drag, ..Button::new(10.0, 10.0, 50.0, 20.0, "", Action::Capture) }.into()
    }

    fn drawn(canvas: &mut WinCanvas, area: Rect) -> Result<(), String> {
        let held = canvas.held.is_held();
        canvas.windows.as_mut().unwrap().controls.draw(&mut canvas.letters, vec![handle()], (area, 1.0, held), true)
    }

    fn events(canvas: &mut WinCanvas) -> Vec<Event> {
        let mut found = Vec::new();
        canvas.hand_on(&mut |event| found.push(event));
        found
    }

    #[test]
    fn a_held_button_is_let_go_also_after_a_drawing_that_failed() {
        for (message, keys) in [(WM_LBUTTONUP, 0), (WM_MOUSEMOVE, 0), (WM_CAPTURECHANGED, 0)] {
            let mut canvas = WinCanvas::new().unwrap();
            drawn(&mut canvas, GAME).unwrap();
            canvas.hears(WM_LBUTTONDOWN, 1, (20, 15));
            assert_eq!(events(&mut canvas), [Event::Pressed(Action::Capture)]);
            assert!(canvas.held.is_held() && drawn(&mut canvas, HUGE).is_err());
            canvas.hears(message, keys, (20, 15));
            assert!(matches!(events(&mut canvas).as_slice(), [Event::Dragged { done: true, .. }]), "{message}");
            assert!(!canvas.held.is_held());
        }
    }

    #[test]
    fn a_press_whose_drawing_fails_holds_nothing() {
        let mut canvas = WinCanvas::new().unwrap();
        drawn(&mut canvas, GAME).unwrap();
        canvas.windows.as_mut().unwrap().controls.place = Some((HUGE, 1.0));
        canvas.hears(WM_LBUTTONDOWN, 1, (20, 15));
        assert!(matches!(events(&mut canvas).as_slice(), [Event::Pressed(Action::Capture), Event::Dragged { done: true, .. }]));
        assert!(!canvas.held.is_held());
    }

    #[test]
    fn what_went_wrong_is_said_once_for_as_long_as_it_stays_the_same() {
        let (mut canvas, begun) = (WinCanvas::new().unwrap(), Instant::now());
        // Each tenth of a second for half an hour, with good drawings between, which say nothing
        for tenth in 0..18_000 {
            canvas.told("one".to_owned(), begun + Duration::from_millis(100 * tenth));
        }
        assert_eq!(canvas.troubles(), ["one"]);
        let later = begun + Duration::from_secs(1800);
        canvas.told("two".to_owned(), later);
        canvas.told("one".to_owned(), later + QUIET / 2);
        canvas.told("two".to_owned(), later + QUIET);
        assert_eq!(canvas.troubles(), ["two", "two"]);
        for number in 0..1000 {
            canvas.told(format!("number {number}"), later + 3 * QUIET);
        }
        assert_eq!((canvas.troubles().len(), canvas.troubles().len()), (DIFFERENT, 0));
    }

    #[test]
    fn a_window_that_windows_moved_is_put_back_at_the_next_drawing() {
        let mut canvas = WinCanvas::new().unwrap();
        drawn(&mut canvas, GAME).unwrap();
        let controls = &mut canvas.windows.as_mut().unwrap().controls;
        controls.window.paint(controls.picture.as_mut().unwrap(), (30, 40), None).unwrap();
        assert_eq!(controls.window.stands_at(), Some((30, 40)));
        drawn(&mut canvas, GAME).unwrap(); // the same shapes at the same place
        assert_eq!(canvas.windows.as_ref().unwrap().controls.window.stands_at(), Some((0, 0)));
    }

    #[test]
    fn a_wait_ends_early_after_something_was_dragged() {
        let mut canvas = WinCanvas::new().unwrap();
        drawn(&mut canvas, GAME).unwrap();
        canvas.hears(WM_LBUTTONDOWN, 1, (20, 15));
        canvas.hears(WM_MOUSEMOVE, 1, (25, 15));
        let (begun, mut told) = (Instant::now(), 0);
        canvas.wait(Duration::from_secs(10), &mut |_| told += 1);
        assert!((SMOOTH..Duration::from_secs(5)).contains(&begun.elapsed()), "{:?}", begun.elapsed());
        assert_eq!(told, 2);
        // And only once
        let begun = Instant::now();
        canvas.wait(SMOOTH * 3, &mut |_| {});
        assert!(begun.elapsed() >= SMOOTH * 3);
    }

    #[test]
    fn a_wish_to_quit_that_is_not_the_canvas_s_is_put_back() {
        let mut canvas = WinCanvas::new().unwrap();
        // SAFETY: it concerns this thread alone.
        unsafe { PostQuitMessage(7) };
        let begun = Instant::now();
        canvas.wait(Duration::from_secs(10), &mut |_| {});
        assert!(begun.elapsed() < Duration::from_secs(5));
        let mut message = MSG::default();
        // SAFETY: it writes one message, which lives until the call is over.
        assert!(unsafe { PeekMessageW(&mut message, None, WM_QUIT, WM_QUIT, PM_REMOVE) }.as_bool());
        assert_eq!((message.message, message.wParam.0), (WM_QUIT, 7));
    }

    #[test]
    fn beneath_a_window_that_has_gone_nothing_is_placed() {
        let canvas = WinCanvas::new().unwrap();
        let gone = WinCanvas::new().unwrap().numbers().unwrap().0; // closed again at once
        let controls = &canvas.windows.as_ref().unwrap().controls.window;
        assert!(!controls.place(After::BeneathOther(&Other::new(gone, 1).unwrap())));
        assert!(Other::new(gone, gone).is_none() && Other::new(0, 1).is_none()); // never the game's window
    }

    /// These windows from the highest to the lowest, and whether each is topmost. All are hidden, and Windows orders them like any others.
    fn ordered(windows: &[&Own]) -> Vec<(isize, bool)> {
        let ours: Vec<isize> = windows.iter().map(|one| one.number()).collect();
        // SAFETY: the calls only ask, and take any number for a window.
        let mut at = unsafe { GetWindow(window(ours[0]), GW_HWNDFIRST) }.ok();
        let mut found = Vec::new();
        while let Some(one) = at {
            if ours.contains(&number(one)) {
                found.push((number(one), is_topmost(one)));
            }
            // SAFETY: as above.
            at = unsafe { GetWindow(one, GW_HWNDNEXT) }.ok();
        }
        found
    }

    #[test]
    fn both_windows_are_placed_as_decided_and_no_other_is_moved() {
        let [game, other, drawing, controls] = [(); 4].map(|()| Own::new(None).unwrap());
        let [game_is, other_is, drawing_is, controls_is] = [&game, &other, &drawing, &controls].map(Own::number);
        let all = || ordered(&[&game, &other, &drawing, &controls]);
        assert!(game.place(After::Ordinary) && other.place(After::Topmost));
        let decided = |what: Move| place(what, game_is, &drawing, &controls);
        decided(Move::Topmost);
        assert_eq!(all(), [(controls_is, true), (drawing_is, true), (other_is, true), (game_is, false)]);
        decided(Move::Stay);
        assert_eq!(all()[..2], [(controls_is, true), (drawing_is, true)]);
        decided(Move::Beneath(other_is));
        assert_eq!(all(), [(other_is, true), (controls_is, true), (drawing_is, true), (game_is, false)]);
        decided(Move::BeneathThenOrdinary(other_is));
        assert_eq!(all(), [(other_is, true), (controls_is, false), (drawing_is, false), (game_is, false)]);
        // A window that has gone, and the game's own, which nothing is ever placed by
        let gone = Own::new(None).unwrap().number();
        decided(Move::Topmost); // from where each step that is still done would show
        let before = all();
        for nothing in [gone, game_is, 0] {
            decided(Move::BeneathThenOrdinary(nothing));
            decided(Move::Beneath(nothing));
            assert_eq!(all(), before);
        }
    }

    #[test]
    fn hiding_or_closing_during_a_drag_ends_it_once() {
        for finish in [WinCanvas::hide, WinCanvas::close] {
            let mut canvas = WinCanvas::new().unwrap();
            drawn(&mut canvas, GAME).unwrap();
            canvas.hears(WM_LBUTTONDOWN, 1, (20, 15));
            assert_eq!(events(&mut canvas), [Event::Pressed(Action::Capture)]);
            finish(&mut canvas);
            assert!(matches!(events(&mut canvas).as_slice(), [Event::Dragged { done: true, .. }]) && !canvas.held.is_held());
            canvas.close();
            assert_eq!(events(&mut canvas), []);
        }
    }

    #[test]
    fn the_pointer_is_where_windows_says_in_the_screen_s_pixels() {
        let asked = || {
            let _pixels = PhysicalPixels::new().unwrap();
            let mut place = POINT::default();
            // SAFETY: it writes one place, which lives until the call is over.
            unsafe { GetCursorPos(&mut place) }.ok().map(|()| (f64::from(place.x), f64::from(place.y)))
        };
        let canvas = WinCanvas::new().unwrap();
        // Somebody can move the mouse meanwhile, so what counts is an answer between two that are the same
        let still = (0..10_000).find_map(|_| {
            let (before, told, after) = (asked(), canvas.pointer(), asked());
            (before == after).then_some((told, before))
        });
        let (told, right) = still.unwrap();
        assert_eq!(told, right);
    }

    #[test]
    fn the_windows_belong_to_no_other() {
        let canvas = WinCanvas::new().unwrap();
        let windows = canvas.windows.as_ref().unwrap();
        for one in [&windows.drawing.window, &windows.controls.window] {
            let one = window(one.number());
            // SAFETY: the calls only ask.
            let (owner, above, desktop) = unsafe { (GetWindow(one, GW_OWNER), GetAncestor(one, GA_PARENT), GetDesktopWindow()) };
            assert!(owner.is_err() && above == desktop);
        }
    }

    /// Every drag of the drawing at `scale`, heard message by message.
    fn dragged(scale: f64, messages: &[(u32, u32, (i32, i32))]) -> Vec<(f64, f64, bool)> {
        let mut canvas = WinCanvas::new().unwrap();
        canvas.windows.as_mut().unwrap().controls.draw(&mut canvas.letters, vec![handle()], (GAME, scale, false), true).unwrap();
        for &(message, keys, place) in messages {
            // The pointer is counted on the screen, where the window can stand anywhere
            let as_one = |(x, y): (i32, i32)| ((y as u32 & 0xFFFF) << 16) | (x as u32 & 0xFFFF);
            canvas.inbox.borrow_mut().push_back(Told { message, keys, place: as_one(place), pointer: as_one((place.0 - 300, place.1 + 700)) });
        }
        let found = events(&mut canvas);
        assert!(!canvas.held.is_held());
        found.into_iter().filter_map(|event| if let Event::Dragged { dx, dy, done, .. } = event { Some((dx, dy, done)) } else { None }).collect()
    }

    #[test]
    fn a_drag_is_told_from_where_it_began_in_the_interface_s_pixels() {
        let (down, moved) = ((WM_LBUTTONDOWN, 1, (40, 30)), |x, y| (WM_MOUSEMOVE, 1, (x, y)));
        let told = [(5.0, -3.0, false), (-10.0, 20.5, false)];
        // Let go elsewhere than at the last move, or lost there
        for (last, end) in [((WM_LBUTTONUP, 0, (44, 30)), (2.0, 0.0)), ((WM_CAPTURECHANGED, 0, (0, 0)), (-10.0, 20.5)), ((WM_MOUSEMOVE, 0, (90, 90)), (-10.0, 20.5))] {
            assert_eq!(dragged(2.0, &[down, moved(50, 24), moved(20, 71), last]), [told[0], told[1], (end.0, end.1, true)], "{}", last.0);
        }
        assert_eq!(dragged(1.0, &[(WM_LBUTTONDOWN, 1, (15, 15)), moved(18, 11), (WM_LBUTTONUP, 0, (18, 11))]), [(3.0, -4.0, false), (3.0, -4.0, true)]);
        // A second press, where the end of the first was not heard, ends that one first
        assert_eq!(
            dragged(1.0, &[(WM_LBUTTONDOWN, 1, (15, 15)), moved(18, 11), (WM_LBUTTONDOWN, 1, (20, 20)), (WM_LBUTTONUP, 0, (20, 21))]),
            [(3.0, -4.0, false), (3.0, -4.0, true), (0.0, 1.0, true)]
        );
    }

    #[test]
    fn a_button_that_cannot_be_dragged_is_only_pressed() {
        let mut canvas = WinCanvas::new().unwrap();
        let plain = Button::new(10.0, 10.0, 50.0, 20.0, "", Action::Capture).into();
        canvas.windows.as_mut().unwrap().controls.draw(&mut canvas.letters, vec![plain], (GAME, 1.0, false), true).unwrap();
        for (message, keys) in [(WM_LBUTTONDOWN, 1), (WM_MOUSEMOVE, 1), (WM_LBUTTONUP, 0)] {
            canvas.hears(message, keys, (20, 15));
        }
        assert_eq!(events(&mut canvas), [Event::Pressed(Action::Capture)]);
    }
}
