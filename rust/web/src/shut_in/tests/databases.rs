//! The database of a plugin that a page shuts in: how its changes come over in pieces, and what is there whenever something ends in between. The test plays the kit.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use super::*;

const PART: usize = 4096;
pub const DB: &str = "scans.sqlite3";

/// A database of so many pages as far as the reader looks into it: the first line, the size of a page and the number of pages. All else is `fill`.
pub fn database(pages: usize, fill: u8) -> Vec<u8> {
    let mut bytes = vec![fill; pages * PART];
    bytes[..16].copy_from_slice(b"SQLite format 3\0");
    bytes[16..18].copy_from_slice(&(PART as u16).to_be_bytes());
    bytes[28..32].copy_from_slice(&(pages as u32).to_be_bytes());
    bytes
}

/// One hand-over, as the kit writes it into the text before each piece.
#[derive(Clone)]
struct Hands<'a> {
    name: &'a str,
    number: i64,
    version: Option<i64>,
    size: usize,
    /// How many parts it has in all.
    parts: usize,
}

impl Hands<'_> {
    fn text(&self, before: usize, bytes: usize) -> String {
        let text = Object::new().with("type", "file").with("does", "change").with("name", self.name).with("number", self.number);
        let text = text.with("version", self.version.map_or(Json::Null, Json::from)).with("size", self.size as i64);
        Json::from(text.with("parts", self.parts as i64).with("before", before as i64).with("bytes", bytes as i64)).written()
    }
}

/// These parts of a file: how many, their numbers, and then their bytes.
pub fn piece(new: &[u8], numbers: &[usize]) -> Vec<u8> {
    let number = |number: &usize| (*number as u32).to_le_bytes();
    let parts = numbers.iter().flat_map(|part| new.get(part * PART..new.len().min((part + 1) * PART)).unwrap_or_default().to_vec());
    number(&numbers.len()).into_iter().chain(numbers.iter().flat_map(number)).chain(parts).collect()
}

pub fn whole(of: &Json, name: &str) -> Option<i64> {
    of.get(name).and_then(Json::whole)
}

fn why(told: &Json) -> &str {
    told.get("refused").and_then(Json::text).unwrap_or_default()
}

pub fn path(of: &str, name: &str) -> std::path::PathBuf {
    Path::new("/leafpeek-data").join(of).join(name)
}

impl Played {
    fn hands(&self, channel: i64, hands: &Hands, before: usize, new: &[u8], numbers: &[usize]) -> Json {
        let bytes = piece(new, numbers);
        self.wants(channel, &hands.text(before, bytes.len()), &bytes).0
    }

    /// All in one piece.
    fn changes(&self, channel: i64, number: i64, version: Option<i64>, new: &[u8], numbers: &[usize]) -> Json {
        self.hands(channel, &Hands { name: DB, number, version, size: new.len(), parts: numbers.len() }, 0, new, numbers)
    }

    /// The same where it has to be taken: the version afterwards.
    pub fn changed(&self, channel: i64, number: i64, version: Option<i64>, new: &[u8], numbers: &[usize]) -> i64 {
        let told = self.changes(channel, number, version, new, numbers);
        whole(&told, "version").unwrap_or_else(|| panic!("{}", told.written()))
    }

    pub fn stands(&self, channel: i64, name: &str, wants: Option<i64>) -> Json {
        let mut asks = Object::new().with("type", "file").with("does", "stands").with("name", name);
        if let Some(wants) = wants {
            asks.set("wants", wants);
        }
        self.wants(channel, &Json::from(asks).written(), b"").0
    }

    /// Number and version of the last hand-over that the reader took.
    fn last_taken(&self, channel: i64) -> Option<(i64, i64)> {
        let told = self.stands(channel, DB, None);
        let taken = told.get("taken")?;
        Some((whole(taken, "number")?, whole(taken, "version")?))
    }

    fn kept_of(&self, of: &str) -> Option<Vec<u8>> {
        self.files.read(&path(of, DB)).ok()
    }

    fn run(&self, channel: i64) -> Arc<Shut> {
        locked(&self.page.borrow().shut_in.as_ref().unwrap().runs).get(&channel).cloned().unwrap()
    }

    /// Bytes that are kept of a hand-over that is not finished.
    fn gathered(&self, channel: i64) -> usize {
        self.run(channel).files.gathered()
    }

    fn has_no_room(&self, name: &str) -> bool {
        self.step();
        self.time_is_over();
        self.entry(name).get("no_room").is_some()
    }
}

pub fn all(pages: usize) -> Vec<usize> {
    (0..pages).collect()
}

#[test]
fn a_database_is_made_changed_and_read_with_its_version() {
    let played = running(&["one"]);
    let (told, bytes) = played.wants(1, &wanted("read", DB, None), b"");
    assert_eq!((told.get("there"), whole(&told, "version"), whole(&told, "may_become"), bytes), (Some(&Json::Bool(false)), None, Some(5_000_000), None));
    let first = database(3, 1);
    let made = played.changed(1, 1, None, &first, &all(3));
    assert!(played.kept_of(ITS).unwrap() == first);
    let mut second = database(4, 1);
    second[PART + 7] = 9;
    let told = played.changes(1, 2, Some(made), &second, &[0, 1, 3]);
    assert!(whole(&told, "version").unwrap() > made && whole(&told, "may_become") == Some(5_000_000), "{}", told.written());
    let (read, bytes) = played.wants(1, &wanted("read", DB, None), b"");
    assert!(bytes.unwrap() == second);
    assert_eq!((whole(&read, "version"), whole(&read, "may_become")), (whole(&told, "version"), Some(5_000_000)));
    assert_eq!(played.files.changed_since(&path(ITS, DB), made as u64).unwrap().parts, [0, 1, 3], "only these are saved");
}

