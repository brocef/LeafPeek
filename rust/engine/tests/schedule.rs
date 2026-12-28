//! When the capture asks for looks and for the pictures between them, on a clock that moves only when somebody waits, takes a picture or reads one.

use std::io;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, OnceLock, PoisonError, Weak};
use std::time::{Duration, Instant};

use leafpeek_engine::GameWindow;
use leafpeek_engine::inputs::{CHANNEL_RATE, FrameInput, LocalCapture, Stopped};
use picture::Pixels;
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, Peeked, Permissions, Platform, Rect, Size, WindowFinder};

type Done = Result<(), String>;

/// Each setting above five, and no limit.
const FASTER: [f64; 16] = [6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, -1.0];
const SMALL: Size = Size { width: 2, height: 1 };
const START: f64 = 1000.0;
/// Seconds between two moments that are the same but for the rounding of sums.
const SAME: f64 = 1e-6;

fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(PoisonError::into_inner)
}

#[derive(Default)]
struct Hands(AtomicU64);

impl Hands {
    fn now(&self) -> f64 {
        f64::from_bits(self.0.load(Ordering::SeqCst))
    }

    fn pass(&self, seconds: f64) {
        self.0.store((self.now() + seconds.max(0.0)).to_bits(), Ordering::SeqCst);
    }
}

/// How long the picture of this number takes, in seconds.
type Takes = fn(usize) -> f64;

/// How long copying one takes that came so many seconds after the start.
type Copies = fn(f64) -> f64;

/// What the made system does when a picture between is asked for.
#[derive(Debug, Clone, Copy, PartialEq)]
enum Gives {
    New,
    /// The picture of the look once more, and the system says so.
    Same,
    /// The same, but the system does not notice.
    Equal,
    Failure,
    OtherSize,
}

struct Made {
    hands: Hands,
    look_takes: Takes,
    between_takes: Takes,
    /// How long copying takes after the system has answered, so many seconds after the start. Looks and pictures between need it alike.
    copies: Copies,
    /// A look has to wait for a picture between that came too late, as macOS may do it.
    in_line: bool,
    gives: Mutex<Gives>,
    gone: Mutex<bool>,
    /// The window is there, but a look gets no picture of it.
    fails: Mutex<bool>,
    /// It answers when it is done, and not at the moment it was given.
    heedless: bool,
    told: Mutex<Told>,
}

#[derive(Default)]
struct Told {
    /// When each was asked for.
    looks: Vec<f64>,
    betweens: Vec<f64>,
    /// The number that the last picture shows.
    shown: u32,
    /// Until when a picture that came too late is under way.
    busy: f64,
}

fn window(size: Size) -> GameWindow {
    let screen = Rect { x: 0.0, y: 0.0, width: size.width.into(), height: size.height.into() };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing: size, frame: None }
}

fn frame(shown: u32, size: Size, time: f64) -> Option<Frame> {
    let [a, b, c, _] = shown.to_le_bytes();
    let pixels = Pixels::by_rows(size.height as usize, size.width as usize, |_, row| row.fill([a, b, c]));
    Frame::new(pixels, time, window(size)).ok()
}

impl WindowFinder for Made {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok((!*held(&self.gone)).then(|| window(SMALL)))
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.find_game_window()
    }
}

impl Made {
    /// Copies a picture that the system has given now, and tells when that was.
    fn copy(&self) -> f64 {
        let answered = self.hands.now();
        self.hands.pass((self.copies)(answered - START));
        answered
    }
}

impl FrameSource for Made {
    fn grab(&self, _: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        let mut told = held(&self.told);
        let number = told.looks.len();
        told.looks.push(self.hands.now());
        if self.in_line {
            self.hands.pass(told.busy - self.hands.now());
        }
        self.hands.pass((self.look_takes)(number));
        let answered = self.copy();
        if *held(&self.fails) {
            return Err(CaptureFailure::new(CaptureReason::TimedOut, ""));
        }
        if !matches!(*held(&self.gives), Gives::Same | Gives::Equal) {
            told.shown += 1;
        }
        frame(told.shown, SMALL, answered).ok_or_else(|| CaptureFailure::new(CaptureReason::Failed, ""))
    }

