//! Keeps LeafPeek's own tests out of the player's files and away from web sites. Follows the guards in `tests/conftest.py`.
//!
//! Whoever writes a file or asks a site calls this first. In a test it refuses what lies in the player's home folder or in LeafPeek's data folder, but for the
//! system's temporary folder and the folder in which cargo builds, and every site that is not on this computer. In a program that is given out, which is built without
//! `debug_assertions`, it does nothing.
//!
//! **What counts as a test:** a program that cargo built as one, told by the folder it lies in (`target/debug/build/<package>/<number>/out`,
//! and with an older cargo `target/debug/deps`), and every program that has `VARIABLE` in its
//! environment, which `cargo dev test` sets and `leafpeek/tests/` hands to the programs it starts.
//!
//! **What this does not see:** files that a test or a program changes past `files::Disk`, the Market Analyzer's database and the module `desktop` of the program `leafpeek`, such as with
//! `std::fs` in the test itself, and tests built with `--release`. On a Mac `cargo dev test` lets macOS itself refuse those (`rust/dev/src/keeping_out.rs`).
//! Reading is never refused.

use std::ffi::OsString;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;

/// The folders that a test may not write in, as `std::env::split_paths` takes them apart. Whoever gives a test another home folder names the player's own here.
pub const VARIABLE: &str = "LEAFPEEK_TESTS_KEEP_OUT";

struct Kept {
    /// The player's folders.
    out_of: Vec<PathBuf>,
    /// What may be written all the same, though it lies in one of them.
    but_for: Vec<PathBuf>,
}

/// The home folder, and LeafPeek's data folder where it lies elsewhere. Follows no `~`, since the environment's `LEAFPEEK_DATA` with one lies in the home folder.
pub fn players_folders() -> Vec<PathBuf> {
    let data = std::env::var_os("LEAFPEEK_DATA").filter(|data| !data.is_empty()).map(PathBuf::from).filter(|data| data.is_absolute());
    std::env::home_dir().into_iter().chain(data).map(|folder| resolved(&folder)).collect()
}

/// What a test may write in: the system's temporary folder, and cargo's.
pub fn free_folders() -> Vec<PathBuf> {
    let built = Path::new(env!("CARGO_MANIFEST_DIR")).join("../target");
    [std::env::temp_dir(), built].iter().map(|folder| resolved(folder)).collect()
}

/// None in a program that is no test.
fn kept() -> Option<&'static Kept> {
    static KEPT: OnceLock<Option<Kept>> = OnceLock::new();
    if !cfg!(debug_assertions) || cfg!(target_arch = "wasm32") {
        return None;
    }
    KEPT.get_or_init(|| {
        let named = std::env::var_os(VARIABLE).filter(|named| !named.is_empty());
        if named.is_none() && !built_as_a_test(std::env::current_exe().ok().as_deref()) {
            return None;
        }
        let out_of = named.map_or_else(players_folders, |named| std::env::split_paths(&named).map(|folder| resolved(&folder)).collect());
        Some(Kept { out_of, but_for: free_folders() })
    })
    .as_ref()
}

/// What a test has to give to a LeafPeek that it starts, in its environment. The program itself is no test, and would take itself for the player's.
pub fn for_a_program() -> Option<(&'static str, OsString)> {
    Some((VARIABLE, std::env::join_paths(&kept()?.out_of).ok()?))
}

fn built_as_a_test(program: Option<&Path>) -> bool {
    let Some(folder) = program.and_then(Path::parent) else { return false };
    let named = |folder: &Path, name: &str| folder.file_name().is_some_and(|own| own == name);
    named(folder, "deps") || (named(folder, "out") && folder.ancestors().nth(3).is_some_and(|build| named(build, "build")))
}

/// With every link followed, as far as there is something.
fn resolved(path: &Path) -> PathBuf {
    let whole = std::path::absolute(path).unwrap_or_else(|_| path.to_path_buf());
    let there = whole.ancestors().find_map(|folder| Some((folder.canonicalize().ok()?, whole.strip_prefix(folder).ok()?)));
    match there {
        Some((folder, rest)) if rest.as_os_str().is_empty() => folder,
        Some((folder, rest)) => folder.join(rest),
        None => whole,
    }
}

impl Kept {
    fn refuses(&self, path: &Path) -> bool {
        let below = |folders: &[PathBuf]| folders.iter().any(|folder| path.starts_with(folder));
        below(&self.out_of) && !below(&self.but_for)
    }
}

fn refused(path: &Path, real: &Path) -> io::Result<()> {
    if kept().is_some_and(|kept| kept.refuses(real)) {
        let why = format!("a test may not write {}, which is the player's: give it a folder below the system's temporary one", path.display());
        return Err(io::Error::new(io::ErrorKind::PermissionDenied, why));
    }
    Ok(())
}

