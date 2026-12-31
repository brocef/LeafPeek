//! The overlay's drawing of a host's view: the dock with two buttons for each plugin, a card for each plugin's panel, the notices, the plugins' shapes on the
//! game, and the settings window. It reads the view, keeps where the player put things and what else they chose about the overlay in `overlay.json`, and
//! does what the buttons say. The package `overlay` decides where everything goes and turns it into shapes. Follows `leafpeek/host/screen.py`.

mod drawing;
mod icons;
mod pace;

use std::collections::{BTreeMap, BTreeSet};
use std::sync::{Arc, Mutex};

use around::given::{Clock, Level, Log, say};
use around::locked;
use look::Tone;
use overlay::settings::{MOST_DELAY, Note, OverlaySettings};
use overlay::settings_window::{ListedPlugin, SettingsWindow};
use overlay::{DOCK_FALLBACK_X, DOCK_Y, DockItem, Layout, Rect, Size};
use picture::Pixels;
use system::place::Target;
use system::{Action, Drag, Dragged, Event, FromPlugin, Wheel, WindowAction};
use types::ui::Read;
use types::ui::check::CORE;
use types::{Json, Object};

use icons::Kept;
use pace::Pace;

pub use overlay::own_controls::ISSUES;

/// Items' icons that a display may ask for in one message.
pub const MOST_WANTED: usize = 500;
/// Seconds in which a second click shuts LeafPeek down.
const SURE: f64 = 4.0;
/// Seconds after which a plugin that was turned on or off, and says nothing of it, is no longer waited for.
const ANSWER: f64 = 5.0;
/// The dock's group in `overlay.json`: the toolbar's before the new layout, so its saved place still applies. Cards have their plugin's name, and the
/// settings window has "core", which no plugin can be called.
const TOOLBAR: &str = "";
const WINDOW: &str = CORE;
/// Seconds for which what opening a place reported is shown.
const REPORT_KEPT: f64 = 10.0;
/// The picture's size before the first picture: nothing is moved to fit it.
const NO_PICTURE: Size = (100_000.0, 100_000.0);
const PART: &str = "host.screen";

/// Hears what opening a place reported, on any thread.
pub type Tells = Arc<dyn Fn(String) + Send + Sync>;
/// The pixels of an item's icon that the view's `icons` names, from memory and at once: `ItemIcons.pixels`.
pub type IconPixels = Box<dyn Fn(i64) -> Option<Arc<Pixels<4>>>>;

/// What to open, or a sentence to show instead.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Answer {
    Open(Target),
    Say(&'static str),
}

/// What the settings window's Configure, Open logs, View screenshots, Report issue and Open web UI open: for `leafpeek run` the host's `targets::Targets` with `desktop::Desktop`, for the overlay's own program its `opens::Browser`.
pub trait Opens {
    /// Whether the core runs in this program, so that Shut down ends LeafPeek and not only this overlay.
    fn local(&self) -> bool;
    /// Whether there is a web page to open.
    fn page(&self) -> bool;
    /// `Targets::of` of the host
    fn of(&self, what: &str, owner: &str) -> Result<Answer, String>;
    fn open(&self, target: Target, told: Tells);
}

/// What a screen is handed. Follows the arguments of `Screen.__init__`.
pub struct Around {
    /// Passes a message to the host.
    pub send: Box<dyn Fn(Json)>,
    /// Saves the newest picture, where the pictures are at hand: the settings window then has a button for it.
    pub capture: Option<Box<dyn Fn()>>,
    pub opens: Box<dyn Opens>,
    /// Without it, tables show names alone and no icon is asked for.
    pub pixels: Option<IconPixels>,
    pub log: Log,
    pub clock: Clock,
    /// Seconds since 1970, from which a plugin's ages are counted.
    pub time: Clock,
    /// How many seconds this computer's clocks are ahead of UTC at a moment: `types::ui::Zone::Ahead`.
    pub ahead: Box<dyn Fn(i64) -> Option<i64>>,
}

