//! What only threads, or the moment at which something happens, can do wrong. Everything that has one answer whatever the order is in the book
//! `host-plugins.jsonl.gz`.

use std::sync::OnceLock;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

use super::super::Intake;
use super::super::blame::OFTEN;
use super::super::threads::refusing;
use super::*;
use crate::given::{CoreLog, Line};

struct Quiet;

impl CoreLog for Quiet {
    fn take(&self, _: Line) {}
}

/// Its hook is done when it ends.
struct NoEvents(Arc<Hook>);

impl Events for NoEvents {
    fn poll(&self) -> Vec<News> {
        Vec::new()
    }
    fn end(&self) {
        (self.0)();
    }
}

type Hook = Box<dyn Fn() + Send + Sync>;

/// What stands for a plugin's program.
struct Made {
    intake: Intake,
    crashed: AtomicBool,
    ended: AtomicBool,
    /// Done while somebody waits for its end.
    at_end: Arc<Hook>,
    /// How it was told of pictures.
    told: Mutex<Vec<&'static str>>,
    hello: Json,
}

impl Run for Made {
    fn intake(&self) -> &Intake {
        &self.intake
    }
    fn running(&self) -> bool {
        !self.crashed.load(Ordering::SeqCst) && !self.has_ended()
    }
    fn stuck(&self) -> bool {
        false
    }
    fn waiting(&self) -> usize {
        0
    }
    fn send(&self, _: &Json) {}
    fn send_state(&self, _: &Arc<Vec<u8>>) {
        locked(&self.told).push("state");
    }
    fn send_look(&self, _: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        locked(&self.told).push(if showing.is_some() { "look and what is shown" } else { "look" });
    }
    fn send_showing(&self, _: &Arc<Vec<u8>>) {
        locked(&self.told).push("what is shown");
    }
    fn stepped(&self, _: f64) {}
    fn silence(&self) {}
    fn output_ended(&self, _: f64) -> bool {
        true
    }
    fn how_it_ended(&self) -> String {
        "stopped with exit code 1".to_owned()
    }
    fn ask_to_end(&self) {}
    fn end(&self, _: f64) -> bool {
        (self.at_end)();
        self.ended.store(true, Ordering::SeqCst);
        false
    }
    fn aside(&self, work: Box<dyn FnOnce() + Send>, name: String) -> Option<JoinHandle<()>> {
        threads::aside(work, name)
    }
}

impl Made {
    fn has_ended(&self) -> bool {
        self.ended.load(Ordering::SeqCst)
    }
}

/// Starts them, and keeps each.
struct Makes {
    runs: Mutex<Vec<Arc<Made>>>,
    /// Done while a program starts, once there is one.
    at_start: Mutex<Option<Hook>>,
    at_end: Arc<Hook>,
    /// Why no plugin may run.
    barred: Option<&'static str>,
    /// Whether that is known by now.
    ready: AtomicBool,
    shuts_in: bool,
    /// How often the plugin was subscribed to events.
    subscribed: Arc<AtomicUsize>,
}

impl Starts for Makes {
    fn barred(&self, manifest: &Manifest) -> Option<String> {
        self.barred.filter(|_| self.ready(manifest)).map(str::to_owned)
    }

    fn shuts_in(&self, _: &Manifest) -> bool {
        self.shuts_in
    }

    fn ready(&self, _: &Manifest) -> bool {
        self.ready.load(Ordering::SeqCst)
    }

    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let hello = start.hello();
        let intake = Intake::new(start.manifest, start.on_collect, start.hide, start.core_log, start.clock);
        let run = Arc::new(Made { intake, crashed: AtomicBool::new(false), ended: AtomicBool::new(false), at_end: self.at_end.clone(), told: Mutex::default(), hello });
        locked(&self.runs).push(run.clone());
        let meanwhile = locked(&self.at_start).take();
        if let Some(meanwhile) = meanwhile {
            meanwhile();
        }
        Ok(run)
    }
}

impl Makes {
    fn count(&self) -> usize {
        locked(&self.runs).len()
    }

    fn newest(&self) -> Arc<Made> {
        locked(&self.runs).last().cloned().unwrap_or_else(|| unreachable!("nothing was started"))
    }
}

/// One plugin that is on, and what starts it. `at_end` is done while its program ends.
fn plugins(at_end: Hook) -> (Arc<Plugins>, Arc<Makes>) {
    plugins_of(at_end, b"title: One\ncommand: [x]")
}

