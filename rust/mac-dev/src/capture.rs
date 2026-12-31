//! Asks macOS for a picture of the game's window, by ScreenCaptureKit, which pictures one window alone, whatever lies over it. What is done with the
//! picture is in `grab`. Follows `leafpeek/platform/mac/capture.py`, and `wait_for` and `cgimage_to_bgr` in `_bridge.py`.
//!
//! ScreenCaptureKit gives its answer later, on a thread of its own, to a "completion handler". `wait_for` waits for that answer, up to a limit.
//!
//! A look, which LeafPeek counts and records by, is taken by `grab`. A picture between two looks is for showing alone, and has a way of its own, `peek`: it
//! leaves the list of windows as the looks left it, and does not tell what went wrong. `Kit` is all that is asked of macOS, so that the tests can answer in its place.

use std::collections::HashMap;
use std::ptr::NonNull;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{self, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

use block2::RcBlock;
use objc2::AnyThread;
use objc2::rc::{Retained, autoreleasepool};
use objc2_core_foundation::{CFData, CFRetained};
use objc2_core_graphics::{CGDataProvider, CGImage, CGPreflightScreenCaptureAccess, kCGColorSpaceSRGB};
use objc2_foundation::NSError;
use objc2_screen_capture_kit::{SCContentFilter, SCScreenshotManager, SCShareableContent, SCStreamConfiguration, SCWindow};
use picture::Pixels;
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow, Peeked};

use crate::choose::WindowInfo;
use crate::grab::{self, Asks, Missed, Screen, Shot};
use crate::list;

/// How often `wait_for` looks whether the source was closed.
const LOOK: Duration = Duration::from_millis(20);
/// The least time that the picture itself gets, however long finding the window took.
const LEAST: Duration = Duration::from_millis(50);

/// What is asked of macOS here. The answers come later, on any thread, or never.
pub trait Kit: Send + Sync {
    /// The description of a window, which a request for its picture needs.
    type Window: Clone + Send;
    type Image: Send + 'static;
    fn permitted(&self) -> bool;
    fn window(&self, id: u64) -> Option<WindowInfo>;
    fn screens(&self) -> Vec<Screen>;
    /// The windows on the screen, by their numbers. This is a search: it takes time, and only looks begin it.
    fn list(&self, answer: Sender<Result<HashMap<u32, Self::Window>, String>>);
    /// A picture of this window alone, so many pixels large.
    fn picture(&self, window: &Self::Window, width: usize, height: usize, answer: impl Fn(Result<Self::Image, String>) + Send + 'static);
    fn shot(image: &Self::Image, time: f64) -> Shot;
}

/// Pictures of the game's window.
pub struct MacFrameSource<K: Kit = ScreenCaptureKit> {
    kit: K,
    closed: AtomicBool,
    /// The windows that ScreenCaptureKit listed the last time it was asked, by their numbers.
    known: Mutex<HashMap<u32, K::Window>>,
    clock: Clock,
    /// The pictures between two looks alone go by these two: whether macOS is done with the last one asked for, and the last picture given, by either way.
    between: Mutex<Option<Arc<AtomicBool>>>,
    given: Mutex<Option<Arc<Pixels>>>,
}

impl MacFrameSource {
    pub fn new(clock: Clock) -> Self {
        Self::with(ScreenCaptureKit, clock)
    }
}

/// Says that macOS is done with a request, at the latest when macOS lets go of its handler, which it may do without calling it.
struct Done(Arc<AtomicBool>);

impl Done {
    fn say(&self) {
        self.0.store(true, Ordering::SeqCst);
    }
}

impl Drop for Done {
    fn drop(&mut self) {
        self.say();
    }
}

fn locked<T>(kept: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    kept.lock().unwrap_or_else(PoisonError::into_inner)
}

impl<K: Kit> MacFrameSource<K> {
    fn with(kit: K, clock: Clock) -> Self {
        Self { kit, closed: AtomicBool::new(false), known: Mutex::default(), clock, between: Mutex::default(), given: Mutex::default() }
    }

