//! How much room a disk has left, for a command that writes a lot.

use std::ffi::CString;
use std::os::unix::ffi::OsStrExt;
use std::path::Path;

/// Bytes that a program can still write into this folder. None where macOS does not tell, as for a folder that is not there.
pub fn free(folder: &Path) -> Option<u64> {
    let name = CString::new(folder.as_os_str().as_bytes()).ok()?;
    // SAFETY: a struct of numbers alone, for which 0 is a value.
    let mut told: libc::statfs = unsafe { std::mem::zeroed() };
    // SAFETY: `name` ends in a 0, and it and `told` live until the call is over. `told` is what this function fills.
    let answer = unsafe { libc::statfs(name.as_ptr(), &raw mut told) };
    (answer == 0).then(|| told.f_bavail * u64::from(told.f_bsize))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_folder_s_disk_has_some_room_and_a_missing_one_has_none() {
        assert!(free(&std::env::temp_dir()).is_some_and(|bytes| (1 << 20..1 << 60).contains(&bytes)));
        assert_eq!(free(Path::new("/there/is/no/such/folder")), None);
    }
}