    fn peek(&self, _: &GameWindow, until: Instant) -> Peeked {
        let left = until.saturating_duration_since(Instant::now()).as_secs_f64();
        let mut told = held(&self.told);
        let (number, now) = (told.betweens.len(), self.hands.now());
        told.betweens.push(now);
        if now < told.busy {
            return Peeked::Failed;
        }
        let takes = (self.between_takes)(number);
        if takes > left && !self.heedless {
            told.busy = now + takes;
            self.hands.pass(left);
            return Peeked::TooLate;
        }
        self.hands.pass(takes);
        let answered = self.copy();
        let size = match *held(&self.gives) {
            Gives::Failure => return Peeked::Failed,
            Gives::Same => return Peeked::Same,
            Gives::OtherSize => Size { width: 3, height: 1 },
            Gives::Equal => SMALL,
            Gives::New => {
                told.shown += 1;
                SMALL
            }
        };
        frame(told.shown, size, answered).map_or(Peeked::Failed, Peeked::Picture)
    }
}

struct Allowed;

impl Permissions for Allowed {
    fn missing(&self) -> Option<String> {
        None
    }
}

struct Run {
    made: Arc<Made>,
    capture: LocalCapture,
    stopped: Arc<Stopped>,
    /// How many pictures were given to be read: looks, and those between.
    read: (usize, usize),
}

impl Run {
    fn new(rate: f64, look_takes: Takes, between_takes: Takes) -> Self {
        Self::of(rate, look_takes, between_takes, [false; 2])
    }

    fn of(rate: f64, look_takes: Takes, between_takes: Takes, slow: [bool; 2]) -> Self {
        Self::copying(rate, look_takes, between_takes, slow, |_| 0.0)
    }

    fn copying(rate: f64, look_takes: Takes, between_takes: Takes, [in_line, heedless]: [bool; 2], copies: Copies) -> Self {
        let hands = Hands(AtomicU64::new(START.to_bits()));
        let made = Arc::new(Made {
            hands,
            look_takes,
            between_takes,
            copies,
            in_line,
            gives: Mutex::new(Gives::New),
            gone: Mutex::default(),
            fails: Mutex::default(),
            heedless,
            told: Mutex::default(),
        });
        let platform = Platform { windows: made.clone(), frames: made.clone(), permissions: Arc::new(Allowed), overlay: || Err("none here".to_owned()) };
        let shown = made.clone();
        let clock: Clock = Arc::new(move || shown.hands.now());
        let capture = LocalCapture::new(platform, None, clock);
        capture.set_rate(rate);
        let waited = made.clone();
        let stopped = Arc::new(Stopped::pausing(Arc::new(move |seconds| waited.hands.pass(seconds))));
        Self { made, capture, stopped, read: (0, 0) }
    }

    fn look(&mut self, reading: f64) -> Done {
        let seen = self.capture.next(&self.stopped)?.ok_or("the capture ended")?;
        if seen.picture().is_some() {
            self.read.0 += 1;
            self.made.hands.pass(reading);
        }
        Ok(())
    }

    /// Reads all pictures up to the next look, as the engine does. How many were given.
    fn betweens(&mut self, reading: f64) -> Result<usize, String> {
        let before = self.read.1;
        while let Some(between) = self.capture.between(&self.stopped) {
            let asked = held(&self.made.told).betweens.last().copied().ok_or("none was asked for")?;
            assert!(between.time == asked && between.window == window(SMALL));
            self.read.1 += 1;
            self.made.hands.pass(reading);
        }
        Ok(self.read.1 - before)
    }

    fn lasts(mut self, seconds: f64, reading: f64) -> Result<Self, String> {
        while self.made.hands.now() < START + seconds {
            self.look(reading)?;
            self.betweens(reading)?;
        }
        Ok(self)
    }

    fn looks(&self) -> Vec<f64> {
        held(&self.made.told).looks.clone()
    }

    fn asked_between(&self) -> Vec<f64> {
        held(&self.made.told).betweens.clone()
    }
}

/// From 60 to 110 ms, without an order.
fn varying(number: usize) -> f64 {
    0.060 + (number * 7919 % 51) as f64 / 1000.0
}

/// The same for pictures between, but one in 37 suddenly takes half a second.
fn varying_with_slow_ones(number: usize) -> f64 {
    if number % 37 == 20 { 0.5 } else { varying(number + 13) }
}

fn quick_with_slow_ones(number: usize) -> f64 {
    if number % 37 == 20 { 0.15 } else { 0.0032 }
}

