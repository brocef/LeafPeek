//! What LeafPeek reads now, panel by panel, and which part does not read and why: the view's `now` (docs/displays.md). The words are in
//! `leafpeek/reasons.yaml`. Follows `leafpeek/host/now.py`.
//!
//! - **Where it comes from:** the parts that the readers say they could not read, a shop's missing seller, and the reason of the minimap's area. Only
//!   LeafPeek's own words and whole numbers go into a sentence: never a seller, a title, a name or any other text read from the game.
//! - **Calm:** a part is named once it has failed for one reason for `HOLDS` seconds, in at least two pictures, and no longer with the first picture in
//!   which it does not. Meanwhile the panel is only "in the picture". Each part has a time of its own, and a sentence is made of those that have failed
//!   for long enough. Covered rows are no fault and change with every movement of the mouse: the words have a longer time for them.
//! - **A panel that is not open** has no entry: that is no fault. One that is open has one from the first picture, also where nothing of it reads and it
//!   has no place. It keeps it through pictures that come in parts, which do not look for a panel without a place (`Looked::perhaps`); nothing is said of
//!   it from those. Where too many places look like item details, nobody knows whether they are open, so they have an entry only once that is said.
//! - **A picture that could not be taken** says nothing, so nothing is said then. It takes nothing back either: what held before it is said again with
//!   the second picture after it. Once LeafPeek no longer says that it reads, all begins anew. Until then `missed` tells a display that what it shows still
//!   holds.
//! - **Who else says it:** a plugin marks the parts of its panel that tell the player what does not read. `told_by` names the plugins that tell all of a
//!   sentence in what they draw now, and a display that shows that part of their panel leaves the sentence out.

mod words;

use std::collections::{BTreeMap, BTreeSet, HashMap};

use types::{Fact, Json, Object, PlayerShop, Snapshot, UnreadPart, Value};

pub use words::title_of;
use words::{HOLDS, OTHER_MANY, OTHER_SAY, PANELS, Words, filled};

/// Letters of a `short`.
const SHORT: usize = 48;
/// The one reason with which nobody knows whether the panel is open.
const GAVE_UP: (&str, &str, &str) = ("descriptions", "box", "gave_up");
/// What only plugins are told, by its reader and part: that a shop's window is still there, though nothing is read of it. Here it counts as one that is not open.
const FOR_PLUGINS: (&str, &str) = ("player_shop", "window");
/// Seconds without pictures after which LeafPeek no longer says that it reads (`FAILING` in `leafpeek/engine/loop.py`).
pub const FAILING: f64 = 3.0;

/// What a fact about a part is: a whole number, or a word. In LeafPeek's own readers a word that LeafPeek knows; what a plugin tells can be anything.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Known {
    Whole(i64),
    Word(String),
}

/// A part that does not read, as the words look at it: by its reader, part and code, with its facts in their order.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Part {
    pub code: Code,
    pub facts: Vec<(String, Known)>,
}

/// What does not read, by its reader, part and code.
pub type Code = (String, String, String);

impl Part {
    pub fn new(reader: &str, part: &str, code: &str) -> Self {
        Self { code: (reader.to_string(), part.to_string(), code.to_string()), facts: Vec::new() }
    }

    fn fact(&self, name: &str) -> Option<&Known> {
        self.facts.iter().rev().find(|(known, _)| known == name).map(|(_, value)| value)
    }
}

impl From<&UnreadPart> for Part {
    fn from(one: &UnreadPart) -> Self {
        let known = |fact: &Fact| match *fact {
            Fact::Whole(number) => Known::Whole(number),
            Fact::Word(word) => Known::Word(word.to_string()),
        };
        Self { facts: one.facts.iter().map(|(name, fact)| (name.to_string(), known(fact))).collect(), ..Self::new(one.reader, one.part, one.code) }
    }
}

/// What a part of a plugin's panel tells: a code, for all parts with it, or that with the facts of one part.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Told {
    pub code: Code,
    pub facts: Option<Vec<(String, Known)>>,
}

