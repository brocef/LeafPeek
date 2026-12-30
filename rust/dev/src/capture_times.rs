//! `cargo dev capture-times`, for the owner alone, with the game open: how many pictures of the game a second macOS gives, one at a time as today, and by
//! one capture that lasts (`mac_dev::stream`). Whether LeafPeek is to use the second depends on it.
//!
//! No picture is shown or written. One is kept in memory only until it was compared with the next. It never asks macOS for the permission to record the
//! screen: without it, it says so and ends.

use std::collections::BTreeMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{self, Receiver, RecvTimeoutError, Sender};
use std::time::{Duration, Instant};

use mac_dev::grab::Shot;
use mac_dev::posix::PosixStopRequests;
use mac_dev::stream::{Lasting, Sign, Taken, Word, processor_time, thread_time};
use system::{Clock, Frame, GameWindow, Platform, StopRequests};

const GRAB: Duration = Duration::from_secs(1);
/// The most pictures a second that are asked for: the highest number of the setting, and what a screen usually shows.
const ASKED: [u32; 2] = [20, 60];
/// So many a second, at the setting 20, make the lasting capture worth it (the item's spec).
const ENOUGH: f64 = 15.0;
/// So many copied pictures wait at most.
const WAITING: usize = 2;
/// How often, in seconds, a wait for the capture looks whether to stop.
const LOOK: f64 = 0.1;

/// Set by Ctrl+C. A second one ends the program at once.
static STOP: AtomicBool = AtomicBool::new(false);

/// Seconds for each way, and how many seconds the player has for minimising the game and moving it.
struct Spans {
    each: f64,
    watched: usize,
}

/// Starts a lasting capture: the Mac's, or a made one in the tests.
trait Starts {
    fn start(&self, window: &GameWindow, per_second: u32, to: Sender<Sign>) -> Result<Box<dyn Runs>, String>;
}

trait Runs {
    fn frame(&self, shot: &Shot) -> Result<Frame, String>;
    fn stop(&self) -> Result<(), String>;
}

struct Here(Clock);

impl Starts for Here {
    fn start(&self, window: &GameWindow, per_second: u32, to: Sender<Sign>) -> Result<Box<dyn Runs>, String> {
        Ok(Box::new(Lasting::start(window, per_second, WAITING, self.0.clone(), to)?))
    }
}

impl Runs for Lasting {
    fn frame(&self, shot: &Shot) -> Result<Frame, String> {
        Lasting::frame(self, shot)
    }

    fn stop(&self) -> Result<(), String> {
        Lasting::stop(self)
    }
}

/// What time is told by, and whether to stop.
struct Watch<'a> {
    clock: Clock,
    /// Seconds that the processor worked for this program, and for this thread alone.
    program: &'a dyn Fn() -> f64,
    thread: &'a dyn Fn() -> f64,
    stop: &'a AtomicBool,
}

impl Watch<'_> {
    fn stops(&self) -> bool {
        self.stop.load(Ordering::SeqCst)
    }

    /// A picture's mark. The work for it is counted apart, since only this measurement compares pictures.
    fn mark(&self, frame: &Frame, comparing: &mut f64) -> u64 {
        let begun = (self.thread)();
        let mark = mark(frame.pixels().view().rows().map(<[_]>::as_flattened));
        *comparing += (self.thread)() - begun;
        mark
    }
}

pub fn run() -> Result<bool, String> {
    PosixStopRequests.handle(&STOP).map_err(|error| error.to_string())?;
    let begun = Instant::now();
    let clock: Clock = Arc::new(move || begun.elapsed().as_secs_f64());
    let watch = Watch { clock: clock.clone(), program: &processor_time, thread: &thread_time, stop: &STOP };
    measure(&mac_dev::platform(clock.clone()), &Here(clock), &watch, &Spans { each: 20.0, watched: 30 }, &mut |line| println!("{line}")).map(|()| true)
}

