//! What the plugin kit's helpers have from Rust is what `leafpeek-dev kit-helpers` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const LETTERS: &str = "web/plugin-kit/src/helpers/letters.ts";

fn kit_helpers(words: &[&str], copy: &Folder) -> (bool, String) {
    let done = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg("kit-helpers").args(words).arg("--copy").arg(&copy.0).output().unwrap();
    (done.status.success(), format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr)))
}

#[test]
fn the_letters_of_the_kit_are_current_and_a_changed_one_is_found_and_mended() {
    let copy = Folder::new("kit-helpers");
    let now = read(&top().join(LETTERS));
    copy.write(LETTERS, now.clone());
    let (well, said) = kit_helpers(&["--check"], &copy);
    assert!(well, "{said}");
    let changed = now.replacen("a: [", "a: [1", 1);
    assert_ne!(changed, now);
    copy.write(LETTERS, changed);
    let (well, said) = kit_helpers(&["--check"], &copy);
    assert!(!well && said.contains("not what the names' letters gives"), "{said}");
    assert!(kit_helpers(&[], &copy).0);
    assert_eq!(read(&copy.0.join(LETTERS)).replace("\r\n", "\n"), now.replace("\r\n", "\n"));
}
