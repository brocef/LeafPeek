//! The status bar: level, EXP, HP, MP, the character's name and job. Follows `leafpeek/builtin/status_bar.py`, where the measurements behind the
//! numbers are told. Positions are counted from the top left corner of the "LV." badge.

pub mod learning;

use std::sync::LazyLock;

use picture::colours::{self, brightness_between};
use picture::{
    Area, Best, DigitFile, Font, FontFile, Grid, LetterSet, Mask, PerSet, Pixels, View, best_match_from, blurred, columns, digits, dilated, dilated_cross, marked, mean, median,
    resized,
};
use types::{Reading, Unread, Value};

use crate::kept;
use crate::level_and_exp::{AtMost, LevelAndExp};
use crate::panels::{AreaSpec, Context, Fault, GroupCheck, NotFound, Panel, PanelPlace, Reader, Reasons, ValueDefinition};
use crate::scale::Source;
use crate::tables::templates;

pub const NAME: &str = "status_bar";

/// The width and height of the picture that the bar is found by.
pub const BADGE: (i64, i64) = (BADGE_WIDTH, 13);
/// Where the level stands, seen from the badge.
pub const LEVEL: (i64, i64) = (33, 0);
const BADGE_WIDTH: i64 = 27;
/// 1 is a perfect match; the same artwork at another scale reaches about 0.9.
const MATCH: f64 = 0.97;
/// The status bar can sit a pixel or two from its usual place.
const NEAR: i64 = 3;

// Finding the bar.

/// A label of the bar, and where it is, seen from the badge.
pub(crate) struct Label {
    pub(crate) picture: LazyLock<Pixels>,
    pub(crate) x: i64,
    pub(crate) y: i64,
}

pub(crate) static LV: Label = Label { picture: LazyLock::new(|| templates::LV.colours()), x: 0, y: 0 };
pub(crate) static HP: Label = Label { picture: LazyLock::new(|| templates::HP.colours()), x: 207, y: -6 };
pub(crate) static MP: Label = Label { picture: LazyLock::new(|| templates::MP.colours()), x: 316, y: -6 };
pub(crate) static EXP: Label = Label { picture: LazyLock::new(|| templates::EXP.colours()), x: 428, y: -6 };

/// Where the badge is in a picture whose interface is at its normal size: the interface is 1024 wide, centred at the bottom.
pub fn expected_place(source: Source) -> (i64, i64) {
    ((source.width() as i64 - 1024).div_euclid(2) + 125, source.height() as i64 - 24)
}

/// The best match of a small picture in a piece of the picture, as its place in the whole, when its score is at least `least`.
fn best_in(source: Source, small: &Pixels, (top, bottom): (i64, i64), (left, right): (i64, i64), least: f64) -> Option<PanelPlace> {
    let piece = source.piece((top, bottom), (left, right));
    // The limits are Python's, in 64 bits, and the scores have 32: the search takes a limit just below, and the last word is spoken here.
    let Best { score, row, column } = best_match_from(piece.view(), small.view(), (least as f32).next_down())?;
    (f64::from(score) >= least).then(|| PanelPlace { x: left + column as i64, y: top + row as i64 })
}

/// Where the label matches best within `NEAR` pixels of its place, seen from where the badge should be, if it matches at all. Follows `_find`.
fn find(source: Source, label: &Label, (x, y): (i64, i64)) -> Option<PanelPlace> {
    let small = &label.picture;
    let (x, y) = (x + label.x, y + label.y);
    let rows = ((y - NEAR).max(0), y + small.height() as i64 + NEAR);
    best_in(source, small, rows, ((x - NEAR).max(0), x + small.width() as i64 + NEAR), MATCH)
}

/// The badge in full screen under UI Size Ideal, where a picture with black bars above and below has the status bar at its normal size, but higher up. It is
/// still in the middle from left to right, so only its own columns are searched. Follows `find_above_black_bar`.
fn above_black_bar(source: Source) -> Option<PanelPlace> {
    let (x, _) = expected_place(source);
    best_in(source, &LV.picture, (0, source.height() as i64), ((x - NEAR).max(0), x + BADGE_WIDTH + NEAR), MATCH)
}

