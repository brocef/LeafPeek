//! A throwaway program for tag v0.4.0, as rust/web/tests/from_0_4_0.rs there. It plays a made-up story on LeafPeek's core as a web page has it, and draws what
//! the page sends with the overlay. It is never merged.
//!
//! `plays` reads story.jsonl and writes raw-views.jsonl and kept/. Then less.ts of 0.4.0 makes views.jsonl of the first (message.mjs). `draws` reads that and
//! writes drawings.jsonl. All of it in the folder that FROM_0_4_0 names.
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::observation::CaptureReason;
use engine::reading_status::ReadingStatus;
use engine::subscriptions::{Subscription, Subscriptions};
use engine::view::{Looked, Shown};
use files::{Disk, Files};
use host::core::{Options, Reads, Refused, Subscribed, locked};
use host::driven::{Driven, InProgram, Steps};
use host::given::{Clock, Log};
use host::held::Shelf;
use host::joining::{CoreLogs, Places, Prints, Sentences};
use host::screen::{Around, Opens, Screen, Tells};
use host::targets::{Answer, Targets};
use leafpeek_web::plugins::{Clocks, made, manifests};
use overlay::Ask;
use overlay::settings::OverlaySettings;
use system::desktop::Target;
use system::{Action, Button, Event as Did, Shape, WindowAction};
use telling::logs::Moment;
use types::{Accepted, Data, Event, Fact, FromJson, Json, MapTitle, Object, ReadArea, Snapshot, ToJson, UnreadPart, Value};

/// The time of day at the start, and how far the clocks are ahead of UTC, in minutes.
const DAY: f64 = 1.8e9;
const START: f64 = 1000.0;

fn folder() -> PathBuf {
    std::env::var_os("FROM_0_4_0").expect("FROM_0_4_0 names the folder").into()
}

fn lines(name: &str) -> Vec<Json> {
    std::fs::read_to_string(folder().join(name)).unwrap().lines().map(|line| Json::parse(line).unwrap()).collect()
}

fn write(name: &str, lines: &[String]) {
    std::fs::write(folder().join(name), lines.iter().map(|line| format!("{line}\n")).collect::<String>()).unwrap();
}

/// The names that readers give live as long as the program.
fn lasting(text: &str) -> &'static str {
    Box::leak(text.to_owned().into_boxed_str())
}

struct Sent(Arc<Subscription>);

impl Subscribed for Sent {
    fn poll(&self) -> Vec<Event> {
        self.0.poll()
    }

    fn end(&self) {
        self.0.end();
    }
}

/// The made-up engine: it shows what a step says.
struct Shows {
    shown: Mutex<Shown>,
    news: Subscriptions,
}

impl Reads for Shows {
    fn now(&self) -> Shown {
        locked(&self.shown).clone()
    }

    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        Arc::new(Sent(self.news.subscribe(kinds.iter().cloned())))
    }

    fn need(&self, _: Option<BTreeSet<String>>) {}

    fn set_rate(&self, _: i64) {}

    fn start(&self) -> Result<(), String> {
        Ok(())
    }

    fn stop(&self) {}
}

impl Steps for Shows {
    fn open(&self) {}

    fn take(&self) {}
}

fn list<'a>(json: &'a Json, name: &str) -> &'a [Json] {
    json.get(name).and_then(Json::list).unwrap_or_default()
}

fn typed<T: FromJson>(json: &Json, name: &str) -> T {
    T::from_json(json).unwrap_or_else(|| panic!("{name} does not have the form of 0.4.0: {}", json.written()))
}

