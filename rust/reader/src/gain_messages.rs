//! The EXP, meso and item messages at the lower right of the game. Follows `leafpeek/builtin/gain_messages.py`, where the measurements behind the numbers
//! are told; its letters and names, which other readers use too, are in `names.rs`.
//!
//! The newest line is at the bottom and pushes the others up. All lines end at the same column. The letters are Arial at 12 pixels without smoothing, with a
//! black shadow one pixel down and right, and the whole line fades into the background. Blending can only make ink brighter than its own share of the
//! colour, so ink is looked for in a range, not in one colour.

mod drawn;
mod line;

use std::collections::{BTreeSet, HashMap};

use picture::colours::{brightness, brightness_between};
use picture::{LetterSet, PerSet, View, median, percentile};
use types::{GainKind, GainLine, Reading, Value};

use crate::line_ink::{self as ink, Column, FULL, Ink};
use crate::names::{FONT, ROWS, item_name_among, known_in, known_readings_among};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::scale::Source;
use crate::status_bar;
use crate::tables::{items, straight};

use drawn::item_drawn;
use line::{COLOURS, Line, Range, WIDTH, faintest};

const LINES: usize = 6;
const PITCH: usize = 14;
/// What each kind of line says before its number.
const PHRASES: [(GainKind, &str); 3] = [(GainKind::Exp, "You received EXP (+"), (GainKind::PartyExp, "Bonus EXP for PARTY (+"), (GainKind::Mesos, "You have gained mesos (+")];
/// Weaker lines are not read.
const FAINTEST: f64 = 0.45;
/// A line this strong, ending in a bracket, should have been read: it is told as unread.
const FRESH: f64 = 0.85;

// Finding the messages.

pub struct GainMessages;

impl Panel for GainMessages {
    fn name(&self) -> &'static str {
        "gain_messages"
    }

    /// The messages are as high above the status bar's badge at every size, and end near the right edge of the game's picture.
    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let source = Source::Whole(context.whole);
        let badge = status_bar::badge(source).ok_or_else(|| NotFound::because("no_status_bar"))?;
        let (expected, _) = status_bar::expected_place(source);
        Ok(PanelPlace { x: right_edge(context.whole) + badge.x - expected - 1070, y: badge.y })
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&GainLines]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet("gain_lines"), ValueDefinition::quiet("gain_unread")] }
    }

    /// One place for each column where the game's picture can end: in a part, a column can be black because it was not sent.
    fn in_a_part(&self, context: &Context, found: PanelPlace) -> Vec<PanelPlace> {
        let (width, taken) = (context.whole.width() as i64, right_edge(context.whole));
        let ends = ends_before_bars(context.whole.height(), context.whole.width()).into_iter().chain([width]);
        ends.map(|end| PanelPlace { x: found.x - taken + end, ..found }).collect()
    }
}

/// Where the game's picture can end when it is narrower than the screen. The game's resolutions are 4:3, 16:10 and 16:9. Follows `_ends_before_bars`.
fn ends_before_bars(height: usize, width: usize) -> Vec<i64> {
    let end = |shape: f64| (width as i64 + (height as f64 * shape).round_ties_even() as i64).div_euclid(2);
    [4.0 / 3.0, 16.0 / 10.0, 16.0 / 9.0].into_iter().map(end).filter(|end| *end < width as i64 - 8).collect()
}

/// Where the game's picture ends. In full screen, a picture narrower than the screen has black bars left and right. Follows `_right_edge`.
fn right_edge(whole: View) -> i64 {
    let width = whole.width();
    let dark = |pixels: &[[u8; 3]]| pixels.as_flattened().iter().all(|value| *value <= 12);
    let barred = |end: &i64| {
        let end = usize::try_from(*end).unwrap_or(0) + 4;
        whole.rows().all(|row| dark(row.get(end..).unwrap_or(&[])) && dark(row.get(..width.saturating_sub(end)).unwrap_or(&[])))
    };
    ends_before_bars(whole.height(), width).into_iter().find(barred).unwrap_or(width as i64)
}

// What the letters look like.