/// A plugin's part of the view, with what the player chose for it here.
struct Shown {
    listed: ListedPlugin,
    /// The dock's name for it.
    short_title: Option<String>,
    /// Its panel and shapes, without the groups that are hidden.
    drawing: Read,
    /// Of each part of the panel in `drawing`, its number in the view's panel.
    numbers: Vec<usize>,
}

/// A plugin as the dock shows it.
pub struct InDock<'a> {
    pub plugin: &'a ListedPlugin,
    /// Its short title, or the start of its title.
    pub name: String,
    /// It has a panel now.
    pub card: bool,
    /// By the player or for want of room.
    pub folded: bool,
    /// It was turned on or off, and has not answered yet.
    pub waits: bool,
}

/// What a plugin has in the dock.
pub type ChipOf = fn(&InDock) -> Option<DockItem>;

/// That a plugin was to be turned on or off.
struct Turned {
    on: bool,
    /// Its problem since then, "" once it had none.
    problem: String,
    at: f64,
}

struct Report {
    text: String,
    tone: Tone,
    until: f64,
}

/// The drawing of one overlay. Everything here is called on the program's main thread.
pub struct Screen {
    around: Around,
    own: OverlaySettings,
    window: SettingsWindow,
    /// From any thread, until the next drawing.
    reports: Arc<Mutex<Vec<(String, Tone)>>>,
    shown_reports: Vec<Report>,
    icons: Kept,
    pace: Pace,
    layout: Layout,
    /// Where the dock was last drawn, in pixels of the picture.
    dock_at: Rect,
    /// Where the settings window opened: it stays there while open.
    window_at: Option<Rect>,
    plugins: Vec<Shown>,
    /// By plugin, those that were turned on or off and have not answered.
    turned: BTreeMap<String, Turned>,
    /// None for the usual ones, in a dock that is fitted into the picture.
    chip_of: Option<ChipOf>,
    /// Whether the player hid every drawing in play.
    hidden: bool,
    scale: f64,
    /// Whether the last view was of a screen before play, and whether the player opened the overlay on those that are shown now.
    before_play: bool,
    opened: bool,
    shut_down: bool,
    /// When the button for it was clicked once.
    asked: Option<f64>,
    picture: Size,
    /// The cards whose "N more" is open, each scrolling card's first line shown, and its wheel turned by less than a whole line so far. None is kept.
    more: BTreeSet<String>,
    scroll: BTreeMap<String, usize>,
    wheel_rest: BTreeMap<String, f64>,
    /// The cards that the layout last folded for want of room, and those that the player unfolded anyway: drawn open, dimmed where there is no room.
    for_room: BTreeSet<String>,
    unfold: BTreeSet<String>,
    /// By each open card's plugin, the parts of its panel that were last drawn whole, by their numbers in the view.
    in_sight: BTreeMap<String, BTreeSet<usize>>,
    /// When the host was last told the text size.
    said: Option<f64>,
    /// When a delayed capture is taken.
    due: Option<f64>,
    /// This size of the picture, by its name among the kept places; None before the first picture.
    size: Option<String>,
}

impl Screen {
    pub fn new(around: Around, own: OverlaySettings) -> Self {
        let mut screen = Self {
            around,
            own,
            window: SettingsWindow::default(),
            reports: Arc::default(),
            shown_reports: Vec::new(),
            icons: Kept::default(),
            pace: Pace::default(),
            layout: Layout::default(),
            dock_at: Rect::new(DOCK_FALLBACK_X, DOCK_Y, 0.0, 0.0),
            window_at: None,
            plugins: Vec::new(),
            turned: BTreeMap::new(),
            chip_of: None,
            hidden: false,
            scale: 1.0,
            before_play: false,
            opened: false,
            shut_down: false,
            asked: None,
            picture: NO_PICTURE,
            more: BTreeSet::new(),
            scroll: BTreeMap::new(),
            wheel_rest: BTreeMap::new(),
            for_room: BTreeSet::new(),
            unfold: BTreeSet::new(),
            in_sight: BTreeMap::new(),
            said: None,
            due: None,
            size: None,
        };
        screen.pass_on();
        screen
    }

