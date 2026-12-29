//! Finding a small picture that the game always draws with the same pixels, wherever it is. Python: `leafpeek/engine/find.py`.
//!
//! Python also keeps the last picture searched in other forms, to save time (`_packed`, `fitting`). No answer depends on that, and here nothing is
//! kept: a `Finder` never changes.

use std::collections::BTreeMap;

use crate::colours::alike;
use crate::{Area, Mask, Pixels, View};

/// How far each of the few pixels tested first may be off in blue, green and red, in the search for something near.
pub const ROUGH: [u8; 3] = [40; 3];

/// With more places than this left after those pixels, the picture is full of the colours looked for, and is taken to have nothing to find.
pub const MOST: usize = 2000;

/// So many places of a row are tested at once.
const PIECE: usize = 32;
/// The values of so many pixels: blue, green and red of each.
const VALUES: usize = 3 * PIECE;

/// Where a small picture lies in a larger one: its left column and top row. In a list of places, or of two that fit equally well, the one more to the
/// left is the smaller, as with Python's pairs.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Place {
    pub left: usize,
    pub top: usize,
}

/// A pixel of the small picture that is tested before the others.
#[derive(Debug, Clone, Copy)]
struct Point {
    row: usize,
    column: usize,
    colour: [u8; 3],
}

/// Searches for one small picture.
#[derive(Debug, Clone)]
pub struct Finder {
    picture: Pixels,
    /// For each of its pixels, row by row, whether it counts.
    counts: Vec<bool>,
    /// How many of them do.
    counted: usize,
    /// A few pixels of different colours, which rule out nearly every place.
    points: Vec<Point>,
}

impl Finder {
    /// `only` says which of the picture's pixels count, where the others show what is behind it. None when it has another size, or when none of the few
    /// pixels to be tested first counts.
    pub fn new(picture: Pixels, only: Option<&Mask>) -> Option<Self> {
        let (height, width) = (picture.height(), picture.width());
        let pixels: Vec<[u8; 3]> = picture.view().rows().flatten().copied().collect();
        let counts = match only {
            Some(only) if (only.height(), only.width()) != (height, width) => return None,
            Some(only) => only.view().rows().flatten().map(|[pixel]| *pixel != 0).collect(),
            None => vec![true; pixels.len()],
        };
        // For each colour, how often it is there and where first. The rarest colours come first, and of equally rare ones the one with the smallest
        // number, in which red weighs most and blue least.
        let mut colours: BTreeMap<[u8; 3], (usize, usize)> = BTreeMap::new();
        for (n, &[blue, green, red]) in pixels.iter().enumerate() {
            colours.entry([red, green, blue]).or_insert((0, n)).0 += 1;
        }
        let mut colours: Vec<(usize, usize)> = colours.into_values().collect();
        colours.sort_by_key(|&(times, _)| times);
        let rarest = colours.into_iter().take(4).map(|(_, first)| first);
        let spread = (0..5).map(|n| n * pixels.len().saturating_sub(1) / 4);
        let mut chosen: Vec<usize> = Vec::new();
        for n in rarest.chain(spread) {
            if counts.get(n) == Some(&true) && !chosen.contains(&n) {
                chosen.push(n);
            }
        }
        // The first two differ, if any do, so that an area of one colour is ruled out at once.
        let start = *chosen.first()?;
        chosen.sort_by_key(|&n| n != start && pixels.get(n) == pixels.get(start));
        let points = chosen.iter().filter_map(|&n| Some(Point { row: n / width, column: n % width, colour: *pixels.get(n)? })).collect();
        let counted = counts.iter().filter(|&&counts| counts).count();
        Some(Self { picture, counts, counted, points })
    }

    /// Every place where the picture appears exactly, from top to bottom and in a row from left to right. Python: `Finder.places`.
    ///
    /// Python misses places where there are exactly four to try, one below the other: OpenCV then takes the number that it compares with for four
    /// numbers, one for each place. No picture of the game is so little larger than what is looked for, and that fault is not repeated here.
    pub fn places(&self, pixels: View<'_>) -> Vec<Place> {
        self.at_most(pixels, usize::MAX).unwrap_or_default()
    }

