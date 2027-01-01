//! What the program does round the drawing: following the game's window, and LeafPeek's own controls on its web page.

use std::io;
use std::sync::{Arc, Mutex, PoisonError};
use std::time::Duration;

use look::Face;
use overlay::own_controls::{Around, Captured, OwnControls};
use overlay::{Mistake, Overlay};
use system::{Canvas, Cover, Dialog, Dot, Event, GameWindow, Outline, Rect, Shape, Size, Text, WindowFinder};

use super::made::shapes;
use super::{Json, Object, list, number, numbers, text, truth};

pub fn own_controls(given: &Json) -> Result<Json, String> {
    let mut controls = OwnControls::new(text(given, "started_with")?, "1.2.3");
    let attached = truth(given, "attached")?;
    if attached {
        controls.attach();
    }
    let clips = attached && truth(given, "clips")?;
    let mut found = Vec::new();
    for step in list(given, "steps") {
        let now = number(step, "now")?;
        let [said, asked] = list(step, "captured") else { return Err("a capture is a text and a time".to_string()) };
        let captured = Captured { text: said.text().unwrap_or_default().to_string(), asked: asked.number().unwrap_or_default() };
        let around = Around { now, captured: clips.then_some(&captured), has_settings: &|owner| matches!(owner, "core" | "tracker") };
        let refused = |why: String| Object::new().with("refused", why).into();
        let act = list(step, "do");
        let answer = match (act.first().and_then(Json::text), act.get(1), act.get(2)) {
            (Some("ask"), Some(message), Some(here)) => controls.ask(message, here.truth().unwrap_or(false), &around).map_or_else(refused, Json::from),
            (Some("step"), Some(failed), Some(opens)) => {
                let todo = controls.step(now);
                let mut meanwhile = Vec::new();
                if let Some(message) = act.get(3).filter(|_| todo.capture) {
                    // A page asks this while the capture is taken.
                    meanwhile.push(controls.ask(message, true, &around).map_or_else(refused, Json::from));
                    meanwhile.push(controls.view(true, "/data/recordings", &around).into());
                }
                if todo.capture {
                    controls.captured(failed.truth().unwrap_or(false), around.captured);
                }
                for _ in &todo.open {
                    match opens.text() {
                        Some("fails") => controls.warn(None, now),
                        Some("a sentence") => controls.tell("It is over there.", now),
                        Some("a report") => controls.warn(Some("The program did not start."), now),
                        _ => {}
                    }
                }
                let open = todo.open.iter().map(|(what, owner)| Json::from(vec![what.word().to_string(), owner.clone()])).collect::<Json>();
                [todo.capture.into(), open].into_iter().chain(meanwhile).collect()
            }
            (Some("stop"), ..) => {
                controls.stop();
                Json::Null
            }
            _ => controls.may_pass_on().map_or_else(refused, |()| Json::Null),
        };
        let views = [true, false].map(|here| controls.view(here, "/data/recordings", &around).into());
        found.push([answer, controls.stopping().into()].into_iter().chain(views).collect());
    }
    Ok(Json::List(found))
}

/// What the made system is asked, and what it answers in this step.
#[derive(Default)]
struct Asked {
    told: Vec<Json>,
    window: Option<GameWindow>,
    backing: Option<f64>,
    pointer: Option<(f64, f64)>,
}

#[derive(Clone, Default)]
struct Made(Arc<Mutex<Asked>>);

impl Made {
    fn with<T>(&self, act: impl FnOnce(&mut Asked) -> T) -> T {
        act(&mut self.0.lock().unwrap_or_else(PoisonError::into_inner))
    }

    fn look(&self, way: &str) -> io::Result<Option<GameWindow>> {
        Ok(self.with(|asked| {
            asked.told.push(way.into());
            asked.window.clone()
        }))
    }
}

impl WindowFinder for Made {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        self.look("find")
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.look("refresh")
    }

    fn backing_scale(&self, _: &GameWindow) -> Option<f64> {
        self.with(|asked| asked.backing)
    }
}

