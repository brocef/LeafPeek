//! Draws the made game window that the web page's pictures come from, and the invented names on the pictures of the real game. It holds small pieces of the
//! game's own drawing, which the readers look for, so it is only read and never saved. The places are those where the readers look: a test reads the window whole.

use std::ops::Range;

use picture::{Area, DigitFile, Font, FontFile, LetterSet, Mask, Pixels, digits};
use python::random::Random;
use reader::names::{FONT, ROWS};
use reader::panels::PanelPlace;
use reader::scale::Source;
use reader::slots::{DIGITS_TOP, FRAME};
use reader::status_bar;
use reader::tables::item_pictures::EMPTY;
use reader::tables::templates;

use crate::making::templates::grouped;

type Colour = [u8; 3];
/// The first row and the first column.
type At = (usize, usize);

/// The size of every picture here, and of those of the real game.
pub const SIZE: (usize, usize) = (1366, 768);
const WHITE: Colour = [255; 3];
const BLACK: Colour = [0; 3];

/// The pictures have a Mac's letters.
const LETTERS: LetterSet = LetterSet::Crossover;

/// The parts of the status bar, seen from its badge: x, y, width and height.
type Part = (i64, i64, usize, usize);
const JOB: Part = (67, -6, 128, 11);
const NAME: Part = (67, 8, 128, 11);
const HP: Part = (224, -7, 90, 12);
const MP: Part = (335, -7, 90, 12);
const EXP: Part = (451, -7, 106, 12);
/// Where the messages of the game stand, seen from the badge in a window of `SIZE`.
const MESSAGES: Part = (764, -208, 300, 82);
/// The EXP part's first column of the bar's frame.
const EXP_FRAME: usize = 102;
/// What lies behind the job and the name, row by row.
#[rustfmt::skip]
const BEHIND_JOB: [Colour; 11] =
    [[90, 86, 78], [86, 80, 72], [83, 77, 68], [79, 74, 66], [76, 71, 63], [74, 69, 60], [71, 65, 58], [69, 63, 55], [66, 61, 53], [64, 59, 50], [62, 57, 49]];
#[rustfmt::skip]
const BEHIND_NAME: [Colour; 11] =
    [[62, 57, 49], [63, 58, 49], [63, 58, 49], [63, 58, 49], [63, 58, 49], [63, 58, 49], [63, 58, 49], [63, 58, 50], [63, 58, 50], [62, 57, 49], [62, 57, 49]];

/// A message's colour.
const YELLOW: Colour = [32, 255, 255];
/// A count's colours, from its first row down.
#[rustfmt::skip]
const COUNT: [Colour; 9] = [WHITE, WHITE, WHITE, WHITE, [255, 255, 238], [255, 238, 221], [255, 221, 187], [255, 204, 170], [255, 204, 153]];
/// What a row of a shop that is for sale has behind its text.
const FOR_SALE: Colour = [227, 217, 205];
/// What lies behind the seller's name, row by row.
#[rustfmt::skip]
const BEHIND_SELLER: [Colour; 11] =
    [[86, 57, 35], [85, 56, 34], [84, 55, 33], [83, 55, 32], [82, 54, 31], [81, 53, 30], [80, 51, 28], [79, 50, 27], [77, 49, 26], [77, 48, 25], [76, 47, 24]];

fn fill(pixels: &mut Pixels, rows: Range<usize>, columns: Range<usize>, colour: Colour) {
    for row in rows {
        pixels.row_mut(row).iter_mut().take(columns.end).skip(columns.start).for_each(|pixel| *pixel = colour);
    }
}

/// Fills each row from `top` down with its own colour.
fn shaded(pixels: &mut Pixels, (top, left): At, width: usize, colours: &[Colour]) {
    for (row, colour) in (top..).zip(colours) {
        fill(pixels, row..row + 1, left..left + width, *colour);
    }
}

fn paste(pixels: &mut Pixels, piece: &Pixels, (top, left): At) {
    for (row, from) in (top..).zip(piece.view().rows()) {
        pixels.row_mut(row).iter_mut().skip(left).zip(from).for_each(|(pixel, own)| *pixel = *own);
    }
}

