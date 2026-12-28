//! Keeping the last seconds of pictures, so that a recording can start before the moment that caused it. Follows `leafpeek/frames/clips.py`.

use std::collections::{HashSet, VecDeque};
use std::fmt::Display;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};
use std::thread;

use engine::inputs::{FrameInput, Stopped};
use engine::now::Between;
use engine::{Look, Observation, Picture};
use system::System;
use telling::logs::without_home;
use types::broke::caught;

use crate::failed::clear;
use crate::gaps::{self, SLOW};
use crate::keeping::{CAPTURE_NOTE, Keeper};
use crate::recording::{FRAMES_FOLDER, Folder, Writer};
use crate::waiting::{Gap, Item, MOST, Room, Waiting};
use crate::{Problem, Tools};

/// Seconds before and after a moment that its recording holds.
pub const BEFORE: f64 = 10.0;
pub const AFTER: f64 = 15.0;
/// Seconds for which `close` waits for all pictures and recordings together that are still being written. Python waits so long for each.
const PATIENCE: f64 = 10.0;
/// So many pictures one after the other may be refused, 5 seconds of them, before the recording that the player asked for ends with an error. Else it would go
/// on for hours without anything in it, and nobody would be told.
const MOST_REFUSED: u64 = 20;
const NO_PICTURE: &str = "there is no picture of the game to save";
const ENDING: &str = "LeafPeek is ending, so nothing more is recorded";

/// Hears how a task's picture or recording went: "started", "saved" or "failed", and a line of text.
pub type Hears = Arc<dyn Fn(&str, &str) + Send + Sync>;
/// Whether the last observation is the picture taken at this time, and shows play.
pub type InPlay = Arc<dyn Fn(f64) -> bool + Send + Sync>;

/// Whether what `Clips::captured` told means that a capture is being written ("saving"), was written ("saved") or was not ("failed"); "" for no text.
/// The one place that reads its words, for the overlay's notice and the web page.
pub fn capture_state(told: &str) -> &'static str {
    match told.split_once(' ') {
        _ if told.is_empty() => "",
        Some(("saving", _)) => "saving",
        Some(("saved", _)) => "saved",
        _ => "failed",
    }
}

/// Where the clips go, and how many captures stay.
#[derive(Clone)]
pub struct Places {
    /// The folder of the recordings, asked each time a recording or a capture begins; one that has begun does not move.
    pub recordings: Arc<dyn Fn() -> PathBuf + Send + Sync>,
    /// The setting `screenshots_kept`, asked after each capture (`keeping::current`).
    pub kept: Arc<dyn Fn() -> usize + Send + Sync>,
    pub keeper: Arc<Keeper>,
    /// The player's home folder, which is `~` in what a display shows.
    pub home: Option<PathBuf>,
}

impl Places {
    /// That a recording or a capture could not be written, for the log and for a display.
    fn not_written(&self, name: &str, why: &dyn Display) -> String {
        without_home(&format!("{name} could not be written: {why}"), self.home.as_deref())
    }
}

/// Another input, whose pictures can be saved after the fact: `save` writes those of the last `before` seconds and of the next `after` seconds.
pub struct Clips {
    source: Arc<dyn FrameInput>,
    before: f64,
    after: f64,
    tools: Tools,
    places: Places,
    room: Arc<Room>,
    inner: Arc<Mutex<Inner>>,
}

/// An observation that is kept.
struct Kept {
    seen: Arc<Observation>,
    /// It does not show play, or is not known to.
    left_out: bool,
}

struct Inner {
    in_play: Option<InPlay>,
    kept: VecDeque<Kept>,
    /// The newest picture, while nobody has asked whether it shows play: the engine is reading it.
    unread: Option<Arc<Observation>>,
    writing: Option<Writing>,
    /// The threads that still write a recording, and what waits for each. Python knows the last one only, and waits for the others when the program ends.
    writers: Vec<(Arc<Stopped>, Arc<Waiting>)>,
    /// The folders of the moments' recordings and of the captures that were begun: one has its name before its folder is there, and keeps it while it is.
    named: HashSet<PathBuf>,
    capturing: Vec<Arc<Stopped>>,
    /// The times of the pictures that left `kept` since a task's recording was asked for, for each whose folder is still being made. Whoever makes it holds
    /// the list, so that it is gone however that ends.
    fallen: Vec<Weak<Mutex<Vec<f64>>>>,
    failed: String,
    captured: Captured,
    /// Recordings and captures that were begun, to tell one from another.
    begun: u64,
    /// LeafPeek is ending: nothing begins any more, since nobody would end it or wait for it.
    closed: bool,
}

/// The recording that is being written.
struct Writing {
    number: u64,
    name: String,
    /// It takes observations until None.
    waiting: Arc<Waiting>,
    /// The time at which it ends.
    until: f64,
    /// It takes every picture as it comes: the player asked for it.
    whole: bool,
    /// It is a collection task's (`record_to`), which a moment neither starts nor lengthens.
    task: bool,
}

