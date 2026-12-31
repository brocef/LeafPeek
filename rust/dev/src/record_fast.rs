//! `cargo dev record-fast`, for the owner alone, with the game open: a short recording with every picture of the game that the system hands over, up to 60 a second.
//! `leafpeek record` takes at most 10, one after the other.
//!
//! Making a PNG takes longer than the time between two pictures, so all of them wait in memory and are written once the capture is over. What that takes is counted
//! beforehand. The recording has the same form as any other (`frames::recording`), and lies in the data folder: it shows names and chat.
//!
//! It never asks the system for the permission to record the screen: without it, it says so and ends.
//!
//! What the system must give is `Fast`. The Mac has it by its lasting capture (`mac_dev::stream`), and Windows by one over the same session
//! with which LeafPeek reads (`rust/windows-dev/src/lasting.rs`).

use std::path::{Component, Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::Ordering;
use std::thread;

use commands::arguments::Given;
use commands::around::Around;
use commands::recordings::{printed, tools};
use engine::png_files::encoded;
use frames::recording::{Folder, Writer};
use frames::{Problem, Tools};
use picture::Pixels;
use system::{CaptureFailure, CaptureReason, GameWindow, WindowFinder};

use crate::making::Done;

/// So many copied pictures may wait until they are cut to the game's own size. On a Retina screen each has four times the game's pixels, with 4 bytes each.
pub const WAITING: usize = 8;
const WAITING_BYTES: u64 = 16;
/// Bytes of a pixel that is kept.
const BYTES: u64 = 3;
/// The recording may take this part of the memory that is free.
const PART: u64 = 4;
/// On the disk the pictures of a fight in a dark cave took a fifth of what they take in memory, and those of brighter maps up to two fifths. This part must be free before anything
/// begins.
const PACKED: u64 = 3;
/// Bytes that stay free on the disk whatever happens.
const LEFT: u64 = 1_000_000_000;
const COUNTDOWN: u32 = 5;
/// Seconds between two lines that say how it goes, and between two looks whether the window is as before.
const TOLD: f64 = 5.0;
const LOOK: f64 = 0.1;

/// What the system hands over at one moment.
pub struct Came {
    /// When it came, by the tools' clock.
    pub at: f64,
    /// So many seconds before that the screen showed it, where the system tells. Below 0, the screen shows it only later.
    pub age: Option<f64>,
    pub what: What,
}

pub enum What {
    /// The area where the game draws, at the game's own size.
    Picture(Arc<Pixels>),
    /// There was a picture, but this program was behind or could not use it, and it is gone.
    Lost,
    /// No picture: nothing changed, or the system says why there is none.
    #[cfg_attr(windows, allow(dead_code))] // Windows sends nothing then
    Nothing,
    /// The capture ended by itself.
    Ended(String),
}

/// A capture that runs until it is stopped or let go of.
pub trait Runs {
    /// The next that came, waited for so many seconds at most.
    fn next(&mut self, within: f64) -> Option<Came>;

    /// The window where it is now, or why it is no longer pictured as at the start.
    fn window(&self) -> Result<GameWindow, CaptureFailure>;

    fn stop(&self) -> Result<(), String>;
}

/// What a system must have for this.
pub trait Fast {
    /// Bytes of memory that are free; None where the system does not tell.
    fn free_memory(&self) -> Option<u64>;

    /// Bytes that can still be written into this folder; None where the system does not tell.
    fn free_disk(&self, folder: &Path) -> Option<u64> {
        _ = folder;
        None
    }

    fn start(&self, window: &GameWindow, a_second: u32) -> Result<Box<dyn Runs>, String>;
}

/// What is asked for.
#[derive(Clone, Copy)]
struct Asked {
    seconds: u32,
    a_second: u32,
}

/// How this reaches the person who records.
struct Person<'a> {
    say: &'a dyn Fn(String),
    /// Waits so many seconds, or until Ctrl+C.
    pause: &'a dyn Fn(f64),
    stops: &'a dyn Fn() -> bool,
}

enum Kind {
    Picture(Arc<Pixels>, GameWindow),
    /// It equals the one before.
    Unchanged,
    Lost,
}

struct Kept {
    at: f64,
    age: Option<f64>,
    kind: Kind,
}

