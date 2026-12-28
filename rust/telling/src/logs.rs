//! The logs of the core and of each plugin (design section 12.5; docs/plugins.md says what a log may keep). Follows `leafpeek/host/logs.py`.
//!
//! Each log is one file in the logs folder: `core.log` for the core, `plugins/<name>.log` for each plugin, and `overlay.log` for `leafpeek overlay`.
//! When a file would grow past its size, it becomes `.1` (the older ones move up one, and any beyond those kept is deleted) and a new one is begun.
//! Every line starts with its local time and its offset from UTC, and the home folder is written as `~`. Nothing here fails: a log that cannot be
//! written is said once, and its lines are dropped.

use std::collections::HashSet;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use files::{Files, Open, kind, said};
use python::json::repr_text;

/// Letters in one line of a log; the rest is cut.
const LONGEST: usize = 2000;
/// Letters read of a long message, and of a long traceback, to clean them.
const READ: usize = 4 * LONGEST;
const TRACE: usize = 20 * LONGEST;
/// Seconds between two tries at opening a log, or at beginning a new file, after one failed.
const RETRY: f64 = 60.0;
const ELSEWHERE: &str = "The logs are on the computer that runs LeafPeek's core.";
/// The core's log, as `place` is asked for it.
pub const CORE: &str = "core";
/// Older parts a log can have, so that those beyond a lowered setting are found.
const MOST_KEPT: usize = 20;
/// The settings `log_file_kb` and `log_files_kept`, where a host has none.
pub const SIZES: (u64, usize) = (1024, 3);

fn held<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// A time, with what the clocks on the wall are ahead of UTC there and then, in minutes.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Moment {
    /// Since 1970.
    pub seconds: f64,
    pub offset: i32,
}

impl Moment {
    /// Year, month, day, hour, minute, second and thousandth on the wall.
    fn parts(self) -> [i64; 7] {
        let millionths = ((self.seconds - self.seconds.floor()) * 1e6).round_ties_even() as i64;
        let wall = self.seconds.floor() as i64 + millionths / 1_000_000 + i64::from(self.offset) * 60;
        let (days, second) = (wall.div_euclid(86_400), wall.rem_euclid(86_400));
        // Counted from 1 March of the year 0, so that a leap day is the last of its year. 146,097 days are 400 years.
        let shifted = days + 719_468;
        let (era, day) = (shifted.div_euclid(146_097), shifted.rem_euclid(146_097));
        let year = (day - day / 1460 + day / 36_524 - day / 146_096) / 365;
        let day = day - (365 * year + year / 4 - year / 100);
        let month = (5 * day + 2) / 153;
        let (day, month) = (day - (153 * month + 2) / 5 + 1, if month < 10 { month + 3 } else { month - 9 });
        [year + era * 400 + i64::from(month <= 2), month, day, second / 3600, second / 60 % 60, second % 60, millionths % 1_000_000 / 1000]
    }

    fn ahead(self, between: &str) -> String {
        format!("{}{:02}{between}{:02}", if self.offset < 0 { '-' } else { '+' }, self.offset.abs() / 60, self.offset.abs() % 60)
    }

    /// `2026-12-08 14:03:12.345 -0500`: with the offset, so that logs of two computers can be put side by side.
    pub fn stamp(self) -> String {
        let [year, month, day, hour, minute, second, thousandth] = self.parts();
        format!("{year:04}-{month:02}-{day:02} {hour:02}:{minute:02}:{second:02}.{thousandth:03} {}", self.ahead(""))
    }

    /// `20261208-140312`, for the name of a file: Windows allows no `:` in one.
    pub fn in_a_name(self) -> String {
        let [year, month, day, hour, minute, second, _] = self.parts();
        format!("{year:04}{month:02}{day:02}-{hour:02}{minute:02}{second:02}")
    }

    /// `2026-12-08T14:03:12-05:00`
    pub fn iso(self) -> String {
        let [year, month, day, hour, minute, second, _] = self.parts();
        format!("{year:04}-{month:02}-{day:02}T{hour:02}:{minute:02}:{second:02}{}", self.ahead(":"))
    }
}

/// A path as a log writes it, with the home folder as `~`.
pub fn shown(path: &Path, home: Option<&Path>) -> String {
    let Some(home) = home else { return path.display().to_string() };
    if let Ok(rest) = path.strip_prefix(home) {
        return if rest.as_os_str().is_empty() { "~".into() } else { Path::new("~").join(rest) }.display().to_string();
    }
    let whole = path.display().to_string();
    if as_windows(&home.display().to_string()) { without_home(&whole, Some(home)) } else { whole } // the same folder in other letters
}

