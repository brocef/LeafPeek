//! Until the package `yaml` reads files, this takes the words from `words_for_now.rs`, made from `leafpeek/reasons.yaml` once. Both go then.

use std::io::Result;
use std::path::{Path, PathBuf};

fn main() -> Result<()> {
    let from = Path::new(env!("CARGO_MANIFEST_DIR")).join("words_for_now.rs");
    println!("cargo::rerun-if-changed={}", from.display());
    let to = PathBuf::from(std::env::var_os("OUT_DIR").unwrap_or_default()).join("words.rs");
    std::fs::copy(from, to).map(|_| ())
}
