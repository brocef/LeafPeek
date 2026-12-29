//! Ctrl+C while a command reads a recording. Follows `test_ctrl_c_while_reading_a_recording_stops_quietly` in `tests/test_status_bar.py`.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, OnceLock};

use common::{Folder, Given, run_on};
use files::{Disk, Files};
use frames::recording::{Folder as How, Writer};
use frames::{Local, Program, Tools};
use system::{GameWindow, Rect, Size, StopRequests};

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

/// Both say what is counted and what changed, which goes by looks alone. The waits are noted and not waited.
#[test]
fn read_and_events_take_5_pictures_a_second_at_most() {
    for (chosen, seconds) in [("20", 0.2), ("-1", 0.2), ("5", 0.2), ("2", 0.5), ("auto", 0.25)] {
        for command in ["read", "events"] {
            let folder = Folder::new();
            std::fs::create_dir_all(folder.0.join("settings")).unwrap();
            std::fs::write(folder.0.join("settings/core.yaml"), format!("pictures_per_second: {chosen}\n")).unwrap();
            let waits: Arc<Mutex<Vec<f64>>> = Arc::default();
            let noted = waits.clone();
            let given = Given { pause: Some(Arc::new(move |seconds| noted.lock().unwrap().push(seconds))), ..Given::default() };
            let run = run_on(&folder.0, &[command, "--duration", "0.3"], given);
            assert_eq!(run.ended.join().unwrap(), 0, "{}", run.errors.lock().unwrap());
            // From one asking to the next, less the time that the picture took
            let longest = waits.lock().unwrap().iter().copied().fold(0.0, f64::max);
            assert!((seconds - 0.05..=seconds).contains(&longest), "{command} at {chosen}: {longest}");
        }
    }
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

/// `cargo dev record-fast` writes 60 pictures a second, with `unchanged` for one that equals the one before. The commands say the same of them as of every sixth.
#[test]
fn a_recording_with_60_pictures_a_second_is_followed_like_any_other() {
    let folder = Folder::new();
    let window = GameWindow {
        id: 7,
        owner: String::new(),
        title: String::new(),
        screen: Rect { x: 0.0, y: 0.0, width: 1024.0, height: 768.0 },
        drawing: Size { width: 1024, height: 768 },
        frame: None,
    };
    let local = || Local { written: "2026-12-28T18:00:00+01:00".to_owned(), stamp: String::new(), microsecond: 0 };
    let program = Program { version: "0.4.0".to_owned(), platform: "mac".to_owned(), os: "a test".to_owned() };
    let tools = Tools { files: Arc::new(Disk), log: engine::Log::default(), clock: Arc::new(|| 0.0), local: Arc::new(local), program: Arc::new(program) };
    // Three levels, each for a second and a half
    for (name, every) in [("fast", 1), ("slow", 6)] {
        let mut writer = Writer::new(&tools, &folder.0.join("recordings").join(name), "", Some(0.0), How::New).unwrap();
        writer.window_found(&window, Some(0.0)).unwrap();
        for number in (0..270).step_by(every) {
            let time = f64::from(number) / 60.0;
            if every == 1 && number % 3 == 1 {
                writer.unchanged(time, Some(0.01)).unwrap();
                continue;
            }
            let picture = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/bar-level-{:03}-own-mac.png", 1 + number / 90));
            writer.packed(std::fs::read(picture).map_err(|error| error.to_string()), time, &window, Some(0.01)).unwrap();
        }
        writer.close().unwrap();
    }
    let says = |words: &[&str]| {
        let run = run_on(&folder.0, words, Given::default());
        let code = run.ended.join().unwrap();
        assert_eq!((code, run.errors.lock().unwrap().as_str()), (0, ""), "{words:?}");
        run.lines.iter().collect::<String>()
    };
    let info = says(&["recording", "info", "fast"]);
    assert!(info.contains("length: 4.5 s\nframes: 180\n") && info.contains("equal to the one before: 90\n"), "{info}");
    assert!(!says(&["recording", "info", "slow"]).contains("equal to the one before"));
    // Without the times, which can be a tenth of a second apart
    let untimed = |text: String| text.lines().map(|line| line.split_once(" s  ").map_or(line, |(_, rest)| rest).to_owned()).collect::<Vec<_>>();
    for command in ["read", "events"] {
        let (fast, slow) = (untimed(says(&[command, "fast"])), untimed(says(&[command, "slow"])));
        assert!(fast.len() > 2, "{fast:?}");
        assert_eq!(fast, slow, "{command}");
    }
    assert!(says(&["recording", "moments", "fast"]).contains("overview: "));
    let cut = says(&["recording", "cut", "fast", "part", "--start", "1", "--end", "2", "--category", "checking"]);
    assert_eq!(cut, "part: 41 frames\n");
    assert!(says(&["recording", "info", "part"]).contains("equal to the one before: 20\n"));
    assert!(says(&["read", "part"]).lines().count() > 0);
}
