//! The engine at work: its thread, its inputs, errors, stopping and the kept picture. Follows `tests/test_engine.py`, `tests/test_channel_hurry.py`,
//! `tests/test_picture_rate.py` and `tests/test_reading_status.py`. What it reads and tells is compared with Python by `rust/books/engine_runs.jsonl.gz`.

use std::collections::VecDeque;
use std::io;
use std::path::Path;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

use files::Memory;
use leafpeek_engine::inputs::{FrameInput, Given, LocalCapture, MOST_WAITING, PushInput, Replay, Stopped};
use leafpeek_engine::seen::Around;
use leafpeek_engine::{Data, Engine, Event, GameWindow, Level, Log, Look, Observation, Options, Picture, png_files};
use picture::{LetterSet, Pixels, View};
use reader::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, Reasons};
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, Permissions, Platform, Rect, Size, WindowFinder};
use types::{Fact, Reading, Unread, Value};

type Done = Result<(), String>;

/// Longer than anything here takes; only a fault lets it pass.
const PATIENCE: Duration = Duration::from_secs(20);

fn pixels(name: &str) -> Result<Arc<Pixels>, String> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures").join(name);
    let data = std::fs::read(&path).map_err(|error| error.to_string())?;
    png_files::decoded(&data).map(Arc::new).ok_or_else(|| format!("{name} is no picture"))
}

fn bar(level: i64) -> Result<Arc<Pixels>, String> {
    pixels(&format!("bar-level-{:03}-own-mac.png", level - 40))
}

fn window(pixels: &Pixels) -> GameWindow {
    let drawing = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
    let screen = Rect { x: 0.0, y: 0.0, width: drawing.width.into(), height: drawing.height.into() };
    GameWindow { id: 7, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None }
}

fn picture(time: f64, pixels: &Arc<Pixels>) -> Observation {
    Observation { time, look: Look::Picture(Picture { window: window(pixels), pixels: pixels.clone(), again: false, parts: None, surface: None }) }
}

fn nothing(time: f64, reason: CaptureReason) -> Observation {
    Observation { time, look: Look::Nothing { reason, window: None } }
}

fn recorded(all: Vec<Result<Observation, String>>) -> Arc<Replay> {
    Arc::new(Replay::new(Box::new(all.into_iter()), None, None))
}

/// What the log was told.
#[derive(Clone, Default)]
struct Lines(Arc<Mutex<Vec<String>>>);

impl Lines {
    fn around(&self) -> Around {
        let (lines, files) = (self.0.clone(), Arc::new(Memory::new(|| 0.0)));
        let read = files.clone();
        let write = move |level: Level, line: &str| lines.lock().unwrap_or_else(PoisonError::into_inner).push(format!("{level:?}: {line}"));
        Around { files, read: Arc::new(move |path| files::Files::read(&*read, path)), now: Arc::new(String::new), log: Log::to(write) }
    }

    fn all(&self) -> Vec<String> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).clone()
    }
}

fn engine(frames: Arc<dyn FrameInput>) -> Result<Engine, String> {
    Engine::new(frames, Options::new(Lines::default().around()))
}

fn keeping(frames: Arc<dyn FrameInput>) -> Result<Engine, String> {
    Engine::new(frames, Options { keep_last_picture: true, ..Options::new(Lines::default().around()) })
}

fn whole(engine: &Engine, name: &str) -> Option<i64> {
    match engine.state().now().values.get(name)?.value {
        Some(Value::Whole(number)) => Some(number),
        _ => None,
    }
}

fn kinds(events: &[Event]) -> Vec<&'static str> {
    events.iter().map(|event| event.kind).collect()
}

/// A clock that stands where it is put.
#[derive(Clone, Default)]
struct Hands(Arc<AtomicU64>);

impl Hands {
    fn now(&self) -> f64 {
        f64::from_bits(self.0.load(Ordering::SeqCst))
    }

    fn put(&self, time: f64) {
        self.0.store(time.to_bits(), Ordering::SeqCst);
    }

    fn clock(&self) -> Clock {
        let hands = self.clone();
        Arc::new(move || hands.now())
    }

    fn pushed(&self) -> Arc<PushInput> {
        Arc::new(PushInput::new(self.clock(), MOST_WAITING, None))
    }
}

/// Gives these one after the other, each error included, and then the end.
struct Listed(Mutex<VecDeque<Result<Observation, String>>>);

