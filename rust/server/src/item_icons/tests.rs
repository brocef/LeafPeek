//! Fetching the icons and keeping them, with a site and a clock of the test's own. Follows `tests/test_item_icons_fetching.py`; the check of a picture is
//! compared with Python in the book `server`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

use std::sync::atomic::{AtomicU64, Ordering};

use files::{Disk, Memory};
use host::given::{CoreLog, Line};

use super::*;

const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test
const RED: i64 = 2_000_000;
const DAY: f64 = 86_400.0;

/// A picture of its own for each item.
fn png(item: i64) -> Vec<u8> {
    let mut made = Vec::new();
    let mut encoder = png::Encoder::new(&mut made, 2, 1);
    encoder.set_color(png::ColorType::Rgba);
    let mut writer = encoder.write_header().unwrap();
    writer.write_image_data(&[(item % 250) as u8, 40, 200, 255, 9, 9, 9, 0]).unwrap();
    writer.finish().unwrap();
    made
}

type Says = Box<dyn Fn() -> Result<Answer, String> + Send + Sync>;

/// In place of the site: answers with each item's own picture, or with what `answers` or `usual` hold.
#[derive(Default)]
struct Site {
    answers: Mutex<HashMap<i64, Says>>,
    usual: Mutex<Option<Says>>,
    asked: Mutex<Vec<i64>>,
    /// While true, nobody is answered. How many wait, and the most at once.
    shut: Mutex<(bool, usize, usize)>,
    changed: Condvar,
}

fn status(status: u16) -> Says {
    Box::new(move || Ok(Answer { status, ..Answer::default() }))
}

fn sends(data: Vec<u8>, length: Option<u64>) -> Says {
    Box::new(move || Ok(Answer { status: 200, length, data: data.clone() }))
}

impl Web for Site {
    fn get(&self, address: &str) -> Result<Answer, String> {
        let item = address.strip_prefix("https://osmsdataexplorer.com/data/current/images/items/").unwrap().strip_suffix(".png").unwrap().parse().unwrap();
        self.asked.lock().unwrap().push(item);
        let mut shut = self.shut.lock().unwrap();
        shut.1 += 1;
        shut.2 = shut.2.max(shut.1);
        self.changed.notify_all();
        let (mut shut, late) = self.changed.wait_timeout_while(shut, 3 * LONG, |shut| shut.0).unwrap();
        assert!(!late.timed_out());
        shut.1 -= 1;
        drop(shut);
        self.changed.notify_all();
        match (self.answers.lock().unwrap().get(&item), &*self.usual.lock().unwrap()) {
            (Some(says), _) | (None, Some(says)) => says(),
            _ => Ok(Answer { status: 200, length: None, data: png(item) }),
        }
    }
}

impl Site {
    fn shut(&self, shut: bool) {
        self.shut.lock().unwrap().0 = shut;
        self.changed.notify_all();
    }

    fn until_open(&self, count: usize) {
        let shut = self.shut.lock().unwrap();
        assert!(!self.changed.wait_timeout_while(shut, LONG, |shut| shut.1 != count).unwrap().1.timed_out());
    }

    fn asked(&self) -> Vec<i64> {
        self.asked.lock().unwrap().clone()
    }
}

#[derive(Default)]
struct Kept(Mutex<Vec<(Level, String)>>);

impl CoreLog for Kept {
    fn take(&self, line: Line) {
        self.0.lock().unwrap().push((line.level, line.text));
    }
}

struct Test {
    icons: ItemIcons,
    web: Arc<Site>,
    files: Arc<dyn Files>,
    clock: Arc<Mutex<(f64, f64)>>,
    log: Arc<Kept>,
}

impl Drop for Test {
    fn drop(&mut self) {
        self.web.shut(false);
    }
}

impl Test {
    fn new() -> Self {
        Self::on(Arc::new(Memory::new(|| 1.8e12)), "/icons")
    }

