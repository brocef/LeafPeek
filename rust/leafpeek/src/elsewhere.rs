//! `leafpeek overlay`: the overlay for a host that runs somewhere else. Follows `leafpeek/tools/overlay.py`.
//!
//! It reads views on standard input and writes what the player clicks on standard output, one JSON object per line. With `--page` its host is a page in the
//! player's browser on the same computer, whose views `server::page_link` brings.

use std::cell::RefCell;
use std::io::{BufRead, ErrorKind};
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use files::Files;
use host::core::{Logs, locked};
use host::given::Clock;
use host::joining::CoreLogs;
use host::screen::{self, Opens, Screen, Tells};
use host::targets::{Answer, Targets};
use look::Tone;
use overlay::placing::{bare, place};
use overlay::settings::OverlaySettings;
use overlay::{Ask, Mistake, Overlay, Program};
use server::page_link::Given as Link;
use server::page_link::{CODE_LASTS, Code, Keys, LIMITS, NOT_A_PAGE, PORT, PageLink, Told, page_address, random, write_private, written};
use system::desktop::{Desktop, Target};
use system::{Event, GameWindow, Place, Shape};
use telling::logs::{Level, Record, SIZES, started_line};
use types::{Json, Object};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::events::general;
use crate::program::VERSION;
use crate::{making, ports};

/// The time from one drawing to the next, at every setting. A page in a browser and a server's host never read more than 5 pictures a second.
pub const PACE: Duration = Duration::from_millis(50);
/// Seconds in which a picture of another size than the window's may still come to fit, before the player is told.
const SETTLES: f64 = 2.0;
/// Seconds after a page's last word until its drawings go.
const SILENT: f64 = 5.0;
const PART: &str = "tools.overlay";

/// What an overlay's screen is handed, but for what its buttons do.
pub fn screen_around(around: &Around, logs: &Arc<CoreLogs>, send: Box<dyn Fn(Json)>, opens: Box<dyn Opens>) -> screen::Around {
    let (now, ahead) = (around.now.clone(), around.ahead.clone());
    screen::Around {
        send,
        capture: None,
        opens,
        pixels: None,
        log: logs.clone(),
        clock: around.clock.clone(),
        time: Arc::new(move || now().seconds),
        ahead: Box::new(move |time| ahead(time)),
    }
}

/// `overlay.json` in the LeafPeek folder.
pub fn settings(around: &Around) -> Result<OverlaySettings, Ended> {
    let mark = random().map_err(|error| Ended(files::reason(&error)))?; // so that two overlays on one folder never write the same file
    Ok(OverlaySettings::read(around.shelf.files.clone(), &around.leafpeek.join("overlay.json"), python::start(&written(&mark), 8)))
}

/// The overlay's canvas on the game's window, on this computer.
pub fn over_the_game(platform: &system::Platform, log_words: bool) -> Result<Overlay, Ended> {
    let canvas = (platform.overlay)().map_err(Ended)?;
    Ok(Overlay::new(platform.windows.clone(), canvas, log_words))
}

/// The buttons of an overlay whose core is elsewhere.
struct Elsewhere {
    targets: Targets<'static>,
    desktop: Desktop,
}

impl Opens for Elsewhere {
    fn local(&self) -> bool {
        false
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        self.targets.of(what, owner)
    }

    fn open(&self, target: Target, told: Tells) {
        self.desktop.open(&target, &(Arc::new(move |line: &str| told(line.to_owned())) as system::desktop::Tell));
    }
}

