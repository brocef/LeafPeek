//! What a message may at most hold and cost: too large for the book, or not to be seen in an answer. After `tests/test_parts.py` and
//! `tests/test_parts_timing.py`.

use std::sync::Arc;
use std::time::{Duration, Instant};

use leafpeek_frames::parts::{Head, Held, checksum, numbered, pixels_of};
use miniz_oxide::deflate::compress_to_vec_zlib;
use picture::Pixels;

fn chunk(kind: &[u8], data: &[u8]) -> Vec<u8> {
    let named = [kind, data].concat();
    [&(data.len() as u32).to_be_bytes(), named.as_slice(), &crc32fast::hash(&named).to_be_bytes()].concat()
}

/// A PNG of this size with three or four channels, whose chunks between its header and its end are these.
fn png(width: usize, height: usize, channels: usize, chunks: &[u8]) -> Vec<u8> {
    let kind = if channels == 4 { 6 } else { 2 };
    let header = [&(width as u32).to_be_bytes()[..], &(height as u32).to_be_bytes(), &[8, kind, 0, 0, 0]].concat();
    [b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", &header).as_slice(), chunks, &chunk(b"IEND", b"")].concat()
}

/// Rows without a filter, of values that hardly repeat.
fn noise(width: usize, height: usize, channels: usize, seed: u32) -> Vec<u8> {
    let mut state = seed;
    let mut next = || {
        state = state.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (state >> 24) as u8
    };
    (0..height).flat_map(|_| std::iter::once(0).chain((0..width * channels).map(|at| if at % 4 == 3 && channels == 4 { 255 } else { next() })).collect::<Vec<_>>()).collect()
}

fn why(png: &[u8], width: usize, height: usize) -> String {
    pixels_of(png, width, height).map_or_else(|why| why.to_string(), |_| "taken".to_owned())
}

fn quickest(mut act: impl FnMut()) -> Duration {
    let one = |_| {
        let began = Instant::now();
        act();
        began.elapsed()
    };
    (0..5).map(one).min().unwrap_or_default()
}

#[test]
fn the_longest_png_and_the_most_chunks_are_taken_and_one_more_is_not() {
    let data = chunk(b"IDAT", &compress_to_vec_zlib(&noise(20, 10, 3, 1), 6));
    let longest = 20 * 10 * 3 + 64 * 1024;
    let with_text = |length: usize| png(20, 10, 3, &[chunk(b"tEXt", &vec![b'a'; length]), data.clone()].concat());
    let room = longest - with_text(0).len();
    assert_eq!(with_text(room).len(), longest);
    assert_eq!(why(&with_text(room), 20, 10), "taken");
    assert_eq!(why(&with_text(room + 1), 20, 10), "its PNG is longer than its pixels");

    let data = chunk(b"IDAT", &compress_to_vec_zlib(&vec![0; 400 * (1 + 400 * 3)], 6));
    let with_chunks = |count: usize| png(400, 400, 3, &[chunk(b"tEXt", b"").repeat(count), data.clone()].concat());
    assert_eq!(why(&with_chunks(10_000 - 3), 400, 400), "taken");
    assert_eq!(why(&with_chunks(10_000 - 2), 400, 400), "its PNG has more than 10000 chunks");
}

#[test]
fn a_side_longer_than_python_s_decoder_takes_is_refused() {
    let line = |width: usize| png(width, 1, 3, &chunk(b"IDAT", &compress_to_vec_zlib(&vec![0; 1 + 3 * width], 6)));
    assert_eq!(why(&line(1_000_000), 1_000_000, 1), "taken");
    assert_eq!(why(&line(1_000_001), 1_000_001, 1), "its PNG must have 1000001 x 1 pixels");
}

/// Threads of the host have small stacks, and what a stranger's browser sends must not end the program.
#[test]
fn a_deeply_nested_head_is_refused_on_a_thread_with_a_small_stack() -> std::io::Result<()> {
    let read = || {
        ["[", "{\"a\":"].map(|open| {
            let head = open.repeat(1000 / open.len());
            Head::read(&[&(head.len() as u32).to_be_bytes(), head.as_bytes()].concat()).is_err()
        })
    };
    // Windows needs a little more than 512 KB for it, and gives no thread less than the 1 MB of the first one
    let small = if cfg!(windows) { 1024 * 1024 } else { 512 * 1024 };
    let refused = std::thread::Builder::new().stack_size(small).spawn(read)?.join();
    assert_eq!(refused.ok(), Some([true, true]));
    Ok(())
}

/// Python must do it in 20 ms. Here only that the work ends early: a hundred times what is allowed would take seconds.
#[test]
fn timing_a_picture_made_to_take_long_is_refused_soon() {
    let (width, height) = (1280, 720);
    let hidden = chunk(b"IDAT", &compress_to_vec_zlib(&vec![0; height * (1 + 3 * width) + 100_000_000], 9));
    for (chunks, wrong) in [(chunk(b"IDAT", b"").repeat(200_000), "chunks"), (hidden, "does not have the length")] {
        let png = png(width, height, 3, &chunks);
        assert!(why(&png, width, height).contains(wrong), "{}", why(&png, width, height));
        let took = quickest(|| assert!(pixels_of(&png, width, height).is_err()));
        assert!(took < Duration::from_millis(500), "{took:?}");
    }
}

/// Noise in four channels is the most that a picture can hold. Python must take one in 60 ms, of the half a second until the next.
#[test]
fn timing_the_dearest_picture_is_taken_in_time() {
    let (width, height) = (1280, 720);
    let message = |on: Option<u32>, places: Option<u32>, seed: u32| {
        let null = |value: Option<u32>| value.map_or("null".to_owned(), |value| value.to_string());
        let head = format!("{{\"picture\": 1, \"on\": {}, \"start\": [0, 0], \"exact\": false, \"places\": {}, \"strip\": 0}}", null(on), null(places));
        let data = chunk(b"IDAT", &compress_to_vec_zlib(&noise(width, height, 4, seed), 1));
        [&(head.len() as u32).to_be_bytes(), head.as_bytes(), &png(width, height, 4, &data)].concat()
    };
    let places: Vec<_> = ["a", "b", "c", "d"].repeat(4).into_iter().map(|name| (name, (0, 0, 1280, 720))).collect();
    let mut held = Held::default();
    held.full(Arc::new(Pixels::by_rows(2 * height, 2 * width, |_, _| ())));
    let whole = message(None, None, 1);
    let first = quickest(|| {
        let taken = Head::read(&whole).and_then(|(head, png, _)| held.take(&head, png, None, Some(2)));
        assert!(taken.is_ok(), "{:?}", taken.err());
    });
    let before = held.pixels().map(|pixels| checksum(pixels));
    let part = message(before, Some(1), 2);
    let next = quickest(|| {
        let mut held = held.clone();
        let taken = Head::read(&part).and_then(|(head, png, _)| held.take(&head, png, Some(&places), Some(2)));
        assert!(taken.is_ok(), "{:?}", taken.err());
    });
    println!("a first whole in {first:?}, a part with 16 places in {next:?}");
    assert!(first.max(next) < Duration::from_millis(500), "{first:?}, {next:?}");
}

fn message(head: &str, rest: &[u8]) -> Vec<u8> {
    [&(head.len() as u32).to_be_bytes(), head.as_bytes(), rest].concat()
}

#[test]
fn a_head_says_what_is_wrong_with_it() {
    let read = |length: u32| {
        let head = b"{\"picture\": 1}";
        numbered(&[&length.to_be_bytes(), head.as_slice()].concat()).map_err(|why| why.to_string()).map(|(picture, rest)| (picture, rest.len()))
    };
    assert_eq!(read(14), Ok((1, 0)));
    assert!(read(0x0100_0000 + 14).is_err_and(|why| why.starts_with("its head must have 1 to "))); // all four bytes of its length count
    let other = numbered(&message("{\"other\": 1}", b"")).map(|(picture, _)| picture).map_err(|why| why.to_string());
    assert_eq!(other, Err("its head must have exactly these keys: picture".to_owned()));

    let head = |on: &str, places: &str| {
        let text = format!("{{\"picture\": 1, \"on\": {on}, \"start\": null, \"exact\": false, \"places\": {places}, \"strip\": 0}}");
        Head::read(&message(&text, b"")).map(|(head, ..)| (head.on, head.places)).map_err(|why| why.to_string())
    };
    assert_eq!(head("0", "1"), Ok((Some(0), Some(1))));
    assert!(head("0", "0").is_err_and(|why| why.starts_with("its `places` must be")));
}

#[test]
fn a_png_s_header_says_what_is_wrong_with_it() {
    let data = chunk(b"IDAT", &compress_to_vec_zlib(&noise(20, 10, 3, 1), 6));
    let right = png(20, 10, 3, &data);
    let changed = |at: usize, value: u8| {
        let mut png = right.clone();
        png.get_mut(at).into_iter().for_each(|byte| *byte = value);
        why(&png, 20, 10)
    };
    assert_eq!(why(&right, 20, 10), "taken");
    let (kind, size) = ("its PNG must have 8 bits for each of three or four channels, and not be interlaced", "its PNG must have 20 x 10 pixels");
    assert_eq!(changed(15, b'X'), kind); // the last letter of IHDR
    assert_eq!(changed(16, 1), size); // the first byte of the width, and of the height
    assert_eq!(changed(20, 1), size);
    assert_eq!(why(right.get(..31).unwrap_or_default(), 20, 10), kind); // cut off within the header's checksum
    assert_eq!(why(&png(20, 0, 3, &data), 20, 0), "its PNG must have 20 x 0 pixels");
    assert_eq!(why(&png(0, 10, 3, &data), 0, 10), "its PNG must have 0 x 10 pixels");
}