fn plugins_of(at_end: Hook, yaml: &[u8]) -> (Arc<Plugins>, Arc<Makes>) {
    plugins_with(at_end, yaml, Besides::default())
}

/// What most tests here do not need.
#[derive(Default)]
struct Besides {
    /// Does what the plugin asks, and whether the plugin may ask.
    collector: Option<(Arc<dyn Collector>, bool)>,
    /// Why no plugin may run.
    barred: Option<&'static str>,
    /// Whether plugins wait for `release`.
    held: bool,
    /// Whether a page shuts them in.
    shuts_in: bool,
    /// Done when a plugin gets no more events.
    no_more_events: Option<Hook>,
}

fn plugins_with(at_end: Hook, yaml: &[u8], besides: Besides) -> (Arc<Plugins>, Arc<Makes>) {
    let collects = besides.collector.as_ref().is_some_and(|(_, collects)| *collects);
    plugins_among(at_end, vec![Manifest { collects, ..manifest("one", yaml, true) }], besides)
}

/// What this plugin.yaml says, of a plugin that comes with LeafPeek or not.
fn manifest(name: &str, yaml: &[u8], own: bool) -> Manifest {
    let log: Log = Arc::new(Quiet);
    let found = Manifest::of(yaml, &Path::new("/plugins").join(name), Path::new("python"), &log);
    Manifest { own, ..found.unwrap_or_else(|(_, why)| unreachable!("{why}")) }
}

fn plugins_among(at_end: Hook, manifests: Vec<Manifest>, besides: Besides) -> (Arc<Plugins>, Arc<Makes>) {
    let Besides { collector, barred, held, shuts_in, no_more_events } = besides;
    let no_more_events = Arc::new(no_more_events.unwrap_or_else(nothing));
    let log: Log = Arc::new(Quiet);
    let makes = Arc::new(Makes {
        runs: Mutex::default(),
        at_start: Mutex::default(),
        at_end: Arc::new(at_end),
        barred,
        ready: AtomicBool::new(true),
        shuts_in,
        subscribed: Arc::default(),
    });
    let subscribed = makes.subscribed.clone();
    let given = Given {
        loaded: None,
        subscribe: Arc::new(move |_| {
            subscribed.fetch_add(1, Ordering::SeqCst);
            Arc::new(NoEvents(no_more_events.clone()))
        }),
        settings: Arc::new(|_| Vec::new()),
        plugin_log: Arc::new(|_| None),
        collector: collector.map(|(collector, _)| collector),
        hide: None,
        starts: makes.clone(),
        files: Arc::new(files::Memory::new(|| 0.0)),
        log,
        clock: Arc::new(|| 0.0),
        shown: Arc::new(|path| path.display().to_string()),
    };
    (Arc::new(Plugins::new(manifests, Path::new("/data"), given, held)), makes)
}

fn only(plugins: &Plugins) -> Arc<Running> {
    plugins.all().first().cloned().unwrap_or_else(|| unreachable!("there is one plugin"))
}

fn nothing() -> Hook {
    Box::new(|| ())
}

#[test]
fn a_plugin_that_may_not_run_here_never_starts_and_says_why_while_it_is_wanted() {
    let why = "One is off: no.";
    let told = |plugins: &Plugins| {
        let nothing = Object::new();
        plugins.step(1.0, nothing);
        (only(plugins).on(), only(plugins).shown_problem())
    };
    let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { barred: Some("no."), ..Besides::default() });
    assert_eq!(told(&plugins), (false, why.to_owned()));
    only(&plugins).turn(false);
    assert_eq!(told(&plugins), (false, String::new()));
    only(&plugins).turn(true);
    assert_eq!(told(&plugins), (false, why.to_owned()));
    // While plugins are held, nothing is said of it yet
    let (held, also) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { barred: Some("no."), held: true, ..Besides::default() });
    only(&held).turn(true);
    assert_eq!(told(&held), (false, String::new()));
    held.release();
    assert_eq!(told(&held), (false, why.to_owned()));
    // One that its player had turned off says nothing
    let (off, _) = plugins_with(nothing(), b"title: One\ncommand: [x]\non: false", Besides { barred: Some("no."), ..Besides::default() });
    assert_eq!(told(&off), (false, String::new()));
    assert_eq!(makes.count() + also.count(), 0);
}

