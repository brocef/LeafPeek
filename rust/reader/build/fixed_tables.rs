//! The part of the build script for the maps, the equipment and the items' icons: it turns `maps.json`, `equipment.json` and `shared-icons.json`,
//! which lie beside the Python code, into Rust tables.

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::error::Error;
use std::fmt::{self, Write as _};
use std::fs;
use std::path::Path;

use serde::Deserialize;
use serde::de::{DeserializeOwned, Deserializer, MapAccess, Visitor};

type Made<T> = Result<T, Box<dyn Error>>;

/// Names with their numbers in the order of the file, which the lists that are shown to a player follow.
struct Numbers(Vec<(String, i64)>);

impl<'de> Deserialize<'de> for Numbers {
    fn deserialize<D: Deserializer<'de>>(from: D) -> Result<Self, D::Error> {
        struct InOrder;
        impl<'de> Visitor<'de> for InOrder {
            type Value = Numbers;

            fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                f.write_str("names with whole numbers")
            }

            fn visit_map<M: MapAccess<'de>>(self, mut map: M) -> Result<Numbers, M::Error> {
                let mut found = Vec::new();
                while let Some(entry) = map.next_entry()? {
                    found.push(entry);
                }
                Ok(Numbers(found))
            }
        }
        from.deserialize_map(InOrder)
    }
}

#[derive(Deserialize)]
struct Maps {
    maps: Vec<Map>,
}

#[derive(Deserialize)]
struct Map {
    id: u32,
    name: String,
    street: String,
    region: String,
    town: bool,
}

#[derive(Deserialize)]
struct Equipments {
    equipment: Vec<Piece>,
    scrolls: Vec<Scroll>,
}

#[derive(Deserialize)]
struct Piece {
    id: u32,
    name: String,
    gender: Option<String>,
    slots: Option<i64>,
    stats: Numbers,
}

#[derive(Deserialize)]
struct Scroll {
    id: u32,
    name: String,
    kind: u32,
    tier: Option<String>,
    success: f64,
    destroy: f64,
    adds: Numbers,
}

#[derive(Deserialize)]
struct Icons {
    names: BTreeMap<String, BTreeSet<u32>>,
    pictures: Vec<BTreeSet<u32>>,
}

/// Writes `maps.rs`, `equipment.rs` and `icons.rs`. That the tables come from one run of `leafpeek tables update` is checked before.
pub fn write(tables: &Path, out: &Path) -> Made<()> {
    fs::write(out.join("maps.rs"), maps(&read::<Maps>(&tables.join("maps.json"))?.maps)?)?;
    fs::write(out.join("equipment.rs"), equipment(&read(&tables.join("equipment.json"))?)?)?;
    fs::write(out.join("icons.rs"), icons(&read(&tables.join("shared-icons.json"))?)?)?;
    Ok(())
}

fn read<T: DeserializeOwned>(path: &Path) -> Made<T> {
    println!("cargo::rerun-if-changed={}", path.display());
    serde_json::from_str(&fs::read_to_string(path)?).map_err(|error| format!("{}: {error}", path.display()).into())
}

/// Fails when two records have one ID, since a look-up by ID could then give either.
fn each_once(ids: impl Iterator<Item = u32>) -> Made<()> {
    let mut seen = BTreeSet::new();
    for id in ids {
        if !seen.insert(id) {
            return Err(format!("the ID {id} is there twice").into());
        }
    }
    Ok(())
}

fn maps(table: &[Map]) -> Made<String> {
    each_once(table.iter().map(|map| map.id))?;
    let mut text = String::from("pub static MAPS: &[Map] = &[\n");
    for Map { id, name, street, region, town } in table {
        writeln!(text, "    Map {{ id: {id}, name: {name:?}, street: {street:?}, region: {region:?}, town: {town} }},")?;
    }
    let mut by_id: Vec<_> = table.iter().enumerate().map(|(place, map)| (map.id, place)).collect();
    by_id.sort_unstable();
    let mut by_title: Vec<_> = table.iter().enumerate().map(|(place, map)| (super::straight(&map.street), super::straight(&map.name), place)).collect();
    by_title.sort(); // maps of one title in the order of the table
    writeln!(text, "];\n/// Each ID with its map's place in `MAPS`, sorted by ID.\npub static BY_ID: &[(u32, u16)] = &{by_id:?};")?;
    writeln!(
        text,
        "/// The street and the name of each map with straight apostrophes, and its place in `MAPS`, sorted.\npub static BY_TITLE: &[(&str, &str, u16)] = &{by_title:?};"
    )?;
    Ok(text)
}

