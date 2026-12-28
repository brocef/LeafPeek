//! What Windows needs for taking pictures. It asks the player nothing. A privacy setting of newer ones can forbid it, which `grab` tells when it happens.
//! Follows `leafpeek/platform/win/permissions.py`.

use system::Permissions;
use windows::Foundation::Metadata::ApiInformation;
use windows::Graphics::Capture::GraphicsCaptureSession;
use windows::core::HSTRING;

use crate::capture::SESSION;

pub const NEEDED: &str = "capturing the game on Windows needs Windows 10 version 2004 or newer, with Windows.Graphics.Capture available";

pub struct WinPermissions;

impl Permissions for WinPermissions {
    fn missing(&self) -> Option<String> {
        // Version 2004 is the first that can leave the mouse pointer out of the picture
        let whole = || Ok(GraphicsCaptureSession::IsSupported()? && ApiInformation::IsPropertyPresent(&HSTRING::from(SESSION), &HSTRING::from("IsCursorCaptureEnabled"))?);
        said(whole())
    }
}

fn said(whole: windows::core::Result<bool>) -> Option<String> {
    match whole {
        Ok(true) => None,
        Ok(false) => Some(NEEDED.to_owned()),
        Err(error) => Some(format!("{NEEDED} ({})", error.message())),
    }
}

#[cfg(test)]
mod tests {
    use windows::Win32::Foundation::REGDB_E_CLASSNOTREG;

    use super::*;

    /// Follows `test_an_older_windows_is_told_which_version_it_needs` and the one after it in `tests/test_win_permissions.py`.
    #[test]
    fn an_older_windows_is_told_which_version_it_needs() {
        assert_eq!((said(Ok(true)), said(Ok(false))), (None, Some(NEEDED.to_owned())));
        let without = said(Err(REGDB_E_CLASSNOTREG.into())).unwrap_or_default(); // Windows has no such classes at all
        assert!(without.starts_with(&format!("{NEEDED} (")) && without.ends_with(')') && without.len() > NEEDED.len() + 10, "{without}");
    }
}
