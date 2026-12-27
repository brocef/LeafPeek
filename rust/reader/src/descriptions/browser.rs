//! A browser's pictures at double size. The ink is not see-through and brightness is sent for every pixel, so a tight limit there tells ink from ground;
//! the colour is shared with the neighbours and can be far off. How the limits were measured stands in `leafpeek/builtin/descriptions.py`.

use picture::colours::{Ink, LIGHT, LIGHT_MAC, NO_COLOUR, Weights, in_inks, light_off};
use picture::{Area, Pixels, View};

use super::edge::tinted;
use super::name::UNDER_GLOW;
use super::{
    CAN, CANNOT, CREAM, DOT, DOT_AT, DOT_SIDE, HEIGHT, JOBS, JOBS_ABOVE, JOBS_HEIGHT, LESS, LINE, MARK, MARK_ROW, MORE, MOST_BOXES, MOST_PLACES, NAME_HEIGHT, NOT_MET, NOT_NEEDED,
    NUMBER, ORANGE, REQUIREMENT_PITCH, REQUIREMENTS, REQUIREMENTS_ABOVE, STATS, TEXT, WHITE, WIDTH, across, down, filled, has, in_dot, is, stats,
};

const fn ink(colour: [u8; 3], light: f32, channel: u8) -> Ink {
    Ink { colour, light, channel, redder: false }
}

const fn redder(colour: [u8; 3], light: f32, channel: u8) -> Ink {
    Ink { colour, light, channel, redder: true }
}

const N_WHITE: Ink = ink(WHITE, 9.0, 60);
const N_CREAM: Ink = ink(CREAM, 4.0, 55);
const N_ORANGE: Ink = ink(ORANGE, 3.0, 170);
const N_MORE: Ink = ink(MORE, 3.0, 55);
/// Under a glow (`name::without_glow`).
pub(super) const N_WHITE_UNDER_GLOW: Ink = ink(WHITE, UNDER_GLOW as f32, 60);
pub(super) const N_ORANGE_UNDER_GLOW: Ink = ink(ORANGE, 10.0, 170);
const N_GREY: Ink = ink(NOT_NEEDED, 3.0, 38);
const N_CAN: Ink = redder(CAN, 3.0, 140);
const N_CANNOT: Ink = ink(CANNOT, 3.0, 38);
// For finding a box whose dot is covered, where missing one is the danger (the worn item beside it would be read for it) and one too many only reads
// nothing.
pub(super) const N_LINE: Ink = ink(WHITE, 14.0, 60);
const N_ANY_CAN: Ink = ink(CAN, 3.0, 170);
const N_ANY_CANNOT: Ink = ink(CANNOT, 3.0, 85);
/// How far red may be off: in a picture lined up with the browser's blocks, a row or a column off, and both.
const RED_CHANNEL: [u8; 3] = [105, 142, 170];
const RED_LIGHT: f32 = 3.0;
/// How near a job's orange is to its brightness by the sender's own weights; by the other system's it is farther.
const SENDER_LIGHT: f32 = 2.5;
const N_DOT: Ink = ink(DOT, 4.0, 110);
/// How much more blue than red each pixel of the dot has at least.
const DOT_BLUER: u8 = 30;
/// Of the 12 pixels beside the dot in its 5 x 5, how many are at least so far from it in brightness.
const AROUND_DOT: f32 = 12.0;
const FEWEST_AROUND: usize = 9;
/// The rows below the dot in which the box's left margin must have its tint, and the least part of them.
const DOT_MARGIN: std::ops::Range<usize> = 6..90;
const DOT_TINT: f64 = 0.3;
/// How much wider the box's colours are taken for a browser's picture, where the box's margin and its edge are looked for.
pub const NEAR_TINT: u8 = 6;
/// The same for the place after a name (`name::goes_on`), where one pixel off counts.
pub(super) const AFTER_TINT: u8 = 16;