/// The text as it is drawn: a capital I as an l, a curly apostrophe as a straight one. Follows `_letters`.
fn as_drawn(text: &str) -> String {
    straight(text).replace('I', "l")
}

fn made<T>(once: &Result<T, Fault>) -> Result<&T, Fault> {
    once.as_ref().map_err(Clone::clone)
}

/// The pen's column at the beginning of a text that ends where all lines end.
fn pen_of(text: &str, letters: LetterSet) -> Result<i32, Fault> {
    Ok(WIDTH as i32 - FONT.of(letters).advance(text)?)
}

/// The ink of a whole line with this text.
fn whole_line(text: &str, letters: LetterSet) -> Result<Ink, Fault> {
    ink::drawn(FONT.of(letters), text, WIDTH, pen_of(text, letters)?)
}

/// The bracket that every line ends with; None when the letters have none.
static BRACKET: PerSet<Result<Option<Ink>, Fault>> = PerSet::new(|letters| if FONT.of(letters).can_draw(")") { whole_line(")", letters).map(Some) } else { Ok(None) });

fn bracket(letters: LetterSet) -> Result<Option<&'static Ink>, Fault> {
    made(BRACKET.of(letters)).map(Option::as_ref)
}

/// For each letter, the others that a bright ground can make look like it (`Font::lit_from`).
static LIT_FROM: PerSet<HashMap<String, Vec<(String, usize)>>> =
    PerSet::new(|letters| FONT.of(letters).letters().map(|(letter, _)| (letter.to_owned(), FONT.of(letters).lit_from(letter))).collect());

fn lit_from(letter: char, letters: LetterSet) -> &'static [(String, usize)] {
    LIT_FROM.of(letters).get(letter.encode_utf8(&mut [0; 4]) as &str).map_or(&[], Vec::as_slice)
}

/// Where a phrase with a number of digits must be. Follows `_Layout`.
struct Layout {
    kind: GainKind,
    digits: usize,
    ink: Ink,
    shadow: Ink,
    first_digit: usize,
}

/// Each phrase's place for each number of digits. A phrase that the letters cannot draw is left out, so its lines are not read. Follows `_layouts`.
static LAYOUTS: PerSet<Result<Vec<Layout>, Fault>> = PerSet::new(|letters| {
    let font = FONT.of(letters);
    let mut found = Vec::new();
    for (kind, phrase) in PHRASES.into_iter().filter(|(_, phrase)| font.can_draw(&format!("{phrase})0"))) {
        for digits in 1..8 {
            let first = pen_of(")", letters)? - digits * font.advance("0")?;
            let said = ink::drawn(font, phrase, WIDTH, first - font.advance(phrase)?)?;
            let ink = ink::joined(&said, &whole_line(")", letters)?, |one, other| one | other);
            found.push(Layout { kind, digits: digits as usize, shadow: ink::shadow(&ink), ink, first_digit: first.max(0) as usize });
        }
    }
    Ok(found)
});

/// The digits that the letters have, each with its ink, as wide as it moves the pen. Follows `_digits`.
static DIGITS: PerSet<Result<Vec<(char, Ink)>, Fault>> = PerSet::new(|letters| {
    let font = FONT.of(letters);
    let mut found = Vec::new();
    for digit in "0123456789".chars() {
        let text = digit.to_string();
        if font.can_draw(&text) {
            found.push((digit, ink::drawn(font, &text, font.advance(&text)?.max(0) as usize, 0)?));
        }
    }
    Ok(found)
});

// Lines with a number.

/// How much darker than ink at the line's strength a pixel may be and still look like ink: the strength is an estimate, often too high.
const DARKER: f64 = 40.0;
/// Ink is brighter than its shadow by at least this share of its brightness.
const SHADOW: f64 = 0.3;
/// A digit is refused when this share of the pixels in which it differs from another one speaks for that one.
const FOR_ANOTHER: f64 = 0.8;
/// How much brighter than its shadow a phrase's ink is at least.
const BRIGHTER: f64 = 50.0;

