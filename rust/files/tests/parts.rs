//! What files in memory say has changed since a save: put over the state of that save, it gives the whole folder. And how a file comes in piece by piece.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeMap;
use std::io::ErrorKind;
use std::path::{Path, PathBuf};

use leafpeek_files::{Changed, Files, Memory};

const ROOT: &str = "/data";
const PART: usize = 4096;
const PIECE: usize = 65_536;

type Plain = BTreeMap<String, Vec<u8>>;

fn at(path: &str) -> PathBuf {
    Path::new(ROOT).join(path)
}

fn folder() -> Memory {
    let files = Memory::new(|| 0.0);
    files.make_folders(&at("")).unwrap();
    files
}

/// So many bytes that do not repeat from part to part.
fn bytes(size: usize) -> Vec<u8> {
    (0..size).map(|n| (n % 251 + n / PART) as u8).collect()
}

/// What a page has saved: the bytes of each file, and the folder's number when they were taken.
#[derive(Default)]
struct Saved(BTreeMap<String, (Vec<u8>, u64)>);

impl Saved {
    /// Saves what the folder says has changed, and nothing else. Gives for each file that changed the parts that were named.
    fn save(&mut self, files: &Memory) -> BTreeMap<String, Changed> {
        let (version, found) = files.state(Path::new(ROOT));
        self.0.retain(|path, _| found.iter().any(|file| file.path == *path));
        let mut named = BTreeMap::new();
        for file in found {
            let (kept, since) = self.0.entry(file.path.clone()).or_default();
            if file.version <= *since {
                continue;
            }
            let changed = files.changed_since(&at(&file.path), *since).unwrap();
            kept.resize(file.size as usize, 0);
            for part in &changed.parts {
                let from = part * PART;
                let end = kept.len().min(from + PART);
                files.look_at(&at(&file.path), from, |piece| kept[from..end].copy_from_slice(&piece[..end - from])).unwrap();
            }
            *since = version;
            named.insert(file.path, changed);
        }
        named
    }

    fn holds(&self, plain: &Plain) {
        assert_eq!(self.0.keys().collect::<Vec<_>>(), plain.keys().collect::<Vec<_>>());
        for (path, bytes) in plain {
            let kept = &self.0[path].0;
            assert_eq!(kept.len(), bytes.len(), "{path}");
            assert!(kept == bytes, "{path}: other bytes at {:?}", kept.iter().zip(bytes).position(|(one, other)| one != other));
        }
    }
}

/// A folder with this one file, which is saved.
fn saved(path: &str, bytes: &[u8]) -> (Memory, Saved) {
    let (files, mut saved) = (folder(), Saved::default());
    files.write(&at(path), bytes).unwrap();
    assert!(saved.save(&files)[path].all);
    assert!(saved.save(&files).is_empty(), "nothing has changed since");
    (files, saved)
}

fn only(path: &str, all: bool, parts: impl IntoIterator<Item = usize>) -> BTreeMap<String, Changed> {
    [(path.to_owned(), Changed { all, parts: parts.into_iter().collect() })].into()
}

fn plain(files: &[(&str, &[u8])]) -> Plain {
    files.iter().map(|(path, bytes)| ((*path).to_owned(), bytes.to_vec())).collect()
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

    /// A size, often at the end of a part or of a piece, or one byte beside it.
    fn size(&mut self) -> usize {
        let whole = if self.below(4) == 0 { PIECE * self.below(4) } else { PART * self.below(20) };
        match self.below(4) {
            0 => whole,
            1 => whole + 1,
            2 => whole.saturating_sub(1),
            _ => whole + self.below(PART),
        }
    }

    fn bytes(&mut self, size: usize) -> Vec<u8> {
        let first = self.below(256);
        (0..size).map(|n| (first + n + n / 256) as u8).collect()
    }
}