#[test]
fn an_end_between_two_pieces_leaves_the_old_file_and_nothing_of_the_new_one() {
    let played = running(&["one", "two"]);
    let (old, new) = (database(5, 1), database(5, 2));
    let version = played.changed(1, 1, None, &old, &all(5));
    let hands = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 5 };
    let was = played.files.state(Path::new("/leafpeek-data/loaded"));
    for (before, numbers) in [(0, &[0, 1][..]), (2, &[2, 3])] {
        assert_eq!(why(&played.hands(1, &hands, before, &new, numbers)), "");
        assert!(played.kept_of(ITS).unwrap() == old && played.files.state(Path::new("/leafpeek-data/loaded")) == was);
        assert!(played.gathered(1) >= 5 * PART);
    }
    assert_eq!(played.last_taken(1), Some((1, version)));
    let run = played.run(1);
    played.gone(1, "ended", "made up", &[]);
    assert_eq!(run.files.gathered(), 0, "also while somebody still holds the run");
    assert!(played.kept_of(ITS).unwrap() == old);

    // And after the last piece it is the new one
    let new = database(2, 3);
    played.changed(2, 1, None, &new, &all(2));
    played.gone(2, "ended", "made up", &[]);
    assert!(played.kept_of("loaded/two/data").unwrap() == new);
}

#[test]
fn a_hand_over_rests_on_the_version_from_its_first_piece_to_its_last() {
    let played = running(&["one"]);
    let (old, new) = (database(4, 1), database(4, 2));
    for other in [Some(0), Some(1), Some(i64::MAX)] {
        assert_eq!(why(&played.changes(1, 1, other, &old, &all(4))), "another version");
    }
    let version = played.changed(1, 1, None, &old, &all(4));
    for other in [None, Some(0), Some(version - 1), Some(version + 1)] {
        assert_eq!(why(&played.changes(1, 2, other, &new, &all(4))), "another version", "{other:?}");
        assert_eq!(played.gathered(1), 0);
    }
    // Somebody else changes it, and somebody takes it away, between two pieces
    let somebody = database(4, 7);
    let hands = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 4 };
    assert_eq!(why(&played.hands(1, &hands, 0, &new, &[0, 1])), "");
    played.files.write(&path(ITS, DB), &somebody).unwrap();
    assert_eq!(why(&played.hands(1, &hands, 2, &new, &[2, 3])), "another version");
    assert!(played.kept_of(ITS).unwrap() == somebody);
    let now = whole(&played.stands(1, DB, None), "version");
    let hands = Hands { version: now, number: 3, ..hands };
    assert_eq!(why(&played.hands(1, &hands, 0, &new, &[0, 1])), "");
    played.files.remove(&path(ITS, DB)).unwrap();
    assert_eq!(why(&played.hands(1, &hands, 2, &new, &[2, 3])), "another version");
    assert_eq!((played.kept_of(ITS), played.gathered(1)), (None, 0));
}

#[test]
fn two_plugins_hand_over_in_turns_and_neither_gets_the_other_s() {
    let played = running(&["one", "two"]);
    let (one, two) = (database(4, 1), database(4, 2));
    let hands = Hands { name: DB, number: 1, version: None, size: one.len(), parts: 4 };
    for (before, numbers) in [(0, [0, 1]), (2, [2, 3])] {
        for (channel, new) in [(1, &one), (2, &two)] {
            assert_eq!(why(&played.hands(channel, &hands, before, new, &numbers)), "");
        }
    }
    assert!(played.kept_of(ITS).unwrap() == one && played.kept_of("loaded/two/data").unwrap() == two);
}

/// Other things that a plugin wants of its files can come between two pieces.
#[test]
fn a_small_file_between_two_pieces_disturbs_nothing() {
    let played = running(&["one"]);
    let new = database(4, 1);
    let hands = Hands { name: DB, number: 1, version: None, size: new.len(), parts: 4 };
    played.hands(1, &hands, 0, &new, &[0, 1]);
    assert_eq!(played.refuses_of(1, "write", "a.json", 10), "");
    assert_eq!(whole(&played.stands(1, DB, None), "version"), None);
    played.hands(1, &hands, 2, &new, &[2, 3]);
    assert!(played.kept_of(ITS).unwrap() == new);
}

#[test]
fn with_room_for_one_the_second_is_refused_at_its_first_piece_or_when_the_room_went_in_between_at_its_last() {
    // Two strangers' databases beside a store that leaves 60 KB for both
    for late in [false, true] {
        let played = running(&["one", "two"]);
        let (old, new) = (database(2, 1), database(12, 2));
        let versions = [1, 2].map(|channel| played.changed(channel, 1, None, &old, &all(2)));
        fills(&played, 180_000_000 - 60_000);
        let hands = versions.map(|version| Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 12 });
        let begins = |channel: usize| played.hands(channel as i64, &hands[channel - 1], 0, &new, &[0, 1]);
        let ends = |channel: usize| played.hands(channel as i64, &hands[channel - 1], 2, &new, &(2..12).collect::<Vec<_>>());
        if late {
            assert_eq!([why(&begins(1)), why(&begins(2))], ["", ""]);
            assert_eq!([why(&ends(1)), why(&ends(2))], ["", "no room"]);
        } else {
            assert_eq!([why(&begins(1)), why(&ends(1))], ["", ""]);
            assert_eq!(why(&begins(2)), "no room");
        }
        assert_eq!(played.gathered(2), 0);
        assert!(played.kept_of(ITS).unwrap() == new && played.kept_of("loaded/two/data").unwrap() == old);
        assert_eq!(played.last_taken(2), Some((1, versions[1])));
        assert!(!played.has_no_room("one") && played.has_no_room("two"), "its page says so");
        // Room comes, and the same changes go with the next number
        played.files.write(Path::new(STORE), &[0; 10]).unwrap();
        assert!(!played.has_no_room("two"));
        played.changed(2, 3, Some(versions[1]), &new, &all(12));
        assert!(played.kept_of("loaded/two/data").unwrap() == new);
    }
}

