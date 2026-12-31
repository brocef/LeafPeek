//! Draws on the game what the page's views say, at the place where the shared picture lies.

use std::sync::Arc;
use std::time::Duration;

use around::log::CoreLogs;
use look::Tone;
use overlay::placing::{bare, place};
use overlay::{Ask, Mistake, Program};
use python::general;
use screen::Screen;
use system::{Cover, Event, GameWindow, Shape};
use telling::logs::{Level, Record};
use types::{Json, Object};

use crate::page::{FromPage, PART};
use crate::start::Around;

/// The time from one drawing to the next, at every setting. A page in a browser never reads more than 5 pictures a second.
const PACE: Duration = Duration::from_millis(50);
/// Seconds in which a picture of another size than the window's may still come to fit, before the player is told.
const SETTLES: f64 = 2.0;

/// What a drawing shows.
pub enum Shows {
    View(Arc<Json>),
    /// The dock and the list of plugins alone, and this notice.
    Says((String, Tone)),
}

/// Draws the views that come from the page.
pub struct Drawing<'a> {
    pub around: &'a Around,
    pub logs: Arc<CoreLogs>,
    pub screen: Screen,
    pub page: FromPage,
    /// The view that the drawing under way shows.
    drawn: Option<Arc<Json>>,
    /// The same, when it came from the page as it is.
    whole: Option<Arc<Json>>,
    /// The last one that could be drawn, for the settings window's list of plugins.
    kept: Option<Arc<Json>>,
    /// Why its picture has no place, once that is to be told.
    notice: Option<(String, Tone)>,
    /// Since when the pictures have had another size than the window, and whether that was logged.
    settling: Option<f64>,
    logged: bool,
}

/// The dock and the list of plugins, with nothing that a view said about the game or its host. Without `text_size`, which an old view can hold as unknown,
/// so that it is not said again and again; and without `before_play`, since the game may have gone on. Nothing is read, as far as anybody knows.
fn without_view(kept: Option<&Json>, window: &GameWindow, scale: Option<f64>) -> Json {
    let mut found = bare(kept, window, scale).object().cloned().unwrap_or_default();
    for old in ["text_size", "before_play"] {
        found.remove(old);
    }
    let plugins = found.get("plugins").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object);
    let plugins: Json = plugins.map(|plugin| Json::Object(plugin.clone().with("problem", ""))).collect();
    let reading = Object::new().with("state", "waiting").with("reason", Json::Null).with("per_second", Json::Null);
    found.with("reading", reading).with("notices", Json::List(Vec::new())).with("notice", "").with("plugins", plugins).into()
}

impl<'a> Drawing<'a> {
    pub fn new(around: &'a Around, logs: Arc<CoreLogs>, screen: Screen, page: FromPage) -> Self {
        Self { around, logs, screen, page, drawn: None, whole: None, kept: None, notice: None, settling: None, logged: false }
    }

    /// Where a view's picture lies on the screen. Without a place it is drawn bare, with the reason as the notice, and covers no more than that: the player may have to pick
    /// the game's window anew.
    fn place_view(&mut self, view: Arc<Json>, window: &GameWindow, scale: Option<f64>) -> (GameWindow, Cover) {
        let placed = place(window, scale, &view);
        self.notice = (!placed.notice.is_empty()).then(|| (placed.notice.to_owned(), Tone::Warning));
        self.drawn = Some(if self.notice.is_some() { Arc::new(bare(Some(&view), window, scale)) } else { view.clone() });
        let cover = if self.notice.is_some() { Cover::Shapes } else { Cover::Game };
        if !placed.settling {
            (self.settling, self.logged) = (None, false);
            return (placed.window, cover);
        }
        let now = (self.around.clock)();
        if now - *self.settling.get_or_insert(now) < SETTLES {
            self.notice = None;
        } else if !self.logged {
            self.logged = true; // one line from a player's log then tells what is wrong
            let short = |number: f64| types::ui::format::number_text(number, 0);
            let frame = window.frame.map_or_else(|| "not known".to_owned(), |frame| format!("{}×{}", general(frame.width), general(frame.height)));
            let side = |at: usize| view.get("picture").and_then(Json::list).and_then(|sides| sides.get(at)?.number()).map_or_else(String::new, short);
            self.write(
                Level::Info,
                format!(
                    "the shared picture does not fit the game's window: the picture is {}×{}, the window with its title bar {frame}, and the screen's scale {}",
                    side(0),
                    side(1),
                    scale.map_or_else(|| "not known".to_owned(), general)
                ),
            );
        }
        (placed.window, cover)
    }

