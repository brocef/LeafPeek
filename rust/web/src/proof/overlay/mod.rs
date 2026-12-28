//! The overlay for the book that Python wrote (`tools/answers_overlay.py`): where everything stands, what is drawn, its settings, what a player's logs hide, the
//! pieces of the panels in plain view, and LeafPeek's look.

mod choices;
mod drawing;
mod hide;
mod looks;
pub mod made;
mod pieces;
mod places;
mod program;

use std::collections::HashMap;

use types::{Json, Object};

/// The book's functions.
pub const FUNCTIONS: [&str; 26] = [
    "hide",
    "hide_patterns",
    "hide_for_host",
    "card",
    "game_shapes",
    "dock",
    "notices",
    "now_line",
    "texts",
    "mark",
    "settings_window",
    "layout",
    "placements",
    "shared_place",
    "holds",
    "overlay_settings",
    "look_file",
    "look_tables",
    "look_values",
    "letters",
    "fractions",
    "text",
    "pieces",
    "own_controls",
    "over_the_game",
    "pattern",
];

/// What is made once and used by several cases.
#[derive(Default)]
pub struct Made {
    hides: HashMap<String, overlay::hide::Hide>,
    patterns: HashMap<(String, bool), python::pattern::Pattern>,
}

/// What Rust gives for this function of the book.
pub fn answer(function: &str, given: &Json, made: &mut Made) -> Result<Json, String> {
    match function {
        "hide" => hide::hide(given, made),
        "hide_patterns" => hide::patterns(given, made),
        "hide_for_host" => hide::for_host(given),
        "card" => drawing::card(given),
        "game_shapes" => drawing::game_shapes(given),
        "dock" => drawing::dock(given),
        "notices" => drawing::notices(given),
        "now_line" => drawing::now_line(given),
        "texts" => drawing::texts(given),
        "mark" => drawing::mark(given),
        "settings_window" => drawing::settings_window(given),
        "layout" => places::layout(given),
        "placements" => places::placements(given),
        "shared_place" => places::shared_place(given),
        "holds" => places::holds(given),
        "overlay_settings" => choices::overlay_settings(given),
        "look_file" => looks::file(given),
        "look_tables" => looks::tables(given),
        "look_values" => Ok(looks::values()),
        "letters" => looks::letters(given),
        "fractions" => looks::fractions(given),
        "text" => looks::of_a_text(given),
        "pieces" => pieces::pieces(given),
        "own_controls" => program::own_controls(given),
        "over_the_game" => program::over_the_game(given),
        "pattern" => hide::pattern(given, made),
        _ => Err("Rust does not know this function".to_string()),
    }
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no text {name}"))
}

fn truth(given: &Json, name: &str) -> Result<bool, String> {
    given.get(name).and_then(Json::truth).ok_or_else(|| format!("no truth {name}"))
}

fn number(given: &Json, name: &str) -> Result<f64, String> {
    given.get(name).and_then(Json::number).ok_or_else(|| format!("no number {name}"))
}

/// A list; an empty one when there is none.
fn list<'a>(given: &'a Json, name: &str) -> &'a [Json] {
    given.get(name).and_then(Json::list).unwrap_or_default()
}

/// These numbers in their order; None when it is no list of so many.
fn numbers<const N: usize>(given: Option<&Json>) -> Option<[f64; N]> {
    given?.list()?.iter().filter_map(Json::number).collect::<Vec<_>>().try_into().ok()
}

fn count(given: &Json, name: &str) -> Result<usize, String> {
    given.get(name).and_then(Json::whole).and_then(|number| usize::try_from(number).ok()).ok_or_else(|| format!("no count {name}"))
}

fn whole(number: usize) -> Json {
    Json::from(i64::try_from(number).unwrap_or(i64::MAX))
}
