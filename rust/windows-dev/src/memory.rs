//! How much memory the computer has left, for a command that wants a lot of it at once, and how much this program has.

use windows::Win32::System::ProcessStatus::{GetProcessMemoryInfo, PROCESS_MEMORY_COUNTERS_EX};
use windows::Win32::System::SystemInformation::{GlobalMemoryStatusEx, MEMORYSTATUSEX};
use windows::Win32::System::Threading::GetCurrentProcess;

/// Bytes that a program can get without another one's being written to the disk. None where Windows does not tell.
pub fn free() -> Option<u64> {
    let mut told = MEMORYSTATUSEX { dwLength: u32::try_from(size_of::<MEMORYSTATUSEX>()).ok()?, ..Default::default() };
    // SAFETY: `told` is a place of the right type that says its own length, and lives until the call is over.
    unsafe { GlobalMemoryStatusEx(&mut told) }.ok()?;
    Some(told.ullAvailPhys)
}

/// Bytes that belong to this program alone. None where Windows does not tell.
pub fn used() -> Option<u64> {
    let mut told = PROCESS_MEMORY_COUNTERS_EX::default();
    // SAFETY: the handle of this program itself is always open. `told` begins like the type that the call names, and its whole size is said.
    unsafe { GetProcessMemoryInfo(GetCurrentProcess(), (&raw mut told).cast(), size_of_val(&told) as u32) }.ok()?;
    u64::try_from(told.PrivateUsage).ok()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn some_memory_is_free_and_not_more_than_a_computer_has() {
        assert!(free().is_some_and(|bytes| (1 << 20..1 << 45).contains(&bytes)), "{:?}", free());
    }
}
