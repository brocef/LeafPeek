//! The pixels of one line of the messages, and what they can be. Python asks this of whole arrays with NumPy.

use picture::colours::{brightness, brightness_between};
use picture::{Area, View};

use crate::line_ink::Ink;
use crate::names::ROWS;
use crate::panels::Fault;

pub const WIDTH: usize = 300;
/// Yellow and white, as blue, green, red.
pub const COLOURS: [[f64; 3]; 2] = [[32.0, 255.0, 255.0], [255.0, 255.0, 255.0]];
/// How far ink may be from the range.
const SLACK: f64 = 8.0;
/// How far ink's brightness may be from the range in a browser's picture. It has colour only once for each 2 x 2 block and brightness for each pixel, so
/// ink is taken by brightness there, and yellow told from white by blue alone (`leafpeek/builtin/gain_messages.py` has the measurements).
const BROWSER_SLACK: f64 = 12.0;
/// Yellow ink's blue is at least this far below its brightness; white ink's is nearer.
const BLUE_GAP: f64 = 60.0;

/// The pixels, column by column.
pub struct Line(Vec<[[u8; 3]; ROWS]>);

impl Line {
    /// The line whose first row is `top` of the area.
    pub fn new(area: View, top: usize) -> Result<Self, Fault> {
        let part = area.cut(Area { top, left: 0, height: ROWS, width: WIDTH });
        if (part.height(), part.width()) != (ROWS, WIDTH) {
            return Err(Fault("an area of another size than that of the messages"));
        }
        let mut columns = vec![[[0; 3]; ROWS]; WIDTH];
        for (row, pixels) in part.rows().enumerate() {
            for (column, pixel) in columns.iter_mut().zip(pixels) {
                if let Some(place) = column.get_mut(row) {
                    *place = *pixel;
                }
            }
        }
        Ok(Self(columns))
    }

    /// Which pixels are so.
    pub fn marked(&self, is: impl Fn([u8; 3]) -> bool) -> Ink {
        let bits = |column: &[[u8; 3]; ROWS]| column.iter().enumerate().fold(0, |bits, (row, pixel)| bits | u16::from(is(*pixel)) << row);
        self.0.iter().map(bits).collect()
    }

    /// The pixels where this ink is.
    pub fn under<'a>(&'a self, ink: &'a [u16]) -> impl Iterator<Item = [u8; 3]> + 'a {
        self.0.iter().zip(ink).flat_map(|(column, bits)| column.iter().enumerate().filter(move |(row, _)| bits >> row & 1 == 1).map(|(_, pixel)| *pixel))
    }

    /// Which pixels are brighter than their neighbour down and right by at least so much. None of the lowest row and the last column, which have no such
    /// neighbour.
    pub fn falls(&self, light: impl Fn([u8; 3]) -> f64, least: f64) -> Ink {
        let next = self.0.iter().skip(1);
        let mut ink: Ink = self
            .0
            .iter()
            .zip(next)
            .map(|(column, next)| {
                column.iter().zip(next.iter().skip(1)).enumerate().fold(0, |bits, (row, (one, other))| bits | u16::from(light(*one) - light(*other) >= least) << row)
            })
            .collect();
        ink.resize(self.0.len(), 0);
        ink
    }

    /// How much brighter each pixel of this ink is than its neighbour down and right. The ink has nothing in the lowest row and the last column.
    pub fn drops(&self, ink: &[u16], light: impl Fn([u8; 3]) -> f64) -> Vec<f64> {
        let mut drops = Vec::new();
        for ((column, next), bits) in self.0.iter().zip(self.0.iter().skip(1)).zip(ink) {
            let pairs = column.iter().zip(next.iter().skip(1)).enumerate().filter(|(row, _)| bits >> row & 1 == 1);
            drops.extend(pairs.map(|(_, (one, other))| light(*one) - light(*other)));
        }
        drops
    }
}

/// The lower one of green and red, which is high in yellow and in white ink: `line[..., 1:].min(axis=-1)`.
pub fn faintest([_, green, red]: [u8; 3]) -> f64 {
    f64::from(green.min(red))
}

/// The pixels that can be ink of a colour at a strength, whatever is behind it. Follows `_in_range` and `_in_range_browser`; the numbers are added in the
/// same order.
pub enum Range {
    Own { low: [f64; 3], high: [f64; 3] },
    Browser { low: f64, high: f64, yellow: bool },
}

impl Range {
    pub fn new(colour: [f64; 3], strength: f64, browser: bool) -> Self {
        let highest = |low: f64, slack: f64| low + (1.0 - strength) * 255.0 + slack;
        if browser {
            let low = strength * brightness_between(colour);
            let [blue, green, _] = colour;
            return Self::Browser { low: low - BROWSER_SLACK, high: highest(low, BROWSER_SLACK), yellow: blue < green / 2.0 };
        }
        let low = colour.map(|value| strength * value);
        Self::Own { low: low.map(|low| low - SLACK), high: low.map(|low| highest(low, SLACK)) }
    }

    pub fn holds(&self, pixel: [u8; 3]) -> bool {
        match self {
            Self::Own { low, high } => pixel.map(f64::from).iter().zip(low).zip(high).all(|((value, low), high)| value >= low && value <= high),
            Self::Browser { low, high, yellow } => {
                let (light, blue) = (brightness(pixel), f64::from(pixel[0]));
                light >= *low && light <= *high && if *yellow { blue <= light - BLUE_GAP } else { blue > light - BLUE_GAP }
            }
        }
    }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "gain_messages:WIDTH" => WIDTH,
    "gain_messages:COLOURS" => COLOURS,
    "gain_messages:SLACK" => SLACK,
    "gain_messages:BROWSER_SLACK" => BROWSER_SLACK,
    "gain_messages:BLUE_GAP" => BLUE_GAP,
}