/// Whether a home folder is one of Windows, for which `C:\Users\One`, `c:\users\one` and `C:/Users/One` are the same.
fn as_windows(home: &str) -> bool {
    home.contains('\\') || home.chars().nth(1) == Some(':')
}

/// The length of the home folder's name at the very start of this text, 0 when it does not stand there. For one of Windows its strokes may lean either way and be
/// doubled any number of times, as in JSON or in the words of an error, and its letters be capitals or small.
fn home_at(text: &str, home: &str) -> usize {
    if !as_windows(home) {
        return if text.starts_with(home) { home.len() } else { 0 };
    }
    let (stroke, mut rest, mut left) = (['\\', '/'], text, home);
    while let Some(wanted) = left.chars().next() {
        let Some(found) = rest.chars().next() else { return 0 };
        if stroke.contains(&wanted) && stroke.contains(&found) {
            (left, rest) = (left.trim_start_matches(stroke), rest.trim_start_matches(stroke));
        } else if wanted == found || wanted.to_lowercase().eq(found.to_lowercase()) {
            (left, rest) = (left.get(wanted.len_utf8()..).unwrap_or_default(), rest.get(found.len_utf8()..).unwrap_or_default());
        } else {
            return 0;
        }
    }
    text.len() - rest.len()
}

/// A text with the home folder in it as `~`, however a home folder of Windows is written there.
pub fn without_home(text: &str, home: Option<&Path>) -> String {
    let home = home.map(|home| home.display().to_string()).unwrap_or_default();
    let home = if as_windows(&home) { home.trim_end_matches(['\\', '/']) } else { &home };
    if home.chars().count() < 2 {
        return text.to_owned();
    }
    let (mut made, mut rest) = (String::new(), text);
    while let Some(first) = rest.chars().next() {
        let (name, after) = rest.split_at(home_at(rest, home));
        let goes_on = after.chars().next().is_some_and(|next| next.is_alphanumeric() || matches!(next, '_' | '.' | '-')); // the name of another folder
        if name.is_empty() || goes_on {
            made.push(first);
            rest = rest.get(first.len_utf8()..).unwrap_or_default();
        } else {
            made.push('~');
            rest = after;
        }
    }
    made
}

/// The first line of a run: LeafPeek's version and the operating system, as `system` describes it; None for a player who is not at this computer.
/// Python's version is no longer in it.
pub fn started_line(what: &str, version: &str, system: Option<&str>) -> String {
    system.map_or_else(|| format!("{what} {version} started"), |system| format!("{what} {version} started, on {system}"))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Level {
    Debug,
    Info,
    Warning,
    Error,
    Critical,
}

impl Level {
    fn word(self) -> &'static str {
        match self {
            Self::Debug => "DEBUG",
            Self::Info => "INFO",
            Self::Warning => "WARNING",
            Self::Error => "ERROR",
            Self::Critical => "CRITICAL",
        }
    }
}

/// One line for a log.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Record {
    pub level: Level,
    /// The part of LeafPeek that says it, such as "host.plugins".
    pub part: String,
    pub text: String,
    /// More about an error, on lines of its own.
    pub trace: Option<String>,
    /// A plugin wrote it, not LeafPeek.
    pub theirs: bool,
    /// It was longer, and this is its start.
    pub cut: bool,
    /// It already stands on standard error.
    pub printed: bool,
}

impl Record {
    pub fn new(level: Level, part: &str, text: impl Into<String>) -> Self {
        Self { level, part: part.to_string(), text: text.into(), trace: None, theirs: false, cut: false, printed: false }
    }

    /// A line for a plugin's log, which writes it after the time as it is.
    pub fn plain(text: impl Into<String>, theirs: bool, cut: bool) -> Self {
        Self { theirs, cut, ..Self::new(Level::Info, "", text) }
    }

    /// LeafPeek itself broke off at this place in the code, in a thread with this name. A web page says it in the same words.
    pub fn broke(place: &str, thread: Option<&str>) -> Self {
        let text = thread.map_or_else(|| format!("LeafPeek broke at {place}."), |name| format!("LeafPeek broke at {place}. (Thread: {name})"));
        Self::new(Level::Critical, "host.logs", text)
    }
}