/// What the plugins that run tell the player themselves in what they draw now: for each plugin the parts of its panel that tell something, by their
/// numbers from 0.
pub type Telling = [(String, Vec<(usize, Vec<Told>)>)];

/// By which the words tell a part from others: the item that it is of, which of the words fit it, and the facts that they name.
type Which = (i64, usize, Vec<String>);

/// One sentence about a panel: parts of one kind that fail for one reason, or what is read of it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Said {
    pub panel: String,
    /// Empty for what is read.
    pub part: String,
    pub text: String,
    pub todo: String,
    pub short: String,
    /// It is about the worn item's box beside the hovered one: a plugin's reader, part and code do not say which of the two it means.
    pub worn: bool,
    /// The parts that it is about, as far as it tells them apart.
    of: BTreeSet<(Code, Which)>,
}

fn listed(words: &[String]) -> String {
    match words {
        [] => String::new(),
        [only] => only.clone(),
        [first @ .., last] => format!("{} and {last}", first.join(", ")),
    }
}

fn written(name: &str, value: &Known) -> String {
    let value = match value {
        Known::Whole(number) => number.to_string(),
        Known::Word(word) => word.clone(),
    };
    match (name, value.as_str()) {
        ("stat", stat) => format!("“{stat}”"),
        ("need", "str" | "dex" | "int" | "luk") => value.to_uppercase(),
        _ => value,
    }
}

/// What the names in braces stand for: each fact of the parts, every value once and in order.
fn facts(parts: &[&Part]) -> Vec<(String, String)> {
    let mut found: Vec<(String, Vec<String>)> = Vec::new();
    for (name, value) in parts.iter().flat_map(|part| &part.facts) {
        let value = written(name, value);
        match found.iter_mut().find(|(known, _)| known == name) {
            Some((_, values)) if values.contains(&value) => {}
            Some((_, values)) => values.push(value),
            None => found.push((name.clone(), vec![value])),
        }
    }
    found.into_iter().map(|(name, values)| (name, listed(&values))).collect()
}

/// The item that a part is of (1 for the hovered one, or for no item) and which of the words fit it, the number after the last where none do. The words
/// are for LeafPeek's own reader: by the same part and code somebody's own reader can mean something else, and its facts can be anything.
fn kind(one: &Part, panel: &str) -> (i64, usize) {
    let known = words::of(panel);
    let entries = known.map_or(&[][..], |words| words.parts);
    let (reader, part, code) = &one.code;
    if known.map_or(panel, |words| words.reader) != reader {
        return (1, entries.len());
    }
    let fits = |words: &Words| words.part == part && words.codes.contains(&code.as_str()) && words.with.is_none_or(|name| one.fact(name).is_some());
    let item = if let Some(Known::Whole(item)) = one.fact("box") { *item } else { 1 };
    (item, entries.iter().position(fits).unwrap_or(entries.len()))
}

fn fitting(panel: &str, fits: usize) -> Option<&'static Words> {
    words::of(panel)?.parts.get(fits)
}

fn which(one: &Part, panel: &str) -> (Which, Option<&'static Words>) {
    let (item, fits) = kind(one, panel);
    let words = fitting(panel, fits);
    let named = |name: &str| words.is_some_and(|words| words.say.contains(&format!("{{{name}}}")));
    ((item, fits, one.facts.iter().filter(|(name, _)| named(name)).map(|(name, value)| written(name, value)).collect()), words)
}

