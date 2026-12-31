//! The page in the player's browser: what it said last, what the overlay says of it, and a run of the overlay from its start to its end.

use std::cell::RefCell;
use std::io::ErrorKind;
use std::rc::Rc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use around::given::Clock;
use around::locked;
use around::log::{CoreLogs, Logs, Places, Prints};
use link::page_link::{CODE_LASTS, Code, Given as Link, Keys, LIMITS, PageLink, Told, random, written};
use look::Tone;
use overlay::Overlay;
use overlay::settings::OverlaySettings;
use screen::Screen;
use telling::logs::{Level, Record, SIZES, started_line};
use types::Json;
use types::broke::caught;

use crate::drawing::{Drawing, Shows};
use crate::join::JoinFile;
use crate::names::{NAMELESS, Named};
use crate::opens::Browser;
use crate::start::{Around, Ended, Print, VERSION};

/// Seconds after a page's last word until its drawings go.
const SILENT: f64 = 5.0;
pub const PART: &str = "tools.overlay";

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
pub struct FromPage {
    link: Rc<RefCell<PageLink>>,
    code: Option<Arc<Code>>,
    heard: Arc<Mutex<Heard>>,
    join: JoinFile,
    browser: Browser,
    /// The browser could not be opened.
    unopened: Arc<AtomicBool>,
    /// The page's address without `https://`.
    site: String,
    out: Print,
    logs: Arc<CoreLogs>,
    clock: Clock,
}

impl FromPage {
    fn code_waits(&self, now: f64) -> bool {
        self.code.as_ref().is_some_and(|code| !code.over(now))
    }

    fn says(&self, state: State) -> (String, Tone) {
        let (text, tone) = match state {
            State::Code if self.unopened.load(Ordering::SeqCst) => ("Your browser could not be opened. Open the address that stands where you started the overlay.", Tone::Warning),
            State::Code => ("Finish in your browser: press Connect the overlay.", Tone::Info),
            State::Waiting => return (format!("{} If the page does not know this overlay, start it with --join.", self.share()), Tone::Info),
            State::Nothing | State::Views => return (self.share(), Tone::Info),
            State::Gone => ("The page in your browser says nothing. Is its tab still open?", Tone::Warning),
            State::OverlayTooOld => ("This overlay is too old for the site. The page in your browser, under Overlay, says how to update it.", Tone::Warning),
            State::PageTooOld => ("This overlay is newer than the site. Load the page again.", Tone::Warning),
            State::NotSaved => ("The overlay could not save the page's key, so they are not joined. Its log says why.", Tone::Bad),
            State::Deaf => ("This overlay cannot be reached any more. Close it and start it again.", Tone::Bad),
        };
        (text.to_owned(), tone)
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
            Ok(()) => {
                let unopened = self.unopened.clone(); // why is in the log already
                self.browser.join(Arc::new(move |_| unopened.store(true, Ordering::SeqCst)));
            }
            Err(error) => {
                let why = files::reason(&error);
                self.logs.write(&Record::new(Level::Warning, PART, format!("the file that opens the browser could not be written: {why}")));
                self.unopened.store(true, Ordering::SeqCst);
            }
        }
    }

    /// Before the first drawing.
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

    /// What is to be drawn now.
    pub fn newest(&self, now: f64) -> Shows {
        let (state, view) = locked(&self.heard).now(now, self.code_waits(now));
        view.map_or_else(|| Shows::Says(self.says(state)), Shows::View)
    }

    /// Before each drawing: the file with the code goes as soon as the code is used or too old.
    pub fn tidy(&mut self, now: f64) {
        if !self.code_waits(now) {
            self.join.drop();
        }
    }

    /// After the last drawing, when the screen has said its last word.
    fn end(&mut self) {
        self.join.drop(); // once is enough (`JoinFile::drop`)
        self.link.borrow_mut().close();
    }
}

/// The overlay's log: it exists before its file is opened, since what comes first already has things to say.
fn logs(around: &Around) -> Arc<CoreLogs> {
    let places = Places {
        files: around.files.clone(),
        now: around.now.clone(),
        clock: around.clock.clone(),
        home: Some(around.home.clone()),
        version: VERSION.to_owned(),
        system: around.details.clone(),
        hiding: None,
    };
    let errors = around.errors.clone();
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(move |line| errors.line(line))));
    let (breaks, errors) = (Arc::downgrade(&logs), around.errors.clone());
    around.say_breaks(move |place| match breaks.upgrade() {
        Some(logs) => logs.broke(place),
        None => errors.line(Record::broke(place, None).text),
    });
    logs
}

