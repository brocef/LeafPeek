//! What a file repeats of what stands elsewhere, so that the two cannot part: the settings and drawings that the web library's tests show, and the facts by which a plugin's mark
//! tells what does not read.
//!
//! In place of `test_the_web_tests_copy_of_the_core_s_declarations_is_the_host_s`, `test_the_every_part_plugin_draws_all_ten_types` and
//! `test_the_web_tests_copy_of_the_kill_counter_s_panel_is_what_it_draws` in `tests/test_web_page.py`, and of
//! `test_a_mark_sends_the_facts_by_which_a_sentence_tells_parts_apart_and_no_others` in `tests/test_now.py`.

use std::collections::{BTreeMap, BTreeSet};
use std::path::PathBuf;
use std::sync::Arc;

use engine::subscriptions::Subscriptions;
use engine::view::Shown;
use files::{Files, Memory};
use host::core::{Host, Icons, Options, Reads, Subscribed};
use host::driven::InProgram;
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::plugins::Drawing;
use plugin::About;
use plugin::protocol::{Fact, Unread};
use telling::logs::Moment;
use types::Json;
use yaml::{Data, Item};

use crate::{read, top};

/// An engine that sees nothing.
struct Nothing(Subscriptions);

impl Reads for Nothing {
    fn now(&self) -> Shown {
        Shown::default()
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.0.subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

struct NoIcons;

impl Icons for NoIcons {
    fn turn(&self, _: bool) {}
    fn want(&self, _: &[i64]) {}
    fn versions(&self, _: &BTreeSet<i64>) -> Option<Vec<(i64, String)>> {
        None
    }
    fn png(&self, _: i64, _: &str) -> Option<Arc<[u8]>> {
        None
    }
    fn close(&self) {}
}

/// A host on the player's computer with icons and without plugins, whose pictures have no pace of their own.
fn host() -> Arc<Host> {
    let files: Arc<dyn Files> = Arc::new(Memory::new(|| 0.0));
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: files.clone(), now, clock: Arc::new(|| 0.0), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let options = Options {
        loaded: None,
        folder: PathBuf::from("/data"),
        settings_folder: None,
        home: PathBuf::from("/home"),
        manifests: Vec::new(),
        development: None,
        browser: false,
        local: true,
        checking: false,
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: Some(Arc::new(NoIcons)),
        starts: Arc::new(InProgram { makes: Box::new(|_, _| None), version: "0".to_owned(), files: files.clone(), time: Arc::new(|| 0.0) }),
        plugin_log: Box::new(|_, _| None),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Ok(Arc::new(Nothing(Subscriptions::new(engine::Log::default()))))),
        shelf: Shelf::plain(files, Arc::new(String::new)),
        log: logs.clone(),
        logs,
        clock: Arc::new(|| 0.0),
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
    };
    Host::new(options).unwrap_or_else(|why| panic!("{why:?}"))
}

fn of_the_web_tests(name: &str) -> Json {
    Json::parse(&read(&top().join("web/library/test/pages").join(name))).unwrap()
}

/// The settings page is tried with this file. After a change of `leafpeek/host/settings.yaml` it is written anew from what this prints.
#[test]
fn the_web_tests_copy_of_the_core_s_settings_is_the_host_s() {
    let view = host().view();
    let own = view.get("declarations").and_then(|all| all.get("core")).unwrap();
    assert!(own.list().is_some_and(|all| all.len() > 5));
    assert_eq!(of_the_web_tests("core-declarations.json"), *own, "the host's: {}", own.written());
}

/// The two panels that the web tests draw are as the host gives them to a page, but for one thing: an end of `clip` that is open is null in the file. The host refuses
/// that and leaves such an end out, and the web library reads both alike (`web/library/src/read/parts.ts`). So it is left out here first.
#[test]
fn the_web_tests_panels_are_ones_that_the_host_would_send() {
    let mut kinds = BTreeSet::new();
    for name in ["every-part.json", "kill-counter.json"] {
        let panel = Json::parse(&of_the_web_tests(name).written().replace(r#""clip": {"low": null, "#, r#""clip": {"#)).unwrap();
        let message = format!(r#"{{"type": "draw", "shapes": [], "panel": {}, "data": null}}"#, panel.written());
        let made = Drawing::of(&Json::parse(&message).unwrap(), &[]).unwrap_or_else(|why| panic!("{name}: {why}")).to_json();
        assert_eq!(made.get("panel"), Some(&panel), "{name}");
        kinds.extend(panel.list().unwrap().iter().filter_map(|part| part.get("type")?.text().map(str::to_owned)));
    }
    assert_eq!(kinds.into_iter().collect::<Vec<_>>(), ["chart", "chips", "input", "notice", "pairs", "progress", "row", "section", "stat", "table"]);
}

fn word(words: &Data, id: Option<usize>) -> Option<&str> {
    if let Item::Text(text) = words.get(id?) { Some(text) } else { None }
}

/// By each reader, the facts that LeafPeek's sentences name. {count} is no fact, and {item} stands for the fact `box`.
fn named() -> BTreeMap<String, BTreeSet<String>> {
    let words = yaml::load(&read(&top().join("leafpeek/reasons.yaml"))).unwrap();
    let mut found = BTreeMap::new();
    for &(name, panel) in words.pairs(words.value(words.root, "panels").unwrap()) {
        let reader = word(&words, words.value(panel, "reader")).or(word(&words, Some(name))).unwrap();
        let parts = if let Some(Item::List(parts)) = words.value(panel, "parts").map(|id| words.get(id)) { parts.as_slice() } else { &[] };
        let mut facts = BTreeSet::new();
        for &part in parts {
            let in_braces = word(&words, words.value(part, "say")).unwrap().split('{').skip(1).filter_map(|rest| rest.split('}').next());
            facts.extend(in_braces.chain(word(&words, words.value(part, "with"))).filter(|name| *name != "count").map(|name| if name == "item" { "box" } else { name }.to_owned()));
        }
        found.insert(reader.to_owned(), facts);
    }
    found
}

/// How the seller's name does not read: these tell which sentence is said, and it is one part all the same, so no mark needs them.
const ONE_PART: (&str, [&str; 2]) = ("player_shop", ["covered", "in_view"]);

/// Else two stats would be one, or a drawing with hundreds of parts of somebody's own reader would be too large.
#[test]
fn a_mark_sends_the_facts_by_which_a_sentence_tells_parts_apart_and_no_others() {
    let mut named = named();
    assert!(named.values().any(|facts| facts.len() > 1), "{named:?}");
    named.insert("somebody.names".to_owned(), BTreeSet::new());
    let all: BTreeSet<String> = named.values().flatten().cloned().chain(["line", "read", "why"].map(str::to_owned)).collect();
    for (reader, mut wanted) in named {
        if reader == ONE_PART.0 {
            assert!(ONE_PART.1.iter().all(|fact| wanted.remove(*fact)), "{wanted:?}");
        }
        let facts = all.iter().map(|name| (name.clone(), Fact::Whole(1))).collect();
        let mark = About::from(&Unread { reader: reader.clone(), part: "stat".to_owned(), code: "value_unread".to_owned(), facts, place: None });
        assert_eq!(mark.facts.into_iter().map(|(name, _)| name).collect::<BTreeSet<_>>(), wanted, "{reader}");
    }
}
