//! Near colours, for pictures that come through a browser's screen sharing: their colours are near the game's, never exact. Python:
//! `leafpeek/engine/colours.py`. Every colour is blue, green, red.

use crate::{Mask, Pixels, View};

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
fn distance(a: [u8; 3], b: [u8; 3]) -> u8 {
    a.iter().zip(b).map(|(a, b)| a.abs_diff(b)).max().unwrap_or(0)
}

/// Each pixel changed by itself.
fn each<const N: usize>(area: View<'_>, change: impl FnMut([u8; 3]) -> [u8; N]) -> Pixels<N> {
    let values = area.rows().flatten().copied().map(change).collect();
    Pixels::new(area.height(), area.width(), values).unwrap_or_default()
}

fn mask(area: View<'_>, fits: impl Fn([u8; 3]) -> bool) -> Mask {
    each(area, |pixel| [if fits(pixel) { 255 } else { 0 }])
}

/// A copy in which each pixel at most `limit` from its nearest colour, in the channel that is farthest off, takes that colour. The others are kept,
/// and so is a pixel equally near two of the colours, since it cannot be told which it is. Code that compares exact colours can then read the copy.
/// Python: `snapped`.
pub fn snapped(area: View<'_>, colours: &[[u8; 3]], limit: u8) -> Pixels {
    each(area, |pixel| {
        let (mut nearest, mut second, mut chosen) = (u16::MAX, u16::MAX, pixel);
        for &colour in colours {
            let off = u16::from(distance(pixel, colour));
            if off < nearest {
                (second, nearest, chosen) = (nearest, off, colour);
            } else {
                second = second.min(off);
            }
        }
        if nearest <= u16::from(limit) && nearest < second { chosen } else { pixel }
    })
}

/// Which pixels are at most `limit` from this colour in every channel. Python: `within`.
pub fn within(area: View<'_>, colour: [u8; 3], limit: u8) -> Mask {
    near(area, &[colour], limit)
}

/// Which pixels are at most `limit` from one of these colours in every channel. Python: `near`.
pub fn near(area: View<'_>, colours: &[[u8; 3]], limit: u8) -> Mask {
    mask(area, |pixel| colours.iter().any(|&colour| distance(pixel, colour) <= limit))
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
pub fn brightness([blue, green, red]: [u8; 3]) -> f64 {
    0.0722 * f64::from(blue) + 0.7152 * f64::from(green) + 0.2126 * f64::from(red)
}