/// To be asked before a file or folder is made or written. A link is followed, as writing follows it.
pub fn write(path: &Path) -> io::Result<()> {
    if kept().is_none() { Ok(()) } else { refused(path, &resolved(path)) }
}

/// To be asked before something is deleted or gets another name. A link is that thing itself.
pub fn change(path: &Path) -> io::Result<()> {
    if kept().is_none() {
        return Ok(());
    }
    let real = match (path.parent(), path.file_name()) {
        (Some(folder), Some(name)) => resolved(if folder.as_os_str().is_empty() { Path::new(".") } else { folder }).join(name),
        _ => resolved(path),
    };
    refused(path, &real)
}

/// To be asked before a web site is.
pub fn ask(address: &str) -> Result<(), String> {
    if kept().is_some() && !on_this_computer(address) {
        return Err(format!("a test may not ask {address}, which is another computer"));
    }
    Ok(())
}

/// Whether an address such as `https://127.0.0.1:8000/a.png` names this computer. A name that ends in `.invalid` is no computer at all, by the rules of the internet.
fn on_this_computer(address: &str) -> bool {
    let after = address.split_once("://").map_or(address, |(_, after)| after);
    let host = after.split(['/', '?', '#']).next().unwrap_or_default().rsplit('@').next().unwrap_or_default();
    let host = host.split(':').next().unwrap_or_default();
    ["127.0.0.1", "localhost"].contains(&host) || host.ends_with(".invalid")
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    /// `cargo dev test` gives this program another home folder, which is no player's.
    fn player_s_home() -> PathBuf {
        kept().and_then(|kept| kept.out_of.first()).unwrap().clone()
    }

    /// Should cargo one day put its test programs elsewhere, this is what notices. Nothing can be made there: the folder above does not exist.
    #[test]
    fn a_test_is_kept_out_of_the_home_folder() {
        let home = player_s_home();
        for path in [home.join("leafpeek-no-such-folder/a.txt"), home.join("LeafPeekData/settings/leafpeek.yaml"), home.clone()] {
            assert_eq!(write(&path).unwrap_err().kind(), io::ErrorKind::PermissionDenied, "{}", path.display());
        }
        assert_eq!(change(&home.join("LeafPeekData")).unwrap_err().kind(), io::ErrorKind::PermissionDenied);
        assert!(for_a_program().is_some());
    }

    #[test]
    fn the_temporary_folder_is_free_though_windows_has_it_in_the_home_folder() {
        for folder in [std::env::temp_dir(), std::env::temp_dir().join("leafpeek-none/below"), Path::new(env!("CARGO_MANIFEST_DIR")).join("../target/a")] {
            assert!(write(&folder.join("a")).is_ok() && change(&folder.join("a")).is_ok(), "{}", folder.display());
        }
    }

    #[test]
    fn a_way_back_out_of_a_free_folder_is_followed() {
        let kept = Kept { out_of: vec!["/home/a".into()], but_for: vec!["/home/a/tmp".into()] };
        let refuses = |path: &str| kept.refuses(Path::new(path));
        assert!(refuses("/home/a/b") && refuses("/home/a") && refuses("/home/a/tmpfile"));
        assert!(!refuses("/home/a/tmp/b") && !refuses("/home/ab") && !refuses("/elsewhere"));
    }

    #[cfg(unix)]
    #[test]
    fn a_link_into_the_home_folder_is_followed_for_writing_and_may_be_deleted() {
        let folder = std::env::temp_dir().join(format!("leafpeek-keep-out-{}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        std::os::unix::fs::symlink(player_s_home(), folder.join("link")).unwrap();
        let (through, itself, below) = (write(&folder.join("link/leafpeek-no-such-folder/a")), change(&folder.join("link")), change(&folder.join("link/a")));
        std::fs::remove_dir_all(&folder).unwrap();
        assert!(through.is_err() && itself.is_ok() && below.is_err());
    }

    #[test]
    fn a_test_asks_this_computer_alone() {
        assert!(ask("https://osmsdataexplorer.com/a.png").is_err());
        for (address, here) in [
            ("http://127.0.0.1:80/a", true),
            ("https://localhost/", true),
            ("https://site.invalid/a.png", true),
            ("https://127.0.0.1.example/", false),
            ("https://127.0.0.1@example.org/", false),
            ("https://example.org/?127.0.0.1", false),
        ] {
            assert_eq!(on_this_computer(address), here, "{address}");
        }
    }

    #[test]
    fn a_program_that_is_given_out_is_no_test() {
        assert!(!built_as_a_test(Some(Path::new("/a/target/debug/leafpeek"))) && !built_as_a_test(None));
        assert!(!built_as_a_test(Some(Path::new("/a/out/leafpeek"))));
        for test in ["/a/target/debug/deps/files-0123", "/a/target/debug/build/leafpeek-files/0123/out/files-0123"] {
            assert!(built_as_a_test(Some(Path::new(test))), "{test}");
        }
    }
}