/// Whether the digit read in this cell could be another one, by brightness and shadow alone. `low` is how bright the line's ink is at least. What is behind a
/// line can change the colour of its ink, and then the ink left over can be that of a smaller digit: an 8 without its left side is a 3. Such ink is still
/// bright and has its shadow. Follows `_could_be_another`.
fn could_be_another(line: &Line, first: usize, digit: char, low: f64, letters: LetterSet) -> Result<bool, Fault> {
    let digits = made(DIGITS.of(letters))?;
    let (_, own) = digits.iter().find(|(one, _)| *one == digit).ok_or(Fault("a digit without ink"))?;
    let bright = line.marked(|pixel| brightness(pixel) >= low - DARKER);
    let shaded = line.falls(brightness, SHADOW * low);
    // The last column of the cell has no neighbour in it, so it never looks like ink.
    let mut looks: Ink = bright.iter().zip(&shaded).skip(first).take(own.len()).map(|(bright, shaded)| bright & shaded).collect();
    if let Some(last) = looks.last_mut() {
        *last = 0;
    }
    let speaks = |other: &Ink| {
        let differ = ink::joined(own, other, |own, other| own ^ other);
        let same = ink::count(looks.iter().zip(other).zip(&differ).map(|((looks, other), differ)| !(looks ^ other) & differ));
        f64::from(same) >= FOR_ANOTHER * f64::from(ink::count(differ))
    };
    Ok(digits.iter().filter(|(one, _)| *one != digit).any(|(_, other)| speaks(other)))
}

/// The mean of the fainter of green and red over this ink. The sum is of whole numbers, so its order does not matter.
fn mean_light(line: &Line, ink: &[Column]) -> f64 {
    let (sum, count) = line.under(ink).fold((0_u32, 0_u32), |(sum, count), [_, green, red]| (sum + u32::from(green.min(red)), count + 1));
    f64::from(sum) / f64::from(count)
}

/// A line of EXP or mesos. Follows `_phrase`, whose multiplication that asks for all phrases at once only saves time in Python.
fn phrase(line: &Line, context: &Context) -> Result<Option<GainLine>, Fault> {
    let letters = context.letters;
    let mut best: Option<(f64, &Layout, [f64; 3], f64)> = None;
    for layout in made(LAYOUTS.of(letters))? {
        // Most places hold no such phrase, and this is quick to see.
        if mean_light(line, &layout.ink) - mean_light(line, &layout.shadow) < BRIGHTER {
            continue;
        }
        let lights: Vec<f64> = line.under(&layout.ink).map(faintest).collect();
        let strength = (percentile(&lights, 5.0).ok_or(Fault("a phrase without ink"))? / 255.0).min(1.0); // some of the ink is always on something dark
        if strength < FAINTEST {
            continue;
        }
        for colour in COLOURS {
            let range = Range::new(colour, strength, context.browser);
            let fitting = line.under(&layout.ink).filter(|pixel| range.holds(*pixel)).count();
            let missing = 1.0 - fitting as f64 / lights.len() as f64;
            if best.is_none_or(|(least, ..)| missing < least) {
                best = Some((missing, layout, colour, strength));
            }
        }
    }
    let Some((_, layout, colour, strength)) = best.filter(|(missing, ..)| *missing <= 0.08) else { return Ok(None) };
    let range = Range::new(colour, strength, context.browser);
    let (marked, digits) = (line.marked(|pixel| range.holds(pixel)), made(DIGITS.of(letters))?);
    let wide = FONT.of(letters).advance("0")?.max(0) as usize;
    let mut amount = 0;
    for place in 0..layout.digits {
        let first = layout.first_digit + place * wide;
        let cost = |ink: &Ink| {
            let cell = || marked.iter().skip(first).take(wide);
            2 * ink::count(ink.iter().zip(cell()).map(|(digit, cell)| digit & !cell)) + ink::count(ink.iter().zip(cell()).map(|(digit, cell)| cell & !digit))
        };
        let mut costs: Vec<(u32, char)> = digits.iter().map(|(digit, ink)| (cost(ink), *digit)).collect();
        costs.sort_unstable();
        let [(least, digit), (next, _), ..] = costs.as_slice() else { return Ok(None) };
        if costs.len() < 10 || *least > 6 || next - least < 3 {
            return Ok(None); // a digit that the letters lack could be any
        }
        if could_be_another(line, first, *digit, strength * brightness_between(colour), letters)? {
            return Ok(None);
        }
        amount = 10 * amount + i64::from(digit.to_digit(10).unwrap_or(0));
    }
    Ok(Some(GainLine { kind: layout.kind.into(), amount, item: String::new(), category: String::new(), strength, drawn: false }))
}

