//! Lines of a description's letters with the texts that they can be, for learning letters: `leafpeek description-font`, and the samples that are kept in
//! development mode. All of it reads the game's own pictures; a browser's give no samples, since their colours are never exact.

use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet};

use picture::{Area, LetterSet, Mask, Pixels, View, any};
use types::{Gender, ReadArea, Reading, Value};

use super::boxes::dots;
use super::edge::{NARROWEST, box_touches_edge, hovered_points, line_left, worn_box_at_edge};
use super::name::{Name, first_line, name, own_name};
use super::stats::{LAST_LINE, SPEED, SPEEDS, TYPE, base_and_change, equipment_lines, number, parts, stat_tops};
use super::{BESIDE, DOT_AT, HEIGHT, Letters, NAME_HEIGHT, ORANGE, TEXT, WHITE, WIDTH, across, filled, from_corner, right_of, texts};
use crate::analysis::{corner, interface};
use crate::panels::{Context, Fault, ShopPlaces};
use crate::player_shop::Refused;
use crate::pointer::Placed;
use crate::tables::items::{self, gender};
use crate::tables::{equipment, straight};
use crate::{player_shop, shop};

/// One stat line of a description of equipment. Follows `ValueLine`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ValueLine {
    /// Without its ":"; "" when it does not read.
    pub label: String,
    /// The exact white ink of its value, from the first column to the last.
    pub ink: Mask,
    /// Whether anything follows the value.
    pub changed: bool,
    /// What follows it, when that reads: a changed stat shows "(base", the change, and ")".
    pub base: Option<i64>,
    pub change: Option<i64>,
    /// The ink's first column and top row, from the box's corner.
    pub at: (usize, usize),
    /// The value, when the letters known so far read it as one number.
    pub total: Option<i64>,
}

/// The stat lines of the description whose box begins at the area's corner; None when there is no white line or the box is narrower than a description of
/// equipment. Follows `value_lines`.
pub fn value_lines(area: View, context: &Context) -> Result<Option<Vec<ValueLine>>, Fault> {
    let Some((_, tops)) = stat_tops(area) else { return Ok(None) };
    let mut found = Vec::new();
    for top in tops {
        let Some(parts) = parts(area.cut(Area { top, left: TEXT, height: HEIGHT, width: WIDTH - TEXT }), context)? else { continue };
        let changed = any(right_of(parts.cream.view(), parts.last + 1)) || any(parts.more.view()) || any(parts.less.view());
        let read = if changed { base_and_change(&parts, context)? } else { None };
        let values = texts(Letters::Bold12, parts.white.view(), context)?;
        let mut numbers = values.iter().filter_map(|value| number(value));
        let total = if let (Some(total), None) = (numbers.next(), numbers.next()) { Some(total) } else { None };
        found.push(ValueLine {
            label: parts.label.strip_suffix(':').unwrap_or_default().to_owned(),
            ink: across(parts.white.view(), parts.first..parts.last + 1).copied(),
            changed,
            base: read.map(|(base, _)| base),
            change: read.map(|(_, change)| change),
            at: (TEXT + parts.first, top),
            total,
        });
    }
    Ok(Some(found))
}

/// The IDs of every item of this name whose gender is the one that the description shows. Follows `item_ids`.
pub fn item_ids(name: &str, shown: Option<Gender>) -> Vec<u32> {
    let mut ids: Vec<u32> = items::all_named(name).flat_map(|item| item.ids.iter().copied()).filter(|id| gender(*id) == shown).collect();
    ids.sort_unstable();
    ids
}

/// The texts that a value can be, and whether they came from the tables; or why there are none.
pub type Labels = Result<(Vec<String>, bool), String>;

/// Neither the line nor the table says what these show.
const UNLABELLED: [&str; 2] = [LAST_LINE, "Knockback Chance"];

/// For each stat line of a description, the texts that its value can be. `name`: the description's name when it reads, without its gender's mark. Every text
/// has the form that the game shows: a "+" before every stat's total. Follows `value_labels`.
pub fn value_labels(name: Option<&str>, shown: Option<Gender>, lines: &[ValueLine]) -> Vec<Labels> {
    let kinds: BTreeSet<u32> = name.map(|name| item_ids(name, shown)).unwrap_or_default().into_iter().map(equipment::kind_of).collect();
    let letter = shown.map(|shown| if shown == Gender::F { "F" } else { "M" });
    let pieces = name.into_iter().flat_map(|name| equipment::of(name, None, None)).filter(|piece| piece.gender == letter && kinds.contains(&piece.kind()));
    let builds: BTreeSet<Vec<(&str, i64)>> = pieces
        .map(|piece| {
            let mut stats = piece.stats.to_vec();
            stats.sort_unstable();
            stats
        })
        .collect();
    let standard = if builds.len() == 1 { builds.first() } else { None };
    lines.iter().map(|line| labels(line, name, &kinds, builds.len(), standard.map(Vec::as_slice))).collect()
}

