//! Tells the linker which four functions JavaScript gives (`forSqlite` in reader.js): SQLite asks for them. Any other name that is missing stops the build.

fn main() {
    println!("cargo:rerun-if-changed=sqlite-asks.txt");
    if std::env::var("CARGO_CFG_TARGET_ARCH").as_deref() == Ok("wasm32") {
        let folder = std::env::var("CARGO_MANIFEST_DIR").unwrap_or_default();
        println!("cargo:rustc-link-arg-cdylib=--allow-undefined-file={folder}/sqlite-asks.txt");
    }
}