// Lines with an item.

/// The most pixels a name may have gained from what is behind it.
const MOST_LIT: usize = 3;
/// How much brighter than a shadow can be at the line's strength a pixel must be to be no shadow. The strength is an estimate.
const NO_SHADOW: f64 = 30.0;
/// How wide a shortened name with its "..." may be.
const SHORT: (i32, i32) = (70, 105);
/// A longer name's beginning is taken as there when this share of its lower right edge is brighter than its shadow.
const MOST_THERE: f64 = 0.5;
/// By at least this share of the line's strength: a see-through window of the game leaves about 0.3 of it, a solid one nothing.
const FAINT: f64 = 0.15;
/// A pixel of ink's colour is letter-like when it is this share of the line's strength brighter than the pixel down and right of it.
const SHARP: f64 = 0.7;

/// The faintest pixel of this ink, as a share of full light.
fn lowest_share(line: &Line, ink: &[Column]) -> f64 {
    line.under(ink).map(faintest).fold(255.0, f64::min) / 255.0
}

/// The letters that something bright made another one from, each with how many pixels were added.
type Ways = Vec<(&'static str, usize)>;

/// For each letter of the whole line `text`, the letters that something bright behind it made it from. Ink casts a shadow and light does not, so only a
/// letter that lacks the shadow of its added ink has any. Follows `_made_from`.
fn made_from(line: &Line, text: &str, strength: f64, letters: LetterSet) -> Result<Vec<Ways>, Fault> {
    let font = FONT.of(letters);
    let mut pen = pen_of(text, letters)?;
    let shadow = ink::shadow(&ink::drawn(font, text, WIDTH, pen)?);
    let brightest = (1.0 - strength) * 255.0 + NO_SHADOW;
    let bright = line.marked(|pixel| pixel.iter().any(|value| f64::from(*value) > brightest));
    let mut found = Vec::new();
    for letter in text.chars() {
        let (mut ways, letter_text) = (Vec::new(), letter.to_string());
        for (other, added) in lit_from(letter, letters) {
            let (whole, part) = (ink::drawn(font, &letter_text, WIDTH, pen)?, ink::drawn(font, other, WIDTH, pen)?);
            let cast = ink::moved(&ink::joined(&whole, &part, |whole, part| whole & !part)); // where the added ink alone casts a shadow
            if cast.iter().zip(&shadow).zip(&bright).any(|((cast, shadow), bright)| cast & shadow & bright != 0) {
                ways.push((other.as_str(), *added));
            }
        }
        found.push(ways);
        pen += font.advance(&letter_text)?;
    }
    Ok(found)
}

/// Every text that the letters from `name` on can have been, with at most `left` pixels added.
fn tries(name: &[(char, Ways)], left: usize) -> Vec<String> {
    let Some(((letter, ways), rest)) = name.split_first() else { return vec![String::new()] };
    let own = letter.to_string();
    let mut found = Vec::new();
    for (letter, added) in std::iter::once((own.as_str(), 0)).chain(ways.iter().copied()) {
        if let Some(left) = left.checked_sub(added) {
            found.extend(tries(rest, left).into_iter().map(|rest| format!("{letter}{rest}")));
        }
    }
    found
}

/// The one known name that a name no item has really shows, or None. Something bright behind a letter can make it look like another: an i whose gap below the
/// dot is lit up is an l. `text` is the whole line as read, beginning with `name`, its capital I's still as l's. Follows `_put_right`.
fn put_right(line: &Line, text: &str, name: &str, category: &str, strength: f64, letters: LetterSet) -> Result<Option<String>, Fault> {
    let few = |ways: Ways| ways.into_iter().filter(|(_, added)| *added <= MOST_LIT).collect::<Ways>();
    let could_be: Vec<(char, Ways)> = name.chars().zip(made_from(line, text, strength, letters)?.into_iter().map(few)).collect();
    if could_be.iter().all(|(_, ways)| ways.is_empty()) {
        return Ok(None);
    }
    let mut found: BTreeSet<String> = tries(&could_be, MOST_LIT).iter().flat_map(|text| known_readings_among(text, |name| known_in(name, category))).collect();
    Ok(if found.len() == 1 { found.pop_first() } else { None })
}

/// Whether two readings of a letter can be of the same one: equal, or both made from one letter by something bright behind it. Follows `_one_letter`.
fn one_letter(one: char, other: char, letters: LetterSet) -> bool {
    let all = |letter: char| std::iter::once(letter.to_string()).chain(lit_from(letter, letters).iter().map(|(from, _)| from.clone()));
    one == other || all(one).any(|one| all(other).any(|other| one == other))
}

/// Whether two readings of item lines can be of one message, by their names and categories: equal, one a shortened form of the other, or, when the tables lack
/// one of them, with letters that something bright behind them changed. Two known names that differ are two items, even when they differ in one letter.
/// `letters` are those that the lines were read with. Follows `alike`.
pub fn alike(one: &GainLine, other: &GainLine, letters: LetterSet) -> bool {
    if (&one.item, &one.category) == (&other.item, &other.category) {
        return true;
    }
    let misread = !(known_in(&one.item, &one.category) && known_in(&other.item, &other.category));
    let same = |a: &[char], b: &[char]| a == b || misread && a.len() == b.len() && a.iter().zip(b).all(|(a, b)| one_letter(*a, *b, letters));
    let characters = |text: &str| as_drawn(text).chars().collect::<Vec<_>>();
    let (a, b) = (characters(&one.item), characters(&other.item));
    let dots = ['.'; 3];
    let ends = [&a, &b].into_iter().filter(|text| text.ends_with(&dots)).map(|text| text.len() - 3).min();
    let categories = same(&characters(&one.category), &characters(&other.category));
    let Some(shown) = ends else { return same(&a, &b) && categories };
    // Shortened: only the letters that both show are compared. None when the whole name is shorter than the shortened one.
    let begun = |text: &[char]| text.strip_suffix(&dots).unwrap_or(text).get(..shown).map(<[char]>::to_vec);
    begun(&a).zip(begun(&b)).is_some_and(|(a, b)| same(&a, &b) && categories)
}

/// The ways in which the game can show the category's names, whole or shortened, that end with a space and `name`: "Blue Snail Shell" for "Snail Shell". All
/// as they are drawn, `name` too. Follows `_longer`.
fn longer(name: &str, category: &str, letters: LetterSet) -> Result<BTreeSet<String>, Fault> {
    let (whole_end, begun) = (format!(" {name}"), name.strip_suffix("...").map(|stem| format!(" {stem}")));
    let mut found = BTreeSet::new();
    for item in items::table().iter().filter(|item| item.category.name() == category) {
        let whole = as_drawn(item.name);
        for (at, part) in begun.iter().flat_map(|begun| whole.match_indices(begun.as_str())) {
            let end = at + part.len();
            if end < whole.len() {
                found.extend(whole.get(..end).map(|shown| format!("{shown}...")));
            }
        }
        if whole.ends_with(&whole_end) {
            found.insert(whole);
        }
    }
    let font = FONT.of(letters);
    let mut kept = BTreeSet::new();
    for text in found.into_iter().filter(|text| font.can_draw(text)) {
        if !text.ends_with("...") || (SHORT.0..=SHORT.1).contains(&font.advance(&text)?) {
            kept.insert(text);
        }
    }
    Ok(kept)
}

/// Whether the line can say `longer`, which ends with `text`, both whole lines: at least MOST_THERE of the lower right edge of its extra letters is brighter
/// by FAINT than the pixel below and to the right, as ink is beside its shadow, also under a see-through window. False when it is wider than the area, as
/// the game shortens such a name. Follows `_there`.
fn there(line: &Line, text: &str, longer: &str, strength: f64, letters: LetterSet) -> Result<bool, Fault> {
    let font = FONT.of(letters);
    let pen = pen_of(longer, letters)?;
    if pen < 8 {
        return Ok(false); // no room for the empty columns that a line begins after (`first_column`)
    }
    let whole = ink::drawn(font, longer, WIDTH, pen)?;
    let extra = ink::joined(&ink::edge(&whole), &whole_line(text, letters)?, |edge, own| edge & !own);
    let drops = line.drops(&extra, |[blue, green, red]| f64::from(blue.min(green).min(red)));
    let sharp = drops.iter().filter(|drop| **drop >= FAINT * 255.0 * strength).count();
    Ok(ink::share(sharp as u32, drops.len() as u32).is_some_and(|share| share >= MOST_THERE))
}

/// A line that was read: what it says, from its name on, and the parts of it that are asked about.
struct Said<'a> {
    name: &'a str,
    /// The line after the name, with the count in its first 2 + `digits` characters.
    rest: &'a str,
    digits: usize,
    category: &'a str,
    strength: f64,
}

