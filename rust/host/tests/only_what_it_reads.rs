//! A plugin gets of a state what its `reads` names, and nothing that is read for another one alone: by no message, between two looks, and after a crash. The
//! words that stand for what was read are made up.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use engine::subscriptions::{Subscription, Subscriptions};
use files::Memory;
use leafpeek_host::driven::{InProgram, Speaks};
use leafpeek_host::given::{CoreLog, Line, Log};
use leafpeek_host::plugins::{Events, Given, Manifest, News, OF_THE_ENGINE, PANELS, Plugins, Portion, ToShow};
use reader::analysis::ALL;
use reader::panels::Panel;
use types::protocol::send::{self, Rule};
use types::{Accepted, Data, Event, Json, Object, ReadArea, Snapshot, UnreadPart, Value};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// The panels that every plugin gets.
const ALWAYS: [&str; 3] = ["status_bar", "minimap", "change_channel"];

fn is_always(panel: &&dyn Panel) -> bool {
    ALWAYS.contains(&panel.name())
}

fn values_of<'a>(panels: impl Iterator<Item = &'a &'static dyn Panel>) -> BTreeSet<&'static str> {
    panels.flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied().collect()
}

fn readers_of<'a>(panels: impl Iterator<Item = &'a &'static dyn Panel>) -> BTreeSet<&'static str> {
    panels.flat_map(|panel| panel.readers()).map(|reader| reader.name()).collect()
}

/// Everything that LeafPeek can read, all at once: each value is a text with its own name in it, and each reader has an area and a part that does not read.
struct Everything {
    values: Snapshot,
    areas: Vec<(&'static str, ReadArea)>,
    unread: Vec<UnreadPart>,
}

impl Everything {
    /// `word` begins each value.
    fn read(word: &str) -> Self {
        let value = |name| (name, Accepted { value: Some(Value::Text(format!("{word} {name}."))), read_at: 1.0, visible: true });
        let area = ReadArea { x: 1, y: 2, width: 3, height: 4, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: true };
        let readers = readers_of(ALL.iter());
        Self {
            values: Snapshot(values_of(ALL.iter()).into_iter().chain(OF_THE_ENGINE).map(value).collect()),
            areas: readers.iter().map(|name| (*name, area.clone())).collect(),
            unread: readers.iter().map(|reader| UnreadPart { reader, part: "part", code: "covered", facts: Vec::new(), place: None }).collect(),
        }
    }

    fn state(&self) -> send::State<'_> {
        let Self { values, areas, unread } = self;
        send::State { time: 1.0, picture_time: Some(1.0), new_picture_time: Some(1.0), values, areas, scale: 1, text_size: 1.0, unread }
    }
}

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

/// The messages that each plugin got, by its name.
type Heard = Arc<Mutex<Vec<(String, Json)>>>;

/// A plugin that notes what it gets, and breaks once when it is told to.
struct Hears(String, Heard, Arc<AtomicBool>);

impl Speaks for Hears {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        self.1.lock().unwrap_or_else(PoisonError::into_inner).push((self.0.clone(), message.clone()));
        if self.2.swap(false, Ordering::SeqCst) { Err("it broke".to_owned()) } else { Ok(Vec::new()) }
    }
    fn broke(&self) -> Vec<String> {
        Vec::new()
    }
}

/// As the core hands events on.
struct Its(Arc<Subscription>);

impl Events for Its {
    fn poll(&self) -> Vec<News> {
        self.0.poll().iter().map(|event| News { kind: event.kind.to_owned(), message: types::ToJson::to_json(event) }).collect()
    }
    fn end(&self) {
        self.0.end();
    }
}

struct Played {
    plugins: Plugins,
    engine: Arc<Subscriptions>,
    heard: Heard,
    breaks: Arc<AtomicBool>,
}