const TIMES: [(Takes, Takes); 6] =
    [(|_| 0.003, |_| 0.003), (|_| 0.060, |_| 0.060), (|_| 0.080, |_| 0.080), (|_| 0.110, |_| 0.110), (varying, varying_with_slow_ones), (|_| 0.0032, quick_with_slow_ones)];

/// Whether both have the same moments, as far as both go: a run ends after the look that passes its end.
fn same_moments(one: &[f64], other: &[f64]) -> bool {
    one.len().abs_diff(other.len()) <= 1 && one.iter().zip(other).all(|(one, other)| (one - other).abs() < SAME)
}

#[test]
fn looks_come_as_at_five_a_second_whatever_lies_between() -> Done {
    for (case, (look, between)) in TIMES.into_iter().enumerate() {
        for reading in [0.004, 0.020, 0.040] {
            let alone = Run::new(5.0, look, between).lasts(60.0, reading)?;
            assert!(alone.asked_between().is_empty());
            for rate in FASTER {
                let run = Run::new(rate, look, between).lasts(60.0, reading)?;
                let looks = run.looks();
                assert!(same_moments(&looks, &alone.looks()), "times {case}, reading {reading}, rate {rate}");
                assert!(looks.windows(2).all(|two| matches!(two, [one, next] if next - one > 0.2 - SAME)));
                assert!(looks.len() >= 300);
            }
        }
    }
    Ok(())
}

#[test]
fn a_picture_that_macos_still_works_on_can_make_a_look_later_but_never_sooner() -> Done {
    for rate in FASTER {
        let run = Run::of(rate, |_| 0.060, |number| if number == 5 { 0.5 } else { 0.060 }, [true, false]).lasts(20.0, 0.004)?;
        let gaps: Vec<f64> = run.looks().windows(2).filter_map(|two| Some(two.last()? - two.first()?)).collect();
        assert!(gaps.iter().all(|gap| *gap > 0.2 - SAME), "{rate}");
        assert_eq!(gaps.iter().filter(|gap| **gap > 0.2 + SAME).count(), 1, "{rate}"); // and nothing is made up for
    }
    Ok(())
}

#[test]
fn each_number_gives_as_many_pictures_as_it_says() -> Done {
    for rate in FASTER.into_iter().filter(|rate| *rate > 0.0) {
        let run = Run::new(rate, |_| 0.001, |_| 0.001).lasts(60.0, 0.004)?;
        let all = (run.read.0 + run.read.1) as f64 / 60.0;
        assert!((all / rate - 1.0).abs() < 0.02, "{rate}: {all}");
    }
    Ok(())
}

#[test]
fn they_lie_evenly_between_the_looks() -> Done {
    for (rate, expected) in [(6.0, vec![0, 0, 0, 0, 1]), (10.0, vec![1; 5]), (12.0, vec![1, 1, 2, 1, 2]), (15.0, vec![2; 5]), (20.0, vec![3; 5])] {
        let mut run = Run::new(rate, |_| 0.003, |_| 0.003);
        let mut counts = Vec::new();
        for _ in 0..5 {
            run.look(0.004)?;
            let (look, before) = (run.made.hands.now() - 0.007, run.asked_between().len());
            let count = run.betweens(0.004)?;
            for (place, asked) in run.asked_between().iter().skip(before).enumerate() {
                assert!((asked - look - 0.2 * (place + 1) as f64 / (count + 1) as f64).abs() < SAME, "{rate}");
            }
            counts.push(count);
        }
        assert_eq!(counts, expected, "{rate}");
    }
    Ok(())
}

#[test]
fn without_a_limit_as_many_come_as_fit() -> Done {
    let cases: [(Takes, f64, f64, f64); 7] = [
        (|_| 0.060, 0.0, 14.0, 15.0),
        (|_| 0.080, 0.0, 9.0, 10.0),
        (|_| 0.110, 0.0, 5.0, 5.0),
        // With reading, and the rest after it, a third picture at 60 ms no longer fits
        (|_| 0.060, 0.004, 9.0, 10.0),
        (|_| 0.080, 0.004, 9.0, 10.0),
        (|_| 0.110, 0.004, 5.0, 5.0),
        (|_| 0.0032, 0.004, 50.0, 60.0),
    ];
    for (takes, reading, least, most) in cases {
        let run = Run::new(-1.0, takes, takes).lasts(60.0, reading)?;
        let all = (run.read.0 + run.read.1) as f64 / 60.0;
        assert!((least..=most * 1.02).contains(&all), "{} ms, reading {reading}: {all}", takes(0) * 1000.0);
    }
    Ok(())
}

