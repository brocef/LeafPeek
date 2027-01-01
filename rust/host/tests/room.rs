//! Who may use how much of the room in a player's browser: `tests/room.json`, which the page's worker is held to as well (`web/library/test/reader/room.test.ts`).
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::path::Path;
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_host::plugins::room::{ALL, FROM_FILES, Most, Room, Row};
use types::Json;

const TOP: &str = "/data";

fn cases() -> Json {
    Json::parse(include_str!("../../../tests/room.json")).unwrap()
}

fn most(of: &Json) -> Most {
    let number = |name| of.get(name).and_then(Json::whole).unwrap() as u64;
    Most { bytes: number("bytes"), files: number("files") }
}

const ROWS: [(&str, Row); 4] = [("from files", Row::FromFiles), ("databases", Row::Databases), ("pictures", Row::Pictures), ("small", Row::Small)];

/// A folder with files of these sizes.
fn folder(files: &Json) -> (Arc<Memory>, Room) {
    let memory = Arc::new(Memory::new(|| 0.0));
    for (path, given) in files.object().unwrap().iter() {
        let [count, size] = [0, 1].map(|at| given.list().unwrap()[at].whole().unwrap() as usize);
        for number in 0..count {
            let path = Path::new(TOP).join(path.replace('#', &number.to_string()));
            memory.make_folders(path.parent().unwrap()).unwrap();
            memory.write(&path, &vec![0; size]).unwrap();
        }
    }
    let room = Room::new(memory.clone(), Path::new(TOP));
    (memory, room)
}

#[test]
fn the_rows_have_the_numbers_of_the_table_and_each_file_its_row() {
    let cases = cases();
    let rows = cases.get("rows").unwrap();
    for (name, row) in ROWS {
        assert_eq!(row.most(), most(rows.get(name).unwrap()), "{name}");
    }
    assert_eq!([FROM_FILES, ALL], ["all_from_files", "all"].map(|name| most(cases.get(name).unwrap())));
    for one in cases.get("belongs").and_then(Json::list).unwrap() {
        let [path, row] = one.list().unwrap() else { panic!("{one:?}") };
        let expected = row.text().map(|name| ROWS.iter().find(|(its, _)| *its == name).unwrap().1);
        assert_eq!(Row::of(path.text().unwrap()), expected, "{path:?}");
    }
}

#[test]
fn a_write_has_room_as_the_table_says() {
    for case in cases().get("folders").and_then(Json::list).unwrap() {
        let what = case.get("what").and_then(Json::text).unwrap();
        let (_, room) = folder(case.get("files").unwrap());
        if let Some(held) = case.get("held").and_then(Json::object) {
            room.hold_back(&held.iter().map(|(path, kept)| Json::from(vec![Json::from(path), kept.clone()])).collect::<Vec<_>>());
        }
        for write in case.get("writes").and_then(Json::list).unwrap() {
            let [path, size, fits, ..] = write.list().unwrap() else { panic!("{write:?}") };
            let path = path.text().unwrap();
            assert_eq!(Json::Bool(room.has(&Path::new(TOP).join(path), size.whole().unwrap() as u64)), *fits, "{what}: {path} with {size:?}");
        }
    }
}

#[test]
fn what_is_left_for_a_plugin_is_the_least_of_what_its_row_and_all_from_files_leave() {
    let left = |files: &str, of: &str| folder(&Json::parse(files).unwrap()).1.left(&Path::new(TOP).join(of));
    assert_eq!(left("{}", "loaded/one/data"), 50_000_000);
    assert_eq!(left("{}", "plugin-data/one"), 220_000_000);
    assert_eq!(left(r#"{"loaded/two/data/a": [1, 49999000]}"#, "loaded/one/data"), 1000);
    assert_eq!(left(r#"{"plugin-data/m/a.sqlite3": [1, 179999000], "logs/a.log": [1, 5000000]}"#, "loaded/one/data"), 1000);
    assert_eq!(left(r#"{"plugin-data/m/a.sqlite3": [1, 199000000]}"#, "loaded/one/data"), 0);
    assert_eq!(left(r#"{"plugin-data/m/a.sqlite3": [1, 199000000]}"#, "plugin-data/one"), 21_000_000);
    // What plugins from files have takes nothing from LeafPeek's own, until everything together is at its end
    assert_eq!(left(r#"{"plugin-data/m/a.sqlite3": [1, 180000000], "loaded/one/data/a": [1, 50000000]}"#, "plugin-data/one"), 40_000_000);
    assert_eq!(left(r#"{"plugin-data/m/a.sqlite3": [1, 170000000], "loaded/one/data/a": [1, 90000000]}"#, "plugin-data/one"), 10_000_000);
}

/// What the last save held back of a plugin's files would have to be saved with the next write there.
#[test]
fn a_plugin_from_a_file_that_is_held_back_gets_no_more_room_for_it() {
    let (_, room) = folder(&Json::parse(r#"{"loaded/one/data/a": [1, 40000000], "loaded/one/data/b": [1, 9000000]}"#).unwrap());
    let path = Path::new(TOP).join("loaded/one/data/c");
    room.hold_back(&[Json::parse(r#"["loaded/one/data/a", 1000]"#).unwrap(), Json::parse(r#"["loaded/one/data/b", null]"#).unwrap()]);
    assert!(room.has(&path, 1_000_000) && !room.has(&path, 1_000_001));
    room.hold_back(&[]);
    assert!(room.has(&path, 1_000_000) && !room.has(&path, 1_000_001));
}

/// How large a file may become and whether it has room are the same question, asked in two ways.
#[test]
fn how_large_a_file_may_become_is_the_last_size_for_which_there_is_room() {
    for case in cases().get("folders").and_then(Json::list).unwrap() {
        let (memory, room) = folder(case.get("files").unwrap());
        if let Some(held) = case.get("held").and_then(Json::object) {
            room.hold_back(&held.iter().map(|(path, kept)| Json::from(vec![Json::from(path), kept.clone()])).collect::<Vec<_>>());
        }
        let found = memory.walk(Path::new(TOP));
        for write in case.get("writes").and_then(Json::list).unwrap() {
            let path = Path::new(TOP).join(write.list().unwrap()[0].text().unwrap());
            let most = room.most_of(&path, &found);
            assert!(!room.has(&path, most + 1), "{path:?} {most}");
            assert!(most == 0 || room.has(&path, most), "{path:?} {most}");
        }
    }
}

#[test]
fn only_databases_of_leafpeek_s_own_go_by_their_row_alone() {
    let (_, room) = folder(&Json::parse("{}").unwrap());
    let alone = |path: &str| room.goes_by_its_row(&Path::new(TOP).join(path));
    assert!(alone("plugin-data/one/scans.sqlite3") && alone("plugin-data/one/scans-damaged.sqlite3") && alone("plugin-data/one/scans.sqlite3-journal"));
    assert!(!alone("loaded/one/data/scans.sqlite3") && !alone("plugin-data/one/scans.json") && !alone("plugin-data/one/scans.sqlite3-old"));
    assert!(!room.goes_by_its_row(Path::new("/elsewhere/scans.sqlite3")));
}