/// The badge at either of its places, for the panels that are found by it.
pub fn badge(source: Source) -> Option<PanelPlace> {
    find(source, &LV, expected_place(source)).or_else(|| above_black_bar(source))
}

/// Where the badge is, or why it cannot be found. Follows `StatusBar.locate`.
pub fn locate(source: Source) -> Result<PanelPlace, NotFound> {
    let expected = expected_place(source);
    if let Some(place) = find(source, &LV, expected) {
        return Ok(place);
    }
    if [&HP, &MP, &EXP].into_iter().any(|label| find(source, label, expected).is_some()) {
        return Err(NotFound::because("covered"));
    }
    if let Some(place) = above_black_bar(source) {
        return Ok(place);
    }
    // Nothing of the bar at its normal size: drawn at another scale, or covered, or not shown (login, loading).
    if at_another_scale(source) {
        let unread = Unread { part: "bar", code: ANOTHER_SCALE, facts: Vec::new(), place: None };
        return Err(NotFound { reason: ANOTHER_SCALE, unread: vec![unread] });
    }
    Err(NotFound::because("display_mode_unknown"))
}

// The bar at a scale that LeafPeek does not read.

/// Every size the game offers, in a window or as a resolution in full screen.
const GAME_SIZES: [(i64, i64); 10] = [(800, 600), (1024, 768), (1280, 720), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440), (2560, 1600), (2732, 1536), (3840, 2160)];
/// The badge at its right scale scores 0.973 at least, anything else 0.611 at most.
const OTHER_SCALE: f64 = 0.79;
pub(crate) const ANOTHER_SCALE: &str = "another_scale";
/// The highest title bar of a window in a browser's picture, before a Retina screen doubles it.
const TITLE_BAR: i64 = 48;
/// Pixels by which the picture's width may differ from the game's.
const FRAME: i64 = 2;

/// A scale at which UI Size Default can draw the interface in a picture, and where the badge then is.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct DefaultScale {
    pub scale: f64,
    pub x: f64,
    pub y: f64,
}

/// Python's `round(value, 4)` for a scale. Python rounds the number's exact decimal digits, as writing it with four of them does.
pub(crate) fn four_digits(value: f64) -> f64 {
    format!("{value:.4}").parse().unwrap_or(value)
}

/// Python's `round(value)`: a half goes to the even neighbour.
fn rounded(value: f64) -> i64 {
    value.round_ties_even() as i64
}

/// Each scale at which UI Size Default can draw the badge in a picture of this size, but for 1 and 2, which LeafPeek reads. Follows
/// `titled_windows` and `default_scales`.
pub fn default_scales(width: i64, height: i64) -> Vec<DefaultScale> {
    // Each game size, as its height and how many pixels of the picture one of its pixels takes, whose window with a title bar gives this size.
    let windows: Vec<(i64, i64)> = GAME_SIZES
        .iter()
        .flat_map(|(w, h)| [(w, *h, 1), (w, *h, 2)])
        .filter(|(w, h, dots)| (width - dots * *w).abs() <= FRAME && 0 < height - dots * h && height - dots * h <= dots * TITLE_BAR)
        .map(|(_, h, dots)| (h, dots))
        .collect();
    let larger = |h: i64| (h as f64 / 768.0).max(1.0);
    let mut ways: Vec<(f64, f64)> = windows.iter().map(|(h, dots)| (*dots as f64 * larger(*h), height as f64)).collect();
    if windows.iter().all(|(h, _)| *h > 768) {
        for (w, h) in std::iter::once((width, height)).chain(GAME_SIZES).filter(|(w, h)| *w <= width && *h <= height) {
            let stretch = (width as f64 / w as f64).min(height as f64 / h as f64);
            ways.push((stretch * larger(h), (height as f64 + h as f64 * stretch) / 2.0));
        }
    }
    let mut known: Vec<(f64, i64)> = Vec::new();
    let mut found = Vec::new();
    for (scale, bottom) in ways {
        let key = (four_digits(scale), rounded(bottom));
        if (scale - 1.0).abs() >= 0.01 && (scale - 2.0).abs() >= 0.01 && !known.contains(&key) {
            known.push(key);
            found.push(DefaultScale { scale, x: width as f64 / 2.0 - (512.0 - 125.0) * scale, y: bottom - 24.0 * scale });
        }
    }
    found
}

