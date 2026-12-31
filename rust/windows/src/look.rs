//! What Windows says of windows. Every call only asks, and nothing is sent to any window: the title is read with `InternalGetWindowText`, which reads what
//! Windows keeps, while the usual function may send the window a message. Nothing asks which program owns a window. Follows the second half of
//! `leafpeek/platform/win/windows.py`.

use std::io;

use system::{GameWindow, Rect, WindowFinder};
use windows::Win32::Foundation::{HWND, LPARAM, POINT, RECT};
use windows::Win32::Graphics::Dwm::{DWMWA_CLOAKED, DWMWA_EXTENDED_FRAME_BOUNDS, DwmGetWindowAttribute};
use windows::Win32::Graphics::Gdi::{ClientToScreen, MONITOR_DEFAULTTONULL, MonitorFromRect};
use windows::Win32::UI::WindowsAndMessaging::{EnumWindows, GetClassNameW, GetClientRect, InternalGetWindowText, IsIconic, IsWindow, IsWindowVisible};
use windows::core::BOOL;

use crate::choose::{GAME_CLASS, Seen, choose, refreshed, window_from};
use crate::scaling::PhysicalPixels;

/// Finds the window of this class: the game's, or in a test the test's own.
pub struct WinWindowFinder {
    pub class: String,
}

impl Default for WinWindowFinder {
    fn default() -> Self {
        Self { class: GAME_CLASS.to_owned() }
    }
}

impl WinWindowFinder {
    /// What Windows says of a window now, or None when there is none of this number.
    pub fn look(&self, handle: u64) -> io::Result<Option<Seen>> {
        let _pixels = PhysicalPixels::new()?;
        Ok(look(window(handle)))
    }
}

impl WindowFinder for WinWindowFinder {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        let _pixels = PhysicalPixels::new()?;
        let seen = all_windows().into_iter().filter(|&handle| class_of(handle) == self.class).filter_map(look).collect();
        Ok(choose(seen, &self.class).as_ref().map(window_from))
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(refreshed(window, self.look(window.id)?.as_ref(), &self.class))
    }

    fn backing_scale(&self, _window: &GameWindow) -> Option<f64> {
        Some(1.0) // places are in the screen's own pixels
    }
}

/// `pub` for the capture in `windows-dev`, which takes a window by its handle.
pub fn window(handle: u64) -> HWND {
    HWND(handle as usize as *mut _)
}

pub(crate) fn rect(found: RECT) -> Rect {
    Rect { x: found.left.into(), y: found.top.into(), width: (found.right - found.left).into(), height: (found.bottom - found.top).into() }
}

/// The caller measures in the screen's own pixels.
pub(crate) fn look(handle: HWND) -> Option<Seen> {
    // SAFETY: Windows takes any number for a window here, and says whether there is one.
    if !unsafe { IsWindow(Some(handle)) }.as_bool() {
        return None;
    }
    let (mut cloaked, mut frame, mut inside, mut corner) = (0_u32, RECT::default(), RECT::default(), POINT::default());
    // SAFETY: each call writes one value of the size that it is told, or of its own type, into a place that lives until the call is over.
    unsafe {
        if DwmGetWindowAttribute(handle, DWMWA_CLOAKED, (&raw mut cloaked).cast(), size_of::<u32>() as u32).is_err() {
            cloaked = 0;
        }
        let framed = DwmGetWindowAttribute(handle, DWMWA_EXTENDED_FRAME_BOUNDS, (&raw mut frame).cast(), size_of::<RECT>() as u32).is_ok();
        // A window that went away while it was measured is no window without size
        if GetClientRect(handle, &mut inside).is_err() || !ClientToScreen(handle, &mut corner).as_bool() {
            return None;
        }
        let (width, height) = (inside.right - inside.left, inside.bottom - inside.top);
        let on_screen = RECT { left: corner.x, top: corner.y, right: corner.x + width.max(1), bottom: corner.y + height.max(1) };
        Some(Seen {
            handle: handle.0 as usize as u64,
            class: class_of(handle),
            title: text(|letters| InternalGetWindowText(handle, letters)),
            visible: IsWindowVisible(handle).as_bool(),
            minimized: IsIconic(handle).as_bool(),
            cloaked: cloaked != 0,
            inside: Rect { x: corner.x.into(), y: corner.y.into(), width: width.into(), height: height.into() },
            on_screen: !MonitorFromRect(&on_screen, MONITOR_DEFAULTTONULL).is_invalid(),
            frame: framed.then(|| rect(frame)),
        })
    }
}

pub(crate) fn class_of(handle: HWND) -> String {
    // SAFETY: the call writes no more letters than there are places.
    text(|letters| unsafe { GetClassNameW(handle, letters) })
}

fn text(read: impl FnOnce(&mut [u16]) -> i32) -> String {
    let mut letters = [0; 512];
    let length = read(&mut letters);
    String::from_utf16_lossy(letters.get(..length.max(0) as usize).unwrap_or_default())
}

/// The numbers of all windows that lie in no other.
fn all_windows() -> Vec<HWND> {
    unsafe extern "system" fn each(handle: HWND, found: LPARAM) -> BOOL {
        // SAFETY: the number is the address of `found` below, which lives until `EnumWindows` is over and is used by nobody else meanwhile.
        unsafe { &mut *(found.0 as *mut Vec<HWND>) }.push(handle);
        true.into()
    }
    let mut found: Vec<HWND> = Vec::new();
    // SAFETY: `each` has the form that Windows calls, on this thread and only until the call is over.
    let _ = unsafe { EnumWindows(Some(each), LPARAM((&raw mut found) as isize)) }; // an error leaves what was found so far, as in Python
    found
}
