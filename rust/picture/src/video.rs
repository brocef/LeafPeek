//! A browser's shared picture in the form in which it comes, made into pixels with the very colours that a canvas of the browser gives.
//!
//! Most come as video: brightness for each pixel, and one colour for each block of 2 x 2. A browser makes red, green and blue of it in one of two ways, and
//! which one depends on where the picture lies (measured in Chromium 159, 2026-12-30):
//! - **In ordinary memory** by the library libyuv: each pixel gets its block's colour, in whole numbers. `Spread::Blocks` gives the same for every
//!   brightness and colour there is.
//! - **In the graphics chip,** as the pictures of real shares do: the colour is smoothed between the middles of the blocks. `Spread::Smooth` differs by 1
//!   where the chip rounds the other way, in 0.03 % of the pixels.

use crate::Pixels;

/// Where one of a picture's planes begins in the bytes, and how many bytes lie from one row to the next.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Plane {
    pub offset: usize,
    pub stride: usize,
}

/// How the bytes lie.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Form {
    /// Brightness, and then blue and red of each block side by side.
    Nv12(Plane, Plane),
    /// Brightness, blue and red, each by itself.
    I420(Plane, Plane, Plane),
    /// Four bytes for a pixel: blue, green, red and one without meaning.
    BlueFirst(Plane),
    RedFirst(Plane),
}

/// The standard by which brightness and colour were made.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Matrix {
    Bt601,
    Bt709,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Spread {
    Blocks,
    Smooth,
}

/// What the bytes hold is a piece of the picture that begins with a whole block. All of it but `shown` only gives its colour to the pixels beside it.
#[derive(Debug, Clone, Copy)]
pub struct Video {
    pub form: Form,
    pub matrix: Matrix,
    /// Brightness and colour go from 0 to 255, and not from 16 to 235 and 240.
    pub full: bool,
    pub spread: Spread,
    /// Width and height of the piece.
    pub size: (usize, usize),
    /// Left column, top row, width and height, inside the piece.
    pub shown: (usize, usize, usize, usize),
}

/// The numbers of one conversion: `(brightness + colour * factor) >> SHIFT`. Colour is counted from its middle, in sixteenths where it is smoothed.
#[derive(Debug, Clone, Copy)]
struct Factors {
    /// Brightness is `value * gain + offset`, and with `BLOCKS` the first product is cut to its upper half before.
    gain: i32,
    offset: i32,
    blue: i32,
    green: (i32, i32),
    red: i32,
}

const BLOCKS: u32 = 6;
/// As fine as sums of 32 bits allow: with 17, three times as many pixels are rounded another way than by the graphics chip.
const SMOOTH: u32 = 21;
const MIDDLE: i16 = 128;

/// Those of libyuv (`kYuvI601Constants` and the others in row_common.cc).
fn of_libyuv(matrix: Matrix, full: bool) -> Factors {
    let (gain, offset) = if full { (16320, 32) } else { (18997, -1160) };
    let (blue, green, red) = match (matrix, full) {
        (Matrix::Bt601, false) => (128, (25, 52), 102),
        (Matrix::Bt601, true) => (113, (22, 46), 90),
        (Matrix::Bt709, false) => (128, (14, 34), 115),
        (Matrix::Bt709, true) => (119, (12, 30), 101),
    };
    Factors { gain: 257 * gain, offset, blue, green, red }
}

/// Those of the standards, with a half added, so that cutting off rounds.
fn of_the_standard(matrix: Matrix, full: bool) -> Factors {
    let one = f64::from(1u32 << SMOOTH);
    let (least, light, colour) = if full { (0.0, 1.0, 1.0) } else { (16.0, 255.0 / 219.0, 255.0 / 224.0) };
    let (of_red, of_blue) = match matrix {
        Matrix::Bt601 => (0.299, 0.114),
        Matrix::Bt709 => (0.2126, 0.0722),
    };
    let (red, blue, of_green) = (2.0 * (1.0 - of_red), 2.0 * (1.0 - of_blue), 1.0 - of_red - of_blue);
    let whole = |factor: f64| (factor * colour * one / 16.0).round() as i32;
    Factors {
        gain: (light * one).round() as i32,
        offset: (one / 2.0 - least * light * one).round() as i32,
        blue: whole(blue),
        green: (whole(blue * of_blue / of_green), whole(red * of_red / of_green)),
        red: whole(red),
    }
}

