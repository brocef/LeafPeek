//! Fetches the items' icons and keeps them (design section 2, "The one exception: item icons"). Follows `leafpeek/host/item_icons.py`.
//!
//! This is the only part of LeafPeek that asks a web site for something by itself while it runs. It asks one address, `ADDRESS`, for the icon of an item in
//! LeafPeek's own table that a display shows, and keeps the picture in a folder. The icons are the game's artwork, © Nexon.
//!
//! - **Asking is somebody else's:** Rust has no https of its own, so whoever makes `ItemIcons` hands in a `Web`, which says what it must keep to.
//! - **Every download ends in time,** whatever `Web` does: see `within_the_limit`.
//! - **Nothing waits for it.** `want`, `versions`, `png` and `pixels` look only in memory. One thread reads the folder and two download, and no lock is
//!   held meanwhile, so an icon kept earlier shows without waiting for the network.
//! - **What arrives is a stranger's file.** `picture::written_again` checks it, and only the picture it writes itself is kept or given out.
//! - **A failure pauses every download,** for 1 minute at first and 1 hour at most. After a pause one download is tried alone.

mod picture;
#[cfg(test)]
mod tests;

use std::collections::{BTreeSet, HashMap, HashSet, VecDeque};
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::thread;
use std::time::Duration;

use files::{Files, kind};
use host::given::{Level, Log, say};

use crate::sha256::{hex, sha256};
use picture::TOO_LARGE;
pub use picture::{BadPicture, Decoded, MOST, decoded, written_again};

const PART: &str = "host.item_icons";
/// Seconds without anything arriving before a download is given up.
pub const ANSWER: f64 = 5.0;
/// Seconds a whole download may take, from looking up the site's name to the last byte.
pub const WHOLE: f64 = 10.0;
/// Seconds: the pause after a first failure, and the longest.
const PAUSES: (f64, f64) = (60.0, 3600.0);
/// Seconds after which a kept icon is downloaded again.
const RENEWED: f64 = 30.0 * 24.0 * 3600.0;
/// Seconds after which a half-written file is one that a crash left, not one being written.
const UNFINISHED: f64 = 3600.0;
const AT_ONCE: usize = 2;
/// What every request says: nothing of the player, and no version.
pub const HEADERS: [(&str, &str); 2] = [("User-Agent", "LeafPeek"), ("Accept", "image/png")];

/// Where an item's icon is. Design section 2: no other address without the owner's decision.
pub fn address(item: i64) -> String {
    format!("https://osmsdataexplorer.com/data/current/images/items/{item:08}.png")
}

/// What a site answered.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Answer {
    pub status: u16,
    /// The size that the answer says it has.
    pub length: Option<u64>,
    /// The first `MOST` + 1 bytes at most.
    pub data: Vec<u8>,
}

/// Asks a web site over https. Whoever writes one keeps to this:
///
/// - It sends `GET` with `HEADERS` and nothing else that tells of the player or of LeafPeek: no cookies, no language, no other name of the program.
/// - It checks the site's certificate and its name, and uses the system's proxy.
/// - It follows no redirect: the answer is then the redirect's own.
/// - It reads no more than `MOST` + 1 bytes, and none when the answer says that it has more than `MOST`.
/// - It gives up after `ANSWER` seconds in which nothing arrives, and `WHOLE` seconds in all.
/// - The error is in LeafPeek's own words or the name of an error's kind, and holds nothing that the site or a proxy sent: "no answer in time" for one that
///   took too long, "the site's certificate is not accepted: ..." with the system's own words.
pub trait Web: Send + Sync {
    fn get(&self, address: &str) -> Result<Answer, String>;
}

/// The time, and waiting for it.
#[derive(Clone)]
pub struct Time {
    /// Seconds on a clock that never goes back.
    pub now: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Seconds since 1970.
    pub today: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// For tests, whose clock moves only by hand: a wait ends only by a change.
    pub by_hand: bool,
}