fn measure(platform: &Platform, lasting: &impl Starts, watch: &Watch, spans: &Spans, say: &mut dyn FnMut(String)) -> Result<(), String> {
    if let Some(missing) = platform.permissions.missing() {
        return Err(missing);
    }
    let clock = &watch.clock;
    let window = platform.windows.find_game_window().map_err(|error| error.to_string())?.ok_or("The game's window was not found. Open the game first.")?;
    let grab = || platform.frames.grab(&window, GRAB).map_err(|failure| format!("{} {}", failure.reason.word(), failure.detail));
    grab().map_err(|why| format!("No picture could be taken: {why}"))?; // the first one also searches for the window
    say(format!("The game draws at {} x {}. Play on as usual for {:.0} seconds. Ctrl+C ends the measurement.", window.drawing.width, window.drawing.height, 3.0 * spans.each));
    say(format!("\nOne picture at a time, as today:\n{}", alone(&grab, watch, spans.each).told("time for one, until it is ready to read")));
    go_on(watch)?;

    for per_second in ASKED {
        let (sender, signs) = mpsc::channel();
        let asked = clock();
        let capture = lasting.start(&window, per_second, sender)?;
        let mut hearing = Hearing::new(&signs, &*capture, watch);
        say(format!("\nOne lasting capture, asked for {per_second} a second (started in {:.2} s):", hearing.begun - asked));
        let counted = hearing.until(hearing.begun + spans.each);
        if !watch.stops() {
            say(counted.told("age when copied, since the screen showed it"));
        }
        if per_second == 20 && !watch.stops() {
            let enough = if counted.a_second() >= ENOUGH { "yes" } else { "no" };
            say(format!("  At least {ENOUGH:.0} a second: {enough}"));
        }
        if !watch.stops() {
            say(match grab() {
                Ok(frame) => format!("  A picture taken alone meanwhile: came{}", compared(&frame, hearing.last.as_ref())),
                Err(why) => format!("  A picture taken alone meanwhile: failed ({why})"),
            });
        }
        let stopping = clock();
        stop(&*capture)?;
        say(format!("  stopped, after {:.2} s", clock() - stopping));
        go_on(watch)?;
    }
    minimised(&window, lasting, watch, spans, say)
}

/// A line for each second in which the player minimises the game and moves it, to see whether the capture goes on by itself.
fn minimised(window: &GameWindow, lasting: &impl Starts, watch: &Watch, spans: &Spans, say: &mut dyn FnMut(String)) -> Result<(), String> {
    say(format!("\nNow, within {} seconds: minimise the game, wait 3 seconds, and bring it back. With a second screen, drag it there too.", spans.watched));
    let (sender, signs) = mpsc::channel();
    let capture = lasting.start(window, 20, sender)?;
    let mut hearing = Hearing::new(&signs, &*capture, watch);
    for second in 1..=spans.watched {
        let counted = hearing.until(hearing.begun + second as f64);
        if watch.stops() {
            break;
        }
        say(format!("  second {second}: {}", counted.words()));
    }
    stop(&*capture)?;
    go_on(watch)
}

fn go_on(watch: &Watch) -> Result<(), String> {
    if watch.stops() { Err("Ended before all was measured, as you asked. No capture runs any more.".to_owned()) } else { Ok(()) }
}

/// Nothing is measured beside a capture that may still run, so the error ends the program.
fn stop(capture: &dyn Runs) -> Result<(), String> {
    capture.stop().map_err(|why| {
        format!(
            "macOS did not say that the capture stopped ({why}). The measurement ends here. Look whether macOS still shows its sign for screen recording, and tell of it if so."
        )
    })
}

