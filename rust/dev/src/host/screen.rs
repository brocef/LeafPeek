//! An overlay's screen that is given one view after the other, whose buttons are pressed, dragged and scrolled in between. Follows
//! `tools/answers_host_screen.py`, which explains the steps.

use std::cell::{Cell, RefCell};
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::{Arc, Mutex};

use files::{Files, Memory};
use host::core::{NOT_DRAWN, NOT_DRAWN_OF_A_PLUGIN, locked};
use host::given::Clock;
use host::screen::{Around, InDock, Opens, Screen, Tells};
use host::targets::Answer;
use look::Tone;
use overlay::settings::OverlaySettings;
use overlay::{Ask, DockDot, DockItem};
use system::desktop::Target;
use system::{Action, Button, Event, Place, ScrollArea, Shape};
use types::{Json, Object};

use super::collecting::Lines;
use web::proof::overlay::made;

/// The time of day when the clock shows 0.
const DAY: f64 = 1_780_000_000.0 - 1000.0;

type Made<T> = Rc<RefCell<Vec<T>>>;

struct Places {
    local: bool,
    page: bool,
    opened: Made<Json>,
    tells: Made<Tells>,
}

impl Opens for Places {
    fn local(&self) -> bool {
        self.local
    }

    fn page(&self) -> bool {
        self.page
    }

    fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        Ok(if what == "logs" { Answer::Say("The logs are elsewhere.") } else { Answer::Open(Target::new(Place::Folder, format!("/{what}/{owner}"))) })
    }

    fn open(&self, target: Target, told: Tells) {
        self.opened.borrow_mut().push(vec![Json::from("folder"), target.at.into()].into());
        self.tells.borrow_mut().push(told);
    }
}

/// Every button, or every area that scrolls, also in the settings window.
fn all_of<'a, T>(shapes: &'a [Shape], pick: &dyn Fn(&'a Shape) -> Option<&'a T>) -> Vec<&'a T> {
    let mut found = Vec::new();
    for shape in shapes {
        found.extend(pick(shape));
        if let Shape::Dialog(dialog) = shape {
            found.extend(all_of(&dialog.contents, pick));
        }
    }
    found
}

fn buttons(shapes: &[Shape]) -> Vec<&Button> {
    all_of(shapes, &|shape| if let Shape::Button(button) = shape { Some(button) } else { None })
}

fn areas(shapes: &[Shape]) -> Vec<&ScrollArea> {
    all_of(shapes, &|shape| if let Shape::ScrollArea(area) = shape { Some(area) } else { None })
}

/// As Python's `%`: a number below 0 counts from the end.
fn within(which: &Json, count: usize) -> Option<usize> {
    usize::try_from(which.whole()?.rem_euclid(i64::try_from(count).ok().filter(|count| *count > 0)?)).ok()
}

/// What was done, as the canvas would hand it on.
fn event(shapes: &[Shape], one: &[Json]) -> Option<Event> {
    let [what, which, rest @ ..] = one else { return None };
    let number = |at: usize| rest.get(at).and_then(Json::number);
    if what.text() == Some("wheel") {
        let areas = areas(shapes);
        let area = areas.get(within(which, areas.len())?)?;
        return Some(Event::Turned { wheel: area.wheel.clone(), steps: number(0)? });
    }
    let drags = what.text() == Some("drag");
    let found: Vec<&Button> = buttons(shapes).into_iter().filter(|button| !drags || button.drag.is_some()).collect();
    let button = match which.text() {
        Some(text) => found.into_iter().find(|button| button.text == text)?,
        None => *found.get(within(which, found.len())?)?,
    };
    if drags {
        return Some(Event::Dragged { drag: button.drag.clone()?, dx: number(0)?, dy: number(1)?, done: rest.get(2) == Some(&Json::Bool(true)) });
    }
    Some(Event::Pressed(button.action.clone()))
}

/// Without what the buttons do, which is told by pressing them, and with the fields in the order of their names.
fn bare(json: &Json) -> Json {
    match json {
        Json::Object(object) => {
            let mut fields: Vec<(&str, Json)> = object.iter().filter(|(name, _)| !matches!(*name, "action" | "drag" | "wheel")).map(|(name, value)| (name, bare(value))).collect();
            fields.sort_by_key(|(name, _)| *name);
            fields.into_iter().collect::<Object>().into()
        }
        Json::List(list) => list.iter().map(bare).collect(),
        other => other.clone(),
    }
}

