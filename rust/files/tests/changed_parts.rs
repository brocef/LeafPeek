//! Changed parts that are put into a file in memory together: the file is the old one or the new one, and what is named as changed is what a write of the whole file would have named.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::convert::Infallible;
use std::io::ErrorKind;
use std::path::Path;

use leafpeek_files::{Changed, Files, Found, Memory, NotPut, Now, Parts};

const PART: usize = 4096;
const PIECE: usize = 65_536;
const FILE: &str = "/data/a";

fn file() -> &'static Path {
    Path::new(FILE)
}

fn folder() -> Memory {
    let files = Memory::new(|| 7.0);
    files.make_folders(Path::new("/data")).unwrap();
    files
}

fn with(bytes: &[u8]) -> Memory {
    let files = folder();
    files.write(file(), bytes).unwrap();
    files
}

/// So many bytes that do not repeat from part to part.
fn bytes(size: usize) -> Vec<u8> {
    (0..size).map(|n| (n % 251 + n / PART) as u8).collect()
}

fn version(files: &Memory) -> Option<u64> {
    files.walk(Path::new("/data")).into_iter().find(|file| file.path == "a").map(|file| file.version)
}

/// These parts of a file that is to be `new`.
fn parts(new: &[u8], numbers: &[usize]) -> Parts {
    let mut parts = Parts::new(new.len(), numbers.len()).unwrap();
    for &number in numbers {
        parts.add(number, &new[number * PART..new.len().min((number + 1) * PART)]).unwrap();
    }
    parts
}

fn anything(_: &Now) -> Result<(), Infallible> {
    Ok(())
}

fn put(files: &Memory, new: &[u8], numbers: &[usize]) -> Result<u64, NotPut<Infallible>> {
    files.change_parts(file(), version(files), &parts(new, numbers), anything)
}

fn kind<E: std::fmt::Debug>(refused: Result<u64, NotPut<E>>) -> ErrorKind {
    match refused {
        Err(NotPut::Failed(error)) => error.kind(),
        other => panic!("{other:?}"),
    }
}

/// Numbers by chance, the same in each run.
struct Chance(u64);

impl Chance {
    fn below(&mut self, most: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) as usize % most
    }
}

/// Beside the folder that gets only parts stands one that gets the whole file each time: both must say the same of every change.
#[test]
fn random_changes_give_the_file_and_the_numbers_that_a_write_of_the_whole_gives() {
    let (files, whole, mut plain, mut chance) = (folder(), folder(), Vec::new(), Chance(20_261_231));
    let (mut grew, mut shrank, mut stayed, mut odd) = (0, 0, 0, 0);
    for round in 0..3000 {
        let mut new: Vec<u8> = plain.clone();
        let size = match chance.below(4) {
            0 => PART * chance.below(40),
            1 => chance.below(40 * PART),
            _ => plain.len(),
        }
        .max(1);
        new.resize(size, chance.below(3) as u8);
        let mut given: Vec<usize> = if size > plain.len() { (plain.len() / PART..size.div_ceil(PART)).collect() } else { vec![] };
        for _ in 0..chance.below(6) {
            let place = chance.below(size);
            new[place] = chance.below(4) as u8; // often the byte that is there
            given.push(place / PART);
        }
        given.push(chance.below(size.div_ceil(PART))); // one that did not change
        given.sort_unstable();
        given.dedup();
        let before = [&files, &whole].map(version);
        assert_eq!(before[0], before[1]);
        let now = put(&files, &new, &given).unwrap();
        whole.write(file(), &new).unwrap();
        assert_eq!([Some(now), version(&files)], [version(&whole); 2], "{round}");
        assert_eq!(files.walk(Path::new("/")), whole.walk(Path::new("/")), "{round}");
        for since in [0, before[0].unwrap_or(0), now.saturating_sub(5), now] {
            assert_eq!(files.changed_since(file(), since).unwrap(), whole.changed_since(file(), since).unwrap(), "{round}");
        }
        assert!(files.read(file()).unwrap() == new, "{round}");
        match size.cmp(&plain.len()) {
            std::cmp::Ordering::Greater => grew += 1,
            std::cmp::Ordering::Less => shrank += 1,
            std::cmp::Ordering::Equal => stayed += 1,
        }
        odd += usize::from(size % PART != 0);
        plain = new;
    }
    assert!([grew, shrank, stayed, odd].iter().all(|times| *times > 300), "{grew} {shrank} {stayed} {odd}");
}