impl FrameInput for Listed {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).pop_front().transpose()
    }
}

#[test]
fn a_function_and_a_subscription_get_the_events_of_a_recording() -> Done {
    let all = [bar(40)?, bar(41)?, bar(41)?].iter().zip([0.0, 0.25, 0.5]).map(|(pixels, time)| Ok(picture(time, pixels))).collect();
    let engine = engine(recorded(all))?;
    let (tell, told) = channel();
    let level = move |event: &Event| drop(tell.send(event.get("new").and_then(Data::values).and_then(|new| new.get("level")).cloned()));
    engine.on("value_changed:level", level).map_err(|error| error.to_string())?;
    let hp = engine.subscribe(["value_changed:hp"]);
    engine.start()?;
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())));
    engine.stop();
    assert_eq!(told.iter().collect::<Vec<_>>(), [Some(Value::Whole(40)), Some(Value::Whole(41))]);
    assert_eq!(hp.poll().len(), 2);
    assert_eq!((whole(&engine, "exp"), engine.last_error()), (Some(244_913), String::new()));
    Ok(())
}

#[test]
fn an_engine_runs_once() -> Done {
    let engine = engine(recorded(Vec::new()))?;
    assert!(engine.wait(None)); // not started, so there is nothing to wait for
    engine.start()?;
    assert!(engine.start().is_err_and(|why| why.contains("make a new one")));
    engine.stop();
    assert!(engine.start().is_err_and(|why| why.contains("make a new one")));
    Ok(())
}

/// An input that lacks something at first.
struct Lacking(AtomicUsize);

impl FrameInput for Lacking {
    fn open(&self) -> Result<(), String> {
        if self.0.fetch_add(1, Ordering::SeqCst) == 0 { Err("it is not allowed".to_owned()) } else { Ok(()) }
    }

    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(None)
    }
}

#[test]
fn what_is_missing_is_said_at_the_start_which_can_be_tried_again() -> Done {
    let engine = engine(Arc::new(Lacking(AtomicUsize::new(0))))?;
    assert_eq!(engine.start(), Err("it is not allowed".to_owned()));
    engine.start()?;
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())));
    Ok(())
}

#[test]
fn an_engine_that_was_stopped_does_not_start() -> Done {
    let engine = engine(recorded(Vec::new()))?;
    engine.stop();
    assert!(engine.start().is_err() && engine.wait(None));
    Ok(())
}

/// Waits in its second look until it is closed or let go.
struct Held {
    first: Mutex<Option<Observation>>,
    waits: Sender<()>,
    go: Mutex<Receiver<()>>,
    close: Option<Sender<()>>,
}

impl FrameInput for Held {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        if let Some(first) = self.first.lock().unwrap_or_else(PoisonError::into_inner).take() {
            return Ok(Some(first));
        }
        let _ = self.waits.send(());
        let _ = self.go.lock().unwrap_or_else(PoisonError::into_inner).recv_timeout(PATIENCE);
        Ok(Some(nothing(0.25, CaptureReason::TimedOut))) // as the Mac's capture ends a waiting picture when it is closed
    }

    fn close(&self) {
        if let Some(close) = &self.close {
            let _ = close.send(());
        }
    }
}

#[test]
fn stopping_while_a_picture_is_taken_changes_nothing() -> Done {
    let ((waits, waiting), (close, go)) = (channel(), channel());
    let source = Held { first: Mutex::new(Some(picture(0.0, &bar(41)?))), waits, go: Mutex::new(go), close: Some(close) };
    let engine = engine(Arc::new(source))?;
    let paused = engine.subscribe(["capture_paused"]);
    engine.start()?;
    waiting.recv_timeout(PATIENCE).map_err(|error| error.to_string())?;
    engine.stop();
    assert!(paused.poll().is_empty() && engine.state().now().values.get("hp").is_some_and(|hp| hp.visible));
    Ok(())
}

