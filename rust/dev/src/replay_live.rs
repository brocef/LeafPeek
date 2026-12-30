//! `cargo dev replay-live`: plays a recording to the real `leafpeek run` as if the game ran, and tells how fast LeafPeek was, what it missed, and whether it counted
//! the same as a run that sees each look at leisure.
//!
//! The run has a folder of its own, which goes away with it, a made game in place of the window (`game`), no web site and nothing over the game. All else is what
//! a player has: the engine, the host, the page, and each plugin as a program of its own. What is printed are numbers alone, never a name or a text.
//!
//! It is the best case: neither the game nor the system's own work for each picture takes any time from the processor here.

mod counted;
pub mod game;
mod told;

use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::{Arc, Mutex, PoisonError, Weak};
use std::time::Duration;

use commands::arguments::Given;
use commands::around::{Around, Ended, Print};
use commands::{computer, program, run, words};
use engine::subscriptions::Subscription;
use frames::clips::Clips;
use frames::replay::made_on;
use host::core::Host;
use host::joining::Reader;
use server::quiet_server::QuietServer;
use system::web::{Answer, Web};
use system::{Platform, System};
use types::Object;

use crate::making::Done;
use crate::plugin_program;
use counted::{Counted, KINDS};
use game::{Allowed, Asked, Film, Game, Handover, Leisure, TAIL};

/// Looks a second at leisure: as many as LeafPeek has at each setting above.
const LOOKS: &str = "5";
/// The buttons of the Progression Tracker that begin a session and end it, which a player presses. They are pressed so many seconds before the game goes on, and
/// after its end.
const BEGIN: (&str, f64) = ("Start session", 0.5);
const END: (&str, f64) = ("End", 0.5);
/// How often the engine is looked at, to see when a picture was read. It is asked for two addresses each time, which costs next to nothing.
const WATCH: Duration = Duration::from_millis(1);
/// So often in between, the memory is asked for.
const MEMORY: u32 = 100;

/// When a picture's readings were there to be shown.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Seen {
    at: f64,
    /// When the picture was asked for: by this the engine names it.
    picture: f64,
    look: bool,
}

/// What a run left behind.
#[derive(Default)]
struct Played {
    asked: Vec<Asked>,
    seen: Vec<Seen>,
    counted: Counted,
    /// Seconds from the game's beginning to its end, and what the processor worked for this program in them.
    span: f64,
    worked: Option<f64>,
    /// The same for the plugins, from their start to their end.
    plugins: Option<f64>,
    /// Bytes at most, beside the film.
    memory: Option<u64>,
    /// Lines that LeafPeek printed as errors.
    errors: usize,
}

struct Wanted<'a> {
    setting: &'a str,
    /// The plugins that run; None for those that a player has at first.
    plugins: Option<Vec<&'a str>>,
    windows: bool,
}

pub fn run(given: &Given, around: &Around) -> Done {
    let text = |name| given.text(name).unwrap_or_default();
    let setting = checked_setting(text("setting"))?;
    let plugins = given.text("plugins").map(named).transpose()?;
    let speed = given.number("speed").or(given.whole("speed").map(|speed| speed as f64)).unwrap_or(1.0);
    if !(0.1..=10.0).contains(&speed) {
        return Err("--speed must be from 0.1 to 10".to_owned());
    }
    let path = around.recording_there(text("recording")).map_err(|ended| ended.0)?;
    let files = &*around.shelf.files;
    let system = made_on(files, &path).map_err(|_| "There is no recording of this name.".to_owned())?;
    around.out.line("Unpacking the pictures …");
    let film = Arc::new(Film::read(files, &path, here::free_memory().map_or(u64::MAX, |free| free / 2))?);
    let handover = handover(given.text("handover"), system, &film)?;
    around.out.line(format!("Playing {:.0} seconds as if the game ran …", film.length() / speed));
    let temporary = std::env::temp_dir();
    around.out.line(format!("Ctrl+C ends it in order. A second one would leave a folder leafpeek-replay-… in {}, which can hold pictures with names.", temporary.display()));
    let wanted = Wanted { setting, plugins, windows: system == Some(System::Windows) };
    let Some(live) = play(&film, Goes::On(speed, handover.clone()), &wanted, &around.errors)? else { return Err("Ended before the recording was over, as you asked.".to_owned()) };
    around.out.line(told::speed(&film, &live, &told::Set { setting, handover: handover.text(), speed }));
    around.out.line(format!("\nPlaying {:.0} seconds again, with each look at leisure, to compare …", film.length()));
    let slow = Wanted { setting: LOOKS, ..wanted };
    let Some(leisure) = play(&film, Goes::AtLeisure, &slow, &around.errors)? else { return Err("Ended before it could be compared, as you asked.".to_owned()) };
    around.out.line(counted::compared(&live.counted, &leisure.counted));
    Ok(0)
}

