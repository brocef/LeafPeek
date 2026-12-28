//! Ctrl+C while a command reads a recording. Follows `test_ctrl_c_while_reading_a_recording_stops_quietly` in `tests/test_status_bar.py`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, OnceLock};

use common::{Folder, Given, run_on};
use files::{Disk, Files};
use system::StopRequests;

/// The player presses Ctrl+C at the moment in which this picture is taken from the disk.
#[derive(Debug)]
struct Interrupts {
    at: Option<&'static str>,
    asked: OnceLock<&'static AtomicBool>,
    read: Mutex<Vec<String>>,
}

impl StopRequests for Interrupts {
    fn handle(&self, asked: &'static AtomicBool) -> io::Result<()> {
        _ = self.asked.set(asked);
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }
}

impl Files for Interrupts {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        if path.extension().is_some_and(|ending| ending == "png") {
            let name = path.file_name().unwrap().to_string_lossy().into_owned();
            if self.at == Some(name.as_str()) {
                self.asked.get().expect("nobody hears Ctrl+C").store(true, Ordering::SeqCst);
            }
            self.read.lock().unwrap().push(name);
        }
        Disk.read(path)
    }

    common::as_the_disk! {
        fn write(path: &Path, data: &[u8]) -> io::Result<()>;
        fn write_new_private(path: &Path, data: &[u8]) -> io::Result<()>;
        fn append(path: &Path, data: &[u8]) -> io::Result<()>;
        fn open(path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>>;
        fn append_line(path: &Path, line: &[u8]) -> io::Result<()>;
        fn replace(from: &Path, to: &Path) -> io::Result<()>;
        fn move_new(from: &Path, to: &Path) -> io::Result<()>;
        fn remove(path: &Path) -> io::Result<()>;
        fn make_folders(path: &Path) -> io::Result<()>;
        fn make_folder(path: &Path) -> io::Result<()>;
        fn remove_folder(path: &Path) -> io::Result<()>;
        fn remove_all(path: &Path) -> io::Result<()>;
        fn list(path: &Path) -> io::Result<Vec<PathBuf>>;
        fn sync(path: &Path) -> io::Result<()>;
        fn hold(path: &Path, new: bool) -> io::Result<files::Hold>;
        fn about(path: &Path) -> io::Result<files::About>;
    }
}

/// Three pictures of the status bar at different levels, a second apart.
fn record(folder: &Path) {
    let frames = folder.join("recordings/seen/frames");
    std::fs::create_dir_all(&frames).unwrap();
    let mut entries = vec![r#"{"type": "header", "format": 1, "created": "2026-12-20T18:00:00+01:00", "clock": "monotonic", "platform": "mac"}"#.to_owned()];
    for number in 1..=3 {
        let picture = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/bar-level-{number:03}-own-mac.png"));
        std::fs::copy(picture, frames.join(format!("{number:06}.png"))).unwrap();
        let size = r#"{"width": 1366, "height": 768}"#;
        entries.push(format!(
            r#"{{"type": "frame", "t": {number}.0, "window": 7, "geometry": {{"x": 0, "y": 0, "width": 1366, "height": 768}}, "drawing": {size}, "format": "png", "file": "frames/{number:06}.png"}}"#
        ));
    }
    std::fs::write(folder.join("recordings/seen/recording.jsonl"), entries.join("\n") + "\n").unwrap();
}

#[test]
fn ctrl_c_while_a_recording_is_read_stops_quietly() {
    let folder = Folder::new();
    record(&folder.0);
    let ran = |command: &str, at| {
        let disk = Arc::new(Interrupts { at, asked: OnceLock::new(), read: Mutex::default() });
        let run = run_on(&folder.0, &[command, "seen"], Given { files: disk.clone(), stops: disk.clone(), ..Given::default() });
        let code = run.ended.join().unwrap();
        assert_eq!((code, run.errors.lock().unwrap().as_str()), (0, ""), "{command}");
        (run.lines.iter().collect::<String>(), disk.read.lock().unwrap().len())
    };
    for command in ["read", "events"] {
        let (whole, all) = ran(command, None);
        assert!(all == 3 && !whole.contains("stopped"), "{command}: {whole}");
        let (said, read) = ran(command, Some("000002.png"));
        let before = said.strip_suffix("\nstopped.\n").unwrap_or_else(|| panic!("{command}: {said}"));
        assert!(whole.starts_with(before) && whole.len() > before.len(), "{command}: what came before stays\n{whole}\n{said}");
        assert_eq!(read, 2, "{command}: nothing more is read");
    }
}
