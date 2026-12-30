//! The host's check of what a plugin drew. Follows the first part of `leafpeek/host/ui_parts.py`.
//!
//! What it says of a mistake names the place by position and by LeafPeek's own field names ("panel 2, table, row 14, cell 3: a price below 0"), never a
//! text or an unknown field that the plugin sent, since that may be text read from the game.

mod fields;
mod parts;
mod shapes;
mod view;
#[rustfmt::skip] // written by a command
mod words;

use std::collections::{BTreeMap, BTreeSet};

use crate::protocol::Fact;
use crate::{Json, Object};

pub(super) use fields::within;
pub use fields::{At, is_colour, is_number};
use fields::{Fields, field, is_text, list, object, text, truth, whole};
pub use parts::{check_part, check_value};
pub use shapes::check_shape;
pub use view::{Drawn, Taken, check_view, is_plugin_name};
pub use words::*;

/// What a plugin sent that cannot be used, or what a plugin's own code made wrongly. Follows `Wrong`, a kind of ValueError.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wrong {
    /// The name of Python's error, which a plugin's panel shows before the text: "Wrong", "ValueError" or "TypeError".
    pub kind: &'static str,
    pub text: String,
}

impl Wrong {
    pub fn new(kind: &'static str, text: impl Into<String>) -> Self {
        Self { kind, text: text.into() }
    }
}

impl std::fmt::Display for Wrong {
    fn fmt(&self, out: &mut std::fmt::Formatter) -> std::fmt::Result {
        out.write_str(&self.text)
    }
}

impl std::error::Error for Wrong {}

pub type Checked<T = ()> = Result<T, Wrong>;

/// What one drawing holds, for the host's limits.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Count {
    /// The drawing is of one of LeafPeek's own plugins, whose shapes may say what they follow. Not counted: whoever checks a drawing sets it first.
    pub own: bool,
    /// Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges.
    pub entries: usize,
    /// Today's rows (no `type`) by their pieces, a row without pieces as one.
    pub today: usize,
    /// What today's rows are once they have a type: each a part, and each of its pieces. The overlay gets them so, and counts them among its entries.
    pub turned: usize,
    /// Chart points, band triples and spark numbers.
    pub points: usize,
    /// Every text, ids included.
    pub letters: usize,
    /// What can be clicked, typed in or paged.
    pub ids: usize,
    /// Button pieces of rows: each is a window on today's overlay.
    pub row_buttons: usize,
    pub shapes: usize,
}

/// Whether a drawing that holds this keeps to the limits of a whole drawing.
pub fn check_limits(count: &Count) -> Checked {
    for (found, most, what) in [
        (count.shapes, MOST_DRAWN, "shapes"),
        (count.entries, MOST_PANEL, "panel entries"),
        (count.points, MOST_POINTS, "chart points"),
        (count.letters, MOST_LETTERS, "letters"),
        (count.ids, MOST_IDS, "ids"),
        (count.row_buttons, MOST_BUTTONS, "buttons in rows"),
        (count.shapes + count.today, MOST_DRAWN, "shapes and pieces of today's rows together"),
    ] {
        if found > most {
            let most = if most < 1000 { most.to_string() } else { format!("{},{:03}", most / 1000, most % 1000) };
            return Err(Wrong::new("Wrong", format!("too much to draw: more than {most} {what}")));
        }
    }
    Ok(())
}

/// How the ID whose icon shows an item is found: from the ID or the name that a cell gives. None where no icon is certain.
pub type Icons<'a> = &'a dyn Fn(&Json) -> Option<i64>;

/// A drawing's `panel`, `web_panel` or `overview`, checked, with today's rows converted and items turned into the IDs of their icons. `called` is the
/// word that its places begin with. `groups` are the plugin's, which a part's `when` may name; None where no part has a `when`.
pub fn check_panel(panel: &Json, count: &mut Count, called: &str, groups: Option<&[&str]>, icons: Icons) -> Checked<Vec<Object>> {
    let entries = list(panel, &At::NOWHERE, &format!("the {called}"))?;
    let one = |(number, entry)| {
        let place = At::top(called, number);
        check_grouped(entry, &place, count, groups, |entry, count| Ok(with_icons(check_part(entry, &place, count)?, icons)))
    };
    (1..).zip(entries).map(one).collect()
}

/// A shape, or a part at the top of the panel, as `check` gives it, with its `when`: the plugin's groups that must be shown (true) or hidden (false) for
/// a display to draw it.
pub fn check_grouped(entry: &Json, place: &At, count: &mut Count, groups: Option<&[&str]>, check: impl FnOnce(&Json, &mut Count) -> Checked<Object>) -> Checked<Object> {
    let (Some(groups), Some(when)) = (groups, entry.get("when")) else { return check(entry, count) };
    let Some(when) = when.object().filter(|when| !when.is_empty()) else { return Err(place.wrong("its when does not name a group")) };
    for (name, shown) in when.iter() {
        if !groups.contains(&name) {
            return Err(place.wrong("its when names a group that the plugin.yaml does not declare"));
        }
        truth(shown, place, "a group in its when")?;
        count.letters += name.chars().count();
    }
    let mut rest = entry.object().cloned().unwrap_or_default();
    rest.remove("when");
    Ok(check(&Json::Object(rest), count)?.with("when", when.clone()))
}

