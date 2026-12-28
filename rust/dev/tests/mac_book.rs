//! The book of the Mac's part, compared as `leafpeek-dev mac` does it. That runs on the program's main thread, which drawing on a Mac needs.

use std::path::Path;
use std::process::Command;

#[test]
fn the_mac_s_part_gives_python_s_answers() -> std::io::Result<()> {
    let book = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/mac.jsonl");
    let told = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg("mac").arg(book).arg("--show").output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}