/// Why a download gave no icon.
#[derive(Debug, PartialEq, Eq)]
enum Without {
    /// The site has no icon for this item.
    Missing,
    /// What came is no icon, and would be none the next time.
    Bad(BadPicture),
    /// It may work later.
    Failed(String),
}

#[derive(Clone)]
struct Icon {
    png: Arc<[u8]>,
    /// The first 8 hex digits of its SHA-256: a changed picture has another.
    version: String,
}

impl Icon {
    fn of(data: &[u8]) -> Result<Self, BadPicture> {
        let png = written_again(data)?;
        let version = hex(&sha256(&png)).chars().take(8).collect();
        Ok(Self { png: png.into(), version })
    }
}

#[derive(Default)]
struct State {
    icons: HashMap<i64, Icon>,
    /// With the version they are of.
    pixels: HashMap<i64, (String, Arc<Decoded>)>,
    /// IDs to look for in the folder, in the order asked.
    look: VecDeque<i64>,
    /// IDs to download.
    fetch: VecDeque<i64>,
    /// IDs being looked for or downloaded.
    busy: HashSet<i64>,
    /// IDs not asked for again until LeafPeek starts again.
    given_up: HashSet<i64>,
    downloads: usize,
    /// The last pause's length, 0 once a download has worked, and when it ends.
    pause: f64,
    until: f64,
    /// Counts the pauses, to tell a failure that began before the last one.
    failures: u64,
    /// Whether the log last said that downloads fail.
    failing: bool,
    off: bool,
    closed: bool,
    started: bool,
    /// Whether the log has said that the folder cannot be written.
    unwritten: bool,
}

impl State {
    fn knows(&self, item: i64) -> bool {
        self.icons.contains_key(&item) || self.look.contains(&item) || self.fetch.contains(&item) || self.busy.contains(&item) || self.given_up.contains(&item)
    }

    fn on(&self) -> bool {
        !self.off && !self.closed
    }
}

struct Shared {
    folder: PathBuf,
    files: Arc<dyn Files>,
    known: Arc<dyn Fn(i64) -> bool + Send + Sync>,
    web: Arc<dyn Web>,
    time: Time,
    log: Log,
    state: Mutex<State>,
    changed: Condvar,
}

/// The icons of LeafPeek's items, kept in a folder. Every method can be called from any thread, and none waits for the disk or the network. It needs no
/// host, so one can serve several players.
pub struct ItemIcons(Arc<Shared>);

/// What `ItemIcons` is given.
pub struct Given {
    pub folder: PathBuf,
    pub files: Arc<dyn Files>,
    /// Whether an item with this ID is in LeafPeek's table.
    pub known: Arc<dyn Fn(i64) -> bool + Send + Sync>,
    pub web: Arc<dyn Web>,
    pub time: Time,
    pub log: Log,
}

impl ItemIcons {
    pub fn new(given: Given) -> Self {
        let Given { folder, files, known, web, time, log } = given;
        Self(Arc::new(Shared { folder, files, known, web, time, log, state: Mutex::default(), changed: Condvar::new() }))
    }

    /// A display shows these items and has no icon for them.
    pub fn want(&self, items: impl IntoIterator<Item = i64>) {
        let known: Vec<_> = items.into_iter().filter(|&item| (self.0.known)(item)).collect();
        let mut state = self.0.held();
        if !state.on() {
            return;
        }
        for item in known {
            if !state.knows(item) {
                state.look.push_back(item);
            }
        }
        if !state.look.is_empty() && !state.started {
            state.started = true;
            self.0.start("item icons, folder", Shared::run_looking);
            for _ in 0..AT_ONCE {
                self.0.start("item icons, download", Shared::run_fetching);
            }
        }
        self.0.changed.notify_all();
    }

    /// The version of each of these icons that is ready, by ID, for the view's `icons`. None while icons are off.
    pub fn versions(&self, items: impl IntoIterator<Item = i64>) -> Option<Vec<(i64, String)>> {
        let state = self.0.held();
        let ready = items.into_iter().filter_map(|item| Some((item, state.icons.get(&item)?.version.clone())));
        (!state.off).then(|| ready.collect())
    }

