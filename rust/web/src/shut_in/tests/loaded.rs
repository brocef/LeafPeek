//! Plugins that a player loads from files, as the page's worker has them loaded, replaced, set back and removed. What a file holds and what of it is copied is asked in `rust/host/tests/loaded.rs`.

use super::*;

const TOP: &str = "/leafpeek-data";
/// One of LeafPeek's own plugins, which is a file of the page.
const OWN: &str = "party_quester";
/// What the player reads once LeafPeek has turned one from a file off whose work the browser may not have ended.
pub(super) const MAY_GO_ON: &str = "If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.";

/// What the player reads where a plugin from a file cannot be changed, since LeafPeek only shows what is kept.
const ONLY_LOOKS: &str = "Share the game first. Until then no plugin from a file can be loaded, changed or removed.";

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
    with_own(files, &own())
}

/// The same, where these files are LeafPeek's own plugins.
fn with_own(files: Arc<Memory>, own: &[String]) -> Played {
    let played = Played::among(files, NamesOfOthers::Hidden, own, own.len() as i64, false);
    let step = played.step();
    for (name, channel) in starts(&step) {
        assert_ne!(
            step.plugins.iter().find(|one| one.get("start") == Some(&Json::Whole(channel))).unwrap().get("kept").is_some(),
            own.iter().any(|one| one.contains(&format!("\nname: {name}\n")))
        );
        played.says(channel, READY);
        played.draws(channel, "drawn");
    }
    played
}

/// The page is loaded again: LeafPeek gets back what the browser has, and nothing else.
fn reloaded(played: &Played) -> Played {
    among(copied(played))
}

fn copied(played: &Played) -> Arc<Memory> {
    let files = Arc::new(Memory::new(|| 0.0));
    for file in played.files.walk(Path::new(TOP)).iter().filter(|file| !file.path.starts_with("logs/")) {
        let path = Path::new(TOP).join(&file.path);
        files.make_folders(path.parent().unwrap()).unwrap();
        files.write(&path, &played.files.read(&path).unwrap()).unwrap();
    }
    files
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
        (start.get("kept").and_then(Json::text).map(Path::new), start.get("size").and_then(Json::whole), start.get("file")),
        (Some(Path::new("/leafpeek-data/loaded/one/plugin.js")), Some(text.len() as i64), None)
    );
    let channel = played.begins(&step, "one");
    assert_eq!(played.from("one"), "file");
    played.writes(channel, "a.txt", b"kept");
    let paths: Vec<_> = played.all("loaded/").into_iter().map(|(path, _)| path).collect();
    assert_eq!(paths, ["loaded/one/agreed", "loaded/one/data/a.txt", "loaded/one/plugin.js", "loaded/one/settings.yaml"]);
    let again = reloaded(&played);
    assert_eq!(starts(&again.step()), [], "nobody knows yet whether it is kept apart");
    let step = again.asks(vec!["apart".into(), true.into()]);
    let channel = again.begins(&step, "one");
    assert_eq!(again.wants(channel, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"kept"[..]));
}

/// The player has just said "Load", whatever the file says of itself. Without this a stand-in would stop LeafPeek's own plugin and not run either.
#[test]
fn a_file_that_says_off_runs_once_the_player_loads_it_and_an_update_keeps_what_they_chose() {
    let (off, next) = ("on: false\n", |text: &str| text.replace("1.0.0", "1.1.0"));
    let first = played();
    first.loads(&file(OWN, off), false);
    first.begins(&first.leaves(1), OWN);
    assert_eq!((first.from(OWN).as_str(), on(&first, OWN)), ("file", true));
    // An update that says so too, or for the first time, does not turn off what runs
    for before in [off, ""] {
        let played = played();
        let channel = played.begins(&played.loads(&file("one", before), false), "one");
        played.loads(&next(&file("one", off)), false);
        played.begins(&played.leaves(channel), "one");
        assert!(on(&played, "one"), "{before}");
        let again = reloaded(&played);
        again.begins(&again.asks(vec!["apart".into(), true.into()]), "one");
    }
    // Nor does one turn on what the player turned off
    let last = played();
    let channel = last.begins(&last.loads(&file("one", ""), false), "one");
    last.turns("one", false);
    last.leaves(channel);
    assert_eq!(starts(&last.loads(&next(&file("one", "")), false)), []);
    assert_eq!((starts(&last.step()), on(&last, "one")), (vec![], false));
    // One that was removed is loaded for the first time again, also where its settings stayed
    last.asks(vec!["remove_plugin".into(), "one".into(), false.into()]);
    last.begins(&last.loads(&file("one", ""), false), "one");
}

