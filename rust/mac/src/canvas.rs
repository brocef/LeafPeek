//! The overlay's windows on a Mac: see-through, over the game, and never active. One holds the drawing and lets every click through to the game. Each
//! button, each scroll area and the dialog has a small window of its own that takes the mouse, so that all other clicks go to the game. Follows
//! `MacCanvas` in `leafpeek/platform/mac/overlay.py`.

use std::cell::Cell;
use std::collections::HashMap;
use std::rc::Rc;
use std::time::{Duration, Instant};

use objc2::rc::{Retained, autoreleasepool};
use objc2::{MainThreadMarker, MainThreadOnly};
use objc2_app_kit::{
    NSApplication, NSApplicationActivationPolicy, NSBackingStoreType, NSColor, NSEvent, NSEventMask, NSEventType, NSPanel, NSScreen, NSWindow, NSWindowCollectionBehavior,
    NSWindowNumberListOptions, NSWindowOrderingMode, NSWindowStyleMask,
};
use objc2_foundation::{NSDate, NSDefaultRunLoopMode};
use system::{Button, Canvas, Cover, Dialog, Event, Face, GameWindow, Rect, ScrollArea, Shape, canvas_scale};

use crate::choose::{WindowInfo, is_covered};
use crate::covering;
use crate::draw::{self, rect};
use crate::keeping::{Drawing, Seen, Stood, Why, Window, again};
use crate::list;
use crate::views::{Content, Events, View};

/// The highest layer on which the game's window was seen.
const GAME_LAYER: i64 = 26;
/// The time between two pictures of the overlay while something is dragged.
const SMOOTH: Duration = Duration::from_millis(30);
/// How many widths of texts are kept.
const KEPT: usize = 2000;

/// A window of the overlay, and what it shows.
struct Pane {
    window: Retained<NSPanel>,
    view: Retained<View>,
    /// Where it was last asked to stand, as AppKit counts places.
    asked: Cell<Rect>,
}

impl Pane {
    /// A see-through window that never becomes active and never takes the keyboard. Without `clicks` the mouse goes through it.
    fn new(main: MainThreadMarker, events: &Rc<Events>, clicks: bool) -> Self {
        let style = NSWindowStyleMask::Borderless | NSWindowStyleMask::NonactivatingPanel;
        let window = NSPanel::initWithContentRect_styleMask_backing_defer(NSPanel::alloc(main), rect(0.0, 0.0, 1.0, 1.0), style, NSBackingStoreType::Buffered, false);
        window.setOpaque(false);
        window.setBackgroundColor(Some(&NSColor::clearColor()));
        window.setHasShadow(false);
        window.setIgnoresMouseEvents(!clicks);
        window.setHidesOnDeactivate(false);
        // SAFETY: with false, closing the window does not let go of it a second time; `Retained` does that alone.
        unsafe { window.setReleasedWhenClosed(false) };
        window.setCollectionBehavior(NSWindowCollectionBehavior::CanJoinAllSpaces | NSWindowCollectionBehavior::FullScreenAuxiliary | NSWindowCollectionBehavior::IgnoresCycle);
        let view = View::new(main, events);
        window.setContentView(Some(&view));
        Self { window, view, asked: Cell::new(Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 }) }
    }

    fn put(&self, content: Content, scale: f64) {
        self.view.put(content, scale);
        self.view.mark();
    }

    /// As AppKit counts places: from the bottom left corner of the main screen.
    fn stand(&self, place: Rect) {
        self.asked.set(place);
        self.window.setFrame_display(rect(place.x, place.y, place.width, place.height), false);
    }

    /// The same for a window that shows its part of the game with `content`. At another size than before it draws at once, together with the change: macOS would else show
    /// for a moment the old picture in the new window, where it lies elsewhere on the game.
    fn stand_with(&self, place: Rect, content: Content, scale: f64) {
        self.put(content, scale);
        let before = self.asked.get();
        if (before.width, before.height) == (place.width, place.height) {
            return self.stand(place);
        }
        self.asked.set(place);
        self.window.setFrame_display(rect(place.x, place.y, place.width, place.height), true);
    }

    fn seen(&self) -> Window {
        let frame = self.window.frame();
        let place = Rect { x: frame.origin.x, y: frame.origin.y, width: frame.size.width, height: frame.size.height };
        Window { place, per_point: self.window.backingScaleFactor(), visible: self.window.isVisible() }
    }

    fn put_away(&self) {
        self.window.orderOut(None);
    }

    /// Directly above another window of the overlay, on this layer.
    fn above(&self, other: isize, level: isize) {
        self.window.setLevel(level);
        self.window.orderWindow_relativeTo(NSWindowOrderingMode::Above, other);
    }
}

