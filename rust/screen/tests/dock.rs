//! What a plugin has in the dock: a dot, a power sign and its name. The name hides and shows all that the overlay draws of the plugin, as "Show on game" in the
//! settings window, and the power sign turns the plugin off and on, as Stop and Start there.

#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::cell::RefCell;
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};

use around::given::{CoreLog, Line};
use files::Memory;
use leafpeek_screen::{Answer, Around, Opens, Screen, Tells};
use look::{Named, Tone};
use overlay::settings::{OverlaySettings, TEXT_SIZES};
use overlay::{Ask, Sizes};
use system::place::Target;
use system::{Action, Button, Colour, Dialog, Dot, Event, Shape, Text, WindowAction};
use types::{Json, Object};

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

impl Opens for Nobody {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nothing opens here".to_owned())
    }

    fn open(&self, _: Target, _: Tells) {}
}

#[derive(Clone)]
struct Plugin {
    name: &'static str,
    title: &'static str,
    from: &'static str,
    on: bool,
    problem: &'static str,
    /// How many rows its panel has.
    rows: usize,
    /// It draws a mark on the game.
    marks: bool,
}

const TRACKER: Plugin = Plugin { name: "tracker", title: "Tracker", from: "leafpeek", on: true, problem: "", rows: 1, marks: true };

