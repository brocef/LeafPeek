//! LeafPeek's surfaces towards a browser on this computer: the local page's server, and the items' icons with their downloads; and what
//! `leafpeek run` keeps by itself. Follows files of `leafpeek/host/`; each module says which. The overlay's connection with a page is the package `link`'s.
//!
//! The host stands behind traits (`web_page::Host`, `web_page::Controls`). Nothing of this is there in a browser, which has neither a network of its own
//! nor a port.

#![cfg(not(target_arch = "wasm32"))]

pub mod diagnostics;
pub mod http;
pub mod item_icons;
pub mod quiet_server;
pub mod web_page;

pub use link::{page_link, sha256};
