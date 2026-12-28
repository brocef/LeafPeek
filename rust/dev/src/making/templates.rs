//! `leafpeek-dev build-templates`: the status bar's number templates and labels, from labelled frames (design section 10). Follows
//! `leafpeek/tools/build_templates.py`.
//!
//! The frames must be sharp, at normal size, and labelled. The status bar must be where design section 6.2 puts it in the first one, to the pixel, because its
//! labels ("LV.", "HP", "MP", "EXP") are cut from there.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

use commands::arguments::Given;
use commands::around::Around;
use files::Disk;
use picture::{Area, Mask, Pixels, columns, every_other};
use python::json::repr_text;
use reader::panels::PanelPlace;
use reader::scale::Source;
use reader::status_bar::{learning, locate};
use types::{Json, Object};

use super::Done;
use super::letter_files::{between, read, rows, write};
use super::repository::Repository;
use super::sources::picture;

/// The values that the full build draws on.
const NEEDED: [&str; 7] = ["hp", "hp_max", "mp", "mp_max", "exp", "exp_percent", "level"];
const LEVEL: &str = "level.json";

/// One of the frames given.
struct Labelled<'a> {
    /// As it was given.
    name: &'a str,
    folder: PathBuf,
    frame: &'a str,
}

impl<'a> Labelled<'a> {
    fn new(name: &'a str, around: &Around) -> Result<Self, String> {
        let parts = name.rsplit_once(':').filter(|(recording, frame)| !recording.is_empty() && !frame.is_empty());
        let (recording, frame) = parts.ok_or_else(|| format!("{name}: name each frame as RECORDING:FRAME, for example auto-session-20261204-105026:000123"))?;
        Ok(Self { name, folder: around.recording_path(recording).map_err(|ended| ended.0)?, frame })
    }

    fn picture(&self) -> Result<Pixels, String> {
        let path = self.folder.join("frames").join(format!("{}.png", self.frame));
        picture(&path).ok_or_else(|| format!("{}: no such frame ({})", self.name, path.display()))
    }

    fn label(&self) -> Result<Option<Object>, String> {
        let labels = frames::labels::read(&Disk, &self.folder).map_err(|problem| problem.to_string())?;
        Ok(labels.get(&format!("frames/{}.png", self.frame)).and_then(Json::object).cloned())
    }

    fn no_bar(&self) -> String {
        format!("{}: no status bar", self.name)
    }
}

/// The level's digits: each one's rows.
type Levels = BTreeMap<String, Json>;

fn stored_levels(templates: &Path) -> Result<Levels, String> {
    Ok(read(&templates.join(LEVEL))?.iter().map(|(digit, rows)| (digit.to_owned(), rows.clone())).collect())
}

/// The badge's digits, which the label names, each with its rows.
fn digits(one: &Labelled, pixels: &Pixels, place: &PanelPlace, level: &Json) -> Result<Vec<(String, Json)>, String> {
    let tiles = learning::level(pixels, place).map(|tiles| tiles.to_vec()).unwrap_or_default();
    let level = said(level);
    if tiles.len() != python::count(&level) {
        return Err(format!("{}: the badge shows {} tiles, but the label's level is {level}", one.name, tiles.len()));
    }
    Ok(level.chars().zip(&tiles).map(|(digit, tile)| (digit.to_string(), rows(tile).into())).collect())
}

/// As Python's `str` writes it.
fn said(value: &Json) -> String {
    value.text().map_or_else(|| value.repr(), str::to_owned)
}

/// A number with a comma before every three digits.
pub fn grouped(number: i64) -> String {
    let digits = number.unsigned_abs().to_string();
    let comma = |at: usize| if at > 0 && (digits.len() - at).is_multiple_of(3) { "," } else { "" };
    let grouped: String = digits.char_indices().map(|(at, digit)| format!("{}{digit}", comma(at))).collect();
    if number < 0 { format!("-{grouped}") } else { grouped }
}