/// Where the game's picture lies on the screen.
#[derive(Clone, Copy)]
struct Ground {
    area: Rect,
    scale: f64,
    /// AppKit counts y upwards from the bottom of the main screen.
    main_height: f64,
}

impl Ground {
    /// Puts a window where a shape stands in the game's picture.
    fn place(&self, pane: &Pane, x: f64, y: f64, width: f64, height: f64) {
        let (s, top) = (self.scale, self.area.y + y * self.scale);
        pane.stand(Rect { x: self.area.x + x * s, y: self.main_height - top - height * s, width: width * s, height: height * s });
    }
}

/// See `MacCanvas::game`. None when the window is gone.
pub type Look = fn(u64) -> Option<(WindowInfo, bool)>;

fn look(id: u64) -> Option<(WindowInfo, bool)> {
    let info = list::window_info(id)?;
    let covered = is_covered(&info, &list::windows_above(id), i64::from(std::process::id()));
    Some((info, covered))
}

/// One of the overlay's windows as macOS has it, for tests.
#[derive(Debug, Clone, PartialEq)]
pub struct Shown {
    /// "drawing", "scroll", "button", "dialog" or "dialog button".
    pub kind: &'static str,
    /// From the top left corner of the main screen, in points.
    pub place: Rect,
    pub visible: bool,
    pub takes_mouse: bool,
    /// Its place among this program's windows, 0 being the front; None when it is not among them.
    pub from_front: Option<usize>,
}

/// How many windows of each kind the last drawing took; the others are put away.
#[derive(Clone, Copy)]
struct Uses {
    scrolls: usize,
    buttons: usize,
    dialog: bool,
    dialog_buttons: usize,
}

/// The last drawing that is in sight.
struct Drawn {
    uses: Uses,
    stood: Stood,
    at: Instant,
}

pub struct MacCanvas {
    main: MainThreadMarker,
    app: Retained<NSApplication>,
    events: Rc<Events>,
    /// How much of the game the drawing's window covers.
    cover: Cover,
    drawing: Pane,
    /// Each list and the dialog's window grow when they are first needed, and are kept.
    buttons: Vec<Pane>,
    dialog: Option<Pane>,
    dialog_buttons: Vec<Pane>,
    scrolls: Vec<Pane>,
    /// What macOS says of the game's window, and whether another program's window covers it. A test hands in its own.
    game: Look,
    /// None while nothing is in sight.
    drawn: Option<Drawn>,
    /// Why the last `keep` said false, for tests.
    why: Option<Why>,
    /// Widths in points, by text, size in points, face and weight.
    widths: HashMap<(String, u64, Face, u16), f64>,
}

impl MacCanvas {
    /// The error is for a call outside the program's main thread, where AppKit does not work.
    pub fn new() -> Result<Self, String> {
        Self::over(look)
    }

    /// A canvas that asks `game` for the game's window in place of macOS.
    pub fn over(game: Look) -> Result<Self, String> {
        let main = MainThreadMarker::new().ok_or("the overlay can only be made on the program's main thread")?;
        let app = NSApplication::sharedApplication(main);
        app.setActivationPolicy(NSApplicationActivationPolicy::Accessory); // no icon in the Dock, and never active
        let events = Rc::<Events>::default();
        let drawing = Pane::new(main, &events, false);
        let (buttons, dialog_buttons, scrolls) = Default::default();
        Ok(Self { main, app, events, cover: Cover::default(), drawing, buttons, dialog: None, dialog_buttons, scrolls, game, drawn: None, why: None, widths: HashMap::new() })
    }

    fn main_height(&self) -> Option<f64> {
        Some(NSScreen::screens(self.main).firstObject()?.frame().size.height)
    }

