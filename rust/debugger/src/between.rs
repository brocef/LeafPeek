//! What is drawn from a picture between two looks. Outlines and labels go where the newest picture has them, with what it read. All else stays as the last look
//! had it: the panel's rows but for the recent events, what they explain, what the Debugger remembers, and each mark for what does not read. A mark is all that is red or violet.
//!
//! So a part that reads in every other picture keeps its mark, or stays without one, until the next look, and does not flicker. This holds for whole areas and
//! values (`with_the_look_s_marks`) and for each place of a list (`places`).

use std::collections::BTreeMap;

use types::protocol::{Area, Current, Named, State};

use crate::items::{ITEMS, RED, REMEMBERED, current, drawn, items};
use crate::memory::Remembered;
use crate::shapes::{Outline, Shape, Text};
use crate::{Group, Item, boxes, label_of};

/// What the last look gave.
#[derive(Debug)]
pub struct Look {
    pub state: State,
    /// All that was drawn from it but the boxes around the areas (`boxes`).
    pub drawn: Vec<Group>,
}

/// The value whose items are drawn in this group.
fn value_of(group: &str) -> Option<&'static str> {
    Some(match group {
        "inventory" => "inventory",
        "shops" => "shop",
        "player_shops" => "player_shop",
        "descriptions" => "descriptions",
        _ => return None,
    })
}

/// Whether the look showed this value, read or not.
fn was_shown(look: &State, name: &str) -> bool {
    if ITEMS.contains(&name) { drawn(look, name).is_some() } else { look.areas.iter().any(|(reader, _)| label_of(reader).is_some_and(|label| label.values.contains(&name))) }
}

/// Seconds that pictures between show a value at most while no look reads it, counted from the look whose value they replaced first. As `LASTS` in
/// `rust/engine/src/glance.rs`.
const LASTS: f64 = 1.0;

/// Notes the values that this picture between shows newer than the look before it.
pub fn note_replaced(replaced: &mut BTreeMap<String, f64>, look: &State, now: &State) {
    let Some(taken) = look.picture_time else { return };
    for (name, _) in now.values.iter().filter(|(name, newer)| look.values.get(name).is_some_and(|own| newer.read_at > own.read_at)) {
        replaced.entry(name.to_owned()).or_insert(taken);
    }
}

/// The look with the values over it that it did not read and `newest`, the picture drawn before it, still showed; None where there are none. The host sends the
/// look first and this right after it, so without it an older number would stand there for a moment.
pub fn laid_over(look: &State, newest: &State, replaced: &BTreeMap<String, f64>) -> Option<State> {
    let taken = look.picture_time?;
    let mut any = false;
    let value = |(name, own): (&str, &Current)| {
        let newer = newest
            .values
            .get(name)
            .filter(|newer| !own.visible && !own.value.is_null() && newer.read_at > own.read_at && replaced.get(name).is_some_and(|since| taken - since < LASTS));
        any |= newer.is_some();
        let found = newer.map_or_else(|| own.clone(), |newer| Current { visible: own.visible, ..newer.clone() });
        (name.to_owned(), found)
    };
    let values = Named(look.values.iter().map(value).collect());
    any.then(|| State { values, ..look.clone() })
}

/// The state with what the newest picture read and where, but with the look's word on what reads and how old it is. What the look did not have is as the newest
/// picture has it, if it read there.
fn with_the_look_s_marks(now: &State, look: &State) -> State {
    let taken = now.picture_time.unwrap_or(now.time);
    let value = |(name, found): (&str, &Current)| {
        let marked = match look.values.get(name).filter(|_| was_shown(look, name)) {
            Some(then) if current(look, then) => Current { read_at: found.read_at.max(taken), visible: then.visible, ..found.clone() },
            // As old as it is, but never as if read in the newest picture
            Some(then) => Current { read_at: found.read_at.max(then.read_at).min(taken.next_down()), visible: then.visible, ..found.clone() },
            None => found.clone(),
        };
        (name.to_owned(), marked)
    };
    let area = |(name, area): (&str, &Area)| {
        let reason = match look.areas.get(name) {
            Some(then) => then.reason.clone(),
            None => area.reason.is_empty().then(String::new)?,
        };
        Some((name.to_owned(), Area { reason, ..area.clone() }))
    };
    let gone = look.areas.iter().filter(|(name, then)| !then.reason.is_empty() && !now.areas.has(name)).map(|(name, then)| (name.to_owned(), then.clone()));
    State {
        values: Named(now.values.iter().map(value).collect()),
        areas: Named(now.areas.iter().filter_map(area).chain(gone).collect()),
        unread: look.unread.clone(),
        picture_time: Some(taken),
        new_picture_time: Some(taken), // it is never the last one sent again
        ..now.clone()
    }
}

fn is_mark(colour: &str) -> bool {
    [RED, REMEMBERED].contains(&colour)
}

