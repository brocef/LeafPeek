//! An item's picture and its count, as the inventory and shops draw them. Follows `leafpeek/builtin/slots.py`, where the reasons for the numbers stand.
//!
//! A count that is partly under the mouse pointer's hand is left unread. The readers first find the hand by its pictures (`pointer`), and give each
//! count the part of it over its slot. The colour checks here remain for covers that are no known form of the hand.
//!
//! In a browser's pictures colours are near the game's, never exact. So most rules here come twice, and `browser` says which holds.

use std::sync::LazyLock;

use picture::colours::brightness;
use picture::{Area, DigitFile, Grid, LetterSet, Mask, Neighbours, PerSet, Pixels, View, components, digits, dilated, dilated_cross, marked};

use crate::tables::item_pictures::{EDGE, EMPTY, SIZE, cooled, farthest};
use crate::tables::templates;

/// The colour around the inventory's slots; in shops it is that of an empty slot.
pub const FRAME: [u8; 3] = [247, 246, 245];
/// The row in a slot where the digits of a count begin. Their black outline begins one row above.
pub const DIGITS_TOP: usize = 21;
/// The digits' colour in each of their rows, as blue, green, red.
#[rustfmt::skip]
const FILL: [[u8; 3]; 9] = [
    [255, 255, 255], [255, 255, 255], [255, 255, 255], [255, 255, 255], [255, 255, 238], [255, 238, 221], [255, 221, 187], [255, 204, 170], [255, 204, 153],
];
/// The colours of the mouse pointer's hand, as its pictures have them: its creams, and its shading colours.
pub const HAND_CREAMS: [[u8; 3]; 5] = [[255, 255, 221], [238, 238, 221], [221, 221, 187], [204, 187, 153], [204, 187, 170]];
pub const HAND_SHADES: [[u8; 3]; 5] = [[170, 153, 136], [119, 102, 85], [221, 204, 170], [153, 136, 102], [136, 119, 102]];
/// What the colour checks count as the hand, for a cover that the search does not know: the creams, and one colour more that is in no form of the
/// hand and leaves more counts unread.
const HAND: [[u8; 3]; 6] = [[255, 255, 221], [238, 238, 221], [221, 221, 187], [204, 187, 153], [204, 187, 170], [204, 204, 187]];
/// This many pixels in the hand's colours can hide a digit, when so many of them have one of `HAND`'s first four: item pictures have the others.
pub const HIDES: usize = 20;
const HAND_BODY: usize = 4;

// For a browser's pictures: how far a colour may be from the one meant.
/// Of an empty slot's pixels.
pub const NEAR_EMPTY: u8 = 8;
/// When a picture is in plain view: of the frame, of black, and of a shadow.
const NEAR_FRAME: u8 = 5;
const NEAR_BLACK: u8 = 40;
pub(crate) const NEAR_SHADOW: f64 = 8.0;
/// A count's digits are at least so bright, and their outline at most so dark; the same under a cooldown's band.
const BRIGHT: f64 = 150.0;
const DARK: f64 = 60.0;
const BRIGHT_UNDER: f64 = 89.0;
const DARK_UNDER: f64 = 47.0;
const NEAR_HAND: u8 = 12;
/// Some items' own pictures have the hand's colours beside a blue that no hand has: more than this much bluer than red. When fewer than `HAND_LEFT`
/// pixels are apart from such a blue, they are the item's own.
const TOO_BLUE: i16 = 80;
const HAND_LEFT: usize = 8;
/// A digit beside the hand: this share of its pixels left showing is right.
const SHOWN_SHARE: f64 = 0.8;
/// Part of a digit beside a count: each pixel this near its row's fill colour.
const NEAR_FILL: u8 = 32;
/// A cooldown's band: how near its colour must be, and how many such pixels show it in a row.
const NEAR_BAND: u8 = 3;
const BAND_SHOWN: usize = 2;
/// Under the band every pixel is so bright. Beyond that, something lies over it.
const LEAST_UNDER: f64 = 12.6;
const MOST_UNDER: f64 = 143.9;

