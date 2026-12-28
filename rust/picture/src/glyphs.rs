//! Letters stored as small pictures, and reading text with them. Python: `leafpeek/engine/glyphs.py`.
//!
//! A letter is accepted only when its pixels match exactly and it stands exactly as far from its neighbour as the game puts it. So a hidden
//! letter always shows, as a gap that is too wide. A text can still be cut short at its end, so whoever reads it must also check how it ends,
//! and give `start` so that it cannot be cut short at its beginning.
//!
//! In every mask here a pixel is ink when its value is not 0.

use std::collections::HashSet;
use std::fmt::{Display, Formatter};
use std::ops::Range;

use crate::{Mask, View};

/// How far a space moves the pen, in columns, where a font has no space of its own: that of Arial at 12 pixels.
pub const SPACE: i32 = 3;

/// The width of a drawing for which none is asked for, before it is cut to the text.
const WIDTH: usize = 400;

/// More letters in one text than Python's own calls can go deep. Only letters that do not move the pen could reach it.
const DEEPEST: usize = 900;

/// Why letters could not be drawn or searched for. Python raises an error in these cases, and the reader that asked then reads nothing.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LetterError {
    /// The font lacks a letter of the text, or the text has none.
    Missing,
    /// A letter reaches beyond the width of the drawing.
    NoRoom,
    /// A letter is not as high as the ink.
    OtherHeight,
    /// The search goes round without end.
    Endless,
}

impl Display for LetterError {
    fn fmt(&self, formatter: &mut Formatter<'_>) -> std::fmt::Result {
        formatter.write_str(match self {
            Self::Missing => "a letter is not in the font, or there is none to draw",
            Self::NoRoom => "a letter reaches beyond the drawing",
            Self::OtherHeight => "a letter is not as high as the ink",
            Self::Endless => "the search for a text goes round without end",
        })
    }
}

impl std::error::Error for LetterError {}

/// A letter's ink, and the empty columns it keeps on its left and right. These can be negative: such a letter reaches over its neighbour.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Glyph {
    pub ink: Mask,
    pub before: i32,
    pub after: i32,
}

impl Glyph {
    /// How far the letter moves the pen.
    fn advance(&self) -> i32 {
        self.before + self.width() + self.after
    }

    fn width(&self) -> i32 {
        signed(self.ink.width())
    }
}

/// A letter of a font, with its ink once more in the form that the search works on.
#[derive(Debug, Clone)]
struct Entry {
    letter: String,
    glyph: Glyph,
    columns: Vec<u64>,
}

impl Entry {
    fn new(letter: String, glyph: Glyph) -> Self {
        let columns = column_bits(glyph.ink.view());
        Self { letter, glyph, columns }
    }
}

/// Letters by name. Most names are one character; a few are two that always touch, such as "ve". The order of the letters is kept, since the
/// search tries them in it.
#[derive(Debug, Clone, Default)]
pub struct Font {
    entries: Vec<Entry>,
}

impl Font {
    pub fn new(letters: impl IntoIterator<Item = (String, Glyph)>) -> Self {
        let mut font = Self::default();
        for (letter, glyph) in letters {
            font.insert(letter, glyph);
        }
        font
    }

    pub fn glyph(&self, letter: &str) -> Option<&Glyph> {
        self.entries.iter().find(|entry| entry.letter == letter).map(|entry| &entry.glyph)
    }

    /// Every letter, in the font's order.
    pub fn letters(&self) -> impl Iterator<Item = (&str, &Glyph)> {
        self.entries.iter().map(|entry| (entry.letter.as_str(), &entry.glyph))
    }

    /// Puts a letter in the place of the one with this name, or, when there is none, after all others, as a Python dictionary does.
    pub fn insert(&mut self, letter: String, glyph: Glyph) {
        let entry = Entry::new(letter, glyph);
        match self.entries.iter_mut().find(|known| known.letter == entry.letter) {
            Some(place) => *place = entry,
            None => self.entries.push(entry),
        }
    }

    pub fn remove(&mut self, letter: &str) {
        self.entries.retain(|entry| entry.letter != letter);
    }

    /// Whether every character of the text other than a space is in the font, and there is one. Whoever draws a fixed text asks this first, since
    /// some letters are not known for every computer. Python: `Font.can_draw`.
    pub fn can_draw(&self, text: &str) -> bool {
        let mut letters = text.chars().filter(|&c| c != ' ').peekable();
        letters.peek().is_some() && letters.all(|c| self.character(c).is_some())
    }

