//! Pictures of moments when reading failed, for finding out why. They show other players' names, so they stay in the data folder. Follows
//! `leafpeek/frames/debug.py`.

use std::path::{Path, PathBuf};

use engine::Picture;
use engine::seen::indented;
use files::as_text;
use picture::Area;
use types::{Json, Object, ReadArea};

use crate::{Problem, Tools, pictures};

/// What failed, by its name, and why, in the order in which it was found.
pub type Failed = [(String, String)];

/// Writes the picture, or with an area only the part that it covers (with no other players' chat in it), and beside it what failed. `folder` is the data
/// folder's `debug`. Gives the picture's path. Follows `save` and `save_area`.
pub fn save(tools: &Tools, seen: &Picture, area: Option<&ReadArea>, failed: &Failed, folder: &Path) -> Result<PathBuf, Problem> {
    let (files, now) = (&*tools.files, (tools.local)());
    let Some((first, _)) = failed.first() else { return Err(Problem::Fault("nothing failed".to_owned())) };
    let path = folder.join(format!("{}-{:06}-{first}.png", now.stamp, now.microsecond));
    files.make_folders(folder).map_err(Problem::with(folder))?;
    match area {
        None => pictures::write(files, &path, &seen.pixels)?,
        Some(area) => {
            let side = |length: i64| usize::try_from(length).unwrap_or_default();
            let place = Area { top: side(area.y), left: side(area.x), height: side(area.height), width: side(area.width) };
            pictures::write(files, &path, &seen.pixels.view().cut(place).copied())?;
        }
    }
    let mut about = Object::new().with("at", now.written).with("size", vec![seen.pixels.width() as i64, seen.pixels.height() as i64]);
    if let Some(area) = area {
        about.set("area", vec![area.x, area.y, area.width, area.height]);
    }
    about.set("failed", failed.iter().map(|(name, why)| (name.as_str(), Json::from(why.as_str()))).collect::<Object>());
    let mut text = String::new();
    indented(&about.into(), Json::written, 0, &mut text);
    let beside = path.with_extension("json");
    files.write(&beside, &as_text(&in_ascii(&text))).map_err(Problem::with(&beside))?;
    Ok(path)
}

/// Every letter beyond ASCII as its code, as `json.dumps` writes a text unless it is told otherwise. Such letters stand only within the texts of JSON.
fn in_ascii(json: &str) -> String {
    let mut found = String::with_capacity(json.len());
    for letter in json.chars() {
        // U+007F is a letter of ASCII, and Python writes it as a code too
        if letter < '\u{7f}' {
            found.push(letter);
        } else {
            letter.encode_utf16(&mut [0; 2]).iter().for_each(|unit| found.push_str(&format!("\\u{unit:04x}")));
        }
    }
    found
}
