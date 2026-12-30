//! LeafPeek's host: the settings, the plugins and their programs, and what the displays are shown. Follows `leafpeek/host/`.
//!
//! Nothing here asks the system by itself for the time, for a new program or for a log: `given`, of the package `around`, names what a host is handed for that.

pub mod collecting;
pub mod core;
pub mod data_folder;
pub mod driven;
pub mod following;
pub mod held;
pub mod in_browser;
pub mod joining;
pub mod plugins;
pub mod process;
pub mod screen;
pub mod settings;
pub mod targets;

pub use around::given;
