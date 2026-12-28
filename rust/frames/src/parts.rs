//! Pictures of the game sent as differences: what changed since the picture before, in all of it or only in named places (docs/design.md, section
//! 5.5, "Sending less"). Follows `leafpeek/frames/parts.py`.
//!
//! A browser on the internet cannot send every picture whole. It sends one whole, and then only differences: for each value of each pixel, new less
//! old, modulo 256. The picture sent is the interface at its normal size, so one of a doubled interface is halved first. `Held` keeps the picture they
//! add up to, and gives the engine what it reads: a picture of the full size, black wherever nothing was sent.
//!
//! What comes in is written by a stranger's browser. Each limit is checked before the work it limits, and whatever comes in is either taken or
//! `Refused`.

use std::fmt;
use std::sync::Arc;

use engine::png_files;
use miniz_oxide::inflate::TINFLStatus;
use miniz_oxide::inflate::core::inflate_flags::{TINFL_FLAG_HAS_MORE_INPUT, TINFL_FLAG_PARSE_ZLIB_HEADER, TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF};
use miniz_oxide::inflate::core::{DecompressorOxide, decompress};
use picture::{Area, Pixels};
pub use reader::analysis::Parts;
use types::{Json, Place};

/// Bytes.
const LONGEST_HEAD: usize = 1000;
/// Of a PNG; walking more takes long, and a browser writes one for every few kilobytes.
const MOST_CHUNKS: usize = 10_000;
/// Pixels; Python's decoder takes no more.
const LONGEST_SIDE: usize = 1_000_000;
/// Bytes that a PNG may have beyond those of its raw pixels.
const ROOM: usize = 64 * 1024;
const SIGNATURE: &[u8] = b"\x89PNG\r\n\x1a\n";
/// Where the first chunk behind the signature ends, which is the header.
const HEADER_END: usize = 33;
/// The highest byte that names a filter, before each row of a PNG.
const LAST_FILTER: u8 = 4;
/// The largest number of a picture; the largest whole number that JavaScript holds exactly.
const LARGEST_NUMBER: u64 = (1 << 53) - 1;
const HEAD_KEYS: [&str; 6] = ["picture", "on", "start", "exact", "places", "strip"];

/// A message that is not taken, and why.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Refused(pub String);

impl fmt::Display for Refused {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.write_str(&self.0)
    }
}

impl std::error::Error for Refused {}

fn refused<T>(why: impl Into<String>) -> Result<T, Refused> {
    Err(Refused(why.into()))
}

/// The number that these bytes write, the highest first, as `int.from_bytes(…, "big")`. Fewer than four bytes are a smaller number.
fn number(bytes: &[u8]) -> usize {
    bytes.iter().fold(0, |found, &byte| found << 8 | usize::from(byte))
}

/// The bytes from `start` to `end`, cut off where there are fewer, as a slice in Python.
fn slice(bytes: &[u8], start: usize, end: usize) -> &[u8] {
    bytes.get(start..end.min(bytes.len())).unwrap_or_default()
}

/// A whole number of at least `least` and at most `most`: not `true`, and not `5.0`. Follows `_whole_number`. One beyond 64 bits counts as the largest
/// that has 64: nobody asks for a picture's places with such a number.
fn whole_number(value: &Json, least: u64, most: u64) -> Option<u64> {
    let found = match value {
        Json::Whole(number) => u64::try_from(*number).ok()?,
        Json::Huge(digits) if !digits.starts_with('-') => digits.parse().unwrap_or(u64::MAX),
        _ => return None,
    };
    (least..=most).contains(&found).then_some(found)
}

/// What a message's head says, which must have exactly these keys, and the rest of the message. The head is 4 bytes with its length, then JSON. The
/// key `picture` is always there: the number its sender gave the picture of the game, the same when that picture is sent again. Follows `_read_head`.
fn read_head<'a>(content: &'a [u8], keys: &[&str]) -> Result<(u64, Json, &'a [u8]), Refused> {
    let end = number(slice(content, 0, 4)).saturating_add(4);
    if !(5..=content.len().min(4 + LONGEST_HEAD)).contains(&end) {
        return refused(format!("its head must have 1 to {LONGEST_HEAD} bytes, within the message"));
    }
    let Ok(found) = Json::parse_bytes(slice(content, 4, end)) else { return refused("its head is not JSON that can be read") };
    if !found.object().is_some_and(|object| object.len() == keys.len() && keys.iter().all(|key| object.has(key))) {
        return refused(format!("its head must have exactly these keys: {}", keys.join(", ")));
    }
    let Some(picture) = found.get("picture").and_then(|picture| whole_number(picture, 0, LARGEST_NUMBER)) else {
        return refused(format!("its `picture` must be a whole number from 0 to {LARGEST_NUMBER}"));
    };
    Ok((picture, found, slice(content, end, content.len())))
}

