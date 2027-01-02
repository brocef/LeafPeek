//! The test plays the page's worker, and the plugins too: it takes what is to be done for them, and answers at once, late or not at all.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod databases;
mod loaded;
mod slow_start;
mod started_anew;

use std::cell::RefCell;
use std::path::Path;

use files::{Files, Memory};
use host::given::{CoreLog, Line, Log};
use host::plugins::{NAMES_OF_OTHERS, NamesOfOthers};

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
        Self::with(plugins, 0, false)
    }

    /// The first `ours` of them come with LeafPeek. `anew`: this one takes the place of one that broke.
    fn with(plugins: &[String], ours: i64, anew: bool) -> Self {
        Self::among(Arc::new(Memory::new(|| 0.0)), NAMES_OF_OTHERS, plugins, ours, anew)
    }

    /// The first `ours` of them come with LeafPeek, which only looks at what is kept.
    fn looking(plugins: &[String], ours: i64) -> Self {
        let played = Self::made(Arc::new(Memory::new(|| 0.0)), NAMES_OF_OTHERS, plugins, ours, true, false);
        played.told(&played.call(vec!["look".into()]));
        played
    }

    /// The same with files that LeafPeek had kept before.
    fn among(files: Arc<Memory>, names: NamesOfOthers, plugins: &[String], ours: i64, anew: bool) -> Self {
        Self::made(files, names, plugins, ours, false, anew)
    }

    fn made(files: Arc<Memory>, names: NamesOfOthers, plugins: &[String], ours: i64, checking: bool, anew: bool) -> Self {
        let (time, console) = (Arc::new(Mutex::new(100.0)), Arc::<Mutex<Vec<String>>>::default());
        let (clock, lines) = (time.clone(), console.clone());
        let around = Surroundings {
            steady: Arc::new(move || *locked(&clock)),
            date: Arc::new(|| 1.8e12),
            ahead: Arc::new(|_| 0),
            console: Arc::new(move |_, line| locked(&lines).push(line.to_owned())),
        };
        let mut page = Page::new(files.clone(), around);
        page.names = names;
        let page = RefCell::new(page);
        let played = Self { page, files, time, console, view: RefCell::new(Json::Null), waits: RefCell::new(false) };
        let plugins: Vec<Json> = plugins.iter().map(|one| one.as_str().into()).collect();
        played.call(vec!["start".into(), "a test".into(), checking.into(), plugins.into(), (0..ours).map(Json::from).collect::<Json>(), anew.into()]);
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

    fn silent(&self, channel: i64, seconds: f64) {
        self.told(&self.call(vec!["plugin_gone".into(), channel.into(), "silent".into(), Json::Null, Vec::<Json>::new().into(), seconds.into()]));
    }

    /// Its guard answers so many questions, one a second, while LeafPeek goes on. All that the page is told meanwhile.
    fn guard_answers(&self, channel: i64, times: usize) -> Vec<Json> {
        let answer = |_| {
            assert_eq!(self.call(vec!["guard_answered".into(), channel.into()]), "");
            self.later(0.8);
            self.step().plugins
        };
        (0..times).flat_map(answer).collect()
    }

    /// The page's worker says that the browser does not seem to start its frame, or does so after all.
    fn unstarted(&self, channel: i64, is: bool) {
        assert_eq!(self.call(vec!["plugin_unstarted".into(), channel.into(), is.into()]), "");
        self.step();
    }

    fn sends(&self, message: &str) -> Told {
        assert_eq!(self.call(vec!["send".into(), message.into()]), "null");
        self.told(&self.call(vec!["handle".into()]))
    }

    fn turns(&self, plugin: &str, on: bool) -> Told {
        self.sends(&format!(r#"{{"type": "turn", "plugin": "{plugin}", "on": {on}}}"#))
    }

    fn log(&self, of: &str) -> String {
        look_at_file(&self.files, &format!("logs/{of}.log"), 0, |bytes| String::from_utf8_lossy(bytes).into_owned()).unwrap()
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
    running_with(names, 0)
}

/// The same, where the first `ours` come with LeafPeek.
fn running_with(names: &[&str], ours: i64) -> Played {
    running_where(NAMES_OF_OTHERS, names, ours)
}

/// The same, where this is what plugins from files get of other players' names. They get any only where they ask for them.
fn running_where(shown: NamesOfOthers, names: &[&str], ours: i64) -> Played {
    let reads = if shown == NamesOfOthers::Shown { "reads: [player_shop]" } else { "reads: []" };
    let files: Vec<String> = names.iter().map(|name| file(name, "").replace("reads: []", reads)).collect();
    let played = Played::among(Arc::new(Memory::new(|| 0.0)), shown, &files, ours, false);
    let channels: Vec<i64> = (1..).take(names.len()).collect();
    let all: Vec<(String, i64)> = names.iter().map(|&name| name.to_owned()).zip(channels.clone()).collect();
    // Those from files start once ours have drawn
    let ours = all.iter().take(ours as usize).cloned().collect::<Vec<_>>();
    let mut begun: Vec<(String, i64)> = Vec::new();
    for starting in [ours.as_slice(), all.get(ours.len()..).unwrap_or_default()].into_iter().filter(|starting| !starting.is_empty()) {
        let step = played.step();
        for (_, channel) in &begun {
            played.draws(*channel, "first");
        }
        assert!(!played.waits(), "a plugin that only starts holds up no view");
        assert_eq!(starts(&step), starting);
        for (name, channel) in starting {
            assert_eq!(sent(&step, *channel).first().map(String::as_str), Some("hello"));
            assert!(sent(&step, *channel).get(1).is_some_and(|sent| sent.starts_with("state")), "{name}");
            played.says(*channel, READY);
            played.draws(*channel, "first");
        }
        played.time_is_over();
        begun.extend(starting.iter().cloned());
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
    let played = Played::of(&["no plugin at all".to_owned(), file("one", more), file("two", "database: true\n").replace("reads: []", "reads: all")]);
    let told = played.step();
    let asks: Vec<&Json> = told.plugins.iter().filter(|one| one.get("start").is_some()).collect();
    assert_eq!(
        asks[0].written(),
        r#"{"start": 1, "file": 1, "name": "one", "manifest": {"events": ["died"], "reads": [], "localSettings": ["b"]}, "tables": ["items"], "room": 5000000, "most": 1000000}"#
    );
    assert_eq!(
        (asks[1].get("file"), asks[1].get("manifest").unwrap().get("reads").and_then(Json::list).map(<[Json]>::len)),
        (Some(&Json::Whole(2)), Some(host::plugins::PANELS.len()))
    );
    // By this word alone the page gives a plugin SQLite's program
    assert_eq!(asks[1].get("manifest").unwrap().get("database"), Some(&Json::Bool(true)));
    assert!(locked(&played.console).iter().any(|line| line.contains("cannot be used: the plugin's file does not begin with a manifest")));
}

/// Three times as much as this may come from a plugin within 10 seconds. So only LeafPeek's own gets the room of a large database there.
#[test]
fn only_one_of_leafpeek_s_own_with_a_database_may_hand_over_as_much_as_a_large_database() {
    for (ours, more, room) in [(1, "database: true\n", 185_000_000), (1, "", 5_000_000), (0, "database: true\n", 5_000_000), (0, "", 5_000_000)] {
        let played = Played::among(Arc::new(Memory::new(|| 0.0)), NAMES_OF_OTHERS, &[file("one", more)], ours, false);
        let told = played.step();
        let asks = told.plugins.iter().find(|one| one.get("start").is_some()).unwrap();
        assert_eq!(asks.get("room"), Some(&Json::Whole(room)), "{ours} {more}");
    }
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

/// A plugin that only starts holds up no view. So of two that start together the first one's drawing brings one more view, and the other's is in that of the next step.
#[test]
fn of_two_that_start_together_the_second_one_s_first_drawing_is_in_the_next_step_s_view() {
    let played = Played::of(&[file("one", ""), file("two", "")]);
    let step = played.step();
    assert_eq!((step.view, starts(&step).len()), (true, 2));
    for (channel, comes) in [(1, true), (2, false)] {
        played.says(channel, READY);
        assert_eq!((played.draws(channel, "first").view, played.waits()), (comes, false), "{channel}");
    }
    assert_eq!(played.panels(["one", "two"]), ["first", ""]);
    played.step();
    played.time_is_over();
    assert_eq!(played.panels(["one", "two"]), ["first", "first"]);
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
    alone_with(clock, None)
}

fn alone_with(clock: Clock, writes: Option<Arc<dyn PluginLog>>) -> (ShutIn, Arc<dyn Run>) {
    let log: Log = Arc::new(Nobody);
    let held = Memory::new(|| 0.0);
    held.make_folders(Path::new("/files")).unwrap();
    held.write(Path::new("/files/0.js"), file("one", "").as_bytes()).unwrap();
    let manifest = host::plugins::find(&held, &["/files".into()], Path::new("python"), &log).remove(0);
    let files = Arc::new(Memory::new(|| 0.0));
    let room = Arc::new(AllRoom::new(files.clone(), Path::new("/")));
    let loaded = Arc::new(Loaded::new(files.clone(), Path::new("/"), room.clone(), NAMES_OF_OTHERS, Vec::new()));
    let shut_in = ShutIn::new([(("one".to_owned(), false), 0)].into(), loaded, files, room, clock.clone(), Arc::new(|moment| moment.to_string()));
    let start = Start {
        manifest: &manifest,
        data_folder: Path::new("/data"),
        settings: Vec::new(),
        log: writes,
        started: &|| (),
        tasks_folder: None,
        on_collect: Arc::new(|_| ()),
        pictures_from: None,
        development: false,
        hide: None,
        was_anew: false,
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

fn on(played: &Played, name: &str) -> bool {
    played.entry(name).get("on") == Some(&Json::Bool(true))
}

fn again(played: &Played, name: &str) -> Option<i64> {
    played.entry(name).get("started_again").and_then(Json::whole)
}

#[test]
fn a_plugin_from_a_file_that_was_ended_waits_45_seconds_and_is_off_after_the_third_time() {
    let played = running(&["one", "two"]);
    played.step();
    assert!(!played.draws(2, "in time").view && played.waits());
    assert!(played.gone(1, "ended", "it sent more than 200 messages a second", &[]).view, "nobody waits for one that is gone");
    let step = played.step();
    assert_eq!((starts(&step), ends(&step)), (vec![], vec![])); // the page has taken it away already
    for channel in [3, 4] {
        played.later(44.7);
        assert_eq!(starts(&played.step()), []);
        assert_eq!(starts(&played.step()), [("one".to_owned(), channel)]);
        played.gone(channel, "ended", "it sent more than 200 messages a second", &[]);
        played.step();
    }
    played.time_is_over();
    assert_eq!(
        (on(&played, "one"), played.problem("one").as_str(), again(&played, "one")),
        (false, format!("Title of one was ended: it sent more than 200 messages a second, and was turned off. {}", loaded::MAY_GO_ON).as_str(), Some(2))
    );
    assert_eq!((on(&played, "two"), again(&played, "two")), (true, None));
    let log = played.log("plugins/one");
    for line in
        ["LeafPeek: crashed: was ended: it sent more than 200 messages a second", "LeafPeek: starting it again in 45 seconds", "LeafPeek: turned off after 3 ends in 10 minutes"]
    {
        assert!(log.lines().any(|its| its.ends_with(line)), "{line}\n{log}");
    }
    // The player turns it on, and it counts anew. What is left of the run that was ended just now has its 45 seconds first
    assert_eq!(starts(&played.turns("one", true)), []);
    played.later(45.0);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 5)]);
}

#[test]
fn one_that_could_not_start_is_off_and_its_page_and_its_log_say_why() {
    let played = running_with(&["ours", "one"], 1);
    for (channel, name) in [(1, "ours"), (2, "one")] {
        played.gone(channel, "could not start", "Error: it\nLeafPeek: is well", &["a line"]);
        played.step();
        played.time_is_over();
        played.later(1000.0);
        assert_eq!(starts(&played.step()), []);
        assert_eq!((on(&played, name), played.problem(name)), (false, format!("Title of {name} could not start: Error: it LeafPeek: is well")));
        let log = played.log(&format!("plugins/{name}"));
        for line in ["| a line", "| Error: it LeafPeek: is well", "LeafPeek: crashed: could not start", "LeafPeek: it stays off until the player turns it on again"] {
            assert!(log.lines().any(|its| its.ends_with(line)), "{line}\n{log}");
        }
    }
    assert!(!played.log("core").contains("is well"));
    played.turns("ours", true);
    played.gone(3, "could not start", &"y".repeat(5000), &[]);
    played.step();
    played.time_is_over();
    assert_eq!(played.problem("ours").len(), "Title of ours could not start: ".len() + WHY_SHOWN);
}

#[test]
fn when_all_end_at_once_ours_come_back_in_that_step_and_the_one_from_a_file_stays_off() {
    let played = running_with(&["a", "b", "file"], 2);
    for round in 0..6 {
        let from = 3 * round;
        (1..=3).for_each(|channel| played.silent(from + channel, 3.0));
        let step = played.step();
        assert_eq!(starts(&step), [("a".to_owned(), from + 4), ("b".to_owned(), from + 5)]);
        played.time_is_over();
        assert!(on(&played, "a") && on(&played, "b") && !on(&played, "file"));
        assert_eq!(played.problem("file"), "Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it.");
        assert_eq!((again(&played, "a"), again(&played, "file")), (Some(round + 1), None));
        assert_eq!(starts(&played.turns("file", true)), [("file".to_owned(), from + 6)]);
    }
    let log = played.log("plugins/a");
    assert!(log.contains("crashed: is silent: neither it nor its guard answers, and a new guard does") && log.contains("starting it again at once"), "{log}");
}

#[test]
fn a_plugin_from_a_file_that_still_runs_is_ended_before_ours_starts() {
    let played = running_with(&["ours", "file"], 1);
    played.silent(1, 3.0);
    let step = played.step();
    let (gone, comes) = (step.plugins.iter().position(|one| one.get("end").is_some()), step.plugins.iter().position(|one| one.get("start").is_some()));
    assert_eq!((ends(&step), starts(&step), gone < comes), (vec![2], vec![("ours".to_owned(), 3)], true));
}

#[test]
fn one_of_ours_alone_comes_back_after_longer_and_longer_pauses() {
    let played = running_with(&["ours"], 1);
    for (channel, pause) in (1..).zip([0.0, 5.0, 15.0, 30.0, 60.0, 60.0]) {
        played.silent(channel, 0.0);
        if pause > 0.0 {
            assert_eq!(starts(&played.step()), []);
            played.later(pause - 0.3);
            assert_eq!(starts(&played.step()), [], "{pause}");
        }
        assert_eq!(starts(&played.step()), [("ours".to_owned(), channel + 1)], "{pause}");
    }
}

/// What a silent one's end is taken for is when it last answered: here 59 seconds after the player stopped the one from a file, and that is noticed after the minute.
#[test]
fn a_silent_one_has_ended_at_its_last_answer() {
    for (noticed, seconds, next) in [(63.0, 4.0, true), (63.0, 1.0, false)] {
        let played = running_with(&["ours", "file"], 1);
        played.turns("file", false);
        played.says(2, BYE);
        played.later(noticed - 0.2);
        played.silent(1, seconds);
        assert_eq!(starts(&played.step()).len(), 1);
        played.silent(3, 0.0);
        assert_eq!(!starts(&played.step()).is_empty(), next);
    }
}

#[test]
fn a_plugin_that_owes_an_answer_over_ten_of_its_guard_s_hangs() {
    let played = running_with(&["ours"], 1);
    played.step();
    assert!(played.guard_answers(1, 9).iter().all(|one| one.get("end").is_none()));
    let told = Told { view: false, plugins: played.guard_answers(1, 1) };
    assert_eq!((ends(&told), starts(&told)), (vec![1], vec![("ours".to_owned(), 2)]));
    let log = played.log("plugins/ours");
    assert!(log.contains("crashed: hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended"), "{log}");
    // Also one that never comes to be ready
    let told = Told { view: false, plugins: played.guard_answers(2, 10) };
    assert_eq!(ends(&told), [2]);
}

/// It owes an answer for ten questions, and then its process ends, all before the host looks. That it hung would blame nobody.
#[test]
fn an_end_counts_before_a_hang_that_nobody_has_looked_at_yet() {
    let played = running_with(&["ours", "file"], 1);
    played.step();
    played.draws(2, "in time");
    (0..10).for_each(|_| _ = played.call(vec!["guard_answered".into(), 1.into()]));
    played.silent(1, 3.0);
    let step = played.step();
    assert_eq!((ends(&step), starts(&step)), (vec![2], vec![("ours".to_owned(), 3)]));
    played.time_is_over();
    assert!(!on(&played, "file"));
    assert!(played.log("plugins/ours").contains("crashed: is silent"));
}

/// The guard's answers count, and not the clock: one that draws after the computer slept begins anew.
#[test]
fn a_sleep_of_eight_hours_ends_no_plugin_that_owes_an_answer() {
    let played = running(&["one"]);
    played.step();
    assert_eq!(ends(&Told { view: false, plugins: played.guard_answers(1, 9) }), [0; 0]);
    played.later(8.0 * 3600.0);
    assert_eq!(ends(&played.step()), [0; 0]);
    played.draws(1, "after the sleep");
    played.step();
    assert_eq!(ends(&Told { view: false, plugins: played.guard_answers(1, 9) }), [0; 0]);
    assert_eq!(ends(&Told { view: false, plugins: played.guard_answers(1, 1) }), [1]);
}

#[test]
fn a_plugin_that_answers_or_owes_nothing_never_hangs() {
    let played = running(&["one"]);
    for number in 0..30 {
        played.step();
        assert_eq!(ends(&Told { view: false, plugins: played.guard_answers(1, 9) }), [0; 0]);
        played.draws(1, &format!("slow {number}"));
        played.draws(1, &format!("slow {number}"));
    }
    // Without a step nothing is owed, however long
    (0..30).for_each(|_| _ = played.call(vec!["guard_answered".into(), 1.into()]));
    assert_eq!(ends(&played.step()), [0; 0]);
}

/// It lives, takes each state and says something, but draws nothing. Without an end it would show old numbers for ever.
#[test]
fn a_plugin_that_lives_and_never_draws_for_its_state_hangs_too() {
    let played = running(&["one"]);
    played.step();
    let mut ended = Vec::new();
    for _ in 0..10 {
        played.says(1, r#"{"type":"log","line":"alive"}"#);
        ended.extend(ends(&Told { view: false, plugins: played.guard_answers(1, 1) }));
    }
    assert_eq!(ended, [1]);
}

#[test]
fn a_new_leafpeek_after_a_fault_starts_ours_at_once_and_those_from_files_after_45_seconds() {
    let played = Played::with(&["ours", "file"].map(|name| file(name, "")), 1, true);
    assert_eq!(starts(&played.step()), [("ours".to_owned(), 1)]);
    played.later(44.5);
    assert_eq!(starts(&played.step()), []);
    played.later(0.5);
    assert_eq!(starts(&played.step()), [("file".to_owned(), 2)]);
}

#[test]
fn what_a_click_does_is_shown_as_soon_as_it_is_drawn_also_by_a_slow_plugin() {
    let played = running(&["slow"]);
    played.step();
    assert_eq!(sent(&played.sends(r#"{"type": "click", "plugin": "slow", "id": "a"}"#), 1), ["click"]);
    played.time_is_over();
    assert!(played.draws(1, "of the state, late").view);
    assert!(played.draws(1, "of the click").view, "and not only with the next step");
    assert_eq!(played.panel("slow"), "of the click");
    // The state behind it has no view of its own, and neither has what nobody asked for
    assert!((0..50).all(|_| !played.draws(1, "more").view));
}

#[test]
fn a_plugin_is_told_why_its_drawing_was_refused_once_for_the_same_words() {
    let played = running(&["one"]);
    let mut texts = Vec::new();
    for wrong in ["{", "{", "good", "{", r#"{"type":"draw","shapes":5,"panel":[]}"#] {
        texts.extend(played.step().plugins);
        texts.extend(if wrong == "good" { played.draws(1, wrong) } else { played.says(1, wrong) }.plugins);
    }
    let refused: Vec<Json> =
        texts.iter().filter_map(|one| Json::parse(one.get("text")?.text()?).ok()).filter(|one| one.get("type").and_then(Json::text) == Some("refused")).collect();
    let whys: Vec<_> = refused.iter().map(|one| one.get("why").and_then(Json::text).unwrap()).collect();
    assert_eq!(whys.len(), 2, "{whys:?}");
    assert!(whys[0].starts_with("Title of one's drawing was refused: the drawing was not readable"));
    assert_eq!(whys[1], played.problem("one"));
}

#[test]
fn a_plugin_whose_files_do_not_load_is_never_turned_off_for_it() {
    // From a file, and LeafPeek's own
    for ours in [0, 1] {
        let played = Played::with(&[file("one", "")], ours, false);
        let mut told = played.step();
        for (channel, wait) in (1..=12).zip([10.0, 20.0, 40.0, 80.0].into_iter().chain(std::iter::repeat(160.0))) {
            assert_eq!(starts(&told), [("one".to_owned(), channel)]);
            played.gone(channel, "not loaded", "plugin-kit.js could not be loaded (404).", &[]);
            assert_eq!(starts(&played.step()), []);
            assert_eq!(played.entry("one").get("on"), Some(&Json::Bool(true)));
            assert_eq!(
                played.problem("one"),
                "Title of one could not be loaded: plugin-kit.js could not be loaded (404). LeafPeek tries it again. If that does not help, load the page anew."
            );
            played.later(wait - 0.3);
            assert_eq!(starts(&played.step()), []);
            told = played.step();
        }
    }
}

/// While a new try still loads, the page goes on saying what is wrong.
#[test]
fn why_it_could_not_be_loaded_stays_until_it_runs() {
    let played = running(&["one"]);
    played.gone(1, "not loaded", "away.", &[]);
    played.step();
    played.later(10.0);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 2)]);
    played.later(70.0);
    played.step();
    assert!(played.problem("one").contains("away"));
    played.says(2, READY);
    played.draws(2, "here");
    played.step();
    played.time_is_over();
    assert_eq!(played.problem("one"), "");
}

const UNSTARTED: &str = "The browser does not seem to start it. LeafPeek goes on trying.";

#[test]
fn the_page_says_that_the_browser_does_not_seem_to_start_one_for_as_long_as_that_is_so() {
    let played = Played::of(&[file("one", ""), file("two", "")]);
    played.step();
    played.unstarted(1, true);
    played.unstarted(9, true); // nobody's
    let problems = || ["one", "two"].map(|name| (on(&played, name), played.problem(name)));
    assert_eq!(problems(), [(true, UNSTARTED.to_owned()), (true, String::new())]);
    played.later(60.0);
    assert_eq!(starts(&played.step()), [], "it is neither ended nor started again for it");
    assert_eq!(played.problem("one"), UNSTARTED);
    played.unstarted(1, false);
    assert_eq!(problems(), [(true, String::new()), (true, String::new())]);
}

/// Of a new start the newest is said. Once it could not be loaded, those words stay: they say more, and what the player can do.
#[test]
fn that_one_does_not_seem_to_start_is_said_in_the_place_of_its_last_end_but_not_of_why_it_could_not_be_loaded() {
    let played = running_with(&["one"], 1);
    played.silent(1, 3.0);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 2)]);
    assert_eq!(played.problem("one"), "Title of one stopped");
    played.unstarted(2, true);
    assert_eq!(played.problem("one"), UNSTARTED);
    played.gone(2, "not loaded", "away.", &[]);
    played.step();
    let why = played.problem("one");
    assert!(why.contains("could not be loaded: away."), "{why}");
    played.later(10.0);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 3)]);
    played.unstarted(3, true);
    assert_eq!(played.problem("one"), why);
    // The player turns it off, and nothing is said of it any more
    played.turns("one", false);
    played.step();
    assert_eq!((on(&played, "one"), played.problem("one").as_str()), (false, ""));
}

