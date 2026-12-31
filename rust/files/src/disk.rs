//! The files of this computer.

use std::fs;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};
use std::time::UNIX_EPOCH;

use system::keep_out;

use crate::words::{cannot, meant, reason};
use crate::{About, Files, Hold, Kind, Open, in_small_letters};

#[derive(Debug, Clone, Copy, Default)]
pub struct Disk;

/// Returns once the file is on the disk itself.
fn flush(file: &fs::File) -> io::Result<()> {
    flushed(|| file.sync_all(), || plain_flush(file))
}

/// On a Mac `whole` also asks the disk to empty its own memory, which some disks of a network refuse. There `plain` has to do, which is all that Python's
/// `os.fsync` ever asks for. A disk that is full or cannot be written is not asked again: it could forget the failure, and then say that all is well.
fn flushed(whole: impl FnOnce() -> io::Result<()>, plain: impl FnOnce() -> io::Result<()>) -> io::Result<()> {
    match whole() {
        Err(why) if why.kind() == io::ErrorKind::InvalidInput || cannot(&why) => plain(),
        done => done,
    }
}

#[cfg(target_os = "macos")]
fn plain_flush(file: &fs::File) -> io::Result<()> {
    mac::posix::plain_flush(file)
}

/// Elsewhere there is one way alone.
#[cfg(not(target_os = "macos"))]
fn plain_flush(file: &fs::File) -> io::Result<()> {
    file.sync_all()
}

#[derive(Debug)]
struct OnDisk {
    file: fs::File,
    size: u64,
}

impl Open for OnDisk {
    fn size(&self) -> u64 {
        self.size
    }

    fn add(&mut self, data: &[u8]) -> io::Result<()> {
        self.file.write_all(data)?;
        self.size = self.file.seek(SeekFrom::End(0))?; // asked for, since another program can have written too
        Ok(())
    }

    fn sync(&mut self) -> io::Result<()> {
        flush(&self.file)
    }
}

