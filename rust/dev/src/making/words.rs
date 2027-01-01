//! The words of these commands. Follows `_arguments` in each of Python's.

use commands::arguments::{Act, Argument, Count, Kind, Parser, Value};

pub const NAMES: [&str; 12] = [
    "record-fast",
    "replay-live",
    "messages",
    "tables",
    "collect",
    "label",
    "minimap-font",
    "description-font",
    "build-templates",
    "learn-pictures",
    "cut-pointer-hand",
    "readme-pictures",
];

/// Python's commands work in the copy of LeafPeek whose code runs. A program that is built is in none.
fn copy() -> Argument {
    let help = "work in this copy of LeafPeek's repository (default: the one that this program was built from)";
    Argument { metavar: Some("FOLDER"), ..Argument::option("--copy", "copy", Kind::Path, help) }
}

fn font_set(help: &str) -> Argument {
    Argument { choices: vec!["crossover", "windows"], ..Argument::option("--font-set", "font_set", Kind::Text, help) }
}

fn dry_run() -> Argument {
    Argument::flag("--dry-run", "dry_run", "say what would be learned, and write nothing")
}

fn tables() -> Vec<Argument> {
    let action = "update: fetch OSMS Data Explorer's files and rewrite the three tables; icons: list again the names whose items all have the same icon, from the file \
                  list of OSMS's public repository (no picture is downloaded)";
    let from = "instead of fetching: a folder holding OSMS's meta.json and files, or for icons a Git copy of the repository";
    vec![
        Argument { choices: vec!["update", "icons"], ..Argument::place("action", Count::One, action) },
        Argument { metavar: Some("SOURCE"), ..Argument::option("--from", "source", Kind::Path, from) },
        copy(),
    ]
}

fn collect() -> Vec<Argument> {
    let set = Argument::option("--set", "set", Kind::Text, "the collection set, instead of the guide's");
    vec![
        Argument::place("guide", Count::One, "a collection guide, such as guides/example.yaml"),
        Argument::option("--name", "name", Kind::Text, "the recording's name (default: the guide's name and the time)"),
        Argument { choices: vec!["building", "checking", "none"], ..set },
    ]
}

fn label() -> Vec<Argument> {
    vec![
        Argument::place("recording", Count::One, "a recording's name in the data folder, or its folder"),
        Argument::option("--who", "who", Kind::Text, "the name written as drafted_by and checked_by (default: your login name)"),
        Argument::flag("--no-browser", "no_browser", "only print the page's address, and open no browser"),
    ]
}

fn minimap_font() -> Vec<Argument> {
    let title = "a recording (or RECORDING:FIRST-LAST) whose frames show this title on the full minimap";
    let title = Argument::option("--title", "title", Kind::Text, title);
    vec![
        Argument { count: Count::Exactly(3), act: Act::Add, required: true, metavar: Some("RECORDING STREET NAME"), ..title },
        dry_run(),
        font_set(
            "which computer's letters these titles show (design section 9): the shared ones (crossover, the default on a Mac) or an overlay for windows, learned from \
             Windows pictures alone; required on Windows",
        ),
        copy(),
    ]
}

fn description_font() -> Vec<Argument> {
    let sources = "a recording (by name or path, or RECORDING:FIRST-LAST), a task result's or report's folder, or a folder of kept samples (samples/bold14 in the data \
                   folder); the committed name lines are always read too";
    let letters = "the names' letters (bold14, the default), or the stat values' (bold12), learned from the equipment descriptions in the sources: recordings, task \
                   results, reports, single pictures or folders of them";
    vec![
        Argument { metavar: Some("SOURCE"), ..Argument::place("sources", Count::Any, sources) },
        Argument { choices: vec!["bold14", "bold12"], ..Argument::option("--letters", "letters", Kind::Text, letters) },
        dry_run(),
        Argument::flag("--allow-fewer", "allow_fewer", "write even when letters the overlay has now would be lost (each run learns from nothing again)"),
        font_set(
            "which computer's letters the pictures show (design section 9); only another set than the shared one (windows) is written, as an overlay learned from its own \
             pictures alone; required on Windows",
        ),
        copy(),
    ]
}

/// What this writes is the game's artwork (the status bar's digits, its labels and the level badge's digits), which is the same however the game is run, so it
/// writes the shared files from any computer and takes no font set (design section 9).
fn build_templates() -> Vec<Argument> {
    let only = "only add the level digits these frames show to the stored ones; frames of a doubled interface are halved";
    vec![
        Argument::flag("--levels-only", "levels_only", only),
        Argument { metavar: Some("RECORDING:FRAME"), ..Argument::place("frames", Count::Some, "labelled frames, for example m0-smoke:000001") },
        copy(),
    ]
}

fn learn_pictures() -> Vec<Argument> {
    let recordings = "recordings that show an NPC shop, by name or path; pictures of the inventory in them that nothing names are told";
    vec![Argument { metavar: Some("RECORDING"), ..Argument::place("recordings", Count::Any, recordings) }, copy()]
}