/// One picture after the other for so many seconds, and until the last of them is there.
fn alone(grab: &dyn Fn() -> Result<Frame, String>, watch: &Watch, seconds: f64) -> Counted {
    let clock = &watch.clock;
    let (from, worked, mut comparing) = (clock(), (watch.program)(), 0.0);
    let mut tally = Tally::new(from);
    loop {
        let asked = clock();
        if asked >= from + seconds || watch.stops() {
            break;
        }
        let taken = grab();
        let at = clock();
        tally.add(match taken {
            Ok(frame) => Seen { at, word: "new".to_owned(), mark: Some(watch.mark(&frame, &mut comparing)), seconds: Some(at - asked), dropped: false },
            Err(why) => Seen { at, word: format!("failed ({why})"), mark: None, seconds: None, dropped: false },
        });
    }
    let (to, worked) = (clock(), (watch.program)() - worked);
    tally.counted(to, worked - comparing, comparing)
}

/// Hears a lasting capture, in one stretch of time after the other. Each begins where the one before ended, and what came is counted in the one in which it came.
struct Hearing<'a> {
    signs: &'a Receiver<Sign>,
    capture: &'a dyn Runs,
    watch: &'a Watch<'a>,
    begun: f64,
    from: f64,
    /// It came after the end of the last stretch.
    next: Option<Sign>,
    /// The last picture.
    last: Option<Frame>,
}

impl<'a> Hearing<'a> {
    fn new(signs: &'a Receiver<Sign>, capture: &'a dyn Runs, watch: &'a Watch<'a>) -> Self {
        let begun = (watch.clock)();
        Self { signs, capture, watch, begun, from: begun, next: None, last: None }
    }

    /// Counts until the moment `to`, or a little later when a picture is just being cut. The time, the count and the work are those of the same stretch.
    fn until(&mut self, to: f64) -> Counted {
        let clock = &self.watch.clock;
        let (worked, mut comparing) = ((self.watch.program)(), 0.0);
        let mut tally = Tally::new(self.from);
        while !self.watch.stops() {
            let left = to - clock();
            if left <= 0.0 {
                break;
            }
            let next = self.next.take().map_or_else(|| self.signs.recv_timeout(Duration::from_secs_f64(left.min(LOOK))), Ok);
            match next {
                Ok(sign) => self.count(sign, &mut tally, &mut comparing),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => break,
            }
        }
        let (end, worked, compared) = (clock(), (self.watch.program)() - worked, comparing);
        // What came before the end and still waits belongs to this stretch. The work for it does not.
        while let Some(sign) = self.next.take().or_else(|| self.signs.try_recv().ok()) {
            if sign.at >= end {
                self.next = Some(sign);
                break;
            }
            self.count(sign, &mut tally, &mut comparing);
        }
        self.from = end;
        tally.counted(end, worked - compared, compared)
    }

    fn count(&mut self, sign: Sign, tally: &mut Tally, comparing: &mut f64) {
        let Sign { at, word, picture, dropped, age } = sign;
        if at < self.begun {
            return; // it came while the capture was still starting
        }
        let mut word = match word {
            Word::New => "new".to_owned(),
            Word::Started => "first after the start".to_owned(),
            Word::Idle => "idle".to_owned(),
            Word::Blank => "blank".to_owned(),
            Word::Suspended => "suspended".to_owned(),
            Word::Stopped => "stopped".to_owned(),
            Word::Unsaid => "without a word".to_owned(),
            Word::Ended(why) => format!("ended by itself ({why})"),
        };
        let frame = picture.and_then(|Taken { shot, place }| {
            let frame = self.capture.frame(&shot);
            drop((shot, place)); // the next picture may be copied now
            frame.inspect_err(|why| word = format!("not to be cut ({why})")).ok()
        });
        let mark = frame.as_ref().map(|frame| self.watch.mark(frame, comparing));
        tally.add(Seen { at, word, mark, seconds: age, dropped });
        if frame.is_some() {
            self.last = frame;
        }
    }
}

