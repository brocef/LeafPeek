//! The commands that make what LeafPeek reads with: the tables, the letters and the labels. Developers of LeafPeek alone run them. They write into the copy of
//! the repository that this program was built from.

mod asking;
mod shared_icons;
mod tables;
mod words;

use std::path::PathBuf;

use commands::arguments::Given;

/// Ends a command: what it prints on standard error, and the exit code is 1.
pub type Done = Result<i32, String>;

/// Does what the words behind `leafpeek-dev` ask for, if the first of them names one of these commands. Gives the exit code.
pub fn main(words: &[String]) -> Option<i32> {
    let parser = words::program();
    if !words.first().is_some_and(|first| words::NAMES.contains(&first.as_str())) {
        return None;
    }
    let width = std::env::var("COLUMNS").ok().and_then(|columns| columns.parse().ok()).filter(|columns| *columns > 0).unwrap_or(80);
    let given = match parser.parse(words, width) {
        Ok(given) => given,
        Err(exit) => {
            print!("{}", exit.output);
            eprint!("{}", exit.errors);
            return Some(exit.code);
        }
    };
    Some(run(&given).unwrap_or_else(|why| {
        eprintln!("{why}");
        1
    }))
}

fn run(given: &Given) -> Done {
    match given.text("command").unwrap_or_default() {
        "tables" => tables::run(given),
        other => Err(format!("leafpeek-dev {other}: not written yet")),
    }
}

/// A folder of the repository, which these commands write into. The error: the working folder is in another copy of LeafPeek, whose files somebody means then.
/// What is written there has to be made by that copy's own code. Follows `leafpeek/own_tree.py`.
fn beside(place: &str) -> Result<PathBuf, String> {
    let top = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
    let top = top.canonicalize().map_err(|error| format!("nothing was changed: {}: {error}", top.display()))?;
    let here = std::env::current_dir().and_then(|here| here.canonicalize());
    let here = here.map_err(|_| "nothing was changed: the working folder no longer exists. Go to a folder that does, and run this again.")?;
    match here.ancestors().find(|folder| folder.join("rust/dev/Cargo.toml").is_file()) {
        Some(other) if other != top => Err(format!(
            "nothing was changed: this program was built in {}, but the working folder is in the LeafPeek copy {}. To run that copy's own code, begin the command with\n  \
             cargo run --manifest-path {}/rust/Cargo.toml -p leafpeek-dev --",
            top.display(),
            other.display(),
            other.display()
        )),
        _ => Ok(top.join(place)),
    }
}
