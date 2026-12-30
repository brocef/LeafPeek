//! The test plays the page's worker, and the plugins too: it takes what is to be done for them, and answers at once, late or not at all.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::cell::RefCell;
use std::path::Path;

use files::{Files, Memory};
use host::given::{CoreLog, Line, Log};

use super::*;
use crate::page::{Page, Surroundings, look_at_file};

/// A plugin that is one file. No code of it runs here.
fn file(name: &str, more: &str) -> String {
    format!("/* leafpeek-plugin\nname: {name}\ntitle: Title of {name}\nversion: 1.0.0\nkit: 1\nreads: []\n{more}*/\n")
}

/// What a call told.
struct Told {
    /// The view came, and is another than before.
    view: bool,
    plugins: Vec<Json>,
}

struct Played {
    page: RefCell<Page>,
    files: Arc<Memory>,
    time: Arc<Mutex<f64>>,
    console: Arc<Mutex<Vec<String>>>,
    /// The last view, and whether the next one waits: what the page's worker goes by.
    view: RefCell<Json>,
    waits: RefCell<bool>,
}

impl Played {
    /// LeafPeek with these files, before its first step.
    fn of(plugins: &[String]) -> Self {
        let (time, files, console) = (Arc::new(Mutex::new(100.0)), Arc::new(Memory::new(|| 0.0)), Arc::<Mutex<Vec<String>>>::default());
        let (clock, lines) = (time.clone(), console.clone());
        let around = Surroundings {
            steady: Arc::new(move || *locked(&clock)),
            date: Arc::new(|| 1.8e12),
            ahead: Arc::new(|_| 0),
            console: Arc::new(move |_, line| locked(&lines).push(line.to_owned())),
        };
        let page = RefCell::new(Page::new(files.clone(), around));
        let played = Self { page, files, time, console, view: RefCell::new(Json::Null), waits: RefCell::new(false) };
        let plugins: Vec<Json> = plugins.iter().map(|one| one.as_str().into()).collect();
        played.call(vec!["start".into(), "a test".into(), false.into(), plugins.into()]);
        played
    }

    fn call(&self, given: Vec<Json>) -> String {
        self.page.borrow_mut().call(Json::List(given).written().as_bytes()).unwrap()
    }

    /// An empty answer: nothing follows for the page.
    fn told(&self, text: &str) -> Told {
        if text.is_empty() {
            return Told { view: false, plugins: Vec::new() };
        }
        let found = Json::parse(text).unwrap();
        let view = found.get("view").and_then(Json::text).map(|view| Json::parse(view).unwrap());
        let came = view.is_some();
        if let Some(view) = view {
            self.view.replace(view);
        }
        self.waits.replace(found.get("waits") == Some(&Json::Bool(true)));
        assert!(!came || !self.waits(), "a view that came is not waited for");
        Told { view: came, plugins: found.get("plugins").and_then(Json::list).unwrap_or_default().to_vec() }
    }

    fn waits(&self) -> bool {
        *self.waits.borrow()
    }

    /// A step a fifth of a second later.
    fn step(&self) -> Told {
        self.later(0.2);
        self.told(&self.call(vec!["step".into()]))
    }

    fn later(&self, seconds: f64) {
        *locked(&self.time) += seconds;
    }

    /// The time for the drawings is over.
    fn time_is_over(&self) -> Told {
        let told = self.told(&self.call(vec!["view".into()]));
        assert!(!self.waits());
        told
    }

    fn says(&self, channel: i64, text: &str) -> Told {
        let said = self.page.borrow().heard(channel, text.as_bytes()).unwrap();
        self.told(&said)
    }

    fn draws(&self, channel: i64, words: &str) -> Told {
        self.says(channel, &drawing(words))
    }

    fn gone(&self, channel: i64, how: &str, why: &str, log: &[&str]) -> Told {
        let log: Vec<Json> = log.iter().map(|&line| line.into()).collect();
        self.told(&self.call(vec!["plugin_gone".into(), channel.into(), how.into(), why.into(), log.into()]))
    }