/// The number of the picture that a full-size picture's message shows, or that one without a picture means, and what follows its head.
pub fn numbered(content: &[u8]) -> Result<(u64, &[u8]), Refused> {
    read_head(content, &["picture"]).map(|(picture, _, rest)| (picture, rest))
}

/// What a message with a difference says of its picture.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Head {
    /// The number its sender gave the picture of the game.
    pub picture: u64,
    /// The checksum of the picture it builds on; None for a first whole, which builds on nothing.
    pub on: Option<u32>,
    /// As in `Parts`.
    pub start: Option<(usize, usize)>,
    pub exact: bool,
    /// The number under which its places were asked for; None for a whole.
    pub places: Option<u64>,
    /// How many bytes at the message's end are the check strip's PNG.
    pub strip: usize,
}

impl Head {
    /// The head of a message, its PNG and its check strip's (empty for none).
    pub fn read(content: &[u8]) -> Result<(Self, &[u8], &[u8]), Refused> {
        let (picture, found, rest) = read_head(content, &HEAD_KEYS)?;
        // None for a value that is not taken, and Some(None) for null
        let value = |key: &str| found.get(key).unwrap_or(&Json::Null);
        let or_null = |key: &str, least: u64, most: u64| if value(key).is_null() { Some(None) } else { whole_number(value(key), least, most).map(Some) };
        let Some(on) = or_null("on", 0, u64::from(u32::MAX)) else { return refused("its `on` must be a checksum or null") };
        let Some(start) = start_of(value("start")) else { return refused("its `start` must be two numbers, each 0 or 1, or null") };
        let Some(exact) = value("exact").truth().filter(|exact| !exact || start == Some((0, 0))) else {
            return refused("its `exact` must be true or false, and true only with the start [0, 0]");
        };
        let Some(places) = or_null("places", 1, u64::MAX).filter(|places| places.is_none() || on.is_some()) else {
            return refused("its `places` must be the number they were asked for with, or null, and null in a first whole");
        };
        let strip = whole_number(value("strip"), 0, rest.len() as u64).filter(|&strip| strip == 0 || places.is_none() && start.is_some());
        let Some(strip) = strip.map(|strip| strip as usize) else {
            return refused("its `strip` must be a number of bytes within the message, and 0 in a part and at normal size");
        };
        let (png, strip_png) = rest.split_at_checked(rest.len() - strip).unwrap_or((rest, &[]));
        Ok((Self { picture, on: on.map(|on| on as u32), start, exact, places, strip }, png, strip_png))
    }
}

/// Where the blocks of a doubled interface begin, as a head says it: Some(None) for null, None for what is neither that nor two numbers.
fn start_of(value: &Json) -> Option<Option<(usize, usize)>> {
    if value.is_null() {
        return Some(None);
    }
    let one = |value: &Json| whole_number(value, 0, 1).map(|number| number as usize);
    if let [down, across] = value.list()? { Some(Some((one(down)?, one(across)?))) } else { None }
}

/// The CRC-32 of a picture: row by row, each pixel as blue, green and red.
pub fn checksum(pixels: &Pixels) -> u32 {
    let mut sum = crc32fast::Hasher::new();
    pixels.view().rows().for_each(|row| sum.update(row.as_flattened()));
    sum.finalize()
}

/// The blue-green-red pixels of a PNG that must have this size. Only its header, its pixel data and its end reach the decoder, and only when nothing in
/// them is damaged.
pub fn pixels_of(png: &[u8], width: usize, height: usize) -> Result<Pixels, Refused> {
    if !png.starts_with(SIGNATURE) {
        return refused("its picture is not a PNG");
    }
    let header = slice(png, SIGNATURE.len(), HEADER_END);
    // By a PNG's kind of colour: red, green and blue, without and with how opaque a pixel is
    let colour = match header.get(17) {
        Some(2) => Some(3),
        Some(6) => Some(4),
        _ => None,
    };
    let Some(colour) = colour
        .filter(|_| slice(header, 0, 8) == b"\0\0\0\x0dIHDR" && header.len() == HEADER_END - SIGNATURE.len() && header.get(16) == Some(&8) && slice(header, 18, 21) == b"\0\0\0")
    else {
        return refused("its PNG must have 8 bits for each of three or four channels, and not be interlaced");
    };
    if (number(slice(header, 8, 12)), number(slice(header, 12, 16))) != (width, height) || width == 0 || height == 0 || width.max(height) > LONGEST_SIDE {
        return refused(format!("its PNG must have {width} x {height} pixels"));
    }
    if png.len() > width * height * colour + ROOM {
        return refused("its PNG is longer than its pixels");
    }
    let (data, end) = chunks(png)?;
    let whole = |chunk: &[u8]| chunk.split_last_chunk::<4>().is_some_and(|(rest, sum)| crc32fast::hash(slice(rest, 4, rest.len())) == u32::from_be_bytes(*sum));
    if ![header].iter().chain(&data).chain([&end]).all(|chunk| whole(chunk)) {
        return refused("one of its PNG's checksums is wrong");
    }
    check_data(&data, 1 + width * colour, height)?;
    let needed = [&[slice(png, 0, HEADER_END)], data.as_slice(), &[end]].concat().concat();
    let pixels = png_files::decoded(&needed).filter(|pixels| (pixels.height(), pixels.width()) == (height, width));
    pixels.ok_or_else(|| Refused("its PNG cannot be read".to_owned()))
}

