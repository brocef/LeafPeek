//! `leafpeek-overlay` is the one program for a player's computer, and holds no code that takes pictures, records, reads the game or speaks with another computer (docs/design.md, section 2). `packages.rs` looks at
//! what it is built from, `source.rs` at what those packages of LeafPeek's name. The finished file is looked at where it is built (tools/what-it-holds.mjs).

mod packages;
mod source;
mod tokens;

/// LeafPeek's packages that the overlay is built from, by their folders in `rust/`: these and no others. `mac` is there on a Mac alone, `windows` on Windows; `yaml` only builds `telling`.
const OWN: [&str; 15] = ["around", "files", "link", "look", "mac", "overlay", "overlay-program", "picture", "python", "screen", "system", "telling", "types", "windows", "yaml"];
