//! The same cases for the files on the disk, for those in memory, and for those that stand in for Windows' disk.

use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};

#[cfg(unix)]
use leafpeek_files::reason;
use leafpeek_files::{AsWindows, Disk, Files, Memory, Refusal, kind, meant, said, windows_number};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Runs a case in an empty folder on the disk, in one in memory, and in one of a stand-in for Windows.
fn both(name: &str, case: impl Fn(&dyn Files, &Path) -> Tried) -> Tried {
    let folder = std::env::temp_dir().join(format!("leafpeek-files-{}-{name}", std::process::id()));
    Disk.make_folders(&folder)?;
    let on_disk = case(&Disk, &folder);
    Disk.remove_all(&folder)?;
    on_disk.map_err(|error| format!("on the disk: {error}"))?;
    let (memory, folder) = (Memory::new(|| 1000.0), PathBuf::from("/leafpeek-data"));
    memory.make_folders(&folder)?;
    case(&memory, &folder).map_err(|error| format!("in memory: {error}"))?;
    let windows = AsWindows::new(|| 1000.0);
    windows.make_folders(&folder)?;
    case(&windows, &folder).map_err(|error| format!("as on Windows: {error}").into())
}

fn is<T: std::fmt::Debug>(found: io::Result<T>, wanted: ErrorKind) -> Tried {
    match found {
        Err(error) if meant(&error) == wanted => Ok(()),
        other => Err(format!("{other:?} in place of {wanted:?}").into()),
    }
}

fn names(files: &dyn Files, folder: &Path) -> io::Result<Vec<String>> {
    Ok(files.list(folder)?.iter().filter_map(|path| Some(path.file_name()?.to_string_lossy().into_owned())).collect())
}

#[test]
fn a_file_is_written_anew_and_at_its_end() -> Tried {
    both("written", |files, folder| {
        let file = folder.join("a.txt");
        files.write(&file, b"longer")?;
        files.write(&file, b"ab")?;
        files.append(&file, b"cd")?;
        files.append(&folder.join("b.txt"), b"new")?;
        assert_eq!((files.read(&file)?, files.read(&folder.join("b.txt"))?), (b"abcd".to_vec(), b"new".to_vec()));
        let about = files.about(&file)?;
        assert!(!about.folder && about.size == 4 && about.changed > 0.0);
        assert!(files.is_file(&file) && !files.is_folder(&file) && files.is_folder(folder) && !files.is_file(folder));
        Ok(())
    })
}

#[test]
fn the_start_of_a_file_is_no_longer_than_asked() -> Tried {
    both("start", |files, folder| {
        let file = folder.join("a.txt");
        files.write(&file, b"abcd")?;
        for (most, start) in [(0, &b""[..]), (3, b"abc"), (4, b"abcd"), (9, b"abcd")] {
            assert_eq!(files.read_start(&file, most)?, start);
        }
        assert!(files.read_start(folder, 9).is_err());
        is(files.read_start(&folder.join("none"), 9), ErrorKind::NotFound)
    })
}

/// A pipe would let its reader wait, and this device never ends.
#[cfg(unix)]
#[test]
fn the_start_of_what_is_no_regular_file_is_not_read() -> Tried {
    let folder = std::env::temp_dir().join(format!("leafpeek-files-{}-irregular", std::process::id()));
    Disk.make_folders(&folder)?;
    let (pipe, link) = (folder.join("pipe"), folder.join("link"));
    let made = std::process::Command::new("mkfifo").arg(&pipe).status()?;
    std::os::unix::fs::symlink("/dev/zero", &link)?;
    let found = [Disk.read_start(&pipe, 9), Disk.read_start(&link, 9)];
    Disk.remove_all(&folder)?;
    assert!(made.success() && found.iter().all(Result::is_err), "{found:?}");
    Ok(())
}

#[test]
fn a_line_begins_anew_behind_half_a_line() -> Tried {
    both("lines", |files, folder| {
        let file = folder.join("sessions.jsonl");
        files.append_line(&file, b"one\n")?;
        files.append_line(&file, b"two\n")?;
        files.append(&file, b"ha")?;
        files.append_line(&file, b"three\n")?;
        assert_eq!(files.read(&file)?, b"one\ntwo\nha\nthree\n");
        Ok(())
    })
}