/// As when the page closed between the two files, or one was damaged. The list alone would not show whether the plugin runs.
#[test]
fn without_a_readable_note_of_what_was_agreed_to_nothing_starts_before_the_player_agrees() {
    let shop = |name: &str| file(name, "").replace("reads: []", "reads: [shop]");
    for note in [None, Some("damaged"), Some("[]")] {
        let before = played();
        before.begins(&before.loads(&shop("one"), false), "one");
        before.loads(&shop(OWN), false);
        before.begins(&before.leaves(1), OWN);
        for name in ["one", OWN] {
            let path = Path::new(TOP).join("loaded").join(name).join("agreed");
            match note {
                Some(note) => before.files.write(&path, note.as_bytes()).unwrap(),
                None => before.files.remove(&path).unwrap(),
            }
        }
        let again = Played::among(before.files.clone(), NamesOfOthers::Hidden, &own(), 1, false);
        let mine = again.begins(&again.step(), OWN);
        assert_eq!(again.from(OWN), "leafpeek");
        let mut begun = starts(&again.asks(vec!["apart".into(), true.into()]));
        begun.extend(starts(&again.step()));
        begun.extend(starts(&again.turns("one", true)));
        again.later(10.0);
        begun.extend(starts(&again.step()));
        assert_eq!(begun, [], "{note:?}");
        assert_eq!((on(&again, "one"), strings(again.kept("one").unwrap().get("asks"))), (false, vec!["reads:shop".to_owned()]));
        again.begins(&starts_kept(&again, "one", &["reads:shop"]), "one");
        assert_eq!(starts(&starts_kept(&again, OWN, &["reads:shop"])), [], "LeafPeek's own still saves");
        again.begins(&again.leaves(mine), OWN);
        assert_eq!(again.from(OWN), "file");
    }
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
    let its = Path::new("/leafpeek-data/plugin-data/market_analyzer");
    played.files.make_folders(its).unwrap();
    played.files.write(&its.join("a.txt"), b"mine").unwrap();
    let before = [played.all("plugin-data/market_analyzer/"), played.all("settings/plugins/")];
    assert_eq!(before[0], [("plugin-data/market_analyzer/a.txt".to_owned(), b"mine".to_vec())]);
    let theirs = played.begins(&played.loads(&file("market_analyzer", ""), false), "market_analyzer");
    played.writes(theirs, "a.txt", b"x");
    played.asks(vec!["go_back".into(), "market_analyzer".into()]);
    played.writes(theirs, "b.txt", b"x");
    played.leaves(theirs);
    assert_eq!(played.from("market_analyzer"), "leafpeek");
    assert_eq!([played.all("plugin-data/market_analyzer/"), played.all("settings/plugins/")], before);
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

/// The reason does not name the plugin, and a notice stands on every page.
#[test]
fn one_that_stands_in_and_is_never_ready_in_time_gives_the_own_one_its_place_back_and_the_notice_names_it() {
    let played = played();
    played.loads(&file(OWN, "database: true\n"), false);
    let mut theirs = starts(&played.leaves(1))[0].1;
    for _ in 0..2 {
        played.guard_answers(theirs, 60);
        played.later(45.0);
        theirs = starts(&played.step())[0].1;
    }
    let told = Told { view: false, plugins: played.guard_answers(theirs, 61) };
    played.begins(&told, OWN);
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN)), ("leafpeek", true));
    let notices = played.view.borrow().get("notice").and_then(Json::text).unwrap().to_owned();
    assert!(notices.contains("Title of party_quester: Its records could not be opened in time. They are kept as they are. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough. LeafPeek's own runs again in its place."), "{notices}");
    assert_eq!(played.why_kept(OWN), (true, format!("Its records could not be opened in time. They are kept as they are. {MAY_GO_ON}")));
}

#[test]
fn one_that_was_off_since_it_was_never_ready_in_time_stays_so_when_the_page_is_loaded_again() {
    let played = played();
    let mut channel = starts(&played.loads(&file("one", "database: true\n"), false))[0].1;
    for _ in 0..2 {
        played.guard_answers(channel, 60);
        played.later(45.0);
        channel = starts(&played.step())[0].1;
    }
    played.guard_answers(channel, 60);
    let why = (false, format!("Its records could not be opened in time. They are kept as they are. {MAY_GO_ON}"));
    assert_eq!(played.why_kept("one"), why);
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    assert_eq!(again.why_kept("one"), why);
    assert_eq!(starts(&again.turns("one", true)).len(), 1, "the player's word starts it");
}

