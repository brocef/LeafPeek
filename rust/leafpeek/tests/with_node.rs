//! `leafpeek run` with plugins that are one file in JavaScript, which it starts with Node. These tests need Node 24, as the web work does. Without it those that start one look at
//! nothing, and say so. tests/node/plugin-in-node.test.mjs has what the kit's program does by itself.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::Ordering;

use common::{Folder, PATIENCE, Run, asked, run, when};
use types::Json;

/// The folder of the first Node on this computer's PATH that is new enough.
fn node() -> Option<PathBuf> {
    let name = if cfg!(windows) { "node.exe" } else { "node" };
    let is_new = |folder: &PathBuf| {
        let said = Command::new(folder.join(name)).arg("--version").output().ok()?;
        String::from_utf8(said.stdout).ok()?.trim().strip_prefix('v')?.split('.').next()?.parse::<u32>().ok().filter(|major| *major >= 24)
    };
    let found = std::env::split_paths(&std::env::var_os("PATH")?).filter(|folder| folder.join(name).is_file()).find(|folder| is_new(folder).is_some());
    if found.is_none() {
        // Written past the test program, which shows what is printed only of a test that fails. `cargo dev test` looks for these words
        let line = format!("LOOKED AT NOTHING: {}, since no folder of PATH has Node 24\n", std::thread::current().name().unwrap_or("a test"));
        std::io::stderr().write_all(line.as_bytes()).unwrap();
    }
    found
}

/// The words of a run in which this is the only folder with programs. Windows' own part of the environment goes along, without which Node does not start.
fn words(node: &Path) -> Vec<String> {
    let system = std::env::var("SystemRoot").map(|folder| format!("SystemRoot={folder}"));
    let name = if cfg!(windows) { "Path" } else { "PATH" };
    system.into_iter().chain([format!("{name}={}", node.display()), "run".to_owned(), "--port".to_owned(), "0".to_owned()]).collect()
}

fn plugin(folder: &Folder, file: &str, name: &str, code: &str) {
    let text = format!("/* leafpeek-plugin\nname: {name}\ntitle: The {name}\nversion: 1.0.0\nkit: 1\nevents: [game_window_found]\nreads: []\ntables: [items]\n*/\n{code}");
    write(folder, file, &text);
}

fn write(folder: &Folder, file: &str, text: &str) {
    let plugins = folder.0.join("plugins");
    std::fs::create_dir_all(&plugins).unwrap();
    std::fs::write(plugins.join(file), text).unwrap();
}

fn started(folder: &Path, node: &Path) -> (Run, u16) {
    let words = words(node);
    let run = run(folder, &words.iter().map(String::as_str).collect::<Vec<_>>());
    run.lines.recv_timeout(PATIENCE).unwrap();
    let line = run.lines.recv_timeout(PATIENCE).unwrap();
    (run, line.trim().rsplit(':').next().unwrap().parse().unwrap())
}

