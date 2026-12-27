//! Reads a text file, also one packed with gzip, as the larger answer books are.

use std::path::Path;

/// The packed part of a gzip file: what stands between its head and its last 8 bytes, and how long the text is, to its last 32 bits. None when it is none.
fn packed(file: &[u8]) -> Option<(&[u8], u32)> {
    let flags = *file.get(3)?;
    let mut at = 10;
    if flags & 4 != 0 {
        at += 2 + usize::from(*file.get(at)?) + 256 * usize::from(*file.get(at + 1)?);
    }
    for named in [8, 16] {
        if flags & named != 0 {
            at += file.get(at..)?.iter().position(|byte| *byte == 0)? + 1; // the name of the file, and a remark
        }
    }
    if flags & 2 != 0 {
        at += 2;
    }
    let end = file.len().checked_sub(8)?;
    let length = file.get(end + 4..)?.try_into().ok()?;
    Some((file.get(at..end)?, u32::from_le_bytes(length)))
}

pub fn text(file: &Path) -> Result<String, String> {
    let wrong = |why: &str| format!("{}: {why}", file.display());
    let bytes = std::fs::read(file).map_err(|error| wrong(&error.to_string()))?;
    let bytes = if bytes.starts_with(&[0x1f, 0x8b, 8]) {
        let (packed, length) = packed(&bytes).ok_or_else(|| wrong("the gzip file is cut off"))?;
        let bytes = miniz_oxide::inflate::decompress_to_vec(packed).map_err(|error| wrong(&error.to_string()))?;
        if bytes.len() as u32 != length {
            return Err(wrong("the gzip file is damaged"));
        }
        bytes
    } else {
        bytes
    };
    String::from_utf8(bytes).map_err(|_| wrong("this is no UTF-8"))
}
