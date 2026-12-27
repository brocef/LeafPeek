//! A colour picture as shades of grey.

use crate::{Mask, Pixels, View};

/// How bright each pixel is, as `cv2.cvtColor(…, cv2.COLOR_BGR2GRAY)` tells it: shares of blue, green and red in 32,768ths, rounded.
pub fn grey(picture: View<'_>) -> Mask {
    let mut values = Vec::with_capacity(picture.height() * picture.width());
    for row in picture.rows() {
        values.extend(row.iter().map(|&[blue, green, red]| [((3735 * u32::from(blue) + 19235 * u32::from(green) + 9798 * u32::from(red) + 16384) >> 15) as u8]));
    }
    Pixels::new(picture.height(), picture.width(), values).unwrap_or_default()
}