fn value(name: &str, json: &Json) -> Value {
    match name {
        "player_shop" => Value::PlayerShop(typed(json, name)),
        "shop" => Value::Shop(typed(json, name)),
        "inventory" => Value::Inventory(typed(json, name)),
        "descriptions" => Value::Descriptions(typed(json, name)),
        "equipment_numbers" => Value::EquipmentNumbers(typed(json, name)),
        "gain_lines" => Value::Gains(typed(json, name)),
        "channel_window" => Value::ChannelWindow(typed(json, name)),
        "map" if json.get("ids").is_some() => Value::MapTitle(MapTitle::from_json(json).unwrap()),
        "map" => Value::Map(typed(json, name)),
        _ => match json {
            Json::Whole(number) => Value::Whole(*number),
            Json::Fraction(number) => Value::Fraction(*number),
            Json::Text(text) => Value::Text(text.clone()),
            _ => panic!("{name} has a value of another kind"),
        },
    }
}

fn numbers(json: &Json) -> Vec<i64> {
    json.list().unwrap_or_default().iter().filter_map(Json::whole).collect()
}

fn place(json: &Json) -> Option<(i64, i64, i64, i64)> {
    if let [x, y, width, height, ..] = numbers(json)[..] { Some((x, y, width, height)) } else { None }
}

/// What the engine shows after this step, from what it showed before.
fn shown(step: &Json, before: &Shown, now: f64) -> Shown {
    let taken = step.get("taken").and_then(Json::truth).unwrap_or(true) && step.get("picture").is_some_and(|picture| !picture.is_null());
    let mut values = before.values.0.clone();
    values.iter_mut().for_each(|(_, accepted)| accepted.visible = false);
    for (name, json) in step.get("read").and_then(Json::object).unwrap().iter() {
        let accepted = Accepted { value: Some(value(name, json)), read_at: now, visible: true };
        match values.iter_mut().find(|(own, _)| *own == name) {
            Some((_, old)) => *old = accepted,
            None => values.push((lasting(name), accepted)),
        }
    }
    let scale = step.get("scale").and_then(Json::whole).unwrap();
    let area = |(name, json): (&str, &Json)| {
        let (x, y, width, height) = place(json).unwrap();
        let reason = json.list().unwrap().get(4).and_then(Json::text).map_or("", lasting);
        (lasting(name), ReadArea { x, y, width, height, reason, scale, down: 0, across: 0, browser: true, exact: false })
    };
    let fact = |(name, fact): (&str, &Json)| (lasting(name), fact.whole().map_or_else(|| Fact::Word(lasting(fact.text().unwrap())), Fact::Whole));
    let part = |json: &Json| {
        let Some([reader, part, code, facts, at]) = json.list() else { panic!("a part has five parts") };
        let word = |json: &Json| lasting(json.text().unwrap());
        UnreadPart { reader: word(reader), part: word(part), code: word(code), facts: facts.object().unwrap().iter().map(fact).collect(), place: place(at) }
    };
    let picture = step.get("picture").map(numbers).and_then(|sides| Some((*sides.first()?, *sides.get(1)?)));
    let looked = Looked {
        areas: step.get("areas").and_then(Json::object).unwrap().iter().map(area).collect(),
        picture,
        surface: picture.map(|_| Arc::from("window")),
        unread: list(step, "unread").iter().map(part).collect(),
        time: if taken { Some(now) } else { before.looked.time },
        perhaps: Vec::new(),
        taken,
        over: step.get("over").and_then(Json::truth) == Some(true),
        before_play: step.get("before_play").and_then(Json::truth) == Some(true),
        played: true,
    };
    let reading = match list(step, "reading") {
        [Json::Text(state), _, per_second] if state == "reading" => ReadingStatus::Reading { per_second: per_second.whole() },
        [Json::Text(state), reason, _] if state == "no_picture" => {
            ReadingStatus::NoPicture { reason: CaptureReason::ALL.into_iter().find(|one| Some(one.word()) == reason.text()).unwrap() }
        }
        _ => ReadingStatus::Waiting,
    };
    let (picture_time, new_picture_time) = if taken { (Some(now), Some(now)) } else { (None, before.new_picture_time) };
    Shown { values: Arc::new(Snapshot(values)), looked: Arc::new(looked), reading, picture_time, new_picture_time, letters: None }
}

