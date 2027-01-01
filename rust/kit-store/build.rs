//! What the linker is told for this program alone: the four functions that JavaScript gives, since SQLite asks for them (any other name that is missing stops the build), and how much memory it may have.

/// 384 times 1,048,576. `MEMORY` in src/store.rs is the same number.
const MEMORY: u32 = 402_653_184;

fn main() {
    println!("cargo:rerun-if-changed=sqlite-asks.txt");
    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("wasm32") {
        let folder = std::env::var("CARGO_MANIFEST_DIR").unwrap_or_default();
        println!("cargo:rustc-link-arg-cdylib=--allow-undefined-file={folder}/sqlite-asks.txt");
        println!("cargo:rustc-link-arg-cdylib=--max-memory={MEMORY}");
    }
}
