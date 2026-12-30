//! The messages between the host and a plugin: one JSON object a line (docs/plugins.md). A plugin that runs in the host's own program, as in a browser,
//! gets the same messages without the lines. `send` makes them.
//!
//! A value has no fixed kind here, since a plugin can be older or newer than its host: it is JSON as it came, and `FromJson` gives LeafPeek's own
//! type of it, such as `PlayerShop::from_json(value)`, when no field is missing.
//!
//! What a plugin counts or records goes by a `State`, which looks alone make. A `Now` is made from every picture, and is refused in its place:
//!
//! ```
//! use leafpeek_types::protocol::State;
//! fn records(_: &State) {}
//! fn draws(state: &State) {
//!     records(state);
//! }
//! ```
//!
//! ```compile_fail
//! use leafpeek_types::protocol::{Now, State};
//! fn records(_: &State) {}
//! fn draws(now: &Now) {
//!     records(now);
//! }
//! ```

pub mod send;

use crate::record::record;
use crate::{FromJson, Json, Object, ToJson};

/// The number of this protocol, in `hello`.
pub const PROTOCOL: i64 = 1;

/// Event kinds that were renamed, each with its new name: asking for an old one is warned about. Follows `leafpeek.engine.subscriptions.RENAMED`.
pub const RENAMED: [(&str, &str); 2] = [("session_started", "stint_started"), ("session_ended", "stint_ended")];

/// An event as a plugin gets it. Follows `leafpeek.plugin.Event`.
#[derive(Debug, Clone, PartialEq)]
pub struct Event {
    pub kind: String,
    pub stint: i64,
    pub time: f64,
    pub sequence: i64,
    pub data: Object,
}

record!(Event { kind, stint, time, sequence, data });

/// A value and when it was read. Follows `leafpeek.plugin.Value`.
#[derive(Debug, Clone, PartialEq)]
pub struct Current {
    pub value: Json,
    pub read_at: f64,
    /// It was read in the newest picture.
    pub visible: bool,
}

record!(Current { value, read_at, visible });

/// Where a value is read in the game's picture, and why it cannot be read now, if so. Follows `leafpeek.plugin.Area`.
#[derive(Debug, Clone, PartialEq)]
pub struct Area {
    pub x: f64,
    pub y: f64,
    pub width: f64,
    pub height: f64,
    pub reason: String,
    pub scale: i64,
}

record!(Area { x, y, width, height, reason, scale });

/// A fact about a part that did not read: a whole number, or a word of LeafPeek's own.
#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum Fact {
    Whole(i64),
    Word(String),
}

impl ToJson for Fact {
    fn to_json(&self) -> Json {
        match self {
            Self::Whole(number) => number.to_json(),
            Self::Word(word) => word.to_json(),
        }
    }
}

impl FromJson for Fact {
    fn from_json(json: &Json) -> Option<Self> {
        json.whole().map(Self::Whole).or_else(|| json.text().map(|word| Self::Word(word.to_owned())))
    }
}

/// One part that LeafPeek could not read in the newest picture. Follows `leafpeek.plugin.Unread`. Nothing in it is text read from the game.
#[derive(Debug, Clone, PartialEq)]
pub struct Unread {
    /// As in `State::areas`, such as "descriptions".
    pub reader: String,
    /// Such as "stat".
    pub part: String,
    /// Why, such as "value_unread".
    pub code: String,
    /// Such as `line` 4 and `stat` "Knockback Chance".
    pub facts: Vec<(String, Fact)>,
    /// x, y, width and height in the game's picture, as an area's.
    pub place: Option<(f64, f64, f64, f64)>,
}

impl Unread {
    pub fn fact(&self, name: &str) -> Option<&Fact> {
        self.facts.iter().find(|(own, _)| own == name).map(|(_, fact)| fact)
    }
}

impl FromJson for Unread {
    /// What a newer host says besides is left out.
    fn from_json(json: &Json) -> Option<Self> {
        let text = |name| json.get(name).and_then(String::from_json);
        let facts = match json.get("facts") {
            Some(Json::Object(facts)) => facts.iter().map(|(name, fact)| Some((name.to_owned(), Fact::from_json(fact)?))).collect::<Option<_>>()?,
            _ => Vec::new(),
        };
        Some(Self { reader: text("reader")?, part: text("part")?, code: text("code")?, facts, place: Option::from_json(json.get("place").unwrap_or(&Json::Null))? })
    }
}

/// Names and what they stand for, in the order in which they came.
#[derive(Debug, Clone, PartialEq)]
pub struct Named<T>(pub Vec<(String, T)>);

impl<T> Default for Named<T> {
    fn default() -> Self {
        Self(Vec::new())
    }
}

impl<T> Named<T> {
    pub fn get(&self, name: &str) -> Option<&T> {
        self.0.iter().find(|(own, _)| own == name).map(|(_, one)| one)
    }

    pub fn has(&self, name: &str) -> bool {
        self.get(name).is_some()
    }

    pub fn iter(&self) -> impl Iterator<Item = (&str, &T)> {
        self.0.iter().map(|(name, one)| (name.as_str(), one))
    }
}

impl<T: FromJson> FromJson for Named<T> {
    fn from_json(json: &Json) -> Option<Self> {
        json.object()?.iter().map(|(name, one)| Some((name.to_owned(), T::from_json(one)?))).collect::<Option<_>>().map(Self)
    }
}