fn data(json: &Json) -> Data {
    match json {
        Json::Whole(number) => Data::Whole(*number),
        Json::Fraction(number) => Data::Fraction(*number),
        Json::Text(text) => Data::Text(text.clone()),
        Json::Bool(truth) => Data::Truth(*truth),
        Json::List(_) => Data::Numbers(numbers(json)),
        _ => Data::Nothing,
    }
}

/// The host as `BrowserReader::new` makes it (host/src/in_browser.rs), with the made-up engine in the place of the real one.
/// The files lie on the disk: outside a browser SQLite opens its file itself, and only there does 0.4.0 keep a database among the files in memory.
fn driven(top: &Path, shows: &Arc<Shows>, time: &Arc<Mutex<f64>>) -> (Driven, Arc<Mutex<Vec<String>>>) {
    let clock = |more: f64| -> Clock {
        let time = time.clone();
        Arc::new(move || *locked(&time) + more)
    };
    let (seconds, printed) = (clock(DAY - START), Arc::new(Mutex::new(Vec::new())));
    let now: Arc<dyn Fn() -> Moment + Send + Sync> = {
        let seconds = seconds.clone();
        Arc::new(move || Moment { seconds: seconds(), offset: 0 })
    };
    let shared: Arc<dyn Files> = Arc::new(Disk);
    let places = Places {
        files: shared.clone(),
        now: now.clone(),
        clock: clock(0.0),
        home: None,
        version: env!("CARGO_PKG_VERSION").to_owned(),
        system: "a made-up browser".to_owned(),
        hiding: None,
    };
    let lines = printed.clone();
    let logs = CoreLogs::new(places, Prints::Console(Arc::new(move |how, line| locked(&lines).push(format!("{how}: {line}")))));
    let log: Log = logs.clone();
    let date = now.clone();
    let clocks = Clocks { date: Arc::new(move || date().iso()), seconds: seconds.clone(), web_page: true };
    let (plugin_logs, logs_folder, stamped) = (logs.clone(), top.join("logs"), now);
    let options = Options {
        settings_folder: None,
        home: PathBuf::from("/"),
        manifests: manifests(&log).unwrap(),
        development: None,
        browser: true,
        local: false,
        checking: false,
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: Some(Vec::new()),
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(InProgram {
            makes: Box::new(move |manifest, around| made(&manifest.name, around, &clocks)),
            version: env!("CARGO_PKG_VERSION").to_owned(),
            files: shared.clone(),
            time: seconds,
        }),
        plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&logs_folder, name, sizes))),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Err("the driven host puts its own here".to_owned())),
        shelf: Shelf::plain(shared, Arc::new(move || stamped().in_a_name())),
        log,
        logs,
        clock: clock(0.0),
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
        folder: top.to_owned(),
    };
    let engine = shows.clone();
    let host = Driven::new(options, Box::new(move |_| Ok(engine))).unwrap_or_else(|refused| match refused {
        Refused::Wrong(why) | Refused::StillHeld(_, why) => panic!("{why}"),
    });
    (host, printed)
}

/// What a browser keeps: everything but the logs (`LEFT_OUT` in web/library/src/reader/keeping.ts).
fn copy(from: &Path, to: &Path) {
    std::fs::create_dir(to).unwrap();
    for entry in std::fs::read_dir(from).unwrap().map(Result::unwrap).filter(|entry| entry.file_name() != "logs") {
        let (path, to) = (entry.path(), to.join(entry.file_name()));
        if path.is_dir() { copy(&path, &to) } else { _ = std::fs::copy(path, to).unwrap() }
    }
}