/// What the player chose about the overlay, from `overlay.json` in the LeafPeek folder.
fn settings(around: &Around) -> Result<OverlaySettings, Ended> {
    let mark = random().map_err(|error| Ended(files::reason(&error)))?; // so that two overlays on one folder never write the same file
    Ok(OverlaySettings::read(around.files.clone(), &around.folder.join("overlay.json"), python::start(&written(&mark), 8)))
}

/// Draws what this page reads, until the player shuts the overlay down or asks it to stop. `page`: as `page_address` gives it.
pub fn run(page: &str, join: bool, port: u16, around: &Around) -> Result<(), Ended> {
    let logs = logs(around);
    let keys = Keys::new(around.files.clone(), &around.folder, logs.clone());
    let clock = around.clock.clone(); // one clock for all who ask how old the code is
    let code = (join || keys.get(page).is_none()).then(|| Code::new(clock()).map(Arc::new)).transpose().map_err(|error| Ended(files::reason(&error)))?;
    let given = Link { address: page.to_owned(), keys, port, code: code.clone(), clock: clock.clone(), limits: LIMITS, log: logs.clone() };
    let link = PageLink::new(&*around.ports, given).map_err(|error| {
        Ended(match files::meant(&error) {
            // The second is what Windows says of a port that another program took for itself
            ErrorKind::AddrInUse | ErrorKind::PermissionDenied => format!("Port {port} is taken: LeafPeek's overlay already runs, or another program uses it."),
            _ => format!("Port {port} cannot be used: {}.", files::reason(&error)),
        })
    })?;
    let link = Rc::new(RefCell::new(link));
    let (finder, canvas) = (around.on_the_game)().map_err(Ended)?;
    let (out, log) = (around.out.clone(), logs.clone());
    let says = move || {
        out.line(NAMELESS);
        log.write(&Record::new(Level::Info, PART, NAMELESS)); // no warning, which would be printed once more
    };
    let named = Named { finder, nameless: around.nameless.clone(), says, said: AtomicBool::new(false) };
    let mut overlay = Overlay::new(Arc::new(named), canvas, false);
    let browser = Browser::new(around.open_address.clone(), &around.folder, logs.clone()).map_err(|error| Ended(files::reason(&error)))?;
    let (sends, now, ahead) = (link.clone(), around.now.clone(), around.ahead.clone());
    let screen = screen::Around {
        send: Box::new(move |message: Json| sends.borrow().send(&message)),
        capture: None,
        opens: Box::new(browser.clone()),
        pixels: None,
        log: logs.clone(),
        clock: clock.clone(),
        time: Arc::new(move || now().seconds),
        ahead: Box::new(move |time| ahead(time)),
    };
    let screen = Screen::new(screen, settings(around)?);
    let from = FromPage {
        link,
        code,
        heard: Arc::new(Mutex::new(Heard { state: State::Waiting, view: None, last: 0.0, deaf: false })),
        join: JoinFile::new(around.files.clone(), browser.file()),
        browser,
        unopened: Arc::default(),
        site: page.split_once("://").map_or("", |(_, site)| site).to_owned(),
        out: around.out.clone(),
        logs: logs.clone(),
        clock,
    };
    // In the LeafPeek folder, whatever the setting `data_folder` of the core says, which the overlay does not read
    let (file_kb, files_kept) = SIZES;
    logs.open(&around.folder.join("logs").join("overlay.log"), (file_kb as i64, files_kept as i64), None, &[]);
    let mut drawing = Drawing::new(around, logs.clone(), screen, from);
    drawing.write(Level::Info, started_line("LeafPeek's overlay", VERSION, Some(&around.details)));
    around.hear_stops();
    let done = to_its_end(&logs, || match drawing.page.begin() {
        Ok(()) => overlay.run(&mut drawing).map_err(|error| Ended(files::reason(&error))),
        Err(ended) => {
            overlay.close();
            Err(ended)
        }
    });
    if done.is_ok() {
        drawing.screen.leave();
    }
    drawing.write(Level::Info, "LeafPeek's overlay ended");
    drawing.page.end();
    logs.close();
    around.ignore_stops();
    done
}

/// Runs the overlay's own loop. When LeafPeek itself breaks off in it, the log says so, and what is done after the loop is still done.
fn to_its_end(logs: &CoreLogs, work: impl FnOnce() -> Result<(), Ended>) -> Result<(), Ended> {
    caught(work).unwrap_or_else(|why| {
        let text = format!("the overlay's own loop ended, since {why}; it shuts down");
        logs.write(&Record { printed: true, ..Record::new(Level::Critical, PART, text) });
        Err(Ended("LeafPeek's overlay had a fault, so it has shut down. Start it again. Its log says where the fault is.".to_owned()))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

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
}