#[test]
fn stop_returns_soon_while_a_capture_and_a_function_are_stuck() -> Done {
    let ((waits, waiting), (release, go), (held, function)) = (channel(), channel(), channel::<()>());
    let engine = engine(Arc::new(Held { first: Mutex::new(Some(picture(0.0, &bar(41)?))), waits, go: Mutex::new(go), close: None }))?;
    let stuck = move |_: &Event| _ = function.recv_timeout(PATIENCE);
    engine.on("value_changed", stuck).map_err(|error| error.to_string())?;
    engine.start()?;
    waiting.recv_timeout(PATIENCE).map_err(|error| error.to_string())?;
    let started = Instant::now();
    engine.stop();
    assert!(started.elapsed() < PATIENCE / 2); // it has limits of its own, 0.8 seconds each
    assert!(!engine.wait(Some(0.0)) && !engine.wait(Some(0.05))); // its thread still waits for the picture, so it has not ended
    drop((release, held));
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())) && engine.wait(None));
    Ok(())
}

#[test]
fn a_function_can_stop_the_engine() -> Done {
    let engine = Arc::new(engine(recorded(vec![Ok(picture(0.0, &bar(41)?))]))?);
    let ((tell, told), stopping) = (channel(), Arc::downgrade(&engine));
    let stop = move |event: &Event| {
        if let Some(engine) = stopping.upgrade() {
            engine.stop();
            let _ = tell.send(event.kind);
        }
    };
    engine.on("stint_started", stop).map_err(|error| error.to_string())?;
    engine.start()?;
    assert_eq!(told.recv_timeout(PATIENCE), Ok("stint_started"));
    Ok(())
}

#[test]
fn an_error_gives_one_event_and_the_engine_carries_on() -> Done {
    let (lines, lost) = (Lines::default(), || Err("OSError: the picture was lost".to_owned()));
    let all = [Ok(picture(1.0, &bar(40)?)), lost(), lost(), Ok(picture(2.0, &bar(41)?)), lost()];
    let engine = Engine::new(Arc::new(Listed(Mutex::new(all.into()))), Options::new(lines.around()))?;
    let events = engine.subscribe(["problem", "value_changed:job"]);
    let started = Instant::now();
    engine.start()?;
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())));
    assert!(started.elapsed() >= Duration::from_millis(300)); // a tenth of a second after each error, so that a processor is not kept busy
    let events = events.poll();
    // Said once while it goes on, and again when it comes back after a good picture.
    assert_eq!(kinds(&events), ["value_changed", "problem", "problem"]);
    let text = |event: &Event| event.get("text").and_then(Data::text).map(str::to_owned);
    assert_eq!(events.iter().filter_map(text).collect::<Vec<_>>(), ["OSError: the picture was lost"; 2]);
    assert_eq!(events.iter().map(|event| event.time).collect::<Vec<_>>(), [1.0, 1.0, 2.0]);
    assert_eq!((whole(&engine, "hp"), engine.last_error()), (Some(1381), "OSError: the picture was lost".to_owned()));
    assert_eq!(lines.all(), ["Error: the engine could not handle a picture: OSError: the picture was lost"; 2]);
    engine.stop();
    Ok(())
}

#[test]
fn one_observation_can_be_taken_without_a_thread() -> Done {
    let (hands, picture) = (Hands::default(), bar(41)?);
    let frames = hands.pushed();
    let engine = engine(frames.clone())?;
    let take = || engine.take(|| Ok(frames.poll()));
    assert_eq!(take(), None);
    frames.submit(Given::Pixels(picture.clone()), false, None)?;
    assert_eq!((take(), whole(&engine, "level")), (Some(true), Some(41)));
    assert_eq!((engine.take(|| Err("no picture".to_owned())), engine.last_error()), (Some(false), "no picture".to_owned()));
    engine.stop();
    frames.submit(Given::Pixels(picture), false, None)?;
    assert_eq!(take(), None); // stopped
    Ok(())
}

#[test]
fn what_breaks_off_is_told_and_does_not_end_the_engine() -> Done {
    struct Breaking(AtomicUsize);
    impl FrameInput for Breaking {
        fn now(&self) -> f64 {
            0.0
        }

        fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
            let looked = self.0.fetch_add(1, Ordering::SeqCst);
            assert!(looked > 0, "on purpose");
            Ok((looked == 1).then(|| nothing(1.0, CaptureReason::Minimized)))
        }
    }
    let engine = engine(Arc::new(Breaking(AtomicUsize::new(0))))?;
    let events = engine.subscribe(["problem"]);
    engine.start()?;
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())));
    let events = events.poll();
    let told = events.first().and_then(|event| event.get("text")).and_then(Data::text).unwrap_or_default();
    assert!(told.starts_with("it broke at engine/tests/running.rs:"), "its own words can hold what was read: {told}");
    assert_eq!(engine.last_error(), "");
    Ok(())
}

