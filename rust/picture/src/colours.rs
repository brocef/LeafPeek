//! Near colours, for pictures that come through a browser's screen sharing: their colours are near the game's, never exact. Python:
//! `leafpeek/engine/colours.py`. Every colour is blue, green, red.

use crate::{Area, Grid, Mask, Pixels, View, halved, resized_doubles};

/// What `restored` and `in_inks` give a pixel that is none of the colours looked for. No text or background is this pink.
pub const NO_COLOUR: [u8; 3] = [255, 0, 255];

/// How much blue, green and red count in the brightness that a sender works out for a pixel.
pub type Weights = [f32; 3];

/// Chrome's weights on Windows (those of the standard BT.601), and on a Mac (BT.709).
pub const LIGHT: Weights = [0.114, 0.587, 0.299];
pub const LIGHT_MAC: Weights = [0.0722, 0.7152, 0.2126];

/// A text's colour, and how far from it a browser's pixel may be.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Ink {
    pub colour: [u8; 3],
    /// How far in brightness.
    pub light: f32,
    /// How far in the channel that is farthest off.
    pub channel: u8,
    /// Whether the pixel must also have more red than blue, for a red or orange ink on a ground that is always blue.
    pub redder: bool,
}

/// The largest difference in one channel.
fn distance([a, b, c]: [u8; 3], [x, y, z]: [u8; 3]) -> u8 {
    a.abs_diff(x).max(b.abs_diff(y)).max(c.abs_diff(z))
}

/// Whether every channel is at most `limit` off. All three are always compared, without a branch: so the compiler can test many pixels at once.
pub(crate) fn alike([a, b, c]: [u8; 3], [x, y, z]: [u8; 3], [of_x, of_y, of_z]: [u8; 3]) -> bool {
    (a.abs_diff(x) <= of_x) & (b.abs_diff(y) <= of_y) & (c.abs_diff(z) <= of_z)
}

/// Each pixel changed by itself.
fn each<const N: usize>(area: View<'_>, change: impl Fn([u8; 3]) -> [u8; N]) -> Pixels<N> {
    Pixels::by_rows(area.height(), area.width(), |n, into| into.iter_mut().zip(area.row(n)).for_each(|(made, pixel)| *made = change(*pixel)))
}

/// A copy in which each pixel at most `limit` from its nearest colour, in the channel that is farthest off, takes that colour. The others are kept,
/// and so is a pixel equally near two of the colours, since it cannot be told which it is. Code that compares exact colours can then read the copy.
/// Python: `snapped`.
///
/// It goes through a row once for each colour, in small steps over single bytes without a branch, so that the compiler can work on many pixels at once:
/// on a Mac five to seven times faster than one pixel after the other. For that the channels of a row are taken apart first and put together at the end. A colour 255 off is
/// never taken, not even under a limit of 255; Python would take it, but nobody asks for such a limit.
pub fn snapped(area: View<'_>, colours: &[[u8; 3]], limit: u8) -> Pixels {
    let empty = vec![0; area.width()];
    let channels = || [empty.clone(), empty.clone(), empty.clone()];
    // For each pixel of the row: its channels, those of its nearest colour, and how far this colour, the nearest and the next one are.
    let (mut own, mut chosen) = (channels(), channels());
    let [mut off, mut nearest, mut second] = channels();
    Pixels::by_rows(area.height(), area.width(), |n, into| {
        let [blue, green, red] = &mut own;
        for (((pixel, blue), green), red) in area.row(n).iter().zip(blue).zip(green).zip(red) {
            [*blue, *green, *red] = *pixel;
        }
        nearest.fill(u8::MAX);
        second.fill(u8::MAX);
        let [blue, green, red] = &own;
        for &colour in colours {
            for (((off, &blue), &green), &red) in off.iter_mut().zip(blue).zip(green).zip(red) {
                *off = distance([blue, green, red], colour);
            }
            for (channel, value) in chosen.iter_mut().zip(colour) {
                channel.iter_mut().zip(&off).zip(&nearest).for_each(|((chosen, off), nearest)| *chosen = if off < nearest { value } else { *chosen });
            }
            for ((&off, nearest), second) in off.iter().zip(&mut nearest).zip(&mut second) {
                // The larger of the two is the one that is not the nearest now.
                *second = (*second).min(off.max(*nearest));
                *nearest = (*nearest).min(off);
            }
        }
        for (channel, own) in chosen.iter_mut().zip(&own) {
            for (((chosen, &own), &nearest), &second) in channel.iter_mut().zip(own).zip(&nearest).zip(&second) {
                *chosen = if (nearest <= limit) & (nearest < second) { *chosen } else { own };
            }
        }
        let [blue, green, red] = &chosen;
        for (((made, &blue), &green), &red) in into.iter_mut().zip(blue).zip(green).zip(red) {
            *made = [blue, green, red];
        }
    })
}

