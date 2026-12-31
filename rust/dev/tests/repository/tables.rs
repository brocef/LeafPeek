//! The tables of the game's items and maps, as a refresh writes them (docs/game-data.md): whole, with facts alone, and with a name for each item that was seen in
//! the game. In place of the first tests of `test_game_tables.py`.

use reader::tables::items::{self, Category};
use types::Json;

use crate::{read, top};

fn table(name: &str) -> Json {
    Json::parse(&read(&top().join("leafpeek/tables").join(name))).unwrap()
}

fn list<'a>(table: &'a Json, name: &str) -> &'a [Json] {
    table.get(name).and_then(Json::list).unwrap()
}

fn text<'a>(record: &'a Json, name: &str) -> &'a str {
    record.get(name).and_then(Json::text).unwrap()
}

/// How many records of OSMS's files a table must have, by what it says about itself.
fn told(table: &Json) -> i64 {
    let files = table.get("about").and_then(|about| about.get("files")).and_then(Json::object).unwrap();
    let whole = |file: &Json, name: &str| file.get(name).and_then(Json::whole);
    files.iter().map(|(_, file)| whole(file, "records").unwrap() - whole(file, "left_out").unwrap_or(0)).sum()
}

#[test]
fn the_tables_are_whole_and_hold_only_facts() {
    let (items, maps) = (table("items.json"), table("maps.json"));
    for (table, name, facts, may) in [
        (&items, "items", &["id", "name", "category", "sub_category", "cash"][..], &["one_item", "npc_price"][..]),
        (&maps, "maps", &["id", "name", "street", "region", "town"], &[]),
    ] {
        let records = list(table, name);
        assert_eq!(records.len() as i64, told(table), "{name}");
        let mut ids = std::collections::BTreeSet::new();
        for record in records {
            let fields: Vec<&str> = record.object().unwrap().iter().map(|(field, _)| field).collect();
            assert!(facts.iter().all(|fact| fields.contains(fact)) && fields.iter().all(|field| facts.contains(field) || may.contains(field)), "{name}: {fields:?}");
            assert!(ids.insert(record.get("id").and_then(Json::whole).unwrap()), "{name}: an ID stands twice");
            assert_eq!(text(record, "name"), text(record, "name").trim(), "{name}");
        }
    }
    let mut paid = 0;
    for record in list(&items, "items") {
        let kinds = [(1, "Equip"), (2, "Use"), (3, "Setup"), (4, "Etc"), (5, "Cash")];
        let first = record.get("id").and_then(Json::whole).unwrap().to_string().chars().next().and_then(|digit| digit.to_digit(10));
        assert!(!text(record, "name").is_empty() && kinds.contains(&(first.unwrap(), text(record, "category"))), "{}", text(record, "name"));
        // Both stand only where there is something to say: the name belongs to one item alone, and an NPC shop pays for it
        assert!(record.get("one_item").is_none_or(|one| *one == Json::Bool(true)), "{}", text(record, "name"));
        if let Some(price) = record.get("npc_price") {
            assert!(price.whole().is_some_and(|price| price > 0), "{}", text(record, "name"));
            paid += 1;
        }
    }
    assert!(paid > 1_000, "only {paid} items have what an NPC shop pays");
}

/// The plugin kit reads an item by its line, and all of them into objects where the file has another form, which takes each plugin more than 10 MB
/// (docs/game-data.md, "One item on each line").
#[test]
fn each_item_stands_on_a_line_of_its_own() {
    let text = read(&top().join("leafpeek/tables/items.json")).replace("\r\n", "\n");
    let lines: Vec<&str> = text.split_once("\"items\": [\n").unwrap().1.strip_suffix("\n ]\n}\n").unwrap().split('\n').collect();
    let table = table("items.json");
    let records = list(&table, "items");
    assert_eq!(lines.len(), records.len());
    for (n, (line, record)) in lines.iter().zip(records).enumerate() {
        let own = if n + 1 < lines.len() { line.strip_suffix(',').unwrap() } else { line };
        let fields: Vec<&str> = record.object().unwrap().iter().map(|(field, _)| field).collect();
        assert!(own.starts_with("  {\"id\": ") && Json::parse(own).as_ref() == Ok(record) && fields.starts_with(&["id", "name"]), "{line}");
    }
}

/// `tests/items_seen_before.json`: items that were seen in the game, with how its messages shortened their names.
#[test]
fn every_item_seen_in_the_game_is_still_named() {
    let seen = Json::parse(&read(&top().join("tests/items_seen_before.json"))).unwrap();
    let seen = list(&seen, "items");
    assert!(seen.len() >= 110);
    for one in seen {
        let (name, category) = (text(one, "name"), Category::named(text(one, "category")).unwrap());
        let item = items::named(name, Some(category)).unwrap_or_else(|| panic!("{name} has no item"));
        assert_eq!((item.name, item.category), (name, category));
        if let Some(shown) = one.get("shown_as").and_then(Json::text) {
            assert!(items::identify(shown, category).is_some_and(|found| std::ptr::eq(found, item)), "{shown} is not {name}");
        }
    }
    // Names that the owner's play showed to be missing from earlier files of OSMS
    assert_eq!(items::named("Manhole Cover", Some(Category::Equip)).and_then(|item| item.id()), Some(1_092_023));
    for (shown, id) in [("Codex Page", 4_031_154), ("Delicious Snow...", 4_031_253)] {
        assert_eq!(items::identify(shown, Category::Etc).and_then(|item| item.id()), Some(id), "{shown}");
    }
}