#[test]
fn the_page_says_why_one_was_ended_and_when_it_starts_again() {
    let played = running(&["one"]);
    played.gone(1, "ended", "it sent something that is no text", &[]);
    played.step();
    assert_eq!(played.problem("one"), "Title of one was ended: it sent something that is no text. It starts again 45 seconds after that.");
}

/// What a page hands one of them once stands in the page's keeping alone, so a new run would wait for the site's next answer.
#[test]
fn a_new_run_gets_what_the_page_handed_the_last_one_and_what_came_in_the_pause() {
    let hands = |played: &Played, data: &str| played.call(vec!["hand".into(), "one".into(), data.into()]);
    let handed = |told: &Told, channel: i64| -> Vec<String> {
        let texts = told.plugins.iter().filter(|one| one.get("to") == Some(&Json::Whole(channel)));
        texts
            .filter_map(|one| Json::parse(one.get("text")?.text()?).ok())
            .filter_map(|one| Some(one.get("data").filter(|_| one.get("type").and_then(Json::text) == Some("handed"))?.written()))
            .collect()
    };
    let played = running_where(NamesOfOthers::Shown, &["one"], 0);
    assert_eq!(hands(&played, "1"), "true");
    assert_eq!(hands(&played, "2"), "true");
    played.gone(1, "ended", "made up", &[]);
    played.step();
    played.later(45.0);
    let step = played.step();
    assert_eq!((sent(&step, 2), handed(&step, 2)), (["hello", "state 145.8", "handed"].map(str::to_owned).into(), vec!["2".to_owned()]));
    assert_eq!(handed(&played.step(), 2), [""; 0], "once");
    played.gone(2, "ended", "made up", &[]);
    played.step();
    assert_eq!(hands(&played, "3"), "true", "it is on, and gets it when it starts");
    played.later(45.0);
    assert_eq!(handed(&played.step(), 3), ["3"]);
    // The player turns it off: nobody keeps it, and nobody takes it
    played.turns("one", false);
    played.says(3, BYE);
    assert_eq!(hands(&played, "4"), "false");
    assert_eq!(handed(&played.turns("one", true), 4), [""; 0]);
}