/// The words for parts of one kind. `item`: 1 for the hovered one, or for what is no item; the worn one has no short form, unless its box hides the
/// hovered item's too.
fn sentence(panel: &str, words: &Words, parts: &[&Part], item: i64) -> Said {
    let several = parts.len() > 1;
    let mut stand_for = facts(parts);
    stand_for.retain(|(name, _)| name != "item" && name != "count");
    stand_for.push(("item".to_string(), if item == 1 { "the item" } else { "the worn item" }.to_string()));
    stand_for.push(("count".to_string(), parts.len().to_string()));
    let stand_for: Vec<_> = stand_for.iter().map(|(name, value)| (name.as_str(), value.clone())).collect();
    let short = if item == 1 || words.part == "box" { words.short_many.filter(|_| several).or(words.short).unwrap_or_default() } else { "" };
    Said {
        panel: panel.to_string(),
        part: words.part.to_string(),
        text: filled(words.many.filter(|_| several).unwrap_or(words.say), &stand_for),
        todo: words.todo.to_string(),
        short: filled(short, &stand_for),
        worn: item != 1,
        of: about(panel, parts),
    }
}

/// Parts that have no words, as those of somebody's own reader.
fn other(panel: &str, parts: &[&Part]) -> Said {
    let text = filled(if parts.len() > 1 { OTHER_MANY } else { OTHER_SAY }, &[("count", parts.len().to_string())]);
    let (title, room) = (title_of(panel), SHORT.saturating_sub(text.chars().count() + 2));
    let title = if title.chars().count() <= room { title } else { title.chars().take(room.saturating_sub(1)).chain(['…']).collect() };
    let part = parts.first().map(|one| one.code.1.clone()).unwrap_or_default();
    Said { panel: panel.to_string(), part, short: format!("{title}: {text}"), text, todo: String::new(), worn: false, of: about(panel, parts) }
}

fn about(panel: &str, parts: &[&Part]) -> BTreeSet<(Code, Which)> {
    parts.iter().map(|one| (one.code.clone(), which(one, panel).0)).collect()
}

/// What is said of the parts of one panel that do not read, in the order of the words: the hovered item before the worn one.
pub fn sentences(panel: &str, parts: &[Part]) -> Vec<Said> {
    let mut together: BTreeMap<(i64, usize), Vec<&Part>> = BTreeMap::new();
    for one in parts {
        together.entry(kind(one, panel)).or_default().push(one);
    }
    let said = together.into_iter().map(|((item, fits), its)| fitting(panel, fits).map_or_else(|| other(panel, &its), |words| sentence(panel, words, &its, item)));
    said.collect()
}

/// Where the readers looked in one picture, as far as `Now` asks. Follows `Looked` in `leafpeek/engine/loop.py`.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Looked {
    /// Another number for each look at the game: the same one twice counts once.
    pub number: u64,
    /// When the last picture was taken, on the clock of the values; None before the first.
    pub time: Option<f64>,
    /// Whether this look had a picture.
    pub taken: bool,
    /// LeafPeek no longer says that it reads.
    pub over: bool,
    /// The readers that have an area, in their order, each with the reason why it read nothing.
    pub areas: Vec<(&'static str, &'static str)>,
    pub unread: Vec<UnreadPart>,
    /// Parts of a panel without an area, from the last picture in which it was looked for.
    pub perhaps: Vec<UnreadPart>,
}

/// What of the item under the mouse was read.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ItemRead {
    Name,
    /// The name and the stats. Some equipment shows none.
    Stats,
}

/// How much of a shop's seller was read.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SellerRead {
    Read,
    /// With whether something covers the name; None where that is not known.
    Unread {
        covered: Option<bool>,
    },
}

impl SellerRead {
    fn of(shop: &PlayerShop) -> Self {
        let covered = shop.seller_unread.as_deref().map(|why| why == "covered");
        if shop.seller.is_some() { Self::Read } else { Self::Unread { covered } }
    }
}

/// What `Now` asks of the values of the same picture. Only what was read in that very picture counts (`visible`).
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Values {
    /// The latest `read_at` of any value.
    pub newest: Option<f64>,
    /// Whether an open shop's seller was read, and never who it is; None without a shop.
    pub seller: Option<SellerRead>,
    /// None without an item whose name was read.
    pub item: Option<ItemRead>,
}