    /// Every window that was made so far, as macOS has it.
    pub fn state(&self) -> Vec<Shown> {
        let main_height = self.main_height().unwrap_or_default();
        let order: Vec<isize> =
            NSWindow::windowNumbersWithOptions(NSWindowNumberListOptions(0), self.main).iter().flat_map(|numbers| numbers.iter().map(|number| number.as_isize())).collect();
        let shown = |kind: &'static str, pane: &Pane| {
            let (window, frame) = (&pane.window, pane.window.frame());
            let place = Rect { x: frame.origin.x, y: main_height - frame.origin.y - frame.size.height, width: frame.size.width, height: frame.size.height };
            let from_front = order.iter().position(|&number| number == window.windowNumber());
            Shown { kind, place, visible: window.isVisible(), takes_mouse: !window.ignoresMouseEvents(), from_front }
        };
        let of = |kind: &'static str, panes: &[Pane]| panes.iter().map(|pane| shown(kind, pane)).collect::<Vec<_>>();
        let dialog = self.dialog.as_ref().map(|pane| shown("dialog", pane));
        [vec![shown("drawing", &self.drawing)], of("scroll", &self.scrolls), of("button", &self.buttons), dialog.into_iter().collect(), of("dialog button", &self.dialog_buttons)]
            .concat()
    }

    fn all(&self) -> impl Iterator<Item = &Pane> {
        [&self.drawing].into_iter().chain(&self.scrolls).chain(&self.buttons).chain(&self.dialog).chain(&self.dialog_buttons)
    }

    /// The layer of the overlay's windows. Over an uncovered game it is above both layers on which the game was seen: a click puts the game before
    /// everything of its own layer, and can move it from 0 to 26, and the overlay would flicker.
    fn order_drawing(&self, id: u64, info: &WindowInfo, covered: bool) {
        let (window, layer) = (&self.drawing.window, info.layer.unwrap_or(0));
        if covered {
            return self.drawing.above(id as isize, layer as isize); // above the game, and below what covers it
        }
        let level = (layer.max(GAME_LAYER) + 1) as isize;
        if window.level() != level || !window.isVisible() {
            window.setLevel(level);
            window.orderFrontRegardless();
        }
    }

    /// What macOS says of the game's window, and whether it is covered; None when it is closed, minimized or on another desktop.
    fn on_screen(&self, id: u64) -> Option<(WindowInfo, bool)> {
        (self.game)(id).filter(|(info, _)| info.on_screen)
    }

    /// Every window that the last drawing took: the drawing, the scroll areas, the buttons, the dialog and its buttons.
    fn in_use(&self, uses: Uses) -> impl Iterator<Item = &Pane> {
        let dialog = self.dialog.iter().filter(move |_| uses.dialog);
        [&self.drawing]
            .into_iter()
            .chain(self.scrolls.iter().take(uses.scrolls))
            .chain(self.buttons.iter().take(uses.buttons))
            .chain(dialog)
            .chain(self.dialog_buttons.iter().take(uses.dialog_buttons))
    }

    fn seen(&self, uses: Uses, main_height: f64) -> Seen {
        Seen { main_height, windows: self.in_use(uses).map(Pane::seen).collect() }
    }

    /// Puts the windows in their order, from the lowest to the highest. That is done at every drawing and at every look at the game: macOS may have brought one
    /// of them before the others. All are on the drawing's layer, so what covers the game covers them too.
    fn order(&self, id: u64, (info, covered): (&WindowInfo, bool), uses: Uses) {
        self.order_drawing(id, info, covered);
        let level = self.drawing.window.level();
        let number = |pane: &Pane| pane.window.windowNumber();
        // Each directly above the window `below`, so that the first one ends up highest. Gives the highest window then.
        let above = |panes: &[Pane], count: usize, below: isize| {
            panes.iter().take(count).for_each(|pane| pane.above(below, level));
            panes.iter().take(count).next().map_or(below, number)
        };
        let highest = above(&self.scrolls, uses.scrolls, number(&self.drawing));
        let highest = above(&self.buttons, uses.buttons, highest);
        if let Some(dialog) = self.dialog.as_ref().filter(|_| uses.dialog) {
            dialog.above(highest, level);
            above(&self.dialog_buttons, uses.dialog_buttons, number(dialog));
        }
    }

    /// How many scroll areas there are, each with its window in place.
    fn place_scrolls(&mut self, shapes: &[Shape], ground: Ground) -> usize {
        let scrolls: Vec<&ScrollArea> = shapes.iter().filter_map(|shape| if let Shape::ScrollArea(area) = shape { Some(area) } else { None }).collect();
        while self.scrolls.len() < scrolls.len() {
            self.scrolls.push(Pane::new(self.main, &self.events, true));
        }
        for (pane, area) in self.scrolls.iter().zip(&scrolls) {
            ground.place(pane, area.x, area.y, area.width, area.height);
            pane.view.put(Content::Scroll(area.wheel.clone()), ground.scale);
        }
        for pane in self.scrolls.iter().skip(scrolls.len()) {
            pane.view.put(Content::Nothing, ground.scale);
            pane.put_away();
        }
        scrolls.len()
    }

    fn show_now(&mut self, window: &GameWindow, shapes: &[Shape]) {
        let (Some((info, covered)), Some(main_height)) = (self.on_screen(window.id), self.main_height()) else {
            return self.hide();
        };
        draw::lacked(); // what an earlier drawing lacked does not count for this one
        let (area, scale) = (window.screen, canvas_scale(window));
        let ground = Ground { area, scale, main_height };
        let drawn: Vec<Shape> = shapes.iter().filter(|shape| shape.draws()).cloned().collect();
        let part = match self.cover {
            Cover::Game => Rect { x: 0.0, y: 0.0, ..area },
            Cover::Shapes => covering::part(&drawn, (area.width, area.height), scale, |text| draw::text_size(text, scale)),
        };
        let place = Rect { x: area.x + part.x, y: main_height - area.y - part.y - part.height, ..part };
        self.drawing.stand_with(place, Content::Shapes(drawn, (part.x, part.y)), scale);
        let scrolls = self.place_scrolls(shapes, ground);
        let new = || Pane::new(self.main, &self.events, true);
        let buttons = place_buttons(&mut self.buttons, shapes, ground, new);
        let dialog: Option<&Dialog> = shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None });
        if let Some(dialog) = dialog {
            let pane = self.dialog.get_or_insert_with(new);
            ground.place(pane, dialog.x, dialog.y, dialog.width, dialog.height);
            pane.put(Content::Dialog(dialog.clone()), scale);
        } else {
            self.dialog.iter().for_each(Pane::put_away);
        }
        let dialog_buttons = place_buttons(&mut self.dialog_buttons, dialog.map_or(&[], |dialog| &dialog.contents), ground, new);
        let uses = Uses { scrolls, buttons, dialog: dialog.is_some(), dialog_buttons };
        self.order(window.id, (&info, covered), uses);
        let stood = Stood { asked: self.in_use(uses).map(|pane| pane.asked.get()).collect(), seen: self.seen(uses, main_height) };
        self.drawn = Some(Drawn { uses, stood, at: Instant::now() });
    }

    /// The error is why the shapes have to be shown again.
    fn keep_now(&mut self, window: &GameWindow) -> Result<(), Why> {
        let drawn = self.drawn.as_ref().ok_or(Why::NotShown)?;
        let (Some((info, covered)), Some(main_height)) = (self.on_screen(window.id), self.main_height()) else {
            self.hide(); // through `hide`, so that a drag ends
            return Ok(());
        };
        let waits = self.in_use(drawn.uses).any(|pane| pane.view.waits()); // a scroll area is never marked, so it never waits
        let drawing = Drawing { age: drawn.at.elapsed(), lacked: draw::lacked(), waits };
        if let Some(why) = again(&drawn.stood, &self.seen(drawn.uses, main_height), drawing) {
            return Err(why);
        }
        self.order(window.id, (&info, covered), drawn.uses);
        Ok(())
    }

    /// Why the last `keep` said false; None when it said true. For tests.
    pub fn why(&self) -> Option<Why> {
        self.why
    }

    /// How often each window in use drew, for tests: the drawing, the scroll areas, which never do, the buttons, the dialog and its buttons.
    pub fn drawings(&self) -> Vec<usize> {
        self.drawn.iter().flat_map(|drawn| self.in_use(drawn.uses)).map(|pane| pane.view.drawings()).collect()
    }

    /// The window at this place of `state`, for tests.
    fn pane(&self, number: usize) -> Option<&Pane> {
        self.all().nth(number)
    }

    /// Moves a window by so many points behind the canvas' back, for tests.
    pub fn nudge(&self, number: usize, by: f64) {
        if let Some(pane) = self.pane(number) {
            let place = pane.seen().place;
            pane.window.setFrame_display(rect(place.x + by, place.y, place.width, place.height), false);
        }
    }

    /// Takes a window off the screen behind the canvas' back, for tests.
    pub fn take_away(&self, number: usize) {
        if let Some(pane) = self.pane(number) {
            pane.put_away();
        }
    }

    /// Brings a window before all others of its layer, as macOS may do with one that was clicked. For tests.
    pub fn bring_to_front(&self, number: usize) {
        if let Some(pane) = self.pane(number) {
            pane.window.orderFrontRegardless();
        }
    }

    /// As if macOS had not given something while the windows drew, for tests: a picture that is drawn into nothing.
    pub fn lack(&self) {
        let pixels = std::sync::Arc::new(picture::Pixels::by_rows(1, 1, |_, _| ()));
        draw::draw(&system::Picture::new(0.0, 0.0, 1.0, 1.0, pixels).into(), draw::Placed { scale: 1.0, dx: 0.0, dy: 0.0 });
    }

    /// Presses the mouse on a window, for tests, which move no real mouse.
    pub fn press(&self, number: usize) {
        if let Some(pane) = self.pane(number) {
            pane.view.pressed(NSEvent::mouseLocation());
        }
    }
}

