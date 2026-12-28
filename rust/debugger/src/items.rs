//! What the Debugger draws of the items on screen: the inventory, the shops and the item details. Follows `inventory`, `shop`, `player_shop`,
//! `descriptions` and `items` in `leafpeek/plugins/debugger/main.py`.

use helpers::shop_window::{PITCH, ROW_PLACE, ROWS};
use helpers::{RememberedRow, ShopSlots};
use plugin::same_name;
use types::protocol::{Area, Current, State};
use types::{FromJson, Json, PlayerShopRow};

use crate::memory::{Picture, Remembered, Slot, truthy};
use crate::shapes::{Outline, Shape, Text};
use crate::unread::listed;
use crate::words::{age, either, grouped, shown, signed};
use crate::{Group, Item};

pub const GREEN: &str = "#00ff00";
pub const RED: &str = "#ff5050";
/// The player's own shop.
const OWN: &str = "#60c0ff";
/// What is shown from the memory of earlier pictures, never read in this one: a colour used for nothing else.
pub const REMEMBERED: &str = "#e080ff";
/// A slot of a player's shop with no item.
const EMPTY: &str = "#c0c0c0";
/// The inventory's slots in a row: it scrolls by whole rows.
const COLUMNS: isize = 5;
/// Seconds after which items are not shown; during an identity check, the core keeps the last ones that it accepted.
const OLD: f64 = 2.0;
/// Said of a place of a player's shop that was seen empty before.
pub const PAST_THE_END: &str = "the list ended before it when last seen";
/// Of a remembered row that can have changed, or be another shop's with the same title.
pub const LEFT: &str = ", page perhaps left since";
/// The values that are drawn as items. Descriptions are last, since they come and go with the mouse.
pub const ITEMS: [&str; 4] = ["inventory", "shop", "player_shop", "descriptions"];

/// What is said of a slot without a name, by whether the pointer's hand is over it, or neither can be told.
fn unnamed(covered: Option<bool>) -> &'static str {
    match covered {
        Some(true) => "covered",
        Some(false) => "unknown",
        None => "unknown or covered",
    }
}

/// The same of a shop's row that was not read.
fn unread(covered: Option<bool>) -> &'static str {
    match covered {
        Some(true) => "covered",
        Some(false) => "unreadable",
        None => "unreadable or covered",
    }
}

/// A field, null where it is missing.
pub fn field<'a>(value: &'a Json, name: &str) -> &'a Json {
    value.get(name).unwrap_or(&Json::Null)
}

fn list<'a>(value: &'a Json, name: &str) -> &'a [Json] {
    field(value, name).list().unwrap_or_default()
}

fn row(text: String, colour: &'static str) -> Item {
    Item::Row { text, colour }
}

fn place_of(place: &Json) -> Option<(f64, f64, f64, f64)> {
    let [x, y, width, height] = place.list()? else { return None };
    Some((x.number()?, y.number()?, width.number()?, height.number()?))
}

fn outline(area: &Area, place: Option<(f64, f64, f64, f64)>, colour: &'static str, number: Option<String>) -> impl Iterator<Item = Item> {
    let scale = area.scale as f64;
    let at = place.map(|(x, y, width, height)| (area.x + x * scale, area.y + y * scale, width * scale, height * scale));
    let frame = at.map(|(x, y, width, height)| Shape::Outline(Outline { x, y, width, height, colour }));
    let text = at.zip(number).map(|((x, y, ..), text)| Shape::Text(Text { x: x + scale, y: y + scale, text, colour, size: 8.0 * scale, right: false }));
    frame.into_iter().chain(text).map(Item::Shape)
}

fn numbered(id: &Json) -> String {
    if id.is_null() { String::new() } else { format!(" #{}", shown(id)) }
}

fn item(item: &Json) -> String {
    let count = field(item, "count");
    let count = if count.is_null() { String::new() } else { format!("{} × ", shown(count)) };
    format!("{count}{}{}", shown(field(item, "name")), numbered(field(item, "id")))
}

