//! What the engine learns while playing, and its samples of letters (`tools/answers_engine_learning.py`): after each step what they say, and which files
//! changed.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

use engine::learning::{Areas, Learner, Pointing, Readings, name_learned};
use engine::samples::{Samples, ValueSamples};
use engine::seen::{Around, LearnedPictures, NewItem, SeenItems};
use engine::{Event, Log, png_files};
use files::{Files, Memory};
use picture::{LetterSet, Pixels};
use reader::panels::Fault;
use reader::tables::item_pictures::Fingerprint;
use serde_json::{Map, Value, json};
use types::Reading;

use super::arrays::Array;
use super::engine::{areas, maybe, reading, word};

const NOW: &str = "2026-01-02T03:04:05+00:00";
pub const FOLDER: &str = "/items";

/// Files in memory, whose clock goes on with each look at it.
pub fn around() -> Around {
    let ticks = AtomicU64::new(0);
    let files: Arc<dyn Files> = Arc::new(Memory::new(move || ticks.fetch_add(1, Ordering::Relaxed) as f64));
    let read = files.clone();
    Around { files, read: Arc::new(move |path| read.read(path)), now: Arc::new(|| NOW.to_owned()), log: Log::default() }
}

/// Writes each file, or takes it away.
pub fn write(files: &dyn Files, told: &Value) -> Option<()> {
    let folder = Path::new(FOLDER);
    files.make_folders(folder).ok()?;
    for (name, told) in told.as_object()? {
        let path = folder.join(name);
        match told {
            Value::Null => files.remove(&path).ok()?,
            Value::String(text) => files.write(&path, text.as_bytes()).ok()?,
            told => files.write(&path, &Array::of(told)?.bytes).ok()?,
        }
    }
    Some(())
}

/// The files below a folder: a picture by its pixels, since two programs pack them otherwise, and everything else as text.
fn contents(files: &dyn Files, folder: &Path) -> BTreeMap<String, Value> {
    let mut found = BTreeMap::new();
    for path in files.list(folder).unwrap_or_default() {
        if files.is_folder(&path) {
            let below = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
            found.extend(contents(files, &path).into_iter().map(|(name, it)| (format!("{below}/{name}"), it)));
            continue;
        }
        let data = files.read(&path).unwrap_or_default();
        let picture = path.extension().is_some_and(|ending| ending == "png");
        let told = if picture { json!(png_files::decoded(&data).map(|pixels| Array::from_pixels(&pixels).written())) } else { json!(String::from_utf8_lossy(&data)) };
        found.insert(path.file_name().unwrap_or_default().to_string_lossy().into_owned(), told);
    }
    found
}

/// What changed since the last time; null is gone.
fn since(before: &mut BTreeMap<String, Value>, now: BTreeMap<String, Value>) -> Map<String, Value> {
    let mut changes: Map<_, _> = now.iter().filter(|(name, it)| before.get(*name) != Some(it)).map(|(name, it)| (name.clone(), it.clone())).collect();
    changes.extend(before.keys().filter(|name| !now.contains_key(*name)).map(|name| (name.clone(), Value::Null)));
    *before = now;
    changes
}

fn pictures(arguments: &Map<String, Value>) -> Option<Vec<Pixels>> {
    arguments.get("pictures")?.as_array()?.iter().map(|one| Array::of(one)?.pixels()).collect()
}

fn readings(told: &Value) -> Option<Readings> {
    told.as_object()?.iter().map(|(name, told)| Some((word(name), reading(told)?))).collect()
}

fn letters(told: &Value) -> Option<LetterSet> {
    Some(if told.as_str()? == "windows" { LetterSet::Windows } else { LetterSet::Crossover })
}

/// The slots of the inventory: of the one that takes the place of the one read, or of that.
fn slots(named: Option<Reading>, read: &Readings) -> Value {
    let its = named.as_ref().or(read.get("inventory")).and_then(|reading| reading.value.as_ref());
    if let Some(types::Value::Inventory(inventory)) = its { json!(inventory.slots) } else { Value::Null }
}

fn new(items: &[NewItem]) -> Value {
    json!(items)
}

/// What a step needs of one picture.
struct Given<'a> {
    pixels: &'a Pixels,
    readings: Readings,
    areas: Areas,
}

impl<'a> Given<'a> {
    fn of(pictures: &'a [Pixels], step: &Value, first: usize) -> Option<Self> {
        let pixels = pictures.get(step.get(first)?.as_u64()? as usize)?;
        Some(Self { pixels, readings: readings(step.get(first + 1)?)?, areas: areas(step.get(first + 2)?)? })
    }
}

fn steps(arguments: &Map<String, Value>) -> Option<&[Value]> {
    arguments.get("steps").and_then(Value::as_array).map(Vec::as_slice)
}

/// A fault stands in the answer, so that it is told apart from a step that Rust does not know.
fn or_fault(found: Result<Value, Fault>) -> Value {
    found.unwrap_or_else(|Fault(why)| json!({ "fault": why }))
}

