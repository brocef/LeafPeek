//! The lasting capture: macOS hands over each new picture of the game's window by itself, for as long as the capture runs, by ScreenCaptureKit's `SCStream`.
//! Only the bare capture is here, for `cargo dev capture-times`, which measures it, and `cargo dev record-fast`. LeafPeek's own reading does not use it,
//! and a player's program is built without it (the feature `lasting`).
//!
//! It takes the same filter for one window, the same settings and the same permission as a picture taken alone (`capture`). It never asks for the permission.
//!
//! **What is declared by hand.** What the approved packages offer lacks the functions that name a type of CoreMedia or of Dispatch, since those stand
//! behind packages of their own. The few that are needed are declared below, as Apple's headers `CMTime.h`, `CMSampleBuffer.h`, `CVPixelBuffer.h` and
//! `SCStream.h` write them.

use std::ffi::c_void;
use std::marker::{PhantomData, PhantomPinned};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::mpsc::{self, Sender};
use std::time::Duration;

use block2::RcBlock;
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::{AnyObject, NSObject, NSObjectProtocol, ProtocolObject};
use objc2::{AnyThread, DefinedClass, Encode, Encoding, RefEncode, define_class, msg_send};
use objc2_core_foundation::CFArray;
use objc2_core_graphics::kCGColorSpaceSRGB;
use objc2_foundation::{NSArray, NSDictionary, NSError, NSNumber, NSString};
use objc2_screen_capture_kit::{
    SCFrameStatus, SCStream, SCStreamConfiguration, SCStreamDelegate, SCStreamFrameInfoDisplayTime, SCStreamFrameInfoStatus, SCStreamOutput, SCStreamOutputType,
};
use system::{CaptureFailure, CaptureReason, Clock, Frame, GameWindow};

use crate::capture::{Kit, MacFrameSource, ScreenCaptureKit, said};
use crate::grab::{Placed, Shot};

/// How long macOS may take to list the windows, and to start.
const START: Duration = Duration::from_secs(5);
/// How long it may take to stop.
const STOP: Duration = Duration::from_secs(1);
/// The arrangement of a pixel's four bytes: blue, green, red, and one without meaning here. Apple writes it as these four letters.
const BGRA: u32 = u32::from_be_bytes(*b"BGRA");
/// The same as Core Graphics writes it (`CGBitmapInfo`), which `Shot` goes by.
const ARRANGED: u32 = 0x2002;

/// A length of time as CoreMedia writes it: `value / timescale` seconds. The header packs it to 4 bytes.
#[repr(C, packed(4))]
#[derive(Clone, Copy)]
struct CMTime {
    value: i64,
    timescale: i32,
    flags: u32,
    epoch: i64,
}

// SAFETY: the fields are those of the header, in its order, and these are their types.
unsafe impl Encode for CMTime {
    const ENCODING: Encoding = Encoding::Struct("?", &[i64::ENCODING, i32::ENCODING, u32::ENCODING, i64::ENCODING]);
}

impl CMTime {
    /// The time between two pictures. The flag 1 says that the time is valid.
    fn between(per_second: u32) -> Self {
        Self { value: 1, timescale: i32::try_from(per_second.max(1)).unwrap_or(i32::MAX), flags: 1, epoch: 0 }
    }
}

/// An object of the system of which only the address is known here: it cannot be made, moved or sent to another thread.
type Unknown = PhantomData<(*mut u8, PhantomPinned)>;

/// What the capture hands over: a picture, or a word on why there is none.
#[repr(C)]
struct CMSampleBuffer {
    _unknown: [u8; 0],
    _rules: Unknown,
}

// SAFETY: Objective-C is told of it as a pointer to this struct, by the name that the header gives it.
unsafe impl RefEncode for CMSampleBuffer {
    const ENCODING_REF: Encoding = Encoding::Pointer(&Encoding::Struct("opaqueCMSampleBuffer", &[]));
}

/// The pixels of a picture.
#[repr(C)]
struct CVPixelBuffer {
    _unknown: [u8; 0],
    _rules: Unknown,
}

/// "The pixels are only read". The same must be said when the lock is given back.
const READ_ONLY: u64 = 1;