const SENDERS: [Weights; 2] = [LIGHT, LIGHT_MAC];

/// The colour of the ink that this pixel fits, or `NO_COLOUR`: `in_inks` for one pixel, where most pixels are ruled out before.
fn fits(pixel: [u8; 3], ink: &Ink) -> bool {
    let far = pixel.iter().zip(ink.colour).map(|(one, other)| one.abs_diff(other)).max().unwrap_or(0);
    far <= ink.channel && light_off(pixel, ink.colour, None) <= ink.light && (!ink.redder || pixel[2] > pixel[0])
}

/// A browser's picture of a description (from its name's top and its left edge) in the game's exact colours, for the rules that read LeafPeek's own
/// capture. Each part takes only the colours that the game draws there, and everything else becomes `NO_COLOUR`, which those rules take for a cover.
/// `off`: in how many directions the picture begins off the browser's blocks (0 to 2). Follows `_in_exact_colours`.
pub(super) fn in_exact_colours(sent: View, off: usize) -> Pixels {
    let mut out = Pixels::by_rows(sent.height(), sent.width(), |_, into| into.fill(NO_COLOUR));
    let mut part = |top: usize, left: usize, height: usize, width: usize, inks: &[Ink], sender: Option<Weights>| {
        let made = in_inks(sent.cut(Area { top, left, height, width }), inks, sender);
        for (n, row) in made.view().rows().enumerate() {
            out.row_mut(top + n).iter_mut().skip(left).zip(row).for_each(|(pixel, made)| *pixel = *made);
        }
        made
    };
    part(0, 0, NAME_HEIGHT, sent.width(), &[N_ORANGE, N_WHITE], None);
    if sent.height() <= LINE.start || sent.width() < WIDTH {
        return out;
    }
    let box_ = across(sent, 0..WIDTH);
    let Some(line) = LINE.take_while(|row| *row < sent.height()).find(|row| box_.row(*row).iter().all(|pixel| fits(*pixel, &N_LINE))) else { return out };
    let sender = sender(down(box_, line - JOBS_ABOVE..line - JOBS_ABOVE + JOBS_HEIGHT));
    let red = RED_CHANNEL.get(off).copied().unwrap_or(0);
    let (not_met, less) = (redder(NOT_MET, RED_LIGHT, red), redder(LESS, RED_LIGHT, red));
    part(line - REQUIREMENTS_ABOVE, NUMBER.start, REQUIREMENT_PITCH * REQUIREMENTS.len(), NUMBER.len(), &[N_WHITE, N_GREY, not_met], sender);
    part(line - JOBS_ABOVE, 0, JOBS_HEIGHT, WIDTH, &[N_CAN, N_CANNOT], sender);
    part(line + STATS, 0, sent.height(), TEXT, &[N_CAN], sender);
    out.row_mut(line).iter_mut().take(WIDTH).for_each(|pixel| *pixel = WHITE);
    let tops = stats::stat_tops(out.view()).map_or_else(Vec::new, |(_, tops)| tops);
    for top in tops {
        let stat = in_inks(sent.cut(Area { top, left: TEXT, height: HEIGHT, width: WIDTH - TEXT }), &[N_WHITE, N_CREAM, N_MORE, less], sender);
        // The edges of the bold white value are half see-through and look like `MORE`. A change stands only after its "(" in cream.
        let value = filled(is(stat.view(), &[WHITE]).view()).last().copied();
        let cream = filled(is(stat.view(), &[CREAM]).view());
        let change = value.and_then(|value| cream.into_iter().find(|column| *column > value)).unwrap_or(stat.width());
        for (n, row) in stat.view().rows().enumerate() {
            for ((column, made), pixel) in row.iter().enumerate().zip(out.row_mut(top + n).iter_mut().skip(TEXT)) {
                *pixel = if column < change && (*made == MORE || *made == LESS) { NO_COLOUR } else { *made };
            }
        }
    }
    out
}