    /// With other buttons for the plugins in the dock, and nothing cut or left out where they have no room. Only for the comparison with version 0.3, whose dock had others: `rust/dev/src/host/screen.rs`.
    pub fn with_chips(self, chip_of: ChipOf) -> Self {
        Self { chip_of: Some(chip_of), ..self }
    }

    /// Whether the player asked for it.
    pub fn shut_down(&self) -> bool {
        self.shut_down
    }

    fn now(&self) -> f64 {
        (self.around.clock)()
    }

    fn send(&self, kind: &str, fields: Object) {
        let mut message = Object::new().with("type", kind);
        message.update(fields);
        (self.around.send)(message.into());
    }

    // ------------------------------------------------------------------------------------------------- the overlay's own settings

    /// Logs and shows what is to be said about the file.
    fn pass_on(&mut self) {
        for note in self.own.notes() {
            match note {
                Note::Log(text) => say(&self.around.log, Level::Warning, "host.overlay_settings", text),
                Note::Tell(text) => locked(&self.reports).push((text, Tone::Warning)),
            }
        }
    }

    fn save(&mut self) {
        self.own.save(self.now());
        self.pass_on();
    }

    fn text_size(&self) -> f64 {
        self.own.text_size.unwrap_or(1.0)
    }

    /// The Capture button's, in seconds.
    fn delay(&self) -> i64 {
        self.own.delay.unwrap_or(0)
    }

    fn say_text_size(&self, size: impl Into<Json>) {
        self.send("text_size", Object::new().with("size", size));
    }

    /// For an overlay that ends while its host goes on: the host forgets the text size, and an overlay that stays then says its own. Without this, the
    /// plugins would go on placing their labels by the size of the one that went.
    pub fn leave(&self) {
        if self.said.is_some() {
            self.say_text_size(Json::Null);
        }
    }

    // ------------------------------------------------------------------------------------------------- what the buttons do

    /// The player pressed, dragged or scrolled something.
    pub fn act(&mut self, event: &Event) {
        match event {
            Event::Pressed(action) => self.press(action),
            Event::Dragged { drag, dx, dy, done } => self.dragged(drag, (*dx, *dy), *done),
            Event::Turned { wheel, steps } => self.turned(wheel, *steps),
        }
    }

    fn press(&mut self, action: &Action) {
        match action {
            Action::Nothing => {}
            Action::FromPlugin(FromPlugin::Click { plugin, id }) => self.send("click", Object::new().with("plugin", plugin.as_str()).with("id", id.as_str())),
            Action::Fold(name) => self.fold(name),
            Action::MoreOrFewer(name) => {
                if self.more.remove(name) {
                    // Closed: it opens again at its first line
                    self.scroll.remove(name);
                    self.wheel_rest.remove(name);
                } else {
                    self.more.insert(name.clone());
                }
            }
            Action::Scroll { card, lines, most } => self.scroll_by(card, *lines, *most),
            Action::ShowOrHide(name) => self.show(name, !self.own.is_shown(name)),
            Action::SettingsAt(name) => self.window.open_at(name),
            Action::ToggleSettings => self.settings_button(),
            Action::OpenSettings => {
                if !self.window.open {
                    self.window.toggle();
                }
            }
            Action::ToggleDrawings => self.minimize(!self.minimized()),
            Action::Capture => self.press_capture(),
            Action::Window(action) => self.press_in_window(action),
        }
    }

