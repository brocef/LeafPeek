//! LeafPeek whose terminal or console window is closed, as a program of its own. `browser-app` stands for `run`: it stops in the same way, and looks at no screen.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::process::{Child, Command, Stdio};

use common::{Folder, asked, free_port, is_served, when};

const PLUGIN_ON: &str = r#"{"type": "turn", "plugin": "debugger", "on": true}"#;
const SETTING: &str = r#"{"type": "setting", "owner": "core", "name": "item_icons", "value": false}"#;

/// Ended with the test, also when that fails.
struct Ends(Child);

impl Drop for Ends {
    fn drop(&mut self) {
        _ = self.0.kill();
        _ = self.0.wait();
    }
}

/// The words for `leafpeek`, at a port that is free.
fn words() -> (Vec<String>, u16) {
    let port = free_port();
    (["browser-app", "--share", "127.0.0.1:9", "--port", &port.to_string()].map(str::to_owned).to_vec(), port)
}

fn log(folder: &Folder) -> String {
    std::fs::read_to_string(folder.0.join("browser-app/logs/core.log")).unwrap_or_default()
}

/// Waits until it serves its page, and sends what has to be saved at the end.
fn begin(folder: &Folder, port: u16) {
    when("the page is not served", || is_served(port).then_some(()));
    assert!(asked(port, "POST /send", PLUGIN_ON).0.contains("204"));
    when("the plugin does not start", || log(folder).contains("the plugin debugger started").then_some(()));
    assert!(asked(port, "POST /send", SETTING).0.contains("204"));
}

fn all_is_saved(folder: &Folder) {
    when("LeafPeek did not shut down in order", || log(folder).contains(" INFO host.host: LeafPeek shut down\n").then_some(()));
    let settings = std::fs::read_to_string(folder.0.join("browser-app/settings/core.yaml")).unwrap();
    assert!(settings.contains("item_icons: false"), "{settings}");
    let log = log(folder);
    assert!(log.contains("the plugin debugger ended (shut down)") && !log.contains("ended forcibly"), "{log}");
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
    let (folder, (words, port)) = (Folder::new(), words());
    let mut command = Command::new(env!("CARGO_BIN_EXE_leafpeek"));
    let mut app = Ends(
        command
            .args(words)
            .env("LEAFPEEK_DATA", &folder.0)
            .envs(system::keep_out::for_a_program())
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );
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
    let (folder, (words, port)) = (Folder::new(), words());
    let line = format!("trap '' HUP; exec '{}' {}", env!("CARGO_BIN_EXE_leafpeek"), words.join(" "));
    let mut command = Command::new("/bin/sh");
    let mut app = Ends(
        command
            .args(["-c", &line])
            .env("LEAFPEEK_DATA", &folder.0)
            .envs(system::keep_out::for_a_program())
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );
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
    use std::os::windows::process::CommandExt;
    const CREATE_NO_WINDOW: u32 = 0x0800_0000;
    let (folder, (words, port)) = (Folder::new(), words());
    let mut command = Command::new(env!("CARGO_BIN_EXE_leafpeek"));
    let command = command.args(words).env("LEAFPEEK_DATA", &folder.0).stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).creation_flags(CREATE_NO_WINDOW);
    let mut app = Ends(command.spawn().unwrap());
    begin(&folder, port);
    let asked = Command::new("taskkill.exe").args(["/PID", &app.0.id().to_string()]).creation_flags(CREATE_NO_WINDOW).output().unwrap();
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
    let (folder, (words, port)) = (Folder::new(), words());
    let name = format!("leafpeek-closing-{}.exe", std::process::id());
    let program = folder.0.join(&name);
    std::fs::copy(env!("CARGO_BIN_EXE_leafpeek"), &program).unwrap();
    let mut window =
        Ends(Command::new("conhost.exe").arg(&program).args(words).env("LEAFPEEK_DATA", &folder.0).envs(system::keep_out::for_a_program()).stdin(Stdio::null()).spawn().unwrap());
    begin(&folder, port);
    let closed = Command::new("taskkill.exe").args(["/IM", &name]).output().unwrap();
    assert!(closed.status.success(), "{}", String::from_utf8_lossy(&closed.stderr));
    all_is_saved(&folder);
    window.0.wait().unwrap();
}

/// Whoever ends LeafPeek by force leaves its lock file behind, which blocks nobody.
#[test]
fn a_leafpeek_that_was_killed_does_not_block_the_next_one() {
    let folder = Folder::new();
    let begin = || {
        let (words, port) = words();
        let mut command = Command::new(env!("CARGO_BIN_EXE_leafpeek"));
        let app = Ends(
            command
                .args(words)
                .env("LEAFPEEK_DATA", &folder.0)
                .envs(system::keep_out::for_a_program())
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .unwrap(),
        );
        when("the page is not served", || is_served(port).then_some(()));
        app
    };
    drop(begin()); // killed
    drop(begin());
}