#[test]
fn a_plugin_waits_until_it_is_known_how_it_is_started() {
    for barred in [None, Some("no.")] {
        let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { barred, held: true, ..Besides::default() });
        makes.ready.store(false, Ordering::SeqCst);
        plugins.release();
        let after_a_step = || {
            plugins.step(1.0, Object::new());
            (only(&plugins).on(), only(&plugins).shown_problem(), makes.count())
        };
        assert_eq!(after_a_step(), (true, String::new(), 0));
        makes.ready.store(true, Ordering::SeqCst);
        assert_eq!(after_a_step(), if barred.is_none() { (true, String::new(), 1) } else { (false, "One is off: no.".to_owned(), 0) });
        assert_eq!(locked(&only(&plugins).state).events.is_some(), barred.is_none(), "events would wait for a plugin that is off");
    }
}

/// A page can ask at any moment, also while the plugin is being turned off.
#[test]
fn a_plugin_that_may_not_run_is_never_seen_off_without_its_reason() {
    let (seen, asked) = (Arc::new(Mutex::new(Vec::new())), Arc::new(OnceLock::<Weak<Plugins>>::new()));
    let (sees, asks) = (seen.clone(), asked.clone());
    let page = move || locked(&sees).extend(asks.get().and_then(Weak::upgrade).map(|plugins| (only(&plugins).on(), only(&plugins).shown_problem())));
    let besides = Besides { barred: Some("no."), held: true, no_more_events: Some(Box::new(page)), ..Besides::default() };
    let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", besides);
    _ = asked.set(Arc::downgrade(&plugins));
    makes.ready.store(false, Ordering::SeqCst);
    plugins.release();
    makes.ready.store(true, Ordering::SeqCst);
    plugins.step(1.0, Object::new());
    assert_eq!(*locked(&seen), [(false, "One is off: no.".to_owned())]);
}

#[test]
fn closing_waits_for_a_plugin_that_was_just_turned_off() {
    let closing = Arc::new(AtomicBool::new(false));
    let seen = closing.clone();
    // It takes its time to end, and still does so when LeafPeek closes
    let (plugins, makes) = plugins(Box::new(move || {
        while !seen.load(Ordering::SeqCst) {
            std::thread::yield_now();
        }
        (0..10_000).for_each(|_| std::thread::yield_now());
    }));
    plugins.step(0.0, Object::new());
    only(&plugins).turn(false);
    assert!(!makes.newest().has_ended(), "turning it off does not wait");
    closing.store(true, Ordering::SeqCst);
    plugins.close();
    assert!(makes.newest().has_ended(), "its program was left running");
}

#[test]
fn a_plugin_turned_off_is_ended_also_when_no_thread_can_start() {
    let (plugins, makes) = plugins(nothing());
    plugins.step(0.0, Object::new());
    refusing::after(Some(0));
    only(&plugins).turn(false);
    refusing::after(None);
    assert!(makes.newest().has_ended());
    plugins.close();
}

#[test]
fn a_plugin_turned_off_while_it_starts_is_ended() {
    let (plugins, makes) = plugins(nothing());
    let plugin = only(&plugins).clone();
    *locked(&makes.at_start) = Some(Box::new(move || plugin.turn(false)));
    plugins.step(0.0, Object::new());
    assert!(makes.newest().has_ended());
    assert!(only(&plugins).process().is_none(), "nobody would end it");
}

#[test]
fn a_plugin_that_starts_while_leafpeek_closes_is_ended() {
    let (plugins, makes) = plugins(nothing());
    let closes = plugins.clone();
    *locked(&makes.at_start) = Some(Box::new(move || closes.close()));
    plugins.step(0.0, Object::new());
    assert!(makes.newest().has_ended());
}

/// A step that the host stopped waiting for can go on after the closing.
#[test]
fn a_step_after_the_closing_starts_nothing() {
    let (plugins, makes) = plugins(nothing());
    plugins.close();
    plugins.step(0.0, Object::new());
    // As when the closing comes after `Plugins::step` looked whether it was closed
    let nothing = || Lines::new(|_| Json::Null);
    let told = Told { look: OfLooks(nothing()), showings: Showings { number: None, look: nothing(), showing: nothing(), is_another: false } };
    only(&plugins).step(1.0, &told);
    assert_eq!(makes.count(), 0);
}

