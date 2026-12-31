//! `leafpeek-dev kit-answers`: writes what this version says of the game's items, equipment and maps, for the tests of the plugin kit, which has the same rules
//! once more in TypeScript (`web/plugin-kit/src/items.ts`, `equipment.ts`, `maps.ts`).

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;

use reader::tables::equipment::{self, Equipment, Scroll};
use reader::tables::items::{self, Category, Item};
use reader::tables::{icons, maps, straight};
use types::{Json, Object};

use crate::look_files::{words_of, write_or_check};

pub const HELP: &str = "leafpeek-dev kit-answers [--copy <repository>] [--check]
    Writes what LeafPeek says of the game's items, equipment and maps into web/plugin-kit/test/answers, for the tests of the plugin kit. Run it after a change of
    the tables. With --check it writes nothing, and fails when one of the files is not what it would write.";

const FOLDER: &str = "web/plugin-kit/test/answers";
/// The inventory's tabs, and two that hold every kind of item: one that is not known, and none.
const TABS: [Option<&str>; 8] = [Some("equip"), Some("use"), Some("setup"), Some("etc"), Some("cash"), Some("deco"), Some("another"), None];
/// Names that no item has, or not in this form.
const MADE_UP: [&str; 6] = ["", "No Such Item", "brown skullcap", "Blue Snail Sh...", "constructor", "__proto__"];
/// How many names are asked for beside those that need care.
const OTHERS: usize = 500;

/// Every name to ask for: of each item that looks like another, each that several items share, each with an apostrophe in both its forms, and others from
/// the whole of the table.
fn names() -> BTreeSet<String> {
    let mut found: BTreeSet<String> = MADE_UP.map(str::to_owned).into();
    let mut rest = Vec::new();
    for item in items::table() {
        let alike = TABS.iter().any(|tab| !icons::could_be(item.name, *tab).is_empty());
        if alike || items::several(item.name) || item.key != item.name {
            found.extend([item.name.to_owned(), item.key.to_owned()]);
        } else {
            rest.push(item.name);
        }
    }
    found.extend(rest.iter().step_by((rest.len() / OTHERS).max(1)).map(|&name| name.to_owned()));
    found
}

fn list<T: Into<Json>>(all: impl IntoIterator<Item = T>) -> Json {
    all.into_iter().map(Into::into).collect::<Vec<Json>>().into()
}

fn whole(number: Option<u32>) -> Json {
    number.map_or(Json::Null, |number| i64::from(number).into())
}

fn item(item: &Item) -> Json {
    Object::new()
        .with("name", item.name)
        .with("category", item.category.name())
        .with("ids", list(item.ids.iter().map(|&id| i64::from(id))))
        .with("id", whole(item.id()))
        .with("sub_category", item.sub_category)
        .with("sub_categories", list(item.sub_categories.iter().copied()))
        .with("cash", item.cash)
        .with("one_item", item.one_item)
        .with("npc_price", whole(item.npc_price))
        .into()
}

/// `lists`: every list of names that look alike, once, since many items have the same. An answer has its place there, from 0.
fn of_item(name: &str, lists: &mut Vec<Vec<&'static str>>) -> Json {
    let alone = Category::ALL.into_iter().filter(|&category| items::named(name, Some(category)).is_some());
    let mut alike = Object::new();
    for tab in TABS {
        let names = icons::could_be(name, tab);
        if !names.is_empty() {
            let place = lists.iter().position(|list| *list == names).unwrap_or_else(|| {
                lists.push(names);
                lists.len() - 1
            });
            alike.set(tab.unwrap_or("none"), place as i64);
        }
    }
    Object::new()
        .with("name", name)
        .with("straight", straight(name))
        .with("items", items::all_named(name).map(item).collect::<Vec<_>>())
        .with("named", items::named(name, None).is_some())
        .with("named_in", list(alone.map(Category::name)))
        .with("several", items::several(name))
        .with("npc_price", whole(items::npc_price(name)))
        .with("picture_known", items::picture_known(name))
        .with("look_alikes", alike)
        .with("shared", equipment::shared(name).map_or(Json::Null, |shared| shared.text().into()))
        .into()
}

/// In the order of the table, which a plugin may show.
fn stats(stats: &[(&str, i64)]) -> Json {
    list(stats.iter().map(|&(name, number)| list([Json::from(name), number.into()])))
}

fn piece(piece: &Equipment) -> Json {
    Object::new()
        .with("id", i64::from(piece.id))
        .with("name", piece.name)
        .with("gender", piece.gender.map_or(Json::Null, Into::into))
        .with("kind", i64::from(piece.kind()))
        .with("slots", piece.slots.map_or(Json::Null, Into::into))
        .with("stats", stats(piece.stats))
        .into()
}