/// The badge enlarged with smoothing, as UI Size Default draws it; with `filtered` also sharpened: the picture plus 1.1 times its difference from
/// a blurred copy. Follows `drawn_badge`.
pub fn drawn_badge(scale: f64, filtered: bool) -> Pixels {
    let badge = LV.picture.view();
    let size = |length: usize| rounded(length as f64 * scale).max(1) as usize;
    let drawn = resized(badge, size(badge.height()), size(badge.width()));
    if !filtered {
        return drawn;
    }
    let plain = Grid::made(drawn.height(), drawn.width(), |row, column| drawn.view().pixel(row, column).unwrap_or_default().map(f32::from));
    let soft = blurred(&plain, 0.55 * scale);
    Pixels::by_rows(drawn.height(), drawn.width(), |row, pixels| {
        for ((pixel, sharp), soft) in pixels.iter_mut().zip(plain.row(row)).zip(soft.row(row)) {
            for ((value, sharp), soft) in pixel.iter_mut().zip(sharp).zip(soft) {
                // Held between 0 and 255, then cut down to a whole number, as NumPy's `clip` and `astype` do.
                *value = (sharp + 1.1_f32 * (sharp - soft)).clamp(0.0, 255.0) as u8;
            }
        }
    })
}

/// Whether the badge is there at one of the scales that UI Size Default can give at this picture's size. Follows `other_scale`, whose best score
/// is only compared with `OTHER_SCALE`; so the first scale that reaches it is enough.
fn at_another_scale(source: Source) -> bool {
    default_scales(source.width() as i64, source.height() as i64).into_iter().any(|at| {
        let near = rounded(3.0 * at.scale).max(4);
        let (x, y) = (rounded(at.x), rounded(at.y));
        [false, true].into_iter().any(|filtered| {
            let drawn = drawn_badge(four_digits(at.scale), filtered);
            let rows = ((y - near).max(0), y + drawn.height() as i64 + near);
            best_in(source, &drawn, rows, ((x - near).max(0), x + drawn.width() as i64 + near), OTHER_SCALE).is_some()
        })
    })
}

// Telling ink from the bar.

/// Numbers are brighter than this; the bar behind them is 93 or less.
const INK: f64 = 140.0;
/// The level's two tiles are brighter than this; the gap between them is 31 or less.
const TILE: f64 = 90.0;
/// A pixel of the level's digits has its lowest colour above `WHITE` or is brighter than `DIGIT`.
const WHITE: u8 = 170;
const DIGIT: f64 = 215.0;
/// How much the bar behind a job or name may vary within one row before it counts as covered.
const STEADY: f64 = 4.0;

fn bright(pixel: &[u8; 3]) -> f64 {
    colours::brightness(*pixel)
}

fn lowest(pixel: &[u8; 3]) -> u8 {
    pixel.iter().copied().fold(u8::MAX, u8::min)
}

/// White characters and green brackets. The EXP area also holds the bright edge at the end of the EXP bar, which spans every row, while
/// characters never reach the top or bottom row: columns whose ink does are left out. Follows `number_ink`.
pub(crate) fn number_ink(area: View) -> Mask {
    let ink = |pixel: &[u8; 3]| bright(pixel) > INK;
    let (first, last) = (area.row(0), area.row(area.height().saturating_sub(1)));
    Pixels::by_rows(area.height(), area.width(), |row, values| {
        for ((value, pixel), (above, below)) in values.iter_mut().zip(area.row(row)).zip(first.iter().zip(last)) {
            *value = [if ink(pixel) && !ink(above) && !ink(below) { 255 } else { 0 }];
        }
    })
}

// Letters.

static NUMBERS: PerSet<Font> = PerSet::new(|set| Font::load(FontFile::Numbers, set));
/// Letters and digits alone, without the signs.
static NAMES: PerSet<Font> = PerSet::new(|set| names_without(set, &[]));
/// Without the capital I, which has exactly the pixels of a small l: every I is read as l.
static NAMES_FOLDED: PerSet<Font> = PerSet::new(|set| names_without(set, &["I"]));
static LEVELS: PerSet<Vec<(String, Mask)>> = PerSet::new(|set| digits(DigitFile::Level, set));

