//! An item's picture in its slot: its fingerprint, and what a cooldown's dark band makes of it. The item table and the reading of slots both need
//! this, so it stands below both. It follows parts of `leafpeek/builtin/slots.py`.

use picture::{Area, Pixels, View};

use super::sha256;

/// The side of a slot in the inventory.
pub const SIZE: usize = 32;
/// The colour of an empty slot, as blue, green, red.
pub const EMPTY: [u8; 3] = [213, 223, 225];
/// The part of a slot that its fingerprint covers. It leaves out where the count, a time limit's clock and the frame of the chosen item are.
pub const FINGERPRINT: Area = Area { top: 2, left: 12, height: 16, width: 18 };
/// A cooldown's band has a soft upper edge: this many rows above the first one that is fully dark.
pub const EDGE: usize = 2;
/// The fewest of an item's own pixels that say which item it is.
const SOLID_COMPARED: usize = 40;
/// The band turns each colour into this many times it, plus this much blue, green and red, within 1.
const COOLDOWN_TIMES: f64 = 0.468;
const COOLDOWN_PLUS: [f64; 3] = [0.0, 18.0, 27.0];

/// The first 16 hexadecimal digits of the SHA-256 of a picture's part, as Python's `slots.fingerprint` gives them, here as a number.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Fingerprint(pub u64);

impl Fingerprint {
    /// Of the part itself, 16 rows of 18 pixels.
    pub fn of_part(part: View<'_>) -> Self {
        let bytes: Vec<u8> = part.rows().flatten().flatten().copied().collect();
        Self(sha256::first_eight(&bytes))
    }

    /// The same for every slot with this item. Follows `slots.fingerprint`.
    pub fn of_slot(slot: View<'_>) -> Self {
        Self::of_part(slot.cut(FINGERPRINT))
    }
}

impl std::fmt::Display for Fingerprint {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{:016x}", self.0)
    }
}

/// This colour under a cooldown's band. Follows `slots.cooled`; like NumPy it rounds a half to the even number.
pub fn cooled(colour: [u8; 3]) -> [u8; 3] {
    let mut found = [0; 3];
    for ((to, from), plus) in found.iter_mut().zip(colour).zip(COOLDOWN_PLUS) {
        *to = (COOLDOWN_TIMES * f64::from(from) + plus).round_ties_even() as u8; // 146 at most
    }
    found
}

/// The picture as the band darkens it.
pub fn cooled_picture(art: &Pixels) -> Pixels {
    let values = art.view().rows().flatten().map(|pixel| cooled(*pixel)).collect();
    Pixels::new(art.height(), art.width(), values).unwrap_or_default()
}

/// The largest difference of the two colours in one channel.
pub fn farthest(one: [u8; 3], other: [u8; 3]) -> u8 {
    one.iter().zip(other).map(|(a, b)| a.abs_diff(b)).max().unwrap_or(0)
}

/// Whether a slot with a cooldown's band from row `top` shows this item's picture: exactly above the band's edge, darkened in it, in the part
/// that the fingerprint covers. Enough of the item's own pixels must be compared. Follows `slots.cooled_alike`.
pub fn cooled_alike(slot: View<'_>, top: usize, art: View<'_>) -> bool {
    let (mine, theirs) = (slot.cut(FINGERPRINT), art.cut(FINGERPRINT));
    let mut compared = 0;
    for (row, (mine, theirs)) in (FINGERPRINT.top..).zip(mine.rows().zip(theirs.rows())) {
        if row + EDGE >= top && row < top {
            continue;
        }
        let same = if row < top { mine == theirs } else { mine.iter().zip(theirs).all(|(mine, theirs)| farthest(*mine, cooled(*theirs)) <= 1) };
        if !same {
            return false;
        }
        compared += theirs.iter().filter(|pixel| **pixel != EMPTY).count();
    }
    compared >= SOLID_COMPARED
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "slots:SIZE" => SIZE,
    "slots:SOLID_COMPARED" => SOLID_COMPARED,
    "slots:EMPTY" => EMPTY,
    "slots:EDGE" => EDGE,
    "slots:COOLDOWN_TIMES" => COOLDOWN_TIMES,
    "slots:COOLDOWN_PLUS" => COOLDOWN_PLUS,
    "items:FINGERPRINT" => FINGERPRINT,
}
