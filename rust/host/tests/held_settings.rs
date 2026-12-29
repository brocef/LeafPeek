//! What a settings file goes through while another program has it open, saves it, damages it or deletes it, and while the disk refuses. Follows the tests of these names in
//! tests/test_held_files.py and tests/test_settings.py. Other such lives are the cases "others: ..." and "random" of the books `settings.jsonl.gz` and
//! `host-plugins.jsonl.gz`.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeSet;
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{Files, Memory};
use leafpeek_host::data_folder::data_folder;
use leafpeek_host::given::Pause;
use leafpeek_host::held::{Problem, Shelf, TRIES};
use leafpeek_host::settings::{File, Value, declarations, for_plugin, parse};

mod hooked;
use hooked::{Hook, Hooked};

const PATH: &str = "/settings/plugins/tester.yaml";
const KEPT: &str = "/settings/plugins/tester.broken-20261227-174500.yaml";
const DECLARED: &str = "days: {type: integer, default: 7, minimum: 1, maximum: 30, description: Days.}\ndeals: {type: boolean, default: true, description: Deals.}\n";
const GOOD: &str = "started: false\ndays: 3\ndeals: true\n";
const EDITED: &str = "started: false\ndays: 5\ndeals: true\n";
const DAMAGED: &str = "days: [\n";
const ALWAYS: usize = usize::MAX;

type Doing = Box<dyn FnOnce(&Memory) + Send>;

/// What goes wrong from now on, each for so many calls.
#[derive(Default)]
struct Trouble {
    /// Another program has the file open for itself alone.
    held: usize,
    /// The disk fails when the file is read.
    broken_disk: usize,
    /// Another program has it open for reading, as most do: it can be read, and not replaced.
    not_replaced: usize,
    not_moved: usize,
    /// What another program does at the next pause, and just before the file gets a new name.
    at_pause: Option<Doing>,
    at_move: Option<Doing>,
    /// Holds the file from the next refused replacement on.
    held_after_replacing: bool,
}

/// Whether this call is refused, and one refusal fewer from now on.
fn refused(left: &mut usize) -> bool {
    let now = *left > 0;
    if *left != ALWAYS {
        *left = left.saturating_sub(1);
    }
    now
}

/// A plugin's settings file with the other programs, and the pauses it asked for.
struct One {
    memory: Arc<Memory>,
    trouble: Arc<Mutex<Trouble>>,
    pauses: Arc<Mutex<Vec<f64>>>,
    file: File,
    now: f64,
}

impl One {
    fn new(text: Option<&str>) -> Self {
        Self::made(text, true, false)
    }

    /// Of a plugin that is `on` at first, or that an update turned off once.
    fn made(text: Option<&str>, on: bool, turned_off_once: bool) -> Self {
        let memory = Arc::new(Memory::new(|| 0.0));
        memory.make_folders(Path::new("/settings/plugins")).unwrap();
        let (trouble, pauses) = (Arc::new(Mutex::new(Trouble::default())), Arc::new(Mutex::new(Vec::new())));
        let hook: Hook = {
            let (trouble, memory) = (Arc::clone(&trouble), Arc::clone(&memory));
            Box::new(move |what, path| {
                let mut now = trouble.lock().unwrap();
                let not_allowed = || Err(io::Error::from(ErrorKind::PermissionDenied));
                match what {
                    // One that is not there is refused to nobody
                    "read" if path != Path::new(PATH) || !memory.exists(path) => Ok(()),
                    "read" if refused(&mut now.held) => not_allowed(),
                    "read" if refused(&mut now.broken_disk) => Err(io::Error::other("Input/output error")),
                    "replace" if refused(&mut now.not_replaced) => {
                        if now.held_after_replacing {
                            now.held = ALWAYS;
                        }
                        not_allowed()
                    }
                    "move_new" if refused(&mut now.not_moved) => not_allowed(),
                    "move_new" => {
                        if let Some(doing) = now.at_move.take() {
                            doing(&memory);
                        }
                        Ok(())
                    }
                    _ => Ok(()),
                }
            })
        };
        let files = Arc::new(Hooked { files: Arc::clone(&memory), hook });
        let shelf = Shelf { files, may_not_read: Arc::new(|_, _| false), stamp: Arc::new(|| "20261227-174500".to_owned()) };
        let pause = {
            let (trouble, memory, pauses) = (Arc::clone(&trouble), Arc::clone(&memory), Arc::clone(&pauses));
            Arc::new(move |seconds| {
                pauses.lock().unwrap().push(seconds);
                let doing = trouble.lock().unwrap().at_pause.take();
                if let Some(doing) = doing {
                    doing(&memory);
                }
            })
        };
        let data = parse(DECLARED.as_bytes()).unwrap();
        let (declared, problems) = declarations(&data, Some(data.root), "tester", false);
        assert!(problems.is_empty(), "{problems:?}");
        let file = File::new(Path::new(PATH), "settings/plugins/tester.yaml", "Tester", for_plugin(on, declared), shelf, pause, turned_off_once);
        let one = Self { memory, trouble, pauses, file, now: 1000.0 };
        if let Some(text) = text {
            one.write(text);
        }
        one
    }

