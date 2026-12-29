//! `cargo dev replay-live` as a whole: the real program plays a made recording to the real `leafpeek run`, with its plugins as programs of their own.
//!
//! How fast it is depends on the computer, so nothing here goes by that. The rules of the game that it plays are tried on a made clock (`replay_live/game/tests.rs`).
#![allow(clippy::unwrap_used, clippy::expect_used)]

use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::Arc;

use files::Disk;
use frames::recording::{Folder as How, Writer};
use frames::{Local, Program, Tools};
use system::{GameWindow, Rect, Size};

struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let path = std::env::temp_dir().canonicalize().unwrap().join(format!("leafpeek-test-{name}-{}", std::process::id()));
        std::fs::create_dir_all(path.join("temporary")).unwrap();
        Self(path)
    }

    fn names(&self, below: &str) -> Vec<String> {
        let mut names: Vec<_> = std::fs::read_dir(self.0.join(below)).unwrap().map(|one| one.unwrap().file_name().to_string_lossy().into_owned()).collect();
        names.sort();
        names
    }

    fn runs(&self, words: &[&str]) -> Output {
        self.command("replay-live", words)
    }

    fn command(&self, name: &str, words: &[&str]) -> Output {
        let mut command = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev"));
        for variable in ["TMPDIR", "TEMP", "TMP"] {
            command.env(variable, self.0.join("temporary"));
        }
        command.arg(name).args(words).env("LEAFPEEK_DATA", self.0.join("data")).output().unwrap()
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

/// 60 pictures a second for a second and a half, with three levels one after the other. Every third picture equals the one before.
fn record(path: &Path) {
    let drawing = Size { width: 1024, height: 768 };
    let screen = Rect { x: 0.0, y: 0.0, width: 1024.0, height: 768.0 };
    let window = GameWindow { id: 7, owner: String::new(), title: String::new(), screen, drawing, frame: None };
    let local = || Local { written: "2026-12-28T18:00:00+01:00".to_owned(), stamp: String::new(), microsecond: 0 };
    let program = Program { version: "0.4.0".to_owned(), platform: "mac".to_owned(), os: "a test".to_owned() };
    let tools = Tools { files: Arc::new(Disk), log: engine::Log::default(), clock: Arc::new(|| 0.0), local: Arc::new(local), program: Arc::new(program) };
    let mut writer = Writer::new(&tools, path, "", Some(0.0), How::New).unwrap();
    writer.window_found(&window, Some(0.0)).unwrap();
    for number in 0..90 {
        let time = f64::from(number) / 60.0;
        if number % 3 == 2 {
            writer.unchanged(time, Some(0.02)).unwrap();
            continue;
        }
        let picture = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/bar-level-{:03}-own-mac.png", 1 + number / 30));
        writer.packed(std::fs::read(picture).map_err(|error| error.to_string()), time, &window, Some(0.02)).unwrap();
    }
    writer.close().unwrap();
}

#[test]
fn a_recording_is_played_to_leafpeek_and_nothing_is_left_behind() {
    let folder = Folder::new("replay");
    record(&folder.0.join("data/recordings/made"));
    let ran = folder.runs(&["made", "--setting=-1", "--handover", "fixed:3"]);
    let said = String::from_utf8_lossy(&ran.stdout).into_owned();
    assert!(ran.status.success(), "{said}\n{}", String::from_utf8_lossy(&ran.stderr));
    for words in ["60 different pictures in 1.5 s, and 60.7 a second came", "Setting -1, handover 3 ms, speed 1", "  Read: ", "to the engine's state: middle", "The same in both: "]
    {
        assert!(said.contains(words), "{words} is not in:\n{said}");
    }
    // Both runs took the pictures for a game that is played
    assert!(said.contains("event game_window_found 1") && said.contains("event stint_started 1") && said.contains(" sessions 1"), "{said}");
    assert!(!said.contains("Read: 0.0 pictures"), "{said}");
    assert_eq!((folder.names("temporary"), folder.names("data"), folder.names("data/recordings")), (Vec::new(), vec!["recordings".to_owned()], vec!["made".to_owned()]));
}

#[test]
fn what_is_no_recording_is_refused_before_anything_starts() {
    let folder = Folder::new("refused");
    for words in [&["missing"][..], &["missing", "--setting", "30"], &["missing", "--speed", "0"], &["missing", "--plugins", "x"]] {
        let ran = folder.runs(words);
        assert!(!ran.status.success() && ran.stdout.is_empty(), "{words:?}");
    }
    assert_eq!(folder.names("temporary"), Vec::<String>::new());
}

/// The setting `data_folder` names one that is not there. Looking for a recording in it makes nothing.
#[test]
fn a_recording_s_name_alone_makes_no_data_folder() {
    let folder = Folder::new("no-data");
    let elsewhere = folder.0.join("elsewhere");
    std::fs::create_dir_all(folder.0.join("data/settings")).unwrap();
    std::fs::write(folder.0.join("data/settings/core.yaml"), format!("data_folder: '{}'\n", elsewhere.display())).unwrap();
    for command in ["replay-live", "messages"] {
        let ran = folder.command(command, &["missing"]);
        assert!(!ran.status.success() && String::from_utf8_lossy(&ran.stderr).contains("no recording of this name"), "{command}");
        assert!(!elsewhere.exists(), "{command}");
    }
}
