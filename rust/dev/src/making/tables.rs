//! `leafpeek-dev tables update`: brings the tables of the game's items, maps, and equipment and scrolls up to date from OSMS Data Explorer
//! (docs/game-data.md). While it reads the game, LeafPeek fetches nothing but item icons (design sections 2 and 11). Follows `leafpeek/tools/tables.py`.
//!
//! Only facts are kept: IDs, names, categories, streets and regions; and, in their own table (`equipment.json`), each piece of equipment's gender, standard
//! stats and slot count, and each equipment scroll's effect, success and destroy rates; and what an NPC shop pays for an item (`npc_price`). Descriptions,
//! pictures and links are left out; of them, and of the price, an item keeps one answer, whether they agree for every ID of its name (`agreeing`).
//!
//! The three tables that one run writes carry one generation id, made from every OSMS file that the run reads. Three files cannot be replaced at once, so a
//! run stopped between two moves leaves tables that do not belong together, which show it by different ids.

use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::Duration;

use commands::arguments::Given;
use python::sha256;
use types::{Json, Object};

use super::asking::asked;
use super::repository::Repository;
use super::{Done, same, shared_icons};

const SOURCE: &str = "https://osmsdataexplorer.com/data/api/v1/";
const META: &str = "meta.json";
const ITEMS: &str = "items.json";
const CASH_SHOP: &str = "cash_shop.json";
const MAPS: &str = "maps.json";
const EQUIPMENT: &str = "equipment.json";
/// Every OSMS file that is read besides meta.json: each is checked against that and joins the generation id.
const FILES: [&str; 3] = [ITEMS, CASH_SHOP, MAPS];
/// Seconds that the download of one file may take.
const SLOWEST: Duration = Duration::from_secs(300);

/// The type of a field in OSMS's files.
#[derive(Clone, Copy)]
enum Type {
    Whole,
    Text,
    TextOrNone,
    Truth,
}

/// Each field that the tables use.
fn needed(file: &str) -> &'static [(&'static str, Type)] {
    use Type::{Text, TextOrNone, Truth, Whole};
    match file {
        ITEMS => &[("id", Whole), ("name", TextOrNone), ("category", Text), ("sub_category", TextOrNone)],
        CASH_SHOP => &[("item_id", Whole), ("name", TextOrNone), ("category", TextOrNone)],
        _ => &[("id", Whole), ("name", TextOrNone), ("street_name", TextOrNone), ("region", TextOrNone), ("is_town", Truth)],
    }
}

/// The highest price that is taken: the Market Analyzer's line for the item under the mouse has no room for more (`rust/market/src/npc.rs`).
const HIGHEST_PRICE: i64 = 999_999;

macro_rules! price_words {
    () => {
        "What an NPC shop pays the player for one of an item is kept as `npc_price`, from the `price` in items.json; an item has none where OSMS has none or \
         marks it `notSale` or `quest`, and one of cash_shop.json never has. A price written as text is kept as its number. "
    };
}
/// The part of "changes" that tells of the price, which version 0.3 did not keep: for the comparison with its answers.
pub const PRICE_WORDS: &str = price_words!();

const ABOUT: [(&str, &str); 7] = [
    ("source", "OSMS Data Explorer"),
    ("url", "https://osmsdataexplorer.com"),
    ("licence", "CC BY 4.0"),
    ("licence_url", "https://creativecommons.org/licenses/by/4.0/"),
    ("credit", "Data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0"),
    (
        "changes",
        concat!(
            "Only IDs, names, categories, streets, regions and whether a map is a town are kept. Names have spaces and line breaks at their ends removed, and records \
         with no name are left out. An item's category is taken from the first digit of its ID. An item is marked `one_item` when several IDs have its name and \
         their records agree in every field but the ID and the picture's address; equipment is never marked. ",
            price_words!(),
            "Made with `leafpeek tables update` (docs/game-data.md)."
        ),
    ),
    ("names", "The game's names are (c) Nexon. No licence here covers them."),
];
const EQUIPMENT_CHANGES: &str = "Only equipment's IDs, names, genders, slot counts (OSMS's tuc) and standard stats, and equipment scrolls' IDs, names, tiers, \
                                 success and destroy rates and effects are kept, from items.json. Stats are named as the game's descriptions name them, and stats \
                                 of 0 are left out. A scroll's kind is its ID without its last two digits, less 20300: the first three digits of the IDs of the \
                                 equipment it is for. Names have spaces and line breaks at their ends removed, and records with no name are left out. Made with \
                                 `leafpeek tables update` (docs/game-data.md).";

