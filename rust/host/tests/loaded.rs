//! What a file of a plugin holds before it is loaded, which are taken, and what of LeafPeek's own plugin is copied for one that stands in for it. How such plugins run, save, go back and are removed is asked
//! in `rust/web/src/shut_in/tests/loaded.rs`, where runs can be played.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::path::Path;
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Line, Log};
use leafpeek_host::plugins::loaded::{Copying, is_file_name};
use leafpeek_host::plugins::room::Room;
use leafpeek_host::plugins::{Loaded, Manifest, NamesOfOthers, find, shown_titles};
use types::Json;

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

const TOP: &str = "/data";

fn file(name: &str, title: &str, more: &str) -> String {
    format!("/* leafpeek-plugin\nname: {name}\ntitle: {title}\nversion: 1.0.0\nkit: 1\n{more}\n*/\n")
}

/// LeafPeek's own plugins here: one that reads shops, and one that reads nothing.
fn own() -> Vec<Manifest> {
    let (files, folder) = (Memory::new(|| 0.0), Path::new("/own"));
    files.make_folders(folder).unwrap();
    files.write(&folder.join("a.js"), file("market_analyzer", "Market Analyzer", "short_title: Market\nreads: [player_shop]").as_bytes()).unwrap();
    files.write(&folder.join("b.js"), file("party_quester", "Party Quester", "reads: []").as_bytes()).unwrap();
    let log: Log = Arc::new(Nobody);
    find(&files, &[folder.to_owned()], Path::new("python"), &log).into_iter().map(|one| Manifest { own: true, ..one }).collect()
}

fn loaded_with(names: NamesOfOthers) -> (Loaded, Arc<Memory>) {
    let files = Arc::new(Memory::new(|| 0.0));
    let room = Arc::new(Room::new(files.clone(), Path::new(TOP)));
    (Loaded::new(files.clone(), Path::new(TOP), room, names, own()), files)
}

fn puts(files: &Memory, path: &str, bytes: usize) {
    let path = Path::new(TOP).join(path);
    files.make_folders(path.parent().unwrap()).unwrap();
    files.write(&path, &vec![b'x'; bytes]).unwrap();
}

fn all(files: &Memory) -> Vec<(String, u64)> {
    files.walk(Path::new(TOP)).into_iter().map(|file| (file.path, file.size)).collect()
}

fn take(loaded: &Loaded, text: &str, copy: bool) -> Result<(), String> {
    let look = loaded.look(text.as_bytes())?;
    let agreed: Vec<&str> = look.new.iter().map(String::as_str).collect();
    loaded.take(text.as_bytes(), &look.checksum, &agreed, copy).map(|_| ())
}

/// A name becomes a folder's. None can lead out of its place, be another system's word, or look like another one.
#[test]
fn a_name_that_is_no_folder_of_its_own_is_not_taken() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    let names = [
        "../market_analyzer",
        "..",
        ".",
        "a/b",
        "a\\\\b",
        "/data",
        "CON",
        "con",
        "nul",
        "com1",
        "Market_Analyzer",
        "MARKET_ANALYZER",
        "mаrket_analyzer",
        "market_аnalyzer",
        "one.two",
        "one two",
        "core",
        "",
        "a\\0b",
    ];
    for name in names {
        assert!(loaded.look(file(&format!("\"{name}\""), "Mine", "reads: []").as_bytes()).is_err(), "{name:?}");
        assert!(loaded.remove(name, true).is_err(), "{name:?}");
        let text = file(&format!("\"{name}\""), "Mine", "reads: []");
        let everything = ["title", "data", "names"];
        assert!(loaded.take(text.as_bytes(), &python::sha256::of(text.as_bytes()), &everything, false).is_err(), "{name:?}");
    }
    assert!(loaded.look(file(&"a".repeat(41), "Mine", "reads: []").as_bytes()).is_err());
    assert!(all(&files).is_empty());
    assert!(loaded.look(file("mine_2", "Mine", "reads: []").as_bytes()).is_ok());
    // A folder that some other way got such a name is no plugin's either
    puts(&files, "loaded/CON/plugin.js", 5);
    puts(&files, "loaded/Mine/plugin.js", 5);
    assert_eq!(loaded.list(|_| None).get("plugins"), Some(&Json::List(Vec::new())));
    assert!(loaded.placed().is_empty());
}

