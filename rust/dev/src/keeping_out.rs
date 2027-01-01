//! Where `cargo dev test` lets the test programs and the comparisons run: with a home folder and a data folder of their own, and on a Mac within limits that macOS itself
//! keeps. It takes the place of the guards in `tests/conftest.py`.
//!
//! **Each program has a temporary folder of its own,** new and empty. Many tests name their folder by the number of their program, which Windows gives to another program soon after: so what a stopped run
//! had left could lie in a test's way. All of it lies in one folder for the run, which goes at its end. A test run by `cargo test` alone has the system's temporary folder, as any program.
//!
//! **What is refused on a Mac,** whichever way it is tried, and also to programs that a test starts: writing, renaming and deleting in the player's home folder and in
//! LeafPeek's data folder, but for the temporary folder and cargo's own, and every connection to another computer.
//!
//! **On Windows and Linux** there are no such limits. There the test programs find the folder made here where they ask for the home folder, `system::keep_out` refuses
//! what LeafPeek's own code would write in the player's, and a test that writes into the home folder made here makes the run fail afterwards. So does one that changed
//! something in LeafPeek's real data folder: `cargo dev test` lists it before and after (`players_files`).
//!
//! **What is still not covered on Windows and Linux:** a test that writes with `std::fs` elsewhere in the real home folder, by a path that it did not ask for as the
//! home folder; a change in the data folder while a LeafPeek runs, which is told and is no failure; nothing is prevented, only noticed afterwards; connections to other
//! computers that do not go through LeafPeek's own code; and `cargo dev faults`, which does not list the player's files.

use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::Duration;

use system::keep_out;

/// macOS' program that starts another within limits.
const SANDBOX: &str = "/usr/bin/sandbox-exec";

pub struct KeepingOut {
    /// The folder of the run, which goes with this: in it are the home folder of the tests and a temporary folder for each program.
    all: PathBuf,
    home: PathBuf,
    programs: AtomicU32,
    /// The player's folders.
    out_of: Vec<PathBuf>,
    /// macOS' limits as it reads them. None on another system.
    limits: Option<String>,
    /// Cargo's and rustup's own folders, for the examples in the documentation, which cargo runs itself.
    cargo: Vec<(&'static str, PathBuf)>,
}

impl KeepingOut {
    /// The error: a folder that cannot be made, or a Mac that does not keep the limits, since tests that nobody guards would look like guarded ones.
    pub fn new() -> Result<Self, String> {
        let made = Self::untried()?;
        if made.limits.is_some() {
            made.is_kept()?;
        }
        Ok(made)
    }

    fn untried() -> Result<Self, String> {
        let all = new_folder(&std::env::temp_dir())?;
        let home = all.join("home");
        std::fs::create_dir(&home).map_err(|error| format!("{}: {error}", home.display()))?;
        let own_home = std::env::home_dir().ok_or("the home folder is not known")?;
        let of = |name: &'static str, folder: &str| (name, std::env::var_os(name).map_or_else(|| own_home.join(folder), PathBuf::from));
        let cargo = vec![of("CARGO_HOME", ".cargo"), of("RUSTUP_HOME", ".rustup")];
        let out_of = keep_out::players_folders();
        let limits = cfg!(target_os = "macos").then(|| limits(&out_of, &keep_out::free_folders()));
        Ok(Self { all, home, programs: AtomicU32::new(0), out_of, limits, cargo })
    }