impl Plugin {
    fn json(&self) -> Json {
        let part = Json::parse(r#"{"type": "row", "pieces": [{"text": "some EXP"}]}"#).unwrap();
        let mark = Json::parse(r#"{"shape": "label", "x": 600, "y": 300, "text": "a mark on the game"}"#).unwrap();
        let known = Object::new().with("name", self.name).with("title", self.title).with("short_title", Json::Null).with("from", self.from).with("on", self.on);
        let drawn = known.with("problem", self.problem).with("groups", Vec::<Json>::new()).with("panel", vec![part; self.rows]);
        drawn.with("shapes", if self.marks { vec![mark] } else { Vec::new() }).into()
    }
}

/// An overlay in a made game, whose clock stands still until a test moves it.
struct Played {
    screen: Screen,
    files: Arc<Memory>,
    sent: Rc<RefCell<Vec<Json>>>,
    /// In tenths of a second.
    ticks: Arc<AtomicU64>,
    plugins: Vec<Plugin>,
    picture: (i64, i64),
    shapes: Vec<Shape>,
}

/// A W is as wide as it is high.
fn width(text: &str, size: f64) -> f64 {
    text.chars().map(|letter| if letter == 'W' { 1.0 } else { 0.6 }).sum::<f64>() * size
}

fn started(files: &Arc<Memory>, plugins: &[Plugin]) -> Played {
    let (sent, ticks) = (Rc::<RefCell<Vec<Json>>>::default(), Arc::new(AtomicU64::new(0)));
    let (sends, clock) = (Rc::clone(&sent), ticks.clone());
    let around = Around {
        send: Box::new(move |message| sends.borrow_mut().push(message)),
        capture: None,
        opens: Box::new(Nobody),
        pixels: None,
        log: Arc::new(Nobody),
        clock: Arc::new(move || clock.load(Ordering::SeqCst) as f64 / 10.0),
        time: Arc::new(|| 0.0),
        ahead: Box::new(|_| Some(0)),
    };
    let screen = Screen::new(around, OverlaySettings::read(files.clone(), Path::new("/data/overlay.json"), "mark"));
    let mut played = Played { screen, files: files.clone(), sent, ticks, plugins: plugins.to_vec(), picture: (1366, 768), shapes: Vec::new() };
    played.look();
    played
}

fn played(plugins: &[Plugin]) -> Played {
    started(&Arc::new(Memory::new(|| 0.0)), plugins)
}

impl Played {
    fn look(&mut self) {
        let plugins = self.plugins.iter().map(Plugin::json).collect::<Vec<_>>();
        let view = Object::new().with("elements", 1).with("picture", vec![Json::from(self.picture.0), self.picture.1.into()]).with("scale", 1).with("minimap_right", 182);
        let ask = Ask { measure: &|text, size, _, _| width(text, size), pointer: &|| None };
        self.shapes = self.screen.shapes(&view.with("plugins", plugins).into(), &[], &ask).unwrap();
    }

    fn later(&mut self, tenths: u64) {
        self.ticks.fetch_add(tenths, Ordering::SeqCst);
        self.look();
    }

    /// Presses what lies at this place, as a canvas does: of buttons that overlap the first.
    fn press_at(&mut self, x: f64, y: f64) {
        let holds = |button: &&&Button| (button.x..button.x + button.width).contains(&x) && (button.y..button.y + button.height).contains(&y);
        if let Some(button) = self.buttons().iter().find(holds) {
            let pressed = Event::Pressed(button.action.clone());
            self.screen.act(&pressed);
        }
        self.look();
    }

    fn press(&mut self, button: &Button) {
        self.press_at(button.x + button.width / 2.0, button.y + button.height / 2.0);
    }

    fn act(&mut self, action: Action) {
        self.screen.act(&Event::Pressed(action));
        self.look();
    }

    fn buttons(&self) -> Vec<&Button> {
        self.shapes.iter().filter_map(|shape| if let Shape::Button(button) = shape { Some(button) } else { None }).collect()
    }

    fn found(&self, which: impl Fn(&Action) -> bool) -> Option<Button> {
        let found: Vec<Button> = self.buttons().into_iter().filter(|button| which(&button.action)).cloned().collect();
        assert!(found.len() <= 1, "{found:?}");
        found.into_iter().next()
    }

    fn name(&self, plugin: &str) -> Button {
        self.found(|action| matches!(action, Action::ShowOrHide(name) | Action::SettingsAt(name) if name == plugin)).unwrap()
    }

    fn power(&self, plugin: &str) -> Button {
        self.found(|action| matches!(action, Action::Window(WindowAction::Start { plugin: name, .. }) if name == plugin)).unwrap()
    }

    fn dot(&self, plugin: &str) -> Dot {
        let power = self.power(plugin);
        let dots = self.shapes.iter().filter_map(|shape| if let Shape::Dot(dot) = shape { Some(dot) } else { None });
        dots.filter(|dot| dot.x < power.x && dot.y > power.y && dot.y < power.y + power.height).max_by(|one, other| one.x.total_cmp(&other.x)).unwrap().clone()
    }

    fn card(&self, plugin: &str) -> Option<Button> {
        self.found(|action| *action == Action::Fold(plugin.to_owned()))
    }

    fn says(&self, words: &str) -> bool {
        self.shapes.iter().any(|shape| matches!(shape, Shape::Text(text) if text.text.contains(words)))
    }

    /// What the overlay draws of the plugin: its card's title bar, its card's row, and its mark on the game.
    fn draws(&self) -> [bool; 3] {
        [self.card("tracker").is_some(), self.says("some EXP"), self.says("a mark on the game")]
    }

    fn window(&self) -> Option<&Dialog> {
        self.shapes.iter().find_map(|shape| if let Shape::Dialog(dialog) = shape { Some(dialog) } else { None })
    }

    /// A button of the settings window and what it says at its right.
    fn in_window(&self, text: &str) -> Button {
        let button = |shape: &Shape| if let Shape::Button(button) = shape { (button.text == text).then(|| button.clone()) } else { None };
        self.window().unwrap().contents.iter().find_map(button).unwrap_or_else(|| panic!("no {text}"))
    }

    /// Whether plugins were asked to be on, one after the other. Also sees that it is the settings window's own message.
    fn asked(&self) -> Vec<(String, bool)> {
        let settings = self.sent.borrow().iter().filter(|message| message.get("type").and_then(Json::text) == Some("setting")).cloned().collect::<Vec<_>>();
        let of = |message: Json| {
            let (owner, on) = (message.get("owner").and_then(Json::text).unwrap().to_owned(), message.get("value").and_then(Json::truth).unwrap());
            assert_eq!(message, Object::new().with("type", "setting").with("owner", owner.as_str()).with("name", "started").with("value", on).into());
            (owner, on)
        };
        settings.into_iter().map(of).collect()
    }

    fn file(&self) -> String {
        String::from_utf8(files::Files::read(&*self.files, Path::new("/data/overlay.json")).unwrap()).unwrap()
    }
}

fn colour(name: Named) -> Colour {
    let look = name.look();
    Colour::new(look.red, look.green, look.blue)
}

fn tone(tone: Tone) -> Colour {
    let look = tone.look().colour;
    Colour::new(look.red, look.green, look.blue)
}

fn texts(button: &Button) -> Vec<&Text> {
    button.drawn.iter().filter_map(|shape| if let Shape::Text(text) = shape { Some(text) } else { None }).collect()
}

/// The colour of a name's letters.
fn letters(button: &Button) -> Colour {
    texts(button).last().unwrap().colour
}

/// The colour of a power sign's ring.
fn sign(button: &Button) -> Colour {
    button.drawn.iter().find_map(|shape| if let Shape::Dot(dot) = shape { dot.ring } else { None }).unwrap()
}

const ALL: [bool; 3] = [true; 3];
const NONE: [bool; 3] = [false; 3];

#[test]
fn a_press_on_the_name_hides_the_card_and_the_marks_and_another_shows_them() {
    let mut played = played(&[TRACKER]);
    assert_eq!((played.draws(), letters(&played.name("tracker"))), (ALL, colour(Named::Vellum)));
    assert_eq!((played.dot("tracker").fill, played.dot("tracker").ring), (Some(tone(Tone::Good)), None));
    for _ in 0..2 {
        played.press(&played.name("tracker"));
        assert_eq!((played.draws(), letters(&played.name("tracker"))), (NONE, colour(Named::Lichen)));
        assert_eq!((played.dot("tracker").fill, played.dot("tracker").ring), (None, Some(tone(Tone::Good))));
        assert!(played.file().contains(r#""shown": {"tracker": false}"#), "{}", played.file());
        assert_eq!(sign(&played.power("tracker")), tone(Tone::Good)); // it goes on working
        played.press(&played.name("tracker"));
        assert_eq!((played.draws(), letters(&played.name("tracker"))), (ALL, colour(Named::Vellum)));
        assert!(played.file().contains(r#""shown": {"tracker": true}"#), "{}", played.file());
    }
    assert!(played.window().is_none() && played.asked().is_empty());
}

#[test]
fn the_name_and_show_on_game_are_one_switch() {
    let mut played = played(&[TRACKER]);
    played.act(Action::OpenSettings);
    let switch = |played: &Played| played.in_window("Show on game");
    assert_eq!(switch(&played).detail, "on");
    played.press(&played.name("tracker"));
    assert_eq!((switch(&played).detail.as_str(), played.in_window("▸ Tracker").detail.as_str()), ("off", "on, hidden"));
    played.act(switch(&played).action);
    assert_eq!((played.draws(), switch(&played).detail.as_str(), letters(&played.name("tracker"))), (ALL, "on", colour(Named::Vellum)));
    played.act(switch(&played).action);
    assert_eq!((played.draws(), letters(&played.name("tracker"))), (NONE, colour(Named::Lichen)));
    played.press(&played.name("tracker"));
    assert_eq!((played.draws(), switch(&played).detail.as_str()), (ALL, "on"));
}

#[test]
fn what_is_hidden_and_what_is_folded_are_kept_apart_and_outlast_a_restart() {
    let mut first = played(&[TRACKER]);
    first.act(first.card("tracker").unwrap().action);
    assert_eq!((first.draws(), first.dot("tracker").fill), ([true, false, true], Some(colour(Named::Lichen))));
    first.press(&first.name("tracker"));
    assert_eq!((first.draws(), first.dot("tracker").fill), (NONE, None));
    let mut second = started(&first.files, &[TRACKER]);
    assert_eq!((second.draws(), letters(&second.name("tracker"))), (NONE, colour(Named::Lichen)));
    second.press(&second.name("tracker"));
    assert_eq!((second.draws(), second.dot("tracker").fill), ([true, false, true], Some(colour(Named::Lichen))));
    let mut third = started(&first.files, &[TRACKER]);
    assert_eq!(third.draws(), [true, false, true]);
    third.act(third.card("tracker").unwrap().action);
    assert_eq!(third.draws(), ALL);
}

#[test]
fn a_card_folded_for_want_of_room_is_hidden_and_shown_as_any_other() {
    let long = |name, title| Plugin { name, title, rows: 14, marks: false, ..TRACKER };
    let mut played = played(&[long("a", "Aa"), long("b", "Bb"), long("c", "Cc")]);
    played.picture = (400, 420);
    played.later(100);
    let folded = |played: &Played| ["a", "b", "c"].into_iter().filter(|name| played.dot(name).fill == Some(colour(Named::Lichen))).collect::<Vec<_>>();
    let before = folded(&played);
    assert!(!before.is_empty(), "no card is folded for want of room");
    let name = before[0];
    played.press(&played.name(name));
    assert_eq!((played.card(name), played.dot(name).ring), (None, Some(tone(Tone::Good))));
    played.press(&played.name(name));
    played.later(100);
    assert!(played.card(name).is_some());
    assert_eq!(folded(&played), before);
    assert!(played.file().contains(r#""folded": []"#), "{}", played.file()); // the player folded none
}

#[test]
fn the_name_of_a_plugin_that_is_off_opens_the_settings_window_at_it() {
    for problem in ["", "it stopped"] {
        let off = Plugin { name: "b", title: "Bb", on: false, problem, rows: 0, marks: false, ..TRACKER };
        let mut played = played(&[TRACKER, off]);
        let dot = played.dot("b");
        assert_eq!((dot.fill, dot.ring), if problem.is_empty() { (None, Some(colour(Named::Moss))) } else { (Some(tone(Tone::Bad)), None) });
        assert_eq!(sign(&played.power("b")), colour(Named::Moss));
        played.press(&played.name("b"));
        played.in_window("▸ Bb"); // the chosen one
        played.press(&played.name("b"));
        assert!(played.window().is_some() && played.asked().is_empty());
        assert!(!files::Files::exists(&*played.files, Path::new("/data/overlay.json")), "a press there chooses nothing");
    }
}

#[test]
fn a_plugin_that_runs_with_a_problem_is_hidden_and_its_notice_stays() {
    let mut played = played(&[Plugin { problem: "its file is damaged", ..TRACKER }]);
    assert!(played.says("its file is damaged"));
    played.press(&played.name("tracker"));
    assert_eq!((played.draws(), letters(&played.name("tracker")), played.dot("tracker").fill), (NONE, colour(Named::Lichen), Some(tone(Tone::Bad))));
    assert!(played.says("its file is damaged") && played.window().is_none());
    played.press(&played.name("tracker"));
    assert_eq!(played.draws(), ALL);
}

#[test]
fn the_power_sign_turns_a_plugin_off_and_on_and_shows_that_it_waits() {
    let mut played = played(&[TRACKER]);
    let asked = |on: &[bool]| on.iter().map(|on| ("tracker".to_owned(), *on)).collect::<Vec<_>>();
    assert_eq!(sign(&played.power("tracker")), tone(Tone::Good));
    played.press(&played.power("tracker"));
    assert_eq!((played.asked(), sign(&played.power("tracker"))), (asked(&[false]), colour(Named::Lantern)));
    // A second press before the answer, there and in the settings window
    played.press(&played.power("tracker"));
    played.act(Action::OpenSettings);
    played.act(played.in_window("Stop").action);
    assert_eq!(played.asked(), asked(&[false]));
    assert_eq!(played.draws(), ALL, "it is as it was until it answers");
    // The answer
    (played.plugins[0].on, played.plugins[0].rows, played.plugins[0].marks) = (false, 0, false);
    played.later(1);
    assert_eq!((sign(&played.power("tracker")), played.dot("tracker").ring), (colour(Named::Moss), Some(colour(Named::Moss))));
    played.press(&played.power("tracker"));
    assert_eq!((played.asked(), sign(&played.power("tracker"))), (asked(&[false, true]), colour(Named::Lantern)));
    played.plugins = vec![TRACKER];
    played.later(1);
    assert_eq!((sign(&played.power("tracker")), played.draws()), (tone(Tone::Good), ALL));
    // The settings window's button is seen in the dock
    played.act(played.in_window("Stop").action);
    assert_eq!((played.asked(), sign(&played.power("tracker"))), (asked(&[false, true, false]), colour(Named::Lantern)));
}

#[test]
fn a_plugin_that_does_not_start_or_does_not_answer_can_be_turned_on_again() {
    let stopped = Plugin { on: false, problem: "it stopped", rows: 0, marks: false, ..TRACKER };
    let mut played = played(std::slice::from_ref(&stopped));
    let waits = |played: &Played| sign(&played.power("tracker")) == colour(Named::Lantern);
    played.press(&played.power("tracker"));
    played.later(1);
    assert!(waits(&played), "the old problem is no answer");
    // It is tried, and stops with the same words
    played.plugins = vec![Plugin { problem: "", ..stopped.clone() }];
    played.later(1);
    assert!(waits(&played));
    played.plugins = vec![stopped];
    played.later(1);
    assert!(!waits(&played));
    // Nobody answers
    played.press(&played.power("tracker"));
    played.later(49);
    assert!(waits(&played));
    played.later(1);
    assert!(!waits(&played));
    played.press(&played.power("tracker"));
    assert_eq!(played.asked().len(), 3);
}

#[test]
fn a_plugin_keeps_its_place_in_the_dock_whatever_it_draws() {
    let mut played = played(&[Plugin { rows: 0, ..TRACKER }]);
    let place = |played: &Played| [played.name("tracker"), played.power("tracker")].map(|button| (button.x, button.y, button.width, button.height));
    assert_eq!(played.draws(), [false, false, true]);
    let first = place(&played);
    played.press(&played.name("tracker"));
    assert_eq!((played.draws(), place(&played)), (NONE, first));
    played.press(&played.name("tracker"));
    assert_eq!((played.draws(), played.dot("tracker").fill), ([false, false, true], Some(tone(Tone::Good))));
    for (rows, marks) in [(0, false), (1, false), (0, true), (3, true)] {
        (played.plugins[0].rows, played.plugins[0].marks) = (rows, marks);
        played.later(1);
        assert_eq!(place(&played), first, "{rows} rows, marks: {marks}");
    }
}

/// From the left edge of the dot to the right edge of the name, a press does one thing: nothing on the dot, then what the sign does, then what the name does.
#[test]
fn a_press_meant_for_one_never_does_the_other() {
    for text in [TEXT_SIZES.0, 1.0, TEXT_SIZES.1] {
        let file = Arc::new(Memory::new(|| 0.0));
        files::Files::make_folders(&*file, Path::new("/data")).unwrap();
        files::Files::write(&*file, Path::new("/data/overlay.json"), format!(r#"{{"places": {{}}, "settings": {{"text_size": {text}}}}}"#).as_bytes()).unwrap();
        let played = started(&file, &[TRACKER]);
        let (dot, power, name) = (played.dot("tracker"), played.power("tracker"), played.name("tracker"));
        let least = Sizes::new(1.0, text).hit;
        assert!([&power, &name].iter().all(|button| button.width >= least && button.height >= least), "{text}: {power:?} {name:?}");
        assert!(dot.x + dot.diameter / 2.0 <= power.x && (power.x + power.width - name.x).abs() < 1e-9, "{text}");
        assert!(
            played
                .buttons()
                .iter()
                .all(|button| button.x >= name.x + name.width || button.x + button.width <= power.x || [&power, &name].contains(button) || button.y > power.y + power.height)
        );
        // What each draws lies in its own area, where a canvas would else cut it
        for shape in &power.drawn {
            let (left, right, top, bottom) = match shape {
                Shape::Dot(dot) => (dot.x - dot.diameter / 2.0, dot.x + dot.diameter / 2.0, dot.y - dot.diameter / 2.0, dot.y + dot.diameter / 2.0),
                Shape::Line(line) => {
                    let half = line.thickness.unwrap() / 2.0;
                    (line.x1 - half, line.x2 + half, line.y1, line.y2)
                }
                other => panic!("{other:?}"),
            };
            assert!(left >= power.x && right <= power.x + power.width && top >= power.y && bottom <= power.y + power.height, "{text}: {shape:?} in {power:?}");
        }
        assert!(texts(&name).iter().all(|text| text.x > name.x && text.x + width(&text.text, text.size) <= name.x + name.width), "{text}");
        let middle = power.y + power.height / 2.0;
        let mut x = dot.x - dot.diameter;
        while x < name.x + name.width {
            let mut played = started(&Arc::new(Memory::new(|| 0.0)), &[TRACKER]);
            played.shapes = vec![power.clone().into(), name.clone().into()];
            played.press_at(x, middle);
            let wanted = if x < power.x {
                (ALL, 0)
            } else if x < name.x {
                (ALL, 1)
            } else {
                (NONE, 0)
            };
            assert_eq!((played.draws(), played.asked().len()), wanted, "{text}: at {x}, the sign from {}, the name from {}", power.x, name.x);
            x += 0.5;
        }
    }
}

fn many() -> Vec<Plugin> {
    let own = [("a", "Tracker"), ("b", "Market"), ("c", "Party"), ("d", "Debugger")].map(|(name, title)| Plugin { name, title, ..TRACKER });
    let files = [("e", "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW"), ("f", "Kill Counter"), ("g", "Mushroom Journal")];
    own.into_iter().chain(files.map(|(name, title)| Plugin { name, title, from: "file", ..TRACKER })).collect()
}

/// Seven plugins, three of them from a file, in the smallest window in which LeafPeek reads: the names are cut, and every button can be reached.
#[test]
fn a_dock_with_no_room_cuts_the_names_and_never_a_button() {
    for (text, clear) in [(TEXT_SIZES.0, true), (1.0, true), (1.5, false)] {
        let mut played = played(&many());
        played.act(Action::Window(WindowAction::Resize(text)));
        played.picture = (1024, 768);
        played.look();
        let last = played.found(|action| *action == Action::ToggleDrawings).unwrap();
        assert!(last.x + last.width <= 1024.0, "{text}: Hide ends at {}", last.x + last.width);
        let first = played.power("a");
        assert_eq!(first.x > 192.0, clear, "{text}: it begins at {}", first.x); // right of the minimap
        for plugin in many() {
            let name = played.name(plugin.name);
            assert_eq!(texts(&name).first().unwrap().text == "file", plugin.from == "file", "{text}: {name:?}");
            assert!(name.width >= Sizes::new(1.0, text).hit && played.power(plugin.name).width >= Sizes::new(1.0, text).hit);
        }
    }
    // Only as far as is needed
    let ends = |picture| {
        let mut played = played(&many());
        played.picture = picture;
        played.look();
        texts(&played.name("f")).last().unwrap().text.clone()
    };
    assert_eq!(ends((1920, 1080)), "Kill Counter");
    assert!(ends((1024, 768)).ends_with('…') && ends((1024, 768)).starts_with("Kill"), "{}", ends((1024, 768)));
}
