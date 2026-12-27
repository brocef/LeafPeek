//! The part of `leafpeek label` that needs no window. Follows `leafpeek/frames/labelling.py`.
//!
//! `Labelling` holds one recording's pictures and which of them is shown, and turns the fields of the form into a label and back. Labels never guess, so
//! a field whose text cannot be read as its kind (a number for a number's field) is refused.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;
use python::json::repr_text;
use types::{Json, Object};

use crate::Problem;
use crate::labels::{self, VALUE_NAMES};
use crate::recording::{read_entries, said, text};

const INTEGERS: [&str; 6] = ["level", "exp", "hp", "hp_max", "mp", "mp_max"];
/// Every other name of a value is a text's.
const DECIMALS: [&str; 1] = ["exp_percent"];

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum State {
    /// Not labelled yet.
    #[default]
    Unset,
    /// Visible and certain: it goes into `values`.
    Value,
    /// Visible, but not to be read with certainty.
    Uncertain,
    /// Not visible: behind a window, or off the screen.
    Covered,
}

impl State {
    pub const ALL: [Self; 4] = [Self::Unset, Self::Value, Self::Uncertain, Self::Covered];

    pub fn word(self) -> &'static str {
        match self {
            Self::Unset => "unset",
            Self::Value => "value",
            Self::Uncertain => "uncertain",
            Self::Covered => "covered",
        }
    }
}

/// One field of the form.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Field {
    pub state: State,
    pub text: String,
}