#[test]
fn a_file_that_is_no_plugin_is_refused_with_the_reason_and_nothing_is_changed() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    let too_long = format!("{}{}", file("mine", "Mine", "reads: []"), "x".repeat(2_000_000));
    for (text, why) in
        [("<!doctype html>", "manifest"), (too_long.as_str(), "MB"), (&file("mine", "LeafPeek", "reads: []"), "title"), (&file("mine", "market  ANALYZER", "reads: []"), "title")]
    {
        let refused = loaded.look(text.as_bytes()).unwrap_err();
        assert!(refused.contains(why), "{refused}");
        assert_eq!(loaded.take(text.as_bytes(), &python::sha256::of(text.as_bytes()), &[], false).unwrap_err(), refused);
    }
    assert!(all(&files).is_empty());
}

#[test]
fn what_it_asks_for_beyond_the_one_before_it_is_told_in_a_word_each() {
    for (names, sees) in [(NamesOfOthers::Hidden, false), (NamesOfOthers::Shown, true)] {
        let (loaded, _) = loaded_with(names);
        take(&loaded, &file("mine", "Mine", "reads: [shop]\nevents: [died]"), false).unwrap();
        let new = |text: &str| loaded.look(text.as_bytes()).unwrap().new;
        assert_eq!(new(&file("mine", "Mine", "reads: []")), [""; 0]);
        let mut wanted = vec!["reads:player_shop", "events:value_changed", "every_picture"];
        wanted.extend(sees.then_some("names"));
        assert_eq!(new(&file("mine", "Mine", "reads: [shop, player_shop]\nevents: [died, value_changed]\nevery_picture: true")), wanted);
        assert!(new(&file("mine", "Mine", "reads: all\nevents: [died]")).contains(&"reads:player_shop".to_owned()));
        wanted.push("database");
        assert_eq!(new(&file("mine", "Mine", "reads: [shop, player_shop]\nevents: [died, value_changed]\nevery_picture: true\ndatabase: true")), wanted);
        assert_eq!(new(&file("mine", "Mine", "reads: [shop]\ndatabase: false")), [""; 0]);
        // A new one asks for all that it asks for
        assert_eq!(new(&file("other", "Other", "reads: [shop]")), ["reads:shop"]);
    }
}

#[test]
fn no_file_is_taken_for_which_there_is_no_room_and_the_player_is_told_how_much_is_missing() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    // 5 MB that it may keep, and its file
    puts(&files, "plugin-data/market_analyzer/scans.sqlite3", 175_100_000);
    let text = file("mine", "Mine", "reads: []");
    let before = all(&files);
    let refused = take(&loaded, &text, false).unwrap_err();
    assert_eq!(refused, "LeafPeek has no room for it in this browser: each plugin from a file needs 5.0 MB free for what it keeps, and 0.2 MB are missing.");
    assert_eq!(all(&files), before);
    puts(&files, "plugin-data/market_analyzer/scans.sqlite3", 174_900_000);
    take(&loaded, &text, false).unwrap();
    // The one that is there needs room only for what its new file has more
    puts(&files, "plugin-data/market_analyzer/scans.sqlite3", 179_999_000);
    take(&loaded, &text, false).unwrap();
    let refused = take(&loaded, &format!("{text}{}", "x".repeat(2000)), false).unwrap_err();
    assert_eq!(refused, "LeafPeek has no room for it in this browser: 0.1 MB are missing.");
}

#[test]
fn a_copy_is_offered_only_where_it_fits_and_holds_no_names_of_others() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    let copying = |loaded: &Loaded, name: &str| loaded.look(file(name, "Mine", "reads: []").as_bytes()).unwrap().copying;
    let refused = |copying: Copying, why: &str| assert!(matches!(&copying, Copying::Refused(its) if its.contains(why)), "{why}: {copying:?}");
    assert_eq!(copying(&loaded, "mine"), Copying::ForNone);
    assert!(take(&loaded, &file("mine", "Mine", "reads: []"), true).unwrap_err().contains("nothing to copy"));
    puts(&files, "plugin-data/party_quester/a.json", 1_000_000);
    assert_eq!(copying(&loaded, "party_quester"), Copying::Offered);
    puts(&files, "plugin-data/party_quester/a.json", 1_000_001);
    refused(copying(&loaded, "party_quester"), "too large");
    assert!(take(&loaded, &file("party_quester", "Mine", "reads: []"), true).unwrap_err().contains("too large"));
    puts(&files, "plugin-data/party_quester/a.json", 1);
    (0..200).for_each(|number| puts(&files, &format!("plugin-data/party_quester/{number}.txt"), 1));
    refused(copying(&loaded, "party_quester"), "201 files");
    // What the Market Analyzer has kept holds the sellers' names
    puts(&files, "plugin-data/market_analyzer/list.json", 5);
    refused(copying(&loaded, "market_analyzer"), "names of other players");
    let (loaded, files) = loaded_with(NamesOfOthers::Shown);
    puts(&files, "plugin-data/market_analyzer/list.json", 5);
    assert_eq!(copying(&loaded, "market_analyzer"), Copying::Offered);
}