impl Played {
    /// Plugins by their names and what stands in their plugin.yaml. All count as LeafPeek's own, which only lets them ask for every picture.
    fn of(plugins: &[(&str, &str)]) -> Result<Self, String> {
        let log: Log = Arc::new(Nobody);
        let manifest = |(name, yaml): &(&str, &str)| {
            let yaml = format!("title: One\ncommand: [x]\n{yaml}");
            Manifest::of(yaml.as_bytes(), &Path::new("/plugins").join(name), Path::new("python"), &log).map(|made| Manifest { own: true, ..made }).map_err(|(_, why)| why)
        };
        let manifests = plugins.iter().map(manifest).collect::<Result<Vec<_>, _>>()?;
        let (engine, heard, breaks) = (Arc::new(Subscriptions::new(engine::Log::default())), Heard::default(), Arc::<AtomicBool>::default());
        let (events, hears, broken) = (engine.clone(), heard.clone(), breaks.clone());
        let files = Arc::new(Memory::new(|| 0.0));
        let starts = InProgram {
            makes: Box::new(move |manifest, _| Some(Box::new(Hears(manifest.name.clone(), hears.clone(), broken.clone())))),
            version: "0".to_owned(),
            files: files.clone(),
            time: Arc::new(|| 0.0),
        };
        let given = Given {
            loaded: None,
            subscribe: Arc::new(move |kinds| Arc::new(Its(events.subscribe(kinds.iter().cloned())))),
            settings: Arc::new(|_| Vec::new()),
            plugin_log: Arc::new(|_| None),
            collector: None,
            hide: None,
            starts: Arc::new(starts),
            files,
            log: log.clone(),
            clock: Arc::new(|| 0.0),
            shown: Arc::new(|path: &Path| path.display().to_string()),
        };
        Ok(Self { plugins: Plugins::new(manifests, &PathBuf::from("/data"), given, false), engine, heard, breaks })
    }

    /// A step after this look, in which what is shown is another picture, if there is one.
    fn step(&self, now: f64, number: u64, look: &Everything, showing: Option<&Everything>) {
        self.plugins.step_with(now, &look.state(), &ToShow { number, look: look.state(), showing: showing.map(Everything::state) });
    }

    /// What this plugin got since the last time somebody asked, but for its first message.
    fn heard(&self, plugin: &str) -> Vec<Json> {
        let mut heard = self.heard.lock().unwrap_or_else(PoisonError::into_inner);
        let (its, others) = std::mem::take(&mut *heard).into_iter().partition(|(name, _)| name == plugin);
        *heard = others;
        let its: Vec<(String, Json)> = its;
        its.into_iter().map(|(_, message)| message).filter(|message| message.get("type").and_then(Json::text) != Some("hello")).collect()
    }
}

/// The names of a message's values, and the readers of its unread parts.
fn told(message: &Json) -> (BTreeSet<&str>, BTreeSet<&str>) {
    let values = message.get("values").and_then(Json::object).into_iter().flat_map(Object::names).collect();
    let unread = message.get("unread").and_then(Json::list).unwrap_or_default().iter().filter_map(|one| one.get("reader")?.text()).collect();
    (values, unread)
}

/// Whether a message has just what a plugin gets that names these panels: these values and unread parts, not a word of another, and every place.
fn is_the_portion_of(message: &Json, named: &[&str]) -> Result<(), String> {
    let gets = |panel: &&&'static dyn Panel| is_always(panel) || named.contains(&panel.name());
    let values: BTreeSet<&str> = values_of(ALL.iter().filter(gets)).into_iter().chain(OF_THE_ENGINE).collect();
    let readers = readers_of(ALL.iter().filter(gets));
    if told(message) != (values, readers) {
        return Err(format!("with {named:?} it got {:?}", told(message)));
    }
    let written = message.written();
    let others = values_of(ALL.iter().filter(|panel| !gets(panel)));
    if let Some(other) = others.iter().find(|name| written.contains(&format!(" {name}."))) {
        return Err(format!("with {named:?} it got what {other} says"));
    }
    let areas = message.get("areas").and_then(Json::object).ok_or("no areas")?.names().collect::<BTreeSet<_>>();
    if areas == readers_of(ALL.iter()) { Ok(()) } else { Err(format!("with {named:?} it got the places {areas:?}")) }
}

