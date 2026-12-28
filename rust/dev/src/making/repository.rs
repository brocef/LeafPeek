//! The copy of LeafPeek's repository that these commands work in.

use std::path::{Path, PathBuf};

use commands::arguments::Given;
use files::{Disk, Files};

pub struct Repository(PathBuf);

impl Repository {
    /// The one that `--copy` names, or the one that this program was built from. The error: the working folder is in another copy, whose files somebody means
    /// then. What is written there has to be made by that copy's own code. Follows `leafpeek/own_tree.py`.
    pub fn new(given: &Given) -> Result<Self, String> {
        if let Some(copy) = given.text("copy") {
            return Ok(Self(copy.into()));
        }
        Self::own()
    }

    /// The one that this program was built from, with the same refusal.
    pub fn own() -> Result<Self, String> {
        let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        // `resolved` leaves out the `\\?\` that Windows writes before a resolved path: cargo names its files without it, and `/` divides nothing behind it.
        let top = top.canonicalize().map(|top| Disk.resolved(&top)).map_err(|error| format!("nothing was changed: {}: {error}", top.display()))?;
        let here = std::env::current_dir().and_then(|here| here.canonicalize()).map(|here| Disk.resolved(&here));
        let here = here.map_err(|_| "nothing was changed: the working folder no longer exists. Go to a folder that does, and run this again.")?;
        match here.ancestors().find(|folder| folder.join("rust/dev/Cargo.toml").is_file()) {
            Some(other) if other != top => Err(format!(
                "nothing was changed: this program was built in {}, but the working folder is in the LeafPeek copy {}. To run that copy's own code, begin the \
                 command with\n  cargo run --manifest-path {}/rust/Cargo.toml -p leafpeek-dev --",
                top.display(),
                other.display(),
                other.display()
            )),
            _ => Ok(Self(top)),
        }
    }

    /// Its top folder.
    pub fn top(&self) -> &Path {
        &self.0
    }

    /// The tables of the game's items and maps.
    pub fn tables(&self) -> PathBuf {
        self.0.join("leafpeek/tables")
    }

    /// The letters and the small pictures of the game's interface.
    pub fn templates(&self) -> PathBuf {
        self.0.join("leafpeek/builtin/templates")
    }

    /// The pictures of lines whose texts were typed.
    pub fn fixtures(&self) -> PathBuf {
        self.0.join("tests/fixtures")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn its_folder_is_named_as_cargo_names_it() {
        let own = Repository::own().unwrap_or_else(|refusal| panic!("{refusal}"));
        assert!(!own.top().to_string_lossy().starts_with(r"\\?\"), "{}", own.top().display());
        assert!(own.top().join("rust/dev/Cargo.toml").is_file());
    }
}
