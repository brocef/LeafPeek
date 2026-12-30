//! The overlay's connection with a page in the browser on the same computer, and what it needs for it: a port, sending within a time, and a checksum.
//!
//! The overlay's program and LeafPeek's local server both stand on it. So it knows neither of them, and no host or engine. A browser has no port to listen
//! on, so nothing of this is there.

#![cfg(not(target_arch = "wasm32"))]

pub mod page_link;
pub mod port;
pub mod sending;
pub mod sha256;
