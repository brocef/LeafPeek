//! The functions of the book `inventory.jsonl`, which `tools/answers_inventory.py` writes: the inventory's reader, slots on cooldown, the hand and an item
//! being dragged, pictures learned in play, and the tables of items and of shared pictures.

use std::cell::Cell;

use picture::{Area, LetterSet, Mask, Pixels};
use reader::kept::Kept;
use reader::panels::{Context, Fault, NotFound, Panel, Reader};
use reader::tables::icons;
use reader::tables::item_pictures::{self, Fingerprint, ItemPicture, Start};
use reader::tables::items::{self, Category, Item};
use reader::{analysis, inventory, pointer, slots};
use serde_json::{Value, json};
use types::Gender;

use super::Arguments;
use super::arrays::Array;
use super::newer;

type Answer = Result<Value, String>;

/// The answer to one of these functions, or None for any other name.
pub fn answer(function: &str, given: &Arguments) -> Option<Answer> {
    Some(match function {
        "inventory_tab" => tab(given),
        "inventory_mesos" => mesos(given),
        "inventory_slot" => slot(given),
        "slot_in_turn" => slot_in_turn(given),
        "cooled_alike" => cooled_alike(given),
        "located" => located(given),
        "panel" => Ok(panel()),
        "read_window" => read_window(given),
        "hands_in_turn" => hands_in_turn(given),
        "dragged" => dragged(given),
        "hand_over" => hand_over(given),
        "counted" => counted(given),
        "cooldown_top" => cooldown_top(given),
        "nearest" => nearest(given),
        "as_sent" => as_sent(given),
        "same_picture" => same_picture(given),
        "item" => item(given),
        "by_id" => by_id(given),
        "table" => table(given),
        _ => return None,
    })
}

fn told(fault: Fault) -> String {
    format!("{fault:?}")
}

/// A text, or None where the book has null.
fn text(given: &Arguments, name: &str) -> Result<Option<String>, String> {
    given.get(name, |value| if value.is_null() { Some(None) } else { value.as_str().map(|text| Some(text.to_owned())) })
}

fn name(given: &Arguments, argument: &str) -> Result<String, String> {
    text(given, argument)?.ok_or_else(|| format!("no {argument}"))
}

fn letters(given: &Arguments) -> Result<LetterSet, String> {
    match name(given, "letters")?.as_str() {
        "crossover" => Ok(LetterSet::Crossover),
        "windows" => Ok(LetterSet::Windows),
        other => Err(format!("unknown letters {other}")),
    }
}

fn start(given: &Arguments) -> Result<Option<Start>, String> {
    given.get("start", |value| serde_json::from_value(value.clone()).ok())
}

fn mask(given: &Arguments, name: &str) -> Result<Option<Mask>, String> {
    given.get(name, |value| if value.is_null() { Some(None) } else { Some(Some(Array::of(value)?.pixels::<1>()?)) })
}

/// As a book has a rectangle: top, left, height, width.
fn area([top, left, height, width]: [usize; 4]) -> Area {
    Area { top, left, height, width }
}

/// Asks about this picture as if it were the whole one, with nothing remembered.
fn about<T>(whole: &Pixels, browser: bool, letters: LetterSet, start: Option<Start>, ask: impl FnOnce(&Context) -> T) -> T {
    ask(&Context { browser, letters, whole: whole.view(), start, kept: None, pointer: &Cell::new(None), refused: &Cell::new(None), shop: &Cell::default() })
}

/// The tab's name as the reader has it.
fn known_tab(given: &Arguments) -> Result<Option<&'static str>, String> {
    let known = |tab: String| ["equip", "use", "setup", "etc", "cash", "deco"].into_iter().find(|one| *one == tab).ok_or(format!("no tab {tab}"));
    text(given, "tab")?.map(known).transpose()
}

fn tab(given: &Arguments) -> Answer {
    Ok(json!(inventory::tab(given.pixels("row")?.view(), given.truth("browser")?)))
}

fn mesos(given: &Arguments) -> Answer {
    let area = given.pixels::<3>("area")?;
    Ok(json!(about(&area, given.truth("browser")?, letters(given)?, None, |context| inventory::mesos(area.view(), context))))
}

fn slot(given: &Arguments) -> Answer {
    let (part, over, tab) = (given.pixels::<3>("part")?, mask(given, "over")?, known_tab(given)?);
    let at = (given.whole("x")?, given.whole("y")?);
    let ask = |context: &Context| inventory::whole_slot(part.view(), at, tab, over.as_ref().map(Mask::view), context);
    Ok(json!(about(&part, given.truth("browser")?, letters(given)?, start(given)?, ask).map_err(told)?))
}

