//! With display scaling, a program that has not told Windows that it knows of scaling is told sizes that are too small. This file is a program of its own with one test, since
//! what is set for a whole program stays.
#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use std::sync::Arc;

use leafpeek_windows_dev::scaling::{PhysicalPixels, prepare_process};
use windows::Win32::UI::HiDpi::{
    AreDpiAwarenessContextsEqual, DPI_AWARENESS_CONTEXT, DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, DPI_AWARENESS_CONTEXT_UNAWARE, GetThreadDpiAwarenessContext,
    SetThreadDpiAwarenessContext,
};

fn this_thread_has(context: DPI_AWARENESS_CONTEXT) -> bool {
    // SAFETY: both calls only ask, of this thread and of the system's own values.
    unsafe { AreDpiAwarenessContextsEqual(GetThreadDpiAwarenessContext(), context) }.as_bool()
}

#[test]
fn sizes_are_in_the_screen_s_pixels_for_a_measurement_and_then_for_the_whole_program() {
    // SAFETY: the call takes one of the system's own values and concerns this thread alone.
    unsafe { SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_UNAWARE) };
    for _ in 0..2 {
        let measuring = PhysicalPixels::new().unwrap();
        assert!(this_thread_has(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2));
        drop(measuring);
        assert!(this_thread_has(DPI_AWARENESS_CONTEXT_UNAWARE), "what the thread had before is back");
    }
    // A thread that asks for nothing has what the program has
    let program_has = || std::thread::spawn(|| this_thread_has(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)).join().unwrap();
    assert!(!program_has(), "this test would show nothing");
    let _platform = leafpeek_windows_dev::platform(Arc::new(|| 0.0));
    assert!(program_has());
    // Windows takes it once. That is no error, and changes nothing
    assert!(!prepare_process() && program_has());
}