    /// A file that was read at the start.
    fn begun(text: &str) -> Self {
        let mut one = Self::new(Some(text));
        assert_eq!(one.open(), [""; 0]);
        one
    }

    /// A file that is held from now on: since the start, or after it was read.
    fn held(text: &str, since_the_start: bool) -> Self {
        let mut one = Self::new(Some(text));
        if !since_the_start {
            one.open();
        }
        one.set_trouble(|now| now.held = ALWAYS);
        if since_the_start {
            one.open();
        }
        one
    }

    fn set_trouble(&self, change: impl FnOnce(&mut Trouble)) {
        change(&mut self.trouble.lock().unwrap());
    }

    fn free(&self) {
        self.set_trouble(|now| *now = Trouble::default());
    }

    fn open(&mut self) -> Vec<String> {
        self.file.open(TRIES, None)
    }

    fn write(&self, text: &str) {
        self.memory.write(Path::new(PATH), text.as_bytes()).unwrap();
    }

    fn delete(&self) {
        self.memory.remove(Path::new(PATH)).unwrap();
    }

    fn days(&mut self, days: i64) -> Vec<String> {
        self.set("days", number(days))
    }

    fn no_deals(&mut self) -> Vec<String> {
        self.set("deals", Value::Bool(false))
    }

    /// Changes a setting as from a page, and gives what is told.
    fn set(&mut self, name: &str, value: Value) -> Vec<String> {
        let (_, told) = self.file.set(name, value.clone());
        assert_eq!(self.file.value(name), Some(&value));
        told
    }

    fn look(&mut self) -> Vec<String> {
        self.now += 1.0;
        self.file.check(self.now).1
    }

    /// Two looks, after which the content of a file is believed.
    fn taken(&mut self) -> Vec<String> {
        assert_eq!(self.look(), [""; 0]);
        self.look()
    }

    fn text(&self) -> String {
        String::from_utf8(self.memory.read(Path::new(PATH)).unwrap()).unwrap()
    }

    /// The settings that the file holds, and that all of them are the ones that hold.
    fn is_saved(&self, started: bool, days: i64, deals: bool) {
        let data = parse(self.text().as_bytes()).unwrap();
        let there = |name: &str| Value::of(data.get(data.value(data.root, name).unwrap()));
        let wanted = [("started", Value::Bool(started)), ("days", number(days)), ("deals", Value::Bool(deals))];
        for (name, value) in wanted {
            assert_eq!((there(name).as_ref(), self.file.value(name)), (Some(&value), Some(&value)), "{name}");
        }
        assert!(self.file.unsaved().is_empty() && !self.file.waits());
    }

    fn unsaved(&self) -> Vec<&str> {
        self.file.unsaved().iter().map(String::as_str).collect()
    }

    fn names(&self) -> BTreeSet<PathBuf> {
        self.memory.list(Path::new("/settings/plugins")).unwrap().into_iter().collect()
    }

    fn alone(&self) -> bool {
        self.names() == BTreeSet::from([PathBuf::from(PATH)])
    }