/// The smallest share of each visible side of the frame in its own colour, and the fewest pixels of an empty slot's colour around the item, for a
/// picture in plain view.
const FRAME_SHOWN: f64 = 0.5;
const BACKGROUND_SHOWN: usize = 40;
/// How much a see-through edge or shadow darkens what is behind it.
const SHADOW: std::ops::Range<f64> = 0.4..1.0;
/// The columns that a digit's place has: those of the widest one with its outline.
const PLACE: usize = 8;
/// The fewest columns in which a digit has room.
const NARROWEST: usize = 5;
/// The fill's rows from this one on are clearly tinted, and this many such pixels in a digit's place show a digit.
const TINTED: usize = 5;
const MIN_TINTED: usize = 2;
/// A digit beside the hand, in the game's own pictures: at least this many of its pixels show, all exactly right.
const EXACT_SHOWN: usize = 3;
/// An item whose own colours beside a count look like part of a further digit: what is there with nothing over it, from this column of the slot on.
static ART: LazyLock<Pixels> = LazyLock::new(|| templates::COUNT_ART_MOON_AND_SUN_CAPE.colours());
const ART_LEFT: usize = 5;

/// What a pixel of a digit's place is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Is {
    Inside,
    Outline,
    Free,
}

/// A digit with its outline, which is a pixel larger on every side.
struct Digit {
    value: i64,
    pixels: Grid<Is>,
}

/// Follows `_digits`.
static DIGITS: PerSet<Vec<Digit>> = PerSet::new(|letters| {
    let made = |(name, ink): (String, Mask)| {
        let is = |row: Option<usize>, column: Option<usize>| row.zip(column).and_then(|(row, column)| ink.view().pixel(row, column)).is_some_and(|pixel| pixel[0] != 0);
        let pixels = Grid::made(ink.height() + 2, ink.width() + 2, |y, x| {
            let (above, row, below) = (y.checked_sub(2), y.checked_sub(1), Some(y));
            let (before, column, after) = (x.checked_sub(2), x.checked_sub(1), Some(x));
            if is(row, column) {
                Is::Inside
            } else if is(above, column) || is(below, column) || is(row, before) || is(row, after) {
                Is::Outline
            } else {
                Is::Free
            }
        });
        Some(Digit { value: name.parse().ok()?, pixels })
    };
    digits(DigitFile::Counts, letters).into_iter().filter_map(made).collect()
});

/// The slot's rows where a digit with its outline is, from column `pen`, `width` wide.
fn digit_place(slot: View, pen: usize, width: usize) -> View {
    slot.cut(Area { top: DIGITS_TOP - 1, left: pen, height: FILL.len() + 2, width })
}

/// The digits' colour in this row of a digit's place; black in the outline's rows above and below.
fn fill(row: usize) -> [u8; 3] {
    row.checked_sub(1).and_then(|row| FILL.get(row)).copied().unwrap_or([0; 3])
}

/// Whether every pixel of the digit that lies in this area is as `right` says, which is given the row, what the pixel is, and its colour.
impl Digit {
    fn width(&self) -> usize {
        self.pixels.width()
    }

    /// Each pixel of the digit that lies in the area, with its row and column, what it is, and the area's colour there.
    fn over<'a>(&'a self, area: View<'a>) -> impl Iterator<Item = (usize, usize, Is, [u8; 3])> + 'a {
        let rows = self.pixels.rows().zip(area.rows()).enumerate();
        rows.flat_map(|(row, (its, seen))| its.iter().zip(seen).enumerate().map(move |(column, (is, colour))| (row, column, *is, *colour)))
    }
}

pub fn is_empty(slot: View, browser: bool) -> bool {
    let limit = if browser { NEAR_EMPTY } else { 0 };
    slot.cut(Area { top: 2, left: 2, height: 28, width: 28 }).rows().flatten().all(|pixel| farthest(*pixel, EMPTY) <= limit)
}

/// Whether the pixel is this colour darkened by the same amount in each channel, as a see-through edge or a shadow leaves it. `within`: how far each
/// channel may be from that. Follows `shadow`; the three shares are added one after the other, as NumPy does.
pub fn is_shadow(pixel: [u8; 3], colour: [u8; 3], within: f64) -> bool {
    let (seen, behind) = (pixel.map(f64::from), colour.map(f64::from));
    let ([a, b, c], [d, e, f]) = (seen, behind);
    let times = (a / d + b / e + c / f) / 3.0;
    seen.iter().zip(behind).all(|(seen, behind)| (seen - times * behind).abs() <= within) && SHADOW.contains(&times)
}

