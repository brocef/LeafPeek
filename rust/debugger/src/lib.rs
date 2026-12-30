//! The Debugger: shows on the game everything that LeafPeek reads, and where. Its panel lists what it noticed last, and the items on screen. Each kind of
//! drawing (inventory, NPC shops, player shops, item descriptions, gain messages, the other read areas, the recent events) is a group that a display can
//! hide; the Debugger always draws all of them. A place that something covers is drawn as it was read before (`memory`), in violet with its age, never as
//! if read now. A part that does not read has an outline, and a line that says which part, why and how far the reading came (`unread`). Follows
//! `leafpeek/plugins/debugger/main.py`.
//!
//! It asks for every picture. From one between two looks it takes the outlines and labels alone (`between`). The recent events are no part of a picture, so
//! they are listed anew each time.

mod between;
mod geometry;
mod items;
mod memory;
mod rows;
mod shapes;
mod unread;
mod words;

use std::collections::{BTreeMap, VecDeque};

use plugin::protocol::{Area, Event, Now, State};
use plugin::{About, Drawn, Failure, Frame, Kit, Plugin, Row};
use types::Json;

use between::Look;
use items::{GREEN, ITEMS, RED, REMEMBERED, current, field, group_of, stat_line, whose};
use memory::{Remembered, truthy};
use rows::{placed, texts_of};
use shapes::{Outline, Shape, Text};
use unread::drawable;
use words::{age, shown};

/// The group of the last events.
const RECENT: &str = "recent_events";
/// How many of the last events are shown, and how many letters of each.
const EVENTS: usize = 5;
const LONGEST: usize = 60;
/// Readers whose area is another's, already outlined and labelled: not drawn again. The folded name is shown by the name's label.
const SAME_PLACE: [&str; 3] = ["name_folded_text", "inventory_part", "dragged_item"];
/// The events that are told. `whereabouts_changed` is told in words.
const KINDS: [&str; 14] = [
    "level_up",
    "died",
    "death_updated",
    "revived",
    "stint_started",
    "stint_ended",
    "identity_check_started",
    "identity_check_ended",
    "game_window_found",
    "game_window_lost",
    "capture_paused",
    "capture_resumed",
    "problem",
    "new_item",
];

/// Something that the Debugger draws.
#[derive(Debug, Clone, PartialEq)]
enum Item {
    Shape(Shape),
    /// A line of the panel.
    Row {
        text: String,
        colour: &'static str,
    },
    /// A line of the panel on parts that do not read, with what it is about, if LeafPeek need not say it too.
    Explains {
        text: String,
        of: Vec<About>,
    },
}

/// What a display hides or shows together.
#[derive(Debug, Clone, PartialEq)]
struct Group {
    items: Vec<Item>,
    name: &'static str,
}

impl From<Item> for Drawn<()> {
    fn from(item: Item) -> Self {
        match item {
            Item::Shape(Shape::Outline(Outline { x, y, width, height, colour })) => Frame { colour: colour.to_owned(), ..Frame::new(x, y, width, height) }.into(),
            Item::Shape(Shape::Text(Text { x, y, text, colour, size, right })) => {
                plugin::Text { colour: colour.to_owned(), size: size.into(), right, ..plugin::Text::new(x, y, text) }.into()
            }
            Item::Row { text, colour } => Row::text(text).colour(colour).into(),
            Item::Explains { text, of } => {
                let row = Row::text(text).tone("bad").mark("none").mono().wrap();
                if of.is_empty() { row.into() } else { Self::explains(row, of) }
            }
        }
    }
}

impl From<Group> for Drawn<()> {
    fn from(group: Group) -> Self {
        Self::when(group.items.into_iter().map(Self::from).collect(), group.name, true)
    }
}

/// How a label is made from its values.
type Words = fn(&[&Json]) -> String;

/// What is printed above a reader's area: the values that it uses, how far above in fixed pixels and in lines of text, and how it is made from them.
struct Label {
    values: &'static [&'static str],
    fixed: f64,
    lines: f64,
    text: Words,
}