/// What a drawing shows.
enum Shows {
    Nothing,
    View(Arc<Json>),
    /// The dock and the list of plugins alone, and this notice.
    Without((&'static str, Tone)),
    /// The same, with a notice that is made for the page's address.
    Says((String, Tone)),
}

/// Where the views come from.
trait Views {
    /// Before the first drawing.
    fn begin(&mut self) -> Result<(), Ended>;

    /// The newest, before each drawing.
    fn newest(&mut self, now: f64) -> Shows;

    /// Whether the views have ended; asked before each drawing.
    fn over(&mut self, now: f64) -> bool;

    /// After the last drawing, when the screen has said its last word.
    fn end(&mut self);
}

/// Draws the views that come from somewhere.
struct Drawing<'a, V> {
    around: &'a Around,
    logs: Arc<CoreLogs>,
    screen: Screen,
    views: V,
    /// The view that the drawing under way shows.
    drawn: Option<Arc<Json>>,
    /// The same, when it came from the host as it is.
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

impl<V: Views> Drawing<'_, V> {
    /// Where a view's picture lies on the screen. Without a place it is drawn bare, with the reason as the notice.
    fn place_view(&mut self, view: Arc<Json>, window: &GameWindow, scale: Option<f64>) -> GameWindow {
        let placed = place(window, scale, &view);
        self.notice = (!placed.notice.is_empty()).then(|| (placed.notice.to_owned(), Tone::Warning));
        self.drawn = Some(if self.notice.is_some() { Arc::new(bare(Some(&view), window, scale)) } else { view.clone() });
        if !placed.settling {
            (self.settling, self.logged) = (None, false);
            return placed.window;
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
        placed.window
    }

    fn write(&self, level: Level, text: impl Into<String>) {
        self.logs.write(&Record::new(level, PART, text));
    }
}

impl<V: Views> Program for Drawing<'_, V> {
    fn now(&self) -> f64 {
        (self.around.clock)()
    }

    fn ends(&mut self) -> bool {
        self.views.over((self.around.clock)()) || self.screen.shut_down() || self.around.is_asked()
    }

    fn pace(&self) -> Duration {
        PACE
    }

    fn place(&mut self, window: &GameWindow, scale: Option<f64>) -> GameWindow {
        self.whole = None;
        let notice = match self.views.newest((self.around.clock)()) {
            Shows::Nothing => {
                self.drawn = None;
                return window.clone();
            }
            Shows::View(view) => {
                self.whole = Some(view.clone());
                return self.place_view(view, window, scale);
            }
            Shows::Without((text, tone)) => (text.to_owned(), tone),
            Shows::Says(notice) => notice,
        };
        (self.settling, self.logged) = (None, false);
        self.drawn = Some(Arc::new(without_view(self.kept.as_deref(), window, scale)));
        self.notice = Some(notice);
        window.clone()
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

/// Runs an overlay until the views end, the player shuts it down, or LeafPeek is asked to stop. Meanwhile what is logged is in `<data folder>/logs/overlay.log`,
/// with the logs' default sizes, since the core's log is on the computer that runs the core.
fn show(around: &Around, logs: &Arc<CoreLogs>, mut overlay: Overlay, screen: Screen, views: impl Views) -> Done {
    let (file_kb, files_kept) = SIZES;
    logs.open(&around.data_folder(true)?.join("logs").join("overlay.log"), (file_kb as i64, files_kept as i64), None, &[]);
    let mut drawing = Drawing { around, logs: logs.clone(), screen, views, drawn: None, whole: None, kept: None, notice: None, settling: None, logged: false };
    drawing.write(Level::Info, started_line("LeafPeek's overlay", VERSION, Some(&around.details)));
    around.hear_stops();
    let done = making::to_its_end(logs, || match drawing.views.begin() {
        Ok(()) => overlay.run(&mut drawing).map_err(|error| Ended(files::reason(&error))),
        Err(ended) => {
            overlay.close();
            Err(ended)
        }
    });
    // Else the program at the other end stopped, and nobody reads what is written
    if done.is_ok() && !drawing.views.over((around.clock)()) {
        drawing.screen.leave();
    }
    drawing.write(Level::Info, "LeafPeek's overlay ended");
    drawing.views.end();
    logs.close();
    around.ignore_stops();
    done.map(|()| 0)
}

// ------------------------------------------------------------------------------------------------- from standard input

/// What the thread that reads the views has of them.
#[derive(Default)]
struct Read {
    /// The newest.
    view: Mutex<Option<Arc<Json>>>,
    ended: AtomicBool,
}

/// Views from the other end of a stream of lines.
struct Connected {
    read: Arc<Read>,
    /// Until the first drawing.
    from: Option<Box<dyn BufRead + Send>>,
    logs: Arc<CoreLogs>,
}

impl Read {
    /// Keeps the newest view, until there are no more.
    fn follow(&self, from: Box<dyn BufRead + Send>, logs: &CoreLogs) {
        for line in from.split(b'\n') {
            match line.map_err(|error| files::reason(&error)).and_then(|line| Json::parse_bytes(&line)) {
                Ok(Json::Null) => *locked(&self.view) = None, // nothing is drawn
                Ok(view) => *locked(&self.view) = Some(Arc::new(view)),
                Err(why) => {
                    logs.write(&Record::new(Level::Error, PART, format!("the host's view cannot be read, so the overlay ends: {why}")));
                    break;
                }
            }
        }
        self.ended.store(true, Ordering::SeqCst);
    }
}

impl Views for Connected {
    fn begin(&mut self) -> Result<(), Ended> {
        let Some(from) = self.from.take() else { return Ok(()) };
        let (read, logs) = (self.read.clone(), self.logs.clone());
        let started = std::thread::Builder::new().name("leafpeek views".to_owned()).spawn(move || read.follow(from, &logs));
        started.map(drop).map_err(|error| Ended(files::reason(&error)))
    }

    fn newest(&mut self, _: f64) -> Shows {
        locked(&self.read.view).clone().map_or(Shows::Nothing, Shows::View)
    }

    fn over(&mut self, _: f64) -> bool {
        self.read.ended.load(Ordering::SeqCst)
    }

    fn end(&mut self) {}
}

fn connected(around: &Around) -> Done {
    let logs = making::logs(around);
    let platform = (around.platform)().map_err(Ended)?;
    let overlay = over_the_game(&platform, true)?;
    let out = around.out.clone();
    let opens = Elsewhere { targets: Targets::Remote, desktop: making::desktop(around, &logs) };
    let send = Box::new(move |message: Json| out.line(message.written()));
    let screen = Screen::new(screen_around(around, &logs, send, Box::new(opens)), settings(around)?);
    let views = Connected { read: Arc::default(), from: Some((around.input)()), logs: logs.clone() };
    show(around, &logs, overlay, screen, views)
}

// ------------------------------------------------------------------------------------------------- from a page in the browser

/// The small file that leads the browser on to the address with the one-time code. An address that is handed to the system can appear in a log and in the list
/// of running programs; this file's own address holds no code, and only the player can read the file.
struct JoinFile {
    files: Arc<dyn Files>,
    file: PathBuf,
    /// One may be left from an overlay that was stopped by force.
    there: bool,
}

impl JoinFile {
    fn new(files: Arc<dyn Files>, folder: &Path) -> Self {
        Self { files, file: folder.join("overlay-join.html"), there: true }
    }

    /// Gives the file's own address.
    fn write(&mut self, address: &str) -> std::io::Result<String> {
        let there = Json::from(address).written().replace('<', "\\u003c"); // so that nothing in it can end the script
        let page = format!(
            "<!doctype html>\n<meta charset=\"utf-8\">\n<meta name=\"referrer\" content=\"no-referrer\">\n<title>LeafPeek</title>\n\
             <script>location.replace({there})</script>\n"
        );
        write_private(&*self.files, &self.file, page.as_bytes())?;
        self.there = true;
        Ok(address_of(&std::path::absolute(&self.file)?))
    }

    /// Deletes it, and what an overlay that was stopped while writing left. Called again until it works: on Windows a program that reads the file keeps it for
    /// a moment.
    fn drop(&mut self) {
        if !self.there {
            return;
        }
        let left = |path: &PathBuf| {
            let name = path.file_name().unwrap_or_default().to_string_lossy();
            name.strip_prefix(".overlay-join.html.").is_some_and(|rest| rest.ends_with(".tmp"))
        };
        let beside = self.file.parent().and_then(|folder| self.files.list(folder).ok()).unwrap_or_default();
        let gone = |path: &Path| self.files.remove(path).map_or_else(|error| files::meant(&error) == ErrorKind::NotFound, |()| true);
        self.there = !(gone(&self.file) && beside.iter().filter(|path| left(path)).all(|path| gone(path)));
    }
}

/// A file's address for a browser. Follows Python's `Path.as_uri`.
fn address_of(file: &Path) -> String {
    let path = file.to_string_lossy().replace('\\', if cfg!(windows) { "/" } else { "\\" });
    let (drive, rest) = if cfg!(windows) { path.split_at_checked(2).unwrap_or(("", &path)) } else { ("", path.as_str()) };
    let mut address = if drive.is_empty() { "file://".to_owned() } else { format!("file:///{drive}") };
    for byte in rest.bytes() {
        if byte.is_ascii_alphanumeric() || b"_.-~/".contains(&byte) {
            address.push(byte.into());
        } else {
            address += &format!("%{byte:02X}");
        }
    }
    address
}

/// What the overlay shows of its page, in one value.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum State {
    /// A one-time code waits, and no page shows anything.
    Code,
    /// The overlay has a key, and no page has come since it was started.
    Waiting,
    /// A page is there and shares no game, or has shown nothing yet.
    Nothing,
    /// Drawings.
    Views,
    /// After a view the connection ended, or nothing came for 5 seconds.
    Gone,
    /// The page has another number of the connection.
    OverlayTooOld,
    PageTooOld,
    /// The page's key could not be saved.
    NotSaved,
    /// The link cannot be reached any more: the page that is there still draws, and without its drawings the notice says so from then on.
    Deaf,
}

/// What the link's threads told.
struct Heard {
    state: State,
    /// The newest view of the page that is there, and when that page last said that it holds.
    view: Option<Arc<Json>>,
    last: f64,
    /// No connection can come any more.
    deaf: bool,
}

impl Heard {
    fn hear(&mut self, told: Told, now: f64) {
        match told {
            Told::Joined | Told::Nothing => (self.state, self.view) = (State::Nothing, None), // only a new view draws again
            Told::View(view) => (self.state, self.view, self.last) = (State::Views, Some(Arc::new(view)), now),
            Told::Same if self.view.is_some() => (self.state, self.last) = (State::Views, now),
            Told::Same => {}
            Told::Gone => {
                // A page that shared nothing may be closed: the tab in which the player joined, for example
                if self.state == State::Views {
                    self.state = State::Gone;
                }
                self.view = None;
            }
            Told::OverlayTooOld => self.state = State::OverlayTooOld,
            Told::PageTooOld => self.state = State::PageTooOld,
            Told::NotSaved => self.state = State::NotSaved,
            Told::Deaf => self.deaf = true,
        }
    }

    /// The state now, with the view to draw when there is one.
    fn now(&self, now: f64, code_waits: bool) -> (State, Option<Arc<Json>>) {
        if self.state == State::Views && now - self.last <= SILENT {
            return (State::Views, self.view.clone());
        }
        let state = match self.state {
            _ if self.deaf => State::Deaf,
            State::Waiting | State::Nothing if code_waits => State::Code,
            State::Views => State::Gone,
            state => state,
        };
        (state, None)
    }
}

/// Views from a page in the player's browser on this computer.
struct FromPage {
    link: Rc<RefCell<PageLink>>,
    code: Option<Arc<Code>>,
    heard: Arc<Mutex<Heard>>,
    join: JoinFile,
    /// The browser could not be opened.
    unopened: Arc<AtomicBool>,
    desktop: Desktop,
    /// The page's address without `https://`.
    site: String,
    out: crate::around::Print,
    logs: Arc<CoreLogs>,
    clock: Clock,
}

impl FromPage {
    fn code_waits(&self, now: f64) -> bool {
        self.code.as_ref().is_some_and(|code| !code.over(now))
    }

    fn says(&self, state: State) -> Shows {
        Shows::Without(match state {
            State::Code if self.unopened.load(Ordering::SeqCst) => ("Your browser could not be opened. Open the address that stands where you started the overlay.", Tone::Warning),
            State::Code => ("Finish in your browser: press Connect the overlay.", Tone::Info),
            State::Waiting => return Shows::Says((format!("{} If the page does not know this overlay, start it with --join.", self.share()), Tone::Info)),
            State::Nothing | State::Views => return Shows::Says((self.share(), Tone::Info)),
            State::Gone => ("The page in your browser says nothing. Is its tab still open?", Tone::Warning),
            State::OverlayTooOld => ("This overlay is too old for the site. The page in your browser, under Overlay, says how to update it.", Tone::Warning),
            State::PageTooOld => ("This overlay is newer than the site. Load the page again.", Tone::Warning),
            State::NotSaved => ("The overlay could not save the page's key, so they are not joined. Its log says why.", Tone::Bad),
            State::Deaf => ("This overlay cannot be reached any more. Close it and start it again.", Tone::Bad),
        })
    }

    fn share(&self) -> String {
        format!("Share the game on {} to start.", self.site)
    }

    /// Brings the code to the page. It is printed here and logged nowhere.
    fn open_browser(&mut self, address: &str) {
        self.out.line(format!(
            "Your browser opens {}: press Connect the overlay there. If you play in another browser, open this address in it. It works once, and for {:.0} \
             minutes. Ctrl+C stops the overlay.\n{address}",
            self.site,
            CODE_LASTS / 60.0
        ));
        match self.join.write(address) {
            Ok(leads_on) => {
                let unopened = self.unopened.clone(); // why is in the log already
                self.desktop.open(&Target::new(Place::Web, leads_on), &(Arc::new(move |_: &str| unopened.store(true, Ordering::SeqCst)) as system::desktop::Tell));
            }
            Err(error) => {
                let why = files::reason(&error);
                self.logs.write(&Record::new(Level::Warning, PART, format!("the file that opens the browser could not be written: {why}")));
                self.unopened.store(true, Ordering::SeqCst);
            }
        }
    }
}

impl Views for FromPage {
    fn begin(&mut self) -> Result<(), Ended> {
        self.join.drop();
        match self.code.clone() {
            None => self.out.line(format!("{} If the page does not know this overlay, start it with --join. Ctrl+C stops it.", self.share())),
            Some(code) => {
                let address = code.address(self.link.borrow().address());
                self.open_browser(&address);
            }
        }
        let (heard, clock) = (self.heard.clone(), self.clock.clone());
        let started = self.link.borrow_mut().start(Box::new(move |told| locked(&heard).hear(told, clock())));
        started.map_err(|error| Ended(files::reason(&error)))
    }

    fn newest(&mut self, now: f64) -> Shows {
        let (state, view) = locked(&self.heard).now(now, self.code_waits(now));
        view.map_or_else(|| self.says(state), Shows::View)
    }

    /// Never: the player ends it. Meanwhile the file with the code goes as soon as the code is used or too old.
    fn over(&mut self, now: f64) -> bool {
        if !self.code_waits(now) {
            self.join.drop();
        }
        false
    }

    fn end(&mut self) {
        self.join.drop();
        self.link.borrow_mut().close();
    }
}

fn from_page(page: &str, join: bool, port: u16, around: &Around) -> Done {
    let address = page_address(page).ok_or(Ended(NOT_A_PAGE.to_owned()))?;
    let logs = making::logs(around);
    let keys = Keys::new(around.shelf.files.clone(), &around.leafpeek, logs.clone());
    let clock = around.clock.clone(); // one clock for all who ask how old the code is
    let code = (join || keys.get(&address).is_none()).then(|| Code::new(clock()).map(Arc::new)).transpose().map_err(|error| Ended(files::reason(&error)))?;
    let given = Link { address: address.clone(), keys, port, code: code.clone(), clock: clock.clone(), limits: LIMITS, log: logs.clone() };
    let link = PageLink::new(&*around.ports, given).map_err(|error| {
        Ended(match files::meant(&error) {
            // The second is what Windows says of a port that another program took for itself
            ErrorKind::AddrInUse | ErrorKind::PermissionDenied => format!("Port {port} is taken: LeafPeek's overlay already runs, or another program uses it."),
            _ => format!("Port {port} cannot be used: {}.", files::reason(&error)),
        })
    })?;
    let link = Rc::new(RefCell::new(link));
    let platform = (around.platform)().map_err(Ended)?;
    let overlay = over_the_game(&platform, false)?;
    let desktop = making::desktop(around, &logs);
    let (sends, opens) = (link.clone(), Elsewhere { targets: Targets::Page, desktop: desktop.clone() });
    let send = Box::new(move |message: Json| sends.borrow().send(&message));
    let screen = Screen::new(screen_around(around, &logs, send, Box::new(opens)), settings(around)?);
    let views = FromPage {
        link,
        code,
        heard: Arc::new(Mutex::new(Heard { state: State::Waiting, view: None, last: 0.0, deaf: false })),
        join: JoinFile::new(around.shelf.files.clone(), &around.leafpeek),
        unopened: Arc::default(),
        desktop,
        site: address.split_once("://").map_or("", |(_, site)| site).to_owned(),
        out: around.out.clone(),
        logs: logs.clone(),
        clock,
    };
    show(around, &logs, overlay, screen, views)
}

pub fn run(given: &Given, around: &Around) -> Done {
    if let Some(page) = given.text("page") {
        page_address(page).ok_or(Ended(NOT_A_PAGE.to_owned()))?; // before the port is looked at
        let port = ports::checked(given.whole("port").unwrap_or(PORT.into()), "leafpeek overlay cannot listen for the page", PORT).map_err(Ended)?;
        return from_page(page, given.is("join"), port, around);
    }
    if given.is("join") {
        return Err(Ended("leafpeek overlay: --join needs --page and the page's address.".to_owned()));
    }
    connected(around)
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;
    use files::Memory;

    struct Nobody;

    impl host::given::CoreLog for Nobody {
        fn take(&self, _: host::given::Line) {}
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

    /// What the dock's handle says when a screen draws these views one after the other.
    fn handle_says(views: &[&Json]) -> Option<String> {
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
        let mut screen = Screen::new(around, OverlaySettings::unkept());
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

    fn heard() -> Heard {
        Heard { state: State::Waiting, view: None, last: 0.0, deaf: false }
    }

    #[test]
    fn what_is_shown_follows_from_what_the_page_said() {
        let mut one = heard();
        assert_eq!(one.now(0.0, false).0, State::Waiting);
        assert_eq!(one.now(0.0, true).0, State::Code);
        one.hear(Told::Joined, 1.0);
        assert_eq!(one.now(1.0, false).0, State::Nothing);
        one.hear(Told::Same, 1.0); // says no more than that the page is there
        assert_eq!(one.now(1.0, false).0, State::Nothing);
        one.hear(Told::View(Json::Null), 2.0);
        assert!(matches!(one.now(7.0, true), (State::Views, Some(_))));
        assert_eq!(one.now(7.1, true), (State::Gone, None));
        one.hear(Told::Same, 8.0);
        assert_eq!(one.now(8.0, false).0, State::Views);
        one.hear(Told::Deaf, 8.0);
        assert_eq!(one.now(13.0, false).0, State::Views);
        assert_eq!(one.now(13.1, false).0, State::Deaf);
        let mut one = heard();
        one.hear(Told::Gone, 1.0); // it had shared nothing
        assert_eq!(one.now(1.0, false).0, State::Waiting);
        one.hear(Told::View(Json::Null), 1.0);
        one.hear(Told::Gone, 1.0);
        assert_eq!(one.now(1.0, true), (State::Gone, None));
        for (told, state) in [(Told::OverlayTooOld, State::OverlayTooOld), (Told::PageTooOld, State::PageTooOld), (Told::NotSaved, State::NotSaved)] {
            one.hear(told, 1.0);
            assert_eq!(one.now(1.0, true).0, state);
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

    #[test]
    fn the_file_with_the_code_leads_on_and_goes() {
        let files: Arc<dyn Files> = Arc::new(Memory::new(|| 0.0));
        let folder = Path::new("/a folder/é");
        files.make_folders(folder).unwrap();
        files.write(&folder.join(".overlay-join.html.12.tmp"), b"left").unwrap();
        files.write(&folder.join("overlay-page.json"), b"{}").unwrap();
        let mut join = JoinFile::new(files.clone(), folder);
        join.drop();
        assert_eq!(files.list(folder).unwrap(), [folder.join("overlay-page.json")]);
        let address = join.write("https://example.org/#/overlay/a</script>").unwrap();
        if cfg!(unix) {
            assert_eq!(address, "file:///a%20folder/%C3%A9/overlay-join.html");
        }
        let page = String::from_utf8(files.read(&folder.join("overlay-join.html")).unwrap()).unwrap();
        assert!(page.ends_with("<script>location.replace(\"https://example.org/#/overlay/a\\u003c/script>\")</script>\n"), "{page}");
        join.drop();
        assert!(!files.exists(&folder.join("overlay-join.html")));
    }
}