/// What the host knows now. Follows `leafpeek.plugin.State`.
#[derive(Debug, Clone, PartialEq)]
pub struct State {
    /// On the same clock as an event's.
    pub time: f64,
    /// In the host's order.
    pub values: Named<Current>,
    pub areas: Named<Area>,
    /// How many pixels of the picture one pixel of the game's interface takes.
    pub scale: i64,
    /// The player's choice, for text placed on the game; the host applies it to rows itself.
    pub text_size: f64,
    /// When the newest picture was taken, on the clock of `Current::read_at`: a value is current when its `read_at` is at or after it. None when no
    /// picture arrives, or from an older host.
    pub picture_time: Option<f64>,
    /// When the newest picture was taken that was not the last one sent again, as a browser's share does while the game stands still.
    pub new_picture_time: Option<f64>,
    /// The parts that did not read in the newest picture, as far as their readers say so.
    pub unread: Vec<Unread>,
}

impl State {
    /// A state with nothing in it at this time, for tests.
    pub fn at(time: f64) -> Self {
        let (values, areas) = (Named::default(), Named::default());
        Self { time, values, areas, scale: 1, text_size: 1.0, picture_time: None, new_picture_time: None, unread: Vec::new() }
    }

    /// The value of this name as the host has it now, read in the newest picture or earlier.
    pub fn value(&self, name: &str) -> Option<&Json> {
        self.values.get(name).map(|current| &current.value)
    }

    /// When this value was last read in a new look at the game: its `read_at`, or the newest new picture's time when that is earlier, as it is while a
    /// browser's share sends its last picture again. None when there is no such value, where Python raises an error.
    pub fn looked_at(&self, name: &str) -> Option<f64> {
        let read_at = self.values.get(name)?.read_at;
        Some(match self.new_picture_time {
            Some(newest) if newest < read_at => newest,
            _ => read_at,
        })
    }
}

impl FromJson for State {
    fn from_json(json: &Json) -> Option<Self> {
        let time = |name| Option::from_json(json.get(name).unwrap_or(&Json::Null));
        let unread = match json.get("unread") {
            None | Some(Json::Null) => Vec::new(),
            Some(unread) => Vec::from_json(unread)?,
        };
        Some(Self {
            time: json.get("time")?.number()?,
            values: Named::from_json(json.get("values")?)?,
            areas: Named::from_json(json.get("areas")?)?,
            scale: json.get("scale")?.whole()?,
            text_size: json.get("text_size")?.number()?,
            picture_time: time("picture_time")?,
            new_picture_time: time("new_picture_time")?,
            unread,
        })
    }
}

/// What is to be shown now, made from every picture. Only for a plugin that only shows something, which gets it in place of every `State`. Nothing may be
/// counted, recorded or decided by it.
#[derive(Debug, Clone, PartialEq)]
pub struct Now {
    state: State,
    look: bool,
}

impl Now {
    /// `look`: it is a look as it is.
    pub fn new(state: State, look: bool) -> Self {
        Self { state, look }
    }

    /// For drawing alone.
    pub fn to_show(&self) -> &State {
        &self.state
    }

    /// Whether it is a look as it is. What a plugin remembers from one drawing to the next goes by these alone.
    pub fn is_look(&self) -> bool {
        self.look
    }
}

impl FromJson for Now {
    fn from_json(json: &Json) -> Option<Self> {
        Some(Self { state: State::from_json(json)?, look: json.get("look")?.truth()? })
    }
}

/// The first message, with what a plugin needs to know before all else.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Hello {
    /// LeafPeek's version; None from an older host.
    pub leafpeek: Option<String>,
    /// For the plugin's own files.
    pub data_folder: String,
    /// Its declared settings, as the player set them.
    pub settings: Object,
    /// LeafPeek runs in development mode, in which a report can be saved. Only then is a plugin asked for its `report`.
    pub development: bool,
    /// Only for the Development plugin.
    pub tasks_folder: Option<String>,
    /// "mac" or "windows": the computer that the game's pictures come from, when it is known. Only for the Development plugin.
    pub pictures_from: Option<String>,
}

/// A message from the host to a plugin.
#[derive(Debug, Clone, PartialEq)]
pub enum ToPlugin {
    Hello(Hello),
    Event(Event),
    /// The click on a button, by its id.
    Click(String),
    /// What was typed in an input.
    Input {
        id: String,
        text: String,
    },
    /// A display wants the page of a table that begins at this row.
    Page {
        id: String,
        offset: i64,
    },
    /// What the page that runs LeafPeek hands the plugin to show.
    Handed(Json),
    Settings(Object),
    State(State),
    Now(Now),
    /// The plugin has a moment to save, and ends.
    Goodbye,
    /// Any other message, as a newer host may send one, and the answers to the Development plugin's `collect`.
    Other(Object),
}

impl FromJson for ToPlugin {
    /// None for a message of a known type that lacks something, where Python's plugin ends with an error.
    fn from_json(json: &Json) -> Option<Self> {
        let text = |name| json.get(name).and_then(String::from_json);
        let settings = json.get("settings").and_then(Json::object).cloned();
        Some(match json.get("type")?.text()? {
            "hello" => Self::Hello(Hello {
                leafpeek: text("leafpeek"),
                data_folder: text("data_folder")?,
                settings: settings.unwrap_or_default(),
                development: json.get("development").and_then(Json::truth).unwrap_or_default(),
                tasks_folder: text("tasks_folder"),
                pictures_from: text("pictures_from"),
            }),
            "event" => Self::Event(Event::from_json(json.get("event")?)?),
            "click" => Self::Click(text("id")?),
            "input" => Self::Input { id: text("id")?, text: text("text")? },
            "page" => Self::Page { id: text("id")?, offset: json.get("offset")?.whole()? },
            "handed" => Self::Handed(json.get("data")?.clone()),
            "settings" => Self::Settings(settings?),
            "state" => Self::State(State::from_json(json)?),
            "now" => Self::Now(Now::from_json(json)?),
            "goodbye" => Self::Goodbye,
            _ => Self::Other(json.object()?.clone()),
        })
    }
}