/// Adds the level's digits that these labelled frames show to those stored, and keeps every one already there. A frame of a doubled interface is halved when its
/// badge is an exact double. Writes nothing if anything is wrong. Follows `add_levels`.
fn add_levels(frames: &[&str], templates: &Path, around: &Around) -> Result<String, String> {
    let mut levels = stored_levels(templates)?;
    let (mut added, mut confirmed) = (BTreeSet::new(), BTreeSet::new());
    for name in frames {
        let one = Labelled::new(name, around)?;
        let label = one.label()?;
        let level = label.as_ref().and_then(|label| label.get("values")?.get("level")).filter(|level| !level.is_null());
        let (Some(label), Some(level)) = (&label, level) else { return Err(format!("{name}: no label with the level")) };
        if label.get("checked_by").is_none_or(|who| who.is_null() || who.text() == Some("")) {
            return Err(format!("{name}: its label has not been checked by a person"));
        }
        let mut pixels = one.picture()?;
        let mut place = locate(Source::Whole(pixels.view())).ok();
        if place.is_none() && pixels.height() >= 1440 {
            (pixels, place) = halved(&one, &pixels)?;
        }
        for (digit, rows) in digits(&one, &pixels, &place.ok_or_else(|| one.no_bar())?, level)? {
            match levels.get(&digit) {
                Some(stored) if *stored != rows => return Err(format!("{name}: the {} differs from the one already stored", repr_text(&digit))),
                Some(_) => _ = confirmed.insert(digit),
                None => {
                    added.insert(digit.clone());
                    levels.insert(digit, rows);
                }
            }
        }
    }
    write(&templates.join(LEVEL), levels.into_iter().collect())?;
    let list = |digits: Vec<&String>| if digits.is_empty() { "none".to_owned() } else { digits.into_iter().map(String::as_str).collect::<Vec<_>>().join(", ") };
    Ok(format!("level digits added: {}; confirmed: {}", list(added.iter().collect()), list(confirmed.difference(&added).collect())))
}

/// Every other pixel of a picture of a doubled interface, and where the status bar is there. The error: there is none, or the badge would change by it.
fn halved(one: &Labelled, pixels: &Pixels) -> Result<(Pixels, Option<PanelPlace>), String> {
    let half = every_other(pixels.view());
    let place = locate(Source::Whole(half.view())).map_err(|_| format!("{}: no status bar at the frame's own size, nor in the halved picture", one.name))?;
    let (x, y, width, height) = learning::level_part(&place);
    let whole = |number: i64| usize::try_from(number).unwrap_or_default();
    let (top, left, height, width) = (whole(y), whole(x), whole(height), whole(width));
    let badge = pixels.view().cut(Area { top: 2 * top, left: 2 * left, height: 2 * height, width: 2 * width });
    let exact = (0..2 * height).all(|row| (0..2 * width).all(|column| badge.pixel(row, column) == half.view().pixel(top + row / 2, left + column / 2)));
    if !exact {
        return Err(format!("{}: the level badge is not an exact double, so it cannot be halved without changing it", one.name));
    }
    Ok((half, Some(place)))
}

/// Pairs of characters with the gap seen between them, in the order in which they were seen.
type Pairs = Vec<((char, char), i64)>;

/// Each character's empty columns before and after it, from the gap seen between pairs of characters. Only sums can be seen, so one character's `before` is set
/// to 0. Follows `spacing`.
fn spacing(pairs: &Pairs) -> Result<BTreeMap<char, (i64, i64)>, String> {
    let (mut before, mut after) = (BTreeMap::new(), BTreeMap::<char, i64>::new());
    before.extend(pairs.first().map(|((_, second), _)| (*second, 0)));
    for _ in pairs {
        for ((one, next), gap) in pairs {
            if let Some(known) = before.get(next) {
                after.entry(*one).or_insert(gap - known);
            }
            if let Some(known) = after.get(one) {
                before.entry(*next).or_insert(gap - known);
            }
        }
    }
    let of = |sides: &BTreeMap<char, i64>, one: &char, without: i64| sides.get(one).copied().unwrap_or(without);
    let wrong: Object = pairs
        .iter()
        .filter(|((one, next), gap)| of(&after, one, 99) + of(&before, next, 99) != *gap)
        .map(|((one, next), gap)| (format!("{one}{next}"), Json::from(*gap)))
        .collect();
    if !wrong.is_empty() {
        return Err(format!("these gaps between characters do not agree with the others: {}", Json::from(wrong).repr()));
    }
    Ok(before.keys().chain(after.keys()).map(|one| (*one, (of(&before, one, 0), of(&after, one, 0)))).collect())
}

/// What the numbers' texts taught so far.
#[derive(Default)]
struct Numbers {
    shapes: BTreeMap<char, Mask>,
    pairs: Pairs,
}