/// The chunks of a PNG behind its header that hold pixel data, and its last one, each with its length, its name and its checksum.
fn chunks(png: &[u8]) -> Result<(Vec<&[u8]>, &[u8]), Refused> {
    let (mut data, mut at) = (Vec::new(), HEADER_END);
    for _ in 1..MOST_CHUNKS {
        let (length, kind) = (number(slice(png, at, at + 4)), slice(png, at + 4, at + 8));
        let after = length.saturating_add(at + 12);
        let Some(chunk) = png.get(at..after) else { return refused("its PNG is cut off") };
        if kind == b"IEND" {
            return if length == 0 && after == png.len() { Ok((data, chunk)) } else { refused("its PNG goes on after its end") };
        }
        if kind == b"IDAT" {
            data.push(chunk);
        }
        at = after;
    }
    refused(format!("its PNG has more than {MOST_CHUNKS} chunks"))
}

/// Refuses pixel data that does not unpack to exactly these rows of so many bytes, or that something follows, or in which a row's first byte names no
/// filter. No more than one byte too many is unpacked. Follows `_check_data`.
fn check_data(chunks: &[&[u8]], row: usize, rows: usize) -> Result<(), Refused> {
    const HOW: u32 = TINFL_FLAG_PARSE_ZLIB_HEADER | TINFL_FLAG_HAS_MORE_INPUT | TINFL_FLAG_USING_NON_WRAPPING_OUTPUT_BUF;
    let needed = row * rows;
    let (mut stream, mut found, mut unpacked) = (Box::<DecompressorOxide>::default(), vec![0; needed + 1], 0);
    let (mut ended, mut unused) = (false, false);
    for chunk in chunks {
        let packed = slice(chunk, 8, chunk.len() - 4);
        if ended {
            if !packed.is_empty() {
                return refused("its PNG has bytes after its pixel data");
            }
            continue;
        }
        let (status, read, written) = decompress(&mut stream, packed, &mut found, unpacked, HOW);
        if (status as i32) < TINFLStatus::Done as i32 {
            return refused("its PNG's pixel data cannot be unpacked");
        }
        let first = unpacked.next_multiple_of(row);
        unpacked += written;
        if found.get(first..unpacked).unwrap_or_default().iter().step_by(row).any(|&filter| filter > LAST_FILTER) {
            return refused("its PNG has a row with a filter that does not exist");
        }
        if unpacked > needed {
            break;
        }
        ended = status == TINFLStatus::Done;
        unused = ended && read < packed.len();
    }
    if unpacked != needed || !ended || unused {
        return refused("its PNG's pixel data does not have the length its size needs");
    }
    Ok(())
}

/// The picture that the next difference is added to, and the size of the game's window.
#[derive(Debug, Clone, Default)]
pub struct Held {
    size: Option<(usize, usize)>,
    pixels: Option<Arc<Pixels>>,
    start: Option<(usize, usize)>,
    exact: bool,
}

impl Held {
    /// The width and height of the last full-size picture taken.
    pub fn size(&self) -> Option<(usize, usize)> {
        self.size
    }

    /// The picture held, with the interface at its normal size; None when nothing is held.
    pub fn pixels(&self) -> Option<&Arc<Pixels>> {
        self.pixels.as_ref()
    }

    /// Holds a full-size picture that was taken.
    pub fn full(&mut self, pixels: Arc<Pixels>) {
        *self = Self { size: Some((pixels.width(), pixels.height())), pixels: Some(pixels), start: None, exact: false };
    }

    /// Holds nothing, as after every refusal: only a full-size picture or a first whole is taken next.
    pub fn empty(&mut self) {
        self.pixels = None;
    }

