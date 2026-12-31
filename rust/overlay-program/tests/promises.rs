//! What the overlay's program promises a player: where it listens, which files it reads and changes, what it opens, and that it goes on where version 0.4.0 stopped.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod made;

use std::collections::BTreeSet;
use std::io;
use std::net::{Ipv4Addr, TcpListener};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};

use files::{About, Disk, Files, Hold, Kind, Open};
use made::page::{PAGE, Page, code_in};
use made::{Folder, Game, Given, PATIENCE, buttons, run, run_on, words};
use overlay_program::NAMELESS;
use system::{GameWindow, WindowFinder};

const WORDS: [&str; 4] = ["--page", PAGE, "--port", "0"];
const VIEW: &str = r##"{"scale": 1, "picture": [1366, 768], "text_size": 1.0, "plugins": [{"name": "tracker", "title": "Tracker", "on": true, "problem": "", "panel": [{"type": "text", "text": "a line"}], "shapes": []}]}"##;

/// The disk, with every path noted that somebody asks it for. Each method is written out: one that is left to the trait would go past the notes.
#[derive(Debug, Default)]
struct Noting {
    asked: Mutex<BTreeSet<PathBuf>>,
    changed: Mutex<BTreeSet<PathBuf>>,
    removed: Mutex<BTreeSet<PathBuf>>,
}

impl Noting {
    fn reads<'a>(&self, path: &'a Path) -> &'a Path {
        self.asked.lock().unwrap().insert(path.to_owned());
        path
    }

    fn changes<'a>(&self, path: &'a Path) -> &'a Path {
        self.changed.lock().unwrap().insert(path.to_owned());
        self.reads(path)
    }
}

