//! Reads and writes a text packed with gzip, as the larger answer books are.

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

/// The text packed. The same text gives the same bytes on every system: no time and no system stands in them.
pub fn packed_text(text: &str) -> Vec<u8> {
    const HEAD: [u8; 10] = [0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 2, 255];
    let packed = miniz_oxide::deflate::compress_to_vec(text.as_bytes(), 9);
    let length = text.len() as u32; // the format keeps the last 32 bits
    [&HEAD[..], &packed, &crc32fast::hash(text.as_bytes()).to_le_bytes(), &length.to_le_bytes()].concat()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn what_is_packed_is_read_again() -> Result<(), String> {
        let folder = std::env::temp_dir().join(format!("leafpeek-gzip-{}", std::process::id()));
        let said = |error: std::io::Error| error.to_string();
        std::fs::create_dir_all(&folder).map_err(said)?;
        let (file, told) = (folder.join("book.jsonl.gz"), "{\"a\": 1}\n".repeat(1000));
        std::fs::write(&file, packed_text(&told)).map_err(said)?;
        let read = text(&file);
        std::fs::remove_dir_all(&folder).map_err(said)?;
        assert_eq!(read?, told);
        Ok(())
    }
}
