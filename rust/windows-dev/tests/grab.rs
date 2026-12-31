//! Taking a picture step by step, with a made-up capture session and a clock of the test's own. Follows `tests/test_win_capture.py`.

#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use std::io;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::mpsc::{Receiver, channel};
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};

use leafpeek_windows_dev::choose::{GAME_CLASS, Seen, window_from};
use leafpeek_windows_dev::grab::{Asks, Picture, Session, Trouble, WinFrameSource, drawing_area, size_problem, without_fourth};
use picture::{Area, Pixels};
use system::{CaptureReason, Frame, FrameSource, GameWindow, Peeked, Rect, Size};

/// As measured on Windows 11: a border of 8 pixels, and a title bar of 31.
const FRAME: Rect = Rect { x: 100.0, y: 100.0, width: 1016.0, height: 739.0 };
const INSIDE: Rect = Rect { x: 108.0, y: 131.0, width: 1000.0, height: 700.0 };
const WHOLE: Size = Size { width: 1016, height: 739 };
const SHORT: Duration = Duration::from_millis(60);
const LONG: Duration = Duration::from_secs(10); // after which a wait fails its test

struct Made {
    size: Size,
    arrived: f64,
    /// The blue of every pixel.
    blue: u8,
    trouble: Option<Trouble>,
}

impl Picture for Made {
    fn arrived(&self) -> f64 {
        self.arrived
    }

    fn size(&self) -> Size {
        self.size
    }

    fn read(&self, area: Area) -> Result<Pixels, Trouble> {
        if let Some(trouble) = &self.trouble {
            return Err(trouble.clone());
        }
        // Its red and green say where the pixel lay in the whole picture
        let pixel = |row: usize, column: usize| [self.blue, (column + area.left) as u8, (row + area.top) as u8];
        Ok(Pixels::by_rows(area.height, area.width, |row, into| into.iter_mut().enumerate().for_each(|(column, to)| *to = pixel(row, column))))
    }
}

type During = Box<dyn FnOnce() + Send>;

#[derive(Default)]
struct Told {
    pictures: Vec<Arc<Made>>,
    trouble: Option<Trouble>,
    /// Done once, when a grab begins to wait for a picture.
    during: Option<During>,
}

struct Fake {
    handle: u64,
    started: f64,
    told: Mutex<Told>,
    changed: Condvar,
    closed: AtomicBool,
    stopped: AtomicUsize,
    /// `stop` waits for this one.
    may_stop: Mutex<Option<Receiver<()>>>,
}

impl Fake {
    fn sends(&self, picture: Made) {
        self.told.lock().unwrap().pictures.push(Arc::new(picture));
        self.changed.notify_all();
    }

    fn is_stopped(&self) -> bool {
        self.stopped.load(Ordering::SeqCst) > 0
    }
}

impl Session for Fake {
    fn started(&self) -> f64 {
        self.started
    }

    fn last_arrival(&self) -> Option<f64> {
        self.told.lock().unwrap().pictures.iter().map(|picture| picture.arrived).reduce(f64::max)
    }

    fn window_closed(&self) -> bool {
        self.closed.load(Ordering::SeqCst)
    }

    fn trouble(&self) -> Option<Trouble> {
        self.told.lock().unwrap().trouble.clone()
    }

    fn newest_after(&self, since: f64, timeout: Duration) -> Option<Arc<dyn Picture>> {
        let later = |told: &Told| told.pictures.iter().filter(|picture| picture.arrived > since).max_by(|a, b| a.arrived.total_cmp(&b.arrived)).cloned();
        let during = {
            let mut told = self.told.lock().unwrap();
            if later(&told).is_none() { told.during.take() } else { None }
        };
        if let Some(during) = during {
            during();
        }
        let (told, _) = self.changed.wait_timeout_while(self.told.lock().unwrap(), timeout, |told| later(told).is_none()).unwrap();
        later(&told).map(|picture| picture as Arc<dyn Picture>)
    }

    fn stop(&self) {
        if let Some(may) = self.may_stop.lock().unwrap().take() {
            let _ = may.recv_timeout(LONG);
        }
        self.stopped.fetch_add(1, Ordering::SeqCst);
    }
}

