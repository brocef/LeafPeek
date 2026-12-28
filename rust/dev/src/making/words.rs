//! The words of these commands. Follows `_arguments` in each of Python's.

use commands::arguments::{Argument, Count, Kind, Parser};

pub const NAMES: [&str; 1] = ["tables"];

fn tables() -> Vec<Argument> {
    let action = "update: fetch OSMS Data Explorer's files and rewrite the three tables; icons: list again the names whose items all have the same icon, from the file \
                  list of OSMS's public repository (no picture is downloaded)";
    let from = "instead of fetching: a folder holding OSMS's meta.json and files, or for icons a Git copy of the repository";
    let into = "the folder of the tables (default: leafpeek/tables in this copy of LeafPeek)";
    vec![
        Argument { choices: vec!["update", "icons"], ..Argument::place("action", Count::One, action) },
        Argument { metavar: Some("SOURCE"), ..Argument::option("--from", "source", Kind::Path, from) },
        Argument { metavar: Some("FOLDER"), ..Argument::option("--into", "into", Kind::Path, into) },
    ]
}

pub fn program() -> Parser {
    let command = |name: &'static str, help: &str, arguments| Parser::new(&format!("leafpeek-dev {name}"), name, help, arguments);
    let commands =
        vec![command("tables", "bring the tables of the game's items, maps, and equipment and scrolls, or the list of shared icons, up to date (docs/game-data.md)", tables())];
    Parser::new("leafpeek-dev", "leafpeek-dev", "", vec![Argument::commands("command", "command", true, commands)])
}
