//! The computer that a command runs on: its clocks, folders, streams and windows, for the program `leafpeek` and for `leafpeek-dev`.

use std::io::{BufReader, Write};
use std::path::PathBuf;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use files::Disk;
use host::data_folder::from_home;
use host::held::Shelf;
use jiff::tz::TimeZone;
#[cfg(not(any(target_os = "macos", windows)))]
use system::web::{Answer, Web};
use telling::logs::Moment;

use crate::around::{Around, Print};
use crate::ports::Own;
use crate::zone;

static ASKED: AtomicBool = AtomicBool::new(false);
static ENDS_UNHEARD: AtomicBool = AtomicBool::new(true);

/// The time of day here. The zone is asked anew each time, since the player's clocks change while LeafPeek runs.
fn now() -> Moment {
    zone::moment(&TimeZone::system(), SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs_f64())
}

/// Waits so many seconds, or until LeafPeek is asked to stop: what notes that may wake nobody, so it is looked for ten times a second.
fn wait(seconds: f64) {
    let end = Instant::now() + Duration::from_secs_f64(seconds.max(0.0));
    while !ASKED.load(Ordering::SeqCst) {
        let left = end.saturating_duration_since(Instant::now());
        if left.is_zero() {
            break;
        }
        std::thread::sleep(left.min(Duration::from_millis(100)));
    }
}

/// Prints on one of the program's two streams. Where nobody reads any more, a command that only prints ends without a word, as behind `| head`. For one that must end
/// in order the text is lost, and it goes on.
fn print(to: impl Fn(&[u8]) -> std::io::Result<()> + Send + Sync + 'static) -> Print {
    Print(Arc::new(move |text| {
        if to(text.as_bytes()).is_err() && ENDS_UNHEARD.load(Ordering::SeqCst) {
            std::process::exit(1);
        }
    }))
}

/// How many letters fit into a line, as the shell says it; Rust's library cannot ask the terminal.
pub fn width() -> usize {
    std::env::var("COLUMNS").ok().and_then(|columns| columns.parse().ok()).filter(|columns| *columns > 0).unwrap_or(80)
}

/// Whether the window that shows what LeafPeek prints closes when LeafPeek ends, and a player can type into it. Where standard input is a pipe or a file, another
/// program started LeafPeek and may wait for its end.
fn alone() -> bool {
    #[cfg(windows)]
    return std::io::IsTerminal::is_terminal(&std::io::stdin()) && leafpeek_windows::console::ours_alone();
    #[cfg(not(windows))]
    false // a Mac's Terminal stays open
}

/// Asks no web site: each question fails, and the displays show the items without icons. A Mac and Windows have their own https.
#[cfg(not(any(target_os = "macos", windows)))]
struct NoWeb;

#[cfg(not(any(target_os = "macos", windows)))]
impl Web for NoWeb {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("this version of LeafPeek cannot fetch icons yet".to_owned())
    }
}

/// Everything that a command needs, as it is on this computer.
pub fn around() -> Around {
    let begun = Instant::now();
    let clock: host::given::Clock = Arc::new(move || begun.elapsed().as_secs_f64());
    let home = std::env::home_dir().unwrap_or_else(|| PathBuf::from("."));
    let leafpeek = match std::env::var("LEAFPEEK_DATA") {
        Ok(named) if !named.is_empty() => from_home(&named, &home),
        _ => home.join("LeafPeekData"),
    };
    let out = print(|text| {
        let mut to = std::io::stdout().lock();
        to.write_all(text)?;
        to.flush()
    });
    let errors = print(|text| std::io::stderr().lock().write_all(text));
    let stamp = Arc::new(|| now().in_a_name());
    let platform = clock.clone();
    Around {
        out,
        errors,
        ends_unheard: &ENDS_UNHEARD,
        hear_breaks: |say| types::broke::hear(say),
        leafpeek,
        home,
        shelf: here::shelf(Shelf::plain(Arc::new(Disk), stamp)),
        clock,
        pause: Arc::new(wait),
        sleep: Arc::new(|seconds| std::thread::sleep(Duration::from_secs_f64(seconds.max(0.0)))),
        now: Arc::new(now),
        ahead: Arc::new(|time| zone::ahead(&TimeZone::system(), time)),
        input: Box::new(|| Box::new(BufReader::new(std::io::stdin()))),
        messages: Box::new(|| Box::new(std::io::stdout())),
        system: system::System::HERE,
        platform: Box::new(move || here::platform(platform.clone())),
        details: here::details(),
        processes: here::processes(),
        opener: here::opener(),
        ports: Arc::new(Own),
        #[cfg(target_os = "macos")]
        web: Arc::new(mac::web::SystemWeb::new()),
        #[cfg(windows)]
        web: Arc::new(leafpeek_windows::web::SystemWeb::new()),
        #[cfg(not(any(target_os = "macos", windows)))]
        web: Arc::new(NoWeb),
        program: std::env::current_exe().unwrap_or_else(|_| PathBuf::from("leafpeek")),
        environment: std::env::vars_os().collect(),
        stops: here::stops(),
        alone: alone(),
        asked: &ASKED,
    }
}