/// Cleans a text of what a player may not see of this computer. Follows `leafpeek.host.hide.Hide`.
pub trait Hiding: Send + Sync {
    /// What is left of the first `longest` letters, and whether there were more. `theirs` and `cut` as in a `Record`.
    fn start(&self, text: &str, theirs: bool, longest: usize, cut: bool) -> (String, bool);

    /// The text, or the start of a long one with a mark that says so.
    fn whole(&self, text: &str, longest: usize) -> String;
}

/// How the lines of a log look.
#[derive(Clone, Default)]
pub struct Lines {
    /// A plugin's log: only the time and the text.
    pub plain: bool,
    /// Leaves out what a player may not see of this computer.
    pub hide: Option<Arc<dyn Hiding>>,
    pub home: Option<PathBuf>,
}

impl Lines {
    /// `2026-12-08 14:03:12.345 -0500 WARNING engine.loop: what happened`, then any traceback on the lines after it.
    pub fn format(&self, record: &Record, when: Moment) -> String {
        let (text, cut) = match &self.hide {
            Some(hide) => hide.start(&record.text, record.theirs, READ, record.cut), // before the cut below, so that no half of a path is left
            None => (record.text.clone(), false),
        };
        let text = lines(&text).join(" ");
        let text = if cut || text.chars().count() > LONGEST { text.chars().take(LONGEST).collect::<String>() + " … (cut)" } else { text };
        let text = if self.plain { text } else { format!("{} {}: {text}", record.level.word(), record.part) };
        let text = format!("{} {text}", when.stamp());
        let trace = record.trace.as_deref().filter(|trace| !trace.is_empty());
        match &self.hide {
            Some(hide) => text + &trace.map(|trace| format!("\n{}", hide.whole(trace, TRACE))).unwrap_or_default(),
            None => without_home(&(text + &trace.map(|trace| format!("\n{trace}")).unwrap_or_default()), self.home.as_deref()),
        }
    }
}

/// `text.splitlines()`
fn lines(text: &str) -> Vec<&str> {
    let ends = ['\n', '\r', '\u{b}', '\u{c}', '\u{1c}', '\u{1d}', '\u{1e}', '\u{85}', '\u{2028}', '\u{2029}'];
    let (mut found, mut rest) = (Vec::new(), text);
    while let Some(end) = rest.find(ends) {
        let (line, after) = rest.split_at(end);
        found.push(line);
        rest = after.strip_prefix("\r\n").or_else(|| after.strip_prefix(ends)).unwrap_or_default();
    }
    if !rest.is_empty() {
        found.push(rest);
    }
    found
}

/// What `Failures` calls.
pub type SayFailure = Box<dyn Fn(&str) + Send + Sync>;

/// Says that a log cannot be written: once for all the logs of one folder.
pub struct Failures {
    told: Mutex<HashSet<PathBuf>>,
    /// Prints it, and writes it into the core's log, if that still works, as one that is printed already.
    say: SayFailure,
}

impl Failures {
    pub fn new(say: SayFailure) -> Self {
        Self { told: Mutex::default(), say }
    }

    fn say_once(&self, folder: &Path, text: &str) {
        if held(&self.told).insert(folder.to_path_buf()) {
            (self.say)(text);
        }
    }
}

/// What the logs of one program share.
#[derive(Clone)]
pub struct Around {
    pub files: Arc<dyn Files>,
    pub now: Arc<dyn Fn() -> Moment + Send + Sync>,
    /// Seconds on a clock that never goes back.
    pub clock: Arc<dyn Fn() -> f64 + Send + Sync>,
    pub failures: Arc<Failures>,
}

/// One log, written through one lock, so that two threads never write into each other's lines and only one begins a new file.
///
/// Its file is opened at the first line and stays open, so that on Windows another program that wants it for itself alone is refused, and no line is lost.
/// Others can read it meanwhile.
///
/// When renaming the full file or an older one fails (on Windows, while another program has it open), it keeps writing to the current file, tries
/// again at most once a minute, and past twice the size drops lines, with one line saying so. Any other failure to write is said once, and the lines
/// are dropped; opening is tried again at most once a minute. Once closed it writes nothing more and never opens its file again, so a thread that
/// outlives what it was writing for cannot.
pub struct LogFile {
    around: Around,
    path: PathBuf,
    /// The logs folder that it is in.
    group: PathBuf,
    most: u64,
    kept: usize,
    lines: Lines,
    state: Mutex<State>,
}