    /// The text's ink. Letters may overlap or touch, as the game's do. With `width`, the picture is that wide; with `start`, the first letter's
    /// space begins at that column. Python: `Font.draw`.
    pub fn draw(&self, text: &str, width: Option<usize>, start: Option<i32>) -> Result<Mask, LetterError> {
        let first = text.chars().find(|&c| c != ' ').and_then(|c| self.character(c)).ok_or(LetterError::Missing)?;
        let asked = width.filter(|&width| width > 0);
        let mut pen = start.unwrap_or((-first.before).max(0));
        let mut ink = vec![vec![false; asked.unwrap_or(WIDTH)]; first.ink.height()];
        for c in text.chars() {
            if c != ' ' {
                let glyph = self.character(c).ok_or(LetterError::Missing)?;
                add(&mut ink, glyph, pen + glyph.before)?;
            }
            pen += self.character_advance(c)?;
        }
        let wide = match asked {
            Some(width) => width,
            None => {
                let last = ink.iter().filter_map(|row| row.iter().rposition(|&lit| lit)).max().ok_or(LetterError::Missing)?;
                usize::try_from(pen).unwrap_or(0).max(last + 1).min(WIDTH)
            }
        };
        Ok(Mask::by_rows(ink.len(), wide, |n, into| {
            into.iter_mut().zip(ink.get(n).into_iter().flatten()).for_each(|(pixel, lit)| *pixel = [if *lit { 255 } else { 0 }]);
        }))
    }

    /// How far the pen moves for this text: for each character, its empty columns on the left, its ink and its empty columns on the right.
    /// Python: `Font.advance`.
    pub fn advance(&self, text: &str) -> Result<i32, LetterError> {
        text.chars().map(|c| self.character_advance(c)).sum()
    }

    /// The letters that a bright background can make look like this one, each with how many pixels it must light up: those that move the pen as
    /// far and whose ink, drawn from the same pen, lies inside this one's. Light only ever adds ink. Python: `Font.lit_from`.
    pub fn lit_from(&self, letter: &str) -> Vec<(String, usize)> {
        let Some(whole) = self.entries.iter().find(|entry| entry.letter == letter && letter != " ") else { return Vec::new() };
        let lit = |entry: &Entry, column: i32| usize::try_from(column - entry.glyph.before).ok().and_then(|n| entry.columns.get(n)).copied().unwrap_or(0);
        let added = |part: &Entry| {
            let places = |entry: &Entry| entry.glyph.before..entry.glyph.before + entry.glyph.width();
            let inside = places(part).all(|column| lit(part, column) & !lit(whole, column) == 0);
            inside.then(|| places(whole).map(|column| (lit(whole, column) & !lit(part, column)).count_ones() as usize).sum())
        };
        let others = self.entries.iter().filter(|part| part.letter != letter && part.letter != " " && part.glyph.advance() == whole.glyph.advance());
        others.filter_map(|part| Some((part.letter.clone(), added(part)?))).collect()
    }

    /// Every text whose drawing is exactly this ink, in the order of the alphabet, for fonts whose letters can touch. Two letters can look the same,
    /// so there may be several; the search stops after `limit` of them. `start` is the column at which the first letter's space begins; without it
    /// that is not checked. Python: `Font.texts`.
    ///
    /// Which texts it finds before it stops depends on the order in which it tries the letters and, without `start`, the places to begin at. Both
    /// are as in Python (`in_the_order_of_a_set`).
    pub fn texts(&self, ink: View<'_, 1>, start: Option<i32>, limit: Option<usize>) -> Result<Vec<String>, LetterError> {
        let whole = column_bits(ink);
        let Some(first) = whole.iter().position(|&column| column != 0) else { return Ok(Vec::new()) };
        if ink.height() > 64 {
            return Err(LetterError::OtherHeight);
        }
        let pens = match start {
            Some(start) => vec![start],
            None => in_the_order_of_a_set(self.entries.iter().map(|entry| signed(first) - entry.glyph.before)),
        };
        let rest = whole.clone();
        let mut search = Search { font: self, rows: ink.height(), whole, rest, limit, text: Vec::new(), found: Vec::new(), dead: HashSet::new() };
        for pen in pens {
            search.follow(pen, 0, 0)?;
        }
        search.found.sort_unstable();
        search.found.dedup();
        Ok(search.found)
    }

