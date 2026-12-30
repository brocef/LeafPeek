//! On a made clock, with a made capture and files in memory: nothing here asks the system for a picture.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use std::cell::{Cell, RefCell};
use std::collections::VecDeque;
use std::rc::Rc;
use std::sync::Mutex;

use files::{Files, Memory};
use frames::recording::read_entries;
use frames::replay::load_pixels;
use frames::{Local, Program};
use system::{Rect, Size};
use types::Json;

use super::*;

const PATH: &str = "/data/recordings/fast";
/// A picture has 4 x 3 pixels.
const PICTURE: u64 = 3 * 12;
const PLENTY: u64 = 1 << 40;

fn window(left: f64) -> GameWindow {
    let screen = Rect { x: left, y: 20.0, width: 4.0, height: 3.0 };
    GameWindow { id: 7, owner: String::new(), title: String::new(), screen, drawing: Size { width: 4, height: 3 }, frame: None }
}

fn pixels(value: u8) -> Pixels {
    Pixels::new(3, 4, (0..12).map(|at| [value, at, 2]).collect()).unwrap()
}

/// What the made capture does from one moment on.
#[derive(Clone)]
enum Does {
    Picture(u8),
    /// One that takes so many seconds to cut, while others come.
    Slow(u8, f64),
    Lost,
    Nothing,
    Ends,
    /// Ctrl+C.
    Stop,
    /// From now on the window is elsewhere, or cannot be pictured any more.
    Moves(f64),
    Fails(CaptureReason),
}

struct Made {
    time: Arc<Mutex<f64>>,
    free: Option<u64>,
    /// What is free on the disk at each question; the last one stays.
    disk: RefCell<VecDeque<Option<u64>>>,
    /// Seconds after the start, in their order.
    plan: Vec<(f64, Does)>,
    stop: Rc<Cell<bool>>,
    started: Rc<Cell<usize>>,
    stopped: Rc<Cell<usize>>,
    said: RefCell<Vec<String>>,
    tools: Tools,
    files: Arc<Memory>,
}

struct Running {
    time: Arc<Mutex<f64>>,
    from: f64,
    plan: VecDeque<(f64, Does)>,
    window: Result<GameWindow, CaptureReason>,
    stop: Rc<Cell<bool>>,
    stopped: Rc<Cell<usize>>,
}

impl Made {
    fn new(plan: Vec<(f64, Does)>) -> Self {
        let (time, files) = (Arc::new(Mutex::new(100.0)), Arc::new(Memory::new(|| 0.0)));
        let clock = time.clone();
        let local = || Local { written: "2026-12-28T20:15:30+09:00".to_owned(), stamp: String::new(), microsecond: 0 };
        let program = Program { version: "0.4.0".to_owned(), platform: "mac".to_owned(), os: "a test".to_owned() };
        let clock = Arc::new(move || *clock.lock().unwrap());
        let tools = Tools { files: files.clone(), log: engine::Log::default(), clock, local: Arc::new(local), program: Arc::new(program) };
        Self {
            time,
            free: Some(PLENTY),
            disk: RefCell::new([Some(PLENTY)].into()),
            plan,
            stop: Rc::default(),
            started: Rc::default(),
            stopped: Rc::default(),
            said: RefCell::default(),
            tools,
            files,
        }
    }

    fn records(&self, seconds: u32, a_second: u32) -> Result<(), String> {
        let pause = |seconds: f64| *self.time.lock().unwrap() += seconds;
        let person = Person { say: &|line| self.said.borrow_mut().push(line), pause: &pause, stops: &|| self.stop.get() };
        record(&Game, self, Path::new(PATH), Asked { seconds, a_second }, &self.tools, &person)
    }

    fn said(&self) -> String {
        self.said.borrow().join("\n")
    }

    /// The recording's entries behind its header.
    fn entries(&self) -> Vec<Json> {
        read_entries(&*self.files, Path::new(PATH)).skip(1).map(Result::unwrap).collect()
    }

    /// Of each entry its time in thousandths of a second and its kind; of a picture its first value too.
    fn holds(&self) -> Vec<(i64, String)> {
        let one = |entry: &Json| {
            let kind = entry.get("type").and_then(Json::text).unwrap();
            let value = (kind == "frame").then(|| load_pixels(&*self.files, Path::new(PATH), entry).unwrap().view().row(0)[0][0]);
            let time = (1000.0 * entry.get("t").and_then(Json::number).unwrap()).round() as i64;
            (time, value.map_or_else(|| kind.to_owned(), |value| format!("{kind} {value}")))
        };
        self.entries().iter().map(one).collect()
    }
}

