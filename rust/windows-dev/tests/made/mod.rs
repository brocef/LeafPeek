//! A window that a test makes itself in place of the game's. It is shown on the screen, without taking the keyboard.

#![allow(dead_code)]

use std::cell::Cell;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::thread::JoinHandle;
use std::time::Duration;

use leafpeek_windows_dev::WinWindowFinder;
use leafpeek_windows_dev::scaling::PhysicalPixels;
use system::WindowFinder;
use windows::Win32::Foundation::{COLORREF, HWND, LPARAM, LRESULT, RECT, WPARAM};
use windows::Win32::Graphics::Gdi::{BeginPaint, CreateSolidBrush, DeleteObject, EndPaint, FillRect, InvalidateRect, PAINTSTRUCT, UpdateWindow};
use windows::Win32::UI::WindowsAndMessaging::{
    AdjustWindowRect, CreateWindowExW, DefWindowProcW, DestroyWindow, DispatchMessageW, MSG, PM_REMOVE, PeekMessageW, RegisterClassW, SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE,
    SWP_NOACTIVATE, SWP_NOZORDER, SetWindowPos, ShowWindow, WM_PAINT, WNDCLASSW, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_OVERLAPPEDWINDOW,
};
use windows::core::w;

/// Whether windows may appear on the screen: only when somebody asked for it, and never beside the game. It says so when they may not.
pub fn may_show() -> bool {
    if WinWindowFinder::default().find_game_window().unwrap().is_some() {
        eprintln!("left out: the game is open");
        return false;
    }
    let live = std::env::var_os("LEAFPEEK_LIVE").is_some_and(|live| live == "1");
    if !live {
        eprintln!("left out: it shows a window, so it needs LEAFPEEK_LIVE=1");
    }
    live
}

pub const LONG: Duration = Duration::from_secs(10);
pub const BACKGROUND: [u8; 3] = [0x99, 0x66, 0x33];
pub const MARK: [u8; 3] = [0, 0, 0xFF];
/// Where the small square is, as row and column.
pub const SQUARE: (usize, usize) = (310, 510);
thread_local! {
    /// The grey of a small square, on the thread of its window. It changes all the time, as Windows sends a picture only when something in the window
    /// changes; `Do::Show` holds it still.
    static GREY: Cell<u8> = const { Cell::new(0) };
}

unsafe extern "system" fn answers(window: HWND, message: u32, one: WPARAM, two: LPARAM) -> LRESULT {
    // SAFETY: Windows calls it for the window of this test, on the thread that made it; what is made here is given back here.
    unsafe {
        if message != WM_PAINT {
            return DefWindowProcW(window, message, one, two);
        }
        let mut paint = PAINTSTRUCT::default();
        let canvas = BeginPaint(window, &mut paint);
        let whole = RECT { left: 0, top: 0, right: 4000, bottom: 4000 };
        let (mark, square) = (RECT { right: 10, bottom: 10, ..whole }, RECT { left: 500, top: 300, right: 520, bottom: 320 });
        for (place, [blue, green, red]) in [(whole, BACKGROUND), (mark, MARK), (square, [GREY.get(); 3])] {
            let brush = CreateSolidBrush(COLORREF(u32::from_le_bytes([red, green, blue, 0])));
            FillRect(canvas, &place, brush);
            let _ = DeleteObject(brush.into());
        }
        let _ = EndPaint(window, &paint);
        LRESULT(0)
    }
}

pub enum Do {
    /// Its inside lies there and has this size.
    Place(i32, i32, i32, i32),
    Minimize,
    Restore,
    /// The square has this grey, and nothing changes any more.
    Show(u8),
    /// The square changes all the time again.
    Blink,
    Close,
}

/// The window, on a thread of its own that answers Windows.
pub struct Own {
    ask: Sender<(Do, Sender<()>)>,
    thread: Option<JoinHandle<()>>,
}

impl Own {
    pub fn new(class: &'static str) -> Self {
        let (ask, asked) = channel();
        let (tell, ready) = channel();
        let thread = std::thread::spawn(move || run(class, &asked, &tell));
        ready.recv_timeout(LONG).unwrap();
        Self { ask, thread: Some(thread) }
    }

    pub fn does(&self, what: Do) {
        let (tell, done) = channel();
        self.ask.send((what, tell)).unwrap();
        done.recv_timeout(LONG).unwrap();
    }
}

impl Drop for Own {
    fn drop(&mut self) {
        let (tell, _) = channel();
        let _ = self.ask.send((Do::Close, tell));
        let _ = self.thread.take().map(JoinHandle::join);
    }
}

fn run(class: &str, asked: &Receiver<(Do, Sender<()>)>, ready: &Sender<()>) {
    let _pixels = PhysicalPixels::new().unwrap();
    let name = windows::core::HSTRING::from(class);
    // SAFETY: calls for a window of this thread; every value lives until the call is over, and `answers` as long as the program.
    unsafe {
        RegisterClassW(&WNDCLASSW { lpfnWndProc: Some(answers), lpszClassName: windows::core::PCWSTR(name.as_ptr()), ..WNDCLASSW::default() });
        let (quiet, style) = (WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW, WS_OVERLAPPEDWINDOW);
        let window = CreateWindowExW(quiet, &name, w!("LeafPeek own-window test"), style, 0, 0, 0, 0, None, None, None, None).unwrap();
        place(window, (300, 200, 1000, 700));
        let _ = ShowWindow(window, SW_SHOWNOACTIVATE);
        ready.send(()).unwrap();
        let mut blinks = true;
        loop {
            let mut message = MSG::default();
            while PeekMessageW(&mut message, None, 0, 0, PM_REMOVE).as_bool() {
                DispatchMessageW(&message);
            }
            if blinks {
                GREY.set(GREY.get().wrapping_add(40));
                let _ = InvalidateRect(Some(window), None, false);
            }
            let Ok((what, done)) = asked.recv_timeout(Duration::from_millis(5)) else { continue };
            match what {
                Do::Place(x, y, width, height) => place(window, (x, y, width, height)),
                Do::Minimize => drop(ShowWindow(window, SW_SHOWMINNOACTIVE)),
                Do::Restore => drop(ShowWindow(window, SW_SHOWNOACTIVATE)),
                Do::Show(grey) => {
                    blinks = false;
                    GREY.set(grey);
                    let _ = InvalidateRect(Some(window), None, false);
                    let _ = UpdateWindow(window); // painted when this is back
                }
                Do::Blink => blinks = true,
                Do::Close => {
                    DestroyWindow(window).unwrap();
                    let _ = done.send(());
                    return;
                }
            }
            let _ = done.send(());
        }
    }
}

/// Moves the window so that its inside lies there.
unsafe fn place(window: HWND, (x, y, width, height): (i32, i32, i32, i32)) {
    let mut around = RECT { left: x, top: y, right: x + width, bottom: y + height };
    // SAFETY: as in `run`.
    unsafe {
        AdjustWindowRect(&mut around, WS_OVERLAPPEDWINDOW, false).unwrap();
        SetWindowPos(window, None, around.left, around.top, around.right - around.left, around.bottom - around.top, SWP_NOACTIVATE | SWP_NOZORDER).unwrap();
    }
}
