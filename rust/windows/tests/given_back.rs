//! What Windows gave for drawing is given back. A program may hold 10,000 such things, and Windows refuses more. The test is alone in its file, since it counts all
//! that this program holds. It shows nothing.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use leafpeek_windows::WinCanvas;
use leafpeek_windows::letters::Bitmap;
use system::{Canvas, Face};
use windows::Win32::System::Threading::{GR_GDIOBJECTS, GR_USEROBJECTS, GetCurrentProcess, GetGuiResources};

/// Fonts, pictures and drawing contexts; and windows.
fn held() -> (u32, u32) {
    // SAFETY: both calls only count, for this program itself.
    unsafe { (GetGuiResources(GetCurrentProcess(), GR_GDIOBJECTS), GetGuiResources(GetCurrentProcess(), GR_USEROBJECTS)) }
}

/// Measures in 16 fonts, with a sign that the main ones lack.
fn use_one(close: bool) -> (u32, u32) {
    let mut canvas = WinCanvas::new().unwrap();
    for size in 10..18 {
        for weight in [400, 700] {
            assert!(canvas.measure("Meso \u{2715} 1,234", f64::from(size), Face::System, weight, 1.0) > 0.0);
        }
    }
    let _picture = Bitmap::new(300, 200).unwrap();
    let most = held();
    if close {
        canvas.close();
        canvas.close(); // a second time does nothing
    }
    most
}

#[test]
fn a_canvas_that_has_ended_holds_nothing_any_more() {
    use_one(true); // Windows keeps a few things of its own from the first time on
    let before = held();
    for number in 0..40 {
        let most = use_one(number % 2 == 0);
        assert!(most.0 >= before.0 + 16 && most.1 >= before.1 + 2, "{before:?} {most:?}"); // so the count does see them
    }
    let after = held();
    assert!(after.0 <= before.0 + 2 && after.1 <= before.1 + 2, "{before:?} {after:?}");
}