fn mesos(value: &Json) -> String {
    let mesos = field(value, "mesos");
    if mesos.is_null() { "? mesos".to_owned() } else { format!("{} mesos", grouped(mesos)) }
}

/// What is added to a remembered entry's row: its age, and which of its fields are remembered when it is read in part now.
fn since(raw: Option<&Json>, entry: &Json, now: f64, read_at: f64) -> String {
    let taken = |(name, value): &(&str, &Json)| *name != "place" && raw.is_some_and(|raw| field(raw, name).is_null()) && !value.is_null();
    let fields: Vec<&str> = entry.object().into_iter().flat_map(|entry| entry.iter()).filter(taken).map(|(name, _)| name).collect();
    let fields = if fields.is_empty() { String::new() } else { format!("{} ", fields.join(" and ")) };
    format!(", {fields}from {}", age(now, read_at))
}

fn slot_read(slot: &Json) -> bool {
    truthy(field(slot, "empty")) || truthy(field(slot, "name"))
}

/// `kept`: each slot as the memory gives it, and the state's time; a slot neither empty nor named is not read. `part`: which part of the tab is in sight,
/// None when that is not read now.
fn inventory(area: &Area, value: &Json, kept: Option<(&[Slot], f64)>, part: Option<&Json>) -> Vec<Item> {
    let part = part.map_or(String::new(), |part| format!(", part {}", shown(part)));
    let mut found = vec![row(format!("inventory: {}, {}{part}", either(field(value, "tab")), mesos(value)), GREEN)];
    for (at, slot) in list(value, "slots").iter().enumerate() {
        let (number, place) = (at + 1, place_of(field(slot, "place")));
        let old = kept.and_then(|(kept, now)| Some((kept.get(at).filter(|one| one.remembered)?, now)));
        if let Some((one, now)) = old {
            // An empty slot is not drawn, remembered or not
            if let Some(entry) = one.entry.as_ref().filter(|entry| !truthy(field(entry, "empty"))) {
                found.extend(outline(area, place, REMEMBERED, Some(number.to_string())));
                let raw = Some(slot).filter(|slot| slot_read(slot));
                found.push(row(format!("{number:3}. {}{}", item(entry), since(raw, entry, now, one.read_at)), REMEMBERED));
            }
        } else if !truthy(field(slot, "empty")) {
            let named = truthy(field(slot, "name"));
            let colour = if named { GREEN } else { RED };
            found.extend(outline(area, place, colour, Some(number.to_string())));
            let words = if named { item(slot) } else { unnamed(field(slot, "covered").truth()).to_owned() };
            found.push(row(format!("{number:3}. {words}"), colour));
        }
    }
    found
}

/// What a shop's value says of each of its rows; nothing is known of them in a value without it, from an older LeafPeek.
fn covered(value: &Json, rows: usize) -> Vec<Option<bool>> {
    let said = list(value, "covered");
    if said.len() == rows { said.iter().map(Json::truth).collect() } else { vec![None; rows] }
}

/// Rows that cannot be read have a number and no outline. `kept`: the rows of the stock and then the player's own as the memory gives them, and the
/// state's time.
fn shop(area: &Area, value: &Json, kept: Option<(&[Slot], f64)>) -> Vec<Item> {
    let stock = match field(value, "buy_back").truth() {
        Some(true) => "buy back",
        Some(false) => "stock",
        None => "?",
    };
    let mut found = vec![row(format!("shop: {stock} and own {}, {}", either(field(value, "own_tab")), mesos(value)), GREEN)];
    let raw: Vec<&Json> = list(value, "stock").iter().chain(list(value, "own")).collect();
    for (at, (raw, over)) in raw.iter().zip(covered(value, raw.len())).enumerate() {
        let number = at + 1;
        let read = Some(*raw).filter(|raw| !raw.is_null());
        let as_read = Slot { entry: read.cloned(), place: field(raw, "place").clone(), read_at: 0.0, remembered: false };
        let (one, now) = kept.and_then(|(kept, now)| Some((kept.get(at)?, now))).unwrap_or((&as_read, 0.0));
        let Some(entry) = &one.entry else {
            found.push(row(format!("{number:3}. {}", unread(over)), RED));
            continue;
        };
        let colour = if one.remembered { REMEMBERED } else { GREEN };
        found.extend(outline(area, place_of(&one.place), colour, Some(number.to_string())));
        let old = if one.remembered { since(read, entry, now, one.read_at) } else { String::new() };
        found.push(row(format!("{number:3}. {}, {} mesos{old}", item(entry), grouped(field(entry, "price"))), colour));
    }
    found
}