    /// The text, or None unless every pixel of ink is explained, for fonts whose letters never touch. `start` is the column at which the first
    /// letter's space must begin. Python: `Font.read`.
    pub fn read(&self, ink: View<'_, 1>, start: Option<i32>) -> Option<String> {
        let bits = column_bits(ink);
        let (mut text, mut last) = (String::new(), None);
        for run in columns(ink) {
            // Of letters that look the same, Python keeps the last.
            let same = |entry: &&Entry| entry.glyph.ink.height() == ink.height() && bits.get(run.clone()) == Some(entry.columns.as_slice());
            let entry = self.entries.iter().rfind(same)?;
            let left = signed(run.start) - entry.glyph.before;
            let expected = match last {
                Some((end, letter)) => Some(end + self.character(letter)?.after),
                None => start,
            };
            if expected.is_some_and(|expected| expected != left) {
                return None;
            }
            text.push_str(&entry.letter);
            last = Some((signed(run.end), text.chars().next_back()?));
        }
        last.map(|_| text)
    }

    fn character(&self, c: char) -> Option<&Glyph> {
        self.glyph(c.encode_utf8(&mut [0; 4]))
    }

    fn character_advance(&self, c: char) -> Result<i32, LetterError> {
        match self.character(c) {
            Some(space) if c == ' ' => Ok(space.after),
            Some(glyph) => Ok(glyph.advance()),
            None if c == ' ' => Ok(SPACE),
            None => Err(LetterError::Missing),
        }
    }
}

/// The search for texts. Letters are laid from left to right; each must cover ink only, and all ink left of where the next one can begin.
struct Search<'a> {
    font: &'a Font,
    rows: usize,
    /// The ink, and what of it no letter covers yet: one number for each column, in which bit n is the pixel in row n.
    whole: Vec<u64>,
    rest: Vec<u64>,
    limit: Option<usize>,
    text: Vec<&'a str>,
    found: Vec<String>,
    /// Places from which no text fits: the pen, the columns that a letter may have changed and that may still hold ink, and the end of these columns.
    /// All columns before them are empty, and all after them are as in the picture.
    dead: HashSet<(i32, usize, Vec<u64>)>,
}

impl Search<'_> {
    /// Tries every letter at this pen. No ink is left before column `from`, and no letter has reached column `reached` yet.
    fn follow(&mut self, pen: i32, from: usize, reached: usize) -> Result<(), LetterError> {
        if self.limit.is_some_and(|limit| self.found.len() >= limit) {
            return Ok(());
        }
        let place = (pen, reached, self.rest.get(from..reached).unwrap_or(&[]).to_vec());
        if self.dead.contains(&place) {
            return Ok(());
        }
        let Some(first) = self.rest.iter().skip(from).position(|&column| column != 0).map(|n| signed(from + n)) else {
            self.found.push(self.text.concat());
            return Ok(());
        };
        if self.text.len() >= DEEPEST {
            return Err(LetterError::Endless);
        }
        let before = self.found.len();
        let font = self.font;
        for entry in &font.entries {
            let left = pen + entry.glyph.before;
            let Ok(begin) = usize::try_from(left) else { continue };
            let end = begin + entry.glyph.ink.width();
            if end > self.whole.len() || first < left || !self.covers_ink_only(entry, begin..end)? {
                continue;
            }
            let next = left + entry.glyph.width() + entry.glyph.after;
            // One column is allowed for, since a letter may reach one column left of its own space.
            let explained = usize::try_from(next - 1).unwrap_or(0).min(self.whole.len());
            let kept: Vec<u64> = self.rest.get(begin..end).unwrap_or(&[]).to_vec();
            for (column, letter) in self.rest.iter_mut().skip(begin).zip(&entry.columns) {
                *column &= !self.font.stretched(entry, *letter, self.rows);
            }
            if self.rest.iter().take(explained).skip(from).all(|&column| column == 0) {
                self.text.push(&entry.letter);
                let result = self.follow(next, explained.max(from), reached.max(end));
                self.text.pop();
                result?;
            }
            for (column, old) in self.rest.iter_mut().skip(begin).zip(kept) {
                *column = old;
            }
        }
        if self.found.len() == before {
            self.dead.insert(place);
        }
        Ok(())
    }

    /// Whether the picture has ink wherever this letter has, when it is laid over these columns. A letter that is not as high as the ink is an
    /// error, as in NumPy, which only stretches one of a single row.
    fn covers_ink_only(&self, entry: &Entry, place: Range<usize>) -> Result<bool, LetterError> {
        let columns = self.whole.get(place).unwrap_or(&[]).iter().zip(&entry.columns);
        let height = entry.glyph.ink.height();
        if height == self.rows || height == 1 {
            return Ok(columns.into_iter().all(|(&ink, &letter)| self.font.stretched(entry, letter, self.rows) & !ink == 0));
        }
        // Ink of a single row is stretched over the letter for this question, but the letter cannot be taken away from it afterwards.
        if self.rows == 1 && columns.into_iter().any(|(&ink, &letter)| letter != 0 && ink == 0) {
            return Ok(false);
        }
        Err(LetterError::OtherHeight)
    }
}