/// OSMS's names of the stats, and those that the game's descriptions give them. A wrong one can only fail to match a description, which gives no verdict,
/// never a wrong one.
const STAT_NAMES: [(&str, &str); 16] = [
    ("incSTR", "STR"),
    ("incDEX", "DEX"),
    ("incINT", "INT"),
    ("incLUK", "LUK"),
    ("incMHP", "MaxHP"),
    ("incMMP", "MaxMP"),
    ("incWAT", "Weapon Attack"),
    ("incPDD", "Weapon Def."),
    ("incMDD", "Magic Def."),
    ("incACC", "Accuracy"),
    ("incEVA", "Evasion"),
    ("incMAD", "Magic Attack"),
    ("incCRT", "Critical Rate"),
    ("incCRD", "Critical Damage"),
    ("incSpeed", "Speed"),
    ("incJump", "Jump"),
];
/// Names that are known to be no stats which a description shows, besides those that begin with "req", a requirement. Any other stops the update, so that a
/// new kind of stat is seen. One left out here whose line an item's description shows must be named, as the description names it, in the Market Analyzer's
/// list of what is left out, or that item's stats never match the table.
const NOT_STATS: [&str; 4] = ["tuc", "attackSpeed", "knockback", "recovery"];
const NOT_EFFECTS: [&str; 1] = ["accountSharable"];
/// The one kind of scroll without equipment in OSMS's items.json.
const PET_EQUIPMENT: i64 = 180;

/// The inventory tab of an item, from the first digit of its ID, which is its kind.
fn category(id: i64) -> Option<&'static str> {
    Some(match id.to_string().chars().next()? {
        '1' => "Equip",
        '2' => "Use",
        '3' => "Setup",
        '4' => "Etc",
        '5' => "Cash",
        _ => return None,
    })
}

/// The id of one set of OSMS's files: the sha256 of the lines "<name> <sha256 of its bytes>", one for each file, by name.
fn generation(files: &BTreeMap<&str, Vec<u8>>) -> String {
    let lines: String = files.iter().map(|(name, data)| format!("{name} {}\n", sha256::of(data))).collect();
    sha256::of(lines.as_bytes())
}

fn read(path: &Path) -> Result<Vec<u8>, String> {
    std::fs::read(path).map_err(|error| files::said(&error, path))
}

/// OSMS's files, of which every one is checked against meta.json. The error names the file that does not match, or lacks a field that the tables use.
struct Source {
    meta: Json,
    raw: BTreeMap<&'static str, Vec<u8>>,
    records: BTreeMap<&'static str, Vec<Object>>,
}

fn fits(value: &Json, kind: Type) -> bool {
    match kind {
        Type::Whole => matches!(value, Json::Whole(_) | Json::Huge(_)),
        Type::Text => value.text().is_some(),
        Type::TextOrNone => value.text().is_some() || value.is_null(),
        Type::Truth => value.truth().is_some(),
    }
}

impl Source {
    fn read(folder: &Path) -> Result<Self, String> {
        let mut raw = BTreeMap::from([(META, read(&folder.join(META))?)]);
        let meta = Json::parse_bytes(raw.get(META).map(Vec::as_slice).unwrap_or_default())?;
        let mut records = BTreeMap::new();
        for name in FILES {
            let expected = meta.get("files").and_then(|files| files.get(name)).filter(|expected| !expected.is_null()).ok_or(format!("meta.json does not list {name}"))?;
            let data = read(&folder.join(name))?;
            if expected.get("sha256").and_then(Json::text) != Some(&sha256::of(&data)) {
                return Err(format!("{name} does not match the sha256 in meta.json"));
            }
            let Json::List(all) = Json::parse_bytes(&data)? else { return Err(format!("{name} holds something other than records")) };
            let count = expected.get("records").unwrap_or(&Json::Null);
            if count.whole() != Some(all.len() as i64) {
                return Err(format!("{name} has {} records, and meta.json says {}", all.len(), count.repr()));
            }
            let mut found = Vec::with_capacity(all.len());
            for record in all {
                let Json::Object(record) = record else { return Err(format!("{name} holds something other than records")) };
                let fields = |bad: &dyn Fn(&str, Type) -> bool| needed(name).iter().filter(|(field, kind)| bad(field, *kind)).map(|(field, _)| *field).collect::<Vec<_>>();
                let missing = fields(&|field, _| !record.has(field));
                if !missing.is_empty() {
                    return Err(format!("a record in {name} lacks {}", missing.join(", ")));
                }
                let wrong = fields(&|field, kind| !record.get(field).is_some_and(|value| fits(value, kind)));
                if !wrong.is_empty() {
                    return Err(format!("a record in {name} has {} of an unexpected type", wrong.join(", ")));
                }
                found.push(record);
            }
            raw.insert(name, data);
            records.insert(name, found);
        }
        Ok(Self { meta, raw, records })
    }

