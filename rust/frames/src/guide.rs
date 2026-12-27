//! Guides for collecting recordings (`leafpeek collect`): YAML files in the repository's `guides/`, each with its purpose, the set its recording belongs
//! to, and its steps; `guides/example.yaml` shows every field. Follows `leafpeek/frames/guide.py`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use files::{Files, read_text, said as said_of};
use types::{Json, Object};
use yaml::{Data, Id, Item};

use crate::recording::said;
use crate::sampling::DEFAULT_THRESHOLD;

const SETS: [&str; 3] = ["building", "checking", "none"];
const UI_SIZES: [&str; 2] = ["default", "ideal"];
/// How deep a guide's lists may stand in each other. YAML lets a list hold itself, which has no end.
const DEEPEST: usize = 50;

#[derive(Debug, Clone, PartialEq)]
pub struct Step {
    pub id: String,
    pub instructions: String,
    /// The display's settings, with `ui_size` and `filter` always there.
    pub settings: Object,
    /// The width and the height that the game's window should have.
    pub window: Option<(i64, i64)>,
    pub full_screen: bool,
    /// Seconds.
    pub duration: f64,
    /// Pictures a second.
    pub rate: f64,
    /// The rule by which pictures are chosen for labelling: "all" or "distinct".
    pub sample: String,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Guide {
    pub path: PathBuf,
    pub purpose: String,
    pub set: String,
    pub steps: Vec<Step>,
    pub threshold: f64,
}

/// What is wrong with a guide: `Guide` for its author (`GuideError`), or what Python stops with.
#[derive(Debug)]
pub enum Wrong {
    Guide(String),
    Fault(String),
}

fn wrong<T>(why: String) -> Result<T, Wrong> {
    Err(Wrong::Guide(why))
}

/// What the YAML holds, as JSON; a day or a time as its text. A name that is no text cannot be asked for, and is written as Python shows it.
fn json(data: &Data, id: Id, depth: usize) -> Result<Json, Wrong> {
    if depth > DEEPEST {
        return wrong("the guide's lists stand too deep in each other".to_owned());
    }
    Ok(match data.get(id) {
        Item::Null => Json::Null,
        Item::Bool(value) => (*value).into(),
        Item::Whole(value) => value.to_i64().map_or_else(|| Json::Huge(value.to_string()), Json::Whole),
        Item::Float(value) => (*value).into(),
        Item::Text(value) => value.as_str().into(),
        Item::Date(value) => value.to_string().into(),
        Item::DateTime(value) => value.to_string().into(),
        Item::List(values) => values.iter().map(|value| json(data, *value, depth + 1)).collect::<Result<Json, _>>()?,
        Item::Map(pairs) => {
            let pair = |(name, value): &(Id, Id)| Ok((said(&json(data, *name, depth + 1)?), json(data, *value, depth + 1)?));
            pairs.iter().map(pair).collect::<Result<Object, Wrong>>()?.into()
        }
    })
}

/// What Python takes as true where it asks for no more than that.
fn is_something(value: &Json) -> bool {
    match value {
        Json::Null => false,
        Json::Bool(value) => *value,
        Json::Text(text) => !text.is_empty(),
        Json::List(values) => !values.is_empty(),
        Json::Object(fields) => !fields.is_empty(),
        other => other.number() != Some(0.0),
    }
}

/// `value` when it is something, as Python's `value or …`.
fn something(value: Option<&Json>) -> Option<&Json> {
    value.filter(|value| is_something(value))
}

/// `float(value)`; `default` where the guide says nothing.
fn float(value: Option<&Json>, default: f64) -> Result<f64, Wrong> {
    let found = match value {
        None => Some(default),
        Some(Json::Bool(value)) => Some(f64::from(*value)),
        Some(Json::Text(text)) => python::float(text),
        Some(other) => other.number(),
    };
    found.ok_or_else(|| Wrong::Fault(format!("could not convert {} to float", value.map(Json::repr).unwrap_or_default())))
}

/// `int(value)`: None where Python raises an error of the kind that a guide's reader expects.
fn whole(value: &Json) -> Option<i64> {
    match value {
        Json::Whole(number) => Some(*number),
        Json::Bool(value) => Some(i64::from(*value)),
        Json::Fraction(number) if number.is_finite() => Some(number.trunc() as i64),
        Json::Text(text) => python::int(text)?.parse().ok(),
        _ => None,
    }
}

fn stripped(value: &Json) -> String {
    said(value).trim_matches(python::is_space).to_owned()
}

fn step(raw: &Json, number: usize) -> Result<Step, Wrong> {
    let Some(raw) = raw.object() else { return wrong(format!("step {number} must be a mapping of fields")) };
    let needed = |name: &str| something(raw.get(name)).ok_or_else(|| Wrong::Guide(format!("step {number} needs '{name}'")));
    let (id, instructions) = (said(needed("id")?), stripped(needed("instructions")?));
    let bad = |what: &str| Wrong::Guide(format!("step '{id}': {what}"));
    let mut settings = match something(raw.get("settings")) {
        None => Object::new(),
        Some(Json::Object(settings)) => settings.clone(),
        Some(other) => return Err(Wrong::Fault(format!("the settings are {}, and no mapping", other.repr()))),
    };
    for (name, usual) in [("ui_size", "default".into()), ("filter", Json::Null)] {
        if !settings.has(name) {
            settings.set(name, usual);
        }
    }
    let ui_size = settings.get("ui_size").unwrap_or(&Json::Null);
    if !ui_size.text().is_some_and(|size| UI_SIZES.contains(&size)) {
        return Err(bad(&format!("settings.ui_size must be one of {}, not {}", UI_SIZES.join(", "), ui_size.repr())));
    }
    let filter = settings.get("filter").unwrap_or(&Json::Null);
    // To Python 0 and 1 are as good as false and true
    if !(filter.is_null() || filter.truth().is_some() || matches!(filter.number(), Some(0.0 | 1.0))) {
        return Err(bad("settings.filter must be true, false or left out"));
    }
    let window = match raw.get("window") {
        None | Some(Json::Null) => None,
        Some(window) => {
            let side = |name| window.get(name).and_then(whole).ok_or_else(|| bad("window must be {width: <number>, height: <number>}"));
            Some((side("width")?, side("height")?))
        }
    };
    let sample = raw.get("sample").map_or(Some("distinct"), Json::text).filter(|sample| ["all", "distinct"].contains(sample));
    let sample = sample.ok_or_else(|| bad("sample must be 'all' or 'distinct'"))?.to_owned();
    let rate = float(raw.get("rate"), 4.0)?;
    if !(rate > 0.0 && rate <= 10.0) {
        return Err(bad("rate must be above 0 and at most 10"));
    }
    let duration = float(raw.get("duration"), 30.0)?;
    if duration <= 0.0 {
        return Err(bad("duration must be above 0"));
    }
    let full_screen = raw.get("full_screen").is_some_and(is_something);
    Ok(Step { id, instructions, settings, window, full_screen, duration, rate, sample })
}

/// Reads a guide's file.
pub fn load(files: &dyn Files, path: &Path) -> Result<Guide, Wrong> {
    let place = path.display();
    let unread = |why: String| Wrong::Guide(format!("{place} could not be read: {why}"));
    let content = files.read(path).map_err(|error| unread(said_of(&error, path)))?;
    let data = yaml::load(&read_text(&content).map_err(Wrong::Fault)?).map_err(|error| unread(error.to_string()))?;
    let raw = json(&data, data.root, 0)?;
    let Some(raw) = raw.object() else { return wrong(format!("{place} must be a mapping with purpose, set and steps")) };
    let set = raw.get("set").map_or(Some("none"), Json::text).filter(|set| SETS.contains(set));
    let Some(set) = set.map(str::to_owned) else { return wrong(format!("{place}: set must be one of {}", SETS.join(", "))) };
    let steps = match something(raw.get("steps")) {
        None => return wrong(format!("{place} must have at least one step")),
        Some(Json::List(steps)) => steps.iter().zip(1..).map(|(raw, number)| step(raw, number)).collect::<Result<Vec<_>, _>>()?,
        // Python goes through a mapping's names, or a text's letters, and none of them is a step
        Some(Json::Object(_) | Json::Text(_)) => return wrong("step 1 must be a mapping of fields".to_owned()),
        Some(other) => return Err(Wrong::Fault(format!("the steps are {}, and no list", other.repr()))),
    };
    if steps.iter().map(|step| &step.id).collect::<BTreeSet<_>>().len() != steps.len() {
        return wrong(format!("{place}: step ids must be different from each other"));
    }
    let purpose = raw.get("purpose").map(stripped).unwrap_or_default();
    Ok(Guide { path: path.to_path_buf(), purpose, set, steps, threshold: float(raw.get("threshold"), DEFAULT_THRESHOLD)? })
}
