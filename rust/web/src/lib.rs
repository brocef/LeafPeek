//! The reader for a worker in a web page: the pixels of one picture go in, and what was read comes out as JSON, in the form of an answer book.
//!
//! The worker needs no generated JavaScript for it. `exports` says what it calls, and `rust/web/reader.js` does so.

mod exports;
#[cfg(feature = "proof")]
pub mod proof;
mod reading;

pub use reading::{Form, How, Reader};