    fn of(&self, name: &str) -> &[Object] {
        self.records.get(name).map(Vec::as_slice).unwrap_or_default()
    }
}

/// The text of a field without the spaces around it; empty without one.
fn clean(record: &Object, field: &str) -> String {
    record.get(field).and_then(Json::text).unwrap_or_default().trim_matches(python::is_space).to_owned()
}

fn id_of(record: &Object, field: &str, file: &str) -> Result<i64, String> {
    let id = record.get(field).unwrap_or(&Json::Null);
    id.whole().ok_or_else(|| format!("{} in {file} is no ID", id.repr()))
}

/// A whole number within these limits.
fn whole(value: Option<&Json>, low: i64, high: i64) -> Option<i64> {
    match value {
        Some(Json::Whole(number)) if (low..=high).contains(number) => Some(*number),
        _ => None,
    }
}

/// What an NPC shop pays the player for one: `price` in OSMS's items.json. None where it is missing, null or 0, and for an item that OSMS marks `notSale`
/// or `quest`: nobody has seen a shop pay for one (docs/game-data.md). One written as text is taken as its number: OSMS's file of 2026-12-09 has one, Pink Jester's "1800".
/// The error, for anything else, names the record.
fn npc_price(record: &Object, id: i64, name: &str) -> Result<Option<i64>, String> {
    let number = |value: &Json| match value {
        Json::Whole(number) => Some(*number),
        Json::Fraction(number) if number.fract() == 0.0 => Some(*number as i64), // 500.0 is 500
        Json::Text(text) if !text.is_empty() && text.bytes().all(|digit| digit.is_ascii_digit()) => text.parse().ok(),
        _ => None,
    };
    if ["notSale", "quest"].into_iter().any(|mark| record.get("stats").and_then(|stats| stats.get(mark)).and_then(number) == Some(1)) {
        return Ok(None);
    }
    let Some(price) = record.get("price").filter(|price| !price.is_null()) else { return Ok(None) };
    match number(price) {
        Some(0) => Ok(None),
        Some(paid @ 1..=HIGHEST_PRICE) => Ok(Some(paid)),
        _ => Err(format!("item {id} ({name}) has price {}, not a whole number from 0 to {HIGHEST_PRICE}", price.repr())),
    }
}

fn said(value: Option<&Json>) -> String {
    value.map_or_else(|| "None".to_owned(), Json::repr)
}

/// The stats under the descriptions' names, without those of 0. The error, for a name that is neither a stat nor known to be none, and for a stat that is no
/// whole number, names `at`. A whole number written as text is taken as that number: OSMS's file of 2026-12-09 has one, Ribboned Pig Headband's incPDD "26".
fn stats(found: &Object, known: impl Fn(&str) -> bool, at: &str) -> Result<Object, String> {
    let mut stats = Object::new();
    for (key, value) in found.iter() {
        if let Some((_, name)) = STAT_NAMES.iter().find(|(own, _)| *own == key) {
            let digits = |text: &str| text.strip_prefix('-').unwrap_or(text).bytes().all(|digit| digit.is_ascii_digit());
            let number = match value {
                Json::Whole(number) => Some(*number),
                Json::Text(text) if digits(text) => text.parse().ok(),
                _ => None,
            };
            let number = number.ok_or_else(|| format!("{at} has {key} {}, not a whole number", value.repr()))?;
            if number != 0 {
                stats.set(*name, number);
            }
        } else if !known(key) {
            return Err(format!("{at} has {key}, which is not a stat known here"));
        }
    }
    Ok(stats)
}

fn is_equipment_scroll(id: i64) -> bool {
    id / 10000 == 204
}

