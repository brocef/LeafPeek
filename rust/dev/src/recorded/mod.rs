//! Compares recordings, clips, labels and pictures sent as differences with the book that Python wrote (`tools/answers_recordings.py`, which tells its
//! form). Where Rust is to answer otherwise, `differences` names the place and what it answers there.

mod clips;
pub mod differences;
mod folder;
mod parts;
mod world;

use std::path::Path;

use frames::keeping::{capture_key, picture_key};
use frames::labelling;
use frames::sampling::Sampler;
use picture::Pixels;
use types::{Json, Object};

use crate::json_book::same_here;

/// Stands in the book for words that are Python's own or the system's.
const ANY_WORDS: &str = "{Python's words}";

/// Prints how many cases are equal, and those that differ. With `first` it stops at the first that does.
pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("recordings"), Some(1)) {
        return Err("this is no book \"recordings\" of format 1".to_owned());
    }
    let (mut equal, mut different, mut wanted) = (0, Vec::new(), 0);
    for line in lines {
        let case = Json::parse(line)?;
        let field = |name: &str| case.get(name).ok_or_else(|| format!("a case lacks {name}"));
        let (name, given) = (field("case")?.text().unwrap_or_default(), field("given")?);
        let rust = match field("do")?.text().unwrap_or_default() {
            "folder" => folder::answer(given),
            "clips" => clips::answer(given),
            "parts" => parts::answer(given),
            "distinct" => distinct(given),
            "names" => names(given),
            "form" => form(given),
            other => Err(format!("nobody knows how to do {other}")),
        };
        let mut python = field("answer")?.clone();
        wanted += differences::put_into(name, given, &mut python)?;
        let why = rust.map_or_else(Some, |rust| differs(&python, &rust, "answer"));
        if let Some(why) = why {
            println!("DIFFERENT, {name}{}", if show { format!(": {why}") } else { String::new() });
            different.push(name.to_owned());
            if first {
                break;
            }
        } else {
            equal += 1;
        }
    }
    println!("recordings: {equal} cases equal, {} different; {wanted} steps are to differ from Python and do", different.len());
    Ok(different.is_empty() && equal > 0)
}

/// The first place in which the two answers differ, and how.
fn differs(python: &Json, rust: &Json, place: &str) -> Option<String> {
    let unlike = || Some(format!("{place}\n  Python {}\n  Rust   {}", python.written(), rust.written()));
    match (python, rust) {
        (Json::Text(python), Json::Text(rust)) => {
            if says(python, rust) {
                None
            } else {
                unlike()
            }
        }
        (Json::List(ours), Json::List(theirs)) if ours.len() == theirs.len() => {
            ours.iter().zip(theirs).enumerate().find_map(|(at, (python, rust))| differs(python, rust, &format!("{place} {at}")))
        }
        (Json::Object(ours), Json::Object(theirs)) => {
            // An error without words is one of Python's own, which Rust tells in its own words
            let free = !ours.has("words") && raises(ours).is_some_and(|python| raises(theirs).is_some_and(|rust| is_like(python, rust)));
            let left_out = |name: &str| free && ["raises", "words"].contains(&name);
            if theirs.names().any(|name| !ours.has(name) && !left_out(name)) {
                return unlike();
            }
            ours.iter().filter(|(name, _)| !left_out(name)).find_map(|(name, python)| match rust.get(name) {
                Some(rust) => differs(python, rust, &format!("{place} {name}")),
                None => unlike(),
            })
        }
        _ if python == rust => None,
        // Texts have \r\n on Windows, from Python and Rust alike, so that files are larger by one byte for each of their few lines
        (Json::Whole(python), Json::Whole(rust)) if cfg!(windows) && place.ends_with(" bytes") && (1..100).contains(&(rust - python)) => None,
        _ => unlike(),
    }
}

fn raises(answer: &Object) -> Option<&str> {
    answer.get("raises").and_then(Json::text)
}

/// Whether Rust's kind of error stands for this one of Python's.
fn is_like(python: &str, rust: &str) -> bool {
    match rust {
        "ValueError" => ["ValueError", "JSONDecodeError", "UnicodeDecodeError"].contains(&python),
        "Fault" => ["TypeError", "KeyError", "AttributeError", "IndexError", "OverflowError"].contains(&python),
        _ => python == rust,
    }
}

