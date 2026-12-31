//! Where everything on the overlay stands, and the list of what is drawn, without a call to the system. Follows `leafpeek/host/overlay_layout.py` and
//! the files round it.
//!
//! Sizes are pixels of the game's picture. How wide a text is, the canvas says (`Measure`); the time is handed in. So every rule can be tested without
//! a canvas, with a clock that the test moves.

mod buttons;
mod card;
mod cards;
mod dock;
mod from_plugin;
mod game;
pub mod hide;
mod ink;
mod keep_out;
mod mark;
mod notices;
mod ordered;
mod over_the_game;
pub mod own_controls;
mod pieces;
mod placement;
pub mod placing;
mod rect;
pub mod settings;
pub mod settings_window;
pub mod sign;
mod sizes;
mod table;
mod tone;

pub use card::{Card, CardView};
pub use cards::{CardLine, Cards, Icons};
pub use dock::{DockChip, DockDot, DockItem, NO_FPS, Power, chip_label, dock_shapes, dock_size, fit_dock, fps};
pub use game::{dimmed, game_shapes};
pub use keep_out::{KeepOut, MinimapPicture, Steady, beside_the_minimap, finite, keep_out, view_areas};
pub use mark::mark_shapes;
pub use notices::{Notice, NoticeBlock, NowLine, notice_block, notice_shapes, now_line, now_place, now_shapes, ordered};
pub use ordered::Ordered;
pub use over_the_game::{Ask, Draw, Mistake, Overlay, Place, Program};
pub use placement::{CardBox, DOCK_FALLBACK_X, DOCK_Y, Height, Layout, MOST_LINES, Placed, Placement, ToPlace, dock_x};
pub use rect::{Rect, Size};
pub use sizes::{Font, Measure, Sizes, cut, width, wrap};
