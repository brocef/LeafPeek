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
        match whole() {
            Ok(true) => None,
            Ok(false) => Some(NEEDED.to_owned()),
            Err::<_, windows::core::Error>(error) => Some(format!("{NEEDED} ({})", error.message())),
        }
    }
}