/// The slot without the pixel all round it.
fn inner(slot: View) -> View {
    slot.cut(Area { top: 1, left: 1, height: SIZE - 2, width: SIZE - 2 })
}

/// The first row of a cooldown's band over this slot, or None. The band shows where the slot's empty colour, darkened, can be seen; rows that the item
/// covers wholly cannot say, so a band may begin higher than this. Follows `cooldown_top` and `_near_cooldown_top`.
pub fn cooldown_top(slot: View, browser: bool) -> Option<usize> {
    let (band, inside) = (cooled(EMPTY), inner(slot));
    let (near_band, fewest, near_empty) = if browser { (NEAR_BAND, BAND_SHOWN, NEAR_EMPTY) } else { (1, 1, 0) };
    let first = inside.rows().position(|row| row.iter().filter(|pixel| farthest(**pixel, band) <= near_band).count() >= fewest)?;
    // under the band nothing has the empty colour itself
    let empty = inside.rows().skip(first).flatten().any(|pixel| farthest(*pixel, EMPTY) <= near_empty);
    (!empty).then_some(first + 1)
}

/// Whether a cooldown's band from this row covers the count wholly, its soft edge above it; false without a band.
pub fn count_covered(top: Option<usize>) -> bool {
    top.is_some_and(|top| top + EDGE < DIGITS_TOP)
}

/// Whether this digit is drawn here. `first`: it is the first one of a count, whose left edge the frame of the chosen item covers. Follows `_digit_at`.
fn digit_at(area: View, digit: &Digit, first: bool, cooldown: bool, browser: bool) -> bool {
    let (dark, bright) = if cooldown { (DARK_UNDER, BRIGHT_UNDER) } else { (DARK, BRIGHT) };
    digit.over(area).all(|(row, column, is, colour)| match is {
        Is::Free => true,
        Is::Outline if first && column == 0 => true,
        Is::Outline if browser => brightness(colour) < dark,
        Is::Inside if browser => brightness(colour) > bright,
        Is::Outline if cooldown => farthest(colour, cooled([0; 3])) <= 1,
        Is::Inside if cooldown => farthest(colour, cooled(fill(row))) <= 1,
        Is::Outline => colour == [0; 3],
        Is::Inside => colour == fill(row),
    })
}

/// Which of `HAND`'s colours this pixel has. In a browser's picture the nearest one, if it is near enough and no other is as near, as `snapped` finds it.
fn hand_colour(pixel: [u8; 3], browser: bool) -> Option<usize> {
    if !browser {
        return HAND.iter().position(|colour| *colour == pixel);
    }
    let far = HAND.map(|colour| farthest(pixel, colour));
    let nearest = far.iter().copied().min().filter(|nearest| *nearest <= NEAR_HAND)?;
    let mut found = far.iter().enumerate().filter(|(_, far)| **far == nearest).map(|(number, _)| number);
    found.next().filter(|_| found.next().is_none())
}

/// How many pixels have the colours of the pointer's hand.
pub fn hand_pixels(area: View, browser: bool) -> usize {
    area.rows().flatten().filter(|pixel| hand_colour(**pixel, browser).is_some()).count()
}

/// Whether the pointer's hand may be here, hiding a digit or an item, by its colours. An item's picture can pass too; that only leaves its count
/// unread, never wrong. In the game's own pictures a pixel counts only with the hand's own colours on its four sides.
///
/// `beside_count`: the area is the place after a count's last digit. There, in a browser's picture, pixels of which nearly all are in areas beside a strong
/// blue are not taken for the hand. Follows `hand_hides`.
pub fn hand_hides(area: View, beside_count: bool, browser: bool) -> bool {
    let colours = Grid::made(area.height(), area.width(), |row, column| {
        let colour = hand_colour(area.pixel(row, column)?, browser)?;
        (browser || only_hand_beside(area, row, column)).then_some(colour)
    });
    let like = || colours.values().iter().flatten();
    if like().count() < HIDES || like().filter(|colour| **colour < 4).count() < HAND_BODY {
        return false;
    }
    !browser || !beside_count || apart_from_blue(area, &colours) >= HAND_LEFT
}

