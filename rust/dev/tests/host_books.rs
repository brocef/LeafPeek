//! The books of the settings, the plugins and the player's host, compared as `leafpeek-dev` does it.

use std::path::Path;
use std::process::Command;

fn compared(command: &str, book: &str) -> std::io::Result<()> {
    let book = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books").join(book);
    let told = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).arg(command).arg(book).arg("--show").output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}

#[test]
fn settings_and_plugins_give_python_s_answers() -> std::io::Result<()> {
    compared("plugins", "host-plugins.jsonl")
}

#[test]
fn settings_files_give_python_s_answers() -> std::io::Result<()> {
    compared("host-books", "settings.jsonl.gz")
}

#[test]
fn messages_of_plugins_give_python_s_answers() -> std::io::Result<()> {
    compared("host-books", "plugin-protocol.jsonl.gz")
}

#[cfg(unix)] // there is no comparison on Windows until its processes are written
#[test]
fn sessions_of_a_player_s_host_give_python_s_answers() -> std::io::Result<()> {
    compared("host-books", "host-process.jsonl.gz")
}