/// Values with something between each two.
fn joined(values: &[&Json], between: &str) -> String {
    values.iter().map(|value| shown(value)).collect::<Vec<_>>().join(between)
}

fn channel_label(values: &[&Json]) -> String {
    format!("channel {}", values.first().map_or(String::new(), |window| shown(field(window, "channel"))))
}

fn map_label(values: &[&Json]) -> String {
    let map = values.first().copied().unwrap_or(&Json::Null);
    let id = field(map, "id");
    let id = if truthy(id) { format!(" #{}", shown(id)) } else { String::new() };
    format!("{}: {}{id}", shown(field(map, "street")), shown(field(map, "name")))
}

/// Whether the Debugger knows how to show what this reader reads: with a label, a group of its own, or not at all, since it lies in another one's area.
pub fn shows(reader: &str) -> bool {
    label_of(reader).is_some() || group_of(reader) != group_of("") || SAME_PLACE.contains(&reader)
}

/// The label of a reader's area. The name is below the job in the game, so both are printed above the job. Follows `LABELS`.
fn label_of(reader: &str) -> Option<Label> {
    let (values, fixed, lines, text): (&[&str], f64, f64, Words) = match reader {
        "level_badge" => (&["level"], 0.0, 1.0, |values| joined(values, "")),
        "name_text" => (&["character_name"], 14.0, 1.0, |values| joined(values, "")),
        "job_text" => (&["job"], 0.0, 2.0, |values| joined(values, "")),
        "hp_text" => (&["hp", "hp_max"], 0.0, 1.0, |values| joined(values, "/")),
        "mp_text" => (&["mp", "mp_max"], 0.0, 1.0, |values| joined(values, "/")),
        "exp_text" => (&["exp", "exp_percent"], 0.0, 1.0, |values| joined(values, " ") + "%"),
        "change_channel" => (&["channel_window"], 0.0, 1.0, channel_label),
        // Below the minimap, which is at the top of the picture
        "minimap" => (&["map"], -80.0, 0.0, map_label),
        _ => return None,
    };
    Some(Label { values, fixed, lines, text })
}

/// A box around each area that is read, and what was read there, each area in its group. A label is the game state's accepted value: when its area is not
/// read now, or a value that it uses was not accepted from the newest picture, it is drawn in `REMEMBERED` with its age, and the reason when there is one.
/// The box keeps its colour, which says whether the area was read now.
fn boxes(state: &State) -> Vec<Group> {
    let named = |name: &str| ITEMS.contains(&name) && state.unread.iter().any(|one| one.reader == name && drawable(one.place).is_some());
    // "not_needed": LeafPeek did not read it, only before the first picture after the Debugger was turned on. Each item, and each part that does not
    // read, has an outline of its own.
    let own = |(name, area): &(&str, &Area)| area.reason != "not_needed" && !(ITEMS.contains(name) && area.reason.is_empty()) && !SAME_PLACE.contains(name) && !named(name);
    state.areas.iter().filter(own).map(|(name, area)| Group { items: area_box(state, name, area), name: group_of(name) }).collect()
}