#[test]
fn reading_takes_at_most_half_of_the_time_and_asking_comes_sixty_times_a_second_at_most() -> Done {
    for reading in [0.0, 0.004, 0.020, 0.040] {
        let run = Run::new(-1.0, |_| 0.001, |_| 0.001).lasts(10.0, reading)?;
        let (looks, betweens) = (run.looks(), run.asked_between());
        let since = |asked: f64| asked - looks.iter().chain(&betweens).copied().filter(|other| *other < asked).fold(0.0, f64::max);
        assert!(betweens.len() > 40, "{reading}");
        for asked in &betweens {
            assert!(since(*asked) > (1.0_f64 / 60.0).max(0.001 + 2.0 * reading) - SAME, "{reading}");
        }
    }
    Ok(())
}

#[test]
fn one_slow_look_ends_the_pictures_between_only_for_a_second() -> Done {
    let mut run = Run::new(10.0, |number| if number == 3 { 0.19 } else { 0.020 }, |_| 0.020);
    let mut counts = Vec::new();
    for _ in 0..12 {
        run.look(0.004)?;
        counts.push(run.betweens(0.004)?);
    }
    assert_eq!(counts, [1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1, 1]);
    Ok(())
}

#[test]
fn a_picture_that_does_not_fit_at_its_place_comes_sooner() -> Done {
    let mut run = Run::new(10.0, |number| if number == 0 { 0.095 } else { 0.060 }, |_| 0.060);
    run.look(0.004)?; // from here on a picture is known to take up to 95 ms
    assert_eq!(run.betweens(0.004)?, 0);
    run.look(0.004)?;
    assert_eq!(run.betweens(0.004)?, 1);
    let after = run.asked_between().last().zip(run.looks().last()).map(|(asked, look)| asked - look);
    assert!(after.is_some_and(|after| (after - (0.2 - 0.095 - 0.004 - 0.010 - 0.002)).abs() < SAME), "{after:?}");
    Ok(())
}

#[test]
fn at_the_channels_looks_come_eight_times_a_second_with_none_between() -> Done {
    for rate in (1..=20).map(f64::from).chain([-1.0]) {
        let mut run = Run::new(rate, |_| 0.003, |_| 0.003);
        run.look(0.004)?;
        run.capture.hurry(Some(CHANNEL_RATE));
        for _ in 0..8 {
            assert_eq!(run.betweens(0.004)?, 0, "{rate}");
            run.look(0.004)?;
        }
        assert!(run.asked_between().is_empty());
        assert!(run.looks().windows(2).all(|two| matches!(two, [one, next] if (next - one - 0.125).abs() < SAME)), "{rate}");
        run.capture.hurry(None);
        for _ in 0..5 {
            run.look(0.004)?;
            run.betweens(0.004)?;
        }
        assert_eq!(run.read.1 > 0, rate > 5.0 || rate < 0.0, "{rate}");
    }
    Ok(())
}

#[test]
fn at_five_and_below_and_with_a_pace_of_a_program_there_is_none_between() -> Done {
    for rate in [1.0, 2.0, 3.0, 4.0, 5.0] {
        let run = Run::new(rate, |_| 0.003, |_| 0.003).lasts(10.0, 0.004)?;
        assert!(run.asked_between().is_empty() && run.looks().windows(2).all(|two| matches!(two, [one, next] if (next - one - 1.0 / rate).abs() < SAME)));
    }
    let mut run = Run::new(20.0, |_| 0.003, |_| 0.003);
    run.look(0.004)?;
    run.capture.set_rate(4.0); // from now on, not only from the next look on
    assert_eq!(run.betweens(0.004)?, 0);
    Ok(())
}

#[test]
fn a_pace_without_a_limit_that_a_program_chose_never_runs_without_a_pause() -> Done {
    // Nor does one above five make more looks than the rules were tried with
    for rate in [-1.0, 6.0, 20.0] {
        let mut run = Run::new(5.0, |_| 0.003, |_| 0.003);
        let made = run.made.clone();
        let platform = Platform { windows: made.clone(), frames: made.clone(), permissions: Arc::new(Allowed), overlay: || Err("none here".to_owned()) };
        run.capture = LocalCapture::new(platform, Some(rate), Arc::new(move || made.hands.now()));
        let run = run.lasts(10.0, 0.004)?;
        assert!(run.asked_between().is_empty() && run.looks().windows(2).all(|two| matches!(two, [one, next] if (next - one - 0.2).abs() < SAME)), "{rate}");
    }
    Ok(())
}

