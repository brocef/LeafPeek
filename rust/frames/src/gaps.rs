//! What a recording says of pictures that were left out, so that nobody takes the gap for the game's, and what a part says of it that is cut from the
//! recording. Python's recordings have no gaps.
//!
//! It is a `note` like the player's own, with its text in `text`. The fields beside that hold the same for a cut, whose part has seconds of its own.

use python::json::repr_number;
use types::{Json, Object};

use crate::Problem;
use crate::recording::{Writer, number};
use crate::waiting::Gap;

/// Why the pictures were left out, when they had no room any more.
pub(crate) const SLOW: &str = "the disk was too slow";

/// How many were left out, or None where the part begins in the middle of them.
const LEFT_OUT: &str = "left_out";
/// The time of the last of them.
const UNTIL: &str = "until";
const BECAUSE: &str = "because";

fn fields(pictures: Option<i64>, until: f64, because: &str) -> Object {
    let to = repr_number(until);
    let says = match pictures {
        None => format!("this part begins in a gap: pictures were left out up to {to} seconds"),
        Some(1) => format!("1 picture was left out from here to {to} seconds"),
        Some(count) => format!("{count} pictures were left out from here to {to} seconds"),
    };
    let fields = Object::new().with("text", format!("{says}, because {because}; the game itself went on"));
    fields.with(LEFT_OUT, pictures.map_or(Json::Null, Json::Whole)).with(UNTIL, until).with(BECAUSE, because)
}

/// Says in the recording that these pictures are not in it.
pub(crate) fn note(writer: &Writer, gap: &Gap, because: &str) -> Result<(), Problem> {
    let count = i64::try_from(gap.pictures).unwrap_or(i64::MAX);
    writer.entry("note", fields(Some(count), python::rounded(gap.to - writer.start(), 4), because), Some(gap.from))
}

/// The entry as a part has it that begins at `start`, still with the time of the whole recording. None when the entry tells of no gap, or of one that is over
/// by then: the part then has it only if its time lies in the part.
pub(crate) fn in_part(entry: &Json, start: f64) -> Result<Option<Json>, Problem> {
    let (Some(until), Some(because)) = (entry.get(UNTIL).and_then(Json::number), entry.get(BECAUSE).and_then(Json::text)) else { return Ok(None) };
    if entry.get("type").and_then(Json::text) != Some("note") || until < start {
        return Ok(None);
    }
    let time = number(entry, "t")?;
    let pictures = entry.get(LEFT_OUT).and_then(Json::whole).filter(|_| time >= start);
    let mut entry = entry.object().cloned().unwrap_or_default().with("t", time.max(start));
    entry.update(fields(pictures, python::rounded(until - start, 4), because));
    Ok(Some(entry.into()))
}