/// How many buttons there are, each with its window in place.
fn place_buttons(panes: &mut Vec<Pane>, shapes: &[Shape], ground: Ground, new: impl Fn() -> Pane) -> usize {
    let buttons: Vec<&Button> = shapes.iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect();
    while panes.len() < buttons.len() {
        panes.push(new());
    }
    for (pane, button) in panes.iter().zip(&buttons) {
        ground.place(pane, button.x, button.y, button.width, button.height);
        pane.put(Content::Button((*button).clone()), ground.scale);
    }
    panes.iter().skip(buttons.len()).for_each(Pane::put_away);
    buttons.len()
}

impl Canvas for MacCanvas {
    fn cover(&mut self, cover: Cover) {
        self.cover = cover;
    }

    fn show(&mut self, window: &GameWindow, shapes: &[Shape]) {
        autoreleasepool(|_| self.show_now(window, shapes));
    }

    fn keep(&mut self, window: &GameWindow) -> bool {
        self.why = autoreleasepool(|_| self.keep_now(window)).err();
        self.why.is_none()
    }

    /// A drag that is under way ends, since its button goes: its windows get no more of the mouse that count.
    fn hide(&mut self) {
        for pane in self.all() {
            pane.view.let_go();
            pane.put_away();
        }
        self.drawn = None;
    }