/// The game's window, before anything is captured.
struct Game;

impl WindowFinder for Game {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window(10.0)))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }
}

impl Fast for Made {
    fn free_memory(&self) -> Option<u64> {
        self.free
    }

    fn free_disk(&self, _: &Path) -> Option<u64> {
        let mut disk = self.disk.borrow_mut();
        if disk.len() > 1 { disk.pop_front().flatten() } else { disk.front().copied().flatten() }
    }

    fn start(&self, window: &GameWindow, _: u32) -> Result<Box<dyn Runs>, String> {
        self.started.set(self.started.get() + 1);
        let (time, from) = (self.time.clone(), *self.time.lock().unwrap());
        let (stop, stopped) = (self.stop.clone(), self.stopped.clone());
        Ok(Box::new(Running { time, from, plan: self.plan.clone().into(), window: Ok(window.clone()), stop, stopped }))
    }
}

impl Running {
    /// What happens to the window happens at its time, whether or not somebody listens.
    fn goes_on(&mut self, now: f64) {
        while let Some((at, does)) = self.plan.front() {
            match does {
                _ if self.from + at > now => break,
                Does::Stop => self.stop.set(true),
                Does::Moves(left) => self.window = Ok(window(*left)),
                Does::Fails(reason) => self.window = Err(*reason),
                _ => break,
            }
            self.plan.pop_front();
        }
    }
}

impl Runs for Running {
    fn next(&mut self, within: f64) -> Option<Came> {
        let time = self.time.clone();
        let mut now = time.lock().unwrap();
        self.goes_on(*now);
        let until = *now + within;
        let at = self.plan.front().map(|(at, _)| self.from + at).filter(|at| *at <= until);
        let Some(at) = at else {
            *now = until;
            return None;
        };
        *now = now.max(at);
        let what = match self.plan.front()?.1 {
            Does::Picture(value) => What::Picture(Arc::new(pixels(value))),
            Does::Slow(value, seconds) => {
                *now += seconds;
                What::Picture(Arc::new(pixels(value)))
            }
            Does::Lost => What::Lost,
            Does::Nothing => What::Nothing,
            Does::Ends => What::Ended("a made end".to_owned()),
            Does::Stop | Does::Moves(_) | Does::Fails(_) => {
                self.goes_on(at);
                return None;
            }
        };
        self.plan.pop_front();
        Some(Came { at, age: matches!(what, What::Picture(_)).then_some(0.0125), what })
    }

    fn window(&self) -> Result<GameWindow, CaptureFailure> {
        self.window.clone().map_err(|reason| CaptureFailure::new(reason, "the window has another size now"))
    }

    fn stop(&self) -> Result<(), String> {
        self.stopped.set(self.stopped.get() + 1);
        Ok(())
    }
}

/// 60 a second, each another than the one before.
fn sixty(count: usize) -> Vec<(f64, Does)> {
    (0..count).map(|number| ((number + 1) as f64 / 60.0, Does::Picture(number as u8))).collect()
}

fn frames(all: &[(i64, String)]) -> usize {
    all.iter().filter(|(_, kind)| kind.starts_with("frame")).count()
}

#[test]
fn each_picture_is_kept_as_it_was_with_its_time_and_its_age() {
    let made = Made::new(sixty(200));
    made.records(3, 60).unwrap();
    let entries = made.entries();
    assert_eq!(entries.len(), 181); // the window, and three seconds of pictures
    let begun = entries[0].get("t").and_then(Json::number).unwrap();
    assert_eq!(begun, 0.0);
    for (number, entry) in entries[1..].iter().enumerate() {
        assert_eq!(load_pixels(&*made.files, Path::new(PATH), entry).unwrap(), pixels(number as u8));
        let number_of = |name: &str| entry.get(name).and_then(Json::number).unwrap();
        assert!((number_of("t") - (number + 1) as f64 / 60.0).abs() < 1e-4 && number_of("age") == 0.0125, "{entry:?}");
    }
    assert_eq!((made.started.get(), made.stopped.get()), (1, 1));
    let said = made.said();
    assert!(said.contains("180 pictures in 3.0 seconds, 60.0 a second; 0 of them") && said.contains("Lost, since this program was behind or could not use them: 0."), "{said}");
    assert!(said.contains("They came 12 ms after") || said.contains("They came 13 ms after"), "{said}");
}

