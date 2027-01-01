//! SQLite as a small program for the plugin kit's database (`web/plugin-kit/`). It holds one database in its own memory: the file goes in page by page, statements change it, and the parts that the reader does not have yet come out.
//!
//! JavaScript calls one function, `store` (`exports.rs`). The rest is ordinary Rust without `unsafe`, and its tests run on the computer itself.

mod allowed;
mod answers;
mod exports;
mod pages;
mod program;
mod store;
mod sums;
mod trouble;
mod values;

pub use pages::PART;
pub use program::Program;
pub use store::{Clock, Store};
pub use trouble::Kind;
