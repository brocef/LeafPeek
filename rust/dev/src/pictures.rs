//! PNG files as the pixels that the reader takes.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use picture::Pixels;
use png::{BitDepth, ColorType, Compression, Decoder, Encoder, Filter, Transformations};

use python::sha256;

/// The pixels of a PNG file as `cv2.imdecode(…, cv2.IMREAD_COLOR)` gives them: blue, green, red. What a file says of transparency is left out, and
/// a grey picture has its one value three times.
pub fn decoded(data: &[u8]) -> Result<Pixels, String> {
    let mut decoder = Decoder::new(std::io::Cursor::new(data));
    decoder.set_transformations(Transformations::EXPAND | Transformations::STRIP_16);
    let mut reader = decoder.read_info().map_err(|error| error.to_string())?;
    let mut bytes = vec![0; reader.output_buffer_size().ok_or("the picture is too large")?];
    let info = reader.next_frame(&mut bytes).map_err(|error| error.to_string())?;
    bytes.truncate(info.buffer_size());
    let values = match info.color_type {
        ColorType::Rgb => bytes.as_chunks::<3>().0.iter().map(|&[red, green, blue]| [blue, green, red]).collect(),
        ColorType::Rgba => bytes.as_chunks::<4>().0.iter().map(|&[red, green, blue, _]| [blue, green, red]).collect(),
        ColorType::Grayscale => bytes.iter().map(|&grey| [grey; 3]).collect(),
        ColorType::GrayscaleAlpha => bytes.as_chunks::<2>().0.iter().map(|&[grey, _]| [grey; 3]).collect(),
        ColorType::Indexed => return Err("the colours of its palette were not put in".to_string()),
    };
    Pixels::new(info.height as usize, info.width as usize, values).ok_or("its size does not fit its pixels".to_string())
}

/// The file's bytes. The error has no name of a file in it, since that of a recorded picture may say something of a player.
pub fn bytes(path: &Path) -> Result<Vec<u8>, String> {
    std::fs::read(path).map_err(|error| format!("the file cannot be read: {error}"))
}

/// Prints a checksum of the pixels of each file, in the order blue, green, red, row by row.
pub fn tell(files: &[PathBuf]) -> Result<(), String> {
    for file in files {
        let pixels = decoded(&bytes(file)?)?;
        let values: Vec<u8> = pixels.view().rows().flatten().flatten().copied().collect();
        println!("{} {} {} {}", sha256::of(&values), pixels.height(), pixels.width(), file.display());
    }
    Ok(())
}

/// The pixels as a PNG file that nothing is packed in: large, and read several times as quickly.
fn plain(pixels: &Pixels) -> Result<Vec<u8>, String> {
    let size = |length: usize| u32::try_from(length).map_err(|error| error.to_string());
    let mut data = Vec::new();
    let mut encoder = Encoder::new(&mut data, size(pixels.width())?, size(pixels.height())?);
    encoder.set_color(ColorType::Rgb);
    encoder.set_depth(BitDepth::Eight);
    encoder.set_compression(Compression::NoCompression);
    encoder.set_filter(Filter::NoFilter);
    let values: Vec<u8> = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue]).collect();
    let mut writer = encoder.write_header().map_err(|error| error.to_string())?;
    writer.write_image_data(&values).map_err(|error| error.to_string())?;
    writer.finish().map_err(|error| error.to_string())?;
    Ok(data)
}

/// Writes these pictures again below `to`, as `plain` gives them, for who reads the same ones very often.
pub fn unpack(names: &BTreeSet<String>, root: &Path, to: &Path) -> Result<(), String> {
    for name in names {
        let file = to.join(name);
        std::fs::create_dir_all(file.parent().unwrap_or(to)).map_err(|error| error.to_string())?;
        std::fs::write(&file, plain(&decoded(&bytes(&root.join(name))?)?)?).map_err(|error| error.to_string())?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use picture::Pixels;

    use super::{decoded, plain};

    #[test]
    fn an_unpacked_picture_has_the_same_pixels() -> Result<(), String> {
        let values: Vec<[u8; 3]> = (0..35).map(|n| [n, 7 * n, 255 - n]).collect();
        let pixels = Pixels::new(5, 7, values).ok_or("the size does not fit")?;
        let again = decoded(&plain(&pixels)?)?;
        assert_eq!((again.height(), again.width()), (5, 7));
        assert!(again.view().rows().eq(pixels.view().rows()));
        Ok(())
    }
}