/// Whether the pixels on the four sides of this one have colours that the hand's pictures put beside the hand's own. A side outside the area cannot be
/// seen, so it does not count against the pixel. Follows `_hand_like`.
fn only_hand_beside(area: View, row: usize, column: usize) -> bool {
    let fits = |row: Option<usize>, column: Option<usize>| {
        let colour = row.zip(column).and_then(|(row, column)| area.pixel(row, column));
        colour.is_none_or(|colour| HAND.contains(&colour) || HAND_SHADES.contains(&colour) || colour == [0; 3] || colour == [255; 3])
    };
    let (up, down, before, after) = (row.checked_sub(1), row.checked_add(1), column.checked_sub(1), column.checked_add(1));
    fits(up, Some(column)) && fits(down, Some(column)) && fits(Some(row), before) && fits(Some(row), after)
}

/// How many of the hand-coloured pixels belong to no area of them, joined side to side, that touches a blue no hand has. Follows `_beside_blue`.
fn apart_from_blue(area: View, colours: &Grid<Option<usize>>) -> usize {
    let like = Mask::new(area.height(), area.width(), colours.values().iter().map(|colour| [u8::from(colour.is_some())]).collect()).unwrap_or_default();
    let blue = marked(area, |pixel| i16::from(pixel[0]) - i16::from(pixel[2]) > TOO_BLUE && brightness(*pixel) >= DARK);
    let beside = dilated_cross(blue.view());
    let numbers = components(like.view(), Neighbours::Sides).numbers;
    let touching: Vec<u32> =
        numbers.values().iter().zip(beside.view().rows().flatten()).filter(|(number, beside)| **number > 0 && beside[0] != 0).map(|(number, _)| *number).collect();
    numbers.values().iter().filter(|number| **number > 0 && !touching.contains(number)).count()
}

/// Whether the item's picture at (x, y) of the window is certainly covered by nothing, apart from the hand where its search finds it: the hand is not there
/// by its colours, every pixel of the one-pixel frame inside the window is the frame's colour, black or a shadow, at least half of each side is the frame's
/// own colour, and the empty slot's colour shows around the item.
///
/// `frame` is the frame's colour. Without `left`, the left side is not looked at: in shops the count is there. Follows `in_plain_view`.
pub fn in_plain_view(window: View, x: usize, y: usize, frame: [u8; 3], left: bool, browser: bool) -> bool {
    let (near, black, dim, around) = if browser { (NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW, NEAR_EMPTY) } else { (0, 0, 1.5, 0) };
    let part = |top: usize, left: usize, height: usize, width: usize| window.cut(Area { top, left, height, width });
    let picture = part(y, x, SIZE, SIZE);
    if hand_hides(picture, false, browser) || picture.rows().flatten().filter(|pixel| farthest(**pixel, EMPTY) <= around).count() < BACKGROUND_SHOWN {
        return false;
    }
    let above = y.checked_sub(1).map(|y| part(y, x, 1, SIZE));
    let below = (y + SIZE < window.height()).then(|| part(y + SIZE, x, 1, SIZE));
    let before = x.checked_sub(1).filter(|_| left).map(|x| part(y, x, SIZE, 1));
    let after = (x + SIZE < window.width()).then(|| part(y, x + SIZE, SIZE, 1));
    [above, below, before, after].into_iter().flatten().all(|side| {
        let is_own = |pixel: [u8; 3]| farthest(pixel, frame) <= near;
        let own = side.rows().flatten().filter(|pixel| is_own(**pixel)).count();
        own as f64 >= FRAME_SHOWN * (side.height() * side.width()) as f64
            && side.rows().flatten().all(|pixel| is_own(*pixel) || pixel.iter().all(|value| *value <= black) || is_shadow(*pixel, frame, dim))
    })
}