#[test]
fn a_picture_that_equals_the_one_before_is_noted_and_has_no_file() {
    let plan = [(0.1, 1), (0.2, 1), (0.3, 1), (0.4, 2), (0.5, 1)].map(|(at, value)| (at, Does::Picture(value)));
    let made = Made::new(plan.into());
    made.records(1, 60).unwrap();
    let holds: Vec<_> = made.holds().into_iter().map(|(at, kind)| format!("{at} {kind}")).collect();
    assert_eq!(holds, ["0 window_found", "100 frame 1", "200 unchanged", "300 unchanged", "400 frame 2", "500 frame 1"]);
    assert_eq!(made.files.list(&Path::new(PATH).join("frames")).unwrap().len(), 3);
    assert!(made.said().contains("5 pictures in 0.4 seconds, 10.0 a second; 2 of them equal"), "{}", made.said());
}

#[test]
fn lost_pictures_are_counted_and_noted_where_they_are_missing() {
    let made = Made::new(vec![(0.1, Does::Picture(1)), (0.2, Does::Lost), (0.25, Does::Nothing), (0.3, Does::Lost), (0.4, Does::Picture(2)), (0.5, Does::Lost)]);
    made.records(1, 60).unwrap();
    let entries = made.entries();
    let notes: Vec<_> = entries.iter().filter_map(|entry| Some((entry.get("t")?.number()?, entry.get("text")?.text()?.split(" lost").next()?))).collect();
    assert_eq!(notes, [(0.2, "2 pictures were"), (0.5, "1 picture was")]);
    let kinds: Vec<_> = made.holds().into_iter().map(|(_, kind)| kind).collect();
    assert_eq!(kinds, ["window_found", "frame 1", "note", "frame 2", "note"]);
    assert!(made.said().contains("could not use them: 3.") && made.said().contains("two pictures: 300 ms"), "{}", made.said());
}

#[test]
fn what_does_not_fit_into_a_quarter_of_the_free_memory_is_refused_with_the_seconds_that_do() {
    let waiting = WAITING as u64 * 16 * 12;
    // 10 seconds with 10 a second, to the byte
    let enough = 4 * (100 * PICTURE + waiting);
    for (free, words) in [(enough - 4, "9 seconds fit: --seconds 9"), (4 * (10 * PICTURE + waiting), "One second fits"), (4 * waiting, "Not even one second fits")] {
        let made = Made { free: Some(free), ..Made::new(sixty(9)) };
        let why = made.records(10, 10).unwrap_err();
        assert!(why.contains(words), "{why}");
        assert_eq!((made.started.get(), made.said()), (0, String::new())); // before the countdown
        assert!(!made.files.exists(Path::new(PATH)));
    }
    assert!(Made { free: None, ..Made::new(sixty(9)) }.records(10, 10).is_err());
    Made { free: Some(enough), ..Made::new(sixty(9)) }.records(10, 10).unwrap();
}

#[test]
fn more_pictures_than_were_asked_for_never_fill_the_memory() {
    let made = Made::new(sixty(60));
    made.records(1, 10).unwrap();
    assert_eq!(frames(&made.holds()), 10);
    assert!(made.said().contains("filled the memory"), "{}", made.said());
}

#[test]
fn ctrl_c_keeps_what_is_there() {
    let mut plan = sixty(100);
    plan.insert(30, (30.5 / 60.0, Does::Stop));
    let made = Made::new(plan);
    made.records(20, 60).unwrap();
    assert_eq!((frames(&made.holds()), made.stopped.get()), (30, 1));
    assert!(made.said().contains("you stopped it"), "{}", made.said());
}

#[test]
fn ctrl_c_during_the_countdown_records_nothing() {
    let made = Made::new(sixty(9));
    made.stop.set(true);
    assert!(made.records(1, 60).unwrap_err().contains("Nothing was written"));
    assert_eq!(made.started.get(), 0);
    assert!(!made.files.exists(Path::new(PATH)));
}