/// Every piece of equipment and every equipment scroll in OSMS's items.json. The error names the record in which something is not as expected.
fn equipment(records: &[Object]) -> Result<(Vec<Object>, Vec<Object>), String> {
    let (mut equipment, mut scrolls) = (BTreeMap::new(), Vec::<(i64, Object)>::new());
    for record in records {
        let (id, name) = (id_of(record, "id", ITEMS)?, clean(record, "name"));
        let at = format!("item {id} ({})", if name.is_empty() { "no name" } else { &name });
        let scroll = record.get("scroll").and_then(Json::object);
        match (is_equipment_scroll(id), scroll) {
            (true, None) => return Err(format!("{at} has an equipment scroll's ID and no scroll block")),
            (false, Some(_)) => return Err(format!("{at} has a scroll block without an equipment scroll's ID")),
            _ => {}
        }
        if name.is_empty() {
            continue;
        }
        if record.get("category").and_then(Json::text) == Some("Equipment") {
            let empty = Object::new();
            let own = match record.get("stats") {
                Some(Json::Object(own)) => own,
                None | Some(Json::Null | Json::Bool(false) | Json::Whole(0)) => &empty,
                Some(Json::Text(text)) if text.is_empty() => &empty,
                Some(Json::List(list)) if list.is_empty() => &empty,
                Some(_) => return Err(format!("{at} has stats that are not a record")),
            };
            let slots = own.get("tuc").filter(|slots| !slots.is_null());
            if slots.is_some() && whole(slots, 0, i64::MAX).is_none() {
                return Err(format!("{at} has tuc {}, not a whole number from 0 up", said(slots)));
            }
            let gender = match record.get("gender").and_then(Json::text) {
                Some("female") => Json::from("F"),
                Some("male") => "M".into(),
                _ => Json::Null,
            };
            let found = stats(own, |key| NOT_STATS.contains(&key) || key.starts_with("req"), &at)?;
            let one = Object::new().with("id", id).with("name", &*name).with("gender", gender);
            equipment.insert(id, one.with("slots", slots.cloned().unwrap_or(Json::Null)).with("stats", found));
        }
        if let Some(scroll) = scroll {
            let destroy = scroll.get("destroy_rate").filter(|destroy| !destroy.is_null());
            let success =
                whole(scroll.get("success_rate"), 1, 100).ok_or_else(|| format!("{at} has success_rate {}, not a whole number from 1 to 100", said(scroll.get("success_rate"))))?;
            let destroyed = match destroy {
                None => 0,
                some => whole(some, 0, 100).ok_or_else(|| format!("{at} has destroy_rate {}, not a whole number from 0 to 100", said(some)))?,
            };
            let effects = scroll.get("stats").and_then(Json::object).ok_or_else(|| format!("{at} has a scroll block without its stats"))?;
            let adds = stats(effects, |key| NOT_EFFECTS.contains(&key), &at)?;
            if adds.is_empty() || adds.iter().any(|(_, amount)| amount.whole().is_none_or(|amount| amount <= 0)) {
                return Err(format!("{at} has an effect that is not a whole number above 0"));
            }
            let one = Object::new().with("id", id).with("name", &*name).with("kind", id / 100 - 20300).with("tier", scroll.get("tier").cloned().unwrap_or(Json::Null));
            let one = one.with("success", success as f64 / 100.0).with("destroy", destroyed as f64 / 100.0).with("adds", adds);
            match scrolls.iter_mut().find(|(own, _)| *own == id) {
                Some((_, old)) => *old = one,
                None => scrolls.push((id, one)),
            }
        }
    }
    let kinds: BTreeSet<i64> = equipment.keys().map(|id| id / 10000).collect();
    let mut by_name = BTreeMap::<&str, (i64, &Object)>::new();
    for (id, scroll) in &scrolls {
        let name = scroll.get("name").and_then(Json::text).unwrap_or_default();
        let kind = scroll.get("kind").and_then(Json::whole).unwrap_or_default();
        if !kinds.contains(&kind) && kind != PET_EQUIPMENT {
            return Err(format!("item {id} ({name}) is a scroll for kind {kind}, and no equipment has it"));
        }
        let (first, old) = *by_name.entry(name).or_insert((*id, scroll));
        let equal = |field: &str| same(old.get(field).unwrap_or(&Json::Null), scroll.get(field).unwrap_or(&Json::Null));
        if !["kind", "success", "destroy", "adds"].into_iter().all(equal) {
            return Err(format!("items {first} and {id} are both {name}, with different effects"));
        }
    }
    scrolls.sort_by_key(|(id, _)| *id);
    Ok((equipment.into_values().collect(), scrolls.into_iter().map(|(_, scroll)| scroll).collect()))
}

/// The IDs of every name that several IDs have and whose records, as OSMS gives them, agree in every field but the ID and the picture's address, so that
/// nothing that OSMS says tells them apart. A name with a piece of equipment is left out: the Cash Shop's records of equipment say so little that they agree
/// for items that differ.
fn agreeing(named: &BTreeMap<String, Vec<(i64, &Object)>>) -> BTreeSet<i64> {
    let plain = |record: &Object| -> Json {
        record.iter().filter(|(name, _)| !["id", "item_id", "icon_url"].contains(name)).map(|(name, value)| (name, value.clone())).collect::<Object>().into()
    };
    let agree = |records: &&Vec<(i64, &Object)>| {
        let Some(((_, first), others)) = records.split_first() else { return false };
        let first = plain(first);
        !others.is_empty() && records.iter().all(|(id, _)| category(*id) != Some("Equip")) && others.iter().all(|(_, other)| same(&plain(other), &first))
    };
    named.values().filter(agree).flatten().map(|(id, _)| *id).collect()
}