    /// Calls `start`, which sees to it that an answer is sent, and waits for that. Ends early once the source is closed.
    fn wait_for<T>(&self, start: impl FnOnce(Sender<T>), timeout: Duration) -> Result<T, CaptureFailure> {
        let timed_out = |detail: String| Err(CaptureFailure::new(CaptureReason::TimedOut, detail));
        let (sender, answer) = mpsc::channel();
        start(sender);
        let begun = Instant::now();
        loop {
            match answer.recv_timeout(LOOK.min(timeout.saturating_sub(begun.elapsed()))) {
                Ok(answer) => return Ok(answer),
                Err(RecvTimeoutError::Timeout) if self.closed.load(Ordering::SeqCst) => return timed_out("cancelled: the frame source was closed".to_owned()),
                Err(RecvTimeoutError::Timeout) if begun.elapsed() < timeout => {}
                // Disconnected: macOS let go of the handler without calling it, so no answer will come.
                Err(_) => return timed_out(format!("no answer within {:?} s", timeout.as_secs_f64())),
            }
        }
    }

    /// ScreenCaptureKit's window with this number, from the last list or a new one.
    fn described(&self, id: u32, timeout: Duration) -> Result<Option<K::Window>, CaptureFailure> {
        if let Some(window) = locked(&self.known).get(&id) {
            return Ok(Some(window.clone()));
        }
        let windows = self.wait_for(|answer| self.kit.list(answer), timeout)?.map_err(|why| CaptureFailure::new(CaptureReason::Failed, why))?;
        let mut known = locked(&self.known);
        *known = windows;
        Ok(known.get(&id).cloned())
    }

    fn forget(&self) {
        locked(&self.known).clear();
    }

    /// A picture between two looks, of a window that the looks know, before the moment `until`. It gets no least time as a look does.
    fn shot_between(&self, id: u64, width: usize, height: usize, until: Instant) -> Result<Shot, Missed> {
        let window = u32::try_from(id).ok().and_then(|id| locked(&self.known).get(&id).cloned()).ok_or(Missed::Failed)?;
        let left = || until.saturating_duration_since(Instant::now());
        let mut between = locked(&self.between);
        if between.as_ref().is_some_and(|done| !done.load(Ordering::SeqCst)) {
            return Err(Missed::Failed); // not `TooLate`, which was said of that one already
        }
        if left().is_zero() {
            return Err(Missed::TooLate);
        }
        let done = Done(Arc::default());
        *between = Some(done.0.clone());
        drop(between);
        let (sender, answer) = mpsc::channel();
        self.kit.picture(&window, width, height, move |image| {
            done.say(); // before the answer is sent, so that whoever gets it may ask for the next one at once
            let _ = sender.send(image); // nobody listens any more when the time was over
        });
        loop {
            match answer.recv_timeout(LOOK.min(left())) {
                Ok(image) => return image.map(|image| K::shot(&image, (self.clock)())).map_err(|_| Missed::Failed),
                Err(RecvTimeoutError::Timeout) if self.closed.load(Ordering::SeqCst) => return Err(Missed::Failed),
                Err(RecvTimeoutError::Timeout) if left().is_zero() => return Err(Missed::TooLate),
                Err(RecvTimeoutError::Timeout) => {}
                // macOS let go of the handler without calling it, so no answer will come.
                Err(RecvTimeoutError::Disconnected) => return Err(Missed::Failed),
            }
        }
    }
}

/// macOS itself.
pub struct ScreenCaptureKit;

/// ScreenCaptureKit's description of a window, which goes from the thread on which it comes to the one that waits, and is kept for the next picture.
#[derive(Clone)]
pub struct Described(Retained<SCWindow>);

// SAFETY: an SCWindow only describes a window, and all of its properties are read-only. ScreenCaptureKit itself hands it to a thread of its own choice.
// LeafPeek reads its number on that thread, and later only gives it to new filters. Copies of it are the same object, whose
// count of users Objective-C keeps right on any thread.
unsafe impl Send for Described {}

impl Described {
    /// What macOS goes by to picture this one window alone.
    pub(crate) fn filter(&self) -> Retained<SCContentFilter> {
        // SAFETY: a new filter for a window that ScreenCaptureKit described itself.
        unsafe { SCContentFilter::initWithDesktopIndependentWindow(SCContentFilter::alloc(), &self.0) }
    }
}

impl Kit for ScreenCaptureKit {
    type Window = Described;
    type Image = CFRetained<CGImage>;

