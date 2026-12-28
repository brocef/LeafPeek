//! The overlay's own windows. This is the only file in LeafPeek that makes or changes a window (`tests/own_only.rs` keeps it so), and it can do so with
//! none but those that it made: `Own` holds the number of its window and gives it to nobody who could change another by it. The game's window is
//! never named to a call here, not even as the window to go beneath: `Other` refuses it (docs/design.md, section 2).
//!
//! No window here is ever active. They are made, shown and placed without it, and answer so to a click, so the game keeps the keyboard. Follows
//! `WinCanvas._act` and the window procedure in `leafpeek/platform/win/overlay.py`.

use std::cell::RefCell;
use std::collections::{HashMap, VecDeque};
use std::rc::Rc;

use windows::Win32::Foundation::{COLORREF, HWND, LPARAM, LRESULT, POINT, RECT, SIZE, WPARAM};
use windows::Win32::Graphics::Gdi::{AC_SRC_ALPHA, AC_SRC_OVER, BLENDFUNCTION, HDC};
use windows::Win32::UI::Input::KeyboardAndMouse::{ReleaseCapture, SetCapture};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DefWindowProcW, DestroyWindow, GetMessagePos, HWND_NOTOPMOST, HWND_TOPMOST, IDC_ARROW, LoadCursorW, MA_NOACTIVATE, RegisterClassExW, SW_HIDE,
    SW_SHOWNOACTIVATE, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOOWNERZORDER, SWP_NOSIZE, SetWindowPos, ShowWindow, ULW_ALPHA, UPDATELAYEREDWINDOWINFO, UpdateLayeredWindowIndirect,
    WINDOW_EX_STYLE, WM_DPICHANGED, WM_MOUSEACTIVATE, WNDCLASSEXW, WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TRANSPARENT, WS_POPUP,
};
use windows::core::{Error, PCWSTR, w};

use crate::letters::Bitmap;
use crate::mouse;
use crate::paint::Clip;

/// Never to be changed: by it one LeafPeek's overlay knows another's, of any version.
pub const CLASS: &str = "LeafPeekOverlay";
const CLASS_WIDE: PCWSTR = w!("LeafPeekOverlay");

/// A message of the mouse, as Windows told it.
#[derive(Debug, Clone, Copy)]
pub struct Told {
    pub message: u32,
    /// The buttons that are held, and how far the wheel was turned.
    pub keys: u32,
    /// Where: in the window, or for the wheel on the screen.
    pub place: u32,
    /// Where the pointer was on the screen.
    pub pointer: u32,
}

/// What Windows told a window and nobody has handled yet.
pub type Inbox = RefCell<VecDeque<Told>>;

thread_local! {
    /// By the number of its window. A window gets its messages on the thread that made it.
    static INBOXES: RefCell<HashMap<isize, Rc<Inbox>>> = RefCell::default();
}

/// Windows calls this for each message to our windows, also in the middle of a call that changes one. So it only writes down what the mouse did.
unsafe extern "system" fn answers(window: HWND, message: u32, one: WPARAM, two: LPARAM) -> LRESULT {
    match message {
        WM_MOUSEACTIVATE => LRESULT(MA_NOACTIVATE as isize), // the click counts all the same
        WM_DPICHANGED => LRESULT(0),                         // every drawing places the windows, in the screen's own pixels
        mouse::MOVED..=mouse::LAST | mouse::LOST => {
            let to_itself = message == mouse::LOST && two.0 == window.0 as isize;
            let inbox = INBOXES.try_with(|inboxes| inboxes.try_borrow().ok()?.get(&(window.0 as isize)).cloned()).ok().flatten();
            if let Some(mut inbox) = inbox.as_deref().filter(|_| !to_itself).and_then(|inbox| inbox.try_borrow_mut().ok()) {
                // SAFETY: it takes nothing, and gives a number that belongs to the message that is being handled.
                let pointer = unsafe { GetMessagePos() };
                inbox.push_back(Told { message, keys: one.0 as u32, place: two.0 as u32, pointer });
            }
            LRESULT(0)
        }
        // SAFETY: what Windows gave is handed on unchanged.
        _ => unsafe { DefWindowProcW(window, message, one, two) },
    }
}

/// Another program's window that ours are to go beneath.
pub struct Other(HWND);

impl Other {
    /// None for the game's window.
    pub fn new(window: isize, game: isize) -> Option<Self> {
        (window != game && window != 0).then_some(Self(HWND(window as *mut _)))
    }
}

