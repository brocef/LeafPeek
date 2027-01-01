//! The contents of the overlay's windows: AppKit calls them "views". Each draws its part and takes the mouse for it. What the player does goes into a
//! list that the canvas empties. Follows the classes `OverlayView`, `ButtonView`, `DialogView` and `ScrollView` of `leafpeek/platform/mac/overlay.py`.

use std::cell::{Cell, RefCell};
use std::collections::VecDeque;
use std::rc::Rc;

use objc2::rc::{Retained, autoreleasepool};
use objc2::{DefinedClass, MainThreadMarker, MainThreadOnly, define_class, msg_send};
use objc2_app_kit::{NSDeviceRGBColorSpace, NSEvent, NSView};
use objc2_foundation::{NSObjectProtocol, NSPoint, NSRect};
use picture::Pixels;
use system::{Button, Dialog, Event, Face, Shape, Wheel};

use crate::draw::{self, Placed};

/// What the player did and nobody was told yet, in one list for all views.
pub type Events = RefCell<VecDeque<Event>>;

/// What a view shows.
#[derive(Default)]
pub enum Content {
    #[default]
    Nothing,
    /// The drawing: outlines, lines, texts and the like. Then where in the game the view's top left corner lies, in points: (0, 0) unless the view covers only a part of it.
    Shapes(Vec<Shape>, (f64, f64)),
    Button(Button),
    /// A button's window before it has one: only the background and the border.
    EmptyButton,
    Dialog(Dialog),
    Scroll(Wheel),
}

/// A button on which the mouse was pressed, and where on the screen the mouse was then and was last, with y counted upwards.
struct Held {
    button: Button,
    from: NSPoint,
    last: NSPoint,
}

pub struct State {
    events: Rc<Events>,
    content: RefCell<Content>,
    /// Units of the screen for one pixel of the game's picture.
    scale: Cell<f64>,
    /// Until the mouse is let go. The view can show another button before that.
    held: RefCell<Option<Held>>,
    /// It is to be drawn, and macOS has not had it draw yet.
    waits: Cell<bool>,
    /// How often it drew, for tests.
    drawings: Cell<usize>,
}

define_class!(
    // SAFETY: NSView may be the parent of any class; the views are used on the main thread alone, which its kind of thread says; and the class has no
    // `Drop`, which could run at the wrong moment.
    #[unsafe(super(NSView))]
    #[thread_kind = MainThreadOnly]
    #[name = "LeafPeekView"]
    #[ivars = State]
    pub struct View;

    // SAFETY: NSObject asks nothing more of a class.
    unsafe impl NSObjectProtocol for View {}

    // SAFETY: each of these has the arguments and the answer that AppKit's documentation gives for its name.
    impl View {
        /// y counts down from the top, as in the game's picture.
        #[unsafe(method(isFlipped))]
        fn is_flipped(&self) -> bool {
            true
        }

        /// The first click counts, although LeafPeek is never the active program.
        #[unsafe(method(acceptsFirstMouse:))]
        fn accepts_first_mouse(&self, _event: Option<&NSEvent>) -> bool {
            true
        }

        #[unsafe(method(mouseDown:))]
        fn mouse_down(&self, _event: &NSEvent) {
            self.pressed(NSEvent::mouseLocation());
        }

        #[unsafe(method(mouseDragged:))]
        fn mouse_dragged(&self, _event: &NSEvent) {
            self.dragged(NSEvent::mouseLocation(), false);
        }

        #[unsafe(method(mouseUp:))]
        fn mouse_up(&self, _event: &NSEvent) {
            self.dragged(NSEvent::mouseLocation(), true);
        }

        /// In lines, with fractions from a trackpad, and in the direction that the player chose for scrolling.
        #[unsafe(method(scrollWheel:))]
        fn scroll_wheel(&self, event: &NSEvent) {
            self.turned(event.deltaY());
        }

        #[unsafe(method(drawRect:))]
        fn draw_rect(&self, _part: NSRect) {
            self.draw();
        }
    }
);

impl View {
    pub fn new(main: MainThreadMarker, events: &Rc<Events>) -> Retained<Self> {
        let state =
            State { events: events.clone(), content: RefCell::default(), scale: Cell::new(1.0), held: RefCell::default(), waits: Cell::default(), drawings: Cell::default() };
        let view = Self::alloc(main).set_ivars(state);
        // SAFETY: `initWithFrame:` is what makes an NSView, and takes a rectangle.
        unsafe { msg_send![super(view), initWithFrame: draw::rect(0.0, 0.0, 1.0, 1.0)] }
    }

    pub fn put(&self, content: Content, scale: f64) {
        self.ivars().content.replace(content);
        self.ivars().scale.set(scale);
    }

    /// Has macOS draw it anew when it next draws, which is in the canvas' `wait`.
    pub fn mark(&self) {
        self.ivars().waits.set(true);
        self.setNeedsDisplay(true);
    }

    /// Whether it was marked and has not drawn since.
    pub fn waits(&self) -> bool {
        self.ivars().waits.get()
    }