impl Font {
    /// A column of a letter for ink of this many rows: a letter of a single row counts for each of them.
    fn stretched(&self, entry: &Entry, column: u64, rows: usize) -> u64 {
        if entry.glyph.ink.height() == rows || column == 0 { column } else { u64::MAX >> (64 - rows.clamp(1, 64)) }
    }
}

/// The stretches of columns that hold ink. Python: `columns`.
pub fn columns(ink: View<'_, 1>) -> Vec<Range<usize>> {
    let mut runs: Vec<Range<usize>> = Vec::new();
    for (column, _) in lit_columns(ink).into_iter().enumerate().filter(|&(_, lit)| lit) {
        match runs.last_mut() {
            Some(run) if run.end == column => run.end += 1,
            _ => runs.push(column..column + 1),
        }
    }
    runs
}

fn lit_columns(ink: View<'_, 1>) -> Vec<bool> {
    let mut lit = vec![false; ink.width()];
    for row in ink.rows() {
        for (column, [pixel]) in lit.iter_mut().zip(row) {
            *column |= *pixel != 0;
        }
    }
    lit
}

/// The ink as one number for each column, in which bit n is the pixel in row n. Rows from 64 on are left out: `Font.texts` refuses such ink.
fn column_bits(ink: View<'_, 1>) -> Vec<u64> {
    let mut bits = vec![0; ink.width()];
    for (n, row) in ink.rows().take(64).enumerate() {
        for (column, [pixel]) in bits.iter_mut().zip(row) {
            *column |= u64::from(*pixel != 0) << n;
        }
    }
    bits
}

/// Adds a letter's ink to a drawing from column `left` on, as NumPy does it: columns are counted from the right end when they are negative, and a
/// letter that does not fit is an error, unless it is one column wide and lies wholly beyond the edge.
fn add(ink: &mut [Vec<bool>], glyph: &Glyph, left: i32) -> Result<(), LetterError> {
    let place = |column: i32, width: usize| if column < 0 { width.saturating_sub(column.unsigned_abs() as usize) } else { width.min(column as usize) };
    if glyph.ink.height() != ink.len() && glyph.ink.height() != 1 {
        return Err(LetterError::OtherHeight);
    }
    let shape = glyph.ink.view();
    for (n, row) in ink.iter_mut().enumerate() {
        let (begin, end) = (place(left, row.len()), place(left + glyph.width(), row.len()));
        let part = row.get_mut(begin..end.max(begin)).ok_or(LetterError::NoRoom)?;
        if part.len() != shape.width() && shape.width() != 1 {
            return Err(LetterError::NoRoom);
        }
        for (lit, [pixel]) in part.iter_mut().zip(shape.row(if shape.height() == 1 { 0 } else { n })) {
            *lit |= *pixel != 0;
        }
    }
    Ok(())
}