fn equipment(table: &Equipments) -> Made<String> {
    each_once(table.equipment.iter().map(|piece| piece.id))?;
    each_once(table.scrolls.iter().map(|scroll| scroll.id))?;
    // One name after the other, in the order in which they first appear, as Python's `every` gives them
    let mut groups: Vec<(&str, Vec<&Piece>)> = Vec::new();
    let mut places: HashMap<&str, usize> = HashMap::new();
    for piece in &table.equipment {
        let place = *places.entry(&piece.name).or_insert(groups.len());
        match groups.get_mut(place) {
            Some((_, pieces)) => pieces.push(piece),
            None => groups.push((&piece.name, vec![piece])),
        }
    }
    let mut text = String::from("pub static EQUIPMENT: &[Equipment] = &[\n");
    let (mut by_id, mut by_name, mut first) = (Vec::new(), Vec::new(), 0);
    for (name, pieces) in &groups {
        by_name.push((*name, first, first + pieces.len()));
        for Piece { id, name, gender, slots, stats } in pieces {
            writeln!(text, "    Equipment {{ id: {id}, name: {name:?}, gender: {gender:?}, slots: {slots:?}, stats: &{:?} }},", stats.0)?;
            by_id.push((*id, by_id.len()));
        }
        first += pieces.len();
    }
    by_id.sort_unstable();
    writeln!(text, "];\n/// Each ID with its place in `EQUIPMENT`, sorted by ID.\npub static BY_ID: &[(u32, u16)] = &{by_id:?};")?;
    writeln!(text, "/// Each name with the first place in `EQUIPMENT` that has it and the one after the last, in the order of the table.")?;
    writeln!(text, "pub static BY_NAME: &[(&str, u16, u16)] = &{by_name:?};")?;

    // Two scrolls of one name have the same effect (`leafpeek tables update` checks it): one of them for prices, the first
    let mut kinds: BTreeMap<u32, Vec<&Scroll>> = BTreeMap::new();
    for scroll in &table.scrolls {
        let of_kind = kinds.entry(scroll.kind).or_default();
        if !of_kind.iter().any(|other| other.name == scroll.name) {
            of_kind.push(scroll);
        }
    }
    text.push_str("/// The scrolls for each kind of equipment, sorted by kind, one for each name.\npub static SCROLLS: &[(u32, &[Scroll])] = &[\n");
    for (kind, scrolls) in &kinds {
        writeln!(text, "    ({kind}, &[")?;
        for Scroll { name, kind, tier, success, destroy, adds, .. } in scrolls {
            writeln!(text, "        Scroll {{ name: {name:?}, kind: {kind}, tier: {tier:?}, success: {success:?}, destroy: {destroy:?}, adds: &{:?} }},", adds.0)?;
        }
        text.push_str("    ]),\n");
    }
    text.push_str("];\n/// What each scroll does, sorted by ID, and what it adds sorted by name.\npub static EFFECTS: &[(u32, Effect)] = &[\n");
    let mut scrolls: Vec<&Scroll> = table.scrolls.iter().collect();
    scrolls.sort_unstable_by_key(|scroll| scroll.id);
    for Scroll { id, kind, success, destroy, adds, .. } in scrolls {
        let adds: BTreeSet<_> = adds.0.iter().collect();
        writeln!(text, "    ({id}, Effect {{ kind: {kind}, success: {success:?}, destroy: {destroy:?}, adds: &{:?} }}),", Vec::from_iter(adds))?;
    }
    let numbers = table.equipment.iter().map(|piece| &piece.stats).chain(table.scrolls.iter().map(|scroll| &scroll.adds));
    let stats: BTreeSet<&str> = numbers.flat_map(|numbers| numbers.0.iter().map(|(name, _)| name.as_str())).collect();
    writeln!(text, "];\n/// Every name of a stat, sorted.\npub static STAT_NAMES: &[&str] = &{:?};", Vec::from_iter(stats))?;
    Ok(text)
}

fn icons(table: &Icons) -> Made<String> {
    let names: BTreeMap<String, Vec<u32>> = table.names.iter().map(|(name, ids)| (super::straight(name), ids.iter().copied().collect())).collect();
    if names.len() != table.names.len() {
        return Err("two names of shared-icons.json become the same with a straight apostrophe".into());
    }
    each_once(table.pictures.iter().flatten().copied())?;
    let mut text =
        String::from("/// The names whose IDs all have one picture, with straight apostrophes and sorted, each with its IDs, sorted.\npub static SHARED: &[(&str, &[u32])] = &[\n");
    for (name, ids) in names {
        writeln!(text, "    ({name:?}, &{ids:?}),")?;
    }
    text.push_str("];\n/// The IDs of the items of each picture that items of different names have, sorted.\npub static GROUPS: &[&[u32]] = &[\n");
    for ids in &table.pictures {
        writeln!(text, "    &{:?},", ids.iter().collect::<Vec<_>>())?;
    }
    let mut group_of: Vec<_> = table.pictures.iter().enumerate().flat_map(|(place, ids)| ids.iter().map(move |id| (*id, place))).collect();
    group_of.sort_unstable();
    writeln!(text, "];\n/// Each of these IDs with its picture's place in `GROUPS`, sorted by ID.\npub static GROUP_OF: &[(u32, u16)] = &{group_of:?};")?;
    Ok(text)
}