/// Rows that cannot be read have a number here, and their outline and reason from `rows`. `kept`: the rows as `RememberedShop` gives them, fewer than the
/// value's where the list is known to end before the last ones. Each row's number is its slot in the shop. The player's own shop (its seller is
/// `player`, the character's folded name) says so, and its rows are in another colour. An empty slot is grey, and drawn only from a picture that is
/// `current`.
fn player_shop(area: &Area, value: &Json, player: Option<&str>, kept: &[RememberedRow], now: f64, slots: &ShopSlots, current: bool) -> Vec<Item> {
    let mut part = match (field(value, "first_row_visible").truth(), field(value, "last_row_visible").truth()) {
        (Some(true), Some(true)) => "start and end of the list shown",
        (Some(true), Some(false)) => "start of the list shown",
        (Some(false), Some(true)) => "end of the list shown",
        (Some(false), Some(false)) => "middle of the list shown",
        _ => "part of the list unknown",
    }
    .to_owned();
    let position = field(value, "scroll_position");
    if !position.is_null() {
        part += &format!(", scroll bar at {} of 186", shown(position));
    }
    let mine = same_name(field(value, "seller").text(), player) == Some(true);
    let (whose, colour) = if mine { ("your shop", OWN) } else { ("player shop", GREEN) };
    let (title, seller) = (either(field(value, "title")), either(field(value, "seller")));
    let mut found = vec![row(format!("{whose}: {title} by {seller}, {}, {part}", slots.page_text()), colour)];
    let rows = list(value, "rows").len();
    for (at, over) in covered(value, rows).into_iter().enumerate() {
        let (number, one) = (slots.text(at), kept.get(at));
        let Some((one, entry)) = one.and_then(|one| Some((one, one.entry.as_ref()?))) else {
            let past = if one.is_none() { format!("; {PAST_THE_END}") } else { String::new() };
            found.push(row(format!("{number:>3}. {}{past}", unread(over)), RED));
            continue;
        };
        let shown = if one.remembered() { REMEMBERED } else { colour };
        let place = entry.place.map(|(x, y, width, height)| (x as f64, y as f64, width as f64, height as f64));
        found.extend(outline(area, place, shown, Some(number.clone())));
        let left = if entry.sold { "sold".to_owned() } else { format!("{} left", entry.count) };
        let old = match one.read_at.filter(|_| one.remembered()) {
            Some(read_at) => format!(", from {}{}", age(now, read_at), if one.left { LEFT } else { "" }),
            None => String::new(),
        };
        let id = entry.id.map_or(String::new(), |id| format!(" #{id}"));
        let price = grouped(&Json::Whole(entry.price));
        found.push(row(format!("{number:>3}. {}{id}, {} for {price} mesos, {left}{old}", entry.name, entry.per_bundle), shown));
    }
    // The reader gives no row for a slot that it saw to be empty, nor for those after it
    if current && rows < ROWS {
        let (x, y, width, height) = ROW_PLACE;
        for at in rows..ROWS {
            found.extend(outline(area, Some((x, y + at as f64 * PITCH, width, height)), EMPTY, Some(format!("{} empty", slots.text(at)))));
        }
        found.push(row(format!("{}: empty", listed(&(rows..ROWS).map(|at| slots.text(at)).collect::<Vec<_>>())), EMPTY));
    }
    found
}