    pub fn write(&self, level: Level, text: impl Into<String>) {
        self.logs.write(&Record::new(level, PART, text));
    }
}

impl Program for Drawing<'_> {
    fn now(&self) -> f64 {
        (self.around.clock)()
    }

    fn ends(&mut self) -> bool {
        self.page.tidy((self.around.clock)());
        self.screen.shut_down() || self.around.is_asked()
    }

    fn pace(&self) -> Duration {
        PACE
    }

    fn place(&mut self, window: &GameWindow, scale: Option<f64>) -> (GameWindow, Cover) {
        self.whole = None;
        let notice = match self.page.newest((self.around.clock)()) {
            Shows::View(view) => {
                self.whole = Some(view.clone());
                return self.place_view(view, window, scale);
            }
            Shows::Says(notice) => notice,
        };
        (self.settling, self.logged) = (None, false);
        self.drawn = Some(Arc::new(without_view(self.kept.as_deref(), window, scale)));
        self.notice = Some(notice);
        (window.clone(), Cover::Shapes)
    }

    fn shapes(&mut self, ask: &Ask) -> Result<Vec<Shape>, Mistake> {
        // An empty view draws nothing either
        let Some(view) = self.drawn.as_ref().filter(|view| view.object().is_none_or(|view| !view.is_empty())) else { return Ok(Vec::new()) };
        let shapes = self.screen.shapes(view, self.notice.as_slice(), ask)?;
        if self.whole.is_some() {
            self.kept = self.whole.take();
        }
        Ok(shapes)
    }

    fn act(&mut self, event: Event) {
        self.screen.act(&event);
    }

    fn log(&mut self, text: &str) {
        self.logs.write(&Record::new(Level::Error, "overlay", text));
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use around::given::{CoreLog, Line};
    use overlay::settings::OverlaySettings;
    use screen::{Answer, Opens, Tells};
    use system::place::Target;

    use super::*;

    struct Nobody;

    impl CoreLog for Nobody {
        fn take(&self, _: Line) {}
    }

    impl Opens for Nobody {
        fn local(&self) -> bool {
            false
        }

        fn page(&self) -> bool {
            true
        }

        fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
            Err("nothing opens here".to_owned())
        }

        fn open(&self, _: Target, _: Tells) {}
    }

    fn a_screen() -> Screen {
        let around = screen::Around {
            send: Box::new(|_| ()),
            capture: None,
            opens: Box::new(Nobody),
            pixels: None,
            log: Arc::new(Nobody),
            clock: Arc::new(|| 0.0),
            time: Arc::new(|| 0.0),
            ahead: Box::new(|_| Some(0)),
        };
        Screen::new(around, OverlaySettings::unkept())
    }

    /// What the dock's handle says when a screen draws these views one after the other.
    fn handle_says(views: &[&Json]) -> Option<String> {
        let mut screen = a_screen();
        let ask = Ask { measure: &|text, size, _, _| text.len() as f64 * size, pointer: &|| None };
        let shapes = views.iter().map(|view| screen.shapes(view, &[], &ask).unwrap()).last()?;
        let handle = shapes.into_iter().find_map(|shape| if let Shape::Button(button) = shape { button.drag.is_some().then_some(button.drawn) } else { None })?;
        handle.into_iter().find_map(|shape| if let Shape::Text(text) = shape { Some(text.text) } else { None })
    }

    #[test]
    fn once_the_page_is_gone_the_handle_says_no_number() {
        let place = system::Rect { x: 0.0, y: 0.0, width: 1366.0, height: 768.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen: place, drawing: system::Size { width: 1366, height: 768 }, frame: None };
        let kept = Json::parse(r#"{"picture": [1366, 768], "scale": 1, "plugins": [], "reading": {"state": "reading", "reason": null, "per_second": 4}}"#).unwrap();
        assert_eq!(handle_says(&[&kept]).as_deref(), Some("4 FPS"));
        assert_eq!(handle_says(&[&kept, &without_view(Some(&kept), &window, None)]).as_deref(), Some(overlay::NO_FPS));
        assert_eq!(handle_says(&[&without_view(None, &window, None)]).as_deref(), Some(overlay::NO_FPS));
    }

    /// The dock and the notice stand together wherever the player drags the dock, and with the settings window open too. So one window round both leaves the game free to be picked.
    #[cfg(unix)]
    #[test]
    fn while_nothing_is_read_the_drawing_takes_a_small_part_of_the_game_wherever_the_dock_is() {
        use system::{Action, Drag, Dragged};
        let area = system::Rect { x: 0.0, y: 0.0, width: 1366.0, height: 768.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen: area, drawing: system::Size { width: 1366, height: 768 }, frame: None };
        let kept = Json::parse(r#"{"picture": [1366, 768], "scale": 1, "plugins": [{"name": "a", "title": "Progression Tracker", "on": true, "problem": ""}, {"name": "b", "title": "Market Analyzer", "on": true, "problem": ""}]}"#).unwrap();
        let notice = [("The page in your browser says nothing. Is its tab still open?".to_owned(), Tone::Warning)];
        let ask = Ask { measure: &|text, size, _, _| text.len() as f64 * size * 0.6, pointer: &|| None };
        for (open, most) in [(false, 0.06), (true, 0.3)] {
            for to in [None, Some((1.0, 1.0)), Some((1366.0, 0.0)), Some((600.0, 380.0)), Some((0.0, 768.0)), Some((1366.0, 768.0))] {
                let mut screen = a_screen();
                let view = without_view(Some(&kept), &window, None);
                screen.shapes(&view, &notice, &ask).unwrap(); // the first one tells the screen the picture's size
                if let Some((dx, dy)) = to {
                    screen.act(&Event::Dragged { drag: Drag { what: Dragged::Dock, x: 0.0, y: 0.0, scale: 1.0 }, dx, dy, done: true });
                }
                if open {
                    screen.act(&Event::Pressed(Action::OpenSettings));
                }
                let shapes = screen.shapes(&view, &notice, &ask).unwrap();
                let part =
                    mac::covering::part(&shapes, (area.width, area.height), 1.0, |text| ((ask.measure)(&text.text, text.size, text.face, text.weight), text.size * 1.2, 0.0));
                let share = part.width * part.height / (area.width * area.height);
                assert!(share > 0.005 && share < most, "settings open: {open}, the dock at {to:?}: {part:?} is {share:.3} of the game");
            }
        }
    }

    /// A page that went silent while the game was at the login screens: only then is the dock small, and nobody pressed Show.
    #[test]
    fn without_a_view_the_dock_is_whole_and_nothing_old_is_said() {
        let last =
            r#"{"before_play": true, "text_size": null, "notice": "old", "notices": ["old"], "plugins": [{"name": "tracker", "title": "Tracker", "problem": "it stopped"}]}"#;
        let area = system::Rect { x: 0.0, y: 0.0, width: 1366.0, height: 768.0 };
        let window = GameWindow { id: 7, owner: String::new(), title: String::new(), screen: area, drawing: system::Size { width: 1366, height: 768 }, frame: None };
        let found = without_view(Some(&Json::parse(last).unwrap()), &window, Some(1.0));
        assert!(found.get("before_play").is_none() && found.get("text_size").is_none(), "{}", found.written());
        assert!(!found.written().contains("old") && !found.written().contains("it stopped") && found.written().contains("Tracker"), "{}", found.written());
    }
}