/// The answer was lost. What the kit then finds out tells the three cases apart.
#[test]
fn after_a_lost_answer_the_kit_can_tell_what_became_of_its_hand_over() {
    let played = running(&["one"]);
    let old = database(3, 1);
    assert_eq!(played.stands(1, DB, None).written(), r#"{"size": 0, "may_become": 5000000}"#);
    let rests_on = played.changed(1, 1, None, &old, &all(3));
    let stands = |played: &Played| {
        let told = played.stands(1, DB, None);
        (whole(&told, "version"), told.get("taken").map(|taken| (whole(taken, "number").unwrap(), whole(taken, "version").unwrap())))
    };
    // It was taken: its number, and the version is the one after it
    let after = played.changed(1, 2, Some(rests_on), &database(3, 2), &all(3));
    assert_eq!(stands(&played), (Some(after), Some((2, after))));
    // It was not taken: an earlier number, and the version on which it rested
    let wrong = vec![0; 3 * PART];
    assert_eq!(why(&played.changes(1, 3, Some(after), &wrong, &all(3))), "failed");
    assert_eq!(stands(&played), (Some(after), Some((2, after))));
    // Somebody else changed the file: another version than both
    let last = played.changed(1, 4, Some(after), &database(3, 3), &all(3));
    played.files.write(&path(ITS, DB), &database(3, 4)).unwrap();
    let (version, taken) = stands(&played);
    assert!(version.unwrap() > last && taken == Some((4, last)));
    played.files.remove(&path(ITS, DB)).unwrap();
    assert_eq!(stands(&played), (None, Some((4, last))));
    // The same bytes once more are taken, though the file keeps its version
    let again = played.changed(1, 5, None, &old, &all(3));
    assert_eq!(played.changed(1, 6, Some(again), &old, &[1]), again);
    assert_eq!(stands(&played), (Some(again), Some((6, again))));
}

#[test]
fn a_plugin_learns_only_of_its_own_database() {
    let played = running(&["one", "two"]);
    played.changed(1, 1, None, &database(3, 1), &all(3));
    assert_eq!(played.stands(2, DB, None).written(), r#"{"size": 0, "may_become": 5000000}"#);
    for (name, refused) in [
        ("../../one/data/scans.sqlite3", "no name"),
        ("/leafpeek-data/loaded/one/data/scans.sqlite3", "no name"),
        ("con.sqlite3", "name of Windows"),
        ("scans.json", "no database"),
        ("scans.sqlite3-journal", "no database"),
    ] {
        assert_eq!(why(&played.stands(2, name, None)), refused, "{name}");
        let hands = Hands { name, number: 1, version: None, size: PART, parts: 1 };
        assert_eq!(why(&played.hands(2, &hands, 0, &database(1, 1), &[0])), refused, "{name}");
        assert_eq!(why(&played.wants(2, &wanted("gave_up", name, None), b"").0), refused, "{name}");
    }
    let more = r#"{"type":"file","does":"stands","name":"scans.sqlite3","plugin":"one","channel":1,"folder":"/leafpeek-data/loaded/one/data"}"#;
    assert_eq!(whole(&played.wants(2, more, b"").0, "version"), None);
}

#[test]
fn what_cannot_be_is_refused_with_the_first_piece_before_anything_gathers() {
    let played = running(&["one"]);
    let version = played.changed(1, 1, None, &database(4, 1), &all(4));
    let new = database(8, 2);
    let right = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 8 };
    for (hands, refused) in [
        (Hands { size: 5_000_001, parts: 2, ..right.clone() }, "no room"),
        (Hands { size: 1 << 40, parts: 2, ..right.clone() }, "no room"),
        (Hands { parts: 9, ..right.clone() }, "failed"),
        (Hands { parts: 1 << 40, ..right.clone() }, "failed"),
        (Hands { parts: 0, ..right.clone() }, "failed"),
        (Hands { size: 0, parts: 1, ..right.clone() }, "failed"),
        (Hands { number: 1, ..right.clone() }, "failed"),
        (Hands { number: 0, ..right.clone() }, "failed"),
        (Hands { number: -1, ..right.clone() }, "failed"),
    ] {
        let text = hands.text(0, piece(&new, &[0, 1]).len());
        let asked = played.told(&played.call(vec!["room_asked".into(), 1.into(), text.as_str().into()]));
        let asked = Json::parse(asked.plugins[0].get("text").and_then(Json::text).unwrap()).unwrap();
        assert_eq!([why(&asked), why(&played.hands(1, &hands, 0, &new, &[0, 1]))], [refused; 2], "{text}");
        assert_eq!(played.gathered(1), 0, "{text}");
    }
    assert!(played.kept_of(ITS).unwrap() == database(4, 1));
}

/// Such names go by their row alone, so a small file with one would get around the plugin's 5 MB and 200 files.
#[test]
fn no_file_of_leafpeek_s_own_plugin_is_written_beside_a_database() {
    let played = running_with(&["own"], 1);
    assert_eq!(played.refuses_of(1, "write", "a.json", 1), "");
    for ending in ["journal", "wal", "shm"] {
        let name = format!("scans.sqlite3-{ending}");
        for does in ["write", "append"] {
            assert_eq!(played.refuses_of(1, does, &name, 1), "a database", "{does} {name}");
        }
        let moves = Object::new().with("type", "file").with("does", "move").with("name", "a.json").with("to", name.as_str());
        assert_eq!(why(&played.wants(1, &Json::from(moves).written(), b"").0), "a database", "{name}");
        let asked = played.call(vec!["room_asked".into(), 1.into(), wanted("write", &name, Some(1)).into()]);
        assert!(asked.contains("a database"), "{asked}");
        assert!(played.files.read(&path("plugin-data/own", &name)).is_err());
    }
}

/// The room is looked at under the lock under which the parts go in. Here another file comes right before it.
#[test]
fn room_that_goes_at_the_last_moment_is_seen() {
    let files = Arc::<std::sync::OnceLock<Arc<Memory>>>::default();
    let comes = Arc::new(Mutex::new(false));
    let (its, due) = (files.clone(), comes.clone());
    let held = Arc::new(Memory::new(move || {
        if std::mem::take(&mut *locked(&due)) {
            its.get().unwrap().write(Path::new(STORE), &vec![0; 180_000_000 - 20_000]).unwrap();
        }
        0.0
    }));
    assert!(files.set(held.clone()).is_ok());
    let played = Played::among(held, NAMES_OF_OTHERS, &[file("one", "")], 0, false);
    played.step();
    played.files.make_folders(Path::new(STORE).parent().unwrap()).unwrap();
    let old = database(2, 1);
    let version = played.changed(1, 1, None, &old, &all(2));
    let new = database(12, 2);
    let hands = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 12 };
    assert_eq!(why(&played.hands(1, &hands, 0, &new, &[0, 1])), "");
    *locked(&comes) = true;
    assert_eq!(why(&played.hands(1, &hands, 2, &new, &(2..12).collect::<Vec<_>>())), "no room");
    assert!(!*locked(&comes) && played.kept_of(ITS).unwrap() == old);
}