impl Files for Disk {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        fs::read(path)
    }

    fn read_start(&self, path: &Path, most: usize) -> io::Result<Vec<u8>> {
        if !fs::metadata(path)?.is_file() {
            return Err(io::Error::other("it is not a file"));
        }
        let mut data = Vec::new();
        fs::File::open(path)?.take(most as u64).read_to_end(&mut data)?;
        Ok(data)
    }

    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        keep_out::write(path)?;
        fs::write(path, data)
    }

    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        keep_out::write(path)?;
        let mut how = fs::OpenOptions::new();
        how.write(true).create_new(true);
        #[cfg(unix)]
        std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
        how.open(path)?.write_all(data)
    }

    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        keep_out::write(path)?;
        let written = fs::OpenOptions::new().append(true).create(true).open(path)?.write(data)?;
        if written == data.len() { Ok(()) } else { Err(io::Error::other(format!("only {written} of {} bytes were written", data.len()))) }
    }

    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn Open>> {
        keep_out::write(path)?;
        let mut how = fs::OpenOptions::new();
        // Rust does not empty a file that it opens in the system's way of adding
        if anew { how.write(true).truncate(true) } else { how.append(true) }.create(true);
        // As Python opens it: others may read and write it, and not delete it, which Rust would allow. FILE_SHARE_READ and FILE_SHARE_WRITE
        #[cfg(windows)]
        std::os::windows::fs::OpenOptionsExt::share_mode(&mut how, 1 | 2);
        let mut file = how.open(path)?;
        let size = file.seek(SeekFrom::End(0))?;
        Ok(Box::new(OnDisk { file, size }))
    }

    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        keep_out::write(path)?;
        // Written at the end that was just looked at, and not in the system's way of adding: on Windows a file opened for that cannot be cut again
        let mut file = fs::OpenOptions::new().read(true).write(true).create(true).truncate(false).open(path)?;
        add_line(&mut file, line, |file, data| file.write(data))
    }

    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        keep_out::change(from)?;
        keep_out::change(to)?;
        fs::rename(from, to)
    }

    /// The file gets a second name, which the system refuses where one is there, and then loses the first. Where it cannot lose the first, it
    /// loses the second again. A disk that cannot give a file two names refuses.
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        keep_out::change(from)?;
        keep_out::change(to)?;
        fs::hard_link(from, to)?;
        let Err(first) = fs::remove_file(from) else { return Ok(()) };
        match fs::remove_file(to) {
            Ok(()) => Err(first),
            Err(second) => {
                let name = to.file_name().unwrap_or_default().to_string_lossy();
                Err(io::Error::new(meant(&first), format!("{}; {name} could not be removed again ({}), so the file is also there", reason(&first), reason(&second))))
            }
        }
    }

    fn remove(&self, path: &Path) -> io::Result<()> {
        keep_out::change(path)?;
        fs::remove_file(path)
    }

    fn make_folders(&self, path: &Path) -> io::Result<()> {
        keep_out::write(path)?;
        fs::create_dir_all(path)
    }

    fn make_folder(&self, path: &Path) -> io::Result<()> {
        keep_out::write(path)?;
        fs::create_dir(path)
    }

    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        keep_out::change(path)?;
        fs::remove_dir(path)
    }

    fn remove_all(&self, path: &Path) -> io::Result<()> {
        keep_out::change(path)?;
        fs::remove_dir_all(path)
    }

    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        let mut found = fs::read_dir(path)?.map(|entry| Ok(entry?.path())).collect::<io::Result<Vec<_>>>()?;
        if cfg!(windows) {
            found.sort_by_cached_key(|path| in_small_letters(path));
        } else {
            found.sort();
        }
        Ok(found)
    }

    fn sync(&self, path: &Path) -> io::Result<()> {
        // Windows does it only for a file that may be written; elsewhere one that may only be read is no less safe
        flush(&fs::OpenOptions::new().read(true).write(cfg!(windows)).open(path)?)
    }

    #[cfg(unix)]
    fn sync_folder(&self, folder: &Path) -> io::Result<()> {
        match flush(&fs::File::open(folder)?) {
            // Some disks of a network know this for files alone
            Err(why) if why.kind() == io::ErrorKind::InvalidInput || cannot(&why) => Ok(()),
            done => done,
        }
    }

    fn hold(&self, path: &Path, new: bool) -> io::Result<Hold> {
        keep_out::write(path)?;
        let file = fs::OpenOptions::new().read(true).write(true).create_new(new).open(path)?;
        match file.try_lock() {
            Ok(()) => Ok(Hold { _file: Some(file) }),
            Err(fs::TryLockError::WouldBlock) => Err(io::ErrorKind::WouldBlock.into()),
            Err(fs::TryLockError::Error(why)) => Err(why),
        }
    }

    fn about(&self, path: &Path) -> io::Result<About> {
        let found = fs::metadata(path)?;
        let changed = found.modified().ok().and_then(|time| time.duration_since(UNIX_EPOCH).ok()).map_or(0.0, |since| since.as_secs_f64() * 1000.0);
        Ok(About { folder: found.is_dir(), size: found.len(), changed })
    }

    fn link(&self, from: &Path, to: &Path) -> io::Result<()> {
        keep_out::change(to)?;
        fs::hard_link(from, to)
    }

    fn itself(&self, path: &Path) -> io::Result<Kind> {
        let kind = fs::symlink_metadata(path)?.file_type();
        Ok(if kind.is_dir() {
            Kind::Folder
        } else if kind.is_file() {
            Kind::File
        } else {
            Kind::Other
        })
    }

    #[cfg(unix)]
    fn names(&self, path: &Path) -> io::Result<u64> {
        fs::metadata(path).map(|found| std::os::unix::fs::MetadataExt::nlink(&found))
    }

    #[cfg(windows)]
    fn names(&self, path: &Path) -> io::Result<u64> {
        leafpeek_windows::disk::names(path)
    }

    fn resolved(&self, path: &Path) -> PathBuf {
        let whole = std::path::absolute(path).unwrap_or_else(|_| path.to_path_buf());
        // The nearest folder that is there, and after it the names that are not
        let there = whole.ancestors().find_map(|folder| Some((as_python(fs::canonicalize(folder).ok()?), whole.strip_prefix(folder).ok()?)));
        there.map_or_else(|| whole.clone(), |(folder, rest)| if rest.as_os_str().is_empty() { folder } else { folder.join(rest) })
    }
}

