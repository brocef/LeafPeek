//! A flag that a thread can wait for: Python's `threading.Event`.

use std::sync::{Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

/// The lock, also after a thread broke down while it held it: nothing may end the host.
pub fn locked<T: ?Sized>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

#[derive(Debug, Default)]
pub struct Signal {
    set: Mutex<bool>,
    changed: Condvar,
}

impl Signal {
    pub fn set(&self) {
        *locked(&self.set) = true;
        self.changed.notify_all();
    }

    pub fn clear(&self) {
        *locked(&self.set) = false;
    }

    pub fn is_set(&self) -> bool {
        *locked(&self.set)
    }

    /// Waits until it is set, at most so many seconds. Whether it is.
    pub fn wait(&self, seconds: f64) -> bool {
        // Looked at first: a browser has no clock that waiting could ask
        if *locked(&self.set) {
            return true;
        }
        let longest = Duration::try_from_secs_f64(seconds.max(0.0)).unwrap_or(Duration::MAX);
        let (set, _) = self.changed.wait_timeout_while(locked(&self.set), longest, |set| !*set).unwrap_or_else(PoisonError::into_inner);
        *set
    }
}