#[test]
fn each_plugin_gets_the_panels_that_it_names_and_no_other() -> Tried {
    let alone: Vec<(&str, String)> = PANELS.iter().map(|panel| (*panel, format!("reads: [{panel}]"))).collect();
    let mut plugins: Vec<(&str, &str)> = alone.iter().map(|(name, yaml)| (*name, yaml.as_str())).collect();
    // As the Market Analyzer and the Debugger, which are what the others' panels are read for
    plugins.extend([
        ("market", "reads: [player_shop, descriptions, to_sell, dragged_item, character_info]"),
        ("debugger", "reads: all\nevery_picture: true"),
        ("nothing", "reads: []"),
        ("silent", ""),
        ("wrong", "reads: [player_shops]"),
    ]);
    let played = Played::of(&plugins)?;
    for step in 1..=2_u32 {
        played.step(f64::from(step), u64::from(step), &Everything::read("Seller"), None);
        for (name, _) in &plugins {
            let heard = played.heard(name);
            let [message] = heard.as_slice() else { return Err(format!("{name} got {} messages", heard.len()).into()) };
            assert_eq!(message.get("type").and_then(Json::text), Some(if *name == "debugger" { "now" } else { "state" }));
            match *name {
                "market" => is_the_portion_of(message, &["player_shop", "descriptions", "to_sell", "dragged_item", "character_info"])?,
                "nothing" => is_the_portion_of(message, &[])?,
                // One that does not say, or not so that LeafPeek understands it, misses nothing (docs/plugins.md)
                "debugger" | "silent" | "wrong" => is_the_portion_of(message, &PANELS)?,
                panel => is_the_portion_of(message, &[panel])?,
            }
        }
    }
    Ok(())
}

/// What is shown between two looks goes other ways than a state, and so does the first message after a crash.
#[test]
fn a_plugin_that_is_told_of_every_picture_gets_no_more() -> Tried {
    let played = Played::of(&[("shows", "reads: [shop]\nevery_picture: true"), ("other", "reads: all\nevery_picture: true")])?;
    let (look, newer) = (Everything::read("Seller"), Everything::read("Another"));
    let check = |count: usize| -> Tried {
        let heard = played.heard("shows");
        assert_eq!(heard.len(), count);
        heard.iter().try_for_each(|message| is_the_portion_of(message, &["shop"]))?;
        Ok(played.heard("other").iter().try_for_each(|message| is_the_portion_of(message, &PANELS))?)
    };
    played.step(0.0, 1, &look, Some(&newer));
    check(2)?; // the look, and right after it what is shown
    played.plugins.show(0.05, &ToShow { number: 1, look: look.state(), showing: Some(newer.state()) });
    check(1)?;
    played.plugins.show(0.1, &ToShow { number: 2, look: newer.state(), showing: None });
    check(1)?;
    played.breaks.store(true, Ordering::SeqCst);
    played.step(0.2, 2, &newer, None); // it breaks at this one
    check(1)?;
    played.step(0.3, 2, &newer, None);
    check(0)?;
    played.step(20.0, 2, &newer, Some(&look)); // it was started again, and is told of the look once more
    check(2)
}

#[test]
fn a_plugin_that_is_started_again_gets_no_more_than_before() -> Tried {
    let played = Played::of(&[("one", "reads: [inventory]")])?;
    let look = Everything::read("Seller");
    played.breaks.store(true, Ordering::SeqCst); // at its first message, which is no state
    for now in [0.0, 0.1, 20.0, 20.1] {
        played.step(now, 1, &look, None);
    }
    let heard = played.heard("one");
    assert_eq!(heard.len(), 2);
    Ok(heard.iter().try_for_each(|message| is_the_portion_of(message, &["inventory"]))?)
}

/// `Plugins::step` takes a state as JSON, from programs that have it so.
#[test]
fn a_state_that_is_json_already_is_portioned_too() -> Tried {
    let played = Played::of(&[("one", "reads: [shop]"), ("shows", "reads: [inventory]\nevery_picture: true")])?;
    let everything = Everything::read("Seller");
    let mut state = send::state(&everything.state(), &send::Everything).object().cloned().ok_or("no object")?;
    state.remove("type");
    played.plugins.step(0.0, state);
    for (name, panel) in [("one", "shop"), ("shows", "inventory")] {
        let heard = played.heard(name);
        assert_eq!(heard.len(), 1);
        heard.iter().try_for_each(|message| is_the_portion_of(message, &[panel]))?;
    }
    Ok(())
}

