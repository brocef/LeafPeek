//! What LeafPeek asks of the operating system, without a call of any system: the packages `mac` and `windows` fulfil it. It follows
//! `leafpeek/platform/base.py`, the parts of `leafpeek/platform/__init__.py` that are the same everywhere, `leafpeek/desktop.py`, and the shapes of
//! `leafpeek/overlay.py`, which are the list of what to draw over the game.
//!
//! There are two kinds of position (docs/design.md, section 5.1). Screen positions are in the system's own units (points on a Mac), and serve only to
//! find and follow the window. Frame positions are pixels of the game's picture, from the top left corner of the area where the game draws.

mod actions;
mod canvas;
pub mod desktop;
mod drawing;
pub mod home;
pub mod keep_out;
mod names;
pub mod place;
mod programs;
pub mod web;
mod windows;

pub use actions::{Action, Drag, Dragged, FromPlugin, Target, Wheel, WindowAction};
pub use canvas::{Canvas, Event, canvas_scale};
pub use drawing::{Button, Colour, Dialog, Dot, Line, Outline, Picture, RoundedBox, ScrollArea, Shape, Text, Wrong};
pub use look::Face;
pub use names::{System, command_line};
pub use programs::{Child, CommandLine, DETACHED, Input, OpenError, Opener, Output, Place, Processes, Program, Started, StopRequests, reason};
pub use windows::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow, Peeked, Permissions, Platform, Rect, Size, WindowFinder, WrongSize};
