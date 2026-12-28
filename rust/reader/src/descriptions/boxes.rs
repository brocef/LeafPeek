//! Where descriptions are in the game's own pictures: by their dots, and by their other parts where a dot is not seen.

use std::sync::LazyLock;

use picture::{Area, Finder, Mask, Pixels, View};

use super::browser::near_dots;
use super::{CAN, CANNOT, DOT, DOT_AT, DOT_SIDE, JOBS, JOBS_ABOVE, JOBS_HEIGHT, LINE, MARK, MARK_ROW, MOST_BOXES, MOST_PLACES, STATS, WHITE, WIDTH, across, has, in_dot};

/// Searches for the dot before a name, whatever is around it. Follows `_dot`.
static FINDER: LazyLock<Option<Finder>> = LazyLock::new(|| {
    let shape = Mask::by_rows(DOT_SIDE, DOT_SIDE, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if in_dot(row, column) { 255 } else { 0 }]));
    let picture =
        Pixels::by_rows(DOT_SIDE, DOT_SIDE, |row, into| into.iter_mut().zip(shape.view().row(row)).for_each(|(pixel, [dot])| *pixel = if *dot == 0 { [0; 3] } else { DOT }));
    Finder::new(picture, Some(&shape))
});

/// Where the dots of the descriptions are, each as its left column and its top row, from left to right. Follows `_dots`.
pub fn dots(area: View, browser: bool) -> Vec<(usize, usize)> {
    let mut found = if browser { near_dots(area) } else { FINDER.iter().flat_map(|finder| finder.places(area)).map(|place| (place.left, place.top)).collect() };
    found.sort_unstable();
    found
}

/// `dots`, or None when there are more than `MOST_BOXES`, as in an even area of the dot's own colour. Each would be read as a description, and what is said
/// of each compared with all that was said before, so that one picture could take minutes. Python has no such limit.
pub(super) fn few_dots(area: View, browser: bool) -> Option<Vec<(usize, usize)>> {
    if browser {
        return Some(dots(area, true)).filter(|found| found.len() <= MOST_BOXES);
    }
    let Some(finder) = &*FINDER else { return Some(Vec::new()) };
    let mut found: Vec<_> = finder.at_most(area, MOST_BOXES)?.into_iter().map(|place| (place.left, place.top)).collect();
    found.sort_unstable();
    Some(found)
}

/// Whether one of the dots found is the one of the box whose white line begins at (x, y). Follows `_has_its_dot`.
pub fn has_its_dot(x: usize, y: usize, dots: &[(usize, usize)]) -> bool {
    dots.iter().any(|(dx, dy)| *dx == x + DOT_AT.0 && (y + DOT_AT.1).checked_sub(*dy).is_some_and(|below| LINE.contains(&below)))
}

/// The left edge and the white line's row of every equipment description, found by its own parts, not by its dot: the line of exactly `WIDTH` white
/// pixels, the jobs row above it and the first stat's mark below it, all of exact colours. Nothing is read from what this finds.
///
/// None when the search gives up: more than `MOST_PLACES` places left before the jobs row, or more than `MOST_BOXES` boxes found. No picture the game
/// draws comes near either, and one of those places could be the box under the pointer, so the caller must then read nothing.
///
/// The mark's colour is the rarest, so it is looked for first. Follows `_white_line_boxes`, whose steps are in another order.
pub fn white_line_boxes(pixels: View) -> Option<Vec<(usize, usize)>> {
    let (mut places, mark) = (Vec::new(), STATS + MARK_ROW);
    for line in JOBS_ABOVE..pixels.height().saturating_sub(mark) {
        let marks = pixels.row(line + mark);
        // Nearly every row has no such pixel, and that is told for all of its pixels at once.
        if !marks.iter().fold(false, |any, pixel| any | is_can(*pixel)) {
            continue;
        }
        let row = pixels.row(line);
        let mut whites = None;
        for (left, _) in marks.iter().skip(MARK.start).enumerate().take((pixels.width() + 1).saturating_sub(WIDTH)).filter(|(_, pixel)| is_can(**pixel)) {
            let is_white = |column: Option<usize>| column.and_then(|column| row.get(column)) == Some(&WHITE);
            if !is_white(Some(left)) || is_white(left.checked_sub(1)) || is_white(Some(left + WIDTH)) {
                continue;
            }
            // For each column, where the white pixels that reach it from the right end: so a picture full of white rows takes no longer.
            let ends = whites.get_or_insert_with(|| ends_of_white(row));
            let whole = ends.get(left) == Some(&(left + WIDTH));
            if whole && marks.get(left + MARK.start..left + MARK.end).is_some_and(|mark| mark.iter().all(|pixel| is_can(*pixel))) {
                places.push((left, line));
            }
        }
    }
    if places.len() > MOST_PLACES {
        return None;
    }
    places.retain(|(left, line)| {
        let jobs = pixels.cut(Area { top: line - JOBS_ABOVE, left: *left, height: JOBS_HEIGHT, width: WIDTH });
        JOBS.iter().map(|(_, columns)| across(jobs, columns.clone())).all(|job| has(job, &[CAN]) != has(job, &[CANNOT]))
    });
    (places.len() <= MOST_BOXES).then_some(places)
}

fn is_can([blue, green, red]: [u8; 3]) -> bool {
    let [b, g, r] = CAN;
    (blue == b) & (green == g) & (red == r)
}

/// For each column of a row, one past the last of the white pixels that begin there; the column itself where the pixel is not white.
fn ends_of_white(row: &[[u8; 3]]) -> Vec<usize> {
    let mut end = row.len();
    let mut ends: Vec<usize> = row
        .iter()
        .enumerate()
        .rev()
        .map(|(column, pixel)| {
            if *pixel != WHITE {
                end = column;
            }
            end
        })
        .collect();
    ends.reverse();
    ends
}
