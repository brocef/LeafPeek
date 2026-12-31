//! Every picture up to so many a second, with a made-up capture session and a clock of the test's own.

#![allow(clippy::unwrap_used)]

use std::io;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use leafpeek_windows_dev::choose::{GAME_CLASS, Seen, window_from};
use leafpeek_windows_dev::grab::{Asks, Picture, Session, Trouble};
use leafpeek_windows_dev::lasting::{Lasting, Next};
use picture::{Area, Pixels};
use system::{CaptureReason, GameWindow, Rect, Size};

const FRAME: Rect = Rect { x: 0.0, y: 0.0, width: 816.0, height: 639.0 };
const WHOLE: Size = Size { width: 816, height: 639 };

fn seen() -> Seen {
    let inside = Rect { x: 8.0, y: 31.0, width: 800.0, height: 600.0 };
    Seen { handle: 7, class: GAME_CLASS.to_owned(), visible: true, minimized: false, cloaked: false, inside, on_screen: true, frame: Some(FRAME) }
}

struct Made(f64, Size);

impl Picture for Made {
    fn arrived(&self) -> f64 {
        self.0
    }

    fn size(&self) -> Size {
        self.1
    }

    fn read(&self, area: Area) -> Result<Pixels, Trouble> {
        Ok(Pixels::by_rows(area.height, area.width, |_, _| ()))
    }
}

/// Its pictures come at these times. Waiting for one sets the clock to when it came.
struct World {
    now: Mutex<f64>,
    comes: Mutex<Vec<(f64, Size)>>,
    seen: Mutex<Option<Seen>>,
    trouble: Mutex<Option<Trouble>>,
    stopped: AtomicUsize,
}

struct Given(Arc<World>);

impl Asks for Given {
    fn look(&self, _: u64) -> io::Result<Option<Seen>> {
        Ok(self.0.seen.lock().unwrap().clone())
    }

    fn session(&self, _: u64) -> Result<Arc<dyn Session>, Trouble> {
        Ok(Arc::new(Given(self.0.clone())))
    }
}

impl Session for Given {
    fn started(&self) -> f64 {
        0.0
    }

    fn last_arrival(&self) -> Option<f64> {
        None
    }

    fn window_closed(&self) -> bool {
        false
    }

    fn trouble(&self) -> Option<Trouble> {
        self.0.trouble.lock().unwrap().clone()
    }

    fn newest_after(&self, since: f64, timeout: Duration) -> Option<Arc<dyn Picture>> {
        let (comes, mut now) = (self.0.comes.lock().unwrap(), self.0.now.lock().unwrap());
        let later = || comes.iter().filter(|(at, _)| *at > since);
        let there = later().rfind(|(at, _)| at <= &now);
        let found = there.or_else(|| later().find(|(at, _)| *at <= *now + timeout.as_secs_f64()));
        *now = found.map_or(*now + timeout.as_secs_f64(), |(at, _)| now.max(*at));
        found.map(|&(at, size)| Arc::new(Made(at, size)) as Arc<dyn Picture>)
    }

    fn stop(&self) {
        self.0.stopped.fetch_add(1, Ordering::SeqCst);
    }
}

fn world(comes: impl IntoIterator<Item = f64>) -> Arc<World> {
    let comes = comes.into_iter().map(|at| (at, WHOLE)).collect();
    Arc::new(World { now: Mutex::new(0.0), comes: Mutex::new(comes), seen: Mutex::new(Some(seen())), trouble: Mutex::new(None), stopped: AtomicUsize::new(0) })
}

fn titled() -> GameWindow {
    GameWindow { title: "MapleStory".to_owned(), ..window_from(&seen()) }
}

/// With 10 pictures a second.
fn start(world: &Arc<World>) -> Lasting {
    let clock = world.clone();
    Lasting::start(Box::new(Given(world.clone())), &titled(), 10, Arc::new(move || *clock.now.lock().unwrap())).unwrap()
}

/// What comes until nothing does for a second, as whole milliseconds, with the lost ones below 0.
fn all(lasting: &mut Lasting) -> Vec<i64> {
    let told = |next| match next {
        Next::Picture(at, _) => (1000.0 * at).round() as i64,
        Next::Lost(at) => -(1000.0 * at).round() as i64,
        Next::Ended(_) => 0,
    };
    std::iter::from_fn(|| lasting.next(Duration::from_secs(1)).map(told)).collect()
}

#[test]
fn of_more_pictures_as_many_are_taken_as_were_asked_for() {
    // 25 a second
    let world = world((1..=50).map(|one| f64::from(one) * 0.04));
    let came = all(&mut start(&world));
    assert!((19..=21).contains(&came.len()) && came.iter().all(|at| *at > 0), "{came:?}");
}

#[test]
fn a_time_in_which_windows_sends_nothing_is_no_loss() {
    assert_eq!(all(&mut start(&world([0.1, 0.2, 0.9, 1.0]))), [100, 200, 900, 1000]);
}

#[test]
fn what_came_while_the_last_was_worked_at_is_told_as_lost() {
    let world = world((1..=10).map(|one| f64::from(one) * 0.1));
    let mut lasting = start(&world);
    assert!(matches!(lasting.next(Duration::from_secs(1)), Some(Next::Picture(at, _)) if at == 0.1));
    *world.now.lock().unwrap() = 0.55;
    assert_eq!(all(&mut lasting), [-200, -300, -400, 500, 600, 700, 800, 900, 1000]);
}

#[test]
fn a_picture_of_another_size_is_lost_and_never_resized() {
    let world = world([0.1, 0.3]);
    world.comes.lock().unwrap().insert(1, (0.2, Size { width: 900, height: 700 }));
    assert_eq!(all(&mut start(&world)), [100, -200, 300]);
}

#[test]
fn the_window_must_stay_as_it_was() {
    let world = world([]);
    let lasting = start(&world);
    assert_eq!(lasting.window().unwrap(), titled()); // its title is not read again
    let mut other = seen();
    other.inside.width = 700.0;
    *world.seen.lock().unwrap() = Some(other);
    assert_eq!(lasting.window().unwrap_err().reason, CaptureReason::Failed);
    *world.seen.lock().unwrap() = Some(Seen { minimized: true, ..seen() });
    assert_eq!(lasting.window().unwrap_err().reason, CaptureReason::Minimized);
    *world.seen.lock().unwrap() = None;
    assert_eq!(lasting.window().unwrap_err().reason, CaptureReason::WindowGone);
}

#[test]
fn trouble_ends_it_and_letting_go_stops_the_capture() {
    let world = world([0.1]);
    let mut lasting = start(&world);
    *world.trouble.lock().unwrap() = Some(Trouble { text: "the card was reset".to_owned(), refused: false });
    assert_eq!(lasting.next(Duration::ZERO), Some(Next::Ended("the card was reset".to_owned())));
    drop(lasting);
    assert_eq!(world.stopped.load(Ordering::SeqCst), 1);
}
