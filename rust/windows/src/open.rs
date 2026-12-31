//! Opening an address with the program that Windows has set for it, as the browser for a page.

use std::io;

use windows::Win32::Foundation::WIN32_ERROR;
use windows::Win32::System::Com::{COINIT_APARTMENTTHREADED, COINIT_DISABLE_OLE1DDE, CoInitializeEx, CoUninitialize};
use windows::Win32::UI::Shell::{SEE_MASK_FLAG_NO_UI, SEE_MASK_NOASYNC, SHELLEXECUTEINFOW, ShellExecuteExW};
use windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL;
use windows::core::{HSTRING, PCWSTR};

/// Hands the address to Windows, as it is and with no other words, or says why that failed. Windows opens a file or a program just as well: which address is right is
/// for the caller to decide. As `os.startfile`, which uses `ShellExecuteW`, but for two things that only `ShellExecuteExW` can be told:
///
/// - **It comes back when Windows is done** (`SEE_MASK_NOASYNC`). Else a part of the work can go on in the background of a thread set up by `Ready`, and be lost
///   when that thread ends at once.
/// - **Windows shows no window of its own about a failure** (`SEE_MASK_FLAG_NO_UI`): the caller tells the player.
pub fn open_address(address: &str) -> io::Result<()> {
    let address = HSTRING::from(address);
    let mut asked = SHELLEXECUTEINFOW {
        cbSize: size_of::<SHELLEXECUTEINFOW>() as u32,
        fMask: SEE_MASK_NOASYNC | SEE_MASK_FLAG_NO_UI,
        lpFile: PCWSTR(address.as_ptr()),
        nShow: SW_SHOWNORMAL.0,
        ..Default::default()
    };
    // SAFETY: the value has the size that it says, its text ends in 0 and lives until the call is over, and all else in it is empty. No handle is asked for.
    let done = unsafe { ShellExecuteExW(&mut asked) };
    done.map_err(|error| WIN32_ERROR::from_error(&error).map_or_else(|| io::Error::other(error), |number| io::Error::from_raw_os_error(number.0 as i32)))
}

/// While it lives, this thread is set up for programs that Windows asks through its component system ("COM") to open an address, as Microsoft advises for
/// `ShellExecuteExW`. For a thread that has nothing else to do.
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