/// Each of these comes as the second piece of a hand-over that began well, and ends it.
#[test]
fn a_piece_that_is_not_what_was_announced_ends_the_hand_over_and_changes_nothing() {
    let played = running(&["one"]);
    let old = database(4, 1);
    let version = played.changed(1, 1, None, &old, &all(4));
    let new = database(8, 2);
    let hands = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: 6 };
    let right = piece(&new, &[4, 5, 6, 7]);
    let other = |change: fn(&mut Hands)| {
        let mut other = hands.clone();
        change(&mut other);
        other
    };
    let changed = |change: fn(&mut Vec<u8>)| {
        let mut bytes = right.clone();
        change(&mut bytes);
        bytes
    };
    let same = || hands.clone();
    let second: [(&str, Hands, usize, Vec<u8>); 19] = [
        ("one is left out", same(), 3, right.clone()),
        ("it comes once more", same(), 1, right.clone()),
        ("a part comes twice", same(), 2, piece(&new, &[4, 5, 5, 6])),
        ("one that came before", same(), 2, piece(&new, &[1, 5, 6, 7])),
        ("backwards", same(), 2, piece(&new, &[5, 4, 6, 7])),
        ("beyond the end", same(), 2, [piece(&new, &[4, 5, 6, 8]), vec![0; PART]].concat()),
        ("a new part is missing", same(), 2, piece(&new, &[3, 5, 6, 7])),
        ("more parts than announced", same(), 2, piece(&new, &[3, 4, 5, 6, 7])),
        ("none", same(), 2, piece(&new, &[])),
        ("no bytes", same(), 2, Vec::new()),
        ("half a number", same(), 2, vec![1, 0]),
        ("a count without numbers", same(), 2, u32::MAX.to_le_bytes().to_vec()),
        ("a byte too few", same(), 2, changed(|bytes| _ = bytes.pop())),
        ("a byte too many", same(), 2, changed(|bytes| bytes.push(0))),
        ("another number", other(|hands| hands.number = 3), 2, right.clone()),
        ("another version", other(|hands| hands.version = None), 2, right.clone()),
        ("another size", other(|hands| hands.size -= PART), 2, right.clone()),
        ("another count", other(|hands| hands.parts = 7), 2, right.clone()),
        ("another name", other(|hands| hands.name = "other.sqlite3"), 2, right.clone()),
    ];
    for (what, its, before, bytes) in &second {
        assert_eq!(why(&played.hands(1, &hands, 0, &new, &[0, 1])), "", "{what}");
        assert_eq!(why(&played.wants(1, &its.text(*before, bytes.len()), bytes).0), "failed", "{what}");
        assert_eq!(played.gathered(1), 0, "{what}");
        assert_eq!(why(&played.wants(1, &hands.text(2, right.len()), &right).0), "failed", "{what}: nothing goes on after it");
        assert!(played.kept_of(ITS).unwrap() == old, "{what}");
    }
    // Other bytes than the text says, none announced, a field that cannot be read, and the same when the guard asks
    let text = hands.text(2, right.len());
    let without = |field: &str| text.replace(&format!("\"{field}\":"), "\"x\":");
    for wrong in [hands.text(2, right.len() + 1), without("bytes"), without("before"), without("size"), without("number"), text.replace("\"before\": 2", "\"before\": -2")] {
        assert_ne!(wrong, text);
        played.hands(1, &hands, 0, &new, &[0, 1]);
        assert_eq!((why(&played.wants(1, &wrong, &right).0), played.gathered(1)), ("failed", 0), "{wrong}");
    }
    played.hands(1, &hands, 0, &new, &[0, 1]);
    played.call(vec!["room_asked".into(), 1.into(), hands.text(3, right.len()).into()]);
    assert_eq!(played.gathered(1), 0);
    assert_eq!(played.stands(1, DB, None).get("taken").map(|taken| whole(taken, "number")), Some(Some(1)));
    // And as it should be
    played.hands(1, &hands, 0, &new, &[0, 1]);
    assert_eq!(why(&played.wants(1, &hands.text(2, right.len()), &right).0), "");
}

