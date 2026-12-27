//! Asks macOS for a picture of the game's window, by ScreenCaptureKit, which pictures one window alone, whatever lies over it. What is done with the
//! picture is in `grab`. Follows `leafpeek/platform/mac/capture.py`, and `wait_for` and `cgimage_to_bgr` in `_bridge.py`.
//!
//! ScreenCaptureKit gives its answer later, on a thread of its own, to a "completion handler". `wait_for` waits for that answer, up to a limit.

use std::collections::HashMap;
use std::ptr::NonNull;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{self, RecvTimeoutError, Sender};
use std::sync::{Mutex, PoisonError};
use std::time::{Duration, Instant};

use block2::RcBlock;
use objc2::AnyThread;
use objc2::rc::{Retained, autoreleasepool};
use objc2_core_foundation::CFRetained;
use objc2_core_graphics::{CGDataProvider, CGImage, CGPreflightScreenCaptureAccess, kCGColorSpaceSRGB};
use objc2_foundation::NSError;
use objc2_screen_capture_kit::{SCContentFilter, SCScreenshotManager, SCShareableContent, SCStreamConfiguration, SCWindow};
use system::{CaptureFailure, CaptureReason, Clock, Frame, FrameSource, GameWindow};

use crate::choose::WindowInfo;
use crate::grab::{self, Asks, Screen, Shot};
use crate::list;

/// How often `wait_for` looks whether the source was closed.
const LOOK: Duration = Duration::from_millis(20);
/// The least time that the picture itself gets, however long finding the window took.
const LEAST: Duration = Duration::from_millis(50);

/// ScreenCaptureKit's description of a window, which goes from the thread on which it comes to the one that waits, and is kept for the next picture.
struct Described(Retained<SCWindow>);

// SAFETY: an SCWindow only describes a window, and all of its properties are read-only. ScreenCaptureKit itself hands it to a thread of its own choice.
// LeafPeek reads its number on that thread, and later only gives it to a new filter, under the lock of `MacFrameSource::known`.
unsafe impl Send for Described {}

pub struct MacFrameSource {
    closed: AtomicBool,
    /// The windows that ScreenCaptureKit listed the last time it was asked, by their numbers.
    known: Mutex<HashMap<u32, Described>>,
    clock: Clock,
}

impl MacFrameSource {
    pub fn new(clock: Clock) -> Self {
        Self { closed: AtomicBool::new(false), known: Mutex::default(), clock }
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
    fn described(&self, id: u32, timeout: Duration) -> Result<Option<Retained<SCWindow>>, CaptureFailure> {
        let kept = |known: &HashMap<u32, Described>| known.get(&id).map(|window| window.0.clone());
        if let Some(window) = kept(&self.known.lock().unwrap_or_else(PoisonError::into_inner)) {
            return Ok(Some(window));
        }
        let ask = |answer: Sender<Result<HashMap<u32, Described>, String>>| {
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
        };
        let windows = self.wait_for(ask, timeout)?.map_err(|why| CaptureFailure::new(CaptureReason::Failed, why))?;
        let mut known = self.known.lock().unwrap_or_else(PoisonError::into_inner);
        *known = windows;
        Ok(kept(&known))
    }

    fn forget(&self) {
        self.known.lock().unwrap_or_else(PoisonError::into_inner).clear();
    }
}

/// What macOS says of an error.
fn said(error: Option<&NSError>) -> String {
    error.map_or_else(|| "None".to_owned(), |error| format!("{error:?}"))
}

/// The bytes of a picture, and how they are arranged.
fn shot(image: &CGImage, time: f64) -> Shot {
    let provider = CGImage::data_provider(Some(image));
    let bytes = CGDataProvider::data(provider.as_deref()).map(|data| data.to_vec()).unwrap_or_default();
    let image = Some(image);
    Shot {
        bytes,
        height: CGImage::height(image),
        width: CGImage::width(image),
        bytes_per_row: CGImage::bytes_per_row(image),
        bits_per_pixel: CGImage::bits_per_pixel(image),
        arranged: CGImage::bitmap_info(image).0,
        time,
    }
}

impl Asks for MacFrameSource {
    fn permitted(&self) -> bool {
        CGPreflightScreenCaptureAccess()
    }

    fn window(&self, id: u64) -> Option<WindowInfo> {
        list::window_info(id)
    }

    fn screens(&self) -> Vec<Screen> {
        list::screens()
    }

    fn shot(&self, id: u64, width: usize, height: usize, timeout: Duration) -> Result<Shot, CaptureFailure> {
        let failed = |why: String| CaptureFailure::new(CaptureReason::Failed, why);
        let begun = Instant::now();
        let window = u32::try_from(id).map_or(Ok(None), |id| self.described(id, timeout))?;
        let Some(window) = window else {
            self.forget();
            return Err(failed("ScreenCaptureKit does not list the window".to_owned()));
        };
        // SAFETY: a filter for this one window, and plain settings: a size in pixels, the colours' space, a constant of Core Graphics, and no mouse pointer.
        let (filter, settings) = unsafe {
            let filter = SCContentFilter::initWithDesktopIndependentWindow(SCContentFilter::alloc(), &window);
            let settings = SCStreamConfiguration::new();
            settings.setWidth(width);
            settings.setHeight(height);
            settings.setColorSpaceName(kCGColorSpaceSRGB); // the screen's own colours would give other numbers on each screen
            settings.setShowsCursor(false);
            (filter, settings)
        };
        let ask = |answer: Sender<Result<CFRetained<CGImage>, String>>| {
            let handler = RcBlock::new(move |image: *mut CGImage, error: *mut NSError| {
                // SAFETY: null, or an object that lives at least as long as this call; `retain` makes the picture live on.
                let (image, error) = unsafe { (NonNull::new(image).map(|image| CFRetained::retain(image)), error.as_ref()) };
                let _ = answer.send(image.ok_or_else(|| said(error)));
            });
            // SAFETY: as for the list of windows above.
            unsafe { SCScreenshotManager::captureImageWithFilter_configuration_completionHandler(&filter, &settings, Some(&handler)) };
        };
        match self.wait_for(ask, timeout.saturating_sub(begun.elapsed()).max(LEAST))? {
            Ok(image) => Ok(shot(&image, (self.clock)())),
            Err(why) => {
                self.forget();
                Err(failed(why))
            }
        }
    }
}

impl FrameSource for MacFrameSource {
    fn grab(&self, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure> {
        if self.closed.load(Ordering::SeqCst) {
            return Err(CaptureFailure::new(CaptureReason::Failed, "the frame source is closed"));
        }
        autoreleasepool(|_| grab::grab(self, window, timeout))
    }

    fn close(&self) {
        self.closed.store(true, Ordering::SeqCst);
    }
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;
    use std::thread;

    use system::{Rect, Size};

    use super::*;

    fn source() -> MacFrameSource {
        MacFrameSource::new(Arc::new(|| 0.0))
    }

    #[test]
    fn waiting_ends_with_the_answer_at_the_limit_or_when_the_source_is_closed() {
        let source = source();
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
        let source = source();
        source.close();
        let place = Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 };
        let window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen: place, drawing: Size { width: 1, height: 1 }, frame: None };
        assert_eq!(source.grab(&window, Duration::from_secs(1)), Err(CaptureFailure::new(CaptureReason::Failed, "the frame source is closed")));
    }
}
