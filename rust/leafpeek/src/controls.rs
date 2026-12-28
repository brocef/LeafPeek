//! LeafPeek's own controls on its page: open its files, and shut it down. What they allow is in `overlay::own_controls`; here they get the host, the clock and
//! the program that opens a file. Follows `leafpeek/host/own_controls.py`.

use std::path::Path;
use std::sync::{Arc, Mutex, Weak};

use frames::clips::Clips;
use frames::keeping::PAGE_CAPTURE_NOTE;
use host::core::{Host, locked};
use host::joining::CoreLogs;
use host::targets::{Answer, Targets};
use overlay::own_controls::{Around as Now, Captured, Opened, OwnControls};
use server::web_page::{self, Refused};
use system::desktop::Desktop;
use telling::logs::{Level, Record, shown};
use types::Json;

use crate::around::Around;
use crate::making;
use crate::program::VERSION;

const PART: &str = "host.own_controls";

pub struct Controls {
    noted: Mutex<OwnControls>,
    host: Arc<Host>,
    /// The page's address.
    page: String,
    home: std::path::PathBuf,
    clock: host::given::Clock,
    logs: Arc<CoreLogs>,
    desktop: Desktop,
    shelf: host::held::Shelf,
    /// Where the pictures are at hand, so that one can be saved.
    clips: Option<Arc<Clips>>,
    own: Weak<Self>,
}

impl Controls {
    /// `started_with`: the command that the page names when it says how LeafPeek is started again.
    pub fn new(started_with: &str, page: String, host: &Arc<Host>, clips: Option<Arc<Clips>>, logs: &Arc<CoreLogs>, around: &Around) -> Arc<Self> {
        let mut noted = OwnControls::new(started_with, VERSION);
        noted.attach();
        let desktop = making::desktop(around, logs);
        Arc::new_cyclic(|own| Self {
            noted: Mutex::new(noted),
            host: host.clone(),
            page,
            home: around.home.clone(),
            clock: around.clock.clone(),
            logs: logs.clone(),
            desktop,
            shelf: around.shelf.clone(),
            clips,
            own: own.clone(),
        })
    }

    /// What the last capture did, the overlay's own included.
    fn captured(&self) -> Option<Captured> {
        self.clips.as_ref().map(|clips| clips.captured()).map(|(text, asked)| Captured { text, asked })
    }

    fn with<T>(&self, work: impl FnOnce(&mut OwnControls, &Now) -> T) -> T {
        let has_settings = |owner: &str| self.host.settings_file(owner).is_some();
        let captured = self.captured();
        let now = Now { now: (self.clock)(), captured: captured.as_ref(), has_settings: &has_settings };
        work(&mut locked(&self.noted), &now)
    }

    /// Whether LeafPeek is ending, whoever asked for it.
    pub fn stopping(&self) -> bool {
        locked(&self.noted).stopping()
    }

    /// The program is ending: from now on nothing is taken. Called before the host stops, which still handles every message taken until then.
    pub fn stop(&self) {
        locked(&self.noted).stop();
    }

    /// Does what was asked since the last step.
    pub fn step(&self) {
        let to_do = locked(&self.noted).step((self.clock)());
        if let Some(clips) = self.clips.as_ref().filter(|_| to_do.capture) {
            clips.capture(PAGE_CAPTURE_NOTE);
            self.with(|noted, now| noted.captured(false, now.captured));
        }
        for (what, owner) in to_do.open {
            self.open(what, &owner);
        }
    }

    fn open(&self, what: Opened, owner: &str) {
        let shown = |path: &Path| shown(path, Some(&self.home));
        let targets = Targets::Local { host: &self.host, page: &self.page, files: &*self.shelf.files, shown: &shown };
        match targets.of(what.word(), owner) {
            Ok(Answer::Say(sentence)) => self.with(|noted, now| noted.tell(sentence, now.now)),
            Ok(Answer::Open(target)) => {
                let own = self.own.clone(); // the answer can come after everything else has ended
                self.desktop.open(
                    &target,
                    &(Arc::new(move |line: &str| {
                        if let Some(own) = own.upgrade() {
                            own.with(|noted, now| noted.warn(Some(line), now.now));
                        }
                    }) as system::desktop::Tell),
                );
            }
            Err(why) => {
                self.logs.write(&Record::new(Level::Error, PART, format!("opening {} of {owner} failed: {why}", what.in_the_log())));
                self.with(|noted, now| noted.warn(None, now.now));
            }
        }
    }
}

impl web_page::Controls for Controls {
    fn view(&self, here: bool) -> Json {
        let captures = shown(&self.host.folder().join("recordings"), Some(&self.home));
        self.with(|noted, now| noted.view(here, &captures, now)).into()
    }

    fn ask(&self, message: Json, here: bool) -> Result<(), Refused> {
        // Under the lock, as Python writes it: the log then has the requests in the order in which they were taken
        self.with(|noted, now| {
            let what = noted.ask(&message, here, now)?;
            self.logs.write(&Record::new(Level::Info, PART, what));
            Ok(())
        })
        .map_err(Refused::Because)
    }

    fn pass_on(&self, host: &dyn web_page::Host, message: Json) -> Result<(), Refused> {
        let noted = locked(&self.noted); // held until the host has the message, so that `stop` comes before or after it
        noted.may_pass_on().map_err(Refused::Because)?;
        host.send(message)
    }
}