#[test]
#[ignore = "step 1 of record.sh"]
fn plays() {
    let time = Arc::new(Mutex::new(START));
    let top = folder().join("folder");
    std::fs::create_dir(&top).unwrap();
    let shows = Arc::new(Shows { shown: Mutex::default(), news: Subscriptions::new(engine::Log::default()) });
    let (host, printed) = driven(&top, &shows, &time);
    host.start().unwrap();
    let (mut views, mut last, mut sequence) = (Vec::new(), String::new(), 0);
    for step in lines("story.jsonl") {
        *locked(&time) += step.get("later").and_then(Json::number).unwrap();
        let now = *locked(&time);
        for message in list(&step, "send") {
            host.host().send(message).unwrap();
        }
        for one in list(&step, "hand") {
            let [name, what] = one.list().unwrap() else { panic!("what is handed has a plugin and data") };
            assert!(host.hand(name.text().unwrap(), &what.written()));
        }
        {
            let mut held = locked(&shows.shown);
            *held = shown(&step, &held, now);
        }
        let events: Vec<Event> = list(&step, "events")
            .iter()
            .map(|one| {
                sequence += 1;
                let [kind, told] = one.list().unwrap() else { panic!("an event has a kind and data") };
                let told = told.object().unwrap().iter().map(|(name, value)| (lasting(name), data(value))).collect();
                Event { kind: lasting(kind.text().unwrap()), stint: 1, time: now, sequence, data: told, frequent: false }
            })
            .collect();
        shows.news.publish(&events);
        host.step(true).unwrap();
        // As `BrowserReader::news`: the text that the worker gets, and only when it changed
        let view = Json::Object(host.host().view()).written_in_letters();
        if view != last {
            let line = Object::new().with("scene", step.get("scene").unwrap().clone()).with("at", now).with("view", view.as_str());
            views.push(Json::from(line).written());
            last = view;
        }
    }
    write("raw-views.jsonl", &views);
    // Before the host stops: the tab was closed while the session ran
    copy(&top, &folder().join("kept"));
    host.stop();
    println!("{} views\n{}", views.len(), locked(&printed).join("\n"));
}

// ------------------------------------------------------------------------------------------------- the overlay

/// The buttons of an overlay that serves a page: `Elsewhere` of leafpeek/src/elsewhere.rs. Nothing opens.
struct Elsewhere;

impl Opens for Elsewhere {
    fn local(&self) -> bool {
        false
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        Targets::Page.of(what, owner)
    }

    fn open(&self, _: Target, _: Tells) {}
}

/// What the made-up canvas of leafpeek/tests/overlay.rs says of a drawing: `flat` and `words` there.
fn flat(shapes: &[Shape]) -> Vec<&Shape> {
    shapes.iter().flat_map(|shape| if let Shape::Dialog(dialog) = shape { flat(&dialog.contents) } else { vec![shape] }).collect()
}

fn words(shapes: &[Shape]) -> String {
    let word = |shape: &Shape| match shape {
        Shape::Text(text) => Some(text.text.clone()),
        Shape::Button(button) => Some(button.text.clone()),
        _ => None,
    };
    flat(shapes).into_iter().filter_map(word).collect::<Vec<_>>().join(" ")
}

fn tagged(name: &str, more: Vec<Json>) -> Json {
    std::iter::once(Json::from(name)).chain(more).collect()
}

/// What a press does, as a list: its name, and what goes with it.
fn action(action: &Action) -> Json {
    let text = |text: &String| Json::from(text.as_str());
    match action {
        Action::Nothing => tagged("nothing", vec![]),
        Action::Click { plugin, id } => tagged("click", vec![text(plugin), text(id)]),
        Action::Fold(card) => tagged("fold", vec![text(card)]),
        Action::MoreOrFewer(card) => tagged("more or fewer", vec![text(card)]),
        Action::Scroll { card, lines, most } => tagged("scroll", vec![text(card), (*lines).into(), (*most as i64).into()]),
        Action::Chip(plugin) => tagged("chip", vec![text(plugin)]),
        Action::ToggleSettings => tagged("toggle settings", vec![]),
        Action::OpenSettings => tagged("open settings", vec![]),
        Action::ToggleDrawings => tagged("toggle drawings", vec![]),
        Action::Capture => tagged("capture", vec![]),
        Action::Window(what) => match what {
            WindowAction::Close => tagged("window: close", vec![]),
            WindowAction::Choose(plugin) => tagged("window: choose", vec![text(plugin)]),
            WindowAction::ScrollList(rows) => tagged("window: scroll", vec![(*rows).into()]),
            WindowAction::Show { plugin, group, shown } => tagged("window: show", vec![text(plugin), group.to_json(), (*shown).into()]),
            WindowAction::Start { plugin, on } => tagged("window: start", vec![text(plugin), (*on).into()]),
            WindowAction::Open { what, owner } => tagged("window: open", vec![what.word().into(), text(owner)]),
            WindowAction::Resize(times) => tagged("window: resize", vec![(*times).into()]),
            WindowAction::SetDelay(more) => tagged("window: delay", vec![more.to_json()]),
            WindowAction::HideAll => tagged("window: hide all", vec![]),
            WindowAction::ShutDown => tagged("window: shut down", vec![]),
        },
    }
}