#[link(name = "CoreMedia", kind = "framework")]
unsafe extern "C" {
    /// The picture in it, or null. It belongs to the buffer.
    fn CMSampleBufferGetImageBuffer(sample: *const CMSampleBuffer) -> *const CVPixelBuffer;
    /// One dictionary for each picture in it, or null. The list belongs to the buffer.
    fn CMSampleBufferGetSampleAttachmentsArray(sample: *const CMSampleBuffer, create: u8) -> *const CFArray;
}

#[link(name = "CoreVideo", kind = "framework")]
unsafe extern "C" {
    fn CVPixelBufferLockBaseAddress(pixels: *const CVPixelBuffer, flags: u64) -> i32;
    fn CVPixelBufferUnlockBaseAddress(pixels: *const CVPixelBuffer, flags: u64) -> i32;
    fn CVPixelBufferGetBaseAddress(pixels: *const CVPixelBuffer) -> *const c_void;
    fn CVPixelBufferGetBytesPerRow(pixels: *const CVPixelBuffer) -> usize;
    fn CVPixelBufferGetWidth(pixels: *const CVPixelBuffer) -> usize;
    fn CVPixelBufferGetHeight(pixels: *const CVPixelBuffer) -> usize;
    fn CVPixelBufferGetPixelFormatType(pixels: *const CVPixelBuffer) -> u32;
}

/// What the capture says of one moment.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Word {
    /// A new picture.
    New,
    /// The first picture after the start.
    Started,
    /// Nothing changed since the last picture.
    Idle,
    Blank,
    Suspended,
    Stopped,
    /// macOS gave no word, or one that is not known here.
    Unsaid,
    /// The capture ended by itself, with this error.
    Ended(String),
}

/// What the capture handed over at one moment.
pub struct Sign {
    /// When the picture was copied and could be used, or when the word came.
    pub at: f64,
    pub word: Word,
    pub picture: Option<Taken>,
    /// It was a new picture, but all places were taken by others that were not used yet, so it was not copied.
    pub dropped: bool,
    /// Seconds from when macOS showed the picture on the screen until it was copied; None when macOS does not say.
    pub age: Option<f64>,
}

/// The places for copied pictures that wait.
#[derive(Clone)]
pub struct Places {
    taken: Arc<AtomicUsize>,
    most: usize,
}

impl Places {
    pub fn new(most: usize) -> Self {
        Self { taken: Arc::default(), most }
    }

    /// A place, or None when all are taken. It never waits for one.
    pub fn take(&self) -> Option<Place> {
        let one_more = |taken: usize| (taken < self.most).then_some(taken + 1);
        self.taken.try_update(Ordering::SeqCst, Ordering::SeqCst, one_more).ok().map(|_| Place(self.taken.clone()))
    }
}

/// Given back when it is let go of.
pub struct Place(Arc<AtomicUsize>);

impl Drop for Place {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::SeqCst);
    }
}

/// A copied picture, and the place that it takes until it was used.
pub struct Taken {
    pub shot: Shot,
    pub place: Place,
}

/// Whom macOS calls, on a thread of its own.
struct Heard {
    clock: Clock,
    to: Sender<Sign>,
    places: Places,
    /// Whether the capture is over, by itself or because it was stopped.
    over: Arc<AtomicBool>,
}

impl Heard {
    /// The picture is copied before macOS' call ends, since macOS uses its memory for a later picture afterwards. Only what macOS calls complete is a
    /// picture. This never waits: words are small, and without a free place the picture is only counted.
    fn sample(&self, sample: &CMSampleBuffer) {
        let (word, shown) = told(sample);
        let place = (word == Word::New).then(|| self.places.take());
        let dropped = matches!(place, Some(None));
        let picture = place.flatten().and_then(|place| {
            // SAFETY: the sample is alive, and so is the picture in it, which is not used after this call.
            let shot = unsafe { CMSampleBufferGetImageBuffer(sample).as_ref() }.and_then(copied)?;
            Some(Taken { shot, place })
        });
        let at = (self.clock)();
        let age = shown.filter(|_| picture.is_some()).map(since);
        self.say(Sign { at, word, picture, dropped, age });
    }

