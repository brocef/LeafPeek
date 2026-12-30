//! `leafpeek-dev elements`: writes what is made from `rust/types/src/ui/elements.json`, the description of what a plugin can draw, after a change of it.

mod checked;
mod constants;
mod described;
mod older;
mod room;
mod tables;
mod typescript;

use std::path::PathBuf;

use types::Json;

use crate::look_files::{read, words_of, write_or_check};

pub const HELP: &str = "leafpeek-dev elements [--copy <repository>] [--check]
    Writes the lists and limits of the check, the types and limits of the plugin kit and what its function for tests checks by, the web library's list of versions and the tables of docs/plugins.md from
    rust/types/src/ui/elements.json. With --check it writes nothing, and fails when one of them is not what it would write.";

const SOURCE: &str = "rust/types/src/ui/elements.json";
const DOCUMENT: &str = "docs/plugins.md";

/// What stands at the top of each written file, after the sign for a comment.
const NOTICE: &str = "Written by `cargo dev elements` from rust/types/src/ui/elements.json. Never edit this by hand: change that file and run the command.";

/// True when everything was written, or with `--check` when nothing has to be.
pub fn run(words: &[String]) -> Result<bool, String> {
    let (top, check) = words_of(words, "elements", HELP)?;
    let data = Json::parse(&read(&top.join(SOURCE))?).map_err(|why| format!("elements.json: {why}"))?;
    described::check(&data).map_err(|why| format!("elements.json: {why}"))?;
    // A checkout on Windows may have other ends of lines; what is written has Git's own.
    let document = tables::with_tables(&read(&top.join(DOCUMENT))?.replace("\r\n", "\n"), &data)?;
    let made: Vec<(PathBuf, String)> = vec![
        ("rust/types/src/ui/check/words.rs".into(), constants::text_of(&data)),
        ("web/plugin-kit/src/elements.d.ts".into(), typescript::types(&data)),
        ("web/plugin-kit/src/limits.ts".into(), room::limits(&data)),
        ("web/library/src/overlay/elements.ts".into(), typescript::versions(&data)),
        ("web/plugin-kit/src/described.ts".into(), checked::described(&data)),
        (DOCUMENT.into(), document),
    ];
    write_or_check(&top, made, check, "elements.json", "elements")
}
