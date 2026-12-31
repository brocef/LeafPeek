//! What the site hands over and what it gets back.
//!
//! **A request** is one line of JSON from the site, `length` and `free`, and then so many bytes that came from the page. `free` is how many bytes are free on the disk
//! of the data folder, or a text that says why nobody knows. The page's bytes are 4 with the length of the head (little-endian), the head as JSON, and the pixels, if any:
//! blue, green, red, row by row, 3 bytes each, with nothing between two rows.
//!
//! **The head** holds `ask`, the plugin's `collect` as it is; with a picture `picture`, which holds `width`, `height`, `time` and `age` (seconds since the last look at
//! it); and for a report `readings`, the text of `readings.json`.
//!
//! **An answer** is one line of JSON: `answers`, the messages for the plugin. For bytes that are no request it also holds `wrong`, and nothing was done.

use std::io::{BufRead, Read};
use std::path::PathBuf;
use std::sync::mpsc::channel;
use std::sync::{Arc, Mutex};

use files::Files;
use host::collecting::tasks::Sort;
use host::collecting::{TaskCollector, results};
use host::core::locked;
use picture::Pixels;
use types::{Json, Object};

use crate::given::{Picture, Shown};

/// Bytes that have to be free on the disk; a picture of 2560x1440 is 11 MB before it is packed.
const LEAST_FREE: i64 = 1_000_000_000;
/// The most bytes that a request may have. A picture of 5120x2880, with twice as many points each way as most screens, is 44 MB.
const MOST: u64 = 128 * 1024 * 1024;
/// The most bytes of a head. The largest `readings.json` of a real report has 91 KB. As a tree JSON takes many times its length, so a longer one is not even read.
const LONGEST_HEAD: usize = 1_000_000;
/// The longest side of a picture, in pixels.
const LONGEST: i64 = 16_384;

pub struct Keeper {
    pub collector: TaskCollector,
    pub shown: Arc<Shown>,
    pub files: Arc<dyn Files>,
    pub task_files: PathBuf,
    /// The collector's sort of pictures.
    pub pictures: Sort,
}

/// What a page asks.
struct Request {
    ask: Json,
    picture: Option<Picture>,
}

/// How many bytes follow, and how many are free on the disk or why that is not known. The error is the site's fault, and nothing after it can be told apart.
fn announced(line: &str) -> Result<(u64, Result<i64, String>), String> {
    let line = Json::parse(line).map_err(|_| "a request has to begin with a line of JSON".to_owned())?;
    let length = line.get("length").and_then(Json::whole).and_then(|length| u64::try_from(length).ok()).ok_or("a request's first line has to say its length")?;
    let free = line.get("free");
    let unknown = || free.and_then(Json::text).unwrap_or("the site did not say").to_owned();
    Ok((length, free.and_then(Json::whole).ok_or_else(unknown)))
}

/// The page's bytes as a request, or what is wrong with them.
fn understood(bytes: &[u8]) -> Result<Request, &'static str> {
    let cut = "the request is cut off";
    let (length, rest) = bytes.split_first_chunk::<4>().ok_or(cut)?;
    let length = u32::from_le_bytes(*length) as usize;
    let (head, pixels) = rest.split_at_checked(length).ok_or(cut)?;
    if length > LONGEST_HEAD {
        return Err("the head is too long");
    }
    let head = std::str::from_utf8(head).ok().and_then(|head| Json::parse(head).ok()).ok_or("the head is no JSON")?;
    let ask = head.get("ask").filter(|ask| matches!(ask, Json::Object(_))).cloned().ok_or("the head has to say what is asked")?;
    let Some(about) = head.get("picture").filter(|about| **about != Json::Null) else {
        return if pixels.is_empty() { Ok(Request { ask, picture: None }) } else { Err("there are pixels, and the head tells of no picture") };
    };
    let side = |name| about.get(name).and_then(Json::whole).filter(|side| (1..=LONGEST).contains(side)).map(|side| side as usize);
    let (Some(width), Some(height)) = (side("width"), side("height")) else { return Err("the picture's width and height have to be whole numbers from 1 to 16384") };
    if width * height * 3 != pixels.len() {
        return Err("the picture's size does not fit the number of its bytes");
    }
    let seconds = |name| about.get(name).and_then(Json::number).filter(|seconds| seconds.is_finite() && *seconds >= 0.0);
    let (Some(time), Some(age)) = (seconds("time"), seconds("age")) else { return Err("the picture's time and age have to be seconds") };
    let readings = match head.get("readings").filter(|readings| **readings != Json::Null) {
        None => None,
        Some(readings) => {
            let text = readings.text().ok_or("the readings have to be a text")?;
            let json = Json::parse(text).ok().filter(|json| matches!(json, Json::Object(_))).ok_or("the readings are no JSON")?;
            Some((text.to_owned(), json))
        }
    };
    let mut rows = pixels.chunks_exact(width * 3);
    let pixels = Pixels::by_rows(height, width, |_, row| {
        if let Some(from) = rows.next() {
            row.as_flattened_mut().copy_from_slice(from);
        }
    });
    Ok(Request { ask, picture: Some(Picture { pixels, time, age, readings }) })
}