    fn say(&self, sign: Sign) {
        let _ = self.to.send(sign); // nobody listens any more once the measurement is over
    }
}

/// The word that came with it, and when its picture was shown, in the ticks of the computer's own clock.
fn told(sample: &CMSampleBuffer) -> (Word, Option<u64>) {
    // SAFETY: the sample is alive. 0 asks for no new list where there is none. A CFArray is an NSArray ("toll-free bridged"), and the header says that this
    // one holds dictionaries, whose keys are texts. A value's kind is asked for before it is used. All of it lives as long as the sample.
    let list = unsafe { CMSampleBufferGetSampleAttachmentsArray(sample, 0).cast::<NSArray<NSDictionary<NSString, AnyObject>>>().as_ref() };
    let Some(entry) = list.and_then(NSArray::firstObject) else { return (Word::Unsaid, None) };
    let number = |key: &NSString| entry.objectForKey(key)?.downcast::<NSNumber>().ok();
    // SAFETY: two constant texts of ScreenCaptureKit.
    let (status, shown) = unsafe { (SCStreamFrameInfoStatus, SCStreamFrameInfoDisplayTime) };
    let word = match number(status).map(|status| SCFrameStatus(status.as_isize())) {
        Some(SCFrameStatus::Complete) => Word::New,
        Some(SCFrameStatus::Started) => Word::Started,
        Some(SCFrameStatus::Idle) => Word::Idle,
        Some(SCFrameStatus::Blank) => Word::Blank,
        Some(SCFrameStatus::Suspended) => Word::Suspended,
        Some(SCFrameStatus::Stopped) => Word::Stopped,
        _ => Word::Unsaid,
    };
    (word, number(shown).map(|shown| shown.as_u64()))
}

/// Seconds since a moment in the ticks of the computer's own clock, which are not billionths of a second on every Mac.
#[allow(deprecated)] // libc would have another package used for this, which is not approved
fn since(ticks: u64) -> f64 {
    let mut length = libc::mach_timebase_info { numer: 0, denom: 0 };
    // SAFETY: the first only writes into `length`, which lives until it is over; the second only reads the clock.
    let now = unsafe {
        libc::mach_timebase_info(&raw mut length);
        libc::mach_absolute_time()
    };
    let ticks = if now >= ticks { (now - ticks) as f64 } else { -((ticks - now) as f64) }; // below 0: a picture that the screen shows only later
    ticks * f64::from(length.numer) / f64::from(length.denom.max(1)) / 1e9
}

/// A copy of the pixels, or None when they are arranged in another way than was asked for.
fn copied(pixels: &CVPixelBuffer) -> Option<Shot> {
    // SAFETY: the buffer is alive during this call, and only its description is read.
    let (format, width, height, bytes_per_row) =
        unsafe { (CVPixelBufferGetPixelFormatType(pixels), CVPixelBufferGetWidth(pixels), CVPixelBufferGetHeight(pixels), CVPixelBufferGetBytesPerRow(pixels)) };
    let row = width.checked_mul(4)?;
    if format != BGRA || height == 0 || row == 0 || bytes_per_row < row {
        return None;
    }
    // The last row may lack the bytes that only fill up the others.
    let length = bytes_per_row.checked_mul(height - 1)?.checked_add(row)?;
    // SAFETY: the pixels' memory may be read between the lock and its end, which are both told that nothing is written. For this one format the address is
    // that of the first pixel, and the rows follow each other with `bytes_per_row` from one to the next, so `length` bytes belong to the picture.
    let bytes = unsafe {
        if CVPixelBufferLockBaseAddress(pixels, READ_ONLY) != 0 {
            return None;
        }
        let first = CVPixelBufferGetBaseAddress(pixels).cast::<u8>();
        let bytes = (!first.is_null()).then(|| std::slice::from_raw_parts(first, length).to_vec());
        CVPixelBufferUnlockBaseAddress(pixels, READ_ONLY);
        bytes?
    };
    Some(Shot { bytes: Box::new(bytes), height, width, bytes_per_row, bits_per_pixel: 32, arranged: ARRANGED, time: 0.0 })
}

