//! The commands that make what LeafPeek reads with: the tables, the letters and the labels. Developers of LeafPeek alone run them. They write into the copy of
//! the repository that this program was built from.

mod asking;
mod bold_learning;
mod collect;
pub mod collecting;
mod description_font;
mod game_frames;
mod groups;
mod label;
mod learn_pictures;
mod letter_files;
mod minimap_font;
mod pointer_hand;
mod readme;
pub mod repository;
mod shared_icons;
mod sources;
pub mod tables;
pub mod taught;
mod templates;
mod words;

use commands::arguments::Given;
use commands::around::Around;
use commands::computer;
use types::Json;

/// Ends a command: what it prints on standard error, and the exit code is 1.
pub type Done = Result<i32, String>;

/// Does what the words behind `leafpeek-dev` ask for, if the first of them names one of these commands. Gives the exit code.
pub fn main(words: &[String]) -> Option<i32> {
    let parser = words::program();
    if !words.first().is_some_and(|first| words::NAMES.contains(&first.as_str())) {
        return None;
    }
    let given = match parser.parse(words, computer::width()) {
        Ok(given) => given,
        Err(exit) => {
            print!("{}", exit.output);
            eprint!("{}", exit.errors);
            return Some(exit.code);
        }
    };
    Some(run(&given, &computer::around()).unwrap_or_else(|why| {
        eprintln!("{why}");
        1
    }))
}

fn run(given: &Given, around: &Around) -> Done {
    match given.text("command").unwrap_or_default() {
        "tables" => tables::run(given),
        "collect" => collect::run(given, around),
        "record-fast" => crate::record_fast::run(given, around),
        "messages" => crate::messages::run(given, around),
        "replay-live" => crate::replay_live::run(given, around),
        "label" => label::run(given, around),
        "minimap-font" => minimap_font::run(given, around),
        "description-font" => description_font::run(given, around),
        "build-templates" => templates::run(given, around),
        "learn-pictures" => learn_pictures::run(given, around),
        "cut-pointer-hand" => pointer_hand::run(given, around),
        "readme-pictures" => readme::run(given, around),
        other => Err(format!("leafpeek-dev {other}: no such command")),
    }
}

/// Python's `==`: 1 equals 1.0 and true, and the order of an object's names does not count.
pub fn same(one: &Json, other: &Json) -> bool {
    let number = |value: &Json| value.truth().map(|truth| f64::from(u8::from(truth))).or_else(|| value.number());
    match (one, other) {
        (Json::List(ours), Json::List(theirs)) => ours.len() == theirs.len() && ours.iter().zip(theirs).all(|(one, other)| same(one, other)),
        (Json::Object(ours), Json::Object(theirs)) => ours.len() == theirs.len() && ours.iter().all(|(name, one)| theirs.get(name).is_some_and(|other| same(one, other))),
        _ => one == other || number(one).is_some_and(|one| number(other) == Some(one)),
    }
}