    /// `places`, or None as soon as there are more than `most`: a picture can be full of what is looked for.
    pub fn at_most(&self, pixels: View<'_>, most: usize) -> Option<Vec<Place>> {
        let mut places = Vec::new();
        let Some((rows, columns)) = self.room(pixels) else { return Some(places) };
        let Some(first) = self.points.first() else { return Some(places) };
        // Two values of each of the first two pixels rule out nearly every piece of a row
        let second = self.points.get(1).unwrap_or(first);
        let tested = [(first, 0), (first, 2), (second, 1), (second, 2)];
        let wanted = tested.map(|(point, value)| point.colour.get(value).copied().unwrap_or_default());
        for top in 0..rows {
            // Each begins with its value for the first place of the row. All have one length and end with that for the last place
            let seen = tested.map(|(point, value)| {
                let row = pixels.row(top + point.row).get(point.column..point.column + columns).unwrap_or(&[]).as_flattened();
                row.get(value..(value + row.len()).saturating_sub(2)).unwrap_or(&[]).as_chunks::<VALUES>()
            });
            let [(a, a_rest), (b, b_rest), (c, c_rest), (d, d_rest)] = seen;
            let whole = a.iter().zip(b).zip(c).zip(d).map(|(((a, b), c), d)| can_fit([a, b, c, d], wanted));
            for (n, _) in whole.chain([can_fit([a_rest, b_rest, c_rest, d_rest], wanted)]).enumerate().filter(|(_, can)| *can) {
                for left in n * PIECE..columns.min((n + 1) * PIECE) {
                    let place = Place { left, top };
                    if self.points.iter().all(|point| pixels.row(top + point.row).get(left + point.column) == Some(&point.colour)) && self.off(pixels, place).all(|off| off == 0) {
                        if places.len() == most {
                            return None;
                        }
                        places.push(place);
                    }
                }
            }
        }
        Some(places)
    }

    /// The one place where the picture appears nearly, or None. This is for a browser's pictures, whose colours are near the game's but never exact.
    /// Near means a mean squared difference for each value under `limit`. A few pixels are tested first, each of which may be up to `rough` off in
    /// blue, green and red. Python: `Finder.near`.
    pub fn near(&self, pixels: View<'_>, limit: f64, rough: [u8; 3]) -> Option<Place> {
        self.nearest(pixels, limit, rough).unwrap_or_default()
    }

    /// `places`, and where it finds none, `near`. Python: `Finder.places_or_near`.
    pub fn places_or_near(&self, pixels: View<'_>, limit: f64, rough: [u8; 3]) -> Vec<Place> {
        let near = self.nearest(pixels, limit, rough);
        // An exact place is near too, so where nothing is near the exact search is left out. Under a limit of 0 not even an exact place is near.
        if near == Some(None) && limit > 0.0 {
            return Vec::new();
        }
        let places = self.places(pixels);
        if places.is_empty() { near.flatten().into_iter().collect() } else { places }
    }

    /// `near`; the outer None says that it gave up, since too many places were left.
    fn nearest(&self, pixels: View<'_>, limit: f64, rough: [u8; 3]) -> Option<Option<Place>> {
        let values = (self.counted * 3) as f64;
        // The best place so far, by its sum of squared differences: a smaller sum is a smaller score.
        let mut best: Option<(u64, Place)> = None;
        for place in self.gathered(pixels, rough)? {
            // The sum only grows, so a place is left as soon as it is worse than the best one, or not near.
            let most = best.map_or(u64::MAX, |(sum, _)| sum);
            let mut sum = 0;
            let near = self.off(pixels, place).all(|off| {
                sum += off;
                sum <= most && sum as f64 / values < limit
            });
            if near && best.is_none_or(|known| (sum, place) < known) {
                best = Some((sum, place));
            }
        }
        Some(best.map(|(_, place)| place))
    }

    /// In how many rows and columns of these pixels the picture can begin; None when it is larger than they are.
    fn room(&self, pixels: View<'_>) -> Option<(usize, usize)> {
        Some(((pixels.height() + 1).checked_sub(self.picture.height())?, (pixels.width() + 1).checked_sub(self.picture.width())?))
    }

