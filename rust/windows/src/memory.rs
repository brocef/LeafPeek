//! How much memory the computer has left, for a command that wants a lot of it at once.

use windows::Win32::System::SystemInformation::{GlobalMemoryStatusEx, MEMORYSTATUSEX};

/// Bytes that a program can get without another one's being written to the disk. None where Windows does not tell.
pub fn free() -> Option<u64> {
    let mut told = MEMORYSTATUSEX { dwLength: u32::try_from(size_of::<MEMORYSTATUSEX>()).ok()?, ..Default::default() };
    // SAFETY: `told` is a place of the right type that says its own length, and lives until the call is over.
    unsafe { GlobalMemoryStatusEx(&mut told) }.ok()?;
    Some(told.ullAvailPhys)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn some_memory_is_free_and_not_more_than_a_computer_has() {
        assert!(free().is_some_and(|bytes| (1 << 20..1 << 45).contains(&bytes)), "{:?}", free());
    }
}
