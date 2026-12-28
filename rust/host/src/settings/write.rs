//! Writing values: quoted in a message, and as a settings file. Also what cannot be written, since it is too deep, too long or holds itself.

use std::collections::{HashMap, HashSet};

use python::json::{quoted, repr_number};
use yaml::{Data, Id, Item, MOST_DIGITS, dump};

use super::{ADDED, DEEPEST, Setting, Value};

/// Letters of a value quoted in a message.
pub(super) const LONGEST_EXCERPT: usize = 100;
/// So wide that no text goes on in the next line.
const WIDTH: usize = 1_000_000;
const HEADER: [&str; 3] = [
    "# Change a value and save; LeafPeek notices within 3 seconds. A value it cannot use is replaced by its default,",
    "# and LeafPeek says so. LeafPeek writes this file again when a setting is changed from the overlay or the web",
    "# page, so comments of your own are not kept. Delete the file to go back to the defaults.",
];
const NOT_DECLARED: &str = "# Not a setting of this version; kept as it was:";

/// The start of a value as JSON, at most 100 letters, with "…" when there was more, for a message that quotes it. The time does not hang on how long
/// the whole would be: YAML can share lists, so 30 short lines can stand for a billion letters.
pub fn excerpt(data: &Data, item: Id) -> String {
    json_start(data, item, LONGEST_EXCERPT)
}

pub(super) fn json_start(data: &Data, item: Id, longest: usize) -> String {
    let mut pieces = Pieces { data, longest, text: String::new(), length: 0, inside: Vec::new() };
    if pieces.value(item, "").is_some() {
        return pieces.text;
    }
    pieces.text.chars().take(longest).chain(['…']).collect()
}

/// Python's `json.JSONEncoder(ensure_ascii=False, default=str).iterencode`, which hands out a piece at a time. None stops it: there is enough, or
/// what comes cannot be written.
struct Pieces<'a> {
    data: &'a Data,
    longest: usize,
    text: String,
    length: usize,
    /// The lists and mappings on the way down.
    inside: Vec<Id>,
}

impl Pieces<'_> {
    fn add(&mut self, piece: &str) -> Option<()> {
        self.text += piece;
        self.length += piece.chars().count();
        (self.length <= self.longest).then_some(())
    }

    /// `before` is the sign before the value, which Python hands out in one piece with a plain one.
    fn value(&mut self, id: Id, before: &str) -> Option<()> {
        let plain = match self.data.get(id) {
            Item::Date(date) => quoted(&date.to_string(), false),
            Item::DateTime(time) => quoted(&time.to_string(), false),
            Item::List(items) => return self.holder(id, before, items.is_empty(), "[]", |pieces| pieces.list(items)),
            Item::Map(pairs) => return self.holder(id, before, pairs.is_empty(), "{}", |pieces| pieces.map(pairs)),
            Item::Text(text) => quoted(text, false),
            item => plain(item)?,
        };
        self.add(&format!("{before}{plain}"))
    }

    fn holder(&mut self, id: Id, before: &str, empty: bool, signs: &str, inner: impl FnOnce(&mut Self) -> Option<()>) -> Option<()> {
        self.add(before)?;
        if empty {
            return self.add(signs);
        }
        if self.inside.contains(&id) || self.inside.len() > DEEPEST {
            return None; // it holds itself, or is deeper than anything that comes here
        }
        self.inside.push(id);
        inner(self)?;
        self.inside.pop();
        Some(())
    }

    fn list(&mut self, items: &[Id]) -> Option<()> {
        for (number, &item) in items.iter().enumerate() {
            self.value(item, if number == 0 { "[" } else { ", " })?;
        }
        self.add("]")
    }

    fn map(&mut self, pairs: &[(Id, Id)]) -> Option<()> {
        self.add("{")?;
        for (number, &(name, value)) in pairs.iter().enumerate() {
            let name = match self.data.get(name) {
                Item::Text(text) => quoted(text, false),
                item => format!("\"{}\"", plain(item)?), // JSON cannot name anything with a date
            };
            self.add(if number == 0 { "" } else { ", " })?;
            self.add(&name)?;
            self.add(": ")?;
            self.value(value, "")?;
        }
        self.add("}")
    }
}

/// Nothing, true, false or a number in JSON. None for anything else, and for a number that Python does not write out.
fn plain(item: &Item) -> Option<String> {
    Some(match item {
        Item::Null => "null".to_string(),
        Item::Bool(value) => value.to_string(),
        Item::Whole(value) if !value.too_long() => value.to_string(),
        Item::Float(value) if value.is_nan() => "NaN".to_string(),
        Item::Float(value) if value.is_infinite() => if *value > 0.0 { "Infinity" } else { "-Infinity" }.to_string(),
        Item::Float(value) => repr_number(*value),
        _ => return None,
    })
}