/// Whether a line read with a name that the tables have could really say something else. Such a line counts as not read. It is, when
///
/// - a letter of the name or a digit of the count was made by something bright behind it, such as an 8 from a 3 (the name's letters are not asked about when
///   it is `proved`: put right, as the only known name that fits);
/// - a shortened name is not as wide as the game cuts names, so its beginning is lost; or
/// - a longer name that ends with this one can be there: where the last bracket is on something bright, the strength comes out too high, and the beginning of
///   a name on darker ground is then too dark to be ink ("Blue Snail Shell" read as "Snail Shell").
///
/// Follows `_doubtful`.
fn doubtful(line: &Line, said: &Said, proved: bool, letters: LetterSet) -> Result<bool, Fault> {
    let name = as_drawn(said.name);
    if name.ends_with("...") && !(SHORT.0..=SHORT.1).contains(&FONT.of(letters).advance(&name)?) {
        return Ok(true);
    }
    let (text, long) = (format!("{name}{}", said.rest), name.chars().count());
    let ways = made_from(line, &text, said.strength, letters)?;
    if ways.iter().take(long + 2 + said.digits).skip(if proved { long } else { 0 }).any(|ways| !ways.is_empty()) {
        return Ok(true);
    }
    for longer in longer(&name, said.category, letters)? {
        if there(line, &text, &format!("{longer}{}", said.rest), said.strength, letters)? {
            return Ok(true);
        }
    }
    Ok(false)
}