#[test]
fn turning_a_plugin_off_and_on_forgets_its_crashes() {
    let (plugins, makes) = plugins(nothing());
    let mut now = 0.0;
    let mut crash = || {
        now += 20.0; // longer than any wait before it is started again, and all of it within the ten minutes
        plugins.step(now, Object::new());
        makes.newest().crashed.store(true, Ordering::SeqCst);
        plugins.step(now, Object::new());
    };
    (1..OFTEN).for_each(|_| crash());
    assert!(only(&plugins).on());
    only(&plugins).turn(false);
    only(&plugins).turn(true);
    (1..OFTEN).for_each(|_| crash());
    assert!(only(&plugins).on(), "the crashes from before count no longer");
    crash();
    assert!(!only(&plugins).on(), "and those after it do");
    assert_eq!(only(&plugins).shown_problem(), "One stopped, and was turned off", "its program is ended for certain, so nobody is told to close anything");
    assert_eq!(makes.count(), 2 * OFTEN - 1);
}

/// Counts how often a task's recording is ended.
struct Ends(AtomicUsize);

impl Collector for Ends {
    fn ask(&self, _: &Json, _: Arc<dyn Fn(Json) + Send + Sync>) {}
    fn folder(&self) -> PathBuf {
        PathBuf::from("/tasks")
    }
    fn pictures_from(&self) -> Option<String> {
        None
    }
    fn end(&self) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
}

/// After `test_a_crash_of_the_development_plugin_ends_its_task_recording` and `test_another_plugin_ending_ends_no_task_recording`.
#[test]
fn a_crash_of_the_development_plugin_ends_its_task_recording_and_that_of_another_does_not() {
    for collects in [true, false] {
        let ends = Arc::new(Ends(AtomicUsize::new(0)));
        let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { collector: Some((ends.clone(), collects)), ..Besides::default() });
        plugins.step(0.0, Object::new());
        assert_eq!(ends.0.load(Ordering::SeqCst), 0);
        makes.newest().crashed.store(true, Ordering::SeqCst);
        plugins.step(1.0, Object::new());
        assert_eq!(ends.0.load(Ordering::SeqCst), usize::from(collects));
    }
}

/// Each plugin is told of development mode, not only the one that may collect: any of LeafPeek's own can have something for a report.
#[test]
fn a_plugin_is_told_whether_it_is_development_mode() {
    use types::FromJson;
    use types::protocol::{Hello, ToPlugin};
    for development in [true, false] {
        let collector = development.then(|| (Arc::new(Ends(AtomicUsize::new(0))) as Arc<dyn Collector>, false));
        let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { collector, ..Besides::default() });
        plugins.step(0.0, Object::new());
        let hello = &makes.newest().hello;
        assert_eq!(hello.get("development").and_then(Json::truth), development.then_some(true));
        assert!(matches!(ToPlugin::from_json(hello), Some(ToPlugin::Hello(Hello { development: told, .. })) if told == development));
    }
}

/// LeafPeek's last lines about a run wait for its output, on a thread; without one they are written at once.
#[test]
fn work_is_done_once_with_a_thread_and_without_one() {
    for allowed in [None, Some(0)] {
        let count = Arc::new(AtomicUsize::new(0));
        let counts = count.clone();
        refusing::after(allowed);
        let work = move || {
            counts.fetch_add(1, Ordering::SeqCst);
        };
        let thread = threads::aside(Box::new(work), "one".to_owned());
        refusing::after(None);
        assert_eq!(thread.is_some(), allowed.is_none());
        assert!(thread.is_none_or(|thread| thread.join().is_ok()));
        assert_eq!(count.load(Ordering::SeqCst), 1);
    }
}

/// It was told of the last look before it crashed. The run after that one knows nothing of it.
#[test]
fn a_plugin_that_is_started_again_is_told_of_the_look_again() {
    let (plugins, makes) = plugins_of(nothing(), b"title: One\ncommand: [x]\nevery_picture: true");
    let values = types::Snapshot::default();
    let look = send::State { time: 0.0, picture_time: None, new_picture_time: None, values: &values, areas: &[], scale: 1, text_size: 1.0, unread: &[] };
    let to_show = ToShow { number: 1, look, showing: None };
    let told = || std::mem::take(&mut *locked(&makes.newest().told));
    plugins.step_with(0.0, &look, &to_show);
    plugins.show(0.05, &to_show);
    assert_eq!(told(), ["look", "what is shown"]);
    makes.newest().crashed.store(true, Ordering::SeqCst);
    plugins.step_with(0.1, &look, &to_show);
    plugins.step_with(20.0, &look, &to_show);
    assert_eq!((makes.count(), told()), (2, vec!["look"]));
}