    fn kept(&self) -> String {
        String::from_utf8(self.memory.read(Path::new(KEPT)).unwrap()).unwrap()
    }

    fn pauses(&self) -> Vec<f64> {
        std::mem::take(&mut *self.pauses.lock().unwrap())
    }
}

fn number(number: i64) -> Value {
    let data = parse(format!("a: {number}").as_bytes()).unwrap();
    Value::of(data.get(data.value(data.root, "a").unwrap())).unwrap()
}

#[test]
fn any_other_error_of_a_file_comes_at_once() {
    let one = One::new(None);
    one.memory.make_folder(Path::new("/settings/folder")).unwrap();
    let shelf = |files: Arc<dyn Files>| Shelf { files, may_not_read: Arc::new(|_, _| false), stamp: Arc::new(String::new) };
    let failing: Hook = Box::new(|_, _| Err(io::Error::other("Input/output error")));
    let broken = shelf(Arc::new(Hooked { files: Arc::clone(&one.memory), hook: failing }));
    let whole = shelf(Arc::clone(&one.memory) as Arc<dyn Files>);
    for (shelf, path) in [(&whole, "/settings/none"), (&whole, "/settings/folder"), (&broken, "/settings/none")] {
        let found = shelf.read(Path::new(path), TRIES, &|_| panic!("no pause: {path}"));
        assert!(matches!(found, Err(Problem::Other(_))), "{found:?}");
    }
}

#[test]
fn a_change_while_the_file_is_held_for_a_moment_is_written() {
    let mut one = One::begun(GOOD);
    one.write(EDITED);
    one.set_trouble(|now| now.held = 2);
    assert_eq!(one.no_deals(), [""; 0]);
    assert_eq!(one.pauses().len(), 2);
    one.is_saved(false, 5, false);
    assert!(one.alone());
}

/// Nor may another program's hold be the reason: the file cannot be read at all, today or tomorrow. What it holds is kept beside the new one.
#[test]
fn a_file_that_the_player_may_not_read_is_kept_beside_the_new_one() {
    let mut one = One::new(Some(GOOD));
    one.set_trouble(|now| now.broken_disk = ALWAYS);
    let told = one.open();
    assert!(told.len() == 1 && told[0].contains("cannot be read") && told[0].contains("using the defaults") && !one.file.held_back(), "{told:?}");
    assert_eq!(one.taken(), [""; 0]);
    assert_eq!(one.text(), GOOD);
    one.days(9);
    assert_eq!(one.kept(), GOOD);
    one.is_saved(true, 9, true);
}

#[test]
fn an_old_file_that_was_held_at_the_start_is_turned_off_once() {
    let old = "# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: true\ndays: 3\ndeals: true\n";
    let mut one = One::made(Some(old), false, true);
    one.set_trouble(|now| now.held = ALWAYS);
    one.open();
    one.free();
    assert_eq!(one.taken(), [""; 0]);
    assert_eq!(one.text(), old.replace("default: true", "default: false").replace("started: true", "started: false"));
    one.is_saved(false, 3, true);
}

/// Where the player keeps the records is never guessed.
#[test]
fn the_data_folder_is_found_in_a_file_held_for_a_moment_and_never_taken_for_the_usual_one() {
    let elsewhere = if cfg!(windows) { "C:/elsewhere" } else { "/elsewhere" }; // a whole path, which on Windows begins with a drive
    for make in [true, false] {
        let memory = Arc::new(Memory::new(|| 0.0));
        memory.make_folders(Path::new("/player/settings")).unwrap();
        memory.write(Path::new("/player/settings/core.yaml"), format!("data_folder: {elsewhere}\n").as_bytes()).unwrap();
        let left = Arc::new(Mutex::new(2));
        let holds = Arc::clone(&left);
        let hook: Hook = Box::new(move |what, _| if what == "read" && refused(&mut holds.lock().unwrap()) { Err(ErrorKind::PermissionDenied.into()) } else { Ok(()) });
        let shelf = Shelf { files: Arc::new(Hooked { files: memory, hook }), may_not_read: Arc::new(|_, _| false), stamp: Arc::new(String::new) };
        let found = || data_folder(Path::new("/player"), Path::new("/home"), &shelf, &(Arc::new(|_| ()) as Pause), make);
        assert_eq!(found().unwrap(), Path::new(elsewhere));
        *left.lock().unwrap() = ALWAYS;
        assert!(matches!(found(), Err(Problem::StillHeld(_, why)) if why.contains("your settings")));
        *left.lock().unwrap() = 0;
        assert_eq!(found().unwrap(), Path::new(elsewhere));
    }
}

