//! The look's colours as the canvas takes them, and the surfaces that are drawn with them.

use look::{Named, Tone};
use system::{Colour, RoundedBox};

use crate::{Rect, Sizes};

fn plain(colour: look::Colour) -> Colour {
    Colour::new(colour.red, colour.green, colour.blue)
}

/// A colour of the look, without its opacity.
pub(crate) fn ink(colour: Named) -> Colour {
    plain(colour.look())
}

/// A tone's own colour.
pub(crate) fn ink_of(tone: Tone) -> Colour {
    plain(tone.look().colour)
}

/// A chip's fill and the colour of its text. For a tone without strengths, and for strength 0, it is the full one.
pub(crate) fn chip_inks(tone: Tone, strength: u8) -> (Colour, Colour) {
    let chip = tone.chip(strength).unwrap_or(tone.look().chip);
    (plain(chip.fill), plain(chip.text))
}

/// A see-through surface, as notices have it, without a border.
pub(crate) fn glass(rect: Rect, (large, small): (f64, f64)) -> RoundedBox {
    RoundedBox { fill: Some(ink(Named::Glass)), opacity: Named::Glass.look().opacity, large, small, ..RoundedBox::new(rect.x, rect.y, rect.width, rect.height) }
}

/// The same with a border, as cards and the dock have it.
pub(crate) fn bordered_glass(rect: Rect, corners: (f64, f64), sizes: &Sizes) -> RoundedBox {
    RoundedBox { border: Some(ink(Named::Bark)), border_width: sizes.border, ..glass(rect, corners) }
}
