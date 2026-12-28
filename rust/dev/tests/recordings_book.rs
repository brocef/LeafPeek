//! The books of recordings and of collection guides, compared as `leafpeek-dev` does it.

use std::path::Path;
use std::process::Command;

fn compared(name: &str, book: &str) -> std::io::Result<()> {
    let book = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books").join(book);
    let told = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg(name).arg(book).arg("--show").output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}

#[test]
fn recordings_and_clips_are_python_s() -> std::io::Result<()> {
    compared("recordings", "recordings.jsonl.gz")
}

#[test]
fn collection_guides_are_read_as_in_python() -> std::io::Result<()> {
    compared("guides", "guides.jsonl")
}