/// Whether the text is that of the book, in which any words can stand for Python's.
fn says(python: &str, rust: &str) -> bool {
    match python.split_once(ANY_WORDS) {
        None => python == rust || same_here(python, rust),
        Some((before, after)) => rust.strip_prefix(before).is_some_and(|rest| rest.ends_with(after)),
    }
}

fn get<'a>(given: &'a Json, name: &str) -> &'a Json {
    given.get(name).unwrap_or(&Json::Null)
}

fn list<'a>(given: &'a Json, name: &str) -> Result<&'a [Json], String> {
    get(given, name).list().ok_or_else(|| format!("{name} is no list"))
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    get(given, name).text().ok_or_else(|| format!("{name} is no text"))
}

fn number(given: &Json, name: &str) -> Result<f64, String> {
    get(given, name).number().ok_or_else(|| format!("{name} is no number"))
}

fn whole<T: TryFrom<i64>>(given: &Json, name: &str) -> Result<T, String> {
    get(given, name).whole().and_then(|number| T::try_from(number).ok()).ok_or_else(|| format!("{name} is no such number"))
}

/// The bytes that hexadecimal digits stand for.
fn bytes(digits: &str) -> Result<Vec<u8>, String> {
    let two = |at: usize| digits.get(at..at + 2).and_then(|two| u8::from_str_radix(two, 16).ok()).ok_or_else(|| "these are no hexadecimal digits".to_owned());
    (0..digits.len()).step_by(2).map(two).collect()
}

fn hexadecimal(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

/// A picture as the book has it.
fn pixels(given: &Json) -> Result<Pixels, String> {
    let values = bytes(text(given, "bgr")?)?;
    Pixels::new(whole(given, "height")?, whole(given, "width")?, values.as_chunks::<3>().0.to_vec()).ok_or_else(|| "the pixels do not fit the size".to_owned())
}

fn told_pixels(pixels: &Pixels) -> Json {
    let values: Vec<u8> = pixels.view().rows().flat_map(|row| row.as_flattened()).copied().collect();
    Object::new().with("width", pixels.width() as i64).with("height", pixels.height() as i64).with("bgr", hexadecimal(&values)).into()
}

/// A value that JSON cannot hold, as text.
fn held(value: Json) -> Json {
    fn is_finite(value: &Json) -> bool {
        match value {
            Json::Fraction(number) => number.is_finite(),
            Json::List(values) => values.iter().all(is_finite),
            Json::Object(fields) => fields.iter().all(|(_, value)| is_finite(value)),
            _ => true,
        }
    }
    if is_finite(&value) { value } else { Object::new().with("json_text", value.written()).into() }
}

fn distinct(given: &Json) -> Result<Json, String> {
    let mut rule = Sampler::new("distinct", number(given, "threshold")?);
    list(given, "pictures")?.iter().map(|one| Ok(rule.offer(&pixels(one)?).into())).collect()
}

/// A time that Rust keeps as one number, such as 20261201201530, in Python's way.
fn iso(time: u64) -> String {
    let part = |by: u64, of: u64| time / by % of;
    let (day, hour) = (part(1_000_000, 100), part(10_000, 100));
    format!("{:04}-{:02}-{day:02}T{hour:02}:{:02}:{:02}", part(10_000_000_000, 10_000), part(100_000_000, 100), part(100, 100), part(1, 100))
}

fn names(given: &Json) -> Result<Json, String> {
    let told = |name: &str| {
        let capture = capture_key(name).map(|(time, _, number)| Json::List(vec![iso(time).into(), number.parse::<i64>().unwrap_or(-1).into()]));
        let picture = picture_key(name).map(|(time, micro, rest)| Json::List(vec![iso(time).into(), i64::from(micro).into(), rest.into()]));
        Json::from(Object::new().with("capture", capture).with("picture", picture))
    };
    list(given, "names")?.iter().map(|name| name.text().map(told).ok_or_else(|| "a name is no text".to_owned())).collect()
}

fn form(given: &Json) -> Result<Json, String> {
    let one = |field: &Json| {
        let [Json::Text(name), Json::Text(text)] = field.list().unwrap_or_default() else { return Err("a field is no pair of texts".to_owned()) };
        Ok(Json::from(match labelling::parse(name, text) {
            Ok(value) => Object::new().with("value", held(value)),
            Err(why) => Object::new().with("raises", "FormError").with("words", why),
        }))
    };
    list(given, "fields")?.iter().map(one).collect()
}
