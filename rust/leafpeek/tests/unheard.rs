//! LeafPeek as a program of its own whose output nobody reads any more, as after `leafpeek run 2>&1 | tee x` when Ctrl+C ended `tee`, or when a terminal was
//! closed. `browser-app` stands for `run` here: it prints and ends in the same way, and looks at no screen.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io::{BufRead, BufReader, Read};

use common::{Folder, PATIENCE, asked, when};
use system::{CommandLine, Input, Output, Processes, Program};

#[cfg(windows)]
use leafpeek_windows::processes::WinProcesses as OwnProcesses;
#[cfg(unix)]
use mac::posix::PosixProcesses as OwnProcesses;

/// Ended with the test, also when that fails.
struct Ends(Box<dyn system::Child>);

impl Drop for Ends {
    fn drop(&mut self) {
        _ = self.0.end_all();
        _ = self.0.wait(PATIENCE);
    }
}

fn program(words: &[&str], folder: &Folder) -> Program {
    let mut environment: Vec<_> = std::env::vars_os().filter(|(name, _)| name != "LEAFPEEK_DATA" && name != "LEAFPEEK_DEVELOPMENT").collect();
    environment.push(("LEAFPEEK_DATA".into(), folder.0.clone().into()));
    environment.extend(system::keep_out::for_a_program().map(|(name, folders)| (name.into(), folders)));
    let command = CommandLine::words([env!("CARGO_BIN_EXE_leafpeek")].iter().chain(words));
    Program { environment: Some(environment), input: Input::Nothing, output: Output::Pipe, errors: Output::Pipe, stoppable: true, ..Program::new(command) }
}

/// The port of the page, as soon as the program names it.
fn port(lines: &mut impl BufRead) -> u16 {
    when("the page is not told", || {
        let mut line = String::new();
        assert!(lines.read_line(&mut line).unwrap() > 0, "it ended");
        line.trim().strip_prefix("The plugins are at http://127.0.0.1:").map(|port| port.parse().unwrap())
    })
}

#[test]
fn leafpeek_goes_on_when_nobody_reads_its_output_and_its_log_has_what_it_said() {
    let folder = Folder::new();
    let app = OwnProcesses.start(program(&["browser-app", "--port", "0", "--share", "127.0.0.1:9"], &folder)).unwrap();
    let app = Ends(app);
    let app = &app.0;
    let (mut lines, errors) = (BufReader::new(app.take_output().unwrap()), app.take_errors().unwrap());
    let port = port(&mut lines);
    drop((lines, errors));
    let core = folder.0.join("browser-app/settings/core.yaml");
    let settings = std::fs::read_to_string(&core).unwrap();
    std::fs::write(&core, settings.replace("item_icons: true", "item_icons: perhaps")).unwrap();
    let log = || std::fs::read_to_string(folder.0.join("browser-app/logs/core.log")).unwrap_or_default();
    when("the warning is not in the log", || log().contains(" WARNING host.host: settings/core.yaml").then_some(()));
    assert!(asked(port, "GET /view", "").0.contains("200"), "it still runs");
    app.ask_to_stop().unwrap();
    assert_eq!(app.wait(PATIENCE).unwrap(), Some(0));
    assert!(log().trim_end().ends_with(" INFO host.host: LeafPeek shut down"), "{}", log());
}

/// Started as LeafPeek starts its plugins, on Windows with a console that has no window. Whoever started it keeps its input open, and waits for its end.
#[test]
fn a_leafpeek_that_a_program_started_ends_with_its_error_and_waits_for_nobody() {
    let folder = Folder::new();
    let _held = files::Files::hold(&files::Disk, &folder.0.join("running.lock"), true).unwrap();
    let place = folder.0.to_str().unwrap();
    for (words, code, why) in [(&["host-process", place][..], 1, "LeafPeek already runs with the folder "), (&["items", "--no-such-word"], 2, "usage: ")] {
        let app = Ends(OwnProcesses.start(Program { input: Input::Pipe, stoppable: false, ..program(words, &folder) }).unwrap());
        let _input = app.0.take_input().unwrap();
        assert_eq!(app.0.wait(PATIENCE).unwrap(), Some(code), "{words:?}");
        let mut errors = String::new();
        app.0.take_errors().unwrap().read_to_string(&mut errors).unwrap();
        assert!(errors.starts_with(why) && !errors.contains("Press Return"), "{errors}");
    }
}

#[test]
fn a_command_that_only_prints_ends_quietly_when_nobody_reads_any_more() {
    let folder = Folder::new();
    let items = OwnProcesses.start(program(&["items", "--find", "e"], &folder)).unwrap();
    let mut first = [0];
    items.take_output().unwrap().read_exact(&mut first).unwrap(); // and the rest is closed unread
    let mut errors = String::new();
    items.take_errors().unwrap().read_to_string(&mut errors).unwrap();
    assert_eq!((items.wait(PATIENCE).unwrap(), errors.as_str()), (Some(1), ""));
}

/// The program's own clock gives the time in the name. Windows allows no `:` there, and then the file could not be kept, nor any setting saved.
#[test]
fn settings_that_cannot_be_read_are_kept_under_a_name_that_every_system_allows() {
    let folder = Folder::new();
    let settings = folder.0.join("browser-app/settings");
    std::fs::create_dir_all(&settings).unwrap();
    std::fs::write(settings.join("core.yaml"), "item_icons: [ {").unwrap();
    let app = Ends(OwnProcesses.start(program(&["browser-app", "--port", "0", "--share", "127.0.0.1:9"], &folder)).unwrap());
    let (mut lines, _errors) = (BufReader::new(app.0.take_output().unwrap()), app.0.take_errors().unwrap());
    // The first choice of the player that is to be saved
    let choice = r#"{"type": "setting", "owner": "core", "name": "item_icons", "value": false}"#;
    assert_eq!(asked(port(&mut lines), "POST /send", choice).0, "HTTP/1.0 204 No Content");
    let new = || std::fs::read_to_string(settings.join("core.yaml")).is_ok_and(|text| text.contains("item_icons: false"));
    when("no new file is begun", || new().then_some(()));
    let names = std::fs::read_dir(&settings).unwrap().map(|one| one.unwrap().file_name().into_string().unwrap());
    let kept: Vec<_> = names.filter(|name| name.starts_with("core.broken")).collect();
    let shape = |name: &String| name.chars().map(|letter| if letter.is_ascii_digit() { '0' } else { letter }).collect::<String>();
    assert_eq!(kept.iter().map(shape).collect::<Vec<_>>(), ["core.broken-00000000-000000.yaml"], "{kept:?}");
    app.0.ask_to_stop().unwrap();
    assert_eq!(app.0.wait(PATIENCE).unwrap(), Some(0));
}