fn labels(line: &ValueLine, name: Option<&str>, kinds: &BTreeSet<u32>, builds: usize, standard: Option<&[(&str, i64)]>) -> Labels {
    let its = |stats: &[(&str, i64)]| stats.iter().find(|(label, _)| *label == line.label).map(|(_, value)| *value);
    let no_build = |name: &str| Err(format!("the table has {} builds of {name}", if builds == 0 { "no".to_owned() } else { builds.to_string() }));
    match line.label.as_str() {
        TYPE => {
            let mut types: Vec<String> = equipment::TYPE_KINDS.iter().filter(|(_, kind)| kinds.contains(kind)).map(|(shown, _)| (*shown).to_owned()).collect();
            types.sort_unstable();
            match (types.is_empty(), name) {
                (false, _) => Ok((types, true)),
                (true, None) => Err("no Type: the name did not read".to_owned()),
                (true, Some(_)) => Err("no Type: none of the item's kinds has one".to_owned()),
            }
        }
        SPEED => {
            let mut speeds = SPEEDS.map(str::to_owned).to_vec();
            speeds.sort_unstable();
            Ok((speeds, false))
        }
        "" => Err("no label for a label that did not read".to_owned()),
        label if UNLABELLED.contains(&label) || !equipment::stat_names().contains(&label) => Err(format!("no label for {label}")),
        _ if line.changed => {
            let read = line.base.zip(line.change).and_then(|(base, change)| Some((base, change, base.checked_add(change)?)));
            let Some((base, change, sum)) = read else { return Err("the base or the change did not read".to_owned()) };
            if let Some(total) = line.total.filter(|total| *total != sum) {
                return Err(format!("total {total} is not base + change ({base} {change:+})"));
            }
            if let Some(name) = name {
                let Some(standard) = standard else { return no_build(name) };
                let known = its(standard);
                if known != Some(base) {
                    return Err(format!("base {base} is not the table's {}", known.map_or_else(|| "None".to_owned(), |known| known.to_string())));
                }
            }
            if sum < 0 { Err("a total below 0".to_owned()) } else { Ok((vec![format!("+{sum}")], false)) }
        }
        label => {
            let Some(name) = name else { return Err("unchanged, and the name did not read".to_owned()) };
            let Some(standard) = standard else { return no_build(name) };
            its(standard).map(|value| (vec![format!("+{value}")], true)).ok_or_else(|| format!("the table's {name} has no {label}"))
        }
    }
}

/// A stat line with what its value can show. Follows `LabelledLine`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LabelledLine {
    pub line: ValueLine,
    /// None when `why` says why not.
    pub texts: Vec<String>,
    /// Whether the texts came from the tables: a Type, or an unchanged stat's standard.
    pub table: bool,
    /// The IDs of the item that the description names, when `table`, or for an Attack Speed: two items vouch for either.
    pub item: Vec<u32>,
    pub why: String,
}

/// The stat lines of a description of equipment, or why they are not used. Follows `ValueBox`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ValueBox {
    /// Its dot, in pixels of the interface.
    pub at: (usize, usize),
    /// When it reads.
    pub name: Option<String>,
    /// Whether its equipment reads in full.
    pub read: bool,
    pub lines: Vec<LabelledLine>,
    /// "" when the lines are used.
    pub skipped: &'static str,
}

/// What the functions here read a picture with: the game's own colours, and nothing remembered.
fn reading<'a>(whole: View<'a>, letters: LetterSet, pointer: &'a Cell<Option<Placed>>, refused: &'a Cell<Option<Refused>>, shop: &'a Cell<ShopPlaces>) -> Context<'a> {
    Context { browser: false, letters, whole, start: None, kept: None, pointer, refused, shop }
}

