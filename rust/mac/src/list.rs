//! Asks macOS for its list of windows, and for the screens. It names the few things that LeafPeek reads of a window; nothing else is looked at, and
//! nothing is sent to one. Follows the second half of `leafpeek/platform/mac/windows.py`.
//!
//! macOS puts what it hands out into an "autorelease pool" and frees it when that pool closes. A program that never closes one keeps all of it, so each
//! call here has a pool of its own, and nothing of the system's leaves it.

use std::io;

use objc2::MainThreadMarker;
use objc2::rc::autoreleasepool;
use objc2::runtime::AnyObject;
use objc2_app_kit::NSScreen;
use objc2_core_foundation::{CFArray, CFDictionary, CFRetained, CFString};
use objc2_core_graphics::{
    CGDisplayBounds, CGDisplayCopyDisplayMode, CGDisplayMode, CGGetActiveDisplayList, CGWindowID, CGWindowListCopyWindowInfo, CGWindowListCreateDescriptionFromArray,
    CGWindowListOption, kCGNullWindowID, kCGWindowAlpha, kCGWindowBounds, kCGWindowIsOnscreen, kCGWindowLayer, kCGWindowName, kCGWindowNumber, kCGWindowOwnerName,
    kCGWindowOwnerPID,
};
use objc2_foundation::{NSDictionary, NSNumber, NSString};
use system::{GameWindow, Rect, WindowFinder};

use crate::choose::{WindowInfo, choose, window_from_info};
use crate::grab::Screen;

/// What a dictionary of the window list holds: its keys are texts, its values objects of several kinds.
type Entry = NSDictionary<NSString, AnyObject>;

/// Core Foundation's texts and Foundation's are the same objects, seen through two libraries ("toll-free bridged", as Apple calls it).
fn as_ns(text: &CFString) -> &NSString {
    // SAFETY: Apple guarantees that each CFString is an NSString; the reference keeps its lifetime.
    unsafe { &*std::ptr::from_ref(text).cast::<NSString>() }
}

fn number(entry: &Entry, key: &CFString) -> Option<objc2::rc::Retained<NSNumber>> {
    entry.objectForKey(as_ns(key))?.downcast::<NSNumber>().ok()
}

fn text(entry: &Entry, key: &CFString) -> Option<String> {
    Some(entry.objectForKey(as_ns(key))?.downcast::<NSString>().ok()?.to_string())
}

fn bounds(entry: &Entry, key: &CFString) -> Option<Rect> {
    let place = entry.objectForKey(as_ns(key))?.downcast::<NSDictionary>().ok()?;
    let side = |name: &str| Some(place.objectForKey(&NSString::from_str(name))?.downcast::<NSNumber>().ok()?.as_f64());
    Some(Rect { x: side("X")?, y: side("Y")?, width: side("Width")?, height: side("Height")? })
}

fn info(entry: &Entry) -> WindowInfo {
    // SAFETY: these are constants of Core Graphics, set before the program starts and never changed.
    let (id, owner, process, title, layer, alpha, on_screen, place) =
        unsafe { (kCGWindowNumber, kCGWindowOwnerName, kCGWindowOwnerPID, kCGWindowName, kCGWindowLayer, kCGWindowAlpha, kCGWindowIsOnscreen, kCGWindowBounds) };
    WindowInfo {
        number: number(entry, id).map(|number| number.as_i64()),
        owner: text(entry, owner),
        process: number(entry, process).map(|number| number.as_i64()),
        title: text(entry, title),
        layer: number(entry, layer).map(|number| number.as_i64()),
        alpha: number(entry, alpha).map(|number| number.as_f64()),
        on_screen: number(entry, on_screen).is_some_and(|number| number.as_bool()),
        bounds: bounds(entry, place),
    }
}

/// The entries of a list that `ask` gets from macOS.
fn entries(ask: impl FnOnce() -> Option<CFRetained<CFArray>>) -> Vec<WindowInfo> {
    autoreleasepool(|_| {
        let Some(list) = ask() else { return Vec::new() };
        // SAFETY: both functions that give such a list say that it is an array of dictionaries, which stay as long as the array.
        let list: &CFArray<CFDictionary> = unsafe { list.cast_unchecked() };
        // SAFETY: a CFDictionary is an NSDictionary, as in `as_ns`. The keys of these are texts; a value's kind is asked for before it is used.
        list.iter().map(|entry| info(unsafe { &*std::ptr::from_ref(&*entry).cast::<Entry>() })).collect()
    })
}

