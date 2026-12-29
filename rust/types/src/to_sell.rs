//! The game's window "To sell", in which a player sets the price of an item for their own shop. Python has no such value.

use serde::Serialize;

use crate::record::record;

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct ToSell {
    /// Whether the box "SELL IN A BUNDLE" is ticked. None while the words that tell it are covered.
    pub bundle: Option<bool>,
    /// How many pixels of the interface there are between the window and the picture's right and lower edge.
    pub room: (i64, i64),
}

record!(ToSell { bundle, room });
