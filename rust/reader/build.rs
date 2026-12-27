//! Unpacks the templates (small pictures of the game's artwork) while LeafPeek is built, from where Python has them. So the program needs no code
//! that unpacks PNG files, and a template that is missing or broken stops the build and not the reading.
//!
//! Each `<name>.png` becomes `<name>.pixels` in the build's own folder: height and width in 4 bytes each, lowest first, then the pixels row by
//! row as blue, green, red, which is what `leafpeek.frames.pictures.read` gives in Python. The forms of the mouse pointer's hand, in the folder
//! `pointer-hand`, have a fourth value, how solid the pixel is, and are named `pointer-hand-<name>.pixels`. `src/templates.rs` reads all that.

use std::error::Error;
use std::fs::{self, File};
use std::io::BufReader;
use std::path::{Path, PathBuf};

const TEMPLATES: &str = "../../leafpeek/builtin/templates";

fn main() -> Result<(), Box<dyn Error>> {
    let from = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR")?).join(TEMPLATES);
    let to = PathBuf::from(std::env::var("OUT_DIR")?);
    println!("cargo::rerun-if-changed=build.rs");
    for (folder, before, solid) in [(from.clone(), "", false), (from.join("pointer-hand"), "pointer-hand-", true)] {
        println!("cargo::rerun-if-changed={}", folder.display());
        for file in fs::read_dir(folder)? {
            let file = file?.path();
            if file.extension().is_some_and(|its| its == "png") {
                let name = file.file_stem().and_then(|name| name.to_str()).ok_or("a file without a name")?;
                fs::write(to.join(format!("{before}{name}.pixels")), unpacked(&file, solid)?)?;
            }
        }
    }
    Ok(())
}

/// `solid`: whether each pixel's fourth value is wanted, too.
fn unpacked(file: &Path, solid: bool) -> Result<Vec<u8>, Box<dyn Error>> {
    let mut decoder = png::Decoder::new(BufReader::new(File::open(file)?));
    // Palettes and fewer than 8 bits become plain values of 8 bits.
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = decoder.read_info()?;
    let mut values = vec![0; reader.output_buffer_size().ok_or("too large")?];
    let frame = reader.next_frame(&mut values)?;
    let mut pixels = Vec::new();
    pixels.extend_from_slice(&frame.height.to_le_bytes());
    pixels.extend_from_slice(&frame.width.to_le_bytes());
    for pixel in values.get(..frame.buffer_size()).ok_or("too short")?.chunks_exact(frame.color_type.samples()) {
        match pixel {
            [red, green, blue, alpha] if solid => pixels.extend([*blue, *green, *red, *alpha]),
            _ if solid => return Err("a hand that does not say where it is solid".into()),
            [grey] | [grey, _] => pixels.extend([*grey; 3]),
            // How see-through a pixel is does not count, as with OpenCV's IMREAD_COLOR.
            [red, green, blue] | [red, green, blue, _] => pixels.extend([*blue, *green, *red]),
            _ => return Err("an unknown kind of pixel".into()),
        }
    }
    Ok(pixels)
}