struct State {
    /// The file, from the first line on; None also after it could not be written.
    file: Option<Box<dyn Open>>,
    /// When opening, or beginning a new file, may be tried again.
    next_try: f64,
    /// Beginning a new file failed: the current file grows on, up to twice the size.
    stuck: bool,
    /// Past twice the size: said once in the file.
    dropping: bool,
    /// Closed on purpose: nothing more is written.
    shut: bool,
    /// What went wrong with the line in hand, still to be said.
    failed: Option<String>,
}

/// An error of a file, in Python's words.
struct Wrong {
    kind: &'static str,
    said: String,
}

impl Wrong {
    fn at(error: &io::Error, path: &Path) -> Self {
        Self { kind: kind(error), said: said(error, path) }
    }
}

impl LogFile {
    /// `file_kb` and `files_kept` are the settings of these names. `group`: the logs folder it is in, or None for the one that it lies in.
    pub fn new(around: Around, path: &Path, (file_kb, files_kept): (u64, usize), group: Option<&Path>, lines: Lines) -> Self {
        let group = group.or(path.parent()).unwrap_or(path).to_path_buf();
        let state = State { file: None, next_try: f64::NEG_INFINITY, stuck: false, dropping: false, shut: false, failed: None };
        Self { around, path: path.to_path_buf(), group, most: file_kb * 1024, kept: files_kept, lines, state: Mutex::new(state) }
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Writes nothing more from now on, and lets go of the file.
    pub fn close(&self) {
        let mut state = held(&self.state);
        state.shut = true;
        state.file = None;
    }

    pub fn write(&self, record: &Record) {
        let mut state = held(&self.state);
        if state.shut {
            return;
        }
        let text = self.lines.format(record, (self.around.now)()) + "\n";
        let now = (self.around.clock)();
        if let Err(error) = self.put(&mut state, &text, now) {
            state.next_try = now + RETRY; // the file is closed already
            let text = self.failed("be written", &error, "its lines are dropped until it can");
            state.failed.get_or_insert(text);
        }
        let failed = state.failed.take();
        drop(state); // what is said can end in this very log
        if let Some(text) = failed {
            self.around.failures.say_once(&self.group, &text);
        }
    }

    fn failed(&self, what: &str, error: &Wrong, then: &str) -> String {
        format!("the log {} cannot {what} ({}: {}); {then}", shown(&self.path, self.lines.home.as_deref()), error.kind, error.said)
    }

    fn put(&self, state: &mut State, text: &str, now: f64) -> Result<(), Wrong> {
        let here = |error| Wrong::at(&error, &self.path);
        let length = text.len() as u64;
        // Taken out, and put back only at the end: whatever fails before closes it
        let mut file = match state.file.take() {
            Some(file) => file,
            None if now < state.next_try => return Ok(()),
            None => {
                if let Some(folder) = self.path.parent() {
                    self.around.files.make_folders(folder).map_err(|error| Wrong::at(&error, folder))?;
                }
                self.open(false)?
            }
        };
        if file.size() > 0 && file.size() + length > self.most && (!state.stuck || now >= state.next_try) {
            file = self.begin(state, file, now)?;
        }
        if !(state.stuck && file.size() + length > 2 * self.most) {
            file.add(text.as_bytes()).map_err(here)?;
        } else if !std::mem::replace(&mut state.dropping, true) {
            let line = format!("{} LeafPeek: this log cannot begin a new file, so its lines are dropped until it can\n", (self.around.now)().stamp());
            file.add(line.as_bytes()).map_err(here)?;
        }
        state.file = Some(file);
        Ok(())
    }

    fn open(&self, anew: bool) -> Result<Box<dyn Open>, Wrong> {
        self.around.files.open(&self.path, anew).map_err(|error| Wrong::at(&error, &self.path))
    }

    /// The current file becomes `.1`, and a new one is begun; or, with no older files kept, the current one is emptied. Gives the file that is written on.
    fn begin(&self, state: &mut State, current: Box<dyn Open>, now: f64) -> Result<Box<dyn Open>, Wrong> {
        drop(current); // Windows moves no file that is open
        if self.kept > 0
            && let Err(error) = self.move_along()
        {
            (state.stuck, state.next_try) = (true, now + RETRY);
            let file = self.open(false)?;
            state.failed = Some(self.failed("begin a new file", &error, "it grows to twice its size, then its lines are dropped until it can"));
            return Ok(file);
        }
        (state.stuck, state.dropping) = (false, false);
        self.open(self.kept == 0)
    }

    fn beside(&self, end: &str) -> PathBuf {
        let mut name = self.path.clone().into_os_string();
        name.push(end);
        name.into()
    }

    /// The current file becomes `.1`, by way of `.moving`. A failure partway through puts `.moving` back as the current file, so that no line is lost
    /// and writing goes on in it; if even that fails, `.moving` is left, and the next move finishes it first.
    fn move_along(&self) -> Result<(), Wrong> {
        let (files, moving) = (&*self.around.files, self.beside(".moving"));
        if files.exists(&moving) {
            self.move_up(&moving)?; // left by a move that stopped partway: its lines are older, and it is never written over
        }
        self.rename(&self.path, &moving)?; // first, so that nothing else moves when the current file cannot
        self.move_up(&moving).inspect_err(|_| {
            let _ = files.replace(&moving, &self.path); // the first error is the one to tell
        })
    }

    /// The older files move up one, and `moving` becomes `.1`.
    fn move_up(&self, moving: &Path) -> Result<(), Wrong> {
        let files = &*self.around.files;
        for number in (self.kept + 1..=MOST_KEPT).rev() {
            let beyond = self.beside(&format!(".{number}"));
            match files.remove(&beyond) {
                Err(error) if files::meant(&error) != io::ErrorKind::NotFound => return Err(Wrong::at(&error, &beyond)),
                _ => {}
            }
        }
        for number in (1..self.kept).rev() {
            let older = self.beside(&format!(".{number}"));
            if files.exists(&older) {
                self.rename(&older, &self.beside(&format!(".{}", number + 1)))?; // over the oldest
            }
        }
        self.rename(moving, &self.beside(".1"))
    }

    fn rename(&self, from: &Path, to: &Path) -> Result<(), Wrong> {
        self.around.files.replace(from, to).map_err(|error| {
            let wrong = Wrong::at(&error, from);
            Wrong { said: format!("{} -> {}", wrong.said, repr_text(&to.to_string_lossy())), ..wrong }
        })
    }
}

/// Where the core says what happens: Python's logger "leafpeek". From information up, everything goes to the logs that are attached; warnings and errors
/// are printed as well.
pub struct Core {
    logs: Mutex<Vec<Arc<LogFile>>>,
    print: SayFailure,
}

impl Core {
    /// `print` writes a line on standard error.
    pub fn new(print: SayFailure) -> Self {
        Self { logs: Mutex::default(), print }
    }

