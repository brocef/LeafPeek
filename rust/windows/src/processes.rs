//! Being asked to stop. Follows the second half of `leafpeek/platform/win/processes.py`.

use std::io;
use std::ptr;
use std::sync::atomic::{AtomicBool, AtomicPtr, AtomicU8, Ordering};
use std::sync::{Mutex, MutexGuard};

use system::StopRequests;
use windows::Win32::System::Console::{CTRL_BREAK_EVENT, CTRL_C_EVENT, SetConsoleCtrlHandler};
use windows::core::BOOL;

use crate::own;

/// The value also when a thread crashed while it held it: nothing here is left half done.
fn held<T>(lock: &Mutex<T>) -> MutexGuard<'_, T> {
    lock.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
}

/// What is done with Ctrl+C and Ctrl+Break: what Windows always does, a note in `ASKED` for the first one, or nothing.
static ANSWER: AtomicU8 = AtomicU8::new(USUAL);
const USUAL: u8 = 0;
const NOTE: u8 = 1;
const NOTHING: u8 = 2;
/// Where a request is noted. Null when nobody waits for one.
static ASKED: AtomicPtr<AtomicBool> = AtomicPtr::new(ptr::null_mut());

/// Whether somebody waited for a request at some time, and has not left it to Windows again. Then LeafPeek stops in order when its console is closed.
static HEARD: AtomicBool = AtomicBool::new(false);
/// Its console was closed, or the player logs off: Windows ends LeafPeek about 5 seconds after that, or as soon as `asked` returns.
static CLOSED: AtomicBool = AtomicBool::new(false);

fn note() {
    // SAFETY: the address is null or that of an `AtomicBool` that lives as long as the program (`handle` takes no other).
    if let Some(flag) = unsafe { ASKED.load(Ordering::SeqCst).as_ref() } {
        flag.store(true, Ordering::SeqCst);
    }
}

/// The console is closed or the player leaves. LeafPeek is ended when the thread that Windows asks goes on, so it does not: LeafPeek stops meanwhile, and its end is
/// this thread's too. Windows waits no longer than its 5 seconds for either. A LeafPeek that was asked before is already stopping. It returns only where nobody
/// waits for a request.
fn ends_soon() {
    if HEARD.load(Ordering::SeqCst) {
        CLOSED.store(true, Ordering::SeqCst);
        note();
        loop {
            std::thread::park();
        }
    }
}

/// What the window that is never shown is told.
fn told(end: own::End) {
    match end {
        own::End::Leaving => ends_soon(),
        own::End::Asked if HEARD.load(Ordering::SeqCst) => note(),
        own::End::Asked => std::process::exit(1), // as `taskkill` ends a program without a window
    }
}

/// Windows calls it on a thread of its own. True: Windows does nothing more. After the first request it does what it always does, so that a second one ends
/// a LeafPeek that hangs.
unsafe extern "system" fn asked(what: u32) -> BOOL {
    if ![CTRL_C_EVENT, CTRL_BREAK_EVENT].contains(&what) {
        ends_soon();
        return false.into();
    }
    if ANSWER.load(Ordering::SeqCst) == NOTHING {
        return true.into();
    }
    if ANSWER.compare_exchange(NOTE, USUAL, Ordering::SeqCst, Ordering::SeqCst).is_err() {
        return false.into();
    }
    note();
    true.into()
}

pub struct WinStopRequests;

fn answer_with(what: u8) -> io::Result<()> {
    // Whether Windows asks `asked`. It is told so once, and never to stop: a request that came in between would end LeafPeek at once, with nothing saved
    static THERE: Mutex<bool> = Mutex::new(false);
    let mut there = held(&THERE);
    ANSWER.store(what, Ordering::SeqCst);
    if !*there {
        // SAFETY: `asked` has the form that Windows calls, and is there as long as the program.
        unsafe { SetConsoleCtrlHandler(Some(asked), true) }?;
        *there = true;
    }
    Ok(())
}

impl StopRequests for WinStopRequests {
    fn handle(&self, flag: &'static AtomicBool) -> io::Result<()> {
        ASKED.store(ptr::from_ref(flag).cast_mut(), Ordering::SeqCst);
        HEARD.store(true, Ordering::SeqCst);
        answer_with(NOTE)?;
        crate::scaling::prepare_process(); // after a program's first window it is too late for that
        own::hear_the_end(told).map_err(io::Error::other)
    }

    fn ignore(&self) -> io::Result<()> {
        answer_with(NOTHING)
    }

    fn soon(&self) -> bool {
        CLOSED.load(Ordering::SeqCst)
    }

    fn leave_ctrl_c(&self) -> io::Result<()> {
        answer_with(USUAL)
    }

    fn leave(&self) -> io::Result<()> {
        HEARD.store(false, Ordering::SeqCst);
        answer_with(USUAL)
    }
}
