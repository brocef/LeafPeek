//! What tells which item of the inventory the player drags. Python has no such value.

use serde::Serialize;

use crate::record::{Word, record};

/// The pictures here are texts: `PICTURE_ROWS` rows of `PICTURE_COLUMNS` pixels, each with six hexadecimal digits for blue, green and red. A pixel that is not the
/// item's own has `------`.
pub const PICTURE_ROWS: usize = 18;
pub const PICTURE_COLUMNS: usize = 28;

/// One picture of the open inventory, with the mouse. A slot is counted row by row from 0.
#[derive(Debug, Clone, Default, PartialEq, Eq, Serialize)]
pub struct DraggedItem {
    /// The form of the pointer's hand, such as "closed". None when no hand or several were found. From a browser only a closed one is
    /// found, or with an open description one over the inventory or the player's shop.
    pub hand: Option<Word>,
    /// The slot that the mouse points at. None over the window "To sell", which covers the slots under it.
    pub mouse: Option<i64>,
    pub tab: Option<Word>,
    /// Which part of the tab is in sight, as `inventory_part` says it.
    pub part: Option<String>,
    /// Whether an item's description is open, or may be. Nothing is said of a dragged item then.
    pub description: bool,
    /// The item's picture in the description.
    pub described: Option<String>,
    /// While the hand is closed: the slots whose item can be the one drawn at the hand. More than one can be.
    pub fits: Vec<Fitting>,
    /// Those of which that is not known, since something lies over them, or the item has too few pixels.
    pub unknown: Vec<i64>,
    /// True where the colours of the pictures are only near the game's, as from a browser. Two pictures of one item then differ a little, so compare them by how far
    /// they are off in the mean.
    pub near: bool,
    /// Whether the mouse is where the open description puts it. None without a description, without a hand, and in the game's own pictures, where `mouse` in
    /// `equipment_numbers` says it.
    pub at_description: Option<bool>,
}

record!(DraggedItem { hand, mouse, tab, part, description, described, fits, unknown, near or false, at_description or None });

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Fitting {
    pub slot: i64,
    /// The item's picture in the slot.
    pub picture: String,
}

record!(Fitting { slot, picture });
