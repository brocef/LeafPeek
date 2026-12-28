//! How well a small picture fits at each place of a larger one.

use crate::{Grid, View};

/// The best place of a small picture, and its score there, from -1 to 1.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Best {
    pub score: f32,
    pub row: usize,
    pub column: usize,
}

/// Of some pixels: the sums of blue, of green and of red, and the sum of the squares of all three.
type Sums<T> = [T; 4];

fn sums_of(pixel: &[u8; 3]) -> Sums<u32> {
    let [blue, green, red] = pixel.map(u32::from);
    [blue, green, red, blue * blue + green * green + red * red]
}

/// The sum of the products of two rows, value by value. A row of 22,000 pixels still fits into 32 bits.
fn product(one: &[u8], other: &[u8]) -> u32 {
    one.iter().zip(other).map(|(&a, &b)| u32::from(u16::from(a) * u16::from(b))).sum()
}

/// What is worked out once about the picture that is looked for.
struct Small<'a> {
    rows: Vec<&'a [u8]>,
    tall: usize,
    wide: usize,
    pixels: f64,
    /// The means of blue, green and red.
    means: [f64; 3],
    /// How far its values are from those means: the root of the sum of the squared distances.
    strength: f64,
}

impl<'a> Small<'a> {
    fn new(picture: View<'a>) -> Self {
        let pixels = (picture.height() * picture.width()) as f64;
        let mut sums: Sums<u64> = [0; 4];
        for pixel in picture.rows().flatten() {
            sums.iter_mut().zip(sums_of(pixel)).for_each(|(sum, more)| *sum += u64::from(more));
        }
        let [blue, green, red, squares] = sums.map(|sum| sum as f64);
        let means = [blue, green, red].map(|sum| sum / pixels);
        let spread = squares / pixels - means.iter().map(|mean| mean * mean).sum::<f64>();
        // OpenCV takes a picture whose spread is nearer to 0 than this for one of a single colour.
        let strength = if spread < f64::EPSILON { 0.0 } else { spread.sqrt() * pixels.sqrt() };
        Self { rows: picture.rows().map(<[[u8; 3]]>::as_flattened).collect(), tall: picture.height(), wide: picture.width(), pixels, means, strength }
    }

    /// The most that the products of both pictures can come to at a place, once their means are taken off: the score is the share of it that is
    /// reached. 0 for a place of nearly one colour, which has no contrast to compare.
    fn most(&self, place: Sums<u64>) -> f64 {
        let [colours @ .., squares] = place.map(|sum| sum as f64);
        let plain: f64 = colours.iter().map(|sum| sum * sum).sum();
        let differs = (squares - plain * (1.0 / self.pixels)).max(0.0);
        if differs <= (10.0 * f64::from(f32::EPSILON) * squares).min(0.5) { 0.0 } else { differs.sqrt() * self.strength }
    }

    /// The score at a place, whose rows from its left edge on are given: OpenCV's last steps, in its order (`common_matchTemplate`).
    fn score<'b>(&self, rows: impl Iterator<Item = &'b [u8]>, place: Sums<u64>) -> f32 {
        let products: u64 = rows.zip(&self.rows).map(|(row, small)| u64::from(product(row, small))).sum();
        let together = place.iter().zip(self.means).fold(products as f64, |together, (&sum, mean)| together - sum as f64 * mean);
        let most = self.most(place);
        if together.abs() < most {
            (together / most) as f32
        } else if together.abs() < most * 1.125 {
            if together > 0.0 { 1.0 } else { -1.0 }
        } else {
            0.0
        }
    }

    /// Its rows, those first whose values are farthest from the means.
    fn by_contrast(&self) -> Vec<Row<'a>> {
        let mut rows: Vec<(f64, Row<'a>)> = vec![];
        for (number, values) in self.rows.iter().enumerate() {
            let (mut sums, mut apart) = ([0.0; 3], 0.0);
            for pixel in values.as_chunks::<3>().0 {
                for ((sum, &value), mean) in sums.iter_mut().zip(pixel).zip(self.means) {
                    *sum += f64::from(value);
                    apart += (f64::from(value) - mean).powi(2);
                }
            }
            rows.push((apart, Row { number, values, sums, left: 0.0 }));
        }
        rows.sort_by(|(one, _), (other, _)| other.total_cmp(one));
        let mut left = 0.0;
        for (apart, row) in rows.iter_mut().rev() {
            row.left = f64::sqrt(left);
            left += *apart;
        }
        rows.into_iter().map(|(_, row)| row).collect()
    }
}