/// How many pixels of the two are the same. The game may have drawn anew between them.
fn compared(alone: &Frame, lasting: Option<&Frame>) -> String {
    match lasting {
        None => ", and the lasting capture gave none to compare with".to_owned(),
        Some(lasting) => {
            let (one, other) = (alone.pixels().view(), lasting.pixels().view());
            if (one.width(), one.height()) != (other.width(), other.height()) {
                return ", in another size than the lasting capture's last one".to_owned();
            }
            let same = one.rows().flatten().zip(other.rows().flatten()).filter(|(one, other)| one == other).count();
            format!(", and {:.1}% of its pixels are those of the lasting capture's last one", 100.0 * same as f64 / (one.width() * one.height()).max(1) as f64)
        }
    }
}

/// A number that two equal pictures share, and two others hardly ever.
fn mark<'a>(rows: impl Iterator<Item = &'a [u8]>) -> u64 {
    let mixed = |mark: u64, value: u64| (mark ^ value).wrapping_mul(0x9E37_79B9_7F4A_7C15).rotate_left(29);
    rows.fold(0, |mark, row| {
        let (eights, rest) = row.as_chunks::<8>();
        rest.iter().fold(eights.iter().fold(mark, |mark, eight| mixed(mark, u64::from_le_bytes(*eight))), |mark, &byte| mixed(mark, u64::from(byte)))
    })
}

/// What came at one moment: a picture with its mark, or only a word.
struct Seen {
    at: f64,
    word: String,
    mark: Option<u64>,
    /// What macOS told of its age, or how long it took.
    seconds: Option<f64>,
    /// A new picture that was not copied, since others still waited.
    dropped: bool,
}

#[derive(Debug, Default, PartialEq)]
struct Counted {
    span: f64,
    pictures: usize,
    dropped: usize,
    /// Those that differ from the one before.
    different: usize,
    /// The longest time without a picture, that to the first and after the last with it.
    gap: f64,
    /// The longest time without a picture or a word.
    silence: f64,
    seconds: Vec<f64>,
    words: BTreeMap<String, usize>,
    /// Seconds that the processor worked for this program in this time: for the pictures, and for comparing them.
    worked: f64,
    comparing: f64,
}

/// Counts what came since a moment.
struct Tally {
    from: f64,
    /// When the last picture came, and the last picture or word.
    picture: f64,
    sign: f64,
    before: Option<u64>,
    counted: Counted,
}

impl Tally {
    fn new(from: f64) -> Self {
        Self { from, picture: from, sign: from, before: None, counted: Counted::default() }
    }

    fn add(&mut self, Seen { at, word, mark, seconds, dropped }: Seen) {
        let counted = &mut self.counted;
        counted.silence = counted.silence.max(at - self.sign);
        self.sign = at;
        *counted.words.entry(word).or_default() += 1;
        counted.dropped += usize::from(dropped);
        if mark.is_some() {
            counted.pictures += 1;
            counted.different += usize::from(mark != self.before);
            counted.gap = counted.gap.max(at - self.picture);
            (self.picture, self.before) = (at, mark);
        }
        counted.seconds.extend(seconds);
    }

    fn counted(self, to: f64, worked: f64, comparing: f64) -> Counted {
        let mut counted = Counted { span: to - self.from, worked, comparing, ..self.counted };
        counted.gap = counted.gap.max(to - self.picture);
        counted.silence = counted.silence.max(to - self.sign);
        counted.seconds.sort_by(f64::total_cmp);
        counted
    }
}

impl Counted {
    fn a_second(&self) -> f64 {
        self.pictures as f64 / self.span
    }

    /// Of 100 of its times, so many are not longer than this one.
    fn within(&self, of_hundred: usize) -> Option<f64> {
        self.seconds.get((self.seconds.len() * of_hundred).div_ceil(100).max(1) - 1).copied()
    }

    fn words(&self) -> String {
        if self.words.is_empty() {
            return "nothing came".to_owned();
        }
        self.words.iter().map(|(word, count)| format!("{count} {word}")).collect::<Vec<_>>().join(", ")
    }