impl Files for Noting {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        Disk.read(self.reads(path))
    }
    fn read_start(&self, path: &Path, most: usize) -> io::Result<Vec<u8>> {
        Disk.read_start(self.reads(path), most)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.write(self.changes(path), data)
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.write_new_private(self.changes(path), data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        Disk.append(self.changes(path), data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>> {
        Disk.open(self.changes(path), anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        Disk.append_line(self.changes(path), line)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        Disk.replace(self.changes(from), self.changes(to))
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        Disk.move_new(self.changes(from), self.changes(to))
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.removed.lock().unwrap().insert(path.to_owned());
        Disk.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        Disk.make_folders(self.changes(path))
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        Disk.make_folder(self.changes(path))
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        Disk.remove_folder(self.changes(path))
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        Disk.remove_all(self.changes(path))
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        Disk.list(self.reads(path))
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        Disk.sync(self.reads(path))
    }
    fn sync_folder(&self, folder: &Path) -> io::Result<()> {
        Disk.sync_folder(self.reads(folder))
    }
    fn hold(&self, path: &Path, new: bool) -> io::Result<Hold> {
        Disk.hold(self.changes(path), new)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        Disk.about(self.reads(path))
    }
    fn link(&self, from: &Path, to: &Path) -> io::Result<()> {
        Disk.link(self.reads(from), self.changes(to))
    }
    fn itself(&self, path: &Path) -> io::Result<Kind> {
        Disk.itself(self.reads(path))
    }
    fn names(&self, path: &Path) -> io::Result<u64> {
        Disk.names(self.reads(path))
    }
    fn resolved(&self, path: &Path) -> PathBuf {
        Disk.resolved(self.reads(path))
    }
    fn exists(&self, path: &Path) -> bool {
        Disk.exists(self.reads(path))
    }
    fn is_folder(&self, path: &Path) -> bool {
        Disk.is_folder(self.reads(path))
    }
    fn is_file(&self, path: &Path) -> bool {
        Disk.is_file(self.reads(path))
    }
}

/// Whether the file is one of those that the README and the spec name. `path`: below the LeafPeek folder, with `/`.
fn is_promised(path: &str) -> bool {
    let damaged = path.strip_prefix("overlay-damaged").and_then(|rest| rest.strip_suffix(".json"));
    let numbered = damaged.is_some_and(|number| number.is_empty() || number.strip_prefix('-').is_some_and(|number| number.parse::<u32>().is_ok()));
    // A file while it is written: its name, some letters by chance, and `.tmp`
    let writing = ["overlay.json", "overlay-page.json", "overlay-join.html"].iter().any(|name| {
        let chance = path.strip_prefix('.').and_then(|rest| rest.strip_prefix(name)?.strip_prefix('.')?.strip_suffix(".tmp"));
        chance.is_some_and(|chance| !chance.is_empty() && !chance.contains(['/', '.']))
    });
    let log = path.strip_prefix("logs/overlay.log").is_some_and(|end| ["", ".1", ".2", ".3", ".moving"].contains(&end));
    ["overlay.json", "overlay-page.json", "overlay-join.html"].contains(&path) || numbered || writing || log
}

/// Every file below the folder, by its path with `/`.
fn below(top: &Path, folder: &Path) -> BTreeSet<String> {
    let there = std::fs::read_dir(folder).unwrap().map(|one| one.unwrap().path());
    there.flat_map(|path| if path.is_dir() { below(top, &path) } else { [name(top, &path)].into() }).collect()
}

fn name(top: &Path, path: &Path) -> String {
    let rest = path.strip_prefix(top).unwrap_or_else(|_| panic!("{} is outside the LeafPeek folder", path.display()));
    rest.components().map(|part| part.as_os_str().to_str().unwrap()).collect::<Vec<_>>().join("/")
}

/// The port as the program itself takes it on this computer, and where the system says that it is open: at 127.0.0.1, which no other computer reaches. The tests of the source hold the words of these calls alone, and there
/// is always another way to write one.
#[test]
fn its_own_port_is_open_to_this_computer_alone() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &WORDS, Given { real_ports: true, ..Given::default() });
    let listens = run.listens.recv_timeout(PATIENCE).unwrap();
    assert_eq!(*listens.ip(), Ipv4Addr::LOCALHOST);
    let _page = Page::joins(listens.port(), "code", &code_in(&run.line())); // it is the overlay that listens there
    run.stop_and_tell_the_rest();
}

/// The one connection that the overlay opens by itself while it starts: to the port that it is about to take, to see whether another program has it. Whoever has the port counts it. On Windows no two programs can hold one
/// port, so there it need not ask.
#[test]
fn at_its_start_it_connects_once_with_its_own_port() {
    let folder = Folder::new();
    let taken = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = taken.local_addr().unwrap().port().to_string();
    let (code, _, errors) = run_on(&folder.0, &["--page", PAGE, "--port", &port], Given { real_ports: true, ..Given::default() }).ended();
    assert!(code == 1 && errors.starts_with(&format!("Port {port} is taken")), "{code} {errors}");
    taken.set_nonblocking(true).unwrap(); // the overlay has ended, so whatever it opened is there already
    let mut came = 0;
    loop {
        match taken.accept() {
            Ok(_) => came += 1,
            Err(error) => break assert_eq!(error.kind(), io::ErrorKind::WouldBlock),
        }
    }
    assert_eq!(came, i32::from(!cfg!(windows)));
}

/// Criterion 6 of the spec, all in one run: a damaged `overlay.json`, a joining, settings that are saved, a log that is divided, and both addresses.
#[test]
fn it_listens_here_alone_touches_only_its_own_files_and_opens_only_two_addresses() {
    let folder = Folder::new();
    let put = |name: &str, content: &[u8]| {
        std::fs::create_dir_all(folder.0.join(name).parent().unwrap()).unwrap();
        std::fs::write(folder.0.join(name), content).unwrap();
    };
    put("overlay.json", b"{\"places\"");
    put("overlay-damaged.json", b"an earlier one");
    for end in ["", ".1", ".2", ".3"] {
        put(&format!("logs/overlay.log{end}"), format!("the old log{end}\n{}\n", "x".repeat(1024 * 1024 - 20)).as_bytes());
    }
    // What LeafPeek 0.4.0 itself kept, and the overlay has no business with
    put("settings/core.yaml", b"data_folder: /somewhere/else\n");
    put("plugin-data/progression_tracker/sessions.jsonl", b"{}\n");
    let before = below(&folder.0, &folder.0);

    let files = Arc::new(Noting::default());
    let run = run_on(&folder.0, &WORDS, Given { files: files.clone(), ..Given::default() });
    let listens = run.listens.recv_timeout(PATIENCE).unwrap();
    assert_eq!(*listens.ip(), Ipv4Addr::LOCALHOST);
    let join = run.opened.recv_timeout(PATIENCE).unwrap();
    assert!(join.starts_with("file:///") && join.ends_with("/overlay-join.html"), "{join}");
    let mut page = Page::joins(listens.port(), "code", &code_in(&run.line()));
    page.views(VIEW);
    assert_eq!(page.hears().written(), r#"{"type": "text_size", "size": 1.0}"#);
    run.screen.press("Settings");
    run.screen.press("+");
    assert_eq!(page.hears().written(), r#"{"type": "text_size", "size": 1.15}"#);
    run.screen.press("Report issue");
    assert_eq!(run.opened.recv_timeout(PATIENCE).as_deref(), Ok("https://github.com/brocef/LeafPeek/issues"));
    // Until the overlay has ended, and every thread of its own that could open something
    let (opened, listened) = run.stop_and_tell_the_rest();
    assert!(opened.is_empty() && listened.is_empty(), "{opened:?} {listened:?}");

    assert!(folder.text("overlay.json").contains(r#""text_size": 1.15"#), "{}", folder.text("overlay.json"));
    assert_eq!(folder.text("overlay-damaged-2.json"), "{\"places\"");
    assert_eq!(folder.text("overlay-damaged.json"), "an earlier one");
    assert!(folder.text("overlay-page.json").contains(PAGE));
    assert!(folder.text("logs/overlay.log.1").starts_with("the old log\n") && folder.text("logs/overlay.log.3").starts_with("the old log.2\n"));
    assert!(folder.text("logs/overlay.log").contains("LeafPeek's overlay ended"));

    // What is on the disk now, and what was there for a moment
    let new: BTreeSet<_> = below(&folder.0, &folder.0).difference(&before).cloned().collect();
    assert_eq!(new, ["overlay-damaged-2.json", "overlay-page.json"].map(str::to_owned).into());
    let folders = ["", "logs"]; // which are made where they are missing
    for path in &*files.changed.lock().unwrap() {
        let path = name(&folder.0, path);
        assert!(is_promised(&path) || folders.contains(&&*path), "it changes {path:?}");
    }
    // Dividing the log also deletes what a LeafPeek with another setting may have kept of this same log, up to `.20`
    let older: Vec<String> = (4..=20).map(|number| format!("logs/overlay.log.{number}")).collect();
    for path in &*files.removed.lock().unwrap() {
        let path = name(&folder.0, path);
        assert!(is_promised(&path) || older.contains(&path), "it deletes {path:?}");
    }
    let asked = files.asked.lock().unwrap();
    for path in &*asked {
        let path = name(&folder.0, path);
        assert!(is_promised(&path) || folders.contains(&&*path), "it asks for {path:?}");
    }
    for seen in ["overlay.json", "overlay-damaged-2.json", "overlay-page.json", "overlay-join.html", "logs/overlay.log", "logs/overlay.log.moving"] {
        assert!(asked.contains(&folder.0.join(seen)), "{seen:?} went past the notes");
    }
}

#[test]
fn a_file_that_is_not_promised_is_told_apart() {
    for path in ["overlay.json", "overlay-damaged.json", "overlay-damaged-12.json", ".overlay-page.json.a1b2.tmp", "logs/overlay.log.moving"] {
        assert!(is_promised(path), "{path}");
    }
    for path in [
        "",
        "overlay.json.bak",
        "overlay-damaged-x.json",
        ".overlay-page.json.tmp",
        ".core.yaml.a1.tmp",
        "logs/overlay.log.4",
        "logs/core.log",
        "settings/core.yaml",
        "a/overlay.json",
    ] {
        assert!(!is_promised(path), "{path}");
    }
}

/// Criterion 7: the two files as version 0.4.0 wrote them (tests/from_0_4_0/README.md). The key in them is made up.
#[test]
fn a_player_of_0_4_0_keeps_the_places_and_need_not_join_again() {
    let (folder, elsewhere) = (Folder::new(), Folder::new());
    let old = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/from_0_4_0/overlay");
    for name in ["overlay.json", "overlay-page.json"] {
        std::fs::copy(old.join(name), folder.0.join(name)).unwrap();
    }
    std::fs::create_dir(folder.0.join("settings")).unwrap();
    std::fs::write(folder.0.join("settings/core.yaml"), format!("data_folder: {}\n", python::json::repr_text(elsewhere.0.to_str().unwrap()))).unwrap();
    let keys = folder.text("overlay-page.json");

    let run = run(&folder.0, &WORDS);
    let said = run.line();
    assert!(said.starts_with("Share the game on example.org to start.") && !said.contains("#/overlay/"), "{said}");
    let mut page = Page::joins(run.port(), "key", &[7; 32]);
    page.views(VIEW);
    assert_eq!(page.hears().written(), r#"{"type": "text_size", "size": 1.25}"#, "the text size is kept");
    let shapes = run.screen.until("the card is not where it was", |shapes| buttons(shapes, "Tracker").iter().any(|card| (card.x, card.y) == (300.0, 420.0)));
    assert!(!words(&shapes).contains("--join"));
    // Something is saved, and the rest of the file stays as it was
    run.screen.act(system::Action::Fold("tracker".to_owned()));
    run.screen.until("the card is not folded", |shapes| !words(shapes).contains("a line"));
    let (opened, _) = run.stop_and_tell_the_rest();
    assert!(opened.is_empty(), "{opened:?}");

    let saved = folder.text("overlay.json");
    let was = std::fs::read_to_string(old.join("overlay.json")).unwrap();
    assert_eq!(saved, was.replace(r#""folded": ["market"]"#, r#""folded": ["market", "tracker"]"#));
    assert_eq!(folder.text("overlay-page.json"), keys);
    assert!(folder.0.join("logs/overlay.log").is_file());
    assert_eq!(std::fs::read_dir(&elsewhere.0).unwrap().count(), 0, "something lies where `data_folder` points");
}

/// Finds no game until a test lets it.
#[derive(Default)]
struct Later {
    there: AtomicBool,
    looks: Mutex<u32>,
    looked: Condvar,
}

impl Later {
    /// Waits until the overlay looked so many times.
    #[track_caller]
    fn looked_for(&self, times: u32) {
        let (looks, late) = self.looked.wait_timeout_while(self.looks.lock().unwrap(), PATIENCE, |looks| *looks < times).unwrap();
        assert!(!late.timed_out(), "the overlay looked for the game {looks} times alone");
    }
}

impl WindowFinder for Later {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        *self.looks.lock().unwrap() += 1;
        self.looked.notify_all();
        if self.there.load(Ordering::SeqCst) { Game.find_game_window() } else { Ok(None) }
    }

    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>> {
        Ok(Some(window.clone()))
    }
}

/// Criterion 10, for the program; `rust/mac` tells a list without names from one with names (`list::nameless`).
#[test]
fn where_the_system_names_no_program_it_says_so_once_and_goes_on() {
    let folder = Folder::new();
    let windows = Arc::new(Later::default());
    // Its clock goes 1 second with each look at it, so that the overlay soon looks for the window again
    let given = Given { windows: windows.clone(), nameless: Arc::new(|| true), each_look: Some(1.0), ..Given::default() };
    let run = run_on(&folder.0, &WORDS, given);
    assert!(run.line().contains("press Connect the overlay"));
    assert_eq!(run.line(), format!("{NAMELESS}\n"));
    windows.looked_for(4);
    windows.there.store(true, Ordering::SeqCst);
    run.screen.sees("Settings");
    let errors = run.errors.clone();
    assert_eq!(run.stop(), "", "it is said once");
    assert!(!errors.lock().unwrap().contains(NAMELESS));
    assert_eq!(folder.text("logs/overlay.log").matches(NAMELESS).count(), 1);
}

#[test]
fn where_programs_have_names_and_none_is_the_game_it_waits() {
    let folder = Folder::new();
    let windows = Arc::new(Later::default());
    let run = run_on(&folder.0, &WORDS, Given { windows: windows.clone(), each_look: Some(1.0), ..Given::default() });
    run.line();
    windows.looked_for(4);
    windows.there.store(true, Ordering::SeqCst);
    run.screen.sees("Settings");
    assert_eq!(run.stop(), "");
    assert!(!folder.text("logs/overlay.log").contains(NAMELESS));
}
