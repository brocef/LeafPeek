//! LeafPeek's surfaces towards a browser on this computer, and what it writes down: the local page's server, the overlay's connection with a
//! page, what the view says is being read, a report's readings, the items' icons and the logs. Follows eight files of `leafpeek/host/`; each
//! module says which.
//!
//! The host stands behind traits (`web_page::Host`, `web_page::Controls`), so that this package needs nothing of it. In the browser only `now` and
//! `readings_file` are there: the rest needs a network or a disk.

#[cfg(not(target_arch = "wasm32"))]
pub mod diagnostics;
#[cfg(not(target_arch = "wasm32"))]
pub mod http;
#[cfg(not(target_arch = "wasm32"))]
pub mod item_icons;
pub mod json;
#[cfg(not(target_arch = "wasm32"))]
pub mod logs;
pub mod now;
#[cfg(not(target_arch = "wasm32"))]
pub mod page_link;
#[cfg(not(target_arch = "wasm32"))]
pub mod quiet_server;
pub mod readings_file;
#[cfg(not(target_arch = "wasm32"))]
pub mod sha256;
#[cfg(not(target_arch = "wasm32"))]
mod sending;
#[cfg(not(target_arch = "wasm32"))]
pub mod web_page;