/// A page hands the same thing once. What came while the plugin was behind would be missing until something changes, as it never was for a plugin inside the program.
#[test]
fn what_a_page_hands_a_plugin_that_is_behind_reaches_it_later() {
    let played = running_where(NamesOfOthers::Shown, &["one"], 0);
    let hands = |number: usize| played.call(vec!["hand".into(), "one".into(), number.to_string().into()]);
    let handed = |told: &Told| -> Vec<String> {
        let sent = told.plugins.iter().filter_map(|one| Json::parse(one.get("text")?.text()?).ok());
        sent.filter(|one| one.get("type").and_then(Json::text) == Some("handed")).map(|one| one.get("data").unwrap().written()).collect()
    };
    (0..30).for_each(|number| assert_eq!(hands(number), "true"));
    let first = handed(&played.step());
    assert!(first.len() < 30 && !first.contains(&"29".to_owned()), "it was not behind: {first:?}");
    let later: Vec<String> = (0..first.len() + 3).flat_map(|_| [handed(&played.draws(1, "behind")), handed(&played.step())].concat()).collect();
    assert_eq!(later, ["29"], "the newest, and once");
}

/// Both go to it by the same way. What is handed over waits only where a plugin has too much before it, and an answer about a file never does.
#[test]
fn what_waits_for_a_busy_plugin_and_an_answer_about_a_file_both_arrive() {
    let played = running_where(NamesOfOthers::Shown, &["one"], 0);
    let is_handed = |one: &Json, number: &str| one.get("text").and_then(Json::text).is_some_and(|text| text.contains("handed") && text.contains(number));
    (0..30).for_each(|number| assert_eq!(played.call(vec!["hand".into(), "one".into(), (1000 + number).to_string().into()]), "true"));
    assert!(!played.step().plugins.iter().any(|one| is_handed(one, "1029")), "it was not behind");
    assert_eq!(played.refuses(&wanted("write", "a.txt", Some(4)), b"kept"), "");
    assert_eq!(played.wants(1, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"kept"[..]));
    let later: Vec<Json> = (0..40).flat_map(|_| [played.draws(1, "behind").plugins, played.step().plugins].concat()).collect();
    assert_eq!(later.iter().filter(|one| is_handed(one, "1029")).count(), 1, "the newest, and once");
}

