//! Opening a place on Windows: a file is shown with Explorer, and everything else with the program that Windows has set for it, or Notepad for a file to edit
//! that has none. Follows `leafpeek/platform/win/desktop.py`.

use std::io;

use system::{Child, CommandLine, OpenError, Opener, Place, Started};
use windows::Win32::UI::Shell::ShellExecuteW;
use windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL;
use windows::core::{HSTRING, PCWSTR};

/// `opens`: how Windows is asked to open a place with the program set for it.
pub struct WinOpener<Opens = fn(&str) -> io::Result<()>> {
    pub opens: Opens,
}

impl Default for WinOpener {
    fn default() -> Self {
        Self { opens: open_as_set }
    }
}

impl<Opens: Fn(&str) -> io::Result<()> + Send + Sync> Opener for WinOpener<Opens> {
    fn open(&self, place: Place, at: &str, start: &mut dyn FnMut(CommandLine) -> Result<Box<dyn Child>, OpenError>) -> Result<Option<Started>, OpenError> {
        if place == Place::Show {
            // Explorer takes its line apart in its own way, and a path of Windows holds no quote. Its exit code is 1 even when it worked
            return Ok(Some(Started { process: start(CommandLine::Line(format!("explorer /select,\"{at}\"")))?, checked: false }));
        }
        match (self.opens)(at) {
            Ok(()) => Ok(None), // Windows opens it itself: there is nothing to wait for
            Err(_) if place == Place::Edit => Ok(Some(Started { process: start(CommandLine::words(["notepad.exe", at]))?, checked: false })),
            Err(error) => Err(OpenError::System(error)),
        }
    }
}

/// As `os.startfile`.
fn open_as_set(at: &str) -> io::Result<()> {
    // SAFETY: the text ends in 0 and lives until the call is over.
    let told = unsafe { ShellExecuteW(None, PCWSTR::null(), &HSTRING::from(at), PCWSTR::null(), PCWSTR::null(), SW_SHOWNORMAL) };
    if told.0 as usize > 32 { Ok(()) } else { Err(io::Error::last_os_error()) }
}