/// One that did not ask for every picture gets one state in each step, and nothing between.
#[test]
fn only_a_plugin_that_asked_for_every_picture_is_told_of_more_than_the_states() {
    let values = types::Snapshot::default();
    let look = send::State { time: 0.0, picture_time: None, new_picture_time: None, values: &values, areas: &[], scale: 1, text_size: 1.0, unread: &[] };
    let told = |yaml: &[u8]| {
        let (plugins, makes) = plugins_of(nothing(), yaml);
        for number in 1..=2 {
            let to_show = ToShow { number, look, showing: Some(look) };
            plugins.step_with(number as f64, &look, &to_show);
            plugins.show(number as f64 + 0.5, &to_show);
        }
        locked(&makes.newest().told).clone()
    };
    assert_eq!(told(b"title: One\ncommand: [x]"), ["state", "state"]);
    let each = ["look and what is shown", "what is shown"];
    assert_eq!(told(b"title: One\ncommand: [x]\nevery_picture: true"), [each, each].concat());
}

/// What happens in the pause waits for its next run. A program is subscribed when it starts, as ever.
#[test]
fn one_that_is_shut_in_is_subscribed_again_as_soon_as_it_has_ended() {
    for (shuts_in, in_the_pause) in [(true, 3), (false, 2)] {
        let (plugins, makes) = plugins_with(nothing(), b"title: One\ncommand: [x]", Besides { shuts_in, ..Besides::default() });
        let step = |now| plugins.step(now, Object::new());
        let subscribed = || makes.subscribed.load(Ordering::SeqCst);
        step(0.0);
        assert_eq!((makes.count(), subscribed()), (1, 1));
        makes.newest().crashed.store(true, Ordering::SeqCst);
        step(1.0);
        step(2.0); // one of LeafPeek's own that is shut in starts at once the first time, a program after a second
        assert_eq!((makes.count(), subscribed()), (2, 2));
        makes.newest().crashed.store(true, Ordering::SeqCst);
        step(3.0);
        assert_eq!((makes.count(), subscribed()), (2, in_the_pause));
        step(8.0);
        assert_eq!((makes.count(), subscribed()), (3, 3), "once for each run");
    }
}

/// The names of the plugins that are on, after a step long enough after the start that none waits for another any more.
fn on_after_a_step(plugins: &Plugins) -> Vec<String> {
    plugins.step(1.0, Object::new());
    plugins.step(1000.0, Object::new());
    plugins.all().iter().filter(|plugin| plugin.on()).map(|plugin| plugin.manifest().name.clone()).collect()
}

const MARKED: &[u8] = b"title: Marked\ncommand: [x]\nwithout_game: true";
const PLAIN: &[u8] = b"title: Plain\ncommand: [x]";

#[test]
fn without_a_game_only_a_marked_plugin_of_leafpeek_s_own_starts() {
    for shuts_in in [false, true] {
        let all = vec![manifest("marked", MARKED, true), manifest("plain", PLAIN, true), manifest("strange", MARKED, false)];
        let (plugins, makes) = plugins_among(nothing(), all, Besides { held: true, shuts_in, ..Besides::default() });
        assert_eq!(on_after_a_step(&plugins), [""; 0]);
        plugins.look();
        assert_eq!((on_after_a_step(&plugins), makes.count()), (vec!["marked".to_owned()], 1), "{shuts_in}");
        // Nothing that is done to the others has them start
        for plugin in plugins.all().iter().filter(|plugin| plugin.manifest().name != "marked") {
            plugin.click("resume");
            plugin.input("search", "x");
            plugin.turn(false);
            plugin.turn(true);
        }
        assert_eq!((on_after_a_step(&plugins), makes.count()), (vec!["marked".to_owned()], 1), "{shuts_in}");
        plugins.close();
    }
}

/// Such a one is refused already when its file is read. This is what holds should that ever change.
#[test]
fn a_plugin_from_a_file_that_takes_a_place_while_leafpeek_looks_is_held_and_leafpeek_s_own_runs_again_after_it() {
    let all = vec![manifest("marked", MARKED, true), manifest("plain", PLAIN, true)];
    let (plugins, makes) = plugins_among(nothing(), all, Besides { held: true, shuts_in: true, ..Besides::default() });
    plugins.look();
    assert_eq!((on_after_a_step(&plugins), makes.count()), (vec!["marked".to_owned()], 1));
    plugins.put(manifest("marked", MARKED, false));
    plugins.put(manifest("another", MARKED, false));
    plugins.put(manifest("plain", PLAIN, true));
    assert_eq!((on_after_a_step(&plugins), makes.count()), (Vec::new(), 1));
    plugins.put(manifest("marked", MARKED, true));
    assert_eq!((on_after_a_step(&plugins), makes.count()), (vec!["marked".to_owned()], 2));
    plugins.close();
}