#[test]
fn two_changes_while_the_file_is_held_are_both_written_and_the_second_does_not_wait_again() {
    let mut one = One::held(GOOD, false);
    let told = one.no_deals();
    assert!(told.len() == 1 && told[0].contains("open in another program") && told[0].contains("not saved yet"), "{told:?}");
    assert_eq!(one.pauses().len(), TRIES - 1);
    one.days(9);
    assert_eq!((one.unsaved(), one.pauses(), one.text().as_str()), (vec!["days", "deals"], vec![], GOOD));
    one.free();
    assert_eq!(one.look(), [""; 0]);
    one.is_saved(false, 9, false);
}

#[test]
fn a_file_that_was_deleted_after_it_was_held_is_written_with_the_change() {
    let mut one = One::held(GOOD, false);
    one.no_deals();
    one.free();
    one.delete();
    assert_eq!(one.taken(), [""; 0]);
    one.is_saved(false, 3, false);
}

#[test]
fn half_a_save_seen_as_the_hold_ends_is_not_believed() {
    for since_the_start in [true, false] {
        for half in [Some(""), Some(DAMAGED), None] {
            let mut one = One::held(GOOD, since_the_start);
            one.no_deals();
            one.free();
            one.delete();
            if let Some(half) = half {
                one.write(half);
            }
            assert_eq!(one.look(), [""; 0]);
            assert_eq!((one.file.value("started"), one.unsaved()), (Some(&Value::Bool(false)), vec!["deals"]));
            one.write(EDITED); // the editor is done
            assert_eq!(one.taken(), [""; 0]);
            one.is_saved(false, 5, false);
            assert!(one.alone());
        }
    }
}

#[test]
fn a_file_that_is_damaged_when_the_hold_ends_is_set_aside_and_the_change_written() {
    for since_the_start in [true, false] {
        let mut one = One::held(GOOD, since_the_start);
        one.days(9);
        one.free();
        one.write(DAMAGED);
        one.taken();
        assert_eq!((one.kept().as_str(), one.unsaved()), (DAMAGED, vec![]));
        assert!(one.text().contains("days: 9"), "{}", one.text());
    }
}

#[test]
fn another_error_after_the_hold_changes_nothing() {
    for since_the_start in [true, false] {
        let more = format!("{GOOD}extra: 1\n");
        let mut one = One::held(&more, since_the_start);
        one.days(9);
        one.set_trouble(|now| (now.held, now.broken_disk) = (0, ALWAYS));
        assert_eq!(one.taken(), [""; 0]);
        assert_eq!((one.text(), one.unsaved()), (more, vec!["days"]));
        assert!(one.alone());
        one.free();
        one.taken();
        one.is_saved(false, 9, true);
        assert!(one.text().contains("extra: 1"));
    }
}

#[test]
fn a_change_is_written_when_the_damaged_file_it_waited_for_is_deleted() {
    let mut one = One::begun(GOOD);
    one.write(DAMAGED);
    assert!(one.taken()[0].contains("cannot be read"));
    one.set_trouble(|now| now.held = ALWAYS);
    one.days(9);
    one.delete();
    one.free();
    one.taken();
    one.is_saved(false, 9, true);
}

#[test]
fn a_change_after_a_damaged_file_was_deleted_is_written_at_once() {
    let mut one = One::begun(GOOD);
    one.write(DAMAGED);
    one.taken();
    one.delete();
    assert_eq!(one.days(9), [""; 0]);
    one.is_saved(false, 9, true);
}