fn is_empty(value: &Json) -> bool {
    value == &Json::Bool(false) || value.list().is_some_and(<[Json]>::is_empty)
}

/// A value that would change what is drawn if the overlay read it, for each name that the host leaves out of the view that it makes for drawing.
fn odd(name: &str) -> Result<Json, String> {
    let text = match name {
        "settings" => r#"{"text_size": 1.9, "capture_delay": 9, "shown": false, "group_none": false, "started": false}"#,
        "started" => "false",
        "own_page" => "true",
        "values" => r#"{"level": {"value": 199, "age": 77}, "map": {"value": "Nowhere", "age": null}}"#,
        "not_needed" | "silent" => r#"["player_shop", "minimap", "debugger"]"#,
        "declarations" => r#"{"core": [{"name": "text_size", "type": "number", "default": 1.9, "description": "", "minimum": null, "maximum": null, "restart": true}]}"#,
        "unsaved" => r#"{"core": ["text_size"]}"#,
        "web_panel" | "overview" => r#"[{"type": "notice", "text": "Not for the overlay", "tone": "bad"}]"#,
        "data" => r#"{"shapes": [], "panel": [], "report": {"problem": "none"}}"#,
        "explains" => "[0, 1, 2]",
        _ => return Err(format!("no odd value is known for {name}")),
    };
    Json::parse(text)
}

/// The view with every name that the host leaves out for drawing, each with an odd value. Only a view with `earlier`: an older host has none, and the overlay
/// then takes what the player chose from `settings`.
fn with_what_is_left_out(view: &Object) -> Result<Object, String> {
    let mut view = view.clone();
    if view.get("earlier").and_then(Json::object).is_none() {
        return Ok(view);
    }
    for name in NOT_DRAWN {
        view.set(name, odd(name)?);
    }
    let plugins = view.get("plugins").and_then(Json::list).unwrap_or_default().iter().map(|plugin| {
        let mut plugin = plugin.object().cloned().unwrap_or_default();
        NOT_DRAWN_OF_A_PLUGIN.into_iter().try_for_each(|name| odd(name).map(|value| plugin.set(name, value)))?;
        Ok(Json::Object(plugin))
    });
    let plugins = plugins.collect::<Result<Vec<_>, String>>()?;
    view.set("plugins", plugins);
    Ok(view)
}

/// A plugin's chip as version 0.3 had it, on purpose: one button, which folded the card, or opened the settings window where the plugin was hidden, was off or had a
/// problem; and none for a plugin without a card. Since 30 December 2026 the overlay has two buttons for each (docs/design.md, "The dock, the cards and the
/// notices"), whose tests are in `rust/screen/tests/dock.rs`. The book's answers hold the whole drawing, so all else in them is compared with this dock.
fn chip_of_0_3(of: &InDock) -> Option<DockItem> {
    let (plugin, name) = (of.plugin, of.plugin.name.clone());
    let dot = if !plugin.problem.is_empty() {
        DockDot::Bad
    } else if !plugin.on {
        DockDot::Off
    } else if !of.card {
        return None;
    } else if of.folded || !plugin.shown {
        DockDot::Folded
    } else {
        DockDot::On
    };
    let action = if dot == DockDot::Bad || dot == DockDot::Off || !plugin.shown { Action::SettingsAt(name) } else { Action::Fold(name) };
    Some(DockItem::Button { text: of.name.clone(), action, dot: Some(dot) })
}

/// The case is played twice: as it stands, and with what the host leaves out of a view for drawing put in. The book's own views hold none of these names.
pub fn run(given: &Json) -> Result<Json, String> {
    let plain = played(given, &|view| Ok(view.clone()))?;
    if played(given, &with_what_is_left_out)? != plain {
        return Err("the overlay reads something that `Host::view_to_draw` leaves out (`NOT_DRAWN` in rust/host/src/core/view.rs)".to_owned());
    }
    Ok(plain)
}

