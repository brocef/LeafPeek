//! The permission to record the screen. Follows `leafpeek/platform/mac/permissions.py`.

/// The application to which macOS gives the permission: the terminal in which LeafPeek was started. `terminal` is the variable `TERM_PROGRAM`, and
/// `program` the file name of LeafPeek's own program.
pub fn host_application<'a>(terminal: &'a str, program: &'a str) -> &'a str {
    match terminal {
        "iTerm.app" => "iTerm",
        "Apple_Terminal" => "Terminal",
        "vscode" => "Visual Studio Code",
        "WarpTerminal" => "Warp",
        "" => program,
        other => other,
    }
}

/// What the player reads when the permission is missing.
pub fn explanation(app: &str) -> String {
    format!(
        "LeafPeek needs Screen Recording permission to take pictures of the game window. Open System Settings › Privacy & Security › Screen & System Audio \
         Recording and turn it on for {app} (the application running LeafPeek), then quit and reopen {app}."
    )
}

#[cfg(target_os = "macos")]
pub use here::MacPermissions;

#[cfg(target_os = "macos")]
mod here {
    use objc2_core_graphics::{CGPreflightScreenCaptureAccess, CGRequestScreenCaptureAccess};
    use system::Permissions;

    pub struct MacPermissions;

    impl Permissions for MacPermissions {
        /// Only asks whether it is given. macOS shows the player nothing.
        fn missing(&self) -> Option<String> {
            if CGPreflightScreenCaptureAccess() {
                return None;
            }
            let program = std::env::current_exe().ok().and_then(|path| Some(path.file_name()?.to_string_lossy().into_owned())).unwrap_or_default();
            Some(super::explanation(super::host_application(&std::env::var("TERM_PROGRAM").unwrap_or_default(), &program)))
        }

        fn request(&self) {
            CGRequestScreenCaptureAccess();
        }
    }
}