#[test]
fn whatever_is_done_to_files_what_is_named_makes_the_saved_ones_the_same() {
    let (files, mut saved, mut plain, mut chance) = (folder(), Saved::default(), Plain::new(), Chance(20_261_230));
    for name in ["x", "y"] {
        files.make_folder(&at(name)).unwrap();
    }
    let names = ["a", "b", "x/a", "x/b", "y/a"];
    let mut done = [0; 9];
    for _ in 0..10_000 {
        let (name, other) = (names[chance.below(names.len())], names[chance.below(names.len())]);
        let (path, there) = (at(name), plain.get(name).cloned());
        let what = chance.below(done.len());
        match (what, there) {
            (0, _) => {
                let size = chance.size();
                let new = chance.bytes(size);
                files.write(&path, &new).unwrap();
                plain.insert(name.to_owned(), new);
            }
            // a few bytes are others, as in a database
            (1 | 2, Some(mut new)) if !new.is_empty() => {
                for _ in 0..=chance.below(3) {
                    let place = if chance.below(4) == 0 { new.len() - 1 } else { chance.below(new.len()) };
                    new[place] = chance.below(256) as u8;
                }
                files.write(&path, &new).unwrap();
                plain.insert(name.to_owned(), new);
            }
            (3, _) => {
                let size = chance.size() / 4;
                let more = chance.bytes(size);
                files.append(&path, &more).unwrap();
                plain.entry(name.to_owned()).or_default().extend(more);
            }
            (4, Some(mut new)) => {
                new.truncate(chance.size());
                files.write(&path, &new).unwrap();
                plain.insert(name.to_owned(), new);
            }
            (5, Some(bytes)) if name != other => {
                files.replace(&path, &at(other)).unwrap();
                plain.remove(name);
                plain.insert(other.to_owned(), bytes);
            }
            (6, Some(bytes)) => {
                files.remove(&path).unwrap();
                plain.remove(name);
                if chance.below(2) == 0 {
                    files.write(&path, &bytes).unwrap();
                    plain.insert(name.to_owned(), bytes);
                }
            }
            (7, _) => {
                files.replace(&at("x"), &at("z")).unwrap();
                files.make_folder(&at("x")).unwrap();
                for name in ["a", "b"] {
                    if let Some(bytes) = plain.remove(&format!("x/{name}")) {
                        plain.insert(format!("z/{name}"), bytes);
                    }
                }
                if chance.below(2) == 0 {
                    saved.save(&files);
                    saved.holds(&plain);
                }
                files.remove_folder(&at("x")).unwrap();
                files.replace(&at("z"), &at("x")).unwrap();
                plain = plain.into_iter().map(|(path, bytes)| (path.replace("z/", "x/"), bytes)).collect();
            }
            (8, there) => {
                let mut new = there.unwrap_or_default();
                let size = chance.size();
                new.resize(size, 7);
                let step = PART * (1 + chance.below(20)) - chance.below(2);
                for from in (0..size.max(1)).step_by(step) {
                    files.take(&path, size, from, &new[from..size.min(from + step)]).unwrap();
                }
                plain.insert(name.to_owned(), new);
            }
            _ => continue,
        }
        done[what] += 1;
        if chance.below(2) == 0 {
            saved.save(&files);
            saved.holds(&plain);
        }
    }
    assert!(done.iter().all(|times| *times > 300), "{done:?}");
    for (path, bytes) in &plain {
        assert!(files.read(&at(path)).unwrap() == *bytes);
    }
}

#[test]
fn only_the_parts_with_other_bytes_are_named() {
    let old = bytes(3 * PIECE + 100);
    let last = old.len() - 1;
    // the first and the last byte of a part, of a piece and of the file, and one in the middle
    for place in [0, PART - 1, PART, 2 * PART + 2000, PIECE - 1, PIECE, last - 99, last] {
        let (files, mut saved) = saved("a", &old);
        let mut new = old.clone();
        new[place] ^= 1;
        files.write(&at("a"), &new).unwrap();
        assert_eq!(saved.save(&files), only("a", false, [place / PART]), "{place}");
        saved.holds(&plain(&[("a", &new)]));
    }
}

#[test]
fn a_write_of_the_same_bytes_names_nothing_though_the_time_moves() {
    let time = std::sync::Arc::new(std::sync::atomic::AtomicU64::new(1));
    let clock = time.clone();
    let files = Memory::new(move || clock.load(std::sync::atomic::Ordering::Relaxed) as f64);
    files.make_folders(&at("")).unwrap();
    files.write(&at("a"), &bytes(70_000)).unwrap();
    let before = files.walk(Path::new(ROOT));
    time.store(2, std::sync::atomic::Ordering::Relaxed);
    files.write(&at("a"), &bytes(70_000)).unwrap();
    files.append(&at("a"), b"").unwrap();
    let after = files.walk(Path::new(ROOT));
    assert_eq!((before[0].changed, after[0].changed), (1.0, 2.0));
    assert_eq!((before[0].version, before[0].size), (after[0].version, after[0].size));
    assert_eq!(files.changed_since(&at("a"), before[0].version).unwrap(), Changed { all: false, parts: vec![] });
}

#[test]
fn a_cut_names_the_part_that_is_shorter_and_at_the_end_of_a_part_none() {
    let old = bytes(5 * PART);
    for (size, parts) in [(3 * PART, vec![]), (3 * PART + 1, vec![3]), (3 * PART - 1, vec![2]), (0, vec![])] {
        let (files, mut saved) = saved("a", &old);
        files.write(&at("a"), &old[..size]).unwrap();
        assert_eq!(saved.save(&files), only("a", false, parts), "{size}");
        saved.holds(&plain(&[("a", &old[..size])]));
    }
}

