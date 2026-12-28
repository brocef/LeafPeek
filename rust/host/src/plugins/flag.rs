//! Something that happens once and can be waited for: Python's `threading.Event`.

use std::sync::{Condvar, Mutex, PoisonError};
use std::time::Duration;

use super::locked;

#[derive(Default)]
pub struct Flag {
    set: Mutex<bool>,
    changed: Condvar,
}

impl Flag {
    pub fn set(&self) {
        *locked(&self.set) = true;
        self.changed.notify_all();
    }

    pub fn is_set(&self) -> bool {
        *locked(&self.set)
    }

    /// Waits for it, at most so many seconds. Whether it is set.
    pub fn wait(&self, longest: f64) -> bool {
        // Looked at first: a browser has no clock that waiting could ask
        if self.is_set() {
            return true;
        }
        let longest = Duration::try_from_secs_f64(longest.max(0.0)).unwrap_or(Duration::MAX);
        *self.changed.wait_timeout_while(locked(&self.set), longest, |set| !*set).unwrap_or_else(PoisonError::into_inner).0
    }
}