pub fn run(given: &Given, around: &Around) -> Done {
    let whole = |name| given.whole(name).and_then(|number| u32::try_from(number).ok()).unwrap_or(1);
    let asked = Asked { seconds: whole("seconds"), a_second: whole("rate") };
    let name = given.text("name").unwrap_or_default();
    let path = destination(name, given.text("to"), around)?;
    let (platform, fast) = ((around.platform)()?, here::fast(around)?);
    if let Some(missing) = platform.permissions.missing() {
        return Err(missing);
    }
    around.hear_stops();
    let person = Person { say: &|line| around.out.line(line), pause: &*around.pause, stops: &|| around.asked.load(Ordering::SeqCst) };
    record(&*platform.windows, &fast, &path, asked, &tools(around, printed(&around.errors)), &person)?;
    around.out.line(format!(
        "It shows other players' names and chat: never put it into a repository. `leafpeek recording info {}` tells what it holds.",
        if given.text("to").is_some() { path.display().to_string() } else { name.to_owned() }
    ));
    Ok(0)
}

/// Where the recording goes. Its folder is there afterwards, and in no repository, however it was chosen: by `--to`, by the setting `data_folder`, by
/// `LEAFPEEK_DATA` or by a link.
fn destination(name: &str, to: Option<&str>, around: &Around) -> Result<PathBuf, String> {
    if !matches!(Path::new(name).components().collect::<Vec<_>>().as_slice(), [Component::Normal(_)]) {
        return Err(format!("{name:?} is no name for a recording. It lies in the data folder's recordings, so give a name alone. Another folder goes behind --to."));
    }
    let given = to.map_or_else(|| name.to_owned(), |to| Path::new(to).join(name).to_string_lossy().into_owned());
    let folder = |path: &Path| path.parent().unwrap_or(path).to_path_buf();
    let wanted = folder(&around.recording_there(&given).map_err(|ended| ended.0)?);
    // One that the person named must be there, so that a slip of the pen makes no new one
    if to.is_some() && !wanted.is_dir() {
        return Err(format!("There is no folder {}. Make it first.", wanted.display()));
    }
    fits_for_names(&wanted)?; // before anything is made
    let path = around.recording_path(&given).map_err(|ended| ended.0)?; // LeafPeek takes its own folder where the data folder cannot be made
    let made = folder(&path);
    fits_for_names(&made)?;
    around.shelf.files.make_folders(&made).map_err(|error| format!("The folder {} cannot be made: {error}", made.display()))?;
    fits_for_names(&made)?; // now that all of it is there, no `..` in its name leads elsewhere
    Ok(path)
}

/// The pictures show names, so they go into no repository. Of a folder that is not there yet, what is there of it decides.
fn fits_for_names(folder: &Path) -> Result<(), String> {
    let refused = |error: std::io::Error| format!("The folder {} cannot be used: {error}", folder.display());
    let folder = std::path::absolute(folder).map_err(refused)?;
    let there = folder.ancestors().find(|above| above.exists()).unwrap_or(&folder);
    let whole = there.canonicalize().map_err(refused)?;
    match whole.ancestors().find(|above| above.join(".git").exists()) {
        Some(above) => Err(format!("{} is a Git repository. The pictures show other players' names, so choose a folder outside it with --to.", above.display())),
        None => Ok(()),
    }
}