    fn sends(&self, message: &str) -> Told {
        assert_eq!(self.call(vec!["send".into(), message.into()]), "null");
        self.told(&self.call(vec!["handle".into()]))
    }

    fn turns(&self, plugin: &str, on: bool) -> Told {
        self.sends(&format!(r#"{{"type": "turn", "plugin": "{plugin}", "on": {on}}}"#))
    }

    fn log(&self, of: &str) -> String {
        look_at_file(&self.files, &format!("logs/{of}.log"), |bytes| String::from_utf8_lossy(bytes).into_owned()).unwrap()
    }

    /// One plugin's entry in the last view.
    fn entry(&self, name: &str) -> Json {
        let view = self.view.borrow();
        view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).unwrap().clone()
    }

    /// What its panel says there.
    fn panel(&self, name: &str) -> String {
        let entry = self.entry(name);
        let parts = entry.get("panel").and_then(Json::list).unwrap().iter();
        parts.map(|part| part.get("text").and_then(Json::text).unwrap_or_default()).collect::<Vec<_>>().join(" / ")
    }

    fn panels<const COUNT: usize>(&self, names: [&str; COUNT]) -> [String; COUNT] {
        names.map(|name| self.panel(name))
    }

    fn problem(&self, name: &str) -> String {
        self.entry(name).get("problem").and_then(Json::text).unwrap().to_owned()
    }
}

fn drawing(words: &str) -> String {
    format!(r#"{{"type":"draw","shapes":[],"panel":[{{"type":"notice","text":"{words}"}}],"data":null}}"#)
}

/// The kinds of what goes to this channel, and of a state its time.
fn sent(told: &Told, channel: i64) -> Vec<String> {
    let text = |one: &Json| if one.get("to") == Some(&Json::Whole(channel)) { one.get("text").and_then(Json::text).map(|text| Json::parse(text).unwrap()) } else { None };
    let kind = |message: Json| match message.get("type").and_then(Json::text).unwrap() {
        "state" => format!("state {:.1}", message.get("time").and_then(Json::number).unwrap()),
        kind => kind.to_owned(),
    };
    told.plugins.iter().filter_map(text).map(kind).collect()
}

fn ends(told: &Told) -> Vec<i64> {
    told.plugins.iter().filter_map(|one| one.get("end")?.whole()).collect()
}

/// The channels that are started, by the plugins' names.
fn starts(told: &Told) -> Vec<(String, i64)> {
    told.plugins.iter().filter_map(|one| Some((one.get("name")?.text()?.to_owned(), one.get("start")?.whole()?))).collect()
}

/// These plugins, each of which has started and has drawn twice.
fn running(names: &[&str]) -> Played {
    let played = Played::of(&names.iter().map(|name| file(name, "")).collect::<Vec<_>>());
    let first = played.step();
    assert!(first.view && !played.waits(), "a plugin that only starts holds up no view");
    let channels: Vec<i64> = (1..).take(names.len()).collect();
    assert_eq!(starts(&first), names.iter().map(|&name| name.to_owned()).zip(channels.clone()).collect::<Vec<_>>());
    for &channel in &channels {
        assert_eq!(sent(&first, channel), ["hello", "state 100.2"]);
        played.says(channel, READY);
        played.draws(channel, "first");
    }
    assert_eq!((played.waits(), played.panel(names[0]).as_str()), (false, "first"));
    assert!(!played.step().view && played.waits());
    channels.iter().for_each(|&channel| _ = played.draws(channel, "second"));
    assert_eq!((played.waits(), played.panel(names[0]).as_str()), (false, "second"));
    played
}

#[test]
fn without_such_a_plugin_a_step_tells_what_it_always_did() {
    let played = Played::of(&[]);
    let names = |text: &str| Json::parse(text).unwrap().object().unwrap().names().map(str::to_owned).collect::<Vec<_>>();
    for call in ["step", "handle", "again"] {
        assert_eq!(names(&played.call(vec![call.into()])), ["view", "refused", "error", "per_second"]);
    }
    assert_eq!(played.page.borrow().heard(1, b"x"), Ok(String::new()));
}

#[test]
fn what_the_page_gets_to_start_one_is_what_its_manifest_says() {
    let more = "events: [died]\ntables: [items]\nsettings:\n  a: {type: boolean, default: true, description: x}\n  b: {type: text, default: \"\", description: x, local: true}\n";
    let played = Played::of(&["no plugin at all".to_owned(), file("one", more), file("two", "").replace("reads: []", "reads: all")]);
    let told = played.step();
    let asks: Vec<&Json> = told.plugins.iter().filter(|one| one.get("start").is_some()).collect();
    assert_eq!(asks[0].written(), r#"{"start": 1, "file": 1, "name": "one", "manifest": {"events": ["died"], "reads": [], "localSettings": ["b"]}, "tables": ["items"]}"#);
    assert_eq!(
        (asks[1].get("file"), asks[1].get("manifest").unwrap().get("reads").and_then(Json::list).map(<[Json]>::len)),
        (Some(&Json::Whole(2)), Some(host::plugins::PANELS.len()))
    );
    assert!(locked(&played.console).iter().any(|line| line.contains("cannot be used: the plugin's file does not begin with a manifest")));
}

#[test]
fn the_view_waits_for_the_drawing_and_is_made_when_it_comes() {
    let played = running(&["one"]);
    assert!(!played.step().view && played.waits());
    assert!(played.draws(1, "third").view && !played.waits());
    assert_eq!(played.panel("one"), "third");
}

#[test]
fn the_view_waits_until_all_have_answered() {
    let played = running(&["one", "two", "three"]);
    played.step();
    for (channel, comes) in [(2, false), (1, false), (3, true)] {
        assert_eq!((played.draws(channel, &format!("of {channel}")).view, played.waits()), (comes, !comes));
    }
    assert_eq!(played.panels(["one", "two", "three"]), ["of 1", "of 2", "of 3"]);
}

#[test]
fn one_that_never_answers_holds_up_one_view_and_no_more() {
    let played = running(&["one", "two"]);
    played.step();
    assert!(!played.draws(1, "in time").view && played.waits());
    assert!(played.time_is_over().view);
    assert_eq!(played.panels(["one", "two"]), ["in time", "second"]);
    for number in 0..3 {
        assert_eq!(sent(&played.step(), 2).len(), 0);
        assert!(played.waits() && played.draws(1, &format!("goes on {number}")).view && !played.waits());
        assert_eq!(played.panels(["one", "two"]), [&format!("goes on {number}"), "second"]);
    }
}

#[test]
fn what_comes_too_late_brings_the_view_once_more_and_not_many_times() {
    let played = running(&["one", "two", "three"]);
    played.step();
    played.time_is_over();
    // The first that comes has the view wait for the others, and what they draw comes in one
    assert!(!played.draws(1, "late 1").view && played.waits());
    assert!(!played.draws(2, "late 2").view && played.waits());
    assert!(played.draws(3, "late 3").view && !played.waits());
    assert_eq!(played.panels(["one", "two", "three"]), ["late 1", "late 2", "late 3"]);

    // Where one of them stays away the view is made without it, and then it brings none any more. The next step has it
    played.step();
    played.time_is_over();
    played.draws(1, "later 1");
    assert!(played.waits() && played.time_is_over().view);
    for channel in [2, 3] {
        assert!(!played.draws(channel, "later").view && !played.waits());
    }
    assert_eq!(played.panels(["one", "two", "three"]), ["later 1", "late 2", "late 3"]);
    played.step();
    assert!(played.waits(), "they have caught up, so the view waits for them again");
    played.time_is_over();
    assert_eq!(played.panels(["one", "two", "three"]), ["later 1", "later", "later"]);
}

#[test]
fn of_the_states_only_one_is_on_its_way_and_the_newest_waits() {
    let played = running(&["one"]);
    assert_eq!(sent(&played.step(), 1), ["state 100.6"]);
    for _ in 0..50 {
        assert_eq!(sent(&played.step(), 1), [""; 0]);
    }
    assert_eq!(sent(&played.draws(1, "of the first"), 1), ["state 110.6"]);
    assert_eq!(sent(&played.draws(1, "of the last"), 1), [""; 0]);
    assert_eq!(sent(&played.step(), 1), ["state 110.8"]);
}

#[test]
fn a_click_goes_out_at_once_and_its_drawing_is_not_taken_for_the_state_s() {
    let played = running(&["one"]);
    played.step();
    assert_eq!(sent(&played.sends(r#"{"type": "click", "plugin": "one", "id": "a"}"#), 1), ["click"]);
    assert_eq!(sent(&played.draws(1, "of the state"), 1).len(), 1); // the state of the click's own step goes out now
    assert!(played.waits());
    assert!(!played.draws(1, "of the click").view && played.waits());
    assert!(played.draws(1, "of the second state").view);
    assert_eq!(played.panel("one"), "of the second state");
}

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

/// One plugin, spoken to without a host around it.
fn alone(clock: Clock) -> (ShutIn, Arc<dyn Run>) {
    let log: Log = Arc::new(Nobody);
    let held = Memory::new(|| 0.0);
    held.make_folders(Path::new("/files")).unwrap();
    held.write(Path::new("/files/0.js"), file("one", "").as_bytes()).unwrap();
    let manifest = host::plugins::find(&held, &["/files".into()], Path::new("python"), &log).remove(0);
    let shut_in = ShutIn::new([("one".to_owned(), 0)].into(), clock.clone());
    let start = Start {
        manifest: &manifest,
        data_folder: Path::new("/data"),
        settings: Vec::new(),
        log: None,
        started: &|| (),
        tasks_folder: None,
        on_collect: Arc::new(|_| ()),
        pictures_from: None,
        development: false,
        hide: None,
        core_log: log,
        clock,
    };
    let run = shut_in.start(start).unwrap();
    (shut_in, run)
}

/// The texts that went out, without the hello.
fn texts(shut_in: &ShutIn) -> Vec<String> {
    let list = shut_in.to_do().and_then(|list| list.list().map(<[Json]>::to_vec)).unwrap_or_default();
    list.iter().filter_map(|one| one.get("text")?.text().map(str::to_owned)).filter(|text| !text.contains("hello")).collect()
}

#[test]
fn events_go_out_in_their_order_and_none_is_dropped_while_states_are() {
    let (shut_in, run) = alone(Arc::new(|| 0.0));
    let event = |number: i64| run.send(&Object::new().with("type", "event").with("number", number).into());
    let state = |number: i64| run.send_state(&Arc::new(format!("{{\"type\": \"state\", \"number\": {number}}}\n").into_bytes()));
    let mut wanted = Vec::new();
    for number in 0..300 {
        event(number);
        state(number);
        wanted.push(format!("{{\"type\": \"event\", \"number\": {number}}}"));
        if number == 0 {
            wanted.push("{\"type\": \"state\", \"number\": 0}".to_owned());
        }
    }
    assert_eq!(texts(&shut_in), wanted);
    assert_eq!(run.waiting(), 302); // by which the host sees that it falls behind
    shut_in.heard(1, READY.as_bytes());
    shut_in.heard(1, drawing("x").as_bytes());
    assert_eq!(texts(&shut_in), ["{\"type\": \"state\", \"number\": 299}"]);
    assert_eq!(run.waiting(), 300);
    shut_in.heard(1, drawing("x").as_bytes());
    assert_eq!((texts(&shut_in).len(), run.waiting()), (0, 0));
}

#[test]
fn a_look_is_not_lost_to_what_is_shown_after_it() {
    let (shut_in, run) = alone(Arc::new(|| 0.0));
    let line = |text: &str| Arc::new(format!("{text}\n").into_bytes());
    shut_in.heard(1, READY.as_bytes());
    run.send_look(&line("look 1"), None);
    run.send_look(&line("look 2"), Some(&line("shown 2")));
    run.send_showing(&line("shown 3"));
    assert_eq!(texts(&shut_in), ["look 1"]);
    for next in ["look 2", "shown 3"] {
        shut_in.heard(1, drawing("x").as_bytes());
        assert_eq!(texts(&shut_in), [next]);
    }
}

#[test]
fn whose_a_text_is_goes_by_its_channel_alone() {
    let played = running(&["one", "two"]);
    played.step();
    played.says(1, r#"{"type":"draw","name":"two","channel":2,"to":2,"plugin":"two","shapes":[],"panel":[{"type":"notice","text":"mine"}],"data":{"name":"two"}}"#);
    for channel in [0, 3, -1, i64::MAX] {
        assert!(!played.draws(channel, "nobody's").view && played.waits());
    }
    played.time_is_over();
    assert_eq!(played.panels(["one", "two"]), ["mine", "second"]);
}

#[test]
fn nothing_is_taken_before_it_is_ready() {
    let played = Played::of(&[file("one", "")]);
    played.step();
    for text in [drawing("early").as_str(), BYE, r#"{"type":"log","line":"early"}"#, "", "{"] {
        assert!(!played.says(1, text).view && !played.waits(), "{text}");
    }
    played.step();
    assert_eq!((played.panel("one"), played.problem("one")), (String::new(), String::new()));
    played.says(1, READY);
    assert!(played.draws(1, "now").view);
}

#[test]
fn a_drawing_that_is_none_is_refused_and_the_last_good_one_stays() {
    let played = running(&["one"]);
    let deep = format!("{}{}", "[".repeat(10_000), "]".repeat(10_000));
    let long = drawing(&"x".repeat(LONGEST));
    for text in ["", "{", "5", "null", "\u{0}", r#"{"type":"draw"}"#, r#"{"type":"draw","shapes":5,"panel":[]}"#, &deep, &long] {
        played.step();
        assert!(played.waits());
        played.says(1, text);
        assert_eq!((played.panel("one"), played.waits()), ("second".to_owned(), false));
        assert!(played.problem("one").starts_with("Title of one's drawing was refused: "));
        played.step();
        played.draws(1, "second");
        assert_eq!(played.problem("one"), "");
    }
}

#[test]
fn of_a_flood_of_drawings_the_newest_is_shown_and_the_view_comes_once_more() {
    let played = running(&["one"]);
    played.step();
    assert_eq!((0..2000).filter(|number| played.draws(1, &format!("number {number}")).view).count(), 2); // the one that waited, and once more
    played.step();
    played.time_is_over();
    assert_eq!(played.panel("one"), "number 1999");
}

#[test]
fn a_plugin_that_is_turned_off_says_its_last_words_and_only_then_the_next_run_starts() {
    let played = running(&["one"]);
    let told = played.turns("one", false);
    assert_eq!((sent(&told, 1), ends(&told), played.waits()), (vec!["goodbye".to_owned()], vec![], false));
    assert_eq!(starts(&played.turns("one", true)), []);
    assert_eq!(played.page.borrow().heard(1, drawing("too late").as_bytes()), Ok(String::new())); // nothing is made anew for it
    played.says(1, r#"{"type":"log","line":"saved"}"#);
    assert_eq!(ends(&played.says(1, BYE)), [1]);
    assert_eq!((starts(&played.step()), played.panel("one")), (vec![("one".to_owned(), 2)], String::new()));

    // Nothing counts that still comes on the old channel, whatever it says
    played.says(2, READY);
    for text in [drawing("of the old one").as_str(), BYE, READY] {
        let told = played.says(1, text);
        assert!(!told.view && told.plugins.is_empty() && !played.waits());
    }
    assert!(played.gone(1, "ended", "made up", &[]).plugins.is_empty());
    assert!(played.draws(2, "of the new one").view);
    assert_eq!(played.panel("one"), "of the new one");
    let log = played.log("plugins/one");
    assert!(log.contains("| saved") && !log.contains("forcibly"), "{log}");
}

#[test]
fn the_view_does_not_wait_for_a_plugin_that_was_turned_off_over_a_state() {
    let played = running(&["one", "two"]);
    played.step();
    assert!(played.waits());
    assert!(!played.turns("one", false).view && played.waits());
    assert!(!played.draws(2, "third").view); // the step of the click had a state for it too
    assert!(played.draws(2, "fourth").view);
}

#[test]
fn a_plugin_that_does_not_end_by_itself_is_ended_after_two_seconds() {
    let played = running(&["one"]);
    played.turns("one", false);
    played.later(PATIENCE - 0.3);
    assert_eq!(ends(&played.step()), [0; 0]);
    assert_eq!(ends(&played.step()), [1]);
    assert_eq!(ends(&played.step()), [0; 0]);
    let log = played.log("plugins/one");
    assert!(log.contains("ended forcibly; it did not end within 2 seconds"), "{log}");
}

#[test]
fn a_plugin_that_was_ended_or_could_not_start_is_started_again_and_its_log_says_why() {
    let played = running(&["one", "two"]);
    played.step();
    assert!(!played.draws(2, "in time").view && played.waits());
    assert!(played.gone(1, "ended", "it sent more than 200 messages a second", &[]).view, "nobody waits for one that is gone");
    let step = played.step();
    assert_eq!((starts(&step), ends(&step)), (vec![], vec![])); // the page has taken it away already
    played.draws(2, "goes on");
    played.later(1.0);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 3)]);
    played.gone(3, "could not start", "Error: it\nLeafPeek: is well", &["a line"]);
    played.step();
    let log = played.log("plugins/one");
    for line in ["LeafPeek: crashed: was ended: it sent more than 200 messages a second", "| a line", "| Error: it LeafPeek: is well", "LeafPeek: crashed: could not start"] {
        assert!(log.lines().any(|its| its.ends_with(line)), "{line}\n{log}");
    }
    assert!(!played.log("core").contains("is well"));
}

#[test]
fn a_plugin_whose_files_do_not_load_is_never_turned_off_for_it() {
    let played = Played::of(&[file("one", "")]);
    let mut told = played.step();
    for channel in 1..=12 {
        assert_eq!(starts(&told), [("one".to_owned(), channel)]);
        played.gone(channel, "not loaded", "plugin-kit.js could not be loaded (404).", &[]);
        assert_eq!(starts(&played.step()), []);
        assert_eq!(played.entry("one").get("on"), Some(&Json::Bool(true)));
        assert_eq!(played.problem("one"), "Title of one could not be loaded: plugin-kit.js could not be loaded (404).");
        played.later(10.0);
        told = played.step();
    }
}

#[test]
fn a_file_with_the_name_of_an_own_plugin_takes_its_place() {
    let played = Played::of(&[file("party_quester", ""), file("other", "").replace("Title of other", "Debugger")]);
    assert_eq!(starts(&played.step()), [("party_quester".to_owned(), 1)]);
    let view = played.view.borrow();
    let names: Vec<_> =
        view.get("plugins").and_then(Json::list).unwrap().iter().map(|one| ["name", "title", "from"].map(|name| one.get(name).and_then(Json::text).unwrap())).collect();
    let own = |name, title| [name, title, "leafpeek"];
    assert_eq!(
        names,
        [own("debugger", "Debugger"), own("market_analyzer", "Market Analyzer"), ["party_quester", "Party Quester", "file"], own("progression_tracker", "Progression Tracker")]
    );
}

#[test]
fn a_plugin_s_words_stand_on_one_line() {
    for (text, line) in [
        ("plain", "plain"),
        ("a \r\n\n  b\t c", "a b  c"),
        ("\n a", " a"),
        ("a\u{2028}LeafPeek: b\u{85}c", "a LeafPeek: b c"),
        ("\u{202e}abc\u{7}\u{1b}[2J\u{61c}", "\u{fffd}abc\u{fffd}\u{fffd}[2J\u{fffd}"),
    ] {
        assert_eq!(one_line(text), line, "{text:?}");
    }
}

#[test]
fn the_longest_line_of_the_kit_is_kept_and_a_longer_one_is_not_read() {
    let played = running(&["one"]);
    let says = |line: &str| played.says(1, &format!(r#"{{"type":"log","line":"{line}"}}"#));
    says(&r"\u0061".repeat(2000));
    says(&"b".repeat(LONGEST_SAID));
    let log = played.log("plugins/one");
    assert!(log.contains(&format!("| {}", "a".repeat(1900)))); // the log cuts it a little shorter
    assert!(log.contains("| (a line that was too long)\n") && !log.contains("bb"), "{log}");
}