    fn wait(&mut self, time: Duration, act: &mut dyn FnMut(Event)) {
        let begun = Instant::now();
        let end = NSDate::dateWithTimeIntervalSinceNow(time.as_secs_f64());
        let step = || {
            autoreleasepool(|_| {
                // SAFETY: a constant of Foundation, set before the program starts and never changed.
                let mode = unsafe { NSDefaultRunLoopMode };
                let event = self.app.nextEventMatchingMask_untilDate_inMode_dequeue(NSEventMask::Any, Some(&end), mode, true)?;
                self.app.sendEvent(&event);
                Some(event.r#type())
            })
        };
        // Taken out one by one, so that nothing is borrowed while the host acts.
        let mut tell_all = || {
            while let Some(event) = { self.events.borrow_mut().pop_front() } {
                act(event);
            }
        };
        tell_all(); // that a drag ended by hiding, for which macOS sends nothing
        while let Some(kind) = step() {
            tell_all();
            if kind == NSEventType::LeftMouseDragged && begun.elapsed() > SMOOTH {
                return;
            }
        }
    }

    fn close(&mut self) {
        self.all().for_each(|pane| pane.window.close());
        self.drawn = None;
    }

    /// Kept in points, so that a width serves every scale with the same size of the font.
    fn measure(&mut self, text: &str, size: f64, face: Face, weight: u16, scale: f64) -> f64 {
        let points = size * scale;
        let key = (text.to_owned(), points.to_bits(), face, weight);
        if let Some(width) = self.widths.get(&key) {
            return width / scale;
        }
        if self.widths.len() >= KEPT {
            self.widths.clear();
        }
        let width = draw::width(text, face, weight, points);
        self.widths.insert(key, width);
        width / scale
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        autoreleasepool(|_| {
            let place = NSEvent::mouseLocation();
            Some((place.x, self.main_height()? - place.y))
        })
    }
}
