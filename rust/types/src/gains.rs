//! The lines that the game shows for what was gained. Follows `GainLine` in `leafpeek/builtin/gain_messages.py`.

use serde::Serialize;

use crate::bits::f64_as_bits;
use crate::record::{Known, record, words};

/// What a line tells of.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum GainKind {
    Exp,
    PartyExp,
    Mesos,
    Item,
}

words!(GainKind { Exp = "exp", PartyExp = "party_exp", Mesos = "mesos", Item = "item" });

#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct GainLine {
    pub kind: Known<GainKind>,
    /// Or how many of the item.
    pub amount: i64,
    /// Empty for what is no item. The game shortens long names.
    pub item: String,
    pub category: String,
    /// 1 when new, falling to 0.
    #[serde(serialize_with = "f64_as_bits")]
    pub strength: f64,
    /// An item found by drawing a whole known name, not read letter by letter.
    pub drawn: bool,
}

record!(GainLine { kind, amount, item, category, strength, drawn });