/// One row: its brightness, and for each pixel its blue and its red, counted from the middle. Each pixel is made as one number of four bytes first,
/// and then loses the fourth: so the compiler finds the vector instructions for both steps.
fn coloured<const SHIFT: u32>(into: &mut [[u8; 3]], light: &[u8], blue: &[i16], red: &[i16], by: &Factors) {
    const PIECE: usize = 64;
    let cut = |value: i32| (value >> SHIFT).clamp(0, 255);
    let times = |colour: i16, factor: i32| i32::from(colour) * factor;
    let mut four = [0; PIECE];
    for (((into, light), blue), red) in into.chunks_mut(PIECE).zip(light.chunks(PIECE)).zip(blue.chunks(PIECE)).zip(red.chunks(PIECE)) {
        for (((four, light), u), v) in four.iter_mut().zip(light).zip(blue).zip(red) {
            let light = i32::from(*light) * by.gain;
            let light = if SHIFT == BLOCKS { light >> 16 } else { light } + by.offset;
            let green = light - times(*u, by.green.0) - times(*v, by.green.1);
            *four = cut(light + times(*u, by.blue)) | cut(green) << 8 | cut(light + times(*v, by.red)) << 16;
        }
        for (into, four) in into.iter_mut().zip(&four) {
            let [b, g, r, _] = four.to_le_bytes();
            *into = [b, g, r];
        }
    }
}

/// One row of blocks: their blue and their red, counted from the middle.
#[derive(Debug, Default)]
struct Row {
    /// Which row it is. None before the first.
    number: Option<usize>,
    colours: [Vec<i16>; 2],
}

impl Video {
    /// The shown pixels, or None when the bytes do not hold them.
    pub fn pixels(&self, bytes: &[u8]) -> Option<Pixels> {
        let (left, top, width, height) = self.shown;
        let ((wide, high), right) = (self.size, left.checked_add(width)?);
        if right > wide || top.checked_add(height)? > high {
            return None;
        }
        let row = |plane: Plane, n: usize, from: usize, length: usize| {
            let at = plane.stride.checked_mul(n)?.checked_add(plane.offset)?.checked_add(from)?;
            bytes.get(at..at.checked_add(length)?)
        };
        let mut made = vec![[0; 3]; width.checked_mul(height)?];
        let mut rows = made.chunks_exact_mut(width.max(1)).enumerate();
        if let Form::BlueFirst(plane) | Form::RedFirst(plane) = self.form {
            let red_first = matches!(self.form, Form::RedFirst(_));
            rows.try_for_each(|(n, into)| {
                let seen = row(plane, top + n, 4 * left, 4 * width)?.as_chunks::<4>().0;
                into.iter_mut().zip(seen).for_each(|(into, &[a, b, c, _])| *into = if red_first { [c, b, a] } else { [a, b, c] });
                Some(())
            })?;
            return Pixels::new(height, width, made);
        }
        let (light, across, down) = (self.light()?, wide.div_ceil(2), high.div_ceil(2));
        let middled = |value: &u8| i16::from(*value) - MIDDLE;
        let fill = |number: usize, into: &mut Row| {
            if into.number == Some(number) {
                return Some(());
            }
            let [blue, red] = &mut into.colours;
            blue.clear();
            red.clear();
            match self.form {
                Form::Nv12(_, both) => {
                    let both = row(both, number, 0, 2 * across)?.as_chunks::<2>().0;
                    blue.extend(both.iter().map(|[blue, _]| middled(blue)));
                    red.extend(both.iter().map(|[_, red]| middled(red)));
                }
                Form::I420(_, blues, reds) => {
                    blue.extend(row(blues, number, 0, across)?.iter().map(middled));
                    red.extend(row(reds, number, 0, across)?.iter().map(middled));
                }
                Form::BlueFirst(_) | Form::RedFirst(_) => return None,
            }
            into.number = Some(number);
            Some(())
        };
        let smooth = self.spread == Spread::Smooth;
        let by = if smooth { of_the_standard(self.matrix, self.full) } else { of_libyuv(self.matrix, self.full) };
        // The rows of blocks with an even and an uneven number that were needed last: of two beside each other there is one of each
        let mut held = [Row::default(), Row::default()];
        let (mut mixed, mut each) = (vec![0i16; across + 2], [vec![0i16; 2 * across], vec![0i16; 2 * across]]);
        rows.try_for_each(|(n, into)| {
            let y = top + n;
            let near = y / 2;
            let next = if y.is_multiple_of(2) { near.saturating_sub(1) } else { (near + 1).min(down - 1) };
            let [even, uneven] = &mut held;
            for number in if smooth { [near, next] } else { [near, near] } {
                fill(number, if number.is_multiple_of(2) { &mut *even } else { &mut *uneven })?;
            }
            let of = |number: usize| if number.is_multiple_of(2) { &even.colours } else { &uneven.colours };
            for ((near, next), each) in of(near).iter().zip(of(next)).zip(&mut each) {
                if smooth {
                    // Three quarters of the nearer row of blocks, and one of the next. Beside the first and the last block is the same once more
                    mixed.iter_mut().skip(1).zip(near.iter().zip(next)).for_each(|(mixed, (near, next))| *mixed = 3 * near + next);
                    if let [before, first, .., last, after] = mixed.as_mut_slice() {
                        (*before, *after) = (*first, *last);
                    } else if let [before, only, after] = mixed.as_mut_slice() {
                        (*before, *after) = (*only, *only);
                    }
                    smoothed(&mixed, each);
                } else {
                    each.as_chunks_mut::<2>().0.iter_mut().zip(near).for_each(|(two, one)| *two = [*one; 2]);
                }
            }
            let [blue, red] = &each;
            let (light, blue, red) = (row(light, y, left, width)?, blue.get(left..right)?, red.get(left..right)?);
            if smooth {
                coloured::<SMOOTH>(into, light, blue, red, &by)
            } else {
                coloured::<BLOCKS>(into, light, blue, red, &by)
            }
            Some(())
        })?;
        Pixels::new(height, width, made)
    }

