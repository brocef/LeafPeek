//! The check of a picture that arrives: what arrives is a stranger's file, so it is looked at before anything reads it as a picture, and only a
//! picture written here from its pixels is kept or given out.

use std::io::Cursor;

use miniz_oxide::inflate::TINFLStatus;
use miniz_oxide::inflate::core::inflate_flags::{TINFL_FLAG_COMPUTE_ADLER32, TINFL_FLAG_PARSE_ZLIB_HEADER, TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF};
use miniz_oxide::inflate::core::{DecompressorOxide, decompress};
use png::{BitDepth, ColorType, Decoder, Encoder, Transformations};

/// Bytes a picture file may have; the largest icon of 2026-12-22 has 3,646.
pub const MOST: usize = 64 * 1024;
/// Pixels on a side; the largest icon of 2026-12-22 is 46 x 48.
const LARGEST: u32 = 128;
const SIGNATURE: &[u8] = b"\x89PNG\r\n\x1a\n";

/// Why a file is not used, in LeafPeek's own words: it holds nothing from the file.
pub type BadPicture = &'static str;

pub const TOO_LARGE: BadPicture = "the file is too large";
const CUT: BadPicture = "the picture is cut short";
const UNREADABLE: BadPicture = "the picture cannot be read";

/// A picture's pixels, row by row, each as blue, green, red and opacity, with no colour where nothing can be seen.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Decoded {
    pub width: usize,
    pub height: usize,
    pub data: Vec<u8>,
}

struct Block<'a> {
    kind: [u8; 4],
    content: &'a [u8],
}

fn number(bytes: &[u8]) -> Option<u32> {
    bytes.first_chunk().map(|four| u32::from_be_bytes(*four))
}

/// Every block of a PNG file, each with a correct check sum, and nothing after the last.
fn blocks(data: &[u8]) -> Result<Vec<Block<'_>>, BadPicture> {
    let mut rest = data.strip_prefix(SIGNATURE).ok_or("it is not a PNG picture")?;
    let mut found = Vec::new();
    loop {
        let length = number(rest).ok_or(CUT)? as usize;
        let (body, after) = rest.get(4..).and_then(|rest| rest.split_at_checked(4 + length)).ok_or(CUT)?;
        let sum = number(after).ok_or(CUT)?;
        if crc32fast::hash(body) != sum {
            return Err("the picture is damaged");
        }
        let (kind, content) = body.split_first_chunk().ok_or(CUT)?;
        found.push(Block { kind: *kind, content });
        rest = after.get(4..).unwrap_or_default();
        if kind == b"IEND" {
            return if rest.is_empty() { Ok(found) } else { Err("something follows the picture") };
        }
    }
}

fn block(kind: &[u8; 4], content: &[u8]) -> Vec<u8> {
    let body = [kind, content].concat();
    [&(content.len() as u32).to_be_bytes()[..], &body, &crc32fast::hash(&body).to_be_bytes()].concat()
}

