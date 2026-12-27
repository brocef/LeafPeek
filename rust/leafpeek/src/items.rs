//! `leafpeek items`: the tables of the game's items and maps, where they come from, and what was seen that they lack. Follows `leafpeek/tools/items.py`.

use std::sync::Arc;

use engine::seen::{self, SeenItems};
use python::case_folded;
use reader::tables::{equipment, items, maps, straight};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};

const CREDIT: &str = "Item and map data: OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0. The links lead to its pages.";

/// What the tables say of where they come from, which the build script took from them.
mod made {
    include!(concat!(env!("OUT_DIR"), "/about.rs"));
}

pub fn run(given: &Given, around: &Around) -> Done {
    if let Some(text) = given.text("find").filter(|text| !text.is_empty()) {
        find(text, around);
        return Ok(0);
    }
    summary(around);
    let (shelf, pause, now) = (around.shelf.clone(), around.pause.clone(), around.now.clone());
    let read = move |path: &std::path::Path| {
        shelf.read(path, host::held::TRIES, &*pause).map_err(|problem| match problem {
            host::held::Problem::Other(error) => error,
            host::held::Problem::StillHeld(_, text) => std::io::Error::other(text),
        })
    };
    let errors = around.errors.clone();
    let log = engine::Log::to(move |_, line| errors.line(line));
    let with = seen::Around { files: around.shelf.files.clone(), read: Arc::new(read), now: Arc::new(move || now().iso()), log };
    let seen = SeenItems::new(&around.data_folder(true)?.join("items"), with).map_err(|error| Ended(files::reason(&error)))?;
    let (out, waiting) = (&around.out, seen.waiting());
    let what_to_do = if waiting.is_empty() { "" } else { " (run `leafpeek tables update`; if they stay, the source lacks them)" };
    out.line(format!("\nnot in the tables: {}{what_to_do}", waiting.len()));
    for (shown, category, at) in &waiting {
        out.line(format!("        {category:8} {shown:20} first seen {}", python::start(at, 16).replace('T', " ")));
    }
    let unnamed = seen.unnamed();
    out.line(format!("\npictures without a name: {}", unnamed.len()));
    unnamed.iter().for_each(|path| out.line(format!("        {}", path.display())));
    Ok(0)
}

fn summary(around: &Around) {
    let (out, table) = (&around.out, items::table());
    made::SOURCE.iter().for_each(|line| out.line(line));
    let ids: usize = table.iter().map(|item| item.ids.len()).sum();
    let shared = table.iter().filter(|item| item.id().is_none()).count();
    out.line(format!("Items: {ids} IDs under {} names; {shared} names are shared by several IDs. Maps: {}.", table.len(), maps::table().len()));
    out.line(format!("{}; {} stat names.", made::EQUIPMENT, equipment::stat_names().len()));
    out.line("Bring the tables up to date with `leafpeek tables update`. Look one up with `leafpeek items --find <text>`.");
}

fn find(text: &str, around: &Around) {
    let (out, wanted) = (&around.out, case_folded(&straight(text)));
    let has = |name: &str| case_folded(&straight(name)).contains(&wanted);
    let mut found: Vec<_> = items::table().iter().filter(|item| has(item.name)).collect();
    found.sort_by_key(|item| (item.name, item.category.name()));
    out.line(format!("items: {}", found.len()));
    for item in &found {
        let ids: Vec<String> = item.ids.iter().map(ToString::to_string).collect();
        let links: Vec<String> = item.ids.iter().map(|id| items::osms_url(*id).unwrap_or_default()).collect();
        out.line(format!("  {:18} {:6} {:20} {}  {}", ids.join(", "), item.category.name(), item.sub_category, item.name, links.join("  ")));
    }
    let mut places: Vec<_> = maps::table().iter().filter(|map| has(map.name) || has(map.street)).collect();
    places.sort_by_key(|map| map.id);
    out.line(format!("maps: {}", places.len()));
    for map in &places {
        let town = if map.town { ", town" } else { "" };
        out.line(format!("  {:>10} {} / {} ({}{town})  {}", map.id, map.street, map.name, map.region, maps::osms_url(map.id).unwrap_or_default()));
    }
    if !(found.is_empty() && places.is_empty()) {
        out.line(CREDIT);
    }
}