/// An item line taken apart: "Orange Potion x12 earned. (Use)" gives the name, the count's digits and the category. Follows the pattern `ITEM`: a name, however
/// many spaces it has, then the last count.
fn taken_apart(text: &str) -> Option<(&str, &str, &str)> {
    let (said, category) = text.strip_suffix(')')?.rsplit_once(" earned. (")?;
    let (name, count) = said.rsplit_once(" x")?;
    let word = !category.is_empty() && category.chars().all(|c| c.is_alphanumeric() || c == '_');
    let number = !count.is_empty() && count.chars().all(|c| c.is_ascii_digit());
    (word && number && !name.is_empty()).then_some((name, count, category))
}

/// An item line, read letter by letter. Every pixel of its ink must be explained. A name that no item has is put right when a letter of it turns out to be a
/// smaller one with something bright behind it (`put_right`), and is otherwise given as it is. A line with a known name that could really say something else
/// is not read (`doubtful`). When no text is found, as over pale ground, whose colour passes as ink, the line is tried by its shadows (`item_by_shadow`).
/// Follows `_item`.
fn item(line: &Line, letters: LetterSet) -> Result<Option<GainLine>, Fault> {
    let Some(bracket) = bracket(letters)? else { return Ok(None) };
    let top = lowest_share(line, bracket);
    for colour in COLOURS.into_iter().filter(|_| top >= FAINTEST) {
        for lower in [0.0, 0.03, 0.06, 0.11] {
            // The bracket may be on something bright. It is asked first: most places hold no message.
            let strength = top - lower;
            let range = Range::new(colour, strength, false);
            if !line.under(bracket).all(|pixel| range.holds(pixel)) {
                continue;
            }
            let marked = line.marked(|pixel| range.holds(pixel));
            let Some(start) = first_column(&marked) else { continue }; // its beginning may be left of the area
            let shown = marked.get(start..).unwrap_or(&[]);
            let texts = FONT.of(letters).texts(ink::mask(shown).view(), None, Some(2))?;
            let [text] = texts.as_slice() else { continue };
            let Some((read, count, category)) = taken_apart(text) else { continue };
            let Some(mut name) = item_name_among(read, |name| known_in(name, category)) else { continue };
            let right = if known_in(&name, category) { None } else { put_right(line, text, read, category, strength, letters)? };
            let proved = right.is_some();
            name = right.unwrap_or(name);
            let said = Said { name: &name, rest: text.get(read.len()..).unwrap_or(""), digits: count.len(), category, strength };
            if known_in(&name, category) && doubtful(line, &said, proved, letters)? {
                return Ok(None);
            }
            let Ok(amount) = count.parse() else { return Ok(None) }; // more digits than a number can have here; Python would give even that
            let begun: Ink = marked.iter().enumerate().map(|(column, pixels)| if column < start { 0 } else { *pixels }).collect();
            let lights: Vec<f64> = line.under(&begun).map(faintest).collect();
            let strength = percentile(&lights, 5.0).ok_or(Fault("a line without ink"))? / 255.0;
            return Ok(Some(GainLine { kind: GainKind::Item.into(), amount, category: category.to_owned(), item: name, strength, drawn: false }));
        }
    }
    item_by_shadow(line, bracket, letters)
}