    /// The icon's file, or None when this version of it is not here or icons are off.
    pub fn png(&self, item: i64, version: &str) -> Option<Arc<[u8]>> {
        let state = self.0.held();
        state.icons.get(&item).filter(|icon| !state.off && icon.version == version).map(|icon| Arc::clone(&icon.png))
    }

    /// The icon's pixels, or None when it is not here or icons are off.
    pub fn pixels(&self, item: i64) -> Option<Arc<Decoded>> {
        let state = self.0.held();
        let icon = state.icons.get(&item).filter(|_| !state.off)?.clone();
        if let Some((version, pixels)) = state.pixels.get(&item)
            && *version == icon.version
        {
            return Some(Arc::clone(pixels));
        }
        drop(state);
        let found = Arc::new(decoded(&icon.png)?);
        self.0.held().pixels.insert(item, (icon.version, Arc::clone(&found)));
        Some(found)
    }

    /// The setting `item_icons`. Off empties the queues at once; what is kept stays. A pause goes on, so that turning icons off and on asks the site no
    /// sooner.
    pub fn turn(&self, on: bool) {
        let mut state = self.0.held();
        state.off = !on;
        if !on {
            state.look.clear();
            state.fetch.clear();
        }
        self.0.changed.notify_all();
    }

    /// Ends the threads, without waiting for a download still going on: its thread ends with it, or with the program.
    pub fn close(&self) {
        let mut state = self.0.held();
        state.closed = true;
        state.look.clear();
        state.fetch.clear();
        self.0.changed.notify_all();
    }
}

impl Drop for ItemIcons {
    fn drop(&mut self) {
        self.close();
    }
}