/// What the last capture did, and the reading of the clock when it was asked for.
struct Captured {
    number: u64,
    text: String,
    at: f64,
}

/// Nothing may ask the disk or write to the log while this is held: the overlay, the page and the engine need it too, and a disk can stand still.
fn locked(inner: &Mutex<Inner>) -> MutexGuard<'_, Inner> {
    inner.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Inner {
    /// A new number for a recording or a capture.
    fn begin(&mut self) -> u64 {
        self.begun += 1;
        self.begun
    }

    fn newest_time(&self) -> Option<f64> {
        self.kept.back().map(|kept| kept.seen.time)
    }

    /// A list that is told from now on of each picture that leaves `kept`, until it is dropped.
    fn note_fallen(&mut self) -> Arc<Mutex<Vec<f64>>> {
        let times = Arc::default();
        self.fallen.retain(|list| list.strong_count() > 0);
        self.fallen.push(Arc::downgrade(&times));
        times
    }

    /// Lets go of what is older than this.
    fn forget(&mut self, before: f64) {
        while let Some(old) = self.kept.pop_front_if(|kept| kept.seen.time < before) {
            if old.seen.picture().is_some() {
                self.fallen.iter().filter_map(Weak::upgrade).for_each(|times| times.lock().unwrap_or_else(PoisonError::into_inner).push(old.seen.time));
            }
        }
    }

    /// The newest picture, or why none can be saved.
    fn to_capture(&self) -> Result<Arc<Observation>, &'static str> {
        if self.closed {
            return Err(ENDING);
        }
        self.kept.iter().rev().find(|kept| kept.seen.picture().is_some()).map(|kept| kept.seen.clone()).ok_or(NO_PICTURE)
    }

    /// Whether a task's recording can begin now, or why not.
    fn to_record(&self) -> Result<(), String> {
        if self.closed {
            return Err(ENDING.to_owned());
        }
        match &self.writing {
            Some(writing) if writing.until == f64::INFINITY && !writing.task => {
                Err("LeafPeek is recording everything (--record); cut the part you need from that recording".to_owned())
            }
            Some(writing) => Err(format!("another recording is being saved ({}); try again when it ends", writing.name)),
            None => Ok(()),
        }
    }

    /// The first of these names that nothing of this run of LeafPeek has: the stem, then with -2, -3 and so on. Whether something on the disk has it, only the
    /// thread that makes the folder finds out (`under_a_free_name`). Python gives such names to captures alone, and does not save the second of two moments
    /// with one name.
    fn take_name(&mut self, folder: &Path, stem: &str) -> PathBuf {
        let numbered = (2..).map(|number: u64| format!("{stem}-{number}"));
        let mut paths = std::iter::once(stem.to_owned()).chain(numbered).map(|name| folder.join(name));
        let path = paths.find(|path| !self.named.contains(path)).unwrap_or_default();
        self.named.insert(path.clone());
        path
    }

    /// Hands an observation to the recording being written, if there is one, and ends it when its time is over. Without one, only the time counts. Gives
    /// a line for the log when that is the first one for which there is no room.
    #[must_use]
    fn record(&mut self, seen: Option<&Arc<Observation>>, time: f64) -> Option<String> {
        let writing = self.writing.as_ref()?;
        let left_out = seen.and_then(|seen| writing.put(seen));
        if time >= writing.until {
            self.finish();
        }
        left_out
    }

    /// All that write something.
    fn threads(&self) -> Vec<Arc<Stopped>> {
        self.writers.iter().map(|(thread, _)| thread).chain(&self.capturing).cloned().collect()
    }

    /// From now on nothing begins, and what is being recorded ends here. Gives all that still write something.
    fn close(&mut self) -> Vec<Arc<Stopped>> {
        self.closed = true;
        self.finish();
        self.threads()
    }

    fn finish(&mut self) {
        if let Some(writing) = self.writing.take() {
            writing.waiting.finish();
        }
    }
}

impl Writing {
    /// Gives a line for the log when this is the first picture for which there is no room.
    #[must_use]
    fn put(&self, seen: &Arc<Observation>) -> Option<String> {
        self.waiting.put(seen.clone()).then(|| self.too_slow())
    }

    fn too_slow(&self) -> String {
        format!("the disk is too slow for the recording {}: pictures are left out of it, and it says where", self.name)
    }
}

/// Tells those who wait for a thread that it ended, however it did.
struct Ends(Arc<Stopped>);

impl Drop for Ends {
    fn drop(&mut self) {
        self.0.set();
    }
}

/// Does this on a thread of its own. The error says why there can be none.
fn in_background(name: &str, work: impl FnOnce() + Send + 'static) -> Result<Arc<Stopped>, String> {
    let ended = Arc::new(Stopped::default());
    let ends = Ends(ended.clone());
    let run = move || {
        let _ends = ends;
        work();
    };
    thread::Builder::new().name(name.to_owned()).spawn(run).map(|_| ended).map_err(|error| error.to_string())
}

