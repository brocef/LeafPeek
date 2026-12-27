//! A picture blurred, as if seen through frosted glass.

use crate::Grid;

/// How much of each neighbour goes into a blurred pixel, from the pixel itself outwards. OpenCV takes 4 times `sigma` pixels on each side for
/// pictures of 32-bit numbers.
fn shares(sigma: f64) -> Vec<f32> {
    let size = ((sigma * 8.0 + 1.0).round_ties_even() as usize) | 1;
    let bell: Vec<f64> = (0..=size / 2).map(|off| (-0.5 / (sigma * sigma) * (off * off) as f64).exp()).collect();
    let sum: f64 = bell.iter().enumerate().map(|(off, share)| if off == 0 { *share } else { 2.0 * share }).sum();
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

/// `cv2.GaussianBlur(picture, (0, 0), sigma)` for 32-bit numbers: each pixel becomes a mean of those around it, where nearer ones count more.
/// First along the rows, then along the columns.
pub fn blurred<const N: usize>(picture: &Grid<[f32; N]>, sigma: f64) -> Grid<[f32; N]> {
    let shares = shares(sigma);
    let (height, width) = (picture.height(), picture.width());
    let one = |of: &dyn Fn(usize) -> [f32; N], at: usize, length: usize| {
        let mut sum = [0.0_f32; N];
        for (off, share) in shares.iter().enumerate() {
            let (before, after) = (of(mirrored(at as isize - off as isize, length)), of(mirrored((at + off) as isize, length)));
            for ((sum, before), after) in sum.iter_mut().zip(before).zip(after) {
                *sum += share * if off == 0 { before } else { before + after };
            }
        }
        sum
    };
    let along = Grid::made(height, width, |row, column| one(&|at| picture.at(row, at).unwrap_or([0.0; N]), column, width));
    Grid::made(height, width, |row, column| one(&|at| along.at(at, column).unwrap_or([0.0; N]), row, height))
}