/// A stat's line, as the item details and `equipment_numbers` have it.
pub fn stat_line(stat: &Json) -> Item {
    let added = field(stat, "added");
    let added = if truthy(added) { format!(" ({})", signed(added)) } else { String::new() };
    row(format!("     {} {}{added}", shown(field(stat, "name")), shown(field(stat, "total"))), GREEN)
}

/// Whose details these are, by their place in the list.
pub fn whose(place: usize) -> &'static str {
    if place > 0 { "worn" } else { "under the mouse" }
}

fn descriptions(area: &Area, value: &Json) -> Vec<Item> {
    let mut found = Vec::new();
    for (place, item) in value.list().unwrap_or_default().iter().enumerate() {
        found.extend(outline(area, place_of(field(item, "place")), GREEN, None));
        let mut name = shown(field(item, "name"));
        if truthy(field(item, "gender")) {
            name += &format!(" ({})", shown(field(item, "gender")));
        }
        if truthy(field(item, "improved")) {
            name += &format!(" (+{})", shown(field(item, "improved")));
        }
        found.push(row(format!("{}: {name}{}", whose(place), numbered(field(item, "id"))), GREEN));
        let equipment = field(item, "equipment");
        if !truthy(equipment) {
            continue;
        }
        let need = |need: &Json| match need.list() {
            Some([name, number]) if truthy(number) => Some(format!("{} {}", shown(name), shown(number))),
            _ => None,
        };
        let needs: Vec<String> = list(equipment, "requirements").iter().filter_map(need).collect();
        let needs = if needs.is_empty() { "nothing".to_owned() } else { needs.join(", ") };
        let speed = field(equipment, "attack_speed");
        let speed = if truthy(speed) { format!(", {}", shown(speed)) } else { String::new() };
        found.push(row(format!("     {}{speed}, {} enhancements left", shown(field(equipment, "type")), shown(field(equipment, "enhancements"))), GREEN));
        let jobs: Vec<String> = list(equipment, "jobs").iter().map(shown).collect();
        found.push(row(format!("     for {}; needs {needs}", jobs.join(", ")), GREEN));
        found.extend(list(equipment, "stats").iter().map(stat_line));
    }
    found
}

/// The group of the area of this reader. Each kind of item has its own, also when it was not read; every other area is one of the read areas.
pub fn group_of(name: &str) -> &'static str {
    match name {
        "inventory" => "inventory",
        "shop" => "shops",
        "player_shop" => "player_shops",
        "descriptions" => "descriptions",
        "gain_lines" => "gain_messages",
        _ => "read_areas",
    }
}

/// A list's places for the memory: each entry read, and where it is.
fn places(raw: &[Json], read: impl Fn(&Json) -> bool) -> Vec<(Option<Json>, Json)> {
    raw.iter().map(|entry| (Some(entry.clone()).filter(|entry| truthy(entry) && read(entry)), field(entry, "place").clone())).collect()
}

fn known(value: &Json, name: &str) -> Option<Json> {
    value.get(name).filter(|value| !value.is_null()).cloned()
}

/// The rows of a shop as the memory gives them, the stock's first. Its two lists scroll separately; these keys are weak, and forgetting a shop that is
/// not drawn separates shops.
fn kept_shop(value: &Json, read_at: f64, memory: &mut Remembered) -> Vec<Slot> {
    let (stock, own) = (places(list(value, "stock"), |_| true), places(list(value, "own"), |_| true));
    let mut in_view: Vec<bool> = covered(value, stock.len() + own.len()).into_iter().map(|over| over == Some(false)).collect();
    let of_own = in_view.split_off(stock.len());
    let mut kept = memory.keep("shop.stock", Picture { key: vec![known(value, "buy_back")], places: stock, in_view, read_at, shifts: None });
    // What is sold leaves its row to the one below; nothing but the mesos says so while both are covered
    let key = vec![known(value, "own_tab"), known(value, "mesos")];
    kept.extend(memory.keep("shop.own", Picture { key, places: own, in_view: of_own, read_at, shifts: None }));
    kept
}