#[test]
fn a_damaged_file_is_set_aside_at_once_and_one_that_is_not_held_is_never_waited_for() {
    let mut one = One::begun(GOOD);
    one.write(DAMAGED);
    one.no_deals();
    assert_eq!((one.kept().as_str(), one.pauses()), (DAMAGED, vec![]));
    one.is_saved(false, 3, false);
    for text in [None, Some(DAMAGED), Some(GOOD)] {
        let mut one = One::new(text);
        one.open();
        assert!(one.pauses().is_empty(), "{text:?}");
    }
}

#[test]
fn a_damaged_file_that_cannot_be_moved_is_left_and_tried_again() {
    let mut one = One::held(GOOD, false);
    one.days(9);
    one.set_trouble(|now| (now.held, now.not_moved) = (0, ALWAYS));
    one.write(DAMAGED);
    assert_eq!(one.taken(), [""; 0]);
    let told = one.file.finish(None, None);
    assert!(told.len() == 1 && told[0].contains("could not be kept as") && told[0].contains("not saved: days"), "{told:?}");
    assert!(one.text() == DAMAGED && one.alone());
    one.free();
    one.look();
    assert_eq!((one.kept().as_str(), one.unsaved()), (DAMAGED, vec![]));
    assert!(one.text().contains("days: 9"));
}

#[test]
fn a_damaged_file_that_cannot_be_kept_as_a_copy_is_not_written_over() {
    let mut one = One::begun(GOOD);
    one.write(DAMAGED);
    one.set_trouble(|now| now.not_moved = ALWAYS);
    let told = one.days(4);
    assert!(told.len() == 1 && told[0].contains("could not be kept as tester.broken-20261227-174500.yaml") && told[0].ends_with("it was not written"), "{told:?}");
    assert!(one.text() == DAMAGED && one.alone());
    assert_eq!(one.unsaved(), ["days", "deals", "started"]);
}

#[test]
fn a_damaged_file_is_kept_under_the_next_name_when_one_appears_before_the_move() {
    let mut one = One::begun(GOOD);
    one.write(DAMAGED);
    one.set_trouble(|now| now.at_move = Some(Box::new(|files| files.write(Path::new(KEPT), b"other").unwrap())));
    one.days(4);
    assert_eq!(one.kept(), "other");
    assert_eq!(one.memory.read(Path::new("/settings/plugins/tester.broken-20261227-174500-2.yaml")).unwrap(), DAMAGED.as_bytes());
    one.is_saved(false, 4, true);
}

/// What was wrong at an earlier look says nothing of the file that is there now.
#[test]
fn a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before() {
    let mut one = One::begun(GOOD);
    one.set_trouble(|now| (now.broken_disk, now.not_moved) = (ALWAYS, ALWAYS));
    let told = one.no_deals();
    assert!(told[0].contains("it was not written"), "{told:?}");
    one.free();
    assert_eq!(one.days(9), [""; 0]);
    assert!(one.alone());
    one.is_saved(false, 9, false);
}

#[test]
fn a_file_held_for_a_moment_at_the_start_is_read() {
    let mut one = One::new(Some(GOOD));
    one.set_trouble(|now| now.held = 2);
    assert_eq!(one.open(), [""; 0]);
    one.is_saved(false, 3, true);
}

#[test]
fn a_file_that_is_missing_or_damaged_after_it_was_held_at_the_start_counts_as_at_a_start() {
    let mut one = One::held(GOOD, true);
    one.free();
    one.delete();
    assert_eq!(one.taken(), [""; 0]);
    one.is_saved(true, 7, true);
    let mut one = One::held(GOOD, true);
    one.free();
    one.write(DAMAGED);
    let told = one.taken();
    assert!(told.len() == 1 && told[0].contains("using the defaults"), "{told:?}");
    assert!(one.file.value("started") == Some(&Value::Bool(true)) && one.text() == DAMAGED);
}

#[test]
fn an_empty_file_at_the_start_is_looked_at_twice() {
    let mut one = One::new(Some(""));
    one.set_trouble(|now| now.at_pause = Some(Box::new(|files| files.write(Path::new(PATH), EDITED.as_bytes()).unwrap())));
    assert_eq!(one.open(), [""; 0]);
    one.is_saved(false, 5, true);
}

