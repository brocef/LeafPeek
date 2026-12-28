//! The overlay's own windows, and one that is never shown (`hear_the_end`). This is the only file in LeafPeek that makes or changes a window
//! (`tests/own_only.rs` keeps it so), and it can do so with none but those that it made: `Own` holds the number of its window and gives it to nobody who
//! could change another by it. The game's window is never named to a call here, not even as the window to go beneath: `Other` refuses it (docs/design.md,
//! section 2).
//!
//! No window here is ever active. They are made, shown and placed without it, and answer so to a click, so the game keeps the keyboard. Follows
//! `WinCanvas._act` and the window procedure in `leafpeek/platform/win/overlay.py`.

use std::cell::RefCell;
use std::collections::{HashMap, VecDeque};
use std::rc::Rc;
use std::sync::OnceLock;
use std::sync::mpsc::sync_channel;

use windows::Win32::Foundation::{COLORREF, HWND, LPARAM, LRESULT, POINT, RECT, SIZE, WPARAM};
use windows::Win32::Graphics::Gdi::{AC_SRC_ALPHA, AC_SRC_OVER, BLENDFUNCTION, HDC};
use windows::Win32::UI::Input::KeyboardAndMouse::{ReleaseCapture, SetCapture};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DefWindowProcW, DestroyWindow, DispatchMessageW, GetMessagePos, GetMessageW, GetWindowRect, HWND_NOTOPMOST, HWND_TOPMOST, IDC_ARROW, LoadCursorW,
    MA_NOACTIVATE, MSG, RegisterClassExW, SW_HIDE, SW_SHOWNOACTIVATE, SWP_NOACTIVATE, SWP_NOMOVE, SWP_NOOWNERZORDER, SWP_NOSIZE, SetWindowPos, ShowWindow, ULW_ALPHA,
    UPDATELAYEREDWINDOWINFO, UpdateLayeredWindowIndirect, WINDOW_EX_STYLE, WM_CLOSE, WM_DPICHANGED, WM_ENDSESSION, WM_MOUSEACTIVATE, WM_QUERYENDSESSION, WNDCLASSEXW,
    WS_EX_LAYERED, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TRANSPARENT, WS_POPUP,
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
        WM_CLOSE => LRESULT(0),                              // it means nothing to a player, and only `Own` ends its window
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
        let (place, size, corner) = (POINT { x: place.0, y: place.1 }, SIZE { cx: picture.width(), cy: picture.height() }, POINT::default());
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

    /// Where the window stands on the screen, which Windows itself can change, as when a screen goes away.
    pub fn stands_at(&self) -> Option<(i32, i32)> {
        let mut place = RECT::default();
        // SAFETY: it writes one place, which lives until the call is over.
        unsafe { GetWindowRect(self.0, &mut place) }.ok()?;
        Some((place.left, place.top))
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

/// How Windows asks a program with a window to end.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum End {
    /// Politely, as `taskkill` without `/F` does.
    Asked,
    /// The player logs off or shuts Windows down. LeafPeek is ended when the answer to this returns, and a few seconds later at the latest.
    Leaving,
}

static AT_THE_END: OnceLock<fn(End)> = OnceLock::new();

/// Windows calls this for each message to the window that is never shown.
unsafe extern "system" fn hears(window: HWND, message: u32, one: WPARAM, two: LPARAM) -> LRESULT {
    let tell = |end| AT_THE_END.get().into_iter().for_each(|tell| tell(end));
    match message {
        WM_QUERYENDSESSION => return LRESULT(1), // LeafPeek holds nobody up: another program can still say no
        WM_ENDSESSION if one.0 != 0 => tell(End::Leaving),
        WM_ENDSESSION => {}
        WM_CLOSE => tell(End::Asked), // and the window stays
        // SAFETY: what Windows gave is handed on unchanged.
        _ => return unsafe { DefWindowProcW(window, message, one, two) },
    }
    LRESULT(0)
}

/// Makes a window that is never shown, on a thread of its own that lasts as long as the program, and tells `tell` there when Windows asks LeafPeek to end. A program that
/// has a window, as the overlay does, hears nothing on its console when the player logs off or shuts Windows down; it is told by a message to its windows, and only
/// to those that lie in no other. From the second call on it does nothing.
pub fn hear_the_end(tell: fn(End)) -> Result<(), String> {
    if AT_THE_END.set(tell).is_err() {
        return Ok(());
    }
    let (made, is_made) = sync_channel(1);
    let waits = move || {
        // SAFETY: the description lives until the call is over, and `hears` as long as the program. Both names are constants.
        let window = unsafe {
            let class = WNDCLASSEXW { cbSize: size_of::<WNDCLASSEXW>() as u32, lpfnWndProc: Some(hears), lpszClassName: w!("LeafPeekEnd"), ..WNDCLASSEXW::default() };
            RegisterClassExW(&class); // without it the next call fails and says so
            CreateWindowExW(WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, class.lpszClassName, w!("LeafPeek"), WS_POPUP, 0, 0, 0, 0, None, None, None, None)
        };
        let failed = window.is_err();
        let _ = made.send(window.map(|_| ()).map_err(|error| error.message()));
        let mut message = MSG::default();
        // SAFETY: Windows writes into the message, which is there. The loop ends only if Windows refuses, since nothing here says WM_QUIT.
        while !failed && unsafe { GetMessageW(&mut message, None, 0, 0) }.0 > 0 {
            // SAFETY: it hands the message to `hears`.
            unsafe { DispatchMessageW(&message) };
        }
    };
    let refused = |why: String| format!("Windows refused the window by which it says that the player logs off: {why}");
    std::thread::Builder::new().name("leafpeek end of session".to_owned()).spawn(waits).map_err(|error| refused(error.to_string()))?;
    is_made.recv().map_err(|error| refused(error.to_string()))?.map_err(refused)
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::sync::Mutex;

    use super::*;

    #[test]
    fn an_overlay_window_that_is_told_to_close_stays() {
        let own = Own::new(None).unwrap();
        // SAFETY: as Windows calls it for a message to this window, which is the test's own and stays on this thread.
        assert_eq!(unsafe { answers(own.0, WM_CLOSE, WPARAM(0), LPARAM(0)) }.0, 0);
        assert!(own.stands_at().is_some());
        let gone = HWND(own.number() as *mut _);
        drop(own);
        assert!(std::mem::ManuallyDrop::new(Own(gone)).stands_at().is_none()); // so the answer does tell whether it is there
    }

    #[test]
    fn a_window_that_is_never_shown_hears_how_leafpeek_is_to_end() {
        static HEARD: Mutex<Vec<End>> = Mutex::new(Vec::new());
        assert!(AT_THE_END.set(|end| HEARD.lock().unwrap().push(end)).is_ok());
        let say = |message, one| {
            // SAFETY: it names no window, and none of these messages is handed on to Windows.
            unsafe { hears(HWND::default(), message, WPARAM(one), LPARAM(0)) }.0
        };
        assert_eq!((say(WM_QUERYENDSESSION, 0), say(WM_ENDSESSION, 0)), (1, 0)); // another program said no, and the player stays
        assert!(HEARD.lock().unwrap().is_empty());
        assert_eq!((say(WM_CLOSE, 0), say(WM_ENDSESSION, 1)), (0, 0));
        assert_eq!(*HEARD.lock().unwrap(), [End::Asked, End::Leaving]);
    }

    #[test]
    fn the_game_s_window_is_never_the_other() {
        assert!(Other::new(7, 7).is_none() && Other::new(0, 7).is_none());
        assert!(Other::new(8, 7).is_some_and(|other| other.0.0 as isize == 8));
    }
}
