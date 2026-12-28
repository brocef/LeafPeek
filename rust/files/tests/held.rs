//! Files that another program really has open, as only Windows refuses them, and files that may only be read.
//!
//! The answers of Python 3.14 for the same states were taken on Windows 11, 2026-12-27: every refusal here is a `PermissionError` there. Where Rust does more than
//! Python, the test says so.
#![cfg(windows)]

use std::fs::{File, OpenOptions};
use std::io;
use std::os::windows::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};

use leafpeek_files::{AsWindows, Disk, Files, kind, windows_number};

type Tried = Result<(), Box<dyn std::error::Error>>;

// What the program that has the file open lets others do with it meanwhile: `dwShareMode` of CreateFileW
const NOTHING: u32 = 0;
const READING: u32 = 1;
const DELETING: u32 = 4;
const ALL: u32 = 7;

const REFUSED: i32 = 5;
const SHARED: i32 = 32;
const LOCKED: i32 = 33;

enum How {
    Open(u32),
    /// Everything is shared, but the whole content is locked.
    Locked,
    /// Nobody has it open; it is marked as one that may only be read.
    ReadOnly,
}

impl How {
    fn take(&self, path: &Path) -> io::Result<Option<File>> {
        let open = |share| OpenOptions::new().read(true).write(true).share_mode(share).open(path);
        Ok(match self {
            Self::Open(share) => Some(open(*share)?),
            Self::Locked => {
                let file = open(ALL)?;
                file.lock()?;
                Some(file)
            }
            Self::ReadOnly => {
                let mut rights = std::fs::metadata(path)?.permissions();
                rights.set_readonly(true);
                std::fs::set_permissions(path, rights)?;
                None
            }
        })
    }
}

/// An empty folder that goes with the test.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> io::Result<Self> {
        let path = std::env::temp_dir().join(format!("leafpeek-held-{}-{name}", std::process::id()));
        Disk.make_folders(&path)?;
        Ok(Self(path))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = Disk.remove_all(&self.0);
    }
}

type Does = fn(&Path, &Path) -> io::Result<()>;

/// What is done to the file `f` in the folder `d`.
const DOES: [(&str, Does); 12] = [
    ("read", |f, _| Disk.read(f).map(drop)),
    ("write", |f, _| Disk.write(f, b"n")),
    ("append", |f, _| Disk.append(f, b"n")),
    ("open and add", |f, _| Disk.open(f, false)?.add(b"n")),
    ("append_line", |f, _| Disk.append_line(f, b"n\n")),
    ("replace it", |f, d| Disk.replace(&d.join("new"), f)),
    ("replace with it", |f, d| Disk.replace(f, &d.join("other"))),
    ("move_new", |f, d| Disk.move_new(f, &d.join("other"))),
    ("remove", |f, _| Disk.remove(f)),
    ("remove_all", |_, d| Disk.remove_all(d)),
    ("about", |f, _| Disk.about(f).map(drop)),
    ("replace its folder", |_, d| Disk.replace(d, &d.with_file_name("moved"))),
];

/// Does each of `DOES` to a file in this state. `wanted` has the numbers of Windows' refusals, 0 where it works. All that differ are told at once.
fn each(name: &str, how: &How, wanted: [i32; 12]) -> Tried {
    let mut differ = Vec::new();
    for (number, ((does, run), wanted)) in DOES.iter().zip(wanted).enumerate() {
        let folder = Folder::new(&format!("{name}-{number}"))?;
        let d = folder.0.join("d");
        let f = d.join("f");
        Disk.make_folder(&d)?;
        Disk.write(&f, b"old")?;
        Disk.write(&d.join("new"), b"new")?;
        let held = how.take(&f)?;
        let found = run(&f, &d);
        drop(held);
        let said = found.as_ref().err().map(|error| (error.raw_os_error().unwrap_or(-1), kind(error)));
        if said != (wanted != 0).then_some((wanted, "PermissionError")) {
            differ.push(format!("{does}: {said:?}, wanted {wanted}"));
        }
        // What was refused has changed nothing, with two exceptions: removing a folder can have removed the other file in it, and a file whose content is locked
        // is emptied before the write is refused. It is so in Python too, and a reason to write beside a file and replace it
        let left: &[u8] = if matches!(how, How::Locked) && *does == "write" { b"" } else { b"old" };
        if found.is_err() && (Disk.read(&f)? != left || *does != "remove_all" && Disk.read(&d.join("new"))? != b"new" || Disk.exists(&d.join("other"))) {
            differ.push(format!("{does}: refused, and yet something was changed"));
        }
    }
    if differ.is_empty() { Ok(()) } else { Err(differ.join("; ").into()) }
}

#[test]
fn a_file_open_for_another_program_alone() -> Tried {
    each("alone", &How::Open(NOTHING), [SHARED, SHARED, SHARED, SHARED, SHARED, REFUSED, SHARED, SHARED, SHARED, SHARED, 0, REFUSED])
}