// At the end

#[test]
fn the_last_write_is_tried_as_often_as_any_other() {
    let mut one = One::held(GOOD, false);
    one.days(9);
    one.set_trouble(|now| (now.held, now.not_replaced) = (0, 2));
    assert_eq!(one.file.finish(None, None), [""; 0]);
    one.is_saved(false, 9, true);
}

#[test]
fn at_the_end_a_file_that_is_just_being_written_is_left_alone() {
    let mut one = One::held(GOOD, false);
    one.days(9);
    one.free();
    one.write("");
    let memory = Arc::clone(&one.memory);
    let told = one.file.finish(None, Some(&|| memory.write(Path::new(PATH), EDITED.as_bytes()).unwrap()));
    assert!(told.len() == 1 && told[0].contains("just being changed") && told[0].contains("not saved: days"), "{told:?}");
    assert!(one.text() == EDITED && one.alone());
}

#[test]
fn at_the_end_the_two_looks_are_a_moment_apart_and_another_error_is_named() {
    let mut one = One::held(GOOD, false);
    one.days(9);
    one.free();
    one.pauses();
    assert_eq!(one.file.finish(None, None), [""; 0]);
    assert!(matches!(one.pauses().as_slice(), [moment] if *moment > 0.0));
    let mut one = One::held(GOOD, false);
    one.days(9);
    one.set_trouble(|now| (now.held, now.broken_disk) = (0, ALWAYS));
    let told = one.file.finish(None, None);
    assert!(told[0].contains("Input/output error") && !told[0].contains("open in another program"), "{told:?}");
    assert_eq!(one.text(), GOOD);
}

// Between two tries to put the new file in its place

#[test]
fn an_edit_saved_between_two_tries_is_taken_in() {
    for refused in [1, 2] {
        let mut one = One::begun(GOOD);
        one.set_trouble(|now| {
            now.not_replaced = refused;
            now.at_pause = Some(Box::new(|files| files.write(Path::new(PATH), EDITED.as_bytes()).unwrap()));
        });
        let told = one.no_deals();
        assert!(told.len() == 1 && told[0].contains("was changed by another program") && told[0].contains("tries again"), "{told:?}");
        assert_eq!((one.text().as_str(), one.unsaved()), (EDITED, vec!["days", "deals"]));
        one.free();
        assert_eq!(one.taken(), [""; 0]);
        one.is_saved(false, 5, false);
        assert!(one.alone());
    }
}

#[test]
fn what_another_program_has_half_written_between_two_tries_is_left_alone() {
    for half in ["", "days: ["] {
        let mut one = One::begun(GOOD);
        one.set_trouble(|now| {
            now.not_replaced = 1;
            now.at_pause = Some(Box::new(move |files| files.write(Path::new(PATH), half.as_bytes()).unwrap()));
        });
        one.no_deals();
        assert!(one.text() == half && one.alone());
        assert_eq!(one.look(), [""; 0]); // one look is not enough
        one.write(EDITED);
        assert_eq!(one.taken(), [""; 0]);
        one.is_saved(false, 5, false);
    }
}

/// What it holds is not known then.
#[test]
fn a_file_held_at_the_look_before_a_try_is_not_replaced() {
    let mut one = One::begun(GOOD);
    one.set_trouble(|now| (now.not_replaced, now.held_after_replacing) = (1, true));
    let told = one.no_deals();
    assert!(told.len() == 1 && told[0].contains("open in another program"), "{told:?}");
    assert_eq!((one.text().as_str(), one.unsaved()), (GOOD, vec!["days", "deals", "started"]));
}

#[test]
fn a_file_deleted_between_two_tries_is_made_again() {
    let mut one = One::begun(GOOD);
    one.set_trouble(|now| {
        now.not_replaced = 1;
        now.at_pause = Some(Box::new(|files| files.remove(Path::new(PATH)).unwrap()));
    });
    assert_eq!(one.no_deals(), [""; 0]);
    one.is_saved(false, 3, false);
}
