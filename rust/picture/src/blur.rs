//! A picture blurred, as if seen through frosted glass.

use crate::Grid;

/// How much of each neighbour goes into a blurred pixel, from the pixel itself outwards. OpenCV takes about 4 times `sigma` pixels on each side
/// for pictures of 32-bit numbers.
fn shares(sigma: f64) -> Vec<f32> {
    let size = ((sigma * 8.0 + 1.0).round_ties_even() as usize) | 1;
    let bell: Vec<f64> = (0..=size / 2).map(|off| (-0.5 / (sigma * sigma) * (off * off) as f64).exp()).collect();
    let sum = 2.0 * bell.iter().skip(1).rev().sum::<f64>() + 1.0;
    bell.iter().map(|share| (share * (1.0 / sum)) as f32).collect()
}

/// The place that a place outside is mirrored to, without repeating the pixel at the edge.
fn mirrored(at: isize, length: usize) -> usize {
    if length < 2 {
        return 0;
    }
    let round = 2 * (length - 1);
    let at = at.rem_euclid(round as isize) as usize;
    at.min(round - at)
}

/// `into` plus `share` times `more`, value by value.
fn add<const N: usize>(into: &mut [f32; N], more: [f32; N], share: f32) {
    into.iter_mut().zip(more).for_each(|(into, more)| *into += share * more);
}

/// Two pixels added.
fn together<const N: usize>(mut one: [f32; N], other: [f32; N]) -> [f32; N] {
    one.iter_mut().zip(other).for_each(|(one, other)| *one += other);
    one
}

/// `cv2.GaussianBlur(picture, (0, 0), sigma)` for 32-bit numbers: each pixel becomes a mean of those around it, where nearer ones count more.
///
/// First along the rows, then along the columns, each sum in the order in which OpenCV adds: along a row from left to right, but from the middle
/// outwards for 5 pixels or fewer, and along a column always from the middle outwards.
///
/// These are the bits that OpenCV gives in a browser. On a computer it multiplies and adds in one step, with one rounding in place of two, so the
/// last digits differ there, and between a Mac and a PC too.
pub fn blurred<const N: usize>(picture: &Grid<[f32; N]>, sigma: f64) -> Grid<[f32; N]> {
    let shares = shares(sigma);
    let reach = shares.len().saturating_sub(1);
    let (height, width) = (picture.height(), picture.width());
    let mut along = Grid::filled(height, width, [0.0; N]);
    for row in 0..height {
        let from = picture.row(row);
        // The row with what is mirrored on both ends, so that every pixel has all its neighbours.
        let longer: Vec<[f32; N]> = (0..width + 2 * reach).map(|at| from.get(mirrored(at as isize - reach as isize, width)).copied().unwrap_or([0.0; N])).collect();
        for (into, around) in along.row_mut(row).iter_mut().zip(longer.windows(2 * reach + 1)) {
            if reach > 2 {
                let left_to_right = shares.iter().skip(1).rev().chain(&shares);
                around.iter().zip(left_to_right).for_each(|(&pixel, &share)| add(into, pixel, share));
            } else {
                from_the_middle(into, &shares, |off, sign| around.get(reach.wrapping_add_signed(off as isize * sign)).copied().unwrap_or([0.0; N]));
            }
        }
    }
    let mut found = Grid::filled(height, width, [0.0; N]);
    for row in 0..height {
        for (off, &share) in shares.iter().enumerate() {
            let above = along.row(mirrored(row as isize - off as isize, height));
            let below = along.row(mirrored((row + off) as isize, height));
            for ((into, &above), &below) in found.row_mut(row).iter_mut().zip(above).zip(below) {
                add(into, if off == 0 { above } else { together(above, below) }, share);
            }
        }
    }
    found
}

/// Adds the pixel in the middle, then the pairs around it. `at` gives the pixel so many places off, to the left (-1) or right (1).
fn from_the_middle<const N: usize>(into: &mut [f32; N], shares: &[f32], at: impl Fn(usize, isize) -> [f32; N]) {
    for (off, &share) in shares.iter().enumerate() {
        add(into, if off == 0 { at(0, 1) } else { together(at(off, -1), at(off, 1)) }, share);
    }
}
