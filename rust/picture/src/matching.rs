//! How well a small picture fits at each place of a larger one.

use crate::{Grid, View};

/// The best place of a small picture, and its score there, from -1 to 1.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Best {
    pub score: f32,
    pub row: usize,
    pub column: usize,
}

/// The score at each place where `small` lies wholly inside `large`: `cv2.matchTemplate(large, small, cv2.TM_CCOEFF_NORMED)`. 1 means the same picture,
/// but for how bright it is as a whole and how strong its contrasts are; 0 means nothing in common. Empty when it does not fit in.
///
/// OpenCV multiplies the pictures by way of a Fourier transform in 32 bits, which leaves small errors; here every sum is a whole number, and
/// only the last steps round. Where the score is high, the two differ by less than a millionth; over a place of nearly one colour, where the score is
/// near 0, by up to 0.0014.
pub fn matched(large: View<'_>, small: View<'_>) -> Grid<f32> {
    let (tall, wide) = (small.height(), small.width());
    if tall == 0 || wide == 0 || large.height() < tall || large.width() < wide {
        return Grid::filled(0, 0, 0.0);
    }
    let (height, width) = (large.height() - tall + 1, large.width() - wide + 1);
    let area = (tall * wide) as f64;
    let means = small.rows().flatten().fold([0_u64; 3], |sums, pixel| add(sums, pixel.map(u64::from))).map(|sum| sum as f64 / area);
    let squares: u64 = small.rows().flatten().flatten().map(|&value| u64::from(value).pow(2)).sum();
    let spread = squares as f64 / area - means.iter().map(|mean| mean * mean).sum::<f64>();
    if spread < f64::EPSILON {
        return Grid::filled(height, width, 1.0); // a small picture of one colour fits everywhere, says OpenCV
    }
    let strength = spread.sqrt() * area.sqrt();
    let small_flat: Vec<&[u8]> = small.rows().map(<[[u8; 3]]>::as_flattened).collect();
    let mut found = Grid::filled(height, width, 0.0);
    // Of each column, the sums over the rows that the small picture covers: its three colours, and the squares of all three.
    let mut columns = vec![([0_u32; 3], 0_u32); large.width()];
    for row in large.rows().take(tall - 1) {
        for (sums, pixel) in columns.iter_mut().zip(row) {
            *sums = (add(sums.0, pixel.map(u32::from)), sums.1 + of_squares(pixel));
        }
    }
    for top in 0..height {
        for (sums, pixel) in columns.iter_mut().zip(large.row(top + tall - 1)) {
            *sums = (add(sums.0, pixel.map(u32::from)), sums.1 + of_squares(pixel));
        }
        let rows: Vec<&[u8]> = (top..top + tall).map(|row| large.row(row).as_flattened()).collect();
        let (mut colours, mut squares) = ([0_u64; 3], 0_u64);
        for sums in columns.iter().take(wide - 1) {
            (colours, squares) = (add(colours, sums.0.map(u64::from)), squares + u64::from(sums.1));
        }
        for (left, ((score, leaving), entering)) in found.row_mut(top).iter_mut().zip(&columns).zip(columns.iter().skip(wide - 1)).enumerate() {
            (colours, squares) = (add(colours, entering.0.map(u64::from)), squares + u64::from(entering.1));
            let products: u64 = rows.iter().zip(&small_flat).map(|(row, small)| u64::from(product(row.get(3 * left..).unwrap_or(&[]), small))).sum();
            *score = scored(products as f64, colours.map(|sum| sum as f64), squares as f64, means, strength, area);
            for (sum, leaving) in colours.iter_mut().zip(leaving.0) {
                *sum -= u64::from(leaving);
            }
            squares -= u64::from(leaving.1);
        }
        for (sums, pixel) in columns.iter_mut().zip(large.row(top)) {
            for (sum, &value) in sums.0.iter_mut().zip(pixel) {
                *sum -= u32::from(value);
            }
            sums.1 -= of_squares(pixel);
        }
    }
    found
}

fn add<T: std::ops::AddAssign>(mut sums: [T; 3], more: [T; 3]) -> [T; 3] {
    for (sum, more) in sums.iter_mut().zip(more) {
        *sum += more;
    }
    sums
}

fn of_squares(pixel: &[u8; 3]) -> u32 {
    pixel.iter().map(|&value| u32::from(value).pow(2)).sum()
}

/// The sum of the products of two rows, value by value. A row of 22,000 pixels still fits into 32 bits.
fn product(one: &[u8], other: &[u8]) -> u32 {
    one.iter().zip(other).map(|(&a, &b)| u32::from(u16::from(a) * u16::from(b))).sum()
}

/// OpenCV's last steps from the sums to a score, in its order (`common_matchTemplate`).
fn scored(products: f64, colours: [f64; 3], squares: f64, means: [f64; 3], strength: f64, area: f64) -> f32 {
    let (mut together, mut plain) = (products, 0.0);
    for (sum, mean) in colours.iter().zip(means) {
        plain += sum * sum;
        together -= sum * mean;
    }
    let differs = (squares - plain * (1.0 / area)).max(0.0);
    // A place of nearly one colour has no contrast to compare.
    let most = if differs <= (10.0 * f64::from(f32::EPSILON) * squares).min(0.5) { 0.0 } else { differs.sqrt() * strength };
    if together.abs() < most {
        (together / most) as f32
    } else if together.abs() < most * 1.125 {
        if together > 0.0 { 1.0 } else { -1.0 }
    } else {
        0.0
    }
}

/// The best place, of equal ones the first, row by row: `cv2.minMaxLoc` of `matched`. None when the small picture does not fit in.
pub fn best_match(large: View<'_>, small: View<'_>) -> Option<Best> {
    let scores = matched(large, small);
    let at = crate::first_largest(scores.values())?;
    Some(Best { score: *scores.values().get(at)?, row: at / scores.width(), column: at % scores.width() })
}
