//! The package of this computer's system, for the commands that start programs.

#[cfg(unix)]
pub use mac_dev::posix::{PosixProcesses as OwnProcesses, PosixStopRequests as OwnStopRequests};
#[cfg(windows)]
pub use windows_dev::processes::{WinProcesses as OwnProcesses, WinStopRequests as OwnStopRequests};

use std::sync::Arc;

use files::Disk;
use host::held::Shelf;

/// The disk as the host reads settings from it, which can tell what the player may not read from what another program holds.
pub fn shelf(stamp: Arc<dyn Fn() -> String + Send + Sync>) -> Shelf {
    let shelf = Shelf::plain(Arc::new(Disk), stamp);
    #[cfg(unix)]
    let shelf = Shelf { may_not_read: Arc::new(|path, _| mac_dev::posix::may_not_read(path)), ..shelf };
    shelf
}
