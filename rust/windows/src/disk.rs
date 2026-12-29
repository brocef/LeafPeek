//! What Rust's own library cannot tell of a file or a disk on Windows.

use std::fs::File;
use std::io;
use std::os::windows::fs::OpenOptionsExt;
use std::os::windows::io::AsRawHandle;
use std::path::Path;

use windows::Win32::Foundation::HANDLE;
use windows::Win32::Storage::FileSystem::{BY_HANDLE_FILE_INFORMATION, FILE_FLAG_BACKUP_SEMANTICS, GetDiskFreeSpaceExW, GetFileInformationByHandle};
use windows::core::HSTRING;

/// Bytes that this user can still write into the folder. None where Windows does not tell, as for a folder that is not there.
pub fn free(folder: &Path) -> Option<u64> {
    let mut free = 0;
    // SAFETY: the folder's name and the place for the number live until the call is over.
    unsafe { GetDiskFreeSpaceExW(&HSTRING::from(folder), Some(&mut free), None, None) }.ok()?;
    Some(free)
}

/// How many names the file has (`st_nlink`). It is opened for nothing but the question, so another program that has it open is not in the way.
pub fn names(path: &Path) -> io::Result<u64> {
    let file = File::options().access_mode(0).share_mode(7).custom_flags(FILE_FLAG_BACKUP_SEMANTICS.0).open(path)?;
    let mut told = BY_HANDLE_FILE_INFORMATION::default();
    // SAFETY: the file is open until the call is over, and `told` is a place of the right type.
    unsafe { GetFileInformationByHandle(HANDLE(file.as_raw_handle()), &mut told) }?;
    Ok(told.nNumberOfLinks.into())
}