/// The copy would take the place of what it has.
#[test]
fn a_copy_is_offered_only_to_one_of_which_nothing_is_there_yet() {
    let text = file("party_quester", "Mine", "reads: []");
    for there in ["plugin.js", "settings.yaml", "data/a.txt"] {
        let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
        puts(&files, "plugin-data/party_quester/a.txt", 5);
        assert_eq!(loaded.look(text.as_bytes()).unwrap().copying, Copying::Offered);
        puts(&files, &format!("loaded/party_quester/{there}"), 5);
        assert_eq!(loaded.look(text.as_bytes()).unwrap().copying, Copying::Refused("It goes on with what it has kept before.".to_owned()), "{there}");
        let before = all(&files);
        assert!(take(&loaded, &text, true).is_err());
        assert_eq!(all(&files), before);
    }
}

/// A copy that was begun and broken off: what there is of it is never taken for the plugin's own data.
#[test]
fn half_a_copy_goes_when_it_is_made_anew_when_nobody_wants_it_and_when_the_plugin_is_removed() {
    let text = file("party_quester", "Mine", "reads: []");
    let half = |loaded: &Loaded, files: &Memory| {
        puts(files, "plugin-data/party_quester/a.txt", 5);
        take(loaded, &text, true).unwrap();
        puts(files, "loaded/party_quester/data/a.txt", 2);
        puts(files, "loaded/party_quester/data/gone.txt", 2);
    };
    let its = |files: &Memory| all(files).into_iter().filter_map(|(path, size)| Some((path.strip_prefix("loaded/party_quester/")?.to_owned(), size))).collect::<Vec<_>>();
    let (whole, agreed) = (("plugin.js".to_owned(), text.len() as u64), ("agreed".to_owned(), 2));

    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    half(&loaded, &files);
    loaded.make_the_copy("party_quester").unwrap();
    assert_eq!(its(&files), [agreed.clone(), ("data/a.txt".to_owned(), 5), whole.clone()]);
    // Made once, it is not made again
    puts(&files, "loaded/party_quester/data/a.txt", 7);
    loaded.make_the_copy("party_quester").unwrap();
    assert_eq!(its(&files), [agreed.clone(), ("data/a.txt".to_owned(), 7), whole.clone()]);

    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    half(&loaded, &files);
    take(&loaded, &text, false).unwrap();
    assert_eq!(its(&files), [agreed, whole]);
    loaded.make_the_copy("party_quester").unwrap();
    assert_eq!(its(&files).len(), 2);

    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    half(&loaded, &files);
    loaded.remove("party_quester", false).unwrap();
    assert_eq!(its(&files), []);
}

/// Another plugin of the same name gets what the one before it left, so the player has to hear of it.
#[test]
fn what_an_earlier_plugin_left_is_told_with_its_title_and_has_to_be_agreed_to() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    take(&loaded, &file("one", "One", "reads: []"), false).unwrap();
    puts(&files, "loaded/one/data/a.txt", 5);
    loaded.remove("one", false).unwrap();
    let other = file("one", "Another", "reads: []");
    let look = loaded.look(other.as_bytes()).unwrap();
    assert_eq!((look.left_by.as_deref(), look.new.as_slice(), look.before), (Some("One"), &["data".to_owned()][..], None));
    assert!(loaded.take(other.as_bytes(), &look.checksum, &[], false).unwrap_err().contains("asks for more than you were told"));
    take(&loaded, &other, false).unwrap();
    assert_eq!(all(&files).into_iter().map(|(path, _)| path).collect::<Vec<_>>(), ["loaded/one/agreed", "loaded/one/data/a.txt", "loaded/one/plugin.js"]);
    assert_eq!(loaded.look(other.as_bytes()).unwrap().left_by, None);
    // Where nobody knows the title it is the name: the file was damaged, or what it left was there without one
    puts(&files, "loaded/one/plugin.js", 5);
    assert_eq!(loaded.look(other.as_bytes()).unwrap().left_by.as_deref(), Some("one"));
    loaded.remove("one", true).unwrap();
    assert!(all(&files).is_empty() && loaded.look(other.as_bytes()).unwrap().new.is_empty());
}