/// One row of the picture that is looked for.
struct Row<'a> {
    number: usize,
    values: &'a [u8],
    /// The sums of blue, green and red.
    sums: [f64; 3],
    /// How far the values of all rows that come after this one are from the means, as `Small::strength` tells it for the whole.
    left: f64,
}

/// The sums of every place of a small picture in a larger one, one row of places after the other.
struct Places<'a> {
    large: View<'a>,
    tall: usize,
    /// For each row of the large picture and each place in it, the sums over the pixels that the small picture's width covers.
    along: Grid<Sums<u32>>,
    height: usize,
}

impl<'a> Places<'a> {
    /// None when the small picture does not fit in, or has no pixel.
    fn new(large: View<'a>, tall: usize, wide: usize) -> Option<Self> {
        if tall == 0 || wide == 0 {
            return None;
        }
        let (height, width) = ((large.height() + 1).checked_sub(tall)?, (large.width() + 1).checked_sub(wide)?);
        if height == 0 || width == 0 {
            return None;
        }
        let mut along = Grid::filled(large.height(), width, [0; 4]);
        for row in 0..large.height() {
            let pixels = large.row(row);
            let mut sums = [0_u32; 4];
            for pixel in pixels.iter().take(wide - 1) {
                sums.iter_mut().zip(sums_of(pixel)).for_each(|(sum, more)| *sum += more);
            }
            for ((into, entering), leaving) in along.row_mut(row).iter_mut().zip(pixels.iter().skip(wide - 1)).zip(pixels) {
                sums.iter_mut().zip(sums_of(entering)).for_each(|(sum, more)| *sum += more);
                *into = sums;
                sums.iter_mut().zip(sums_of(leaving)).for_each(|(sum, less)| *sum -= less);
            }
        }
        Some(Self { large, tall, along, height })
    }

    /// Calls `seen` with each place's row and column and its sums, row by row.
    fn each(&self, mut seen: impl FnMut(usize, usize, Sums<u64>)) {
        let mut sums = vec![[0_u64; 4]; self.along.width()];
        let change = |sums: &mut [Sums<u64>], row: usize, by: fn(u64, u64) -> u64| {
            sums.as_flattened_mut().iter_mut().zip(self.along.row(row).as_flattened()).for_each(|(sum, one)| *sum = by(*sum, u64::from(*one)));
        };
        for row in 0..self.tall - 1 {
            change(&mut sums, row, |sum, more| sum + more);
        }
        for top in 0..self.height {
            change(&mut sums, top + self.tall - 1, |sum, more| sum + more);
            sums.iter().enumerate().for_each(|(left, sums)| seen(top, left, *sums));
            change(&mut sums, top, |sum, less| sum - less);
        }
    }

    /// One row of the large picture, from this column on.
    fn row_from(&self, row: usize, left: usize) -> &'a [u8] {
        self.large.row(row).as_flattened().get(3 * left..).unwrap_or(&[])
    }
}