/// Writes ink, as far as `width` reaches.
fn write(pixels: &mut Pixels, ink: &Mask, (top, left): At, width: usize, colour: Colour) {
    for (row, from) in (top..).zip(ink.view().rows()) {
        let there = pixels.row_mut(row).iter_mut().skip(left).take(width).zip(from);
        there.filter(|(_, ink)| **ink != [0]).for_each(|(pixel, _)| *pixel = colour);
    }
}

fn drawn(font: &Font, text: &str, width: Option<usize>, start: Option<i32>) -> Result<Mask, String> {
    font.draw(text, width, start).map_err(|error| format!("{text} cannot be drawn: {error}"))
}

/// A line of a shop or a title. The game draws a capital I as a small l.
fn line(pixels: &mut Pixels, text: &str, at: At, width: usize, start: i32, colour: Colour) -> Result<(), String> {
    let ink = drawn(FONT.of(LETTERS), &text.replace('I', "l"), Some(width), Some(start))?;
    write(pixels, &ink, at, width, colour);
    Ok(())
}

/// Where a part of the status bar begins in the picture: its first row and column.
fn begins(bar: PanelPlace, (x, y, ..): Part) -> Result<At, String> {
    let at = |from: i64, by: i64| usize::try_from(from + by).map_err(|_| "the status bar is cut off".to_owned());
    Ok((at(bar.y, y)?, at(bar.x, x)?))
}

/// Where the picture's status bar is, if it has one.
fn bar_of(pixels: &Pixels) -> Option<PanelPlace> {
    status_bar::locate(Source::Whole(pixels.view())).ok()
}

/// Writes a name into the bar, in the place of the one that is there.
fn name_on(pixels: &mut Pixels, bar: PanelPlace, part: Part, behind: &[Colour], text: &str) -> Result<(), String> {
    let at = begins(bar, part)?;
    shaded(pixels, at, part.2, behind);
    let ink = drawn(FONT.of(LETTERS), text, Some(part.2), Some(4))?;
    write(pixels, &ink, at, part.2, WHITE);
    Ok(())
}

/// Writes numbers into the bar. The rows of the old ones get the bar's own colour, which stands in column `own`, up to `until`.
fn numbers_on(pixels: &mut Pixels, bar: PanelPlace, part: Part, (own, until): (usize, usize), text: &str, start: i32) -> Result<(), String> {
    let (top, left) = begins(bar, part)?;
    for row in top + 1..top + part.3 - 1 {
        let colour = pixels.view().pixel(row, left + own).ok_or("the status bar is cut off")?;
        fill(pixels, row..row + 1, left..left + until, colour);
    }
    let ink = drawn(&Font::load(FontFile::Numbers, LETTERS), text, Some(200), Some(start))?;
    write(pixels, &ink, (top, left), part.2, WHITE);
    Ok(())
}

/// The EXP as the bar shows it.
fn exp_on(pixels: &mut Pixels, bar: PanelPlace, exp: i64, needed: i64) -> Result<(), String> {
    let text = format!("{}[{:.2}%]", grouped(exp), 100.0 * exp as f64 / needed as f64);
    numbers_on(pixels, bar, EXP, (EXP_FRAME - 1, EXP_FRAME), &text, 3)
}

/// Writes the newest message of the game, with its black shadow one pixel down and right.
fn message_on(pixels: &mut Pixels, bar: PanelPlace, text: &str) -> Result<(), String> {
    let (top, left) = begins(bar, MESSAGES)?;
    let (top, font) = (top + MESSAGES.3 - 12, FONT.of(LETTERS));
    let wide = font.advance(text).map_err(|error| format!("{text} cannot be drawn: {error}"))?;
    let start = i32::try_from(MESSAGES.2).unwrap_or(0) - wide;
    if start < 0 {
        return Err(format!("the message {text} is too wide"));
    }
    let ink = drawn(font, text, Some(MESSAGES.2), Some(start))?;
    write(pixels, &ink, (top + 1, left + 1), MESSAGES.2 - 1, BLACK);
    write(pixels, &ink, (top, left), MESSAGES.2, YELLOW);
    Ok(())
}