/// What the made-up Windows says, and what it was asked for.
#[derive(Default)]
struct World {
    now: Mutex<f64>,
    seen: Mutex<Vec<Seen>>,
    broken: AtomicBool,
    refuses: Mutex<Option<Trouble>>,
    made: Mutex<Vec<Arc<Fake>>>,
    next: Mutex<(Told, Option<Receiver<()>>)>,
}

struct Given(Arc<World>);

impl Asks for Given {
    fn look(&self, handle: u64) -> io::Result<Option<Seen>> {
        if self.0.broken.load(Ordering::SeqCst) {
            return Err(io::Error::other("Windows refused to measure"));
        }
        Ok(self.0.seen.lock().unwrap().iter().find(|seen| seen.handle == handle).cloned())
    }

    fn session(&self, handle: u64) -> Result<Arc<dyn Session>, Trouble> {
        if let Some(trouble) = self.0.refuses.lock().unwrap().clone() {
            return Err(trouble);
        }
        let (told, may_stop) = std::mem::take(&mut *self.0.next.lock().unwrap());
        let started = *self.0.now.lock().unwrap();
        let (told, may_stop) = (Mutex::new(told), Mutex::new(may_stop));
        let made = Arc::new(Fake { handle, started, told, changed: Condvar::new(), closed: AtomicBool::new(false), stopped: AtomicUsize::new(0), may_stop });
        self.0.made.lock().unwrap().push(made.clone());
        Ok(made)
    }
}

impl World {
    fn new() -> (Arc<Self>, Arc<WinFrameSource>) {
        let world = Arc::new(Self { now: Mutex::new(100.0), seen: Mutex::new(vec![seen(1)]), ..Self::default() });
        let clock = world.clone();
        let source = WinFrameSource::new(Box::new(Given(world.clone())), Arc::new(move || *clock.now.lock().unwrap()));
        (world, Arc::new(source))
    }

    fn passes(&self, seconds: f64) {
        *self.now.lock().unwrap() += seconds;
    }

    /// A picture of the usual size that arrives now.
    fn picture(&self, blue: u8) -> Made {
        Made { size: WHOLE, arrived: *self.now.lock().unwrap(), blue, trouble: None }
    }

    fn next(&self, picture: Made) {
        self.next.lock().unwrap().0.pictures.push(Arc::new(picture));
    }

    fn during(&self, what: impl FnOnce() + Send + 'static) {
        self.next.lock().unwrap().0.during = Some(Box::new(what));
    }

    fn is(&self, seen: Seen) {
        *self.seen.lock().unwrap() = vec![seen];
    }

    fn session(&self, number: usize) -> Arc<Fake> {
        self.made.lock().unwrap()[number].clone()
    }

    fn sessions(&self) -> usize {
        self.made.lock().unwrap().len()
    }
}

fn seen(handle: u64) -> Seen {
    Seen { handle, class: GAME_CLASS.to_owned(), visible: true, minimized: false, cloaked: false, inside: INSIDE, on_screen: true, frame: Some(FRAME) }
}

/// With a title, which each picture's window keeps.
fn game() -> GameWindow {
    GameWindow { title: "MapleStory".to_owned(), ..window_from(&seen(1)) }
}

fn moved(by: f64) -> Seen {
    let right = |rect: Rect| Rect { x: rect.x + by, ..rect };
    Seen { inside: right(INSIDE), frame: Some(right(FRAME)), ..seen(1) }
}

fn blue(frame: &Frame) -> u8 {
    frame.pixels().view().pixel(0, 0).unwrap()[0]
}

fn why(source: &WinFrameSource) -> (CaptureReason, String) {
    let failure = source.grab(&game(), SHORT).unwrap_err();
    (failure.reason, failure.detail)
}

#[test]
fn the_drawing_area_is_cut_out_of_the_newest_picture_whatever_its_age() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    world.passes(1.0);
    world.next(world.picture(2));
    world.passes(9.0);
    let frame = source.grab(&game(), LONG).unwrap();
    assert_eq!(frame.pixels().view().pixel(0, 0), Some([2, 8, 31]));
    assert_eq!((frame.pixels().height(), frame.pixels().width(), frame.time()), (700, 1000, 101.0));
    assert_eq!(frame.window(), &game());
}

