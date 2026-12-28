//! A colour picture as shades of grey.

use crate::{Mask, Pixels, View};

/// How bright each pixel is, as `cv2.cvtColor(…, cv2.COLOR_BGR2GRAY)` tells it: shares of blue, green and red in 32,768ths, rounded.
pub fn grey(picture: View<'_>) -> Mask {
    Pixels::by_rows(picture.height(), picture.width(), |row, into| {
        for (into, &[blue, green, red]) in into.iter_mut().zip(picture.row(row)) {
            *into = [((3735 * u32::from(blue) + 19235 * u32::from(green) + 9798 * u32::from(red) + 16384) >> 15) as u8];
        }
    })
}