    /// Where the brightness is, when it is apart from the colour.
    fn light(&self) -> Option<Plane> {
        match self.form {
            Form::Nv12(light, _) | Form::I420(light, ..) => Some(light),
            Form::BlueFirst(_) | Form::RedFirst(_) => None,
        }
    }
}

/// Two pixels for each block: three quarters of its own colour, and one of that on their side. `blocks` has one more at each end.
fn smoothed(blocks: &[i16], into: &mut [i16]) {
    let from = |at: usize| blocks.get(at..).unwrap_or_default();
    for (two, (before, (own, after))) in into.as_chunks_mut::<2>().0.iter_mut().zip(from(0).iter().zip(from(1).iter().zip(from(2)))) {
        *two = [3 * own + before, 3 * own + after];
    }
}

/// How many pixels of the two differ, and by how much at most in one of their values. None when they have not one size.
pub fn differences(one: &Pixels, other: &Pixels) -> Option<(usize, u8)> {
    if (one.height(), one.width()) != (other.height(), other.width()) {
        return None;
    }
    let mut found = (0, 0);
    for (a, b) in one.view().rows().zip(other.view().rows()) {
        for (a, b) in a.iter().zip(b) {
            let off = a.iter().zip(b).map(|(a, b)| a.abs_diff(*b)).max().unwrap_or_default();
            found = (found.0 + usize::from(off > 0), found.1.max(off));
        }
    }
    Some(found)
}

#[cfg(test)]
mod tests {
    use super::*;

    const WIDE: usize = 14;
    const HIGH: usize = 10;

    fn bytes(count: usize) -> Vec<u8> {
        let mut seed = 9u32;
        let mut next = || {
            seed = seed.wrapping_mul(1_103_515_245).wrapping_add(12_345);
            (seed >> 16) as u8
        };
        (0..count).map(|_| next()).collect()
    }

    fn plane(offset: usize, stride: usize) -> Plane {
        Plane { offset, stride }
    }

    /// Rows with padding, and something before the first.
    fn nv12(spread: Spread, matrix: Matrix, full: bool, shown: (usize, usize, usize, usize)) -> Video {
        Video { form: Form::Nv12(plane(3, 20), plane(300, 18)), matrix, full, spread, size: (WIDE, HIGH), shown }
    }