#[test]
fn the_kept_picture_holds_what_was_read_and_goes_when_it_is_old() -> Done {
    let (hands, pixels) = (Hands::default(), bar(41)?);
    let engine = keeping(hands.pushed())?;
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age().is_none());
    hands.put(10.5);
    engine.process(&picture(10.0, &pixels), None);
    let kept = engine.kept_picture().ok_or("a picture is kept")?;
    assert!(Arc::ptr_eq(&kept.pixels, &pixels) && kept.time == 10.0 && kept.letters == LetterSet::Crossover);
    assert_eq!(kept.readings.get("level").and_then(|reading| reading.value.clone()), Some(Value::Whole(41)));
    assert_eq!(engine.newest_picture_age(), Some(0.5));
    hands.put(12.0);
    assert!(engine.kept_picture().is_some()); // exactly 2 seconds old
    hands.put(12.5);
    assert!(engine.kept_picture().is_none());
    hands.put(10.0);
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age() == Some(0.0));
    Ok(())
}

#[test]
fn a_moment_without_a_picture_keeps_it_until_the_window_goes_or_two_seconds_pass() -> Done {
    let (hands, pixels) = (Hands::default(), bar(41)?);
    let engine = keeping(hands.pushed())?;
    engine.process(&picture(0.0, &pixels), None);
    engine.process(&nothing(1.0, CaptureReason::TimedOut), None);
    assert!(engine.kept_picture().is_some());
    engine.process(&nothing(1.2, CaptureReason::Minimized), None);
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age().is_none());
    hands.put(3.0);
    engine.process(&picture(3.0, &pixels), None);
    assert!(engine.kept_picture().is_some());
    engine.process(&nothing(5.5, CaptureReason::TimedOut), None);
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age() == Some(0.0));
    Ok(())
}

#[test]
fn nothing_is_kept_by_default_or_after_stop() -> Done {
    let (hands, pixels) = (Hands::default(), bar(41)?);
    let plain = engine(hands.pushed())?;
    plain.process(&picture(0.0, &pixels), None);
    assert!(plain.kept_picture().is_none() && plain.newest_picture_age().is_none());
    let engine = keeping(hands.pushed())?;
    engine.process(&picture(0.0, &pixels), None);
    engine.stop();
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age().is_none());
    engine.process(&picture(0.0, &pixels), None); // one that was being read when stop came
    assert!(engine.kept_picture().is_none() && engine.newest_picture_age().is_none());
    Ok(())
}

#[test]
fn a_helper_that_does_not_exist_is_refused() {
    let options = Options { helpers: (&[], &["no_such"]), ..Options::new(Lines::default().around()) };
    assert!(Engine::new(recorded(Vec::new()), options).is_err_and(|why| why.contains("no_such")));
}

/// The running game, which shows what the test says, with a clock that only moves when somebody waits.
struct Game {
    hands: Hands,
    shows: Mutex<Shows>,
    waits: Mutex<Vec<f64>>,
}

#[derive(Clone)]
enum Shows {
    Gone,
    Broken,
    Nothing(CaptureReason),
    Picture(Arc<Pixels>),
}

impl Game {
    fn shown(&self) -> Shows {
        self.shows.lock().unwrap_or_else(PoisonError::into_inner).clone()
    }
}

impl WindowFinder for Game {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok(match self.shown() {
            Shows::Gone => None,
            Shows::Picture(pixels) => Some(window(&pixels)),
            _ => Some(window(&Pixels::by_rows(1, 1, |_, _| ()))),
        })
    }

    fn refresh(&self, _window: &GameWindow) -> io::Result<Option<GameWindow>> {
        self.find_game_window()
    }
}

impl FrameSource for Game {
    fn grab(&self, window: &GameWindow, _timeout: Duration) -> Result<Frame, CaptureFailure> {
        match self.shown() {
            Shows::Picture(pixels) => Frame::new((*pixels).clone(), 0.0, window.clone()).map_err(|_| CaptureFailure::new(CaptureReason::Failed, "")),
            Shows::Nothing(reason) => Err(CaptureFailure::new(reason, "")),
            Shows::Broken => {
                assert_eq!(window.id, 0, "the picture was lost"); // as an error of Python in the middle of a capture
                Err(CaptureFailure::new(CaptureReason::Failed, ""))
            }
            Shows::Gone => Err(CaptureFailure::new(CaptureReason::WindowGone, "")),
        }
    }
}

