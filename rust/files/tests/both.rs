//! The same cases for the files on the disk and for those in memory.

use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};

use leafpeek_files::{Disk, Files, Memory, kind, reason, said};

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Runs a case in an empty folder on the disk, and in one in memory.
fn both(name: &str, case: impl Fn(&dyn Files, &Path) -> Tried) -> Tried {
    let folder = std::env::temp_dir().join(format!("leafpeek-files-{}-{name}", std::process::id()));
    Disk.make_folders(&folder)?;
    let on_disk = case(&Disk, &folder);
    Disk.remove_all(&folder)?;
    on_disk.map_err(|error| format!("on the disk: {error}"))?;
    let (memory, folder) = (Memory::new(|| 1000.0), PathBuf::from("/leafpeek-data"));
    memory.make_folders(&folder)?;
    case(&memory, &folder).map_err(|error| format!("in memory: {error}").into())
}

fn is<T: std::fmt::Debug>(found: io::Result<T>, wanted: ErrorKind) -> Tried {
    match found {
        Err(error) if error.kind() == wanted => Ok(()),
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
        // Windows has other errors for these
        if cfg!(unix) {
            is(files.list(&file), ErrorKind::NotADirectory)?;
            is(files.remove_folder(&file), ErrorKind::NotADirectory)?;
            is(files.make_folders(&file.join("a")), ErrorKind::NotADirectory)?;
            is(files.write(&file.join("a"), b""), ErrorKind::NotADirectory)?;
            is(files.write(folder, b""), ErrorKind::IsADirectory)?;
            is(files.read(folder), ErrorKind::IsADirectory)?;
        }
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