fn checked_setting(setting: &str) -> Result<&str, String> {
    let fits = setting.parse::<i64>().is_ok_and(|number| number == -1 || (1..=20).contains(&number));
    if fits { Ok(setting) } else { Err("--setting must be a whole number from 1 to 20, or -1 for no limit".to_owned()) }
}

fn named(list: &str) -> Result<Vec<&'static str>, String> {
    let one =
        |name: &str| plugin_program::NAMES.into_iter().find(|own| *own == name).ok_or_else(|| format!("--plugins names {name:?}; there are {}", plugin_program::NAMES.join(", ")));
    list.split(',').map(str::trim).filter(|name| !name.is_empty() && *name != "none").map(one).collect()
}

/// `asked`: the word behind `--handover`. Without one it is that of the computer that the recording was made on.
fn handover(asked: Option<&str>, system: Option<System>, film: &Film) -> Result<Handover, String> {
    match asked {
        Some("none") => Ok(Handover::none()),
        Some("measured") => Ok(Handover::measured(film)),
        None if system == Some(System::Windows) => Ok(Handover::fixed(0.003)),
        None => Ok(Handover::mac()),
        Some(other) => {
            let milliseconds = other.strip_prefix("fixed:").and_then(|number| number.parse::<f64>().ok()).filter(|number| (0.0..=1000.0).contains(number));
            Ok(Handover::fixed(milliseconds.ok_or("--handover must be none, measured, or fixed: and up to 1000 milliseconds, such as fixed:85")? / 1000.0))
        }
    }
}

/// A folder in the computer's own place for such, which goes away with this. Where it cannot, that is said, since it can hold pictures with names.
struct Folder(PathBuf, Print);

impl Folder {
    fn new(says: Print) -> Result<Self, String> {
        static NUMBER: AtomicU32 = AtomicU32::new(0);
        let name = format!("leafpeek-replay-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed));
        let path = std::env::temp_dir().canonicalize().map_err(|error| error.to_string())?.join(name);
        std::fs::create_dir(&path).map_err(|error| format!("no folder for the replay could be made: {error}"))?;
        Ok(Self(path, says))
    }

    fn write(&self, name: &str, text: &str) -> Result<(), String> {
        let path = self.0.join(name);
        let written = path.parent().map_or(Ok(()), std::fs::create_dir_all).and_then(|()| std::fs::write(&path, text));
        written.map_err(|error| format!("the replay's settings could not be written: {error}"))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        if let Err(error) = std::fs::remove_dir_all(&self.0) {
            self.1.line(format!("The replay's folder could not be deleted ({error}). It can hold pictures with names, so delete it yourself: {}", self.0.display()));
        }
    }
}

struct NoWeb;

impl Web for NoWeb {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("a replay asks no web site".to_owned())
    }
}

/// Waits so many seconds, or until this is set.
fn wait(seconds: f64, asked: &AtomicBool) {
    let begun = std::time::Instant::now();
    while !asked.load(Ordering::SeqCst) {
        let left = seconds - begun.elapsed().as_secs_f64();
        if left <= 0.0 {
            break;
        }
        std::thread::sleep(Duration::from_secs_f64(left.min(0.05)));
    }
}

/// How the game goes on.
enum Goes {
    /// By itself, so many times as fast as the clock, with pictures that take a time to come.
    On(f64, Handover),
    /// From one look to the next, once LeafPeek is done.
    AtLeisure,
}