struct Allowed;

impl Permissions for Allowed {
    fn missing(&self) -> Option<String> {
        None
    }
}

/// An engine on that game, taking one picture after the other as its thread does.
struct Capture {
    game: Arc<Game>,
    frames: Arc<LocalCapture>,
    engine: Engine,
    stopped: Stopped,
}

impl Capture {
    fn new(rate: Option<f64>) -> Result<Self, String> {
        let game = Arc::new(Game { hands: Hands::default(), shows: Mutex::new(Shows::Gone), waits: Mutex::default() });
        let platform = Platform { windows: game.clone(), frames: game.clone(), permissions: Arc::new(Allowed), overlay: || Err("none here".to_owned()) };
        let (frames, waited) = (Arc::new(LocalCapture::new(platform, rate, game.hands.clock())), game.clone());
        let stopped = Stopped::pausing(Arc::new(move |seconds| {
            waited.waits.lock().unwrap_or_else(PoisonError::into_inner).push((seconds * 1e6).round() / 1e6);
            waited.hands.put(waited.hands.now() + seconds);
        }));
        Ok(Self { engine: engine(frames.clone())?, game, frames, stopped })
    }

    /// How long the engine waited before it took each of these.
    fn show(&self, all: &[&Shows]) -> Vec<f64> {
        for one in all {
            *self.game.shows.lock().unwrap_or_else(PoisonError::into_inner) = (*one).clone();
            self.engine.take(|| self.frames.next(&self.stopped));
        }
        std::mem::take(&mut self.game.waits.lock().unwrap_or_else(PoisonError::into_inner))
    }
}

/// The screens on the way into the game: the login, the channels, and the characters.
fn entering() -> Result<[Shows; 3], String> {
    let of = |number: usize| pixels(&format!("story-entering-{number:03}-own-mac.png")).map(Shows::Picture);
    Ok([of(0)?, of(1)?, of(5)?])
}

#[test]
fn the_capture_keeps_the_pace_that_holds_and_searches_every_two_seconds() -> Done {
    let ([login, ..], capture) = (entering()?, Capture::new(None)?);
    assert_eq!(capture.show(&[&login, &login, &login]), [0.25; 2]); // no wait before the first
    capture.frames.set_rate(1.0);
    assert_eq!(capture.show(&[&login, &login]), [0.25, 1.0]);
    for rate in [20.0, -1.0] {
        // More than five a second, or no limit: looks come five times a second all the same
        capture.frames.set_rate(rate);
        capture.show(&[&login]);
        assert_eq!(capture.show(&[&login, &login]), [0.2; 2]);
    }
    capture.frames.set_rate(1.0);
    capture.show(&[&login]);
    assert_eq!(capture.show(&[&Shows::Gone, &Shows::Gone, &login, &login]), [1.0, 2.0, 2.0, 1.0]);
    capture.game.hands.put(capture.game.hands.now() + 3.0); // reading the last one took this long
    assert_eq!(capture.show(&[&login]), [0.0; 0]);
    assert_eq!((capture.frames.usual_rate(), Capture::new(Some(10.0))?.frames.usual_rate()), (Some(4.0), None));
    Ok(())
}

#[test]
fn pictures_come_twice_as_often_while_the_channels_are_shown() -> Done {
    let [login, channels, characters] = entering()?;
    for (rate, before, during) in [(None, 0.25, 0.125), (Some(1.0), 1.0, 0.125), (Some(5.0), 0.2, 0.125), (Some(10.0), 0.2, 0.125)] {
        let capture = Capture::new(rate)?;
        let waits = capture.show(&[&login, &channels, &channels, &characters, &characters]);
        assert_eq!(waits, [before, during, during, before]);
    }
    let capture = Capture::new(None)?;
    capture.show(&[&channels, &channels]);
    assert_eq!(capture.show(&[&Shows::Gone, &Shows::Gone, &login, &login]), [0.125, 2.0, 2.0, 0.25]);
    // A brief failure does not end it, an error does.
    let failed = Shows::Nothing(CaptureReason::Failed);
    assert_eq!(capture.show(&[&channels, &failed, &channels]), [0.25, 0.125, 0.125]);
    assert_eq!(capture.show(&[&Shows::Broken, &failed, &channels, &channels]), [0.125, 0.25, 0.25, 0.125]);
    assert_eq!(capture.show(&[&Shows::Nothing(CaptureReason::Minimized), &channels]), [0.125, 0.25]);
    // A picture of a size that is not known ends it
    let odd = Shows::Picture(Arc::new(Pixels::by_rows(760, 1366, |_, _| ())));
    capture.show(&[&channels, &channels]);
    assert_eq!(capture.show(&[&odd, &odd]), [0.125, 0.25]);
    // A pace that the player chooses meanwhile holds afterwards
    capture.show(&[&channels, &channels]);
    capture.frames.set_rate(1.0);
    capture.show(&[&channels]);
    assert_eq!(capture.show(&[&channels, &characters, &characters]), [0.125, 0.125, 1.0]);
    capture.frames.set_rate(4.0);
    capture.show(&[&characters, &channels, &channels]);
    capture.engine.stop();
    assert_eq!(capture.frames.next(&capture.stopped).map(|_| ()), Ok(()));
    assert_eq!(capture.show(&[]), [0.25]); // no hurry any more
    Ok(())
}

