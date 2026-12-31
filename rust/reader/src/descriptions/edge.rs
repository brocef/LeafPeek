//! How far a description's box reaches, whether the game may have moved it, and where the pointer's hand lies.

use picture::{Area, View};
use types::Place;

use super::browser::{NEAR_TINT, is_line_white};
use super::{ABOVE_NAME, BESIDE, DOT_AT, DOT_SIDE, LINE, NAME_HEIGHT, NAME_X, ORANGE, OWNER, WIDTH};
use crate::kept;
use crate::panels::{Context, Fault};
use crate::pointer::{self, Placed};

/// The search for the hand on a name is done again when a pixel up to `RIM` from there changes by more than `STILL` in a channel.
const RIM: i64 = 2;
const STILL: u8 = 24;
/// Where the name line and the item under the mouse are: the mouse's point is this far from the dot's corner.
const HOVERED: (i64, i64) = (-9, -38);
/// Where the mouse points in each form of the hand, from the form's left and top.
pub(crate) const TIPS: [(&str, i64, i64); 4] = [("pointing", 5, 3), ("open", 8, 6), ("closed", 12, 9), ("closed-thumb-out", 10, 8)];
/// How far from that the hand may be.
pub(crate) const HAND_OFF: i64 = 2;
/// The hand is at most this far above the name and left of it, and as wide right of it.
const HAND_ABOVE: i64 = 80;
const HAND_LEFT: i64 = 40;
/// Below the name's top where the bottom edge has pushed the box up: no box is as high.
const HAND_BELOW: i64 = 400;
/// The box is see-through, each colour of it about 0.3 of what is behind plus a dark blue: its blue, green and red at least and at most this.
const TINTED: [(u8, u8); 3] = [(50, 136), (0, 92), (0, 90)];
/// A box this near the picture's right or bottom edge may have been pushed there, away from the mouse.
const EDGE: usize = 8;
/// How far above a box's end the row near its foot is taken.
const FOOT: usize = 4;
/// The width of a description's box: for equipment, and for another item.
pub(super) const NARROWEST: usize = 230;
pub(crate) const WIDEST: usize = 282;

/// The two points the mouse can be on while a description with this place shows, in the reader's area's pixels of the interface: the lower one from the
/// name alone, and the higher one for a box with a line above the name naming the player who made or first owned the item, which begins the box that much
/// higher. With `at_edge` neither point holds. Follows `hovered_points`.
pub fn hovered_points((x, y, _, _): Place) -> [(i64, i64); 2] {
    let (x, y) = (x + DOT_AT.0 as i64 + HOVERED.0, y + DOT_AT.1 as i64 + HOVERED.1);
    [(x, y), (x, y - OWNER as i64)]
}

/// The column and row from which on a box can cover the picture whose name begins here: it is never farther left, nor higher, also with a line naming the
/// item's maker.
pub fn box_begins((x, y): (i64, i64)) -> (i64, i64) {
    (x + DOT_AT.0 as i64 + HOVERED.0, y - (OWNER + ABOVE_NAME) as i64)
}

/// Where a line with the item's maker is looked for, from the place where the name begins: rows and columns that a box with that line fills, and no other box
/// reaches; then the rows and columns of the line's letters.
const MAKER_BOX: (i64, i64, usize, usize) = (-34, 4, 18, 216);
const MAKER_LETTERS: (i64, i64, usize, usize) = (-(OWNER as i64), NAME_X as i64, NAME_HEIGHT, WIDTH - NAME_X);
/// The share of the box's colours there with a line, at least, and without one, at most; and the fewest pixels of the maker's name. In the 8,200 recorded
/// pictures of 2026-12 the share was 0.89 to 0.96 in 10 boxes with a line, which had 49 to 112 such pixels, and at most 0.29 in 1,189 without one.
const WITH_LINE: f64 = 0.8;
const WITHOUT_LINE: f64 = 0.5;
const MAKER_INK: usize = 20;
/// The rows of `MAKER_LETTERS` that every name fills, those that none reaches, and twice the column on whose two sides it lies alike, up to `OFF_MIDDLE`. In
/// the 10 recorded boxes this was 195 to 197.
const FILLED: std::ops::Range<usize> = 2..8;
const BELOW_LETTERS: usize = 11;
const TWICE_MIDDLE: usize = 196;
const OFF_MIDDLE: usize = 3;

