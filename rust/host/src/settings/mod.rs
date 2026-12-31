//! Settings of the core and of each plugin: what each declares, checking values, and one file per owner that the player can change while LeafPeek
//! runs. Follows `leafpeek/host/settings.py`.

mod declare;
mod file;
mod write;

use std::cmp::Ordering;

pub(crate) use declare::{KEPT_BACK, LONGEST_DESCRIPTION, YAML_WORDS};
pub use declare::{core_declarations, core_setting, declarations, groups};
pub use file::{File, Wait, parse, read_values};
pub use write::{excerpt, render};
use yaml::{Data, Item, Whole};

/// The core gives every plugin this one.
pub const ADDED: &str = "started";
/// What a file holds for an `automatic` setting that the player did not choose.
pub const AUTO: &str = "auto";
/// The plugins that came turned on until 2026-12-24 and are turned off once for whoever has a file from before.
pub const TURNED_OFF_ONCE: [&str; 1] = ["debugger"];
/// Seconds between the two looks at the end, when there is no time for more.
pub const SETTLED: f64 = 0.1;
/// The deepest a settings file's lists and mappings may be nested, its own top mapping counted.
const DEEPEST: usize = 100;

/// The value of a setting.
#[derive(Debug, Clone, PartialEq)]
pub enum Value {
    Bool(bool),
    Whole(Whole),
    Float(f64),
    Text(String),
}

/// The settings whose values changed, with the new ones.
pub type Changed = Vec<(String, Value)>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Type {
    Boolean,
    Integer,
    Number,
    Text,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Setting {
    pub name: String,
    pub kind: Type,
    pub default: Value,
    pub description: String,
    pub minimum: Option<Value>,
    pub maximum: Option<Value>,
    /// A number outside the limits that it takes as well, and that means no limit.
    pub no_limit: Option<Value>,
    /// It applies when LeafPeek next starts; the core's settings only.
    pub restart: bool,
    /// It means something only on the player's own computer, so a server leaves it out.
    pub local: bool,
    /// The default is this host's own, so the file says `auto` until the player chooses. The host sets it.
    pub automatic: bool,
}

/// Drawings of a plugin that a display can hide together. `shown`: whether a display that was not told otherwise shows them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Group {
    pub name: String,
    pub description: String,
    pub shown: bool,
}

impl Value {
    /// What a file holds, as the value of a setting. None for nothing, a date, a list or a mapping, which no setting takes.
    pub fn of(item: &Item) -> Option<Self> {
        Some(match item {
            Item::Bool(value) => Self::Bool(*value),
            Item::Whole(value) => Self::Whole(value.clone()),
            Item::Float(value) => Self::Float(*value),
            Item::Text(value) => Self::Text(value.clone()),
            Item::Null | Item::Date(_) | Item::DateTime(_) | Item::List(_) | Item::Map(_) => return None,
        })
    }

    pub fn item(&self) -> Item {
        match self {
            Self::Bool(value) => Item::Bool(*value),
            Self::Whole(value) => Item::Whole(value.clone()),
            Self::Float(value) => Item::Float(*value),
            Self::Text(value) => Item::Text(value.clone()),
        }
    }

    /// Which of two numbers is larger, exactly. None when one is no number.
    fn compare(&self, other: &Self) -> Option<Ordering> {
        match (self, other) {
            (Self::Whole(one), Self::Whole(other)) => Some(one.cmp(other)),
            (Self::Whole(one), Self::Float(other)) => one.compare(*other),
            (Self::Float(one), Self::Whole(other)) => other.compare(*one).map(Ordering::reverse),
            (Self::Float(one), Self::Float(other)) => one.partial_cmp(other),
            _ => None,
        }
    }

    /// `_float`: a number as one with a fraction, or None when it is too large for that, endless or no number.
    fn fraction(&self) -> Option<f64> {
        match self {
            Self::Whole(value) => value.to_float(),
            Self::Float(value) => Some(*value).filter(|value| value.is_finite()),
            Self::Bool(_) | Self::Text(_) => None,
        }
    }

