//! Item lines read by drawing what could be there and asking whether it fits, not letter by letter: pale ground behind a name passes any rule that is loose
//! enough for the ink of a browser's picture, so the text cannot be taken apart there. Follows `_item_drawn` in `leafpeek/builtin/gain_messages.py`,
//! where the measurements behind the numbers are told.

use std::collections::HashMap;
use std::sync::OnceLock;

use picture::colours::brightness;
use picture::{Font, LetterSet, PerSet, order, percentile};
use types::{GainKind, GainLine};

use super::line::{Line, WIDTH, faintest};
use super::{FAINTEST, SHORT, as_drawn, bracket, lowest_share};
use crate::line_ink::{self as ink, Column, FULL, Ink, share};
use crate::names::FONT;
use crate::panels::Fault;
use crate::tables::items::{self, Category};

/// The largest count tried.
const MOST_ITEMS: u32 = 999;
/// How many fewer pixels the count read must differ by than any other count.
const LEAD: u32 = 4;
/// Letter-like pixels in a drawing's columns that may not be its ink.
const EXTRA: u32 = 14;
/// A name's first ink is letter-like within this many columns of where it begins.
const BEGINS: usize = 3;
/// A longer name's hidden beginning is taken as absent only when less of its ink than this is bright.
const CLEARLY_ABSENT: f64 = 0.5;
/// Columns drawn on each side of a text: a letter's ink can reach past its advance.
const PAD: i32 = 4;
/// Columns free of anything letter-like left of a name.
const FREE: usize = 8;

/// A text drawn with its pen starting at column PAD. Placed with its pen at column `pen` of a line, its column c is the line's column pen - PAD + c.
struct Drawing {
    /// As the game shows it, with "..." when shortened.
    text: String,
    advance: i32,
    ink: Ink,
    /// Its ink whose neighbour down and right is not ink, without the lowest row, whose shadow is outside the line.
    edge: Ink,
    /// Its first and last columns with ink.
    first: i32,
    last: i32,
}

/// The text as the letters can draw it, a capital I as an l and a curly apostrophe as a straight one; None when they cannot. Follows `_drawing`.
fn drawing(font: &Font, text: &str) -> Result<Option<Drawing>, Fault> {
    let letters = as_drawn(text);
    if !font.can_draw(&letters) {
        return Ok(None);
    }
    let advance = font.advance(&letters)?;
    let drawn = ink::drawn(font, &letters, (advance + 2 * PAD).max(0) as usize, PAD)?;
    let (first, last) = ink::ends(&drawn).ok_or(Fault("a text without ink"))?;
    Ok(Some(Drawing { text: text.to_owned(), advance, edge: ink::edge(&drawn), ink: drawn, first: first as i32, last: last as i32 }))
}

/// " x1" to " x999", each to be laid so that all end at the same column of one window. The window's column `widest + PAD` is where every count ends.
struct Counts {
    drawings: Vec<(u32, Drawing)>,
    widest: i32,
}

static COUNTS: PerSet<Result<Option<Counts>, Fault>> = PerSet::new(|letters| {
    let mut drawings = Vec::new();
    for count in 1..=MOST_ITEMS {
        drawings.extend(drawing(FONT.of(letters), &format!(" x{count}"))?.map(|drawing| (count, drawing)));
    }
    Ok(drawings.iter().map(|(_, drawing)| drawing.advance).max().map(|widest| Counts { drawings, widest }))
});

/// Each category's " earned. (Category)". Follows `_endings`.
static ENDINGS: PerSet<Result<Vec<(Category, Drawing)>, Fault>> = PerSet::new(|letters| {
    let mut endings = Vec::new();
    for category in Category::ALL {
        endings.extend(drawing(FONT.of(letters), &format!(" earned. ({})", category.name()))?.map(|drawing| (category, drawing)));
    }
    Ok(endings)
});

/// What a line looks like to the drawings: which pixels are bright, which have their shadow, and which are both (letter-like). Follows `_Lit`.
struct Lit {
    bright: Ink,
    shaded: Ink,
    letter: Ink,
}