/// What makes something the same in the next picture. How far the reading came changes nothing. Parts that the words do not tell apart, such as two
/// lines of the stats without a name, are counted: the first of them is the same as long as there is one.
#[derive(Debug, Clone, PartialEq)]
enum Same {
    Part(String, Which, usize),
    Read(String),
}

/// What holds in a picture: a part that fails, or what is read of a panel.
#[derive(Debug, Clone)]
enum Holding {
    Part(String, Part),
    Read(Said),
}

struct Held {
    same: Same,
    what: Holding,
    /// Seconds after which it is said.
    after: f64,
    /// The time of the first picture of those in a row in which it held.
    since: f64,
}

/// What the last picture gave.
#[derive(Debug, Clone, PartialEq, Default)]
struct Given {
    unread: Vec<UnreadPart>,
    panels: Vec<String>,
    minimap: Option<&'static str>,
    seller: Option<SellerRead>,
    item: Option<ItemRead>,
}

/// What is said now. `see` is told of each picture; `entries` is what a view shows.
pub struct Now {
    /// Each reader's panel, by the reader's name.
    panel_of: HashMap<String, String>,
    looked: Option<u64>,
    /// Where the last pictures could not be taken: when the one before them was.
    away: Option<f64>,
    missed: bool,
    given: Option<Given>,
    held: Vec<Held>,
    /// The panels that are open for certain, and what is said.
    shown: (Vec<String>, Vec<Said>),
}

fn once(names: impl Iterator<Item = String>) -> Vec<String> {
    names.fold(Vec::new(), |mut found, name| {
        if !found.contains(&name) {
            found.push(name);
        }
        found
    })
}

impl Values {
    /// From the values that the engine has accepted.
    pub fn of(values: &Snapshot) -> Self {
        let seen = |name| values.get(name).filter(|found| found.visible).and_then(|found| found.value.as_ref());
        let item = if let Some(Value::EquipmentNumbers(items)) = seen("equipment_numbers") { items.first() } else { None };
        Self {
            newest: values.0.iter().map(|(_, found)| found.read_at).reduce(f64::max),
            seller: if let Some(Value::PlayerShop(shop)) = seen("player_shop") { Some(SellerRead::of(shop)) } else { None },
            item: item.filter(|item| item.name.is_some()).map(|item| if item.stats.is_none() { ItemRead::Name } else { ItemRead::Stats }),
        }
    }
}

impl Now {
    pub fn new(panel_of: HashMap<String, String>) -> Self {
        Self { panel_of, looked: None, away: None, missed: false, given: None, held: Vec::new(), shown: Default::default() }
    }

    /// Whether a display's last lines still hold though nothing is said: after pictures that could not be taken, and with the first one after them.
    pub fn missed(&self) -> bool {
        self.missed
    }

    fn panel(&self, reader: &str) -> String {
        self.panel_of.get(reader).map_or(reader, String::as_str).to_string()
    }

    /// Takes in where the readers looked in the last picture, with the values of the same picture.
    pub fn see(&mut self, looked: &Looked, values: Values) {
        if self.looked == Some(looked.number) || looked.time.zip(values.newest).is_some_and(|(time, newest)| newest > time) {
            return; // the second: the engine was just putting a picture's answers in place, and gives nothing unread in between
        }
        self.looked = Some(looked.number);
        if !looked.taken {
            if looked.over {
                self.held.clear();
            }
            self.missed = !looked.over && (self.away.is_none() || self.missed);
            self.away = looked.time;
            self.shown = Default::default();
            return;
        }
        let away = self.away.take();
        if away.zip(looked.time).is_some_and(|(away, time)| time - away >= FAILING) {
            self.held.clear();
            self.missed = false;
        }
        if away.is_none() {
            self.missed = false;
        }
        let Some(time) = looked.time.filter(|_| !(looked.areas.is_empty() && looked.unread.is_empty() && looked.perhaps.is_empty())) else {
            self.held.clear();
            self.shown = Default::default();
            return;
        };
        let unread: Vec<UnreadPart> = looked.unread.iter().filter(|one| (one.reader, one.part) != FOR_PLUGINS).cloned().collect();
        let areas = || looked.areas.iter().map(|(name, _)| self.panel(name));
        let panels = once(areas().chain(unread.iter().map(|one| self.panel(one.reader))));
        let certain = unread.iter().chain(&looked.perhaps).filter(|one| (one.reader, one.part, one.code) != GAVE_UP);
        let known = once(areas().chain(certain.map(|one| self.panel(one.reader))));
        let minimap = looked.areas.iter().find(|(name, _)| *name == "minimap").map(|(_, reason)| *reason);
        self.keep(Given { unread, panels, minimap, seller: values.seller, item: values.item }, time);
        // Not with the first picture after a missed one: a plugin's drawing can still be the one without a picture, which tells nothing
        let long: Vec<_> = self.held.iter().filter(|one| away.is_none() && time - one.since >= one.after).map(|one| &one.what).collect();
        self.shown = (known, say(&long));
    }

