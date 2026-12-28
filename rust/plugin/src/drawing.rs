//! What a plugin draws, and the message that it becomes. Follows `Plugin.drawing` in `leafpeek/plugin.py`.

use std::collections::HashSet;

use types::protocol::{Fact, Unread};
use types::{Json, Object, ToJson};

use crate::Failure;
use crate::errors::error_row;
use crate::parts::{Follows, Frame, Kind, Label, Line, Outline, Part, Sends, Shape, Text};

/// The facts by which LeafPeek's own sentences tell one part from another (leafpeek/reasons.yaml), by the reader. A mark sends no others.
const NAMED: [(&str, &[&str]); 2] = [("descriptions", &["box", "stat", "need"]), ("player_shop", &["row"])];

/// Something that a plugin draws: a part of its panel or a shape on the game, perhaps with more to it.
#[derive(Debug, Clone, PartialEq)]
pub enum Drawn<A> {
    Part(Part<A>),
    Shape(Shape),
    /// A part of the panel that tells the player what does not read, with what it is about. LeafPeek then does not say it too in its own line on the
    /// overlay, while the player sees this part (docs/plugins.md, "Saying yourself what does not read"). `Drawn::explains` makes one.
    Explains {
        item: Part<A>,
        of: Vec<About>,
    },
    When(When<A>),
}

/// Shapes and parts of the panel that a display draws only while groups of the plugin are shown (true) or hidden (false). The groups are declared under
/// `groups` in plugin.yaml. The player hides and shows them on a display, and the plugin is not told, so it always draws everything. Drawings that
/// depend on several groups name them all.
#[derive(Debug, Clone, PartialEq)]
pub struct When<A> {
    pub items: Vec<Drawn<A>>,
    pub groups: Vec<(String, bool)>,
}

/// What does not read: all parts with this code, also those that are not in `State::unread`, or the one with these facts.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct About {
    pub reader: String,
    pub part: String,
    pub code: String,
    /// Empty when all parts with that code are meant.
    pub facts: Vec<(String, Fact)>,
}

impl About {
    /// All parts with this code: `About::all("player_shop", "seller", "unread")`.
    pub fn all(reader: &str, part: &str, code: &str) -> Self {
        Self { reader: reader.to_owned(), part: part.to_owned(), code: code.to_owned(), facts: Vec::new() }
    }

    fn message(&self) -> Json {
        let mut found: Vec<Json> = [&self.reader, &self.part, &self.code].map(|word| word.as_str().into()).into();
        if !self.facts.is_empty() {
            found.push(Json::Object(self.facts.iter().map(|(name, fact)| (name.as_str(), fact.to_json())).collect()));
        }
        Json::List(found)
    }
}

/// One of `State::unread`, with the facts that LeafPeek tells it by. Follows `_marked`.
impl From<&Unread> for About {
    fn from(one: &Unread) -> Self {
        let names = NAMED.iter().find(|(reader, _)| *reader == one.reader).map_or(&[][..], |(_, names)| names);
        let facts = names.iter().filter_map(|name| Some(((*name).to_owned(), one.fact(name)?.clone()))).collect();
        Self { facts, ..Self::all(&one.reader, &one.part, &one.code) }
    }
}

impl<A> Drawn<A> {
    pub fn explains(item: impl Into<Part<A>>, of: impl IntoIterator<Item = About>) -> Self {
        let mut once = Vec::new();
        for one in of {
            if !once.contains(&one) {
                once.push(one);
            }
        }
        Self::Explains { item: item.into(), of: once }
    }

    /// These items while this one group is shown, or while it is hidden.
    pub fn when(items: Vec<Self>, group: &str, shown: bool) -> Self {
        Self::When(When { items, groups: vec![(group.to_owned(), shown)] })
    }

    /// The same drawing, with all its shapes belonging to this. Parts of the panel stay as they are.
    #[must_use]
    pub fn following(self, follows: Follows) -> Self {
        match self {
            Self::Shape(shape) => Self::Shape(shape.following(follows)),
            Self::When(When { items, groups }) => Self::When(When { items: items.into_iter().map(|item| item.following(follows)).collect(), groups }),
            part => part,
        }
    }

    /// Whether Python would let it be made.
    fn check(&self) -> Result<(), Failure> {
        match self {
            Self::Part(part) | Self::Explains { item: part, .. } => part.check()?,
            Self::Shape(shape) => shape.check()?,
            Self::When(when) => {
                when.items.iter().try_for_each(Self::check)?;
                if when.groups.is_empty() {
                    return Err(Failure::new("TypeError", "When needs at least one of the plugin's groups, each True or False: When(items, name=True)"));
                }
            }
        }
        Ok(())
    }

