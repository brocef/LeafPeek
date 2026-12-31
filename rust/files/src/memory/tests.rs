//! What files in memory ask of the computer. What they hold and what has changed is in `tests/parts.rs`.

use std::cell::Cell;
use std::io::{self, ErrorKind};
use std::path::Path;

use super::{Changed, Memory};
use crate::Files;

type Tried = Result<(), Box<dyn std::error::Error>>;

thread_local! {
    /// The largest piece of memory that was asked for, and how many more are given: each test has a thread of its own.
    static LARGEST: Cell<usize> = const { Cell::new(0) };
    static GIVEN: Cell<usize> = const { Cell::new(usize::MAX) };
}

/// Each time that a file asks for room, with how many bytes, or None when it has that room already.
pub fn asks(bytes: Option<usize>) -> io::Result<()> {
    let Some(bytes) = bytes else { return Ok(()) };
    LARGEST.set(LARGEST.get().max(bytes));
    let left = GIVEN.get().checked_sub(1).ok_or(ErrorKind::OutOfMemory)?;
    GIVEN.set(left);
    Ok(())
}

/// Does it again and again, with one more piece of memory given each time, until nothing is refused. Gives how often it was refused.
fn refused(mut tries: impl FnMut() -> io::Result<()>, mut after: impl FnMut() -> Tried) -> Result<usize, Box<dyn std::error::Error>> {
    for given in 0..100 {
        GIVEN.set(given);
        let done = tries();
        GIVEN.set(usize::MAX);
        match done {
            Ok(()) => return Ok(given),
            Err(error) if error.kind() == ErrorKind::OutOfMemory => after()?,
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
    assert!((65_536..=1_000_000).contains(&LARGEST.get()), "{}", LARGEST.get());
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
    for (name, least, does) in does {
        let files = Memory::new(|| 0.0);
        files.write(a, &short)?;
        files.write(b, &long)?;
        let was = files.walk(root);
        let times = refused(
            || does(&files),
            || {
                assert_eq!(files.walk(root), was, "{name}");
                assert!(files.read(a)? == short && files.read(b)? == long, "{name}");
                assert_eq!(files.changed_since(a, 1)?, Changed { all: false, parts: vec![] }, "{name}");
                Ok(())
            },
        )?;
        assert!(times >= least, "{name}: {times}");
    }
    Ok(())
}

#[test]
fn half_a_line_is_never_ended_alone() -> Tried {
    let (files, path) = (Memory::new(|| 0.0), Path::new("/a"));
    files.write(path, &[b'a'; 65_536])?;
    let as_it_was = || {
        assert_eq!(files.about(path)?.size, 65_536);
        Ok(())
    };
    assert!(refused(|| files.append_line(path, b"line\n"), as_it_was)? >= 1);
    assert!(files.read(path)?.ends_with(b"a\nline\n"));
    Ok(())
}
