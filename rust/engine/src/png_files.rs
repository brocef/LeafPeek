//! PNG files as pixels and back. Follows `decode_png` in `leafpeek/engine/inputs.py`, and `read` and `write` in `leafpeek/frames/pictures.py`.

use std::io::Cursor;

use picture::Pixels;
use png::{BitDepth, ColorType, Decoder, Encoder, Transformations};

const SIGNATURE: &[u8] = b"\x89PNG\r\n\x1a\n";
/// Pixels in a picture that is handed over; a small file can hold a huge picture.
pub const LARGEST: usize = 16_000_000;

/// The pixels of a PNG that a program hands over. The error says why it is refused.
pub fn handed_over(data: &[u8]) -> Result<Pixels, String> {
    if !data.starts_with(SIGNATURE) {
        return Err("a picture must be a PNG; others blur the game's letters".to_owned());
    }
    let side = |at: usize| data.get(at..at + 4).unwrap_or_default().iter().fold(0_u64, |number, byte| number << 8 | u64::from(*byte));
    let (width, height) = (side(16), side(20));
    if width.saturating_mul(height) > LARGEST as u64 {
        return Err(format!("a picture of {width} x {height} is too large")); // before unpacking it
    }
    decoded(data).ok_or_else(|| "this is not a picture that can be read".to_owned())
}

/// The blue-green-red pixels of a PNG, or None when it cannot be read. What it says of transparency is left out, and a grey picture has its one value
/// three times, as OpenCV gives it.
pub fn decoded(data: &[u8]) -> Option<Pixels> {
    let mut decoder = Decoder::new(Cursor::new(data));
    decoder.set_transformations(Transformations::EXPAND | Transformations::STRIP_16);
    let mut reader = decoder.read_info().ok()?;
    let mut bytes = vec![0; reader.output_buffer_size()?];
    let info = reader.next_frame(&mut bytes).ok()?;
    reader.finish().ok()?; // a file that is cut off behind its pixels is none to OpenCV either
    bytes.truncate(info.buffer_size());
    let values = match info.color_type {
        ColorType::Rgb => bytes.as_chunks::<3>().0.iter().map(|&[red, green, blue]| [blue, green, red]).collect(),
        ColorType::Rgba => bytes.as_chunks::<4>().0.iter().map(|&[red, green, blue, _]| [blue, green, red]).collect(),
        ColorType::Grayscale => bytes.iter().map(|&grey| [grey; 3]).collect(),
        ColorType::GrayscaleAlpha => bytes.as_chunks::<2>().0.iter().map(|&[grey, _]| [grey; 3]).collect(),
        ColorType::Indexed => return None,
    };
    Pixels::new(info.height as usize, info.width as usize, values)
}

/// The pixels as a PNG file. The bytes are not those that OpenCV writes, the pixels are.
pub fn encoded(pixels: &Pixels) -> Result<Vec<u8>, String> {
    let side = |length: usize| u32::try_from(length).map_err(|error| error.to_string());
    let mut data = Vec::new();
    let mut encoder = Encoder::new(&mut data, side(pixels.width())?, side(pixels.height())?);
    encoder.set_color(ColorType::Rgb);
    encoder.set_depth(BitDepth::Eight);
    let values: Vec<u8> = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue]).collect();
    let mut writer = encoder.write_header().map_err(|error| error.to_string())?;
    writer.write_image_data(&values).and_then(|()| writer.finish()).map_err(|error| error.to_string())?;
    Ok(data)
}