    /// `_number`: a limit in words, where 2.0 is 2.
    fn limit(&self) -> String {
        match self {
            Self::Float(value) if value.fract() == 0.0 && value.abs() < 1e15 => Whole::of_float(*value).unwrap_or(0.into()).to_string(),
            _ => self.written(),
        }
    }

    /// The value as the player would write it, with text in double quotes: `written`.
    fn written(&self) -> String {
        excerpt_of(self, usize::MAX)
    }
}

/// `excerpt` or `written` of a plain value.
fn excerpt_of(value: &Value, longest: usize) -> String {
    let mut data = Data::default();
    let item = data.add(value.item());
    write::json_start(&data, item, longest)
}

impl Setting {
    /// The value to use, or None when this one may not be used. A whole `number` such as 2 becomes 2.0.
    pub fn fit(&self, value: &Value) -> Option<Value> {
        let value = match (self.kind, value) {
            (Type::Boolean, Value::Bool(_)) | (Type::Text, Value::Text(_)) => return Some(value.clone()),
            (Type::Integer, Value::Whole(_)) => value.clone(),
            (Type::Number, _) => Value::Float(value.fraction()?),
            _ => return None,
        };
        if self.no_limit.as_ref() == Some(&value) {
            return Some(value);
        }
        let beyond = |limit: &Option<Value>, side: Ordering| limit.as_ref().is_some_and(|limit| value.compare(limit) == Some(side));
        (!beyond(&self.minimum, Ordering::Less) && !beyond(&self.maximum, Ordering::Greater)).then_some(value)
    }

    fn fit_item(&self, item: &Item) -> Option<Value> {
        self.fit(&Value::of(item)?)
    }

    /// What it takes, in words: "a whole number from 1 to 30", or "a whole number from 1 to 20, or -1 for no limit".
    pub fn allowed(&self) -> String {
        let within = self.within();
        self.no_limit.as_ref().map_or_else(|| within.clone(), |none| format!("{within}, or {} for no limit", none.limit()))
    }

    fn within(&self) -> String {
        let kind = match self.kind {
            Type::Boolean => return "true or false".to_string(),
            Type::Text => return "text".to_string(),
            Type::Integer => "a whole number",
            Type::Number => "a number",
        };
        match (&self.minimum, &self.maximum) {
            (Some(low), Some(high)) => format!("{kind} from {} to {}", low.limit(), high.limit()),
            (Some(low), None) => format!("{kind} of at least {}", low.limit()),
            (None, Some(high)) => format!("{kind} of at most {}", high.limit()),
            (None, None) => kind.to_string(),
        }
    }

    /// What its file takes, in words. A display sends a value, never `auto`.
    pub fn in_file(&self) -> String {
        if self.automatic { format!("{}, or {AUTO}", self.allowed()) } else { self.allowed() }
    }

    /// The line above it in its file.
    pub fn comment(&self) -> String {
        let default = match &self.default {
            _ if self.automatic => AUTO.to_string(),
            Value::Text(text) if text.is_empty() => "empty".to_string(),
            default => default.written(),
        };
        let later = if self.restart { "; applies when LeafPeek next starts" } else { "" };
        format!("# {} ({}; default: {default}{later})", self.description, self.in_file())
    }

    /// `problem`: why a value from a file is not used, as the player is told.
    fn problem(&self, label: &str, data: &Data, item: yaml::Id) -> String {
        let default = excerpt_of(&self.default, write::LONGEST_EXCERPT);
        let text = format!("{label}: {} must be {}, not {}; using {default}", self.name, self.in_file(), excerpt(data, item));
        // YAML read it as something else: `no`, `1e3`, a date
        if self.kind == Type::Text && !matches!(data.get(item), Item::Text(_)) { text + " (put it in quotes to make it text)" } else { text }
    }
}

/// A plugin's settings, after the one every plugin has. `on` is its manifest's.
pub fn for_plugin(on: bool, declared: Vec<Setting>) -> Vec<Setting> {
    let started = Setting {
        name: ADDED.to_string(),
        kind: Type::Boolean,
        default: Value::Bool(on),
        description: "Whether LeafPeek starts this plugin.".to_string(),
        minimum: None,
        maximum: None,
        no_limit: None,
        restart: false,
        local: false,
        automatic: false,
    };
    [started].into_iter().chain(declared).collect()
}