#[test]
fn a_missing_permission_is_explained_at_the_start() -> Done {
    struct Refused;
    impl Permissions for Refused {
        fn missing(&self) -> Option<String> {
            Some("LeafPeek may not take pictures yet".to_owned())
        }
    }
    let game = Arc::new(Game { hands: Hands::default(), shows: Mutex::new(Shows::Gone), waits: Mutex::default() });
    let platform = Platform { windows: game.clone(), frames: game.clone(), permissions: Arc::new(Refused), overlay: || Err("none here".to_owned()) };
    let frames = LocalCapture::new(platform, None, game.hands.clock());
    assert_eq!(engine(Arc::new(frames))?.start(), Err("LeafPeek may not take pictures yet".to_owned()));
    Ok(())
}

/// A panel in the corner of every picture, whose reader says more of unread parts than the panel declares.
struct Corner;

impl Panel for Corner {
    fn name(&self) -> &'static str {
        "corner"
    }

    fn locate(&self, _context: &Context) -> Result<PanelPlace, NotFound> {
        Ok(PanelPlace { x: 0, y: 0 })
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&Corner]
    }

    fn reasons(&self) -> Reasons {
        Reasons { parts: &[("patch", &["dark"])], facts: &[("line", None)] }
    }
}

impl Reader for Corner {
    fn name(&self) -> &'static str {
        "corner_reader"
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: 1, height: 1, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &["corner"]
    }

    fn read(&self, _area: View, _context: &Context) -> Result<Vec<Reading>, Fault> {
        let said = |code, facts: &[(&'static str, Fact)]| Unread { part: "patch", code, facts: facts.to_vec(), place: None };
        let unread = vec![said("bright", &[]), said("dark", &[("line", Fact::Word("Secretname"))]), said("dark", &[("line", Fact::Whole(1))])];
        Ok(vec![Reading::none("unreadable").with_unread(unread)])
    }
}

/// So a new reader cannot pass on a reason that nobody looked at. Follows `test_what_is_not_declared_is_left_out_and_loses_no_reading` of
/// `tests/test_unread.py`.
#[test]
fn what_a_panel_does_not_declare_is_left_out_and_the_log_says_so_once() -> Done {
    let lines = Lines::default();
    let all = vec![Ok(picture(0.0, &bar(40)?)), Ok(picture(0.25, &bar(41)?))];
    let engine = Engine::new(recorded(all), Options { panels: &[&Corner], ..Options::new(lines.around()) })?;
    engine.start()?;
    assert!(engine.wait(Some(PATIENCE.as_secs_f64())));
    engine.stop();
    let passed: Vec<_> = engine.state().now().looked.unread.iter().map(|one| (one.reader, one.code, one.facts.clone())).collect();
    assert_eq!(passed, [("corner_reader", "dark", vec![("line", Fact::Whole(1))])]);
    let told: Vec<_> = lines.all().into_iter().filter(|line| line.contains("does not declare")).collect();
    assert!(matches!(told.as_slice(), [one] if one.contains("corner_reader") && !one.contains("Secretname")), "{told:?}");
    Ok(())
}

#[test]
fn what_each_panel_declares_are_plain_words() {
    let faults: Vec<_> = reader::analysis::ALL.iter().filter_map(|panel| panel.reasons().fault()).collect();
    assert!(faults.is_empty(), "{faults:?}");
}