#[test]
fn after_one_that_failed_there_is_none_until_the_next_look() -> Done {
    for gives in [Gives::Failure, Gives::OtherSize] {
        let mut run = Run::new(-1.0, |_| 0.003, |_| 0.003);
        for look in 1..=5 {
            *held(&run.made.gives) = gives;
            run.look(0.004)?;
            assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, look), "{gives:?}");
            assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, look), "{gives:?}"); // also when asked once more
        }
        *held(&run.made.gives) = Gives::New;
        run.look(0.004)?;
        assert!(run.betweens(0.004)? > 5);
        assert!(run.looks().windows(2).all(|two| matches!(two, [one, next] if (next - one - 0.2).abs() < SAME)));
    }
    Ok(())
}

#[test]
fn after_an_unchanged_one_a_change_is_seen_at_the_next_place() -> Done {
    for gives in [Gives::Same, Gives::Equal] {
        let mut run = Run::new(20.0, |_| 0.003, |_| 0.003);
        run.look(0.004)?;
        *held(&run.made.gives) = gives;
        let (made, look) = (run.made.clone(), run.looks().first().copied().ok_or("no look")?);
        run.stopped = Arc::new(Stopped::pausing(Arc::new(move |seconds| {
            made.hands.pass(seconds);
            if made.hands.now() > look + 0.075 {
                *held(&made.gives) = Gives::New; // it changes after the first of the three was asked for
            }
        })));
        assert_eq!(run.betweens(0.004)?, 2, "{gives:?}");
        let expected = [0.05, 0.10, 0.15].map(|after| look + after);
        assert!(run.asked_between().len() == 3 && same_moments(&run.asked_between(), &expected), "{gives:?}");
    }
    Ok(())
}

#[test]
fn one_that_never_answers_ends_before_the_look_which_comes_on_time() -> Done {
    let mut run = Run::new(10.0, |_| 0.020, |_| f64::INFINITY);
    for _ in 0..5 {
        run.look(0.040)?;
        assert_eq!(run.betweens(0.040)?, 0);
        let look = run.looks().last().copied().ok_or("no look")?;
        assert!(run.made.hands.now() <= look + 0.2 - 0.040 - 0.010 + SAME); // reading would have taken 40 ms, and copying has 10
    }
    assert!(run.looks().windows(2).all(|two| matches!(two, [one, next] if (next - one - 0.2).abs() < SAME)));
    Ok(())
}

#[test]
fn one_that_comes_too_late_to_be_read_is_dropped() -> Done {
    let mut run = Run::of(10.0, |_| 0.020, |_| 0.070, [false, true]);
    run.look(0.040)?;
    assert_eq!((run.betweens(0.040)?, run.asked_between().len()), (0, 1)); // it is there 30 ms before the look, and reading takes 40
    run.look(0.040)?;
    assert!(matches!(*run.looks(), [one, next] if (next - one - 0.2).abs() < SAME));
    Ok(())
}

#[test]
fn copying_a_picture_that_came_at_the_last_moment_delays_no_look() -> Done {
    // Asked for in the middle, it may be waited for until 186 ms after the look; then it is copied
    let cases: [(Takes, usize); 2] = [(|_| 0.086 + 0.009, 1), (|_| 0.086 + 0.013, 0)];
    for (takes, expected) in cases {
        let mut run = Run::of(10.0, |_| 0.020, takes, [false, true]);
        run.look(0.004)?;
        assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (expected, 1));
        run.look(0.004)?;
        assert!(matches!(*run.looks(), [one, next] if (next - one - 0.2).abs() < SAME));
    }
    Ok(())
}

#[test]
fn after_one_that_ran_out_of_its_time_five_looks_come_alone() -> Done {
    // It never answers, or answers only after the look was due
    for (heedless, takes) in [(false, (|number| if number == 1 { f64::INFINITY } else { 0.020 }) as Takes), (true, |number| if number == 1 { 0.150 } else { 0.020 })] {
        let mut run = Run::of(10.0, |_| 0.020, takes, [false, heedless]);
        let mut asked = Vec::new();
        for _ in 0..9 {
            let before = run.asked_between().len();
            run.look(0.004)?;
            run.betweens(0.004)?;
            asked.push(run.asked_between().len() - before);
        }
        assert_eq!(asked, [1, 1, 0, 0, 0, 0, 1, 1, 1], "{heedless}"); // the second one is late, and the fifth look after it has one again
    }
    Ok(())
}