fn record(windows: &dyn WindowFinder, fast: &dyn Fast, path: &Path, asked: Asked, tools: &Tools, person: &Person) -> Result<(), String> {
    if tools.files.exists(path) {
        return Err(format!("There is a recording at {} already; choose another name.", path.display()));
    }
    let window = windows.find_game_window().map_err(|error| error.to_string())?.ok_or("The game's window was not found. Open the game first.")?;
    let most = room(&window, asked, fast.free_memory())?;
    let folder = path.parent().unwrap_or(path);
    let folder = folder.ancestors().find(|above| tools.files.exists(above)).unwrap_or(folder); // the first recording makes `recordings`
    let free = || fast.free_disk(folder);
    let on_disk = disk(most, free())?;
    let Asked { seconds, a_second } = asked;
    let (width, height) = (window.drawing.width, window.drawing.height);
    (person.say)(format!(
        "The game draws at {width} x {height}. {seconds} seconds with {a_second} pictures a second take up to {:.1} GB of memory until they are written.",
        giga(most)
    ));
    (person.say)(on_disk);
    (person.say)("Go to the game now. Ctrl+C ends the recording early, and what there is by then is kept.".to_owned());
    for left in (1..=COUNTDOWN).rev() {
        (person.say)(format!("{left} …"));
        (person.pause)(1.0);
        if (person.stops)() {
            return Err("Ended before the recording began. Nothing was written.".to_owned());
        }
    }
    let runs = fast.start(&window, a_second)?;
    let mut hearing = Hearing { runs, tools, person, window: window.clone(), begun: (tools.clock)(), last: None, bytes: 0, most, kept: Vec::new(), sure: 0 };
    let ended = hearing.until(f64::from(seconds));
    let stopped = hearing.runs.stop();
    let Hearing { kept, begun, .. } = hearing;
    (person.say)(format!("The recording ended: {ended}"));
    if let Err(why) = &stopped {
        (person.say)(format!("The system did not say that the capture stopped ({why}). Look whether it still shows its sign for screen recording once this is over."));
    }
    let Some(first) = kept.first() else {
        return Err("No picture came, so there is no recording.".to_owned());
    };
    let begun = first.at.min(begun);
    let told = Told::of(&kept);
    (person.say)(told.text());
    let notes = format!("record-fast, {a_second} pictures a second asked for. {}", told.text().replace('\n', " "));
    let whole = write(path, kept, begun, &window, &notes, tools, person, &free)
        .map_err(|problem| format!("The recording could not be written to its end: {problem}. What was written before is in {}.", path.display()))?;
    if !whole {
        (person.say)(format!("The disk is nearly full, so the rest was not written. Only {:.0} GB are left free.", giga(LEFT)));
    }
    (person.say)(format!("Saved {}", path.display()));
    Ok(())
}

fn giga(bytes: u64) -> f64 {
    bytes as f64 / 1e9
}

/// Bytes that the pictures may take. The error says how many seconds fit into a quarter of the free memory.
fn room(window: &GameWindow, Asked { seconds, a_second }: Asked, free: Option<u64>) -> Result<u64, String> {
    let free = free.ok_or("The system does not say how much memory is free, so nothing is recorded.")?;
    let pixels = u64::from(window.drawing.width) * u64::from(window.drawing.height);
    let (a_second_takes, waiting) = ((BYTES * pixels * u64::from(a_second)).max(1), WAITING as u64 * WAITING_BYTES * pixels);
    let fits = (free / PART).saturating_sub(waiting);
    let needed = u64::from(seconds) * a_second_takes;
    if needed <= fits {
        return Ok(needed);
    }
    let needs = format!(
        "{seconds} seconds with {a_second} pictures a second take {:.1} GB of memory, and only {:.1} GB, a quarter of what is free, may be used",
        giga(needed + waiting),
        giga(free / PART)
    );
    Err(match fits / a_second_takes {
        0 => format!("{needs}. Not even one second fits. Close other programs, or ask for fewer with --rate."),
        1 => format!("{needs}. One second fits: --seconds 1. Or close other programs."),
        most => format!("{needs}. {most} seconds fit: --seconds {most}. Or close other programs."),
    })
}

/// Says how much of the disk the recording may take. `most`: bytes of all its pictures in memory. The error says that there is too little room.
fn disk(most: u64, free: Option<u64>) -> Result<String, String> {
    let (most_there, usual) = (giga(most), giga(most / PACKED));
    let Some(free) = free else {
        return Ok(format!("On the disk it takes about {usual:.1} GB, and never more than {most_there:.1} GB. The system does not say how much is free there: look yourself."));
    };
    if free < most / PACKED + LEFT {
        return Err(format!(
            "On the disk it takes about {usual:.1} GB, and {:.0} GB must stay free, but only {:.1} GB are free there. Choose a folder on another disk with --to, or fewer --seconds.",
            giga(LEFT),
            giga(free)
        ));
    }
    Ok(format!("On the disk it takes about {usual:.1} GB, and never more than {most_there:.1} GB; {:.1} GB are free there.", giga(free)))
}

/// Why no more pictures are taken.
enum End {
    Time,
    Stopped,
    Full,
    Window(CaptureFailure),
    Itself(String),
}