    /// The command as it runs within the limits. `by_cargo`: cargo runs, and has to write in its own folder.
    pub fn around(&self, command: &Command, by_cargo: bool) -> Command {
        let mut limited = match &self.limits {
            Some(limits) => {
                let own = self.cargo.iter().filter(|_| by_cargo).map(|(_, folder)| allowed(folder)).collect::<String>();
                let mut limited = Command::new(SANDBOX);
                limited.arg("-p").arg(format!("{limits}{own}")).arg(command.get_program());
                limited
            }
            None => Command::new(command.get_program()),
        };
        limited.args(command.get_args());
        if let Some(folder) = command.get_current_dir() {
            limited.current_dir(folder);
        }
        let folders = [("HOME", self.home.clone()), ("USERPROFILE", self.home.clone()), ("LEAFPEEK_DATA", self.home.join("LeafPeekData"))];
        if cfg!(windows) {
            // Where programs keep their own things there
            limited.envs([("APPDATA", self.home.join("AppData/Roaming")), ("LOCALAPPDATA", self.home.join("AppData/Local"))]);
        }
        limited.envs(folders).env(keep_out::VARIABLE, std::env::join_paths(&self.out_of).unwrap_or_else(|_| OsString::from("/")));
        let temporary = self.all.join(self.programs.fetch_add(1, Ordering::Relaxed).to_string());
        let _ = std::fs::create_dir(&temporary); // where it cannot be made, the first test that writes there says so
        limited.envs(["TMPDIR", "TMP", "TEMP"].map(|name| (name, &temporary)));
        if by_cargo {
            limited.envs(self.cargo.iter().map(|(name, folder)| (name, folder)));
        }
        for (name, value) in command.get_envs() {
            match value {
                Some(value) => limited.env(name, value),
                None => limited.env_remove(name),
            };
        }
        limited
    }

    /// Tries on two folders made here whether macOS keeps such limits: nothing can be made in the one that they name, and in the other it can.
    fn is_kept(&self) -> Result<(), String> {
        let (closed, open) = (self.home.join("closed"), self.home.join("open"));
        for folder in [&closed, &open] {
            std::fs::create_dir_all(folder).map_err(|error| format!("{}: {error}", folder.display()))?;
        }
        let limits = limits(&[closed.canonicalize().map_err(|error| error.to_string())?], &[]);
        let made = |folder: &Path| Command::new(SANDBOX).args(["-p", &limits, "/usr/bin/touch"]).arg(folder.join("a")).output().is_ok_and(|done| done.status.success());
        let kept = (made(&closed), made(&open)) == (false, true) && !closed.join("a").exists();
        for folder in [&closed, &open] {
            let _ = std::fs::remove_dir_all(folder);
        }
        if kept { Ok(()) } else { Err(format!("{SANDBOX} does not work here, so nothing would keep the tests out of the player's files")) }
    }

    /// Whether the system itself refuses what a test may not do. Where it does not, somebody has to look afterwards.
    pub fn by_the_system(&self) -> bool {
        self.limits.is_some()
    }

