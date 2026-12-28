//! Pictures that show players' names end in `.untracked.png` and stay out of Git (design section 14.5). Follows `tests/test_untracked_pictures.py`.

use std::path::Path;

use crate::{Folder, git, top, tracked};

const ENDING: &str = ".untracked.png";

fn forced(folder: &Path) -> Vec<String> {
    tracked(folder, &[]).into_iter().filter(|name| name.ends_with(ENDING)).collect()
}

/// Which rule of the repository's own `.gitignore` leaves this path out, if any. The player's own lists of what to leave out do not count.
fn rule(path: &str) -> Option<String> {
    let nothing = if cfg!(windows) { "core.excludesFile=NUL" } else { "core.excludesFile=/dev/null" };
    let (_, answer) = git(&top(), &["-c", nothing, "check-ignore", "-v", "-n", "--no-index", "--", path]);
    let mut parts = answer.split('\t').next().unwrap_or_default().splitn(3, ':');
    (parts.next() == Some(".gitignore")).then(|| parts.nth(1).unwrap_or_default().to_owned())
}

#[test]
fn git_tracks_no_picture_that_may_show_names() {
    let found = forced(&top());
    assert!(found.is_empty(), "take them out of Git with `git rm --cached`: {found:?}");
}

#[test]
fn a_forced_picture_is_found() {
    let folder = Folder::with_git("forced");
    for name in ["a/b.untracked.png", "c.png"] {
        folder.write(name, "picture");
        folder.add(name);
    }
    assert_eq!(forced(&folder.0), ["a/b.untracked.png"]);
}

#[test]
fn the_ending_is_ignored_in_every_folder() {
    // A folder's name that nobody has, so that a picture that lies here changes nothing.
    for folder in ["no-such-folder-6c1e0f4a", "tests/fixtures/no-such-folder-6c1e0f4a/deep"] {
        assert_eq!(rule(&format!("{folder}/x{ENDING}")).as_deref(), Some("*.untracked.png"));
        assert_eq!(rule(&format!("{folder}/x.png")), None);
    }
}