/// The part of the interface's picture that an area covers; nothing for an area that begins off the picture, as Python's negative places give there.
/// Follows `_window`.
fn window<'a>(picture: View<'a>, area: &ReadArea) -> View<'a> {
    let (left, top) = corner(area);
    let (Ok(left), Ok(top)) = (usize::try_from(left), usize::try_from(top)) else { return picture.cut(Area { top: 0, left: 0, height: 0, width: 0 }) };
    let size = |length: i64| usize::try_from(length / area.scale.max(1)).unwrap_or_default();
    picture.cut(Area { top, left, height: size(area.height), width: size(area.width) })
}

/// The picture from the corner of the box on whose dot is here, from the name's top; None where that lies outside it.
fn from_dot(picture: View<'_>, (x, y): (usize, usize)) -> Option<View<'_>> {
    Some(from_corner(picture, y.checked_sub(DOT_AT.1)?, x.checked_sub(DOT_AT.0)?))
}

/// Whether a value's white ink reaches the picture's last column or row. Follows `_ink_touches_edge`.
fn ink_touches_edge(one: View, line: &ValueLine) -> bool {
    let rows = line.ink.view().rows().enumerate().filter(|(_, row)| row.iter().any(|pixel| pixel[0] != 0)).map(|(row, _)| row).last();
    let columns = filled(line.ink.view()).last().copied();
    // `one` goes on to the picture's last column and row.
    rows.is_some_and(|row| line.at.1 + row + 1 >= one.height()) || columns.is_some_and(|column| line.at.0 + column + 1 >= one.width())
}

/// Every description of equipment in a picture that was read, with its stat lines and what they can show. A box at the picture's edge is used only when its
/// last line shows and no value's ink touches the edge, since a line cut short could fit a wrong text. Follows `value_boxes`.
pub fn value_boxes(pixels: &Pixels, areas: &BTreeMap<&'static str, ReadArea>, letters: LetterSet) -> Result<Vec<ValueBox>, Fault> {
    let Some(area) = areas.get(super::NAME) else { return Ok(Vec::new()) };
    let picture = interface(pixels, area);
    let (picture, pointer, refused, shop) = (picture.view(), Cell::new(None), Cell::new(None), Cell::default());
    let context = reading(picture, letters, &pointer, &refused, &shop);
    let seen = window(picture, area);
    let mut found = Vec::new();
    for (x, y) in dots(seen, false) {
        let at = (seen.area().left + x, seen.area().top + y);
        // Python takes the picture's last rows for a box that would begin above or left of it, and finds no line there.
        let Some(one) = from_dot(picture, at) else { continue };
        let Some(lines) = value_lines(one, &context)?.filter(|lines| !lines.is_empty()) else { continue };
        let read = equipment_lines(one, &context)?.0.is_some_and(|lines| lines.whole().is_some());
        let name = name(one, one, read.then_some(NARROWEST), None, &context)?;
        let skipped = if !box_touches_edge(picture, at.0, at.1, None, false, false) {
            ""
        } else if lines.last().is_none_or(|last| last.label != LAST_LINE) {
            "the box is at the frame's edge, and its last line does not show"
        } else if lines.iter().any(|line| ink_touches_edge(one, line)) {
            "the box is at the frame's edge, and a value touches it"
        } else {
            ""
        };
        let lines = if skipped.is_empty() { labelled(lines, name.as_ref()) } else { Vec::new() };
        found.push(ValueBox { at, name: name.map(|name| name.text), read, lines, skipped });
    }
    Ok(found)
}

fn labelled(lines: Vec<ValueLine>, name: Option<&Name>) -> Vec<LabelledLine> {
    let labels = value_labels(name.map(|name| name.text.as_str()), name.and_then(|name| name.gender), &lines);
    let line = |(line, labels): (ValueLine, Labels)| {
        let (texts, table, why) = match labels {
            Ok((texts, table)) => (texts, table, String::new()),
            Err(why) => (Vec::new(), false, why),
        };
        let item = name.filter(|_| table || line.label == SPEED).map(|name| item_ids(&name.text, name.gender)).unwrap_or_default();
        LabelledLine { line, texts, table, item, why }
    };
    lines.into_iter().zip(labels).map(line).collect()
}

/// Why a name line is not paired: the two points where the mouse can be (`hovered_points`) give different texts, or one gives none, so the row depends on
/// whether the box has the line that names the item's owner, which is not read.
pub const ROW_DEPENDS_ON_OWNER: &str = "the pointer's row depends on the owner's line";

/// The texts of the shops' rows and of the inventory's slots that hold this point: a row's reading when it was read, otherwise its name line when that shows
/// itself whole. Follows `_row_text`, but for the empty texts, which its callers leave out.
fn row_texts(context: &Context, readings: &BTreeMap<&'static str, Reading>, areas: &BTreeMap<&'static str, ReadArea>, (x, y): (i64, i64)) -> Result<Vec<String>, Fault> {
    let value = |name: &str| readings.get(name).and_then(|reading| reading.value.as_ref());
    let inside = |area: &ReadArea| {
        let (left, top) = corner(area);
        (x - left, y - top)
    };
    let mut found = Vec::new();
    if let Some(area) = areas.get("player_shop")
        && let Some(row) = player_shop::row_at(inside(area))
    {
        let read = if let Some(Value::PlayerShop(shop)) = value("player_shop") { shop.rows.get(row).and_then(Option::as_ref) } else { None };
        found.extend(match read {
            Some(read) => Some(read.name.clone()),
            None => player_shop::name_in_row(window(context.whole, area), row, context)?,
        });
    }
    if let Some(area) = areas.get("shop") {
        let shown = if let Some(Value::Shop(shop)) = value("shop") { Some(shop) } else { None };
        for own in [false, true] {
            let Some(row) = shop::row_at(inside(area), own) else { continue };
            let read = shown.map(|shop| if own { &shop.own } else { &shop.stock }).and_then(|rows| rows.get(row)?.as_ref());
            let among = items::in_tab(shown.and_then(|shop| shop.own_tab.as_deref())).filter(|_| own);
            found.extend(match read {
                Some(read) => Some(read.name.clone()),
                None => shop::name_in_row(window(context.whole, area), own, row, among, context)?,
            });
        }
    }
    if let Some(area) = areas.get("inventory")
        && let Some(Value::Inventory(inventory)) = value("inventory")
    {
        let (x, y) = inside(area);
        let holds = |(left, top, width, height): (i64, i64, i64, i64)| (left..left + width).contains(&x) && (top..top + height).contains(&y);
        found.extend(inventory.slots.iter().filter(|slot| slot.place.is_some_and(holds)).filter_map(|slot| slot.name.clone()));
    }
    found.retain(|text| !text.is_empty());
    Ok(found)
}

/// The white ink of the name of the description under the mouse, and the text of the shop's row or the inventory's slot under the mouse, from what was read in
/// one picture; None when `why_no_line` gives a reason. Follows `name_line`.
pub fn name_line(
    pixels: &Pixels,
    readings: &BTreeMap<&'static str, Reading>,
    areas: &BTreeMap<&'static str, ReadArea>,
    letters: LetterSet,
) -> Result<Option<(Mask, String)>, Fault> {
    Ok(why_no_line(pixels, readings, areas, letters)?.ok())
}

/// The line and the text of `name_line`, or why there are none. Follows `why_no_line` and `_name_line`.
pub fn why_no_line(
    pixels: &Pixels,
    readings: &BTreeMap<&'static str, Reading>,
    areas: &BTreeMap<&'static str, ReadArea>,
    letters: LetterSet,
) -> Result<Result<(Mask, String), &'static str>, Fault> {
    const NO_DESCRIPTION: &str = "no description"; // its dot may be under the mouse
    let Some(area) = areas.get(super::NAME) else { return Ok(Err(NO_DESCRIPTION)) };
    let picture = interface(pixels, area);
    let (picture, pointer, refused, shop) = (picture.view(), Cell::new(None), Cell::new(None), Cell::default());
    let context = reading(picture, letters, &pointer, &refused, &shop);
    let seen = window(picture, area);
    let dots: Vec<(usize, usize)> = dots(seen, false).into_iter().map(|(x, y)| (seen.area().left + x, seen.area().top + y)).collect();
    let Some((&(x, y), others)) = dots.split_first() else { return Ok(Err(NO_DESCRIPTION)) };
    let ink = from_dot(picture, (x, y)).filter(|one| first_line(*one, ORANGE).is_none()).and_then(|one| first_line(one, WHITE));
    let Some(ink) = ink.filter(|ink| ink.height() == NAME_HEIGHT) else { return Ok(Err("the name is not white")) };
    let (left, top) = (x as i64 - DOT_AT.0 as i64, y as i64 - DOT_AT.1 as i64);
    if line_left(picture, left - BESIDE as i64, top, false).is_some() {
        return Ok(Err("another description beside it"));
    }
    let touches = |(x, y): (usize, usize)| box_touches_edge(picture, x, y, None, false, false);
    if touches((x, y)) {
        return Ok(Err("the box is at the frame's edge"));
    }
    let others: Vec<(usize, bool)> = others.iter().map(|at| (at.0, touches(*at))).collect();
    if worn_box_at_edge(picture, x, y, &others, false) {
        return Ok(Err("the worn item's box beside it is at the frame's edge"));
    }
    let [lower, higher] = hovered_points((left, top, 0, 0));
    let texts = row_texts(&context, readings, areas, lower)?;
    let text = match texts.as_slice() {
        [] => return Ok(Err("no row or slot under the mouse shows its text")),
        [text] => text.clone(),
        _ => return Ok(Err("several rows or slots under the mouse")),
    };
    // Where the mouse is when the box has the owner's line. Anything but the same text there could pair the ink with another item's name.
    Ok(if row_texts(&context, readings, areas, higher)? == texts { Ok((ink, text)) } else { Err(ROW_DEPENDS_ON_OWNER) })
}