/// Which system's weights of brightness fit the orange in a description's jobs row; None when neither fits more of it. Follows `_sender`.
fn sender(jobs: View) -> Option<Weights> {
    let near = |pixel: &&[u8; 3]| pixel.iter().zip(CAN).all(|(one, other)| one.abs_diff(other) <= N_CAN.channel) && pixel[2] > pixel[0];
    let orange: Vec<[u8; 3]> = jobs.rows().flatten().filter(near).copied().collect();
    let count = |weights| orange.iter().filter(|pixel| light_off(**pixel, CAN, Some(weights)) <= SENDER_LIGHT).count();
    let [one, other] = SENDERS.map(count);
    match one.cmp(&other) {
        std::cmp::Ordering::Equal => None,
        std::cmp::Ordering::Greater => Some(LIGHT),
        std::cmp::Ordering::Less => Some(LIGHT_MAC),
    }
}

/// A pixel's brightness by a system's weights, to the nearest whole number, of two equally near ones the even one. Follows `_light`.
///
/// OpenCV multiplies and adds in one step on a Mac and in two on the PC, so there 840 and 201 of all 16,777,216 colours are 1 apart by the two weights. Here it is
/// as on the PC. Four of those colours are told otherwise by `may_be_dot`, and one by `near_line_boxes`; none of them is near enough to be a dot or a line.
fn light(pixel: [u8; 3], [of_blue, of_green, of_red]: Weights) -> f32 {
    let [blue, green, red] = pixel.map(f32::from);
    (blue * of_blue + green * of_green + red * of_red).round_ties_even()
}

/// Whether a pixel may be the dot's: near its colour, bluer than red, and nearly as bright by either system's weights, with a margin of 1 for the whole
/// numbers. Follows `_may_be_dot`.
fn may_be_dot(pixel: [u8; 3]) -> bool {
    /// The least and the most brightness by each system's weights: the dot's own, `N_DOT.light` and 1 more, as `cv2.inRange` rounds them.
    const BRIGHT: [(f32, f32); 2] = [(169.0, 179.0), (177.0, 187.0)];
    pixel.iter().zip(DOT).all(|(one, other)| one.abs_diff(other) <= N_DOT.channel)
        && SENDERS.iter().zip(BRIGHT).any(|(weights, (least, most))| (least..=most).contains(&light(pixel, *weights)))
}

/// Whether every pixel of the dot's shape may be the dot's, with its middle at this row and column. Follows `_shapes_may_be_dots`.
fn shape_may_be_dot(pixels: View, row: usize, column: usize) -> bool {
    /// Its 8 outermost pixels come first, as they rule out most places.
    const SHAPE: [(usize, usize); 13] = [(0, 2), (4, 2), (2, 0), (2, 4), (1, 1), (1, 3), (3, 1), (3, 3), (1, 2), (2, 1), (2, 2), (2, 3), (3, 2)];
    let (Some(top), Some(left)) = (row.checked_sub(2), column.checked_sub(2)) else { return false };
    SHAPE.iter().all(|(down, right)| pixels.pixel(top + down, left + right).is_some_and(may_be_dot))
}