#[test]
fn after_one_that_was_still_read_when_the_look_was_due_five_looks_come_alone() -> Done {
    // It is there 80 ms before the look. By the time that reading took alone, another one would still fit after the next look, and could delay that one too
    let mut run = Run::new(10.0, |_| 0.020, |_| 0.020);
    let mut asked = Vec::new();
    for number in 0..9 {
        let before = run.asked_between().len();
        run.look(0.004)?;
        run.betweens(if number == 1 { 0.090 } else { 0.004 })?;
        asked.push(run.asked_between().len() - before);
    }
    assert_eq!(asked, [1, 1, 0, 0, 0, 0, 1, 1, 1]);
    // A look that is read slowly is none between
    let mut run = Run::new(10.0, |_| 0.020, |_| 0.020);
    let mut asked = Vec::new();
    for number in 0..9 {
        let before = run.asked_between().len();
        run.look(if number == 1 { 0.210 } else { 0.004 })?;
        run.betweens(0.004)?;
        asked.push(run.asked_between().len() - before);
    }
    assert_eq!(asked, [1, 0, 0, 0, 0, 0, 1, 1, 1]); // until it is forgotten
    Ok(())
}

#[test]
fn after_an_unchanged_one_comes_a_rest_as_long_as_copying_it_took() -> Done {
    for gives in [Gives::Same, Gives::Equal] {
        let run = Run::copying(-1.0, |_| 0.0, |_| 0.0, [false; 2], |_| 0.020);
        *held(&run.made.gives) = gives;
        let run = run.lasts(10.0, 0.004)?;
        let betweens = run.asked_between();
        assert!(betweens.len() > 100 && betweens.windows(2).all(|two| matches!(two, [one, next] if next - one > 0.040 - SAME)), "{gives:?}");
        assert!(late(&run.looks()).iter().all(|late| late.abs() < SAME), "{gives:?}");
    }
    Ok(())
}

/// How many of these lie in each 10 seconds of a minute.
fn in_each_ten_seconds(looks: &[f64]) -> [usize; 6] {
    [0.0, 10.0, 20.0, 30.0, 40.0, 50.0].map(|from| looks.iter().filter(|look| (START + from - SAME..START + from + 10.0 - SAME).contains(look)).count())
}

#[test]
fn on_a_slow_mac_ten_a_second_gives_no_fewer_looks_than_four_did() -> Done {
    /// Every tenth picture between comes 0.2 seconds after the 86 ms for which it is waited.
    fn some_late(number: usize) -> f64 {
        if number % 10 == 9 { 0.286 } else { 0.060 }
    }
    let cases: [(Takes, Takes); 8] = [
        (|_| 0.150, |_| 0.150),
        (|_| 0.230, |_| 0.230),
        (|_| 0.300, |_| 0.300),
        (|_| 0.110, |_| 0.110),
        (varying, varying_with_slow_ones),
        (|_| 0.060, some_late),
        (|_| 0.080, some_late),
        (|_| 0.060, |_| 0.286), // each one
    ];
    for (case, (look, between)) in cases.into_iter().enumerate() {
        for reading in [0.004, 0.020, 0.040] {
            let before = Run::of(4.0, look, between, [true, false]).lasts(60.0, reading)?;
            let run = Run::of(10.0, look, between, [true, false]).lasts(60.0, reading)?;
            let (fewest, looks) = (in_each_ten_seconds(&before.looks()), in_each_ten_seconds(&run.looks()));
            assert!(looks.iter().zip(fewest).all(|(now, then)| *now >= then), "times {case}, reading {reading}: {looks:?}, and {fewest:?} at 4");
        }
    }
    Ok(())
}

#[test]
fn a_wait_that_lasts_too_long_leaves_no_time_for_one() -> Done {
    for (longer, expected) in [(0.009, 1), (0.060, 0)] {
        let mut run = Run::new(10.0, |_| 0.050, |_| 0.050);
        let made = run.made.clone();
        run.stopped = Arc::new(Stopped::pausing(Arc::new(move |seconds| made.hands.pass(seconds + longer))));
        run.look(0.004)?;
        assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (expected, expected));
    }
    Ok(())
}

