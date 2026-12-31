//! `leafpeek-overlay` is the one program for a player's computer, and holds no code that takes pictures, records, reads the game or speaks with another computer (docs/design.md, section 2). `packages.rs` looks at
//! what it is built from, `source.rs` at what those packages of LeafPeek's name. The finished file is looked at where it is built (tools/what-it-holds.mjs): each function that it takes
//! from the system has to be in a list there, and names that it may not hold are looked for in its bytes.
//!
//! That nothing sends input to another program, and that nothing reads another program's memory or asks about its connections, `leafpeek check-rules` shows of all of LeafPeek's source (rust/leafpeek/src/rules/rules.txt),
//! so `names.txt` does not repeat those names. The finished file is searched for them too.

mod packages;
mod source;
mod tokens;

/// LeafPeek's packages that the overlay is built from, by their folders in `rust/`: these and no others. `mac` is there on a Mac alone, `windows` on Windows; `yaml` only builds `telling`.
const OWN: [&str; 15] = ["around", "files", "link", "look", "mac", "overlay", "overlay-program", "picture", "python", "screen", "system", "telling", "types", "windows", "yaml"];