/// Without the sign for a long path that Windows writes before one that it resolved (`\\?\C:\a`), which Python leaves out too: behind it neither `/` nor `..` is taken.
fn as_python(path: PathBuf) -> PathBuf {
    if !cfg!(windows) {
        return path;
    }
    let plain = path.to_str().and_then(|name| match name.strip_prefix(r"\\?\UNC\") {
        Some(shared) => Some(format!(r"\\{shared}")),
        None => name.strip_prefix(r"\\?\").map(str::to_owned),
    });
    plain.map_or(path, PathBuf::from)
}

/// Writes the line behind what the file holds, with one call of `write`, which says how many bytes the disk took. What a full disk took of it is cut off again.
fn add_line(file: &mut fs::File, line: &[u8], write: impl FnOnce(&mut fs::File, &[u8]) -> io::Result<usize>) -> io::Result<()> {
    let before = file.seek(SeekFrom::End(0))?;
    let mut last = *b"\n";
    if before > 0 {
        file.seek(SeekFrom::End(-1))?;
        file.read_exact(&mut last)?;
    }
    let whole = if last == *b"\n" { line.to_vec() } else { [b"\n", line].concat() };
    if write(file, &whole)? < whole.len() {
        file.set_len(before)?;
        return Err(io::Error::other("the disk is full"));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// After `test_what_a_full_disk_took_of_a_line_is_cut_off_again`: the file is as it was, also where it ends in half a line, and the next try writes the line.
    #[test]
    fn what_a_full_disk_took_of_a_line_is_cut_off_again() -> io::Result<()> {
        let path = std::env::temp_dir().join(format!("leafpeek-full-{}", std::process::id()));
        let line = b"{\"exp\": 10, \"mesos\": 200}\n";
        for (before, after) in [("", ""), ("{\"exp\": 5}\n", "{\"exp\": 5}\n"), ("{\"exp\": 5", "{\"exp\": 5\n")] {
            fs::write(&path, before)?;
            let mut file = fs::OpenOptions::new().read(true).write(true).open(&path)?;
            let full = add_line(&mut file, line, |file, data| file.write(data.get(..20).unwrap_or(data)));
            assert_eq!(full.map_err(|why| why.to_string()), Err("the disk is full".to_owned()));
            assert_eq!(fs::read(&path)?, before.as_bytes());
            add_line(&mut file, line, |file, data| file.write(data))?;
            assert_eq!(fs::read(&path)?, [after.as_bytes(), line].concat());
        }
        fs::remove_file(&path)
    }

    /// No such disk is at hand, so these stand for what it answers: "not supported", "wrong call for this file" and "wrong value".
    #[test]
    fn a_disk_that_refuses_the_whole_flush_gets_the_ordinary_one() {
        let answers = |number: i32, plain: fn() -> io::Result<()>| flushed(|| Err(io::Error::from_raw_os_error(number)), plain).map_err(|why| why.raw_os_error());
        let refusals: &[i32] = if cfg!(target_os = "macos") {
            &[45, 25, 22, 102]
        } else if cfg!(windows) {
            &[1, 50]
        } else {
            &[95, 25, 22]
        };
        for &number in refusals {
            assert_eq!(answers(number, || Ok(())), Ok(()), "{number}");
            assert_eq!(answers(number, || Err(io::Error::from_raw_os_error(5))), Err(Some(5)), "{number}");
        }
        // The disk failed: nobody is asked again
        assert_eq!(answers(5, || Ok(())), Err(Some(5)));
        assert!(flushed(|| Err(io::ErrorKind::StorageFull.into()), || Ok(())).is_err());
        assert!(flushed(|| Ok(()), || Err(io::ErrorKind::Other.into())).is_ok());
    }

    #[test]
    fn a_file_of_this_disk_takes_the_ordinary_flush_too() -> io::Result<()> {
        let path = std::env::temp_dir().join(format!("leafpeek-flush-{}", std::process::id()));
        let done = fs::File::create(&path).and_then(|mut file| file.write_all(b"a").and_then(|()| plain_flush(&file)));
        fs::remove_file(&path)?;
        done
    }

    #[test]
    fn a_disk_without_locks_is_told_from_a_file_that_is_held() {
        let numbers: &[i32] = if cfg!(target_os = "macos") {
            &[77, 45, 102]
        } else if cfg!(windows) {
            &[1, 50]
        } else {
            &[37, 95]
        };
        assert!(numbers.iter().all(|&number| crate::knows_no_locks(&io::Error::from_raw_os_error(number))));
        assert!(![io::ErrorKind::WouldBlock, io::ErrorKind::PermissionDenied].iter().any(|&kind| crate::knows_no_locks(&kind.into())));
    }
}