#[test]
fn a_change_with_a_name_that_is_refused_ends_the_hand_over_too() {
    let played = running(&["one"]);
    let new = database(4, 2);
    let right = Hands { name: DB, number: 1, version: None, size: new.len(), parts: 4 };
    for (name, refused) in [("scans.json", "no database"), ("../scans.sqlite3", "no name"), ("con.sqlite3", "name of Windows")] {
        let wrong = Hands { name, ..right.clone() };
        for asks in [false, true] {
            played.hands(1, &right, 0, &new, &[0, 1]);
            assert!(played.gathered(1) > 0);
            if asks {
                let asked = played.call(vec!["room_asked".into(), 1.into(), wrong.text(2, 100).into()]);
                assert!(asked.contains(refused), "{asked}");
            } else {
                assert_eq!(why(&played.hands(1, &wrong, 2, &new, &[2, 3])), refused);
            }
            assert_eq!(played.gathered(1), 0, "{name} {asks}");
        }
    }
}

#[test]
fn a_first_piece_begins_anew_and_never_gathers_twice() {
    let played = running(&["one"]);
    let new = database(6, 2);
    let hands = Hands { name: DB, number: 1, version: None, size: new.len(), parts: 6 };
    played.hands(1, &hands, 0, &new, &[0, 1]);
    let once = played.gathered(1);
    assert_eq!(once, 6 * PART);
    for number in 2..20 {
        played.hands(1, &Hands { number, name: if number % 2 == 0 { "other.sqlite3" } else { DB }, ..hands.clone() }, 0, &new, &[0]);
        assert_eq!(played.gathered(1), once);
    }
    assert_eq!(why(&played.hands(1, &hands, 2, &new, &[2, 3, 4, 5])), "failed");
    assert_eq!(played.kept_of(ITS), None);
}

#[test]
fn only_what_begins_like_a_database_of_that_length_is_taken() {
    let played = running(&["one"]);
    let old = database(4, 1);
    let version = played.changed(1, 1, None, &old, &all(4));
    let broken = |at: usize, byte: u8| {
        let mut new = database(4, 2);
        new[at] = byte;
        new
    };
    for (what, new) in [
        ("the first line", broken(0, b's')),
        ("its end", broken(15, 1)),
        ("a page of 4,097 bytes", broken(17, 1)),
        ("a page of 8,192 bytes", broken(16, 0x20)),
        ("a page of no bytes", broken(16, 0)),
        ("a page too few", broken(31, 3)),
        ("a page too many", broken(31, 5)),
        ("very many pages", broken(28, 255)),
    ] {
        assert_eq!(why(&played.changes(1, 2, Some(version), &new, &all(4))), "failed", "{what}");
    }
    // The old beginning counts where no new one comes: it says 4 pages
    let mut grown = old.clone();
    grown.resize(5 * PART, 3);
    assert_eq!(why(&played.changes(1, 2, Some(version), &grown, &[4])), "failed");
    assert!(played.kept_of(ITS).unwrap() == old);
    // And pages of another size are right, if they fit
    let mut small = database(3, 1);
    small[16..18].copy_from_slice(&512_u16.to_be_bytes());
    small[28..32].copy_from_slice(&17_u32.to_be_bytes());
    small.truncate(17 * 512);
    let version = played.changed(1, 3, Some(version), &small, &[0, 2]);
    let mut large = database(16, 1);
    large[16..18].copy_from_slice(&1_u16.to_be_bytes());
    large[28..32].copy_from_slice(&1_u32.to_be_bytes());
    played.changed(1, 4, Some(version), &large, &all(16));
}

/// Its own 5 MB and 1 MB are for small files. A database of LeafPeek's own goes by its row, and one of a plugin from a file counts within the 5 MB.
#[test]
fn a_database_of_leafpeek_s_own_plugin_may_be_large_and_takes_no_room_from_its_small_files() {
    let played = running_with(&["own", "one"], 1);
    let store = path("plugin-data/own", DB);
    played.files.make_folders(store.parent().unwrap()).unwrap();
    played.files.write(&store, &database(2000, 1)).unwrap(); // 8 MB
    let told = played.stands(1, DB, None);
    let (version, most) = (whole(&told, "version"), whole(&told, "may_become").unwrap());
    assert!((179_000_000..=180_000_000).contains(&most), "{most}");
    let mut new = database(2001, 1);
    new[1999 * PART] = 5;
    played.changed(1, 1, version, &new, &[0, 1999, 2000]);
    (0..5).for_each(|number| assert_eq!(played.refuses_of(1, "write", &format!("{number}.txt"), 1_000_000), ""));
    assert_eq!(played.refuses_of(1, "write", "more.txt", 1), "no room");
    assert!(played.files.read(&store).unwrap() == new);

    let told = played.stands(2, DB, None);
    assert_eq!(whole(&told, "may_become"), Some(5_000_000));
    assert_eq!(played.refuses_of(2, "write", "a.txt", 1_000_000), "");
    assert_eq!(whole(&played.stands(2, DB, None), "may_become"), Some(4_000_000));
    assert_eq!(why(&played.changes(2, 1, None, &database(977, 1), &[0])), "no room");
    let hands = Hands { name: DB, number: 1, version: None, size: 976 * PART, parts: 976 };
    assert_eq!(why(&played.hands(2, &hands, 0, &database(976, 1), &all(200))), "");
}

/// What the reader says of the limit and what it does are one and the same, also beside what was put aside and above the limit.
#[test]
fn how_large_a_database_may_become_is_how_large_it_can_be_made() {
    let played = running_with(&["own", "one"], 1);
    for channel in [1, 2] {
        let of = if channel == 1 { "plugin-data/own" } else { ITS };
        let most = |played: &Played| whole(&played.stands(channel, DB, None), "may_become").unwrap();
        let fits = |played: &Played, size: i64| {
            let hands = Hands { name: DB, number: 99, version: whole(&played.stands(channel, DB, None), "version"), size: size as usize, parts: 1 };
            let text = hands.text(0, 10);
            let told = played.told(&played.call(vec!["room_asked".into(), channel.into(), text.into()]));
            told.plugins[0].get("hand_over").is_some()
        };
        assert!(!fits(&played, 4_000_000_000)); // from the first refusal on there is the note of it, which takes some bytes too
        let beside = most(&played);
        assert!(fits(&played, beside) && !fits(&played, beside + 1), "{channel}: {beside}");
        played.files.make_folders(&path(of, "")).unwrap();
        played.files.write(&path(of, "scans-damaged.sqlite3"), &vec![0; 3_000_000]).unwrap();
        let less = most(&played);
        assert!(less == beside - 3_000_000 && fits(&played, less) && !fits(&played, less + 1), "{channel}: {less}");
    }
    // Above the limit it may stay as it is, and become smaller, and not grow
    played.files.write(&path("plugin-data/own", DB), &vec![0; 190_000_000]).unwrap();
    assert_eq!(whole(&played.stands(1, DB, None), "may_become"), Some(190_000_000));
}

