//! How much memory the computer has left, for a command that wants a lot of it at once.

/// Bytes that a program can get without another one's being written to the disk: those that nobody uses, and those that hold only copies of files.
/// None where macOS does not tell.
#[allow(deprecated)] // libc would have another package used for `mach_host_self`, which is not approved
pub fn free() -> Option<u64> {
    // SAFETY: a struct of numbers alone, for which 0 is a value.
    let mut told: libc::vm_statistics64 = unsafe { std::mem::zeroed() };
    let mut length = libc::HOST_VM_INFO64_COUNT;
    // SAFETY: `told` and `length` live until the call is over, and `length` says how many whole numbers `told` has room for. Nothing else is written.
    let answer = unsafe { libc::host_statistics64(libc::mach_host_self(), libc::HOST_VM_INFO64, (&raw mut told).cast(), &raw mut length) };
    // SAFETY: it takes a constant and gives a number.
    let page = u64::try_from(unsafe { libc::sysconf(libc::_SC_PAGESIZE) }).ok()?;
    (answer == libc::KERN_SUCCESS).then(|| (u64::from(told.free_count) + u64::from(told.external_page_count)) * page)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn some_memory_is_free_and_not_more_than_a_computer_has() {
        assert!(free().is_some_and(|bytes| (1 << 20..1 << 45).contains(&bytes)), "{:?}", free());
    }
}
