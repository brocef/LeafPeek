//! LeafPeek makes and changes windows in one file alone, `rust/windows/src/own.rs`, which can reach none but its own. Follows `tests/test_win_act_only.py`.

#![allow(clippy::unwrap_used)]

use std::path::{Path, PathBuf};

/// Windows' functions that make or change a window, or give one the mouse or the keyboard. A longer name that begins so counts too.
const CHANGES: [&str; 37] = [
    "CreateWindow",
    "DestroyWindow",
    "CloseWindow",
    "ShowWindow",
    "SetWindow",
    "MoveWindow",
    "DeferWindowPos",
    "UpdateLayered",
    "SetLayered",
    "SetParent",
    "SetCapture",
    "ReleaseCapture",
    "SetForegroundWindow",
    "SetActiveWindow",
    "SetFocus",
    "BringWindowToTop",
    "SwitchToThisWindow",
    "EnableWindow",
    "SetClassLong",
    "AnimateWindow",
    "FlashWindow",
    "OpenIcon",
    "EndTask",
    "TileWindows",
    "CascadeWindows",
    "SetMenu",
    "InvalidateRect",
    "RedrawWindow",
    "ScrollWindow",
    "DwmSetWindow",
    "RegisterClass",
    "LockWindowUpdate",
    "ShowOwnedPopups",
    "SetClassWord",
    "SetPropW",
    "UpdateWindow",
    "ClipCursor",
];

fn sources(folder: &Path, found: &mut Vec<PathBuf>) {
    for entry in std::fs::read_dir(folder).unwrap() {
        let path = entry.unwrap().path();
        let name = path.file_name().unwrap().to_string_lossy().into_owned();
        if path.is_dir() {
            // Tests make windows of their own, and what was built is no source of ours
            if !["tests", "target"].contains(&name.as_str()) {
                sources(&path, found);
            }
        } else if name.ends_with(".rs") {
            found.push(path);
        }
    }
}

/// The names in a text that are, or begin with, one of these functions.
fn changes(text: &str) -> Vec<&str> {
    text.split(|letter: char| !letter.is_alphanumeric() && letter != '_').filter(|word| CHANGES.iter().any(|change| word.starts_with(change))).collect()
}

#[test]
fn only_one_file_changes_windows() {
    let rust = Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap();
    let mut files = Vec::new();
    sources(rust, &mut files);
    assert!(files.len() > 100, "only {} files were found", files.len());
    let own = rust.join("windows/src/own.rs");
    let named: Vec<_> =
        files.iter().filter(|file| **file != own).map(|file| (file, changes(&std::fs::read_to_string(file).unwrap()).join(", "))).filter(|(_, names)| !names.is_empty()).collect();
    assert!(named.is_empty(), "{named:?}");
}

#[test]
fn a_planted_call_is_found() {
    assert_eq!(changes("let _ = unsafe { ShowWindow(game, SW_HIDE) }; SetWindowPos(game, None); SetWindowLongPtrW(game)"), ["ShowWindow", "SetWindowPos", "SetWindowLongPtrW"]);
    assert_eq!(changes("IsWindowVisible(game); GetWindowLongPtrW(game); a_ShowWindow()"), [""; 0]);
}
