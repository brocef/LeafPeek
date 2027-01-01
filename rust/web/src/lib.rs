//! The reader for a worker in a web page: the pixels of one picture go in, and what was read comes out as JSON, in the form of an answer book.
//!
//! The worker needs no generated JavaScript for it. `exports` says what it calls, and `rust/web/reader.js` does so.

// Without this, a build started in the wrong folder would work and be half as fast, and nobody would see it.
#[cfg(all(target_arch = "wasm32", not(target_feature = "simd128")))]
compile_error!("start cargo inside rust/, so that it reads rust/.cargo/config.toml, which turns the vector instructions on");

// The single reader, for the comparisons and the measuring; a page gets the whole host in its place
#[cfg(feature = "development")]
mod development;
#[cfg(any(not(feature = "page"), feature = "proof"))]
mod exports;
#[cfg(feature = "page")]
pub mod page;
#[cfg(feature = "page")]
mod page_exports;
#[cfg(feature = "page")]
pub mod plugins;
#[cfg(feature = "proof")]
pub mod proof;
mod reading;
#[cfg(feature = "page")]
pub mod shut_in;

pub use reading::{Form, How, Reader, panels_named};