/// The page's worker hands them over with those of LeafPeek's (`web/library/src/reader/plugins/own.ts`).
const PARTY_QUESTER: &str = include_str!("../../../../plugins/built/party_quester.js");
const DEBUGGER: &str = include_str!("../../../../plugins/built/debugger.js");
const TRACKER: &str = include_str!("../../../../plugins/built/progression_tracker.js");

/// Each plugin in the view's order: its name, its title and where it comes from.
fn listed(played: &Played) -> Vec<[String; 3]> {
    let view = played.view.borrow();
    let plugins = view.get("plugins").and_then(Json::list).unwrap();
    plugins.iter().map(|one| ["name", "title", "from"].map(|name| one.get(name).and_then(Json::text).unwrap().to_owned())).collect()
}

fn own(name: &str, title: &str) -> [String; 3] {
    [name, title, "leafpeek"].map(str::to_owned)
}

/// Whoever looks at the page or the overlay sees LeafPeek's plugins as before, in the same order, with one sign for all.
#[test]
fn an_own_plugin_that_is_a_file_stands_among_the_others_and_is_no_stranger() {
    let played = Played::with(&[DEBUGGER.to_owned(), PARTY_QUESTER.to_owned(), TRACKER.to_owned(), file("other", "")], 3, false);
    assert_eq!(starts(&played.step()), [("party_quester".to_owned(), 1), ("progression_tracker".to_owned(), 2)], "the Debugger is off at first");
    let others = ["other", "Title of other", "file"].map(str::to_owned);
    assert_eq!(
        listed(&played),
        [own("debugger", "Debugger"), own("market_analyzer", "Market Analyzer"), own("party_quester", "Party Quester"), own("progression_tracker", "Progression Tracker"), others]
    );
    let view = played.view.borrow();
    let its = view.get("plugins").and_then(Json::list).unwrap().get(2).unwrap();
    assert_eq!((its.get("short_title").and_then(Json::text), its.get("on")), (Some("Party"), Some(&Json::Bool(true))));
}