/// Makes a new recording at this path. When something on the disk has the name already, it takes the next one, and tells `named` of it.
fn under_a_free_name(
    tools: &Tools,
    shared: &Mutex<Inner>,
    path: &mut PathBuf,
    stem: &str,
    make: impl Fn(&Path) -> Result<Writer, Problem>,
    named: impl Fn(&mut Inner, String),
) -> Result<Writer, Problem> {
    loop {
        match make(path) {
            Err(why) if why.is_exists() && tools.files.exists(path) => {
                let Some(folder) = path.parent().map(Path::to_path_buf).filter(|folder| !folder.as_os_str().is_empty()) else { return Err(why) };
                let mut inner = locked(shared);
                *path = inner.take_name(&folder, stem);
                named(&mut inner, name_of(path));
            }
            made => return made,
        }
    }
}

/// A name that nothing has on the disk can be taken again.
fn give_back(tools: &Tools, shared: &Mutex<Inner>, path: &Path) {
    if !caught(|| tools.files.exists(path)).unwrap_or(true) {
        locked(shared).named.remove(path);
    }
}

/// Fills a recording and closes it, also after an error or when LeafPeek itself breaks off in it. Gives also how many pictures it holds, whatever went wrong.
fn filled(mut writer: Writer, fill: impl FnOnce(&mut Writer) -> Result<(), Problem>) -> (usize, Result<(), Problem>) {
    let done = caught(|| fill(&mut writer)).unwrap_or_else(|why| Err(Problem::Broke(why)));
    let saved = writer.saved();
    let closed = writer.close();
    (saved, done.and(closed))
}

fn picture_into(writer: &mut Writer, picture: &Picture, time: f64) -> Result<(), Problem> {
    writer.frame(&picture.pixels, time, &picture.window, None).map(|_| ())
}

impl Clips {
    pub fn new(source: Arc<dyn FrameInput>, tools: Tools, places: Places) -> Self {
        let captured = Captured { number: 0, text: String::new(), at: f64::NEG_INFINITY };
        let (kept, capturing) = (VecDeque::new(), Vec::new());
        let inner = Inner {
            in_play: None,
            kept,
            unread: None,
            writing: None,
            writers: Vec::new(),
            named: HashSet::new(),
            capturing,
            fallen: Vec::new(),
            failed: String::new(),
            captured,
            begun: 0,
            closed: false,
        };
        Self { source, before: BEFORE, after: AFTER, tools, places, room: Arc::new(Room::new(MOST)), inner: Arc::new(Mutex::new(inner)) }
    }

    /// With other lengths than `BEFORE` and `AFTER`.
    pub fn lasting(self, before: f64, after: f64) -> Self {
        Self { before, after, ..self }
    }

    /// With another limit than `MOST` for the bytes of the pictures that wait for the disk.
    pub fn with_room(self, most: u64) -> Self {
        Self { room: Arc::new(Room::new(most)), ..self }
    }

    /// Says in the log what `Inner::record` gave, once nothing is locked: the disk that is too slow can be the log's too.
    fn say(&self, left_out: Option<String>) {
        left_out.iter().for_each(|line| self.tools.log.warning(line));
    }

    /// A recording that LeafPeek makes by itself holds only pictures of which this says that they show play, and the times without a picture, so that
    /// no login and no character's name is saved without being asked for. Without it, it holds every picture.
    pub fn set_in_play(&self, in_play: InPlay) {
        locked(&self.inner).in_play = Some(in_play);
    }

    /// The name of the recording being written; empty when there is none.
    pub fn saving(&self) -> String {
        locked(&self.inner).writing.as_ref().map(|writing| writing.name.clone()).unwrap_or_default()
    }

    /// Why the last recording that failed could not be written.
    pub fn failed(&self) -> String {
        locked(&self.inner).failed.clone()
    }

    /// What the last capture did, and the reading of the clock when it was asked for.
    pub fn captured(&self) -> (String, f64) {
        let inner = locked(&self.inner);
        (inner.captured.text.clone(), inner.captured.at)
    }

    /// Asks whether the newest picture shows play, once the engine has read it. Only then can it go into a recording that LeafPeek makes by itself.
    fn ask(&self) {
        let (seen, in_play) = {
            let inner = locked(&self.inner);
            let (Some(seen), Some(in_play)) = (inner.unread.clone(), inner.in_play.clone()) else { return };
            (seen, in_play)
        };
        let shows = in_play(seen.time);
        let mut inner = locked(&self.inner);
        if !inner.unread.as_ref().is_some_and(|unread| Arc::ptr_eq(unread, &seen)) {
            return; // asked by another thread meanwhile
        }
        inner.unread = None;
        if shows && let Some(kept) = inner.kept.iter_mut().rev().find(|kept| Arc::ptr_eq(&kept.seen, &seen)) {
            kept.left_out = false;
        }
        let whole = inner.writing.as_ref().is_some_and(|writing| writing.whole);
        let left_out = if whole { None } else { inner.record(shows.then_some(&seen), seen.time) };
        drop(inner);
        self.say(left_out);
    }