    /// The places where each of the first pixels is at most `rough` off, or None as soon as there are more than `MOST`.
    fn gathered(&self, pixels: View<'_>, rough: [u8; 3]) -> Option<Vec<Place>> {
        let mut places = Vec::new();
        let Some((rows, columns)) = self.room(pixels) else { return Some(places) };
        let Some((first, others)) = self.points.split_first() else { return Some(places) };
        for top in 0..rows {
            let row = pixels.row(top + first.row).get(first.column..first.column + columns).unwrap_or(&[]);
            for (n, piece) in row.chunks(PIECE).enumerate() {
                // Nearly every piece of a row has no fitting pixel, and that is told for all of its pixels at once.
                if !piece.iter().fold(false, |any, &seen| any | alike(first.colour, seen, rough)) {
                    continue;
                }
                for left in piece.iter().enumerate().filter(|&(_, &seen)| alike(first.colour, seen, rough)).map(|(column, _)| n * PIECE + column) {
                    let fits = |point: &Point| pixels.row(top + point.row).get(left + point.column).is_some_and(|&seen| alike(point.colour, seen, rough));
                    if others.iter().all(fits) {
                        if places.len() == MOST {
                            return None;
                        }
                        places.push(Place { left, top });
                    }
                }
            }
        }
        Some(places)
    }

    /// For each row of the picture laid at this place, the sum of its squared differences over the pixels that count.
    fn off<'a>(&'a self, pixels: View<'a>, place: Place) -> impl Iterator<Item = u64> + 'a {
        let (height, width) = (self.picture.height(), self.picture.width());
        let there = pixels.cut(Area { top: place.top, left: place.left, height, width });
        self.picture.view().rows().zip(there.rows()).zip(self.counts.chunks(width.max(1))).map(|((own, seen), counts)| {
            let squared = |(a, b): (&u8, &u8)| u64::from(a.abs_diff(*b)).pow(2);
            own.iter().zip(seen).zip(counts).filter(|(_, counts)| **counts).map(|((own, seen), _)| own.iter().zip(seen).map(squared).sum::<u64>()).sum()
        })
    }
}

/// Whether one of these places can be the picture's: false only where at none of them all four values are the wanted ones.
///
/// All values are looked at, also those that begin at a pixel's green or red and so belong to no place. They can only make it true without need. Sorting
/// them out first would take longer, above all in WebAssembly and on Intel's processors, which have no instruction for that.
#[inline(always)]
fn can_fit([a, b, c, d]: [&[u8]; 4], wanted: [u8; 4]) -> bool {
    let [for_a, for_b, for_c, for_d] = wanted;
    // 0 where all four are right. The smallest of all is found without a branch, so the compiler works on many at once
    let least = a.iter().zip(b).zip(c).zip(d).fold(u8::MAX, |least, (((a, b), c), d)| least.min((a ^ for_a) | (b ^ for_b) | (c ^ for_c) | (d ^ for_d)));
    least == 0
}

#[cfg(test)]
mod tests {
    use super::*;

    const SMALL: [[u8; 3]; 6] = [[200, 10, 60], [20, 130, 240], [90, 200, 10], [250, 250, 30], [5, 60, 120], [170, 90, 180]];

    fn small() -> Pixels {
        Pixels::by_rows(2, 3, |row, into| into.iter_mut().zip(SMALL.iter().skip(3 * row)).for_each(|(made, pixel)| *made = *pixel))
    }

    /// A grey picture with the small one at these places, each of its values so much larger.
    fn scene(places: &[(usize, usize, u8)]) -> Pixels {
        Pixels::by_rows(30, 40, |row, into| {
            into.fill([90; 3]);
            for &(left, top, more) in places {
                let inside = into.iter_mut().skip(left).take(3).enumerate().filter(|_| (top..top + 2).contains(&row));
                inside.for_each(|(column, made)| *made = SMALL.get(3 * (row - top) + column).map_or([0; 3], |pixel| pixel.map(|value| value + more)));
            }
        })
    }

    fn at(places: &[(usize, usize)]) -> Vec<Place> {
        places.iter().map(|&(left, top)| Place { left, top }).collect()
    }