/// A table: its about block, and its lists by their names.
struct Table {
    about: Object,
    lists: Vec<(&'static str, Vec<Object>)>,
}

/// The items, maps and equipment tables.
fn build(source: &Source) -> Result<[Table; 3], String> {
    let (mut found, mut left_out) = (BTreeMap::new(), BTreeMap::<&str, i64>::new());
    let mut named = BTreeMap::<String, Vec<(i64, &Object)>>::new();
    for (file, key, sub, cash) in [(ITEMS, "id", "sub_category", false), (CASH_SHOP, "item_id", "category", true)] {
        for record in source.of(file) {
            let (id, name) = (id_of(record, key, file)?, clean(record, "name"));
            if name.is_empty() {
                *left_out.entry(file).or_default() += 1;
                continue;
            }
            if found.contains_key(&id) {
                return Err(format!("item {id} is in OSMS's files twice"));
            }
            let kind = category(id).ok_or_else(|| format!("item {id} in {file} has an ID of a kind not known here"))?;
            let mut one = Object::new().with("id", id).with("name", &*name).with("category", kind).with("sub_category", clean(record, sub)).with("cash", cash);
            // The Cash Shop's own prices are not in mesos
            if let Some(paid) = if cash { None } else { npc_price(record, id, &name)? } {
                one.set("npc_price", paid);
            }
            found.insert(id, one);
            named.entry(name).or_default().push((id, record));
        }
    }
    for id in agreeing(&named) {
        if let Some(item) = found.get_mut(&id) {
            item.set("one_item", true);
        }
    }
    let mut maps = BTreeMap::new();
    for record in source.of(MAPS) {
        let (id, name) = (id_of(record, "id", MAPS)?, clean(record, "name"));
        if name.is_empty() {
            *left_out.entry(MAPS).or_default() += 1;
            continue;
        }
        let town = record.get("is_town").and_then(Json::truth) == Some(true);
        let one = Object::new().with("id", id).with("name", name).with("street", clean(record, "street_name")).with("region", clean(record, "region")).with("town", town);
        if maps.insert(id, one).is_some() {
            return Err(format!("map {id} is in OSMS's files twice"));
        }
    }
    let (equipment, scrolls) = equipment(source.of(ITEMS))?;
    let made = generation(&source.raw);
    let about = |names: &[&str], changes: Option<&str>| {
        let mut about: Object = ABOUT.iter().map(|(name, text)| (*name, Json::from(*text))).collect();
        if let Some(changes) = changes {
            about.set("changes", changes);
        }
        about.set("client_build", source.meta.get("client_build").cloned().unwrap_or_else(|| "".into()));
        about.set("generation", made.as_str());
        let file = |name: &&str| -> Result<(String, Json), String> {
            let told = source.meta.get("files").and_then(|files| files.get(name));
            let mut one = Object::new();
            for field in ["sha256", "records", "updated_at"] {
                one.set(field, told.and_then(|told| told.get(field)).cloned().ok_or_else(|| format!("meta.json says no {field} of {name}"))?);
            }
            Ok(((*name).to_owned(), Json::from(one.with("left_out", left_out.get(name).copied().unwrap_or(0)))))
        };
        about.set("files", names.iter().map(file).collect::<Result<Object, String>>()?);
        Ok::<_, String>(about)
    };
    Ok([
        Table { about: about(&[ITEMS, CASH_SHOP], None)?, lists: vec![("items", found.into_values().collect())] },
        Table { about: about(&[MAPS], None)?, lists: vec![("maps", maps.into_values().collect())] },
        Table { about: about(&[ITEMS], Some(EQUIPMENT_CHANGES))?, lists: vec![("equipment", equipment), ("scrolls", scrolls)] },
    ])
}

impl Table {
    /// As it is written: the about block, then one record on a line, so that a change shows as a few changed lines. The plugin kit finds an item by its line,
    /// with the ID and the name first (docs/game-data.md, "One item on each line").
    fn text(&self) -> String {
        let mut about = String::new();
        engine::seen::indented(&self.about.clone().into(), Json::written_in_letters, 0, &mut about);
        let mut parts = vec![format!(" \"about\": {}", about.replace('\n', "\n "))];
        for (name, records) in &self.lists {
            let records: Vec<String> = records.iter().map(|record| format!("  {}", Json::from(record.clone()).written_in_letters())).collect();
            parts.push(format!(" \"{name}\": [\n{}\n ]", records.join(",\n")));
        }
        format!("{{\n{}\n}}\n", parts.join(",\n"))
    }