/// A PNG file with only the blocks that hold the picture's pixels: no text, colour profile or animation. Everything is checked here first, sizes before
/// anything is unpacked.
fn checked(data: &[u8]) -> Result<Vec<u8>, BadPicture> {
    if data.len() > MOST {
        return Err(TOO_LARGE);
    }
    let blocks = blocks(data)?;
    let head = blocks.first().filter(|first| first.kind == *b"IHDR" && blocks.iter().filter(|one| one.kind == *b"IHDR").count() == 1);
    let head = head.and_then(|head| <&[u8; 13]>::try_from(head.content).ok()).ok_or("the picture has no proper head")?;
    if blocks.iter().any(|one| one.kind[0] & 0x20 == 0 && ![b"IHDR", b"PLTE", b"IDAT", b"IEND"].contains(&&one.kind)) {
        return Err("the picture has a part that is not known"); // a capital: it may not be passed over
    }
    let [w0, w1, w2, w3, h0, h1, h2, h3, depth, colour, ways @ ..] = *head;
    let (across, down) = (u32::from_be_bytes([w0, w1, w2, w3]), u32::from_be_bytes([h0, h1, h2, h3]));
    if !(1..=LARGEST).contains(&across) || !(1..=LARGEST).contains(&down) {
        return Err("the picture's size is not an icon's");
    }
    let channels = match (depth, colour, ways) {
        (8, 2, [0, 0, 0]) => 3,
        (8, 6, [0, 0, 0]) => 4,
        _ => return Err("the picture is not 8-bit colour, line by line"), // packed and filtered in PNG's one way each, and not interlaced
    };
    let packed = blocks.iter().filter(|one| one.kind == *b"IDAT").map(|one| one.content).collect::<Vec<_>>().concat();
    let line = 1 + across as usize * channels;
    let mut rows = vec![0; line * down as usize + 1]; // never unpacks more than the picture needs, and one byte
    let flags = TINFL_FLAG_PARSE_ZLIB_HEADER | TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF | TINFL_FLAG_COMPUTE_ADLER32;
    let (status, read, made) = decompress(&mut DecompressorOxide::new(), &packed, &mut rows, 0, flags);
    if matches!(status, TINFLStatus::Failed | TINFLStatus::BadParam | TINFLStatus::Adler32Mismatch) {
        return Err("the picture cannot be unpacked");
    }
    let whole = status == TINFLStatus::Done && read == packed.len() && made == line * down as usize;
    rows.truncate(made);
    if !whole || rows.iter().step_by(line).any(|&filter| filter > 4) {
        return Err("the picture does not hold what its head says");
    }
    let clear = blocks.iter().find(|one| one.kind == *b"tRNS" && channels == 3 && one.content.len() == 6);
    let clear = clear.map(|one| block(b"tRNS", one.content)).unwrap_or_default();
    Ok([SIGNATURE, &block(b"IHDR", head), &clear, &block(b"IDAT", &packed), &block(b"IEND", b"")].concat())
}

/// The pixels of a checked file.
pub fn decoded(file: &[u8]) -> Option<Decoded> {
    let mut decoder = Decoder::new(Cursor::new(file));
    decoder.set_transformations(Transformations::EXPAND);
    let mut reader = decoder.read_info().ok()?;
    let mut made = vec![0; reader.output_buffer_size()?];
    let about = reader.next_frame(&mut made).ok()?;
    made.truncate(about.buffer_size());
    let pixels: Vec<[u8; 4]> = match (about.color_type, about.bit_depth) {
        (ColorType::Rgb, BitDepth::Eight) => made.as_chunks::<3>().0.iter().map(|&[r, g, b]| [b, g, r, 255]).collect(),
        (ColorType::Rgba, BitDepth::Eight) => made.as_chunks::<4>().0.iter().map(|&[r, g, b, a]| if a == 0 { [0; 4] } else { [b, g, r, a] }).collect(),
        _ => return None,
    };
    Some(Decoded { width: about.width as usize, height: about.height as usize, data: pixels.concat() })
}

/// The same picture as a new PNG file, written here from its pixels.
pub fn written_again(data: &[u8]) -> Result<Vec<u8>, BadPicture> {
    let mut picture = decoded(&checked(data)?).ok_or(UNREADABLE)?;
    for pixel in picture.data.as_chunks_mut::<4>().0 {
        pixel.swap(0, 2);
    }
    let mut made = Vec::new();
    let mut encoder = Encoder::new(&mut made, picture.width as u32, picture.height as u32);
    encoder.set_color(ColorType::Rgba);
    encoder.set_depth(BitDepth::Eight);
    let done = encoder.write_header().and_then(|mut writer| writer.write_image_data(&picture.data).and_then(|()| writer.finish()));
    done.map(|()| made).map_err(|_| "the picture cannot be written")
}
