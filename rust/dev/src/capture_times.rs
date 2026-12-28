//! `cargo dev capture-times`, for the owner alone, with the game open: how many pictures of the game a second macOS gives, one at a time as today, and by
//! one capture that lasts (`mac::stream`). Whether LeafPeek is to use the second depends on it.
//!
//! No picture is shown or written. One is kept in memory only until it was compared with the next. It never asks macOS for the permission to record the
//! screen: without it, it says so and ends.

use std::collections::BTreeMap;
use std::sync::Arc;
use std::sync::mpsc::{self, Receiver, Sender};
use std::time::{Duration, Instant};

use mac::grab::Shot;
use mac::stream::{Lasting, Sign, Word, processor_time};
use system::{Clock, Frame, GameWindow, Platform};

const GRAB: Duration = Duration::from_secs(1);
/// The most pictures a second that are asked for: the highest number of the setting, and what a screen usually shows.
const ASKED: [u32; 2] = [20, 60];
/// So many a second, at the setting 20, make the lasting capture worth it (the item's spec).
const ENOUGH: f64 = 15.0;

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
        Ok(Box::new(Lasting::start(window, per_second, self.0.clone(), to)?))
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

pub fn run() -> Result<bool, String> {
    let begun = Instant::now();
    let clock: Clock = Arc::new(move || begun.elapsed().as_secs_f64());
    measure(&mac::platform(clock.clone()), &Here(clock.clone()), &clock, &Spans { each: 20.0, watched: 30 }, &mut |line| println!("{line}")).map(|()| true)
}

fn measure(platform: &Platform, lasting: &impl Starts, clock: &Clock, spans: &Spans, say: &mut dyn FnMut(String)) -> Result<(), String> {
    if let Some(missing) = platform.permissions.missing() {
        return Err(missing);
    }
    let window = platform.windows.find_game_window().map_err(|error| error.to_string())?.ok_or("The game's window was not found. Open the game first.")?;
    let grab = || platform.frames.grab(&window, GRAB).map_err(|failure| format!("{} {}", failure.reason.word(), failure.detail));
    grab().map_err(|why| format!("No picture could be taken: {why}"))?; // the first one also searches for the window
    say(format!("The game draws at {} x {}. Play on as usual for {:.0} seconds.", window.drawing.width, window.drawing.height, 3.0 * spans.each));

    let (from, worked) = (clock(), processor_time());
    let to = from + spans.each;
    let alone = std::iter::from_fn(|| {
        let asked = clock();
        (asked < to).then(|| match grab() {
            Ok(frame) => Seen { at: clock(), word: "new".to_owned(), mark: Some(mark(frame.pixels().view().rows().map(<[_]>::as_flattened))), seconds: Some(clock() - asked) },
            Err(why) => Seen { at: clock(), word: format!("failed ({why})"), mark: None, seconds: None },
        })
    });
    let counted = Counted::of(from, to, alone);
    say(format!("\nOne picture at a time, as today:\n{}", counted.told("time for one, until it is ready to read", processor_time() - worked)));

    for per_second in ASKED {
        let (sender, signs) = mpsc::channel();
        let (asked, worked) = (clock(), processor_time());
        let capture = lasting.start(&window, per_second, sender)?;
        let from = clock();
        let mut last = None;
        let counted = Counted::of(from, from + spans.each, heard(&signs, clock, from + spans.each, &mut last));
        say(format!("\nOne lasting capture, asked for {per_second} a second (started in {:.2} s):", from - asked));
        say(counted.told("age when copied, since the screen showed it", processor_time() - worked));
        if per_second == 20 {
            let enough = if counted.a_second() >= ENOUGH { "yes" } else { "no" };
            say(format!("  At least {ENOUGH:.0} a second: {enough}"));
        }
        say(match grab() {
            Ok(frame) => format!("  A picture taken alone meanwhile: came{}", compared(&frame, last.as_ref().map(|shot| capture.frame(shot)))),
            Err(why) => format!("  A picture taken alone meanwhile: failed ({why})"),
        });
        let stopping = clock();
        let stopped = capture.stop().map_or_else(|why| format!("not stopped: {why}"), |()| "stopped".to_owned());
        say(format!("  {stopped}, after {:.2} s", clock() - stopping));
    }
    watch(&window, lasting, clock, spans, say)
}

