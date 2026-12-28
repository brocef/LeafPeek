//! The package of this computer's system, for the commands that start programs.

#[cfg(windows)]
pub use leafpeek_windows::processes::{WinProcesses as OwnProcesses, WinStopRequests as OwnStopRequests};
#[cfg(unix)]
pub use mac::posix::{PosixProcesses as OwnProcesses, PosixStopRequests as OwnStopRequests};

use std::sync::Arc;

use files::Disk;
use host::held::Shelf;

/// The disk as the host reads settings from it, which can tell what the player may not read from what another program holds.
pub fn shelf(stamp: Arc<dyn Fn() -> String + Send + Sync>) -> Shelf {
    let shelf = Shelf::plain(Arc::new(Disk), stamp);
    #[cfg(unix)]
    let shelf = Shelf { may_not_read: Arc::new(|path, _| mac::posix::may_not_read(path)), ..shelf };
    shelf
}
