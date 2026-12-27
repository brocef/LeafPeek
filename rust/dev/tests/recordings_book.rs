//! The book of recordings, compared as `leafpeek-dev recordings` does it.

use std::path::Path;
use std::process::Command;

#[test]
fn recordings_and_clips_are_python_s() -> std::io::Result<()> {
    let book = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/recordings.jsonl.gz");
    let told = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).arg("recordings").arg(book).arg("--show").output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}
