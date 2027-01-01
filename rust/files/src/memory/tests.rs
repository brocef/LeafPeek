//! What files in memory ask of the computer. What they hold and what has changed is in `tests/parts.rs`.

use std::cell::{Cell, RefCell};
use std::io::{self, ErrorKind};
use std::path::Path;

use super::{Changed, Memory, NotPut, Now, Parts};
use crate::Files;

type Tried = Result<(), Box<dyn std::error::Error>>;

thread_local! {
    /// Each piece of memory that was asked for, in bytes, and how many more are given: each test has a thread of its own.
    static ASKED: RefCell<Vec<usize>> = const { RefCell::new(Vec::new()) };
    static GIVEN: Cell<usize> = const { Cell::new(usize::MAX) };
}

/// Each time that a file asks for room, with how many bytes, or None when it has that room already.
pub fn asks(bytes: Option<usize>) -> io::Result<()> {
    let Some(bytes) = bytes else { return Ok(()) };
    ASKED.with_borrow_mut(|asked| asked.push(bytes));
    let left = GIVEN.get().checked_sub(1).ok_or(ErrorKind::OutOfMemory)?;
    GIVEN.set(left);
    Ok(())
}

thread_local! {
    /// Bytes that were compared, old ones with new ones.
    static COMPARED: Cell<usize> = const { Cell::new(0) };
}

pub fn compares(bytes: usize) {
    COMPARED.set(COMPARED.get() + bytes);
}

/// Does it with files made anew each time, first with no memory given, then with one piece, and so on until nothing is refused. After each refusal `check` looks at the files. Gives how often it
/// was refused.
fn refused(make: impl Fn() -> io::Result<Memory>, does: impl Fn(&Memory) -> io::Result<()>, check: impl Fn(&Memory) -> Tried) -> Result<usize, Box<dyn std::error::Error>> {
    for given in 0..100 {
        let files = make()?;
        GIVEN.set(given);
        let done = does(&files);
        GIVEN.set(usize::MAX);
        match done {
            Ok(()) => return Ok(given),
            Err(error) if error.kind() == ErrorKind::OutOfMemory => check(&files)?,
            Err(error) => return Err(error.into()),
        }
    }
    Err("it never had enough".into())
}

#[test]
fn a_file_that_grows_never_asks_for_a_large_piece_of_memory() -> Tried {
    let (files, path) = (Memory::new(|| 0.0), Path::new("/a"));
    let page = |number: usize| [number as u8; 4096];
    for number in 0..1000 {
        files.append(path, &page(number))?;
    }
    let mut whole: Vec<u8> = (0..1000).flat_map(page).collect();
    for number in 1000..1300 {
        whole.extend(page(number));
        files.write(path, &whole)?; // as the Market Analyzer grows its database
    }
    let largest = ASKED.with_borrow(|asked| asked.iter().max().copied()).ok_or("nothing was asked for")?;
    assert!((65_536..=1_000_000).contains(&largest), "{largest}");
    assert!(files.read(path)? == whole);
    Ok(())
}

#[test]
fn memory_that_is_refused_leaves_every_file_as_it_was() -> Tried {
    let (a, b, new, root) = (Path::new("/a"), Path::new("/b"), Path::new("/new"), Path::new("/"));
    let (short, long) = ([1; 70_000], [2; 300_000]);
    type Does<'a> = &'a dyn Fn(&Memory) -> io::Result<()>;
    let does: [(&str, usize, Does); 6] = [
        ("write", 3, &|files| files.write(a, &long)),
        ("a new file", 3, &|files| files.write_new_private(new, &long)),
        ("append", 3, &|files| files.append(a, &long)),
        ("take", 3, &|files| files.take(a, long.len(), 0, &long)),
        ("replace", 1, &|files| files.replace(b, a)),
        ("copy", 1, &|files| files.read(b).map(drop)),
    ];
    let make = || {
        let files = Memory::new(|| 0.0);
        files.write(a, &short)?;
        files.write(b, &long)?;
        Ok(files)
    };
    let was = make()?.walk(root);
    for (name, least, does) in does {
        let times = refused(make, does, |files| {
            assert_eq!(files.walk(root), was, "{name}");
            assert!(files.read(a)? == short && files.read(b)? == long, "{name}");
            assert_eq!(files.changed_since(a, 1)?, Changed { all: false, parts: vec![] }, "{name}");
            Ok(())
        })?;
        assert!(times >= least, "{name}: {times}");
    }
    Ok(())
}

#[test]
fn half_a_line_is_never_ended_alone() -> Tried {
    let path = Path::new("/a");
    let make = || {
        let files = Memory::new(|| 0.0);
        files.write(path, &[b'a'; 65_536])?;
        Ok(files)
    };
    let does = |files: &Memory| files.append_line(path, b"line\n");
    let times = refused(make, does, |files| {
        assert_eq!(files.about(path)?.size, 65_536);
        Ok(())
    })?;
    assert!(times >= 3, "{times}");
    let files = make()?;
    does(&files)?;
    assert!(files.read(path)?.ends_with(b"a\nline\n"));
    Ok(())
}

/// What is asked for while this is done.
fn asked_for(does: impl FnOnce() -> io::Result<()>) -> io::Result<Vec<usize>> {
    ASKED.take();
    does()?;
    Ok(ASKED.take())
}