/// How a description's name line shows an item of this name: with "(M)" or "(F)" after it for equipment that only one gender can wear, plainly for every
/// other item, and both ways when items of the name differ; always with straight apostrophes. Follows `shown_forms`.
pub fn shown_forms(name: &str) -> Vec<String> {
    let name = straight(name);
    if own_name(&name) {
        return vec![name];
    }
    let genders: Vec<Option<Gender>> = items::all_named(&name).flat_map(|item| item.ids.iter().map(|id| gender(*id))).collect();
    let plain = (genders.is_empty() || genders.contains(&None)).then(|| name.clone());
    let marked = [(Gender::M, "M"), (Gender::F, "F")].into_iter().filter(|(one, _)| genders.contains(&Some(*one))).map(|(_, letter)| format!("{name} ({letter})"));
    plain.into_iter().chain(marked).collect()
}

/// The table's names that a row's text can be, sorted: a whole name gives itself, and a name shortened with "..." every name that begins with its text before
/// that. A curly apostrophe and a straight one count as the same. Follows `candidates`.
pub fn candidates(text: &str) -> Vec<&'static str> {
    let text = straight(text);
    let mut found: Vec<&'static str> = match text.strip_suffix("...") {
        None => items::all_named(&text).map(|item| item.name).collect(),
        Some(beginning) => items::table().iter().map(|item| item.name).filter(|name| straight(name).starts_with(beginning)).collect(),
    };
    found.sort_unstable();
    found.dedup();
    found
}