    /// `seconds` says what its times are.
    fn told(&self, seconds: &str) -> String {
        let times = match (self.within(50), self.within(95), self.within(100)) {
            (Some(middle), Some(most), Some(slowest)) => {
                format!("middle {:.0} ms, 95 of 100 within {:.0} ms, longest {:.0} ms", 1000.0 * middle, 1000.0 * most, 1000.0 * slowest)
            }
            _ => "macOS does not tell".to_owned(),
        };
        let share = |worked: f64| 100.0 * worked / self.span;
        format!(
            "  {:.1} pictures a second ({} in {:.1} s, {} of them other than the one before)\n  dropped, since this program was behind: {}\n  longest time without a \
             picture: {:.0} ms\n  {seconds}: {times}\n  what came: {}; longest time without any of it: {:.0} ms\n  this program's work, of one processor core: {:.1}% \
             for the pictures, and {:.1}% for comparing them, which only this measurement does",
            self.a_second(),
            self.pictures,
            self.span,
            self.different,
            self.dropped,
            1000.0 * self.gap,
            self.words(),
            1000.0 * self.silence,
            share(self.worked),
            share(self.comparing),
        )
    }
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;
    use std::io;
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

    use mac_dev::stream::Places;
    use picture::Pixels;
    use system::{Canvas, CaptureFailure, FrameSource, Permissions, Rect, Size, WindowFinder};

    use super::*;

    fn seen(at: f64, word: &str, mark: Option<u64>, seconds: Option<f64>) -> Seen {
        Seen { at, word: word.to_owned(), mark, seconds, dropped: false }
    }

    fn counted(from: f64, to: f64, all: impl IntoIterator<Item = Seen>) -> Counted {
        let mut tally = Tally::new(from);
        all.into_iter().for_each(|seen| tally.add(seen));
        tally.counted(to, 0.5, 0.1)
    }

    #[test]
    fn pictures_gaps_and_words_are_counted() {
        let all = [
            seen(10.1, "new", Some(1), Some(0.03)),
            seen(10.2, "new", Some(1), Some(0.01)),
            seen(10.5, "idle", None, None),
            seen(10.9, "new", Some(2), Some(0.02)),
            seen(11.0, "new", Some(1), Some(0.04)),
            Seen { dropped: true, ..seen(11.0, "new", None, None) },
        ];
        let counted = counted(10.0, 12.0, all);
        assert_eq!((counted.pictures, counted.different, counted.dropped, counted.a_second()), (4, 3, 1, 2.0));
        assert!((counted.gap - 1.0).abs() < 1e-9 && (counted.silence - 1.0).abs() < 1e-9); // nothing came in the last second
        assert_eq!([50, 95, 100].map(|part| counted.within(part)), [Some(0.02), Some(0.04), Some(0.04)]);
        assert_eq!(counted.words(), "1 idle, 5 new");
        let told = counted.told("age");
        for words in [
            "2.0 pictures a second (4 in 2.0 s, 3 of them other",
            "was behind: 1\n",
            "longest time without a picture: 1000 ms",
            "age: middle 20 ms, 95 of 100 within 40 ms, longest 40 ms",
            "25.0% for the pictures, and 5.0% for comparing",
        ] {
            assert!(told.contains(words), "{words} is not in: {told}");
        }
    }

    #[test]
    fn a_word_is_no_picture_but_ends_the_silence() {
        let one = counted(0.0, 1.0, [seen(0.2, "new", Some(1), None), seen(0.6, "idle", None, None)]);
        assert!((one.gap - 0.8).abs() < 1e-9 && (one.silence - 0.4).abs() < 1e-9);
        assert!(one.told("age").contains("age: macOS does not tell"));
        let nothing = counted(0.0, 1.0, []);
        assert_eq!((nothing.pictures, nothing.gap, nothing.silence, nothing.words()), (0, 1.0, 1.0, "nothing came".to_owned()));
    }