#[test]
fn a_window_that_never_changes_is_read_five_times_a_second() -> Done {
    for (rate, gives) in FASTER.into_iter().flat_map(|rate| [(rate, Gives::Same), (rate, Gives::Equal)]) {
        let run = Run::new(rate, |_| 0.001, |_| 0.001);
        *held(&run.made.gives) = gives;
        let run = run.lasts(10.0, 0.004)?;
        let (looks, betweens) = (run.looks(), run.asked_between());
        assert!(run.read == (looks.len(), 0) && !betweens.is_empty(), "{rate}");
        let most = looks.iter().map(|from| looks.iter().chain(&betweens).filter(|asked| (*from..from + 1.0 - SAME).contains(asked)).count()).max();
        assert!(most.is_some_and(|most| most <= if rate < 0.0 { 60 } else { rate as usize + 1 }), "{rate}: {most:?}");
    }
    Ok(())
}

#[test]
fn a_look_without_a_picture_has_none_after_it() -> Done {
    let mut run = Run::new(-1.0, |_| 0.003, |_| 0.003);
    run.look(0.004)?;
    assert!(run.betweens(0.004)? > 5);
    let before = run.asked_between().len();
    *held(&run.made.gone) = true;
    run.look(0.004)?;
    assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, before));
    let from = run.made.hands.now();
    *held(&run.made.fails) = true;
    *held(&run.made.gone) = false;
    run.look(0.004)?;
    assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, before));
    assert!((run.made.hands.now() - from - 2.003).abs() < SAME); // the search keeps its pause
    Ok(())
}

#[test]
fn a_hurried_look_that_failed_leaves_nothing_of_the_time_before_it() -> Done {
    let mut run = Run::new(-1.0, |_| 0.003, |_| 0.003);
    run.look(0.004)?;
    run.capture.hurry(Some(CHANNEL_RATE));
    *held(&run.made.fails) = true;
    run.look(0.004)?;
    run.capture.hurry(None);
    assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, 0));
    Ok(())
}

#[test]
fn a_stop_is_heard_in_the_wait_for_a_picture_between() -> Done {
    let mut run = Run::new(10.0, |_| 0.003, |_| 0.003);
    let (made, itself) = (run.made.clone(), Arc::new(OnceLock::<Weak<Stopped>>::new()));
    let known = itself.clone();
    run.stopped = Arc::new(Stopped::pausing(Arc::new(move |seconds| {
        made.hands.pass(seconds);
        if let Some(stopped) = known.get().and_then(Weak::upgrade) {
            stopped.set();
        }
    })));
    itself.set(Arc::downgrade(&run.stopped)).map_err(|_| "it is set once")?;
    run.look(0.004)?; // the first one waits for nothing
    assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, 0));
    assert!(run.stopped.is_set() && run.capture.next(&run.stopped)?.is_none());
    Ok(())
}

/// From 60 to 90 ms, without an order: at 10 a second some come at the last moment, or just after it.
fn up_to_the_last_moment(number: usize) -> f64 {
    0.060 + (number * 7919 % 31) as f64 / 1000.0
}

/// How much later than 0.2 seconds after the one before each look came.
fn late(looks: &[f64]) -> Vec<f64> {
    looks.windows(2).filter_map(|two| Some(two.last()? - two.first()? - 0.2)).collect()
}

const ANSWERS: [Takes; 3] = [|_| 0.0, |_| 0.060, up_to_the_last_moment];

#[test]
fn copying_that_always_takes_as_long_delays_no_look() -> Done {
    let copying: [Copies; 3] = [|_| 0.002, |_| 0.013, |_| 0.023];
    for (case, copies) in copying.into_iter().enumerate() {
        for (answer, takes) in ANSWERS.into_iter().enumerate() {
            for rate in [10.0, 20.0, -1.0] {
                let run = Run::copying(rate, takes, takes, [false; 2], copies).lasts(60.0, 0.004)?;
                assert!(late(&run.looks()).iter().all(|late| late.abs() < SAME), "copying {case}, answers {answer}, rate {rate}");
                assert!(run.looks().len() >= 300 && run.read.1 > 10, "copying {case}, answers {answer}, rate {rate}: {:?}", run.read);
            }
        }
    }
    Ok(())
}