    fn press_in_window(&mut self, action: &WindowAction) {
        self.window.act(action);
        match action {
            WindowAction::Close | WindowAction::Choose(_) | WindowAction::ScrollList(_) => {}
            WindowAction::Show { plugin, group: None, shown } => self.show(plugin, *shown),
            // Nobody else is told: it is this overlay's own
            WindowAction::Show { plugin, group: Some(group), shown } => {
                self.own.show_group(plugin, group, *shown);
                self.save();
            }
            WindowAction::Start { plugin, on } => self.turn(plugin, *on),
            WindowAction::Open { what, owner } => self.open(what.word(), owner),
            WindowAction::Resize(factor) => {
                self.own.text_size = Some(self.own.resized(*factor));
                self.save();
                self.say_text_size(self.text_size());
            }
            WindowAction::SetDelay(change) => {
                self.own.delay = Some(change.map_or(0, |change| (self.delay() + change).clamp(0, MOST_DELAY)));
                self.save();
            }
            WindowAction::HideAll => self.minimize(true),
            WindowAction::ShutDown => {
                let now = self.now();
                self.shut_down = self.sure(now);
                self.asked = Some(now);
            }
        }
    }

    /// Whether this overlay draws a plugin, its card and its marks on the game. Nobody else is told: it is this overlay's own.
    fn show(&mut self, plugin: &str, shown: bool) {
        self.own.shown.set(plugin, shown);
        self.save();
    }

    /// Turns a plugin on or off, by its own setting. Nothing more is sent while its answer is awaited, so two quick presses are one.
    fn turn(&mut self, plugin: &str, on: bool) {
        if self.turned.contains_key(plugin) {
            return;
        }
        if let Some(listed) = self.plugins.iter().map(|plugin| &plugin.listed).find(|listed| listed.name == plugin) {
            self.turned.insert(plugin.to_owned(), Turned { on, problem: listed.problem.clone(), at: self.now() });
        }
        self.send("setting", Object::new().with("owner", plugin).with("name", "started").with("value", on));
    }

    /// Forgets the plugins that answered: they are as was asked, or have another problem. Also those that went, or have said nothing for long.
    fn see_answers(&mut self, now: f64) {
        let plugins = &self.plugins;
        self.turned.retain(|name, turned| {
            let Some(listed) = plugins.iter().map(|plugin| &plugin.listed).find(|listed| listed.name == *name) else { return false };
            if listed.problem.is_empty() {
                turned.problem.clear(); // so that the same problem, when it comes again, is an answer
            }
            listed.on != turned.on && listed.problem == turned.problem && (0.0..ANSWER).contains(&(now - turned.at)) // a clock that went back is over too
        });
    }

    /// Whether the button for shutting down was clicked a moment ago.
    fn sure(&self, now: f64) -> bool {
        self.asked.is_some_and(|asked| now - asked < SURE)
    }

    /// Opens a place, or says where the thing is.
    fn open(&self, what: &str, owner: &str) {
        let reports = self.reports.clone();
        let tell = move |text: String| locked(&reports).push((text, Tone::Info));
        match self.around.opens.of(what, owner) {
            Ok(Answer::Say(text)) => tell(text.to_owned()),
            Ok(Answer::Open(target)) => self.around.opens.open(target, Arc::new(tell)),
            Err(why) => say(&self.around.log, Level::Error, PART, format!("the button {what} could not be done: {why}")),
        }
    }

    fn group_of(what: &Dragged) -> &str {
        match what {
            Dragged::Dock => TOOLBAR,
            Dragged::SettingsWindow => WINDOW,
            Dragged::Card(name) => name,
        }
    }

    /// Moves a group from where it was drawn, and saves its place when it is let go.
    fn dragged(&mut self, drag: &Drag, (dx, dy): (f64, f64), done: bool) {
        let group = Self::group_of(&drag.what);
        // A click alone moves nothing. Kept only now, so that the sizes of a window being resized leave nothing behind
        if (self.place(group).is_some() || dx != 0.0 || dy != 0.0)
            && let Some(size) = &self.size
        {
            self.own.put(size, group, ((drag.x + dx) / drag.scale, (drag.y + dy) / drag.scale));
        }
        if done {
            self.save();
        }
    }