/// The row and column of the middle of every place that may be a dot by whole numbers: its whole shape may be the dot's, and no such shape stands right
/// beside it. Two places side by side are no dots: the shape of one covers 4 of the 12 pixels beside the other.
///
/// Only every third pixel of every third row is tested at first: the 3 x 3 pixels in the middle of any place hold exactly one of them. Follows
/// `_may_have_dots`, which goes another way in a picture full of the dot's colours, to the same dots in the end (`near_dots`).
fn may_have_dots(pixels: View) -> Vec<(usize, usize)> {
    let bluer = |pixel: [u8; 3]| pixel[0].saturating_sub(pixel[2]) >= DOT_BLUER;
    let one = |row: usize, column: usize| pixels.pixel(row, column).is_some_and(|pixel| bluer(pixel) && may_be_dot(pixel));
    let mut found = Vec::new();
    for row in (0..pixels.height()).step_by(3) {
        let firsts = pixels.row(row).iter().enumerate().step_by(3).filter(|(_, pixel)| bluer(**pixel) && may_be_dot(**pixel));
        for (column, _) in firsts {
            for (y, x) in (0..9).map(|n| (row + n / 3, column + n % 3)) {
                let (Some(y), Some(x)) = (y.checked_sub(1), x.checked_sub(1)) else { continue };
                // In an even area the four corners of the 5 x 5 may be the dot's too.
                let corner = |down: usize, right: usize| (y + down).checked_sub(2).zip((x + right).checked_sub(2)).and_then(|(y, x)| pixels.pixel(y, x)).is_some_and(may_be_dot);
                let even = || corner(0, 0) && corner(0, 4) && corner(4, 0) && corner(4, 4);
                if one(y, x)
                    && !even()
                    && shape_may_be_dot(pixels, y, x)
                    && !x.checked_sub(1).is_some_and(|before| shape_may_be_dot(pixels, y, before))
                    && !shape_may_be_dot(pixels, y, x + 1)
                {
                    found.push((y, x));
                }
            }
        }
    }
    found
}

/// Where a description's dot is, by near colours, as its left column and top row. Whole numbers rule out nearly every place (`may_have_dots`); the few that
/// are left are looked at exactly, with what is around them: no pixel beside the dot has its brightness, and the box's own colour runs down its left margin.
/// Follows `_near_dots`.
pub(super) fn near_dots(pixels: View) -> Vec<(usize, usize)> {
    let is_dot = |&(x, y): &(usize, usize)| {
        // A box has a margin left of its dot, and a name that the picture cuts is not read.
        if x < DOT_AT.0 || y < DOT_AT.1 || y - DOT_AT.1 + NAME_HEIGHT > pixels.height() {
            return false;
        }
        let mut apart = 0;
        for (row, column) in (0..DOT_SIDE * DOT_SIDE).map(|n| (n / DOT_SIDE, n % DOT_SIDE)) {
            let Some(pixel) = pixels.pixel(y + row, x + column) else { return false };
            let off = light_off(pixel, DOT, None);
            if !in_dot(row, column) {
                apart += usize::from(off >= AROUND_DOT);
            } else if off > N_DOT.light || pixel[0].saturating_sub(pixel[2]) < DOT_BLUER {
                return false;
            }
        }
        let margin = pixels.cut(Area { top: y + DOT_MARGIN.start, left: x - DOT_AT.0, height: DOT_MARGIN.len(), width: 2 });
        let (every, its) = (margin.height() * margin.width(), margin.rows().flatten().filter(|pixel| tinted(**pixel, NEAR_TINT)).count());
        apart >= FEWEST_AROUND && every > 0 && its as f64 / every as f64 >= DOT_TINT
    };
    may_have_dots(pixels).into_iter().filter_map(|(row, column)| Some((column.checked_sub(2)?, row.checked_sub(2)?))).filter(is_dot).collect()
}