fn names_without(set: LetterSet, left_out: &[&str]) -> Font {
    let names = Font::load(FontFile::Names, set);
    let kept = |letter: &str| !letter.is_empty() && letter.chars().all(char::is_alphanumeric) && !left_out.contains(&letter);
    Font::new(names.letters().filter(|(letter, _)| kept(letter)).map(|(letter, glyph)| (letter.to_owned(), glyph.clone())))
}

const JOBS: [&str; 23] = [
    "Beginner",
    "Swordman",
    "Fighter",
    "Page",
    "Spearman",
    "Crusader",
    "White Knight",
    "Dragon Knight",
    "Magician",
    "Wizard",
    "Cleric",
    "Mage",
    "Priest",
    "Archer",
    "Hunter",
    "Crossbowman",
    "Ranger",
    "Sniper",
    "Rogue",
    "Assassin",
    "Bandit",
    "Hermit",
    "Chief Bandit",
];

// The bar behind a job or a name.

/// One of the two texts whose background is checked, and the bar's colour (blue, green, red) behind each of its rows.
pub(crate) struct Behind {
    pub(crate) rows: [[f64; 3]; 11],
    name: bool,
}

pub(crate) const JOB: Behind = Behind {
    rows: [
        [90.0, 86.0, 78.0],
        [86.0, 80.0, 72.0],
        [83.0, 77.0, 68.0],
        [79.0, 74.0, 66.0],
        [76.0, 71.0, 63.0],
        [74.0, 69.0, 60.0],
        [71.0, 65.0, 58.0],
        [69.0, 63.0, 55.0],
        [66.0, 61.0, 53.0],
        [64.0, 59.0, 50.0],
        [62.0, 57.0, 49.0],
    ],
    name: false,
};
const CHARACTER: Behind = Behind {
    rows: [
        [62.0, 57.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 49.0],
        [63.0, 58.0, 50.0],
        [63.0, 58.0, 50.0],
        [62.0, 57.0, 49.0],
        [62.0, 57.0, 49.0],
    ],
    name: true,
};
/// The one colour that the game draws directly above, below and beside a letter.
const EDGE: [f64; 3] = [69.0, 62.0, 56.0];
/// How far a pixel's brightness may be from the edge's or the bar's.
const NEAR_EDGE: f64 = 2.0;
/// How far red less blue may be from the bar's own.
const NEAR_TINT: f64 = 3.0;

/// Whether the mask has this pixel.
fn lit(mask: &Mask, row: usize, column: usize) -> bool {
    mask.view().row(row).get(column).is_some_and(|[value]| *value != 0)
}

/// How far a name in a browser's picture is from its edge all around it and the plain bar everywhere else: the largest difference in brightness,
/// and in tint. A cover over part of a letter also hides that part's edge, or leaves an edge with no letter. `near` is the ink and the pixels
/// around it. Follows `_off_the_bar`.
fn off_the_bar(area: View, behind: &Behind, ink: &Mask, near: &Mask) -> Result<(f64, f64), Fault> {
    let mut seen = Vec::new();
    let mut plain = Vec::new();
    for (row, (pixels, its)) in area.rows().zip(&behind.rows).enumerate() {
        for (_, pixel) in pixels.iter().enumerate().filter(|(column, _)| !lit(near, row, *column)) {
            seen.push(bright(pixel));
            plain.push(brightness_between(*its));
        }
    }
    // How much darker the picture is as a whole.
    let nothing = Fault("a name without any plain bar beside it");
    let darker = mean(&seen).ok_or(nothing.clone())? / mean(&plain).ok_or(nothing)?;
    let (beside, away_from) = (dilated_cross(ink.view()), dilated(ink.view(), 3, 5));
    let (mut edge, mut tint) = (0.0_f64, 0.0_f64);
    for (row, (pixels, its)) in area.rows().zip(&behind.rows).enumerate() {
        for (column, pixel) in pixels.iter().enumerate() {
            if !lit(ink, row, column) {
                let wanted = brightness_between(if lit(&beside, row, column) { EDGE } else { *its });
                edge = edge.max((bright(pixel) - wanted * darker).abs());
            }
            // The tint is blended between pixels, so it counts only away from the letters and from the area's left end.
            if column >= 2 && !lit(&away_from, row, column) {
                let ([blue, _, red], [its_blue, _, its_red]) = (pixel.map(f64::from), *its);
                tint = tint.max((red - blue - (its_red - its_blue) * darker).abs());
            }
        }
    }
    Ok((edge, tint))
}