#[test]
fn where_the_game_draws_within_the_frame() {
    assert_eq!(drawing_area(&seen(1), FRAME), Some(Area { top: 31, left: 8, height: 700, width: 1000 }));
    let left = Seen { inside: Rect { x: -2552.0, y: 31.0, ..INSIDE }, ..seen(1) };
    assert_eq!(drawing_area(&left, Rect { x: -2560.0, y: 0.0, ..FRAME }), Some(Area { top: 31, left: 8, height: 700, width: 1000 }));
    for (x, y) in [(-1.0, 0.0), (0.0, -1.0)] {
        assert_eq!(drawing_area(&Seen { inside: Rect { x: FRAME.x + x, y: FRAME.y + y, ..INSIDE }, ..seen(1) }, FRAME), None); // it moved in between
    }
    assert_eq!(size_problem(WHOLE, FRAME), None);
    let wrong = "the picture is 1270 × 924, but the window's frame is 1016 × 739";
    assert_eq!(size_problem(Size { width: 1270, height: 924 }, FRAME).as_deref(), Some(wrong));
}

#[test]
fn rows_may_be_longer_than_their_pixels() {
    let bytes: Vec<u8> = (0..28).collect(); // two rows of 2 pixels, 16 bytes apart; the last one ends with its pixels
    let pixels = without_fourth(&bytes[..24], 16, 2, 2).unwrap();
    assert_eq!(pixels.view().rows().map(<[_]>::to_vec).collect::<Vec<_>>(), [[[0, 1, 2], [4, 5, 6]], [[16, 17, 18], [20, 21, 22]]]);
    assert!(without_fourth(&bytes[..23], 16, 2, 2).is_none() && without_fourth(&bytes, 7, 2, 2).is_none());
}

#[test]
fn a_picture_from_before_a_move_is_never_used() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    source.grab(&game(), LONG).unwrap(); // seen at the old place a second later
    world.is(moved(100.0));
    assert_eq!(why(&source).0, CaptureReason::TimedOut);
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    let frame = source.grab(&game(), LONG).unwrap();
    assert_eq!((blue(&frame), frame.window().screen), (2, moved(100.0).inside));
}

#[test]
fn a_picture_that_came_between_the_last_look_and_the_move_counts() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    world.is(moved(100.0));
    assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 2);
}

#[test]
fn a_picture_of_another_size_is_waited_out_or_named() {
    let (world, source) = World::new();
    let wrong = Made { size: Size { width: 1270, height: 924 }, ..world.picture(1) };
    world.next(wrong);
    assert_eq!(why(&source), (CaptureReason::Failed, "the picture is 1270 × 924, but the window's frame is 1016 × 739".to_owned()));
    let (other, session) = (world.clone(), world.session(0));
    session.told.lock().unwrap().during = Some(Box::new(move || {
        other.passes(1.0);
        other.session(0).sends(other.picture(2));
    }));
    assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 2);
}

#[test]
fn a_reason_is_told_before_a_session_starts() {
    let (world, source) = World::new();
    let none = Rect { width: 0.0, height: 0.0, ..INSIDE };
    let cases = [
        (Seen { class: "Notepad".to_owned(), ..seen(1) }, CaptureReason::WindowGone),
        (seen(2), CaptureReason::WindowGone),
        (Seen { minimized: true, inside: none, ..seen(1) }, CaptureReason::Minimized),
        (Seen { cloaked: true, ..seen(1) }, CaptureReason::OffScreen),
        (Seen { on_screen: false, ..seen(1) }, CaptureReason::OffScreen),
    ];
    for (state, expected) in cases {
        world.is(state);
        assert_eq!(why(&source).0, expected);
    }
    world.broken.store(true, Ordering::SeqCst);
    assert_eq!(why(&source), (CaptureReason::Failed, "Windows refused to measure".to_owned()));
    assert_eq!(world.sessions(), 0);
}

#[test]
fn no_picture_in_time_or_the_window_gone_meanwhile() {
    let (world, source) = World::new();
    assert_eq!(why(&source), (CaptureReason::TimedOut, "no picture of the window arrived within 0.06 seconds".to_owned()));
    for (state, expected) in [(Seen { minimized: true, ..seen(1) }, CaptureReason::Minimized), (seen(2), CaptureReason::WindowGone)] {
        world.is(seen(1));
        let other = world.clone();
        world.session(0).told.lock().unwrap().during = Some(Box::new(move || other.is(state)));
        assert_eq!(why(&source).0, expected);
    }
    assert!(world.session(0).is_stopped());
}

