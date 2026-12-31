//! Plugins that a player loads from files, as the page's worker has them loaded, replaced, set back and removed. What a file holds and what of it is copied is asked in `rust/host/tests/loaded.rs`.

use super::*;

const TOP: &str = "/leafpeek-data";
/// LeafPeek's own plugin that is a file of the page, and the one in this program that keeps the most.
const OWN: &str = "party_quester";

fn own() -> Vec<String> {
    vec![file(OWN, "settings:\n  loud: {type: boolean, default: false, description: x}\n  size: {type: integer, default: 3, description: x}\n")]
}

/// LeafPeek with its own plugins, which have drawn, in a browser that keeps plugins from files apart.
fn played() -> Played {
    let played = among(Arc::new(Memory::new(|| 0.0)));
    assert_eq!(played.call(vec!["apart".into(), true.into()]), "");
    played
}

/// The same with these files, before anybody has said whether the browser keeps them apart.
fn among(files: Arc<Memory>) -> Played {
    let played = Played::among(files, NamesOfOthers::Hidden, &own(), 1, false);
    let step = played.step();
    for (name, channel) in starts(&step) {
        assert_ne!(step.plugins.iter().find(|one| one.get("start") == Some(&Json::Whole(channel))).unwrap().get("kept").is_some(), name == OWN);
        played.says(channel, READY);
        played.draws(channel, "drawn");
    }
    played
}

/// The page is loaded again: LeafPeek gets back what the browser has, and nothing else.
fn reloaded(played: &Played) -> Played {
    let files = Arc::new(Memory::new(|| 0.0));
    for file in played.files.walk(Path::new(TOP)).iter().filter(|file| !file.path.starts_with("logs/")) {
        let path = Path::new(TOP).join(&file.path);
        files.make_folders(path.parent().unwrap()).unwrap();
        files.write(&path, &played.files.read(&path).unwrap()).unwrap();
    }
    among(files)
}

fn strings(json: Option<&Json>) -> Vec<String> {
    json.and_then(Json::list).unwrap().iter().map(|one| one.text().unwrap().to_owned()).collect()
}

impl Played {
    fn file_given(&self, asked: &str, content: &str) -> Result<String, String> {
        self.page.borrow().plugin_file(format!("{asked}{content}").as_bytes(), asked.len())
    }

    fn looks_at(&self, content: &str) -> Json {
        Json::parse(&self.file_given("", content).unwrap()).unwrap()
    }

    /// Loads a file whose every wish the player has seen.
    fn loads(&self, content: &str, copy: bool) -> Told {
        let look = self.looks_at(content);
        let asked = Object::new().with("checksum", look.get("checksum").unwrap().clone()).with("agreed", look.get("new").unwrap().clone()).with("copy", copy);
        self.file_given(&Json::from(asked).written(), content).unwrap();
        self.told(&self.call(vec!["handle".into()]))
    }

    fn asks(&self, call: Vec<Json>) -> Told {
        assert_eq!(self.call(call), "");
        self.told(&self.call(vec!["handle".into()]))
    }

    /// The channel of the one plugin that starts now, which then runs and draws.
    fn begins(&self, told: &Told, name: &str) -> i64 {
        let started = starts(told);
        let [(its, channel)] = started.as_slice() else { panic!("{started:?} started") };
        assert_eq!(its, name);
        self.says(*channel, READY);
        self.draws(*channel, "drawn");
        self.time_is_over();
        *channel
    }

    /// Says goodbye, for a plugin that was told to end. What is done after that.
    fn leaves(&self, channel: i64) -> Told {
        self.says(channel, BYE);
        self.step()
    }

    fn writes(&self, channel: i64, name: &str, bytes: &[u8]) {
        let (told, _) = self.wants(channel, &wanted("write", name, Some(bytes.len())), bytes);
        assert_eq!(told.get("refused"), None);
    }

    /// Whether a write on this channel still comes to anything.
    fn still_writes(&self, channel: i64, name: &str, bytes: &[u8]) -> bool {
        let text = wanted("write", name, Some(bytes.len()));
        self.page.borrow().file_heard(channel, &[text.as_bytes(), bytes].concat(), text.len()).unwrap().contains("answers")
    }