    #[test]
    fn equal_pictures_have_one_mark() {
        let picture = [7_u8; 40];
        let mut other = picture;
        other[37] = 8;
        let of = |picture: &[u8]| mark(picture.chunks(20));
        assert_eq!(of(&picture), of(&picture));
        assert_ne!(of(&picture), of(&other));
    }

    /// A made system: the permission, whether the game is there, and how often a picture was taken alone.
    struct Made {
        permitted: bool,
        window: Option<GameWindow>,
        requested: AtomicBool,
        taken: AtomicUsize,
        clock: Clock,
    }

    impl Permissions for Made {
        fn missing(&self) -> Option<String> {
            (!self.permitted).then(|| "the permission is missing".to_owned())
        }

        fn request(&self) {
            self.requested.store(true, Ordering::SeqCst);
        }
    }

    impl WindowFinder for Made {
        fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
            Ok(self.window.clone())
        }

        fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
            Ok(Some(window.clone()))
        }
    }

    fn frame(window: &GameWindow) -> Frame {
        let pixels = Pixels::by_rows(2, 2, |_, into| into.fill([4, 4, 4]));
        Frame::new(pixels, 0.0, window.clone()).unwrap_or_else(|error| unreachable!("{error}"))
    }

    impl FrameSource for Made {
        fn grab(&self, window: &GameWindow, _timeout: Duration) -> Result<Frame, CaptureFailure> {
            self.taken.fetch_add(1, Ordering::SeqCst);
            Ok(frame(window))
        }
    }

    fn made(permitted: bool, there: bool) -> (Arc<Made>, Platform) {
        let place = Rect { x: 0.0, y: 0.0, width: 2.0, height: 2.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen: place, drawing: Size { width: 2, height: 2 }, frame: None };
        // Each look at the clock takes a hundredth of a second, so nothing here waits for the real one.
        let ticks = AtomicUsize::new(0);
        let clock: Clock = Arc::new(move || ticks.fetch_add(1, Ordering::SeqCst) as f64 / 100.0);
        let made = Arc::new(Made { permitted, window: there.then_some(window), requested: AtomicBool::new(false), taken: AtomicUsize::new(0), clock });
        let overlay = || -> Result<Box<dyn Canvas>, String> { Err("none".to_owned()) };
        (made.clone(), Platform { windows: made.clone(), frames: made.clone(), permissions: made, overlay })
    }

    /// Lasting captures that hand over two pictures at once, and how many were started and stopped. `stuck`: stopping fails.
    #[derive(Default)]
    struct Captures {
        clock: Option<Clock>,
        started: Cell<usize>,
        stopped: Arc<AtomicUsize>,
        stuck: bool,
        /// Ctrl+C comes while this one is being started.
        interrupted: Option<(usize, Arc<AtomicBool>)>,
    }

    struct Running(Arc<AtomicUsize>, GameWindow, bool);

    impl Runs for Running {
        fn frame(&self, _: &Shot) -> Result<Frame, String> {
            Ok(frame(&self.1))
        }

        fn stop(&self) -> Result<(), String> {
            self.0.fetch_add(1, Ordering::SeqCst);
            if self.2 { Err("no answer".to_owned()) } else { Ok(()) }
        }
    }

    impl Starts for Captures {
        fn start(&self, window: &GameWindow, _per_second: u32, to: Sender<Sign>) -> Result<Box<dyn Runs>, String> {
            self.started.set(self.started.get() + 1);
            if let Some((_, stop)) = self.interrupted.as_ref().filter(|(at, _)| *at == self.started.get()) {
                stop.store(true, Ordering::SeqCst);
            }
            // The capture has started once this ends, and these come within the next hundredths of a second.
            let now = self.clock.as_ref().map_or(0.0, |clock| clock());
            for later in [0.02, 0.03] {
                let _ = to.send(sign(now + later, true));
            }
            Ok(Box::new(Running(self.stopped.clone(), window.clone(), self.stuck)))
        }
    }

    /// A new picture, or "idle".
    fn sign(at: f64, new: bool) -> Sign {
        let picture = new.then(|| {
            let shot = Shot { bytes: Box::new(vec![4; 16]), height: 2, width: 2, bytes_per_row: 8, bits_per_pixel: 32, arranged: 0x2002, time: at };
            Taken { shot, place: Places::new(1).take().unwrap_or_else(|| unreachable!("the first place is free")) }
        });
        Sign { at, word: if new { Word::New } else { Word::Idle }, picture, dropped: false, age: Some(0.01) }
    }

    fn told(made: &(Arc<Made>, Platform), captures: &Captures) -> (Result<(), String>, String) {
        let mut lines = Vec::new();
        let never = Arc::<AtomicBool>::default();
        let stop = captures.interrupted.as_ref().map_or(&never, |(_, stop)| stop);
        let watch = Watch { clock: made.0.clock.clone(), program: &|| 0.0, thread: &|| 0.0, stop };
        let ended = measure(&made.1, captures, &watch, &Spans { each: 0.2, watched: 1 }, &mut |line| lines.push(line));
        (ended, lines.join("\n"))
    }

    #[test]
    fn without_the_permission_it_says_so_and_asks_for_nothing() {
        let (made, captures) = (made(false, true), Captures::default());
        assert_eq!(told(&made, &captures), (Err("the permission is missing".to_owned()), String::new()));
        assert_eq!((made.0.requested.load(Ordering::SeqCst), made.0.taken.load(Ordering::SeqCst), captures.started.get()), (false, 0, 0));
    }

    #[test]
    fn without_the_game_nothing_is_taken() {
        let (made, captures) = (made(true, false), Captures::default());
        assert!(told(&made, &captures).0.is_err_and(|why| why.contains("Open the game first")));
        assert_eq!((made.0.taken.load(Ordering::SeqCst), captures.started.get()), (0, 0));
    }

    #[test]
    fn each_way_is_measured_and_each_capture_stopped() {
        let made = made(true, true);
        let captures = Captures { clock: Some(made.0.clock.clone()), ..Captures::default() };
        let (ended, told) = told(&made, &captures);
        assert_eq!((ended, captures.started.get(), captures.stopped.load(Ordering::SeqCst)), (Ok(()), 3, 3), "{told}");
        assert!(!made.0.requested.load(Ordering::SeqCst));
        for words in [
            "as today",
            "asked for 20 a second",
            "asked for 60 a second",
            "At least 15 a second",
            "longest time without a picture",
            "100.0% of its pixels",
            "2 new",
            "minimise the game",
            "second 1:",
        ] {
            assert!(told.contains(words), "{words} is not in: {told}");
        }
    }

    #[test]
    fn nothing_is_measured_beside_a_capture_that_may_still_run() {
        let made = made(true, true);
        let captures = Captures { clock: Some(made.0.clock.clone()), stuck: true, ..Captures::default() };
        let (ended, _) = told(&made, &captures);
        assert!(ended.is_err_and(|why| why.contains("did not say that the capture stopped (no answer)")));
        assert_eq!((captures.started.get(), captures.stopped.load(Ordering::SeqCst)), (1, 1));
    }

    #[test]
    fn asked_to_end_it_stops_the_capture_that_runs_and_starts_no_other() {
        for at in 1..=3 {
            let made = made(true, true);
            let captures = Captures { clock: Some(made.0.clock.clone()), interrupted: Some((at, Arc::default())), ..Captures::default() };
            let (ended, _) = told(&made, &captures);
            assert!(ended.is_err_and(|why| why.contains("as you asked")));
            assert_eq!((captures.started.get(), captures.stopped.load(Ordering::SeqCst)), (at, at));
        }
    }

    #[test]
    fn each_sign_counts_in_the_stretch_in_which_it_came() {
        let (made, stopped) = (made(true, true).0, Arc::default());
        let window = made.window.clone().unwrap_or_else(|| unreachable!("it is there"));
        let capture = Running(stopped, window, false);
        let now = Arc::new(std::sync::Mutex::new(10.0));
        let time = now.clone();
        let stop = AtomicBool::new(false);
        // Each look at the clock takes a tenth of a second.
        let clock: Clock = Arc::new(move || {
            let mut now = time.lock().unwrap_or_else(std::sync::PoisonError::into_inner);
            *now += 0.1;
            *now
        });
        let watch = Watch { clock, program: &|| 0.0, thread: &|| 0.0, stop: &stop };
        let (to, signs) = mpsc::channel();
        let mut hearing = Hearing::new(&signs, &capture, &watch); // it begins at 10.1
        for at in [9.0, 10.15, 10.2, 10.25, 10.3, 11.5, 11.55] {
            let _ = to.send(sign(at, true));
        }
        let first = hearing.until(10.35); // looks at 10.2, 10.3 and 10.4, and ends at 10.5
        assert_eq!((first.pictures, (first.span * 10.0).round()), (4, 4.0));
        let second = hearing.until(10.55); // ends at 10.7, before the next one came
        assert_eq!((second.pictures, (second.span * 10.0).round()), (0, 2.0));
        let third = hearing.until(11.65);
        assert_eq!(third.pictures, 2); // the first of them had been taken out of the line before
        assert!((third.gap - (11.5 - 10.7)).abs() < 0.01);
    }

    #[test]
    fn the_work_of_comparing_is_not_counted_for_the_pictures() {
        // Each comparison takes a quarter of a second of work, and nothing else takes any.
        let (work, calls) = (Cell::new(0.0), Cell::new(0));
        let thread = || {
            calls.set(calls.get() + 1);
            work.set(work.get() + if calls.get() % 2 == 0 { 0.25 } else { 0.0 });
            work.get()
        };
        let (made, stop) = (made(true, true).0, AtomicBool::new(false));
        let watch = Watch { clock: made.clock.clone(), program: &|| work.get(), thread: &thread, stop: &stop };
        let window = made.window.clone().unwrap_or_else(|| unreachable!("it is there"));
        let one = alone(&|| Ok(frame(&window)), &watch, 0.1);
        assert!(one.pictures > 0);
        assert_eq!((one.worked, one.comparing), (0.0, 0.25 * one.pictures as f64));
        let capture = Running(Arc::default(), window, false);
        let (to, signs) = mpsc::channel();
        let mut hearing = Hearing::new(&signs, &capture, &watch);
        (1..=3).for_each(|at| drop(to.send(sign(hearing.begun + 0.001 * f64::from(at), true))));
        drop(to); // nothing more comes, so nothing is waited for
        let lasting = hearing.until(hearing.begun + 0.5);
        assert_eq!((lasting.pictures, lasting.worked, lasting.comparing), (3, 0.0, 0.75));
    }

    #[test]
    fn the_time_for_a_picture_ends_before_it_is_compared() {
        let now = Arc::new(AtomicUsize::new(0)); // in milliseconds
        let time = now.clone();
        let clock: Clock = Arc::new(move || time.load(Ordering::SeqCst) as f64 / 1000.0);
        let thread = || now.fetch_add(500, Ordering::SeqCst) as f64;
        let stop = AtomicBool::new(false);
        let watch = Watch { clock, program: &|| 0.0, thread: &thread, stop: &stop };
        let window = made(true, true).0.window.clone().unwrap_or_else(|| unreachable!("it is there"));
        let grab = || {
            now.fetch_add(80, Ordering::SeqCst);
            Ok(frame(&window))
        };
        let one = alone(&grab, &watch, 1.0);
        assert!(one.within(100).is_some_and(|longest| (longest - 0.08).abs() < 1e-9), "{one:?}");
    }
}