#[test]
fn a_file_that_others_may_only_read() -> Tried {
    each("reading", &How::Open(READING), [0, SHARED, SHARED, SHARED, SHARED, REFUSED, SHARED, SHARED, SHARED, SHARED, 0, REFUSED])
}

/// Python is refused when it replaces the file; Rust is not. It can be moved away and replaced here though it cannot be read: whoever takes "cannot be read" for
/// "is damaged" loses what it holds.
#[test]
fn a_file_that_others_may_only_delete() -> Tried {
    each("deleting", &How::Open(DELETING), [SHARED, SHARED, SHARED, SHARED, SHARED, 0, 0, 0, 0, 0, 0, REFUSED])
}

/// Python is refused when it replaces the file; Rust is not.
#[test]
fn a_file_with_everything_shared() -> Tried {
    each("shared", &How::Open(ALL), [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, REFUSED])
}

/// Python is refused when it replaces the file; Rust is not.
#[test]
fn a_file_with_its_content_locked() -> Tried {
    each("locked", &How::Locked, [LOCKED, LOCKED, LOCKED, LOCKED, LOCKED, 0, 0, 0, 0, 0, 0, REFUSED])
}

/// Python is refused when it moves the file (and leaves it under both names), or removes it, alone or with its folder; Rust is not.
#[test]
fn a_file_that_may_only_be_read() -> Tried {
    each("read-only", &How::ReadOnly, [0, REFUSED, REFUSED, REFUSED, REFUSED, REFUSED, 0, 0, 0, 0, 0, 0])
}

/// A log that is being written: others can read it, and none can take it for itself, rename it or delete it. As with a file that Python has open.
#[test]
fn a_file_that_is_open_here_is_kept_from_others() -> Tried {
    let folder = Folder::new("open")?;
    let (file, new) = (folder.0.join("core.log"), folder.0.join("new"));
    Disk.write(&new, b"new")?;
    let mut open = Disk.open(&file, false)?;
    open.add(b"one\n")?;
    let number = |done: io::Result<()>| done.err().and_then(|error| error.raw_os_error());
    for share in [NOTHING, READING, DELETING] {
        assert_eq!(number(OpenOptions::new().read(true).share_mode(share).open(&file).map(drop)), Some(SHARED), "sharing {share}");
    }
    assert_eq!(number(Disk.replace(&file, &folder.0.join("core.log.1"))), Some(SHARED));
    assert_eq!(number(Disk.replace(&new, &file)), Some(REFUSED));
    assert_eq!(number(Disk.remove(&file)), Some(SHARED));
    open.add(b"two\n")?;
    assert_eq!((Disk.read(&file)?, open.size()), (b"one\ntwo\n".to_vec(), 8));
    drop(open);
    Disk.replace(&file, &folder.0.join("core.log.1"))?;
    Ok(())
}

/// Python is refused; Rust puts the folder in the place of an empty one, and not in that of one that holds something.
#[test]
fn a_folder_in_the_place_of_another() -> Tried {
    let folder = Folder::new("folders")?;
    let (from, empty, full) = (folder.0.join("from"), folder.0.join("empty"), folder.0.join("full"));
    for one in [&from, &empty, &full] {
        Disk.make_folder(one)?;
    }
    Disk.write(&from.join("a"), b"a")?;
    Disk.write(&full.join("b"), b"b")?;
    assert!(Disk.replace(&from, &full).is_err());
    assert_eq!((Disk.read(&from.join("a"))?, Disk.read(&full.join("b"))?), (b"a".to_vec(), b"b".to_vec()));
    Disk.replace(&from, &empty)?;
    assert_eq!((Disk.read(&empty.join("a"))?, Disk.exists(&from)), (b"a".to_vec(), false));
    Ok(())
}

/// `sorted(path.iterdir())`: Python looks at paths on Windows without regard to upper and lower case.
#[test]
fn a_folder_is_listed_as_python_sorts_on_windows() -> Tried {
    let folder = Folder::new("sorted")?;
    for name in ["b2", "C", "a-x", "B", "a", "a x"] {
        Disk.write(&folder.0.join(name), b"")?;
    }
    let found: Vec<_> = Disk.list(&folder.0)?.iter().filter_map(|path| Some(path.file_name()?.to_string_lossy().into_owned())).collect();
    assert_eq!(found, ["a", "a x", "a-x", "B", "b2", "C"]);
    Ok(())
}

