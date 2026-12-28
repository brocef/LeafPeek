//! The books of the engine, compared as `leafpeek-dev` does it: its parts step by step, and the whole of it over runs of pictures.

use std::path::Path;
use std::process::Command;

fn compared(command: &str, book: &str, more: &[&str]) -> std::io::Result<()> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let told = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev"))
        .envs(system::keep_out::for_a_program())
        .arg(command)
        .arg(root.join("rust/books").join(book))
        .args(more)
        .current_dir(root)
        .output()?;
    assert!(told.status.success(), "{}{}", String::from_utf8_lossy(&told.stdout), String::from_utf8_lossy(&told.stderr));
    Ok(())
}

#[test]
fn each_part_says_after_each_step_what_python_s_does() -> std::io::Result<()> {
    compared("functions", "engine.jsonl.gz", &[])
}

#[test]
fn the_whole_engine_says_after_each_picture_what_python_s_does() -> std::io::Result<()> {
    compared("engine", "engine_runs.jsonl.gz", &["--pictures", "."])
}
