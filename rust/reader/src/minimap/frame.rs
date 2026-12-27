//! Where the minimap ends below. Follows the part of `leafpeek/builtin/minimap.py` on the minimap's frame.
//!
//! The open minimap's frame lets nothing of the scene through. Its right border runs unbroken in two columns down to its lower right corner, which is always
//! the same 8 rows, one drawing for the full minimap and one for the compact one. While the pointer is on the "–" or "+" button the state is not known, and the
//! frame alone says which of the three it is, the minimized bar by its own right end. An announcement across the top darkens the border's first rows, and the
//! whole bar, as it does the button.

use picture::{Area, View};

use super::State;

/// The minimap ends this many columns right of the WORLD button's left.
pub const EDGE: usize = 40;
/// The border's first column, right of the button's left; its second is the next.
const BORDER: usize = 38;
/// The first row looked at, below the button's top.
const BORDER_TOP: usize = 5;
/// The minimized bar ends this many rows below the button's top.
const BAR_BOTTOM: usize = 15;
/// The corner's first column, right of the button's left; its last is the border's.
const CORNER_LEFT: usize = 28;
/// Rows of the corner in which the border still runs straight.
const IN_THE_CORNER: usize = 3;
/// How far a browser's pixel may be off, in every channel.
const N_FRAME: u8 = 16;

/// The panel's border, and the darker column beside it.
pub const WHITE: [u8; 3] = [255, 255, 255];
pub const DARKER: [u8; 3] = [153, 119, 85];

/// The frame's colours by their letters in the drawings below. "." is the button or lies outside the curve, and is not compared.
const fn colour(letter: u8) -> Option<[u8; 3]> {
    Some(match letter {
        b'e' => DARKER,
        b'w' => WHITE,
        b'b' => [221, 204, 187],
        b'c' => [221, 221, 204],
        b'd' => [221, 204, 204],
        b'a' => [204, 187, 170],
        b'g' => [204, 204, 204],
        b'h' => [221, 221, 221],
        b'l' => [187, 187, 187],
        b'k' => [136, 136, 136],
        _ => return None,
    })
}

type Drawing = &'static [&'static [u8; 12]];

const CORNERS: [(State, Drawing); 2] = [
    (
        State::Full,
        &[b"eeeeeeeeeeew", b"bbbbbbbbbbew", b"ccccccccdeew", b"bbbbbbbbbeww", b"aaaaaaaeeeww", b"eeeeeeeewww.", b"wwwwwwwwwww.", b"wwwwwwwww..."],
    ),
    (
        State::Compact,
        &[b"eeeeeeeeeeew", b"bbbbbbbbbbew", b"ccccccccdeew", b"bbbbbbbbbegw", b"aaaaaaaeeeww", b"eeeeeeeeggw.", b"ggggggggwww.", b"wwwwwwwww..."],
    ),
];
/// The bar's right border and lower right corner, from the row BORDER_TOP to its last, in the corner's columns.
const BAR_FRAME: Drawing = &[
    b".......hlhk.",
    b".......hlhk.",
    b".......hlhk.",
    b".......hlhk.",
    b".......hlhk.",
    b".......hlhk.",
    b".......lhhk.",
    b"lllllllhhk..",
    b"hhhhhhhhkk..",
    b"kkkkkkkk....",
];

/// Whether a pixel is so near to one of the frame's colours, or, under an announcement, to half of it.
fn is(pixel: [u8; 3], letter: u8, off: u8, dark: bool) -> bool {
    colour(letter).is_none_or(|colour| pixel.iter().zip(colour).all(|(seen, own)| seen.abs_diff(if dark { own / 2 } else { own }) <= off))
}

/// The first row below the minimap whose button is at (x, y) in the picture, or None when it is not certain: something covers the border or the corner, or the
/// picture ends before them. It is never guessed from a part. When the state is not known, the whole border and one whole corner, or the bar's whole right
/// end, still say it. Follows `_bottom`.
pub fn bottom(pixels: View, x: usize, y: usize, shown: Option<State>, browser: bool) -> Option<usize> {
    if shown == Some(State::Minimized) {
        return Some(y + BAR_BOTTOM);
    }
    if x + EDGE > pixels.width() {
        return None;
    }
    let off = if browser { N_FRAME } else { 0 };
    let drawn = |drawing: Drawing, top: usize, dark: bool| {
        let seen = pixels.cut(Area { top, left: x + CORNER_LEFT, height: drawing.len(), width: EDGE - CORNER_LEFT });
        seen.height() == drawing.len() && seen.rows().zip(drawing).all(|(seen, row)| seen.iter().zip(row.iter()).all(|(pixel, letter)| is(*pixel, *letter, off, dark)))
    };
    let top = y + BORDER_TOP;
    if shown.is_none() && (drawn(BAR_FRAME, top, false) || !browser && drawn(BAR_FRAME, top, true)) {
        return Some(y + BAR_BOTTOM);
    }
    let border = pixels.cut(Area { top, left: x + BORDER, height: pixels.height(), width: 2 });
    let whole = |row: &[[u8; 3]], dark: bool| row.iter().zip(b"ew").all(|(pixel, letter)| is(*pixel, *letter, off, dark));
    // In a browser's picture the button is not found under an announcement.
    let darkened = if browser { 0 } else { border.rows().take_while(|row| whole(row, true)).count() };
    let broken = border.rows().skip(darkened).position(|row| !whole(row, false))?;
    let top = (top + darkened + broken).checked_sub(IN_THE_CORNER)?;
    let corner = CORNERS.into_iter().filter(|(state, _)| shown.is_none_or(|shown| shown == *state)).find(|(_, drawing)| drawn(drawing, top, false));
    corner.map(|(_, drawing)| top + drawing.len())
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "minimap:EDGE" => EDGE,
    "minimap:BORDER" => (BORDER, BORDER + 1),
    "minimap:BORDER_TOP" => BORDER_TOP,
    "minimap:BAR_BOTTOM" => BAR_BOTTOM,
    "minimap:CORNER_LEFT" => CORNER_LEFT,
    "minimap:IN_THE_CORNER" => IN_THE_CORNER,
    "minimap:N_FRAME" => N_FRAME,
}