    /// Takes over what holds in this picture, each with the time since when it does.
    fn keep(&mut self, given: Given, time: f64) {
        if self.given.as_ref() != Some(&given) || self.held.is_empty() {
            let mut now = self.holding(&given, time);
            for one in &mut now {
                one.since = self.held.iter().find(|before| before.same == one.same).map_or(time, |before| before.since);
            }
            self.held = now;
            self.given = Some(given);
        }
        for one in &mut self.held {
            one.since = one.since.min(time); // a clock that went back
        }
    }

    /// The parts that fail in one picture, and what is read of the panels of which none does.
    fn holding(&self, given: &Given, time: f64) -> Vec<Held> {
        let mut parts: Vec<(&String, Vec<Part>)> = given.panels.iter().map(|panel| (panel, Vec::new())).collect();
        let mut add = |panel: &str, one: Part| {
            if let Some((_, its)) = parts.iter_mut().find(|(known, _)| *known == panel) {
                its.push(one);
            }
        };
        for one in &given.unread {
            add(&self.panel(one.reader), one.into());
        }
        if let Some(SellerRead::Unread { covered }) = given.seller {
            let how = covered.map(|covered| (if covered { "covered" } else { "in_view" }.to_string(), Known::Whole(1)));
            add("player_shop", Part { facts: how.into_iter().collect(), ..Part::new("player_shop", "seller", "unread") });
        }
        // Its other reasons are none: a small minimap shows no name
        if let Some(reason @ ("unreadable" | "not_in_table")) = given.minimap {
            add("minimap", Part::new("minimap", "map", reason));
        }
        let mut found = Vec::new();
        for (panel, its) in parts {
            let whole = match panel.as_str() {
                "player_shop" if given.seller == Some(SellerRead::Read) => "all",
                "minimap" if given.minimap == Some("") => "all",
                "descriptions" => given.item.map_or("", |item| if item == ItemRead::Name { "name" } else { "stats" }),
                _ => "",
            };
            let mut alike: Vec<Which> = Vec::new();
            for one in &its {
                let (which, words) = which(one, panel);
                alike.push(which.clone());
                let count = alike.iter().filter(|other| **other == which).count();
                let after = words.map_or(HOLDS, |words| words.holds);
                found.push(Held { same: Same::Part(panel.clone(), which, count), what: Holding::Part(panel.clone(), one.clone()), after, since: time });
            }
            let reads = words::of(panel).and_then(|words| words.reads.iter().find(|(what, _)| *what == whole)).filter(|_| its.is_empty());
            if let Some((_, text)) = reads {
                let said = Said { panel: panel.clone(), text: text.to_string(), part: String::new(), todo: String::new(), short: String::new(), worn: false, of: BTreeSet::new() };
                found.push(Held { same: Same::Read(said.text.clone()), what: Holding::Read(said), after: HOLDS, since: time });
            }
        }
        found
    }

