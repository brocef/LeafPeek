//! `test_a_picture_that_was_sent_small_is_recognised` of `tests/test_cash_shop.py`: a browser sends a picture of the doubled interface at half its size,
//! and the Cash Shop is still seen in what is made of it.

use leafpeek_frames::parts::full_size;
use picture::{Area, Pixels, halved};
use reader::cash_shop;
use reader::tables::templates;

/// The four marks in their file (left, width, height) and their place in the picture.
const MARKS: [([usize; 3], [usize; 2]); 4] = [([0, 130, 46], [340, 112]), ([130, 250, 52], [340, 758]), ([380, 250, 50], [340, 1040]), ([630, 165, 70], [2040, 155])];

fn shop() -> Pixels {
    let marks = templates::CASH_SHOP.colours();
    Pixels::by_rows(1440, 2560, |row, into| {
        for (at, pixel) in into.iter_mut().enumerate() {
            *pixel = [0, 7, 14].map(|more| ((at * 31 + row * 17 + (at * row) % 97 + more) % 200) as u8);
        }
        for ([from, width, height], [left, top]) in MARKS {
            if let Some(down) = row.checked_sub(top).filter(|down| *down < height) {
                let piece = marks.view().row(down).get(from..from + width).unwrap_or_default();
                into.get_mut(left..left + width).unwrap_or_default().iter_mut().zip(piece).for_each(|(to, from)| *to = *from);
            }
        }
    })
}

#[test]
fn a_picture_that_was_sent_small_is_recognised() {
    let shop = shop();
    assert!(cash_shop::in_sight(&shop));
    for (down, across) in [(0, 0), (0, 1), (1, 0), (1, 1)] {
        let (height, width) = (1440 - down, 2560 - across);
        let rest = shop.view().cut(Area { top: down, left: across, height, width });
        let averaged = halved(rest);
        let every_other = Pixels::by_rows(height / 2, width / 2, |row, into| {
            into.iter_mut().zip(rest.row(2 * row).iter().step_by(2)).for_each(|(to, from)| *to = *from);
        });
        for small in [averaged, every_other] {
            let sent = full_size(&small, (down, across), 2560, 1440);
            assert_eq!((sent.width(), sent.height()), (2560, 1440));
            assert!(cash_shop::in_sight(&sent), "from {down}, {across}");
        }
    }
    let mut without = shop;
    without = Pixels::by_rows(1440, 2560, |row, into| into.copy_from_slice(without.view().row((row + 8) % 1440)));
    assert!(!cash_shop::in_sight(&without)); // 8 rows higher it is no Cash Shop, so the marks are what was seen
}