/// The same files, read by a LeafPeek whose switch for other players' names stands elsewhere.
fn anew(files: &Arc<Memory>, names: NamesOfOthers) -> Loaded {
    let room = Arc::new(Room::new(files.clone(), Path::new(TOP)));
    Loaded::new(files.clone(), Path::new(TOP), room, names, own())
}

fn placed(loaded: &Loaded) -> Vec<String> {
    loaded.placed().into_iter().map(|one| one.name).collect()
}

fn of_the_list(loaded: &Loaded, name: &str, field: &str) -> Json {
    let list = loaded.list(|_| None);
    list.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).unwrap().get(field).unwrap().clone()
}

/// The switch was turned after the plugins had been loaded, so nobody was asked about names.
#[test]
fn names_that_the_player_never_agreed_to_are_asked_for_before_the_plugin_starts() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    let reads_shops = |name: &str| file(name, "Mine", "reads: [player_shop]");
    for name in ["mine", "market_analyzer"] {
        take(&loaded, &reads_shops(name), false).unwrap();
    }
    take(&loaded, &file("quiet", "Quiet", "reads: [shop]"), false).unwrap();
    take(&loaded, &file("party_quester", "Mine", "reads: []"), false).unwrap(); // a page hands LeafPeek's own the names of the party
    assert_eq!(placed(&loaded), ["market_analyzer", "mine", "party_quester", "quiet"]);

    let shown = anew(&files, NamesOfOthers::Shown);
    assert_eq!(placed(&shown), ["mine", "quiet"], "LeafPeek's own run in place of those that stand in");
    for (name, aside) in [("mine", false), ("market_analyzer", true), ("party_quester", true)] {
        assert_eq!(of_the_list(&shown, name, "asks"), Json::List(vec!["names".into()]), "{name}");
        assert_eq!(of_the_list(&shown, name, "aside"), Json::Bool(aside));
        assert!(of_the_list(&shown, name, "why").text().unwrap().contains("more than you have agreed to"));
        assert!(shown.take_again(name, &[]).unwrap_err().contains("more than you were told"));
    }
    assert_eq!((of_the_list(&shown, "quiet", "asks"), of_the_list(&shown, "quiet", "why")), (Json::List(Vec::new()), "".into()));
    assert!(!shown.not_agreed(&shown.take_again("quiet", &[]).unwrap()).contains(&"names".to_owned()));
    // An update asks for them too, though the file before it named the same panels
    assert_eq!(shown.look(reads_shops("mine").as_bytes()).unwrap().new, ["names"]);

    for name in ["mine", "market_analyzer", "party_quester"] {
        shown.take_again(name, &["names"]).unwrap();
    }
    assert_eq!(placed(&shown), ["market_analyzer", "mine", "party_quester", "quiet"]);
    // What was agreed to is kept, and with less nobody is asked
    assert_eq!(placed(&anew(&files, NamesOfOthers::Shown)).len(), 4);
    assert_eq!(placed(&anew(&files, NamesOfOthers::Hidden)).len(), 4);
}