/// One area's box and label. Follows `_box`.
fn area_box(state: &State, name: &str, area: &Area) -> Vec<Item> {
    let read = area.reason.is_empty();
    let colour = if read { GREEN } else { RED };
    let mut found = vec![Shape::Outline(Outline { x: area.x, y: area.y, width: area.width, height: area.height, colour })];
    let (label, scale) = (label_of(name), area.scale as f64);
    let (fixed, lines) = label.as_ref().map_or((0.0, 1.0), |label| (label.fixed, label.lines));
    let (y, size) = (area.y - (fixed + 14.0 * lines * state.text_size) * scale, 10.0 * state.text_size * scale);
    let above = |text, colour| Shape::Text(Text { x: area.x, y, text, colour, size, right: false });
    let known = label.and_then(|label| Some((label.values.iter().map(|name| state.values.get(name)).collect::<Option<Vec<_>>>()?, label.text)));
    if let Some((values, text)) = known {
        let label = text(&values.iter().map(|value| &value.value).collect::<Vec<_>>());
        let age = age(state.time, geometry::least(values.iter().map(|value| value.read_at)).unwrap_or(state.time));
        found.push(if !read {
            above(format!("{label}, {age} ({})", area.reason), REMEMBERED) // the last value accepted
        } else if values.iter().all(|value| current(state, value)) {
            above(label, GREEN)
        } else {
            above(format!("{label}, {age}"), REMEMBERED)
        });
    } else if !read {
        found.push(above(area.reason.clone(), RED));
    } else if name == "gain_lines" {
        let lines = state.value("gain_lines").and_then(Json::list).unwrap_or_default();
        for (place, line) in lines.iter().enumerate().filter(|(_, line)| truthy(line)) {
            let item = field(line, "item");
            let item = if truthy(item) { format!(" {}", shown(item)) } else { String::new() };
            let text = format!("{} {}{item}", shown(field(line, "kind")), shown(field(line, "amount")));
            // Beside the game's own lines, so these cannot grow much
            let y = area.y + area.height - (12.0 + 14.0 * place as f64) * scale;
            let size = geometry::lower(10.0 * state.text_size, 11.0) * scale;
            found.push(Shape::Text(Text { x: area.x - 4.0, y, text, colour: GREEN, size, right: true }));
        }
    }
    found.into_iter().map(Item::Shape).collect()
}

/// The stats and slots of equipment that `descriptions` gives without them, since a name or a word did not read (`equipment_numbers`). Only what was read
/// in the newest picture.
fn numbers(state: &State) -> Vec<Item> {
    let now = |name| state.values.get(name).filter(|value| value.visible && current(state, value)).map(|value| &value.value);
    let told = now("descriptions").and_then(Json::list).unwrap_or_default();
    let mut found = Vec::new();
    for (place, item) in now("equipment_numbers").and_then(Json::list).unwrap_or_default().iter().enumerate() {
        let whole = told.get(place).is_some_and(|told| truthy(field(told, "equipment")));
        let Some(stats) = field(item, "stats").list().filter(|_| !whole) else { continue };
        let or = |name, other: &str| if truthy(field(item, name)) { shown(field(item, name)) } else { other.to_owned() };
        let (name, kind) = (or("name", "name not read"), or("type", "Type not read"));
        let text = format!("{}: {name}, {kind}, {} enhancements left", whose(place), shown(field(item, "enhancements")));
        found.push(Item::Row { text, colour: GREEN });
        found.extend(stats.iter().map(stat_line));
    }
    found
}

/// The Debugger. It has no buttons.
#[derive(Default)]
pub struct Debugger {
    /// The last events, each with its time and its words.
    last: VecDeque<(f64, String)>,
    seen: Remembered,
    /// The world that the last event `whereabouts_changed` named.
    world: Option<String>,
    /// The last look, for the pictures between it and the next.
    look: Option<Look>,
    /// What the last message showed, a look or not.
    newest: Option<State>,
    /// The values that pictures between had newer than the looks, each with the time of the look whose value it replaced first (`between::laid_over`).
    replaced: BTreeMap<String, f64>,
}

/// An event's kind and data. What is unknown, no, or 0 is left out. Follows `noticed`.
fn told(event: &Event) -> String {
    let number = |value: &Json| if let Json::Fraction(number) = value { format!("{number:.1}") } else { shown(value) };
    let nothing = |value: &Json| value.is_null() || value.truth() == Some(false) || value.number() == Some(0.0);
    let data: Vec<String> = event.data.iter().filter(|(_, value)| !nothing(value)).map(|(name, value)| format!("{name} {}", number(value))).collect();
    format!("{}  {}", event.kind, data.join(", "))
}

impl Debugger {
    /// The last events, newest first. Gains are not among them, since they are shown where the game writes them.
    fn noticed(&self, now: f64) -> Vec<Item> {
        let line = |(time, words): &(f64, String)| python::start(&format!("{:4.0} s ago  {words}", (now - time).max(0.0)), LONGEST).to_owned();
        self.last.iter().rev().map(|event| Item::Row { text: line(event), colour: GREEN }).collect()
    }