/// An update that the page kept without asking, as by an older LeafPeek that did not know the line.
#[test]
fn a_kept_plugin_that_begins_to_ask_for_a_database_waits_for_the_player_s_word() {
    let played = played();
    played.begins(&played.loads(&file("one", ""), false), "one");
    let update = file("one", "database: true\n");
    assert_eq!((played.looks_at(&update).get("database"), strings(played.looks_at(&update).get("new"))), (Some(&Json::Bool(true)), vec!["database".to_owned()]));
    played.files.write(Path::new("/leafpeek-data/loaded/one/plugin.js"), update.as_bytes()).unwrap();
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    again.later(100.0);
    assert_eq!(starts(&again.step()), []);
    assert_eq!(strings(again.kept("one").unwrap().get("asks")), ["database"]);
    assert!(again.problem("one").contains("it would get more than you have agreed to"), "{}", again.problem("one"));
    let told = again.asks(vec!["start_kept".into(), "one".into(), vec![Json::from("database")].into()]);
    again.begins(&told, "one");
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
    assert_eq!((kept.get("there"), kept.get("title")), (Some(&Json::Bool(false)), Some(&Json::from("Title of one"))));
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    let channel = again.begins(&again.loads(&file("one", ""), false), "one");
    assert_eq!(again.wants(channel, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"last"[..]));
    assert!(played.page.borrow_mut().call(br#"["remove_plugin", "../settings", true]"#).is_err());
    assert!(played.page.borrow_mut().call(br#"["remove_plugin", "party_quester", true]"#).is_err(), "LeafPeek's own is not removed");
}

#[test]
fn one_that_hangs_is_off_at_once_and_says_what_helps_also_when_the_page_is_loaded_again() {
    let played = played();
    let channel = played.begins(&played.loads(&file("one", ""), false), "one");
    played.step();
    let told = Told { view: false, plugins: played.guard_answers(channel, 9) };
    assert_eq!((ends(&told), on(&played, "one")), (vec![], true));
    let told = Told { view: false, plugins: played.guard_answers(channel, 1) };
    assert_eq!((ends(&told), starts(&told)), (vec![channel], vec![]));
    played.time_is_over();
    let why = format!("Title of one did not answer, and was turned off. {MAY_GO_ON}");
    assert_eq!((on(&played, "one"), played.problem("one"), played.why_kept("one")), (false, why.clone(), (false, why.clone())));
    let log = played.log("plugins/one");
    for line in [
        "LeafPeek: crashed: hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended",
        "LeafPeek: it stays off until the player turns it on again",
    ] {
        assert!(log.lines().any(|its| its.ends_with(line)), "{line}\n{log}");
    }
    played.later(1000.0);
    assert_eq!(starts(&played.step()), [], "it stays off");
    let again = reloaded(&played);
    assert_eq!(starts(&again.asks(vec!["apart".into(), true.into()])), []);
    assert_eq!((on(&again, "one"), again.problem("one"), again.why_kept("one")), (false, why.clone(), (false, why)));
    // The player's word starts it, at once: the 45 seconds do not outlast the page
    again.begins(&again.turns("one", true), "one");
    assert_eq!((again.problem("one"), again.why_kept("one")), (String::new(), (false, String::new())));
}

#[test]
fn one_that_stands_in_and_hangs_gives_the_own_one_its_place_back_at_once() {
    let played = played();
    played.loads(&file(OWN, ""), false);
    let theirs = played.begins(&played.leaves(1), OWN);
    played.step();
    let told = Told { view: false, plugins: played.guard_answers(theirs, 11) };
    assert_eq!(ends(&told), [theirs]);
    played.begins(&told, OWN);
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN), played.problem(OWN).as_str()), ("leafpeek", true, ""));
    let why = format!("Title of {OWN} did not answer, and was turned off. {MAY_GO_ON}");
    let notices = played.view.borrow().get("notice").and_then(Json::text).unwrap().to_owned();
    assert!(notices.contains(&format!("{why} LeafPeek's own runs again in its place.")), "{notices}");
    assert_eq!(played.why_kept(OWN), (true, why));
}

#[test]
fn an_own_one_that_the_player_had_turned_off_gets_its_place_back_and_is_not_said_to_run() {
    let played = played();
    played.turns(OWN, false);
    played.leaves(1);
    let theirs = played.begins(&played.loads(&file(OWN, ""), false), OWN);
    played.guard_answers(theirs, 11);
    played.step();
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN)), ("leafpeek", false));
    let notices = played.view.borrow().get("notice").and_then(Json::text).unwrap().to_owned();
    assert!(notices.contains("LeafPeek's own has its place again, and stays off."), "{notices}");
    assert!(!notices.contains("runs again"), "{notices}");
}