    fn permitted(&self) -> bool {
        CGPreflightScreenCaptureAccess()
    }

    fn window(&self, id: u64) -> Option<WindowInfo> {
        list::window_info(id)
    }

    fn screens(&self) -> Vec<Screen> {
        list::screens()
    }

    fn list(&self, answer: Sender<Result<HashMap<u32, Described>, String>>) {
        let handler = RcBlock::new(move |content: *mut SCShareableContent, error: *mut NSError| {
            // SAFETY: ScreenCaptureKit gives null or an object that lives at least as long as this call.
            let (content, error) = unsafe { (content.as_ref(), error.as_ref()) };
            let windows = content.map(|content| {
                // SAFETY: it only reads the number in the description.
                let named = |window: Retained<SCWindow>| (unsafe { window.windowID() }, Described(window));
                // SAFETY: it only reads the list.
                unsafe { content.windows() }.iter().map(named).collect()
            });
            let _ = answer.send(windows.ok_or_else(|| said(error))); // nobody listens any more when the time was over
        });
        // SAFETY: the handler takes what this function's description says. It holds only a sender, which may be used on any thread, and macOS keeps the
        // handler until it has called it.
        unsafe { SCShareableContent::getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler(true, false, &handler) };
    }

    fn picture(&self, window: &Described, width: usize, height: usize, answer: impl Fn(Result<CFRetained<CGImage>, String>) + Send + 'static) {
        // SAFETY: plain settings: a size in pixels, the colours' space, a constant of Core Graphics, and no mouse pointer.
        let settings = unsafe {
            let settings = SCStreamConfiguration::new();
            settings.setWidth(width);
            settings.setHeight(height);
            settings.setColorSpaceName(kCGColorSpaceSRGB); // the screen's own colours would give other numbers on each screen
            settings.setShowsCursor(false);
            settings
        };
        let handler = RcBlock::new(move |image: *mut CGImage, error: *mut NSError| {
            // SAFETY: null, or an object that lives at least as long as this call; `retain` makes the picture live on.
            let (image, error) = unsafe { (NonNull::new(image).map(|image| CFRetained::retain(image)), error.as_ref()) };
            answer(image.ok_or_else(|| said(error)));
        });
        // SAFETY: as for the list of windows above. `answer` may be used on any thread, since it is `Send`, and macOS calls the handler once.
        unsafe { SCScreenshotManager::captureImageWithFilter_configuration_completionHandler(&window.filter(), &settings, Some(&handler)) };
    }

    fn shot(image: &CFRetained<CGImage>, time: f64) -> Shot {
        shot(image, time)
    }
}

/// What macOS says of an error.
pub(crate) fn said(error: Option<&NSError>) -> String {
    error.map_or_else(|| "None".to_owned(), |error| format!("{error:?}"))
}

/// The bytes of a picture, which Core Graphics copied for LeafPeek. They are read where they are, since a picture has up to 17 MB.
struct Copied(CFRetained<CFData>);

impl AsRef<[u8]> for Copied {
    fn as_ref(&self) -> &[u8] {
        // SAFETY: nobody changes these bytes while they are borrowed. `CGDataProviderCopyData` made them for this caller, as a `CFData`, which cannot be changed
        // once it is made; and they live as long as `self` holds it.
        unsafe { self.0.as_bytes_unchecked() }
    }
}

/// The bytes of a picture, and how they are arranged.
fn shot(image: &CGImage, time: f64) -> Shot {
    let provider = CGImage::data_provider(Some(image));
    let bytes = CGDataProvider::data(provider.as_deref());
    let image = Some(image);
    Shot {
        bytes: bytes.map_or_else(|| Box::new([]) as Box<dyn AsRef<[u8]>>, |bytes| Box::new(Copied(bytes))),
        height: CGImage::height(image),
        width: CGImage::width(image),
        bytes_per_row: CGImage::bytes_per_row(image),
        bits_per_pixel: CGImage::bits_per_pixel(image),
        arranged: CGImage::bitmap_info(image).0,
        time,
    }
}

impl<K: Kit> Asks for MacFrameSource<K> {
    fn permitted(&self) -> bool {
        self.kit.permitted()
    }

    fn window(&self, id: u64) -> Option<WindowInfo> {
        self.kit.window(id)
    }