pub enum After<'a> {
    /// Above all windows that are not topmost.
    Topmost,
    /// No longer topmost, and above all others that are not.
    Ordinary,
    /// Directly beneath it, and topmost or not as it is.
    Beneath(&'a Own),
    BeneathOther(&'a Other),
}

pub struct Own(HWND);

impl Own {
    /// A window over nothing yet, not shown, in no other window. Without an inbox every click goes through it. It is made while the thread measures in the
    /// screen's own pixels, and keeps to that.
    pub fn new(inbox: Option<Rc<Inbox>>) -> Result<Self, String> {
        let through = if inbox.is_none() { WS_EX_TRANSPARENT } else { WINDOW_EX_STYLE(0) };
        let style = WS_EX_LAYERED | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | through;
        // SAFETY: the description lives until the call is over, and `answers` as long as the program. Both names are constants.
        let made = unsafe {
            let class = WNDCLASSEXW {
                cbSize: size_of::<WNDCLASSEXW>() as u32,
                lpfnWndProc: Some(answers),
                hCursor: LoadCursorW(None, IDC_ARROW).unwrap_or_default(),
                lpszClassName: CLASS_WIDE,
                ..WNDCLASSEXW::default()
            };
            RegisterClassExW(&class); // from the second window on it is there already; without it the next call fails and says so
            CreateWindowExW(style, CLASS_WIDE, w!("LeafPeek overlay"), WS_POPUP, 0, 0, 1, 1, None, None, None, None)
        };
        let window = made.map_err(|error| format!("Windows refused the overlay's window: {}", error.message()))?;
        if let Some(inbox) = inbox {
            INBOXES.with_borrow_mut(|inboxes| inboxes.insert(window.0 as isize, inbox));
        }
        Ok(Self(window))
    }

    pub fn number(&self) -> isize {
        self.0.0 as isize
    }

    /// False when Windows refused, as when the other window has gone meanwhile.
    pub fn place(&self, after: After<'_>) -> bool {
        let after = match after {
            After::Topmost => HWND_TOPMOST,
            After::Ordinary => HWND_NOTOPMOST,
            After::Beneath(own) => own.0,
            After::BeneathOther(other) => other.0,
        };
        // SAFETY: the window is ours, and the numbers are only compared by Windows.
        unsafe { SetWindowPos(self.0, Some(after), 0, 0, 0, 0, SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE | SWP_NOOWNERZORDER) }.is_ok()
    }

    pub fn show(&self, shown: bool) {
        // SAFETY: the window is ours.
        let _ = unsafe { ShowWindow(self.0, if shown { SW_SHOWNOACTIVATE } else { SW_HIDE }) };
    }

    /// Hands Windows the window's picture, and its place on the screen: all of the picture, or only a part that changed.
    pub fn paint(&self, picture: &Bitmap, place: (i32, i32), part: Option<Clip>) -> Result<(), String> {
        let (place, size, corner) = (POINT { x: place.0, y: place.1 }, SIZE { cx: picture.width, cy: picture.height }, POINT::default());
        let blend = BLENDFUNCTION { BlendOp: AC_SRC_OVER as u8, BlendFlags: 0, SourceConstantAlpha: 255, AlphaFormat: AC_SRC_ALPHA as u8 };
        let part = part.map(|part| RECT { left: part.left, top: part.top, right: part.right, bottom: part.bottom });
        let what = UPDATELAYEREDWINDOWINFO {
            cbSize: size_of::<UPDATELAYEREDWINDOWINFO>() as u32,
            hdcDst: HDC::default(),
            pptDst: &place,
            psize: &size,
            hdcSrc: picture.dc(),
            pptSrc: &corner,
            crKey: COLORREF(0),
            pblend: &blend,
            dwFlags: ULW_ALPHA,
            prcDirty: part.as_ref().map_or(std::ptr::null(), std::ptr::from_ref),
        };
        // SAFETY: the window is ours, and everything that the description points to lives until the call is over.
        let done = unsafe { UpdateLayeredWindowIndirect(self.0, &what) };
        if done.as_bool() { Ok(()) } else { Err(format!("Windows refused the overlay's picture: {}", Error::from_thread().message())) }
    }

    /// Until it is let go, this window is told what the mouse does wherever the pointer is.
    pub fn take_mouse(&self) {
        // SAFETY: the window is ours.
        unsafe { SetCapture(self.0) };
    }

    /// Lets go of the mouse, when a window of this thread has it.
    pub fn let_mouse_go(&self) {
        // SAFETY: it takes nothing, and concerns only this thread's own windows.
        let _ = unsafe { ReleaseCapture() };
    }
}

impl Drop for Own {
    fn drop(&mut self) {
        // SAFETY: the window is ours, was made on this thread, since its number cannot be sent to another, and is used by nobody any more.
        let _ = unsafe { DestroyWindow(self.0) };
        let _ = INBOXES.try_with(|inboxes| inboxes.try_borrow_mut().map(|mut inboxes| inboxes.remove(&self.number())));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_game_s_window_is_never_the_other() {
        assert!(Other::new(7, 7).is_none() && Other::new(0, 7).is_none());
        assert!(Other::new(8, 7).is_some_and(|other| other.0.0 as isize == 8));
    }
}