/// The score at each place where `small` lies wholly inside `large`: `cv2.matchTemplate(large, small, cv2.TM_CCOEFF_NORMED)`. 1 means the same picture,
/// but for how bright it is as a whole and how strong its contrasts are; 0 means nothing in common. Empty when it does not fit in.
///
/// OpenCV multiplies the pictures by way of a Fourier transform in 32 bits, which leaves small errors; here every sum is a whole number, and only the
/// last steps round. So this is the nearer one to the true score, by less than 0.00000003. OpenCV is off by less than a millionth where the score is
/// high, and by up to 0.0014 over a place of nearly one colour.
pub fn matched(large: View<'_>, small: View<'_>) -> Grid<f32> {
    let small = Small::new(small);
    let Some(places) = Places::new(large, small.tall, small.wide) else { return Grid::filled(0, 0, 0.0) };
    if small.strength == 0.0 {
        return Grid::filled(places.height, places.along.width(), 1.0); // a small picture of one colour fits everywhere, says OpenCV
    }
    let mut found = Grid::filled(places.height, places.along.width(), 0.0);
    places.each(|top, left, sums| {
        if let Some(score) = found.row_mut(top).get_mut(left) {
            *score = small.score((top..top + small.tall).map(|row| places.row_from(row, left)), sums);
        }
    });
    found
}

/// The best place, of equal ones the first, row by row: `cv2.minMaxLoc` of `matched`. None when the small picture does not fit in.
pub fn best_match(large: View<'_>, small: View<'_>) -> Option<Best> {
    let scores = matched(large, small);
    let at = crate::first_largest(scores.values())?;
    Some(Best { score: *scores.values().get(at)?, row: at / scores.width(), column: at % scores.width() })
}

/// How much a score may be off by rounding, with much to spare, when `best_match_from` gives up a place.
const ROUNDING: f64 = 1e-6;

/// `best_match` when its score is at least `least`, which is above 0, and None otherwise. It is much quicker: a place is given up after a few rows,
/// as soon as the rows left cannot lift it to `least`, or to the best score so far.
///
/// What they can add at most is known without looking at them (the Cauchy-Schwarz inequality): the product of how far their values are from the
/// means, in the one picture and in the other. The rows in which the small picture varies most come first, so little is left soon.
pub fn best_match_from(large: View<'_>, picture: View<'_>, least: f32) -> Option<Best> {
    let small = Small::new(picture);
    if small.strength == 0.0 || least <= 0.0 {
        return best_match(large, picture).filter(|best| best.score >= least);
    }
    let places = Places::new(large, small.tall, small.wide)?;
    let rows = small.by_contrast();
    let wide = small.wide as f64;
    let mut best: Option<Best> = None;
    places.each(|top, left, sums| {
        let [colours @ .., squares] = sums.map(|sum| sum as f64);
        let means = colours.map(|sum| sum / small.pixels);
        let differs = squares - colours.iter().zip(means).map(|(sum, mean)| sum * mean).sum::<f64>();
        let most = small.most(sums);
        if most == 0.0 {
            return; // its score is 0
        }
        let needed = (f64::from(best.map_or(least, |best| best.score)) - ROUNDING) * most;
        // Of the rows seen: what they add to the score, and how far the place's values are from its means there, squared.
        let (mut together, mut seen) = (0.0, 0.0);
        for row in &rows {
            let Some(&along) = places.along.row(top + row.number).get(left) else { return };
            let [in_row @ .., row_squares] = along.map(f64::from);
            together += f64::from(product(places.row_from(top + row.number, left), row.values));
            seen += row_squares;
            for (((sum, mean), small_sum), small_mean) in in_row.iter().zip(means).zip(row.sums).zip(small.means) {
                together += wide * mean * small_mean - mean * small_sum - small_mean * sum;
                seen += wide * mean * mean - 2.0 * mean * sum;
            }
            if together + (differs - seen).max(0.0).sqrt() * row.left < needed {
                return;
            }
        }
        let score = small.score((top..top + small.tall).map(|row| places.row_from(row, left)), sums);
        if score >= least && best.is_none_or(|best| score > best.score) {
            best = Some(Best { score, row: top, column: left });
        }
    });
    best
}