/// Which pixels are at most `limit` from this colour in every channel. Python: `within`.
pub fn within(area: View<'_>, colour: [u8; 3], limit: u8) -> Mask {
    near(area, &[colour], limit)
}

/// Which pixels are at most `limit` from one of these colours in every channel. Python: `near`.
pub fn near(area: View<'_>, colours: &[[u8; 3]], limit: u8) -> Mask {
    Mask::by_rows(area.height(), area.width(), |n, into| {
        for &colour in colours {
            into.iter_mut().zip(area.row(n)).for_each(|([made], &pixel)| *made |= if alike(pixel, colour, [limit; 3]) { 255 } else { 0 });
        }
    })
}

/// How bright a pixel is, or how far off in brightness, for a sender. The numbers of 32 bits and the order of adding are Python's (`_bright`): with
/// others the last bit differs for some pixels, and one exactly at a limit would then be told otherwise.
fn bright(values: [f32; 3], weights: Weights) -> f32 {
    let [blue, green, red] = values;
    let [of_blue, of_green, of_red] = weights;
    blue * of_blue + green * of_green + red * of_red
}

/// A copy in which each pixel near one of `colours` has exactly that colour, and every other `NO_COLOUR`, so that the rules for the game's own pixels
/// can read it. Near is at most `light` from its brightness and, in each channel, at most the limit given with the colour. A browser sends brightness
/// for every pixel but shares colour between neighbours, so brightness can be held to much more tightly. Where several colours fit, the last one
/// counts. Python: `restored`, for colours that are the same in every row.
pub fn restored(area: View<'_>, colours: &[([u8; 3], u8)], light: f32) -> Pixels {
    each(area, |pixel| {
        let fits =
            |&&(colour, limit): &&([u8; 3], u8)| distance(pixel, colour) <= limit && (bright(pixel.map(f32::from), LIGHT) - bright(colour.map(f32::from), LIGHT)).abs() <= light;
        colours.iter().rev().find(fits).map_or(NO_COLOUR, |&(colour, _)| colour)
    })
}

/// `restored` for one colour that changes from row to row: `colours` has one for each row of the area.
///
/// Python works this out as a product of matrices, whose order of adding hangs on the shape and on the computer. On a Mac it adds the area's channels in
/// their order, but red before green for the colours, which are a single column. So does this.
pub fn restored_by_rows(area: View<'_>, colours: &[[u8; 3]], limit: u8, light: f32) -> Pixels {
    let [of_blue, of_green, of_red] = LIGHT;
    Pixels::by_rows(area.height(), area.width(), |n, into| {
        let wanted = colours.get(n).map(|&colour| {
            let [blue, green, red] = colour.map(f32::from);
            (colour, blue * of_blue + red * of_red + green * of_green)
        });
        for (made, &pixel) in into.iter_mut().zip(area.row(n)) {
            let fits = |&(colour, its): &([u8; 3], f32)| distance(pixel, colour) <= limit && (bright(pixel.map(f32::from), LIGHT) - its).abs() <= light;
            *made = wanted.filter(fits).map_or(NO_COLOUR, |(colour, _)| colour);
        }
    })
}