/// The second try for a line of LeafPeek's own capture that could not be taken apart by colour: over almost white ground the ground passes as ink, but only
/// ink casts a shadow. The line is read by drawing, as in a browser's pictures (`item_drawn`), and then has to say exactly that (`says`), since a name is told
/// at its first reading. A name that ends a longer known one ("Leaf" of "Maple Leaf") is never read here: a window over its beginning can look just like
/// ground. Follows `_item_by_shadow`.
fn item_by_shadow(line: &Line, bracket: &[Column], letters: LetterSet) -> Result<Option<GainLine>, Fault> {
    if cast(line, bracket) < FAINTEST {
        return Ok(None); // most places hold no message, and this is quick to see
    }
    let Some(found) = item_drawn(line, letters)? else { return Ok(None) };
    let (name, count) = (as_drawn(&found.item), found.amount.to_string());
    let rest = format!(" x{count} earned. ({})", found.category);
    let Some(strength) = says(line, &name, &rest, letters)? else { return Ok(None) };
    let said = Said { name: &name, rest: &rest, digits: count.len(), category: &found.category, strength };
    if !longer(&name, &found.category, letters)?.is_empty() || doubtful(line, &said, false, letters)? {
        return Ok(None);
    }
    Ok(Some(GainLine { strength, ..found }))
}

/// The strength of this ink, judged by how much brighter it is than its own shadow: what is behind a line adds about the same to both. Follows `_cast`.
fn cast(line: &Line, ink: &[Column]) -> f64 {
    // Ink without an edge gives 1 in Python too, where the middle of nothing is no number and `min` then keeps the 1.
    median(&line.drops(&ink::edge(ink), faintest)).map_or(1.0, |middle| (middle / 255.0).min(1.0))
}

/// The strength at which a line says exactly `name` and `rest`, the rest of the line from its count on, or None. All of the text's ink must have the colour,
/// and the columns of the name and the count may hold nothing else that looks like ink beside its shadow: that would be another letter, such as the g of a
/// name the tables lack where the known one has an a. Follows `_says`.
fn says(line: &Line, name: &str, rest: &str, letters: LetterSet) -> Result<Option<f64>, Fault> {
    let own = whole_line(&format!("{name}{rest}"), letters)?;
    let strength = cast(line, &own);
    let sharp = line.falls(faintest, SHARP * strength * 255.0);
    let (first, _) = ink::ends(&own).ok_or(Fault("a text without ink"))?;
    let ending = rest.find(" earned").and_then(|at| rest.get(at..)).ok_or(Fault("a line without its ending"))?;
    let end = pen_of(ending, letters)?.max(0) as usize;
    let fits = |colour: &[f64; 3]| {
        let range = Range::new(*colour, strength, false);
        let passes = line.marked(|pixel| range.holds(pixel));
        let covered = own.iter().zip(&passes).all(|(ink, passes)| ink & !passes == 0);
        let others = own.iter().zip(&passes).zip(&sharp).take(end).skip(first).any(|((ink, passes), sharp)| passes & sharp & !ink != 0);
        covered && !others
    };
    Ok(COLOURS.iter().any(fits).then_some(strength))
}