    pub fn latest(&self) -> Option<Observation> {
        locked(&self.inner).kept.back().map(|kept| (*kept.seen).clone())
    }

    /// The newest picture that is known to show play, for what is saved without being asked for. Without `set_in_play`, the newest picture.
    pub fn latest_in_play(&self) -> Option<Observation> {
        let inner = locked(&self.inner);
        inner.kept.iter().rev().find(|kept| !kept.left_out && kept.seen.picture().is_some()).map(|kept| (*kept.seen).clone())
    }

    /// Starts a recording, or lengthens the one being written. Before the first picture there is nothing to save, and nothing happens. It holds only
    /// pictures of play and the reasons why there was none for a time. With neither of them no recording is made; one that holds such reasons alone is.
    /// With `until_closed`, which the player asked for, it holds every picture.
    pub fn save(&self, what: &str, until_closed: bool) {
        let mut held = locked(&self.inner);
        let inner = &mut *held;
        if inner.closed {
            return;
        }
        let Some(newest) = inner.newest_time() else { return };
        let until = if until_closed { f64::INFINITY } else { newest + self.after };
        if let Some(writing) = &mut inner.writing {
            if writing.task {
                return; // a task's recording holds these pictures anyway
            }
            writing.until = writing.until.max(until);
            if until_closed && !writing.whole {
                writing.whole = true;
                writing.waiting.ask_for();
                let left_out = inner.unread.as_ref().and_then(|unread| writing.put(unread)); // it would only have come once it was read
                drop(held);
                self.say(left_out);
            }
            return;
        }
        // Worked out here, and not on the thread that writes, so that a change of the data folder meanwhile cannot move it
        let (folder, stem) = ((self.places.recordings)(), format!("auto-{what}-{}", (self.tools.local)().stamp));
        let (path, waiting) = (inner.take_name(&folder, &stem), Arc::new(Waiting::new(self.room.clone())));
        let number = inner.begin();
        let writing = Writing { number, name: name_of(&path), waiting: waiting.clone(), until: until.max(0.0), whole: until_closed, task: false };
        // The seconds before a moment are in memory anyway, but not for one moment after the other while the disk stands still
        let alone = inner.writers.iter().all(|(thread, _)| thread.is_set());
        let mut left_out = None;
        for kept in inner.kept.iter().filter(|kept| until_closed || !kept.left_out) {
            if alone {
                waiting.put_at_once(kept.seen.clone());
            } else {
                left_out = left_out.or(writing.put(&kept.seen));
            }
        }
        if until_closed {
            waiting.ask_for();
        }
        inner.writing = Some(writing);
        let recording = Recording { path: path.clone(), notes: format!("saved by itself: {what}"), kind: Kind::Moment { stem } };
        if let Err(why) = self.write(inner, number, recording, waiting) {
            inner.named.remove(&path);
            inner.failed = format!("no recording could be started: {why}");
        }
        drop(held);
        self.say(left_out);
    }

    /// Starts the thread that writes a recording. The error says why there can be none; then nothing is being written.
    fn write(&self, inner: &mut Inner, number: u64, recording: Recording, waiting: Arc<Waiting>) -> Result<(), String> {
        let (tools, places, shared) = (self.tools.clone(), self.places.clone(), self.inner.clone());
        let to_write = waiting.clone();
        let write = move || {
            let Recording { mut path, notes, kind } = recording;
            let (told, kind) = match kind {
                Kind::Moment { stem } => (None, Making::Moment(stem)),
                Kind::Task { told, writer } => (Some(told), Making::Task(writer)),
            };
            let at_work = AtWork { tools: &tools, places: &places, shared: &shared, number, waiting: &to_write, told: told.as_ref() };
            let done = caught(|| at_work.written(&mut path, &notes, kind)).unwrap_or_else(|why| Done::Failed { pictures: 0, why: Problem::Broke(why), ours: false });
            _ = caught(|| at_work.tell(&path, done)); // whoever hears of it can break too
            // Whatever happened: else no moment could be recorded again, and the pictures of this one would pile up in memory
            at_work.over();
            give_back(&tools, &shared, &path);
            to_write.end();
        };
        let ended = in_background("leafpeek clip", write).inspect_err(|_| inner.writing = None)?;
        inner.writers.retain(|(thread, _)| !thread.is_set());
        inner.writers.push((ended, waiting));
        Ok(())
    }

    /// Notes a thread that writes a picture, so that `close` waits for it.
    fn note(inner: &mut Inner, ended: Arc<Stopped>) {
        inner.capturing.retain(|thread| !thread.is_set());
        inner.capturing.push(ended);
    }