#[test]
fn what_is_not_there_is_said_so() -> Tried {
    both("missing", |files, folder| {
        let gone = folder.join("gone");
        is(files.read(&gone), ErrorKind::NotFound)?;
        is(files.about(&gone), ErrorKind::NotFound)?;
        is(files.list(&gone), ErrorKind::NotFound)?;
        is(files.remove(&gone), ErrorKind::NotFound)?;
        is(files.remove_folder(&gone), ErrorKind::NotFound)?;
        is(files.remove_all(&gone), ErrorKind::NotFound)?;
        is(files.write(&gone.join("a"), b""), ErrorKind::NotFound)?;
        is(files.append(&gone.join("a"), b""), ErrorKind::NotFound)?;
        is(files.make_folder(&gone.join("a")), ErrorKind::NotFound)?;
        is(files.replace(&gone, &folder.join("b")), ErrorKind::NotFound)?;
        is(files.move_new(&gone, &folder.join("b")), ErrorKind::NotFound)?;
        assert!(!files.exists(&gone) && names(files, folder)?.is_empty());
        Ok(())
    })
}

#[test]
fn replacing_takes_the_place_and_moving_never_does() -> Tried {
    both("moved", |files, folder| {
        let (a, b, c) = (folder.join("a"), folder.join("b"), folder.join("c"));
        files.write(&a, b"a")?;
        files.write(&b, b"b")?;
        is(files.move_new(&a, &b), ErrorKind::AlreadyExists)?;
        assert_eq!((files.read(&a)?, files.read(&b)?), (b"a".to_vec(), b"b".to_vec()));
        files.replace(&a, &b)?;
        assert_eq!((files.read(&b)?, files.exists(&a)), (b"a".to_vec(), false));
        files.move_new(&b, &c)?;
        assert_eq!((names(files, folder)?, files.read(&c)?), (vec!["c".to_string()], b"a".to_vec()));
        Ok(())
    })
}

#[test]
fn a_private_file_is_only_made_where_there_is_none() -> Tried {
    both("private", |files, folder| {
        let file = folder.join("key");
        files.write_new_private(&file, b"1")?;
        is(files.write_new_private(&file, b"2"), ErrorKind::AlreadyExists)?;
        assert_eq!(files.read(&file)?, b"1");
        Ok(())
    })
}

#[test]
#[cfg(unix)]
fn a_private_file_is_its_owner_s_alone() -> Tried {
    use std::os::unix::fs::PermissionsExt;

    let file = std::env::temp_dir().join(format!("leafpeek-files-{}-rights", std::process::id()));
    Disk.write_new_private(&file, b"1")?;
    let rights = std::fs::metadata(&file)?.permissions().mode() & 0o777;
    Disk.remove(&file)?;
    assert_eq!(rights, 0o600);
    Ok(())
}

#[test]
fn folders_are_made_listed_moved_and_removed() -> Tried {
    both("folders", |files, folder| {
        let (deep, a) = (folder.join("a").join("b").join("c"), folder.join("a"));
        files.make_folders(&deep)?;
        files.make_folders(&deep)?;
        files.write(&deep.join("file"), b"1")?;
        files.write(&folder.join("a-b"), b"2")?; // letter by letter it stands between `a` and what lies in it
        files.make_folder(&folder.join("z"))?;
        is(files.make_folder(&folder.join("z")), ErrorKind::AlreadyExists)?;
        assert_eq!(names(files, folder)?, ["a", "a-b", "z"]);
        assert_eq!(names(files, &a)?, ["b"]);
        is(files.remove_folder(&a), ErrorKind::DirectoryNotEmpty)?;
        files.replace(&a, &folder.join("moved"))?;
        assert_eq!((files.read(&folder.join("moved").join("b").join("c").join("file"))?, files.exists(&a)), (b"1".to_vec(), false));
        files.remove_folder(&folder.join("z"))?;
        files.remove_all(&folder.join("moved"))?;
        assert_eq!(names(files, folder)?, ["a-b"]);
        Ok(())
    })
}