/// The ink of a name or job, or None when something covers part of its area. These texts have no closing bracket, and some letters differ only in
/// their top or bottom rows, so a cover would not show in the letters. The bar behind them has a known colour in each row, but for a faint edge
/// around the letters. Captures can be a little darker as a whole. Follows `_text_ink`.
fn text_ink(area: View, behind: &Behind, browser: bool) -> Result<Option<Mask>, Fault> {
    let ink = marked(area, |pixel| lowest(pixel) > WHITE);
    let near = dilated(ink.view(), 3, 3);
    // For each row the middle value of its plain pixels, colour by colour.
    let mut middle: Vec<[f64; 3]> = Vec::new();
    for (row, pixels) in area.rows().enumerate() {
        let plain: Vec<&[u8; 3]> = pixels.iter().enumerate().filter(|(column, _)| !lit(&near, row, *column)).map(|(_, pixel)| pixel).collect();
        let of = |value: fn(&[u8; 3]) -> u8| median(&plain.iter().map(|pixel| f64::from(value(pixel))).collect::<Vec<_>>());
        let (Some(blue), Some(green), Some(red)) = (of(|[blue, ..]| *blue), of(|[_, green, _]| *green), of(|[.., red]| *red)) else { return Ok(None) };
        middle.push([blue, green, red]);
    }
    let pairs = || middle.iter().flatten().zip(behind.rows.iter().flatten());
    let darker = median(&pairs().map(|(seen, its)| seen / its).collect::<Vec<_>>()).ok_or(Fault("a text without rows"))?;
    if !(0.8 < darker && darker < 1.1) || pairs().any(|(seen, its)| (seen - darker * its).abs() > 3.0) {
        return Ok(None);
    }
    for (row, (pixels, its)) in area.rows().zip(&middle).enumerate() {
        for (column, pixel) in pixels.iter().enumerate().filter(|(column, _)| !lit(&near, row, *column)) {
            // A browser may give the first column part of the colour of the dark column beside the bar, though never its brightness. Text starts at
            // column 4, so nothing that covers this column alone hides a letter.
            let off = if browser && column == 0 {
                (bright(pixel) - brightness_between(*its)).abs()
            } else {
                pixel.iter().zip(its).map(|(value, its)| (f64::from(*value) - its).abs()).fold(0.0, f64::max)
            };
            if off > STEADY {
                return Ok(None);
            }
        }
    }
    if browser && behind.name {
        let (edge, tint) = off_the_bar(area, behind, &ink, &near)?;
        if edge > NEAR_EDGE || tint > NEAR_TINT {
            return Ok(None);
        }
    }
    Ok(Some(ink))
}

// The readers.

/// How many answers for a job or a name are remembered. Both look the same in nearly every picture.
const KEPT: usize = 4;

const fn area(x: i64, y: i64, width: i64, height: i64) -> AreaSpec {
    AreaSpec { x, y, width, height, cut: false }
}

/// The digits at the start of a text, and what follows them.
fn number(text: &str) -> Option<(&str, &str)> {
    let end = text.find(|c: char| !c.is_ascii_digit()).unwrap_or(text.len());
    (end > 0).then(|| text.split_at(end))
}

/// "[1234/5678]" as two numbers.
fn two_numbers(text: &str) -> Option<[i64; 2]> {
    let (value, rest) = number(text.strip_prefix('[')?)?;
    let (most, rest) = number(rest.strip_prefix('/')?)?;
    (rest == "]").then_some([value.parse().ok()?, most.parse().ok()?])
}

/// "1,234,567[12.34%]" as the number and the percentage.
fn number_and_percentage(text: &str) -> Option<(i64, f64)> {
    let (exp, rest) = text.split_once('[')?;
    let percent = rest.strip_suffix("%]")?;
    let (whole, hundredths) = percent.split_once('.')?;
    let all_digits = |text: &str| text.bytes().all(|byte| byte.is_ascii_digit());
    if !(1..=2).contains(&whole.len()) || hundredths.len() != 2 || !all_digits(whole) || !all_digits(hundredths) {
        return None;
    }
    let mut groups = exp.split(',');
    let first = groups.next().filter(|first| (1..=3).contains(&first.len()) && all_digits(first))?;
    let mut digits = first.to_owned();
    for group in groups {
        if group.len() != 3 || !all_digits(group) {
            return None;
        }
        digits.push_str(group);
    }
    Some((digits.parse().ok()?, percent.parse().ok()?))
}