crate::constants::constants! {
    "descriptions:UNLABELLED" => UNLABELLED,
    "descriptions:ROW_DEPENDS_ON_OWNER" => ROW_DEPENDS_ON_OWNER,
}

#[cfg(test)]
mod tests {
    use types::{Inventory, Slot};

    use super::*;

    #[test]
    fn a_slot_holds_the_points_from_its_first_column_and_row_to_its_last() -> Result<(), Fault> {
        let slot = |name: &str, place| Slot { name: Some(name.to_owned()), place: Some(place), ..Slot::default() };
        let inventory = Inventory { tab: Some("etc".into()), slots: vec![slot("Leaf", (10, 20, 32, 30)), slot("Iron Ore", (42, 20, 32, 30))], mesos: None };
        let readings = BTreeMap::from([("inventory", Reading::of(Value::Inventory(inventory)))]);
        let area = ReadArea { x: 100, y: 200, width: 100, height: 100, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: false };
        let areas = BTreeMap::from([("inventory", area)]);
        let (picture, pointer, refused, shop) = (Pixels::by_rows(1, 1, |_, _| ()), Cell::new(None), Cell::new(None), Cell::default());
        let context = reading(picture.view(), LetterSet::Crossover, &pointer, &refused, &shop);
        for (point, texts) in [
            ((110, 220), vec!["Leaf"]),
            ((141, 249), vec!["Leaf"]),
            ((142, 249), vec!["Iron Ore"]),
            ((109, 220), vec![]),
            ((110, 219), vec![]),
            ((110, 250), vec![]),
            ((174, 220), vec![]),
        ] {
            assert_eq!(row_texts(&context, &readings, &areas, point)?, texts, "{point:?}");
        }
        Ok(())
    }
}