    /// The IDs added and removed, and the names and other fields changed, since the table that was there.
    fn changes(&self, old: Option<&Json>) -> Vec<String> {
        let mut lines = Vec::new();
        for (key, records) in &self.lists {
            let one = match *key {
                "items" => "item",
                "maps" => "map",
                "scrolls" => "scroll",
                other => other,
            };
            let by_id = |records: &mut dyn Iterator<Item = &Object>| -> BTreeMap<i64, Json> {
                records.filter_map(|record| Some((record.get("id")?.whole()?, record.clone().into()))).collect()
            };
            let old = old.and_then(|old| old.get(key)).and_then(Json::list).unwrap_or_default();
            let (before, after) = (by_id(&mut old.iter().filter_map(Json::object)), by_id(&mut records.iter()));
            let name = |record: &Json| record.get("name").and_then(Json::text).unwrap_or_default().to_owned();
            let new = after.iter().filter(|(id, _)| !before.contains_key(id));
            lines.extend(new.map(|(id, record)| format!("added {one} {id}: {}", name(record))));
            let gone = before.iter().filter(|(id, _)| !after.contains_key(id));
            lines.extend(gone.map(|(id, record)| format!("removed {one} {id}: {}", name(record))));
            for (id, record) in &after {
                let Some(old) = before.get(id) else { continue };
                if name(old) != name(record) {
                    lines.push(format!("renamed {one} {id}: {} -> {}", name(old), name(record)));
                } else if !same(old, record) {
                    lines.push(format!("changed {one} {id}: {}", name(record)));
                }
            }
        }
        lines
    }
}

/// Writes each file beside its place first, and moves them in only once all are written, so that a failure while writing leaves the old ones. A failure
/// between two moves is not undone; the generation id then shows that they do not belong together.
pub fn write(files: &[(PathBuf, String)]) -> Result<(), String> {
    let new = |path: &Path| path.with_file_name(format!("{}.new", path.file_name().unwrap_or_default().to_string_lossy()));
    let written = files.iter().try_for_each(|(path, text)| std::fs::write(new(path), text).map_err(|error| files::said(&error, &new(path))));
    let moved = written.and_then(|()| files.iter().try_for_each(|(path, _)| std::fs::rename(new(path), path).map_err(|error| files::said(&error, path))));
    files.iter().for_each(|(path, _)| _ = std::fs::remove_file(new(path)));
    moved
}

/// A folder of its own that is gone afterwards.
pub struct Temporary(pub PathBuf);

impl Temporary {
    pub fn new(what: &str) -> Result<Self, String> {
        let folder = std::env::temp_dir().join(format!("leafpeek-{what}-{}", std::process::id()));
        std::fs::create_dir(&folder).map_err(|error| files::said(&error, &folder))?;
        Ok(Self(folder))
    }
}

impl Drop for Temporary {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

/// curl fetches the files: `system::web` asks for icons alone, and takes no file as large as these.
fn download(from: &str, protocol: &str, into: &Path) -> Result<(), String> {
    for name in std::iter::once(META).chain(FILES) {
        let mut curl = Command::new("curl");
        curl.args(["--silent", "--show-error", "--fail", "--proto", protocol, "--connect-timeout", "60", "--user-agent", "LeafPeek tables update", "--output"]);
        asked("curl", curl.arg(into.join(name)).arg(format!("{from}{name}")), SLOWEST)?;
    }
    Ok(())
}

fn update(source: Option<&Path>, into: &Path) -> Result<Vec<String>, String> {
    let source = match source {
        Some(folder) => Source::read(folder)?,
        None => {
            let folder = Temporary::new("tables")?;
            download(SOURCE, "=https", &folder.0)?;
            Source::read(&folder.0)?
        }
    };
    let (mut changes, mut files) = (Vec::new(), Vec::new());
    for (name, table) in [ITEMS, MAPS, EQUIPMENT].into_iter().zip(build(&source)?) {
        let path = into.join(name);
        let old = if path.exists() { Some(Json::parse_bytes(&read(&path)?)?) } else { None };
        changes.extend(table.changes(old.as_ref()));
        files.push((path, table.text()));
    }
    write(&files)?;
    Ok(changes)
}

pub fn run(given: &Given) -> Done {
    let (icons, source) = (given.text("action") == Some("icons"), given.text("source").map(Path::new));
    let updated = Repository::new(given).and_then(|copy| if icons { shared_icons::update(source, &copy.tables()) } else { update(source, &copy.tables()) });
    match updated {
        Err(why) => {
            println!("not updated: {why}");
            return Ok(1);
        }
        Ok(found) if found.is_empty() => println!("the {} already up to date", if icons { "list of shared icons was" } else { "tables were" }),
        Ok(found) => println!("{}", found.join("\n")),
    }
    Ok(0)
}

#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use std::io::{BufRead, BufReader, Write};
    use std::net::TcpListener;