fn ended(run: Run) {
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// This plugin as the page has it.
fn shown(port: u16, name: &str) -> Option<Json> {
    let view = Json::parse(&asked(port, "GET /view", "").1).unwrap();
    view.get("plugins").and_then(Json::list).unwrap().iter().find(|plugin| plugin.get("name").and_then(Json::text) == Some(name)).cloned()
}

/// What its panel shows, once this stands in it.
fn panel(port: u16, name: &str, wanted: &str) -> String {
    let mut last = String::new();
    let begun = std::time::Instant::now();
    loop {
        let panel = shown(port, name).and_then(|plugin| plugin.get("panel").map(Json::written)).unwrap_or_default();
        if panel.contains(wanted) {
            return panel;
        }
        last = if panel.is_empty() { last } else { panel };
        assert!(begun.elapsed() < PATIENCE, "{name} never shows {wanted}: {last}");
        std::thread::yield_now();
    }
}

fn log(folder: &Folder, name: &str) -> String {
    std::fs::read_to_string(folder.0.join("logs").join(name)).unwrap_or_default()
}

/// Counts the drawings, so that a test sees that it goes on.
const COUNTS: &str = "export default ({ draw }) => { let times = 0; draw(() => [{ type: \"notice\", text: `drawn ${(times += 1)}` }]); };";

/// The number behind "drawn".
fn drawn(port: u16) -> u32 {
    let panel = panel(port, "counts", "drawn ");
    let rest = panel.split("drawn ").nth(1).unwrap();
    rest.split(|letter: char| !letter.is_ascii_digit()).next().unwrap().parse().unwrap()
}

/// The plugin that counts draws again and again from now on.
fn goes_on(port: u16) {
    let before = drawn(port);
    when("the other plugin stands still", || (drawn(port) >= before + 3).then_some(()));
}

#[test]
fn the_examples_draw_and_what_a_plugin_prints_is_in_its_log() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    let examples = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../examples/plugins");
    for file in ["kill-counter.js", "price-watch.js"] {
        write(&folder, file, &std::fs::read_to_string(examples.join(file)).unwrap());
    }
    let code = r#"console.log("begun");
export default ({ on, draw, where, version, items }) => {
  let found = 0;
  on("game_window_found", () => { found += 1; });
  draw(({ values }) => [{ type: "notice", text: `${where} ${version} ${items.npcPrice("Brown Skullcap")} ${found} ${typeof process}` }]);
};"#;
    plugin(&folder, "with a space é.js", "tells", code);
    let (run, port) = started(&folder.0, &node);
    assert!(panel(port, "kill_counter", "Kills").contains(r#""value": {"number": 0}"#));
    panel(port, "tells", &format!("program {} 300 1 undefined", env!("CARGO_PKG_VERSION")));
    for name in ["kill_counter", "price_watch", "tells"] {
        let its = shown(port, name).unwrap();
        assert_eq!((its.get("on").and_then(Json::truth), its.get("problem").and_then(Json::text)), (Some(true), Some("")), "{name}");
    }
    ended(run);
    let its = log(&folder, "plugins/tells.log");
    assert!(its.contains("| begun\n") && its.contains("ended (shut down)"), "{its}");
    let settings = std::fs::read_to_string(folder.0.join("settings/plugins/price_watch.yaml")).unwrap();
    assert!(settings.contains("most: 5000"), "{settings}");
}

/// Party Quester, which comes with LeafPeek, is such a file too. It stands among the others as before, and is no stranger's.
#[test]
fn leafpeek_s_own_plugin_that_is_a_file_draws() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    let (run, port) = started(&folder.0, &node);
    let view = when("Party Quester draws nothing", || {
        let view = Json::parse(&asked(port, "GET /view", "").1).unwrap();
        let its = view.get("plugins")?.list()?.get(2)?;
        (its.get("name")?.text()? == "party_quester" && its.get("web_panel")?.list()?.len() > 1).then_some(view)
    });
    let its = &view.get("plugins").and_then(Json::list).unwrap()[2];
    let text = |name: &str| its.get(name).and_then(Json::text).unwrap();
    assert_eq!((text("title"), text("from"), text("problem"), its.get("on")), ("Party Quester", "leafpeek", "", Some(&Json::Bool(true))));
    ended(run);
    assert!(log(&folder, "plugins/party_quester.log").contains("ended (shut down)"));
}

/// The Debugger is such a file too, and is off at first. Without a picture it has nothing to show, and the page does not tell that from no drawing: what it draws is in its books
/// (`plugins/test/debugger-book.test.ts`).
#[test]
fn the_debugger_runs_once_it_is_turned_on() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    let (run, port) = started(&folder.0, &node);
    assert_eq!(shown(port, "debugger").unwrap().get("on"), Some(&Json::Bool(false)));
    assert!(asked(port, "POST /send", r#"{"type": "turn", "plugin": "debugger", "on": true}"#).0.contains("204"));
    let its = when("the Debugger does not start", || {
        let its = shown(port, "debugger").filter(|its| its.get("on").and_then(Json::truth) == Some(true));
        its.filter(|_| log(&folder, "plugins/debugger.log").contains("started (LeafPeek"))
    });
    assert_eq!((its.get("from").and_then(Json::text), its.get("problem").and_then(Json::text)), (Some("leafpeek"), Some("")));
    ended(run);
    let its = log(&folder, "plugins/debugger.log");
    assert!(its.contains("ended (shut down)") && its.matches("started (LeafPeek").count() == 1, "{its}");
}

#[test]
fn without_node_leafpeek_s_own_plugin_that_is_a_file_is_off_and_the_others_run() {
    let folder = Folder::new();
    let (run, port) = started(&folder.0, &folder.0.join("empty"));
    let its = when("Party Quester stays on", || shown(port, "party_quester").filter(|its| its.get("on").and_then(Json::truth) == Some(false)));
    let why = "Party Quester is off: it needs Node 24, and no folder of PATH has a Node. Install it and start LeafPeek again";
    assert_eq!(its.get("problem").and_then(Json::text), Some(why));
    // The Debugger is off at first, and says why it stays so once the player turns it on
    let said = |its: &Json| (its.get("on").and_then(Json::truth), its.get("problem").and_then(Json::text).unwrap().to_owned());
    assert_eq!(said(&shown(port, "debugger").unwrap()), (Some(false), String::new()));
    assert!(asked(port, "POST /send", r#"{"type": "turn", "plugin": "debugger", "on": true}"#).0.contains("204"));
    let its = when("the Debugger says nothing", || shown(port, "debugger").map(|its| said(&its)).filter(|(_, problem)| !problem.is_empty()));
    assert_eq!(its, (Some(false), why.replace("Party Quester", "Debugger")));
    for name in ["market_analyzer", "progression_tracker"] {
        let its = when("another plugin draws nothing", || shown(port, name).filter(|its| its.get("panel").is_some_and(|panel| *panel != Json::Null)));
        assert_eq!((its.get("on"), its.get("problem").and_then(Json::text)), (Some(&Json::Bool(true)), Some("")), "{name}");
    }
    ended(run);
}

#[test]
fn plugins_that_go_wrong_disturb_nobody() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    plugin(&folder, "counts.js", "counts", COUNTS);
    plugin(&folder, "ends.js", "ends", r#"export default ({ draw }) => draw(() => Function("return this")().process.exit(3));"#);
    plugin(&folder, "hangs.js", "hangs", "export default ({ draw }) => draw(() => { for (;;) ; });");
    // By a way round the kit: no JSON, a list, a drawing that is none, a line without an end that is longer than a message may be
    let code = r#"const { writeSync } = Function("return this")().process.getBuiltinModule("node:fs");
export default ({ draw }) => { for (const line of ["nonsense", "[1]", '{"type": "draw", "panel": 5}', "x".repeat(2_500_000)]) writeSync(1, `${line}\n`); draw(() => [{ type: "notice", text: "still here" }]); };"#;
    plugin(&folder, "nonsense.js", "nonsense", code);
    plugin(
        &folder,
        "prints.js",
        "prints",
        r#"export default ({ draw }) => draw(() => { console.log('{"type": "draw", "shapes": [], "panel": []}'); return [{ type: "notice", text: "printed" }]; });"#,
    );
    plugin(&folder, "fails.js", "fails", r#"export default () => { throw new Error("at the start"); };"#);
    let (run, port) = started(&folder.0, &node);
    panel(port, "nonsense", "still here");
    panel(port, "prints", "printed");
    assert!(panel(port, "fails", "Error: at the start").contains(r#""tone": "bad""#));
    when("the end of a plugin is not told", || shown(port, "ends")?.get("problem")?.text()?.contains("stopped").then_some(()));
    goes_on(port);
    assert_eq!(shown(port, "fails").unwrap().get("problem").and_then(Json::text), Some(""));
    ended(run);
    assert!(log(&folder, "plugins/ends.log").contains("crashed: stopped with exit code 3"));
    assert!(log(&folder, "plugins/hangs.log").contains("ended forcibly"));
    assert!(log(&folder, "plugins/fails.log").contains("| Error: at the start\n"));
    assert!(log(&folder, "plugins/counts.log").contains("ended (shut down)"));
}

#[test]
fn a_file_that_cannot_be_used_is_told_and_the_others_run() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    plugin(&folder, "counts.js", "counts", COUNTS);
    write(&folder, "newer.js", "/* leafpeek-plugin\nname: newer\ntitle: Newer\nversion: 1.0.0\nkit: 2\nreads: []\n*/");
    write(&folder, "no-manifest.js", "export default () => {};");
    write(&folder, "._counts.js", "what a Mac writes beside a file");
    plugin(&folder, "other.js", "counts", COUNTS);
    plugin(&folder, "stand-in.js", "debugger", COUNTS);
    let (run, port) = started(&folder.0, &node);
    goes_on(port);
    assert!(shown(port, "newer").is_none());
    ended(run);
    let core = log(&folder, "core.log");
    for (file, why) in [
        ("newer.js", "cannot be used: the manifest: the plugin needs a newer LeafPeek: it says \"kit: 2\", and this one has 1\n"),
        ("no-manifest.js", "cannot be used: the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin\n"),
        ("other.js", "has the same name, counts\n"),
        ("stand-in.js", "is not started: LeafPeek has one of its own with the name debugger. Give yours another\n"),
    ] {
        assert!(core.lines().any(|line| line.contains(&format!("{file} ")) && format!("{line}\n").ends_with(why)), "{file}: {core}");
    }
    assert!(!core.contains("._counts.js"), "{core}");
}

/// The page's one line on why this plugin is off, with these folders on PATH.
fn off(folder: &Folder, node: &Path) -> String {
    plugin(folder, "counts.js", "counts", COUNTS);
    let (run, port) = started(&folder.0, node);
    // It is on until Node has answered
    let its = when("the plugin stays on", || shown(port, "counts").filter(|its| its.get("on").and_then(Json::truth) == Some(false)));
    ended(run);
    assert!(!folder.0.join("plugin-data/counts").exists(), "it was started");
    its.get("problem").and_then(Json::text).unwrap().to_owned()
}

#[test]
fn without_node_a_plugin_is_off_and_its_page_says_why() {
    let folder = Folder::new();
    assert_eq!(off(&folder, &folder.0.join("empty")), "The counts is off: it needs Node 24, and no folder of PATH has a Node. Install it and start LeafPeek again");
}

/// Puts a script in Node's place.
#[cfg(unix)]
fn made_up(folder: &Path, script: &str) {
    use std::os::unix::fs::PermissionsExt;

    std::fs::write(folder.join("node"), format!("#!/bin/sh\n{script}\n")).unwrap();
    std::fs::set_permissions(folder.join("node"), std::fs::Permissions::from_mode(0o755)).unwrap();
}

/// Puts a program in Node's place that is of no use. Windows starts no script by such a name, so there it is this test's own program, which knows no `--version` and says none.
fn no_use(folder: &Path) {
    #[cfg(unix)]
    made_up(folder, "echo v22.14.0");
    #[cfg(windows)]
    std::fs::copy(std::env::current_exe().unwrap(), folder.join("node.exe")).unwrap();
}

#[test]
fn a_newer_node_is_found_behind_one_that_is_of_no_use() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    let bin = folder.0.join("old");
    std::fs::create_dir(&bin).unwrap();
    no_use(&bin);
    plugin(&folder, "counts.js", "counts", COUNTS);
    let (run, port) = started(&folder.0, Path::new(&std::env::join_paths([&bin, &node]).unwrap()));
    goes_on(port);
    ended(run);
}

#[cfg(unix)]
#[test]
fn leafpeek_starts_without_waiting_for_node() {
    let Some(node) = node() else { return };
    let folder = Folder::new();
    let (bin, answers) = (folder.0.join("slow"), folder.0.join("answers"));
    std::fs::create_dir(&bin).unwrap();
    assert!(Command::new("mkfifo").arg(&answers).status().unwrap().success());
    made_up(&bin, &format!("[ \"$1\" = --version ] && read -r _ < '{}'\nexec '{}' \"$@\"", answers.display(), node.join("node").display()));
    plugin(&folder, "counts.js", "counts", COUNTS);
    let (run, port) = started(&folder.0, &bin);
    assert_eq!(shown(port, "counts").unwrap().get("on").and_then(Json::truth), Some(true));
    assert!(!folder.0.join("plugin-data/counts").exists(), "it was started before Node answered");
    // Opened for both, so that this waits for no reader, and kept, so that nothing is lost before there is one
    let mut answer = std::fs::OpenOptions::new().read(true).write(true).open(&answers).unwrap();
    answer.write_all(b"now\n").unwrap();
    goes_on(port);
    ended(run);
}

/// Of each made-up Node: what it prints, its exit code, and what is said of it.
#[cfg(unix)]
#[test]
fn a_node_that_is_too_old_or_says_nothing_is_named() {
    for (prints, exit, said) in [("v22.14.0", 0, "v22.14.0"), ("hello", 0, "one that does not say its version"), ("v24.0.0", 1, "one that does not say its version")] {
        let folder = Folder::new();
        let bin = folder.0.join("bin of mine");
        std::fs::create_dir(&bin).unwrap();
        made_up(&bin, &format!("echo {prints}\nexit {exit}"));
        let place = Path::new("~").join("bin of mine/node");
        assert_eq!(off(&folder, &bin), format!("The counts is off: it needs Node 24, and the one found, {}, is {said}. Start LeafPeek again with a newer one", place.display()));
    }
}