/// These numbers without repeats, in the order in which Python walks a set of them (CPython 3.14, `Objects/setobject.c`).
///
/// Python's search begins at each place of such a set in turn. The order is the same in every run, since whole numbers, unlike texts, are not
/// mixed with a random start. It follows from where each number lies in the set's table: at its last bits, or, where that place is taken, at one
/// that the other bits lead to. Python in a browser counts with 32 bits in place of 64, so there the order can differ from this one, but only
/// where two negative numbers want the same place.
fn in_the_order_of_a_set(numbers: impl IntoIterator<Item = i32>) -> Vec<i32> {
    /// The entries after a taken one that are looked at first, where the table has as many.
    const NEXT_ONES: usize = 9;

    /// Where a number belongs: the place that holds it, or the first free one.
    fn place(table: &[Option<i32>], number: i32) -> Option<usize> {
        let mask = table.len() - 1;
        // Python's own number for -1 is -2, since -1 stands for an error there.
        let mut hash = i64::from(if number == -1 { -2 } else { number }) as u64;
        let mut at = hash as usize & mask;
        loop {
            let beside = if at + NEXT_ONES <= mask { NEXT_ONES } else { 0 };
            for (n, entry) in table.iter().enumerate().skip(at).take(beside + 1) {
                if entry.is_none_or(|known| known == number) {
                    return Some(n);
                }
            }
            hash >>= 5;
            at = (at.wrapping_mul(5).wrapping_add(1).wrapping_add(hash as usize)) & mask;
        }
    }

    fn put(table: &mut [Option<i32>], number: i32) -> bool {
        match place(table, number).and_then(|n| table.get_mut(n)) {
            Some(entry) => entry.replace(number).is_none(),
            None => false,
        }
    }

    let (mut table, mut held) = (vec![None; 8], 0);
    for number in numbers {
        if !put(&mut table, number) {
            continue;
        }
        held += 1;
        if held * 5 >= (table.len() - 1) * 3 {
            let mut larger = vec![None; (held * 4 + 1).next_power_of_two()];
            for number in table.into_iter().flatten() {
                put(&mut larger, number);
            }
            table = larger;
        }
    }
    table.into_iter().flatten().collect()
}