/// All that a canvas is told of a shape.
fn written(shape: &Shape) -> Json {
    let colour = |colour: system::Colour| Json::from(colour.to_string());
    let maybe = |given: Option<system::Colour>| given.map(|one| one.to_string());
    let face = |face: look::Face| format!("{face:?}").to_lowercase();
    match shape {
        Shape::Outline(one) => Object::new()
            .with("shape", "outline")
            .with("x", one.x)
            .with("y", one.y)
            .with("width", one.width)
            .with("height", one.height)
            .with("colour", colour(one.colour))
            .with("thickness", one.thickness)
            .with("dash", one.dash)
            .with("opacity", one.opacity),
        Shape::Line(one) => Object::new()
            .with("shape", "line")
            .with("x1", one.x1)
            .with("y1", one.y1)
            .with("x2", one.x2)
            .with("y2", one.y2)
            .with("colour", colour(one.colour))
            .with("thickness", one.thickness)
            .with("dash", one.dash)
            .with("opacity", one.opacity),
        Shape::Text(one) => Object::new()
            .with("shape", "text")
            .with("x", one.x)
            .with("y", one.y)
            .with("text", one.text.as_str())
            .with("colour", colour(one.colour))
            .with("size", one.size)
            .with("right", one.right)
            .with("background", maybe(one.background))
            .with("face", face(one.face))
            .with("weight", i64::from(one.weight))
            .with("backed", one.backed)
            .with("line", one.line)
            .with("opacity", one.opacity),
        Shape::RoundedBox(one) => Object::new()
            .with("shape", "rounded box")
            .with("x", one.x)
            .with("y", one.y)
            .with("width", one.width)
            .with("height", one.height)
            .with("fill", maybe(one.fill))
            .with("opacity", one.opacity)
            .with("large", one.large)
            .with("small", one.small)
            .with("border", maybe(one.border))
            .with("border_width", one.border_width)
            .with("border_opacity", one.border_opacity),
        Shape::Dot(one) => Object::new()
            .with("shape", "dot")
            .with("x", one.x)
            .with("y", one.y)
            .with("diameter", one.diameter)
            .with("fill", maybe(one.fill))
            .with("opacity", one.opacity)
            .with("ring", maybe(one.ring))
            .with("ring_width", one.ring_width),
        Shape::Picture(_) => panic!("an overlay for a page has no pictures"),
        Shape::Button(one) => Object::new()
            .with("shape", "button")
            .with("x", one.x)
            .with("y", one.y)
            .with("width", one.width)
            .with("height", one.height)
            .with("text", one.text.as_str())
            .with("action", action(&one.action))
            .with("size", one.size)
            .with("drag", one.drag.as_ref().map(|drag| vec![Json::from(format!("{:?}", drag.what)), drag.x.into(), drag.y.into(), drag.scale.into()]))
            .with("detail", one.detail.as_str())
            .with("face", face(one.face))
            .with("weight", i64::from(one.weight))
            .with("drawn", one.drawn.iter().map(written).collect::<Json>()),
        Shape::Dialog(one) => Object::new()
            .with("shape", "dialog")
            .with("x", one.x)
            .with("y", one.y)
            .with("width", one.width)
            .with("height", one.height)
            .with("framed", one.framed)
            .with("contents", one.contents.iter().map(written).collect::<Json>()),
        Shape::ScrollArea(one) => Object::new()
            .with("shape", "scroll area")
            .with("x", one.x)
            .with("y", one.y)
            .with("width", one.width)
            .with("height", one.height)
            .with("card", one.wheel.card.as_str())
            .with("most", one.wheel.most as i64),
    }
    .into()
}