    use super::*;

    /// OSMS's files with these items and pieces of the Cash Shop, and no map.
    fn set(folder: &Path, items: &str, cash_shop: &str) {
        let mut told = Object::new();
        for (name, text) in [(ITEMS, items), (CASH_SHOP, cash_shop), (MAPS, "[]")] {
            std::fs::write(folder.join(name), text).unwrap();
            let records = Json::parse(text).unwrap().list().unwrap().len() as i64;
            told.set(name, Object::new().with("sha256", sha256::of(text.as_bytes())).with("records", records).with("updated_at", "2027-01-01"));
        }
        std::fs::write(folder.join(META), Json::from(Object::new().with("client_build", "made").with("files", told)).written()).unwrap();
    }

    fn item(id: i64, name: &str, more: &str) -> String {
        format!(r#"{{"id": {id}, "name": "{name}", "category": "Use", "sub_category": null{more}}}"#)
    }

    #[test]
    fn the_npc_price_is_kept_where_an_item_has_one() {
        let (from, into) = (Temporary::new("test-prices").unwrap(), Temporary::new("test-prices-made").unwrap());
        let items = [
            item(1_002_000, "Brown Skullcap", r#", "price": 300"#),
            item(1_002_107, "Pink Jester", r#", "price": "1800""#),
            item(2_060_000, "Arrows for Bows", r#", "price": null, "stats": {"slotMax": 1000}"#),
            item(2_060_001, "Arrows for Crossbows", ""),
            item(2_060_002, "Nothing", r#", "price": 0.0"#),
            item(2_060_003, "Dearest", r#", "price": 999999, "stats": {"notSale": 0}"#),
            item(2_430_017, "Snail Package", r#", "price": 1, "stats": {"notSale": 1, "timeLimited": 1}"#),
            item(4_031_000, "Maria's Letter", r#", "price": 1, "stats": {"quest": 1}"#),
            item(4_031_001, "Shumi's Sack of Cash", r#", "price": 1000, "stats": {"quest": 0}"#),
            item(2_430_018, "Another Package", r#", "price": 1, "stats": {"notSale": "1"}"#),
        ];
        set(&from.0, &format!("[{}]", items.join(", ")), r#"[{"item_id": 5000000, "name": "Brown Puppy", "category": "Pet", "price": 4900}]"#);
        update(Some(&from.0), &into.0).unwrap();
        let made = Json::parse_bytes(&read(&into.0.join(ITEMS)).unwrap()).unwrap();
        let price = |one: &Json| (one.get("id").and_then(Json::whole).unwrap(), one.get("npc_price").map(|price| price.whole().unwrap()));
        let prices: Vec<_> = made.get("items").and_then(Json::list).unwrap().iter().map(price).collect();
        let none = [2_060_000, 2_060_001, 2_060_002].map(|id| (id, None));
        let expected = [
            &[(1_002_000, Some(300)), (1_002_107, Some(1800))][..],
            &none,
            &[(2_060_003, Some(999_999)), (2_430_017, None), (2_430_018, None), (4_031_000, None), (4_031_001, Some(1000)), (5_000_000, None)],
        ]
        .concat();
        assert_eq!(prices, expected);
        assert!(made.get("about").and_then(|about| about.get("changes")).and_then(Json::text).unwrap().contains(PRICE_WORDS));
    }

    /// The plugin kit reads an item of the table by its line alone (web/plugin-kit/src/items.ts).
    #[test]
    fn each_item_has_a_line_of_its_own_with_its_id_and_its_name_first() {
        let (from, into) = (Temporary::new("test-lines").unwrap(), Temporary::new("test-lines-made").unwrap());
        let items = [item(1_002_000, r#"A \"Hat\", {and} more"#, r#", "price": 300"#), item(2_060_000, "Zelya\u{2019}s Leaf", ""), item(4_000_000, "Two\\nlines", "")];
        set(&from.0, &format!("[{}]", items.join(", ")), "[]");
        update(Some(&from.0), &into.0).unwrap();
        let text = String::from_utf8(read(&into.0.join(ITEMS)).unwrap()).unwrap();
        let list = text.split_once("\"items\": [\n").unwrap().1.strip_suffix("\n ]\n}\n").unwrap();
        let lines: Vec<&str> = list.split(",\n").collect();
        let begins = [
            "  {\"id\": 1002000, \"name\": \"A \\\"Hat\\\", {and} more\", ",
            "  {\"id\": 2060000, \"name\": \"Zelya\u{2019}s Leaf\", ",
            "  {\"id\": 4000000, \"name\": \"Two\\nlines\", ",
        ];
        assert_eq!((lines.len(), list.lines().count()), (3, 3), "{list}");
        assert!(lines.iter().zip(begins).all(|(line, begins)| line.starts_with(begins) && Json::parse(line).is_ok()), "{list}");
    }

    #[test]
    fn a_price_that_is_none_stops_the_update() {
        let (from, into) = (Temporary::new("test-no-price").unwrap(), Temporary::new("test-no-price-made").unwrap());
        for (name, text) in [(ITEMS, "{}"), (MAPS, "{}"), (EQUIPMENT, "{}")] {
            std::fs::write(into.0.join(name), text).unwrap();
        }
        for price in ["-1", "1.5", "1000000", "\"many\"", "\"\"", "\"-1\"", "true"] {
            set(&from.0, &format!("[{}]", item(2_000_000, "Red Potion", &format!(r#", "price": {price}"#))), "[]");
            let why = update(Some(&from.0), &into.0).unwrap_err();
            assert!(why.starts_with("item 2000000 (Red Potion) has price "), "{why}");
            for name in [ITEMS, MAPS, EQUIPMENT] {
                assert_eq!(std::fs::read_to_string(into.0.join(name)).unwrap(), "{}");
            }
        }
    }

    /// A site on this computer that answers this many requests, each with its own path, and `refused` with 404. Gives its address and what was asked for.
    fn site(requests: usize, refused: &'static str) -> (String, std::thread::JoinHandle<Vec<String>>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = format!("http://{}/data/", listener.local_addr().unwrap());
        let answers = std::thread::spawn(move || {
            let mut asked = Vec::new();
            for _ in 0..requests {
                let (mut stream, _) = listener.accept().unwrap();
                let head: Vec<String> = BufReader::new(&stream).lines().map(Result::unwrap).take_while(|line| !line.is_empty()).collect();
                let path = head[0].split(' ').nth(1).unwrap().to_owned();
                let status = if path.ends_with(refused) { "404 Not Found" } else { "200 OK" };
                write!(stream, "HTTP/1.1 {status}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{path}", path.len()).unwrap();
                assert!(head.iter().any(|line| line.eq_ignore_ascii_case("user-agent: LeafPeek tables update")));
                asked.push(path);
            }
            asked
        });
        (address, answers)
    }

    #[test]
    fn every_file_is_fetched_as_the_site_gives_it() {
        let folder = Temporary::new("test-download").unwrap();
        let (address, answers) = site(1 + FILES.len(), "nothing");
        download(&address, "=http", &folder.0).unwrap();
        let names: Vec<&str> = std::iter::once(META).chain(FILES).collect();
        assert_eq!(answers.join().unwrap(), names.iter().map(|name| format!("/data/{name}")).collect::<Vec<_>>());
        for name in names {
            assert_eq!(std::fs::read_to_string(folder.0.join(name)).unwrap(), format!("/data/{name}"));
        }
    }

    #[test]
    fn a_file_that_the_site_refuses_ends_it() {
        let folder = Temporary::new("test-refused").unwrap();
        let (address, answers) = site(2, FILES[0]);
        let why = download(&address, "=http", &folder.0).unwrap_err();
        assert!(why.starts_with("curl could not do it: ") && why.contains("404"), "{why}");
        assert_eq!(answers.join().unwrap().len(), 2);
    }

    #[test]
    fn no_table_changes_when_one_cannot_be_written() {
        let folder = Temporary::new("test-write").unwrap();
        let (first, second) = (folder.0.join("first.json"), folder.0.join("gone/second.json"));
        std::fs::write(&first, "old").unwrap();
        assert!(write(&[(first.clone(), "new".to_owned()), (second, "new".to_owned())]).is_err());
        assert_eq!(std::fs::read_to_string(&first).unwrap(), "old");
        assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 1, "nothing is left beside it");
        std::fs::create_dir(folder.0.join("folder.json")).unwrap(); // a file cannot be moved there
        assert!(write(&[(first.clone(), "new".to_owned()), (folder.0.join("folder.json"), "new".to_owned())]).is_err());
        assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 2, "nothing is left beside them");
        // What was moved stays: the ids of the two then differ, and `check_generation` in `rust/reader/build.rs` refuses to build with them
        assert_eq!(std::fs::read_to_string(&first).unwrap(), "new");
    }

    #[test]
    fn only_https_is_asked() {
        let folder = Temporary::new("test-https").unwrap();
        assert!(SOURCE.starts_with("https://"));
        // Port 9 of this computer: nothing answers there, and curl refuses before it tries
        let why = download("http://127.0.0.1:9/", "=https", &folder.0).unwrap_err();
        assert!(why.contains("rotocol"), "{why}");
    }
}