#[test]
fn a_file_that_is_cut_and_grows_again_with_the_same_bytes_names_what_grew() {
    let old = bytes(5 * PART);
    let (files, mut saved) = saved("a", &old);
    files.write(&at("a"), &old[..3 * PART]).unwrap();
    files.append(&at("a"), &old[3 * PART..]).unwrap();
    assert_eq!(saved.save(&files), only("a", false, [3, 4]));
    saved.holds(&plain(&[("a", &old)]));
}

#[test]
fn a_file_that_is_deleted_is_gone_and_one_made_again_with_the_same_bytes_is_new() {
    let old = bytes(3 * PART);
    let (files, mut saved) = saved("a", &old);
    files.remove(&at("a")).unwrap();
    files.write(&at("a"), &old).unwrap();
    assert_eq!(saved.save(&files), only("a", true, 0..3));
    files.remove(&at("a")).unwrap();
    assert!(saved.save(&files).is_empty());
    saved.holds(&Plain::new());
    files.write(&at("a"), b"").unwrap();
    assert_eq!(saved.save(&files), only("a", true, []), "an empty one is new too");
    saved.holds(&plain(&[("a", b"")]));
}

#[test]
fn a_file_with_a_new_name_is_new_there_also_through_its_folder() {
    let old = bytes(3 * PART);
    let (files, mut saved) = saved("a", &old);
    files.move_new(&at("a"), &at("b")).unwrap();
    assert_eq!(saved.save(&files), only("b", true, 0..3));
    saved.holds(&plain(&[("b", &old)]));
    files.make_folder(&at("x")).unwrap();
    files.replace(&at("b"), &at("x/b")).unwrap();
    saved.save(&files);
    files.replace(&at("x"), &at("y")).unwrap();
    assert_eq!(saved.save(&files), only("y/b", true, 0..3));
    saved.holds(&plain(&[("y/b", &old)]));
}

#[test]
fn a_file_that_gets_the_name_of_one_that_was_deleted_is_new_there() {
    let (old, other) = (bytes(3 * PART), bytes(2 * PART));
    for through_its_folder in [false, true] {
        let files = folder();
        for name in ["x", "y"] {
            files.make_folder(&at(name)).unwrap();
        }
        files.write(&at("x/a"), &old).unwrap(); // the older one, whose own numbers are lower than those of the save
        files.write(&at("y/a"), &other).unwrap();
        let mut saved = Saved::default();
        saved.save(&files);
        files.remove(&at("y/a")).unwrap();
        if through_its_folder { files.replace(&at("x"), &at("y")) } else { files.move_new(&at("x/a"), &at("y/a")) }.unwrap();
        assert_eq!(saved.save(&files), only("y/a", true, 0..3), "{through_its_folder}");
        saved.holds(&plain(&[("y/a", &old)]));
    }
}

#[test]
fn a_number_that_the_folder_has_not_reached_names_every_part() {
    let (files, _) = saved("a", &bytes(3 * PART));
    let version = files.state(Path::new(ROOT)).0;
    let named = |since| files.changed_since(&at("a"), since).unwrap();
    assert_eq!(named(version), Changed { all: false, parts: vec![] });
    for since in [version + 1, u64::MAX] {
        assert_eq!(named(since), Changed { all: true, parts: vec![0, 1, 2] });
    }
}

#[test]
fn a_file_that_takes_another_s_place_is_compared_with_it() {
    let old = bytes(20 * PART);
    let (files, mut saved) = saved("a", &old);
    let mut new = old[..18 * PART].to_vec();
    new[7 * PART] ^= 1;
    files.write(&at("a.new"), &new).unwrap();
    files.replace(&at("a.new"), &at("a")).unwrap();
    assert_eq!(saved.save(&files), only("a", false, [7]));
    saved.holds(&plain(&[("a", &new)]));
}

#[test]
fn a_file_is_read_piece_by_piece_to_its_end() {
    let old = bytes(PIECE + 10);
    let (files, _) = saved("a", &old);
    let piece = |from| files.look_at(&at("a"), from, <[u8]>::to_vec);
    assert!(piece(0).unwrap() == old[..PIECE] && piece(PIECE).unwrap() == old[PIECE..] && piece(PIECE + 9).unwrap() == old[PIECE + 9..]);
    assert_eq!((piece(PIECE + 10).unwrap(), piece(PIECE + 11).unwrap_err().kind()), (vec![], ErrorKind::InvalidInput));
    files.write(&at("a"), &old[..PIECE]).unwrap();
    assert_eq!((piece(PIECE).unwrap(), piece(PIECE + 1).unwrap_err().kind()), (vec![], ErrorKind::InvalidInput));
}

