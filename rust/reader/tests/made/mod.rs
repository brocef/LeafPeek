//! Pictures with a player's shop and the window "Character Info" side by side, put together from the templates, with made names in the game's letters.
#![allow(dead_code, clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_reader::names::FONT;
use leafpeek_reader::tables::templates;
use picture::{Area, LetterSet, Pixels, View};

pub const WHITE: [u8; 3] = [255; 3];
/// What lies over a name: the colour of no ink and of no ground.
pub const COVER: [u8; 3] = [40, 160, 220];
/// The shop's corner and the window's.
pub const SHOP: (i64, i64) = (60, 40);
pub const WINDOW: (i64, i64) = (610, 50);
/// The name's line in the shop, and that in the window: column, row, width.
pub const SHOP_LINE: (i64, i64, usize) = (13, 137, 85);
pub const WINDOW_LINE: (i64, i64, usize) = (12, 130, 106);
const SHOP_GROUND: [[u8; 3]; 11] =
    [[86, 57, 35], [85, 56, 34], [84, 55, 33], [83, 55, 32], [82, 54, 31], [81, 53, 30], [80, 51, 28], [79, 50, 27], [77, 49, 26], [77, 48, 25], [76, 47, 24]];
const WINDOW_GROUND: [u8; 11] = [135, 134, 132, 130, 127, 124, 122, 118, 115, 114, 112];

/// Random numbers, the same ones in each run.
pub struct Chance(pub u64);

impl Chance {
    pub fn below(&mut self, most: usize) -> usize {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        ((self.0 >> 33) % most as u64) as usize
    }

    /// A name of so many letters: mostly the letters that are frequent in names, one in five any letter or digit.
    pub fn name(&mut self, letters: usize) -> String {
        let one = |chance: &mut Self, at: usize| {
            let from: &[u8] = match chance.below(5) {
                0 => b"abcdefghijklmnopqrstuvwxyzABCDEFGHJKLMNOPQRSTUVWXYZ0123456789",
                _ if at == 0 => b"ABCDEGHJKLMNPRSTVWXZabcdkmsx",
                _ if at % 2 == 1 => b"aaaeeeeiiiooouuyhrl",
                _ => b"nnnrrrsssttllddmmkkccgbpvzxhfw",
            };
            char::from(from[chance.below(from.len())])
        };
        (0..letters).map(|at| one(self, at)).collect()
    }

    /// A name in which no letter touches the next, so that a cover over the one leaves the other whole.
    pub fn name_apart(&mut self, letters: usize, set: LetterSet) -> String {
        loop {
            let name = self.name(letters);
            if places(&name, 85, set).windows(2).all(|pair| pair[1].0 > pair[0].1) {
                return name;
            }
        }
    }

    /// A name of 12 letters that the shop cuts off at both ends.
    pub fn cut_name(&mut self, letters: LetterSet) -> String {
        loop {
            let name = self.name(12);
            if (88..=104).contains(&FONT.of(letters).advance(&name).unwrap()) {
                return name;
            }
        }
    }
}

pub struct Drawing(pub Vec<Vec<[u8; 3]>>);

impl Drawing {
    pub fn new() -> Self {
        Self((0..720).map(|row| (0..1100).map(|column| [60 + (row % 7) as u8, 90 + (column % 5) as u8, 70]).collect()).collect())
    }

    pub fn pixels(&self) -> Pixels {
        Pixels::by_rows(self.0.len(), self.0[0].len(), |row, into| into.copy_from_slice(&self.0[row]))
    }

    pub fn set(&mut self, x: i64, y: i64, colour: [u8; 3]) {
        if let Some(pixel) = usize::try_from(y).ok().and_then(|y| self.0.get_mut(y)).and_then(|row| row.get_mut(usize::try_from(x).ok()?)) {
            *pixel = colour;
        }
    }

    pub fn fill(&mut self, (x, y, width, height): (i64, i64, i64, i64), colour: [u8; 3]) {
        (y..y + height).for_each(|y| (x..x + width).for_each(|x| self.set(x, y, colour)));
    }

    pub fn lay(&mut self, (x, y): (i64, i64), picture: View) {
        for (row, pixels) in picture.rows().enumerate() {
            pixels.iter().enumerate().for_each(|(column, pixel)| self.set(x + column as i64, y + row as i64, *pixel));
        }
    }

    /// The name in the middle of a line, cut off where it is wider.
    pub fn name(&mut self, (x, y): (i64, i64), width: usize, name: &str, letters: LetterSet) {
        for (row, columns) in ink(name, width, letters).into_iter().enumerate() {
            columns.into_iter().enumerate().filter(|(_, ink)| *ink).for_each(|(column, _)| self.set(x + column as i64, y + row as i64, WHITE));
        }
    }