#[test]
fn a_picture_from_before_a_minimize_does_not_come_back() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.is(Seen { minimized: true, ..seen(1) });
    assert_eq!(why(&source).0, CaptureReason::Minimized);
    world.is(seen(1)); // back at the same place
    assert_eq!(why(&source).0, CaptureReason::TimedOut);
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 2);
    assert_eq!(world.sessions(), 1);
}

#[test]
fn what_windows_refuses_is_a_missing_permission_until_it_allows_it() {
    let (world, source) = World::new();
    let trouble = |refused| Trouble { text: "no graphics device".to_owned(), refused };
    *world.refuses.lock().unwrap() = Some(trouble(true));
    let (reason, detail) = why(&source);
    assert!(reason == CaptureReason::PermissionMissing && detail.contains("Privacy & security"), "{detail}");
    *world.refuses.lock().unwrap() = Some(trouble(false));
    assert_eq!(why(&source), (CaptureReason::Failed, "could not start capturing the window: no graphics device".to_owned()));
    *world.refuses.lock().unwrap() = None;
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
}

#[test]
fn a_session_in_trouble_is_given_up_and_the_next_grab_starts_another() {
    let (world, source) = World::new();
    let trouble = Trouble { text: "the card was reset".to_owned(), refused: false };
    source.grab(&game(), SHORT).unwrap_err();
    world.session(0).told.lock().unwrap().trouble = Some(Trouble { refused: true, ..trouble.clone() });
    assert_eq!(why(&source).0, CaptureReason::PermissionMissing);
    source.grab(&game(), SHORT).unwrap_err();
    world.session(1).told.lock().unwrap().trouble = Some(trouble.clone());
    assert_eq!(why(&source), (CaptureReason::Failed, "the card was reset".to_owned()));
    world.next(Made { trouble: Some(trouble), ..world.picture(1) });
    assert_eq!(why(&source), (CaptureReason::Failed, "could not copy the picture: the card was reset".to_owned()));
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    assert!(world.sessions() == 4 && (0..3).all(|number| world.session(number).is_stopped()) && !world.session(3).is_stopped());
}

#[test]
fn another_window_or_one_that_closed_gets_a_session_of_its_own() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.is(seen(2));
    world.next(world.picture(2));
    let frame = source.grab(&window_from(&seen(2)), LONG).unwrap();
    assert_eq!((blue(&frame), world.session(1).handle), (2, 2));
    assert!(world.session(0).is_stopped() && !world.session(1).is_stopped());
    world.session(1).closed.store(true, Ordering::SeqCst); // Windows gave the number to a new window
    world.next(world.picture(3));
    assert_eq!(blue(&source.grab(&window_from(&seen(2)), LONG).unwrap()), 3);
    assert!(world.session(1).is_stopped());
}