impl Shared {
    fn held(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Until something changes, or for `seconds` at most.
    fn wait<'a>(&self, state: MutexGuard<'a, State>, seconds: Option<f64>) -> MutexGuard<'a, State> {
        match seconds.filter(|_| !self.time.by_hand) {
            Some(seconds) => self.changed.wait_timeout(state, Duration::from_secs_f64(seconds)).map_or_else(|broken| broken.into_inner().0, |(state, _)| state),
            None => self.changed.wait(state).unwrap_or_else(PoisonError::into_inner),
        }
    }

    fn start(self: &Arc<Self>, name: &str, run: fn(&Arc<Self>)) {
        let shared = Arc::clone(self);
        if let Err(error) = thread::Builder::new().name(name.to_string()).spawn(move || run(&shared)) {
            say(&self.log, Level::Warning, PART, format!("item icons cannot be fetched: {}", kind(&error)));
        }
    }

    // -------------------------------------------------------------------------------------------------- the folder

    fn run_looking(self: &Arc<Self>) {
        self.remove_unfinished();
        loop {
            let mut state = self.held();
            let item = loop {
                if let Some(item) = state.look.pop_front() {
                    break item;
                }
                if state.closed {
                    return;
                }
                state = self.wait(state, None);
            };
            state.busy.insert(item);
            drop(state);
            let found = self.kept(item);
            let mut state = self.held();
            state.busy.remove(&item);
            let old = found.as_ref().is_none_or(|(_, old)| *old);
            if let Some((icon, _)) = found {
                state.icons.insert(item, icon);
            }
            if old && state.on() {
                state.fetch.push_back(item);
            }
            self.changed.notify_all();
        }
    }

    /// Removes the files that `keep` had not moved into place when LeafPeek crashed. A new one may be another LeafPeek's.
    fn remove_unfinished(&self) {
        for path in self.files.list(&self.folder).unwrap_or_default() {
            let old = || self.files.about(&path).is_ok_and(|about| (self.time.today)() - about.changed / 1000.0 > UNFINISHED);
            if path.file_name().and_then(|name| name.to_str()).is_some_and(is_unfinished) && old() && self.files.remove(&path).is_err() {
                return; // a folder that cannot be changed: they do no harm
            }
        }
    }

    fn path(&self, item: i64) -> PathBuf {
        self.folder.join(format!("{item}.png"))
    }

    /// The icon in the folder, checked as a downloaded one is, and whether it is old enough to download again. None for none, or one that cannot be used.
    fn kept(&self, item: i64) -> Option<(Icon, bool)> {
        let path = self.path(item);
        let about = self.files.about(&path).ok().filter(|about| !about.folder && about.size <= MOST as u64)?;
        let icon = Icon::of(&self.files.read(&path).ok()?).ok()?;
        Some((icon, ((self.time.today)() - about.changed / 1000.0).abs() > RENEWED)) // `abs`: a date far ahead is no date
    }

    /// Writes the file under a name of its own first and moves it in, so that two LeafPeeks never leave half of one.
    fn keep(&self, item: i64, png: &[u8]) {
        let path = self.path(item);
        let Err(error) = self.write(&path, item, png) else { return };
        if !std::mem::replace(&mut self.held().unwritten, true) {
            let text = "item icons cannot be kept in their folder, so they are downloaded again at the next start";
            say(&self.log, Level::Warning, PART, format!("{text}: {}", kind(&error)));
        }
    }

    fn write(&self, path: &Path, item: i64, png: &[u8]) -> io::Result<()> {
        let mut random = [0; 4];
        getrandom::fill(&mut random)?;
        let new = path.with_file_name(format!("{item}-{}.new", hex(&random)));
        self.files.make_folders(&self.folder)?;
        let done = self.files.write(&new, png).and_then(|()| self.files.replace(&new, path));
        if done.is_err() {
            let _ = self.files.remove(&new); // the first error is the one to tell
        }
        match done {
            // Windows, while another LeafPeek reads its own copy: that one does as well
            Err(error) if files::meant(&error) == ErrorKind::PermissionDenied && self.files.exists(path) => Ok(()),
            done => done,
        }
    }

    // -------------------------------------------------------------------------------------------------- the downloads

    /// Whether a download may begin now. After a failure only one goes at a time until one works.
    fn ready(&self, state: &State) -> bool {
        !state.fetch.is_empty() && (self.time.now)() >= state.until && !(state.pause > 0.0 && state.downloads > 0)
    }

    fn run_fetching(self: &Arc<Self>) {
        loop {
            let mut state = self.held();
            while !self.ready(&state) {
                if state.closed {
                    return;
                }
                let left = state.until - (self.time.now)();
                let wait = (!state.fetch.is_empty() && left > 0.0).then_some(left);
                state = self.wait(state, wait);
            }
            let Some(item) = state.fetch.pop_front() else { continue };
            state.busy.insert(item);
            state.downloads += 1;
            let failures = state.failures;
            drop(state);
            let got = self.within_the_limit(item).and_then(|data| Icon::of(&data).map_err(Without::Bad));
            if let Ok(icon) = &got
                && !self.held().closed
            {
                self.keep(item, &icon.png);
            }
            self.finished(item, got, failures);
        }
    }

    /// Takes in how a download ended. `failures` is the count of pauses when it began.
    fn finished(&self, item: i64, got: Result<Icon, Without>, failures: u64) {
        let mut state = self.held();
        state.busy.remove(&item);
        let mut worked = false;
        let mut failed = None;
        match got {
            Ok(icon) => {
                state.icons.insert(item, icon);
                if failures == state.failures {
                    // begun since the last failure, so the site works again
                    worked = std::mem::take(&mut state.failing);
                    state.pause = 0.0;
                }
            }
            Err(Without::Failed(why)) => {
                if state.on() {
                    state.fetch.push_back(item); // last in the queue
                }
                failed = Some(why);
            }
            Err(Without::Bad(why)) => {
                state.given_up.insert(item);
                failed = Some(why.to_string());
            }
            Err(Without::Missing) => {
                state.given_up.insert(item);
            }
        }
        if failed.is_some() {
            if std::mem::replace(&mut state.failing, true) {
                failed = None; // the log has said so
            }
            if failures == state.failures {
                // the other download, begun before the pause, does not make it longer
                state.pause = (2.0 * state.pause).max(PAUSES.0).min(PAUSES.1);
                state.until = (self.time.now)() + state.pause;
                state.failures += 1;
            }
        }
        let closed = state.closed;
        self.changed.notify_all();
        drop(state);
        if let Some(why) = failed.filter(|_| !closed) {
            let text = "item icons cannot be downloaded now, so new ones show as names alone; LeafPeek tries again later";
            say(&self.log, Level::Warning, PART, format!("{text}: {why}"));
        } else if worked {
            say(&self.log, Level::Info, PART, "item icons can be downloaded again");
        }
        self.held().downloads -= 1; // only now, so that a download counts as over once the log has said how it ended
        self.changed.notify_all();
    }

    /// What `download` gives, or a failure once `WHOLE` seconds are over or LeafPeek ends. Each download has a thread of its own. One that hangs is left
    /// alone, and does not keep the program from ending.
    fn within_the_limit(self: &Arc<Self>, item: i64) -> Result<Vec<u8>, Without> {
        let until = (self.time.now)() + WHOLE;
        let came = Arc::new(Mutex::new(None));
        let (shared, to) = (Arc::clone(self), Arc::clone(&came));
        let run = move || {
            let got = shared.download(item);
            let _state = shared.held();
            *to.lock().unwrap_or_else(PoisonError::into_inner) = Some(got);
            shared.changed.notify_all();
        };
        thread::Builder::new().name("item icon, one download".to_string()).spawn(run).map_err(|error| Without::Failed(kind(&error).to_string()))?;
        let mut state = self.held();
        loop {
            let left = until - (self.time.now)(); // first, so that what comes too late is not used
            if left <= 0.0 || state.closed {
                return Err(Without::Failed("the download took too long".to_string()));
            }
            if let Some(got) = came.lock().unwrap_or_else(PoisonError::into_inner).take() {
                return got;
            }
            state = self.wait(state, Some(left));
        }
    }

    /// The file at the item's address, which may be anything.
    fn download(&self, item: i64) -> Result<Vec<u8>, Without> {
        judged(self.web.get(&address(item)).map_err(Without::Failed)?)
    }
}