/// The same pixels asked about in several ways, one after the other with one memory.
fn slot_in_turn(given: &Arguments) -> Answer {
    let (part, kept) = (given.pixels::<3>("part")?, Kept::default());
    let asked = given.get("asked", |value| value.as_array()?.iter().map(|one| one.as_object().cloned()).collect::<Option<Vec<_>>>())?;
    let one = |given: &serde_json::Map<String, Value>| -> Answer {
        let given = Arguments(given);
        let (over, tab, at) = (mask(&given, "over")?, known_tab(&given)?, (given.whole("x")?, given.whole("y")?));
        let ask = |context: &Context| inventory::whole_slot(part.view(), at, tab, over.as_ref().map(Mask::view), &Context { kept: Some(&kept), ..*context });
        Ok(json!(about(&part, given.truth("browser")?, letters(&given)?, start(&given)?, ask).map_err(told)?))
    };
    asked.iter().map(one).collect()
}

fn cooled_alike(given: &Arguments) -> Answer {
    let (slot, art) = (given.pixels::<3>("slot")?, given.pixels::<3>("art")?);
    Ok(json!(item_pictures::cooled_alike(slot.view(), given.whole("top")?, art.view())))
}

fn located(given: &Arguments) -> Answer {
    let picture = given.pixels::<3>("picture")?;
    match about(&picture, given.truth("browser")?, LetterSet::Crossover, None, |context| inventory::InventoryWindow.locate(context)) {
        Ok(place) => Ok(json!([place.x, place.y])),
        Err(NotFound { reason, .. }) => Ok(json!(reason)),
    }
}

fn panel() -> Value {
    let part = |reader: &&dyn Reader| (reader.name().to_owned(), json!([reader.area().x, reader.area().y, reader.area().width, reader.area().height]));
    let announced: serde_json::Map<_, _> = inventory::InventoryWindow.values().iter().map(|value| (value.name.to_owned(), json!(value.announced))).collect();
    json!({"areas": inventory::InventoryWindow.readers().iter().map(part).collect::<serde_json::Map<_, _>>(), "announced": announced})
}

fn read_window(given: &Arguments) -> Answer {
    let (name, picture) = (name(given, "reader")?, given.pixels::<3>("picture")?);
    let window = area(given.get("window", |value| serde_json::from_value(value.clone()).ok())?);
    let reader: &dyn Reader = *analysis::ALL.iter().flat_map(|panel| panel.readers()).find(|reader| reader.name() == name).ok_or_else(|| format!("Rust has no reader {name}"))?;
    let ask = |context: &Context| reader.read(picture.view().cut(window), context);
    let found = about(&picture, given.truth("browser")?, letters(given)?, start(given)?, ask).map_err(told)?;
    Ok(Value::Object(reader.produces().iter().zip(found).map(|(name, reading)| ((*name).to_owned(), json!(reading))).collect()))
}

fn hands_in_turn(given: &Arguments) -> Answer {
    let (picture, windows) = (given.pixels::<3>("picture")?, given.get("windows", |value| serde_json::from_value::<Vec<[usize; 4]>>(value.clone()).ok())?);
    about(&picture, given.truth("browser")?, LetterSet::Crossover, None, |context| {
        let hands = |window: [usize; 4]| -> Answer {
            let found = pointer::finds(picture.view().cut(area(window)), context).map_err(told)?;
            Ok(found.iter().map(|hand| json!([hand.name(), hand.top, hand.left])).collect())
        };
        windows.into_iter().map(hands).collect()
    })
}

fn dragged(given: &Arguments) -> Answer {
    let picture = given.pixels::<3>("picture")?;
    let window = area(given.get("window", |value| serde_json::from_value(value.clone()).ok())?);
    let (beside, below) = (given.get("beside", |value| serde_json::from_value(value.clone()).ok())?, given.whole("below")?);
    let ask = if given.truth("alone")? { pointer::hand_dragging_alone } else { pointer::hand_dragging };
    let found = about(&picture, given.truth("browser")?, LetterSet::Crossover, None, |context| ask(picture.view(), window, beside, below, context));
    Ok(found.map_err(told)?.map_or(Value::Null, |mask| Array::from_marks(&mask).written()))
}

fn hand_over(given: &Arguments) -> Answer {
    let picture = given.pixels::<3>("picture")?;
    let written = |mask: &Mask| Array::from_marks(mask).written();
    about(&picture, given.truth("browser")?, LetterSet::Crossover, None, |context| {
        let hands = pointer::search(picture.view(), context).map_err(told)?;
        let shapes: Vec<Value> = hands.iter().map(|hand| json!([hand.name(), written(&hand.solid())])).collect();
        let over = pointer::hand_over(picture.view(), false, context).map_err(told)?;
        Ok(json!([over.as_ref().map(written), shapes]))
    })
}

fn counted(given: &Arguments) -> Answer {
    let (slot, hand) = (given.pixels::<3>("slot")?, mask(given, "hand")?);
    let found = slots::count(slot.view(), given.whole("left")?, given.truth("cooldown")?, hand.as_ref().map(Mask::view), letters(given)?, given.truth("browser")?);
    Ok(json!(found))
}

fn cooldown_top(given: &Arguments) -> Answer {
    Ok(json!(slots::cooldown_top(given.pixels("slot")?.view(), given.truth("browser")?)))
}

