//! The sign of a plugin that was loaded from a file and did not come with LeafPeek. A plugin chooses its title freely, so the sign stands before the title wherever
//! the overlay names the plugin, and a title that is too long is cut without it.

/// On a card's title bar and on the dock's chip, small and quiet.
pub const SIGN: &str = "file";
/// In the settings window, at the chosen plugin.
pub const LOADED: &str = "Loaded from a file";

/// The plugin's name in a line of text. The sign comes first, so that a title from right to left cannot take its place.
pub fn named(title: &str, from_file: bool) -> String {
    if from_file { format!("{SIGN} · {title}") } else { title.to_owned() }
}

/// The line about a problem of a plugin from a file. LeafPeek's own words for a problem mostly begin with the title, which is then not said twice.
pub fn problem_of(title: &str, problem: &str) -> String {
    if problem.starts_with(title) { named(problem, true) } else { format!("{}: {problem}", named(title, true)) }
}
