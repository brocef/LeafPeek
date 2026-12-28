//! The console window that LeafPeek runs in.

use windows::Win32::System::Console::GetConsoleProcessList;

/// Whether no other program is in it, as after a double click on `leafpeek.exe`: the window then goes with LeafPeek, and nobody could read its last words.
pub fn ours_alone() -> bool {
    let mut programs = [0; 2];
    // SAFETY: Windows writes into the list no more than it holds, and says how many programs there are; 0 without a console.
    unsafe { GetConsoleProcessList(&mut programs) == 1 }
}