    /// Every file but the logs, below this folder.
    fn all(&self, folder: &str) -> Vec<(String, Vec<u8>)> {
        let whole = |path: &str| self.files.read(&Path::new(TOP).join(path)).unwrap();
        self.files
            .walk(Path::new(TOP))
            .into_iter()
            .filter(|file| file.path.starts_with(folder) && !file.path.starts_with("logs/"))
            .map(|file| (file.path.clone(), whole(&file.path)))
            .collect()
    }

    fn from(&self, name: &str) -> String {
        self.entry(name).get("from").and_then(Json::text).unwrap().to_owned()
    }

    /// What the page is told of one that is kept.
    fn kept(&self, name: &str) -> Option<Json> {
        let list = Json::parse(&self.call(vec!["plugins_from_files".into()])).unwrap();
        list.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).cloned()
    }

    fn why_kept(&self, name: &str) -> (bool, String) {
        let kept = self.kept(name).unwrap();
        (kept.get("aside").and_then(Json::truth).unwrap(), kept.get("why").and_then(Json::text).unwrap().to_owned())
    }

    fn setting(&self, owner: &str, name: &str) -> Json {
        self.entry(owner).get("settings").unwrap().get(name).unwrap().clone()
    }
}

#[test]
fn a_file_that_is_loaded_runs_and_is_there_when_the_page_is_loaded_again() {
    let played = played();
    let text = file("one", "");
    let step = played.loads(&text, false);
    let start = step.plugins.iter().find(|one| one.get("start").is_some()).unwrap();
    assert_eq!(
        (start.get("kept").and_then(Json::text), start.get("size").and_then(Json::whole), start.get("file")),
        (Some("/leafpeek-data/loaded/one/plugin.js"), Some(text.len() as i64), None)
    );
    let channel = played.begins(&step, "one");
    assert_eq!(played.from("one"), "file");
    played.writes(channel, "a.txt", b"kept");
    let paths: Vec<_> = played.all("loaded/").into_iter().map(|(path, _)| path).collect();
    assert_eq!(paths, ["loaded/one/data/a.txt", "loaded/one/plugin.js", "loaded/one/settings.yaml"]);
    let again = reloaded(&played);
    assert_eq!(starts(&again.step()), [], "nobody knows yet whether it is kept apart");
    let step = again.asks(vec!["apart".into(), true.into()]);
    let channel = again.begins(&step, "one");
    assert_eq!(again.wants(channel, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"kept"[..]));
}

#[test]
fn before_a_file_is_taken_it_is_known_whether_the_browser_keeps_it_apart() {
    let played = among(Arc::new(Memory::new(|| 0.0)));
    let text = file("one", "");
    assert!(played.file_given("", &text).unwrap_err().contains("has not found out yet"));
    assert_eq!(played.call(vec!["apart".into(), false.into()]), "");
    let before = played.all("");
    for asked in ["", r#"{"checksum": "x"}"#] {
        assert!(played.file_given(asked, &text).unwrap_err().contains("does not keep plugins from files apart"));
    }
    assert_eq!(played.all(""), before);
}

#[test]
fn where_the_browser_does_not_keep_them_apart_none_runs_and_leafpeek_s_own_do() {
    let played = played();
    let one = played.loads(&file("one", ""), false);
    played.begins(&one, "one");
    played.loads(&file(OWN, ""), false);
    played.leaves(1);
    let again = reloaded(&played);
    let step = again.asks(vec!["apart".into(), false.into()]);
    again.begins(&step, OWN);
    again.step();
    again.time_is_over();
    assert_eq!((again.from(OWN).as_str(), on(&again, "one"), again.entry("one").get("started")), ("leafpeek", false, Some(&Json::Bool(true))));
    assert!(again.problem("one").contains("does not keep plugins from files apart"), "{}", again.problem("one"));
    assert!(again.why_kept(OWN).0 && again.why_kept(OWN).1.contains("does not keep"));
    // The next look finds otherwise, and nothing was lost
    again.asks(vec!["apart".into(), true.into()]);
    let mut started: Vec<_> = starts(&again.leaves(1)).into_iter().map(|(name, _)| name).collect();
    if started.is_empty() {
        started = starts(&again.step()).into_iter().map(|(name, _)| name).collect();
    }
    assert!(started.contains(&OWN.to_owned()), "{started:?}");
    assert_eq!((again.from(OWN).as_str(), on(&again, "one")), ("file", true));
}