/// Whether the box whose name begins in this column and row of the game's own picture has a line with the item's maker above the name. None when that is not
/// certain. It says at which of the two `hovered_points` the mouse was when the game drew the box, also when the pointer has moved on since.
pub fn has_makers_line(pixels: View, (left, top): (i64, i64)) -> Option<bool> {
    let part = |(down, right, height, width): (i64, i64, usize, usize)| {
        let (top, left) = (usize::try_from(top + down).ok()?, usize::try_from(left + right).ok()?);
        let part = pixels.cut(Area { top, left, height, width });
        ((part.height(), part.width()) == (height, width)).then_some(part)
    };
    let (look, letters) = (part(MAKER_BOX)?, part(MAKER_LETTERS)?);
    let its = look.rows().flatten().filter(|pixel| tinted(**pixel, 0)).count();
    let share = its as f64 / (look.height() * look.width()) as f64;
    if share >= WITH_LINE && is_makers_name(letters) {
        return Some(true);
    }
    // With orange there, something can cover a part of a line.
    (share <= WITHOUT_LINE && !letters.rows().flatten().any(|pixel| *pixel == ORANGE)).then_some(false)
}

/// Whether the orange pixels here lie as those of a name do: enough of them, in one line of letters, and in the middle of the box.
fn is_makers_name(letters: View) -> bool {
    let inks = |row: &[[u8; 3]]| row.iter().filter(|pixel| **pixel == ORANGE).count();
    let rows: Vec<_> = letters.rows().map(inks).collect();
    let line = rows.iter().enumerate().all(|(row, ink)| if *ink == 0 { !FILLED.contains(&row) } else { row < BELOW_LETTERS });
    let columns = letters.rows().flat_map(|row| row.iter().enumerate().filter(|(_, pixel)| **pixel == ORANGE).map(|(column, _)| column));
    let (first, last) = columns.fold((usize::MAX, 0), |(first, last), column| (first.min(column), last.max(column)));
    line && rows.iter().sum::<usize>() >= MAKER_INK && (first + last).abs_diff(TWICE_MIDDLE) <= OFF_MIDDLE
}

/// Whether a pixel has the box's colours, or is up to `wider` beyond them. Follows `_tinted`.
pub fn tinted(pixel: [u8; 3], wider: u8) -> bool {
    pixel.iter().zip(TINTED).fold(true, |fits, (value, (low, high))| fits & (*value >= low.saturating_sub(wider)) & (*value <= high.saturating_add(wider)))
}

/// One past the last pixel of the box that begins at the first of these pixels, each told by whether it has the box's tint. The box ends with its tint, one
/// pixel of what is behind it, and one more pixel of tint, so a single pixel without the tint does not end it. Follows `_box_end`.
fn box_end(tinted: impl Iterator<Item = bool>) -> usize {
    let (mut end, mut before) = (0, true);
    for (n, has) in tinted.enumerate() {
        if has {
            end = n + 1;
        } else if !before {
            break;
        }
        before = has;
    }
    end
}

/// The pixels of a column from this row down.
fn column(picture: View<'_>, column: usize, from: usize) -> impl DoubleEndedIterator<Item = [u8; 3]> {
    (from..picture.height()).filter_map(move |row| picture.pixel(row, column))
}