    pub fn attach(&self, log: &Arc<LogFile>) {
        held(&self.logs).push(Arc::clone(log));
    }

    /// Undoes `attach` and closes the log.
    pub fn detach(&self, log: &Arc<LogFile>) {
        held(&self.logs).retain(|one| !Arc::ptr_eq(one, log));
        log.close();
    }

    pub fn write(&self, record: &Record) {
        if record.level >= Level::Warning && !record.printed {
            (self.print)(&record.trace.as_ref().map_or_else(|| record.text.clone(), |trace| format!("{}\n{trace}", record.text)));
        }
        let logs = held(&self.logs).clone(); // so that a log which fails can say so here
        if record.level >= Level::Info {
            logs.iter().for_each(|log| log.write(record));
        }
    }
}

/// What "Open logs" shows for the core (`CORE`) or a plugin (its name): the log, or the logs folder while the log does not exist yet, and no text. When the
/// core runs somewhere else (`folder` is None): no path, and the text to show. The error is for a name that is not a plain one: it becomes part of a
/// path, and `../../other` would lead out of the logs folder. A colon misleads on Windows: joined to a folder on drive C, `c:x` is only `x`, and `x:y`
/// names a second content of the file `x`.
pub fn place(owner: &str, folder: Option<&Path>, files: &dyn Files) -> Result<(Option<PathBuf>, &'static str), String> {
    let Some(folder) = folder.map(|folder| folder.join("logs")) else { return Ok((None, ELSEWHERE)) };
    let plain = !matches!(owner, "" | "." | "..") && !owner.contains(['/', ':']) && !(cfg!(windows) && owner.contains('\\'));
    let file = match owner {
        CORE => folder.join("core.log"),
        _ if plain => folder.join("plugins").join(format!("{owner}.log")),
        _ => return Err(format!("{} is not the name of a plugin", repr_text(owner))),
    };
    Ok((Some(if files.exists(&file) { file } else { folder }), ""))
}