/// HP or MP: a bracket keeps one empty column on its left, so the text's space begins one column before the area.
pub(crate) struct OfMost {
    name: &'static str,
    area: AreaSpec,
    produces: &'static [&'static str],
}

pub(crate) static HP_TEXT: OfMost = OfMost { name: "hp_text", area: area(224, -7, 90, 12), produces: &["hp", "hp_max"] };
pub(crate) static MP_TEXT: OfMost = OfMost { name: "mp_text", area: area(335, -7, 90, 12), produces: &["mp", "mp_max"] };

impl Reader for OfMost {
    fn name(&self) -> &'static str {
        self.name
    }

    fn area(&self) -> AreaSpec {
        self.area
    }

    fn produces(&self) -> &'static [&'static str] {
        self.produces
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let text = NUMBERS.of(context.letters).read(number_ink(area).view(), Some(-1));
        let found = text.as_deref().and_then(two_numbers);
        Ok(found.map_or_else(|| vec![Reading::none("unreadable"); 2], |values| values.map(|value| Reading::of(Value::Whole(value))).to_vec()))
    }
}

const EXP_AREA: AreaSpec = area(451, -7, 106, 12);
const LEVEL_AREA: AreaSpec = area(LEVEL.0, LEVEL.1, 34, 13);

pub(crate) struct Exp;

impl Reader for Exp {
    fn name(&self) -> &'static str {
        "exp_text"
    }

    fn area(&self) -> AreaSpec {
        EXP_AREA
    }

    fn produces(&self) -> &'static [&'static str] {
        &["exp", "exp_percent", "exp_format"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let text = NUMBERS.of(context.letters).read(number_ink(area).view(), Some(3));
        let Some((exp, percent)) = text.as_deref().and_then(number_and_percentage) else { return Ok(vec![Reading::none("unreadable"); 3]) };
        Ok([Value::Whole(exp), Value::Fraction(percent), Value::Text("number_and_percent".to_owned())].map(Reading::of).to_vec())
    }
}

pub(crate) struct Level;

/// The white ink of each of the level's two orange tiles, or None unless there are exactly two whole ones, as at levels 10 to 99. Follows
/// `level_tiles`.
fn level_tiles(area: View) -> Option<[Mask; 2]> {
    if columns(marked(area, |pixel| bright(pixel) > TILE).view()) != [0..11, 12..23] {
        return None;
    }
    let white = marked(area, |pixel| lowest(pixel) > WHITE || bright(pixel) > DIGIT);
    Some([0, 12].map(|left| white.view().cut(Area { top: 0, left, height: area.height(), width: 11 }).copied()))
}

impl Reader for Level {
    fn name(&self) -> &'static str {
        "level_badge"
    }

    fn area(&self) -> AreaSpec {
        LEVEL_AREA
    }

    fn produces(&self) -> &'static [&'static str] {
        &["level"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let digit = |tile: &Mask| LEVELS.of(context.letters).iter().find(|(_, ink)| ink == tile).map(|(digit, _)| digit.as_str());
        let level = level_tiles(area).and_then(|[tens, ones]| format!("{}{}", digit(&tens)?, digit(&ones)?).parse().ok());
        Ok(vec![level.map_or_else(|| Reading::none("unreadable"), |level| Reading::of(Value::Whole(level)))])
    }
}

pub(crate) struct Job;