define_class!(
    // SAFETY: NSObject asks nothing of a class made from it, and this one has no `Drop`.
    #[unsafe(super(NSObject))]
    #[ivars = Heard]
    struct Listener;

    // SAFETY: it asks nothing.
    unsafe impl NSObjectProtocol for Listener {}

    // SAFETY: the method has the types that `SCStream.h` says, and `Heard` may be used on every thread. macOS keeps the sample until the method ends.
    unsafe impl SCStreamOutput for Listener {
        #[unsafe(method(stream:didOutputSampleBuffer:ofType:))]
        fn output(&self, _: &SCStream, sample: &CMSampleBuffer, kind: SCStreamOutputType) {
            if kind == SCStreamOutputType::Screen {
                self.ivars().sample(sample);
            }
        }
    }

    // SAFETY: as above.
    unsafe impl SCStreamDelegate for Listener {
        #[unsafe(method(stream:didStopWithError:))]
        fn ended(&self, _: &SCStream, error: &NSError) {
            let heard = self.ivars();
            heard.over.store(true, Ordering::SeqCst);
            heard.say(Sign { at: (heard.clock)(), word: Word::Ended(said(Some(error))), picture: None, dropped: false, age: None });
        }
    }
);

impl Listener {
    fn new(heard: Heard) -> Retained<Self> {
        let this = Self::alloc().set_ivars(heard);
        // SAFETY: NSObject's `init` takes nothing, and gives back the object itself.
        unsafe { msg_send![super(this), init] }
    }
}

/// The same settings as for a picture taken alone, and how often at most a picture comes.
fn settings(width: usize, height: usize, per_second: u32) -> Retained<SCStreamConfiguration> {
    // SAFETY: plain settings: a size in pixels, a constant of Core Graphics, the arrangement that `copied` reads, and no mouse pointer. The last one is
    // declared here by its name in `SCStream.h`: it takes a CMTime and gives nothing.
    unsafe {
        let settings = SCStreamConfiguration::new();
        settings.setWidth(width);
        settings.setHeight(height);
        settings.setColorSpaceName(kCGColorSpaceSRGB);
        settings.setShowsCursor(false);
        settings.setPixelFormat(BGRA);
        let _: () = msg_send![&settings, setMinimumFrameInterval: CMTime::between(per_second)];
        settings
    }
}

/// A capture that runs until it is stopped or let go of.
pub struct Lasting {
    stream: Retained<SCStream>,
    source: MacFrameSource,
    placed: Placed,
    over: Arc<AtomicBool>,
    /// macOS does not say that it keeps whom it tells of the end.
    listener: Retained<Listener>,
}

impl Lasting {
    /// Starts it for this window at its present size, with so many pictures a second at most. All that it hands over goes to `to`. At most `waiting` copied
    /// pictures wait for whoever uses them, each of which can take 60 MB. Without the permission nothing is asked of macOS but whether it is given.
    pub fn start(window: &GameWindow, per_second: u32, waiting: usize, clock: Clock, to: Sender<Sign>) -> Result<Self, String> {
        autoreleasepool(|_| {
            let source = MacFrameSource::new(clock.clone());
            let placed = Placed::of(&source, window).map_err(why)?;
            let (sender, answer) = mpsc::channel();
            ScreenCaptureKit.list(sender);
            let windows = answer.recv_timeout(START).map_err(|_| "macOS did not list the windows in time")??;
            let known = u32::try_from(window.id).ok().and_then(|id| windows.get(&id)).ok_or("ScreenCaptureKit does not list the window")?;
            let (width, height) = placed.size();
            let over = Arc::<AtomicBool>::default();
            let listener = Listener::new(Heard { clock, to, places: Places::new(waiting), over: over.clone() });
            // SAFETY: the filter for this one window, the settings above, and an object that hears of the end.
            let stream = unsafe {
                let settings = settings(width, height, per_second);
                SCStream::initWithFilter_configuration_delegate(SCStream::alloc(), &known.filter(), &settings, Some(ProtocolObject::from_ref(&*listener)))
            };
            let output: &ProtocolObject<dyn SCStreamOutput> = ProtocolObject::from_ref(&*listener);
            // SAFETY: declared here by its name in `SCStream.h`, since the package's own needs the type of a queue. The header allows none (null): macOS then
            // calls on a thread of its own, and `Listener` may be called on any.
            let added: Result<(), Retained<NSError>> =
                unsafe { msg_send![&stream, addStreamOutput: output, type: SCStreamOutputType::Screen, sampleHandlerQueue: std::ptr::null_mut::<AnyObject>(), error: _] };
            added.map_err(|error| said(Some(&error)))?;
            let lasting = Self { stream, source, placed, over, listener };
            // Where this fails, `lasting` is let go of, which stops it.
            // SAFETY: the handler takes an error or null, as the header says, and holds only a sender, which may be used on any thread.
            answered(START, |handler| unsafe { lasting.stream.startCaptureWithCompletionHandler(Some(handler)) })?;
            Ok(lasting)
        })
    }

