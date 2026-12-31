//! A picture as Chrome's screen sharing sends it, **for tests alone**: the readers never use it. Few real pictures from a browser can lie in the repository, since they
//! show players' names, so a test draws a window and sends it through here.
//!
//! Chrome sends video: brightness for each pixel, and one colour for each block of 2 x 2. On Windows a block's colour is the middle of its four pixels, by the
//! standard BT.601 and in whole numbers. On a Mac it is the middle of the two in its left column, by BT.709 (measured in 2026-12 on both).

use crate::video::{Form, Matrix, Plane, Spread, Video};
use crate::{Pixels, View};

/// Which system's Chrome sent it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Sender {
    Windows,
    Mac,
}

/// Both systems with each place in the blocks of colour where the doubled picture can begin, as rows and columns: eight ways.
pub const WAYS: [(Sender, (usize, usize)); 8] = {
    let (one, other) = (Sender::Windows, Sender::Mac);
    [(one, (0, 0)), (one, (1, 0)), (one, (0, 1)), (one, (1, 1)), (other, (0, 0)), (other, (1, 0)), (other, (0, 1)), (other, (1, 1))]
};

/// The picture with each pixel doubled, as the game draws its interface at 2560 x 1440, and then as Chrome sends it. It begins `down` rows and `across` columns (0
/// or 1) after the picture's edge, and its last pixels are repeated round it. A picture without pixels comes back as it is.
pub fn sent(picture: View<'_>, sender: Sender, (down, across): (usize, usize)) -> Pixels {
    if picture.height() == 0 || picture.width() == 0 {
        return picture.copied();
    }
    let (height, width) = (2 * (picture.height() + down), 2 * (picture.width() + across));
    let source = |place: usize, start: usize, size: usize| (place.saturating_sub(start) / 2).min(size - 1);
    let at = |row: usize, column: usize| picture.pixel(source(row, down, picture.height()), source(column, across, picture.width())).unwrap_or_default();
    let mut bytes: Vec<u8> = (0..height).flat_map(|row| (0..width).map(move |column| (row, column))).map(|(row, column)| brightness(at(row, column), sender)).collect();
    let blocks = (0..height / 2).flat_map(|row| (0..width / 2).map(move |column| (2 * row, 2 * column)));
    let colours: Vec<[u8; 2]> = blocks
        .map(|(row, column)| match sender {
            Sender::Windows => of_four([at(row, column), at(row, column + 1), at(row + 1, column), at(row + 1, column + 1)]),
            Sender::Mac => of_two([at(row, column), at(row + 1, column)]),
        })
        .collect();
    let offset = bytes.len();
    bytes.extend(colours.as_flattened());
    let plane = |offset| Plane { offset, stride: width };
    let video = Video {
        form: Form::Nv12(plane(0), plane(offset)),
        matrix: if sender == Sender::Windows { Matrix::Bt601 } else { Matrix::Bt709 },
        full: false,
        spread: Spread::Smooth,
        size: (width, height),
        shown: (0, 0, width, height),
    };
    video.pixels(&bytes).unwrap_or_else(|| picture.copied())
}

fn brightness([blue, green, red]: [u8; 3], sender: Sender) -> u8 {
    let [blue, green, red] = [blue, green, red].map(i32::from);
    match sender {
        Sender::Windows => ((66 * red + 129 * green + 25 * blue + 0x1080) >> 8) as u8,
        Sender::Mac => (16.0 + 219.0 * light([blue, green, red].map(f64::from))).round() as u8,
    }
}

/// Brightness by BT.709, from 0 to 1.
fn light([blue, green, red]: [f64; 3]) -> f64 {
    (0.0722 * blue + 0.7152 * green + 0.2126 * red) / 255.0
}

/// A block's blue and red by BT.601, as libyuv works them out: cut down to whole numbers, and not rounded.
fn of_four(four: [[u8; 3]; 4]) -> [u8; 2] {
    let [blue, green, red] = [0, 1, 2].map(|channel| (four.iter().filter_map(|pixel| pixel.get(channel)).map(|value| i32::from(*value)).sum::<i32>() + 2) >> 2);
    [112 * blue - 74 * green - 38 * red, 112 * red - 94 * green - 18 * blue].map(|value| ((value + 0x8000) >> 8) as u8)
}

/// A block's blue and red by BT.709.
fn of_two(two: [[u8; 3]; 2]) -> [u8; 2] {
    let middle = |of: fn([f64; 3]) -> f64| two.iter().map(|pixel| of(pixel.map(f64::from))).sum::<f64>() / 2.0;
    let [blue, red] = [middle(|pixel| (pixel[0] / 255.0 - light(pixel)) / 1.8556), middle(|pixel| (pixel[2] / 255.0 - light(pixel)) / 1.5748)];
    [blue, red].map(|value| (128.0 + 224.0 * value).round() as u8)
}

#[cfg(test)]
mod tests {
    use super::*;

    const DARK: [u8; 3] = [60, 40, 30];
    const PALE: [u8; 3] = [225, 223, 213];

    /// Dark up to a column, and pale from there on.
    fn edge(column: usize) -> Pixels {
        Pixels::by_rows(8, 12, |_, into| into.iter_mut().enumerate().for_each(|(at, pixel)| *pixel = if at < column { DARK } else { PALE }))
    }

    fn off(one: [u8; 3], other: [u8; 3]) -> u8 {
        one.iter().zip(other).map(|(one, other)| one.abs_diff(other)).max().unwrap_or_default()
    }

    #[test]
    fn a_plain_picture_keeps_its_colour_and_is_doubled() {
        for (sender, start) in WAYS {
            for colour in [DARK, PALE, [0; 3], [255; 3], [85, 160, 120]] {
                let sent = sent(Pixels::by_rows(5, 7, |_, into| into.fill(colour)).view(), sender, start);
                assert_eq!((sent.height(), sent.width()), (2 * (5 + start.0), 2 * (7 + start.1)));
                assert!(sent.view().rows().flatten().all(|pixel| off(*pixel, colour) <= 3), "{sender:?} {start:?} {colour:?}: {:?}", sent.view().pixel(0, 0));
            }
        }
    }

    /// Brightness is sharp and stands where it was drawn, moved by the start alone. Colour runs over the edge.
    #[test]
    fn an_edge_is_sharp_in_brightness_and_blurred_in_colour() {
        let light = |[blue, green, red]: [u8; 3]| 0.114 * f64::from(blue) + 0.587 * f64::from(green) + 0.299 * f64::from(red);
        for (sender, (down, across)) in WAYS {
            let sent = sent(edge(6).view(), sender, (down, across));
            let row = sent.view().row(8);
            for (column, pixel) in row.iter().enumerate() {
                let drawn = if column < 12 + across { DARK } else { PALE };
                assert!((light(*pixel) - light(drawn)).abs() <= 3.0, "{sender:?} {across} column {column}: {pixel:?}");
            }
            let near = row.iter().enumerate().filter(|(column, _)| column.abs_diff(12) <= 2);
            assert!(near.map(|(column, pixel)| off(*pixel, if column < 12 + across { DARK } else { PALE })).any(|off| off >= 3), "{sender:?} {across}");
        }
    }

    #[test]
    fn nothing_stays_nothing() {
        assert_eq!(sent(Pixels::by_rows(0, 0, |_, _| ()).view(), Sender::Mac, (1, 1)).height(), 0);
    }
}