    pub fn drawings(&self) -> usize {
        self.ivars().drawings.get()
    }

    fn tell(&self, event: Event) {
        self.ivars().events.borrow_mut().push_back(event);
    }

    /// The mouse was pressed at this place of the screen. On anything but a button that does nothing, but it does not reach the game either.
    pub fn pressed(&self, from: NSPoint) {
        let button = match &*self.ivars().content.borrow() {
            Content::Button(button) => button.clone(),
            _ => return,
        };
        self.tell(Event::Pressed(button.action.clone()));
        self.ivars().held.replace(Some(Held { button, from, last: from }));
    }

    /// The pressed mouse is now at this place, or was let go there. Places are the screen's, since the view may move along with the mouse.
    pub fn dragged(&self, to: NSPoint, done: bool) {
        let scale = self.ivars().scale.get();
        if let Some(Held { button, from, last }) = &mut *self.ivars().held.borrow_mut() {
            *last = to;
            if let Some(drag) = &button.drag {
                self.tell(Event::Dragged { drag: drag.clone(), dx: (to.x - from.x) / scale, dy: (from.y - to.y) / scale, done });
            }
        }
        if done {
            self.ivars().held.replace(None);
        }
    }

    /// Ends a press or a drag that is still under way, where the mouse was last seen, as if the mouse was let go there.
    pub fn let_go(&self) {
        let last = self.ivars().held.borrow().as_ref().map(|held| held.last);
        if let Some(last) = last {
            self.dragged(last, true);
        }
    }

    /// The wheel was turned over the view, by so many lines; more than 0 is towards earlier ones.
    pub fn turned(&self, lines: f64) {
        if let Content::Scroll(wheel) = &*self.ivars().content.borrow() {
            self.tell(Event::Turned { wheel: wheel.clone(), steps: -lines });
        }
    }

    fn draw(&self) {
        let State { content, scale, waits, drawings, .. } = self.ivars();
        waits.set(false);
        drawings.set(drawings.get() + 1);
        let scale = scale.get();
        match &*content.borrow() {
            Content::Nothing | Content::Scroll(_) => {}
            Content::Shapes(shapes, (left, top)) => shapes.iter().for_each(|shape| draw::draw(shape, Placed { scale, dx: -left / scale, dy: -top / scale })),
            Content::Button(button) => draw::button(Some(button), self.bounds(), scale),
            Content::EmptyButton => draw::button(None, self.bounds(), scale),
            Content::Dialog(dialog) => {
                if dialog.framed {
                    draw::dialog_frame(self.bounds());
                }
                dialog.contents.iter().for_each(|shape| draw::draw(shape, Placed { scale, dx: -dialog.x, dy: -dialog.y }));
            }
        }
    }
}

/// What a view with this content draws, into a picture in memory: blue, green, red and opacity, `width` x `height` points large, with `per_point` pixels
/// to a point. No window is made. Follows `sample_picture`. None outside the main thread, or when macOS gives no room for the picture.
pub fn in_memory(content: Content, (width, height): (usize, usize), scale: f64, per_point: usize) -> Option<Pixels<4>> {
    let main = MainThreadMarker::new()?;
    autoreleasepool(|_| {
        let view = View::new(main, &Rc::default());
        view.setFrame(draw::rect(0.0, 0.0, width as f64, height as f64));
        view.put(content, scale);
        let (columns, rows) = (width * per_point, height * per_point);
        // SAFETY: a constant of AppKit, set before the program starts and never changed.
        let bitmap = draw::empty_bitmap(rows, columns, unsafe { NSDeviceRGBColorSpace }, 0)?;
        bitmap.setSize(view.bounds().size);
        view.cacheDisplayInRect_toBitmapImageRep(view.bounds(), &bitmap); // the view counts y down, so the rows come out from top to bottom
        let from = std::ptr::NonNull::new(bitmap.bitmapData())?;
        let bytes_per_row = usize::try_from(bitmap.bytesPerRow()).ok()?;
        // SAFETY: AppKit made room for `rows` rows of `bytes_per_row` bytes, set all of it when it made the picture, and keeps it as long as `bitmap`,
        // which nobody draws into any more.
        let bytes = unsafe { std::slice::from_raw_parts(from.as_ptr(), rows * bytes_per_row) };
        Some(Pixels::by_rows(rows, columns, |row, into| {
            let line = bytes.get(row * bytes_per_row..).unwrap_or_default();
            into.iter_mut().zip(line.as_chunks::<4>().0).for_each(|(pixel, &[red, green, blue, opacity])| *pixel = [blue, green, red, opacity]);
        }))
    })
}

/// How wide each text is at one point for each pixel of the game's picture. Follows `text_widths`.
pub fn text_widths<'a>(texts: impl IntoIterator<Item = (&'a str, Face, u16, f64)>) -> Vec<f64> {
    texts.into_iter().map(|(text, face, weight, size)| draw::width(text, face, weight, size)).collect()
}