    /// The area where the game draws, cut out as for a picture taken alone.
    pub fn frame(&self, shot: &Shot) -> Result<Frame, String> {
        self.placed.clone().frame(shot).map_err(why)
    }

    /// The window where it is now, or why it is no longer pictured as at the start. macOS goes on scaling a window of another size into the first one.
    pub fn window(&self) -> Result<GameWindow, CaptureFailure> {
        let now = Placed::of(&self.source, self.placed.window())?;
        if now.is_as_large_as(&self.placed) { Ok(now.window().clone()) } else { Err(CaptureFailure::new(CaptureReason::Failed, "the window has another size now")) }
    }

    /// Stops it and waits until macOS says that it has, for a second at most. After an error it may still run.
    pub fn stop(&self) -> Result<(), String> {
        // SAFETY: as for the start.
        autoreleasepool(|_| end(&self.over, || answered(STOP, |handler| unsafe { self.stream.stopCaptureWithCompletionHandler(Some(handler)) })))
    }
}

impl Drop for Lasting {
    /// Asks once more where stopping did not succeed, without waiting for the answer. macOS may then still call the listener, so that is never freed.
    fn drop(&mut self) {
        keep_while_running(&self.over, &self.listener);
        let _ = end(&self.over, || {
            // SAFETY: it takes no handler as well.
            unsafe { self.stream.stopCaptureWithCompletionHandler(None) };
            Ok(())
        });
    }
}

/// Leaves the listener in memory for good unless the capture is over.
fn keep_while_running(over: &AtomicBool, listener: &Retained<Listener>) {
    if !over.load(Ordering::SeqCst) {
        std::mem::forget(listener.clone());
    }
}

/// Ends what is not over yet. It is over only once `ask` succeeded, or when it ended by itself meanwhile.
fn end(over: &AtomicBool, ask: impl FnOnce() -> Result<(), String>) -> Result<(), String> {
    if over.load(Ordering::SeqCst) {
        return Ok(());
    }
    let asked = ask();
    if asked.is_ok() {
        over.store(true, Ordering::SeqCst);
    }
    if over.load(Ordering::SeqCst) { Ok(()) } else { asked }
}

/// Calls `ask` with a handler, and waits until macOS calls that.
fn answered(within: Duration, ask: impl FnOnce(&block2::DynBlock<dyn Fn(*mut NSError)>)) -> Result<(), String> {
    let (sender, answer) = mpsc::channel();
    let handler = RcBlock::new(move |error: *mut NSError| {
        // SAFETY: null, or an error that lives at least as long as this call.
        let error = unsafe { error.as_ref() };
        let _ = sender.send(error.map_or(Ok(()), |error| Err(said(Some(error))))); // nobody listens any more when the time was over
    });
    ask(&handler);
    answer.recv_timeout(within).unwrap_or_else(|_| Err(format!("macOS did not answer within {} s", within.as_secs_f64())))
}

fn why(failure: CaptureFailure) -> String {
    format!("{}: {}", failure.reason.word(), failure.detail)
}

/// Seconds that the processor has worked for this program so far, on all of its cores together. What macOS itself does for a capture is not in it.
pub fn processor_time() -> f64 {
    time_of(libc::RUSAGE_SELF)
}

/// The same for the programs that this one started and that are over.
pub fn programs_time() -> f64 {
    time_of(libc::RUSAGE_CHILDREN)
}