/// A part of the picture whose corner may lie outside it; what does is cut off.
fn cut(picture: View<'_>, (left, top): (i64, i64), (right, bottom): (i64, i64)) -> View<'_> {
    let inside = |at: i64| usize::try_from(at).unwrap_or(0);
    let (top, left) = (inside(top), inside(left));
    picture.cut(Area { top, left, height: inside(bottom).saturating_sub(top), width: inside(right).saturating_sub(left) })
}

/// The first of these rows in which a description's white line begins at column x, or None. One that the picture's right edge cuts counts too. Follows
/// `_white_line`.
fn white_line(pixels: View, x: i64, rows: std::ops::Range<i64>, browser: bool) -> Option<usize> {
    let x = usize::try_from(x).ok().filter(|x| (1..pixels.width()).contains(x))?;
    let inside = |row: i64| usize::try_from(row).unwrap_or(0).min(pixels.height());
    (inside(rows.start)..inside(rows.end)).find(|row| {
        let (before, rest) = pixels.row(*row).split_at(x);
        let (line, after) = rest.split_at(WIDTH.min(rest.len()));
        let white = |pixel: &[u8; 3]| is_line_white(*pixel, browser);
        line.iter().all(white) && !before.last().is_some_and(white) && !after.first().is_some_and(white)
    })
}

/// The white line's row of another description there, whose dot is not seen, or None. The one that was found is then the worn item, not the one under the
/// mouse. Most covered boxes are found by their jobs row and stat mark; this check, which needs the white line alone, is for those where one of these is
/// hidden too. Follows `_line_left`.
pub(super) fn line_left(pixels: View, x: i64, y: i64, browser: bool) -> Option<usize> {
    white_line(pixels, x, y + LINE.start as i64 - OWNER as i64..y + LINE.end as i64, browser)
}

/// Whether the worn item's box stands beside the description whose dot is at (x, y) and touches the picture's edge, or may. The game then moved both boxes.
/// `others` says of each other dot its column, and whether its box touches.
///
/// The worn item's dot is `BESIDE` columns to the right, at any height. Without it there, a white line tells that a box is there all the same; how far that
/// box reaches is not known, so it counts as touching. Follows `_worn_box_at_edge`.
pub(super) fn worn_box_at_edge(pixels: View, x: usize, y: usize, others: &[(usize, bool)], browser: bool) -> bool {
    let mut beside = others.iter().filter(|(other, _)| *other == x + BESIDE).peekable();
    if beside.peek().is_some() {
        return beside.any(|(_, touches)| *touches);
    }
    let (left, top, owner) = ((x + BESIDE) as i64 - DOT_AT.0 as i64, y as i64 - DOT_AT.1 as i64, OWNER as i64);
    white_line(pixels, left, top + LINE.start as i64 - owner..top + LINE.end as i64 + owner, browser).is_some()
}

/// The first row of the box of equipment whose white line begins at (x, line), up its right margin, where no hand lies that covers the dot; None where the
/// box's colour does not go up as far as boxes do, or farther. Follows `_box_top`.
fn box_top(pixels: View, x: usize, line: usize, browser: bool) -> Option<usize> {
    let top = line.saturating_sub(LINE.end + 2 * OWNER);
    let up = pixels.cut(Area { top, left: 0, height: line - top, width: pixels.width() });
    let wider = if browser { NEAR_TINT } else { 0 };
    let margins = [x + NARROWEST - 6, x + NARROWEST - 4].into_iter().filter(|column| *column < pixels.width());
    let height = margins.map(|margin| box_end(column(up, margin, 0).rev().map(|pixel| tinted(pixel, wider)))).min()?;
    (LINE.start < height && height < LINE.end + OWNER + NAME_HEIGHT).then_some(line - height)
}

/// Whether the pointer's hand lies where the dot of the box should be whose white line begins at (x, line) and whose dot is not seen. Near the screen's
/// bottom edge the game moves a box up, under the hand. Elsewhere the hand stays above the name; the box then has no dot, as where its name stands on two
/// lines. Follows `_hand_hides_the_dot`.
pub(super) fn hand_hides_the_dot(x: usize, line: usize, context: &Context) -> Result<bool, Fault> {
    let Some(top) = box_top(context.whole, x, line, context.browser) else { return Ok(false) };
    let (left, side) = ((x + DOT_AT.0) as i64, DOT_SIDE as i64);
    let dot = |lower: usize| (left, (top + ABOVE_NAME + lower + DOT_AT.1) as i64, side, side);
    let (first, second) = (dot(0), dot(OWNER));
    // While the panels are looked for, Python knows no pointer that the readers share, so this place is always searched itself.
    hand_lies_on(&[first, second], (left, first.1, side, second.1 + side - first.1), pointer::search, context)
}

/// Whether a pixel of the pointer's hand lies in one of these places of the picture, all of them in `around`. `find` is how the hand is looked for. The
/// search takes a while, so it is done again only when something changed there, as when a hand comes or goes. Follows `_hand_lies_on`.
fn hand_lies_on(places: &[Place], around: Place, find: fn(View, &Context) -> Result<Vec<Placed>, Fault>, context: &Context) -> Result<bool, Fault> {
    let ((x, y, width, height), size) = (around, pointer::SIZE as i64);
    let search = || {
        let part = cut(context.whole, (x - size, y - size), (x + width + size, y + height + size));
        let (above, before) = (part.area().top as i64, part.area().left as i64);
        let hands = find(part, context)?;
        Ok(hands.iter().any(|hand| places.iter().any(|(x, y, width, height)| hand.lies_on((x - before, y - above, *width, *height)))))
    };
    let seen = cut(context.whole, (x - RIM, y - RIM), (x + width + RIM, y + height + RIM));
    let at = |key: &mut kept::Key| [x, y, width, height].iter().for_each(|number| _ = key.number(*number as usize));
    kept::while_alike(context, "hand on a description", (4, STILL), at, seen, search)
}

/// Whether the pointer's hand lies on the name's line, `width` columns wide, of the box whose dot is at (x, y) in the area. Follows `_hand_on_name`.
pub(super) fn hand_on_name(area: View, x: usize, y: usize, width: usize, context: &Context) -> Result<bool, Fault> {
    let (left, top) = ((area.area().left + x) as i64 - DOT_AT.0 as i64, (area.area().top + y) as i64 - DOT_AT.1 as i64);
    let line = (left + NAME_X as i64, top, width as i64, NAME_HEIGHT as i64);
    hand_lies_on(&[line], line, pointer::finds, context)
}

/// Where the mouse points, by the pointer's hand. The box follows the mouse at a fixed distance, or `OWNER` lower with a line naming the item's maker, so
/// away from the picture's edges the hand must be at one of the two, else the box is of another moment than the hand; the answer is then exactly that
/// point, which stays the same while both move. At an edge the box stays behind, and any hand near it is taken: a caller must see the same twice. Follows
/// `_mouse`.
pub(super) fn mouse(area: View, place: Place, at_edge: bool, context: &Context) -> Result<Option<(i64, i64)>, Fault> {
    if context.browser {
        return Ok(None);
    }
    let corner = (area.area().left as i64, area.area().top as i64);
    let (x, y) = (corner.0 + place.0, corner.1 + place.1);
    let end = if at_edge { (x + WIDEST as i64 + HAND_LEFT, y + HAND_BELOW) } else { (x + HAND_LEFT, y) };
    let part = cut(context.whole, (x - HAND_LEFT, y - HAND_ABOVE), end);
    if part.height() == 0 || part.width() == 0 {
        // A fault of Python's, copied: OpenCV refuses an empty picture, so nothing at all is read of a box whose name begins in the picture's first row.
        return Err(Fault("no room above the box to look for the hand"));
    }
    let found = pointer::finds(part, context)?;
    let [hand] = found.as_slice() else { return Ok(None) };
    let Some((_, right, down)) = TIPS.iter().find(|(form, _, _)| *form == hand.name()) else { return Ok(None) };
    let here = (part.area().left as i64 + hand.left + right - corner.0, part.area().top as i64 + hand.top + down - corner.1);
    let near = |point: &(i64, i64)| (here.0 - point.0).abs() <= HAND_OFF && (here.1 - point.1).abs() <= HAND_OFF;
    Ok(hovered_points(place).into_iter().find(near).or(at_edge.then_some(here)))
}

/// Whether the box of the description whose dot is at (x, y) reaches near the picture's right or bottom edge: its right edge is where its colour ends along
/// the row above the name, its bottom the lowest end of its colour down its left and right margins, where there is no text. The pointer can lie over one
/// margin, never over both. Scenery that happens to have the box's colours makes the box look larger, so a box is taken to touch the edge rather than
/// wrongly not to.
///
/// The pointer's hand can also cut the row at the name short, so the box is never taken for narrower than boxes are. With the stats read (`known`) it is
/// `NARROWEST` wide. Without them it is taken to be `WIDEST`, unless one of two rows ends where a box of `NARROWEST` does: the row at the name, when the
/// box's colour does not stand again at the other width's right margin, as it would beyond a hand; or a row near the box's foot, which has no text either
/// and is too far down for the same hand. Where the row at the name shows the box's colour farther than that, the farther end counts.
///
/// Where no margin shows a box as tall as boxes are and the stats are not read, the box is taken to touch the edge.
///
/// The reader gives the picture from its own area's corner on. That begins at the name's top, so it has no row above the name: there `after`, the first
/// column right of what was read, is given, and the right edge is where the colour ends along the name's top row from that column on. It also begins at the
/// box's left, so there the left margin is measured in its first two columns instead of 6 and 4 left of the dot. Follows `_box_touches_edge`.
pub(super) fn box_touches_edge(picture: View, x: usize, y: usize, after: Option<usize>, known: bool, browser: bool) -> bool {
    let (height, width) = (picture.height(), picture.width());
    let wider = if browser { NEAR_TINT } else { 0 };
    let along = |row: usize, from: usize| from + box_end(picture.row(row).iter().skip(from).map(|pixel| tinted(*pixel, wider)));
    let bottom = |margin: usize| y + box_end(column(picture, margin, y).map(|pixel| tinted(pixel, wider)));
    let begins = x.saturating_sub(DOT_AT.0);
    let outer = [x.checked_sub(6), x.checked_sub(4)];
    let (row, start, left) = match after {
        None => (y.saturating_sub(3), x, outer),
        Some(after) => (y.saturating_sub(DOT_AT.1), after, if outer.contains(&None) { [Some(begins), Some(begins + 1)] } else { outer }),
    };
    let first = along(row, start);
    let below_hand = y + pointer::SIZE + FOOT;
    let mut size = NARROWEST;
    if !known {
        let foot = left.into_iter().flatten().map(bottom).max().unwrap_or(y).checked_sub(FOOT).filter(|foot| *foot >= below_hand);
        let again = picture.row(row).iter().skip(begins + WIDEST - 6).take(3).any(|pixel| tinted(*pixel, wider));
        let ends = [(!again).then_some(first), foot.map(|foot| along(foot, x))];
        if !ends.into_iter().flatten().any(|end| end.abs_diff(begins + NARROWEST) <= 2) {
            size = WIDEST;
        }
    }
    let margins = left.into_iter().flatten().chain([NARROWEST, size].into_iter().flat_map(|size| [begins + size - 6, begins + size - 4]));
    let lowest = margins.filter(|margin| *margin < width).map(bottom).max().unwrap_or(y);
    if !known && lowest < below_hand + FOOT {
        return true;
    }
    first.max(begins + size) + EDGE >= width || lowest + EDGE >= height
}

crate::constants::constants! {
    "descriptions:RIM" => RIM,
    "descriptions:STILL" => STILL,
    "descriptions:HOVERED" => HOVERED,
    "descriptions:TIPS" => TIPS,
    "descriptions:HAND_OFF" => HAND_OFF,
    "descriptions:HAND_ABOVE" => HAND_ABOVE,
    "descriptions:HAND_LEFT" => HAND_LEFT,
    "descriptions:HAND_BELOW" => HAND_BELOW,
    "descriptions:TINTED" => TINTED,
    "descriptions:EDGE" => EDGE,
    "descriptions:FOOT" => FOOT,
    "descriptions:NARROWEST" => NARROWEST,
    "descriptions:WIDEST" => WIDEST,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_single_pixel_without_the_tint_does_not_end_a_box() {
        let end = |shown: &str| box_end(shown.chars().map(|c| c == '#'));
        assert_eq!([end("###.#..#"), end("###..###"), end("..####"), end(".###"), end(""), end("###."), end("#.#.#.")], [5, 3, 0, 4, 0, 3, 5]);
    }

    #[test]
    fn a_line_with_the_maker_is_certain_only_with_the_box_and_the_letters() {
        // So many of the 18 rows that only a box with the line fills have the box's colour, and so many pixels the maker's.
        let told = |rows: usize, ink: usize| {
            let mut picture = picture::Pixels::by_rows(100, 300, |row, into| into.fill(if (26..26 + rows).contains(&row) { [90, 45, 45] } else { [200; 3] }));
            // In the rows 2 to 7 of the letters, each with a pixel at both ends, and the others between them
            let spots = (0..ink).map(|n| (38 + n % 6, [120, 134].get(n / 6).copied().unwrap_or(121 + n / 6)));
            spots.for_each(|(row, column)| picture.row_mut(row).iter_mut().skip(column).take(1).for_each(|pixel| *pixel = ORANGE));
            has_makers_line(picture.view(), (20, 60))
        };
        assert_eq!([told(18, 20), told(15, 20), told(18, 19), told(14, 40)], [Some(true), Some(true), None, None]);
        assert_eq!([told(9, 0), told(10, 0), told(0, 0)], [Some(false), None, Some(false)]);
        // Orange is left of a line of which something covers a part.
        assert_eq!([told(9, 40), told(0, 1)], [None, None]);
        // Where the picture ends, nothing is certain.
        let picture = picture::Pixels::by_rows(100, 300, |_, into| into.fill([200; 3]));
        assert_eq!([(20, 33), (77, 60), (-5, 60)].map(|place| has_makers_line(picture.view(), place)), [None; 3]);
        assert_eq!([(20, 34), (76, 60), (-4, 60)].map(|place| has_makers_line(picture.view(), place)), [Some(false); 3]);
    }

    /// A dark part of the game with something orange in it is no line.
    #[test]
    fn orange_that_does_not_lie_as_a_name_does_is_no_line() {
        let told = |areas: &[(usize, usize, usize, usize)]| {
            let mut picture = picture::Pixels::by_rows(100, 300, |_, into| into.fill([90, 45, 45]));
            for (top, left, height, width) in areas {
                (*top..top + height).for_each(|row| picture.row_mut(36 + row).iter_mut().skip(29 + left).take(*width).for_each(|pixel| *pixel = ORANGE));
            }
            has_makers_line(picture.view(), (20, 60))
        };
        assert_eq!([told(&[(0, 88, 8, 21)]), told(&[(2, 94, 9, 9)]), told(&[(2, 97, 6, 4)])], [Some(true); 3]);
        // One row alone, rows too few or too many, two lines, and beside the middle
        assert_eq!([told(&[(5, 80, 1, 37)]), told(&[(3, 88, 5, 21)]), told(&[(2, 88, 5, 21)]), told(&[(0, 88, 12, 21)])], [None; 4]);
        assert_eq!([told(&[(0, 88, 4, 21), (5, 88, 4, 21)]), told(&[(0, 86, 8, 21)]), told(&[(0, 90, 8, 21)]), told(&[])], [None; 4]);
    }

    /// Python raises an error there.
    #[test]
    fn a_box_of_which_no_margin_is_in_the_picture_touches_the_edge() {
        let picture = picture::Pixels::by_rows(60, 100, |_, into| into.fill([90, 45, 45]));
        assert!(box_touches_edge(picture.view(), DOT_AT.0, DOT_AT.1, None, false, false));
    }

    #[test]
    fn a_line_counts_only_alone_and_also_where_the_picture_cuts_it() {
        let drawn = |begins: usize, ends: usize, width: usize| {
            picture::Pixels::by_rows(4, width, |row, into| {
                if row == 2 {
                    into.iter_mut().take(ends).skip(begins).for_each(|pixel| *pixel = [255; 3]);
                }
            })
        };
        let found = |picture: picture::Pixels, x| white_line(picture.view(), x, -3..9, false);
        assert_eq!([found(drawn(10, 234, 300), 10), found(drawn(9, 234, 300), 10), found(drawn(10, 235, 300), 10), found(drawn(10, 300, 100), 10)], [Some(2), None, None, Some(2)]);
        assert_eq!([found(drawn(10, 233, 300), 10), found(drawn(0, 224, 300), 0), found(drawn(10, 300, 100), 100), found(drawn(0, 0, 30), -4)], [None; 4]);
    }
}