    /// All that is drawn from a look: the boxes around the areas, and the rest. What is remembered goes by it.
    fn looked(&mut self, state: &State) -> (Vec<Group>, Vec<Group>) {
        let around = boxes(state);
        let taken = if state.unread.is_empty() { Vec::new() } else { texts_of(&around) };
        let (items, others) = placed(state, &mut self.seen, &taken);
        let mut found = vec![Group { items: self.noticed(state.time), name: RECENT }];
        found.extend(items);
        found.push(Group { items: numbers(state), name: "descriptions" });
        found.extend(others);
        (around, found)
    }
}

impl Plugin for Debugger {
    type Action = ();

    fn event(&mut self, event: &Event, _: &mut Kit) -> Result<(), Failure> {
        let words = if event.kind == "whereabouts_changed" {
            // Kept in words at once, since it names only what changed, and the event before it can have left the list
            let server = event.data.get("server").and_then(Json::text);
            let words = helpers::whereabouts::said(server, event.data.get("channel").and_then(Json::whole), self.world.as_deref());
            self.world = server.map(str::to_owned);
            words
        } else if KINDS.contains(&event.kind.as_str()) {
            told(event)
        } else {
            return Ok(());
        };
        if self.last.len() == EVENTS {
            self.last.pop_front();
        }
        self.last.push_back((event.time, words));
        Ok(())
    }

    fn draw(&mut self, state: &State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        let (around, found) = self.looked(state);
        Ok(around.into_iter().chain(found).map(Drawn::from).collect())
    }

    fn draw_now(&mut self, now: &Now, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        let state = now.to_show();
        let before = self.newest.replace(state.clone());
        let mut laid_over = None;
        if now.is_look() {
            let (around, found) = self.looked(state);
            self.look = Some(Look { state: state.clone(), drawn: found.clone() });
            self.replaced.retain(|name, _| state.values.get(name).is_some_and(|own| !own.visible));
            laid_over = before.and_then(|before| between::laid_over(state, &before, &self.replaced));
            if laid_over.is_none() {
                return Ok(around.into_iter().chain(found).map(Drawn::from).collect());
            }
        } else if let Some(look) = &self.look {
            between::note_replaced(&mut self.replaced, &look.state, state);
        }
        let shown = laid_over.as_ref().unwrap_or(state);
        // An event can have come since the look, and the ages go on
        let noticed = self.noticed(state.time);
        if let Some(group) = self.look.as_mut().and_then(|look| look.drawn.iter_mut().find(|group| group.name == RECENT)) {
            group.items = noticed;
        }
        // Nothing is drawn before the first look
        let found = self.look.as_ref().map(|look| between::groups(shown, look, self.seen.clone())).unwrap_or_default();
        Ok(found.into_iter().map(Drawn::from).collect())
    }
}

#[cfg(test)]
mod tests {
    use super::{ITEMS, KINDS, group_of};

    const MANIFEST: &str = include_str!("../../../leafpeek/plugins/debugger/plugin.yaml");

    #[test]
    fn it_is_told_about_the_events_that_it_lists() {
        let events = MANIFEST.split_once("events: [").and_then(|(_, rest)| rest.split(']').next()).unwrap_or_default();
        let told: Vec<&str> = KINDS.into_iter().chain(["whereabouts_changed"]).collect();
        assert_eq!(events.split(", ").collect::<Vec<_>>(), told);
    }

    #[test]
    fn its_groups_are_declared() {
        let groups = MANIFEST.split_once("\ngroups:").map(|(_, rest)| rest).unwrap_or_default();
        let declared: Vec<&str> = groups.lines().filter_map(|line| line.strip_prefix("  ")?.split_once(": {")).map(|(name, _)| name).collect();
        let used = ITEMS.into_iter().chain(["gain_lines", "hp_text"]).map(group_of).chain(["recent_events"]);
        let mut used: Vec<&str> = used.collect();
        let mut sorted = declared.clone();
        used.sort_unstable();
        sorted.sort_unstable();
        assert_eq!(used, sorted);
    }
}