/// The number at the slot's bottom left, or None. `left` is where its outline begins. `cooldown`: under a cooldown's band. `hand`: where the pointer's
/// hand is over the slot, as a mask of its size, or None where it was not found. A count is not read when the hand reaches into the place after its last
/// digit. Follows `count`.
pub fn count(slot: View, left: usize, cooldown: bool, hand: Option<View<1>>, letters: LetterSet, browser: bool) -> Option<i64> {
    let digits = DIGITS.of(letters);
    let (mut number, mut pen) = (None, left);
    let next = |pen: usize, first: bool| {
        digits.iter().find(|digit| {
            let area = digit_place(slot, pen, digit.width());
            (area.height(), area.width()) == (digit.pixels.height(), digit.width()) && digit_at(area, digit, first, cooldown, browser)
        })
    };
    while let Some(digit) = next(pen, number.is_none()) {
        number = Some(number.unwrap_or(0_i64).checked_mul(10)?.checked_add(digit.value)?);
        pen += digit.width();
    }
    let number = number?;
    let after = digit_place(slot, pen, PLACE);
    let under_hand =
        || hand.is_some_and(|hand| hand.cut(Area { top: DIGITS_TOP - 1, left: pen, height: FILL.len() + 2, width: PLACE }).rows().flatten().any(|pixel| pixel[0] != 0));
    let hidden = if cooldown {
        // The checks below look for the digits' own colours, which the band darkens: here any pixel of the pointer hides one
        hand_pixels(after, browser) > 0 || cut_off(slot, pen, digits, browser) || browser && over_band(after) || under_hand()
    } else {
        under_hand() || hand_hides(after, true, browser) || partly_hidden(slot, pen, digits, browser) && !known_plain(slot, pen, browser)
    };
    (!hidden).then_some(number)
}

/// Whether the whole place of a further digit shows exactly what the picture `ART` has there: a digit, the pointer or a window would change some of it.
/// Only for the game's own pictures, whose colours are exact. Follows `_known_plain`.
fn known_plain(slot: View, pen: usize, browser: bool) -> bool {
    if browser || !(ART_LEFT..=SIZE - PLACE).contains(&pen) {
        return false;
    }
    let (place, art) = (digit_place(slot, pen, PLACE), ART.view().cut(Area { top: 0, left: pen - ART_LEFT, height: FILL.len() + 2, width: PLACE }));
    (place.height(), place.width()) == (art.height(), art.width()) && place.rows().eq(art.rows())
}

/// Whether something lies over a cooldown's band here, in a browser's picture: a pixel darker or brighter than any under the band.
fn over_band(area: View) -> bool {
    area.rows().flatten().any(|pixel| !(LEAST_UNDER..=MOST_UNDER).contains(&brightness(*pixel)))
}

/// Whether a further digit under a cooldown's band is cut off at the slot's right edge, as in the last column of slots: 2000 is not 200.
fn cut_off(slot: View, pen: usize, digits: &[Digit], browser: bool) -> bool {
    digits.iter().any(|digit| {
        let area = digit_place(slot, pen, digit.width());
        (NARROWEST..digit.width()).contains(&area.width()) && digit_at(area, digit, false, true, browser)
    })
}

/// Whether a further digit's place shows its tinted fill, in the game's own colours: item pictures seldom have them, so even a sliver of a digit beside the
/// pointer shows. Follows `_tinted`.
fn tinted(slot: View, pen: usize) -> bool {
    let rows = digit_place(slot, pen, PLACE).rows().enumerate().skip(1 + TINTED).take(FILL.len() - TINTED);
    rows.map(|(row, pixels)| pixels.iter().filter(|pixel| **pixel == fill(row)).count()).sum::<usize>() >= MIN_TINTED
}