#[test]
fn only_parts_with_other_bytes_are_named_and_the_same_bytes_are_no_change() {
    let old = bytes(3 * PIECE);
    let files = with(&old);
    let before = version(&files).unwrap();
    assert_eq!(put(&files, &old, &[0, 5, 47]).unwrap(), before);
    assert_eq!(files.changed_since(file(), before).unwrap(), Changed { all: false, parts: vec![] });
    let mut new = old;
    for part in [5, 16, 47] {
        new[part * PART + 9] ^= 1;
    }
    let after = put(&files, &new, &[0, 5, 15, 16, 47]).unwrap();
    assert!(after > before && version(&files) == Some(after));
    assert_eq!(files.changed_since(file(), before).unwrap(), Changed { all: false, parts: vec![5, 16, 47] });
    assert!(files.read(file()).unwrap() == new);
}

#[test]
fn a_file_that_was_not_there_is_made_and_an_empty_one_is_there() {
    let (files, new) = (folder(), bytes(PIECE + 2 * PART));
    let all: Vec<usize> = (0..18).collect();
    let made = put(&files, &new, &all).unwrap();
    assert_eq!(files.changed_since(file(), made - 1).unwrap(), Changed { all: true, parts: all.clone() });
    assert_eq!(files.walk(Path::new("/data")), [Found { path: "a".to_owned(), size: new.len() as u64, changed: 7.0, version: made }]);
    let empty = with(b"");
    assert!(matches!(empty.change_parts(file(), None, &parts(&new, &all), anything), Err(NotPut::OtherVersion)));
    put(&empty, &new, &all).unwrap();
    assert!(files.read(file()).unwrap() == new && empty.read(file()).unwrap() == new);
}

#[test]
fn a_file_has_the_time_of_its_last_change() {
    let time = std::sync::Arc::new(std::sync::Mutex::new(7.0));
    let clock = time.clone();
    let files = Memory::new(move || *clock.lock().unwrap());
    files.make_folders(Path::new("/data")).unwrap();
    let changed = || files.walk(Path::new("/data"))[0].changed;
    let mut new = bytes(2 * PART);
    put(&files, &new, &[0, 1]).unwrap();
    assert_eq!(changed(), 7.0);
    *time.lock().unwrap() = 9.0;
    new[PART] ^= 1;
    put(&files, &new, &[1]).unwrap();
    assert_eq!(changed(), 9.0);
}

#[test]
fn what_is_refused_leaves_the_file_as_it_was() {
    let (old, mut new) = (bytes(20 * PART), bytes(23 * PART));
    new[3 * PART] ^= 1;
    let files = with(&old);
    let was = (files.state(Path::new("/")).1, files.read(file()).unwrap());
    let its = version(&files).unwrap();
    let right = [3, 20, 21, 22];
    for other in [None, Some(0), Some(its - 1), Some(its + 1), Some(u64::MAX)] {
        assert!(matches!(files.change_parts(file(), other, &parts(&new, &right), anything), Err(NotPut::OtherVersion)), "{other:?}");
    }
    assert!(matches!(files.change_parts(file(), Some(its), &parts(&new, &right), |_| Err("no")), Err(NotPut::Refused("no"))));
    // A new part is missing: the first, one in the middle, the last, all
    for numbers in [&[3, 21, 22][..], &[3, 20, 22], &[3, 20, 21], &[3]] {
        assert_eq!(kind(put(&files, &new, numbers)), ErrorKind::InvalidInput, "{numbers:?}");
    }
    // Not all have come that were to come
    let mut unfinished = Parts::new(new.len(), 5).unwrap();
    for number in right {
        unfinished.add(number, &new[number * PART..(number + 1) * PART]).unwrap();
    }
    assert_eq!(kind(files.change_parts(file(), Some(its), &unfinished, anything)), ErrorKind::InvalidInput);
    assert!((files.state(Path::new("/")).1, files.read(file()).unwrap()) == was);
    assert_eq!(files.changed_since(file(), its).unwrap(), Changed { all: false, parts: vec![] });
    put(&files, &new, &right).unwrap();
    assert!(files.read(file()).unwrap() == new);
}

