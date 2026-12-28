//! The see-through windows over the game. Two lie on the area where the game draws. The lower one holds the drawing and lets every click through. The
//! upper one holds the buttons, the scroll areas and the dialog, and is clear everywhere else, so that Windows hands every other click to the game. Windows'
//! own picture of the game's window has neither in it. Follows `WinCanvas` in `leafpeek/platform/win/overlay.py`.
//!
//! The game's window, and those above it, are only asked about. What makes or changes a window is in `own.rs`.

use std::collections::{HashMap, VecDeque};
use std::rc::Rc;
use std::time::{Duration, Instant};

use system::{Canvas, Event, Face, GameWindow, Rect, Shape, canvas_scale};
use windows::Win32::Foundation::{HWND, POINT, RECT};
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
use crate::stacking::{Above, Move, moved, walk};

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
}

impl Layer {
    fn new(inbox: Option<Rc<Inbox>>) -> Result<Self, String> {
        Ok(Self { window: Own::new(inbox)?, picture: None, shapes: Vec::new(), rects: Vec::new(), painted: None })
    }

    /// Paints again only the part whose shapes changed, and hands Windows that part. A window that only moved is handed over again without painting. After
    /// an error everything is painted at the next drawing.
    fn draw(&mut self, letters: &mut GdiLetters, shapes: Vec<Shape>, (area, scale, dragging): (Rect, f64, bool), takes_mouse: bool) -> Result<(), String> {
        let (width, height) = ((area.width as i32).max(1), (area.height as i32).max(1));
        let mut painted = self.painted.take();
        let picture = match self.picture.take().filter(|picture| (picture.width, picture.height) == (width, height)) {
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
        let moved = painted.is_none_or(|(before, ..)| before != area);
        if moved || changed.is_some() {
            self.window.paint(picture, (area.x as i32, area.y as i32), changed.filter(|_| !moved))?;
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
    /// What went wrong last. It is said once, on the overlay's output for errors, which the host writes in its log.
    trouble: String,
}

/// How many widths of texts are kept.
const KEPT: usize = 2000;

impl WinCanvas {
    pub fn new() -> Result<Self, String> {
        let _pixels = PhysicalPixels::new().map_err(|error| error.to_string())?;
        let (inbox, letters) = (Rc::<Inbox>::default(), GdiLetters::new()?);
        let windows = Some(Windows { drawing: Layer::new(None)?, controls: Layer::new(Some(inbox.clone()))? });
        Ok(Self { windows, inbox, letters, visible: false, held: Held::default(), dragged: false, waiting: VecDeque::new(), widths: HashMap::new(), trouble: String::new() })
    }

    /// The numbers of its windows, for tests: the drawing's and the controls'.
    pub fn numbers(&self) -> Option<(isize, isize)> {
        self.windows.as_ref().map(|windows| (windows.drawing.window.number(), windows.controls.window.number()))
    }

    fn told(&mut self, done: Result<(), String>) {
        let said = done.err().unwrap_or_default();
        if !said.is_empty() && said != self.trouble {
            eprintln!("{said}");
        }
        self.trouble = said;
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
        drawing.draw(&mut self.letters, draws, (area, scale, false), false)?;
        controls.draw(&mut self.letters, takes_mouse, (area, scale, self.held.is_held()), true)?;
        let stacked = stack(game, &area, &drawing.window, &controls.window);
        if !self.visible {
            drawing.window.show(true);
            controls.window.show(true);
            self.visible = true;
        }
        stacked
    }

    /// Paints the controls again when a drag begins or ends: during one, the whole window takes the mouse.
    fn repaint_controls(&mut self) -> Result<(), String> {
        let _pixels = PhysicalPixels::new().map_err(|error| error.to_string())?;
        let Some(Windows { controls, .. }) = &mut self.windows else { return Ok(()) };
        let Some((area, scale, _)) = controls.painted else { return Ok(()) };
        let shapes = controls.shapes.clone();
        controls.draw(&mut self.letters, shapes, (area, scale, self.held.is_held()), true)
    }

    /// The drag is over, and `told` is the last that is said of it.
    fn end(&mut self, told: Option<Event>) -> Option<Event> {
        if let Some(windows) = &self.windows {
            windows.controls.window.let_mouse_go();
        }
        let painted = self.repaint_controls();
        self.told(painted);
        told
    }

    /// What a message of the mouse means for the player's buttons.
    fn handle(&mut self, told: Told) -> Option<Event> {
        let controls = &self.windows.as_ref()?.controls;
        let (area, scale, _) = controls.painted?;
        let (place, pointer) = (halves(told.place), halves(told.pointer));
        match meaning(told.message, told.keys, self.held.is_held()) {
            Meaning::Press => {
                let button = button_at(&controls.shapes, place.0, place.1, scale)?;
                self.waiting.extend(self.held.end()); // one that is still held, whose end was not heard
                let pressed = self.held.press(button, pointer);
                controls.window.take_mouse();
                let painted = self.repaint_controls();
                self.told(painted);
                Some(pressed)
            }
            Meaning::Move => {
                self.dragged = true;
                self.held.moved(pointer, scale)
            }
            Meaning::Release => {
                let told = self.held.release(pointer, scale);
                self.end(told)
            }
            Meaning::End => {
                let told = self.held.end();
                self.end(told)
            }
            Meaning::Turn => {
                // Its place is on the screen, and the window lies on the game's area.
                let turned = scroll_at(&controls.shapes, place.0 - area.x as i32, place.1 - area.y as i32, scale)?;
                Some(Event::Turned { wheel: turned.wheel.clone(), steps: steps(told.keys) })
            }
            Meaning::Nothing => None,
        }
    }

    /// Hands on what Windows told. Nothing is borrowed while the host acts.
    fn hand_on(&mut self, act: &mut dyn FnMut(Event)) {
        loop {
            while let Some(event) = self.waiting.pop_front() {
                act(event);
            }
            let Some(told) = self.inbox.borrow_mut().pop_front() else { return };
            let event = self.handle(told);
            self.waiting.extend(event);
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

/// Puts both windows where they belong among the others. An error is for the log: they stay where they were, and the next drawing tries again.
fn stack(game: HWND, area: &Rect, drawing: &Own, controls: &Own) -> Result<(), String> {
    // SAFETY: both only ask, and take any number for a window.
    let step = |from: isize| unsafe { GetWindow(window(from), GW_HWNDPREV) }.ok().map(number).filter(|&found| found != 0);
    // SAFETY: as above.
    let exists = |handle: isize| unsafe { IsWindow(Some(window(handle))) }.as_bool();
    let Some(found) = walk(number(game), step, exists) else {
        return Err("the windows above the game could not all be read; the overlay stays where it was until they can".to_owned());
    };
    let own = [drawing.number(), controls.number()];
    let found: Vec<Above> = found.into_iter().map(|handle| above(window(handle), own.contains(&handle))).collect();
    let (other, then_ordinary) = match moved(&found, area, is_topmost(game), drawing.number(), controls.number()) {
        Move::Stay => return Ok(()),
        Move::Topmost => {
            drawing.place(After::Topmost);
            controls.place(After::Topmost); // the last one placed lies highest
            return Ok(());
        }
        Move::Beneath(other) => (other, false),
        Move::BeneathThenOrdinary(other) => (other, true),
    };
    // When the other window has gone meanwhile, nothing more is moved.
    if Other::new(other, number(game)).is_some_and(|other| controls.place(After::BeneathOther(&other))) {
        if then_ordinary {
            controls.place(After::Ordinary);
        }
        drawing.place(After::Beneath(controls));
    }
    Ok(())
}

impl Canvas for WinCanvas {
    fn show(&mut self, window: &GameWindow, shapes: &[Shape]) {
        let done = self.show_now(window, shapes);
        self.told(done);
    }

    fn hide(&mut self) {
        if self.held.is_held() {
            let last = self.held.end();
            let told = self.end(last);
            self.waiting.extend(told);
        }
        if let Some(windows) = self.windows.as_ref().filter(|_| self.visible) {
            windows.drawing.window.show(false);
            windows.controls.window.show(false);
        }
        self.visible = false;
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
        let (width, _) = self.letters.measure(text, Font::of(face, weight), pixels);
        self.widths.insert(key, width);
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