/// Sizes of pictures of a screen are far from the limits of either type.
fn signed(size: usize) -> i32 {
    i32::try_from(size).unwrap_or(i32::MAX)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{FontFile, LetterSet};

    fn ink(rows: &[&str]) -> Mask {
        let pixels: Vec<Vec<u8>> = rows.iter().map(|row| row.bytes().map(|pixel| if pixel == b'#' { 255 } else { 0 }).collect()).collect();
        Mask::by_rows(rows.len(), pixels.first().map_or(0, Vec::len), |n, into| {
            into.iter_mut().zip(pixels.get(n).into_iter().flatten()).for_each(|(made, pixel)| *made = [*pixel]);
        })
    }

    fn font(letters: &[(&str, &[&str], i32, i32)]) -> Font {
        Font::new(letters.iter().map(|&(letter, rows, before, after)| (letter.to_owned(), Glyph { ink: ink(rows), before, after })))
    }

    fn texts(font: &Font, rows: &[&str], start: Option<i32>, limit: Option<usize>) -> Result<Vec<String>, LetterError> {
        font.texts(ink(rows).view(), start, limit)
    }

    const NUMBERS: [(&str, &[&str], i32, i32); 3] = [("0", &["###", "#.#", "###"], 0, 1), ("1", &["#", "#", "#"], 1, 2), ("7", &["###", "..#", "..#"], 0, 1)];

    #[test]
    fn a_text_reads_back_and_a_wrong_start_or_pixel_gives_none() -> Result<(), LetterError> {
        let font = font(&NUMBERS);
        for text in ["0", "107", "7701", "1111"] {
            assert_eq!(font.read(font.draw(text, None, None)?.view(), None).as_deref(), Some(text));
        }
        let drawn = font.draw("170", None, None)?;
        assert_eq!((font.read(drawn.view(), Some(0)).as_deref(), font.read(drawn.view(), Some(1))), (Some("170"), None));
        assert_eq!(font.read(ink(&["###", "###", "###"]).view(), None), None);
        assert_eq!(font.read(ink(&["...", "...", "..."]).view(), None), None);
        Ok(())
    }

    #[test]
    fn letters_that_touch_or_look_the_same_give_every_text() -> Result<(), LetterError> {
        let font = font(&[("r", &["##", "#.", "#."], 0, 0), ("n", &["##", "##", "##"], 0, 1), ("I", &["#", "#", "#"], 1, 1), ("l", &["#", "#", "#"], 1, 1)]);
        assert_eq!(font.texts(font.draw("rnr", None, None)?.view(), None, None)?, ["rnr"]);
        assert_eq!(font.texts(font.draw("nI", None, None)?.view(), None, None)?, ["nI", "nl"]);
        assert_eq!(font.texts(font.draw("nI", None, None)?.view(), None, Some(1))?, ["nI"]);
        assert_eq!(texts(&font, &["...", "...", "..."], None, None)?, [""; 0]);
        Ok(())
    }

    #[test]
    fn a_letter_that_is_not_as_high_as_the_ink_is_stretched_or_an_error() {
        let (one, two) = (font(&[("A", &["#"], 0, 0)]), font(&[("A", &["#", "#"], 0, 0)]));
        assert_eq!(texts(&one, &["#", "#"], None, None), Ok(vec!["A".to_owned()]));
        assert_eq!(texts(&two, &["#"], None, None), Err(LetterError::OtherHeight));
        assert_eq!(texts(&two, &["#", "#", "#"], None, None), Err(LetterError::OtherHeight));
        assert_eq!(texts(&two, &[".", ".", "."], None, None), Ok(vec![]));
        assert_eq!(texts(&two, &["#"], None, Some(0)), Ok(vec![]));
    }

    /// The places of the first "a" and the second differ only in how far the ink is explained, which an earlier form of the search took for the same.
    #[test]
    fn places_are_told_apart_by_what_is_explained() {
        let font = font(&[("a", &["."], -1, -1), ("b", &["#"], 1, 1)]);
        assert_eq!(texts(&font, &["##"], None, None), Ok(vec!["baab".to_owned()]));
    }

    #[test]
    fn letters_that_never_move_the_pen_are_an_error() {
        assert_eq!(texts(&font(&[("a", &["."], 0, -1)]), &["#"], Some(0), None), Err(LetterError::Endless));
    }

    #[test]
    fn a_drawing_needs_its_letters_and_room() -> Result<(), LetterError> {
        let font = font(&NUMBERS);
        assert_eq!(font.advance("1 0")?, 4 + SPACE + 4);
        assert_eq!((font.can_draw("1 0"), font.can_draw("12"), font.can_draw(" ")), (true, false, false));
        assert_eq!(font.draw("12", None, None), Err(LetterError::Missing));
        assert_eq!(font.draw("10", Some(6), Some(0)), Err(LetterError::NoRoom));
        assert_eq!(font.draw("10", Some(7), Some(0))?, ink(&[".#..###", ".#..#.#", ".#..###"]));
        Ok(())
    }

    #[test]
    fn a_bright_ground_can_make_a_smaller_letter_look_like_a_larger() {
        let font = font(&[("c", &["##", "#."], 0, 1), ("o", &["##", "##"], 0, 1), ("i", &["#", "#"], 1, 1), ("l", &["#", "#"], 0, 1)]);
        assert_eq!(font.lit_from("o"), [("c".to_owned(), 1), ("i".to_owned(), 2)]);
        assert_eq!(font.lit_from("l"), []);
    }

    /// The orders are what CPython 3.14 gives.
    #[test]
    fn a_set_is_walked_as_python_does() {
        let same = |given: &[i32], walked: &[i32]| assert_eq!(in_the_order_of_a_set(given.iter().copied()), walked);
        same(&[5, 4, 5, -2, -1], &[4, 5, -2, -1]);
        same(&[-1, -2], &[-1, -2]);
        same(&[-2, -1], &[-2, -1]);
        same(&[3, 1, 2, 0, 9, 17, -7], &[0, 1, 2, 3, 9, 17, -7]);
        same(&[40, 8, 16, 24, 0, -8], &[0, 40, 8, -8, 16, 24]);
    }

    #[test]
    fn the_stored_names_read_back() -> Result<(), LetterError> {
        for set in [LetterSet::Crossover, LetterSet::Windows] {
            let mut font = Font::load(FontFile::Names, set);
            font.remove("I");
            font.insert(" ".to_owned(), Glyph { ink: Mask::by_rows(11, 0, |_, _| ()), before: 0, after: SPACE });
            let drawn = font.draw("Scroll for Cape for DEX 60%", None, Some(1))?;
            assert_eq!(font.texts(drawn.view(), Some(1), Some(2))?, ["Scroll for Cape for DEX 60%"]);
        }
        Ok(())
    }
}