/// Whether a line that was not read ends in a fresh bracket, as every message that LeafPeek reads does: a message of another kind, or one it could not read.
/// Follows `_unread`.
fn unread(line: &Line, context: &Context) -> Result<bool, Fault> {
    let Some(bracket) = bracket(context.letters)? else { return Ok(false) };
    let (top, shadow) = (lowest_share(line, bracket), ink::shadow(bracket));
    Ok(top >= FRESH
        && COLOURS.into_iter().any(|colour| {
            let range = Range::new(colour, top, context.browser);
            line.under(bracket).all(|pixel| range.holds(pixel)) && !line.under(&shadow).any(|pixel| range.holds(pixel))
        }))
}

/// Where the text starts: after the last 8 empty columns in a row. None when the area's left edge comes first: the line may go on left of the area, and if it
/// is cut there inside a space (at most 7 empty columns), its last words would be read as the whole message. Follows `_first_column`.
fn first_column(ink: &[Column]) -> Option<usize> {
    let mut empty = 0;
    for (column, pixels) in ink.iter().enumerate().rev() {
        empty = if pixels & FULL == 0 { empty + 1 } else { 0 };
        if empty == 8 {
            return Some(column);
        }
    }
    None
}

struct GainLines;

impl Reader for GainLines {
    fn name(&self) -> &'static str {
        "gain_lines"
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 1064 - WIDTH as i64, y: -208, width: WIDTH as i64, height: (PITCH * (LINES - 1) + ROWS + 1) as i64, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &["gain_lines", "gain_unread"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let (mut read, mut not_read) = (Vec::new(), Vec::new());
        for place in 0..LINES {
            let line = Line::new(area, PITCH * (LINES - 1 - place))?;
            let found = match phrase(&line, context)? {
                Some(found) => Some(found),
                None if context.browser => item_drawn(&line, context.letters)?,
                None => item(&line, context.letters)?,
            };
            if found.is_none() && unread(&line, context)? {
                not_read.push(place as i64);
            }
            read.push(found);
        }
        Ok(vec![Reading::of(Value::Gains(read)), Reading::of(Value::Places(not_read))])
    }
}

/// For the comparison with Python only (`constants.rs`).
pub fn constants() -> Vec<crate::constants::Constant> {
    mod own {
        use super::{BRIGHTER, DARKER, FAINT, FAINTEST, FOR_ANOTHER, FRESH, LINES, MOST_LIT, MOST_THERE, NO_SHADOW, PITCH, SHADOW, SHARP, SHORT};
        crate::constants::constants! {
            "gain_messages:LINES" => LINES,
            "gain_messages:PITCH" => PITCH,
            "gain_messages:FAINTEST" => FAINTEST,
            "gain_messages:FRESH" => FRESH,
            "gain_messages:DARKER" => DARKER,
            "gain_messages:SHADOW" => SHADOW,
            "gain_messages:FOR_ANOTHER" => FOR_ANOTHER,
            "gain_messages:BRIGHTER" => BRIGHTER,
            "gain_messages:MOST_LIT" => MOST_LIT as i64,
            "gain_messages:NO_SHADOW" => NO_SHADOW,
            "gain_messages:SHORT" => SHORT,
            "gain_messages:MOST_THERE" => MOST_THERE,
            "gain_messages:FAINT" => FAINT,
            "gain_messages:SHARP" => SHARP,
        }
    }
    own::constants().into_iter().chain(line::constants()).chain(drawn::constants()).collect()
}