#[test]
fn what_leafpeek_turned_off_since_it_did_not_answer_waits_45_seconds_when_the_player_starts_it() {
    for (more, answers, times) in [("", 10, 1), ("database: true\n", 60, 3)] {
        let played = played();
        let mut channel = starts(&played.loads(&file("one", more), false))[0].1;
        for time in 1..=times {
            played.guard_answers(channel, answers);
            if time < times {
                played.later(45.0);
                channel = starts(&played.step())[0].1;
            }
        }
        played.time_is_over();
        assert!(!on(&played, "one") && played.why_kept("one").1.ends_with(MAY_GO_ON));
        assert_eq!(starts(&played.turns("one", true)), [], "{more}");
        assert_eq!(played.problem("one"), "It was ended just now, and starts again within 45 seconds.");
        played.later(44.0);
        assert_eq!(starts(&played.step()), [], "{more}");
        played.later(1.0);
        assert_eq!(starts(&played.step()).len(), 1, "{more}");
    }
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
    let look = played.looks_at(&titled("market_analyzer", "Better Analyzer"));
    assert_eq!(["title", "stands_in_for"].map(|name| look.get(name).and_then(Json::text).unwrap()), ["Better Analyzer", "Market Analyzer"]);
    played.begins(&played.loads(&titled("market_analyzer", "Better Analyzer"), false), "market_analyzer");
    played.step();
    assert_eq!(title("market_analyzer"), "Market Analyzer");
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
        // One that never asked for names gets nothing that a page hands over, wherever the switch stands
        let one = played.loads(&file("one", ""), false);
        played.begins(&one, "one");
        assert_eq!([played.call(vec!["hand".into(), "one".into(), "1".into()]), may("one")], ["false", "false"]);
        // The own one has it again
        if reaches {
            played.asks(vec!["go_back".into(), OWN.into()]);
            let step = played.leaves(theirs);
            assert!(sent(&step, starts(&step)[0].1).contains(&"handed".to_owned()));
        }
    }
}

/// LeafPeek's own with 7 as its size, and one in its place that has 9 and a file of its own. That one's channel.
fn stood_in(played: &Played, text: &str, copy: bool) -> i64 {
    played.writes(1, "list.json", b"mine");
    size(played, 7);
    played.loads(text, copy);
    let theirs = played.begins(&played.leaves(1), OWN);
    size(played, 9);
    theirs
}