/// What the invented player's status bar shows.
pub struct Player {
    pub name: &'static str,
    pub job: &'static str,
    pub hp: &'static str,
    pub mp: &'static str,
    pub needed: i64,
}

/// The rows of an open shop: item, price and how many.
pub struct Shop {
    pub title: &'static str,
    pub seller: &'static str,
    pub rows: &'static [(&'static str, i64, i64)],
}

/// The made game window, with a fresh message of the game, or with a shop open. `level_41` is the game's own status bar at that level.
pub fn window(level_41: &Pixels, player: &Player, exp: i64, message: Option<&str>, shop: Option<(&Shop, &Pixels)>) -> Result<Pixels, String> {
    let (width, height) = SIZE;
    let mut pixels = Pixels::by_rows(height, width, |_, row| row.fill([90; 3]));
    paste(&mut pixels, level_41, (height - 34, (width - 1024) / 2 + 119));
    let bar = bar_of(&pixels).ok_or("the made window has no status bar")?;
    exp_on(&mut pixels, bar, exp, player.needed)?;
    name_on(&mut pixels, bar, NAME, &BEHIND_NAME, player.name)?;
    name_on(&mut pixels, bar, JOB, &BEHIND_JOB, player.job)?;
    numbers_on(&mut pixels, bar, HP, (2, HP.2), player.hp, -1)?;
    numbers_on(&mut pixels, bar, MP, (2, MP.2), player.mp, -1)?;
    minimap(&mut pixels, "Victoria Road", "Kerning City")?;
    if let Some(message) = message {
        message_on(&mut pixels, bar, message)?;
    }
    if let Some((shop, coin)) = shop {
        shop_on(&mut pixels, shop, coin)?;
    }
    Ok(pixels)
}

/// The minimized minimap in the upper left corner.
fn minimap(pixels: &mut Pixels, street: &str, name: &str) -> Result<(), String> {
    const GREY: Colour = [170; 3];
    let font = FONT.of(LETTERS);
    let (head, tail) = (drawn(font, &format!("{street}:"), None, None)?, drawn(font, name, None, None)?);
    let (left, y) = (7, 5);
    let name_at = left + head.width() + 2; // its first letter is 4 columns after the colon, as in the recordings
    let x = name_at + tail.width() + 40;
    fill(pixels, 0..24, 0..330, BLACK);
    fill(pixels, 1..20, 1..x + 38, [221; 3]);
    write(pixels, &head, (y + 1, left), head.width(), BLACK);
    write(pixels, &tail, (y + 1, name_at), tail.width(), BLACK);
    paste(pixels, &templates::MINIMAP_WORLD.colours(), (y, x));
    for middle in [x - 25, x - 13] {
        fill(pixels, y + 3..y + 8, middle - 2..middle + 3, GREY);
    }
    Ok(())
}

/// A player's shop at its place, with the list at its top.
fn shop_on(pixels: &mut Pixels, shop: &Shop, coin: &Pixels) -> Result<(), String> {
    let (y, x) = (60, 400);
    fill(pixels, y..y + 400, x..x + 512, FRAME);
    paste(pixels, &templates::PLAYER_SHOP.colours(), (y + 132, x + 110));
    for n in 0..6 {
        let top = y + 156 + 40 * n;
        fill(pixels, top..top + 35, x + 40..x + 203, FOR_SALE);
        let Some((name, price, count)) = shop.rows.get(n) else { continue };
        fill(pixels, top + 1..top + 35, x + 6..x + 40, EMPTY);
        // Something that no item looks like, in the place of the item's picture
        let mut noise = Random::new(1);
        let art = Pixels::by_rows(16, 16, |_, row| row.iter_mut().flatten().for_each(|value| *value = u8::try_from(noise.below(200)).unwrap_or(0)));
        paste(pixels, &art, (top + 6, x + 17));
        line(pixels, name, (top + 5, x + 42), 161, 4, BLACK)?;
        line(pixels, &format!("1 for {} mesos", grouped(*price)), (top + 22, x + 42), 161, 4, BLACK)?;
        let digits_at = y + 159 + 40 * n + DIGITS_TOP;
        fill(pixels, digits_at - 1..digits_at + 10, x + 5..x + 29, EMPTY);
        count_on(pixels, &count.to_string(), (digits_at, x + 5));
    }
    paste(pixels, coin, (y + 129, x + 107));
    names_on_shop(pixels, (y, x), shop.title, shop.seller)?;
    // The scroll bar of a list that can scroll, at its top
    let (track, thumb, arrows) = (templates::PLAYER_SHOP_TRACK.colours(), templates::PLAYER_SHOP_THUMB.colours(), templates::PLAYER_SHOP_ARROWS.colours());
    let (left, top) = (x + 204, y + 168);
    (top..top + 211).for_each(|row| paste(pixels, &track, (row, left)));
    paste(pixels, &thumb, (top, left));
    for (at, first) in [(154, 0), (380, 13)] {
        let arrow = arrows.view().cut(Area { top: first, left: 0, height: 13, width: arrows.width() }).copied();
        paste(pixels, &arrow, (y + at, left));
    }
    Ok(())
}