#[test]
fn a_file_is_no_folder() -> Tried {
    both("kinds", |files, folder| {
        let file = folder.join("file");
        files.write(&file, b"")?;
        is(files.make_folders(&file), ErrorKind::AlreadyExists)?;
        is(files.list(&file), ErrorKind::NotADirectory)?;
        is(files.remove_folder(&file), ErrorKind::NotADirectory)?;
        // Windows has other errors for these
        let windows = files.read(folder).is_err_and(|error| windows_number(&error).is_some());
        let one_of = |unix, on_windows| if windows { on_windows } else { unix };
        is(files.make_folders(&file.join("a")), one_of(ErrorKind::NotADirectory, ErrorKind::AlreadyExists))?;
        is(files.write(&file.join("a"), b""), one_of(ErrorKind::NotADirectory, ErrorKind::NotFound))?;
        is(files.write(folder, b""), one_of(ErrorKind::IsADirectory, ErrorKind::PermissionDenied))?;
        is(files.read(folder), one_of(ErrorKind::IsADirectory, ErrorKind::PermissionDenied))?;
        Ok(())
    })
}

#[test]
fn the_page_gets_every_file_below_its_folder() -> Tried {
    let files = Memory::new(|| 5.0);
    files.make_folders(Path::new("/data/logs"))?;
    files.make_folders(Path::new("/database"))?;
    files.write(Path::new("/data/logs/core.log"), b"ab")?;
    files.write(Path::new("/data/z"), b"")?;
    files.write(Path::new("/database/other"), b"")?;
    let found: Vec<_> = files.walk(Path::new("/data")).into_iter().map(|one| (one.path, one.size, one.changed)).collect();
    assert_eq!(found, [("logs/core.log".to_string(), 2, 5.0), ("z".to_string(), 0, 5.0)]);
    assert!(files.walk(Path::new("/none")).is_empty());
    Ok(())
}