/// How far a pixel is from a colour in brightness, by this sender's weights, or with None by those that fit the pixel better, where it is not known
/// which system sent the picture. Python: `light_off`.
pub fn light_off(pixel: [u8; 3], colour: [u8; 3], sender: Option<Weights>) -> f32 {
    let [(a, b), (c, d), (e, f)] = [(pixel[0], colour[0]), (pixel[1], colour[1]), (pixel[2], colour[2])];
    let off = [f32::from(a) - f32::from(b), f32::from(c) - f32::from(d), f32::from(e) - f32::from(f)];
    let by = |weights| bright(off, weights).abs();
    sender.map_or_else(|| by(LIGHT).min(by(LIGHT_MAC)), by)
}

/// A copy in exact colours, as `restored` gives, for inks whose limits differ: each pixel takes the colour of the ink that it fits and is nearest to in
/// its farthest channel, and `NO_COLOUR` when it fits none. Python: `in_inks`.
pub fn in_inks(area: View<'_>, inks: &[Ink], sender: Option<Weights>) -> Pixels {
    each(area, |pixel| {
        let (mut nearest, mut chosen) = (u16::MAX, NO_COLOUR);
        for ink in inks {
            let channel = distance(pixel, ink.colour);
            let near = channel <= ink.channel && u16::from(channel) < nearest && light_off(pixel, ink.colour, sender) <= ink.light;
            if near && (!ink.redder || pixel[2] > pixel[0]) {
                (nearest, chosen) = (u16::from(channel), ink.colour);
            }
        }
        chosen
    })
}

/// How bright a pixel is, from 0 to 255, by the weights that a browser's video uses (BT.709), in 64 bits. Python: `brightness`, for one pixel.
pub fn brightness(pixel: [u8; 3]) -> f64 {
    brightness_between(pixel.map(f64::from))
}

/// `brightness` of a colour that can lie between two of a pixel's, such as the middle of several.
pub fn brightness_between([blue, green, red]: [f64; 3]) -> f64 {
    0.0722 * blue + 0.7152 * green + 0.2126 * red
}

/// Brightness and the two values of colour that video has, from blue, green and red (BT.709).
const TO_VIDEO: [[f64; 3]; 3] = [[0.0722, 0.7152, 0.2126], [0.5, -0.3854, -0.1146], [-0.0458, -0.4542, 0.5]];

/// And back: the inverse, as NumPy gives it to the last digit.
const FROM_VIDEO: [[f64; 3]; 3] =
    [[1.0, 1.855609685782287, 0.00010573998130016474], [1.0, -0.18728021568995012, -0.46812462543613653], [1.0, -0.00015150071509317293, 1.5747652760361006]];

/// Pixels repeated around a picture in `as_sent`, so that its edge takes colour from its own.
const AROUND: usize = 2;

fn product(rows: &[[f64; 3]; 3], [x, y, z]: [f64; 3]) -> [f64; 3] {
    rows.map(|[a, b, c]| x * a + y * b + z * c)
}

