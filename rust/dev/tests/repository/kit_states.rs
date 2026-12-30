//! What is written for the plugin kit is what `leafpeek-dev kit-states` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const WRITTEN: [&str; 2] = ["web/plugin-kit/src/panels.ts", "web/plugin-kit/test/answers/states.ts"];

fn check(copy: &Folder) -> (bool, String) {
    let done = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).args(["kit-states", "--check", "--copy"]).arg(&copy.0).output().unwrap();
    (done.status.success(), format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr)))
}

#[test]
fn both_files_are_current_and_a_changed_letter_is_found() {
    let copy = Folder::new("kit-states");
    WRITTEN.iter().for_each(|file| copy.write(file, read(&top().join(file))));
    let (well, said) = check(&copy);
    assert!(well, "{said}");
    for (file, from, to) in
        [(WRITTEN[0], "  shop: [\"shop\"],\n  player_shop", "  shop: [],\n  player_shop"), (WRITTEN[1], "\"exp_percent\": {\"value\": 41.25", "\"exp_percent\": {\"value\": 41.5")]
    {
        let text = read(&copy.0.join(file));
        assert!(text.contains(from), "{file}");
        copy.write(file, text.replacen(from, to, 1));
        let (well, said) = check(&copy);
        assert!(!well && said.matches("not what LeafPeek gives").count() == 1 && said.contains(file.rsplit('/').next().unwrap()), "{said}");
        copy.write(file, text);
    }
}