    fn on(files: Arc<dyn Files>, folder: impl Into<PathBuf>) -> Self {
        let (web, log, clock) = (Arc::new(Site::default()), Arc::new(Kept::default()), Arc::new(Mutex::new((1000.0, 1_800_000_000.0))));
        let (now, today) = (Arc::clone(&clock), Arc::clone(&clock));
        let time = Time { now: Arc::new(move || now.lock().unwrap().0), today: Arc::new(move || today.lock().unwrap().1), by_hand: true };
        let known = Arc::new(|item| (RED..RED + 100).contains(&item));
        let given = Given { folder: folder.into(), files: Arc::clone(&files), known, web: web.clone(), time, log: log.clone() };
        Self { icons: ItemIcons::new(given), web, files, clock, log }
    }

    /// Another run on the same folder and day.
    fn again(&self) -> Self {
        let other = Self::on(Arc::clone(&self.files), self.icons.0.folder.clone());
        *other.clock.lock().unwrap() = *self.clock.lock().unwrap();
        other
    }

    fn moves(&self, seconds: f64) {
        let _state = self.icons.0.held();
        self.clock.lock().unwrap().0 += seconds;
        self.icons.0.changed.notify_all();
    }

    fn until(&self, holds: impl Fn(&State) -> bool) {
        let state = self.icons.0.held();
        assert!(!self.icons.0.changed.wait_timeout_while(state, LONG, |state| !holds(state)).unwrap().1.timed_out(), "the icons never came so far");
    }

    /// Waits until nothing goes on, and nothing can begin before the clock moves or more is asked for.
    fn settled(&self) {
        self.until(|state| state.busy.is_empty() && state.downloads == 0 && state.look.is_empty() && !self.icons.0.ready(state));
    }

    fn wants(&self, items: impl IntoIterator<Item = i64>) {
        self.icons.want(items);
        self.settled();
    }

    fn ready(&self) -> Vec<i64> {
        self.icons.versions(RED..RED + 100).unwrap().into_iter().map(|(item, _)| item).collect()
    }

    fn logged(&self) -> Vec<String> {
        self.log.0.lock().unwrap().iter().map(|(_, text)| text.clone()).collect()
    }
}

#[test]
fn an_icon_is_fetched_kept_and_given_out() {
    let test = Test::new();
    test.icons.want([]);
    test.icons.want([1, -5, i64::MAX]);
    assert!(!test.icons.0.held().started); // no thread before an icon is asked for
    test.wants([1, RED, 0]);
    let [(item, version)] = &test.icons.versions([RED, RED + 1]).unwrap()[..] else { panic!("not one") };
    let file = test.icons.png(RED, version).unwrap();
    assert_eq!((*item, version.len(), test.web.asked()), (RED, 8, vec![RED]));
    assert_eq!(test.files.list(Path::new("/icons")).unwrap(), [Path::new("/icons/2000000.png")]);
    assert_eq!(test.files.read(Path::new("/icons/2000000.png")).unwrap(), *file);
    let pixels = test.icons.pixels(RED).unwrap();
    assert_eq!((pixels.width, pixels.height, &pixels.data[..]), (2, 1, &[200, 40, 0, 255, 0, 0, 0, 0][..]));
    assert!(Arc::ptr_eq(&pixels, &test.icons.pixels(RED).unwrap()));
    assert!(test.icons.png(RED, "00000000").is_none() && test.icons.png(RED + 1, version).is_none() && test.icons.pixels(RED + 1).is_none());
}

#[test]
fn a_bad_picture_is_neither_kept_nor_asked_for_again() {
    let test = Test::new();
    let bad = [sends(b"<html>".to_vec(), None), sends(vec![0; MOST + 1], None), sends(Vec::new(), Some(MOST as u64 + 1)), sends(Vec::new(), None)];
    for (item, says) in (RED..).zip(bad) {
        test.web.answers.lock().unwrap().insert(item, says);
        test.wants([item]);
        test.moves(3600.0);
        test.wants([item]);
    }
    assert_eq!(test.web.asked(), (RED..RED + 4).collect::<Vec<_>>());
    assert!(test.ready().is_empty() && !test.files.exists(Path::new("/icons")));
}