/// A line for each second in which the player minimises the game and moves it, to see whether the capture goes on by itself.
fn watch(window: &GameWindow, lasting: &impl Starts, clock: &Clock, spans: &Spans, say: &mut dyn FnMut(String)) -> Result<(), String> {
    say(format!("\nNow, within {} seconds: minimise the game, wait 3 seconds, and bring it back. With a second screen, drag it there too.", spans.watched));
    let (sender, signs) = mpsc::channel();
    let capture = lasting.start(window, 20, sender)?;
    let begun = clock();
    for second in 0..spans.watched {
        let from = begun + second as f64;
        let counted = Counted::of(from, from + 1.0, heard(&signs, clock, from + 1.0, &mut None));
        say(format!("  second {}: {}", second + 1, counted.words()));
    }
    capture.stop()
}

/// What the capture says until the moment `to`. `last` is its last picture.
fn heard<'a>(signs: &'a Receiver<Sign>, clock: &'a Clock, to: f64, last: &'a mut Option<Shot>) -> impl Iterator<Item = Seen> + 'a {
    std::iter::from_fn(move || {
        let sign = signs.recv_timeout(Duration::try_from_secs_f64(to - clock()).unwrap_or_default()).ok()?;
        let word = match sign.word {
            Word::New => "new".to_owned(),
            Word::Started => "first after the start".to_owned(),
            Word::Idle => "idle".to_owned(),
            Word::Blank => "blank".to_owned(),
            Word::Suspended => "suspended".to_owned(),
            Word::Stopped => "stopped".to_owned(),
            Word::Unsaid => "without a word".to_owned(),
            Word::Ended(why) => format!("ended by itself ({why})"),
        };
        let mark = sign.shot.as_ref().map(|shot| mark(shot.bytes.chunks(shot.bytes_per_row.max(1)).map(|row| row.get(..4 * shot.width).unwrap_or(row))));
        if sign.shot.is_some() {
            *last = sign.shot;
        }
        Some(Seen { at: sign.at, word, mark, seconds: sign.age })
    })
    .take_while(move |seen| seen.at <= to)
}

