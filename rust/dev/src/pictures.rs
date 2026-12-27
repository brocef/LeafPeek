//! PNG files as the pixels that the reader takes.

use std::path::{Path, PathBuf};

use picture::Pixels;
use png::{ColorType, Decoder, Transformations};

use crate::sha256;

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
