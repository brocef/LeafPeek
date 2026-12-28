//! Display scaling. A program that has not told Windows that it knows of scaling is told sizes that are too small, and LeafPeek needs the game's own pixels.
//! Follows `leafpeek/platform/win/dpi.py`.

use std::io;

use windows::Win32::UI::HiDpi::{DPI_AWARENESS_CONTEXT, DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, SetProcessDpiAwarenessContext, SetThreadDpiAwarenessContext};

/// For the whole program, before it makes its first window. Only LeafPeek's own programs ask for it. False when Windows refused, which harms nothing: each
/// measurement asks for itself.
pub fn prepare_process() -> bool {
    // SAFETY: the call takes one of the system's own values and touches no memory of ours.
    unsafe { SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2) }.is_ok()
}

/// While it lives, this thread is told every place and size in the screen's own pixels.
pub struct PhysicalPixels(DPI_AWARENESS_CONTEXT, std::marker::PhantomData<*const ()>); // it belongs to the thread that made it

impl PhysicalPixels {
    /// An error when Windows refuses: then nothing is measured, in place of sizes in other units.
    pub fn new() -> io::Result<Self> {
        // SAFETY: as above.
        let before = unsafe { SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2) };
        if before.0.is_null() {
            return Err(io::Error::other("Windows refused to measure windows in physical pixels (SetThreadDpiAwarenessContext failed)"));
        }
        Ok(Self(before, std::marker::PhantomData))
    }
}

impl Drop for PhysicalPixels {
    fn drop(&mut self) {
        // SAFETY: the value is the one that Windows gave for this same thread.
        unsafe { SetThreadDpiAwarenessContext(self.0) };
    }
}