/// How many pixels of the two are the same. The game may have drawn anew between them.
fn compared(alone: &Frame, lasting: Option<Result<Frame, String>>) -> String {
    match lasting {
        None => ", and the lasting capture gave none to compare with".to_owned(),
        Some(Err(why)) => format!(", and the lasting capture's last one could not be cut: {why}"),
        Some(Ok(lasting)) => {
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
}

#[derive(Debug, Default, PartialEq)]
struct Counted {
    span: f64,
    pictures: usize,
    /// Those that differ from the one before.
    different: usize,
    /// The longest time without a picture, that to the first and after the last with it.
    gap: f64,
    /// The longest time without a picture or a word.
    silence: f64,
    seconds: Vec<f64>,
    words: BTreeMap<String, usize>,
}

impl Counted {
    fn of(from: f64, to: f64, all: impl Iterator<Item = Seen>) -> Self {
        let mut counted = Self { span: to - from, ..Self::default() };
        let (mut picture, mut sign, mut before) = (from, from, None);
        for Seen { at, word, mark, seconds } in all {
            counted.silence = counted.silence.max(at - sign);
            sign = at;
            *counted.words.entry(word).or_default() += 1;
            if mark.is_some() {
                counted.pictures += 1;
                counted.different += usize::from(mark != before);
                counted.gap = counted.gap.max(at - picture);
                (picture, before) = (at, mark);
            }
            counted.seconds.extend(seconds);
        }
        counted.gap = counted.gap.max(to - picture);
        counted.silence = counted.silence.max(to - sign);
        counted.seconds.sort_by(f64::total_cmp);
        counted
    }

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

    /// `seconds` says what its times are, and `worked` how long the processor worked for this program.
    fn told(&self, seconds: &str, worked: f64) -> String {
        let times = match (self.within(50), self.within(95), self.within(100)) {
            (Some(middle), Some(most), Some(slowest)) => {
                format!("middle {:.0} ms, 95 of 100 within {:.0} ms, longest {:.0} ms", 1000.0 * middle, 1000.0 * most, 1000.0 * slowest)
            }
            _ => "macOS does not tell".to_owned(),
        };
        format!(
            "  {:.1} pictures a second ({} in {:.0} s, {} of them other than the one before)\n  slowest gap between two pictures: {:.0} ms\n  {seconds}: {times}\n  \
             what came: {}; longest time without any of it: {:.0} ms\n  this program's work: {:.0}% of one processor core",
            self.a_second(),
            self.pictures,
            self.span,
            self.different,
            1000.0 * self.gap,
            self.words(),
            1000.0 * self.silence,
            100.0 * worked / self.span,
        )
    }
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;
    use std::io;
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

    use picture::Pixels;
    use system::{Canvas, CaptureFailure, FrameSource, Permissions, Rect, Size, WindowFinder};

    use super::*;

    fn seen(at: f64, word: &str, mark: Option<u64>, seconds: Option<f64>) -> Seen {
        Seen { at, word: word.to_owned(), mark, seconds }
    }

    #[test]
    fn pictures_gaps_and_words_are_counted() {
        let all = [
            seen(10.1, "new", Some(1), Some(0.03)),
            seen(10.2, "new", Some(1), Some(0.01)),
            seen(10.5, "idle", None, None),
            seen(10.9, "new", Some(2), Some(0.02)),
            seen(11.0, "new", Some(1), Some(0.04)),
        ];
        let counted = Counted::of(10.0, 12.0, all.into_iter());
        assert_eq!((counted.pictures, counted.different, counted.a_second()), (4, 3, 2.0));
        assert!((counted.gap - 1.0).abs() < 1e-9 && (counted.silence - 1.0).abs() < 1e-9); // nothing came in the last second
        assert_eq!([50, 95, 100].map(|part| counted.within(part)), [Some(0.02), Some(0.04), Some(0.04)]);
        assert_eq!(counted.words(), "1 idle, 4 new");
        let told = counted.told("age", 0.5);
        assert!(told.contains("2.0 pictures a second (4 in 2 s, 3 of them other") && told.contains("slowest gap between two pictures: 1000 ms"), "{told}");
        assert!(told.contains("age: middle 20 ms, 95 of 100 within 40 ms, longest 40 ms") && told.contains("25% of one"), "{told}");
    }

    #[test]
    fn a_word_is_no_picture_but_ends_the_silence() {
        let counted = Counted::of(0.0, 1.0, [seen(0.2, "new", Some(1), None), seen(0.6, "idle", None, None)].into_iter());
        assert!((counted.gap - 0.8).abs() < 1e-9 && (counted.silence - 0.4).abs() < 1e-9);
        assert!(counted.told("age", 0.0).contains("age: macOS does not tell"));
        let nothing = Counted::of(0.0, 1.0, std::iter::empty());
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

    /// Lasting captures that hand over two pictures at once, and how many were started and stopped.
    #[derive(Default)]
    struct Captures {
        clock: Option<Clock>,
        started: Cell<usize>,
        stopped: Arc<AtomicUsize>,
    }

    struct Running(Arc<AtomicUsize>, GameWindow);

    impl Runs for Running {
        fn frame(&self, _: &Shot) -> Result<Frame, String> {
            Ok(frame(&self.1))
        }

        fn stop(&self) -> Result<(), String> {
            self.0.fetch_add(1, Ordering::SeqCst);
            Ok(())
        }
    }

    impl Starts for Captures {
        fn start(&self, window: &GameWindow, _per_second: u32, to: Sender<Sign>) -> Result<Box<dyn Runs>, String> {
            self.started.set(self.started.get() + 1);
            for _ in 0..2 {
                let at = self.clock.as_ref().map_or(0.0, |clock| clock());
                let shot = Shot { bytes: vec![4; 16], height: 2, width: 2, bytes_per_row: 8, bits_per_pixel: 32, arranged: 0x2002, time: at };
                let _ = to.send(Sign { at, word: Word::New, shot: Some(shot), age: Some(0.01) });
            }
            Ok(Box::new(Running(self.stopped.clone(), window.clone())))
        }
    }

    fn told(made: &(Arc<Made>, Platform), captures: &Captures) -> (Result<(), String>, String) {
        let mut lines = Vec::new();
        let ended = measure(&made.1, captures, &made.0.clock, &Spans { each: 0.2, watched: 1 }, &mut |line| lines.push(line));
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
        for words in ["as today", "asked for 20 a second", "asked for 60 a second", "At least 15 a second", "100.0% of its pixels", "2 new", "minimise the game", "second 1:"] {
            assert!(told.contains(words), "{words} is not in: {told}");
        }
    }
}