    /// The files that somebody wrote into the home folder made here, or into its data folder: who does that would write into the player's.
    pub fn written(&self) -> Vec<PathBuf> {
        let mut found = Vec::new();
        below(&self.home, &mut found);
        found.iter().map(|path| path.strip_prefix(&self.home).unwrap_or(path).to_owned()).collect()
    }
}

impl Drop for KeepingOut {
    fn drop(&mut self) {
        if let Err(why) = removed(&self.all) {
            eprintln!("The folder of this run stays, which fails no test. Is a program that a test started still running? {why}");
        }
    }
}

/// A new folder in this one. One of its name can be there already, from a run that was stopped: then the next name is taken.
fn new_folder(within: &Path) -> Result<PathBuf, String> {
    static NUMBER: AtomicU32 = AtomicU32::new(0);
    loop {
        let folder = within.join(format!("leafpeek-tests-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
        match std::fs::create_dir(&folder) {
            Ok(()) => return Ok(folder),
            Err(error) if error.kind() == std::io::ErrorKind::AlreadyExists => {}
            Err(error) => return Err(format!("{}: {error}", folder.display())),
        }
    }
}

/// Removes the folder. Windows refuses it for as long as a program has a file in it open, and one that was just ended can need a moment.
fn removed(folder: &Path) -> Result<(), String> {
    for _ in 0..20 {
        if std::fs::remove_dir_all(folder).is_ok() {
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    std::fs::remove_dir_all(folder).map_err(|error| format!("{}: {error}", folder.display()))
}

/// The limits in the words of `sandbox-exec`, of which the last that fits counts. Names of computers are asked for through mDNSResponder,
/// and that rule has to stand before the one that lets this computer in: macOS takes it for every connection.
fn limits(out_of: &[PathBuf], but_for: &[PathBuf]) -> String {
    let refused: String = out_of.iter().map(|folder| format!("(deny file-write* (subpath {}))", quoted(folder))).collect();
    let free: String = but_for.iter().map(|folder| allowed(folder)).collect();
    let network =
        r#"(deny network-outbound (remote ip "*:*"))(deny network-outbound (literal "/private/var/run/mDNSResponder"))(allow network-outbound (remote ip "localhost:*"))"#;
    format!("(version 1)(allow default){refused}{free}{network}")
}

fn allowed(folder: &Path) -> String {
    format!("(allow file-write* (subpath {}))", quoted(folder))
}

fn quoted(folder: &Path) -> String {
    format!("\"{}\"", folder.display().to_string().replace('\\', "\\\\").replace('"', "\\\""))
}

fn below(folder: &Path, found: &mut Vec<PathBuf>) {
    for path in std::fs::read_dir(folder).into_iter().flatten().flatten().map(|entry| entry.path()) {
        if path.is_dir() && !path.is_symlink() { below(&path, found) } else { found.push(path) }
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    #[cfg(target_os = "macos")]
    fn succeeds(kept: &KeepingOut, words: &[&str]) -> bool {
        let mut command = Command::new(words.first().unwrap());
        command.args(words.get(1..).unwrap());
        kept.around(&command, false).output().unwrap().status.success()
    }

    /// Within `cargo dev test` this is limited itself, and cannot limit another program once more. So it tries its own limits: giving the player's home folder the
    /// rights that it has, which changes nothing, and asking a computer that is none.
    #[cfg(target_os = "macos")]
    fn is_limited_itself() {
        use std::io::ErrorKind::PermissionDenied;

        let home = keep_out::for_a_program().and_then(|(_, folders)| std::env::split_paths(&folders).next()).unwrap();
        let rights = std::fs::metadata(&home).unwrap().permissions();
        assert_eq!(std::fs::set_permissions(&home, rights).unwrap_err().kind(), PermissionDenied);
        assert_eq!(std::net::TcpStream::connect(("192.0.2.1", 80)).unwrap_err().kind(), PermissionDenied);
    }

    /// Tried on a folder made here, which stands for the player's.
    #[cfg(target_os = "macos")]
    #[test]
    fn macos_refuses_what_a_test_may_not_do() {
        if std::env::var_os(keep_out::VARIABLE).is_some() {
            return is_limited_itself();
        }
        let kept = KeepingOut::new().unwrap();
        let folder = std::env::temp_dir().canonicalize().unwrap().join(format!("leafpeek-kept-{}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        let all = new_folder(&std::env::temp_dir()).unwrap();
        let limited = KeepingOut {
            limits: Some(limits(std::slice::from_ref(&folder), &[])),
            home: all.join("home"),
            all,
            programs: AtomicU32::new(0),
            out_of: Vec::new(),
            cargo: Vec::new(),
        };
        let file = folder.join("a").display().to_string();
        assert!(!succeeds(&limited, &["/usr/bin/touch", &file]) && !succeeds(&limited, &["/bin/sh", "-c", &format!("echo a > '{file}'")]));
        assert!(succeeds(&kept, &["/usr/bin/touch", &file]) && !succeeds(&limited, &["/bin/rm", &file]) && succeeds(&kept, &["/bin/rm", &file]));
        std::fs::remove_dir_all(&folder).unwrap();
        // Another computer; and one that answers here
        let here = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        let port = here.local_addr().unwrap().port().to_string();
        assert!(succeeds(&kept, &["/usr/bin/nc", "-z", "127.0.0.1", &port]));
        let mut away = Command::new("/usr/bin/nc");
        away.args(["-z", "-v", "-w", "2", "192.0.2.1", "80"]); // an address that belongs to nobody, by the rules of the internet
        let said = String::from_utf8_lossy(&kept.around(&away, false).output().unwrap().stderr).into_owned();
        assert!(said.contains("Operation not permitted"), "{said}");
    }

    #[test]
    fn a_test_finds_a_home_folder_of_its_own_and_what_it_writes_there_is_told() {
        let kept = KeepingOut::untried().unwrap();
        let home = kept.home.clone();
        let command = kept.around(Command::new("a").env("OWN", "1"), true);
        let given = |name: &str| command.get_envs().find(|(one, _)| *one == name).and_then(|(_, value)| value).map(PathBuf::from);
        assert_eq!((given("HOME"), given("LEAFPEEK_DATA")), (Some(home.clone()), Some(home.join("LeafPeekData"))));
        let [roaming, local] = ["Roaming", "Local"].map(|name| cfg!(windows).then(|| home.join("AppData").join(name)));
        assert_eq!((given("APPDATA"), given("LOCALAPPDATA")), (roaming, local));
        assert_eq!((given("OWN"), given("CARGO_HOME").is_some()), (Some("1".into()), true));
        assert_eq!(kept.written(), Vec::<PathBuf>::new());
        std::fs::create_dir_all(home.join("LeafPeekData")).unwrap();
        std::fs::write(home.join("LeafPeekData/a"), b"").unwrap();
        assert_eq!(kept.written(), [Path::new("LeafPeekData").join("a")]);
        let all = kept.all.clone();
        drop(kept);
        assert!(!home.exists() && !all.exists());
    }

    #[test]
    fn each_program_has_a_new_empty_temporary_folder_of_its_own() {
        let kept = KeepingOut::untried().unwrap();
        let folders = || {
            let command = kept.around(&Command::new("a"), false);
            let given = |name: &str| command.get_envs().find(|(one, _)| *one == name).and_then(|(_, value)| value).map(PathBuf::from).unwrap();
            ["TMPDIR", "TMP", "TEMP"].map(given)
        };
        let (one, other) = (folders(), folders());
        for [folder, second, third] in [&one, &other] {
            assert!(folder == second && folder == third && folder.starts_with(&kept.all) && !folder.starts_with(&kept.home));
            assert_eq!(std::fs::read_dir(folder).unwrap().count(), 0);
        }
        assert_ne!(one, other);
        std::fs::write(one[0].join("left.txt"), b"").unwrap();
        assert_eq!(kept.written(), Vec::<PathBuf>::new()); // only the home folder is the player's outside
        let all = kept.all.clone();
        drop(kept);
        assert!(!all.exists());
    }

    #[test]
    fn a_folder_that_a_stopped_run_left_is_passed_over() {
        let within = new_folder(&std::env::temp_dir()).unwrap();
        let first = new_folder(&within).unwrap();
        let number: u32 = first.file_name().unwrap().to_str().unwrap().rsplit('-').next().unwrap().parse().unwrap();
        // Other tests take numbers too, so many names lie in the way
        let left = (number + 1..number + 50).map(|number| within.join(format!("leafpeek-tests-{}-{number}", std::process::id())));
        left.for_each(|folder| std::fs::create_dir_all(folder.join("plugin-data")).unwrap());
        assert_eq!(std::fs::read_dir(new_folder(&within).unwrap()).unwrap().count(), 0);
        removed(&within).unwrap();
    }

    /// So it is when a program that a test started is still there.
    #[cfg(windows)]
    #[test]
    fn a_folder_that_cannot_be_removed_is_told() {
        use std::os::windows::fs::OpenOptionsExt;

        let folder = new_folder(&std::env::temp_dir()).unwrap();
        let file = std::fs::OpenOptions::new().write(true).create_new(true).share_mode(0).open(folder.join("held.txt")).unwrap();
        assert!(removed(&folder).unwrap_err().starts_with(&folder.display().to_string()));
        drop(file);
        removed(&folder).unwrap();
    }

    #[test]
    fn a_folder_with_quotes_stays_one_folder() {
        assert_eq!(quoted(Path::new(r#"/a "b"\c"#)), r#""/a \"b\"\\c""#);
    }
}
