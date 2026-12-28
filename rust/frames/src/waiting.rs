//! What waits to be written into a recording. Python has a `queue.SimpleQueue`; this one also tells when its reader has done all that it was given.

use std::collections::VecDeque;
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};

use engine::Observation;

#[derive(Default)]
struct State {
    /// None is the end of the recording.
    items: VecDeque<Option<Arc<Observation>>>,
    /// The reader has nothing left to do, and waits for more.
    idle: bool,
    /// The reader has gone.
    ended: bool,
    /// The player asked for this recording; LeafPeek did not begin it by itself.
    asked_for: bool,
}

#[derive(Default)]
pub struct Waiting {
    state: Mutex<State>,
    changed: Condvar,
}

impl Waiting {
    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    pub fn put(&self, item: Option<Arc<Observation>>) {
        let mut state = self.state();
        state.items.push_back(item);
        state.idle = false;
        self.changed.notify_all();
    }

    /// The next one, once it is there.
    pub fn take(&self) -> Option<Arc<Observation>> {
        let mut state = self.state();
        loop {
            if let Some(item) = state.items.pop_front() {
                return item;
            }
            state.idle = true;
            self.changed.notify_all();
            state = self.changed.wait(state).unwrap_or_else(PoisonError::into_inner);
        }
    }

    pub fn ask_for(&self) {
        self.state().asked_for = true;
    }

    pub fn is_asked_for(&self) -> bool {
        self.state().asked_for
    }

    /// The reader has gone, and takes nothing more.
    pub fn end(&self) {
        self.state().ended = true;
        self.changed.notify_all();
    }

    /// Waits until the reader has written all that it was given, or has gone.
    pub fn settle(&self) {
        let done = |state: &mut State| !(state.idle || state.ended);
        drop(self.changed.wait_while(self.state(), done).unwrap_or_else(PoisonError::into_inner));
    }
}
