//! Opening an address with the program that Windows has set for it, as the browser for a page.

use std::io;

use windows::Win32::System::Com::{COINIT_APARTMENTTHREADED, COINIT_DISABLE_OLE1DDE, CoInitializeEx, CoUninitialize};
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

/// While it lives, this thread is set up for programs that Windows asks through its component system ("COM") to open an address, as Microsoft advises for
/// `ShellExecuteW`. For a thread that has nothing else to do.
pub struct Ready(bool, std::marker::PhantomData<*const ()>); // it belongs to the thread that made it

impl Ready {
    pub fn new() -> Self {
        // SAFETY: the call takes numbers alone, and what it sets up is taken down on this same thread (`drop`), which the type cannot leave.
        let told = unsafe { CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE) };
        // Where it is refused, the thread was set up otherwise before: that stays, and most programs open all the same
        Self(told.is_ok(), std::marker::PhantomData)
    }
}

impl Default for Ready {
    fn default() -> Self {
        Self::new()
    }
}

impl Drop for Ready {
    fn drop(&mut self) {
        if self.0 {
            // SAFETY: this thread set it up once, and takes it down once.
            unsafe { CoUninitialize() };
        }
    }
}
