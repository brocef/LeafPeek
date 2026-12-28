//! The books of the program `leafpeek`, compared as `leafpeek-dev` does it.

use std::path::Path;
use std::process::Command;

fn compared(name: &str, book: &str) -> std::io::Result<()> {
    let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut comparison = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev"));
    comparison.envs(system::keep_out::for_a_program());
    let told = comparison.arg(name).arg(top.join("rust/books").join(book)).arg("--pictures").arg(&top).arg("--show").output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}

#[test]
fn the_commands_answer_as_python_s() -> std::io::Result<()> {
    compared("commands", "commands.jsonl.gz")
}

#[test]
fn the_words_of_the_command_line_are_read_as_in_python() -> std::io::Result<()> {
    compared("words", "words.jsonl")
}

#[test]
fn the_rules_find_what_python_finds() -> std::io::Result<()> {
    compared("rules", "rules.jsonl")
}

#[cfg(unix)] // a folder in the place of a file has another name for its error on Windows
#[test]
fn the_development_plugin_answers_as_python_s() -> std::io::Result<()> {
    compared("development", "development.jsonl.gz")
}

#[test]
fn the_commands_that_make_tables_and_letters_answer_as_python_s() -> std::io::Result<()> {
    compared("making", "making.jsonl.gz")
}