#[test]
fn a_plugin_from_a_file_with_200_files_gets_no_database_beside_them() {
    let played = running_with(&["own"], 1);
    (0..200).for_each(|number| assert_eq!(played.refuses_of(1, "write", &format!("{number}.txt"), 1), ""));
    played.changed(1, 1, None, &database(1, 1), &[0]);
    assert_eq!(played.refuses_of(1, "write", "more.txt", 1), "too many");

    let played = running_with(&["one"], 0);
    (0..199).for_each(|number| assert_eq!(played.refuses_of(1, "write", &format!("{number}.txt"), 1), ""));
    assert_eq!(whole(&played.stands(1, DB, None), "may_become"), Some(0));
    assert_eq!(why(&played.changes(1, 1, None, &database(1, 1), &[0])), "no room", "with its settings all plugins from files have 200");
}

#[test]
fn a_size_that_a_plugin_wants_and_cannot_have_is_noted_until_there_is_room() {
    let played = beside_a_store(180_000_000 - 50_000);
    let version = played.changed(2, 1, None, &database(2, 1), &all(2));
    assert_eq!(why(&played.stands(2, DB, Some(40_000))), "");
    assert!(!played.has_no_room("one"), "there is room for it");
    let told = played.stands(2, DB, Some(60_000));
    assert_eq!((why(&told), whole(&told, "version"), whole(&told, "may_become")), ("", Some(version), Some(50_000)));
    assert!(played.has_no_room("one") && !played.has_no_room("own"));
    played.files.write(Path::new(STORE), &[0; 10]).unwrap();
    assert!(!played.has_no_room("one"));
    for wants in [-1, i64::MIN] {
        assert_eq!(why(&played.stands(2, DB, Some(wants))), "failed");
    }
}

/// A hand-over that is taken says that there is room for the file again.
#[test]
fn a_database_that_is_taken_is_no_longer_said_to_have_no_room() {
    let played = beside_a_store(180_000_000 - 50_000);
    assert_eq!(why(&played.changes(2, 1, None, &database(20, 1), &all(20))), "no room");
    assert!(played.has_no_room("one"));
    played.changed(2, 2, None, &database(2, 1), &all(2));
    assert!(!played.has_no_room("one"));
}

/// The changes before the one that failed have room, and are handed over like any others. That says nothing of what the plugin could not change.
#[test]
fn a_hand_over_that_is_taken_leaves_the_word_of_no_room_for_as_long_as_the_plugin_still_lacks_it() {
    let played = beside_a_store(180_000_000 - 50_000);
    let for_records = || played.has_no_room("one") && played.entry("one").get("no_room_for_records").is_some();
    let (new, count) = (database(2, 1), 2);
    let hands = |number: i64, version: Option<i64>, wants: Option<i64>| {
        let bytes = piece(&new, &all(2));
        let text = Object::new().with("type", "file").with("does", "change").with("name", DB).with("number", number).with("version", version).with("size", new.len() as i64);
        let text = text.with("parts", count).with("before", 0).with("bytes", bytes.len() as i64);
        let text = if let Some(wants) = wants { text.with("wants", wants) } else { text };
        played.wants(2, &Json::from(text).written(), &bytes).0
    };
    played.stands(2, DB, Some(60_000));
    assert!(for_records());
    let version = whole(&hands(1, None, Some(60_000)), "version");
    assert!(version.is_some() && played.has_no_room("one"), "it is taken, and what failed still has no room");
    let version = whole(&hands(2, version, Some(40_000)), "version");
    assert!(!played.has_no_room("one"), "there is room for so much");
    let version = whole(&hands(3, version, Some(60_000)), "version");
    assert!(played.has_no_room("one"));
    assert_eq!(why(&hands(4, version, Some(-1))), "failed");
    assert!(played.has_no_room("one"));
    whole(&hands(5, version, None), "version").unwrap();
    assert!(!played.has_no_room("one"), "the plugin has deleted something, and lacks nothing any more");
    // A small file without room is no record
    played.wants(2, &wanted("write", "large.txt", Some(1_000_000)), &vec![b'x'; 1_000_000]);
    assert!(played.has_no_room("one") && !for_records());
}

/// Plugins that keep a database, with the clock of their files. The first `ours` come with LeafPeek.
fn keeping(names: &[&str], ours: i64) -> (Played, Arc<Mutex<f64>>) {
    let time = Arc::new(Mutex::new(1000.0));
    let clock = time.clone();
    let plugins: Vec<String> = names.iter().map(|name| file(name, "database: true\n")).collect();
    let played = Played::among(Arc::new(Memory::new(move || *locked(&clock))), NAMES_OF_OTHERS, &plugins, ours, false);
    played.step();
    (played, time)
}

/// What its page says that was not kept: null where nothing is known to be kept, and the seconds since 1970 after which it is missing.
fn not_kept(played: &Played, name: &str) -> Option<Json> {
    played.step();
    played.time_is_over();
    played.entry(name).get("not_kept").map(|one| one.get("since").unwrap().clone())
}