/// Criterion 12, with every byte compared. The own plugin's last words come after the stranger has its place, and the stranger's after "Go back".
#[test]
fn one_that_stands_in_changes_nothing_of_leafpeek_s_own_also_when_it_saves_after_going_back() {
    let played = played();
    played.writes(1, "list.json", b"mine");
    played.sends(&format!(r#"{{"type": "setting", "owner": "{OWN}", "name": "size", "value": 7}}"#));
    let text = file(OWN, "settings:\n  size: {type: integer, default: 1, description: x}\n  loud: {type: text, default: a, description: x}\n");
    assert_eq!(starts(&played.loads(&text, true)), [], "the own one still saves");
    played.writes(1, "late.json", b"mine too");
    let own = || [played.all("plugin-data/"), played.all("settings/plugins/")];
    let before = own();
    assert_eq!(before[0].len(), 2);
    let step = played.leaves(1);
    let theirs = played.begins(&step, OWN);
    assert_eq!((played.from(OWN).as_str(), played.setting(OWN, "size"), played.setting(OWN, "loud")), ("file", 7.into(), "a".into()), "settings of the same name and kind");
    assert_eq!(played.wants(theirs, &wanted("read", "late.json", None), b"").1.as_deref(), Some(&b"mine too"[..]), "what was saved last is copied too");
    played.writes(theirs, "list.json", b"theirs");
    played.sends(&format!(r#"{{"type": "setting", "owner": "{OWN}", "name": "size", "value": 9}}"#));
    assert_eq!(starts(&played.asks(vec!["go_back".into(), OWN.into()])), []);
    played.writes(theirs, "list.json", b"their last words");
    played.writes(theirs, "new.json", b"x");
    let step = played.leaves(theirs);
    let mine = played.begins(&step, OWN);
    assert!(!played.still_writes(theirs, "list.json", b"after the end"));
    assert_eq!((played.from(OWN).as_str(), played.setting(OWN, "size")), ("leafpeek", 7.into()));
    assert_eq!(own(), before);
    assert_eq!(played.wants(mine, &wanted("read", "list.json", None), b"").1.as_deref(), Some(&b"mine"[..]));
    // Loaded again, it goes on where it was
    assert_eq!(played.why_kept(OWN), (true, String::new()));
    assert_eq!(played.looks_at(&text).get("copy"), Some(&Json::Bool(false)));
    played.loads(&text, false);
    let theirs = played.begins(&played.leaves(mine), OWN);
    assert_eq!((played.wants(theirs, &wanted("read", "list.json", None), b"").1.as_deref(), played.setting(OWN, "size")), (Some(&b"their last words"[..]), 9.into()));
}

/// The own plugin of this program has saved when the call that ends it is over.
#[test]
fn one_that_stands_in_for_a_plugin_of_this_program_leaves_its_files_alone_too() {
    let played = played();
    played.step();
    let before = [played.all("plugin-data/debugger/"), played.all("settings/plugins/")];
    let theirs = played.begins(&played.loads(&file("debugger", ""), false), "debugger");
    played.writes(theirs, "a.txt", b"x");
    played.asks(vec!["go_back".into(), "debugger".into()]);
    played.writes(theirs, "b.txt", b"x");
    played.leaves(theirs);
    assert_eq!(played.from("debugger"), "leafpeek");
    assert_eq!([played.all("plugin-data/debugger/"), played.all("settings/plugins/")], before);
}

#[test]
fn a_page_that_closes_in_the_middle_leaves_the_own_one_s_files_to_copy_again_or_the_old_one_whole() {
    let played = played();
    played.writes(1, "a.txt", b"aaa");
    played.writes(1, "b.txt", b"bbb");
    let text = file(OWN, "");
    played.loads(&text, true);
    // It was kept, and closed before the own one had ended; or the copy got as far as one file
    for half in [None, Some("a.txt")] {
        if let Some(half) = half {
            played.files.make_folders(Path::new("/leafpeek-data/loaded/party_quester/data")).unwrap();
            played.files.write(&Path::new("/leafpeek-data/loaded/party_quester/data").join(half), b"a").unwrap();
        }
        let again = reloaded(&played);
        let theirs = again.begins(&again.asks(vec!["apart".into(), true.into()]), OWN);
        assert_eq!(again.from(OWN), "file");
        for (name, holds) in [("a.txt", b"aaa"), ("b.txt", b"bbb")] {
            assert_eq!(again.wants(theirs, &wanted("read", name, None), b"").1.as_deref(), Some(&holds[..]));
        }
        assert_eq!(again.all("loaded/party_quester/copy"), []);
    }
}

#[test]
fn a_copy_that_does_not_fit_any_more_gives_leafpeek_s_own_its_place_back() {
    let played = played();
    played.writes(1, "a.txt", b"aaa");
    played.loads(&file(OWN, ""), true);
    // It writes more while it ends than a plugin from a file may have in one file
    played.files.write(Path::new("/leafpeek-data/plugin-data/party_quester/a.txt"), &vec![0; 1_000_001]).unwrap();
    played.leaves(1);
    let step = played.step();
    played.begins(&step, OWN);
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN)), ("leafpeek", true));
    assert!(played.why_kept(OWN).0 && played.why_kept(OWN).1.contains("too large"), "{:?}", played.why_kept(OWN));
}

#[test]
fn one_that_stands_in_and_cannot_start_gives_the_own_one_its_place_back_and_the_player_is_told() {
    let played = played();
    played.loads(&file(OWN, ""), false);
    let theirs = starts(&played.leaves(1))[0].1;
    played.gone(theirs, "could not start", "Error: no", &[]);
    played.step(); // it is looked at here, and the own one starts at the next one
    let mine = played.begins(&played.step(), OWN);
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN), played.problem(OWN).as_str()), ("leafpeek", true, ""));
    let notices = played.view.borrow().get("notice").and_then(Json::text).unwrap().to_owned();
    assert!(notices.contains("Title of party_quester could not start: Error: no. LeafPeek's own runs again in its place."), "{notices}");
    assert_eq!(played.why_kept(OWN), (true, "Title of party_quester could not start: Error: no".to_owned()));
    // Also after the page was loaded again: it is not tried once more by itself
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    assert_eq!(again.from(OWN), "leafpeek");
    // The player loads it again
    played.loads(&file(OWN, ""), false);
    played.begins(&played.leaves(mine), OWN);
    assert_eq!((played.from(OWN).as_str(), played.why_kept(OWN)), ("file", (false, String::new())));
}