fn time_of(whom: libc::c_int) -> f64 {
    // SAFETY: a struct of numbers alone, for which 0 is a value.
    let mut used: libc::rusage = unsafe { std::mem::zeroed() };
    // SAFETY: it only writes into `used`, which lives until the call is over.
    unsafe { libc::getrusage(whom, &raw mut used) };
    let seconds = |time: libc::timeval| time.tv_sec as f64 + f64::from(time.tv_usec) / 1e6;
    seconds(used.ru_utime) + seconds(used.ru_stime)
}

/// The same for the thread that asks, alone.
pub fn thread_time() -> f64 {
    let mut used = libc::timespec { tv_sec: 0, tv_nsec: 0 };
    // SAFETY: it only writes into `used`, which lives until the call is over.
    unsafe { libc::clock_gettime(libc::CLOCK_THREAD_CPUTIME_ID, &raw mut used) };
    used.tv_sec as f64 + used.tv_nsec as f64 / 1e9
}

/// None of these starts a capture or asks for a picture of the screen: the pictures are made in memory.
#[cfg(test)]
mod tests {
    use std::ffi::CStr;
    use std::ptr;

    use objc2::runtime::{AnyClass, Sel};
    use objc2::{ClassType, ffi, sel};

    use super::*;

    #[link(name = "CoreMedia", kind = "framework")]
    unsafe extern "C" {
        fn CMVideoFormatDescriptionCreateForImageBuffer(allocator: *const c_void, pixels: *const CVPixelBuffer, made: *mut *const c_void) -> i32;
        fn CMSampleBufferCreateReadyWithImageBuffer(
            allocator: *const c_void,
            pixels: *const CVPixelBuffer,
            format: *const c_void,
            timing: *const [CMTime; 3],
            made: *mut *const CMSampleBuffer,
        ) -> i32;
    }

    #[link(name = "CoreVideo", kind = "framework")]
    unsafe extern "C" {
        fn CVPixelBufferCreate(allocator: *const c_void, width: usize, height: usize, format: u32, wishes: *const c_void, made: *mut *const CVPixelBuffer) -> i32;
    }

    const WIDTH: usize = 5;
    const HEIGHT: usize = 3;

