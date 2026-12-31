//! What the buttons of the overlay's settings window open, and **the only place of this program that opens anything**.
//!
//! Windows opens a file or starts a program just as readily as a page, if the text that it is handed names one, and `open` of a Mac opens files too. So what is handed over is
//! one of two addresses that this program made itself: its own file that joins the page, and LeafPeek's issues page. Nothing that comes from the page or from a view
//! gets there: whatever is asked for is only compared with the two.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use around::given::{Level, Log, say};
use python::json::repr_text;
use screen::{Answer, ISSUES, Opens, Tells};
use system::Place;
use system::place::Target;

/// Hands an address to the system, and says why that failed. It can take 10 seconds, so it is called on a thread of its own.
pub type OpenAddress = Arc<dyn Fn(&str) -> io::Result<()> + Send + Sync>;

/// The file that joins the page, in the LeafPeek folder.
const JOIN: &str = "overlay-join.html";
const PART: &str = "desktop";

const SETTINGS: &str = "The settings are on LeafPeek's page in your browser, under Settings.";
const LOG: &str = "LeafPeek's log is on its page in your browser: Save the log.";
/// Said only if asked: without pictures the window has no button for it.
const NO_CAPTURES: &str = "LeafPeek's page in your browser keeps no captures.";
/// The same without an address. The page is named and not opened: that would make a second tab, in which no game is shared and so no setting shows.
const NO_PAGE: &str = "LeafPeek's web page is not on this computer.";
const REFUSED: &str = "The overlay opens nothing but its own two addresses.";

/// Opens the two addresses in the player's browser.
#[derive(Clone)]
pub struct Browser {
    open: OpenAddress,
    file: PathBuf,
    /// The address of `file`.
    join: String,
    log: Log,
}

impl Browser {
    /// `folder`: the LeafPeek folder. The error: the system does not say in which folder the program runs, which a folder that is no whole path needs.
    pub fn new(open: OpenAddress, folder: &Path, log: Log) -> io::Result<Self> {
        let file = std::path::absolute(folder.join(JOIN))?;
        Ok(Self { open, join: address_of(&file), file, log })
    }

    /// The file that joins the page, which `join` opens.
    pub fn file(&self) -> &Path {
        &self.file
    }

    /// Opens the file that joins the page. `told` hears why it could not be opened, on another thread.
    pub fn join(&self, told: Tells) {
        self.open(&self.join, told);
    }

    /// Opens the address, if it is one of the two, and comes back at once.
    fn open(&self, address: &str, told: Tells) {
        self.open_on(address, told, |opens| std::thread::Builder::new().name("leafpeek opening".to_owned()).spawn(opens).map(|_| ()));
    }

    /// The same. `starts` runs what it is given on a thread of its own, or says why there is none.
    fn open_on(&self, address: &str, told: Tells, starts: impl FnOnce(Box<dyn FnOnce() + Send>) -> io::Result<()>) {
        let Some(own) = [ISSUES, &self.join].into_iter().find(|own| *own == address) else {
            say(&self.log, Level::Error, PART, "something else than the overlay's two addresses was to be opened, and was not");
            return told(REFUSED.to_owned());
        };
        let (open, own, log) = (self.open.clone(), own.to_owned(), self.log.clone());
        let failed = move |error: &io::Error| {
            let why = format!("Your browser could not be opened: {}", files::reason(error));
            say(&log, Level::Warning, PART, why.as_str());
            told(why);
        };
        let fails = failed.clone();
        if let Err(error) = starts(Box::new(move || _ = open(&own).inspect_err(fails))) {
            failed(&error);
        }
    }
}

/// What the button `what` ("configure", "logs", "screenshots", "report" or "page") opens or says. The error is a mistake of the caller: there is no such button.
pub fn answer(what: &str) -> Result<Answer, String> {
    Ok(match what {
        "report" => Answer::Open(Target::new(Place::Web, ISSUES)),
        "configure" => Answer::Say(SETTINGS),
        "logs" => Answer::Say(LOG),
        "screenshots" => Answer::Say(NO_CAPTURES),
        "page" => Answer::Say(NO_PAGE),
        _ => return Err(format!("there is no button {}", repr_text(what))),
    })
}

/// The buttons of the settings window. The core is in the page, so each plugin's are the same as the core's.
impl Opens for Browser {
    fn local(&self) -> bool {
        false
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, what: &str, _: &str) -> Result<Answer, String> {
        answer(what)
    }