#[test]
fn what_an_answer_is_worth() {
    let says = |status, length, size| judged(Answer { status, length, data: vec![0; size] });
    assert_eq!(says(200, None, MOST).map(|data| data.len()), Ok(MOST));
    assert_eq!(says(200, Some(5), 5).map(|data| data.len()), Ok(5));
    assert_eq!(says(200, Some(6), 5), Err(Without::Failed("the connection ended early".to_string())));
    assert_eq!(says(200, Some(MOST as u64 + 1), 0), Err(Without::Bad(TOO_LARGE)));
    assert_eq!(says(200, None, MOST + 1), Err(Without::Bad(TOO_LARGE)));
    assert_eq!(says(404, None, 0), Err(Without::Missing));
    for status in [204, 301, 302, 307, 403, 500, 999] {
        assert_eq!(says(status, None, 5), Err(Without::Failed(format!("the answer was {status}"))));
    }
}

#[test]
fn at_most_two_downloads_at_once_and_each_is_asked_for_once() {
    let test = Test::new();
    test.web.shut(true);
    for _ in 0..5 {
        test.icons.want(RED..RED + 20);
    }
    test.web.until_open(2);
    test.until(|state| state.look.is_empty() && state.fetch.len() == 18 && state.downloads == 2);
    test.web.shut(false);
    test.settled();
    test.wants(RED..RED + 20);
    let mut asked = test.web.asked();
    asked.sort_unstable();
    assert_eq!((asked, test.web.shut.lock().unwrap().2, test.ready().len()), ((RED..RED + 20).collect(), 2, 20));
}

#[test]
fn after_a_failure_it_waits_a_minute_then_two_and_never_more_than_an_hour() {
    let test = Test::new();
    *test.web.usual.lock().unwrap() = Some(status(500));
    test.wants([RED]);
    test.wants(RED..RED + 5);
    for (asked, pause) in (1..).zip([60.0, 120.0, 240.0, 480.0, 960.0, 1920.0, 3600.0, 3600.0, 3600.0]) {
        test.moves(pause - 1.0);
        test.settled();
        assert_eq!(test.web.asked().len(), asked, "asked before {pause} seconds were over");
        test.moves(1.0);
        test.settled();
        assert_eq!(test.web.asked().len(), asked + 1, "one is tried alone after a pause");
    }
    assert_eq!(test.web.asked()[..6], [RED, RED, RED + 1, RED + 2, RED + 3, RED + 4]); // each that failed goes to the end
    let failed = "item icons cannot be downloaded now, so new ones show as names alone; LeafPeek tries again later: the answer was 500";
    assert_eq!(test.logged(), [failed]);
    *test.web.usual.lock().unwrap() = None;
    test.moves(3600.0);
    test.settled();
    assert_eq!(test.ready().len(), 5);
    assert_eq!(test.log.0.lock().unwrap()[1..], [(Level::Info, "item icons can be downloaded again".to_string())]);
    *test.web.usual.lock().unwrap() = Some(status(500));
    test.wants([RED + 9]);
    assert_eq!(test.icons.0.held().pause, 60.0); // a success ended the doubling
}

#[test]
fn two_that_fail_together_pause_once() {
    let test = Test::new();
    *test.web.usual.lock().unwrap() = Some(Box::new(|| Err("no answer in time".to_string())));
    test.web.shut(true);
    test.icons.want([RED, RED + 1]);
    test.web.until_open(2);
    test.web.shut(false);
    test.settled();
    assert_eq!((test.icons.0.held().pause, test.logged().len()), (60.0, 1));
}