#[test]
fn whatever_a_kept_plugin_would_get_beyond_what_was_agreed_to_is_asked_for() {
    let text = file("mine", "Mine", "reads: [shop]\nevents: [died]\nevery_picture: true");
    for (agreed, asks) in [
        (r#"["reads:shop","events:died","every_picture"]"#, &[][..]),
        (r#"["events:died","every_picture"]"#, &["reads:shop"]),
        (r#"["reads:shop","every_picture","reads:inventory"]"#, &["events:died"]),
        (r#"["reads:shop","events:died"]"#, &["every_picture"]),
        ("damaged", &["reads:shop", "events:died", "every_picture"]),
    ] {
        let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
        take(&loaded, &text, false).unwrap();
        files.write(&Path::new(TOP).join("loaded/mine/agreed"), agreed.as_bytes()).unwrap();
        let asks: Vec<Json> = asks.iter().map(|&one| one.into()).collect();
        assert_eq!(of_the_list(&loaded, "mine", "asks"), Json::List(asks), "{agreed}");
    }
    // Without the note, as when the page closed between the two
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    take(&loaded, &text, false).unwrap();
    files.remove(&Path::new(TOP).join("loaded/mine/agreed")).unwrap();
    assert_eq!(loaded.look(text.as_bytes()).unwrap().new, ["reads:shop", "events:died", "every_picture"]);
    assert!(loaded.take_again("mine", &["reads:shop"]).is_err() && loaded.take_again("nobody", &[]).is_err());
    // One that was removed is agreed to anew, also when its data stayed
    take(&loaded, &text, false).unwrap();
    puts(&files, "loaded/mine/data/a.txt", 5);
    loaded.remove("mine", false).unwrap();
    assert_eq!(loaded.look(text.as_bytes()).unwrap().new, ["reads:shop", "events:died", "every_picture", "data"]);
}

/// An update can begin to ask, and so can a newer LeafPeek that gives the line a meaning.
#[test]
fn a_plugin_that_begins_to_keep_a_database_waits_for_the_player_s_word() {
    let (loaded, files) = loaded_with(NamesOfOthers::Hidden);
    take(&loaded, &file("mine", "Mine", "reads: [shop]"), false).unwrap();
    let update = file("mine", "Mine", "reads: [shop]\ndatabase: true");
    let look = loaded.look(update.as_bytes()).unwrap();
    assert_eq!(look.new, ["database"]);
    let before = all(&files);
    assert!(loaded.take(update.as_bytes(), &look.checksum, &[], false).unwrap_err().contains("asks for more than you were told"));
    assert_eq!(all(&files), before);
    // Its file came without a word to the player
    files.write(&Path::new(TOP).join("loaded/mine/plugin.js"), update.as_bytes()).unwrap();
    assert_eq!(of_the_list(&loaded, "mine", "asks"), Json::List(vec!["database".into()]));
    assert!(of_the_list(&loaded, "mine", "why").text().unwrap().contains("more than you have agreed to"));
    assert!(loaded.take_again("mine", &["reads:shop"]).is_err());
    let manifest = loaded.take_again("mine", &["database"]).unwrap();
    assert!(loaded.not_agreed(&manifest).is_empty());
    assert_eq!(loaded.look(update.as_bytes()).unwrap().new, [""; 0]);
}

#[test]
fn the_name_of_a_plugin_s_file_is_one_word_with_an_ending() {
    for good in ["a.txt", "a-b_2.json", "1.x.y"] {
        assert!(is_file_name(good), "{good}");
    }
    for wrong in ["a", ".txt", "a.", "../a.txt", "a/b.txt", "A.txt", "a..b", "ä.txt", ""] {
        assert!(!is_file_name(wrong), "{wrong}");
    }
}

/// Whatever strangers write there, no two titles are the same, and none of LeafPeek's own changes.
#[test]
fn every_plugin_is_shown_under_a_title_that_no_other_has() {
    let of = |all: &[(&str, &str, Option<&str>, bool)]| {
        let manifests: Vec<Manifest> = all
            .iter()
            .map(|(name, title, short, own)| Manifest {
                name: (*name).to_owned(),
                title: (*title).to_owned(),
                short_title: short.map(str::to_owned),
                own: *own,
                ..self::own().remove(0)
            })
            .collect();
        shown_titles(&manifests.iter().collect::<Vec<_>>())
    };
    let titles = |all: &[(&str, &str, Option<&str>, bool)]| of(all).into_iter().map(|(title, _)| title).collect::<Vec<_>>();
    assert_eq!(titles(&[("a", "Kills", None, false), ("b", "Kills 2", None, false)]), ["Kills", "Kills 2"]);
    // The third gives itself the very title that the first gets
    assert_eq!(titles(&[("a", "Kills", None, false), ("b", "KILLS", None, false), ("c", "Kills (a)", None, false)]), ["Kills (a)", "KILLS (b)", "Kills (a) (c)"]);
    let (long, name) = ("T".repeat(40), "n".repeat(20));
    let shown = titles(&[(&name, &long, None, false), ("b", &long, None, false)]);
    assert!(shown.iter().all(|title| title.chars().count() <= 40) && shown[0].ends_with(&format!("… ({name})")), "{shown:?}");
    let longest = "n".repeat(40);
    assert_eq!(titles(&[(&longest, &long, None, false), ("b", &long, None, false)])[0], longest);
    // A short title that two have says nothing. One that is LeafPeek's stays
    let shorts = of(&[("mine", "Mine", Some("M"), true), ("a", "A", Some("m"), false), ("b", "B", Some("B2"), false)]).into_iter().map(|(_, short)| short).collect::<Vec<_>>();
    assert_eq!(shorts, [Some("M".to_owned()), None, Some("B2".to_owned())]);
}