/// Runs LeafPeek with this film for its whole length. None when it was asked to stop before.
fn play(film: &Arc<Film>, goes: Goes, wanted: &Wanted, says: &Print) -> Result<Option<Played>, String> {
    let folder = Folder::new(says.clone())?;
    let letters = if wanted.windows { "windows" } else { "crossover" };
    folder.write("settings/core.yaml", &format!("pictures_per_second: {}\nfont_set: {letters}\n", wanted.setting))?;
    for name in plugin_program::NAMES {
        if let Some(plugins) = &wanted.plugins {
            folder.write(&format!("settings/plugins/{name}.yaml"), &format!("started: {}\n", plugins.contains(&name)))?;
        }
    }
    let asked: &'static AtomicBool = Box::leak(Box::new(AtomicBool::new(false)));
    let errors = Arc::new(Mutex::new(Vec::<String>::new()));
    let mut around = computer::around();
    let sleeps = Box::new(|seconds: f64| std::thread::sleep(Duration::try_from_secs_f64(seconds).unwrap_or_default()));
    let game = Arc::new(match goes {
        Goes::On(speed, handover) => Game::new(film.clone(), handover, speed, around.clock.clone(), sleeps),
        Goes::AtLeisure => {
            let clock = Arc::new(Leisure::new(around.clock.clone()));
            let here = clock.clone();
            around.clock = Arc::new(move || here.now());
            Game::at_leisure(film.clone(), clock)
        }
    });
    let (shown, says) = (game.clone(), errors.clone());
    around.platform = Box::new(move || {
        Ok(Platform { windows: shown.clone(), frames: shown.clone(), permissions: Arc::new(Allowed), overlay: || Err("a replay draws nothing over a game".to_owned()) })
    });
    around.out = Print(Arc::new(|_| ()));
    around.errors = Print(Arc::new(move |text| says.lock().unwrap_or_else(PoisonError::into_inner).push(text.to_owned())));
    (around.leafpeek, around.home) = (folder.0.clone(), folder.0.clone());
    around.environment.retain(|(name, _)| !name.to_string_lossy().starts_with("LEAFPEEK_"));
    (around.web, around.opener, around.asked, around.alone) = (Arc::new(NoWeb), None, asked, false);
    around.pause = Arc::new(move |seconds| wait(seconds, asked));

    let (memory, programs) = (here::used_memory(), here::programs_time());
    let given = words::program(program::VERSION).parse(&["run", "--port", "0"].map(str::to_owned), 80).map_err(|exit| exit.errors)?;
    let server = QuietServer::bound(&*around.ports, 0, Vec::new()).map_err(|error| error.to_string())?;
    let mut watching = None;
    let code = run::run_told(&given, &around, server, false, |host, reader| {
        let events = reader.engine.subscribe(KINDS);
        let watch = Watch {
            host: Arc::downgrade(host),
            reader: Arc::downgrade(reader),
            events: events.clone(),
            game: game.clone(),
            film: film.clone(),
            asked,
            clock: around.clock.clone(),
        };
        watching = std::thread::Builder::new().name("replay watching".to_owned()).spawn(move || watch.until_the_end()).ok().map(|thread| (thread, events));
    });
    asked.store(true, Ordering::SeqCst); // also when LeafPeek did not even start
    let errors = std::mem::take(&mut *errors.lock().unwrap_or_else(PoisonError::into_inner));
    if let Err(Ended(why)) = code {
        return Err(format!("LeafPeek did not run: {why}"));
    }
    let (thread, events) = watching.ok_or("nobody could watch the replay")?;
    let (mut played, whole) = thread.join().map_err(|_| "the watching of the replay broke off".to_owned())?;
    if !whole {
        return Ok(None);
    }
    played.counted.events(&events.poll());
    played.counted.folder(&folder.0)?;
    played.asked = game.asked();
    played.errors = errors.len();
    played.plugins = here::programs_time().zip(programs).map(|(after, before)| after - before);
    played.memory = played.memory.zip(memory).map(|(most, before)| most.saturating_sub(before));
    Ok(Some(played))
}

/// Looks at the engine from beside it, and ends the run with the film.
struct Watch {
    /// Neither is held, since the run ends them itself.
    host: Weak<Host>,
    reader: Weak<Reader<Clips>>,
    events: Arc<Subscription>,
    game: Arc<Game>,
    film: Arc<Film>,
    asked: &'static AtomicBool,
    clock: system::Clock,
}

impl Watch {
    fn press(&self, button: &str) {
        if let Some(host) = self.host.upgrade() {
            _ = host.send(&Object::new().with("type", "click").with("plugin", "progression_tracker").with("id", button).into()); // where it does not run, there is no session
        }
    }