/// What a part of a panel tells the player that it does not read: all parts with this code, or the one with these facts.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub struct Told {
    pub reader: String,
    pub part: String,
    pub code: String,
    /// None when all parts with that code are meant.
    pub facts: Option<Vec<(String, Fact)>>,
}

/// By the number of a part of the panel, from 0, what does not read and is told there.
pub type Explains = BTreeMap<usize, BTreeSet<Told>>;

/// The fields of an entry of `explains`, which is for web pages and so not among the elements.
const EXPLAINS: Fields = Fields { all: &["at", "of"], needed: &["at", "of"] };

/// A drawing's `explains`. `parts`: how many the panel has.
pub fn check_explains(given: &Json, parts: usize, count: &mut Count) -> Checked<Explains> {
    let mut found = Explains::new();
    for (number, entry) in (1..).zip(list(given, &At::NOWHERE, "the drawing's explains")?) {
        let place = At::top("explains", number);
        let fields = object(entry, &place, &EXPLAINS)?;
        let at = whole(field(fields, "at"), &place, "at", 0, BIGGEST)?;
        let of = list(field(fields, "of"), &place, "of")?;
        let at = usize::try_from(at).ok().filter(|&at| at < parts).ok_or_else(|| place.wrong("its at is no part of the panel"))?;
        if !of.iter().all(|one| one.list().is_some_and(|one| matches!(one.len(), 3 | 4))) {
            return Err(place.wrong("its of has something else than a reader, a part, a code and perhaps facts"));
        }
        count.entries += of.len();
        let told = of.iter().map(|one| check_told(one.list().unwrap_or_default(), &place, count)).collect::<Checked<BTreeSet<_>>>()?;
        found.entry(at).or_default().extend(told);
    }
    Ok(found)
}

fn check_told(one: &[Json], place: &At, count: &mut Count) -> Checked<Told> {
    let mut word = |at: usize| text(one.get(at).unwrap_or(&Json::Null), place, "a word of its of", count, LONGEST_TEXT).map(str::to_owned);
    let (reader, part, code) = (word(0)?, word(1)?, word(2)?);
    let Some(facts) = one.get(3) else { return Ok(Told { reader, part, code, facts: None }) };
    let known = |fact: &Json| is_text(fact) || matches!(fact, Json::Whole(_) | Json::Huge(_));
    let Some(facts) = facts.object().filter(|facts| facts.iter().all(|(_, fact)| known(fact))) else {
        return Err(place.wrong("the facts in its of are not an object with whole numbers and texts"));
    };
    count.entries += facts.len();
    let mut found = Vec::new();
    for (name, fact) in facts.iter() {
        text(&name.into(), place, "a fact's name in its of", count, LONGEST_TEXT)?;
        let fact = match fact {
            Json::Whole(number) => Fact::Whole(*number),
            Json::Huge(digits) => Fact::Word(digits.clone()), // no reader says such a number, so it is about nothing
            _ => Fact::Word(text(fact, place, "a fact in its of", count, LONGEST_TEXT)?.to_owned()),
        };
        found.push((name.to_owned(), fact));
    }
    Ok(Told { reader, part, code, facts: Some(found) })
}

/// The objects in a list that a part has under this name.
fn objects<'a>(fields: &'a mut Object, name: &str) -> impl Iterator<Item = &'a mut Object> {
    let entries = if let Some(Json::List(entries)) = fields.get_mut(name) { entries.as_mut_slice() } else { &mut [] };
    entries.iter_mut().filter_map(|entry| if let Json::Object(fields) = entry { Some(fields) } else { None })
}

/// Does something with every cell of the tables in a part, in sections and rows' details too.
fn each_cell(part: &mut Object, act: &mut dyn FnMut(&mut Object)) {
    match part.get("type").and_then(Json::text) {
        Some("section") => objects(part, "parts").for_each(|one| each_cell(one, act)),
        Some("table") => {
            for row in objects(part, "rows") {
                objects(row, "cells").for_each(&mut *act);
                objects(row, "detail").for_each(|one| each_cell(one, act));
            }
        }
        _ => {}
    }
}

/// A checked part with each cell's `item` as the ID whose icon shows it, or without it where no icon is certain. Follows `_with_icons`.
fn with_icons(mut part: Object, icons: Icons) -> Object {
    each_cell(&mut part, &mut |cell| {
        if let Some(id) = cell.remove("item").and_then(|item| icons(&item)) {
            cell.set("item", id);
        }
    });
    part
}

/// The IDs of the items that a panel checked by `check_panel` names, in sections and rows' details too.
pub fn items_in(panel: &[Object]) -> BTreeSet<i64> {
    let mut found = BTreeSet::new();
    for part in panel {
        each_cell(&mut part.clone(), &mut |cell| found.extend(cell.get("item").and_then(Json::whole)));
    }
    found
}

/// A copy of a checked panel, or of anything in one, with every text changed, and the ids as they are: a display sends those back.
pub fn with_texts(entry: &Json, change: &dyn Fn(&str) -> String) -> Json {
    match entry {
        Json::Text(text) => change(text).into(),
        Json::List(entries) => entries.iter().map(|one| with_texts(one, change)).collect(),
        Json::Object(fields) => {
            let changed = |(name, value): (&str, &Json)| (name.to_owned(), if matches!(name, "id" | "chosen") { value.clone() } else { with_texts(value, change) });
            Json::Object(fields.iter().map(changed).collect())
        }
        _ => entry.clone(),
    }
}