/// The classes of Python for the numbers of Windows that a file can bring, but those that need no word of their own.
#[test]
fn the_numbers_of_windows_have_python_s_classes() {
    let refused = [5, 16, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 65, 82, 83, 108, 132, 158, 167].map(|number| (number, "PermissionError"));
    let missing = [2, 3, 15, 18, 161, 206].map(|number| (number, "FileNotFoundError"));
    let others = [(80, "FileExistsError"), (183, "FileExistsError"), (267, "NotADirectoryError"), (112, "OSError"), (123, "OSError")];
    let wrong: Vec<_> = refused
        .into_iter()
        .chain(missing)
        .chain(others)
        .map(|(number, wanted)| (number, kind(&io::Error::from_raw_os_error(number)), wanted))
        .filter(|one| one.1 != one.2)
        .collect();
    assert!(wrong.is_empty(), "number, found, wanted: {wrong:?}");
}

/// Every number that the stand-in gives for a missing file, a file in the place of a folder and a folder in the place of a file is the one of the real disk.
#[test]
fn the_stand_in_for_windows_answers_as_the_disk() -> Tried {
    type Does = fn(&dyn Files, &Path) -> io::Result<()>;
    let does: [(&str, Does); 32] = [
        ("read a folder", |on, d| on.read(d).map(drop)),
        ("read what is missing", |on, d| on.read(&d.join("none")).map(drop)),
        ("read in a missing folder", |on, d| on.read(&d.join("none").join("a")).map(drop)),
        ("read below a file", |on, d| on.read(&d.join("file").join("a")).map(drop)),
        ("write a folder", |on, d| on.write(d, b"")),
        ("write in a missing folder", |on, d| on.write(&d.join("none").join("a"), b"")),
        ("write below a file", |on, d| on.write(&d.join("file").join("a"), b"")),
        ("write_new_private on a file", |on, d| on.write_new_private(&d.join("file"), b"")),
        ("append to a folder", |on, d| on.append(d, b"a")),
        ("open a folder", |on, d| on.open(d, false).map(drop)),
        ("open anew in a missing folder", |on, d| on.open(&d.join("none").join("a"), true).map(drop)),
        ("append below a file", |on, d| on.append(&d.join("file").join("a"), b"a")),
        ("replace with what is missing", |on, d| on.replace(&d.join("none"), &d.join("b"))),
        ("replace a folder by a file", |on, d| on.replace(&d.join("file"), &d.join("full"))),
        ("replace a full folder", |on, d| on.replace(&d.join("empty"), &d.join("full"))),
        ("replace a file by a folder", |on, d| on.replace(&d.join("empty"), &d.join("file"))),
        ("replace into a missing folder", |on, d| on.replace(&d.join("file"), &d.join("none").join("a"))),
        ("move_new onto a file", |on, d| on.move_new(&d.join("file"), &d.join("full").join("a"))),
        ("move_new of what is missing", |on, d| on.move_new(&d.join("none"), &d.join("b"))),
        ("move_new of a folder", |on, d| on.move_new(&d.join("empty"), &d.join("b"))),
        ("remove a folder", |on, d| on.remove(&d.join("empty"))),
        ("remove what is missing", |on, d| on.remove(&d.join("none"))),
        ("remove below a file", |on, d| on.remove(&d.join("file").join("a"))),
        ("make_folder there already", |on, d| on.make_folder(&d.join("empty"))),
        ("make_folder in a missing one", |on, d| on.make_folder(&d.join("none").join("a"))),
        ("make_folder below a file", |on, d| on.make_folder(&d.join("file").join("a"))),
        ("make_folders on a file", |on, d| on.make_folders(&d.join("file"))),
        ("make_folders below a file", |on, d| on.make_folders(&d.join("file").join("a"))),
        ("remove_folder with something in it", |on, d| on.remove_folder(&d.join("full"))),
        ("remove_folder on a file", |on, d| on.remove_folder(&d.join("file"))),
        ("list a file", |on, d| on.list(&d.join("file")).map(drop)),
        ("about below a file", |on, d| on.about(&d.join("file").join("a")).map(drop)),
    ];
    let make = |on: &dyn Files, d: &Path| -> io::Result<()> {
        on.make_folders(&d.join("empty"))?;
        on.make_folders(&d.join("full"))?;
        on.write(&d.join("full").join("a"), b"a")?;
        on.write(&d.join("file"), b"f")
    };
    let mut differ = Vec::new();
    for (number, (name, run)) in does.iter().enumerate() {
        let folder = Folder::new(&format!("stand-in-{number}"))?;
        let stand_in = AsWindows::new(|| 0.0);
        make(&Disk, &folder.0)?;
        make(&stand_in, &folder.0)?;
        let said = |on: &dyn Files| run(on, &folder.0).err().map(|error| (windows_number(&error), kind(&error)));
        let (disk, other) = (said(&Disk), said(&stand_in));
        if disk != other {
            differ.push(format!("{name}: the disk {disk:?}, the stand-in {other:?}"));
        }
    }
    assert!(differ.is_empty(), "{}", differ.join("\n"));
    Ok(())
}