impl Lit {
    fn new(line: &Line, low: f64) -> Self {
        let bright = line.marked(|pixel| brightness(pixel) >= low - 20.0);
        let shaded = line.falls(brightness, 0.3 * low);
        let letter = ink::joined(&bright, &shaded, |bright, shaded| bright & shaded);
        Self { bright, shaded, letter }
    }
}

/// The part of the ink from column `left` on.
fn from(ink: &[Column], left: i32) -> impl Iterator<Item = Column> {
    ink.iter().copied().skip(usize::try_from(left).unwrap_or(0))
}

/// Whether the drawing with its pen at `pen` explains the columns its ink covers: 90 % of its ink bright, 85 % of its lower right edge with the shadow, and
/// at most EXTRA letter-like pixels there that are not its ink. Follows `_fits`.
fn fits(lit: &Lit, drawing: &Drawing, pen: i32) -> bool {
    let (left, right) = (pen - PAD + drawing.first, pen - PAD + drawing.last + 1);
    if left < 0 || right > WIDTH as i32 {
        return false;
    }
    let wide = (right - left) as usize;
    let mut edge: Ink = from(&drawing.edge, drawing.first).take(wide).collect();
    if right == WIDTH as i32
        && let Some(last) = edge.last_mut()
    {
        *last = 0;
    }
    let its = || from(&drawing.ink, drawing.first).take(wide);
    let bright = ink::count(its().zip(from(&lit.bright, left)).map(|(ink, bright)| ink & bright));
    let shaded = ink::count(edge.iter().zip(from(&lit.shaded, left)).map(|(edge, shaded)| edge & shaded));
    let extra = ink::count(its().zip(from(&lit.letter, left)).map(|(ink, letter)| letter & !ink));
    share(bright, ink::count(its())).is_some_and(|share| share >= 0.90) && share(shaded, ink::count(edge)).is_some_and(|share| share >= 0.85) && extra <= EXTRA
}

/// The count ending at `end_pen`: the one whose drawing differs from the line in the fewest pixels (its ink that is not bright, and letter-like pixels from
/// its pen on that are not its ink), LEAD fewer than any other, and that fits. A 3 also fits an 8, and a 0 a 3, so fitting alone cannot choose.
/// Follows `_count`.
fn count(lit: &Lit, end_pen: i32, letters: LetterSet) -> Result<Option<(u32, &'static Drawing)>, Fault> {
    let Some(counts) = COUNTS.of(letters).as_ref().map_err(Clone::clone)? else { return Ok(None) };
    if end_pen - counts.widest - PAD < 0 || end_pen + PAD > WIDTH as i32 {
        return Ok(None);
    }
    let differs = |drawing: &Drawing| {
        let left = end_pen - drawing.advance - PAD;
        let columns = drawing.ink.iter().zip(from(&lit.bright, left)).zip(from(&lit.letter, left)).enumerate();
        // Its space belongs to it, but not the columns drawn before its pen.
        ink::count(columns.map(|(column, ((ink, bright), letter))| ink & !bright | if column >= PAD as usize { letter & !ink } else { 0 }))
    };
    let differ: Vec<u32> = counts.drawings.iter().map(|(_, drawing)| differs(drawing)).collect();
    let nearest = order(&differ);
    let [best, second, ..] = nearest.as_slice() else { return Err(Fault("fewer than two counts can be drawn")) };
    let (Some(least), Some(next), Some((amount, drawing))) = (differ.get(*best), differ.get(*second), counts.drawings.get(*best)) else { return Ok(None) };
    Ok((next - least >= LEAD && fits(lit, drawing, end_pen - drawing.advance)).then_some((*amount, drawing)))
}

/// A category's names as the game can show them.
struct Names {
    /// Every way, whole and shortened, and how far left of its pen's end its first ink is.
    shown: Vec<(String, i32)>,
    /// For each shown text, the others that end with a space and it ("Blue Axe" for "Axe"), by their places in `shown`.
    longer: HashMap<String, Vec<usize>>,
}

/// Each category's names, made the first time a line of the category is seen. Nothing is drawn for them.
static NAMES: PerSet<[OnceLock<Result<Names, Fault>>; Category::ALL.len()]> = PerSet::new(|_| Default::default());