/// macOS goes on with pictures of a window that changed its size, scaled into the old one. They come at most a tenth of a second before that is noticed.
#[test]
fn a_window_that_changes_ends_it_without_the_pictures_since_the_last_look() {
    for (reason, words) in [(CaptureReason::Failed, "has another size"), (CaptureReason::Minimized, "minimised"), (CaptureReason::WindowGone, "closed")] {
        let mut plan = sixty(100);
        plan.insert(31, (31.5 / 60.0, Does::Fails(reason))); // after 0.525 seconds
        let made = Made::new(plan);
        made.records(20, 60).unwrap();
        let holds = made.holds();
        assert!((24..=31).contains(&frames(&holds)), "{} pictures", frames(&holds));
        assert!(holds.iter().all(|(at, _)| *at <= 525), "{holds:?}");
        assert!(made.said().contains(words) && made.stopped.get() == 1, "{}", made.said());
    }
}

/// Between the last regular look, after half a second, and Ctrl+C.
#[test]
fn a_window_that_changes_in_the_last_moment_is_noticed_too() {
    let mut plan = sixty(60);
    plan.insert(33, (33.5 / 60.0, Does::Fails(CaptureReason::Failed)));
    plan.insert(36, (35.5 / 60.0, Does::Stop));
    let made = Made::new(plan);
    made.records(1, 60).unwrap();
    assert!(made.said().contains("you stopped it"), "{}", made.said());
    assert!(made.holds().iter().all(|(at, _)| *at <= 501), "{:?}", made.holds().last());
}

#[test]
fn pictures_that_came_in_time_and_still_wait_at_the_end_are_kept() {
    let late = [(0.95, 2), (0.99, 3), (1.05, 4)].map(|(at, value)| (at, Does::Picture(value)));
    let made = Made::new([vec![(0.9, Does::Slow(1, 0.2))], late.into()].concat());
    made.records(1, 60).unwrap();
    let kinds: Vec<_> = made.holds().into_iter().map(|(_, kind)| kind).collect();
    assert_eq!(kinds, ["window_found", "frame 1", "frame 2", "frame 3"]);
}

#[test]
fn a_capture_that_ends_by_itself_leaves_what_came_before() {
    let mut plan = sixty(30);
    plan.push((0.55, Does::Ends));
    let made = Made::new(plan);
    made.records(20, 60).unwrap();
    assert_eq!(frames(&made.holds()), 30);
    assert!(made.said().contains("ended the capture (a made end)"), "{}", made.said());
}

#[test]
fn a_window_that_moves_is_followed() {
    let mut plan = sixty(60);
    plan.insert(30, (30.5 / 60.0, Does::Moves(50.0)));
    let made = Made::new(plan);
    made.records(1, 60).unwrap();
    let place = |entry: &Json| entry.get("geometry").and_then(|at| at.get("x")).and_then(Json::number);
    let entries = made.entries();
    assert_eq!((place(&entries[1]), place(entries.last().unwrap())), (Some(10.0), Some(50.0)));
}

#[test]
fn without_a_picture_there_is_no_recording() {
    let made = Made::new(vec![(0.1, Does::Nothing)]);
    assert!(made.records(1, 60).unwrap_err().contains("No picture came"));
    assert!(!made.files.exists(Path::new(PATH)));
}

#[test]
fn a_recording_that_is_there_is_never_written_into() {
    let made = Made::new(sixty(9));
    made.files.make_folders(Path::new(PATH)).unwrap();
    assert!(made.records(1, 60).unwrap_err().contains("choose another name"));
    assert_eq!((made.started.get(), made.files.list(Path::new(PATH)).unwrap().len()), (0, 0));
}

#[test]
fn a_disk_with_too_little_room_is_refused_before_anything_begins() {
    let made = Made::new(sixty(10));
    *made.disk.borrow_mut() = [Some(LEFT)].into();
    let why = made.records(1, 60).unwrap_err();
    assert!(why.contains("only 1.0 GB are free") && why.contains("--to"), "{why}");
    assert_eq!((made.started.get(), made.files.exists(Path::new(PATH))), (0, false));
}

#[test]
fn the_room_on_the_disk_is_told_beforehand() {
    assert!(disk(6_000_000_000, Some(10_000_000_000)).unwrap().contains("about 2.0 GB, and never more than 6.0 GB; 10.0 GB are free"));
    assert!(disk(6_000_000_000, Some(2_999_999_999)).is_err() && disk(6_000_000_000, Some(3_000_000_000)).is_ok());
    assert!(disk(5_600_000_000, None).unwrap().contains("look yourself"));
}

