//! Every command of `leafpeek`, with what it takes and its help. Follows `build_parser` in `leafpeek/cli.py` and the function `_arguments` of each command's
//! module there. The commands that only LeafPeek's own developers use are in `leafpeek-dev`.

use crate::arguments::{Act, Argument, Count, Kind, Parser, Value};

/// The port of the plugins' page.
pub const PAGE_PORT: u16 = 8770;
pub const CHECK_PORT: u16 = 8771;
pub const SHARE_PORT: u16 = 8772;
/// The port at which a page looks for the overlay.
pub const LINK_PORT: u16 = 8773;
const SHARE: &str = "127.0.0.1:8772";
/// The values of `--font-set`.
pub const FONT_SETS: [&str; 3] = ["auto", "crossover", "windows"];

fn font_set() -> Argument {
    let help = "which letters to read the text the operating system draws with, such as names (design section 9): auto, the letters of the computer the \
                pictures come from; crossover, a Mac's; windows, Windows' (default: the font_set setting, auto)";
    Argument { choices: FONT_SETS.to_vec(), ..Argument::option("--font-set", "font_set", Kind::Text, help) }
}

fn port(default: u16, help: &str) -> Argument {
    Argument { default: Value::Whole(default.into()), ..Argument::option("--port", "port", Kind::Whole, help) }
}

/// An option that gives a computer's addresses on the home network.
fn network(count: Count, help: &str) -> Argument {
    Argument { count, act: Act::Add, metavar: Some("ADDRESS"), ..Argument::option("--network", "network", Kind::Text, help) }
}

fn share(help: &str) -> Argument {
    Argument { default: Value::Text(SHARE.to_owned()), ..Argument::option("--share", "share", Kind::Text, help) }
}

fn run() -> Vec<Argument> {
    vec![
        Argument::flag("--overlay", "overlay", "also draw on top of the game what the plugins draw, with the Settings and Hide buttons"),
        port(PAGE_PORT, &format!("the port of the plugins' page on this computer (default {PAGE_PORT})")),
        Argument::flag("--record", "record", "also record everything until it stops (about 300 MB a minute)"),
        // It changes nothing. Older commands and notes have it, from before the page was always shown
        Argument { hidden: true, ..Argument::flag("--page", "page", "") },
        font_set(),
    ]
}

fn overlay() -> Vec<Argument> {
    let page = "draw what this page reads in a browser on this computer, such as https://example.org";
    vec![
        Argument { metavar: Some("ADDRESS"), ..Argument::option("--page", "page", Kind::Text, page) },
        Argument::flag("--join", "join", "with --page: join the page anew, as in another browser or when it does not know this overlay any more"),
        port(LINK_PORT, &format!("with --page: another port than {LINK_PORT}, where a page looks for the overlay (for tests)")),
    ]
}

/// What `read` and `events` take.
fn following() -> Vec<Argument> {
    vec![
        Argument::place("recording", Count::Optional, "a recording's name or path (default: the running game, until Ctrl+C)"),
        Argument::option("--duration", "duration", Kind::Number, "with the running game: stop after this many seconds"),
        font_set(),
    ]
}

fn record() -> Vec<Argument> {
    let rate = Argument::option("--rate", "rate", Kind::Number, "pictures per second, at most 10 (default 4)");
    vec![
        Argument::place("name", Count::One, "the recording's name in the data folder, or a path for it"),
        Argument { default: Value::Whole(4), ..rate },
        Argument::option("--duration", "duration", Kind::Number, "stop after this many seconds (default: until Ctrl+C)"),
        Argument { default: Value::Text(String::new()), ..Argument::option("--note", "note", Kind::Text, "a note stored in the recording's header") },
    ]
}

/// One action of `leafpeek recording`.
fn action(name: &'static str, help: &str, arguments: Vec<Argument>) -> Parser {
    // Python gives these no description of their own
    Parser { listed: help.to_owned(), ..Parser::new(&format!("leafpeek recording {name}"), name, "", arguments) }
}