    /// The view's `now`: one entry for each panel in the picture, or of which something is said.
    pub fn entries(&self, telling: &Telling) -> Vec<Entry> {
        let (panels, said) = &self.shown;
        let mut found: Vec<Entry> = once(panels.iter().cloned().chain(said.iter().map(|one| one.panel.clone())))
            .into_iter()
            .map(|panel| Entry { title: title_of(&panel), panel, reads: None, unread: Vec::new() })
            .collect();
        found.sort_by_key(|one| PANELS.iter().position(|known| known.panel == one.panel).unwrap_or(PANELS.len()));
        for one in said {
            let Some(entry) = found.iter_mut().find(|entry| entry.panel == one.panel) else { continue };
            if one.part.is_empty() {
                entry.reads = Some(one.text.clone());
            } else {
                entry.unread.push(Sentence { text: one.text.clone(), todo: one.todo.clone(), short: one.short.clone(), told_by: told_by(one, telling) });
            }
        }
        found
    }
}

/// What is said of all that has held for long enough.
fn say(long: &[&Holding]) -> Vec<Said> {
    let (mut said, mut parts): (Vec<Said>, Vec<(&String, Vec<Part>)>) = Default::default();
    for one in long {
        match one {
            Holding::Read(read) => said.push(read.clone()),
            Holding::Part(panel, part) => match parts.iter_mut().find(|(known, _)| *known == panel) {
                Some((_, its)) => its.push(part.clone()),
                None => parts.push((panel, vec![part.clone()])),
            },
        }
    }
    said.extend(parts.iter().flat_map(|(panel, its)| sentences(panel, its)));
    said
}

/// The plugins that tell all of it on their panel now, each with the parts of its panel that do: for every reason, and every stat or row that it names,
/// those that tell it, of which a display must draw one.
fn told_by(one: &Said, telling: &Telling) -> Vec<Teller> {
    if one.worn {
        return Vec::new();
    }
    let tells = |told: &Told, (code, exactly): &(Code, Which)| {
        let same = |facts: &Vec<_>| which(&Part { code: told.code.clone(), facts: facts.clone() }, &one.panel).0 == *exactly;
        told.code == *code && told.facts.as_ref().is_none_or(same)
    };
    let of_one = |its: &[(usize, Vec<Told>)], each| {
        let mut at: Vec<_> = its.iter().filter(|(_, marks)| marks.iter().any(|told| tells(told, each))).map(|(at, _)| *at).collect();
        at.sort_unstable();
        at
    };
    let all = telling.iter().map(|(plugin, its)| Teller { plugin: plugin.clone(), at: one.of.iter().map(|each| of_one(its, each)).collect() });
    all.filter(|teller| teller.at.iter().all(|at| !at.is_empty())).collect()
}

/// One panel in the view's `now`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    pub panel: String,
    pub title: String,
    pub reads: Option<String>,
    pub unread: Vec<Sentence>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sentence {
    pub text: String,
    /// What the player can do.
    pub todo: String,
    /// For a place with room for 48 letters.
    pub short: String,
    pub told_by: Vec<Teller>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Teller {
    pub plugin: String,
    /// For each thing that the sentence tells, the parts of the plugin's panel that tell it.
    pub at: Vec<Vec<usize>>,
}

impl From<&Entry> for Json {
    /// As a view has it.
    fn from(entry: &Entry) -> Self {
        let teller = |one: &Teller| {
            let at: Json = one.at.iter().map(|places| places.iter().map(|&place| Json::Whole(place as i64)).collect()).collect();
            Json::from(Object::new().with("plugin", one.plugin.as_str()).with("at", at))
        };
        let sentence = |one: &Sentence| {
            let words = Object::new().with("text", one.text.as_str()).with("do", one.todo.as_str()).with("short", one.short.as_str());
            Json::from(words.with("told_by", one.told_by.iter().map(teller).collect::<Json>()))
        };
        let head = Object::new().with("panel", entry.panel.as_str()).with("title", entry.title.as_str()).with("reads", entry.reads.as_deref());
        head.with("unread", entry.unread.iter().map(sentence).collect::<Json>()).into()
    }
}