#[test]
fn a_window_made_larger_delays_one_look_at_most() -> Done {
    // It changes 0.1 seconds after a look, so that the first picture of the new size is one between
    fn growing(after: f64) -> f64 {
        match ((after - 0.1) / 3.0) as usize % 4 {
            0 => 0.002,
            1 => 0.013,
            2 => 0.002,
            _ => 0.023,
        }
    }
    let mut latest: f64 = 0.0;
    for (answer, takes) in ANSWERS.into_iter().enumerate() {
        for rate in [10.0, 20.0, -1.0] {
            let run = Run::copying(rate, takes, takes, [false; 2], growing).lasts(60.0, 0.004)?;
            let late = late(&run.looks());
            assert!(late.iter().all(|late| (-SAME..0.013).contains(late)), "answers {answer}, rate {rate}");
            assert!(late.iter().filter(|late| **late > 0.001).count() <= 10, "answers {answer}, rate {rate}"); // it is made larger ten times
            assert!(run.looks().len() >= 300 && run.read.1 > 10, "answers {answer}, rate {rate}: {:?}", run.read);
            latest = late.into_iter().fold(latest, f64::max);
        }
    }
    assert!(latest > 0.001, "{latest}"); // the first one did cost something, so these are the hard cases
    Ok(())
}

#[test]
fn a_look_tells_how_long_copying_takes_before_there_is_one_between() -> Done {
    // It never answers, so it is waited for until 4 ms for reading and those for copying are left
    let cases: [(Copies, f64); 3] = [(|_| 0.002, 0.186), (|_| 0.013, 0.183), (|_| 0.023, 0.173)];
    for (copies, expected) in cases {
        let mut run = Run::copying(10.0, |_| 0.020, |_| f64::INFINITY, [false; 2], copies);
        run.look(0.004)?;
        assert_eq!((run.betweens(0.004)?, run.asked_between().len()), (0, 1));
        assert!(run.made.hands.now() - START <= expected + SAME, "{expected}");
    }
    Ok(())
}

#[test]
fn one_slow_copying_ends_the_pictures_between_only_for_a_second() -> Done {
    // The look at 0.6 seconds, or the picture between after it, is copied in 150 ms
    let slow: [(Copies, [usize; 10]); 2] = [
        (|after| if (0.6..0.7).contains(&after) { 0.150 } else { 0.002 }, [1, 1, 1, 0, 0, 0, 0, 0, 1, 1]),
        (|after| if (0.7..0.8).contains(&after) { 0.150 } else { 0.002 }, [1, 1, 1, 0, 0, 0, 0, 0, 1, 1]),
    ];
    for (case, (copies, expected)) in slow.into_iter().enumerate() {
        let mut run = Run::copying(10.0, |_| 0.020, |_| 0.020, [false; 2], copies);
        let mut counts = Vec::new();
        for _ in 0..10 {
            run.look(0.004)?;
            counts.push(run.betweens(0.004)?);
        }
        assert_eq!(counts, expected, "{case}");
    }
    Ok(())
}

#[test]
fn windows_loses_nothing_by_it() -> Done {
    // Copying is all that takes time there
    for (rate, least) in [(10.0, 10.0), (15.0, 15.0), (20.0, 20.0), (-1.0, 55.0)] {
        let run = Run::copying(rate, |_| 0.0, |_| 0.0, [false; 2], |_| 0.0032).lasts(60.0, 0.004)?;
        let all = (run.read.0 + run.read.1) as f64 / 60.0;
        assert!(all >= least, "{rate}: {all}");
    }
    Ok(())
}

#[test]
fn copying_is_counted_once_and_one_that_hardly_fits_comes_sooner_by_it() -> Done {
    // 87 ms are needed after 91 for the look and the rest; with copying counted twice they would not fit
    let run = Run::copying(10.0, |_| 0.060, |_| 0.060, [false; 2], |_| 0.023).lasts(10.0, 0.004)?;
    assert_eq!(run.read.0, run.read.1);
    let mut run = Run::copying(10.0, |number| if number == 0 { 0.085 } else { 0.060 }, |_| 0.060, [false; 2], |_| 0.010);
    run.look(0.004)?;
    run.betweens(0.004)?;
    run.look(0.004)?;
    assert_eq!(run.betweens(0.004)?, 1);
    let after = run.asked_between().last().zip(run.looks().last()).map(|(asked, look)| asked - look);
    assert!(after.is_some_and(|after| (after - (0.2 - 0.085 - 0.004 - 0.010 - 0.010 - 0.002)).abs() < SAME), "{after:?}");
    Ok(())
}
