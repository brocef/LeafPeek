//! The overlay's windows on a Mac: see-through, over the game, and never active. One holds the drawing and lets every click through to the game. Each
//! button, each scroll area and the dialog has a small window of its own that takes the mouse, so that all other clicks go to the game. Follows
//! `MacCanvas` in `leafpeek/platform/mac/overlay.py`.

use std::collections::HashMap;
use std::rc::Rc;
use std::time::{Duration, Instant};

use objc2::rc::{Retained, autoreleasepool};
use objc2::{MainThreadMarker, MainThreadOnly};
use objc2_app_kit::{
    NSApplication, NSApplicationActivationPolicy, NSBackingStoreType, NSColor, NSEvent, NSEventMask, NSEventType, NSPanel, NSScreen, NSWindowCollectionBehavior,
    NSWindowOrderingMode, NSWindowStyleMask,
};
use objc2_foundation::{NSDate, NSDefaultRunLoopMode};
use system::{Button, Canvas, Event, Face, GameWindow, Rect, Shape, canvas_scale};

use crate::choose::is_covered;
use crate::draw::rect;
use crate::list;
use crate::views::{Content, Shared, View};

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
}

impl Pane {
    /// A see-through window that never becomes active and never takes the keyboard. Without `clicks` the mouse goes through it.
    fn new(main: MainThreadMarker, shared: &Rc<Shared>, clicks: bool) -> Self {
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
        let view = View::new(main, shared);
        window.setContentView(Some(&view));
        Self { window, view }
    }

    fn put(&self, content: Content, scale: f64) {
        self.view.put(content, scale);
        self.view.setNeedsDisplay(true);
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
        pane.window.setFrame_display(rect(self.area.x + x * s, self.main_height - top - height * s, width * s, height * s), false);
    }
}

pub struct MacCanvas {
    main: MainThreadMarker,
    app: Retained<NSApplication>,
    shared: Rc<Shared>,
    drawing: Pane,
    /// Each list and the dialog's window grow when they are first needed, and are kept.
    buttons: Vec<Pane>,
    dialog: Option<Pane>,
    dialog_buttons: Vec<Pane>,
    scrolls: Vec<Pane>,
    /// Widths in points, by text, size in points, face and weight.
    widths: HashMap<(String, u64, Face, u16), f64>,
}

impl MacCanvas {
    /// The error is for a call outside the program's main thread, where AppKit does not work.
    pub fn new() -> Result<Self, String> {
        let main = MainThreadMarker::new().ok_or("the overlay can only be made on the program's main thread")?;
        let app = NSApplication::sharedApplication(main);
        app.setActivationPolicy(NSApplicationActivationPolicy::Accessory); // no icon in the Dock, and never active
        let shared = Rc::<Shared>::default();
        let drawing = Pane::new(main, &shared, false);
        Ok(Self { main, app, shared, drawing, buttons: Vec::new(), dialog: None, dialog_buttons: Vec::new(), scrolls: Vec::new(), widths: HashMap::new() })
    }

    fn main_height(&self) -> Option<f64> {
        Some(NSScreen::screens(self.main).firstObject()?.frame().size.height)
    }

    fn all(&self) -> impl Iterator<Item = &Pane> {
        [&self.drawing].into_iter().chain(&self.scrolls).chain(&self.buttons).chain(&self.dialog).chain(&self.dialog_buttons)
    }

    /// The layer of the overlay's windows. Over an uncovered game it is above both layers on which the game was seen: a click puts the game before
    /// everything of its own layer, and can move it from 0 to 26, and the overlay would flicker.
    fn order_drawing(&self, id: u64, info: &crate::choose::WindowInfo) {
        let (window, layer) = (&self.drawing.window, info.layer.unwrap_or(0));
        if is_covered(info, &list::windows_above(id), i64::from(std::process::id())) {
            return self.drawing.above(id as isize, layer as isize); // above the game, and below what covers it
        }
        let level = (layer.max(GAME_LAYER) + 1) as isize;
        if window.level() != level || !window.isVisible() {
            window.setLevel(level);
            window.orderFrontRegardless();
        }
    }