/// An event brings its panels to be read, but not to the plugin.
#[test]
fn a_plugin_gets_the_events_that_it_names_and_not_what_they_are_told_from() -> Tried {
    let played = Played::of(&[("one", "events: [exp_received]\nreads: []"), ("two", "events: [item_gained]\nreads: [gain_messages]"), ("none", "reads: all")])?;
    let needed = |name: &str| played.plugins.all().iter().find(|one| one.manifest().name == name).and_then(|one| one.manifest().reads.clone());
    assert_eq!(needed("one"), Some(BTreeSet::from(["gain_messages".to_owned()])), "it is read because of the event");
    let event = |sequence, kind| Event { kind, stint: 1, time: 1.0, sequence, data: vec![("amount", Data::Whole(5))], frequent: false };
    played.engine.publish(&[event(1, "exp_received"), event(2, "item_gained"), event(3, "mesos_gained")]);
    played.step(1.0, 1, &Everything::read("Seller"), None);
    for (name, kinds, panels) in [("one", vec!["exp_received"], vec![]), ("two", vec!["item_gained"], vec!["gain_messages"]), ("none", vec![], PANELS.to_vec())] {
        let heard = played.heard(name);
        let (state, events) = heard.split_last().ok_or("it got nothing")?;
        assert_eq!(events.iter().filter_map(|one| one.get("event")?.get("kind")?.text()).collect::<Vec<_>>(), kinds);
        is_the_portion_of(state, &panels)?;
    }
    Ok(())
}

/// `value_changed` holds the value itself. A plugin names that event and not the panel, so it is told only of what every plugin gets.
#[test]
fn no_event_tells_a_value_that_not_every_plugin_gets() {
    let mut looked_at = 0;
    for panel in ALL.iter().filter(|panel| !is_always(panel)) {
        for value in values_of([panel].into_iter()) {
            let definition = panel.values().iter().find(|one| one.name == value);
            assert!(definition.is_some_and(|one| !one.announced), "{value} would be announced to a plugin that does not name {}", panel.name());
            looked_at += 1;
        }
        // Values that are accepted together are announced together
        assert!(panel.checks().is_empty(), "{} has a check, whose values are announced", panel.name());
    }
    assert!(looked_at >= 11);
}

/// A new value or reader has to be given to somebody on purpose.
#[test]
fn what_is_not_known_is_kept_back_and_two_names_for_the_same_portion_are_equal() -> Tried {
    let portion = |yaml: &str| -> Result<Portion, String> {
        let played = Played::of(&[("one", yaml)])?;
        Ok(played.plugins.all().first().map(|one| Portion::of(one.manifest())).ok_or("no plugin")?)
    };
    let nothing = portion("reads: []")?;
    assert!(!nothing.value("something_new") && !nothing.reader("something_new") && nothing.value("hp") && nothing.value("server"));
    assert_eq!(nothing, portion("reads: [minimap, status_bar]")?);
    // Naming every panel is no leave to get what nobody placed: that is only for one that does not say, or not so that LeafPeek understands it
    let one_by_one = format!("reads: [{}]", PANELS.join(", "));
    for all in [portion("reads: all")?, portion(&one_by_one)?] {
        assert!(!all.value("something_new") && !all.reader("something_new"));
        assert!(values_of(ALL.iter()).into_iter().chain(OF_THE_ENGINE).all(|name| all.value(name)) && readers_of(ALL.iter()).into_iter().all(|name| all.reader(name)));
    }
    for unsaid in [portion("")?, portion("reads: [player_shops]")?] {
        assert!(unsaid.value("something_new") && unsaid.reader("something_new"));
    }
    assert_ne!(nothing, portion("reads: [shop]")?);
    // The same rule for a state that is JSON already
    let state = Everything::read("Seller");
    let mut cut = send::state(&state.state(), &send::Everything).object().cloned().ok_or("no object")?;
    nothing.cut(&mut cut);
    assert_eq!(Json::from(cut).written(), send::state(&state.state(), &nothing).written());
    Ok(())
}

/// Every panel that a plugin.yaml can name is one that is read, and the other way round; and each value and reader belongs to one panel alone.
#[test]
fn the_names_of_the_panels_are_those_that_are_read() {
    assert_eq!(BTreeSet::from(PANELS), ALL.iter().map(|panel| panel.name()).collect());
    let (mut values, mut readers) = (BTreeSet::new(), BTreeSet::new());
    for panel in ALL {
        assert!(values_of([panel].into_iter()).into_iter().all(|value| values.insert(value)), "{}", panel.name());
        assert!(readers_of([panel].into_iter()).into_iter().all(|reader| readers.insert(reader)), "{}", panel.name());
    }
}