impl Numbers {
    /// Learns from one text and its ink. The error says what differs from what was seen before.
    fn learn(&mut self, area: &str, text: &str, ink: &Mask) -> Result<(), String> {
        let runs = columns(ink.view());
        if runs.len() != python::count(text) {
            return Err(format!("{area} shows {} characters, but its label is {}", runs.len(), repr_text(text)));
        }
        let mut before: Option<(char, usize)> = None;
        for (letter, run) in text.chars().zip(runs) {
            let shape = between(ink, run.start, run.end);
            if *self.shapes.entry(letter).or_insert_with(|| shape.clone()) != shape {
                return Err(format!("{} in {area} differs from the one already seen", repr_text(&letter.to_string())));
            }
            if let Some((one, end)) = before {
                let gap = (run.start - end) as i64;
                match self.pairs.iter().find(|(pair, _)| *pair == (one, letter)) {
                    Some((_, seen)) if *seen != gap => {
                        return Err(format!("the gap in {} differs from the one already seen", repr_text(&format!("{one}{letter}"))));
                    }
                    Some(_) => {}
                    None => self.pairs.push(((one, letter), gap)),
                }
            }
            before = Some((letter, run.end));
        }
        Ok(())
    }
}

/// Everything anew, but for the level's digits that the frames do not show. Follows `_build`.
fn build(frames: &[&str], templates: &Path, around: &Around) -> Result<String, String> {
    let stored = stored_levels(templates)?;
    let (mut levels, mut numbers, mut labels) = (stored.clone(), Numbers::default(), None);
    for name in frames {
        let one = Labelled::new(name, around)?;
        let pixels = one.picture()?;
        let label = one.label()?.ok_or_else(|| format!("{name}: no label"))?;
        let value = |name: &str| label.get("values").and_then(|values| values.get(name)).filter(|value| !value.is_null());
        let missing: Vec<&str> = NEEDED.into_iter().filter(|name| value(name).is_none()).collect();
        if !missing.is_empty() {
            return Err(format!("{name}: its label has no {}", missing.join(", ")));
        }
        if let Some(format) = value("exp_format").filter(|format| !["", "number_and_percent"].map(Some).contains(&format.text())) {
            return Err(format!("{name}: its label's exp_format is {}; only frames showing the EXP number and percentage can be used", format.repr()));
        }
        labels.get_or_insert_with(|| learning::labels(&pixels)); // written at the end, once every frame has been checked
        let place = locate(Source::Whole(pixels.view())).map_err(|_| one.no_bar())?;
        let text = |name| value(name).map(said).unwrap_or_default();
        let (exp, percent) = (value("exp").and_then(Json::whole), value("exp_percent").and_then(Json::number));
        let (Some(exp), Some(percent)) = (exp, percent) else { return Err(format!("{name}: its label's EXP is no number")) };
        let texts = [
            ("hp", learning::Text::Hp, format!("[{}/{}]", text("hp"), text("hp_max"))),
            ("mp", learning::Text::Mp, format!("[{}/{}]", text("mp"), text("mp_max"))),
            ("exp", learning::Text::Exp, format!("{}[{percent:.2}%]", grouped(exp))),
        ];
        for (area, which, text) in &texts {
            numbers.learn(area, text, &learning::numbers(&pixels, &place, *which)).map_err(|why| format!("{name}: {why}"))?;
        }
        for (digit, rows) in digits(&one, &pixels, &place, value("level").unwrap_or(&Json::Null))? {
            let seen = if stored.contains_key(&digit) { "stored" } else { "already seen" };
            if *levels.entry(digit.clone()).or_insert_with(|| rows.clone()) != rows {
                return Err(format!("{name}: the level digit {} differs from the one {seen}", repr_text(&digit)));
            }
        }
    }
    let space = spacing(&numbers.pairs)?;
    let written = |(letter, shape): (&char, &Mask)| {
        let (before, after) = space.get(letter).copied().unwrap_or_default();
        (letter.to_string(), Json::from(Object::new().with("rows", rows(shape)).with("before", before).with("after", after)))
    };
    let numbers: Object = numbers.shapes.iter().map(written).collect();
    for (name, picture) in labels.into_iter().flatten() {
        frames::pictures::write(&Disk, &templates.join(format!("{name}.png")), &picture).map_err(|problem| problem.to_string())?;
    }
    let digits = levels.keys().map(String::as_str).collect::<Vec<_>>().join(", ");
    let told = format!("{} number characters and level digits {digits} written to {}", numbers.len(), templates.display());
    write(&templates.join("numbers.json"), numbers)?;
    write(&templates.join(LEVEL), levels.into_iter().collect())?;
    Ok(told)
}

pub fn run(given: &Given, around: &Around) -> Done {
    let templates = Repository::new(given).map_err(|refusal| format!("build-templates: {refusal}"))?.templates();
    let frames = given.texts("frames").unwrap_or_default();
    let told = if given.is("levels_only") { add_levels(&frames, &templates, around) } else { build(&frames, &templates, around) };
    println!("{}", told.map_err(|why| format!("build-templates: {why}; nothing was written"))?);
    Ok(0)
}