    /// A picture in memory, whose every byte is another, but for those that fill up a row. It is never freed.
    fn made(format: u32) -> &'static CVPixelBuffer {
        let mut pixels = ptr::null();
        // SAFETY: the types are those of the header. The memory is written between lock and end, within its rows.
        unsafe {
            assert_eq!(CVPixelBufferCreate(ptr::null(), WIDTH, HEIGHT, format, ptr::null(), &raw mut pixels), 0);
            assert_eq!(CVPixelBufferLockBaseAddress(pixels, 0), 0);
            let first = CVPixelBufferGetBaseAddress(pixels).cast::<u8>().cast_mut();
            for (row, at) in (0..HEIGHT).flat_map(|row| (0..4 * WIDTH).map(move |at| (row, at))) {
                *first.add(row * CVPixelBufferGetBytesPerRow(pixels) + at) = (row * 4 * WIDTH + at) as u8;
            }
            CVPixelBufferUnlockBaseAddress(pixels, 0);
            &*pixels
        }
    }

    /// The same as the capture would hand it over, with what macOS writes beside it.
    fn sample(pixels: &CVPixelBuffer, beside: &[(&NSString, u64)]) -> &'static CMSampleBuffer {
        let (mut format, mut sample) = (ptr::null(), ptr::null());
        // SAFETY: the types are those of the header. 1 asks for the list of dictionaries, which the header calls changeable; the numbers are kept by it.
        unsafe {
            assert_eq!(CMVideoFormatDescriptionCreateForImageBuffer(ptr::null(), pixels, &raw mut format), 0);
            let timing = [CMTime::between(20); 3];
            assert_eq!(CMSampleBufferCreateReadyWithImageBuffer(ptr::null(), pixels, format, &raw const timing, &raw mut sample), 0);
            let list = CMSampleBufferGetSampleAttachmentsArray(sample, 1).cast::<NSArray<NSObject>>();
            for (key, value) in beside {
                let entry = (*list).firstObject().unwrap_or_else(|| unreachable!("there is one for each picture"));
                let _: () = msg_send![&entry, setObject: &*NSNumber::new_u64(*value), forKey: *key];
            }
            &*sample
        }
    }

    fn hearer(to: Sender<Sign>) -> Heard {
        Heard { clock: Arc::new(|| 7.0), to, places: Places::new(2), over: Arc::default() }
    }

    fn heard(sample: &CMSampleBuffer) -> Sign {
        let (to, signs) = mpsc::channel();
        hearer(to).sample(sample);
        signs.try_recv().unwrap_or_else(|_| unreachable!("each sample gives a sign"))
    }

    #[test]
    fn a_picture_is_copied_as_it_was() {
        let shot = copied(made(BGRA)).unwrap_or_else(|| unreachable!("it has the right format"));
        let pixels = shot.taken().unwrap_or_else(|why| unreachable!("{why}")).pixels();
        let wanted: Vec<_> = (0..(WIDTH * HEIGHT) as u8).map(|pixel| [4 * pixel, 4 * pixel + 1, 4 * pixel + 2]).collect();
        assert_eq!((pixels.width(), pixels.height()), (WIDTH, HEIGHT));
        assert_eq!(pixels.view().rows().flatten().copied().collect::<Vec<_>>(), wanted);
    }

    #[test]
    fn pixels_in_another_arrangement_are_not_read() {
        // 32 stands for the same four bytes the other way round.
        assert!(copied(made(32)).is_none());
    }

    #[test]
    fn a_sample_tells_its_word_and_its_age() {
        // SAFETY: two constant texts of ScreenCaptureKit.
        let (status, shown) = unsafe { (SCStreamFrameInfoStatus, SCStreamFrameInfoDisplayTime) };
        for (number, word) in [(0, Word::New), (1, Word::Idle), (2, Word::Blank), (3, Word::Suspended), (4, Word::Started), (5, Word::Stopped), (99, Word::Unsaid)] {
            let sign = heard(sample(made(BGRA), &[(status, number)]));
            assert_eq!((sign.picture.is_some(), sign.dropped), (word == Word::New, false), "{word:?}"); // each sample has pixels
            assert_eq!(sign.word, word);
        }
        #[allow(deprecated)]
        // SAFETY: it only reads the clock.
        let now = unsafe { libc::mach_absolute_time() };
        let sign = heard(sample(made(BGRA), &[(status, 0), (shown, now)]));
        assert!(sign.age.is_some_and(|age| (0.0..5.0).contains(&age)), "{:?}", sign.age);
        assert_eq!(sign.at, 7.0);
        let plain = heard(sample(made(BGRA), &[]));
        assert_eq!((plain.word, plain.age), (Word::Unsaid, None));
    }

    #[test]
    fn pictures_that_nobody_uses_are_dropped_and_counted() {
        let (to, signs) = mpsc::channel();
        let hearer = hearer(to);
        // SAFETY: a constant text of ScreenCaptureKit.
        let status = unsafe { SCStreamFrameInfoStatus };
        let (new, idle) = (sample(made(BGRA), &[(status, 0)]), sample(made(BGRA), &[(status, 1)]));
        [new, new, new, idle, new].into_iter().for_each(|sample| hearer.sample(sample));
        let mut all: Vec<_> = signs.try_iter().collect();
        let told = |all: &[Sign]| all.iter().map(|sign| (sign.picture.is_some(), sign.dropped)).collect::<Vec<_>>();
        assert_eq!(told(&all), [(true, false), (true, false), (false, true), (false, false), (false, true)]);
        all.remove(0); // one was used
        [new, new].into_iter().for_each(|sample| hearer.sample(sample));
        assert_eq!(told(&signs.try_iter().collect::<Vec<_>>()), [(true, false), (false, true)]);
    }

    #[test]
    fn a_capture_is_over_only_once_stopping_succeeded_or_it_ended_by_itself() {
        let (over, asked) = (AtomicBool::new(false), std::cell::Cell::new(0));
        let ask = |answer: Result<(), String>| {
            end(&over, || {
                asked.set(asked.get() + 1);
                answer
            })
        };
        assert_eq!(ask(Err("late".to_owned())), Err("late".to_owned()));
        assert_eq!((ask(Ok(())), asked.get()), (Ok(()), 2)); // it was asked again
        assert_eq!((ask(Err("late".to_owned())), asked.get()), (Ok(()), 2)); // and now no more
        let by_itself = AtomicBool::new(false);
        let ended = end(&by_itself, || {
            by_itself.store(true, Ordering::SeqCst);
            Err("it does not run".to_owned())
        });
        assert_eq!(ended, Ok(()));
    }

    #[test]
    fn a_listener_that_macos_may_still_call_is_never_freed() {
        for (over, freed) in [(false, false), (true, true)] {
            let (to, signs) = mpsc::channel();
            let listener = Listener::new(hearer(to));
            keep_while_running(&AtomicBool::new(over), &listener);
            drop(listener);
            // Its sender goes with it
            assert_eq!(signs.try_recv().err() == Some(mpsc::TryRecvError::Disconnected), freed, "over: {over}");
        }
    }

    #[test]
    fn a_second_of_the_computers_clock_is_a_second() {
        #[allow(deprecated)]
        // SAFETY: as in `since`.
        let (now, second) = unsafe {
            let mut length = libc::mach_timebase_info { numer: 0, denom: 0 };
            libc::mach_timebase_info(&raw mut length);
            (libc::mach_absolute_time(), 1_000_000_000 * u64::from(length.denom) / u64::from(length.numer))
        };
        assert!((1.0..6.0).contains(&since(now - second)));
        assert!((-10.0..-4.0).contains(&since(now + 10 * second)));
    }

    /// The types of a class' method as the runtime writes them, without the places of its arguments: what it gives, the object, the method's name, and its own.
    fn types(class: &AnyClass, name: Sel) -> String {
        // SAFETY: both only read what the runtime knows. The text ends with 0 and is never freed.
        let written = unsafe {
            let written = ffi::method_getTypeEncoding(ffi::class_getInstanceMethod(class, name));
            assert!(!written.is_null(), "{name}");
            CStr::from_ptr(written)
        };
        written.to_string_lossy().chars().filter(|sign| !sign.is_ascii_digit()).collect()
    }

    /// The runtime does not know the two protocols by name, so the types are those of `SCStream.h`: nothing; a stream, a sample and a whole number; and a
    /// stream and an error.
    #[test]
    fn the_listener_s_methods_have_the_types_of_the_header() {
        let class = Listener::class();
        assert_eq!(types(class, sel!(stream:didOutputSampleBuffer:ofType:)), "v@:@^{opaqueCMSampleBuffer=}q");
        assert_eq!(types(class, sel!(stream:didStopWithError:)), "v@:@@");
    }

    /// A build for tests also compares the types of each call of a method with those that macOS names.
    #[test]
    fn what_is_declared_by_hand_is_what_macos_has() {
        let (to, _signs) = mpsc::channel();
        let listener = Listener::new(hearer(to));
        assert!(listener.respondsToSelector(sel!(stream:didOutputSampleBuffer:ofType:)) && listener.respondsToSelector(sel!(stream:didStopWithError:)));
        // Yes or no; an object, a whole number, an object, and the place for an error.
        assert_eq!(types(SCStream::class(), sel!(addStreamOutput:type:sampleHandlerQueue:error:)), "B@:@q@^@");
        let settings = settings(40, 30, 20);
        // SAFETY: the setting's own name, and the type that the header gives it.
        let between: CMTime = unsafe { msg_send![&settings, minimumFrameInterval] };
        assert_eq!(({ between.value }, { between.timescale }, { between.flags }), (1, 20, 1));
        // SAFETY: it only reads the settings.
        assert_eq!(unsafe { (settings.width(), settings.height(), settings.pixelFormat(), settings.showsCursor()) }, (40, 30, BGRA, false));
    }

    #[test]
    fn an_answer_that_never_comes_ends_the_wait() {
        assert_eq!(answered(START, |handler| handler.call((ptr::null_mut(),))), Ok(()));
        let mut kept = None;
        assert_eq!(answered(Duration::from_millis(20), |handler| kept = Some(handler.copy())), Err("macOS did not answer within 0.02 s".to_owned()));
    }
}