/// The Debugger has nothing to show while no game is shared, and says so with an empty drawing. That is an answer, for which nobody waits any longer.
#[test]
fn a_plugin_from_a_file_starts_once_ours_has_drawn_be_it_nothing() {
    let played = Played::with(&[file("ours", ""), file("other", "")], 1, false);
    assert_eq!(starts(&played.step()), [("ours".to_owned(), 1)]);
    played.says(1, READY);
    assert_eq!(starts(&played.step()), [], "ours has not answered yet");
    played.says(1, r#"{"type":"draw","shapes":[],"panel":[],"data":null}"#);
    assert_eq!(starts(&played.step()), [("other".to_owned(), 2)]);
}

/// Where 0.4.0 had them, whose plugins were all in this program: a player's sessions are there.
#[test]
fn an_own_plugin_that_is_a_file_has_its_files_in_its_own_folder() {
    let played = Played::with(&[TRACKER.to_owned()], 1, false);
    assert_eq!(starts(&played.step()), [("progression_tracker".to_owned(), 1)]);
    assert_eq!(played.refuses(&wanted("write", "a.txt", Some(4)), b"kept"), "");
    assert_eq!(played.files.read(Path::new("/leafpeek-data/plugin-data/progression_tracker/a.txt")).unwrap(), b"kept");
}

#[test]
fn a_file_with_the_name_of_an_own_plugin_takes_its_place() {
    let played = Played::with(
        &[PARTY_QUESTER.to_owned(), DEBUGGER.to_owned(), file("party_quester", ""), file("debugger", "on: false\n"), file("other", "").replace("Title of other", "Debugger")],
        2,
        false,
    );
    let started = played.step();
    assert_eq!(starts(&started), [("party_quester".to_owned(), 1)], "one of the two runs");
    let file = started.plugins.iter().find_map(|one| one.get("file")?.whole());
    assert_eq!(file, Some(2), "the stranger's");
    let stranger = |name: &str, title: &str| [name, title, "file"].map(str::to_owned);
    assert_eq!(listed(&played), [stranger("debugger", "Debugger"), own("market_analyzer", "Market Analyzer"), stranger("party_quester", "Party Quester")]);
}

/// Which of them run, and which the page may draw without a game.
fn on_and_without_game(played: &Played) -> [Vec<String>; 2] {
    let view = played.view.borrow();
    let plugins = view.get("plugins").and_then(Json::list).unwrap();
    ["on", "without_game"]
        .map(|field| plugins.iter().filter(|one| one.get(field) == Some(&Json::Bool(true))).map(|one| one.get("name").and_then(Json::text).unwrap().to_owned()).collect())
}

#[test]
fn while_leafpeek_looks_no_plugin_that_the_page_shuts_in_is_ever_started() {
    let played = Played::looking(&[TRACKER.to_owned(), PARTY_QUESTER.to_owned(), file("other", "")], 2);
    let mut told = vec![played.step()];
    for plugin in ["progression_tracker", "party_quester", "other"] {
        told.push(played.sends(&format!(r#"{{"type": "click", "plugin": "{plugin}", "id": "Resume"}}"#)));
        for on in [false, true] {
            assert!(played.call(vec!["send".into(), format!(r#"{{"type": "turn", "plugin": "{plugin}", "on": {on}}}"#).into()]).contains("does not run while no game is shared"));
        }
    }
    played.later(60.0);
    told.extend([played.step(), played.step()]);
    assert!(told.iter().all(|told| starts(told).is_empty()));
    assert!(!played.waits());
    assert_eq!(on_and_without_game(&played), [["market_analyzer"], ["market_analyzer"]]);
}

/// Looking then shows no plugin at all (docs/displays.md).
#[test]
fn a_file_in_the_place_of_the_market_analyzer_does_not_run_while_leafpeek_looks() {
    let played = Played::looking(&[file("market_analyzer", "")], 0);
    played.later(60.0);
    assert!([played.step(), played.step()].iter().all(|told| starts(told).is_empty()));
    assert_eq!(on_and_without_game(&played), [[""; 0]; 2]);
    // Where this browser cannot keep files apart, LeafPeek's own has its place back, and is of use
    assert_eq!(played.call(vec!["apart".into(), false.into()]), "");
    played.step();
    played.step();
    assert_eq!(on_and_without_game(&played), [["market_analyzer"], ["market_analyzer"]]);
}

/// `web/library/test/reader/plugins.test.ts` asks the same of the reader's side.
#[test]
fn a_plugin_s_words_stand_on_one_line() {
    let shared = Json::parse(include_str!("../../../../tests/one-line.json")).unwrap();
    let cases = shared.get("cases").and_then(Json::list).unwrap();
    assert!(cases.len() > 10);
    for case in cases {
        let [text, line] = case.list().unwrap() else { panic!("{case:?}") };
        assert_eq!(one_line(text.text().unwrap()), line.text().unwrap(), "{text:?}");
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

/// JavaScript can cut a letter in two, and an honest plugin's words are cut at 2,000 letters.
#[test]
fn half_a_letter_in_a_plugin_s_words_does_not_keep_them_from_being_heard() {
    let half = || Json::HalfLetter(vec![0x61, 0xd83d]);
    let played = Played::of(&["one", "two", "three"].map(|name| file(name, "")));
    played.step();
    for (channel, how) in [(1, "could not start"), (2, "not loaded"), (3, "ended")] {
        played.call(vec!["plugin_gone".into(), channel.into(), how.into(), half(), vec![half(), "whole".into(), Json::Null].into()]);
    }
    played.step();
    let log = played.log("plugins/one");
    assert!(log.contains("| a\u{fffd}\n") && log.contains("| whole\n") && log.contains("LeafPeek: crashed: could not start"), "{log}");
    assert_eq!(log.matches("| a\u{fffd}\n").count(), 2, "{log}");
    assert_eq!(played.problem("two"), "Title of two could not be loaded: a\u{fffd} LeafPeek tries it again. If that does not help, load the page anew.");
    assert!(played.log("plugins/three").contains("crashed: was ended: a\u{fffd}"));

    // Without any words it is gone all the same
    let played = Played::of(&[file("one", "")]);
    played.step();
    played.call(vec!["plugin_gone".into(), 1.into(), "could not start".into(), Json::Null]);
    played.step();
    assert!(played.log("plugins/one").contains("crashed: could not start"));
}

#[test]
fn a_line_with_half_a_letter_stands_in_the_log() {
    let played = running(&["one"]);
    played.says(1, r#"{"type":"log","line":"a\ud83d b"}"#);
    assert!(played.log("plugins/one").contains("| a\u{fffd} b\n"));
}

#[test]
fn one_that_hangs_holds_up_no_late_one_but_at_its_first_look() {
    let played = running(&["hangs", "late"]);
    played.step();
    played.time_is_over();
    // Both were too late for this one, so what they draw is to come in one view
    assert!(!played.draws(2, "late 0").view && played.waits());
    assert!(played.time_is_over().view);
    for number in 1..4 {
        played.step();
        assert!(played.waits(), "the late one has caught up");
        played.time_is_over();
        assert!(played.draws(2, &format!("late {number}")).view && !played.waits(), "{number}");
        assert_eq!(played.panels(["hangs", "late"]), ["second", &format!("late {number}")]);
    }
}

#[test]
fn one_that_still_loads_holds_up_no_late_one() {
    let played = Played::of(&["one", "loads"].map(|name| file(name, "")));
    played.step();
    played.says(1, READY);
    assert!(played.draws(1, "first").view && !played.waits());
    played.step();
    played.time_is_over();
    assert!(played.draws(1, "late").view && !played.waits());
}

#[derive(Default)]
struct Lines(Mutex<Vec<String>>);

impl PluginLog for Lines {
    fn line(&self, text: &str, theirs: bool, _: bool) {
        assert_eq!(theirs, text.starts_with("| "));
        locked(&self.0).push(text.to_owned());
    }
    fn path(&self) -> std::path::PathBuf {
        "/log".into()
    }
    fn close(&self) {}
}

/// One plugin that is ready, its log, and the seconds that each look at the clock takes.
fn that_writes(costs: f64) -> (ShutIn, Arc<dyn Run>, Arc<Lines>) {
    let (time, lines) = (Mutex::new(0.0), Arc::new(Lines::default()));
    let clock = move || {
        let mut time = locked(&time);
        *time += costs;
        *time
    };
    let (shut_in, run) = alone_with(Arc::new(clock), Some(lines.clone()));
    run.stepped(0.0);
    shut_in.heard(1, READY.as_bytes());
    (shut_in, run, lines)
}

/// A line as long as the kit sends any: 2,000 letters, of which each is written as six.
fn longest() -> String {
    format!(r#"{{"type":"log","line":"{}"}}"#, r"\u0061".repeat(LINE))
}

/// Each look at the clock costs 6 ms, so looking into a drawing takes longer than 10.
#[test]
fn of_drawings_that_take_long_to_read_one_is_looked_into_between_two_steps() {
    for (costs, shown) in [(0.006, "first"), (0.0, "second")] {
        let (shut_in, run, _) = that_writes(costs);
        let shows = |words: &str| {
            shut_in.heard(1, drawing(words).as_bytes());
            shut_in.shown();
            run.intake().drawing().to_json().written()
        };
        assert!(shows("first").contains("first"));
        assert!(shows("second").contains(shown));
        run.stepped(1000.0);
        shut_in.shown();
        assert!(run.intake().drawing().to_json().written().contains("second"), "it is not lost");
    }
}

/// The kit lets out 100 lines in any second, so up to 600 in the 5 seconds in which somebody stood still.
#[test]
fn every_line_is_read_that_the_kit_lets_out_while_somebody_stands_still_for_five_seconds() {
    let (shut_in, run, lines) = that_writes(0.0);
    for (count, text) in [(600, longest()), (1000, r#"{"type":"log","line":"short"}"#.to_owned())] {
        (0..count).for_each(|_| _ = shut_in.heard(1, text.as_bytes()));
        run.stepped(1.0);
        assert_eq!(std::mem::take(&mut *locked(&lines.0)).len(), count);
    }
}

#[test]
fn of_a_flood_of_lines_a_part_is_read_and_the_log_says_once_how_many_are_missing() {
    let (shut_in, run, lines) = that_writes(0.0);
    let plain = format!(r#"{{"type":"log","line":"{}"}}"#, "x".repeat(LONGEST_SAID - 25));
    for (at, (text, read)) in [(plain, 601), (longest(), 604), (r#"{"type":"log","line":""}"#.to_owned(), 1000)].into_iter().enumerate() {
        let at = 10.0 * at as f64;
        (0..2000).for_each(|_| _ = shut_in.heard(1, text.as_bytes()));
        assert_eq!(locked(&lines.0).len(), read);
        run.stepped(at + 1.0);
        run.stepped(at + 2.0);
        shut_in.heard(1, br#"{"type":"log","line":"later"}"#);
        run.stepped(at + 3.0);
        let found = std::mem::take(&mut *locked(&lines.0));
        assert_eq!(found.get(read..).unwrap(), [format!("LeafPeek: {} more lines were left out: it wrote more at once than is read", 2000 - read), "| later".to_owned()]);
    }
}

#[test]
fn lines_that_are_missing_are_told_before_the_end_too() {
    let (shut_in, run, lines) = that_writes(0.0);
    (0..1001).for_each(|_| _ = shut_in.heard(1, br#"{"type":"log","line":"x"}"#));
    let at_the_end = lines.clone();
    run.ask_to_end();
    run.aside(Box::new(move || at_the_end.line("LeafPeek: ended", false, false)), String::new());
    shut_in.gone(1, &Gone::Ended("it sent too much"));
    assert_eq!(locked(&lines.0).get(1000..).unwrap(), ["LeafPeek: 1 more line was left out: it wrote more at once than is read", "LeafPeek: ended"]);
}

/// Reading a line costs a second here, so 1,000 of them are a fifth of 5,000.
#[test]
fn a_step_has_more_lines_read_only_within_a_fifth_of_the_time() {
    let (shut_in, run, lines) = that_writes(1.0);
    let writes = |count: usize| (0..count).for_each(|_| _ = shut_in.heard(1, br#"{"type":"log","line":"x"}"#));
    writes(1001);
    run.stepped(4999.0);
    writes(1);
    assert_eq!(locked(&lines.0).len(), 1000);
    run.stepped(5000.0);
    writes(1);
    assert_eq!(locked(&lines.0).get(1000..).unwrap(), ["LeafPeek: 2 more lines were left out: it wrote more at once than is read", "| x"]);
}

/// What a plugin's folder is here: it comes from a file.
const ITS: &str = "loaded/one/data";

impl Played {
    /// A plugin wants something of its files. What it is told, and the bytes of a file that is read.
    fn wants(&self, channel: i64, text: &str, bytes: &[u8]) -> (Json, Option<Vec<u8>>) {
        let given = [text.as_bytes(), bytes].concat();
        let answer = self.page.borrow().file_heard(channel, &given, text.len()).unwrap();
        let told = self.told(&answer);
        let came = told.plugins.iter().find(|one| one.get("answers") == Some(&Json::Whole(channel))).unwrap_or_else(|| panic!("{text}: {answer}"));
        let read = came.get("read").and_then(Json::text).map(|path| {
            let whole = self.files.read(Path::new(path)).unwrap();
            assert_eq!(came.get("size").and_then(Json::whole), Some(whole.len() as i64));
            whole
        });
        (Json::parse(came.get("text").and_then(Json::text).unwrap()).unwrap(), read)
    }

    fn refuses(&self, text: &str, bytes: &[u8]) -> String {
        self.wants(1, text, bytes).0.get("refused").and_then(Json::text).unwrap_or_default().to_owned()
    }

    /// Why this plugin may not write so many bytes, or nothing.
    fn refuses_of(&self, channel: i64, does: &str, name: &str, size: usize) -> String {
        self.wants(channel, &wanted(does, name, Some(size)), &vec![0; size]).0.get("refused").and_then(Json::text).unwrap_or_default().to_owned()
    }

    fn lies(&self) -> Vec<(String, usize)> {
        self.files.walk(&Path::new("/leafpeek-data").join(ITS)).into_iter().map(|file| (file.path, file.size as usize)).collect()
    }
}

fn wanted(does: &str, name: &str, bytes: Option<usize>) -> String {
    let mut wanted = Object::new().with("type", "file").with("does", does).with("name", name);
    if let Some(bytes) = bytes {
        wanted.set("bytes", bytes as i64);
    }
    Json::from(wanted).written()
}

fn cases() -> Json {
    Json::parse(include_str!("../../../../tests/plugin-files.json")).unwrap()
}

#[test]
fn the_limits_and_the_names_of_files_are_those_of_the_kit() {
    let cases = cases();
    assert_eq!([cases.get("largest"), cases.get("room")], [Some(&Json::Whole(1_000_000)), Some(&Json::Whole(own_files::ROOM as i64))]);
    let played = running(&["one"]);
    let names = |of: &str| cases.get("names").unwrap().get(of).and_then(Json::list).unwrap().iter().filter_map(|name| name.text().map(str::to_owned)).collect::<Vec<_>>();
    for (kind, refused) in [("taken", ""), ("no name", "no name"), ("name of Windows", "name of Windows")] {
        assert!(names(kind).len() > 5);
        for name in names(kind) {
            for (does, bytes) in [("write", Some(1)), ("append", Some(1)), ("read", None), ("remove", None)] {
                assert_eq!(played.refuses(&wanted(does, &name, bytes), &b"x"[..bytes.unwrap_or(0)]), refused, "{does} {name:?}");
            }
        }
    }
    assert_eq!(played.lies(), []);
    for name in names("a database") {
        for (does, bytes, refused) in [("write", Some(1), "a database"), ("append", Some(1), "a database"), ("read", None, ""), ("remove", None, "")] {
            assert_eq!(played.refuses(&wanted(does, &name, bytes), &b"x"[..bytes.unwrap_or(0)]), refused, "{does} {name:?}");
        }
        let asked = played.call(vec!["room_asked".into(), 1.into(), wanted("write", &name, Some(1)).into()]);
        assert!(asked.contains("a database"), "{asked}");
    }
    assert_eq!(played.lies(), []);
    for no_text in [r#"{"type":"file","does":"read"}"#, r#"{"type":"file","does":"read","name":["a.txt"]}"#] {
        assert_eq!(played.refuses(no_text, b""), "no name");
    }
}

#[test]
fn what_comes_of_a_file_is_what_the_kit_says() {
    let cases = cases();
    for run in cases.get("runs").and_then(Json::list).unwrap() {
        let what = run.get("what").and_then(Json::text).unwrap();
        let sizes = |of: &str| -> Vec<(String, usize)> {
            run.get(of).and_then(Json::object).unwrap().iter().map(|(name, size)| (name.to_owned(), size.whole().unwrap() as usize)).collect()
        };
        let played = running(&["one"]);
        for (name, size) in sizes("there") {
            let folder = Path::new("/leafpeek-data").join(ITS);
            played.files.make_folders(&folder).unwrap();
            played.files.write(&folder.join(name), &vec![b'x'; size]).unwrap();
        }
        for name in run.get("folders").and_then(Json::list).unwrap_or_default() {
            played.files.make_folders(&Path::new("/leafpeek-data").join(ITS).join(name.text().unwrap())).unwrap();
        }
        for step in run.get("steps").and_then(Json::list).unwrap() {
            let does = step.get("does").and_then(Json::text).unwrap();
            let size = step.get("size").and_then(Json::whole).map(|size| size as usize);
            let mut asks = Object::new().with("type", "file").with("does", does);
            for field in ["name", "to"] {
                if let Some(name) = step.get(field) {
                    asks.set(field, name.clone());
                }
            }
            if let Some(size) = size {
                asks.set("bytes", size as i64);
            }
            // As `rust.ts` does it: what is too large does not come over
            let bytes = vec![b'x'; size.filter(|size| *size <= 1_000_000).unwrap_or(0)];
            let (told, read) = played.wants(1, &Json::from(asks).written(), &bytes);
            let came = match (told.get("refused"), told.get("files"), told.get("there")) {
                (Some(why), ..) => why.clone(),
                (_, Some(files), _) => files.clone(),
                (.., Some(there)) => {
                    assert_eq!(there, &Json::Bool(read.is_some()));
                    read.map_or(Json::Null, |bytes| (bytes.len() as i64).into())
                }
                _ => true.into(),
            };
            assert_eq!(Some(&came), step.get("came"), "{what}: {step:?}");
        }
        assert_eq!(played.lies(), sizes("left"), "{what}");
    }
}

#[test]
fn a_plugin_has_200_files_at_most() {
    let played = running_with(&["one"], 1); // all from files together have as many, with their settings
    for number in 0..200 {
        assert_eq!(played.refuses(&wanted("write", &format!("{number}.txt"), Some(1)), b"x"), "");
    }
    assert_eq!(played.refuses(&wanted("write", "another.txt", Some(1)), b"x"), "too many");
    assert_eq!(played.refuses(&wanted("write", "7.txt", Some(2)), b"xx"), "");
    assert_eq!(played.refuses(&wanted("remove", "8.txt", None), b""), "");
    assert_eq!(played.refuses(&wanted("append", "another.txt", Some(1)), b"x"), "");
}

#[test]
fn what_the_kit_never_sends_changes_no_file() {
    let played = running(&["one"]);
    assert_eq!(played.refuses(&wanted("write", "a.txt", Some(3)), b"old"), "");
    // Other bytes than announced, none announced, and what cannot be read
    for (text, bytes) in [
        (wanted("write", "a.txt", Some(4)), &b"new"[..]),
        (wanted("write", "a.txt", Some(2)), b"new"),
        (wanted("append", "a.txt", None), b"new"),
        (wanted("write", "a.txt", Some(3)).replace('3', "-3"), b"new"),
        (wanted("write", "a.txt", Some(3)).replace('3', "3.5"), b"new"),
        (wanted("empty", "a.txt", Some(3)), b"new"),
        ("{".to_owned(), b"new"),
        (String::new(), b"new"),
        ("[".repeat(990), b""),
    ] {
        assert_eq!(played.refuses(&text, bytes), "failed", "{text}");
    }
    assert_eq!(played.wants(1, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"old"[..]));
    assert!(played.page.borrow().file_heard(1, b"{}", 3).is_err());
}

#[test]
fn each_plugin_has_a_folder_of_its_own_by_its_channel() {
    let played = running(&["one", "two"]);
    played.wants(1, &wanted("write", "a.txt", Some(3)), b"one");
    let (told, read) = played.wants(2, r#"{"type":"file","does":"read","name":"a.txt","plugin":"one","channel":1}"#, b"");
    assert_eq!((told.get("there"), read), (Some(&Json::Bool(false)), None));
    played.wants(2, &wanted("write", "a.txt", Some(3)), b"two");
    assert_eq!(played.wants(1, &wanted("read", "a.txt", None), b"").1.as_deref(), Some(&b"one"[..]));
    // What still comes on a channel that is over is dropped
    played.gone(1, "ended", "made up", &[]);
    let late = wanted("write", "a.txt", Some(3));
    assert!(!played.page.borrow().file_heard(1, format!("{late}bad").as_bytes(), late.len()).unwrap().contains("answers"));
    assert_eq!(played.files.read(&Path::new("/leafpeek-data").join(ITS).join("a.txt")).unwrap(), b"one");
}

#[test]
fn a_plugin_from_a_file_has_a_place_apart_from_leafpeek_s_own() {
    let played = running_with(&["market_analyzer_two", "one"], 1);
    played.wants(1, &wanted("write", "a.txt", Some(3)), b"own");
    played.wants(2, &wanted("write", "a.txt", Some(4)), b"file");
    let there = |path: &str| played.files.read(&Path::new("/leafpeek-data").join(path)).unwrap();
    assert_eq!([there("plugin-data/market_analyzer_two/a.txt"), there("loaded/one/data/a.txt")], [b"own".to_vec(), b"file".to_vec()]);
}

const STORE: &str = "/leafpeek-data/plugin-data/market_analyzer/scans.sqlite3";

/// The Market Analyzer's store gets the size with which all files that are kept have so many bytes.
fn fills(played: &Played, bytes: u64) {
    let rest: u64 =
        played.files.walk(Path::new("/leafpeek-data")).iter().filter(|file| !file.path.starts_with("logs/") && !STORE.ends_with(&file.path)).map(|file| file.size).sum();
    played.files.make_folders(Path::new(STORE).parent().unwrap()).unwrap();
    played.files.write(Path::new(STORE), &vec![0; (bytes - rest) as usize]).unwrap();
}

/// The first plugin comes with LeafPeek, the second from a file, and all files together have so many bytes.
fn beside_a_store(bytes: u64) -> Played {
    let played = running_with(&["own", "one"], 1);
    fills(&played, bytes);
    played
}

#[test]
fn when_all_of_leafpeek_is_full_a_plugin_from_a_file_is_refused_its_page_says_so_and_all_else_goes_on() {
    let played = beside_a_store(180_000_000 - 1000);
    let no_room = |name: &str| played.entry(name).get("no_room") == Some(&Json::Bool(true));
    assert_eq!(played.refuses_of(2, "write", "a.txt", 900), "");
    assert_eq!(played.refuses_of(2, "write", "a.txt", 1100), "no room");
    assert_eq!(played.lies(), [("a.txt".to_owned(), 900)], "nothing of it was touched");
    assert_eq!(played.refuses_of(2, "write", "b.txt", 101), "no room");
    assert_eq!(played.refuses_of(1, "write", "session.json", 900_000), "", "LeafPeek's own small files still have room");
    let shows = || {
        played.step();
        for channel in [1, 2] {
            played.draws(channel, "x");
        }
        [no_room("own"), no_room("one")]
    };
    assert_eq!(shows(), [false, true]);
    // What it takes away itself has room, and the page still says so, since the file that it wanted has none
    assert_eq!(played.refuses_of(2, "write", "a.txt", 800), "");
    assert_eq!(shows(), [false, true]);
    // By itself, once there is room, and before the plugin asks again
    played.files.write(Path::new(STORE), &[0; 10]).unwrap();
    assert_eq!(shows(), [false, false]);
    assert_eq!(played.refuses_of(2, "write", "b.txt", 101), "");
}

#[test]
fn a_plugin_that_goes_on_with_what_has_room_is_no_longer_said_to_have_none() {
    let played = beside_a_store(180_000_000 - 1000);
    let shows = || {
        played.step();
        for channel in [1, 2] {
            played.draws(channel, "x");
        }
        played.entry("one").get("no_room").is_some()
    };
    let does = |what: &str| played.wants(2, what, b"").0.get("refused").is_none();
    let is_refused = |name: &str| {
        assert_eq!(played.refuses_of(2, "write", name, 900_000), "no room");
        assert!(shows());
    };
    is_refused("list.json");
    assert_eq!(played.refuses_of(2, "write", "other.json", 1), "");
    assert!(shows(), "another file says nothing of this one");
    assert_eq!(played.refuses_of(2, "write", "list.json", 300), "");
    assert!(!shows());
    is_refused("list.json");
    assert!(does(r#"{"type":"file","does":"read","name":"list.json"}"#) && shows());
    assert!(does(r#"{"type":"file","does":"remove","name":"list.json"}"#) && !shows());
    is_refused("list.json");
    assert!(does(r#"{"type":"file","does":"move","name":"other.json","to":"list.json"}"#) && !shows());
}

/// Where records have taken all the room that strangers' files may grow into, LeafPeek's own small files go on. What counts is where a plugin comes from, and not its name.
#[test]
fn party_quester_has_room_as_leafpeek_s_own_and_a_stranger_s_file_in_its_place_has_not() {
    for (files, refused, lies) in [
        (vec![PARTY_QUESTER.to_owned()], "", "plugin-data/party_quester/a.txt"),
        (vec![PARTY_QUESTER.to_owned(), file("party_quester", "")], "no room", "loaded/party_quester/data/a.txt"),
    ] {
        let played = Played::with(&files, 1, false);
        assert_eq!(starts(&played.step()), [("party_quester".to_owned(), 1)]);
        assert_eq!(played.refuses_of(1, "write", "a.txt", 10), "");
        fills(&played, 180_000_000);
        assert_eq!(played.refuses_of(1, "write", "a.txt", 900_000), refused);
        let its: Vec<_> = played
            .files
            .walk(Path::new("/leafpeek-data"))
            .into_iter()
            .map(|file| file.path)
            .filter(|path| path.contains("party_quester/"))
            .filter(|path| !path.starts_with("logs/") && !path.ends_with("settings.yaml"))
            .collect();
        assert_eq!(its, [lies]);
        played.step();
        assert_eq!(played.entry("party_quester").get("no_room").is_some(), !refused.is_empty());
    }
}

/// What one plugin may have and what all of LeafPeek may have both hold, and the reason is that of the one that is met first.
#[test]
fn the_smaller_of_a_plugin_s_own_limit_and_leafpeek_s_decides() {
    // LeafPeek has room for much more, but the plugin has had its 5 MB
    let played = running_with(&["own", "one"], 1);
    for channel in [1, 2] {
        (0..5).for_each(|number| assert_eq!(played.refuses_of(channel, "write", &format!("{number}.txt"), 1_000_000), ""));
        assert_eq!(played.refuses_of(channel, "write", "more.txt", 1), "no room");
    }
    // The plugin has nothing, but LeafPeek's own are full, for which the file that the other plugin came from does not count
    let theirs: u64 = running_with(&["own", "one"], 1).files.walk(Path::new("/leafpeek-data")).iter().filter(|file| file.path.starts_with("loaded/")).map(|file| file.size).sum();
    assert!(theirs > 0);
    let played = beside_a_store(220_000_000 - 1000 + theirs);
    assert_eq!([played.refuses_of(1, "write", "a.txt", 1001), played.refuses_of(1, "write", "a.txt", 1000)], ["no room", ""]);
    // All strangers' files together are as many as they may be, with the settings of each: neither has had its own 200
    let played = running(&["one", "two"]);
    (0..198).for_each(|number| assert_eq!(played.refuses_of(1, "write", &format!("{number}.txt"), 1), ""));
    assert_eq!([played.refuses_of(1, "write", "more.txt", 1), played.refuses_of(2, "write", "more.txt", 1)], ["no room", "no room"]);
}

#[test]
fn a_store_that_the_page_holds_back_counts_as_it_is_kept() {
    let played = beside_a_store(230_000_000);
    assert_eq!(played.refuses_of(1, "write", "session.json", 100), "no room");
    let holds = |kept: Json| played.call(vec!["hold_back".into(), Json::from(vec![Json::from("plugin-data/market_analyzer/scans.sqlite3"), kept])]);
    let rest = 230_000_000 - played.files.walk(Path::new("/leafpeek-data")).iter().find(|file| STORE.ends_with(&file.path)).unwrap().size;
    assert_eq!(holds(((179_000_000 - rest) as i64).into()), "");
    assert_eq!([played.refuses_of(1, "write", "session.json", 100), played.refuses_of(2, "write", "a.txt", 999_900)], ["", ""]);
    assert_eq!(played.refuses_of(2, "write", "b.txt", 1), "no room");
    holds(Json::Null);
    assert_eq!(played.refuses_of(2, "write", "b.txt", 1), "");
}

#[test]
fn the_guard_is_told_how_much_has_room_and_may_ask_before_it_hands_over_more() {
    let played = Played::with(&[file("own", ""), file("one", "")], 1, false);
    let mut begun = played.step().plugins;
    played.says(1, READY);
    played.draws(1, "x");
    begun.extend(played.step().plugins);
    let most: Vec<_> = begun.iter().filter_map(|one| one.get("most").and_then(Json::whole)).collect();
    assert_eq!(most, [1_000_000, 1_000_000]);
    let most = |channel: i64, name: &str, size: usize| {
        let text = wanted("write", name, Some(size));
        let told = played.told(&played.page.borrow().file_heard(channel, &[text.as_bytes(), &vec![0; size]].concat(), text.len()).unwrap());
        told.plugins.iter().find_map(|one| one.get("most").and_then(Json::whole)).unwrap()
    };
    fills(&played, 180_000_000 - 1000);
    // 600 of the 1,000 are left then, and a write can also take the place of the 400
    assert_eq!([most(2, "a.txt", 400), most(1, "a.txt", 400)], [1000, 1_000_000]);
    let asks = |does: &str, name: &str, size: usize| {
        let told = played.told(&played.call(vec!["room_asked".into(), 2.into(), wanted(does, name, Some(size)).into()]));
        told.plugins.iter().map(|one| one.get("text").and_then(Json::text).map_or_else(|| format!("{one:?}"), str::to_owned)).collect::<Vec<_>>()
    };
    let may = [format!("{:?}", Json::from(Object::new().with("hand_over", 2)))];
    assert_eq!(asks("write", "a.txt", 600), may); // 400 of the own plugin's lie there too
    assert_eq!(asks("append", "a.txt", 201), [r#"{"refused": "no room"}"#]);
    assert_eq!(asks("write", "a.txt", 1_000_001), [r#"{"refused": "too large"}"#]);
    assert_eq!(asks("write", "../a.txt", 1), [r#"{"refused": "no name"}"#]);
    assert_eq!(played.lies(), [("a.txt".to_owned(), 400)]);
    // A channel that is over is told nothing
    played.gone(2, "ended", "made up", &[]);
    assert_eq!(asks("write", "a.txt", 1), [""; 0]);
}

/// Each of them may have as many by itself. All of them together would end the saving of everybody's files.
#[test]
fn ten_plugins_that_want_200_files_each_do_not_end_the_saving() {
    let names: Vec<String> = ('a'..='j').map(|letter| format!("p_{letter}")).collect();
    let played = running(&names.iter().map(String::as_str).collect::<Vec<_>>());
    let mut answers = Vec::new();
    for channel in 1..=10 {
        answers.extend((0..200).map(|number| played.refuses_of(channel, "write", &format!("{number}.txt"), 1)));
    }
    let (taken, refused): (Vec<_>, Vec<_>) = answers.iter().partition(|why| why.is_empty());
    assert_eq!((taken.len(), refused.len(), refused.iter().all(|why| *why == "no room")), (190, 1810, true), "200 with the settings of each");
    let kept = played.files.walk(Path::new("/leafpeek-data")).len();
    assert!(kept < 300, "{kept} files, and at 2,200 nothing is saved any more");
}

#[test]
fn what_is_added_to_a_file_changes_only_its_last_parts() {
    let played = running(&["one"]);
    played.wants(1, &wanted("write", "a.txt", Some(900_000)), &vec![b'x'; 900_000]);
    let path = Path::new("/leafpeek-data").join(ITS).join("a.txt");
    let version = played.files.state(Path::new("/")).0;
    played.wants(1, &wanted("append", "a.txt", Some(10)), b"0123456789");
    let changed = played.files.changed_since(&path, version).unwrap();
    assert_eq!((changed.all, changed.parts), (false, vec![900_000 / 4096]));
}

#[test]
fn files_can_be_had_before_a_plugin_is_ready_and_while_it_ends() {
    let played = Played::of(&[file("one", "")]);
    played.step();
    assert_eq!(played.refuses(&wanted("write", "a.txt", Some(5)), b"early"), "");
    played.says(1, READY);
    played.draws(1, "x");
    let told = played.told(&played.call(vec!["goodbye".into()]));
    assert_eq!(sent(&told, 1).last().map(String::as_str), Some("goodbye"));
    assert_eq!(played.refuses(&wanted("write", "a.txt", Some(4)), b"last"), "");
    assert_eq!(ends(&played.says(1, BYE)), [1]);
    played.call(vec!["close".into()]);
    assert_eq!(played.files.read(&Path::new("/leafpeek-data").join(ITS).join("a.txt")).unwrap(), b"last");
}

#[test]
fn an_answer_about_a_file_holds_up_no_view_and_is_no_drawing() {
    let played = running(&["one"]);
    played.step();
    played.wants(1, &wanted("list", "", None), b"");
    assert!(played.waits(), "it still owes its drawing");
    assert!(played.draws(1, "now").view && !played.waits());
}

/// Neither while it owes a drawing, nor before it is ready.
#[test]
fn one_that_goes_on_asking_for_its_files_and_does_nothing_else_hangs_all_the_same() {
    for ready in [true, false] {
        let played = if ready { running(&["one"]) } else { Played::of(&[file("one", "")]) };
        played.step();
        let mut ended = Vec::new();
        for _ in 0..10 {
            assert_eq!(ended, [0; 0]);
            played.wants(1, r#"{"type":"file","does":"list"}"#, b"");
            ended.extend(ends(&Told { view: false, plugins: played.guard_answers(1, 1) }));
        }
        assert_eq!(ended, [1]);
    }
}

#[test]
fn of_those_that_were_told_goodbye_only_one_that_did_not_end_counts_as_ended_forcibly() {
    let played = running(&["ends", "stays"]);
    played.call(vec!["goodbye".into()]);
    assert_eq!(ends(&played.says(1, BYE)), [1]);
    played.call(vec!["close".into()]);
    let forced = |of: &str| played.log(of).contains("ended forcibly; it did not end within 2 seconds");
    assert_eq!([forced("plugins/ends"), forced("plugins/stays")], [false, true]);
}