fn nearest(given: &Arguments) -> Answer {
    let slot = given.pixels::<3>("slot")?;
    let learned: Vec<ItemPicture> = given.get("learned", |value| {
        if value.is_null() {
            return Some(Vec::new());
        }
        let array = Array::of(value)?;
        let picture = |values: &[[u8; 3]]| {
            let art = Pixels::new(32, 32, values.to_vec())?;
            Some(ItemPicture::new(Fingerprint::of_slot(art.view()), art))
        };
        array.bytes.as_chunks::<3>().0.chunks(32 * 32).map(picture).collect()
    })?;
    let start = start(given)?;
    let (found, top) = inventory::nearest(slot.view(), &learned.iter().collect::<Vec<_>>(), start);
    let hidden = found.as_ref().map(|(_, kept)| inventory::under_hand(slot.view(), kept.view()));
    // The picture itself only in the game's own colours: OpenCV's last digits are part of the others
    let own = found.as_ref().filter(|_| matches!(start, None | Some((0, 0)))).map(|(_, kept)| Array::from_pixels(kept).written());
    Ok(json!([found.map(|(fingerprint, _)| fingerprint.to_string()), top, hidden, own]))
}

/// Not in the book, since OpenCV's last digits are part of it: only for a comparison on one computer.
fn as_sent(given: &Arguments) -> Answer {
    let picture = given.pixels::<3>("picture")?;
    let [down, across] = given.get("start", |value| serde_json::from_value(value.clone()).ok())?;
    Ok(Array::from_pixels(&picture::colours::as_sent(picture.view(), down, across)).written())
}

fn same_picture(given: &Arguments) -> Answer {
    Ok(json!(icons::same_picture(&name(given, "name")?, &name(given, "other")?)))
}

fn told_item(item: &Item) -> Value {
    json!([item.name, item.category.name(), item.ids, item.sub_category, item.cash, item.sub_categories, item.one_item])
}

fn item(given: &Arguments) -> Answer {
    let name = name(given, "name")?;
    let each = || std::iter::once(None).chain(Category::ALL.into_iter().map(Some));
    Ok(json!({
        "all": items::all_named(&name).map(told_item).collect::<Vec<_>>(),
        "several": items::several(&name),
        "ids": each().map(|among| items::named(&name, among).and_then(Item::id)).collect::<Vec<_>>(),
        "known": each().map(|among| items::known(&name, among)).collect::<Vec<_>>(),
        "identified": Category::ALL.map(|category| items::identify(&name, category).map(|item| item.name)),
        "icon": icons::find_named(&name),
        "pictured": items::picture_known(&name),
    }))
}

fn by_id(given: &Arguments) -> Answer {
    let id: u32 = given.whole("item_id")?;
    Ok(json!([items::osms_url(id), items::gender(id), icons::find_id(id)]))
}

/// How many lines there are, and a checksum of them (FNV-1a in 64 bits).
fn checksum(lines: impl Iterator<Item = Value>) -> Value {
    let (mut count, mut found) = (0, 0xcbf2_9ce4_8422_2325_u64);
    for line in lines {
        count += 1;
        for byte in format!("{line}\n").bytes() {
            found = (found ^ u64::from(byte)).wrapping_mul(0x100_0000_01b3);
        }
    }
    json!([count, format!("{found:016x}")])
}

/// One of the tables as a whole.
fn table(given: &Arguments) -> Answer {
    let every = items::table;
    let mut names: Vec<&str> = every().iter().map(|item| item.name).collect();
    names.sort_unstable();
    names.dedup();
    Ok(match name(given, "what")?.as_str() {
        "items" => checksum(every().iter().map(told_item)),
        "ids" => {
            let mut ids: Vec<u32> = every().iter().flat_map(|item| item.ids).copied().collect();
            ids.sort_unstable();
            checksum(ids.into_iter().map(|id| json!([id, items::by_id(id).map(|item| item.name), items::osms_url(id), items::gender(id), icons::find_id(id)])))
        }
        "genders" => checksum(every().iter().map(|item| json!([item.of_gender(Gender::M), item.of_gender(Gender::F)]))),
        "names" => checksum(names.into_iter().map(|name| json!([items::several(name), icons::find_named(name), items::picture_known(name)]))),
        "categories" => checksum(Category::ALL.into_iter().map(|category| items::names(category).collect())),
        "tabs" => {
            let tabs = [Some("equip"), Some("use"), Some("setup"), Some("etc"), Some("cash"), Some("deco"), None, Some("other")];
            let pairs = names.into_iter().flat_map(|name| tabs.map(|tab| (name, tab)));
            checksum(pairs.map(|(name, tab)| json!([icons::name_in_tab(name, tab), icons::could_be(name, tab)])))
        }
        "pictures" => {
            checksum(items::fingerprints().map(|one| json!([one.to_string(), items::pictured(one), items::has_picture(one), newer::python_shipped(one, items::shipped(one))])))
        }
        other => return Err(format!("no table {other}")),
    })
}