    fn screens(&self) -> Vec<Screen> {
        self.kit.screens()
    }

    fn shot(&self, id: u64, width: usize, height: usize, timeout: Duration) -> Result<Shot, CaptureFailure> {
        let failed = |why: String| CaptureFailure::new(CaptureReason::Failed, why);
        let begun = Instant::now();
        let window = u32::try_from(id).map_or(Ok(None), |id| self.described(id, timeout))?;
        let Some(window) = window else {
            self.forget();
            return Err(failed("ScreenCaptureKit does not list the window".to_owned()));
        };
        let ask = |answer: Sender<Result<K::Image, String>>| {
            self.kit.picture(&window, width, height, move |image| {
                let _ = answer.send(image);
            });
        };
        match self.wait_for(ask, timeout.saturating_sub(begun.elapsed()).max(LEAST))? {
            Ok(image) => Ok(K::shot(&image, (self.clock)())),
            Err(why) => {
                self.forget();
                Err(failed(why))
            }
        }
    }
}

impl<K: Kit> FrameSource for MacFrameSource<K> {
    fn grab(&self, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure> {
        if self.closed.load(Ordering::SeqCst) {
            return Err(CaptureFailure::new(CaptureReason::Failed, "the frame source is closed"));
        }
        let frame = autoreleasepool(|_| grab::grab(self, window, timeout))?;
        *locked(&self.given) = Some(frame.pixels().clone());
        Ok(frame)
    }

    /// macOS does not say whether a picture is new, so it is compared with the last one.
    fn peek(&self, window: &GameWindow, until: Instant) -> Peeked {
        if self.closed.load(Ordering::SeqCst) {
            return Peeked::Failed;
        }
        let frame = match autoreleasepool(|_| grab::peek(self, window, |width, height| self.shot_between(window.id, width, height, until))) {
            Ok(frame) => frame,
            Err(Missed::Failed) => return Peeked::Failed,
            Err(Missed::TooLate) => return Peeked::TooLate,
        };
        let mut given = locked(&self.given);
        if given.as_ref() == Some(frame.pixels()) {
            return Peeked::Same;
        }
        *given = Some(frame.pixels().clone());
        Peeked::Picture(frame)
    }

    fn close(&self) {
        self.closed.store(true, Ordering::SeqCst);
    }
}

#[cfg(test)]
mod tests {
    use std::thread;

    use system::{Rect, Size};

    use super::*;

    /// How the made macOS answers a request for a picture: with one of this grey, with an error, or not yet.
    #[derive(Clone, Copy)]
    enum Answers {
        Grey(u8),
        Fails,
        Late,
        /// It lets go of the request.
        Never,
    }

    type Handler = Box<dyn Fn(Result<(u8, usize, usize), String>) + Send>;

    /// macOS with one window, number 7, and what it was asked for.
    struct Made {
        permitted: AtomicBool,
        info: Mutex<Option<WindowInfo>>,
        answers: Mutex<Answers>,
        late: Mutex<Vec<Handler>>,
        lists: Mutex<usize>,
        pictures: Mutex<usize>,
        /// What the window is once the next picture was asked for.
        becomes: Mutex<Option<Option<WindowInfo>>>,
        /// Told of each request that is not answered yet.
        waits: Mutex<Option<Sender<()>>>,
    }

    impl Kit for Made {
        type Window = u32;
        type Image = (u8, usize, usize);

        fn permitted(&self) -> bool {
            self.permitted.load(Ordering::SeqCst)
        }

        fn window(&self, _id: u64) -> Option<WindowInfo> {
            locked(&self.info).clone()
        }

        fn screens(&self) -> Vec<Screen> {
            vec![Screen { place: Rect { x: 0.0, y: 0.0, width: 2000.0, height: 1500.0 }, scale: 1 }]
        }

        fn list(&self, answer: Sender<Result<HashMap<u32, u32>, String>>) {
            *locked(&self.lists) += 1;
            let _ = answer.send(Ok(HashMap::from([(7, 7)])));
        }