fn recording() -> Vec<Argument> {
    let what_for = |required| Argument { required, ..Argument::option("--category", "category", Kind::Text, "what it is for, for example level-up or shop") };
    let notes = |default| Argument { default, ..Argument::option("--notes", "notes", Kind::Text, "what it shows") };
    let time = |name, dest| Argument::option(name, dest, Kind::Number, "seconds");
    let task_files = "the repository's tasks folder (default: the one beside this leafpeek package)";
    let folders = "list the collection tasks' results folders in the data folder, with the space each uses, and those with no task file in this checkout";
    let folder = || Argument::option("--task-files", "task_files", Kind::Path, task_files);
    let words = |argument: Argument| Argument { metavar: Some("WORDS"), ..argument };
    let shows = "read what its pictures show, by the words of tasks/words.txt, keep that with the recording, and name the open tasks it may answer; without a \
                 name, read every recording that has a category";
    let find = "name the recordings whose pictures show these words together, those where nobody has looked, and those not read yet; nothing is changed";
    let actions = vec![
        action("info", "summarise a recording", vec![Argument::place("name", Count::One, "a recording's name in the data folder, or a path to it")]),
        action("list", "list the recordings by category", Vec::new()),
        action("moments", "list what happens in a recording, and make an overview picture of it", vec![Argument::place("name", Count::One, "")]),
        action(
            "cut",
            "make a recording of a part of another one; the other one stays",
            vec![
                Argument::place("name", Count::One, "the recording to cut from"),
                Argument::place("new", Count::One, "the new recording's name"),
                Argument { default: Value::Number(0.0), ..time("--start", "start") },
                Argument { required: true, ..time("--end", "end") },
                what_for(true),
                notes(Value::Text(String::new())),
            ],
        ),
        action(
            "describe",
            "change a recording's category and notes, and what rests on it",
            vec![
                Argument::place("name", Count::One, ""),
                what_for(false),
                notes(Value::Missing),
                Argument { metavar: Some("REFERENCE"), ..Argument::option("--needed-by", "needed_by", Kind::Text, "a work item or test that rests on it, one more each time") },
                Argument::flag("--not-needed", "not_needed", "nothing rests on it any more; what did is printed"),
            ],
        ),
        action(
            "shows",
            shows,
            vec![
                Argument::place("name", Count::Optional, "a recording's name in the data folder, or a path to it"),
                words(Argument::option("--add", "add", Kind::Text, "words that you saw in the pictures of --pictures")),
                Argument { metavar: Some("FROM-TO"), ..Argument::option("--pictures", "pictures", Kind::Text, "the pictures' numbers, for example 49-84") },
                words(Argument::option("--not-seen", "not_seen", Kind::Text, "words that you looked for and that are in no picture")),
                folder(),
            ],
        ),
        action(
            "find",
            find,
            vec![
                Argument::place("words", Count::Any, "words of tasks/words.txt that one picture must show together"),
                Argument { metavar: Some("ID"), ..Argument::option("--task", "task", Kind::Text, "search for what this open task needs instead") },
                folder(),
            ],
        ),
        action("task-folders", folders, vec![folder()]),
    ];
    vec![Argument::commands("action", "<action>", true, actions)]
}

fn items() -> Vec<Argument> {
    vec![Argument { metavar: Some("TEXT"), ..Argument::option("--find", "find", Kind::Text, "list the items and maps whose names (or streets) contain the text") }]
}

fn price() -> Vec<Argument> {
    let whole = |name, dest, default, help| Argument { default, ..Argument::option(name, dest, Kind::Whole, help) };
    let stats = "what the description shows as added, the +3 in (6 + 3): STR+3, LUK+10, WeaponDef+5, WATT+2 ...";
    vec![
        Argument::place("name", Count::One, "the equipment's name, as the item table has it (any case)"),
        Argument { count: Count::Some, required: true, metavar: Some("STAT+N"), ..Argument::option("--stats", "stats", Kind::Text, stats) },
        whole("--slots-left", "slots_left", Value::Whole(0), "the description's remaining enhancements (default 0)"),
        Argument::option("--asking", "asking", Kind::WholeWithCommas("_whole"), "the asking price, to judge"),
        Argument { choices: vec!["F", "M"], ..Argument::option("--gender", "gender", Kind::Text, "needed only when the item's versions differ") },
        whole("--id", "id", Value::Missing, "the game's ID, when several pieces of equipment have the name"),
        whole("--days", "days", Value::Whole(7), "how many days of scans to use (default 7)"),
        whole("--good", "good", Value::Whole(-10), "percent at or below which a price is called less than making one"),
        whole("--bad", "bad", Value::Whole(10), "percent at or above which a price is called a bad deal"),
        Argument::option("--data", "data", Kind::Path, "the data folder (default: the one LeafPeek uses)"),
    ]
}

fn doctor() -> Vec<Argument> {
    let save = Argument::option("--save", "save", Kind::Text, "save the captured frame as a recording with this name");
    vec![Argument { metavar: Some("NAME"), ..save }, font_set()]
}