/// The form: each value's field, in the order of `VALUE_NAMES`.
pub type Fields = Vec<(&'static str, Field)>;

/// What is wrong with the form, for the person who labels: `FormError`. Everything else is a `Problem` of the recording.
#[derive(Debug)]
pub enum Wrong {
    Form(String),
    Other(Problem),
}

impl From<Problem> for Wrong {
    fn from(why: Problem) -> Self {
        Self::Other(why)
    }
}

/// A field's text as the value it stands for. The error says why it cannot be read as its kind.
pub fn parse(name: &str, text: &str) -> Result<Json, String> {
    let text = text.trim_matches(python::is_space);
    if text.is_empty() {
        return Err(format!("{name}: a value is needed, or choose another state"));
    }
    let number = if INTEGERS.contains(&name) {
        python::int(&text.replace(',', "")).map(|digits| digits.parse().map_or(Json::Huge(digits), Json::Whole))
    } else if DECIMALS.contains(&name) {
        python::float(text.trim_end_matches('%')).map(Json::Fraction)
    } else {
        Some(text.into())
    };
    number.ok_or_else(|| format!("{name}: {} is not a number", repr_text(text)))
}

/// The form's fields for a label; all of them unset when there is none.
pub fn fields_of(label: Option<&Object>) -> Fields {
    let mut fields: Fields = VALUE_NAMES.iter().map(|name| (*name, Field::default())).collect();
    let mut set = |name: &str, state, text| {
        if let Some((_, field)) = fields.iter_mut().find(|(own, _)| *own == name) {
            *field = Field { state, text };
        }
    };
    let Some(label) = label else { return fields };
    for (name, value) in label.get("values").and_then(Json::object).into_iter().flat_map(Object::iter) {
        set(name, State::Value, said(value));
    }
    for state in [State::Uncertain, State::Covered] {
        for name in label.get(state.word()).and_then(Json::list).unwrap_or_default() {
            set(name.text().unwrap_or_default(), state, String::new());
        }
    }
    fields
}

/// The label that the form describes. It keeps the other parts of the label before (`blurred`, `drafted_by`), and never sets `checked_by`.
pub fn label_of(frame: &str, display: &Object, fields: &[(&'static str, Field)], previous: Option<&Object>, drafted_by: &str) -> Result<Object, Wrong> {
    let mut label = labels::new(frame, display, drafted_by);
    if let Some(previous) = previous {
        label.set("drafted_by", previous.get("drafted_by").cloned().ok_or_else(|| Problem::Fault("'drafted_by'".to_owned()))?);
        label.set("blurred", previous.get("blurred").cloned().unwrap_or(Json::List(Vec::new())));
    }
    let (mut values, mut errors) = (Object::new(), Vec::new());
    for (name, field) in fields.iter().filter(|(_, field)| field.state == State::Value) {
        match parse(name, &field.text) {
            Ok(value) => values.set(*name, value),
            Err(why) => errors.push(why),
        }
    }
    if !errors.is_empty() {
        return Err(Wrong::Form(errors.join("; ")));
    }
    label.set("values", values);
    for state in [State::Uncertain, State::Covered] {
        label.set(state.word(), fields.iter().filter(|(_, field)| field.state == state).map(|(name, _)| Json::from(*name)).collect::<Json>());
    }
    Ok(label)
}

/// One recording opened for labelling.
pub struct Labelling {
    files: Arc<dyn Files>,
    path: PathBuf,
    who: String,
    pub notes: Json,
    /// The entries of its pictures; there is at least one.
    frames: Vec<Json>,
    index: usize,
    labels: Object,
}

/// A picture's name in the labels: its file, or for one stored as cut-outs, the file of the first.
fn name_of(frame: &Json) -> Result<&str, Problem> {
    if frame.get("file").is_some() {
        return text(frame, "file");
    }
    text(frame.get("crops").and_then(Json::list).and_then(<[Json]>::first).ok_or_else(|| Problem::Fault("'crops'".to_owned()))?, "file")
}

impl Labelling {
    pub fn new(files: Arc<dyn Files>, path: &Path, who: &str) -> Result<Self, Problem> {
        let mut entries = read_entries(&*files, path).collect::<Result<Vec<_>, _>>()?;
        let notes = entries.first().and_then(|header| header.get("notes")).cloned().unwrap_or_else(|| "".into());
        for entry in &entries {
            text(entry, "type")?;
        }
        entries.retain(|entry| entry.get("type").and_then(Json::text) == Some("frame"));
        if entries.is_empty() {
            return Err(Problem::Recording(format!("{} has no frames to label", path.display())));
        }
        let labels = labels::read(&*files, path)?;
        Ok(Self { files, path: path.to_path_buf(), who: who.to_owned(), notes, frames: entries, index: 0, labels })
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    pub fn frames(&self) -> &[Json] {
        &self.frames
    }

    /// Which picture is shown.
    pub fn index(&self) -> usize {
        self.index
    }

    pub fn entry(&self) -> &Json {
        self.frames.get(self.index).unwrap_or(&Json::Null)
    }

    pub fn name(&self) -> Result<&str, Problem> {
        name_of(self.entry())
    }

    /// Reads the labels anew, with the drafts that another program wrote.
    pub fn reload(&mut self) -> Result<(), Problem> {
        self.labels = labels::read(&*self.files, &self.path)?;
        Ok(())
    }

    /// The label of the picture shown.
    pub fn label(&self) -> Option<&Object> {
        self.labels.get(self.name().ok()?)?.object()
    }

    /// Goes to this picture, or to the nearest that there is.
    pub fn go(&mut self, index: i64) -> Result<(), Problem> {
        self.index = usize::try_from(index).unwrap_or(0).min(self.frames.len() - 1);
        self.reload()
    }

    /// Goes to the next picture whose label is not checked yet; false when there is none. Pictures without a label are passed over: only the chosen
    /// ones of a recording have labels.
    pub fn next_unchecked(&mut self) -> Result<bool, Problem> {
        self.reload()?;
        for (index, frame) in self.frames.iter().enumerate().skip(self.index + 1) {
            if self.labels.get(name_of(frame)?).is_some_and(|label| label.get("checked_by").is_none_or(Json::is_null)) {
                self.index = index;
                return Ok(true);
            }
        }
        Ok(false)
    }

    /// The display's settings for this picture: its label's, or that they are not known.
    pub fn display(&self) -> Object {
        let unknown = || Object::new().with("ui_size", Json::Null).with("filter", Json::Null);
        self.label().map_or_else(unknown, |label| label.get("display").and_then(Json::object).cloned().unwrap_or_default())
    }

    /// Saves the form as this picture's label. Without `display` it keeps the settings that are known.
    pub fn save(&mut self, fields: &[(&'static str, Field)], display: Option<&Object>) -> Result<(), Wrong> {
        self.reload()?;
        let display = display.cloned().unwrap_or_else(|| self.display());
        let label = label_of(self.name()?, &display, fields, self.label(), &self.who)?;
        labels::save(&*self.files, &self.path, &label)?;
        Ok(self.reload()?)
    }

    /// Records that this person checked this picture's label as it is saved now.
    pub fn mark_checked(&mut self) -> Result<(), Wrong> {
        self.reload()?;
        if self.label().is_none() {
            return Err(Wrong::Form("save a label for this frame before marking it checked".to_owned()));
        }
        labels::mark_checked(&*self.files, &self.path, self.name()?, &self.who)?;
        Ok(self.reload()?)
    }

    /// How many pictures are labelled, and how many of these labels are checked.
    pub fn counts(&self) -> Result<(usize, usize), Problem> {
        let names = self.frames.iter().map(name_of).collect::<Result<BTreeSet<_>, _>>()?;
        let found: Vec<_> = self.labels.iter().filter(|(name, _)| names.contains(name)).collect();
        let checked = |label: &Json| label.get("checked_by").is_some_and(|who| !who.is_null() && who.text() != Some(""));
        Ok((found.len(), found.iter().filter(|(_, label)| checked(label)).count()))
    }
}
