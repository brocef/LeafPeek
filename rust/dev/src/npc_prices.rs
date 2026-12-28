//! What an NPC shop pays, which version 0.3 did not tell: the evenings with the player's own shop are played beside themselves with it (`evenings`), and nothing
//! may differ but what it adds, and one move: a row's only line of labels goes up to make room for the price below it.

use market::proof::evening::Evening;
use types::{Json, Object};

use crate::visits::differences;

/// The groups that a player can hide.
const GROUPS: [&str; 4] = ["deals", "values", "own_prices", "checks"];
/// How far above the row's middle a line of labels stands, for their size: the only one, and the upper of two. The lower of two stands at the middle.
const ALONE: f64 = 0.6;
const UPPER: f64 = 15.0 / 11.0;
/// How the hovered item's line begins.
const HOVERED: [&str; 2] = ["NPC ", "market sold "];
const EXPLAINED: &str = "NPC: what an NPC shop pays you for one.";

/// What was seen in all these evenings.
#[derive(Debug, Default)]
pub struct Seen {
    pub evenings: usize,
    /// Drawings with a price beside a row.
    pub priced: usize,
    /// Drawings with the hovered item's line.
    pub hovered: usize,
    /// Rows whose only line moved, once for each drawing and choice of groups.
    pub moved: usize,
}

fn text<'a>(of: &'a Json, name: &str) -> &'a str {
    of.get(name).and_then(Json::text).unwrap_or_default()
}

fn number(of: &Json, name: &str) -> f64 {
    of.get(name).and_then(Json::number).unwrap_or(f64::NAN)
}

/// The text of a row's first piece, on the page or on the panel, whose rows call them parts.
fn first_piece(row: &Json) -> &str {
    row.get("pieces").or_else(|| row.get("parts")).and_then(Json::list).and_then(<[Json]>::first).map_or("", |piece| text(piece, "text"))
}

/// The entries that stay while these groups are shown.
fn staying(entries: Option<&Json>, shown: &[bool; 4]) -> Vec<Object> {
    let is_shown = |group: &str| GROUPS.iter().zip(shown).any(|(name, shown)| *name == group && *shown);
    let holds = |entry: &Object| entry.get("when").and_then(Json::object).is_none_or(|when| when.iter().all(|(group, on)| on.truth() == Some(is_shown(group))));
    let plain = |entry: &Object| entry.iter().filter(|(name, _)| *name != "when").map(|(name, value)| (name, value.clone())).collect();
    entries.and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object).filter(|entry| holds(entry)).map(plain).collect()
}

/// Takes from both what is in both.
fn only_in_each(mut one: Vec<Json>, mut other: Vec<Json>) -> (Vec<Json>, Vec<Json>) {
    one.retain(|entry| match other.iter().position(|found| found == entry) {
        Some(at) => {
            other.remove(at);
            false
        }
        None => true,
    });
    (one, other)
}

/// The rows whose line moved, as it may; an error for anything else that differs in the shapes.
fn shapes(without: Vec<Json>, with: Vec<Json>) -> Result<(usize, usize), String> {
    let (prices, others): (Vec<Json>, Vec<Json>) = with.into_iter().partition(|shape| text(shape, "text").starts_with("NPC "));
    let (stood, stand) = only_in_each(without, others);
    if stood.len() != stand.len() {
        return Err(format!("{} labels are gone and {} new: {}", stood.len(), stand.len(), stood.iter().chain(&stand).map(Json::written).collect::<Vec<_>>().join(" ")));
    }
    let near = |one: f64, other: f64| (one - other).abs() < 1e-6;
    let mut rows: Vec<f64> = Vec::new();
    for now in &stand {
        let (size, high) = (number(now, "size"), number(now, "y"));
        let before = high + (UPPER - ALONE) * size;
        let same = |one: &&Json| {
            let but_height = |of: &Json| of.object().map(|of| of.iter().filter(|(name, _)| *name != "y").map(|(name, value)| (name.to_owned(), value.clone())).collect::<Vec<_>>());
            near(number(one, "y"), before) && but_height(one) == but_height(now)
        };
        let below = |price: &Json| near(number(price, "y"), high + UPPER * size) && near(number(price, "size"), size);
        if !stood.iter().any(|one| same(&one)) || !prices.iter().any(below) {
            return Err(format!("a label stands elsewhere: {}", now.written()));
        }
        if !rows.iter().any(|row| near(*row, high)) {
            rows.push(high);
        }
    }
    Ok((prices.len(), rows.len()))
}

