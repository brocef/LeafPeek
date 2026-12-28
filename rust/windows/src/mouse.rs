//! What the overlay's controls window does with the mouse: on which shape a click is, what a message of Windows means, and a drag. No call of the system
//! stands here. Follows `leafpeek/platform/win/controls.py`.
//!
//! That window holds every button, the dialog and every scroll area, and is clear everywhere else, so all other clicks reach the game. Places in it are
//! pixels of the screen, from the corner of the area where the game draws.

use system::{Button, Dialog, Drag, Event, ScrollArea, Shape};

use crate::paint::{button_rect, dialog_rect, scroll_rect};

pub const MOVED: u32 = 0x0200;
pub const LEFT_DOWN: u32 = 0x0201;
pub const LEFT_UP: u32 = 0x0202;
pub const WHEEL: u32 = 0x020A;
/// The last of the mouse's messages; the first is `MOVED`.
pub const LAST: u32 = 0x020E;
/// Another window, or none, gets the mouse from now on.
pub const LOST: u32 = 0x0215;
/// In the word that comes with a message: the left button is down.
const LEFT_HELD: u32 = 1;
/// One notch of a wheel.
const NOTCH: f64 = 120.0;

/// What is meant by a message.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Meaning {
    Press,
    Move,
    Release,
    /// The drag ends as if let go where it was last seen: the button was let go where we did not hear it, or another window took the mouse.
    End,
    Turn,
    /// Taken, so that it does not reach the game, and nothing is done.
    Nothing,
}

pub fn meaning(message: u32, keys: u32, dragging: bool) -> Meaning {
    match message {
        LEFT_DOWN => Meaning::Press,
        WHEEL => Meaning::Turn,
        MOVED if dragging && keys & LEFT_HELD != 0 => Meaning::Move,
        LEFT_UP if dragging => Meaning::Release,
        MOVED | LOST if dragging => Meaning::End,
        _ => Meaning::Nothing,
    }
}

/// The button that a click is on, as the shapes are painted: the dialog lies above everything, and of overlapping buttons the first.
pub fn button_at(shapes: &[Shape], x: i32, y: i32, scale: f64) -> Option<&Button> {
    let among = dialog_at(shapes, x, y, scale).map_or(shapes, |dialog| &dialog.contents);
    among.iter().find_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }.filter(|button| button_rect(button, scale).holds(x, y)))
}

/// The scroll area that a turn of the wheel is for. Its buttons belong to it, but not what the dialog covers.
pub fn scroll_at(shapes: &[Shape], x: i32, y: i32, scale: f64) -> Option<&ScrollArea> {
    if dialog_at(shapes, x, y, scale).is_some() {
        return None;
    }
    shapes.iter().rev().find_map(|shape| if let Shape::ScrollArea(area) = shape { Some(area) } else { None }.filter(|area| scroll_rect(area, scale).holds(x, y)))
}

fn dialog_at(shapes: &[Shape], x: i32, y: i32, scale: f64) -> Option<&Dialog> {
    shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None }).filter(|dialog| dialog_rect(dialog, scale).holds(x, y))
}

/// Two numbers of 16 bits in one word, each with a sign: a place, its x in the lower half.
pub fn halves(word: u32) -> (i32, i32) {
    (i32::from(word as u16 as i16), i32::from((word >> 16) as u16 as i16))
}

/// The steps that the wheel was turned, more than 0 towards the player, which shows later lines. A finer wheel gives parts of one.
pub fn steps(word: u32) -> f64 {
    -f64::from(halves(word).1) / NOTCH
}

/// A button that is held down. Its movement is counted on the screen, so a handle that moves what lies under the pointer is still told how far the pointer
/// really went.
#[derive(Debug, Default)]
pub struct Held(Option<Pressed>);

#[derive(Debug)]
struct Pressed {
    /// None when the button cannot be dragged.
    drag: Option<Drag>,
    from: (i32, i32),
    last: (f64, f64),
}

impl Held {
    pub fn is_held(&self) -> bool {
        self.0.is_some()
    }

    pub fn press(&mut self, button: &Button, from: (i32, i32)) -> Event {
        self.0 = Some(Pressed { drag: button.drag.clone(), from, last: (0.0, 0.0) });
        Event::Pressed(button.action.clone())
    }

    /// None when nothing is dragged.
    pub fn moved(&mut self, to: (i32, i32), scale: f64) -> Option<Event> {
        let held = self.0.as_mut()?;
        held.last = (f64::from(to.0 - held.from.0) / scale, f64::from(to.1 - held.from.1) / scale);
        told(held, false)
    }

    /// Lets go there.
    pub fn release(&mut self, at: (i32, i32), scale: f64) -> Option<Event> {
        let _ = self.moved(at, scale);
        self.end()
    }

    /// Lets go, at the place where it was last seen.
    pub fn end(&mut self) -> Option<Event> {
        told(&self.0.take()?, true)
    }
}

fn told(held: &Pressed, done: bool) -> Option<Event> {
    let (dx, dy) = held.last;
    Some(Event::Dragged { drag: held.drag.clone()?, dx, dy, done })
}