fn ids<'a>(pieces: impl Iterator<Item = &'a Equipment>) -> Json {
    list(pieces.map(|piece| i64::from(piece.id)))
}

fn of_equipment(name: &str) -> Json {
    let pieces: Vec<&Equipment> = equipment::of(name, None, None).collect();
    let kinds: BTreeSet<u32> = pieces.iter().map(|piece| piece.kind()).collect();
    let same = pieces.iter().map(|one| ids(pieces.iter().copied().filter(|other| one.same_build(other))));
    Object::new()
        .with("name", name)
        .with("pieces", pieces.iter().map(|one| piece(one)).collect::<Vec<_>>())
        .with("for_women", ids(equipment::of(name, Some("F"), None)))
        .with("for_men", ids(equipment::of(name, Some("M"), None)))
        .with("of_kind", kinds.iter().map(|&kind| (kind.to_string(), ids(equipment::of(name, None, Some(kind))))).collect::<Object>())
        .with("same_build", list(same))
        .into()
}

fn scroll(scroll: &Scroll) -> Json {
    Object::new()
        .with("name", scroll.name)
        .with("kind", i64::from(scroll.kind))
        .with("tier", scroll.tier.map_or(Json::Null, Into::into))
        .with("success", scroll.success)
        .with("destroy", scroll.destroy)
        .with("adds", stats(scroll.adds))
        .into()
}

fn map(map: &maps::Map) -> Json {
    Object::new().with("id", i64::from(map.id)).with("name", map.name).with("street", map.street).with("region", map.region).with("town", map.town).into()
}

/// One line for each answer, so that a change of the tables shows what it changes.
fn lines(name: &str, answers: impl Iterator<Item = Json>) -> String {
    let answers: Vec<String> = answers.map(|answer| format!("  {}", answer.written())).collect();
    format!(" {}: [\n{}\n ]", Json::from(name).written(), answers.join(",\n"))
}

fn file(name: &str, parts: &[String]) -> (PathBuf, String) {
    let about = Json::from("Written by `cargo dev kit-answers`: what the Rust version says of the game's tables. Never edit this by hand.").written();
    (PathBuf::from(FOLDER).join(name), format!("{{\n \"about\": {about},\n{}\n}}\n", parts.join(",\n")))
}

fn made() -> Vec<(PathBuf, String)> {
    let names = names();
    // Every name that several pieces have, and those of the items asked for
    let mut pieces: BTreeMap<&str, usize> = BTreeMap::new();
    equipment::every().iter().for_each(|piece| *pieces.entry(piece.name).or_default() += 1);
    let worn = pieces.iter().filter(|(name, count)| **count > 1 || names.contains(**name)).map(|(name, _)| *name).chain(MADE_UP);
    // Two kinds more than there are, for which there is nothing
    let kinds: BTreeSet<u32> = equipment::every().iter().map(Equipment::kind).chain(equipment::TYPE_KINDS.map(|(_, kind)| kind)).chain([0, 999]).collect();
    let types = equipment::TYPE_KINDS.iter().map(|&(name, _)| name).chain(["", "hat", "Sword"]);
    let titles: BTreeSet<(String, String)> = maps::table()
        .iter()
        .flat_map(|map| [(map.street.to_owned(), map.name.to_owned()), (straight(map.street), straight(map.name))])
        .chain([(String::new(), String::new()), ("Hidden Street".to_owned(), "No Such Map".to_owned())])
        .collect();
    let titled = |(street, name): &(String, String)| {
        Object::new().with("street", street.as_str()).with("name", name.as_str()).with("maps", maps::titled(street, name).map(map).collect::<Vec<_>>()).into()
    };
    let of_kind = |&kind: &u32| Object::new().with("kind", i64::from(kind)).with("scrolls", equipment::scrolls_for(kind).iter().map(scroll).collect::<Vec<_>>()).into();
    let of_type = |name: &str| Object::new().with("type", name).with("kind", whole(equipment::kind_of_type(Some(name)))).into();
    let mut lists = Vec::new();
    let asked = lines("names", names.iter().map(|name| of_item(name, &mut lists)));
    vec![
        file("items.json", &[asked, lines("lists", lists.into_iter().map(list))]),
        file(
            "equipment.json",
            &[
                lines("names", worn.map(of_equipment)),
                lines("kinds", kinds.iter().map(of_kind)),
                lines("types", types.map(of_type)),
                lines("stat_names", equipment::stat_names().iter().map(|&name| name.into())),
            ],
        ),
        file("maps.json", &[lines("titles", titles.iter().map(titled))]),
    ]
}

/// True when everything was written, or with `--check` when nothing has to be.
pub fn run(words: &[String]) -> Result<bool, String> {
    let (top, check) = words_of(words, "kit-answers", HELP)?;
    write_or_check(&top, made(), check, "LeafPeek", "kit-answers")
}