/// What an answer is worth.
fn judged(answer: Answer) -> Result<Vec<u8>, Without> {
    match answer {
        Answer { status: 404, .. } => Err(Without::Missing),
        Answer { status, .. } if status != 200 => Err(Without::Failed(format!("the answer was {status}"))),
        Answer { length, data, .. } if data.len() > MOST || length.is_some_and(|length| length > MOST as u64) => Err(Without::Bad(TOO_LARGE)),
        Answer { length, data, .. } if length.is_some_and(|length| length > data.len() as u64) => Err(Without::Failed("the connection ended early".to_string())),
        Answer { data, .. } => Ok(data),
    }
}

/// Whether this is a name that `write` gives to a file while it writes it: `2000000-0123abcd.new`.
fn is_unfinished(name: &str) -> bool {
    let parts = name.strip_suffix(".new").and_then(|name| name.split_once('-'));
    parts.is_some_and(|(item, random)| {
        !item.is_empty() && item.bytes().all(|digit| digit.is_ascii_digit()) && random.len() == 8 && random.bytes().all(|digit| matches!(digit, b'0'..=b'9' | b'a'..=b'f'))
    })
}

impl host::core::Icons for ItemIcons {
    fn turn(&self, on: bool) {
        Self::turn(self, on);
    }

    fn want(&self, ids: &[i64]) {
        Self::want(self, ids.iter().copied());
    }

    fn versions(&self, ids: &BTreeSet<i64>) -> Option<Vec<(i64, String)>> {
        Self::versions(self, ids.iter().copied())
    }

    fn png(&self, id: i64, version: &str) -> Option<Arc<[u8]>> {
        Self::png(self, id, version)
    }

    fn close(&self) {
        Self::close(self);
    }
}