impl Keeper {
    /// Does one request after another until the input ends. A request that is cut off by its end is not done.
    pub fn to_the_end(&self, input: &mut dyn BufRead, answer: &dyn Fn(Json)) -> Result<(), String> {
        let broken = |error: std::io::Error| format!("the site's requests cannot be read: {error}");
        loop {
            let mut line = String::new();
            input.read_line(&mut line).map_err(broken)?;
            if !line.ends_with('\n') {
                return Ok(());
            }
            let (length, free) = announced(&line)?;
            let wrong = |why: &str| Json::from(Object::new().with("answers", Json::List(Vec::new())).with("wrong", why));
            if length > MOST {
                if std::io::copy(&mut input.take(length), &mut std::io::sink()).map_err(broken)? < length {
                    return Ok(());
                }
                answer(wrong("the request is too large"));
                continue;
            }
            let mut bytes = Vec::new();
            if (input.take(length).read_to_end(&mut bytes).map_err(broken)? as u64) < length {
                return Ok(());
            }
            answer(match understood(&bytes) {
                Err(why) => wrong(why),
                Ok(request) => {
                    drop(bytes); // the picture has a copy of its own
                    Object::new().with("answers", Json::List(self.done(request, &free))).into()
                }
            });
        }
    }

    /// Does it to its end. What is refused here writes nothing, not even a line of the events.
    fn done(&self, Request { ask, picture }: Request, free: &Result<i64, String>) -> Vec<Json> {
        let mut answers = Vec::new();
        let ask = match self.refused(&ask, picture.as_ref(), free) {
            None => ask,
            Some(why) => {
                let of = |name| ask.get(name).cloned().unwrap_or_else(|| "".into());
                let refused = Object::new().with("type", "collected").with("task", of("task")).with("kind", of("kind")).with("status", "refused").with("name", of("name"));
                let refused = refused.with("text", why);
                answers.push(match ask.get("number") {
                    Some(number) => refused.with("number", number.clone()).into(),
                    None => refused.into(),
                });
                Object::new().with("type", "collect").with("kind", "tasks").into()
            }
        };
        self.shown.show(picture);
        // Whoever still has something to say holds the sender, on whichever thread. So the answers are all there when the last one let go of it
        let (tell, told) = channel();
        let tell = Mutex::new(tell);
        self.collector.ask(&ask, Arc::new(move |one| _ = locked(&tell).send(one)));
        answers.extend(told);
        self.shown.show(None);
        answers
    }