#[test]
fn a_file_that_comes_in_changes_nothing_before_its_last_piece() {
    let old = bytes(20 * PART);
    let (files, mut saved) = saved("a", &old);
    let was = files.state(Path::new(ROOT));
    let mut new = [old.as_slice(), &[1; 10]].concat();
    new[9 * PART + 5] ^= 1;
    for from in (0..new.len() - PIECE / 4).step_by(PIECE / 4) {
        files.take(&at("a"), new.len(), from, &new[from..from + PIECE / 4]).unwrap();
        assert!(files.state(Path::new(ROOT)) == was && files.read(&at("a")).unwrap() == old);
    }
    let from = new.len() - new.len() % (PIECE / 4);
    files.take(&at("a"), new.len(), from, &new[from..]).unwrap();
    assert_eq!(saved.save(&files), only("a", false, [9, 20]));
    saved.holds(&plain(&[("a", &new)]));
    // The same bytes once more are no change
    files.take(&at("a"), new.len(), 0, &new).unwrap();
    assert!(saved.save(&files).is_empty());
}

#[test]
fn a_piece_that_does_not_follow_the_one_before_is_refused() {
    let (files, mut saved) = saved("a", b"old");
    let refused = |path: &str, size, from, data: &[u8]| assert_eq!(files.take(&at(path), size, from, data).unwrap_err().kind(), ErrorKind::InvalidInput, "{path} {size} {from}");
    refused("a", 6, 3, b"abc"); // none has begun
    files.take(&at("a"), 6, 0, b"ab").unwrap();
    refused("a", 6, 3, b"d"); // one is left out
    refused("a", 6, 1, b"b"); // one comes twice
    refused("a", 7, 2, b"c"); // another size
    refused("b", 6, 2, b"c"); // another file
    refused("a", 6, 2, b"cdefg"); // too long
    refused("a", 6, 2, b""); // it would never end
    files.take(&at("a"), 6, 2, b"cdef").unwrap();
    refused("a", 6, 6, b"");
    assert_eq!(files.read(&at("a")).unwrap(), b"abcdef");
    refused("a", 2, 0, b"abc");
    refused("a", 2, 0, b"");
    saved.save(&files);
    saved.holds(&plain(&[("a", b"abcdef")]));
}

#[test]
fn the_piece_at_0_begins_anew_for_another_file_and_for_the_same() {
    let files = folder();
    files.take(&at("a"), 4, 0, b"ab").unwrap();
    files.take(&at("b"), 4, 0, b"12").unwrap();
    assert!(files.take(&at("a"), 4, 2, b"cd").is_err());
    files.take(&at("b"), 3, 0, b"x").unwrap();
    files.take(&at("b"), 3, 1, b"yz").unwrap();
    assert_eq!(files.read(&at("b")).unwrap(), b"xyz");
    assert!(!files.exists(&at("a")));
}

#[test]
fn an_empty_file_comes_with_one_piece_and_takes_a_full_one_s_place() {
    let (files, mut saved) = saved("a", &bytes(3 * PART));
    files.take(&at("a"), 0, 0, b"").unwrap();
    files.take(&at("b"), 0, 0, b"").unwrap();
    assert_eq!(saved.save(&files), only("a", false, []).into_iter().chain(only("b", true, [])).collect());
    saved.holds(&plain(&[("a", b""), ("b", b"")]));
}

#[test]
fn what_came_of_an_unfinished_file_is_let_go_and_the_old_one_stays() {
    let (files, mut saved) = saved("a", b"old");
    files.take(&at("a"), 4, 0, b"ab").unwrap();
    files.let_go();
    assert_eq!(files.take(&at("a"), 4, 2, b"cd").unwrap_err().kind(), ErrorKind::InvalidInput);
    assert!(files.read(&at("a")).unwrap() == b"old" && saved.save(&files).is_empty());
}

#[test]
fn a_file_that_has_no_place_is_refused_with_its_last_piece() {
    let files = folder();
    files.make_folder(&at("x")).unwrap();
    assert_eq!(files.take(&at("x"), 1, 0, b"a").unwrap_err().kind(), ErrorKind::IsADirectory);
    assert_eq!(files.take(&at("none/a"), 1, 0, b"a").unwrap_err().kind(), ErrorKind::NotFound);
    assert!(files.is_folder(&at("x")) && files.walk(Path::new(ROOT)).is_empty());
}
