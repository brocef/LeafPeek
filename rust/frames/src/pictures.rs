//! Picture files. Follows `leafpeek/frames/pictures.py`, but for formats other than PNG, which LeafPeek writes nowhere: a picture of the game that lost
//! detail is of no use.

use std::io;
use std::path::Path;

use engine::png_files::{decoded, encoded};
use files::Files;
use picture::Pixels;

use crate::Problem;

/// The picture in the file, or None when the file is missing, empty or not a PNG.
pub fn read(files: &dyn Files, path: &Path) -> Option<Pixels> {
    decoded(&files.read(path).ok()?)
}

/// Writes the picture as a PNG. The error says that it cannot be made or the file cannot be written.
pub fn write(files: &dyn Files, path: &Path, pixels: &Pixels) -> Result<(), Problem> {
    write_packed(files, path, || encoded(pixels))
}

/// The same for a picture that `packed` makes into a PNG.
pub(crate) fn write_packed(files: &dyn Files, path: &Path, packed: impl FnOnce() -> Result<Vec<u8>, String>) -> Result<(), Problem> {
    let refused = |suffix: &str, why: &str| {
        let text = format!("could not make a {suffix} picture for {}: {why}", path.display());
        Problem::File(path.to_path_buf(), io::Error::other(text))
    };
    if let Some(other) = path.extension().filter(|suffix| !suffix.eq_ignore_ascii_case("png")) {
        return Err(refused(&format!(".{}", other.to_string_lossy()), "pictures are written as PNG alone"));
    }
    let data = packed().map_err(|why| refused(".png", &why))?;
    files.write(path, &data).map_err(Problem::with(path))
}
