//! The console window that LeafPeek runs in.

use windows::Win32::System::Console::{GetConsoleProcessList, GetConsoleWindow};

/// Whether there is a window and no other program is in it, as after a double click on `leafpeek.exe`: the window then goes with LeafPeek, and nobody could read its
/// last words. A program can also start LeafPeek with a console that has no window (`CREATE_NO_WINDOW`), which nobody sees and nobody types into.
pub fn ours_alone() -> bool {
    // SAFETY: the call takes nothing, and what it gives is only compared with null.
    if unsafe { GetConsoleWindow() }.is_invalid() {
        return false;
    }
    let mut programs = [0; 2];
    // SAFETY: Windows writes into the list no more than it holds, and says how many programs there are; 0 without a console.
    unsafe { GetConsoleProcessList(&mut programs) == 1 }
}