    /// Saves the newest picture as a recording of one picture, `capture-` and the time. The name is taken at once, so that clicks in the same second get
    /// names of their own; the picture is written on a thread of its own. `note` says where it was asked for: `CAPTURE_NOTE` or `PAGE_CAPTURE_NOTE`.
    pub fn capture(&self, note: &str) {
        let at = (self.tools.clock)();
        let mut inner = locked(&self.inner);
        let number = inner.begin();
        let seen = match inner.to_capture() {
            Ok(seen) => seen,
            Err(why) => {
                inner.captured = Captured { number, text: why.to_owned(), at };
                return;
            }
        };
        let (folder, stem) = ((self.places.recordings)(), format!("capture-{}", (self.tools.local)().stamp));
        let path = inner.take_name(&folder, &stem);
        let name = name_of(&path);
        inner.captured = Captured { number, text: format!("saving {name}"), at };
        let (tools, places, shared, note, mut at_last) = (self.tools.clone(), self.places.clone(), self.inner.clone(), note.to_owned(), path.clone());
        let write = move || {
            // Else a later capture says what it did, even one with the same name
            let say = |inner: &mut Inner, text: String| {
                if inner.captured.number == number {
                    inner.captured.text = text;
                }
            };
            let capture = |path: &mut PathBuf| {
                let make = |path: &Path| new_writer(&tools, path, &note, seen.time);
                let writer = under_a_free_name(&tools, &shared, path, &stem, make, |inner, name| say(inner, format!("saving {name}")));
                let name = name_of(path);
                one_picture(&tools, &places, writer.map_err(|why| places.not_written(&name, &why))?, &seen, &name)?;
                // In the folder that was asked for with the capture, which a change of the data folder cannot move
                let cleared = caught(|| places.keeper.captures(&folder, (places.kept)(), Some(&name)));
                // Also when LeafPeek itself breaks off in it: the capture is saved
                if let Err(why) = cleared.unwrap_or_else(|why| Err(Problem::Broke(why))) {
                    tools.log.error(&format!("the screenshot limit could not be applied after the capture {name}: {why}"));
                }
                Ok(format!("saved {name}"))
            };
            let done = caught(|| capture(&mut at_last)).unwrap_or_else(|why| Err(places.not_written(&name_of(&at_last), &why)));
            give_back(&tools, &shared, &at_last);
            say(&mut locked(&shared), done.unwrap_or_else(|text| text));
        };
        match in_background("leafpeek capture", write) {
            Ok(ended) => Self::note(&mut inner, ended),
            Err(why) => {
                inner.named.remove(&path);
                inner.captured.text = self.places.not_written(&name, &why);
            }
        }
    }

    /// `capture` with the note of the overlay's button.
    pub fn capture_from_overlay(&self) {
        self.capture(CAPTURE_NOTE);
    }

    /// For a collection task: saves the newest picture as a recording of one picture at `path`, with `notes`. Gives why it was refused, or "" when it
    /// began; the picture is written on a thread of its own, which then tells `saved` or `failed` and a line of text. The limit of the captures is not
    /// applied, and `captured` does not change.
    pub fn capture_to(&self, path: &Path, notes: &str, told: Hears) -> String {
        let seen = match locked(&self.inner).to_capture() {
            Ok(seen) => seen,
            Err(why) => return why.to_owned(),
        };
        let writer = match self.writer_at(path, notes, seen.time) {
            Ok(writer) => writer,
            Err(why) => return why,
        };
        let mut inner = locked(&self.inner);
        if inner.closed {
            drop((inner, writer)); // LeafPeek ended while the folder was made
            self.unmake(path);
            return ENDING.to_owned();
        }
        let (tools, places, name) = (self.tools.clone(), self.places.clone(), name_of(path));
        let write = move || {
            let done = caught(|| one_picture(&tools, &places, writer, &seen, &name)).unwrap_or_else(|why| Err(places.not_written(&name, &why)));
            match done {
                Ok(()) => told("saved", &format!("saved {name}")),
                Err(why) => told("failed", &why),
            }
        };
        match in_background("leafpeek capture", write) {
            Ok(ended) => {
                Self::note(&mut inner, ended);
                String::new()
            }
            Err(why) => {
                drop(inner);
                self.not_begun(path, &why)
            }
        }
    }