#[test]
fn a_silent_session_is_started_again_once() {
    let (world, source) = World::new();
    let _ = source.grab(&game(), SHORT);
    world.passes(9.9);
    let _ = source.grab(&game(), SHORT);
    assert_eq!(world.sessions(), 1);
    world.passes(0.2);
    let _ = source.grab(&game(), SHORT);
    assert!(world.sessions() == 2 && world.session(0).is_stopped());
    world.passes(20.0);
    let _ = source.grab(&game(), SHORT); // still silent: not again
    assert_eq!(world.sessions(), 2);
    world.session(1).sends(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(11.0); // it had sent one, and fell silent again
    let _ = source.grab(&game(), SHORT);
    assert_eq!(world.sessions(), 3);
}

#[test]
fn closing_wakes_a_grab_that_waits() {
    let (world, source) = World::new();
    let (tell, waits) = channel();
    world.during(move || tell.send(()).unwrap());
    let grabbing = {
        let source = source.clone();
        std::thread::spawn(move || source.grab(&game(), LONG).unwrap_err())
    };
    waits.recv_timeout(LONG).unwrap();
    let began = Instant::now();
    source.close();
    assert_eq!(grabbing.join().unwrap().detail, "the frame source is closed");
    assert!(began.elapsed() < LONG / 2 && world.session(0).is_stopped());
    assert_eq!(why(&source), (CaptureReason::Failed, "the frame source is closed".to_owned()));
}

#[test]
fn closing_does_not_wait_long_for_a_session_that_does_not_stop() {
    let (world, source) = World::new();
    let (let_stop, may) = channel();
    world.next.lock().unwrap().1 = Some(may);
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    let began = Instant::now();
    source.close();
    assert!(began.elapsed() < LONG / 2 && !world.session(0).is_stopped());
    let_stop.send(()).unwrap();
}

/// Windows, on which the first session takes so long to start that another grab comes meanwhile.
struct Slow {
    given: Given,
    /// How often a window was looked at, and how many sessions were begun.
    counts: Mutex<(usize, usize)>,
    changed: Condvar,
}

struct Handed(Arc<Slow>);

impl Asks for Handed {
    fn look(&self, handle: u64) -> io::Result<Option<Seen>> {
        self.0.counts.lock().unwrap().0 += 1;
        self.0.changed.notify_all();
        self.0.given.look(handle)
    }

    fn session(&self, handle: u64) -> Result<Arc<dyn Session>, Trouble> {
        let mut counts = self.0.counts.lock().unwrap();
        counts.1 += 1;
        self.0.changed.notify_all();
        if counts.1 == 1 {
            let (counts, late) = self.0.changed.wait_timeout_while(counts, LONG, |counts| counts.0 < 2).unwrap();
            assert!(!late.timed_out(), "the other grab never came");
            // Long enough for the other one to begin a session too, if nothing kept it from that
            drop(self.0.changed.wait_timeout_while(counts, SHORT, |counts| counts.1 < 2).unwrap());
        } else {
            drop(counts);
        }
        self.0.given.session(handle)
    }
}

#[test]
fn two_grabs_at_once_start_one_session() {
    let (world, _) = World::new();
    world.next(world.picture(1));
    let slow = Arc::new(Slow { given: Given(world.clone()), counts: Mutex::default(), changed: Condvar::new() });
    let source = WinFrameSource::new(Box::new(Handed(slow.clone())), Arc::new(|| 100.0));
    std::thread::scope(|threads| {
        let grabs = [(); 2].map(|()| threads.spawn(|| source.grab(&game(), LONG).map(|frame| blue(&frame))));
        for grab in grabs {
            assert_eq!(grab.join().unwrap().unwrap(), 1);
        }
    });
    assert_eq!((world.sessions(), slow.counts.lock().unwrap().1), (1, 1));
}

/// The picture that a peek gave.
fn given(peeked: Peeked) -> Frame {
    match peeked {
        Peeked::Picture(frame) => frame,
        other => unreachable!("no picture: {other:?}"),
    }
}

/// The moment so long from now.
fn within(wait: Duration) -> Instant {
    Instant::now() + wait
}

#[test]
fn a_peek_gives_each_picture_once_and_a_grab_still_takes_the_newest() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Same); // the grab gave it already
    world.passes(0.05);
    let other = world.clone();
    world.session(0).told.lock().unwrap().during = Some(Box::new(move || other.session(0).sends(other.picture(2)))); // it comes while the peek waits
    let frame = given(source.peek(&game(), within(LONG)));
    assert_eq!((blue(&frame), frame.time(), frame.window()), (2, 100.05, &game()));
    assert_eq!(frame.pixels().view().pixel(0, 0), Some([2, 8, 31]));
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Same);
    assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 2); // a look goes by nothing that a peek noted
}

#[test]
fn a_peek_starts_no_session_and_ends_none() {
    let (world, source) = World::new();
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
    assert_eq!(world.sessions(), 0);
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.session(0).sends(Made { trouble: Some(Trouble { text: "the card was reset".to_owned(), refused: false }), ..world.picture(2) });
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed); // it cannot be copied
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    world.session(0).told.lock().unwrap().trouble = Some(Trouble { text: "the card was reset".to_owned(), refused: false });
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
    assert!(world.sessions() == 1 && !world.session(0).is_stopped());
    assert_eq!(why(&source), (CaptureReason::Failed, "the card was reset".to_owned())); // the look tells it
    world.next(world.picture(3));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.session(1).sends(world.picture(4));
    world.session(1).closed.store(true, Ordering::SeqCst);
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed); // the number may be another window's by now
    world.passes(20.0);
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed && world.sessions() == 2 && !world.session(1).is_stopped());
}