/// Whether a digit fits here wherever the pointer's hand leaves it showing. The hand, and a pixel around it for its outline and a browser's blur, may cover
/// any part. In the game's own pictures every pixel left showing must be exactly the digit's; in a browser's most of them. Only where the hand is:
/// elsewhere this would be guessing. Follows `_beside_hand`.
fn beside_hand(slot: View, pen: usize, digits: &[Digit], browser: bool) -> bool {
    let near_hand = marked(digit_place(slot, pen, widest(digits)), |pixel| hand_colour(*pixel, browser).is_some());
    digits.iter().any(|digit| {
        let area = digit_place(slot, pen, digit.width());
        let hand = near_hand.view().cut(Area { top: 0, left: 0, height: area.height(), width: area.width() });
        if area.width() < NARROWEST || !hand.rows().flatten().any(|pixel| pixel[0] != 0) {
            return false;
        }
        let covered = dilated(hand, 3, 3);
        let (mut shown, mut right) = (0, 0);
        for (row, column, is, colour) in digit.over(area) {
            if is == Is::Free || covered.view().pixel(row, column).is_some_and(|pixel| pixel[0] != 0) {
                continue;
            }
            shown += 1;
            right += usize::from(match (is, browser) {
                (Is::Inside, true) => brightness(colour) > BRIGHT,
                (Is::Inside, false) => colour == fill(row),
                (_, true) => brightness(colour) < DARK,
                (_, false) => colour == [0; 3],
            });
        }
        if browser { right as f64 >= SHOWN_SHARE * shown as f64 } else { shown >= EXACT_SHOWN && right == shown }
    })
}

fn widest(digits: &[Digit]) -> usize {
    digits.iter().map(Digit::width).max().unwrap_or(0)
}