impl Canvas for Made {
    fn show(&mut self, window: &GameWindow, drawn: &[Shape]) {
        // Python writes the sizes that are refused in other brackets, so the text is compared without them.
        let cut = |shape: &Shape| match shape {
            Shape::Text(text) => match text.text.split_once(": [") {
                Some((before, _)) => Text { text: before.to_string(), ..text.clone() }.into(),
                None => shape.clone(),
            },
            _ => shape.clone(),
        };
        let drawn: Vec<Shape> = drawn.iter().map(cut).collect();
        let told = Json::List(vec!["show".into(), window.screen.x.into(), i64::from(window.drawing.width).into(), shapes(&drawn)]);
        self.with(|asked| asked.told.push(told));
    }

    fn hide(&mut self) {
        self.with(|asked| asked.told.push("hide".into()));
    }

    fn wait(&mut self, _: Duration, _: &mut dyn FnMut(Event)) {}

    fn close(&mut self) {}

    fn measure(&mut self, text: &str, size: f64, face: Face, weight: u16, scale: f64) -> f64 {
        let told = Json::List(vec!["measure".into(), text.into(), size.into(), face.name().into(), i64::from(weight).into(), scale.into()]);
        self.with(|asked| asked.told.push(told));
        size * python::count(text) as f64 * scale
    }

    fn pointer(&self) -> Option<(f64, f64)> {
        self.with(|asked| asked.pointer)
    }
}

/// Far more than the rounding of a time in the cases, and far less than any time that the overlay goes by.
const ROUNDED: f64 = 1e-9;

pub fn over_the_game(given: &Json) -> Result<Json, String> {
    let made = Made::default();
    let mut over = Overlay::new(Arc::new(made.clone()), Box::new(made.clone()), truth(given, "log_words")?);
    let placed = truth(given, "placed")?;
    let mut found = Vec::new();
    for step in list(given, "steps") {
        let window = numbers(step.get("window")).map(|[x, y, width, height, across, down]| GameWindow {
            id: 1,
            owner: "a".to_string(),
            title: "b".to_string(),
            screen: Rect { x, y, width, height },
            drawing: Size { width: across as u32, height: down as u32 },
            frame: None,
        });
        let pointer = numbers(step.get("pointer")).map(|[x, y]| (x, y));
        made.with(|asked| *asked = Asked { told: Vec::new(), window, backing: step.get("backing").and_then(Json::number), pointer });
        let mut place = |on: &GameWindow, scale: Option<f64>| {
            // The backing scale is a whole number in the cases.
            made.with(|asked| asked.told.push(Json::List(vec!["place".into(), scale.map(|scale| scale as i64).into()])));
            let screen = Rect { x: on.screen.x - 5.0, y: on.screen.y - 20.0, ..on.screen };
            (GameWindow { screen, drawing: Size { width: on.drawing.width * 2, height: on.drawing.height * 2 }, ..on.clone() }, Cover::Game)
        };
        let draws: Vec<&str> = list(step, "draws").iter().filter_map(Json::text).collect();
        let mut draw = |ask: &overlay::Ask| match draws.as_slice() {
            ["fails", text] => Err(Mistake { kind: "ValueError".to_string(), text: (*text).to_string(), at: "draw".to_string() }),
            ["two dialogs"] => Ok(vec![Dialog::new(0.0, 0.0, 5.0, 5.0, Vec::new()).into(), Dialog::new(1.0, 1.0, 5.0, 5.0, Vec::new()).into()]),
            ["one dialog"] => Ok(vec![Dialog::new(0.0, 0.0, 5.0, 5.0, Vec::new()).into()]),
            ["below 0"] => Ok(vec![Dot::new(1.0, 2.0, -3.0).into()]),
            _ => {
                let width = (ask.measure)("LeafPeek", 12.0, Face::Mono, 500);
                let at = (ask.pointer)();
                let (x, y) = at.unwrap_or_default();
                let known = if at.is_some() { "True" } else { "False" };
                Ok(vec![Text::new(1.5, 2.0, known).into(), Outline::new(x, y, width, 5.0).into()])
            }
        };
        // Rust does not hand the canvas what it shows already within a tenth of a second (`SAME` in over_the_game.rs), and Python does. Steps meant to be
        // that far apart are a little less in some cases, by the rounding of the sums that made their times
        let now = number(step, "now")? + found.len() as f64 * ROUNDED;
        let log = over.step(now, if placed { Some(&mut place) } else { None }, &mut draw).map_err(|error| error.to_string())?;
        let told = made.with(|asked| std::mem::take(&mut asked.told));
        found.push(Object::new().with("told", Json::List(told)).with("logged", log.is_some()).into());
    }
    Ok(Json::List(found))
}