    /// What the standard says, by fractions: the colour lies in the middle of each block.
    fn by_fractions(bytes: &[u8], video: &Video, x: usize, y: usize) -> [f64; 3] {
        let at = |place: usize| f64::from(bytes.get(place).copied().unwrap_or_default());
        let colour = |which: usize| {
            let block = |i: i64, j: i64| at(300 + 18 * j.clamp(0, HIGH as i64 / 2 - 1) as usize + 2 * i.clamp(0, WIDE as i64 / 2 - 1) as usize + which);
            let (px, py) = (x as f64 / 2.0 - 0.25, y as f64 / 2.0 - 0.25);
            let (i, j, fx, fy) = (px.floor() as i64, py.floor() as i64, px - px.floor(), py - py.floor());
            let across = |j| block(i, j) * (1.0 - fx) + block(i + 1, j) * fx;
            (across(j) * (1.0 - fy) + across(j + 1) * fy - 128.0) * if video.full { 1.0 } else { 255.0 / 224.0 }
        };
        let light = at(3 + 20 * y + x);
        let light = if video.full { light } else { (light - 16.0) * 255.0 / 219.0 };
        let (u, v) = (colour(0), colour(1));
        match video.matrix {
            Matrix::Bt709 => [light + 1.8556 * u, light - 0.187_324 * u - 0.468_124 * v, light + 1.5748 * v],
            Matrix::Bt601 => [light + 1.772 * u, light - 0.344_136 * u - 0.714_136 * v, light + 1.402 * v],
        }
    }

    #[test]
    fn smoothed_colours_are_those_of_the_standard_also_at_the_sides_and_from_uneven_places() -> Result<(), String> {
        let bytes = bytes(500);
        for matrix in [Matrix::Bt601, Matrix::Bt709] {
            for (full, shown) in [false, true].into_iter().flat_map(|full| [(0, 0, WIDE, HIGH), (1, 1, 12, 8), (2, 3, 5, 6), (3, 0, 11, 10)].map(|shown| (full, shown))) {
                let video = nv12(Spread::Smooth, matrix, full, shown);
                let found = video.pixels(&bytes).ok_or("no pixels")?;
                assert_eq!((found.width(), found.height()), (shown.2, shown.3));
                for (y, row) in found.view().rows().enumerate() {
                    for (x, pixel) in row.iter().enumerate() {
                        let wanted = by_fractions(&bytes, &video, x + shown.0, y + shown.1);
                        assert!(
                            pixel.iter().zip(wanted).all(|(seen, wanted)| (f64::from(*seen) - wanted.clamp(0.0, 255.0)).abs() <= 0.51),
                            "{matrix:?} {full} {shown:?} {x} {y}: {pixel:?} {wanted:?}"
                        );
                    }
                }
            }
        }
        Ok(())
    }

    /// Coarser factors would round many pixels another way than the graphics chip does, which counts in fractions.
    #[test]
    fn the_whole_numbers_of_a_smoothed_colour_are_as_good_as_fractions() {
        let one = f64::from(1u32 << SMOOTH);
        for (matrix, full, red, blue) in
            [(Matrix::Bt601, false, 1.402, 1.772), (Matrix::Bt709, false, 1.5748, 1.8556), (Matrix::Bt601, true, 1.402, 1.772), (Matrix::Bt709, true, 1.5748, 1.8556)]
        {
            let (by, light, colour, least) =
                (of_the_standard(matrix, full), if full { 1.0 } else { 255.0 / 219.0 }, if full { 1.0 } else { 255.0 / 224.0 }, if full { 0.0 } else { 16.0 });
            // The greatest colour is 128 steps from the middle, each of sixteen parts
            let off = [
                (f64::from(255 * by.gain + by.offset) / one - 0.5 - (255.0 - least) * light).abs(),
                (f64::from(by.red) * 2048.0 / one - red * 128.0 * colour).abs(),
                (f64::from(by.blue) * 2048.0 / one - blue * 128.0 * colour).abs(),
            ];
            assert!(off.iter().all(|off| *off < 0.001), "{matrix:?} {full}: {off:?}");
            let most = 255 * i64::from(by.gain) + i64::from(by.offset) + 2048 * i64::from(by.blue.max(by.red));
            assert!(i32::try_from(most).is_ok(), "{matrix:?} {full}: {most}");
        }
    }

    /// Taken from a plain canvas of Chromium 159. tests/browser/pixels.test.mjs compares every brightness and colour there is.
    #[test]
    fn a_block_s_colour_is_that_of_the_browser() {
        for (full, [y, u, v], [red, green, blue]) in [
            (false, [0, 138, 0], [0, 47, 1]),
            (false, [1, 137, 0], [0, 49, 1]),
            (false, [235, 128, 128], [255; 3]),
            (true, [255, 128, 128], [255; 3]),
            (true, [0, 128, 128], [0; 3]),
        ] {
            let video = Video { form: Form::Nv12(plane(0, 2), plane(4, 2)), matrix: Matrix::Bt709, full, spread: Spread::Blocks, size: (2, 2), shown: (1, 1, 1, 1) };
            assert_eq!(video.pixels(&[y, y, y, y, u, v]), Pixels::new(1, 1, vec![[blue, green, red]]), "{y} {u} {v}");
        }
    }