    /// A player's shop, with this name in its line, and with the button SELLER INFO or without it.
    pub fn shop(&mut self, (x, y): (i64, i64), name: &str, button: bool, letters: LetterSet) {
        self.fill((x, y, 512, 400), [230; 3]);
        self.lay((x + 110, y + 132), templates::PLAYER_SHOP.colours().view());
        if button {
            self.lay((x + 142, y + 60), templates::PLAYER_SHOP_SELLER_INFO.colours().view());
        }
        let arrows = templates::PLAYER_SHOP_ARROWS.colours();
        for (top, from) in [(154, 0), (380, 13)] {
            self.lay((x + 204, y + top), arrows.view().cut(Area { top: from, left: 0, height: 13, width: 25 }));
        }
        let (left, top, width) = SHOP_LINE;
        for (row, colour) in SHOP_GROUND.into_iter().enumerate() {
            self.fill((x + left, y + top + row as i64, width as i64, 1), colour);
        }
        self.name((x + left, y + top), width, name, letters);
    }

    /// The window with this name. `parts`: which of its parts are drawn.
    pub fn window(&mut self, (x, y): (i64, i64), name: &str, parts: Parts, letters: LetterSet) {
        let file = templates::CHARACTER_INFO.colours();
        let piece = |top: usize, height: usize, width: usize| file.view().cut(Area { top, left: 0, height, width });
        if parts.inside {
            self.fill((x + 8, y + 8, 300, 163), [245, 246, 247]);
        }
        if parts.title {
            self.lay((x + 118, y + 8), piece(0, 9, 80));
        }
        for (which, at) in [(0, 0), (308, 0), (0, 171), (308, 171)].into_iter().enumerate() {
            if parts.corners[which] {
                self.lay((x + at.0, y + at.1), piece(9 + 8 * which, 8, 8));
            }
        }
        for (shown, top, left) in [(parts.left, 41, 0), (parts.right, 81, 308)] {
            if shown {
                self.lay((x + left, y + 60), piece(top, 40, 8));
            }
        }
        if parts.inside {
            let (left, top, width) = WINDOW_LINE;
            for (row, grey) in WINDOW_GROUND.into_iter().enumerate() {
                (0..width as i64).for_each(|column| self.set(x + left + column, y + top + row as i64, [grey + (column % 3 == 0) as u8; 3]));
            }
            self.name((x + left, y + top), width, name, letters);
        }
    }

    /// Lays something over these columns of a line, over its whole height.
    pub fn cover(&mut self, (x, y): (i64, i64), (left, top, _): (i64, i64, usize), columns: std::ops::Range<i64>) {
        self.fill((x + left + columns.start, y + top, columns.end - columns.start, 11), COVER);
    }
}

#[derive(Clone, Copy)]
pub struct Parts {
    pub title: bool,
    pub corners: [bool; 4],
    pub left: bool,
    pub right: bool,
    pub inside: bool,
}

pub const ALL: Parts = Parts { title: true, corners: [true; 4], left: true, right: true, inside: true };
pub const NOTHING: Parts = Parts { title: false, corners: [false; 4], left: false, right: false, inside: false };

/// The ink of a name in the middle of a line so wide.
pub fn ink(name: &str, width: usize, letters: LetterSet) -> Vec<Vec<bool>> {
    const ROOM: usize = 60;
    let font = FONT.of(letters);
    let name = name.replace('I', "l");
    let start = ROOM as i32 + (width as i32 - font.advance(&name).unwrap()).div_euclid(2);
    let drawn = font.draw(&name, Some(width + 2 * ROOM), Some(start)).unwrap();
    drawn.view().rows().map(|row| row[ROOM..ROOM + width].iter().map(|[pixel]| *pixel != 0).collect()).collect()
}

/// Where the ink of each letter of the name begins and ends in a line so wide.
pub fn places(name: &str, width: usize, letters: LetterSet) -> Vec<(i64, i64)> {
    let font = FONT.of(letters);
    let name = name.replace('I', "l");
    let mut pen = (width as i32 - font.advance(&name).unwrap()).div_euclid(2);
    let each = |letter: char| {
        let letter = letter.to_string();
        let glyph = font.glyph(&letter).unwrap();
        let ink = glyph.ink.view();
        let has = |column: &usize| (0..ink.height()).any(|row| ink.pixel(row, *column) != Some([0]));
        let (first, last) = ((0..ink.width()).find(has).unwrap(), (0..ink.width()).rfind(has).unwrap());
        let begin = pen + glyph.before;
        pen += font.advance(&letter).unwrap();
        (i64::from(begin) + first as i64, i64::from(begin) + last as i64 + 1)
    };
    name.chars().map(each).collect()
}