fn names(category: Category, letters: LetterSet) -> Result<&'static Names, Fault> {
    let place = Category::ALL.iter().position(|one| *one == category).and_then(|place| NAMES.of(letters).get(place));
    place.ok_or(Fault("a category without a place"))?.get_or_init(|| shown_names(category, FONT.of(letters))).as_ref().map_err(Clone::clone)
}

/// Follows `_names`.
fn shown_names(category: Category, font: &Font) -> Result<Names, Fault> {
    let dots = if font.can_draw(".") { Some(font.advance("...")?) } else { None };
    let mut shown: Vec<(String, i32)> = Vec::new();
    let mut places: HashMap<String, usize> = HashMap::new();
    let mut add = |text: String, reach: i32| {
        places.entry(text).or_insert_with_key(|text| {
            shown.push((text.clone(), reach));
            shown.len() - 1
        });
    };
    let mut names: Vec<_> = items::table().iter().filter(|item| item.category == category).collect();
    names.sort_by_key(|item| item.key);
    for item in names {
        let name: Vec<char> = item.name.chars().collect();
        let drawn = as_drawn(item.name);
        let mut ends = vec![0]; // where the pen is after each letter, up to the first that cannot be drawn
        let mut pen = 0;
        for letter in drawn.chars() {
            let letter = letter.to_string();
            if letter != " " && font.glyph(&letter).is_none() {
                break;
            }
            pen += font.advance(&letter)?;
            ends.push(pen);
        }
        let first = drawn.chars().next().filter(|_| ends.len() > 1).and_then(|letter| font.glyph(&letter.to_string())).map_or(0, |glyph| glyph.before);
        if ends.len() > name.len() {
            add(item.name.to_owned(), pen - first);
        }
        let Some(dots) = dots else { continue };
        for cut in 3..name.len() {
            let begun: String = name.iter().take(cut).collect();
            let stem = begun.trim_end();
            if let Some(end) = ends.get(stem.chars().count())
                && (SHORT.0..=SHORT.1).contains(&(end + dots))
            {
                add(format!("{stem}..."), end + dots - first);
            }
        }
    }
    let mut longer: HashMap<String, Vec<usize>> = HashMap::new();
    for (place, (text, _)) in shown.iter().enumerate() {
        for (_, end) in text.match_indices(' ').filter_map(|(space, _)| text.split_at_checked(space + 1)).filter(|(_, end)| places.contains_key(*end)) {
            longer.entry(end.to_owned()).or_default().push(place);
        }
    }
    Ok(Names { shown, longer })
}

/// Whether a longer name that ends with a space and `drawing`'s text is clearly not there: the part of it left of where `drawing` begins is inside the line
/// and less than CLEARLY_ABSENT of its ink is bright. Something covering that beginning would leave the shorter name looking whole.
/// Follows `_clearly_absent`.
fn clearly_absent(lit: &Lit, other: &Drawing, drawing: &Drawing, count_pen: i32) -> bool {
    let start = count_pen - other.advance - PAD + other.first; // the line's column of the longer name's first ink
    let split = other.advance - drawing.advance + drawing.first; // the column of `other` where `drawing`'s first ink is
    let beginning = || from(&other.ink, other.first).take((split - other.first).max(0) as usize);
    let bright = ink::count(beginning().zip(from(&lit.bright, start)).map(|(ink, bright)| ink & bright));
    // A beginning left of the line could be anything.
    start >= 0 && share(bright, ink::count(beginning())).is_some_and(|share| share < CLEARLY_ABSENT)
}

/// The drawing a line is read as, from all those of the category's names that fit it. Several can fit and still be one item: the dots of "Blue Seraph..." lie
/// inside the "is" of "Blue Seraphis". Then it is the whole name, when each of them is that same item. None when any could be another. Follows `_the_one`.
fn the_one(named: &[Drawing], category: Category) -> Option<&Drawing> {
    let (first, others) = named.split_first()?;
    if others.is_empty() {
        return Some(first);
    }
    let item = items::identify(&first.text, category)?;
    let same = |other: &Drawing| items::identify(&other.text, category).is_some_and(|other| std::ptr::eq(other, item));
    if others.iter().all(same) { named.iter().find(|drawing| drawing.text == item.name) } else { None }
}