        fn picture(&self, _window: &u32, width: usize, height: usize, answer: impl Fn(Result<Self::Image, String>) + Send + 'static) {
            *locked(&self.pictures) += 1;
            if let Some(info) = locked(&self.becomes).take() {
                *locked(&self.info) = info;
            }
            match *locked(&self.answers) {
                Answers::Grey(grey) => answer(Ok((grey, width, height))),
                Answers::Fails => answer(Err("made to fail".to_owned())),
                Answers::Never => {}
                Answers::Late => {
                    locked(&self.late).push(Box::new(answer));
                    let _ = locked(&self.waits).as_ref().map(|waits| waits.send(()));
                }
            }
        }

        fn shot(&(grey, width, height): &Self::Image, time: f64) -> Shot {
            Shot { bytes: Box::new(vec![grey; 4 * width * height]), height, width, bytes_per_row: 4 * width, bits_per_pixel: 32, arranged: 0x2002, time }
        }
    }

    /// What `peek` answered, with a picture's grey alone.
    #[derive(Debug, PartialEq)]
    enum Told {
        New(Option<u8>),
        Same,
        Failed,
        TooLate,
    }

    fn told(answer: Peeked) -> Told {
        match answer {
            Peeked::Picture(frame) => Told::New(grey(&frame)),
            Peeked::Same => Told::Same,
            Peeked::Failed => Told::Failed,
            Peeked::TooLate => Told::TooLate,
        }
    }

    impl MacFrameSource<Made> {
        fn answers(&self, answers: Answers) {
            *locked(&self.kit.answers) = answers;
        }

        /// How often macOS was asked for its windows, and for a picture.
        fn asked(&self) -> (usize, usize) {
            (*locked(&self.kit.lists), *locked(&self.kit.pictures))
        }

        fn knows(&self) -> Vec<u32> {
            locked(&self.known).keys().copied().collect()
        }

        /// A picture between, for which there is plenty of time.
        fn between(&self) -> Told {
            told(self.peek(&game(), Instant::now() + PLENTY))
        }

        /// One that macOS does not answer in time.
        fn too_late(&self) -> Told {
            self.answers(Answers::Late);
            told(self.peek(&game(), Instant::now() + SHORT))
        }

        fn look(&self) -> Result<Option<u8>, CaptureReason> {
            self.grab(&game(), PLENTY).map(|frame| grey(&frame)).map_err(|failure| failure.reason)
        }
    }

    const PLENTY: Duration = Duration::from_secs(10);
    const SHORT: Duration = Duration::from_millis(30);

    fn grey(frame: &Frame) -> Option<u8> {
        Some(frame.pixels().view().row(0).first()?[0])
    }

    /// The window in macOS' list, its left edge here, and its drawing so wide and high, below a title bar of 28 points.
    fn info(left: f64, width: f64, height: f64) -> WindowInfo {
        let bounds = Some(Rect { x: left, y: 0.0, width, height: height + 28.0 });
        WindowInfo { number: Some(7), owner: Some("MapleStory".to_owned()), on_screen: true, bounds, ..WindowInfo::default() }
    }

    /// The window as the last look showed it.
    fn game() -> GameWindow {
        crate::choose::window_from_info(&info(0.0, 800.0, 600.0)).unwrap_or_else(|| unreachable!("it has a number and a place"))
    }

    fn unasked() -> MacFrameSource<Made> {
        let made = Made {
            permitted: AtomicBool::new(true),
            info: Mutex::new(Some(info(0.0, 800.0, 600.0))),
            answers: Mutex::new(Answers::Grey(1)),
            late: Mutex::default(),
            lists: Mutex::default(),
            pictures: Mutex::default(),
            becomes: Mutex::default(),
            waits: Mutex::default(),
        };
        MacFrameSource::with(made, Arc::new(|| 5.0))
    }

    /// After one look, of grey 1.
    fn source() -> MacFrameSource<Made> {
        let source = unasked();
        assert_eq!(source.look(), Ok(Some(1)));
        assert_eq!((source.asked(), source.knows()), ((1, 1), vec![7]));
        source
    }

    #[test]
    fn a_picture_between_shows_the_window_where_it_is_now() {
        let source = source();
        source.answers(Answers::Grey(2));
        *locked(&source.kit.info) = Some(info(50.0, 800.0, 600.0));
        let Peeked::Picture(frame) = source.peek(&game(), Instant::now() + PLENTY) else { unreachable!("macOS gave one") };
        let seen = (grey(&frame), frame.time(), frame.window().screen.x, frame.window().drawing);
        assert_eq!(seen, (Some(2), 5.0, 50.0, Size { width: 800, height: 600 }));
        assert_eq!((source.asked(), source.knows()), ((1, 2), vec![7]));
    }