    /// For a collection task: records from the newest picture until `stop_recording`, or until `longest` seconds after that picture, at `path`, with
    /// `notes`. Gives why it was refused, or "" when it began. The thread that writes tells `started` before anything else, then `saved` or `failed`.
    /// While it runs a moment starts no recording of its own.
    pub fn record_to(&self, path: &Path, notes: &str, longest: f64, told: Hears) -> String {
        let (first, fallen) = {
            let mut inner = locked(&self.inner);
            let first = inner.kept.back().map(|kept| kept.seen.clone()).ok_or_else(|| NO_PICTURE.to_owned());
            match if inner.closed { Err(ENDING.to_owned()) } else { first.and_then(|first| inner.to_record().map(|()| first)) } {
                Ok(first) => (first, inner.note_fallen()),
                Err(why) => return why,
            }
        };
        // Made here, so that the folder is there when this returns, and the next name chosen is another
        let writer = match self.writer_at(path, notes, first.time) {
            Ok(writer) => writer,
            Err(why) => return why,
        };
        let mut held = locked(&self.inner);
        let inner = &mut *held;
        if let Err(why) = inner.to_record() {
            drop((held, writer)); // something else began, or LeafPeek ended, while the folder was made
            self.unmake(path);
            return why;
        }
        let waiting = Arc::new(Waiting::new(self.room.clone()));
        let (number, until) = (inner.begin(), first.time + longest);
        let writing = Writing { number, name: name_of(path), waiting: waiting.clone(), until, whole: true, task: true };
        let is_in_it = |time: f64| time > first.time && time <= until;
        waiting.put_at_once(first.clone());
        // With those that came while the folder was made. When that took longer than pictures are kept, the first of them are gone
        let gone = fallen
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .iter()
            .copied()
            .filter(|&time| is_in_it(time))
            .fold(None, |gap: Option<Gap>, time| Some(gap.map_or(Gap { from: time, to: time, pictures: 1 }, |gap| Gap { to: time, pictures: gap.pictures + 1, ..gap })));
        let left_out = gone.filter(|gap| waiting.leave_out(*gap)).map(|_| writing.too_slow());
        inner.kept.iter().map(|kept| &kept.seen).filter(|seen| is_in_it(seen.time)).for_each(|seen| waiting.put_at_once(seen.clone()));
        inner.writing = Some(writing);
        let begun = self.write(inner, number, Recording { path: path.to_path_buf(), notes: notes.to_owned(), kind: Kind::Task { told, writer } }, waiting);
        drop(held);
        self.say(left_out);
        begun.map_or_else(|why| self.not_begun(path, &why), |()| String::new())
    }

    /// Ends a task's recording at the next picture. Whether one was running.
    pub fn stop_recording(&self) -> bool {
        let mut inner = locked(&self.inner);
        let newest = inner.newest_time();
        match (&mut inner.writing, newest) {
            (Some(writing), Some(newest)) if writing.task => {
                writing.until = newest;
                true
            }
            _ => false,
        }
    }

    /// Waits until everything that is to be written so far is written: for tests, which then look at the files.
    pub fn settle(&self) {
        let (writers, capturing) = {
            let inner = locked(&self.inner);
            (inner.writers.clone(), inner.capturing.clone())
        };
        capturing.iter().for_each(|thread| while !thread.wait(PATIENCE) {});
        writers.iter().for_each(|(_, waiting)| waiting.settle());
    }

    /// Waits until every recording and picture is written, however long the disk takes: for whoever ends the program, since a thread ends with it. `close`
    /// waits for some seconds only, as in Python, whose program then waits by itself. Nothing begins any more from here on, and what is still being recorded
    /// ends, also when nobody has called `close`: else this could wait for ever.
    pub fn wait_until_written(&self) {
        let threads = locked(&self.inner).close();
        threads.iter().for_each(|thread| while !thread.wait(PATIENCE) {});
    }

    /// Whether something is still being recorded or written.
    pub fn is_writing(&self) -> bool {
        let inner = locked(&self.inner);
        inner.writing.is_some() || inner.threads().iter().any(|thread| !thread.is_set())
    }

    /// Removes the folder of a recording that did not begin.
    fn unmake(&self, path: &Path) {
        _ = self.tools.files.remove_all(path);
    }

    /// For a recording whose folder is made and whose thread could not be started: removes it, and says why there is none.
    fn not_begun(&self, path: &Path, why: &str) -> String {
        self.unmake(path);
        self.places.not_written(&name_of(path), &why)
    }

    /// The writer of a new recording for a task, or why there is none.
    fn writer_at(&self, path: &Path, notes: &str, start: f64) -> Result<Writer, String> {
        new_writer(&self.tools, path, notes, start).map_err(|why| self.places.not_written(&name_of(path), &why))
    }
}

/// The writer of a new recording. What is half-made is removed, unless it is somebody else's.
fn new_writer(tools: &Tools, path: &Path, notes: &str, start: f64) -> Result<Writer, Problem> {
    Writer::new(tools, path, notes, Some(start), Folder::New).inspect_err(|why| {
        if !why.is_exists() {
            _ = tools.files.remove_all(path);
        }
    })
}

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// Writes a recording of one picture. After an error nothing is left that looks like a recording, unless the picture is safely in it (`clear`); the error is
/// the line of text for it.
fn one_picture(tools: &Tools, places: &Places, writer: Writer, seen: &Observation, name: &str) -> Result<(), String> {
    let path = writer.path().to_path_buf();
    let (saved, done) = filled(writer, |writer| seen.picture().map_or(Ok(()), |picture| picture_into(writer, picture, seen.time)));
    match done {
        Ok(()) => {
            tools.log.info(&format!("the capture {name} was saved"));
            Ok(())
        }
        Err(why) => {
            let text = places.not_written(name, &why);
            tools.log.error(&format!("the capture {text}"));
            clear(&*tools.files, &tools.log, &path, saved, &why);
            Err(text)
        }
    }
}

