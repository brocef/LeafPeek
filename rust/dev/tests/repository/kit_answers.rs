//! The answers with which the plugin kit's tests compare are what `leafpeek-dev kit-answers` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const FILES: [&str; 3] = ["web/plugin-kit/test/answers/items.json", "web/plugin-kit/test/answers/equipment.json", "web/plugin-kit/test/answers/maps.json"];

fn kit_answers(words: &[&str], copy: &Folder) -> (bool, String) {
    let done = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg("kit-answers").args(words).arg("--copy").arg(&copy.0).output().unwrap();
    (done.status.success(), format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr)))
}

#[test]
fn the_kit_s_answers_are_current_and_a_changed_one_is_found() {
    let copy = Folder::new("kit-answers");
    FILES.iter().for_each(|file| copy.write(file, read(&top().join(file))));
    let (well, said) = kit_answers(&["--check"], &copy);
    assert!(well, "{said}");
    for file in FILES {
        let now = read(&copy.0.join(file));
        copy.write(file, now.replacen("true", "false", 1).replacen("\"kind\": 100", "\"kind\": 101", 1));
        let (well, said) = kit_answers(&["--check"], &copy);
        assert_eq!((well, said.matches("not what LeafPeek gives").count()), (false, 1), "{said}");
        copy.write(file, now);
    }
}