    /// macOS' answer for a picture has no title, and nobody asks for one: the finder of `titled` read it when it looked for the window.
    #[test]
    fn a_picture_keeps_the_title_of_the_window_that_it_was_asked_for() {
        let (source, titled) = (source(), GameWindow { title: "MapleStory".to_owned(), ..game() });
        let looked = source.grab(&titled, PLENTY).map(|frame| frame.window().clone());
        assert_eq!(looked, Ok(titled.clone()));
        source.answers(Answers::Grey(2));
        let Peeked::Picture(between) = source.peek(&titled, Instant::now() + PLENTY) else { unreachable!("macOS gave one") };
        assert_eq!(between.window(), &titled);
    }

    #[test]
    fn one_that_fails_leaves_the_list_of_windows_to_the_looks() {
        let source = source();
        source.answers(Answers::Fails);
        assert_eq!((source.between(), source.knows()), (Told::Failed, vec![7]));
        source.answers(Answers::Grey(2));
        assert_eq!((source.look(), source.asked()), (Ok(Some(2)), (1, 3))); // the next look need not search
        source.answers(Answers::Fails);
        assert_eq!((source.look(), source.knows()), (Err(CaptureReason::Failed), vec![])); // a look that fails does forget
    }

    #[test]
    fn a_window_that_the_looks_do_not_know_is_not_searched_for() {
        let source = unasked();
        assert_eq!((source.between(), source.asked(), source.knows()), (Told::Failed, (0, 0), vec![]));
    }

    #[test]
    fn a_window_that_cannot_be_pictured_as_the_look_showed_it_is_not_asked_for() {
        let source = source();
        source.answers(Answers::Grey(2));
        let minimised = WindowInfo { on_screen: false, ..info(0.0, 800.0, 600.0) };
        for now in [None, Some(minimised), Some(info(5000.0, 800.0, 600.0)), Some(info(0.0, 1024.0, 768.0))] {
            *locked(&source.kit.info) = now.clone();
            assert_eq!((source.between(), source.asked(), source.knows()), (Told::Failed, (1, 1), vec![7]), "{now:?}");
        }
        *locked(&source.kit.info) = Some(info(0.0, 800.0, 600.0));
        source.kit.permitted.store(false, Ordering::SeqCst);
        assert_eq!((source.between(), source.asked()), (Told::Failed, (1, 1)));
        source.kit.permitted.store(true, Ordering::SeqCst);
        assert_eq!(source.between(), Told::New(Some(2)));
    }

    /// macOS scales what the window shows by then into the size that was asked for.
    #[test]
    fn a_picture_during_which_the_window_changed_its_size_has_failed() {
        let source = source();
        source.answers(Answers::Grey(2));
        for (now, expected) in [(Some(info(0.0, 1024.0, 768.0)), Told::Failed), (None, Told::Failed), (Some(info(50.0, 800.0, 600.0)), Told::New(Some(2)))] {
            *locked(&source.kit.info) = Some(info(0.0, 800.0, 600.0));
            *locked(&source.kit.becomes) = Some(now.clone());
            assert_eq!(source.between(), expected, "{now:?}");
        }
        assert_eq!((source.asked(), source.knows()), ((1, 4), vec![7]));
    }

    #[test]
    fn nothing_is_asked_for_once_the_moment_has_come() {
        let source = source();
        source.answers(Answers::Grey(2));
        assert_eq!((told(source.peek(&game(), Instant::now())), source.asked()), (Told::TooLate, (1, 1)));
    }

    #[test]
    fn while_one_that_came_too_late_is_under_way_only_looks_are_asked_for() {
        let source = source();
        let begun = Instant::now();
        assert_eq!(source.too_late(), Told::TooLate);
        assert!((SHORT..Duration::from_secs(5)).contains(&begun.elapsed()));
        source.answers(Answers::Grey(3));
        assert_eq!((source.between(), source.asked(), source.knows()), (Told::Failed, (1, 2), vec![7]));
        assert_eq!((source.look(), source.asked()), (Ok(Some(3)), (1, 3)));
        assert_eq!(told(source.peek(&game(), Instant::now())), Told::Failed); // it is still that one, whatever time is left
        source.answers(Answers::Grey(4));
        assert_eq!((source.between(), source.asked()), (Told::Failed, (1, 3))); // the look's answer is not that of the other one
        let late = std::mem::take(&mut *locked(&source.kit.late));
        late.iter().for_each(|answer| answer(Ok((9, 800, 628))));
        assert_eq!(source.between(), Told::New(Some(4))); // and not 9, which came too late
        drop(late);
        source.answers(Answers::Grey(5));
        assert_eq!(source.between(), Told::New(Some(5)));
    }