/// A part of the page without what the price adds. `own`: within the section of the player's own shop, or of the item under the mouse.
fn without(part: &Json, section: &str) -> Json {
    match part {
        Json::List(parts) => {
            let added = |part: &Json| section.starts_with("Your shop") && first_piece(part).starts_with(EXPLAINED);
            parts.iter().filter(|part| !added(part)).map(|part| without(part, section)).collect()
        }
        Json::Object(fields) => {
            let section = if text(part, "type") == "section" { text(part, "title") } else { section };
            let columns = fields.get("columns").and_then(Json::list).unwrap_or_default();
            let column = columns.iter().position(|name| name.text() == Some("NPC")).filter(|_| section.starts_with("Your shop"));
            let but =
                |list: &Json| -> Json { list.list().unwrap_or_default().iter().enumerate().filter(|(at, _)| Some(*at) != column).map(|(_, one)| without(one, section)).collect() };
            let row = |row: &Json| -> Json {
                let one = |(name, value): (&str, &Json)| (name.to_owned(), if name == "cells" { but(value) } else { without(value, section) });
                row.object().map_or(Json::Null, |row| row.iter().map(one).collect::<Object>().into())
            };
            let field = |(name, value): (&str, &Json)| {
                let plain = match name {
                    "columns" if column.is_some() => but(value),
                    "rows" if column.is_some() => value.list().unwrap_or_default().iter().map(row).collect(),
                    _ => without(value, section),
                };
                (name.to_owned(), plain)
            };
            fields.iter().map(field).collect::<Object>().into()
        }
        Json::Text(words) if section == "Under the mouse" => {
            let end = HOVERED.iter().filter_map(|begins| words.find(&format!(": {begins}"))).min();
            words.get(..end.unwrap_or(words.len())).unwrap_or_default().into()
        }
        other => other.clone(),
    }
}

/// What differs between a drawing without the prices and one with them, but for what they add.
fn compared(plain: &Json, priced: &Json, seen: &mut Seen) -> Result<(), String> {
    let mut found = Vec::new();
    for name in ["explains", "web_panel", "overview", "data"] {
        let part = |of: &Json| of.get(name).cloned().unwrap_or(Json::Null);
        differences(&part(plain), &without(&part(priced), ""), name, &mut found);
    }
    if let Some((at, why)) = found.first() {
        return Err(format!("{at}: {}", why.replace("Python", "without").replace("Rust", "with")));
    }
    let (mut prices, mut hovered) = (0, 0);
    for choice in 0..1 << GROUPS.len() {
        let shown = std::array::from_fn(|place| choice >> place & 1 == 0);
        let of = |drawing: &Json, name: &str| -> Vec<Json> { staying(drawing.get(name), &shown).into_iter().map(Json::from).collect() };
        let (rows, with) = (of(plain, "panel"), of(priced, "panel"));
        let own = rows.iter().any(|row| first_piece(row).starts_with("Your shop"));
        let (gone, new) = only_in_each(rows, with);
        let is_line = |row: &Json| own && HOVERED.iter().any(|begins| first_piece(row).starts_with(begins));
        if !gone.is_empty() || new.len() > 1 || !new.iter().all(is_line) {
            return Err(format!("the panel: {}", gone.iter().chain(&new).map(Json::written).collect::<Vec<_>>().join(" ")));
        }
        let (labels, moved) = shapes(of(plain, "shapes"), of(priced, "shapes")).map_err(|why| format!("with {shown:?} of {GROUPS:?} shown, {why}"))?;
        let [_, values, ..] = shown;
        if (labels > 0 || !new.is_empty()) && !(own && values) {
            return Err("a price where none may be".to_owned());
        }
        (prices, hovered, seen.moved) = (prices + labels, hovered + new.len(), seen.moved + moved);
    }
    (seen.priced, seen.hovered) = (seen.priced + usize::from(prices > 0), seen.hovered + usize::from(hovered > 0));
    Ok(())
}

/// Plays a step with the prices too. `gave`, `log` and `database`: what came without them.
pub fn step(evening: &mut Evening, (at, message): (f64, &Json), (gave, log, database): (Option<&Json>, &Json, &Json), seen: &mut Seen) -> Result<(), String> {
    match (gave, evening.answer(at, message)?.as_ref()) {
        (None, None) => {}
        (Some(plain), Some(priced)) => compared(plain, priced, seen)?,
        _ => return Err("only one of both draws".to_owned()),
    }
    if Json::from(evening.log()) != *log {
        return Err("the log differs".to_owned());
    }
    if evening.changes()? != *database {
        return Err("the database differs".to_owned());
    }
    Ok(())
}
