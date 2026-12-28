//! Pictures of a window that these tests make themselves. It is shown on the screen, without taking the keyboard, so they run only with LEAFPEEK_LIVE=1. They
//! need no game. Follows `tests/platform_contract/test_win_own_window.py`.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use std::sync::Arc;
use std::sync::atomic::{AtomicU8, Ordering};
use std::sync::mpsc::{Receiver, Sender, channel};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

use leafpeek_windows::scaling::PhysicalPixels;
use leafpeek_windows::{WinWindowFinder, frame_source};
use system::{CaptureReason, Clock, FrameSource, GameWindow, WindowFinder};
use windows::Win32::Foundation::{COLORREF, HWND, LPARAM, LRESULT, RECT, WPARAM};
use windows::Win32::Graphics::Gdi::{BeginPaint, CreateSolidBrush, DeleteObject, EndPaint, FillRect, InvalidateRect, PAINTSTRUCT};
use windows::Win32::UI::WindowsAndMessaging::{
    AdjustWindowRect, CreateWindowExW, DefWindowProcW, DestroyWindow, DispatchMessageW, MSG, PM_REMOVE, PeekMessageW, RegisterClassW, SW_SHOWMINNOACTIVE, SW_SHOWNOACTIVATE,
    SWP_NOACTIVATE, SWP_NOZORDER, SetWindowPos, ShowWindow, WM_PAINT, WNDCLASSW, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_OVERLAPPEDWINDOW,
};
use windows::core::w;

const LONG: Duration = Duration::from_secs(10);
const BACKGROUND: [u8; 3] = [0x99, 0x66, 0x33];
const MARK: [u8; 3] = [0, 0, 0xFF];
/// A small square changes its colour all the time, as Windows sends a picture only when something in the window changes.
static BLINKS: AtomicU8 = AtomicU8::new(0);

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
        for (place, [blue, green, red]) in [(whole, BACKGROUND), (mark, MARK), (square, [BLINKS.fetch_add(40, Ordering::Relaxed); 3])] {
            let brush = CreateSolidBrush(COLORREF(u32::from_le_bytes([red, green, blue, 0])));
            FillRect(canvas, &place, brush);
            let _ = DeleteObject(brush.into());
        }
        let _ = EndPaint(window, &paint);
        LRESULT(0)
    }
}

enum Do {
    /// Its inside lies there and has this size.
    Place(i32, i32, i32, i32),
    Minimize,
    Restore,
    Close,
}

/// The window, on a thread of its own that answers Windows.
struct Own {
    ask: Sender<(Do, Sender<()>)>,
    thread: Option<JoinHandle<()>>,
}

impl Own {
    fn new(class: &'static str) -> Self {
        let (ask, asked) = channel();
        let (tell, ready) = channel();
        let thread = std::thread::spawn(move || run(class, &asked, &tell));
        ready.recv_timeout(LONG).unwrap();
        Self { ask, thread: Some(thread) }
    }

    fn does(&self, what: Do) {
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
        loop {
            let mut message = MSG::default();
            while PeekMessageW(&mut message, None, 0, 0, PM_REMOVE).as_bool() {
                DispatchMessageW(&message);
            }
            let _ = InvalidateRect(Some(window), None, false);
            let Ok((what, done)) = asked.recv_timeout(Duration::from_millis(5)) else { continue };
            match what {
                Do::Place(x, y, width, height) => place(window, (x, y, width, height)),
                Do::Minimize => drop(ShowWindow(window, SW_SHOWMINNOACTIVE)),
                Do::Restore => drop(ShowWindow(window, SW_SHOWNOACTIVATE)),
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

fn clock() -> Clock {
    let began = Instant::now();
    Arc::new(move || began.elapsed().as_secs_f64())
}

/// Runs a test with a window of its own, unless nobody asked for windows on the screen.
fn with_window(class: &'static str, test: impl FnOnce(&Own, &WinWindowFinder, &dyn FrameSource)) {
    if std::env::var_os("LEAFPEEK_LIVE").is_none_or(|live| live != "1") {
        eprintln!("left out: it shows a window, so it needs LEAFPEEK_LIVE=1");
        return;
    }
    let own = Own::new(class);
    let source = frame_source(clock());
    test(&own, &WinWindowFinder { class: class.to_owned() }, &source);
    source.close();
}

/// The marker in the corner, and the background nearly everywhere else: Windows 11 rounds the lower corners.
fn is_whole(source: &dyn FrameSource, window: &GameWindow, (width, height): (usize, usize)) {
    let frame = source.grab(window, LONG).unwrap();
    let view = frame.pixels().view();
    assert_eq!((view.width(), view.height()), (width, height));
    let found = [(0, 0), (9, 9), (10, 10), (0, width - 1), (height - 20, width - 20), (height - 1, width / 2)].map(|(row, column)| view.pixel(row, column).unwrap());
    assert_eq!(found, [MARK, MARK, BACKGROUND, BACKGROUND, BACKGROUND, BACKGROUND]);
}

#[test]
fn the_inside_is_pictured_also_after_a_move_and_another_size() {
    with_window("LeafPeekOwnPlace", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        assert_eq!((window.screen.x, window.screen.y, window.drawing.width, window.drawing.height), (300.0, 200.0, 1000, 700));
        is_whole(source, &window, (1000, 700));
        for (x, y, width, height) in [(340, 230, 1000, 700), (340, 230, 1200, 800), (100, 100, 801, 603)] {
            own.does(Do::Place(x, y, width, height));
            let window = finder.refresh(&window).unwrap().unwrap();
            assert_eq!((window.screen.x, window.screen.y), (f64::from(x), f64::from(y)));
            is_whole(source, &window, (width as usize, height as usize));
        }
    });
}

#[test]
fn a_minimized_window_comes_back_and_a_closed_one_is_gone() {
    with_window("LeafPeekOwnEnd", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        is_whole(source, &window, (1000, 700));
        own.does(Do::Minimize);
        assert_eq!(finder.find_game_window().unwrap(), None);
        assert_eq!(finder.refresh(&window).unwrap(), Some(window.clone()));
        assert_eq!(source.grab(&window, LONG).unwrap_err().reason, CaptureReason::Minimized);
        own.does(Do::Restore);
        is_whole(source, &window, (1000, 700));
        own.does(Do::Close);
        assert_eq!((source.grab(&window, LONG).unwrap_err().reason, finder.refresh(&window).unwrap()), (CaptureReason::WindowGone, None));
    });
}

#[test]
fn how_long_a_picture_takes_and_that_closing_is_quick() {
    with_window("LeafPeekOwnTime", |own, finder, source| {
        let window = finder.find_game_window().unwrap().unwrap();
        is_whole(source, &window, (1000, 700));
        let took = |what: &dyn Fn()| {
            let began = Instant::now();
            what();
            began.elapsed()
        };
        let again: Vec<Duration> = (0..20).map(|_| took(&|| drop(source.grab(&window, LONG).unwrap()))).collect();
        eprintln!("a picture of 1000 x 700 again: {:?} at best, {:?} at worst", again.iter().min().unwrap(), again.iter().max().unwrap());
        own.does(Do::Place(340, 230, 1000, 700));
        assert!(took(&|| source.close()) < Duration::from_secs(1));
        assert_eq!(source.grab(&window, LONG).unwrap_err().detail, "the frame source is closed");
    });
}
