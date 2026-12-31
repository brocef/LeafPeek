//! The computer that the overlay runs on: its clocks, folders, streams and windows.

use std::io::{BufReader, Write};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::AtomicBool;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

use around::folder::leafpeek_folder;
use around::zone;
use files::Disk;
use jiff::tz::TimeZone;
use telling::logs::Moment;

use crate::start::{Around, Print};

static ASKED: AtomicBool = AtomicBool::new(false);

/// The time of day here. The zone is asked anew each time, since the player's clocks change while the overlay runs.
fn now() -> Moment {
    zone::moment(&TimeZone::system(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs_f64())
}

/// Everything that the overlay needs, as it is on this computer.
pub fn around() -> Around {
    let begun = Instant::now();
    let home = std::env::home_dir().unwrap_or_else(|| PathBuf::from("."));
    let folder = leafpeek_folder(std::env::var("LEAFPEEK_DATA").ok().as_deref(), &home);
    let out = |text: &str| {
        let mut to = std::io::stdout().lock();
        _ = to.write_all(text.as_bytes()).and_then(|()| to.flush());
    };
    Around {
        out: Print(Arc::new(out)),
        errors: Print(Arc::new(|text| _ = std::io::stderr().lock().write_all(text.as_bytes()))),
        hear_breaks: |say| types::broke::hear(say),
        site: option_env!("LEAFPEEK_SITE").filter(|site| !site.is_empty()),
        folder,
        home,
        files: Arc::new(Disk),
        clock: Arc::new(move || begun.elapsed().as_secs_f64()),
        now: Arc::new(now),
        ahead: Arc::new(|time| zone::ahead(&TimeZone::system(), time)),
        input: Box::new(|| Box::new(BufReader::new(std::io::stdin()))),
        on_the_game: Box::new(here::on_the_game),
        nameless: Arc::new(here::nameless),
        open_address: Arc::new(here::open_address),
        details: here::details(),
        ports: here::ports(),
        stops: here::stops(),
        alone: here::alone(),
        asked: &ASKED,
    }
}

/// The system's own part, on a Mac, and on Linux as far as it goes there.
#[cfg(unix)]
mod here {
    use std::sync::Arc;

    use link::port::{Ports, Shared};
    use mac::posix::{PosixStopRequests, system_details};
    use system::StopRequests;

    use crate::start::OnTheGame;

    #[cfg(target_os = "macos")]
    pub fn on_the_game() -> Result<OnTheGame, String> {
        Ok((Arc::new(mac::MacWindowFinder), Box::new(mac::MacCanvas::new()?)))
    }

    #[cfg(target_os = "macos")]
    pub use mac::{list::nameless, open::open_address};

    #[cfg(not(target_os = "macos"))]
    pub fn on_the_game() -> Result<OnTheGame, String> {
        Err("drawing over the game is not supported on Linux yet; only on macOS and Windows".to_owned())
    }

    #[cfg(not(target_os = "macos"))]
    pub fn nameless() -> bool {
        false
    }

    #[cfg(not(target_os = "macos"))]
    pub fn open_address(_: &str) -> std::io::Result<()> {
        Err(std::io::ErrorKind::Unsupported.into())
    }

    pub fn details() -> String {
        system_details()
    }

    pub fn ports() -> Arc<dyn Ports> {
        Arc::new(Shared)
    }

    pub fn stops() -> Arc<dyn StopRequests> {
        Arc::new(PosixStopRequests)
    }

    /// A Mac's Terminal stays open.
    pub fn alone() -> bool {
        false
    }
}

/// The system's own part, on Windows.
#[cfg(windows)]
mod here {
    use std::io::{self, IsTerminal};
    use std::sync::Arc;

    use leafpeek_windows::processes::WinStopRequests;
    use leafpeek_windows::{WinCanvas, WinWindowFinder, console, open, scaling};
    use link::port::Ports;
    use system::StopRequests;

    use crate::start::OnTheGame;

    pub use leafpeek_windows::details::system_details as details;

    /// From here on Windows gives this program sizes in the screen's own pixels.
    pub fn on_the_game() -> Result<OnTheGame, String> {
        scaling::prepare_process();
        Ok((Arc::new(WinWindowFinder::default()), Box::new(WinCanvas::new()?)))
    }

    /// Windows always says of which kind a window is, by which the game's is found.
    pub fn nameless() -> bool {
        false
    }

    /// On the thread that calls it, which has nothing else to do.
    pub fn open_address(address: &str) -> io::Result<()> {
        let _ready = open::Ready::new();
        open::open_address(address)
    }

    pub fn ports() -> Arc<dyn Ports> {
        Arc::new(crate::ports::Own)
    }

    pub fn stops() -> Arc<dyn StopRequests> {
        Arc::new(WinStopRequests)
    }

    /// Whether the window that shows what the overlay prints closes when it ends, and a player can type into it. Where standard input is a pipe or a file, another
    /// program started the overlay and may wait for its end.
    pub fn alone() -> bool {
        io::stdin().is_terminal() && console::ours_alone()
    }
}