    /// Adds a message's difference to what is held, and gives the full-size picture for the engine, with how it was made. `places` are those asked for
    /// with the head's number, inside the picture; None when it has no number or nothing is known under it. `scale` is the interface's size in the
    /// full-size pictures, 1 or 2; None when it is not known. After a refusal nothing is held.
    pub fn take(&mut self, head: &Head, png: &[u8], places: Option<&[(&'static str, Place)]>, scale: Option<usize>) -> Result<(Arc<Pixels>, Parts), Refused> {
        let old = self.pixels.take(); // until this one is taken
        let (Some((width, height)), Some(scale)) = (self.size, scale) else {
            return refused("there was no full-size picture yet that shows the interface's size");
        };
        if head.start.is_none() != (scale == 1) {
            return refused("its `start` does not fit the size the interface is drawn at");
        }
        let old = match head.on {
            None => None,
            Some(on) => {
                let Some(old) = old.filter(|old| on == checksum(old)) else { return refused("it builds on a picture that is not the one held") };
                if (head.start, head.exact) != (self.start, self.exact) {
                    return refused("its `start` or `exact` is not that of the picture it builds on");
                }
                Some(old)
            }
        };
        if head.places.is_none() != places.is_none() {
            return refused("its `places` are not known for pictures of this size");
        }
        let (down, across) = head.start.unwrap_or_default();
        let difference = pixels_of(png, width.saturating_sub(across) / scale, height.saturating_sub(down) / scale)?;
        let (new, shown) = match (old, places) {
            (None, _) => both(difference),
            (Some(old), None) => both(sum(&old, &difference)),
            (Some(old), Some(places)) => in_places(&old, &difference, places),
        };
        (self.pixels, self.start, self.exact) = (Some(new), head.start, head.exact);
        let shown = head.start.map_or_else(|| shown.clone(), |start| Arc::new(full_size(&shown, start, width, height)));
        Ok((shown, Parts { start: head.start, exact: head.exact, places: places.map(<[_]>::to_vec) }))
    }
}

/// A picture that is held and shown.
fn both(pixels: Pixels) -> (Arc<Pixels>, Arc<Pixels>) {
    let pixels = Arc::new(pixels);
    (pixels.clone(), pixels)
}

/// Adds the values of a row, modulo 256.
fn add(to: &mut [[u8; 3]], old: &[[u8; 3]], difference: &[[u8; 3]]) {
    let values = old.as_flattened().iter().zip(difference.as_flattened());
    to.as_flattened_mut().iter_mut().zip(values).for_each(|(to, (old, more))| *to = old.wrapping_add(*more));
}

fn sum(old: &Pixels, difference: &Pixels) -> Pixels {
    let (old, more) = (old.view(), difference.view());
    Pixels::by_rows(old.height(), old.width(), |row, to| add(to, old.row(row), more.row(row)))
}

/// The picture held with these places changed, and one that is black beside them. Places can overlap, so each is added to the old picture.
fn in_places(old: &Pixels, difference: &Pixels, places: &[(&'static str, Place)]) -> (Arc<Pixels>, Arc<Pixels>) {
    let (mut new, mut shown) = (old.clone(), Pixels::by_rows(old.height(), old.width(), |_, _| ()));
    for (_, (left, top, width, height)) in places {
        let side = |length: &i64| usize::try_from(*length).unwrap_or_default();
        let area = old.view().cut(Area { top: side(top), left: side(left), height: side(height), width: side(width) }).area();
        let (old, more) = (old.view().cut(area), difference.view().cut(area));
        for row in 0..area.height {
            let across = area.left..area.left + area.width;
            let (Some(to), Some(seen)) = (new.row_mut(area.top + row).get_mut(across.clone()), shown.row_mut(area.top + row).get_mut(across)) else { continue };
            add(to, old.row(row), more.row(row));
            seen.copy_from_slice(to);
        }
    }
    (Arc::new(new), Arc::new(shown))
}

/// The picture with each pixel repeated 2 x 2 from the start, and cut edges like their neighbours. Follows `_full_size`.
pub fn full_size(pixels: &Pixels, (down, across): (usize, usize), width: usize, height: usize) -> Pixels {
    let small = pixels.view();
    let at = |place: usize, start: usize, length: usize| (place.saturating_sub(start) / 2).min(length.saturating_sub(1));
    let from: Vec<usize> = (0..width).map(|column| at(column, across, small.width())).collect();
    Pixels::by_rows(height, width, |row, to| {
        let row = small.row(at(row, down, small.height()));
        to.iter_mut().zip(&from).for_each(|(to, &from)| *to = row.get(from).copied().unwrap_or_default());
    })
}