    /// Where the player put a group, in pixels of the picture.
    fn place(&self, group: &str) -> Option<(f64, f64)> {
        let (x, y) = self.own.places.get(self.size.as_ref()?)?.get(group)?;
        Some((x * self.scale, y * self.scale))
    }

    /// Moves a card's window by so many lines, within 0 and `most`. A position past `most` (the card lost lines since) counts as `most`.
    fn scroll_by(&mut self, name: &str, lines: i64, most: usize) {
        let held = self.scroll.get(name).copied().unwrap_or(0).min(most);
        let step = usize::try_from(lines.unsigned_abs()).unwrap_or(usize::MAX);
        let at = if lines < 0 { held.saturating_sub(step) } else { held.saturating_add(step).min(most) };
        self.scroll.insert(name.to_owned(), at);
    }

    /// Each whole step of the wheel is a line; the rest is kept for the next turn.
    fn turned(&mut self, wheel: &Wheel, steps: f64) {
        let rest = self.wheel_rest.get(&wheel.card).copied().unwrap_or(0.0) + steps;
        let whole = rest.trunc();
        self.wheel_rest.insert(wheel.card.clone(), rest - whole);
        if whole != 0.0 {
            self.scroll_by(&wheel.card, whole as i64, wheel.most);
        }
    }

    /// At once, or after the delay, so that the mouse can be put on something first; a second click cancels it. A delayed capture closes the settings
    /// window, so that the game is uncovered; the countdown goes on in the dock.
    fn press_capture(&mut self) {
        if self.due.take().is_some() {
            return;
        }
        if self.delay() > 0 {
            self.due = Some(self.now() + self.delay() as f64);
            self.window.close();
        } else {
            self.capture();
        }
    }

    fn capture(&self) {
        if let Some(capture) = &self.around.capture {
            capture();
        }
    }

    /// Takes the delayed capture when it is due, and says how long is left until then.
    fn counting(&mut self) -> Option<String> {
        let left = self.due? - self.now();
        if left <= 0.0 {
            self.due = None;
            self.capture();
            return None;
        }
        Some(format!("Capture in {}", left.ceil()))
    }

    /// Whether only the dock's grip and Show button are drawn: before play until the player opens the overlay there, and in play once they hid it.
    fn minimized(&self) -> bool {
        if self.before_play { !self.opened } else { self.hidden }
    }

    /// What the player chose, for these screens before play or for play, whichever is shown now. Minimizing closes the settings window.
    fn minimize(&mut self, on: bool) {
        if self.before_play {
            self.opened = !on;
        } else {
            self.hidden = on;
        }
        if on {
            self.window.close();
        }
    }

    /// Takes in whether the view is of a screen before play. What the player opened there holds until play.
    fn see_before_play(&mut self, now: bool) {
        if now != self.before_play {
            (self.before_play, self.opened) = (now, false);
            if self.minimized() {
                self.window.close();
            }
        }
    }

    /// Opens or closes the settings window. While everything is hidden it shows everything again, and opens the window.
    fn settings_button(&mut self) {
        if self.minimized() {
            self.minimize(false);
            if self.window.open {
                return;
            }
        }
        self.window.toggle();
    }

    /// Folds a card to its title bar, or unfolds it; kept in `overlay.json` for every size of the picture. A card folded for want of room is unfolded
    /// anyway, for this run: the layout then places it open, dimmed if it still has no free place.
    fn fold(&mut self, name: &str) {
        if self.for_room.remove(name) {
            self.unfold.insert(name.to_owned());
            return;
        }
        if !self.own.folded.remove(name) {
            self.own.folded.insert(name.to_owned());
        }
        self.unfold.remove(name);
        self.save();
    }
}