    /// What was seen, and whether the film came to its end.
    fn until_the_end(self) -> (Played, bool) {
        let (mut played, mut last, mut turn) = (Played::default(), None, 0_u32);
        let mut begun: Option<(f64, Option<f64>)> = None;
        let mut presses = [(BEGIN.0, -BEGIN.1), (END.0, self.film.length() + END.1)].into_iter().peekable();
        while !self.asked.load(Ordering::SeqCst) {
            let moment = self.game.moment().unwrap_or(f64::NEG_INFINITY);
            if let Some((button, _)) = presses.next_if(|(_, at)| moment >= *at) {
                self.press(button);
            }
            if moment >= 0.0 && begun.is_none() {
                begun = Some(((self.clock)(), here::processor_time()));
            }
            if let Some(reader) = self.reader.upgrade() {
                let (_, showing) = reader.engine.state().both();
                if let Some(picture) = showing.picture_time.filter(|picture| last != Some(*picture)) {
                    last = Some(picture);
                    played.seen.push(Seen { at: (self.clock)(), picture, look: showing.look });
                }
            }
            if turn.is_multiple_of(MEMORY) {
                played.memory = played.memory.max(here::used_memory());
                played.counted.events(&self.events.poll());
            }
            if moment >= self.film.length() + TAIL {
                if let Some((from, worked)) = begun {
                    played.span = (self.clock)() - from;
                    played.worked = here::processor_time().zip(worked).map(|(after, before)| after - before);
                }
                self.asked.store(true, Ordering::SeqCst);
                return (played, true);
            }
            turn = turn.wrapping_add(1);
            std::thread::sleep(WATCH);
        }
        (played, false)
    }
}

/// What a system tells of this program's work.
#[cfg(target_os = "macos")]
pub mod here {
    pub fn free_memory() -> Option<u64> {
        mac_dev::memory::free()
    }

    pub fn used_memory() -> Option<u64> {
        mac_dev::memory::used()
    }

    pub fn processor_time() -> Option<f64> {
        Some(mac_dev::stream::processor_time())
    }

    pub fn programs_time() -> Option<f64> {
        Some(mac_dev::stream::programs_time())
    }
}

#[cfg(windows)]
pub mod here {
    pub use windows_dev::memory::{free as free_memory, used as used_memory};
    pub use windows_dev::work::{processor_time, programs_time};
}

#[cfg(not(any(target_os = "macos", windows)))]
pub mod here {
    pub fn free_memory() -> Option<u64> {
        None
    }

    pub fn used_memory() -> Option<u64> {
        None
    }

    pub fn processor_time() -> Option<f64> {
        None
    }

    pub fn programs_time() -> Option<f64> {
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn what_cannot_be_played_is_refused() {
        for setting in ["0", "21", "-2", "auto", ""] {
            assert!(checked_setting(setting).is_err(), "{setting}");
        }
        assert!(["1", "10", "20", "-1"].into_iter().all(|setting| checked_setting(setting).is_ok()));
        assert_eq!(named("debugger, market_analyzer"), Ok(vec!["debugger", "market_analyzer"]));
        assert_eq!(named("none"), Ok(Vec::new()));
        assert!(named("debuger").is_err_and(|why| why.contains("party_quester")));
    }

    #[test]
    fn a_folder_that_stays_behind_is_named() {
        let said = Arc::new(Mutex::new(String::new()));
        let to = said.clone();
        let says = Print(Arc::new(move |text| to.lock().unwrap_or_else(PoisonError::into_inner).push_str(text)));
        let folder = Folder::new(says.clone()).unwrap_or_else(|why| unreachable!("{why}"));
        let path = folder.0.clone();
        drop(folder);
        assert!(!path.exists() && said.lock().is_ok_and(|said| said.is_empty()));
        // A file in its place cannot be deleted as a folder
        assert!(std::fs::write(&path, "").is_ok());
        drop(Folder(path.clone(), says));
        assert!(said.lock().is_ok_and(|said| said.contains("delete it yourself") && said.contains(&path.display().to_string())));
        assert!(std::fs::remove_file(path).is_ok());
    }

    #[test]
    fn the_handover_is_that_of_the_system_unless_one_is_asked_for() {
        let film = Film { pictures: Vec::new(), shows: Vec::new(), took: vec![0.07, 0.09] };
        let of = |asked, system| handover(asked, system, &film).map(|handover| handover.text());
        assert_eq!(of(None, Some(System::Mac)), Ok("60 to 110 ms".to_owned()));
        assert_eq!(of(Some("measured"), Some(System::Mac)), Ok("70 to 90 ms".to_owned()));
        assert_eq!(of(None, Some(System::Windows)), Ok("3 ms".to_owned()));
        assert_eq!(of(Some("fixed:85"), Some(System::Windows)), Ok("85 ms".to_owned()));
        assert_eq!(of(Some("none"), None), Ok("none".to_owned()));
        assert!(["fixed", "fixed:-1", "fixed:x", "85"].into_iter().all(|asked| of(Some(asked), None).is_err()));
    }
}
