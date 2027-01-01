//! LeafPeek whose terminal or console window is closed, as a program of its own. `browser-app` stands for `run`: it stops in the same way, and looks at no screen.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::ffi::OsStr;
use std::io::{BufRead, BufReader, Read};
use std::process::{Child, ChildStdout, Command, Stdio};

use common::{Folder, asked, when};

const PLUGIN_ON: &str = r#"{"type": "turn", "plugin": "market_analyzer", "on": true}"#;
const SETTING: &str = r#"{"type": "setting", "owner": "core", "name": "item_icons", "value": false}"#;

/// Ended with the test, also when that fails.
struct Ends(Child);

impl Drop for Ends {
    fn drop(&mut self) {
        _ = self.0.kill();
        _ = self.0.wait();
    }
}

/// The words for `leafpeek` at this port.
fn words(port: u16) -> Vec<String> {
    ["browser-app", "--share", "127.0.0.1:9", "--port", &port.to_string()].map(str::to_owned).to_vec()
}

/// A LeafPeek that serves its page.
struct Started {
    app: Ends,
    port: u16,
    /// Open as long as the test runs: a program whose output nobody takes any more would end for that.
    _said: BufReader<ChildStdout>,
}

/// Starts it with the Market Analyzer turned off, and waits until it says where its page is. The system gives it the port, and it holds it from then on. A port that the test had looked for and given
/// back could be taken by another test before the program has it, and the test would then talk to that one.
fn started(program: impl AsRef<OsStr>, words: &[String], folder: &Folder) -> Started {
    common::turned_off(&folder.0.join("browser-app"), "market_analyzer");
    let mut command = Command::new(program);
    command.args(words).env("LEAFPEEK_DATA", &folder.0).envs(system::keep_out::for_a_program());
    #[cfg(windows)]
    std::os::windows::process::CommandExt::creation_flags(&mut command, 0x0800_0000); // CREATE_NO_WINDOW
    let mut app = Ends(command.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap());
    let mut said = BufReader::new(app.0.stdout.take().unwrap());
    let port = said.by_ref().lines().find_map(|line| line.unwrap().split_once("http://127.0.0.1:")?.1.parse().ok());
    Started { port: port.expect("it ended before it said where its page is"), app, _said: said }
}

fn log(folder: &Folder) -> String {
    std::fs::read_to_string(folder.0.join("browser-app/logs/core.log")).unwrap_or_default()
}

/// Sends what has to be saved at the end.
fn begin(folder: &Folder, port: u16) {
    assert!(asked(port, "POST /send", PLUGIN_ON).0.contains("204"));
    when("the plugin does not start", || log(folder).contains("the plugin market_analyzer started").then_some(()));
    assert!(asked(port, "POST /send", SETTING).0.contains("204"));
}

fn all_is_saved(folder: &Folder) {
    when("LeafPeek did not shut down in order", || log(folder).contains(" INFO host.host: LeafPeek shut down\n").then_some(()));
    let settings = std::fs::read_to_string(folder.0.join("browser-app/settings/core.yaml")).unwrap();
    assert!(settings.contains("item_icons: false"), "{settings}");
    let log = log(folder);
    assert!(log.contains("the plugin market_analyzer ended (shut down)") && !log.contains("ended forcibly"), "{log}");
}

/// The system and the shell can both say that the terminal is gone, and the system can ask every program to end right after, as when the player logs off.
#[cfg(unix)]
#[test]
fn a_closed_terminal_stops_leafpeek_in_order_whatever_the_system_sends_after_it() {
    for after in ["HUP", "TERM"] {
        closed_and_then(after);
    }
}

