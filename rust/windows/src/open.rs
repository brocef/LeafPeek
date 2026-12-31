//! Opening an address with the program that Windows has set for it, as the browser for a page.

use std::io;

use windows::Win32::UI::Shell::ShellExecuteW;
use windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL;
use windows::core::{HSTRING, PCWSTR};

/// Hands the address to Windows, as it is and with no other words, or says why that failed. Windows opens a file or a program just as well: which address is right is
/// for the caller to decide. As `os.startfile`.
pub fn open_address(address: &str) -> io::Result<()> {
    // SAFETY: the text ends in 0 and lives until the call is over.
    let told = unsafe { ShellExecuteW(None, PCWSTR::null(), &HSTRING::from(address), PCWSTR::null(), PCWSTR::null(), SW_SHOWNORMAL) };
    if told.0 as usize > 32 { Ok(()) } else { Err(io::Error::last_os_error()) }
}