fn played(given: &Json, seen: &dyn Fn(&Object) -> Result<Object, String>) -> Result<Json, String> {
    let option = |name: &str| given.get("options").and_then(|options| options.get(name));
    let on = |name: &str| option(name) == Some(&Json::Bool(true));
    let time = Arc::new(Mutex::new(1000.0));
    let ticks = |from: f64| -> Clock {
        let time = time.clone();
        Arc::new(move || from + *locked(&time))
    };
    let files = Arc::new(Memory::new(|| 0.0));
    let file = Path::new("/data/overlay.json");
    let said = |error: std::io::Error| files::said(&error, file);
    files.make_folders(Path::new("/data")).map_err(said)?;
    if let Some(content) = option("file").and_then(Json::text) {
        files.write(file, content.as_bytes()).map_err(said)?;
    }
    let (sent, captured, opened, tells) = (Made::<Json>::default(), Made::<Json>::default(), Made::<Json>::default(), Made::<Tells>::default());
    let log = Arc::new(Lines::default());
    let own = if on("unkept") { OverlaySettings::unkept() } else { OverlaySettings::read(files.clone(), file, "mark") };
    let (sends, captures, clock) = (sent.clone(), captured.clone(), ticks(0.0));
    let capture: Box<dyn Fn()> = Box::new(move || captures.borrow_mut().push(clock().into()));
    let around = Around {
        send: Box::new(move |message| sends.borrow_mut().push(message)),
        capture: on("capture").then_some(capture),
        opens: Box::new(Places { local: on("local"), page: option("page").is_some(), opened: opened.clone(), tells: tells.clone() }),
        pixels: on("icons").then(|| Box::new(made::icon) as _),
        log: log.clone(),
        clock: ticks(0.0),
        time: ticks(DAY),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, own).with_chips(chip_of_0_3);
    let (mut view, mut shapes, mut kept) = (Object::new(), Vec::new(), None);
    let pointer = Cell::new(None);
    let at = || pointer.get();
    let ask = Ask { measure: &made::measure, pointer: &at };
    let mut outcome = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        *locked(&time) += step.get("later").and_then(Json::number).unwrap_or(0.25);
        for one in step.get("do").and_then(Json::list).unwrap_or_default() {
            let one = one.list().ok_or("what is done is a list")?;
            match one.first().and_then(Json::text) {
                Some("leave") => screen.leave(),
                Some("told") => {
                    if let (Some(told), Some(text)) = (tells.borrow().last(), one.get(1).and_then(Json::text)) {
                        told(text.to_owned());
                    }
                }
                _ => event(&shapes, one).iter().for_each(|event| screen.act(event)),
            }
        }
        if let Some(changes) = step.get("view").and_then(Json::object) {
            view.update(changes.clone());
        }
        for name in step.get("without").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text) {
            view.remove(name);
        }
        if let Some(place) = step.get("pointer") {
            pointer.set(match place.list() {
                Some([x, y]) => x.number().zip(y.number()),
                _ => None,
            });
        }
        let notice = |one: &Json| {
            let [text, tone] = one.list()? else { return None };
            let tone = match tone.text()? {
                "bad" => Tone::Bad,
                "info" => Tone::Info,
                _ => Tone::Warning,
            };
            Some((text.text()?.to_owned(), tone))
        };
        let notices: Vec<_> = step.get("notices").and_then(Json::list).unwrap_or_default().iter().filter_map(notice).collect();
        let mut answer = Object::new();
        match screen.shapes(&seen(&view)?.into(), &notices, &ask) {
            Err(mistake) => answer.set("error", format!("{}: {}", mistake.kind, mistake.text)),
            Ok(drawn) => {
                shapes = drawn;
                let all = bare(&made::shapes(&shapes));
                if on("whole") {
                    answer.set("shapes", all);
                } else {
                    let sum: String = python::sha256::of(all.written().as_bytes()).chars().take(16).collect();
                    answer.set("shapes", vec![Json::from(shapes.len() as i64), sum.into()]);
                }
                answer.set("buttons", buttons(&shapes).iter().map(|button| button.text.as_str()).collect::<Vec<_>>().join("|"));
            }
        }
        for (name, list) in [("sent", &sent), ("opened", &opened), ("captured", &captured)] {
            answer.set(name, std::mem::take(&mut *list.borrow_mut()));
        }
        answer.set("log", log.taken());
        answer.set("shut_down", screen.shut_down());
        let mut answer: Object = answer.iter().filter(|(_, value)| !is_empty(value)).map(|(name, value)| (name, value.clone())).collect();
        let now = files.read(&PathBuf::from(file)).ok().map(|data| String::from_utf8_lossy(&data).into_owned());
        if now != kept {
            answer.set("file", now.clone());
            kept = now;
        }
        outcome.push(answer.into());
    }
    Ok(Json::List(outcome))
}