/// What a list holds, or a mapping's names and then its values.
fn children(item: &Item) -> Vec<Id> {
    match item {
        Item::List(items) => items.clone(),
        Item::Map(pairs) => pairs.iter().map(|&(name, _)| name).chain(pairs.iter().map(|&(_, value)| value)).collect(),
        _ => Vec::new(),
    }
}

/// `_too_long`: whether the value holds, anywhere inside it, a whole number with more digits than Python writes out.
pub(super) fn too_long(data: &Data, item: Id) -> bool {
    let (mut waiting, mut seen) = (vec![item], HashSet::new());
    while let Some(id) = waiting.pop() {
        match data.get(id) {
            Item::Whole(value) if value.too_long() => return true,
            holder @ (Item::List(_) | Item::Map(_)) if seen.insert(id) => waiting.extend(children(holder)),
            _ => {}
        }
    }
    false
}

/// `_digits`.
pub(super) fn digits() -> String {
    format!("a whole number of more than {MOST_DIGITS} digits")
}

/// `_shape`: why the value cannot be kept, or None. It holds lists or mappings nested more than `DEEPEST` deep, or one that holds itself. A list that
/// stands in several places is walked once.
pub(super) fn shape(data: &Data, item: Id) -> Option<String> {
    struct Frame {
        id: Id,
        left: std::vec::IntoIter<Id>,
        /// The deepest of what it holds so far.
        deepest: usize,
    }
    let holds = |id: Id| matches!(data.get(id), Item::List(_) | Item::Map(_));
    let frame = |id: Id| Frame { id, left: children(data.get(id)).into_iter(), deepest: 0 };
    if !holds(item) {
        return None;
    }
    let too_deep = || Some(format!("lists or mappings nested more than {DEEPEST} deep"));
    let (mut finished, mut walking, mut stack) = (HashMap::new(), HashSet::from([item]), vec![frame(item)]);
    while let Some(top) = stack.last_mut() {
        let Some(child) = top.left.next() else {
            let (id, depth) = (top.id, top.deepest + 1);
            stack.pop();
            walking.remove(&id);
            finished.insert(id, depth);
            if let Some(above) = stack.last_mut() {
                above.deepest = above.deepest.max(depth);
            }
            continue;
        };
        if !holds(child) {
            continue;
        }
        if walking.contains(&child) {
            return Some("a list or mapping that holds itself".to_string());
        }
        if let Some(&depth) = finished.get(&child) {
            top.deepest = top.deepest.max(depth);
            if stack.len() + depth > DEEPEST {
                return too_deep();
            }
            continue;
        }
        if stack.len() >= DEEPEST {
            return too_deep();
        }
        walking.insert(child);
        stack.push(frame(child));
    }
    None
}

/// `_short`: a number LeafPeek worked out, as the player would write it: 0.7934999999999999 becomes 0.7935. In full when the short one would not fit.
fn short(value: &Value, setting: &Setting) -> Value {
    if let Value::Float(number) = value
        && number.is_finite()
        && number.fract() != 0.0
        && let Ok(short) = format!("{number:.11e}").parse()
        && setting.fit(&Value::Float(short)).is_some()
    {
        return Value::Float(short);
    }
    value.clone()
}

/// The whole file: a comment above each setting, and names that are not declared kept at the end, exactly as they were read. `values` has one for each
/// setting. Only the numbers of the settings named in `shorten` are shortened.
pub fn render(title: &str, settings: &[Setting], values: &[(String, Value)], extras: (&Data, &[(Id, Id)]), shorten: &HashSet<String>) -> String {
    let mut lines = vec![format!("# Settings of {title}. LeafPeek made this file with the defaults.")];
    lines.extend(HEADER.map(str::to_string));
    let mut before = None;
    for (setting, (_, value)) in settings.iter().zip(values) {
        if before.is_none_or(|before| before == ADDED && setting.name != ADDED) {
            lines.push(String::new());
        }
        before = Some(&setting.name);
        lines.push(setting.comment());
        let value = if shorten.contains(&setting.name) { short(value, setting) } else { value.clone() };
        let mut data = Data::default();
        let pair = (data.add(Item::Text(setting.name.clone())), data.add(value.item()));
        lines.push(mapping(data, &[pair]));
    }
    if !extras.1.is_empty() {
        lines.extend([String::new(), NOT_DECLARED.to_string(), mapping(extras.0.clone(), extras.1)]);
    }
    lines.join("\n") + "\n"
}

fn mapping(mut data: Data, pairs: &[(Id, Id)]) -> String {
    let map = data.add(Item::Map(pairs.to_vec()));
    dump(&data, map, WIDTH).trim_end_matches('\n').to_string()
}