#[test]
#[cfg(unix)]
fn an_error_reads_as_in_python() {
    let path = Path::new("/no such/it's");
    let errors = [Disk.read(path), Memory::new(|| 0.0).read(path)].into_iter().filter_map(Result::err);
    let texts: Vec<_> = errors.map(|error| (said(&error, path), reason(&error), kind(&error))).collect();
    let words = "No such file or directory".to_string();
    assert_eq!(
        texts,
        [
            (r#"[Errno 2] No such file or directory: "/no such/it's""#.to_string(), words.clone(), "FileNotFoundError"),
            (r#"[Errno 44] No such file or directory: "/no such/it's""#.to_string(), words, "FileNotFoundError"),
        ]
    );
}

#[test]
fn as_on_windows_a_file_that_another_program_holds_is_refused_with_windows_numbers() -> Tried {
    let (files, folder) = (AsWindows::new(|| 0.0), PathBuf::from("/data"));
    let (file, new) = (folder.join("core.yaml"), folder.join("core.yaml.new"));
    files.make_folders(&folder)?;
    files.write(&file, b"a")?;
    files.write(&new, b"b")?;
    let numbers = |why| {
        files.refuse(&file, Some(why));
        let tried = [files.read(&file).map(drop), files.append(&file, b"b"), files.replace(&new, &file), files.remove(&file), files.replace(&folder, Path::new("/other"))];
        assert!(files.is_file(&file), "it is still there");
        tried.map(|done| done.err().map(|error| (windows_number(&error), kind(&error))))
    };
    let refused = |numbers: [i32; 5]| numbers.map(|number| Some((Some(number), "PermissionError")));
    assert_eq!(numbers(Refusal::Held), refused([32, 32, 32, 32, 5]));
    assert_eq!(numbers(Refusal::Locked), refused([33, 33, 32, 32, 5]));
    assert_eq!(numbers(Refusal::Denied), refused([5; 5]));
    files.refuse(&file, Some(Refusal::Held));
    let error = files.read(&file).err().ok_or("it was read")?;
    // `/` as it stands: a path put together on Windows itself has the other sign
    assert_eq!(said(&error, Path::new("/data/core.yaml")), "[WinError 32] The process cannot access the file because it is being used by another process: '/data/core.yaml'");
    files.refuse(&file, None);
    assert_eq!(files.read(&file)?, b"a");
    files.refuse(&file, Some(Refusal::Locked));
    assert!(files.write(&file, b"new").is_err());
    files.refuse(&file, None);
    assert_eq!(files.read(&file)?, b"", "Windows had emptied it");
    Ok(())
}

#[test]
fn as_on_windows_capital_and_small_letters_are_one_name() -> Tried {
    let (files, folder) = (AsWindows::new(|| 0.0), PathBuf::from("/data"));
    files.make_folders(&folder.join("Plugins"))?;
    for name in ["b", "C", "a", "Z"] {
        files.write(&folder.join("plugins").join(name), name.as_bytes())?;
    }
    assert_eq!(names(&files, &folder.join("PLUGINS"))?, ["a", "b", "C", "Z"], "sorted without regard to the letters' size");
    files.write(&folder.join("plugins/A"), b"new")?;
    assert_eq!((files.read(&folder.join("Plugins/a"))?, names(&files, &folder)?), (b"new".to_vec(), vec!["Plugins".to_string()]));
    is(files.make_folder(&folder.join("PLUGINS")), ErrorKind::AlreadyExists)?;
    files.replace(&folder.join("plugins/a"), &folder.join("plugins/A"))?;
    assert_eq!(names(&files, &folder.join("plugins"))?, ["A", "b", "C", "Z"], "only the spelling changed");
    Ok(())
}

/// As Python gives it, so that `/` and `..` still work behind it.
#[test]
fn a_resolved_path_has_no_sign_of_windows_before_it() {
    let found = Disk.resolved(&std::env::temp_dir().join("not there").join("nor this"));
    assert!(found.is_absolute() && found.ends_with("not there/nor this") && !found.to_string_lossy().starts_with(r"\\?\"), "{found:?}");
}

#[test]
fn a_file_that_stays_open_is_written_at_its_end_and_can_be_read_meanwhile() -> Tried {
    let folder = std::env::temp_dir().join(format!("leafpeek-open-{}", std::process::id()));
    let (memory, windows) = (Memory::new(|| 0.0), AsWindows::new(|| 0.0));
    let on: [&dyn Files; 3] = [&Disk, &memory, &windows];
    for files in on {
        files.make_folders(&folder)?;
        let file = folder.join("core.log");
        files.write(&file, b"old\n")?;
        let mut open = files.open(&file, false)?;
        assert_eq!(open.size(), 4);
        open.add(b"one\n")?;
        files.append(&file, b"another program\n")?;
        open.add(b"two\n")?;
        assert_eq!(files.read(&file)?, b"old\none\nanother program\ntwo\n", "{files:?}");
        drop(open);
        let mut open = files.open(&file, true)?;
        assert_eq!(open.size(), 0);
        open.add(b"new\n")?;
        assert_eq!((files.read(&file)?, open.size()), (b"new\n".to_vec(), 4), "{files:?}");
        drop(open);
        files.remove_all(&folder)?;
        assert!(files.open(&file, false).is_err(), "its folder is gone");
    }
    Ok(())
}

#[test]
fn as_on_windows_a_file_that_is_open_here_is_kept_from_others() -> Tried {
    let (files, file, new) = (AsWindows::new(|| 0.0), PathBuf::from("/logs/core.log"), PathBuf::from("/logs/new"));
    files.make_folders(Path::new("/logs"))?;
    files.write(&new, b"new")?;
    let mut open = files.open(&file, false)?;
    let tried =
        [files.replace(&file, Path::new("/logs/core.log.1")), files.remove(&file), files.remove_all(Path::new("/logs")), files.replace(Path::new("/logs"), Path::new("/other"))];
    assert_eq!(tried.map(|done| done.err().and_then(|error| windows_number(&error))), [Some(32), Some(32), Some(32), Some(5)]);
    assert!(!files.refuse(&file, Some(Refusal::Held)), "another program cannot have it for itself");
    open.add(b"one\n")?;
    files.refuse(&file, Some(Refusal::Locked));
    assert_eq!(open.add(b"two\n").err().and_then(|error| windows_number(&error)), Some(33));
    files.refuse(&file, None);
    assert_eq!(files.read(&file)?, b"one\n");
    drop(open);
    assert!(files.refuse(&file, Some(Refusal::Held)), "nobody has it open any more");
    assert_eq!(files.open(&file, false).err().and_then(|error| windows_number(&error)), Some(32));
    Ok(())
}