    fn open(&self, target: Target, told: Tells) {
        Self::open(self, if target.place == Place::Web { &target.at } else { "" }, told);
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

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::sync::Mutex;
    use std::sync::mpsc::{Receiver, channel};
    use std::time::Duration;

    use around::given::{CoreLog, Line};

    use super::*;

    const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test
    const FOLDER: &str = if cfg!(windows) { r"C:\a folder\é" } else { "/a folder/é" };

    #[derive(Default)]
    struct Kept(Mutex<Vec<String>>);

    impl CoreLog for Kept {
        fn take(&self, line: Line) {
            self.0.lock().unwrap().push(line.text);
        }
    }

    /// A browser that opens nothing. What the system was handed comes out of the first channel, and what the player is told of the second.
    struct Tried {
        browser: Browser,
        handed: Receiver<String>,
        told: Receiver<String>,
        tells: Tells,
        log: Arc<Kept>,
    }

    fn tried(works: bool) -> Tried {
        let ((hands, handed), (tell, told)) = (channel(), channel());
        let log = Arc::new(Kept::default());
        let open = move |address: &str| {
            hands.send(address.to_owned()).unwrap();
            if works { Ok(()) } else { Err(io::Error::other("no program is set for it")) }
        };
        let browser = Browser::new(Arc::new(open), Path::new(FOLDER), log.clone()).unwrap();
        Tried { browser, handed, told, tells: Arc::new(move |why| _ = tell.send(why)), log }
    }

    /// Everything that a page could have named, and what stands near the two addresses.
    #[test]
    fn nothing_but_the_two_addresses_is_handed_to_the_system() {
        let Tried { browser, handed, told, tells, log } = tried(true);
        let file = browser.file().to_string_lossy().into_owned();
        let [longer, shorter, other] = [format!("{ISSUES}/1"), ISSUES.trim_end_matches('s').to_owned(), browser.join.replace("join", "page")];
        let others = [
            "",
            "https://example.org",
            "http://127.0.0.1:8773/",
            "https://github.com/brocef/LeafPeek",
            "/usr/bin/true",
            "/System/Applications/Calculator.app",
            r"C:\Windows\System32\calc.exe",
            "calc.exe",
            "/a folder/é",
            "file:///a%20folder",
            "file:///System/Applications/Calculator.app",
            "-a",
            "javascript:alert(1)",
            FOLDER,
            &file,
            &longer,
            &shorter,
            &other,
        ];
        for address in others {
            Opens::open(&browser, Target::new(Place::Web, address), tells.clone());
            assert_eq!(told.try_recv().as_deref(), Ok(REFUSED), "{address:?}"); // it is said before `open` comes back
        }
        // Either of the two is an address, and never a file, a folder or something to edit
        for place in [Place::Show, Place::Folder, Place::Edit] {
            for address in [ISSUES, &browser.join] {
                Opens::open(&browser, Target::new(place, address), tells.clone());
                assert_eq!(told.try_recv().as_deref(), Ok(REFUSED), "{place:?}");
            }
        }
        assert_eq!(log.0.lock().unwrap().len(), others.len() + 6);
        drop(browser);
        assert_eq!(handed.iter().count(), 0, "the system was handed something else"); // the channel is closed: no thread holds the browser's `open` any more
    }

    #[test]
    fn the_file_that_joins_and_the_issues_page_are_opened() {
        let Tried { browser, handed, told, tells, log } = tried(true);
        browser.join(tells.clone());
        let join = handed.recv_timeout(LONG).unwrap();
        assert_eq!(join, if cfg!(windows) { "file:///C:/a%20folder/%C3%A9/overlay-join.html" } else { "file:///a%20folder/%C3%A9/overlay-join.html" });
        let Ok(Answer::Open(issues)) = browser.of("report", "tracker") else { unreachable!() };
        Opens::open(&browser, issues, tells);
        assert_eq!(handed.recv_timeout(LONG).as_deref(), Ok("https://github.com/brocef/LeafPeek/issues"));
        assert!(told.recv().is_err() && log.0.lock().unwrap().is_empty(), "nothing is said of what worked");
    }

    #[test]
    fn why_the_browser_could_not_be_opened_is_told_and_logged() {
        let Tried { browser, told, tells, log, handed: _handed } = tried(false);
        browser.join(tells);
        let why = "Your browser could not be opened: no program is set for it";
        assert_eq!(told.recv_timeout(LONG).as_deref(), Ok(why));
        assert_eq!(*log.0.lock().unwrap(), [why]);
    }

    #[test]
    fn a_thread_that_cannot_be_started_is_told_and_logged_too() {
        let Tried { browser, handed, told, tells, log } = tried(true);
        browser.open_on(ISSUES, tells, |_| Err(io::Error::other("no more threads")));
        let why = "Your browser could not be opened: no more threads";
        assert_eq!(told.try_recv().as_deref(), Ok(why));
        assert_eq!(*log.0.lock().unwrap(), [why]);
        assert!(handed.try_recv().is_err());
    }

    #[test]
    fn each_button_says_where_the_thing_is_on_the_page() {
        for (what, says) in [("configure", SETTINGS), ("logs", LOG), ("screenshots", NO_CAPTURES), ("page", NO_PAGE)] {
            assert_eq!(answer(what), Ok(Answer::Say(says)));
        }
        assert!(answer("delete").is_err());
        let Tried { browser, .. } = tried(true);
        assert!(!browser.local() && !browser.page());
    }
}