/// A part that gets longer is a new one too.
#[test]
fn a_last_part_that_grows_must_be_given() {
    let (old, new) = (bytes(PART + 100), bytes(2 * PART));
    let files = with(&old);
    assert_eq!(kind(put(&files, &new, &[0])), ErrorKind::InvalidInput);
    put(&files, &new, &[1]).unwrap();
    assert!(files.read(file()).unwrap() == new);
}

#[test]
fn a_part_that_does_not_belong_there_is_not_taken() {
    let wrong = |parts: &mut Parts, number: usize, size: usize| assert_eq!(parts.add(number, &vec![1; size]).unwrap_err().kind(), ErrorKind::InvalidInput, "{number} {size}");
    for (size, count) in [(0, 0), (0, 1), (PART, 0), (PART, 2), (PART + 1, 3), (PART, usize::MAX)] {
        assert_eq!(Parts::new(size, count).unwrap_err().kind(), ErrorKind::InvalidInput, "{size} {count}");
    }
    let mut parts = Parts::new(5 * PART + 10, 3).unwrap();
    wrong(&mut parts, 6, PART); // beyond the end
    wrong(&mut parts, usize::MAX, PART);
    wrong(&mut parts, 1, PART - 1);
    wrong(&mut parts, 1, PART + 1);
    wrong(&mut parts, 1, 0);
    parts.add(2, &[2; PART]).unwrap();
    wrong(&mut parts, 2, PART); // twice
    wrong(&mut parts, 1, PART); // backwards
    wrong(&mut parts, 5, PART); // the last one is shorter
    parts.add(3, &[3; PART]).unwrap();
    parts.add(5, &[5; 10]).unwrap();
    wrong(&mut parts, 5, 10); // more than were to come
    assert_eq!((parts.size(), parts.count(), parts.came()), (5 * PART + 10, 3, 3));
    let mut two = Parts::new(5 * PART, 2).unwrap();
    (0..2).for_each(|number| two.add(number, &[1; PART]).unwrap());
    wrong(&mut two, 2, PART); // it would be right, and only two were to come
    let all: Vec<_> = parts.all().map(|(number, bytes)| (number, bytes[0], bytes.len())).collect();
    assert_eq!(all, [(2, 2, PART), (3, 3, PART), (5, 5, 10)]);
}

#[test]
fn who_is_asked_last_sees_the_folder_as_it_is_and_the_beginning_as_it_will_be() {
    let (old, mut new) = (bytes(2 * PART), bytes(2 * PART));
    new[0] = 99;
    new[PART] = 98;
    let files = with(&old);
    let seen = |new: &[u8], numbers: &[usize]| {
        let mut seen = None;
        let look = |now: &Now| {
            seen = Some((now.walk(Path::new("/data")), now.begins().to_vec()));
            Err(())
        };
        assert!(matches!(files.change_parts(file(), version(&files), &parts(new, numbers), look), Err(NotPut::Refused(()))));
        seen.unwrap()
    };
    assert!(seen(&new, &[1]) == (files.walk(Path::new("/data")), old[..PART].to_vec()));
    assert!(seen(&new, &[0, 1]).1 == new[..PART]);
    assert!(seen(&new[..100], &[0]).1 == new[..100]);
    assert!(seen(&old[..100], &[0]).1 == old[..100]);
}

#[test]
fn what_is_no_file_and_has_no_folder_is_refused() {
    let (files, new) = (folder(), bytes(PART));
    files.make_folder(&file().join("../b")).unwrap();
    let at = |path: &str| kind(files.change_parts(Path::new(path), None, &parts(&new, &[0]), anything));
    assert_eq!([at("/data/b"), at("/none/a")], [ErrorKind::IsADirectory, ErrorKind::NotFound]);
    assert!(files.walk(Path::new("/")).is_empty());
}