/// Another program fills the disk while the recording is written.
#[test]
fn a_disk_that_becomes_full_leaves_a_recording_that_can_be_read() {
    let made = Made::new(sixty(60));
    *made.disk.borrow_mut() = [Some(PLENTY), Some(PLENTY), Some(PLENTY), Some(LEFT - 1)].into();
    made.records(2, 60).unwrap();
    let holds = made.holds();
    assert!((1..60).contains(&frames(&holds)), "{holds:?}");
    assert_eq!(holds.last().unwrap().1, "note");
    assert!(made.said().contains("The disk is nearly full"), "{}", made.said());
}

#[test]
fn a_folder_in_this_repository_is_refused_whether_or_not_it_is_there() {
    assert!(fits_for_names(Path::new(env!("CARGO_MANIFEST_DIR"))).unwrap_err().contains("Git repository"));
    assert!(fits_for_names(&Path::new(env!("CARGO_MANIFEST_DIR")).join("no/such/folder")).unwrap_err().contains("Git repository"));
    assert_eq!(fits_for_names(&std::env::temp_dir()), Ok(()));
}

/// A folder of its own in the computer's place for such, with a data folder, a repository, and links where the system has them.
struct Places(PathBuf);

impl Places {
    fn new(name: &str) -> Self {
        let path = std::env::temp_dir().canonicalize().unwrap().join(format!("leafpeek-destination-{name}-{}", std::process::id()));
        std::fs::create_dir_all(path.join("repository/.git")).unwrap();
        std::fs::create_dir_all(path.join("own/settings")).unwrap();
        Self(path)
    }

    /// Where a recording goes with this LeafPeek folder and this setting `data_folder`.
    fn chosen(&self, leafpeek: &str, setting: &str, to: Option<&str>) -> Result<PathBuf, String> {
        let mut around = commands::computer::around();
        (around.leafpeek, around.home) = (self.0.join(leafpeek), self.0.clone());
        if !setting.is_empty() {
            std::fs::write(around.leafpeek.join("settings/core.yaml"), format!("data_folder: '{}'\n", self.0.join(setting).display())).unwrap();
        }
        let to = to.map(|to| self.0.join(to).display().to_string());
        destination("fast", to.as_deref(), &around)
    }
}

impl Drop for Places {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

#[test]
fn no_way_to_choose_the_folder_leads_into_a_repository() {
    let places = Places::new("refused");
    let is_refused = |chosen: Result<PathBuf, String>| chosen.is_err_and(|why| why.contains("is a Git repository"));
    assert!(is_refused(places.chosen("repository", "", None))); // LEAFPEEK_DATA
    assert!(is_refused(places.chosen("repository/not/there/yet", "", None)));
    assert!(is_refused(places.chosen("own", "repository/data", None)));
    assert!(is_refused(places.chosen("own", "", Some("repository"))));
    let names: Vec<_> = std::fs::read_dir(places.0.join("repository")).unwrap().map(|entry| entry.unwrap().file_name()).collect();
    assert_eq!(names, [".git"]); // nothing was made there
    #[cfg(unix)]
    {
        std::os::unix::fs::symlink(places.0.join("repository"), places.0.join("own/recordings")).unwrap();
        std::fs::remove_file(places.0.join("own/settings/core.yaml")).unwrap();
        assert!(is_refused(places.chosen("own", "", None)));
    }
}

#[test]
fn a_folder_outside_is_taken_and_made_where_it_is_the_data_folder() {
    let places = Places::new("taken");
    assert_eq!(places.chosen("own", "", None), Ok(places.0.join("own/recordings/fast")));
    assert_eq!(places.chosen("own", "other/data", None), Ok(places.0.join("other/data/recordings/fast")));
    assert!(places.0.join("other/data/recordings").is_dir());
    assert_eq!(places.chosen("own", "", Some("own")), Ok(places.0.join("own/fast")));
    assert!(places.chosen("own", "", Some("missing")).is_err_and(|why| why.contains("There is no folder")));
    assert!(!places.0.join("missing").exists());
}

/// macOS said that there was a new picture, and yet there is none: it had no free place, or its pixels were arranged in another way.
#[cfg(target_os = "macos")]
#[test]
fn a_new_picture_that_was_not_copied_is_lost() {
    use mac_dev::stream::{Sign, Word};
    let came = |word, dropped| here::came(Sign { at: 1.0, word, picture: None, dropped, age: None }, |_| None).what;
    assert!(matches!(came(Word::New, true), What::Lost) && matches!(came(Word::New, false), What::Lost));
    assert!(matches!(came(Word::Idle, false), What::Nothing));
    assert!(matches!(came(Word::Ended("x".to_owned()), false), What::Ended(_)));
}
