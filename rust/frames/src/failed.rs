//! Removing a recording or a capture that could not be written to its end, and what such a removal left behind when it broke off itself.

use std::io::ErrorKind;
use std::path::{Path, PathBuf};

use engine::Log;
use files::{Files, Kind};

use crate::Problem;
use crate::recording::{ENTRIES_FILE, FRAMES_FOLDER};

/// How the name ends that a folder has while it is deleted. In front stands a point, so that no list shows it. `keeping` has the same for captures.
const DELETING: &str = ".deleting";

fn name_of(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// Whether nobody has added anything to the recording, such as what it shows (`leafpeek recording describe`).
fn only_ours(files: &dyn Files, path: &Path) -> bool {
    files.list(path).is_ok_and(|all| all.iter().all(|one| [ENTRIES_FILE, FRAMES_FOLDER].iter().any(|own| one.ends_with(own))))
}

/// Removes a recording that could not be written to its end. It stays when it holds pictures, since they cannot be taken again, unless the disk is full; and
/// always when somebody has added something to it. What an earlier removal left behind goes first.
pub(crate) fn clear(files: &dyn Files, log: &Log, path: &Path, saved: usize, why: &Problem) {
    if let Some(folder) = path.parent() {
        remove_leftovers(files, log, folder);
    }
    if saved > 0 && !why.is_full() {
        return;
    }
    let aside = path.with_file_name(format!(".{}{DELETING}", name_of(path)));
    // Under another name first, so that nobody can add something between the look and the deletion
    if !only_ours(files, path) || files.replace(path, &aside).is_err() {
        return;
    }
    // Tells `remove_leftovers` of another LeafPeek that somebody is at work here. Without it, on a disk that knows no locks, nobody removes a leftover
    let held = files.hold(&aside.join(ENTRIES_FILE), false).ok();
    if !only_ours(files, &aside) {
        drop(held); // Windows gives no other name to a folder with an open file in it
        _ = files.replace(&aside, path);
    } else if files.remove_all(&aside).is_err() {
        drop(held); // and some disks of Windows keep the folder of an open file
        _ = files.remove_all(&aside);
    }
}

/// The name of the moment's recording that has this name while it is deleted: `auto-`, what it was, the day and the time, and perhaps a number.
fn moment(name: &str) -> Option<&str> {
    let name = name.strip_prefix('.')?.strip_suffix(DELETING)?;
    let parts: Vec<&str> = name.strip_prefix("auto-")?.split('-').collect();
    let is_number = |text: &str, count: usize| text.len() == count && text.bytes().all(|digit| digit.is_ascii_digit());
    let is_stamp = |day: &str, time: &str| is_number(day, 8) && is_number(time, 6);
    let ours = match parts.as_slice() {
        [_, .., day, time] if is_stamp(day, time) => true,
        [_, .., day, time, number] => is_stamp(day, time) && !number.is_empty() && is_number(number, number.len()),
        _ => false,
    };
    ours.then_some(name)
}

/// Whether the folder holds nothing but what a recording's writer puts there, or a part of it.
fn is_a_part_of_ours(files: &dyn Files, path: &Path) -> bool {
    let kind = |path: &Path, wanted: Kind| files.itself(path).is_ok_and(|kind| kind == wanted);
    let is_picture = |path: &PathBuf| {
        let name = name_of(path);
        name.strip_suffix(".png").is_some_and(|stem| stem.len() >= 6 && stem.bytes().all(|digit| digit.is_ascii_digit())) && kind(path, Kind::File)
    };
    let (entries, frames) = (path.join(ENTRIES_FILE), path.join(FRAMES_FOLDER));
    let whole = |path: &PathBuf| match path {
        path if *path == entries => kind(path, Kind::File),
        path if *path == frames => kind(path, Kind::Folder) && files.list(path).is_ok_and(|all| all.iter().all(is_picture)),
        _ => false,
    };
    files.list(path).is_ok_and(|all| all.iter().all(whole))
}

/// Removes the hidden folders in which the removal of a moment's recording broke off, when it is certain that nobody is at work there. One that holds something
/// that somebody added gets its name back.
pub(crate) fn remove_leftovers(files: &dyn Files, log: &Log, recordings: &Path) {
    for aside in files.list(recordings).unwrap_or_default() {
        let hidden = name_of(&aside);
        let Some(name) = moment(&hidden).filter(|_| files.itself(&aside).is_ok_and(|kind| kind == Kind::Folder)) else { continue };
        let held = match files.hold(&aside.join(ENTRIES_FILE), false) {
            Ok(held) => Some(held),
            // Its removal had begun, so nobody can want it back
            Err(why) if files::meant(&why) == ErrorKind::NotFound => None,
            Err(_) => continue, // somebody is at work there, or this disk cannot tell
        };
        let path = aside.with_file_name(name);
        let done = if is_a_part_of_ours(files, &aside) {
            let first = files.remove_all(&aside);
            drop(held);
            first.or_else(|_| files.remove_all(&aside)).map(|()| format!("deleted the leftover {hidden} of a deletion that stopped"))
        } else if files.itself(&path).is_ok() {
            continue; // both stay as they are
        } else {
            drop(held);
            files.replace(&aside, &path).map(|()| format!("renamed {hidden} back to {name}: it holds more than a recording"))
        };
        match done {
            Ok(line) => log.info(&line),
            Err(why) => log.warning(&format!("could not handle the leftover {hidden} ({})", files::reason(&why))),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::moment;

    #[test]
    fn only_the_hidden_names_of_moments_are_known() {
        for name in ["auto-item-20261201-201530", "auto-level-up-20261201-201530-2", "auto-run-20261201-201530-10"] {
            assert_eq!(moment(&format!(".{name}.deleting")), Some(name));
        }
        for name in [
            "auto-item-20261201-201530.deleting",
            ".auto-item-20261201-201530",
            ".auto-item.deleting",
            ".auto-20261201-201530.deleting",
            ".mine-20261201-201530.deleting",
            ".auto-item-20261201-2015.deleting",
            ".auto-item-20261201-201530-.deleting",
            ".auto-item-20261201-201530-x.deleting",
            ".capture-20261201-201530.deleting",
        ] {
            assert_eq!(moment(name), None, "{name}");
        }
    }
}