fn browser_check() -> Vec<Argument> {
    let shared = "read from leafpeek browser-share, which keeps the game shared, instead of asking for a new share";
    vec![
        port(CHECK_PORT, &format!("the port of the page on this computer (default {CHECK_PORT})")),
        Argument { default: Value::Whole(20), ..Argument::option("--seconds", "seconds", Kind::Whole, "how long to take pictures (default 20)") },
        Argument::flag("--shared", "shared", shared),
        share(&format!("where leafpeek browser-share runs (default {SHARE})")),
    ]
}

fn browser_share() -> Vec<Argument> {
    vec![
        port(SHARE_PORT, &format!("the port of the page on this computer (default {SHARE_PORT})")),
        network(Count::Some, "also let these computers on the home network read the game's pictures, with no password (docs/displays.md)"),
    ]
}

fn browser_app() -> Vec<Argument> {
    let others = "also let these computers on the home network open the plugins' page, with no password; the computer --share names is let in without being \
                  named (docs/displays.md)";
    vec![
        port(PAGE_PORT, &format!("the port of the plugins' page on this computer (default {PAGE_PORT})")),
        share(&format!("where leafpeek browser-share runs (default {SHARE})")),
        network(Count::Any, others),
    ]
}

fn host_process() -> Vec<Argument> {
    // The limits and defaults of the settings with these names, in leafpeek/host/settings.yaml
    let log = |name, dest, (low, high): (i64, i64), default: i64, what: &str| {
        let help = format!("{what} (a whole number from {low} to {high}; default: {default})");
        Argument { metavar: Some("N"), ..Argument::option(name, dest, Kind::Within(low, high), &help) }
    };
    vec![
        Argument::place("folder", Count::One, "where this player's plugins, learned items and logs are kept"),
        Argument {
            act: Act::Add,
            default: Value::Many(Vec::new()),
            ..Argument::option("--plugins", "plugins", Kind::Text, "a folder with more plugins (may be given more than once)")
        },
        Argument::flag("--browser", "browser", "the pictures come through a browser's screen sharing, whose colours are near but not exact"),
        Argument::flag("--checking", "checking", "read the pictures and start no plugin until the message `S` comes"),
        Argument::flag("--less", "less", "take pictures that hold only what changed (`H`), and say what is needed (`W`)"),
        log("--log-file-kb", "log_file_kb", (10, 102_400), 1024, "kilobytes a log may grow to before a new file is begun"),
        log("--log-files-kept", "log_files_kept", (0, 20), 3, "older parts kept for each log"),
    ]
}

/// The program with all its commands. `version` is said by `--version`.
pub fn program(version: &str) -> Parser {
    let command = |name: &'static str, help: &str, arguments| Parser::new(&format!("leafpeek {name}"), name, help, arguments);
    let commands = vec![
        command("run", "Read the running game, run the plugins and show them on a web page on this computer; --overlay also draws on top of the game", run()),
        command("overlay", "Show on top of the game what a host somewhere else sends on standard input, or with --page what a page in your browser reads", overlay()),
        command("read", "Show the level, EXP, HP, MP, name and job read from the game or a recording", following()),
        command("events", "Show what changes in the game, or in a recording, as it happens", following()),
        command("record", "record the game window to a recording", record()),
        command("recording", "work with recordings (info, list, moments, cut, describe, shows, find, task-folders)", recording()),
        command("items", "the tables of the game's items and maps, and what was seen that they lack", items()),
        command("price", "what a scrolled piece of equipment costs to make from a clean one, from the Market Analyzer's scans", price()),
        command("doctor", "check permissions, the game window and capture", doctor()),
        command(
            "check-rules",
            "scan Python and Rust files for the system functions, packages and commands LeafPeek's rules forbid",
            vec![Argument { kind: Kind::Path, ..Argument::place("folder", Count::One, "the folder to scan") }],
        ),
        command("browser-check", "check what LeafPeek reads from your browser's screen sharing of the game", browser_check()),
        command("browser-share", "share the game from your browser once, for LeafPeek's readers to come and go (docs/displays.md)", browser_share()),
        command("browser-app", "LeafPeek and its plugins, reading the game from leafpeek browser-share (docs/displays.md)", browser_app()),
        command("host-process", "run one player's host, driven through standard input and output (docs/displays.md)", host_process()),
    ];
    let version = Argument { act: Act::Version(format!("leafpeek {version}")), ..Argument::flag("--version", "version", "show program's version number and exit") };
    Parser::new(
        "leafpeek",
        "leafpeek",
        "Read-only analysis of MapleStory Classic World from pictures of the screen.",
        vec![version, Argument::commands("command", "<command>", false, commands)],
    )
}
