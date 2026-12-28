//! Settings files that another program really has open (Windows). What the player chose is then not known: nothing may be moved or written, and no default may
//! be taken for the player's choice, or their records go to another folder. `leafpeek-dev functions` makes its refusals itself; these come from Windows.
#![cfg(windows)]

use std::fs::{self, OpenOptions};
use std::io;
use std::os::windows::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::Disk;
use leafpeek_host::held::{Problem, Shelf, TRIES, may_not_read};
use leafpeek_host::settings::{File, Value, core_declarations, read_values};

type Tried = Result<(), Box<dyn std::error::Error>>;

const CHOSEN: &str = "data_folder: 'D:/MyRecords'  # mine\nfont_set: windows\n";

/// The ways to hold a file so that nobody can read it.
#[derive(Debug, Clone, Copy)]
enum How {
    Alone,
    /// The worst one: it cannot be read, but it can be moved and replaced.
    MayBeDeleted,
    Locked,
}

const WAYS: [How; 3] = [How::Alone, How::MayBeDeleted, How::Locked];

fn hold(path: &Path, how: How) -> io::Result<fs::File> {
    let share = match how {
        How::Alone => 0,
        How::MayBeDeleted => 4,
        How::Locked => 7,
    };
    let file = OpenOptions::new().read(true).write(true).share_mode(share).open(path)?;
    if matches!(how, How::Locked) {
        file.lock()?;
    }
    Ok(file)
}

fn shelf() -> Shelf {
    Shelf { files: Arc::new(Disk), may_not_read: Arc::new(may_not_read), stamp: Arc::new(|| "20261227-174500".to_string()) }
}

struct Place(PathBuf);

impl Place {
    fn new(name: &str, how: How) -> io::Result<Self> {
        let folder = std::env::temp_dir().join(format!("leafpeek-settings-{}-{name}-{how:?}", std::process::id()));
        fs::create_dir_all(&folder)?;
        let place = Self(folder);
        fs::write(place.file(), CHOSEN)?;
        Ok(place)
    }

    fn file(&self) -> PathBuf {
        self.0.join("core.yaml")
    }

    /// The names in the folder: a copy or a file left behind shows here.
    fn names(&self) -> io::Result<Vec<String>> {
        let mut names = fs::read_dir(&self.0)?.map(|one| Ok(one?.file_name().to_string_lossy().into_owned())).collect::<io::Result<Vec<_>>>()?;
        names.sort();
        Ok(names)
    }
}