    fn part(&self) -> Option<&Part<A>> {
        if let Self::Part(part) | Self::Explains { item: part, .. } = self { Some(part) } else { None }
    }
}

impl<A, T: Into<Part<A>>> From<T> for Drawn<A> {
    fn from(part: T) -> Self {
        Self::Part(part.into())
    }
}

macro_rules! drawn_from {
    ($($kind:ty)*) => {$(
        impl<A> From<$kind> for Drawn<A> {
            fn from(shape: $kind) -> Self {
                Self::Shape(shape.into())
            }
        }
    )*};
}

drawn_from!(Shape Outline Label Line Frame Text);

/// An id that the last drawing can send, and what it does.
#[derive(Debug, Clone)]
pub(crate) struct Known<A> {
    pub kind: Kind,
    pub id: String,
    pub action: Option<A>,
    /// One of several choices, whose action is told which.
    pub choice: bool,
}

impl<A: Clone + PartialEq> Known<A> {
    fn of(sends: &Sends<A>) -> Self {
        Self { kind: sends.kind, id: sends.id.to_owned(), action: sends.action.cloned(), choice: sends.choice }
    }

    /// Whether this id does the same in the panel and in the card. For a choice Python makes a new function at every drawing, and no two are the same.
    fn does_the_same(&self, other: &Self) -> bool {
        self.kind == other.kind && self.action == other.action && (self.action.is_none() || !self.choice && !other.choice)
    }
}

/// Every id that the parts can send. An error for two things with one id. Follows `actions_of`.
fn known<'a, A: Clone + PartialEq + 'a>(parts: impl IntoIterator<Item = &'a Part<A>>) -> Result<Vec<Known<A>>, Failure> {
    let mut sends = Vec::new();
    parts.into_iter().for_each(|part| part.sends(&mut sends));
    let mut seen = HashSet::new();
    match sends.iter().find(|one| !seen.insert(one.id)) {
        Some(twice) => Err(Failure::new("ValueError", format!("two things have the id {}", Json::from(twice.id).repr()))),
        None => Ok(sends.iter().map(Known::of).collect()),
    }
}

/// `actions` with those of the plugin's card on the Overview. An id may stand in both when it does the same there. Follows `with_card`.
fn with_card<A: Clone + PartialEq>(mut actions: Vec<Known<A>>, card: &[Part<A>]) -> Result<Vec<Known<A>>, Failure> {
    let mut own = known(card)?;
    own.sort_by_key(|one| one.kind); // Python looks through the clicks first, then the inputs and the pages
    for one in own {
        match actions.iter().find(|other| other.id == one.id) {
            Some(other) if !other.does_the_same(&one) => {
                return Err(Failure::new("ValueError", format!("the id {} would do something else here than elsewhere in the plugin", Json::from(one.id).repr())));
            }
            Some(_) => {}
            None => actions.push(one),
        }
    }
    Ok(actions)
}

/// The shapes and the panel of a drawing, before the parts for web pages come to it.
struct Panel<A> {
    shapes: Vec<Json>,
    panel: Vec<Json>,
    explains: Vec<Json>,
    actions: Vec<Known<A>>,
}

fn panel_of<A: Clone + PartialEq>(drawn: &[Drawn<A>]) -> Result<Panel<A>, Failure> {
    drawn.iter().try_for_each(Drawn::check)?;
    let actions = known(parts_of(drawn))?;
    let mut found = Panel { shapes: Vec::new(), panel: Vec::new(), explains: Vec::new(), actions };
    for item in drawn {
        let (items, groups) = match item {
            Drawn::When(when) => (when.items.as_slice(), Some(&when.groups)),
            _ => (std::slice::from_ref(item), None),
        };
        for item in items {
            let with_groups = |mut message: Object| {
                if let Some(groups) = groups {
                    message.set("when", Json::Object(groups.iter().map(|(name, shown)| (name.as_str(), (*shown).into())).collect()));
                }
                Json::Object(message)
            };
            match item {
                Drawn::Part(part) => found.panel.push(with_groups(part.message())),
                Drawn::Explains { item, of } => {
                    if !of.is_empty() {
                        let of: Json = of.iter().map(About::message).collect();
                        found.explains.push(Object::new().with("at", found.panel.len() as i64).with("of", of).into());
                    }
                    found.panel.push(with_groups(item.message()));
                }
                Drawn::Shape(shape) => found.shapes.push(with_groups(shape.message())),
                Drawn::When(_) => return Err(Failure::new("TypeError", "When is neither a part of the panel nor a shape")),
            }
        }
    }
    Ok(found)
}