#[test]
fn an_item_without_an_icon_is_no_failure_and_never_asked_for_again() {
    let test = Test::new();
    test.web.answers.lock().unwrap().insert(RED, status(404));
    test.wants([RED]);
    test.wants([RED, RED + 1]);
    assert_eq!((test.web.asked(), test.ready(), test.logged().len()), (vec![RED, RED + 1], vec![RED + 1], 0));
}

#[test]
fn a_download_that_hangs_is_given_up_at_its_limit_and_stops_nobody() {
    let test = Test::new();
    test.web.shut(true);
    test.icons.want([RED]);
    test.web.until_open(1);
    test.moves(WHOLE - 1.0);
    assert_eq!(test.icons.0.held().downloads, 1);
    test.moves(1.0);
    test.settled();
    assert_eq!(test.icons.0.held().fetch, [RED]);
    assert_eq!(test.icons.0.held().pause, 60.0);
    assert!(test.logged()[0].ends_with(": the download took too long"));
    test.web.shut(false); // what comes now is too late
    test.web.until_open(0);
    assert!(test.ready().is_empty());
    test.moves(60.0);
    test.settled();
    assert_eq!(test.ready(), [RED]);
}

#[test]
fn a_kept_icon_is_shown_after_a_restart_with_no_request() {
    let first = Test::new();
    first.wants(RED..RED + 3);
    let again = first.again();
    again.web.shut(true);
    again.icons.want([RED + 10, RED + 11]);
    again.web.until_open(2); // both downloads hang
    again.icons.want(RED..RED + 3);
    again.until(|state| state.icons.len() == 3);
    assert_eq!(again.icons.versions(RED..RED + 3), first.icons.versions(RED..RED + 3));
}

#[test]
fn an_old_icon_is_shown_at_once_and_asked_for_once() {
    for (days, asked) in [(29.0, 0), (31.0, 1), (-400.0, 1)] {
        let first = Test::new();
        first.wants([RED]);
        let written = first.files.about(Path::new("/icons/2000000.png")).unwrap().changed / 1000.0;
        let again = first.again();
        again.clock.lock().unwrap().1 = written + days * DAY;
        again.web.answers.lock().unwrap().insert(RED, sends(png(7), None));
        again.web.shut(true);
        again.icons.want([RED]);
        if asked == 1 {
            again.web.until_open(1);
            assert_eq!(again.icons.versions([RED]), first.icons.versions([RED])); // while the new one is on its way
            again.icons.pixels(RED).unwrap();
            again.web.shut(false);
        }
        again.settled();
        assert_eq!((again.web.asked().len(), again.icons.versions([RED]) != first.icons.versions([RED])), (asked, asked == 1));
        assert_eq!(again.icons.pixels(RED).unwrap().data[2], if asked == 1 { 7 } else { 0 }); // the pixels are the new one's too
    }
}

#[test]
fn an_old_icon_stays_when_the_site_has_none_any_more() {
    let first = Test::new();
    first.wants([RED]);
    let again = first.again();
    again.clock.lock().unwrap().1 = 4_000_000_000.0;
    again.web.answers.lock().unwrap().insert(RED, status(404));
    again.wants([RED]);
    assert_eq!((again.web.asked().len(), again.ready()), (1, vec![RED]));
}

#[test]
fn a_damaged_kept_file_is_fetched_again() {
    let path = Path::new("/icons/2000000.png");
    for damage in [Some(Vec::new()), Some(b"text".to_vec()), Some(png(RED)[..40].to_vec()), Some(vec![b'x'; MOST + 10]), None] {
        let test = Test::new();
        test.files.make_folders(Path::new("/icons")).unwrap();
        match &damage {
            Some(damage) => test.files.write(path, damage).unwrap(),
            None => test.files.make_folder(path).unwrap(),
        }
        test.wants([RED]);
        assert_eq!((test.web.asked(), test.ready()), (vec![RED], vec![RED]));
        assert!(damage.is_none() || test.files.read(path).unwrap() == written_again(&png(RED)).unwrap());
    }
}