    #[test]
    fn the_colour_of_a_block_goes_to_its_own_four_pixels_from_uneven_places_too() -> Result<(), String> {
        let bytes = bytes(500);
        let whole = nv12(Spread::Blocks, Matrix::Bt709, false, (0, 0, WIDE, HIGH)).pixels(&bytes).ok_or("no pixels")?;
        for shown in [(1, 1, 12, 8), (3, 2, 5, 7), (0, 9, 14, 1)] {
            let (left, top, width, height) = shown;
            let part = nv12(Spread::Blocks, Matrix::Bt709, false, shown).pixels(&bytes).ok_or("no pixels")?;
            assert!(part.view().rows().eq(whole.view().cut(crate::Area { top, left, height, width }).rows()), "{shown:?}");
        }
        Ok(())
    }

    #[test]
    fn colours_that_lie_apart_or_side_by_side_give_the_same() {
        let bytes = bytes(500);
        let mut apart = bytes.clone();
        let across = WIDE / 2;
        for (n, two) in (0..HIGH / 2).flat_map(|row| (0..across).map(move |column| (row * across + column, 300 + 18 * row + 2 * column))) {
            apart.resize(700, 0);
            for which in [0, 1] {
                if let (Some(to), Some(from)) = (apart.get_mut(500 + 50 * which + n), bytes.get(two + which)) {
                    *to = *from;
                }
            }
        }
        for spread in [Spread::Blocks, Spread::Smooth] {
            let one = nv12(spread, Matrix::Bt601, false, (1, 0, 13, 9));
            let other = Video { form: Form::I420(plane(3, 20), plane(500, across), plane(550, across)), ..one };
            assert!(one.pixels(&bytes).is_some());
            assert_eq!(one.pixels(&bytes), other.pixels(&apart), "{spread:?}");
        }
    }

    #[test]
    fn four_bytes_for_a_pixel_are_taken_in_either_order() {
        let bytes: Vec<u8> = (0..32).collect();
        let video = |form| Video { form, matrix: Matrix::Bt709, full: true, spread: Spread::Blocks, size: (2, 2), shown: (1, 0, 1, 2) };
        assert_eq!(video(Form::BlueFirst(plane(2, 10))).pixels(&bytes), Pixels::new(2, 1, vec![[6, 7, 8], [16, 17, 18]]));
        assert_eq!(video(Form::RedFirst(plane(2, 10))).pixels(&bytes), Pixels::new(2, 1, vec![[8, 7, 6], [18, 17, 16]]));
    }

    #[test]
    fn bytes_that_do_not_hold_the_picture_give_none() {
        let (video, enough) = (nv12(Spread::Smooth, Matrix::Bt709, false, (0, 0, WIDE, HIGH)), 300 + 4 * 18 + WIDE);
        assert!(video.pixels(&bytes(enough)).is_some() && video.pixels(&bytes(enough - 1)).is_none());
        let shown = |shown| Video { shown, ..video }.pixels(&bytes(500));
        assert!(shown((1, 0, WIDE, 1)).is_none() && shown((0, 1, 1, HIGH)).is_none() && shown((usize::MAX, 0, 1, 1)).is_none());
        assert!(Video { form: Form::BlueFirst(plane(usize::MAX, usize::MAX)), ..video }.pixels(&bytes(500)).is_none());
    }

    #[test]
    fn differences_are_counted_by_the_pixel() {
        let made = |pixels: &[[u8; 3]]| Pixels::new(1, pixels.len(), pixels.to_vec());
        let of = |one: &[[u8; 3]], other: &[[u8; 3]]| made(one).zip(made(other)).and_then(|(one, other)| differences(&one, &other));
        assert_eq!(of(&[[1, 2, 3], [4, 5, 6], [7, 8, 9]], &[[1, 2, 3], [4, 7, 5], [6, 8, 9]]), Some((2, 2)));
        assert_eq!(of(&[[1; 3]], &[[1; 3], [2; 3]]), None);
    }
}
