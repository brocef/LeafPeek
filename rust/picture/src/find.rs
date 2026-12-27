//! Finding a small picture that the game always draws with the same pixels, wherever it is. Python: `leafpeek/engine/find.py`.
//!
//! Python also keeps the last picture searched in other forms, to save time (`_packed`, `fitting`). No answer depends on that, and here nothing is
//! kept: a `Finder` never changes.

use std::collections::BTreeMap;

use crate::{Area, Mask, Pixels, View};

/// How far each of the few pixels tested first may be off in blue, green and red, in the search for something near.
pub const ROUGH: [u8; 3] = [40; 3];

/// With more places than this left after those pixels, the picture is full of the colours looked for, and is taken to have nothing to find.
const MOST: usize = 2000;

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
    pub fn places(&self, pixels: View<'_>) -> Vec<Place> {
        let mut places = self.candidates(pixels, [0; 3], usize::MAX).unwrap_or_default();
        places.retain(|&place| self.off(pixels, place).all(|off| off == 0));
        places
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
        for place in self.candidates(pixels, rough, MOST)? {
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

    /// The places where each of the first pixels is at most `rough` off, or None when there are more than `most`.
    fn candidates(&self, pixels: View<'_>, rough: [u8; 3], most: usize) -> Option<Vec<Place>> {
        let mut places = Vec::new();
        let (Some(rows), Some(columns)) = ((pixels.height() + 1).checked_sub(self.picture.height()), (pixels.width() + 1).checked_sub(self.picture.width())) else {
            return Some(places);
        };
        let Some((first, others)) = self.points.split_first() else { return Some(places) };
        let fits = |point: &Point, seen: &[u8; 3]| point.colour.iter().zip(seen).zip(rough).all(|((a, b), rough)| a.abs_diff(*b) <= rough);
        for top in 0..rows {
            let row = pixels.row(top + first.row).iter().skip(first.column).take(columns);
            for (left, _) in row.enumerate().filter(|(_, seen)| fits(first, seen)) {
                if others.iter().all(|point| pixels.row(top + point.row).get(left + point.column).is_some_and(|seen| fits(point, seen))) {
                    if places.len() == most {
                        return None;
                    }
                    places.push(Place { left, top });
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