impl Reader for Job {
    fn name(&self) -> &'static str {
        "job_text"
    }

    fn area(&self) -> AreaSpec {
        area(67, -6, 128, 11)
    }

    fn produces(&self) -> &'static [&'static str] {
        &["job"]
    }

    /// Follows `_job`: the one job whose drawing is exactly the ink.
    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let work = || {
            let Some(ink) = text_ink(area, &JOB, context.browser)? else { return Ok(Reading::none("covered")) };
            let letters = NAMES.of(context.letters);
            // A job that the letters cannot draw is not among those that can be read.
            let is = |job: &&str| letters.can_draw(job) && letters.draw(job, Some(ink.width()), Some(4)).is_ok_and(|drawn| drawn == ink);
            let found: Vec<&str> = JOBS.into_iter().filter(is).collect();
            Ok(if let [job] = found.as_slice() { Reading::of(Value::Text((*job).to_owned())) } else { Reading::none("unreadable") })
        };
        Ok(vec![kept::answer(context, "job", KEPT, |key| _ = key.pixels(area), work)?])
    }
}

/// The character's name. A capital I and a small l have the same pixels, so a name with either is `ambiguous`; `folded` is the same name with every
/// capital I written as a small l, which can always be told, and tells characters apart. Python has two readers, `Name` and `FoldedName`.
struct Name {
    name: &'static str,
    produces: &'static [&'static str],
    folded: bool,
}

static NAME_TEXT: Name = Name { name: "name_text", produces: &["character_name"], folded: false };
static NAME_FOLDED_TEXT: Name = Name { name: "name_folded_text", produces: &["character_name_folded"], folded: true };

impl Reader for Name {
    fn name(&self) -> &'static str {
        self.name
    }

    fn area(&self) -> AreaSpec {
        area(67, 8, 128, 11)
    }

    fn produces(&self) -> &'static [&'static str] {
        self.produces
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let work = || {
            let Some(ink) = text_ink(area, &CHARACTER, context.browser)? else { return Ok(Reading::none("covered")) };
            let letters = if self.folded { &NAMES_FOLDED } else { &NAMES }.of(context.letters);
            Ok(match letters.texts(ink.view(), Some(4), Some(2))?.as_slice() {
                [] => Reading::none("unreadable"),
                [name] => Reading::of(Value::Text(name.clone())),
                _ => Reading::none("ambiguous"),
            })
        };
        Ok(vec![kept::answer(context, "name", KEPT, |key| _ = key.pixels(area).number(usize::from(self.folded)), work)?])
    }
}

static READERS: [&dyn Reader; 7] = [&Level, &Exp, &HP_TEXT, &MP_TEXT, &NAME_TEXT, &NAME_FOLDED_TEXT, &Job];

pub struct StatusBar;

impl Panel for StatusBar {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        locate(Source::Whole(context.whole))
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &READERS
    }

    fn checks(&self) -> &'static [&'static dyn GroupCheck] {
        &[&LevelAndExp, &AtMost(&["hp", "hp_max"]), &AtMost(&["mp", "mp_max"])]
    }

    fn reasons(&self) -> Reasons {
        Reasons { parts: &[("bar", &[ANOTHER_SCALE])], facts: &[] }
    }

    /// The changes of `character_name` are the events.
    fn values(&self) -> &'static [ValueDefinition] {
        const FOLDED: ValueDefinition = ValueDefinition { identity: true, announced: false, ..ValueDefinition::new("character_name_folded") };
        &[FOLDED]
    }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "status_bar:LABELS" => [("lv", &LV), ("hp", &HP), ("mp", &MP), ("exp", &EXP)].map(|(name, one)| crate::constants::label(name, one.x, one.y, &one.picture)),
    "status_bar:MATCH" => MATCH,
    "status_bar:NEAR" => NEAR,
    "status_bar:INK" => INK,
    "status_bar:TILE" => TILE,
    "status_bar:WHITE" => WHITE,
    "status_bar:DIGIT" => DIGIT,
    "status_bar:STEADY" => STEADY,
    "status_bar:JOBS" => JOBS,
    "status_bar:GAME_SIZES" => GAME_SIZES,
    "status_bar:OTHER_SCALE" => OTHER_SCALE,
    "status_bar:TITLE_BAR" => TITLE_BAR,
    "status_bar:FRAME" => FRAME,
    "status_bar:BEHIND" => (("job", JOB.rows), ("name", CHARACTER.rows)),
    "status_bar:EDGE" => EDGE,
    "status_bar:NEAR_EDGE" => NEAR_EDGE,
    "status_bar:NEAR_TINT" => NEAR_TINT,
    "status_bar:KEPT" => KEPT,
}