impl std::fmt::Display for End {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Time => write!(to, "its time is over."),
            Self::Stopped => write!(to, "you stopped it."),
            Self::Full => write!(to, "the pictures have filled the memory that was set aside. More came than were asked for."),
            Self::Window(failure) => match failure.reason {
                CaptureReason::Minimized => write!(to, "the game's window was minimised."),
                CaptureReason::WindowGone => write!(to, "the game's window was closed."),
                CaptureReason::OffScreen => write!(to, "the game's window is on no screen any more."),
                CaptureReason::PermissionMissing => write!(to, "the permission to record the screen was taken back."),
                _ => write!(to, "{}.", failure.detail),
            },
            Self::Itself(why) => write!(to, "the system ended the capture ({why})."),
        }
    }
}

struct Hearing<'a> {
    runs: Box<dyn Runs>,
    tools: &'a Tools,
    person: &'a Person<'a>,
    /// As it was at the last look.
    window: GameWindow,
    begun: f64,
    last: Option<Arc<Pixels>>,
    bytes: u64,
    most: u64,
    kept: Vec<Kept>,
    /// So many of them came before a look at which the window still had its size.
    sure: usize,
}

impl Hearing<'_> {
    /// Keeps what comes in so many seconds. The system scales a window of another size into the first one, so pictures since the last look at which the window was
    /// as before are let go when it is not any more.
    fn until(&mut self, seconds: f64) -> End {
        let clock = &self.tools.clock;
        let to = self.begun + seconds;
        let (mut look, mut tell) = (self.begun + LOOK, self.begun + TOLD);
        let ended = loop {
            let now = clock();
            if (self.person.stops)() {
                break End::Stopped;
            }
            if now >= to {
                break End::Time;
            }
            if now >= tell {
                (self.person.say)(format!("{:.0} seconds: {} pictures, {:.1} GB", now - self.begun, self.pictures(), giga(self.bytes)));
                tell += TOLD;
            }
            if now >= look {
                if let Err(failure) = self.look() {
                    break End::Window(failure);
                }
                look = now + LOOK;
            }
            let within = to.min(look).min(tell) - now;
            if let Some(ended) = self.runs.next(within.max(0.0)).and_then(|came| self.keep(came)) {
                break ended;
            }
        };
        if matches!(ended, End::Time | End::Stopped) {
            // What came before the end and still waits belongs to it
            let end = to.min(clock());
            while let Some(came) = self.runs.next(0.0).filter(|came| came.at <= end) {
                if self.keep(came).is_some() {
                    break;
                }
            }
        }
        if !matches!(ended, End::Window(_)) {
            _ = self.look();
        }
        self.kept.truncate(self.sure);
        ended
    }

    fn pictures(&self) -> usize {
        self.kept.iter().filter(|kept| !matches!(kept.kind, Kind::Lost)).count()
    }

    fn look(&mut self) -> Result<(), CaptureFailure> {
        self.window = self.runs.window()?;
        self.sure = self.kept.len();
        Ok(())
    }

    /// Why this was the last.
    fn keep(&mut self, Came { at, age, what }: Came) -> Option<End> {
        let kind = match what {
            What::Picture(pixels) if self.last.as_ref() == Some(&pixels) => Kind::Unchanged,
            What::Picture(pixels) => {
                let bytes = BYTES * (pixels.width() * pixels.height()) as u64;
                if self.bytes + bytes > self.most {
                    return Some(End::Full);
                }
                self.bytes += bytes;
                self.last = Some(pixels.clone());
                Kind::Picture(pixels, self.window.clone())
            }
            What::Lost => Kind::Lost,
            What::Nothing => return None,
            What::Ended(why) => return Some(End::Itself(why)),
        };
        self.kept.push(Kept { at, age, kind });
        None
    }
}

/// What a recording holds, in numbers.
struct Told {
    seconds: f64,
    pictures: usize,
    unchanged: usize,
    lost: usize,
    /// The longest time between two pictures.
    gap: f64,
    /// The ages that the system told, the smallest first.
    ages: Vec<f64>,
}

impl Told {
    fn of(kept: &[Kept]) -> Self {
        let count = |wanted: fn(&Kind) -> bool| kept.iter().filter(|one| wanted(&one.kind)).count();
        let (unchanged, lost) = (count(|kind| matches!(kind, Kind::Unchanged)), count(|kind| matches!(kind, Kind::Lost)));
        let times: Vec<f64> = kept.iter().filter(|one| !matches!(one.kind, Kind::Lost)).map(|one| one.at).collect();
        let gap = times.iter().zip(times.iter().skip(1)).map(|(one, next)| next - one).fold(0.0, f64::max);
        let seconds = times.first().zip(times.last()).map_or(0.0, |(first, last)| last - first);
        let mut ages: Vec<f64> = kept.iter().filter_map(|one| one.age).collect();
        ages.sort_by(f64::total_cmp);
        Self { seconds, pictures: times.len(), unchanged, lost, gap, ages }
    }