/// Whether part of another digit can be seen here: its upper or lower rows, or its left side where the last column of slots is cut off. Follows
/// `_partly_hidden`.
fn partly_hidden(slot: View, pen: usize, digits: &[Digit], browser: bool) -> bool {
    if beside_hand(slot, pen, digits, browser) || !browser && tinted(slot, pen) {
        return true;
    }
    digits.iter().any(|digit| {
        let area = digit_place(slot, pen, digit.width());
        if area.width() < NARROWEST {
            return false;
        }
        let right = |rows: std::ops::Range<usize>| {
            digit.over(area).filter(|(row, ..)| rows.contains(row)).all(|(row, _, is, colour)| match (is, browser) {
                (Is::Free, _) => true,
                (Is::Inside, true) => farthest(colour, fill(row)) <= NEAR_FILL, // each row has its own colour, which item art seldom has
                (Is::Inside, false) => colour == fill(row),
                (Is::Outline, true) => brightness(colour) < DARK,
                (Is::Outline, false) => colour == [0; 3],
            })
        };
        let rows = digit.pixels.height();
        right(0..4) || right(rows.saturating_sub(4)..rows)
    })
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "slots:FRAME" => FRAME,
    "slots:SHADOW" => SHADOW,
    "slots:DIGITS_TOP" => DIGITS_TOP,
    "slots:FILL" => FILL,
    "slots:HAND_CREAMS" => HAND_CREAMS,
    "slots:HAND_SHADES" => HAND_SHADES,
    "slots:HAND" => HAND,
    "slots:HIDES" => HIDES,
    "slots:HAND_BODY" => HAND_BODY,
    "slots:NEAR_EMPTY" => NEAR_EMPTY,
    "slots:NEAR_FRAME" => NEAR_FRAME,
    "slots:NEAR_BLACK" => NEAR_BLACK,
    "slots:NEAR_SHADOW" => NEAR_SHADOW,
    "slots:FRAME_SHOWN" => FRAME_SHOWN,
    "slots:BACKGROUND_SHOWN" => BACKGROUND_SHOWN,
    "slots:BRIGHT" => BRIGHT,
    "slots:DARK" => DARK,
    "slots:NEAR_HAND" => NEAR_HAND,
    "slots:TOO_BLUE" => TOO_BLUE,
    "slots:HAND_LEFT" => HAND_LEFT,
    "slots:ART_LEFT" => ART_LEFT,
    "slots:TINTED" => TINTED,
    "slots:PLACE" => PLACE,
    "slots:MIN_TINTED" => MIN_TINTED,
    "slots:EXACT_SHOWN" => EXACT_SHOWN,
    "slots:SHOWN_SHARE" => SHOWN_SHARE,
    "slots:NEAR_FILL" => NEAR_FILL,
    "slots:NEAR_BAND" => NEAR_BAND,
    "slots:BAND_SHOWN" => BAND_SHOWN,
    "slots:BRIGHT_UNDER" => BRIGHT_UNDER,
    "slots:DARK_UNDER" => DARK_UNDER,
    "slots:LEAST_UNDER" => LEAST_UNDER,
    "slots:MOST_UNDER" => MOST_UNDER,
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;

    /// Changes the pixels of this count's digits in a slot, each to what `colour` says of its row in a digit's place and of what it is.
    fn digits_changed(slot: &mut Pixels, count: i64, letters: LetterSet, colour: impl Fn(usize, Is) -> Option<[u8; 3]>) {
        let mut pen = 0;
        for value in count.to_string().bytes().map(|letter| i64::from(letter - b'0')) {
            let Some(digit) = DIGITS.of(letters).iter().find(|digit| digit.value == value) else { continue };
            for (row, its) in digit.pixels.rows().enumerate() {
                for (pixel, is) in slot.row_mut(DIGITS_TOP - 1 + row).iter_mut().skip(pen).zip(its) {
                    *pixel = colour(row, *is).unwrap_or(*pixel);
                }
            }
            pen += digit.width();
        }
    }

    /// This slot with this count over it, drawn as the game draws it. A count that the picture shows already is taken away first.
    pub fn with_count(slot: &Pixels, new: i64, letters: LetterSet) -> Pixels {
        let mut drawn = slot.clone();
        if let Some(old) = count(slot.view(), 0, false, None, LetterSet::Crossover, false) {
            digits_changed(&mut drawn, old, LetterSet::Crossover, |_, is| (is != Is::Free).then_some(EMPTY));
        }
        digits_changed(&mut drawn, new, letters, |row, is| match is {
            Is::Inside => Some(fill(row)),
            Is::Outline => Some([0; 3]),
            Is::Free => None,
        });
        drawn
    }

    /// An empty slot with this count, drawn as the game draws it, and then changed by `change`.
    fn slot(count: Option<i64>, change: impl Fn(usize, usize) -> Option<[u8; 3]>) -> Pixels {
        let empty = Pixels::by_rows(SIZE, SIZE, |_, into| into.fill(EMPTY));
        let drawn = count.map_or_else(|| empty.clone(), |count| with_count(&empty, count, LetterSet::Crossover));
        Pixels::by_rows(SIZE, SIZE, |row, into| {
            into.iter_mut().enumerate().zip(drawn.view().row(row)).for_each(|((column, pixel), its)| *pixel = change(row, column).unwrap_or(*its));
        })
    }

    #[test]
    fn a_count_is_read_whole_or_not_at_all() {
        let read = |slot: &Pixels, browser| count(slot.view(), 0, false, None, LetterSet::Crossover, browser);
        for browser in [false, true] {
            assert_eq!(read(&slot(None, |_, _| None), browser), None);
            assert_eq!(read(&slot(Some(145), |_, _| None), browser), Some(145));
            // The lower half of the last digit is covered, or all of it by the hand's cream: 14 would be wrong
            assert_eq!(read(&slot(Some(145), |row, column| (row > 25 && column > 12).then_some([90; 3])), browser), None);
            assert_eq!(read(&slot(Some(145), |row, column| (row > 19 && column > 12).then_some(HAND[0])), browser), None);
        }
    }

    #[test]
    fn a_count_beside_the_hand_that_was_found_is_not_read() -> Result<(), String> {
        let (slot, wide) = (slot(Some(7), |_, _| None), 8);
        let hand = |from: usize| Mask::new(SIZE, SIZE, (0..SIZE * SIZE).map(|at| [u8::from(at % SIZE == from)]).collect()).ok_or("the size");
        let read = |hand: Mask| count(slot.view(), 0, false, Some(hand.view()), LetterSet::Crossover, false);
        assert_eq!((read(hand(wide)?), read(hand(wide + PLACE)?)), (None, Some(7)));
        Ok(())
    }

    #[test]
    fn a_cooldown_s_band_is_seen_where_it_begins() {
        let under = |row: usize, _: usize| (row >= 12).then_some(cooled(EMPTY));
        for browser in [false, true] {
            assert_eq!(cooldown_top(slot(None, under).view(), browser), Some(12));
            assert_eq!(cooldown_top(slot(None, |_, _| None).view(), browser), None);
        }
        assert!(count_covered(Some(18)) && !count_covered(Some(19)) && !count_covered(None));
    }
}