/// The system's own part, on a Mac and on Linux.
#[cfg(unix)]
mod here {
    use std::sync::Arc;

    use host::held::Shelf;
    use system::{Clock, Opener, Platform, Processes, StopRequests};

    #[cfg(target_os = "macos")]
    pub fn platform(clock: Clock) -> Result<Platform, String> {
        Ok(mac::platform(clock))
    }

    #[cfg(not(target_os = "macos"))]
    pub fn platform(_: Clock) -> Result<Platform, String> {
        Err("capturing the game window on Linux is not supported yet; only macOS and Windows are".to_owned())
    }

    pub fn stops() -> Arc<dyn StopRequests> {
        Arc::new(mac::posix::PosixStopRequests)
    }

    pub fn details() -> String {
        mac::posix::system_details()
    }

    pub fn processes() -> Arc<dyn Processes> {
        Arc::new(mac::posix::PosixProcesses)
    }

    pub fn opener() -> Option<Arc<dyn Opener>> {
        cfg!(target_os = "macos").then(|| Arc::new(mac::opener::MacOpener) as Arc<dyn Opener>)
    }

    pub fn shelf(shelf: Shelf) -> Shelf {
        Shelf { may_not_read: Arc::new(|path, _| mac::posix::may_not_read(path)), ..shelf }
    }
}

/// The system's own part, on Windows.
#[cfg(windows)]
mod here {
    use std::sync::Arc;

    use host::held::{Shelf, may_not_read};
    use leafpeek_windows::opener::WinOpener;
    use leafpeek_windows::processes::{WinProcesses, WinStopRequests};
    use system::{Clock, Opener, Platform, Processes, StopRequests};

    pub fn platform(clock: Clock) -> Result<Platform, String> {
        Ok(leafpeek_windows::platform(clock))
    }

    pub fn stops() -> Arc<dyn StopRequests> {
        Arc::new(WinStopRequests)
    }

    pub fn details() -> String {
        leafpeek_windows::details::system_details()
    }

    pub fn processes() -> Arc<dyn Processes> {
        Arc::new(WinProcesses)
    }

    pub fn opener() -> Option<Arc<dyn Opener>> {
        Some(Arc::new(WinOpener::default()))
    }

    pub fn shelf(shelf: Shelf) -> Shelf {
        Shelf { may_not_read: Arc::new(may_not_read), ..shelf }
    }
}

#[cfg(all(test, target_os = "macos"))]
#[allow(clippy::unwrap_used, clippy::expect_used)]
mod tests {
    use system::{OpenError, Place};

    use super::*;

    /// Nothing is started: the command is taken from it, and it hears that this failed. Windows opens a place by itself, without a command that a test could take.
    #[test]
    fn a_place_is_opened_with_the_mac_s_own_program() {
        let opener = around().opener.expect("a Mac can open places");
        for (place, words) in [(Place::Folder, vec!["open", "/a b"]), (Place::Edit, vec!["open", "-t", "/a b"]), (Place::Show, vec!["open", "-R", "/a b"])] {
            let mut asked = Vec::new();
            let done = opener.open(place, "/a b", &mut |command| {
                let name = command.program();
                asked.push(command);
                Err(OpenError::CouldNotStart { name, reason: "not in a test".to_owned() })
            });
            assert!(matches!(done, Err(OpenError::CouldNotStart { .. })));
            assert_eq!(asked, [system::CommandLine::words(words)]);
        }
    }

    /// A file that is there and closed to the player is not taken for one that another program holds, so nobody waits for it.
    #[test]
    fn a_file_that_the_player_may_not_read_is_told_at_once() {
        use std::os::unix::fs::PermissionsExt;

        let file = std::env::temp_dir().join(format!("leafpeek-closed-{}", std::process::id()));
        std::fs::write(&file, "a").unwrap();
        std::fs::set_permissions(&file, std::fs::Permissions::from_mode(0o000)).unwrap();
        let waits = std::cell::Cell::new(0);
        let found = around().shelf.read(&file, host::held::TRIES, &|_| waits.set(waits.get() + 1));
        std::fs::remove_file(&file).unwrap();
        assert!(matches!(found, Err(host::held::Problem::Other(_))) && waits.get() == 0, "{found:?} after {} waits", waits.get());
    }
}