#[test]
fn what_a_plugin_gave_up_is_told_until_the_player_has_seen_it_with_the_time_of_the_last_hand_over_that_was_taken() {
    let (played, time) = keeping(&["one", "two"], 2);
    let gives_up = |channel| played.wants(channel, &wanted("gave_up", DB, None), b"").0.written();
    assert_eq!(not_kept(&played, "one"), None);
    played.changed(1, 1, None, &database(2, 1), &all(2));
    *locked(&time) = 5000.0;
    assert_eq!(why(&played.changes(1, 2, None, &database(2, 2), &all(2))), "another version");
    assert_eq!((not_kept(&played, "one"), gives_up(1).as_str()), (None, "{}"));
    let first = Some(Json::Fraction(1.0));
    assert_eq!((not_kept(&played, "one"), not_kept(&played, "two")), (first.clone(), None));
    assert!(
        played.log("plugins/one").contains("LeafPeek: There was no room for scans.sqlite3. What came in after 1970-01-01T00:00:01+00:00 was not kept."),
        "{}",
        played.log("plugins/one")
    );
    // What was given up first stays: nobody has seen it yet
    let version = whole(&played.stands(1, DB, None), "version");
    played.changed(1, 3, version, &database(2, 3), &all(2));
    gives_up(1);
    assert_eq!(not_kept(&played, "one"), first);
    // And where nothing was ever kept there is no time
    gives_up(2);
    assert_eq!(not_kept(&played, "two"), Some(Json::Null));
    // It goes once the player has seen it, for that plugin alone, and the next one is told again
    played.sends(r#"{"type": "seen", "plugin": "one"}"#);
    assert_eq!((not_kept(&played, "one"), not_kept(&played, "two")), (None, Some(Json::Null)));
    gives_up(1);
    assert_eq!(not_kept(&played, "one"), Some(Json::Fraction(5.0)));
}

#[test]
fn what_had_no_room_when_a_plugin_ends_is_told_however_it_ends_and_also_by_the_next_leafpeek() {
    let big = || {
        let mut bytes = database(2, 1);
        bytes.resize(5_000_000 / PART * PART, 2);
        bytes
    };
    for how in ["bye", "gone", "late", "room"] {
        let (played, _) = keeping(&["one"], 0);
        let version = played.changed(1, 1, None, &database(2, 1), &all(2));
        played.says(1, READY);
        // Another file of its own takes the room
        played.wants(1, &wanted("write", "other.txt", Some(900_000)), &[b'x'; 900_000]);
        let new = big();
        let hands = Hands { name: DB, number: 2, version: Some(version), size: new.len(), parts: new.len() / PART };
        let refused = played.hands(1, &hands, 0, &new, &[0]);
        assert_eq!((why(&refused), not_kept(&played, "one")), ("no room", None), "{how}");
        match how {
            "gone" => _ = played.gone(1, "ended", "its worker broke", &[]),
            "room" => {
                // There is room again, and it is handed over after all
                played.changed(1, 3, Some(version), &database(2, 3), &all(2));
                played.turns("one", false);
                played.says(1, r#"{"type":"bye"}"#);
            }
            _ => {
                played.turns("one", false);
                if how == "bye" {
                    played.says(1, r#"{"type":"bye"}"#);
                } else {
                    played.later(3.0);
                    played.step();
                }
            }
        }
        let should = if how == "room" { None } else { Some(Json::Fraction(1.0)) };
        assert_eq!(not_kept(&played, "one"), should, "{how}");
        let next = Played::among(played.files.clone(), NAMES_OF_OTHERS, &[file("one", "database: true\n")], 0, false);
        assert_eq!(not_kept(&next, "one"), should, "{how}, after the page was loaded again");
    }
}

/// The tab is closed, the browser is killed, or LeafPeek breaks: nobody is there any more to say that the changes are lost. So the note is there from the first refusal on.
#[test]
fn what_had_no_room_is_told_by_the_next_leafpeek_also_when_this_one_ends_without_a_word() {
    let (played, time) = keeping(&["one"], 0);
    let note = || played.files.read(Path::new("/leafpeek-data/loaded/one/data.not-kept.json")).ok();
    let next = || Played::among(played.files.clone(), NAMES_OF_OTHERS, &[file("one", "database: true\n")], 0, false);
    let version = played.changed(1, 1, None, &database(2, 1), &all(2));
    played.says(1, READY);
    let refused = |number| {
        let mut new = database(2, 1);
        new.resize(6_000_000 / PART * PART, 2);
        let hands = Hands { name: DB, number, version: Some(version), size: new.len(), parts: new.len() / PART };
        assert_eq!(why(&played.hands(1, &hands, 0, &new, &[0])), "no room");
    };
    assert!(note().is_none());
    refused(2);
    assert_eq!(not_kept(&played, "one"), None, "the plugin still has it, and it can be taken yet");
    assert!(!played.log("plugins/one").contains("was not kept"));
    assert_eq!(not_kept(&next(), "one"), Some(Json::Fraction(1.0)));
    // However often it is refused, the note is written once
    let about = || played.files.about(Path::new("/leafpeek-data/loaded/one/data.not-kept.json")).unwrap().changed;
    let written = about();
    *locked(&time) = 3000.0;
    (3..9).for_each(refused);
    assert_eq!(about(), written);
    // It is taken after all
    *locked(&time) = 7000.0;
    let version = played.changed(1, 9, Some(version), &database(2, 3), &all(2));
    assert!(note().is_none());
    assert_eq!((not_kept(&played, "one"), not_kept(&next(), "one")), (None, None));
    // An older loss that nobody has seen stays, through a refusal and what is taken after it
    played.wants(1, &wanted("gave_up", DB, None), b"");
    let older = note();
    *locked(&time) = 9000.0;
    let hands = |number, new: &[u8], numbers: &[usize]| played.changes(1, number, Some(version), new, numbers);
    let mut large = database(2, 1);
    large.resize(6_000_000 / PART * PART, 2);
    assert_eq!(why(&hands(10, &large, &[0])), "no room");
    assert_eq!((note(), not_kept(&played, "one")), (older.clone(), Some(Json::Fraction(7.0))));
    // The player has seen that one. What waits now is another matter: it is not told yet, and the next LeafPeek would tell it
    played.sends(r#"{"type": "seen", "plugin": "one"}"#);
    assert_eq!((not_kept(&played, "one"), not_kept(&next(), "one")), (None, Some(Json::Fraction(7.0))));
    // Clicked twice: the second one is about nothing that was shown, and the note of what waits stays
    played.sends(r#"{"type": "seen", "plugin": "one"}"#);
    assert_eq!((not_kept(&played, "one"), not_kept(&next(), "one")), (None, Some(Json::Fraction(7.0))));
    let version = whole(&hands(11, &database(2, 4), &all(2)), "version");
    assert!(version.is_some() && note().is_none());
}

#[test]
fn the_note_of_what_was_given_up_is_leafpeek_s_alone_and_never_grows() {
    for (ours, its, top) in [(0, ITS, "loaded/one/data.not-kept.json"), (1, "plugin-data/one", "plugin-data/one.not-kept.json")] {
        let (played, time) = keeping(&["one"], ours);
        played.changed(1, 1, None, &database(2, 1), &all(2));
        let note = || played.files.read(Path::new("/leafpeek-data").join(top).as_path()).unwrap();
        played.wants(1, &wanted("gave_up", DB, None), b"");
        let before = note();
        assert!(before.len() < 300, "{}", before.len());
        // Neither by more that is given up, later or of another name
        *locked(&time) = 1e9;
        for name in [DB, &format!("{}.sqlite3", "a".repeat(92))] {
            played.wants(1, &wanted("gave_up", name, None), b"");
        }
        // Nor by the plugin: with a folder no name is one, and without one the file lies among its own
        let (_, name) = top.rsplit_once('/').unwrap();
        for path in [format!("../{name}"), format!("/leafpeek-data/{top}"), top.to_owned(), format!("..\\\\{name}")] {
            for (does, bytes) in [("write", Some(3)), ("append", Some(3)), ("remove", None)] {
                let given: &[u8] = if bytes.is_some() { b"abc" } else { b"" };
                assert_eq!(why(&played.wants(1, &wanted(does, &path, bytes), given).0), "no name", "{does} {path}");
            }
        }
        assert_eq!(why(&played.wants(1, &wanted("write", name, Some(3)), b"abc").0), "");
        assert_eq!(played.files.read(Path::new("/leafpeek-data").join(its).join(name).as_path()).unwrap(), b"abc");
        assert!(note() == before);
    }
}

#[test]
fn a_change_that_the_plugin_took_back_itself_is_no_loss_at_its_end() {
    let (played, _) = keeping(&["one"], 0);
    played.changed(1, 1, None, &database(2, 1), &all(2));
    played.stands(1, DB, Some(6_000_000)); // its `change` had no room, and failed
    assert!(played.has_no_room("one"));
    played.gone(1, "ended", "its worker broke", &[]);
    assert_eq!(not_kept(&played, "one"), None);
}

#[test]
fn a_piece_that_the_guard_holds_back_may_come_when_it_follows() {
    let played = running(&["one"]);
    let new = database(4, 2);
    let hands = Hands { name: DB, number: 1, version: None, size: new.len(), parts: 4 };
    let asks = |before: usize, bytes: usize| {
        let told = played.told(&played.call(vec!["room_asked".into(), 1.into(), hands.text(before, bytes).into()]));
        told.plugins[0].get("hand_over").is_some()
    };
    assert!(asks(0, 100) && played.gathered(1) == 0);
    assert!(!asks(0, 1_000_001), "no piece is so large");
    assert!(!asks(2, 100), "none has begun");
    played.hands(1, &hands, 0, &new, &[0, 1]);
    assert!(asks(2, 100) && played.gathered(1) > 0);
    assert!(asks(0, 100) && played.gathered(1) == 0, "the memory of the one before is there for the one that begins");
    played.hands(1, &hands, 0, &new, &[0, 1]);
    played.hands(1, &hands, 2, &new, &[2, 3]);
    assert!(played.kept_of(ITS).unwrap() == new);
}

#[test]
fn random_changes_in_pieces_give_the_file_that_the_plugin_has() {
    let played = running(&["one"]);
    let (mut chance, mut version, mut number) = (20_261_231_u64, None, 0);
    let mut below = |most: usize| {
        chance ^= chance << 13;
        chance ^= chance >> 7;
        chance ^= chance << 17;
        (chance >> 11) as usize % most
    };
    let mut plain = Vec::new();
    for round in 0..200 {
        let pages = if below(2) == 0 { 1 + below(60) } else { (plain.len() / PART).max(1) };
        let mut new: Vec<u8> = plain.clone();
        new.resize(pages * PART, 0);
        let mut numbers: Vec<usize> = (plain.len() / PART..pages).collect();
        for _ in 0..below(8) {
            let at = below(new.len());
            new[at] = below(256) as u8;
            numbers.push(at / PART);
        }
        new[..32].copy_from_slice(&database(pages, 0)[..32]);
        numbers.push(0);
        numbers.sort_unstable();
        numbers.dedup();
        number += 1;
        let hands = Hands { name: DB, number, version, size: new.len(), parts: numbers.len() };
        let (each, mut before) = (1 + below(7), 0);
        for some in numbers.chunks(each) {
            assert!(played.kept_of(ITS).unwrap_or_default() == plain, "{round}");
            let told = played.hands(1, &hands, before, &new, some);
            assert_eq!(why(&told), "", "{round}");
            before += some.len();
            version = whole(&told, "version").or(version);
        }
        assert!(played.kept_of(ITS).unwrap() == new, "{round}");
        plain = new;
    }
}
