//! Threads for a plugin's run, where work must be done even when the system gives no more threads.

use std::io;
use std::sync::{Arc, Mutex};
use std::thread::{Builder, JoinHandle};

use super::locked;

pub type Work = Box<dyn FnOnce() + Send>;

/// Starts a thread for this work. With the error of a thread that could not be started comes the work, which is not done yet.
pub fn started(work: Work, name: String) -> Result<JoinHandle<()>, (io::Error, Work)> {
    #[cfg(test)]
    if refusing::now() {
        return Err((io::ErrorKind::WouldBlock.into(), work));
    }
    // Rust drops the work with the thread that did not start, so this keeps it
    let kept = Arc::new(Mutex::new(Some(work)));
    let taken = kept.clone();
    let started = Builder::new().name(name).spawn(move || {
        let work = locked(&taken).take();
        if let Some(work) = work {
            work();
        }
    });
    started.map_err(|error| (error, locked(&kept).take().unwrap_or_else(|| Box::new(|| ()))))
}

/// Does this work on a thread of its own, or at once where none can be started: ending a program is worth a wait. The thread; None when it is done.
pub fn aside(work: Work, name: String) -> Option<JoinHandle<()>> {
    started(work, name).map_err(|(_, work)| work()).ok()
}

/// Lets the tests of this package have threads refused, of those that the test's own thread starts.
#[cfg(test)]
pub mod refusing {
    use std::cell::Cell;

    thread_local!(static AFTER: Cell<Option<usize>> = const { Cell::new(None) });

    /// So many threads are still started, and then none; None: all are.
    pub fn after(started: Option<usize>) {
        AFTER.set(started);
    }

    pub fn now() -> bool {
        let left = AFTER.get();
        AFTER.set(left.map(|left| left.saturating_sub(1)));
        left == Some(0)
    }
}