/// A recording for a thread to write.
struct Recording {
    path: PathBuf,
    notes: String,
    kind: Kind,
}

enum Kind {
    /// It has no folder yet. The stem is its name without the number of a further one.
    Moment { stem: String },
    /// For a collection task: who hears of it, and its writer, which is there already.
    Task { told: Hears, writer: Writer },
}

/// `Kind`, once it is known who hears of it.
enum Making {
    Moment(String),
    Task(Writer),
}

/// How a recording ended.
enum Done {
    /// There was nothing to put into it.
    Nothing,
    Saved(usize),
    /// `pictures`: those that are safely in it. `ours`: its folder was made by this recording, so it may be removed.
    Failed {
        pictures: usize,
        why: Problem,
        ours: bool,
    },
}

/// What the thread that writes a recording needs.
struct AtWork<'a> {
    tools: &'a Tools,
    places: &'a Places,
    shared: &'a Mutex<Inner>,
    number: u64,
    waiting: &'a Waiting,
    /// Who hears of a collection task's recording.
    told: Option<&'a Hears>,
}

impl AtWork<'_> {
    fn hears(&self, status: &str, text: &str) {
        self.told.iter().for_each(|told| told(status, text));
    }

    /// Writes what waits until None. Who asked for a task's recording is told `started` first, from this thread, so that no `failed` can reach them
    /// before it.
    fn written(&self, path: &mut PathBuf, notes: &str, making: Making) -> Done {
        let Self { tools, shared, number, waiting, .. } = *self;
        self.hears("started", &format!("recording {}", name_of(path)));
        let Some(first) = waiting.take() else { return Done::Nothing };
        let writer = match making {
            Making::Task(writer) => Ok(writer),
            Making::Moment(stem) => {
                let make = |path: &Path| Writer::new(tools, path, notes, Some(first.time()), Folder::New);
                under_a_free_name(tools, shared, path, &stem, make, |inner, name| {
                    if let Some(writing) = inner.writing.as_mut().filter(|writing| writing.number == number) {
                        writing.name = name;
                    }
                })
            }
        };
        let writer = match writer {
            Ok(writer) => writer,
            Err(why) => return Done::Failed { pictures: 0, ours: !why.is_exists(), why },
        };
        let name = name_of(path);
        let mut refused = Refused { tools, name: &name, waiting, gap: None, told: false };
        let fill = |writer: &mut Writer| {
            let mut going = Some(first);
            let mut fill = || {
                while let Some(item) = going.take() {
                    match &item {
                        Item::LeftOut(gap) => {
                            refused.note(writer)?;
                            gaps::note(writer, gap, SLOW)?;
                        }
                        Item::Seen(seen) => match &seen.look {
                            Look::Picture(picture) => refused.picture_into(writer, picture, seen.time)?,
                            Look::Nothing { reason, .. } => {
                                refused.note(writer)?;
                                writer.capture_failure(*reason, "", Some(seen.time))?;
                            }
                        },
                    }
                    going = waiting.take();
                }
                Ok(())
            };
            let done = fill();
            done.and(refused.note(writer))
        };
        match filled(writer, fill) {
            (pictures, Ok(())) => Done::Saved(pictures),
            (pictures, Err(why)) => Done::Failed { pictures, why, ours: true },
        }
    }

    /// Nothing more goes into this recording, and what still waits for it is let go. Whether the player had asked for it; from here on nobody can ask for it
    /// any more.
    fn over(&self) -> bool {
        let mut inner = locked(self.shared);
        _ = inner.writing.take_if(|writing| writing.number == self.number);
        let asked_for = self.waiting.is_asked_for();
        drop(inner);
        self.waiting.let_go();
        asked_for
    }

    /// Says how it ended: in the log, on the displays, and to a task. A task's failure does not change what the overlay shows.
    fn tell(&self, path: &Path, done: Done) {
        let (tools, name) = (self.tools, name_of(path));
        match done {
            Done::Nothing => tools.log.info(&format!("the recording {name} was not made: it would have held no picture of play")),
            Done::Saved(pictures) => {
                tools.log.info(&format!("the recording {name} was saved"));
                self.hears("saved", &format!("saved {name}: {pictures} pictures"));
            }
            Done::Failed { pictures, why, ours } => {
                let text = self.places.not_written(&name, &why);
                // Before the log, which can be slow too: else its pictures would pile up in memory, and no moment could be recorded again
                if self.told.is_none() {
                    locked(self.shared).failed.clone_from(&text);
                }
                let asked_for = self.over();
                tools.log.error(&format!("the recording {text}"));
                if ours && (why.is_file() || why.is_broke()) && self.told.is_none() && !asked_for {
                    // As a capture does it. What the player or a task asked for is kept, as far as it goes
                    clear(&*tools.files, &tools.log, path, pictures, &why);
                }
                if self.told.is_some() {
                    // What was written before is kept, so its folder is named for whoever looks at the task's results
                    let place = path.display();
                    tools.log.warning(&format!("the task recording {name} failed part way; what was written before is kept in {place}"));
                }
                self.hears("failed", &text);
            }
        }
    }
}