#[test]
fn what_a_crash_left_half_written_is_removed_and_nothing_else() {
    let test = Test::new();
    test.files.make_folders(Path::new("/icons")).unwrap();
    let (left, others) = ("2000000-0123abcd.new", ["notes.new", "2000000-0123abcd.new.txt", "2000000-0123abc.new", "x-0123abcd.new", "-0123abcd.new", "2000000-0123abcG.new"]);
    for name in others.iter().chain([&left]) {
        test.files.write(&Path::new("/icons").join(name), b"half").unwrap();
    }
    let written = test.files.about(&Path::new("/icons").join(left)).unwrap().changed / 1000.0;
    let there = |name: &str| test.files.exists(&Path::new("/icons").join(name));
    for (seconds, stays) in [(3599.0, true), (3601.0, false)] {
        let run = test.again(); // it may be another LeafPeek's, which is writing it now
        run.clock.lock().unwrap().1 = written + seconds;
        run.wants([RED]);
        assert_eq!(there(left), stays);
    }
    assert!(others.iter().all(|name| there(name)));
}

#[test]
fn a_folder_that_cannot_be_written_is_said_once_and_icons_stay_in_memory() {
    static NUMBER: AtomicU64 = AtomicU64::new(0);
    let file = std::env::temp_dir().join(format!("leafpeek-icons-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
    std::fs::write(&file, "a file is here").unwrap();
    let test = Test::on(Arc::new(Disk), &file);
    test.wants(RED..RED + 5);
    std::fs::remove_file(&file).unwrap();
    let said = "item icons cannot be kept in their folder, so they are downloaded again at the next start: FileExistsError";
    assert_eq!((test.ready().len(), test.logged()), (5, vec![said.to_string()]));
}

#[test]
fn off_empties_the_queue_at_once_and_on_again_icons_come() {
    let test = Test::new();
    test.web.shut(true);
    test.icons.want(RED..RED + 10);
    test.web.until_open(2);
    test.until(|state| state.look.is_empty());
    test.icons.turn(false);
    test.icons.want([RED + 20]);
    test.web.shut(false);
    test.settled();
    assert_eq!(test.web.asked().len(), 2);
    assert!(test.icons.versions([RED]).is_none() && test.icons.pixels(RED).is_none());
    test.icons.turn(true);
    assert_eq!(test.ready().len(), 2); // what came meanwhile was kept
    test.wants(RED..RED + 10);
    assert_eq!(test.ready().len(), 10);
}

#[test]
fn turning_off_and_on_does_not_end_a_pause() {
    let test = Test::new();
    *test.web.usual.lock().unwrap() = Some(status(500));
    test.wants([RED]);
    test.icons.turn(false);
    test.icons.turn(true);
    test.wants([RED]);
    assert_eq!(test.web.asked().len(), 1);
}

#[test]
fn closing_ends_the_threads_while_a_download_hangs() {
    let test = Test::new();
    test.web.shut(true);
    test.icons.want(RED..RED + 3);
    test.web.until_open(2);
    test.icons.close();
    test.until(|state| state.downloads == 0 && state.look.is_empty() && state.fetch.is_empty());
    test.icons.want([RED + 5]);
    test.settled();
    assert_eq!((test.web.asked().len(), test.logged().len()), (2, 0));
}

#[test]
fn a_kept_icon_is_shown_during_a_pause() {
    let first = Test::new();
    first.wants([RED]);
    let again = first.again();
    *again.web.usual.lock().unwrap() = Some(status(500));
    again.wants([RED + 1]);
    again.wants([RED]);
    assert_eq!((again.ready(), again.web.asked()), (vec![RED], vec![RED + 1]));
}