/// A stack's count, whose digits begin at this row: each has a black outline a pixel round it.
fn count_on(pixels: &mut Pixels, text: &str, (top, left): At) {
    let all = digits(DigitFile::Counts, LETTERS);
    let mut pen = left;
    for digit in text.chars() {
        let Some((_, ink)) = all.iter().find(|(name, _)| name.chars().eq([digit])) else { continue };
        for (down, right) in [(0, 1), (1, 0), (1, 2), (2, 1)] {
            write(pixels, ink, (top - 1 + down, pen + right), ink.width(), BLACK);
        }
        for (row, (from, colour)) in (top..).zip(ink.view().rows().zip(COUNT)) {
            pixels.row_mut(row).iter_mut().skip(pen + 1).zip(from).filter(|(_, ink)| **ink != [0]).for_each(|(pixel, _)| *pixel = colour);
        }
        pen += ink.width() + 2;
    }
}

/// Writes the title and the seller's name into a shop whose window begins there.
fn names_on_shop(pixels: &mut Pixels, (y, x): At, title: &str, seller: &str) -> Result<(), String> {
    const WIDTH: usize = 85;
    fill(pixels, y + 6..y + 25, x + 16..x + 17 + 493, WHITE);
    line(pixels, title, (y + 10, x + 17), 493, 2, BLACK)?;
    let at = (y + 137, x + 13);
    shaded(pixels, at, WIDTH, &BEHIND_SELLER);
    let wide = FONT.of(LETTERS).advance(seller).map_err(|error| format!("{seller} cannot be drawn: {error}"))?;
    line(pixels, seller, at, WIDTH, (WIDTH as i32 - wide).div_euclid(2), WHITE)
}

/// Writes the invented names where the readers look for the player's own and, with `shop`, for the seller's and the shop's title. In a picture without a
/// status bar the readers read no name either.
pub fn rename(pixels: &mut Pixels, owner: &str, shop: Option<(At, &str, &str)>) -> Result<(), String> {
    if let Some(bar) = bar_of(pixels) {
        name_on(pixels, bar, NAME, &BEHIND_NAME, owner)?;
    }
    shop.map_or(Ok(()), |(at, title, seller)| names_on_shop(pixels, at, title, seller))
}

/// The same picture with other EXP on its status bar, and one message or none in the place of its own.
pub fn at_exp(kept: &Pixels, exp: i64, needed: i64, message: Option<&str>) -> Result<Pixels, String> {
    let (mut pixels, bar) = (kept.clone(), bar_of(kept).ok_or("the picture of the hunt has no status bar")?);
    exp_on(&mut pixels, bar, exp, needed)?;
    let (top, left) = begins(bar, MESSAGES)?;
    fill(&mut pixels, top..top + MESSAGES.3, left..left + MESSAGES.2, [60; 3]);
    if let Some(message) = message {
        message_on(&mut pixels, bar, message)?;
    }
    Ok(pixels)
}

// A line of text has as many rows as what is drawn behind it
const _: () = assert!(ROWS == BEHIND_SELLER.len() && ROWS == BEHIND_NAME.len());