fn kept_inventory(value: &Json, read_at: f64, part: Option<&Json>, memory: &mut Remembered) -> Vec<Slot> {
    let slots = list(value, "slots");
    let many = slots.len() as isize;
    let in_view = slots.iter().map(|slot| field(slot, "covered").truth() == Some(false)).collect();
    let shifts = Some((1 - many..many).filter(|shift| shift % COLUMNS == 0).collect());
    memory.keep("inventory", Picture { key: vec![known(value, "tab"), part.cloned()], places: places(slots, slot_read), in_view, read_at, shifts })
}

/// Whether one of `ITEMS` is drawn, and where: when it was read in the newest picture, or not long before.
pub fn drawn<'a>(state: &'a State, name: &str) -> Option<(&'a Area, &'a Current)> {
    let (area, found) = (state.areas.get(name)?, state.values.get(name)?);
    (area.reason.is_empty() && state.time - found.read_at < OLD).then_some((area, found))
}

/// Whether a value was accepted from the newest picture, the rule that the web pages use too. `visible` says only that it was read: an EXP can be read
/// and refused, and a level accepted without being read. It is what is left without `picture_time`.
pub fn current(state: &State, value: &Current) -> bool {
    state.picture_time.map_or(value.visible, |picture| value.read_at >= picture)
}

/// A whole value that was not read in the last picture: everything known of it in `REMEMBERED`, each row with its age. What was not known stays red.
fn all_remembered(drawn: &mut [Item], age: &str) {
    for item in drawn {
        match item {
            Item::Shape(shape) => {
                let colour = shape.colour();
                *colour = if *colour == RED { RED } else { REMEMBERED };
            }
            Item::Row { text, colour } if *colour != RED => {
                *text += &format!(", from {age}");
                *colour = REMEMBERED;
            }
            _ => {}
        }
    }
}

/// An outline around each item, and what is known about it in the panel, each kind in its group. A place that something covers is drawn as it was read
/// before, in `REMEMBERED` with its age: in a player's shop as long as `RememberedShop` says that the shop shows its page, elsewhere while the list has
/// surely not moved, and there a value that is not drawn is forgotten.
pub fn items(state: &State, memory: &mut Remembered) -> Vec<Group> {
    memory.follow(state);
    let mut found = Vec::new();
    for name in ITEMS {
        let Some((area, of)) = drawn(state, name) else {
            memory.forget(name);
            continue;
        };
        let value = &of.value;
        let mut items = match name {
            "inventory" => {
                let part = state.values.get("inventory_part").filter(|part| current(state, part)).map(|part| &part.value).filter(|part| !part.is_null());
                // A value that was not read in the last picture, as during an identity check, leaves the memory as it is
                let kept = of.visible.then(|| kept_inventory(value, of.read_at, part, memory));
                inventory(area, value, kept.as_deref().map(|kept| (kept, state.time)), part)
            }
            "shop" => {
                let kept = of.visible.then(|| kept_shop(value, of.read_at, memory));
                shop(area, value, kept.as_deref().map(|kept| (kept, state.time)))
            }
            "player_shop" => {
                // The last name read, also while the status bar is hidden: it changes only with the character, and the core forgets it then
                let me = state.value("character_name_folded").and_then(Json::text);
                let as_read = |row: &Json| RememberedRow { entry: PlayerShopRow::from_json(row), ..RememberedRow::default() };
                let raw: Vec<RememberedRow> = if of.visible { Vec::new() } else { list(value, "rows").iter().map(as_read).collect() };
                let (kept, now) = if of.visible { (&memory.player_shop.rows, state.time) } else { (&raw, 0.0) };
                player_shop(area, value, me, kept, now, &memory.slots, of.visible)
            }
            _ => descriptions(area, value),
        };
        if !of.visible {
            all_remembered(&mut items, &age(state.time, of.read_at));
        }
        found.push(Group { items, name: group_of(name) });
    }
    found
}
