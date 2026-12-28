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
    /// The form of the pointer's hand, such as "closed". None when no hand or several were found.
    pub hand: Option<Word>,
    /// The slot that the mouse points at.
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
}

record!(DraggedItem { hand, mouse, tab, part, description, described, fits, unknown });

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Fitting {
    pub slot: i64,
    /// The item's picture in the slot.
    pub picture: String,
}

record!(Fitting { slot, picture });