    fn text(&self) -> String {
        let Self { seconds, pictures, unchanged, lost, gap, ages } = self;
        let a_second = if *seconds > 0.0 { (pictures.saturating_sub(1)) as f64 / seconds } else { 0.0 };
        let age = match (ages.get(ages.len() / 2), ages.last()) {
            (Some(middle), Some(most)) => format!("They came {:.0} ms after the screen showed them (the middle one; {:.0} ms at most).", 1000.0 * middle, 1000.0 * most),
            _ => "The system did not say when the screen showed them.".to_owned(),
        };
        format!(
            "{pictures} pictures in {seconds:.1} seconds, {a_second:.1} a second; {unchanged} of them equal the one before.\nLost, since this program was behind or could not use them: {lost}. The longest time \
             between two pictures: {:.0} ms.\n{age}",
            1000.0 * gap
        )
    }
}

/// Writes the recording. Several pictures are packed at once, and written in their order. Whether all of it fitted on the disk: `free` tells how much is left there.
#[allow(clippy::too_many_arguments)]
fn write(path: &Path, kept: Vec<Kept>, begun: f64, window: &GameWindow, notes: &str, tools: &Tools, person: &Person, free: &dyn Fn() -> Option<u64>) -> Result<bool, Problem> {
    let at_once = thread::available_parallelism().map_or(1, |all| (all.get() / 2).clamp(1, 8));
    let (all, mut done, mut tell) = (kept.len(), 0, (tools.clock)() + TOLD);
    (person.say)("Writing them now. A second Ctrl+C would lose what is not written yet.".to_owned());
    let mut writer = Writer::new(tools, path, notes, Some(begun), Folder::New)?;
    writer.window_found(window, Some(begun))?;
    let (mut kept, mut lost) = (kept.into_iter().peekable(), Lost::default());
    while kept.peek().is_some() {
        if free().is_some_and(|free| free < LEFT) {
            lost.note(&writer)?;
            writer.note("the disk was nearly full, so the rest was not written", None)?;
            writer.close()?;
            return Ok(false);
        }
        let some: Vec<Kept> = kept.by_ref().take(at_once).collect();
        done += some.len();
        let packed: Vec<Option<Result<Vec<u8>, String>>> = thread::scope(|scope| {
            let pack = |one: &'_ Kept| match &one.kind {
                Kind::Picture(pixels, _) => {
                    let pixels = pixels.clone();
                    Some(scope.spawn(move || encoded(&pixels)))
                }
                Kind::Unchanged | Kind::Lost => None,
            };
            let threads: Vec<_> = some.iter().map(pack).collect();
            threads.into_iter().map(|thread| thread.map(|thread| thread.join().unwrap_or_else(|_| Err("the packing broke off".to_owned())))).collect()
        });
        for (Kept { at, age, kind }, png) in some.into_iter().zip(packed) {
            if !matches!(kind, Kind::Lost) {
                lost.note(&writer)?;
            }
            match (kind, png) {
                (Kind::Picture(_, window), Some(png)) => writer.packed(png, at, &window, age)?,
                (Kind::Lost, _) => lost.add(at),
                _ => writer.unchanged(at, age)?,
            }
        }
        if (tools.clock)() >= tell {
            (person.say)(format!("{done} of {all}"));
            tell = (tools.clock)() + TOLD;
        }
    }
    lost.note(&writer)?;
    writer.close().map(|()| true)
}

/// Pictures that were lost one after the other.
#[derive(Default)]
struct Lost {
    count: usize,
    from: f64,
}

impl Lost {
    fn add(&mut self, at: f64) {
        if self.count == 0 {
            self.from = at;
        }
        self.count += 1;
    }

    fn note(&mut self, writer: &Writer) -> Result<(), Problem> {
        let Self { count, from } = std::mem::take(self);
        let pictures = if count == 1 { "1 picture was".to_owned() } else { format!("{count} pictures were") };
        if count == 0 { Ok(()) } else { writer.note(&format!("{pictures} lost here, since the computer was behind; the game itself went on"), Some(from)) }
    }
}