/// Every window of every program, but for the desktop's own.
pub(crate) fn all_windows() -> Vec<WindowInfo> {
    entries(|| CGWindowListCopyWindowInfo(CGWindowListOption::OptionAll | CGWindowListOption::ExcludeDesktopElements, kCGNullWindowID))
}

/// What the list says of one window, on the screen or not; None when it is gone. It is described by its number, since asking the list for one window
/// leaves out a minimised one.
pub(crate) fn window_info(id: u64) -> Option<WindowInfo> {
    let id = CGWindowID::try_from(id).ok()?;
    let ask = || {
        let numbers = [id as usize as *const std::ffi::c_void];
        // SAFETY: the array holds the window's number itself in place of an address, as this function wants it. Without callbacks (None) the array never
        // follows it. `numbers` has one value, and it is copied before the call is over.
        let array = unsafe { CFArray::new(None, numbers.as_ptr().cast_mut().cast(), 1, std::ptr::null()) }?;
        // SAFETY: an array of window numbers, made as described above.
        unsafe { CGWindowListCreateDescriptionFromArray(Some(&array)) }
    };
    entries(ask).into_iter().next()
}

/// The windows above this one.
pub(crate) fn windows_above(id: u64) -> Vec<WindowInfo> {
    let Ok(id) = CGWindowID::try_from(id) else { return Vec::new() };
    entries(|| CGWindowListCopyWindowInfo(CGWindowListOption::OptionOnScreenAboveWindow, id))
}

/// Every active screen.
pub(crate) fn screens() -> Vec<Screen> {
    let mut ids = [0; 16];
    let mut count = 0;
    // SAFETY: `ids` has room for the 16 numbers that the call may write at most, and both places live until it is over.
    let _ = unsafe { CGGetActiveDisplayList(ids.len() as u32, ids.as_mut_ptr(), &mut count) };
    let screen = |&id: &u32| {
        let place = CGDisplayBounds(id);
        let mode = CGDisplayCopyDisplayMode(id);
        let scale = mode.map_or(1.0, |mode| CGDisplayMode::pixel_width(Some(&mode)) as f64 / CGDisplayMode::width(Some(&mode)) as f64);
        Screen { place: Rect { x: place.origin.x, y: place.origin.y, width: place.size.width, height: place.size.height }, scale: scale.round_ties_even() as usize }
    };
    ids.iter().take(count as usize).map(screen).collect()
}

pub struct MacWindowFinder;

impl WindowFinder for MacWindowFinder {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        Ok(choose(&all_windows()))
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(window_info(window.id).as_ref().and_then(window_from_info))
    }

    /// Python asks AppKit's `NSScreen` for this. AppKit may be asked for the screens on the main thread only, as the canvas does; elsewhere the answer is
    /// None here.
    fn backing_scale(&self, window: &GameWindow) -> Option<f64> {
        let main = MainThreadMarker::new()?;
        autoreleasepool(|_| {
            let screens: Vec<_> = NSScreen::screens(main).iter().map(|screen| (screen.frame(), screen.backingScaleFactor())).collect();
            let places: Vec<_> =
                screens.iter().map(|(frame, scale)| (Rect { x: frame.origin.x, y: frame.origin.y, width: frame.size.width, height: frame.size.height }, *scale)).collect();
            crate::choose::backing_scale(window, &places)
        })
    }
}

/// These read the real list, which macOS gives without asking the player. Nothing of it is printed, since it names other programs.
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_window_of_the_real_list_has_a_number_an_owner_and_a_place() {
        let windows = all_windows();
        let whole = |info: &WindowInfo| info.number.is_some() && info.process.is_some() && info.layer.is_some() && info.alpha.is_some() && info.bounds.is_some();
        assert!(windows.iter().all(whole), "a window lacks something");
        // Without a window server, as in a session over the network, there is no list, and nothing to compare.
        let described = windows.iter().filter(|info| info.number.and_then(|id| window_info(id as u64)).is_some_and(|again| again.number == info.number)).count();
        assert!(windows.is_empty() || described > 0, "no window could be described by its number");
    }

    #[test]
    fn a_window_that_does_not_exist_is_gone() {
        assert!(window_info(u64::from(u32::MAX)).is_none() && window_info(u64::MAX).is_none());
        assert!(windows_above(u64::MAX).is_empty());
    }

    #[test]
    fn each_screen_has_a_size_and_a_scale() {
        assert!(screens().iter().all(|screen| screen.place.width > 0.0 && screen.place.height > 0.0 && (1..=3).contains(&screen.scale)));
    }
}
