//! LeafPeek's surfaces towards a browser on this computer: the local page's server, the overlay's connection with a page, and the items' icons with their
//! downloads; and what `leafpeek run` keeps by itself. Follows files of `leafpeek/host/`; each module says which.
//!
//! The host stands behind traits (`web_page::Host`, `web_page::Controls`). Nothing of this is there in a browser, which has neither a network of its own
//! nor a port.

#![cfg(not(target_arch = "wasm32"))]

pub mod diagnostics;
pub mod http;
pub mod item_icons;
pub mod json;
pub mod page_link;
pub mod quiet_server;
mod sending;
pub mod sha256;
pub mod web_page;