/// Such as one that asks for something which a newer LeafPeek does not give any more.
#[test]
fn a_kept_file_that_leafpeek_cannot_use_does_not_run_and_leafpeek_s_own_does() {
    for wrong in [file(OWN, "").replace("kit: 1", "kit: 99"), "damaged".to_owned(), file("another", "")] {
        let files = Arc::new(Memory::new(|| 0.0));
        files.make_folders(Path::new("/leafpeek-data/loaded/party_quester")).unwrap();
        files.write(Path::new("/leafpeek-data/loaded/party_quester/plugin.js"), wrong.as_bytes()).unwrap();
        let played = among(files);
        assert_eq!(starts(&played.asks(vec!["apart".into(), true.into()])), []);
        assert_eq!(played.from(OWN), "leafpeek");
        assert!(played.why_kept(OWN).0 && !played.why_kept(OWN).1.is_empty());
    }
}

#[test]
fn a_file_that_asks_for_more_is_not_loaded_without_a_word_to_the_player_and_the_old_one_goes_on() {
    let played = played();
    let first = file("one", "events: [died]\n");
    let channel = played.begins(&played.loads(&first, false), "one");
    let more = first.replace("reads: []", "reads: [shop]").replace("[died]", "[died, value_changed]").replace("1.0.0", "1.1.0");
    let look = played.looks_at(&more);
    assert_eq!(strings(look.get("new")), ["reads:shop", "events:value_changed"]);
    assert_eq!(look.get("before").unwrap().written(), r#"{"title": "Title of one", "version": "1.0.0"}"#);
    let sum = look.get("checksum").and_then(Json::text).unwrap();
    let before = played.all("");
    for (asked, content) in [
        (format!(r#"{{"checksum": "{sum}"}}"#), more.clone()),
        (format!(r#"{{"checksum": "{sum}", "agreed": ["reads:shop"]}}"#), more.clone()),
        // The file was replaced after the player had looked at it
        (format!(r#"{{"checksum": "{sum}", "agreed": ["reads:shop", "events:value_changed"]}}"#), more.replace("[shop]", "all")),
        (format!(r#"{{"checksum": "{sum}", "agreed": ["reads:shop", "events:value_changed"]}}"#), format!("{more}// other code")),
        (r#"{"agreed": ["reads:shop", "events:value_changed"]}"#.to_owned(), more.clone()),
    ] {
        assert!(played.file_given(&asked, &content).is_err(), "{asked}");
    }
    assert_eq!(played.all(""), before);
    assert!(starts(&played.step()).is_empty());
    played.writes(channel, "a.txt", b"it goes on");
    // Asked for with the player's word it comes in the place of the old one, with what that one kept
    assert_eq!(ends(&played.loads(&more, false)), [0; 0], "it may save first");
    let channel = played.begins(&played.leaves(channel), "one");
    assert_eq!(played.wants(channel, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"it goes on"[..]));
    // One that asks for less, or the same, has nothing to say
    assert_eq!(strings(played.looks_at(&first).get("new")), [""; 0]);
    assert_eq!(strings(played.looks_at(&first.replace("Title of one", "Title of won")).get("new")), ["title"]);
}

#[test]
fn a_plugin_that_is_removed_while_it_saves_leaves_nothing_behind() {
    let played = played();
    let channel = played.begins(&played.loads(&file("one", ""), false), "one");
    played.writes(channel, "a.txt", b"x");
    let told = played.asks(vec!["remove_plugin".into(), "one".into(), true.into()]);
    assert_eq!(ends(&told), [channel], "it gets no time to save");
    assert!(!played.still_writes(channel, "a.txt", b"late"));
    played.step();
    assert_eq!((played.all("loaded/"), played.kept("one")), (vec![], None));
    let view = played.view.borrow();
    assert!(!view.get("plugins").and_then(Json::list).unwrap().iter().any(|one| one.get("name").and_then(Json::text) == Some("one")));
}

/// The same after "Go back", when it is no longer among the plugins and still saves; and after it was turned off.
#[test]
fn a_plugin_that_still_saves_after_it_left_its_place_is_ended_when_it_is_removed() {
    for goes in ["back", "off"] {
        let played = played();
        played.loads(&file(OWN, ""), false);
        let theirs = played.begins(&played.leaves(1), OWN);
        played.writes(theirs, "a.txt", b"x");
        if goes == "back" {
            played.asks(vec!["go_back".into(), OWN.into()]);
        } else {
            played.turns(OWN, false);
        }
        let told = played.asks(vec!["remove_plugin".into(), OWN.into(), true.into()]);
        assert_eq!(ends(&told), [theirs]);
        assert!(!played.still_writes(theirs, "a.txt", b"late"));
        let mine = if starts(&told).is_empty() { played.step() } else { told };
        played.begins(&mine, OWN);
        assert_eq!((played.from(OWN).as_str(), played.all("loaded/")), ("leafpeek", vec![]));
    }
}

#[test]
fn what_a_removed_plugin_has_kept_can_stay_and_its_last_words_with_it() {
    let played = played();
    let channel = played.begins(&played.loads(&file("one", ""), false), "one");
    played.asks(vec!["remove_plugin".into(), "one".into(), false.into()]);
    played.writes(channel, "a.txt", b"last");
    played.leaves(channel);
    let kept = played.kept("one").unwrap();
    assert_eq!((kept.get("there"), kept.get("title")), (Some(&Json::Bool(false)), Some(&Json::Null)));
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    let channel = again.begins(&again.loads(&file("one", ""), false), "one");
    assert_eq!(again.wants(channel, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"last"[..]));
    assert!(played.page.borrow_mut().call(br#"["remove_plugin", "../settings", true]"#).is_err());
    assert!(played.page.borrow_mut().call(br#"["remove_plugin", "party_quester", true]"#).is_err(), "LeafPeek's own is not removed");
}

/// A plugin that was turned off for its ends would else begin again with every page.
#[test]
fn one_that_was_stopped_stays_off_when_the_page_is_loaded_again_and_leafpeek_is_made_anew() {
    let played = played();
    let mut channel = played.begins(&played.loads(&file("one", ""), false), "one");
    played.gone(channel, "could not start", "Error: no", &[]);
    played.step();
    played.time_is_over();
    let why = "Title of one could not start: Error: no";
    assert_eq!((on(&played, "one"), played.problem("one").as_str()), (false, why));
    played.step();
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    assert_eq!((on(&again, "one"), again.problem("one").as_str(), again.why_kept("one")), (false, why, (false, why.to_owned())));
    // The player starts it, and that stays too
    channel = again.begins(&again.turns("one", true), "one");
    assert!(channel > 0 && again.problem("one").is_empty());
    let third = reloaded(&again);
    third.begins(&third.asks(vec!["apart".into(), true.into()]), "one");
}

#[test]
fn when_what_was_stopped_cannot_be_read_none_starts_by_itself() {
    let played = played();
    played.begins(&played.loads(&file("one", ""), false), "one");
    played.loads(&file(OWN, ""), false);
    played.files.write(Path::new("/leafpeek-data/settings/loaded.json"), b"{\"one\": 5").unwrap();
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    assert_eq!((again.from(OWN).as_str(), on(&again, "one")), ("leafpeek", false));
    assert!(again.problem("one").contains("cannot read which plugins from files were stopped"));
    again.begins(&again.turns("one", true), "one");
    assert_eq!(again.why_kept("one"), (false, String::new()));
    assert!(again.why_kept(OWN).0, "nothing was said of the other");
}

#[test]
fn turning_it_off_and_on_or_loading_it_again_does_not_shorten_the_45_seconds() {
    let played = played();
    let text = file("one", "");
    let channel = played.begins(&played.loads(&text, false), "one");
    played.gone(channel, "ended", "it sent more than 200 messages a second", &[]);
    played.step();
    played.turns("one", false);
    assert_eq!(starts(&played.turns("one", true)), []);
    assert_eq!(played.problem("one"), "It was ended just now, and starts again within 45 seconds.");
    assert_eq!(starts(&played.loads(&text, false)), []);
    played.later(44.0);
    assert_eq!(starts(&played.step()), []);
    played.later(1.0);
    let channel = played.begins(&played.step(), "one");
    // One that does not end when it is asked to may still keep a processor core busy
    played.turns("one", false);
    played.later(2.0);
    assert_eq!(ends(&played.step()), [channel]);
    assert_eq!(starts(&played.turns("one", true)), []);
    played.later(45.0);
    let channel = played.begins(&played.step(), "one");
    // One that ends well waits for nothing
    played.turns("one", false);
    played.leaves(channel);
    played.begins(&played.turns("one", true), "one");
    // The one that is loaded in the place of one that did not end waits too
    let last = starts(&played.step()).len();
    assert_eq!(last, 0);
    played.loads(&text, false);
    played.later(2.0);
    played.step();
    assert_eq!(starts(&played.step()), []);
    played.later(45.0);
    played.begins(&played.step(), "one");
}

#[test]
fn those_from_files_start_once_leafpeek_s_own_have_drawn_or_after_5_seconds() {
    for draws in [true, false] {
        let first = played();
        first.begins(&first.loads(&file("one", ""), false), "one");
        let files = first.files;
        let again = Played::among(files, NamesOfOthers::Hidden, &own(), 1, false);
        again.call(vec!["apart".into(), true.into()]);
        assert_eq!(starts(&again.step()), [(OWN.to_owned(), 1)]);
        again.says(1, READY);
        assert_eq!(starts(&again.step()), []);
        if draws {
            again.draws(1, "drawn");
            assert_eq!(starts(&again.step()), [("one".to_owned(), 2)]);
        } else {
            again.later(4.3);
            assert_eq!(starts(&again.step()), []);
            again.later(0.2);
            assert_eq!(starts(&again.step()), [("one".to_owned(), 2)]);
        }
    }
}

#[test]
fn two_strangers_with_one_title_are_told_apart_and_leafpeek_s_own_titles_are_taken() {
    let played = played();
    let titled = |name: &str, title: &str| file(name, "").replace(&format!("Title of {name}"), title);
    played.begins(&played.loads(&titled("one", "Kill Counter"), false), "one");
    assert_eq!(played.entry("one").get("title").and_then(Json::text), Some("Kill Counter"));
    played.begins(&played.loads(&titled("two", "kill  counter"), false), "two");
    played.step();
    played.time_is_over();
    let title = |name: &str| played.entry(name).get("title").and_then(Json::text).unwrap().to_owned();
    assert_eq!([title("one"), title("two")], ["Kill Counter (one)", "kill  counter (two)"]);
    for taken in ["LeafPeek", "Market Analyzer", "market analyzer"] {
        assert!(played.file_given("", &titled("three", taken)).unwrap_err().contains("title"), "{taken}");
    }
    // What the player is asked still has the title that the file gives, and the own one's whose place it takes
    let look = played.looks_at(&titled("debugger", "Better Debugger"));
    assert_eq!(["title", "stands_in_for"].map(|name| look.get(name).and_then(Json::text).unwrap()), ["Better Debugger", "Debugger"]);
    played.begins(&played.loads(&titled("debugger", "Better Debugger"), false), "debugger");
    played.step();
    assert_eq!(title("debugger"), "Debugger");
}

/// What a page hands over can hold other players' names, as the members of a party.
#[test]
fn what_a_page_hands_over_reaches_one_from_a_file_only_where_the_switch_says_so() {
    for (names, reaches) in [(NamesOfOthers::Hidden, false), (NamesOfOthers::Shown, true)] {
        let played = Played::among(Arc::new(Memory::new(|| 0.0)), names, &own(), 1, false);
        played.call(vec!["apart".into(), true.into()]);
        played.begins(&played.step(), OWN);
        assert_eq!(played.call(vec!["hand".into(), OWN.into(), r#"["Somebody"]"#.into()]), "true");
        played.loads(&file(OWN, ""), false);
        let step = played.leaves(1);
        let theirs = starts(&step)[0].1;
        assert_eq!(sent(&step, theirs).contains(&"handed".to_owned()), reaches);
        played.says(theirs, READY);
        let hands = || played.call(vec!["hand".into(), OWN.into(), r#"["Somebody"]"#.into()]);
        assert_eq!([hands(), hands()], [reaches.to_string(), reaches.to_string()]);
        let may = |name: &str| played.call(vec!["may_be_handed".into(), name.into()]);
        assert_eq!([may(OWN), may("nobody")], [reaches.to_string(), "true".to_owned()], "so the page can tell why the plugin does not have it");
        let told = played.log("plugins/party_quester").matches("The page has something for this plugin, and LeafPeek does not pass it on").count();
        assert_eq!(told, usize::from(!reaches), "its log says so once");
        assert!(!played.log("plugins/party_quester").contains("Somebody"));
        assert_eq!(sent(&played.step(), theirs).contains(&"handed".to_owned()), reaches);
        // The own one has it again
        if reaches {
            played.asks(vec!["go_back".into(), OWN.into()]);
            let step = played.leaves(theirs);
            assert!(sent(&step, starts(&step)[0].1).contains(&"handed".to_owned()));
        }
    }
}
