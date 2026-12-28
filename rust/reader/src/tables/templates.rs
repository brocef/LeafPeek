//! The small pictures that the readers compare the game's picture with. `build.rs` reads the PNG files that lie beside the Python code.

use picture::{Mask, Pixels};

/// A picture held in the program, as the PNG file has it: with one value for each pixel, with three (blue, green, red), or with four, of
/// which the last is 0 where the picture is see-through.
#[derive(Debug, Clone, Copy)]
pub struct Picture {
    pub height: usize,
    pub width: usize,
    channels: usize,
    values: &'static [u8],
}

impl Picture {
    /// The picture in colours, without what it says of see-through pixels, as `leafpeek.frames.pictures.read` gives it.
    pub fn colours(&self) -> Pixels<3> {
        self.each(|pixel| match *pixel {
            [blue, green, red, ..] => [blue, green, red],
            [grey, ..] => [grey; 3],
            [] => [0; 3],
        })
    }

    /// A picture that the file has in grey, with its one value for each pixel. Of one in colours it would be the first value.
    pub fn grey(&self) -> Mask {
        self.each(|pixel| [pixel.first().copied().unwrap_or(0)])
    }

    /// The picture with the fourth value; 255 where the file has none.
    pub fn with_see_through(&self) -> Pixels<4> {
        self.each(|pixel| match *pixel {
            [blue, green, red, solid] => [blue, green, red, solid],
            [blue, green, red] => [blue, green, red, 255],
            [grey, ..] => [grey, grey, grey, 255],
            [] => [0; 4],
        })
    }

    fn each<const N: usize>(&self, pixel: impl Fn(&[u8]) -> [u8; N]) -> Pixels<N> {
        let values: Vec<_> = self.values.chunks_exact(self.channels.max(1)).map(pixel).collect();
        // The build script takes height, width and values from one file, so they fit; a wrong size would give a picture that nothing looks like
        Pixels::new(self.height, self.width, values).unwrap_or_default()
    }
}

include!(concat!(env!("OUT_DIR"), "/pictures.rs"));