    /// Why this is not passed on to the collector.
    fn refused(&self, ask: &Json, picture: Option<&Picture>, free: &Result<i64, String>) -> Option<String> {
        let text = |name| ask.get(name).and_then(Json::text).unwrap_or_default();
        let (kind, task) = (text("kind"), text("task"));
        if matches!(kind, "tasks" | "stop") {
            return None;
        }
        match free {
            Err(why) => return Some(format!("nothing is saved, since nobody knows how much of the disk is free: {why}")),
            Ok(free) if *free < LEAST_FREE => return Some(format!("nothing is saved, since only {} MB of the disk are free; 1 GB has to be", free / 1_000_000)),
            Ok(_) => {}
        }
        // They are saved as the page wrote them, so what they say of the picture has to be true
        let of = |readings: &Json| readings.get("pictures").and_then(Json::text) == Some(self.pictures.word());
        if picture.and_then(|picture| picture.readings.as_ref()).is_some_and(|(_, readings)| !of(readings)) {
            return Some(format!("nothing is saved, since the readings do not say that the picture's sort is {}", self.pictures.word()));
        }
        // The collector refuses a name of another form in its own words
        let known = |task: &str| self.files.about(&self.task_files.join(format!("{task}.yaml"))).is_ok_and(|about| !about.folder);
        (kind != "report" && results::is_task(task) && !known(task)).then(|| format!("there is no task file {task}.yaml"))
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    fn bytes(head: &str, pixels: &[u8]) -> Vec<u8> {
        [&(head.len() as u32).to_le_bytes(), head.as_bytes(), pixels].concat()
    }

    const PICTURE: &str = r#"{"ask": {"kind": "capture"}, "picture": {"width": 5, "height": 3, "time": 7.5, "age": 0.25}}"#;

    #[test]
    fn a_picture_comes_out_as_it_went_in_without_a_byte_between_its_rows() {
        let pixels: Vec<u8> = (1..=45).collect();
        let request = understood(&bytes(PICTURE, &pixels)).ok().unwrap();
        assert_eq!(request.ask.written(), r#"{"kind": "capture"}"#);
        let picture = request.picture.unwrap();
        assert_eq!((picture.pixels.width(), picture.pixels.height(), picture.time, picture.age), (5, 3, 7.5, 0.25));
        let view = picture.pixels.view();
        let read: Vec<u8> = (0..3).flat_map(|row| view.row(row).as_flattened().to_vec()).collect();
        assert_eq!(read, pixels);
    }

    #[test]
    fn what_is_no_request_is_said_and_never_taken_for_another() {
        let of = |head: &str, count: usize| understood(&bytes(head, &vec![0; count])).err();
        let with = |from: &str, to: &str| of(&PICTURE.replace(from, to), 45);
        assert_eq!(of(PICTURE, 45), None);
        for count in [0, 44, 46, 48, 60] {
            assert_eq!(of(PICTURE, count), Some("the picture's size does not fit the number of its bytes"));
        }
        for (from, to) in
            [("h\": 5", "h\": 0"), ("h\": 5", "h\": -5"), ("h\": 5", "h\": 5.5"), ("h\": 5", "h\": 16385"), (r#""width": 5, "#, ""), ("t\": 3", "t\": 4611686018427387904")]
        {
            assert_eq!(with(from, to), Some("the picture's width and height have to be whole numbers from 1 to 16384"), "{to}");
        }
        for (from, to) in [("0.25", "-1"), ("0.25", "\"a\""), (r#""time": 7.5, "#, "")] {
            assert_eq!(with(from, to), Some("the picture's time and age have to be seconds"), "{to}");
        }
        assert_eq!(with(r#""picture""#, r#""readings": "[1]", "picture""#), Some("the readings are no JSON"));
        assert_eq!(with(r#""picture""#, r#""readings": 1, "picture""#), Some("the readings have to be a text"));
        assert_eq!(of(r#"{"ask": {}}"#, 1), Some("there are pixels, and the head tells of no picture"));
        assert_eq!(of(r#"{"ask": 1}"#, 0), Some("the head has to say what is asked"));
        assert_eq!(of("{", 0), Some("the head is no JSON"));
        let whole = bytes(PICTURE, &[]);
        for end in [0, 3, 4, whole.len() - 1] {
            assert_eq!(understood(whole.get(..end).unwrap()).err(), Some("the request is cut off"), "{end} bytes");
        }
        assert_eq!(understood(&[255; 60]).err(), Some("the request is cut off"));
        // No JSON either, so it is not even read
        assert_eq!([LONGEST_HEAD, LONGEST_HEAD + 1].map(|length| of(&"x".repeat(length), 0)), [Some("the head is no JSON"), Some("the head is too long")]);
    }

    #[test]
    fn the_sites_line_says_how_long_and_how_much_is_free() {
        assert_eq!(announced(r#"{"length": 7, "free": 5}"#), Ok((7, Ok(5))));
        assert_eq!(announced(r#"{"length": 7, "free": "no such disk"}"#), Ok((7, Err("no such disk".to_owned()))));
        for free in ["{\"length\": 7}", "{\"length\": 7, \"free\": null}", "{\"length\": 7, \"free\": 1.5}"] {
            assert_eq!(announced(free), Ok((7, Err("the site did not say".to_owned()))));
        }
        for line in ["", "7", "{\"length\": -1}", "{\"length\": \"7\"}", "{"] {
            assert!(announced(line).is_err(), "{line}");
        }
    }
}