/// An outline with its number, or a text that stands alone.
#[derive(Debug, Clone)]
struct Placed {
    shapes: Vec<Shape>,
    /// Where an outline is in its area, in the interface's pixels.
    at: Option<(i64, i64)>,
    /// The number in it, without the word behind that of an empty slot.
    number: Option<String>,
    mark: bool,
}

impl Placed {
    /// Whether both can be the same slot or row. An outline without a number can be any.
    fn is(&self, other: &Self) -> bool {
        self.at.is_some() && self.at == other.at && (self.number == other.number || self.number.is_none() || other.number.is_none())
    }
}

/// The shapes of a group, each outline with the number that `items` wrote into it.
fn places(group: &Group, area: Option<&Area>) -> Vec<Placed> {
    let (left, top, scale) = area.map_or((0.0, 0.0, 1.0), |area| (area.x, area.y, area.scale as f64));
    let mut found: Vec<Placed> = Vec::new();
    let mut last: Option<(f64, f64)> = None;
    for item in &group.items {
        let shape = if let Item::Shape(shape) = item { shape.clone() } else { continue };
        match &shape {
            Shape::Outline(Outline { x, y, colour, .. }) => {
                last = Some((x + scale, y + scale));
                let at = Some((((x - left) / scale).round() as i64, ((y - top) / scale).round() as i64));
                found.push(Placed { at, number: None, mark: is_mark(colour), shapes: vec![shape] });
            }
            Shape::Text(Text { x, y, text, colour, right, .. }) => {
                let inside = last.take().is_some_and(|(left, top)| !right && (x - left).abs() < 1e-6 && (y - top).abs() < 1e-6);
                match found.last_mut().filter(|_| inside) {
                    Some(outline) => {
                        outline.number = text.split(' ').next().map(str::to_owned);
                        outline.shapes.push(shape);
                    }
                    None => found.push(Placed { at: None, number: None, mark: is_mark(colour), shapes: vec![shape] }),
                }
            }
        }
    }
    found
}

/// The shapes moved as far as the area went since the look.
fn moved(shapes: Vec<Shape>, from: Option<&Area>, to: Option<&Area>) -> impl Iterator<Item = Item> {
    let (right, down) = from.zip(to).map_or((0.0, 0.0), |(from, to)| (to.x - from.x, to.y - from.y));
    shapes.into_iter().map(move |mut shape| {
        let (x, y) = match &mut shape {
            Shape::Outline(outline) => (&mut outline.x, &mut outline.y),
            Shape::Text(text) => (&mut text.x, &mut text.y),
        };
        (*x, *y) = (*x + right, *y + down);
        Item::Shape(shape)
    })
}

/// Everything to draw from a picture between. `memory`: a copy, which nobody uses again.
pub fn groups(now: &State, look: &Look, mut memory: Remembered) -> Vec<Group> {
    let state = with_the_look_s_marks(now, &look.state);
    let mut found = boxes(&state);
    let read = items(&state, &mut memory);
    // The look's groups, in its order, so that the panel stays as it is
    for group in &look.drawn {
        let of = value_of(group.name);
        let (from, to) = (of.and_then(|name| look.state.areas.get(name)), of.and_then(|name| state.areas.get(name)));
        let newest: Vec<Placed> = read.iter().filter(|other| other.name == group.name).flat_map(|other| places(other, to)).collect();
        // The inventory says of each slot that is empty that it is, and has no outline there. A shop's row without one is a row that does not read
        let stays_unread = matches!(of, Some("shop" | "player_shop")) && read.iter().any(|other| other.name == group.name);
        let stays = |one: &Placed| {
            if one.mark {
                // Not where another row or slot stands by now
                return !newest.iter().any(|other| !other.mark && other.at.is_some() && other.at == one.at && !other.is(one));
            }
            newest.iter().any(|other| other.mark && other.is(one)) || stays_unread && !newest.iter().any(|other| other.at == one.at)
        };
        let shapes = places(group, from).into_iter().filter(stays).flat_map(|one| moved(one.shapes, from, to));
        let rows = group.items.iter().filter(|item| !matches!(item, Item::Shape(_))).cloned();
        found.push(Group { items: shapes.chain(rows).collect(), name: group.name });
    }
    for group in &read {
        let of = value_of(group.name);
        let then = |other: &&Group| other.name == group.name;
        let marks: Vec<Placed> = look.drawn.iter().filter(then).flat_map(|other| places(other, of.and_then(|name| look.state.areas.get(name)))).filter(|one| one.mark).collect();
        let shown = places(group, of.and_then(|name| state.areas.get(name))).into_iter().filter(|one| !one.mark && !marks.iter().any(|mark| mark.is(one)));
        found.push(Group { items: shown.flat_map(|one| one.shapes).map(Item::Shape).collect(), name: group.name });
    }
    found
}