/// A button of the settings window, by what stands on it.
fn in_the_window<'a>(shapes: &'a [Shape], text: &str) -> &'a Button {
    let dialog = shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None }).expect("the settings window is open");
    dialog.contents.iter().find_map(|shape| if let Shape::Button(button) = shape { (button.text.trim_start_matches("▸ ") == text).then_some(button) } else { None }).expect(text)
}

/// Seconds from one drawing to the next, as `PACE` of leafpeek/src/elsewhere.rs, and the longest that one view is drawn here.
const PACE: f64 = 0.05;
const LONGEST: f64 = 3.0;

#[test]
#[ignore = "step 3 of record.sh"]
fn draws() {
    struct Quiet;
    impl host::given::CoreLog for Quiet {
        fn take(&self, line: host::given::Line) {
            panic!("the overlay logs: {}", line.text);
        }
    }
    let time = Arc::new(Mutex::new(0.0));
    let (ticks, seconds) = (time.clone(), time.clone());
    let sent = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
    let sends = sent.clone();
    let around = Around {
        send: Box::new(move |message| sends.borrow_mut().push(message.written())),
        capture: None,
        opens: Box::new(Elsewhere),
        pixels: None,
        log: Arc::new(Quiet),
        clock: Arc::new(move || *locked(&ticks)),
        time: Arc::new(move || *locked(&seconds) - START + DAY),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, OverlaySettings::unkept());
    let ask = Ask { measure: &|text, size, _, _| text.chars().count() as f64 * size * 0.6, pointer: &|| None };
    let mut out = Vec::new();
    let mut tell = |scene: &str, at: f64, pressed: Option<&str>, shapes: &[Shape]| {
        let line = Object::new().with("scene", scene).with("at", at).with("pressed", pressed).with("words", words(shapes));
        out.push(Json::from(line.with("shapes", shapes.iter().map(written).collect::<Json>())).written());
    };
    let (raw, messages) = (lines("raw-views.jsonl"), lines("views.jsonl"));
    assert_eq!(raw.len(), messages.len());
    let at = |number: usize| raw.get(number).and_then(|raw| raw.get("at")).and_then(Json::number);
    let mut shapes = Vec::new();
    for (number, message) in messages.iter().enumerate() {
        assert_eq!(message.get("type").and_then(Json::text), Some("view"));
        let (view, begins) = (message.get("view").unwrap(), at(number).unwrap());
        let ends = at(number + 1).map_or(LONGEST, |next| (next - begins).min(LONGEST));
        for tick in 0..((ends / PACE).round() as usize).max(1) {
            *locked(&time) = begins + tick as f64 * PACE;
            shapes = screen.shapes(view, &[], &ask).unwrap();
        }
        tell(raw[number].get("scene").and_then(Json::text).unwrap(), begins, None, &shapes);
    }
    // The last view once more, with the settings window open at each plugin: only there do the groups and the full titles stand
    let (view, last) = (messages.last().unwrap().get("view").unwrap(), at(messages.len() - 1).unwrap());
    screen.act(&Did::Pressed(Action::ToggleSettings));
    shapes = screen.shapes(view, &[], &ask).unwrap();
    for title in ["Debugger", "Market Analyzer", "Party Quester", "Progression Tracker"] {
        let press = in_the_window(&shapes, title).action.clone();
        screen.act(&Did::Pressed(press));
        shapes = screen.shapes(view, &[], &ask).unwrap();
        tell("the settings window", last, Some(title), &shapes);
    }
    write("drawings.jsonl", &out);
    println!("{} drawings; sent: {}", out.len(), sent.borrow().join(" "));
}