    /// The scroll areas' windows directly above the drawing, so that the buttons, which are placed after them, lie above them all.
    fn show_scrolls(&mut self, shapes: &[Shape], ground: Ground) {
        let scrolls: Vec<_> = shapes.iter().filter_map(|shape| if let Shape::ScrollArea(area) = shape { Some(area) } else { None }).collect();
        while self.scrolls.len() < scrolls.len() {
            self.scrolls.push(Pane::new(self.main, &self.shared, true));
        }
        for (pane, area) in self.scrolls.iter().zip(&scrolls) {
            ground.place(pane, area.x, area.y, area.width, area.height);
            pane.view.put(Content::Scroll(area.wheel.clone()), ground.scale);
            pane.above(self.drawing.window.windowNumber(), self.drawing.window.level());
        }
        for pane in self.scrolls.iter().skip(scrolls.len()) {
            pane.view.put(Content::Nothing, ground.scale);
            pane.put_away();
        }
    }

    fn show_now(&mut self, window: &GameWindow, shapes: &[Shape]) {
        let info = list::window_info(window.id).filter(|info| info.on_screen);
        let (Some(info), Some(main_height)) = (info, self.main_height()) else {
            return self.hide(); // closed, minimised, or on another desktop
        };
        let (area, scale) = (window.screen, canvas_scale(window));
        let ground = Ground { area, scale, main_height };
        self.drawing.window.setFrame_display(rect(area.x, main_height - area.y - area.height, area.width, area.height), false);
        self.drawing.put(Content::Shapes(shapes.iter().filter(|shape| shape.draws()).cloned().collect()), scale);
        self.order_drawing(window.id, &info);
        self.show_scrolls(shapes, ground);

        let level = self.drawing.window.level();
        let number = |pane: &Pane| pane.window.windowNumber();
        let has_scrolls = shapes.iter().any(|shape| matches!(shape, Shape::ScrollArea(_)));
        let mut highest = self.scrolls.first().filter(|_| has_scrolls).map_or(number(&self.drawing), number);
        let new = || Pane::new(self.main, &self.shared, true);
        if show_buttons(&mut self.buttons, shapes, ground, (highest, level), new) {
            highest = self.buttons.first().map_or(highest, number);
        }
        // The dialog above the highest button, and its own buttons above it. That is done at every drawing, since the other buttons were just put above
        // the drawing again. All are on the drawing's layer, so what covers the game covers them too.
        let Some(dialog) = shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None }) else {
            return self.dialog.iter().chain(&self.dialog_buttons).for_each(Pane::put_away);
        };
        let pane = self.dialog.get_or_insert_with(new);
        ground.place(pane, dialog.x, dialog.y, dialog.width, dialog.height);
        pane.put(Content::Dialog(dialog.clone()), scale);
        pane.above(highest, level);
        show_buttons(&mut self.dialog_buttons, &dialog.contents, ground, (number(pane), level), new);
    }
}

/// Each button's window directly above the window `below`, on its layer, so that the first button ends up highest. Whether there was any button.
fn show_buttons(panes: &mut Vec<Pane>, shapes: &[Shape], ground: Ground, (below, level): (isize, isize), new: impl Fn() -> Pane) -> bool {
    let buttons: Vec<&Button> = shapes.iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect();
    while panes.len() < buttons.len() {
        panes.push(new());
    }
    for (pane, button) in panes.iter().zip(&buttons) {
        ground.place(pane, button.x, button.y, button.width, button.height);
        pane.put(Content::Button((*button).clone()), ground.scale);
        pane.above(below, level);
    }
    panes.iter().skip(buttons.len()).for_each(Pane::put_away);
    !buttons.is_empty()
}

impl Canvas for MacCanvas {
    fn show(&mut self, window: &GameWindow, shapes: &[Shape]) {
        autoreleasepool(|_| self.show_now(window, shapes));
    }

    fn hide(&mut self) {
        self.all().for_each(Pane::put_away);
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
        while let Some(kind) = step() {
            // Taken out one by one, so that nothing is borrowed while the host acts.
            while let Some(event) = { self.shared.events.borrow_mut().pop_front() } {
                act(event);
            }
            if kind == NSEventType::LeftMouseDragged && begun.elapsed() > SMOOTH {
                return;
            }
        }
    }

    fn close(&mut self) {
        self.all().for_each(|pane| pane.window.close());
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
        let width = self.shared.fonts.width(text, face, weight, points);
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