/// Pictures that the disk refused, or at which LeafPeek itself broke off. A recording that the player asked for goes on without them, and says so where they are missing; every other one ends.
struct Refused<'a> {
    tools: &'a Tools,
    name: &'a str,
    waiting: &'a Waiting,
    /// Those since the last picture that was written, and why the first of them was refused.
    gap: Option<(Gap, String)>,
    /// The log has a line on it.
    told: bool,
}

impl Refused<'_> {
    /// Writes a picture into the recording, or leaves it out.
    fn picture_into(&mut self, writer: &mut Writer, picture: &Picture, time: f64) -> Result<(), Problem> {
        let name = writer.next_name();
        match caught(|| writer.picture(&name, &picture.pixels, &picture.window)).unwrap_or_else(|why| Err(Problem::Broke(why))) {
            Ok(()) => {
                self.note(writer)?; // before the picture that came after them
                writer.framed(&name, time, &picture.window, None)
            }
            Err(why) if self.goes_on(writer, &why) => {
                _ = self.tools.files.remove(&writer.path().join(&name)); // half of it can be there
                self.leave_out(time, why)
            }
            Err(why) => Err(why),
        }
    }

    fn goes_on(&self, writer: &Writer, why: &Problem) -> bool {
        let one_alone = why.is_broke() || (why.is_file() && !why.is_full());
        self.waiting.is_asked_for() && one_alone && self.tools.files.is_folder(&writer.path().join(FRAMES_FOLDER))
    }

    /// The error is `why` again, once there were too many.
    fn leave_out(&mut self, time: f64, why: Problem) -> Result<(), Problem> {
        let because = why.reason();
        if !std::mem::replace(&mut self.told, true) {
            let line = "it is left out, the recording goes on, and it says where pictures are missing";
            self.tools.log.warning(&format!("a picture could not be written into the recording {} ({because}): {line}", self.name));
        }
        let (gap, _) = self.gap.get_or_insert((Gap { from: time, to: time, pictures: 0 }, because));
        (gap.to, gap.pictures) = (time, gap.pictures + 1);
        if gap.pictures < MOST_REFUSED { Ok(()) } else { Err(why) }
    }

    /// Says in the recording which pictures are missing since the last one, if any are.
    fn note(&mut self, writer: &Writer) -> Result<(), Problem> {
        self.gap.take().map_or(Ok(()), |(gap, because)| gaps::note(writer, &gap, &format!("writing was refused ({because})")))
    }
}

/// The same pictures as its source's, at the same pace.
impl FrameInput for Clips {
    fn pictures_from(&self) -> Option<System> {
        self.source.pictures_from()
    }

    fn usual_rate(&self) -> Option<f64> {
        self.source.usual_rate()
    }

    fn set_rate(&self, rate: f64) {
        self.source.set_rate(rate);
    }

    /// The kept seconds then hold more pictures: at 8 a second twice the usual number.
    fn hurry(&self, rate: Option<f64>) {
        self.source.hurry(rate);
    }

    fn open(&self) -> Result<(), String> {
        self.source.open()
    }

    fn now(&self) -> f64 {
        self.source.now()
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        self.ask(); // the engine asks for the next picture once it has read the one before
        let found = self.source.next(stopped)?;
        let mut held = locked(&self.inner);
        let inner = &mut *held;
        let Some(found) = found else {
            inner.finish();
            return Ok(None);
        };
        let seen = Arc::new(found.clone());
        let left_out = inner.in_play.is_some() && seen.picture().is_some(); // until it is known to show play
        inner.kept.push_back(Kept { seen: seen.clone(), left_out });
        if left_out {
            inner.unread = Some(seen.clone());
        }
        let mut told = None;
        inner.forget(seen.time - self.before);
        if !left_out || inner.writing.as_ref().is_some_and(|writing| writing.whole) {
            told = inner.record(Some(&seen), seen.time);
        }
        drop(held);
        self.say(told);
        Ok(Some(found))
    }

    /// A picture between two looks goes on as it came. Nothing of it is kept, so that recordings hold looks alone.
    fn between(&self, stopped: &Stopped) -> Option<Between> {
        self.source.between(stopped)
    }

    /// What was asked for just before is still saved.
    fn close(&self) {
        self.ask();
        let threads = locked(&self.inner).close();
        self.source.close();
        let until = (self.tools.clock)() + PATIENCE;
        for thread in threads {
            thread.wait((until - (self.tools.clock)()).max(0.0));
        }
    }
}