impl Drop for Place {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn core(path: &Path) -> File {
    File::new(path, "settings/core.yaml", "LeafPeek", core_declarations().0, shelf(), Arc::new(|_| ()), false)
}

fn text(text: &str) -> Value {
    Value::Text(text.to_string())
}

/// Tries a case with each way of holding, and tells all that fail.
fn each(name: &str, case: impl Fn(&Place, How) -> Tried) -> Tried {
    let mut failed = Vec::new();
    for how in WAYS {
        if let Err(why) = case(&Place::new(name, how)?, how) {
            failed.push(format!("{how:?}: {why}"));
        }
    }
    if failed.is_empty() { Ok(()) } else { Err(failed.join("; ").into()) }
}

fn sure(is: bool, what: &str) -> Tried {
    if is { Ok(()) } else { Err(what.into()) }
}

/// Nothing was written or moved.
fn untouched(place: &Place) -> Tried {
    let names = place.names()?;
    sure(names == ["core.yaml"], &format!("the folder holds {names:?}"))?;
    sure(fs::read_to_string(place.file())? == CHOSEN, "the player's file was changed")
}

#[test]
fn a_held_file_is_tried_again_and_then_said_to_be_held() -> Tried {
    each("tries", |place, how| {
        let held = hold(&place.file(), how)?;
        let pauses = Mutex::new(0);
        let found = shelf().read(&place.file(), TRIES, &|_| *pauses.lock().unwrap_or_else(PoisonError::into_inner) += 1);
        drop(held);
        sure(matches!(found, Err(Problem::StillHeld(..))), &format!("{found:?}"))?;
        let pauses = *pauses.lock().unwrap_or_else(PoisonError::into_inner);
        sure(pauses == TRIES - 1, &format!("{pauses} pauses"))
    })
}

#[test]
fn a_file_given_back_between_two_tries_is_read() -> Tried {
    each("given-back", |place, how| {
        let held = Mutex::new(Some(hold(&place.file(), how)?));
        let found = shelf().read(&place.file(), TRIES, &|_| drop(held.lock().unwrap_or_else(PoisonError::into_inner).take()));
        sure(matches!(&found, Ok(data) if data == CHOSEN.as_bytes()), &format!("{found:?}"))
    })
}

#[test]
fn where_the_records_are_kept_is_not_guessed() -> Tried {
    each("values", |place, how| {
        let held = hold(&place.file(), how)?;
        let found = read_values(&place.file(), &shelf(), &(Arc::new(|_| ()) as _));
        drop(held);
        sure(matches!(found, Err(Problem::StillHeld(..))), &format!("{found:?}"))
    })
}

#[test]
fn held_at_the_start_the_file_stays_and_counts_once_it_is_free() -> Tried {
    each("start", |place, how| {
        let held = hold(&place.file(), how)?;
        let mut file = core(&place.file());
        let told = file.open(TRIES, None);
        let back = file.held_back();
        let (_, said) = file.set("font_set", text("crossover"));
        let waits = file.waits();
        drop(held);
        untouched(place)?;
        sure(back, &format!("not known to be held; told: {told:?}"))?;
        sure(waits && said.iter().any(|one| one.contains("not saved yet")), &format!("the change does not wait; told: {said:?}"))?;
        // Taken in at the second look, with the change on top
        file.check(10.0);
        file.check(20.0);
        sure(!file.waits() && file.unsaved().is_empty(), "still not saved")?;
        sure(file.value("data_folder") == Some(&text("D:/MyRecords")), &format!("data_folder is {:?}", file.value("data_folder")))?;
        let now = fs::read_to_string(place.file())?;
        sure(now.contains("D:/MyRecords") && now.contains("font_set: crossover"), &now)?;
        sure(place.names()? == ["core.yaml"], "something was left behind")
    })
}

#[test]
fn held_while_leafpeek_runs_a_change_waits_and_is_written_at_the_end() -> Tried {
    each("running", |place, how| {
        let mut file = core(&place.file());
        file.open(TRIES, None);
        let before = fs::read(place.file())?;
        let held = hold(&place.file(), how)?;
        file.set("font_set", text("crossover"));
        let (waits, told) = (file.waits(), file.finish(None, None));
        drop(held);
        sure(fs::read(place.file())? == before && place.names()? == ["core.yaml"], "the held file was changed, or something lies beside it")?;
        sure(waits && told.iter().any(|one| one.contains("not saved: font_set")), &format!("the player is not told that it is not saved: {told:?}"))?;
        let told = file.finish(None, None);
        sure(told.is_empty(), &format!("{told:?}"))?;
        let now = fs::read_to_string(place.file())?;
        sure(now.contains("D:/MyRecords") && now.contains("font_set: crossover"), &now)
    })
}

/// Closed to everybody by its own list of rights. Windows then answers with the same number as for a file that is just being deleted, so it counts on the last try alone.
#[test]
fn a_file_that_the_player_may_not_read_is_told_after_the_last_try() -> Tried {
    let place = Place::new("denied", How::Alone)?;
    let rights = |words: &[&str]| std::process::Command::new("icacls.exe").arg(place.file()).args(words).output().map(|done| done.status.success());
    sure(!may_not_read(&place.file(), true), "a file that can be read counts as closed")?;
    sure(rights(&["/deny", "*S-1-1-0:(R)"])?, "icacls did not close the file")?; // S-1-1-0: everybody, in each language of Windows
    let answers = [false, true].map(|last| may_not_read(&place.file(), last));
    let pauses = Mutex::new(0);
    let found = shelf().read(&place.file(), TRIES, &|_| *pauses.lock().unwrap_or_else(PoisonError::into_inner) += 1);
    sure(rights(&["/remove:d", "*S-1-1-0"])?, "icacls did not open the file again")?;
    sure(answers == [false, true], &format!("{answers:?}"))?;
    let pauses = *pauses.lock().unwrap_or_else(PoisonError::into_inner);
    sure(matches!(found, Err(Problem::Other(_))) && pauses == TRIES - 1, &format!("{found:?} after {pauses} pauses"))
}

#[test]
fn a_file_that_is_held_is_none_that_the_player_may_not_read() -> Tried {
    each("held-not-denied", |place, how| {
        let held = hold(&place.file(), how)?;
        let answers = [false, true].map(|last| may_not_read(&place.file(), last));
        drop(held);
        sure(answers == [false, false], &format!("{answers:?}"))
    })
}