#[cfg(target_os = "macos")]
mod here {
    use std::sync::mpsc::{Receiver, channel};
    use std::time::Duration;

    use mac_dev::grab::Shot;
    use mac_dev::stream::{Lasting, Sign, Taken, Word};
    use system::Clock;

    use super::*;

    pub struct Mac(Clock);

    pub fn fast(around: &Around) -> Result<Mac, String> {
        Ok(Mac(around.clock.clone()))
    }

    impl Fast for Mac {
        fn free_memory(&self) -> Option<u64> {
            mac_dev::memory::free()
        }

        fn free_disk(&self, folder: &Path) -> Option<u64> {
            mac_dev::disk::free(folder)
        }

        fn start(&self, window: &GameWindow, a_second: u32) -> Result<Box<dyn Runs>, String> {
            let (to, signs) = channel();
            Ok(Box::new(Lasts { capture: Lasting::start(window, a_second, WAITING, self.0.clone(), to)?, signs }))
        }
    }

    /// `cut` gives the area where the game draws.
    pub fn came(Sign { at, word, picture, age, .. }: Sign, cut: impl FnOnce(&Shot) -> Option<Arc<Pixels>>) -> Came {
        let what = match (word, picture) {
            (Word::Ended(why), _) => What::Ended(why),
            // One that cannot be cut has another size than was asked for
            (_, Some(Taken { shot, place: _place })) => cut(&shot).map_or(What::Lost, What::Picture),
            // It was new, and yet it was not copied: no place was free, or its pixels are arranged in another way than was asked for
            (Word::New, None) => What::Lost,
            _ => What::Nothing,
        };
        Came { at, age, what }
    }

    struct Lasts {
        capture: Lasting,
        signs: Receiver<Sign>,
    }

    impl Runs for Lasts {
        fn next(&mut self, within: f64) -> Option<Came> {
            let sign = self.signs.recv_timeout(Duration::try_from_secs_f64(within).unwrap_or_default()).ok()?;
            Some(came(sign, |shot| self.capture.frame(shot).ok().map(|frame| frame.pixels().clone())))
        }

        fn window(&self) -> Result<GameWindow, CaptureFailure> {
            self.capture.window()
        }

        fn stop(&self) -> Result<(), String> {
            self.capture.stop()
        }
    }
}

#[cfg(windows)]
mod here {
    use std::time::Duration;

    use system::Clock;
    use windows_dev::lasting::{Lasting, Next};

    use super::*;

    pub struct Windows(Clock);

    pub fn fast(around: &Around) -> Result<Windows, String> {
        Ok(Windows(around.clock.clone()))
    }

    impl Fast for Windows {
        fn free_memory(&self) -> Option<u64> {
            windows_dev::memory::free()
        }

        fn free_disk(&self, folder: &Path) -> Option<u64> {
            windows_dev::disk::free(folder)
        }

        fn start(&self, window: &GameWindow, a_second: u32) -> Result<Box<dyn Runs>, String> {
            Ok(Box::new(Lasts(windows_dev::lasting(window, a_second, self.0.clone())?)))
        }
    }

    struct Lasts(Lasting);

    impl Runs for Lasts {
        fn next(&mut self, within: f64) -> Option<Came> {
            let next = self.0.next(Duration::try_from_secs_f64(within).unwrap_or_default())?;
            let (at, what) = match next {
                Next::Picture(at, pixels) => (at, What::Picture(Arc::new(pixels))),
                Next::Lost(at) => (at, What::Lost),
                Next::Ended(why) => (0.0, What::Ended(why)),
            };
            Some(Came { at, age: None, what })
        }

        fn window(&self) -> Result<GameWindow, CaptureFailure> {
            self.0.window()
        }

        fn stop(&self) -> Result<(), String> {
            self.0.stop();
            Ok(())
        }
    }
}

#[cfg(not(any(target_os = "macos", windows)))]
mod here {
    use super::*;

    pub enum None {}

    pub fn fast(_: &Around) -> Result<None, String> {
        Err("record-fast works on a Mac and on Windows alone.".to_owned())
    }

    impl Fast for None {
        fn free_memory(&self) -> Option<u64> {
            match *self {}
        }

        fn start(&self, _: &GameWindow, _: u32) -> Result<Box<dyn Runs>, String> {
            match *self {}
        }
    }
}

#[cfg(test)]
mod tests;