/// `boxes::white_line_boxes` by near colours. A line of `WIDTH` pixels crosses two neighbours of the columns that stand half as far apart, so only rows
/// that are white in two such neighbours are looked at, and not those that are white just above both, as inside a white window. Follows
/// `_near_line_boxes`.
pub fn near_line_boxes(pixels: View) -> Option<Vec<(usize, usize)>> {
    const HALF: usize = WIDTH / 2;
    /// The least whole number of brightness that a pixel of the line can have.
    const LEAST: f32 = 240.0;
    let height = pixels.height();
    let (mut above, mut places) = (Vec::new(), Vec::new());
    for row in 0..height {
        let line = pixels.row(row);
        let here: Vec<bool> = line.iter().step_by(HALF).map(|pixel| SENDERS.iter().any(|weights| light(*pixel, *weights) >= LEAST)).collect();
        above.resize(here.len(), false);
        let begins = here.windows(2).zip(above.windows(2)).any(|(here, above)| here == [true, true] && above != [true, true]);
        above = here;
        if !begins || row < JOBS_ABOVE || row + STATS + MARK_ROW >= height {
            continue;
        }
        // Each stretch of white pixels, whole: only one of exactly the line's width counts.
        let mut start = None;
        for (column, white) in line.iter().map(|pixel| fits(*pixel, &N_LINE)).chain(std::iter::once(false)).enumerate() {
            match (white, start) {
                (true, None) => start = Some(column),
                (false, Some(first)) => {
                    start = None;
                    let mark = || pixels.cut(Area { top: row + STATS + MARK_ROW, left: first + MARK.start, height: 1, width: MARK.len() });
                    if column - first == WIDTH && mark().rows().flatten().all(|pixel| fits(*pixel, &N_ANY_CAN)) {
                        places.push((first, row));
                    }
                }
                _ => {}
            }
        }
    }
    if places.len() > MOST_PLACES {
        return None;
    }
    // Each job must show ink, but which of its two colours need not be certain, as it is not read.
    places.retain(|(left, line)| {
        let jobs = in_inks(pixels.cut(Area { top: line - JOBS_ABOVE, left: *left, height: JOBS_HEIGHT, width: WIDTH }), &[N_ANY_CAN, N_ANY_CANNOT], None);
        JOBS.iter().all(|(_, columns)| has(across(jobs.view(), columns.clone()), &[CAN, CANNOT]))
    });
    (places.len() <= MOST_BOXES).then_some(places)
}

/// Whether a pixel is as white as a description's line, in the game's own picture or in a browser's.
pub(super) fn is_line_white(pixel: [u8; 3], browser: bool) -> bool {
    if browser { fits(pixel, &N_LINE) } else { pixel == WHITE }
}

fn all_of(ink: Ink) -> ([u8; 3], f32, u8, u8) {
    (ink.colour, ink.light, ink.channel, u8::from(ink.redder))
}

crate::constants::constants! {
    "descriptions:N_WHITE" => all_of(N_WHITE),
    "descriptions:N_CREAM" => all_of(N_CREAM),
    "descriptions:N_ORANGE" => all_of(N_ORANGE),
    "descriptions:N_MORE" => all_of(N_MORE),
    "descriptions:N_WHITE_UNDER_GLOW" => all_of(N_WHITE_UNDER_GLOW),
    "descriptions:N_ORANGE_UNDER_GLOW" => all_of(N_ORANGE_UNDER_GLOW),
    "descriptions:N_GREY" => all_of(N_GREY),
    "descriptions:N_CAN" => all_of(N_CAN),
    "descriptions:N_CANNOT" => all_of(N_CANNOT),
    "descriptions:N_LINE" => all_of(N_LINE),
    "descriptions:N_ANY_CAN" => all_of(N_ANY_CAN),
    "descriptions:N_ANY_CANNOT" => all_of(N_ANY_CANNOT),
    "descriptions:RED_CHANNEL" => RED_CHANNEL,
    "descriptions:RED_LIGHT" => RED_LIGHT,
    "descriptions:SENDER_LIGHT" => SENDER_LIGHT,
    "descriptions:N_DOT" => all_of(N_DOT),
    "descriptions:DOT_BLUER" => DOT_BLUER,
    "descriptions:AROUND_DOT" => AROUND_DOT,
    "descriptions:FEWEST_AROUND" => FEWEST_AROUND,
    "descriptions:DOT_MARGIN" => DOT_MARGIN,
    "descriptions:DOT_TINT" => DOT_TINT,
    "descriptions:NEAR_TINT" => NEAR_TINT,
    "descriptions:AFTER_TINT" => AFTER_TINT,
}
