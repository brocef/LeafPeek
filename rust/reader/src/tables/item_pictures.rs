//! An item's picture in its slot: its fingerprint, and what a cooldown's dark band makes of it. The item table and the reading of slots both need
//! this, so it stands below both. It follows parts of `leafpeek/builtin/slots.py`.

use std::sync::OnceLock;

use picture::colours::as_sent;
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

/// The row and the column, 0 or 1 each, where a doubled interface begins in the 2 x 2 blocks of colour of a browser's picture.
pub type Start = (usize, usize);

/// A picture in plain view, and as a cooldown's band darkens it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Drawn {
    pub plain: Pixels,
    pub dark: Pixels,
}

impl Drawn {
    fn of(plain: Pixels) -> Self {
        Self { dark: cooled_picture(&plain), plain }
    }
}

/// A picture of an item in its slot, that comes with LeafPeek or was learned in play, in every form in which a browser's slot is compared with it.
#[derive(Debug)]
pub struct ItemPicture {
    fingerprint: Fingerprint,
    own: Drawn,
    /// As Chrome sends it where the interface begins a row, a column or both off. Each is made when it is asked for first.
    sent: [OnceLock<Drawn>; 3],
}

impl ItemPicture {
    /// `art` is the whole slot, 32 x 32, in the game's exact colours.
    pub fn new(fingerprint: Fingerprint, art: Pixels) -> Self {
        Self { fingerprint, own: Drawn::of(art), sent: Default::default() }
    }

    pub fn fingerprint(&self) -> Fingerprint {
        self.fingerprint
    }

    /// In the game's exact colours.
    pub fn art(&self) -> &Pixels {
        &self.own.plain
    }

    /// As a browser's picture with this start shows it. Lined up, and where the start is not known, that is the game's own colours. Follows
    /// `items._compared`, `items._kept_sent` and `LearnedPictures.sent`.
    pub fn drawn(&self, start: Option<Start>) -> &Drawn {
        let place = match start {
            None | Some((0, 0)) => return &self.own,
            Some((_, 0)) => 0,
            Some((0, _)) => 1,
            Some(_) => 2,
        };
        let (down, across) = start.unwrap_or_default();
        self.sent.get(place).map_or(&self.own, |sent| sent.get_or_init(|| Drawn::of(as_sent(self.own.plain.view(), down, across))))
    }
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