#[test]
fn a_window_that_a_peek_finds_gone_or_minimized_is_left_for_the_look() {
    for state in [Seen { minimized: true, ..seen(1) }, Seen { on_screen: false, ..seen(1) }, seen(2)] {
        let (world, source) = World::new();
        world.next(world.picture(1));
        source.grab(&game(), LONG).unwrap();
        world.passes(1.0);
        world.is(state);
        assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
        world.broken.store(true, Ordering::SeqCst);
        assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
        world.broken.store(false, Ordering::SeqCst);
        world.is(seen(1));
        assert!(!world.session(0).is_stopped());
        assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 1); // nothing was noted, so the picture from before still counts, as without the peek
    }
}

#[test]
fn a_peek_takes_no_picture_from_before_a_minimize() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    world.is(Seen { minimized: true, ..seen(1) });
    assert_eq!(why(&source).0, CaptureReason::Minimized);
    world.is(seen(1));
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Same);
}

#[test]
fn a_peek_at_a_moved_window_takes_no_picture_from_before_and_notes_no_place() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap(); // seen at the old place at 100
    world.is(moved(100.0));
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Same);
    world.passes(1.0);
    world.session(0).sends(world.picture(2));
    let frame = given(source.peek(&game(), within(LONG)));
    assert_eq!((blue(&frame), frame.window().screen), (2, moved(100.0).inside));
    // Had the peek noted the place at 101, the grab would take that picture for one from before the next move
    world.is(moved(200.0));
    assert_eq!(blue(&source.grab(&game(), LONG).unwrap()), 2);
}

#[test]
fn a_peek_waits_a_picture_of_another_size_out() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    world.session(0).sends(Made { size: Size { width: 1270, height: 924 }, ..world.picture(2) });
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Same);
    let other = world.clone();
    world.session(0).told.lock().unwrap().during = Some(Box::new(move || {
        other.passes(1.0);
        other.session(0).sends(other.picture(3));
    }));
    assert_eq!(blue(&given(source.peek(&game(), within(LONG)))), 3);
}

#[test]
fn a_peek_at_a_window_of_another_size_than_the_last_look_s_has_failed() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    world.passes(1.0);
    let larger = |rect: Rect| Rect { width: rect.width + 100.0, ..rect };
    world.is(Seen { inside: larger(INSIDE), frame: Some(larger(FRAME)), ..seen(1) });
    world.session(0).sends(Made { size: Size { width: WHOLE.width + 100, ..WHOLE }, ..world.picture(2) });
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
    assert_eq!(source.grab(&game(), LONG).unwrap().pixels().width(), 1100); // which the look finds out
}

#[test]
fn a_window_that_closes_while_a_peek_waits_shows_nothing_more() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    let other = world.clone();
    world.session(0).told.lock().unwrap().during = Some(Box::new(move || other.session(0).closed.store(true, Ordering::SeqCst)));
    assert!(source.peek(&game(), within(SHORT)) == Peeked::Failed);
    assert!(!world.session(0).is_stopped()); // that is for the look
}

#[test]
fn a_peek_ends_at_its_moment_and_when_the_source_is_closed() {
    let (world, source) = World::new();
    world.next(world.picture(1));
    source.grab(&game(), LONG).unwrap();
    let until = within(SHORT);
    assert!(source.peek(&game(), until) == Peeked::Same && Instant::now() >= until); // it waited, and did not ask again and again
    let (tell, waits) = channel();
    world.session(0).told.lock().unwrap().during = Some(Box::new(move || tell.send(()).unwrap()));
    let peeking = {
        let source = source.clone();
        std::thread::spawn(move || source.peek(&game(), within(LONG)))
    };
    waits.recv_timeout(LONG).unwrap();
    let began = Instant::now();
    source.close();
    assert!(peeking.join().unwrap() == Peeked::Failed && began.elapsed() < LONG / 2);
    assert!(source.peek(&game(), within(LONG)) == Peeked::Failed);
}