/// A picture in the game's exact colours, as Chrome on a Mac would send it in a doubled interface that begins `down` rows and `across` columns (0 or 1)
/// into its 2 x 2 blocks of colour, halved again as the engine does. Python: `as_sent`, which takes many pictures at once; none changes another.
///
/// Chrome sends brightness for every pixel, in 219 steps, and one colour for each block: that of its left column, the two rows averaged. Each pixel then
/// gets a colour blended between the blocks around it.
///
/// For 38 colours the brightness lies exactly between two steps, so the last bit decides. NumPy on a Mac multiplies and adds in one step, rounded once, and
/// so does this (`mul_add`). NumPy on Windows gives the same, for pictures of two columns or more, and here there are always more, as an edge is added.
/// Multiplying and adding in two steps, each rounded, would differ for three colours (blue, green, red): (201, 21, 61), (139, 136, 95) and (44, 112, 208).
/// No picture that comes with LeafPeek has one of the 38.
pub fn as_sent(picture: View<'_>, down: usize, across: usize) -> Pixels {
    let (height, width) = (picture.height(), picture.width());
    if height == 0 || width == 0 {
        return picture.copied();
    }
    let (tall, wide) = (2 * (height + 2 * AROUND), 2 * (width + 2 * AROUND));
    // Where a row or column of the doubled picture comes from: beyond an edge, from the edge.
    let source = |n: usize, start: usize, size: usize| (n.saturating_sub(start) / 2).saturating_sub(AROUND).min(size - 1);
    let video = Grid::made(tall + 2, wide + 2, |row, column| {
        let pixel = picture.pixel(source(row, down, height), source(column, across, width)).unwrap_or_default();
        let ([x, y, z], [[a, b, c], ..]) = (pixel.map(|value| f64::from(value) / 255.0), TO_VIDEO);
        let [_, one, two] = product(&TO_VIDEO, [x, y, z]);
        [z.mul_add(c, y.mul_add(b, x * a)), one, two]
    });
    let blended = [1, 2].map(|n| {
        let left = |row: usize, column: usize| 224.0 * video.at(row, column).and_then(|values| values.get(n).copied()).unwrap_or(0.0);
        let blocks = Grid::made(tall / 2 + 1, wide / 2 + 1, |row, column| ((left(2 * row, 2 * column) + left(2 * row + 1, 2 * column)) / 2.0).round_ties_even());
        resized_doubles(&blocks, tall + 2, wide + 2)
    });
    let sent = Pixels::by_rows(tall + 2, wide + 2, |row, into| {
        let colours = blended.iter().map(|layer| layer.row(row));
        let [Some(first), Some(second)] = [colours.clone().next(), colours.clone().nth(1)] else { return };
        for (((made, [light, ..]), one), two) in into.iter_mut().zip(video.row(row)).zip(first).zip(second) {
            let values = product(&FROM_VIDEO, [(219.0 * light).round_ties_even() / 219.0, one / 224.0, two / 224.0]);
            *made = values.map(|value| (value * 255.0).round_ties_even().clamp(0.0, 255.0) as u8);
        }
    });
    let whole = halved(sent.view().cut(Area { top: down, left: across, height: tall, width: wide }));
    whole.view().cut(Area { top: AROUND, left: AROUND, height, width }).copied()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn line(pixels: &[[u8; 3]]) -> Pixels {
        Pixels::by_rows(1, pixels.len(), |_, into| into.copy_from_slice(pixels))
    }

    #[test]
    fn a_pixel_takes_its_nearest_colour_unless_two_are_equally_near_or_none_is() {
        let snap = |pixel: [u8; 3], colours: &[[u8; 3]], limit| snapped(line(&[pixel]).view(), colours, limit).view().pixel(0, 0);
        let two = [[100; 3], [112, 100, 100]];
        assert_eq!(snap([106, 100, 100], &two, 12), Some([106, 100, 100]));
        assert_eq!(snap([105, 100, 100], &two, 12), Some([100; 3]));
        assert_eq!(snap([107, 100, 100], &two, 12), Some([112, 100, 100]));
        assert_eq!((snap([112, 100, 100], &[[100; 3]], 12), snap([113, 100, 100], &[[100; 3]], 12)), (Some([100; 3]), Some([113, 100, 100])));
        // The same colour twice is a tie with itself.
        assert_eq!(snap([52, 60, 70], &[[50, 60, 70], [50, 60, 70]], 12), Some([52, 60, 70]));
        assert_eq!(snap([52, 60, 70], &[], 12), Some([52, 60, 70]));
        // Of three colours the nearest is taken, also when it comes last or between the others.
        for colours in [[[60; 3], [55; 3], [51; 3]], [[60; 3], [51; 3], [55; 3]], [[51; 3], [60; 3], [55; 3]]] {
            assert_eq!(snap([50; 3], &colours, 12), Some([51; 3]));
        }
    }

    #[test]
    fn near_is_told_channel_by_channel() {
        let area = line(&[[12, 0, 0], [13, 0, 0], [200, 212, 200], [0, 0, 13]]);
        assert_eq!(near(area.view(), &[[0; 3], [200; 3]], 12).view().row(0), [[255], [0], [255], [0]]);
        assert_eq!(within(area.view(), [0; 3], 12).view().row(0), [[255], [0], [0], [0]]);
    }

    /// Pixels whose brightness is exactly 3 from the orange's, by the test of the same name in `tests/test_colours.py`: the last bit decides.
    #[test]
    fn a_pixel_exactly_at_a_limit_is_told_as_python_tells_it() {
        let orange = Ink { colour: [0, 170, 255], light: 3.0, channel: 170, redder: false };
        let cases = [
            ([9, 208, 187], LIGHT, false),
            ([37, 172, 247], LIGHT, false),
            ([16, 199, 202], LIGHT, true),
            ([42, 251, 90], LIGHT, true),
            ([167, 154, 238], LIGHT_MAC, false),
            ([75, 180, 210], LIGHT_MAC, true),
        ];
        for (pixel, sender, fits) in cases {
            assert_eq!(light_off(pixel, orange.colour, Some(sender)) <= 3.0, fits, "{pixel:?}");
            assert_eq!(in_inks(line(&[pixel]).view(), &[orange], Some(sender)).view().pixel(0, 0), Some(if fits { orange.colour } else { NO_COLOUR }));
        }
        for pixel in [[43, 236, 99], [83, 241, 94], [118, 225, 92]] {
            assert_eq!(restored(line(&[pixel]).view(), &[(orange.colour, 170)], 3.0).view().pixel(0, 0), Some(NO_COLOUR));
        }
        // By rows Python adds in another order: the first of these pixels would not fit by the order of `restored`, and the second would.
        assert_eq!(restored_by_rows(line(&[[86, 41, 42]]).view(), &[[76, 47, 24]], 22, 3.0).view().pixel(0, 0), Some([76, 47, 24]));
        assert_eq!(restored_by_rows(line(&[[86, 58, 35]]).view(), &[[83, 55, 32]], 22, 3.0).view().pixel(0, 0), Some(NO_COLOUR));
    }

    /// The orange of a class that can wear an item, as the descriptions' reader has it. Both answers are those of Python's `in_inks`.
    #[test]
    fn an_ink_that_must_be_redder_does_not_fit_a_pixel_as_blue_as_it_is_red() {
        let orange = Ink { colour: [0, 102, 255], light: 3.0, channel: 140, redder: true };
        let told = |pixel| in_inks(line(&[pixel]).view(), &[orange], None).view().pixel(0, 0);
        assert_eq!((told([115, 128, 115]), told([114, 128, 115])), (Some(NO_COLOUR), Some(orange.colour)));
    }

    #[test]
    fn a_picture_as_sent_is_the_one_python_makes() {
        let picture = Pixels::by_rows(2, 2, |n, into| into.copy_from_slice(&if n == 0 { [[10, 20, 200], [0, 170, 255]] } else { [[255; 3], [30, 90, 60]] }));
        let sent = |down, across| as_sent(picture.view(), down, across).view().rows().flatten().copied().collect::<Vec<_>>();
        assert_eq!(sent(0, 0), [[7, 28, 174], [31, 169, 246], [242, 252, 254], [23, 86, 75]]);
        assert_eq!(sent(0, 1), [[15, 25, 181], [75, 158, 252], [249, 251, 255], [44, 81, 84]]);
        assert_eq!(sent(1, 0), [[11, 32, 157], [46, 171, 237], [235, 248, 255], [12, 84, 88]]);
        assert_eq!(sent(1, 1), [[21, 29, 164], [86, 161, 248], [244, 246, 255], [33, 78, 100]]);
    }
}