/// The parts among what was drawn, those in a `When` too.
fn parts_of<A>(drawn: &[Drawn<A>]) -> impl Iterator<Item = &Part<A>> {
    drawn.iter().flat_map(|item| if let Drawn::When(when) = item { when.items.as_slice() } else { std::slice::from_ref(item) }).filter_map(Drawn::part)
}

fn messages<A>(parts: &[Part<A>]) -> Json {
    parts.iter().map(|part| Json::Object(part.message())).collect()
}

/// Parts for web pages as they are sent, and every id that the drawing has with them.
type Made<A> = (Json, Vec<Known<A>>);

/// The message with everything that the plugin shows now.
pub(crate) struct Drawing<A> {
    items: Vec<Drawn<A>>,
    pub actions: Vec<Known<A>>,
    message: Object,
    data: Json,
    /// The error that stands in place of the panel.
    failed: Option<Json>,
}

impl<A: Clone + PartialEq> Drawing<A> {
    /// From what `Plugin::data` and `Plugin::draw` gave. Beside it the error, which is shown and belongs in the log too.
    pub fn new(data: Result<Json, Failure>, drawn: impl FnOnce() -> Result<Vec<Drawn<A>>, Failure>) -> (Self, Option<Failure>) {
        let (data, why) = match data {
            Ok(data) => (data, None),
            Err(why) => (Json::Null, Some(why)),
        };
        let made = why.map_or_else(|| drawn().and_then(|items| Ok((panel_of(&items)?, items))), Err);
        let start = Object::new().with("type", "draw");
        match made {
            Ok((panel, items)) => {
                let mut message = start.with("shapes", panel.shapes).with("panel", panel.panel);
                if !panel.explains.is_empty() {
                    message.set("explains", panel.explains); // beside the panel, since an older host refuses a part with a field that it does not know
                }
                (Self { items, actions: panel.actions, message, data, failed: None }, None)
            }
            Err(why) => {
                let row = error_row(&why);
                let message = start.with("shapes", Json::List(Vec::new())).with("panel", vec![row.clone()]);
                (Self { items: Vec::new(), actions: Vec::new(), message, data, failed: Some(row) }, Some(why))
            }
        }
    }

    pub fn failed(&self) -> bool {
        self.failed.is_some()
    }

    /// Adds the web panel. The error, if there is one, stands in its place.
    pub fn web_panel(&mut self, parts: Result<Option<Vec<Part<A>>>, Failure>) -> Option<Failure> {
        let made = parts.and_then(|parts| {
            let Some(parts) = parts else { return Ok(None) };
            parts.iter().try_for_each(Part::check)?;
            // An id in both panels is an error of the web panel, and the panel keeps its own.
            Ok(Some((messages(&parts), known(parts_of(&self.items).chain(&parts))?)))
        });
        self.add("web_panel", made)
    }

    /// Adds the card on the Overview. After an error in the drawing it shows that error, since a card is made from what the drawing kept.
    pub fn overview(&mut self, parts: Result<Option<Vec<Part<A>>>, Failure>) -> Option<Failure> {
        let made = parts.and_then(|parts| {
            let Some(parts) = parts else { return Ok(None) };
            parts.iter().try_for_each(Part::check)?;
            Ok(Some((messages(&parts), with_card(self.actions.clone(), &parts)?)))
        });
        self.add("overview", made)
    }

    pub fn failed_overview(&mut self) {
        if let Some(row) = &self.failed {
            self.message.set("overview", vec![row.clone()]);
        }
    }

    fn add(&mut self, name: &str, made: Result<Option<Made<A>>, Failure>) -> Option<Failure> {
        match made {
            Ok(None) => None,
            Ok(Some((parts, actions))) => {
                self.message.set(name, parts);
                self.actions = actions;
                None
            }
            Err(why) => {
                self.message.set(name, vec![error_row(&why)]);
                Some(why)
            }
        }
    }

    /// The message, with the data as `last` leaves it, and every id that it can send.
    pub fn finish(self, last: impl FnOnce(Json) -> Json) -> (Json, Vec<Known<A>>) {
        (self.message.with("data", last(self.data)).into(), self.actions)
    }
}