/// The columns where a name can begin: something letter-like there or in the next two columns, and nothing in the eight before.
fn begins(lit: &Lit) -> Vec<bool> {
    let lettered = |columns: std::ops::Range<usize>| lit.letter.get(columns.start..columns.end.min(WIDTH)).is_some_and(ink::any);
    (0..=WIDTH).map(|column| (FREE..WIDTH).contains(&column) && !lettered(column - FREE..column) && lettered(column..column + BEGINS)).collect()
}

/// An item line in a browser's picture: the ending " earned. (Category)", then the count that differs least, then the category's names, whole or shortened,
/// with nothing letter-like in the 8 columns left of them: one that fits, or several that are all one item. Unread when any step finds none or several, and
/// when a longer name that ends with one that fits could be there with its beginning hidden. Follows `_item_drawn`.
pub fn item_drawn(line: &Line, letters: LetterSet) -> Result<Option<GainLine>, Fault> {
    let font = FONT.of(letters);
    let Some(bracket) = bracket(letters)? else { return Ok(None) };
    if lowest_share(line, bracket) < FAINTEST {
        return Ok(None);
    }
    let lights: Vec<f64> = line.under(bracket).map(brightness).collect();
    let low = percentile(&lights, 10.0).ok_or(Fault("a bracket without ink"))?; // the line's own brightness, from its last bracket
    let lit = Lit::new(line, low);
    let width = WIDTH as i32;
    let endings = ENDINGS.of(letters).as_ref().map_err(Clone::clone)?;
    let Some((category, end)) = endings.iter().find(|(_, end)| fits(&lit, end, width - end.advance)) else { return Ok(None) };
    let end_pen = width - end.advance;
    let Some((amount, count)) = count(&lit, end_pen, letters)? else { return Ok(None) };
    let count_pen = end_pen - count.advance;
    let names = names(*category, letters)?;
    let begins = begins(&lit);
    let mut named = Vec::new();
    for (text, reach) in &names.shown {
        let left = usize::try_from(count_pen - reach).unwrap_or(0);
        if left >= FREE && begins.get(left.min(WIDTH)) == Some(&true) {
            let shown = drawing(font, text)?.ok_or(Fault("a name that cannot be drawn"))?;
            if fits(&lit, &shown, count_pen - shown.advance) {
                named.push(shown);
            }
        }
    }
    let Some(found) = the_one(&named, *category) else { return Ok(None) };
    for shown in &named {
        for (longer, _) in names.longer.get(&shown.text).into_iter().flatten().filter_map(|place| names.shown.get(*place)) {
            let other = drawing(font, longer)?.ok_or(Fault("a name that cannot be drawn"))?;
            if !clearly_absent(&lit, &other, shown, count_pen) {
                return Ok(None);
            }
        }
    }
    let mut whole: Ink = vec![0; WIDTH + 2 * PAD as usize]; // with PAD columns on each side
    for (drawing, pen) in [(found, count_pen - found.advance), (count, count_pen), (end, end_pen)] {
        whole.iter_mut().skip(usize::try_from(pen).unwrap_or(0)).zip(&drawing.ink).for_each(|(column, ink)| *column |= ink & FULL);
    }
    let whole = whole.get(PAD as usize..PAD as usize + WIDTH).unwrap_or(&[]);
    let lights: Vec<f64> = line.under(whole).map(faintest).collect();
    let strength = (percentile(&lights, 5.0).ok_or(Fault("a line without ink"))? / 255.0).min(1.0);
    Ok(Some(GainLine { kind: GainKind::Item.into(), amount: amount.into(), item: found.text.clone(), category: category.name().to_owned(), strength, drawn: true }))
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "gain_messages:MOST_ITEMS" => MOST_ITEMS,
    "gain_messages:LEAD" => LEAD,
    "gain_messages:EXTRA" => EXTRA,
    "gain_messages:BEGINS" => BEGINS,
    "gain_messages:CLEARLY_ABSENT" => CLEARLY_ABSENT,
    "gain_messages:PAD" => PAD,
}