    #[test]
    fn every_exact_place_is_found_row_by_row_also_at_the_edges() {
        let finder = Finder::new(small(), None);
        let places = |scene: Pixels| finder.as_ref().map(|finder| finder.places(scene.view()));
        assert_eq!(places(scene(&[(37, 28, 0), (0, 0, 0), (20, 9, 0), (4, 9, 0), (12, 12, 1)])), Some(at(&[(0, 0), (4, 9), (20, 9), (37, 28)])));
        assert_eq!(places(Pixels::by_rows(1, 40, |_, _| ())), Some(vec![]));
    }

    #[test]
    fn the_nearest_place_is_found_and_of_two_the_one_more_to_the_left() {
        let finder = Finder::new(small(), None);
        let near = |scene: Pixels, limit| finder.as_ref().and_then(|finder| finder.near(scene.view(), limit, ROUGH));
        assert_eq!(near(scene(&[(20, 2, 3), (6, 20, 3), (30, 25, 4)]), 400.0), Some(Place { left: 6, top: 20 }));
        // Each value is 3 off, so the mean square is 9: a limit is not reached by what equals it.
        assert_eq!((near(scene(&[(20, 2, 3)]), 9.0), near(scene(&[(20, 2, 3)]), 9.1)), (None, Some(Place { left: 20, top: 2 })));
    }

    #[test]
    fn exact_places_go_before_near_ones() {
        let finder = Finder::new(small(), None);
        let both = |scene: Pixels, limit| finder.as_ref().map(|finder| finder.places_or_near(scene.view(), limit, ROUGH));
        assert_eq!(both(scene(&[(20, 2, 0), (6, 20, 0), (1, 1, 2)]), 400.0), Some(at(&[(20, 2), (6, 20)])));
        assert_eq!(both(scene(&[(1, 1, 2)]), 400.0), Some(at(&[(1, 1)])));
        assert_eq!(both(scene(&[(20, 2, 0)]), 0.0), Some(at(&[(20, 2)])));
        assert_eq!(both(scene(&[]), 400.0), Some(vec![]));
    }

    #[test]
    fn a_picture_full_of_the_colour_looked_for_has_nothing_near_but_every_exact_place() {
        let plain = |height, width| Pixels::by_rows(height, width, |_, into| into.fill([90; 3]));
        let (finder, full) = (Finder::new(plain(2, 2), None), plain(60, 60));
        assert_eq!(finder.as_ref().and_then(|finder| finder.near(full.view(), 400.0, ROUGH)), None);
        assert_eq!(finder.map(|finder| finder.places_or_near(full.view(), 400.0, ROUGH).len()), Some(59 * 59));
    }

    #[test]
    fn more_exact_places_than_wanted_are_not_given() {
        let finder = Finder::new(small(), None);
        let of_three = |most| finder.as_ref().and_then(|finder| finder.at_most(scene(&[(0, 0, 0), (20, 9, 0), (4, 9, 0), (12, 12, 1)]).view(), most));
        assert_eq!((of_three(3), of_three(2)), (Some(at(&[(0, 0), (4, 9), (20, 9)])), None));
    }

    #[test]
    fn pixels_that_do_not_count_may_be_anything() {
        let only = |counts: [u8; 6]| Mask::by_rows(2, 3, |row, into| into.iter_mut().zip(counts.iter().skip(3 * row)).for_each(|(made, counts)| *made = [*counts]));
        let first_hidden = Finder::new(small(), Some(&only([0, 255, 255, 255, 255, 255])));
        let mut other = SMALL;
        other[0] = [1, 2, 3];
        let scene = Pixels::by_rows(2, 3, |row, into| into.iter_mut().zip(other.iter().skip(3 * row)).for_each(|(made, pixel)| *made = *pixel));
        assert_eq!(first_hidden.map(|finder| finder.places(scene.view())), Some(at(&[(0, 0)])));
        assert_eq!(Finder::new(small(), None).map(|finder| finder.places(scene.view())), Some(vec![]));
        assert!(Finder::new(small(), Some(&only([0; 6]))).is_none());
    }
}