#[cfg(unix)]
fn closed_and_then(after: &str) {
    let folder = Folder::new();
    let Started { mut app, port, _said } = started(env!("CARGO_BIN_EXE_leafpeek"), &words(0), &folder);
    begin(&folder, port);
    let ask = |how: &str| assert!(Command::new("/bin/kill").args([&format!("-{how}"), &app.0.id().to_string()]).status().unwrap().success());
    ask("HUP");
    ask(after);
    assert_eq!(app.0.wait().unwrap().code(), Some(0), "{after}");
    all_is_saved(&folder);
}

/// Started with `nohup`, LeafPeek outlives its terminal.
#[cfg(unix)]
#[test]
fn a_leafpeek_that_is_to_outlive_its_terminal_does() {
    let folder = Folder::new();
    let line = format!("trap '' HUP; exec '{}' {}", env!("CARGO_BIN_EXE_leafpeek"), words(0).join(" "));
    let Started { mut app, port, _said } = started("/bin/sh", &["-c".to_owned(), line], &folder);
    begin(&folder, port);
    let ask = |how: &str| assert!(Command::new("/bin/kill").args([how, &app.0.id().to_string()]).status().unwrap().success());
    ask("-HUP");
    assert!(asked(port, "GET /view", "").0.contains("200"));
    ask("-TERM");
    assert_eq!(app.0.wait().unwrap().code(), Some(0));
    all_is_saved(&folder);
}

/// Windows asks a program with a window by a message to it when the player logs off, and here by `taskkill` without `/F`. LeafPeek's window for that is never shown, and
/// this LeafPeek has no console window either.
#[cfg(windows)]
#[test]
fn a_leafpeek_without_a_console_window_can_be_asked_to_end() {
    let folder = Folder::new();
    let Started { mut app, port, _said } = started(env!("CARGO_BIN_EXE_leafpeek"), &words(0), &folder);
    begin(&folder, port);
    let asked = Command::new("taskkill.exe").args(["/PID", &app.0.id().to_string()]).output().unwrap();
    assert!(asked.status.success(), "{}", String::from_utf8_lossy(&asked.stderr));
    assert_eq!(app.0.wait().unwrap().code(), Some(0));
    all_is_saved(&folder);
}

/// Opens a console window of its own for a moment. Windows' own `taskkill` without `/F` closes the window as the player does with its cross. The program has a name
/// that no other has, so that no LeafPeek of the player is met.
#[cfg(windows)]
#[test]
#[ignore = "it opens a console window: cargo test -p leafpeek --test closing -- --ignored"]
fn a_closed_console_window_stops_leafpeek_in_order() {
    let folder = Folder::new();
    // Its window takes what it says, so it cannot tell its port. This test is run alone.
    let port = common::free_port();
    let name = format!("leafpeek-closing-{}.exe", std::process::id());
    let program = folder.0.join(&name);
    std::fs::copy(env!("CARGO_BIN_EXE_leafpeek"), &program).unwrap();
    // `start` gives it a console of its own, as a double click does. A console host that is given this test's output instead shows no window and ends at once
    let mut start = Command::new("cmd.exe");
    start.args(["/C", "start", "", "conhost.exe"]).arg(&program).args(words(port)).env("LEAFPEEK_DATA", &folder.0).envs(system::keep_out::for_a_program());
    assert!(start.stdin(Stdio::null()).status().unwrap().success());
    when("the page is not served", || common::is_served(port).then_some(()));
    begin(&folder, port);
    let closed = Command::new("taskkill.exe").args(["/IM", &name]).output().unwrap();
    assert!(closed.status.success(), "{}", String::from_utf8_lossy(&closed.stderr));
    all_is_saved(&folder);
    when("the program did not end", || std::fs::remove_file(&program).ok());
}

/// Whoever ends LeafPeek by force leaves its lock file behind, which blocks nobody.
#[test]
fn a_leafpeek_that_was_killed_does_not_block_the_next_one() {
    let folder = Folder::new();
    let begin = || started(env!("CARGO_BIN_EXE_leafpeek"), &words(0), &folder);
    drop(begin()); // killed
    drop(begin());
}
