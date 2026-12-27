//! Pictures made smaller or larger, with the answers that OpenCV gives.

use crate::{Grid, Pixels, View};

/// Each 2 x 2 block averaged into one pixel, a half rounded up, as `cv2.resize(…, interpolation=cv2.INTER_AREA)` halves a picture
/// (`_halved` in `engine/analysis.py`). A last odd row or column is left out. For blocks that start elsewhere, cut the picture first.
pub fn halved<const N: usize>(picture: View<'_, N>) -> Pixels<N> {
    let (height, width) = (picture.height() / 2, picture.width() / 2);
    // First the two rows added, then the neighbours in them: the compiler turns both loops into ones that take many values at once.
    let mut sums = vec![[0_u16; N]; 2 * width];
    Pixels::by_rows(height, width, |row, into| {
        for ((sum, above), below) in sums.as_flattened_mut().iter_mut().zip(picture.row(2 * row).as_flattened()).zip(picture.row(2 * row + 1).as_flattened()) {
            *sum = u16::from(*above) + u16::from(*below);
        }
        for (into, [left, right]) in into.iter_mut().zip(sums.as_chunks::<2>().0) {
            for ((into, left), right) in into.iter_mut().zip(left).zip(right) {
                *into = ((left + right + 2) >> 2) as u8;
            }
        }
    })
}

/// Every other pixel of every other row, from the first on: `pixels[::2, ::2]`, and `_every_other` in `engine/analysis.py`. An odd last row
/// or column belongs to it.
pub fn every_other<const N: usize>(picture: View<'_, N>) -> Pixels<N> {
    let (height, width) = (picture.height().div_ceil(2), picture.width().div_ceil(2));
    Pixels::by_rows(height, width, |row, into| {
        into.iter_mut().zip(picture.row(2 * row).iter().step_by(2)).for_each(|(into, pixel)| *into = *pixel);
    })
}

/// Where a pixel of the new size takes its value from: the first of two neighbours in the old one, and the second one's share.
/// OpenCV works the share out in 32 bits, and so it is here.
fn sources(old: usize, new: usize) -> impl Iterator<Item = (isize, f32)> {
    let step = 1.0 / (new as f64 / old as f64);
    (0..new).map(move |at| {
        let place = ((at as f64 + 0.5) * step - 0.5) as f32;
        (place.floor() as isize, place - place.floor())
    })
}

/// `sources` along a row, where a pixel beyond the first or last one takes that one alone.
fn across(old: usize, new: usize) -> Vec<(usize, usize, f32)> {
    let last = old.saturating_sub(1);
    sources(old, new)
        .map(|(first, share)| match usize::try_from(first) {
            Err(_) => (0, 0, 0.0),
            Ok(first) if first >= last => (last, last, 0.0),
            Ok(first) => (first, first + 1, share),
        })
        .collect()
}

/// A picture of another size, each pixel blended from the four nearest ones: `cv2.resize(…, interpolation=cv2.INTER_LINEAR)` for bytes.
///
/// OpenCV does it in whole numbers. The shares are 2,048ths. A row is first blended from left to right without rounding; then two rows are
/// blended, where 4 bits are dropped before the product and 16 after it, and only the last 2 are rounded. Exactly half the size is a case
/// of its own, in OpenCV too: `halved`.
///
/// That is the rule of OpenCV's own code, which runs in a browser. On a Mac, OpenCV hands this work to another library, which rounds after each of
/// the two steps, so about one value in fourteen is 1 more or less there.
pub fn resized<const N: usize>(picture: View<'_, N>, height: usize, width: usize) -> Pixels<N> {
    if picture.height() == 0 || picture.width() == 0 || height == 0 || width == 0 {
        return Pixels::default();
    }
    if picture.height() == 2 * height && picture.width() == 2 * width {
        return halved(picture);
    }
    let in_2048ths = |share: f32| ((1.0 - share) * 2048.0).round_ties_even() as i32;
    let columns: Vec<_> = across(picture.width(), width).into_iter().map(|(a, b, share)| (a, b, in_2048ths(share), (share * 2048.0).round_ties_even() as i32)).collect();
    let blended = |row: usize| -> Vec<[i32; N]> {
        let row = picture.row(row);
        let pixel = |at: usize| row.get(at).copied().unwrap_or([0; N]);
        columns
            .iter()
            .map(|&(a, b, for_a, for_b)| {
                let mut out = [0; N];
                for ((out, a), b) in out.iter_mut().zip(pixel(a)).zip(pixel(b)) {
                    *out = (i32::from(a) * for_a + i32::from(b) * for_b) >> 4;
                }
                out
            })
            .collect()
    };
    let last = picture.height() - 1;
    let mut values = Vec::with_capacity(height * width);
    let mut held: [(usize, Vec<[i32; N]>); 2] = [(usize::MAX, vec![]), (usize::MAX, vec![])];
    for (first, share) in sources(picture.height(), height) {
        let rows = [first, first + 1].map(|row| usize::try_from(row).unwrap_or(0).min(last));
        if held[1].0 == rows[0] {
            held.swap(0, 1);
        }
        for (held, row) in held.iter_mut().zip(rows) {
            if held.0 != row {
                *held = (row, blended(row));
            }
        }
        let (for_above, for_below) = (in_2048ths(share), (share * 2048.0).round_ties_even() as i32);
        values.extend(held[0].1.iter().zip(&held[1].1).map(|(above, below)| {
            let mut out = [0; N];
            for ((out, above), below) in out.iter_mut().zip(above).zip(below) {
                *out = ((((above * for_above) >> 16) + ((below * for_below) >> 16) + 2) >> 2).clamp(0, 255) as u8;
            }
            out
        }));
    }
    Pixels::new(height, width, values).unwrap_or_default()
}

/// `resized` for one layer of 64-bit numbers, as `as_sent` in `engine/colours.py` spreads a browser's colour over its pixels.
/// Exactly half the size is not a case of its own here; nobody asks for it.
pub fn resized_doubles(layer: &Grid<f64>, height: usize, width: usize) -> Grid<f64> {
    if layer.height() == 0 || layer.width() == 0 {
        return Grid::filled(0, 0, 0.0);
    }
    let columns = across(layer.width(), width);
    let blended = |row: usize| -> Vec<f64> {
        let row = layer.row(row);
        let value = |at: usize| row.get(at).copied().unwrap_or(0.0);
        columns.iter().map(|&(a, b, share)| value(a) * f64::from(1.0 - share) + value(b) * f64::from(share)).collect()
    };
    let last = layer.height() - 1;
    let mut values = Vec::with_capacity(height * width);
    for (first, share) in sources(layer.height(), height) {
        let [above, below] = [first, first + 1].map(|row| blended(usize::try_from(row).unwrap_or(0).min(last)));
        values.extend(above.iter().zip(&below).map(|(above, below)| above * f64::from(1.0 - share) + below * f64::from(share)));
    }
    Grid::new(height, width, values).unwrap_or_else(|| Grid::filled(0, 0, 0.0))
}
