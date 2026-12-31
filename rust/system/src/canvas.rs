//! The see-through window over the game.

use std::time::Duration;

use crate::{Action, Drag, Face, GameWindow, Shape, Wheel};

/// What the player did with the mouse on LeafPeek's own buttons.
#[derive(Debug, Clone, PartialEq)]
pub enum Event {
    /// The mouse was pressed on a button.
    Pressed(Action),
    /// It moved, still pressed, or was let go (`done`). `drag` is that of the button on which it was pressed, though another may stand there by now.
    /// `dx` and `dy` are how far it is from where it was pressed, in pixels of the game's picture.
    Dragged { drag: Drag, dx: f64, dy: f64, done: bool },
    /// The wheel was turned over a scroll area: so many steps, more than 0 for later lines, with fractions from a trackpad.
    Turned { wheel: Wheel, steps: f64 },
}

/// How many units of the screen a canvas takes for one pixel of the game's picture (1 when the picture has no width). Follows `canvas_scale`.
pub fn canvas_scale(window: &GameWindow) -> f64 {
    if window.drawing.width == 0 { 1.0 } else { window.screen.width / f64::from(window.drawing.width) }
}

/// How much of the game the window may cover that a canvas draws in. Clicks go through it in both cases.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Cover {
    /// All of it, so that no window changes its size while drawings come and go in play.
    #[default]
    Game,
    /// No more than the shapes that are drawn. While no game is read, the player may have to pick the game's window for the browser, and macOS lets them pick the topmost window
    /// under the mouse.
    Shapes,
}

/// A see-through window over the game. It lets clicks through to the game, except those on buttons, dialogs and scroll areas, and never takes the
/// keyboard. Only for the program's main thread. Follows `Canvas` in `leafpeek/platform/base.py`, which says more on what lies above what.
///
/// A dialog and its contents lie above everything else, buttons too. Of overlapping buttons the first in the list lies on top. Sizes are in pixels of
/// the game's picture; a canvas adds nothing but the scale of its screen.
pub trait Canvas {
    /// How much of the game the next `show`, and each one after it, may cover. A canvas whose windows never stand in the way of picking the game's need not care.
    fn cover(&mut self, _cover: Cover) {}

    /// Lays itself over the area where the game draws and shows these shapes. It hides when the game is not on the screen.
    fn show(&mut self, window: &GameWindow, shapes: &[Shape]);

    /// The shapes and the window are those of the last `show`. Puts what is shown where it belongs among the other windows, or hides it, as `show` does, without
    /// drawing. False when it has to be shown again.
    fn keep(&mut self, _window: &GameWindow) -> bool {
        false
    }

    /// A drag that is under way ends with it: the next `wait` tells of it as `done`.
    fn hide(&mut self);

    /// Waits while the system draws. `act` is called for each thing that the player does, directly after the system told it.
    fn wait(&mut self, time: Duration, act: &mut dyn FnMut(Event));

    fn close(&mut self);

    /// What went wrong in the canvas since this was last asked, for the log. The canvas itself says each trouble once: again only after it had been gone for a
    /// good while. One that ends at a mistake has nothing to say here.
    fn troubles(&mut self) -> Vec<String> {
        Vec::new()
    }

    /// How wide this canvas draws `text`, in pixels of the game's picture. `size` is in such pixels too, and `scale` is `canvas_scale`.
    fn measure(&mut self, text: &str, size: f64, face: Face, weight: u16, scale: f64) -> f64;

    /// Where the mouse pointer is on the screen, in the units and from the corner of `GameWindow::screen`, or None when that is not known. It is only
    /// read: nothing is sent, and the pointer is never moved (docs/design.md, section 2).
    fn pointer(&self) -> Option<(f64, f64)>;
}