fn size(played: &Played, value: i64) {
    played.sends(&format!(r#"{{"type": "setting", "owner": "{OWN}", "name": "size", "value": {value}}}"#));
}

fn with_a_size() -> String {
    file(OWN, "settings:\n  size: {type: integer, default: 1, description: x}\n")
}

#[test]
fn an_update_of_one_that_stands_in_keeps_its_settings_and_what_the_old_one_saves_last() {
    let (played, text) = (played(), with_a_size());
    let theirs = stood_in(&played, &text, true);
    let next = text.replace("1.0.0", "1.1.0");
    let look = played.looks_at(&next);
    assert_eq!(look.get("copy"), Some(&Json::Bool(false)));
    let asked = format!(r#"{{"checksum": "{}", "copy": true}}"#, look.get("checksum").and_then(Json::text).unwrap());
    assert!(played.file_given(&asked, &next).unwrap_err().contains("goes on with what it has kept"));
    played.loads(&next, false);
    played.writes(theirs, "list.json", b"their last words");
    let theirs = played.begins(&played.leaves(theirs), OWN);
    assert_eq!((played.setting(OWN, "size"), played.wants(theirs, &wanted("read", "list.json", None), b"").1.as_deref()), (9.into(), Some(&b"their last words"[..])));
}

/// Loaded once more while LeafPeek's own still saves: the copy is still to be made, and what the player has set meanwhile stays.
#[test]
fn one_whose_copy_is_still_to_be_made_can_be_loaded_again_with_it() {
    let (played, text) = (played(), with_a_size());
    played.writes(1, "list.json", b"mine");
    size(&played, 7);
    played.loads(&text, true);
    assert_eq!(played.setting(OWN, "size"), 7.into());
    size(&played, 9);
    assert_eq!(played.looks_at(&text).get("copy"), Some(&Json::Bool(true)));
    played.loads(&text, true);
    let theirs = played.begins(&played.leaves(1), OWN);
    assert_eq!((played.setting(OWN, "size"), played.wants(theirs, &wanted("read", "list.json", None), b"").1.as_deref()), (9.into(), Some(&b"mine"[..])));
}

/// Without the copy nothing of LeafPeek's own is told to it, neither its files nor its settings.
#[test]
fn one_that_stands_in_without_a_copy_sees_nothing_of_leafpeek_s_own() {
    let played = played();
    played.writes(1, "list.json", b"Somebody");
    size(&played, 7);
    played.loads(&with_a_size(), false);
    let step = played.leaves(1);
    let theirs = starts(&step)[0].1;
    let told: String = step.plugins.iter().filter(|one| one.get("to") == Some(&Json::Whole(theirs))).map(Json::written).collect();
    assert!(told.contains("hello") && !told.contains("Somebody"), "{told}");
    played.says(theirs, READY);
    let (answer, bytes) = played.wants(theirs, &wanted("read", "list.json", None), b"");
    assert!(bytes.is_none() && !answer.written().contains("Somebody"), "{answer:?}");
    assert_eq!(played.setting(OWN, "size"), 1.into());
}

#[test]
fn another_plugin_of_the_name_of_a_removed_one_gets_its_data_only_once_the_player_knows() {
    let played = played();
    let channel = played.begins(&played.loads(&file("one", ""), false), "one");
    played.writes(channel, "a.txt", b"x");
    played.asks(vec!["remove_plugin".into(), "one".into(), false.into()]);
    played.leaves(channel);
    let look = played.looks_at(&file("one", "").replace("Title of one", "Another"));
    assert_eq!((look.get("left_by").and_then(Json::text), strings(look.get("new")), look.get("before")), (Some("Title of one"), vec!["data".to_owned()], Some(&Json::Null)));
}

/// Whatever the reason: the player would have neither of the two.
#[test]
fn one_that_stands_in_and_is_turned_off_by_leafpeek_gives_the_place_back_for_whatever_reason() {
    // It ended three times within ten minutes
    let first = played();
    let mut theirs = stood_in(&first, &with_a_size(), false);
    for time in 0..3 {
        first.gone(theirs, "ended", "it sent more than 200 messages a second", &[]);
        first.step();
        if time < 2 {
            assert_eq!(first.from(OWN), "file");
            first.later(45.0);
            theirs = first.begins(&first.step(), OWN);
        }
    }
    // Its process ended without a word
    let second = played();
    let theirs = stood_in(&second, &with_a_size(), false);
    second.silent(theirs, 10.0);
    second.step();
    // Another one's end, which it may have caused
    let third = Played::among(Arc::new(Memory::new(|| 0.0)), NamesOfOthers::Hidden, &[own().remove(0), file("the_other", "")], 2, false);
    third.call(vec!["apart".into(), true.into()]);
    third.step();
    for channel in [1, 2] {
        third.says(channel, READY);
        third.draws(channel, "drawn");
    }
    third.time_is_over(); // the second drawing waited for it. One from a file starts only once LeafPeek's own have drawn
    stood_in(&third, &with_a_size(), false);
    third.silent(2, 10.0);
    third.step();
    for (played, why) in [(&first, "was turned off"), (&second, "ended without a word"), (&third, "other plugins ended while it ran")] {
        let step = played.step();
        let mine = starts(&step).into_iter().find(|(name, _)| name == OWN).unwrap().1;
        played.says(mine, READY);
        played.draws(mine, "drawn");
        played.step();
        played.time_is_over();
        assert_eq!((played.from(OWN).as_str(), on(played, OWN), played.problem(OWN).as_str(), played.setting(OWN, "size")), ("leafpeek", true, "", 7.into()), "{why}");
        let (aside, said) = played.why_kept(OWN);
        assert!(aside && said.contains(why), "{said}");
        assert!(!locked(&played.console).iter().any(|line| line.contains("..")));
        assert_eq!(starts(&reloaded(played).asks(vec!["apart".into(), true.into()])), [], "{why}: it does not come back by itself");
    }
    // Turned off by the player it stays where it is
    let last = played();
    let theirs = stood_in(&last, &with_a_size(), false);
    last.turns(OWN, false);
    last.leaves(theirs);
    last.step();
    assert_eq!((last.from(OWN).as_str(), on(&last, OWN), last.why_kept(OWN)), ("file", false, (false, String::new())));
}

/// The page hands it once, and LeafPeek's own would show no party until something in it changes.
#[test]
fn what_a_page_handed_over_waits_for_leafpeek_s_own_and_the_one_in_its_place_never_hears_of_it() {
    for goes in ["back", "removed", "given up", "off and back"] {
        let played = played();
        let hands = |data: &str| played.call(vec!["hand".into(), OWN.into(), data.into()]);
        assert_eq!(hands(r#"["First"]"#), "true");
        played.loads(&file(OWN, ""), false);
        let step = played.leaves(1);
        let theirs = starts(&step)[0].1;
        let mut told = step.plugins;
        assert_eq!(hands(r#"["Somebody"]"#), "false");
        played.says(theirs, READY);
        told.extend(played.draws(theirs, "drawn").plugins);
        told.extend(played.step().plugins);
        let step = match goes {
            "back" => {
                told.extend(played.asks(vec!["go_back".into(), OWN.into()]).plugins);
                played.leaves(theirs)
            }
            "removed" => {
                told.extend(played.asks(vec!["remove_plugin".into(), OWN.into(), false.into()]).plugins);
                played.leaves(theirs)
            }
            "given up" => {
                played.silent(theirs, 10.0);
                told.extend(played.step().plugins);
                played.step()
            }
            _ => {
                told.extend(played.turns(OWN, false).plugins);
                played.leaves(theirs);
                assert_eq!(hands(r#"["Somebody"]"#), "false");
                played.asks(vec!["go_back".into(), OWN.into()])
            }
        };
        let step = if starts(&step).is_empty() { played.step() } else { step };
        let mine = starts(&step)[0].1;
        let written = |all: &[Json], channel: i64| all.iter().filter(|one| one.get("to") == Some(&Json::Whole(channel))).map(Json::written).collect::<String>();
        told.extend(step.plugins);
        let (its, own) = (written(&told, theirs), written(&told, mine));
        assert!(its.contains("hello") && !its.contains("handed") && !its.contains("Somebody"), "{goes}: {its}");
        assert!(own.contains("Somebody") && !own.contains("First"), "{goes}: {own}");
    }
}

/// What is left of its run may still keep a processor core busy, whoever has the place meanwhile.
#[test]
fn the_45_seconds_belong_to_the_name_and_are_not_skipped_by_going_back_or_removing() {
    for goes in ["back", "removed", "one alone"] {
        for forced in [false, true] {
            let played = played();
            let name = if goes == "one alone" { "one" } else { OWN };
            let step = played.loads(&file(name, ""), false);
            let theirs = if name == OWN { played.begins(&played.leaves(1), name) } else { played.begins(&step, name) };
            if !forced {
                played.gone(theirs, "ended", "it sent more than 200 messages a second", &[]);
                played.step();
            }
            let mut step = if goes == "back" { played.asks(vec!["go_back".into(), OWN.into()]) } else { played.asks(vec!["remove_plugin".into(), name.into(), false.into()]) };
            if forced {
                // It does not end when it is asked to, and is ended after 2 seconds
                played.later(2.0);
                assert_eq!(ends(&played.step()), [theirs]);
                step = played.step();
            }
            if name == OWN {
                let step = if starts(&step).is_empty() { played.step() } else { step };
                let mine = played.begins(&step, OWN);
                played.loads(&file(name, ""), false);
                played.leaves(mine);
            } else {
                played.loads(&file(name, ""), false);
            }
            assert_eq!(starts(&played.step()), [], "{goes}, {forced}");
            assert_eq!(played.problem(name), "It was ended just now, and starts again within 45 seconds.");
            played.later(45.0);
            played.begins(&played.step(), name);
        }
    }
}

/// Else LeafPeek's own would lose what it still wants to save.
#[test]
fn removing_one_with_its_data_ends_nothing_of_leafpeek_s_own() {
    let played = played();
    let theirs = stood_in(&played, &with_a_size(), false);
    played.asks(vec!["go_back".into(), OWN.into()]);
    let mine = played.begins(&played.leaves(theirs), OWN);
    assert_eq!(ends(&played.asks(vec!["remove_plugin".into(), OWN.into(), true.into()])), [0; 0]);
    played.writes(mine, "list.json", b"it goes on");
    assert_eq!((played.from(OWN).as_str(), played.all("loaded/")), ("leafpeek", vec![]));
}

/// One from a file can have caused another one's end up to a minute after it left. So LeafPeek's own is not made to wait for that end.
#[test]
fn one_that_has_left_and_ended_is_still_the_suspect_when_leafpeek_s_own_ends() {
    for beside in [true, false] {
        let played = played();
        if beside {
            let channel = played.begins(&played.loads(&file("one", ""), false), "one");
            played.asks(vec!["remove_plugin".into(), "one".into(), true.into()]);
            assert!(!played.still_writes(channel, "a.txt", b"x"));
            played.step();
        }
        let mut channel = 1;
        for time in 0..3 {
            played.silent(channel, 5.0);
            let begun = [played.step(), played.step()].iter().flat_map(starts).collect::<Vec<_>>();
            // By itself it waits from the second end on
            if !beside && time == 1 {
                assert_eq!(begun, []);
                break;
            }
            channel = begun[0].1;
            played.says(channel, READY);
            played.draws(channel, "drawn");
        }
    }
}

/// The sentence is about the frame of that run, and LeafPeek's own runs in its place.
#[test]
fn that_the_browser_does_not_seem_to_start_it_is_not_said_of_leafpeek_s_own_after_it() {
    let played = played();
    played.loads(&file(OWN, ""), false);
    let theirs = starts(&played.leaves(1))[0].1;
    played.unstarted(theirs, true);
    played.time_is_over();
    assert!(played.problem(OWN).contains("does not seem to start it"), "{}", played.problem(OWN));
    played.gone(theirs, "could not start", "Error: no frame", &[]);
    played.step();
    let mine = played.begins(&played.step(), OWN);
    played.step();
    played.draws(mine, "drawn");
    assert_eq!((played.from(OWN).as_str(), on(&played, OWN), played.problem(OWN).as_str()), ("leafpeek", true, ""));
    assert_eq!(played.why_kept(OWN), (true, "Title of party_quester could not start: Error: no frame".to_owned()));
    // A late word of that frame says nothing of the one that runs now
    played.unstarted(theirs, true);
    assert_eq!(played.problem(OWN), "");
}

/// What the page's list says of one of LeafPeek's own plugins.
fn own_listed(played: &Played, name: &str) -> Json {
    let list = Json::parse(&played.call(vec!["plugins_from_files".into()])).unwrap();
    list.get("own").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).unwrap().clone()
}

fn starts_kept(played: &Played, name: &str, agreed: &[&str]) -> Told {
    let agreed: Vec<Json> = agreed.iter().map(|&one| one.into()).collect();
    played.asks(vec!["start_kept".into(), name.into(), agreed.into()])
}

/// The switch was turned after the plugins were loaded. No message to them holds a name before the player has agreed, and the page can ask.
#[test]
fn a_plugin_that_would_now_get_names_does_not_start_before_the_player_agrees() {
    let shops = |name: &str| file(name, "").replace("reads: []", "reads: [player_shop]");
    let hidden = played();
    hidden.begins(&hidden.loads(&shops("one"), false), "one");
    hidden.loads(&shops(OWN), false);
    hidden.begins(&hidden.leaves(1), OWN);

    let shown = Played::among(hidden.files.clone(), NamesOfOthers::Shown, &own(), 1, false);
    let step = shown.step();
    assert_eq!(shown.from(OWN), "leafpeek");
    let mine = shown.begins(&step, OWN);
    assert_eq!(starts(&shown.asks(vec!["apart".into(), true.into()])), []);
    shown.time_is_over();
    assert!(shown.problem("one").contains("is off: it would get more than you have agreed to"), "{}", shown.problem("one"));
    assert_eq!((on(&shown, "one"), strings(shown.kept("one").unwrap().get("asks"))), (false, vec!["names".to_owned()]));
    assert_eq!(starts(&shown.turns("one", true)), [], "the switch on its page does not get around the question");
    assert!(shown.why_kept(OWN).0);
    assert!(shown.page.borrow_mut().call(br#"["start_kept", "one", []]"#).unwrap_err().contains("more than you were told"));

    shown.begins(&starts_kept(&shown, "one", &["names"]), "one");
    assert_eq!((shown.problem("one").as_str(), strings(shown.kept("one").unwrap().get("asks"))), ("", vec![]));
    assert_eq!(starts(&starts_kept(&shown, OWN, &["names"])), [], "LeafPeek's own still saves");
    shown.begins(&shown.leaves(mine), OWN);
    assert_eq!(shown.from(OWN), "file");
}

#[test]
fn one_that_stands_aside_or_was_stopped_or_turned_off_starts_again_without_its_file() {
    let played = played();
    played.loads(&file(OWN, ""), false);
    let theirs = played.begins(&played.leaves(1), OWN);
    assert_eq!((own_listed(&played, OWN).get("replaced"), own_listed(&played, "market_analyzer").get("replaced")), (Some(&Json::Bool(true)), Some(&Json::Bool(false))));
    played.asks(vec!["go_back".into(), OWN.into()]);
    let mine = played.begins(&played.leaves(theirs), OWN);
    starts_kept(&played, OWN, &[]);
    let theirs = played.begins(&played.leaves(mine), OWN);
    assert_eq!((played.from(OWN).as_str(), played.why_kept(OWN)), ("file", (false, String::new())));
    // Pressed twice, it does not begin anew
    let told = starts_kept(&played, OWN, &[]);
    assert_eq!((starts(&told), ends(&told)), (vec![], vec![]));
    assert!(played.still_writes(theirs, "a.txt", b"x"));

    let one = played.begins(&played.loads(&file("one", ""), false), "one");
    played.turns("one", false);
    played.leaves(one);
    assert_eq!(played.kept("one").unwrap().get("on"), Some(&Json::Bool(false)));
    let one = played.begins(&starts_kept(&played, "one", &[]), "one");
    assert_eq!((played.kept("one").unwrap().get("on"), played.entry("one").get("started")), (Some(&Json::Bool(true)), Some(&Json::Bool(true))));
    played.gone(one, "could not start", "Error: no", &[]);
    played.step();
    played.time_is_over();
    let kept = played.kept("one").unwrap();
    assert_eq!(
        (kept.get("on"), kept.get("called"), kept.get("why")),
        (Some(&Json::Bool(false)), Some(&"Title of one".into()), Some(&"Title of one could not start: Error: no".into()))
    );
    played.begins(&starts_kept(&played, "one", &[]), "one");
    assert_eq!(played.why_kept("one"), (false, String::new()));
}

/// What the page "Manage plugins" goes by, which shows LeafPeek's own plugins too.
#[test]
fn the_list_says_of_each_plugin_whether_it_is_still_starting() {
    let played = played();
    let step = played.loads(&file("one", "database: true\n"), false);
    let [(_, channel)] = starts(&step)[..] else { panic!("one plugin starts") };
    let says = || played.kept("one").unwrap().get("starting").cloned();
    assert_eq!(says(), Some(Json::Bool(false)));
    played.guard_answers(channel, 4);
    assert_eq!(says(), Some(Json::Bool(true)));
    let list = Json::parse(&played.call(vec!["plugins_from_files".into()])).unwrap();
    assert_eq!(list.get("own").and_then(Json::list).unwrap()[0].get("starting"), Some(&Json::Bool(false)));
    played.says(channel, READY);
    assert_eq!(says(), Some(Json::Bool(false)));
}

#[test]
fn the_page_is_told_how_long_a_plugin_takes_for_its_drawings_once_it_has_drawn_ten_times() {
    let played = played();
    let channel = played.begins(&played.loads(&file("one", ""), false), "one");
    for drawing in 0..29 {
        let known = played.kept("one").unwrap().get("takes").and_then(Json::whole);
        assert_eq!(known, [None, Some(4), Some(30)][(drawing + 1) / 10], "after {} drawings", drawing + 1);
        played.step();
        played.later(if drawing < 9 { 0.004 } else { 0.0295 });
        played.draws(channel, "drawn");
    }
    assert_eq!((played.entry("one").get("takes"), played.entry("market_analyzer").get("takes")), (Some(&Json::Whole(30)), None));
}

/// Everything that would change a plugin from a file is refused, for those that are there and for new ones, and all kept files stay the same to the last byte.
#[test]
fn while_leafpeek_looks_no_plugin_from_a_file_is_loaded_replaced_set_back_started_or_removed() {
    // One of its own name, one in the place of LeafPeek's own, and one that has given such a place back
    let own = [own(), vec![file("progression_tracker", "")]].concat();
    let before = with_own(Arc::new(Memory::new(|| 0.0)), &own);
    assert_eq!(before.call(vec!["apart".into(), true.into()]), "");
    for name in ["other", OWN, "progression_tracker"] {
        before.loads(&file(name, ""), false);
    }
    before.asks(vec!["go_back".into(), "progression_tracker".into()]);
    let asked = |content: &str| {
        let look = before.looks_at(content);
        Json::from(Object::new().with("checksum", look.get("checksum").unwrap().clone()).with("agreed", look.get("new").unwrap().clone()).with("copy", false)).written()
    };
    let files: Vec<(String, String)> = ["third", "market_analyzer", "other", OWN].iter().map(|name| file(name, "on: false\n")).map(|content| (asked(&content), content)).collect();
    before.call(vec!["close".into()]);

    let played = Played::made(copied(&before), NamesOfOthers::Hidden, &own, 2, true, false);
    let loaded = played.all("loaded/");
    played.told(&played.call(vec!["look".into()]));
    assert_eq!(played.call(vec!["apart".into(), true.into()]), "");
    played.step();
    assert_eq!((played.from(OWN), played.kept("other").is_some(), played.why_kept("progression_tracker").0), ("file".to_owned(), true, true));
    let all = played.all("");
    assert_eq!(played.all("loaded/"), loaded);

    for (asked, content) in &files {
        assert_eq!(played.file_given("", content).unwrap_err(), ONLY_LOOKS);
        assert_eq!(played.file_given(asked, content).unwrap_err(), ONLY_LOOKS);
    }
    let refused = |call: Vec<Json>| played.page.borrow_mut().call(Json::List(call).written().as_bytes()).unwrap_err();
    assert_eq!(refused(vec!["go_back".into(), OWN.into()]), ONLY_LOOKS);
    assert_eq!(refused(vec!["start_kept".into(), "progression_tracker".into(), Json::List(Vec::new())]), ONLY_LOOKS);
    for (name, data) in ["other", OWN, "progression_tracker"].into_iter().flat_map(|name| [(name, false), (name, true)]) {
        assert_eq!(refused(vec!["remove_plugin".into(), name.into(), data.into()]), ONLY_LOOKS);
    }
    played.told(&played.call(vec!["handle".into()]));
    played.later(60.0);
    assert!([played.step(), played.step()].iter().all(|told| starts(told).is_empty()));
    assert_eq!(played.from(OWN), "file");
    played.call(vec!["close".into()]);
    assert_eq!(played.all(""), all);
}