pub fn learner(arguments: &Map<String, Value>) -> Option<Value> {
    let (pictures, around, folder) = (pictures(arguments)?, around(), Path::new(FOLDER));
    write(&*around.files, arguments.get("files")?)?;
    let mut learner = Learner::new(SeenItems::new(folder, around.clone()).ok()?);
    let mut before = contents(&*around.files, folder);
    let text = |told: &Value| maybe(told, |text| text.as_str().map(str::to_owned));
    let fingerprint = |told: &Value| u64::from_str_radix(told.as_str()?, 16).ok().map(Fingerprint);
    let step = |step: &Value| {
        let at = |place: usize| step.get(place);
        Some(match at(0)?.as_str()? {
            "complete" => {
                let Given { pixels, readings, areas } = Given::of(&pictures, step, 1)?;
                or_fault(learner.complete(&Arc::new(pixels.clone()), &readings, &areas, false).map(|(named, found)| json!([slots(named, &readings), new(&found)])))
            }
            "gained" => {
                let event = |told: &Value| {
                    let data = vec![("item", told.get(0)?.as_str()?.into()), ("category", told.get(1)?.as_str()?.into())];
                    Some(Event { kind: "item_gained", stint: 1, time: 0.0, sequence: 1, data, frequent: false })
                };
                new(&learner.gained(&at(1)?.as_array()?.iter().map(event).collect::<Option<Vec<_>>>()?))
            }
            "picture" => {
                let art = maybe(at(2)?, |art| pictures.get(art.as_u64()? as usize))?.map(Pixels::view);
                json!(learner.seen.picture(fingerprint(at(1)?)?, art, text(at(3)?)?.as_deref(), at(4)?.as_bool()?))
            }
            "save" => {
                learner.seen.save().ok()?;
                json!([since(&mut before, contents(&*around.files, folder)), learner.seen.doubted()])
            }
            "unnamed" => learner.seen.unnamed().iter().filter_map(|path| path.file_name()?.to_str()).collect(),
            "waiting" => json!(learner.seen.waiting()),
            "named" => json!(learner.seen.named(fingerprint(at(1)?)?)),
            "add" => json!(learner.seen.add(at(1)?.as_str()?, text(at(2)?)?.as_deref(), word(at(3)?.as_str()?))),
            _ => return None,
        })
    };
    steps(arguments)?.iter().map(step).collect()
}

pub fn learned(arguments: &Map<String, Value>) -> Option<Value> {
    let (pictures, around) = (pictures(arguments)?, around());
    let mut learned = LearnedPictures::new(Path::new(FOLDER), around.clone());
    let step = |step: &Value| {
        if step.get(0)?.as_str()? == "refresh" {
            write(&*around.files, step.get(1)?)?;
            learned.refresh();
            let held: Vec<_> = learned.pictures().iter().map(|picture| json!([picture.fingerprint().to_string(), learned.named(picture.fingerprint())])).collect();
            return Some(json!([held, learned.doubted()]));
        }
        let Given { pixels, readings, areas } = Given::of(&pictures, step, 1)?;
        Some(or_fault(name_learned(pixels, &readings, &areas, &learned, letters(step.get(4)?)?).map(|named| slots(named, &readings))))
    };
    steps(arguments)?.iter().map(step).collect()
}

pub fn pointing(arguments: &Map<String, Value>) -> Option<Value> {
    let (pictures, mut pointing) = (pictures(arguments)?, Pointing::default());
    let step = |step: &Value| {
        let Given { pixels, readings, areas } = Given::of(&pictures, step, 0)?;
        let named = pointing.name(pixels, &readings, &areas, step.get(3)?.as_bool()?, letters(step.get(4)?)?);
        Some(or_fault(named.map(|named| slots(named, &readings))))
    };
    steps(arguments)?.iter().map(step).collect()
}

/// The names' samples and the values', each written before the next step. In a browser there are no threads, and no samples are kept.
pub fn samples(arguments: &Map<String, Value>) -> Option<Value> {
    let (pictures, around, folder) = (pictures(arguments)?, around(), Path::new(FOLDER));
    let (mut names, mut values) = (Samples::new(folder, around.clone()), ValueSamples::new(folder, around.clone()));
    let mut before = BTreeMap::new();
    let without_time = |told: Value| match told {
        Value::String(text) => json!(text.split('\n').filter(|line| !line.starts_with(" \"time\": ")).collect::<Vec<_>>().join("\n")),
        told => told,
    };
    let step = |step: &Value| {
        if step.get(0)?.is_null() {
            names.no_picture();
            return Some(Value::Null);
        }
        let (Given { pixels, readings, areas }, letters) = (Given::of(&pictures, step, 0)?, letters(step.get(3)?)?);
        let kept = names.keep(pixels, &readings, &areas, letters).and_then(|name| Ok((name, values.keep(pixels, &readings, &areas, letters)?)));
        names.wait(Duration::from_secs(10));
        values.wait(Duration::from_secs(10));
        let changes: Map<_, _> = since(&mut before, contents(&*around.files, folder)).into_iter().map(|(name, told)| (name, without_time(told))).collect();
        Some(or_fault(kept.map(|(name, value)| json!([name, value, changes]))))
    };
    steps(arguments)?.iter().map(step).collect()
}
