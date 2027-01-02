//! Starting plugins, talking to them, and surviving them. Follows `leafpeek/host/plugins.py`.

mod blame;
mod drawing;
mod flag;
mod intake;
pub mod loaded;
mod manifest;
mod names_of_others;
mod package;
mod portion;
mod program;
pub mod room;
mod run;
mod running;
mod threads;
mod writing;

use reader::analysis::ALL;

pub use blame::{End, Ended, Past, Stands, Then, Whose, Why, judge};
pub use drawing::{Drawing, Told};
pub use intake::{Intake, MOST_SHARE};
pub use loaded::Loaded;
pub use manifest::{Manifest, find, one_apart, shown_titles, told_apart};
pub use names_of_others::{NAMES_OF_OTHERS, NamesOfOthers};
pub use package::{KIT, Package, is_of_windows, of as of_file};
pub use portion::{OF_THE_ENGINE, Portion};
pub use program::Programs;
pub use run::{GaveUp, OPENS_WITHIN, Run, Start, Starts};
pub use running::{Collector, Events, Given, News, PATIENCE, Plugins, Running, ToShow};
/// The owner of the core's settings, so no plugin may have this name.
pub use types::ui::check::CORE;
pub use writing::write_whole;

/// Bytes in one message from a plugin; also, roughly, how much of a plugin's output is read between two renewals.
pub const LONGEST: usize = 1_000_000;
/// What a plugin's `reads` may name: the panels of LeafPeek's own readers.
pub const PANELS: [&str; 11] =
    ["status_bar", "gain_messages", "shop", "player_shop", "inventory", "descriptions", "minimap", "change_channel", "to_sell", "dragged_item", "character_info"];
/// LeafPeek's version, as plugins and the player are told it.
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
/// The part of LeafPeek that these lines of the core's log come from.
const PART: &str = "host.plugins";

/// The values of which a change is an event, as `engine::state` goes through them: all that are accepted together, and each other one whose definition does not say no.
pub fn announced() -> Vec<&'static str> {
    let together: Vec<&str> = ALL.iter().flat_map(|panel| panel.checks()).flat_map(|group| group.values()).copied().collect();
    let quiet: Vec<&str> = ALL.iter().flat_map(|panel| panel.values()).filter(|one| !one.announced).map(|one| one.name).collect();
    let mut found = Vec::new();
    for name in ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied() {
        if !found.contains(&name) && (together.contains(&name) || !quiet.contains(&name)) {
            found.push(name);
        }
    }
    found
}

fn locked<T>(what: &std::sync::Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    what.lock().unwrap_or_else(std::sync::PoisonError::into_inner)
}