    #[test]
    fn the_next_one_is_asked_for_when_macos_lets_go_of_the_last_without_an_answer() {
        let source = source();
        assert_eq!(source.too_late(), Told::TooLate);
        source.answers(Answers::Grey(2));
        assert_eq!(source.between(), Told::Failed);
        locked(&source.kit.late).clear();
        assert_eq!(source.between(), Told::New(Some(2)));
    }

    #[test]
    fn a_request_that_macos_drops_at_once_has_failed() {
        let source = source();
        source.answers(Answers::Never);
        assert_eq!([source.between(), source.between()], [Told::Failed, Told::Failed]);
        assert_eq!(source.asked(), (1, 3));
    }

    #[test]
    fn a_picture_that_was_given_already_is_the_same() {
        let source = source();
        assert_eq!((source.between(), source.asked()), (Told::Same, (1, 2))); // the look gave it
        source.answers(Answers::Grey(2));
        assert_eq!([source.between(), source.between()], [Told::New(Some(2)), Told::Same]);
        source.answers(Answers::Grey(1));
        assert_eq!([source.between(), source.between()], [Told::New(Some(1)), Told::Same]);
        assert_eq!(source.look(), Ok(Some(1))); // a look is given whatever it shows
    }

    #[test]
    fn closing_ends_a_picture_between() {
        let source = source();
        source.answers(Answers::Late);
        let (waits, waiting_now) = mpsc::channel();
        *locked(&source.kit.waits) = Some(waits);
        let begun = Instant::now();
        let closed = thread::scope(|scope| {
            let waiting = scope.spawn(|| source.between());
            assert_eq!(waiting_now.recv_timeout(PLENTY), Ok(()));
            source.close();
            waiting.join()
        });
        assert_eq!(closed.ok(), Some(Told::Failed));
        assert!(begun.elapsed() < Duration::from_secs(5));
    }

    #[test]
    fn a_closed_source_is_asked_for_no_picture_between() {
        let source = source();
        source.answers(Answers::Grey(2));
        source.close();
        assert_eq!((source.between(), source.asked()), (Told::Failed, (1, 1)));
    }

    #[test]
    fn waiting_ends_with_the_answer_at_the_limit_or_when_the_source_is_closed() {
        let source = MacFrameSource::new(Arc::new(|| 0.0));
        let answered = source.wait_for(|answer| drop(thread::spawn(move || answer.send(5))), Duration::from_secs(10));
        assert_eq!(answered, Ok(5));
        let mut kept = None; // macOS keeps the handler, and never calls it
        let late = source.wait_for(|answer: Sender<i32>| kept = Some(answer), Duration::from_millis(30));
        assert_eq!(late, Err(CaptureFailure::new(CaptureReason::TimedOut, "no answer within 0.03 s")));
        let begun = Instant::now();
        let closed = thread::scope(|scope| {
            let waiting = scope.spawn(|| source.wait_for(|answer: Sender<i32>| kept = Some(answer), Duration::from_secs(10)));
            source.close();
            waiting.join()
        });
        assert_eq!(closed.ok(), Some(Err(CaptureFailure::new(CaptureReason::TimedOut, "cancelled: the frame source was closed"))));
        assert!(begun.elapsed() < Duration::from_secs(1));
    }

    #[test]
    fn a_closed_source_asks_macos_for_nothing() {
        let source = MacFrameSource::new(Arc::new(|| 0.0));
        source.close();
        let place = Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen: place, drawing: Size { width: 1, height: 1 }, frame: None };
        assert_eq!(source.grab(&window, Duration::from_secs(1)), Err(CaptureFailure::new(CaptureReason::Failed, "the frame source is closed")));
    }
}