fn cut_pointer_hand() -> Vec<Argument> {
    let whole = |name, dest, help: &str| Argument { default: Value::Whole(8), ..Argument::option(name, dest, Kind::Within(1, 256), help) };
    vec![
        Argument { metavar: Some("RECORDING"), ..Argument::place("recordings", Count::Any, "recordings, by name or path (default: every one in the data folder)") },
        Argument { metavar: Some("FOLDER"), ..Argument::option("--out", "out", Kind::Path, "the pictures' folder (default: that of LeafPeek's own)") },
        Argument::option("--names", "names", Kind::Text, "the names of the forms that are new, with commas between them, the most seen first"),
        Argument::flag("--check", "check", "write nothing, and say which picture in the folder each form is; the exit code is 1 when one is new"),
        Argument::flag("--any-height", "any_height", "read every picture that is not doubled, for a game known to be set to UI Size Ideal, which never smooths"),
        whole("--jobs", "jobs", "how many pictures are read side by side (default: 8)"),
        copy(),
    ]
}

fn readme_pictures() -> Vec<Argument> {
    vec![
        Argument { choices: super::readme::names(), ..Argument::place("pictures", Count::Any, "which ones (default: those of the README that can still be made whole)") },
        Argument { metavar: Some("FOLDER"), ..Argument::option("--to", "to", Kind::Path, "where to write them, to look at them first (default: docs/screenshots)") },
        copy(),
    ]
}

fn record_fast() -> Vec<Argument> {
    let whole = |name, dest, default, most, help: &str| Argument { default: Value::Whole(default), ..Argument::option(name, dest, Kind::Within(1, most), help) };
    vec![
        Argument::place("name", Count::One, "what the recording is called in the data folder's recordings"),
        whole("--seconds", "seconds", 20, 600, "how long it lasts at most; the pictures wait in memory meanwhile (default: 20)"),
        whole("--rate", "rate", 60, 120, "the most pictures a second (default: 60)"),
        Argument::option("--to", "to", Kind::Text, "a folder for the recording, such as one on another disk, outside any repository (default: the data folder's recordings)"),
    ]
}

fn replay_live() -> Vec<Argument> {
    let setting = "the player's setting for pictures a second: 1 to 20, or -1 for no limit (default: 10)";
    let handover = "how long the system takes to hand over a picture: none, fixed:85 (milliseconds), or measured (as long as the recording's own took, where it says so); \
                    default: 60 to 110 ms, as on a Mac, and fixed:3 for a recording made on Windows";
    vec![
        Argument::place("recording", Count::One, "a recording's name in the data folder, or its folder"),
        Argument { default: Value::Text("10".to_owned()), ..Argument::option("--setting", "setting", Kind::Text, setting) },
        Argument::option("--handover", "handover", Kind::Text, handover),
        Argument::option("--plugins", "plugins", Kind::Text, "the plugins that run, with commas between them, or none (default: those that a player has at first)"),
        Argument { default: Value::Number(1.0), ..Argument::option("--speed", "speed", Kind::Number, "how many times as fast as the game the recording is played (default: 1)") },
    ]
}

pub fn program() -> Parser {
    let command = |name: &'static str, help: &str, arguments| Parser::new(&format!("leafpeek-dev {name}"), name, help, arguments);
    let tables_help = "bring the tables of the game's items, maps, and equipment and scrolls, or the list of shared icons, up to date (docs/game-data.md)";
    let commands = vec![
        command("tables", tables_help, tables()),
        command("collect", "collect data guided by a collection guide", collect()),
        command("record-fast", "record the game with every picture that the system hands over, for a few seconds (docs/recordings.md)", record_fast()),
        command("replay-live", "play a recording to LeafPeek as if the game ran, and tell how fast LeafPeek was (docs/recordings.md)", replay_live()),
        command(
            "messages",
            "tell how many of the messages for EXP, mesos and items LeafPeek misses, by a fast recording (docs/recordings.md)",
            vec![Argument::place("recording", Count::One, "a fast recording's name in the data folder, or its folder")],
        ),
        command("label", "view recorded frames and write or check their labels, on a page on this computer", label()),
        command("minimap-font", "learn the full minimap title's letters from recordings whose titles you name", minimap_font()),
        command("description-font", "learn the bold letters of item descriptions' names from pictures that name their own item", description_font()),
        command("build-templates", "Build the status bar's templates from labelled frames", build_templates()),
        command("learn-pictures", "add the pictures of items to the table of pictures, from the names beside them in recorded NPC shops (docs/items.md)", learn_pictures()),
        command("cut-pointer-hand", "cut the pictures of the mouse pointer's hand from recordings, in every form the game draws it", cut_pointer_hand()),
        command("readme-pictures", "make the README's pictures of LeafPeek (docs/screenshots/README.md)", readme_pictures()),
    ];
    Parser::new("leafpeek-dev", "leafpeek-dev", "", vec![Argument::commands("command", "command", true, commands)])
}