#[test]
fn a_file_s_bytes_leave_64_kb_free_and_a_small_file_takes_no_whole_piece() -> Tried {
    let (files, path) = (Memory::new(|| 0.0), Path::new("/a"));
    let ways: [&dyn Fn() -> io::Result<()>; 4] =
        [&|| files.write(path, &[1; 10]), &|| files.append(path, &[1; 100]), &|| files.append_line(path, &[1; 1000]), &|| files.take(Path::new("/b"), 10, 0, &[1; 10])];
    for (number, way) in ways.iter().enumerate() {
        let asked = asked_for(way)?;
        let (last, before) = asked.split_last().ok_or("nothing was asked for")?;
        assert_eq!(*last, 65_536, "{number}: {asked:?}");
        assert!(before.iter().all(|bytes| *bytes <= 2048), "{number}: {asked:?}");
    }
    let long = asked_for(|| files.write(path, &[1; 65_537]))?;
    assert_eq!(long.iter().filter(|bytes| **bytes == 65_536).count(), 3, "two pieces, and what is left free: {long:?}");
    Ok(())
}

#[test]
fn a_first_piece_that_is_refused_for_its_form_asks_for_nothing() -> Tried {
    let files = Memory::new(|| 0.0);
    for data in [&b""[..], b"abc"] {
        let mut done = Ok(());
        let asked = asked_for(|| {
            done = files.take(Path::new("/a"), 2, 0, data);
            Ok(())
        })?;
        assert!(asked.is_empty() && done.is_err_and(|error| error.kind() == ErrorKind::InvalidInput), "{asked:?}");
    }
    Ok(())
}

const PART: usize = 4096;

/// Parts of a file that is to have `size` bytes, each full of its own number.
fn parts(size: usize, numbers: &[usize]) -> io::Result<Parts> {
    let mut parts = Parts::new(size, numbers.len())?;
    numbers.iter().try_for_each(|number| parts.add(*number, &[*number as u8; PART]))?;
    Ok(parts)
}

fn failed(error: NotPut<io::Error>) -> io::Error {
    match error {
        NotPut::Failed(error) | NotPut::Refused(error) => error,
        NotPut::OtherVersion => io::Error::other("another version"),
    }
}

#[test]
fn memory_that_is_refused_for_changed_parts_leaves_the_file_as_it_was() -> Tried {
    let path = Path::new("/a");
    let make = || {
        let files = Memory::new(|| 0.0);
        files.write(path, &[1; 10 * PART])?;
        Ok(files)
    };
    let was = make()?.walk(Path::new("/"));
    let numbers: Vec<usize> = (9..60).collect();
    let does = |files: &Memory| files.change_parts(path, Some(1), &parts(60 * PART, &numbers)?, |_| Ok(())).map(drop).map_err(failed);
    let times = refused(make, does, |files| {
        assert_eq!(files.walk(Path::new("/")), was);
        assert!(files.read(path)? == [1; 10 * PART]);
        assert_eq!(files.changed_since(path, 1)?, Changed { all: false, parts: vec![] });
        Ok(())
    })?;
    assert!(times >= 9, "the numbers, four pieces that gather, and the file's own: {times}");
    Ok(())
}

#[test]
fn parts_ask_for_all_their_memory_at_once_in_small_pieces_and_for_none_when_there_are_too_many() -> Tried {
    let mut gathers = None;
    let asked = asked_for(|| {
        gathers = Some(Parts::new(100 * PART, 40)?);
        Ok(())
    })?;
    let (bytes, largest) = (asked.iter().sum::<usize>(), asked.iter().max().copied().unwrap_or_default());
    assert!((40 * PART..40 * PART + 100_000).contains(&bytes) && largest == 65_536, "{asked:?}");
    let mut gathers = gathers.ok_or("there is none")?;
    assert!(asked_for(|| (0..40).try_for_each(|number| gathers.add(number, &[0; PART])))?.is_empty());
    let mut done = None;
    assert!(
        asked_for(|| {
            done = Some(Parts::new(100 * PART, 101));
            Ok(())
        })?
        .is_empty()
    );
    assert!(done.is_some_and(|done| done.is_err()));
    Ok(())
}

#[test]
fn a_part_that_was_not_given_is_not_looked_at() -> Tried {
    let (files, path) = (Memory::new(|| 0.0), Path::new("/a"));
    files.write(path, &[1; 1000 * PART])?;
    COMPARED.set(0);
    files.change_parts(path, Some(1), &parts(1001 * PART, &[7, 500, 1000])?, |_| Ok(())).map_err(failed)?;
    assert_eq!(COMPARED.get(), 2 * PART, "the third is new");
    Ok(())
}

#[test]
fn nobody_else_gets_at_the_folder_between_the_last_question_and_the_change() -> Tried {
    let (files, path) = (Memory::new(|| 0.0), Path::new("/a"));
    files.write(path, &[1; PART])?;
    let look = |now: &Now| {
        assert!(files.all.try_lock().is_err());
        assert_eq!(now.walk(Path::new("/")).len(), 1);
        Ok(())
    };
    files.change_parts(path, Some(1), &parts(2 * PART, &[1])?, look).map_err(failed)?;
    assert!(files.all.try_lock().is_ok());
    Ok(())
}
