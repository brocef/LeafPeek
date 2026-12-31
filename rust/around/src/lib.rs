//! What a part of LeafPeek is handed of what is around it, in place of asking the system by itself: the time, a pause, and the logs with their files on the disk.
//!
//! The host and the overlay's program both stand on it. So it knows neither of them, and no reader, engine or plugin.

pub mod folder;
pub mod given;
pub mod log;
#[cfg(not(target_arch = "wasm32"))]
pub mod zone;

use std::sync::{Mutex, MutexGuard, PoisonError};

/// The lock, also after a thread broke down while it held it: nothing may end the host.
pub fn locked<T: ?Sized>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}
