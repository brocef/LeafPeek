//! The description of the item under the mouse, and of the worn item beside it. Follows `leafpeek/builtin/descriptions.py`; how its numbers were
//! measured stands there.
//!
//! The background is dark but see-through, so only pixels that have exactly a text's colour count. Names and values are smoothed: of those letters
//! only the fully covered pixels are compared. An equipment description whose dot the pointer covers (near the screen's bottom edge the game moves the
//! box up, under the pointer) is found by its white line, its jobs row and its first stat's mark; nothing is read from it then.
//!
//! A browser's pictures have no exact colours. At double size the same rules read a copy of the box in exact colours (`browser::in_exact_colours`), and
//! the dot and the line are looked for in near ones.
//!
//! - `name`: the line with the name, its gender and its (+N).
//! - `stats`: the parts that only equipment has.
//! - `boxes`: where descriptions are, in the game's own pictures.
//! - `browser`: the same in a browser's pictures, and the copy in exact colours.
//! - `edge`: how far a box reaches, and where the pointer's hand lies over it.
//! - `learning`: lines of letters with what they can say, from which new letters are learned.

mod boxes;
mod browser;
mod edge;
mod learning;
mod name;
mod stats;

use picture::{Area, FontFile, Glyph, Mask, PerSet, View, colours};
use picture::{Font, any};
use types::{Description, EquipmentNumbers, Fact, Place, Reading, Unread, Value};

use crate::kept;
use crate::names::{self, with_curly};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, Reasons, ValueDefinition};
use crate::tables::items::{self, Category};
use boxes::few_dots;
use name::Name;
use stats::Lines;

pub use boxes::{dots, has_its_dot};
pub use browser::{NEAR_TINT, near_line_boxes};
pub(crate) use edge::{HAND_OFF, TIPS, WIDEST};
pub use edge::{box_begins, has_makers_line, hovered_points, tinted};
pub use learning::{LabelledLine, ROW_DEPENDS_ON_OWNER, ValueBox, ValueLine, candidates, item_ids, name_line, shown_forms, value_boxes, value_labels, value_lines, why_no_line};

/// Steps from inside, for the comparison with Python only.
pub mod proof {
    use picture::{Pixels, View};

    use crate::panels::{Context, Fault};

    /// `area` begins at the name's top and the box's left edge.
    pub fn goes_on(area: View, end: usize, box_end: Option<usize>, browser: bool) -> bool {
        super::name::goes_on(area, end, box_end, browser)
    }

    /// The number of one requirement, of which `row` is the place.
    pub fn requirement(row: View, context: &Context) -> Option<i64> {
        super::stats::requirement(row, context)
    }

    /// The base and the change of the stat line that is the whole of this area.
    pub fn base_and_change(area: View, context: &Context) -> Result<Option<(i64, i64)>, Fault> {
        super::stats::parts(area, context)?.map_or(Ok(None), |parts| super::stats::base_and_change(&parts, context))
    }

    pub fn in_exact_colours(sent: View, off: usize) -> Pixels {
        super::browser::in_exact_colours(sent, off)
    }

    pub fn white_line_boxes(pixels: View, browser: bool) -> Option<Vec<(usize, usize)>> {
        if browser { super::browser::near_line_boxes(pixels) } else { super::boxes::white_line_boxes(pixels) }
    }

    /// `after`: the first column right of what was read, where the picture begins at the name's top.
    pub fn box_touches_edge(picture: View, (x, y): (usize, usize), after: Option<usize>, known: bool, browser: bool) -> bool {
        super::edge::box_touches_edge(picture, x, y, after, known, browser)
    }
}

pub const NAME: &str = "descriptions";

// Colours as blue, green, red.
const DOT: [u8; 3] = [255, 204, 85];
const WHITE: [u8; 3] = [255; 3];
const ORANGE: [u8; 3] = [0, 170, 255];
const CREAM: [u8; 3] = [206, 239, 255];
/// What was added to a stat, or taken from it.
const MORE: [u8; 3] = [255, 173, 175];
const LESS: [u8; 3] = [102, 0, 255];
/// A requirement that is met, one that is not needed, and one that is not met.
const MET: [u8; 3] = WHITE;
const NOT_NEEDED: [u8; 3] = [119; 3];
const NOT_MET: [u8; 3] = [0, 0, 255];
/// The jobs that can wear it, and the others. `CAN` is also the mark before each stat.
const CAN: [u8; 3] = [0, 102, 255];
const CANNOT: [u8; 3] = [85, 102, 119];

// Everything is relative to the left end of the white line and the top of the name.
/// The dot's first column and row.
pub(crate) const DOT_AT: (usize, usize) = (3, 2);
/// Which pixels of its 5 x 5 the dot fills: a square that stands on a corner.
const DOT_SIDE: usize = 5;
/// The column where the name begins, the width of a description of equipment, and the empty columns that end a name.
const NAME_X: usize = 9;
const WIDTH: usize = 224;
const GAP: usize = 12;
/// The rows of the bold name letters, for every computer.
const NAME_HEIGHT: usize = 13;
/// The first column in which a box's border can stand: that of a box of equipment, the narrowest. The border is a column that shows what is behind the
/// box, between two of the box's colour, and a name can end right against it.
const BORDER_FROM: usize = 228;
/// How far apart two descriptions are, and how much lower a name is below a line with the maker's or owner's name.
const BESIDE: usize = 238;
pub(crate) const OWNER: usize = 24;
/// The rows of a box above its name, without the owner's line.
pub(crate) const ABOVE_NAME: usize = 13;
/// The rows in which the white line can be, below "Untradable" and the like.
pub const LINE: std::ops::Range<usize> = 112..190;
/// The first requirement's row above the line, how far apart they are, how high each is, and the columns of the numbers.
const REQUIREMENTS: [&str; 6] = ["level", "str", "dex", "int", "luk", "fame"];
const REQUIREMENTS_ABOVE: usize = 96;
const REQUIREMENT_PITCH: usize = 12;
const REQUIREMENT_HEIGHT: usize = 7;
const NUMBER: std::ops::Range<usize> = 142..165;
const JOBS: [(&str, std::ops::Range<usize>); 5] = [("beginner", 8..46), ("warrior", 57..96), ("magician", 102..145), ("bowman", 149..190), ("thief", 195..222)];
/// The jobs row: its first row above the line, and its height.
const JOBS_ABOVE: usize = 16;
const JOBS_HEIGHT: usize = 7;
/// The first stat below the line, how far apart they are, and how high each is.
const STATS: usize = 11;
const PITCH: usize = 16;
const HEIGHT: usize = 11;
/// The mark before each stat: its row below the stat's top, and its columns.
const MARK_ROW: usize = 4;
const MARK: std::ops::Range<usize> = 4..7;
/// The column where a stat's text begins.
const TEXT: usize = 8;
/// Places that look like a box's line and mark, at most, whose jobs rows are looked at; with more, the search gives up.
const MOST_PLACES: usize = 64;
/// A picture with more boxes or dots than this is not one the game drew (it draws two at most); the search gives up.
const MOST_BOXES: usize = 8;
/// What is told where a search gave up.
const GAVE_UP: Unread = Unread { part: "box", code: "gave_up", facts: Vec::new(), place: None };

/// More ways than this to read one text are not looked for.
const MOST_TEXTS: usize = 40;

/// The bold letters with a space: the letters' own, when they have one (the name letters of Windows do), else the Mac's. A space that does not move
/// the pen would let the reading go round for ever. Follows `_bold`.
fn bold(file: FontFile, space: i32, letters: picture::LetterSet) -> Font {
    let mut font = Font::load(file, letters);
    if font.glyph(" ").is_none_or(|glyph| glyph.after < 1) {
        let height = font.letters().find(|(letter, _)| *letter != " ").map_or(0, |(_, glyph)| glyph.ink.height());
        font.insert(" ".to_owned(), Glyph { ink: Mask::by_rows(height, 0, |_, _| ()), before: 0, after: space });
    }
    font
}

static BOLD12: PerSet<Font> = PerSet::new(|letters| bold(FontFile::Bold12, 3, letters));
static BOLD14: PerSet<Font> = PerSet::new(|letters| bold(FontFile::Bold14, 4, letters));
/// The name's letters with a curly apostrophe in the straight one's place.
static CURLY14: PerSet<Font> = PerSet::new(|letters| with_curly(BOLD14.of(letters)));
static CHANGES: PerSet<Font> = PerSet::new(|letters| Font::load(FontFile::Changes, letters));

/// The kinds of letters in a description.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Letters {
    /// Arial at 12 pixels: labels, and a stat's base.
    Plain,
    /// The small digits of what was added to a stat.
    Changes,
    /// The stats' values.
    Bold12,
    /// The name.
    Bold14,
}

/// Every text with this ink, in these letters. Descriptions stay for many pictures, so the last texts are remembered. Follows `_all` and `_texts`.
fn texts(which: Letters, ink: View<1>, context: &Context) -> Result<Vec<String>, Fault> {
    let Some(&first) = filled(ink).first() else { return Ok(Vec::new()) };
    let ink = right_of(ink, first);
    let work = || {
        let font = match which {
            Letters::Plain => &names::FONT,
            Letters::Changes => &CHANGES,
            Letters::Bold12 => &BOLD12,
            Letters::Bold14 => &BOLD14,
        };
        let found = font.of(context.letters).texts(ink, None, Some(MOST_TEXTS))?;
        // A name's apostrophe can be a curly one.
        Ok(if found.is_empty() && which == Letters::Bold14 { CURLY14.of(context.letters).texts(ink, None, Some(MOST_TEXTS))? } else { found })
    };
    kept::answer(context, "description texts", 256, |key| _ = key.number(which as usize).pixels(ink), work)
}

/// The text of plain letters, or "" when it does not read. Follows `_plain`.
fn plain(ink: View<1>, context: &Context) -> Result<String, Fault> {
    Ok(match texts(Letters::Plain, ink, context)?.as_slice() {
        [text] => names::with_capital_i(text).unwrap_or_default(),
        _ => String::new(),
    })
}

/// Where the area has exactly one of these colours. Follows `_is`.
fn is(area: View, its: &[[u8; 3]]) -> Mask {
    colours::near(area, its, 0)
}

/// Whether the area has exactly one of these colours anywhere.
fn has(area: View, its: &[[u8; 3]]) -> bool {
    area.rows().flatten().any(|pixel| its.contains(pixel))
}

/// The columns that hold ink.
fn filled(ink: View<1>) -> Vec<usize> {
    let mut lit = vec![false; ink.width()];
    for row in ink.rows() {
        lit.iter_mut().zip(row).for_each(|(lit, [pixel])| *lit |= *pixel != 0);
    }
    lit.into_iter().enumerate().filter_map(|(column, lit)| lit.then_some(column)).collect()
}

/// The part of an area from this column on.
fn right_of<const N: usize>(area: View<'_, N>, left: usize) -> View<'_, N> {
    area.cut(Area { top: 0, left, height: area.height(), width: area.width() })
}

/// The part of an area in these columns.
fn across<const N: usize>(area: View<'_, N>, columns: std::ops::Range<usize>) -> View<'_, N> {
    area.cut(Area { top: 0, left: columns.start, height: area.height(), width: columns.len() })
}

/// The part of an area in these rows.
fn down<const N: usize>(area: View<'_, N>, rows: std::ops::Range<usize>) -> View<'_, N> {
    area.cut(Area { top: rows.start, left: 0, height: rows.len(), width: area.width() })
}

/// The part of an area from this row and column on.
fn from_corner(area: View<'_>, top: usize, left: usize) -> View<'_> {
    area.cut(Area { top, left, height: area.height(), width: area.width() })
}

/// Whether a pixel of the 5 x 5 square belongs to the dot (`DOT_SHAPE`).
fn in_dot(row: usize, column: usize) -> bool {
    row.abs_diff(DOT_SIDE / 2) + column.abs_diff(DOT_SIDE / 2) <= DOT_SIDE / 2
}

/// The reading of a picture with a box at (x, line), the beginning of its white line, whose dot is not seen: nothing is read. `number`: 1 for the hovered
/// item's, 2 for the worn one's beside it. A fault in finding out why does not change that. Follows `_without_dot`.
fn without_dot(x: i64, line: usize, number: i64, context: &Context) -> NotFound {
    let hidden = usize::try_from(x).is_ok_and(|x| edge::hand_hides_the_dot(x, line, context).unwrap_or(false));
    let code = if hidden { "covered" } else { "no_dot" };
    let place = (x, line as i64 - LINE.start as i64, WIDTH as i64, LINE.start as i64 + 1);
    NotFound { reason: code, unread: vec![Unread { part: "box", code, facts: vec![("box", Fact::Whole(number))], place: Some(place) }] }
}

/// The corner of the hovered item's description, which is the one farthest left. The panel's place is another one where a worn item's description beside it begins
/// higher, since that is the smallest column and the smallest row of all.
pub(crate) fn hovered_corner(context: &Context) -> Option<PanelPlace> {
    let found = few_dots(context.whole, context.browser)?;
    found.iter().min().map(|(x, y)| PanelPlace { x: *x as i64 - DOT_AT.0 as i64, y: *y as i64 - DOT_AT.1 as i64 })
}

/// The descriptions, by the item under the mouse. Follows `DescriptionPanel`.
pub struct DescriptionPanel;

impl Panel for DescriptionPanel {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let pixels = context.whole;
        let lines = || if context.browser { near_line_boxes(pixels) } else { boxes::white_line_boxes(pixels) };
        let Some((found, boxes)) = few_dots(pixels, context.browser).and_then(|found| Some((found, lines()?))) else {
            return Err(NotFound { reason: "gave_up", unread: vec![GAVE_UP] });
        };
        // The hovered item's first, which is what a player asks about.
        let beside = |x: usize| boxes.iter().any(|(other, _)| other + BESIDE == x) || found.iter().any(|(other, _)| other + BESIDE == x + DOT_AT.0);
        let hidden = boxes.iter().filter(|(x, line)| !has_its_dot(*x, *line, &found)).map(|&(x, line)| (if beside(x) { 2 } else { 1 }, x, line)).min();
        if let Some((number, x, line)) = hidden {
            return Err(without_dot(x as i64, line, number, context));
        }
        let (Some(x), Some(y)) = (found.iter().map(|(x, _)| *x).min(), found.iter().map(|(_, y)| *y).min()) else { return Err(NotFound::because("not_open")) };
        let (x, y) = (x as i64 - DOT_AT.0 as i64, y as i64 - DOT_AT.1 as i64);
        match edge::line_left(pixels, x - BESIDE as i64, y, context.browser) {
            Some(line) => Err(without_dot(x - BESIDE as i64, line, 1, context)),
            None => Ok(PanelPlace { x, y }),
        }
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&DescriptionReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet("descriptions"), ValueDefinition::quiet("equipment_numbers")] }
    }

    /// What each word means is told beside `REASONS` in `leafpeek/builtin/descriptions.py`, and in `leafpeek/reasons.yaml`.
    fn reasons(&self) -> Reasons {
        Reasons {
            parts: &[
                ("box", &["covered", "no_dot", "gave_up", "normal_size"]),
                ("name", &["covered", "no_ink", "letters_unread", "several_texts", "no_such_item", "wrong_colour", "end_hidden"]),
                ("stat", &["label_unread", "no_value", "value_unread", "change_unread", "sum_differs", "word_unread"]),
                ("stats", &["no_type", "no_last_line"]),
                ("requirement", &["unread"]),
                ("jobs", &["unread"]),
            ],
            facts: &[("box", None), ("line", None), ("lines", None), ("read", None), ("stat", Some(&stats::LABELS)), ("need", Some(&REQUIREMENTS))],
        }
    }
}

/// `descriptions` gives every description whole or not at all, apart from the stats of equipment. `equipment_numbers` gives beside it the stats and
/// slots of equipment whose name or words do not read. It has a value wherever a description is found, so that this reader's area counts as read exactly
/// when `descriptions` has a value. Follows `DescriptionReader`.
pub struct DescriptionReader;

/// One description: its dot's column and row in the reader's area, and what was read.
struct Read {
    x: usize,
    y: usize,
    name: Option<Name>,
    lines: Option<Lines>,
    /// Why the name did not read, for each colour with ink: how wide that is, and the code.
    why: Vec<(usize, &'static str)>,
}

impl Read {
    /// The left and top of its box, as the readings count it.
    fn corner(&self) -> (i64, i64) {
        (self.x as i64 - DOT_AT.0 as i64, self.y as i64 - DOT_AT.1 as i64)
    }
}

impl Reader for DescriptionReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: 480, height: 380, cut: true }
    }

    fn produces(&self) -> &'static [&'static str] {
        &["descriptions", "equipment_numbers"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        // In how many directions a browser's picture begins off its blocks of colour.
        let off = match (context.browser, context.start) {
            (true, None) => {
                // The interface at its normal size, where nothing was measured.
                let unread = Unread { part: "box", code: "normal_size", facts: vec![], place: None };
                return Ok(vec![Reading::none("unreadable").with_unread(vec![unread]); 2]);
            }
            (true, Some((down, across))) => Some(down + across),
            (false, _) => None,
        };
        // `locate` has given up already where the whole picture has too many; a part of it can only have more where its edge cuts something.
        let Some(found) = few_dots(area, context.browser) else { return Ok(vec![Reading::none("unreadable").with_unread(vec![GAVE_UP]); 2]) };
        let (mut boxes, mut unread) = (Vec::new(), Vec::new());
        for (n, (x, y)) in found.into_iter().enumerate() {
            let sent = from_corner(area, y.saturating_sub(DOT_AT.1), x.saturating_sub(DOT_AT.0));
            let exact = off.map(|off| browser::in_exact_colours(sent, off));
            let one = exact.as_ref().map_or(sent, |exact| exact.view());
            let (lines, told) = stats::equipment_lines(one, context)?;
            let mut why = Vec::new();
            let name = name::name(one, sent, lines.as_ref().map(|_| edge::NARROWEST), Some(&mut why), context)?;
            let read = Read { x, y, name, lines, why };
            unread.extend(told.into_iter().map(|part| of_the_box(part, n, &read)));
            boxes.push(read);
        }
        // The picture from this area's corner to its own right and lower end, so that the area's end is not taken for the picture's.
        let picture = from_corner(context.whole, area.area().top, area.area().left);
        let mut every: Vec<EquipmentNumbers> = boxes.iter().map(|read| numbers(picture, read, context.browser)).collect();
        if let (Some(first), Some(its)) = (boxes.first(), every.first()) {
            // Told of the hovered item's description alone, the first.
            let others: Vec<(usize, bool)> = boxes.iter().zip(&every).skip(1).map(|(read, one)| (read.x, one.at_edge)).collect();
            let at_edge = its.at_edge || edge::worn_box_at_edge(area, first.x, first.y, &others, context.browser);
            let mouse = edge::mouse(area, its.place, at_edge, context)?;
            if let Some(its) = every.first_mut() {
                (its.at_edge, its.mouse) = (at_edge, mouse);
            }
        }
        for (n, (read, its)) in boxes.iter().zip(&every).enumerate().filter(|(_, (read, _))| read.name.is_none()) {
            unread.push(of_the_box(unread_name(area, read, its.at_edge, context), n, read));
        }
        let descriptions = if boxes.iter().any(|read| read.name.is_none()) {
            Reading::none("unreadable")
        } else {
            Reading::of(Value::Descriptions(boxes.iter().zip(&every).filter_map(|(read, its)| description(read, its.at_edge)).collect()))
        };
        Ok(vec![descriptions, Reading::of(Value::EquipmentNumbers(every)).with_unread(unread)])
    }
}

/// An unread part of the box with this place in the list, its place counted from the reader's area and not from the box. Follows `_of_the_box`.
fn of_the_box(part: Unread, number: usize, read: &Read) -> Unread {
    let (left, top) = read.corner();
    let facts = std::iter::once(("box", Fact::Whole(number as i64 + 1))).chain(part.facts).collect();
    Unread { facts, place: part.place.map(|(x, y, width, height)| (left + x, top + y, width, height)), ..part }
}

/// The item that a name can be: equipment when its stats, a gender or an improvement show, and otherwise of any category, since the stats of equipment
/// can be unreadable.
fn item_of(name: &Name, equipment: bool) -> Option<&'static items::Item> {
    items::named(&name.text, (equipment || name.improved != 0 || name.gender.is_some()).then_some(Category::Equip))
}

/// The numbers of one description. `picture` begins at the reader's area's corner. Follows `_numbers`.
fn numbers(picture: View, read: &Read, browser: bool) -> EquipmentNumbers {
    let kit = read.lines.as_ref();
    let width = if kit.is_some() { WIDTH } else { read.name.as_ref().map_or(0, |name| name.end) };
    let (left, top) = read.corner();
    let after = read.x.saturating_sub(DOT_AT.0) + width;
    let at_edge = width == 0 || edge::box_touches_edge(picture, read.x, read.y, Some(after), kit.is_some(), browser);
    // The table's spelling, as in `Description`.
    let shown = |name: &Name| item_of(name, kit.is_some()).map_or_else(|| name.text.clone(), |item| item.name.to_owned());
    EquipmentNumbers {
        stats: kit.map(|lines| lines.stats.clone()),
        enhancements: kit.map(|lines| lines.enhancements),
        kind: kit.and_then(|lines| lines.kind.map(str::to_owned)),
        name: read.name.as_ref().map(shown),
        improved: read.name.as_ref().map(|name| name.improved),
        gender: read.name.as_ref().and_then(|name| name.gender).map(Into::into),
        place: (left, top, width as i64, kit.map_or(NOT_EQUIPMENT_HEIGHT, |lines| lines.end as i64)),
        at_edge,
        mouse: None,
    }
}

/// The height that the place of a description has whose stats are not read: that of the name.
const NOT_EQUIPMENT_HEIGHT: i64 = 14;

/// None when the name does not read. Follows `_description`.
fn description(read: &Read, at_edge: bool) -> Option<Description> {
    let name = read.name.as_ref()?;
    let whole = read.lines.as_ref().and_then(Lines::whole);
    let item = item_of(name, whole.is_some());
    // A gender picks one version when a male and a female one share the name.
    let id = item.and_then(|item| name.gender.map_or_else(|| item.id(), |gender| item.of_gender(gender)));
    let (left, top) = read.corner();
    let (width, height) = if whole.is_some() { (WIDTH, read.lines.as_ref().map_or(0, |lines| lines.end as i64)) } else { (name.end, NOT_EQUIPMENT_HEIGHT) };
    Some(Description {
        name: item.map_or_else(|| name.text.clone(), |item| item.name.to_owned()), // the table's spelling, which can have a curly apostrophe
        improved: name.improved,
        gender: name.gender.map(Into::into),
        id: id.map(i64::from),
        equipment: whole,
        place: Some((left, top, width as i64, height)),
        at_edge,
    })
}

/// Why the name of a box does not read. Of its two colours the one with more ink counts: the hand has a little white too. Only an edge moves a box under
/// the hand, so elsewhere it is not looked for. A fault there does not lose what was read. Follows `_unread_name`.
fn unread_name(area: View, read: &Read, at_edge: bool, context: &Context) -> Unread {
    let (width, code) = read.why.iter().copied().max().unwrap_or((WIDTH - NAME_X, "no_ink"));
    let covered = at_edge && edge::hand_on_name(area, read.x, read.y, width, context).unwrap_or(false);
    let place: Place = (NAME_X as i64, 0, width as i64, NAME_HEIGHT as i64);
    Unread { part: "name", code: if covered { "covered" } else { code }, facts: vec![], place: Some(place) }
}

/// Whether a mask has any ink.
fn lit(ink: &Mask) -> bool {
    any(ink.view())
}

crate::constants::constants! {
    "descriptions:DOT" => DOT,
    "descriptions:WHITE" => WHITE,
    "descriptions:ORANGE" => ORANGE,
    "descriptions:CREAM" => CREAM,
    "descriptions:MORE" => MORE,
    "descriptions:LESS" => LESS,
    "descriptions:MET" => MET,
    "descriptions:NOT_NEEDED" => NOT_NEEDED,
    "descriptions:NOT_MET" => NOT_MET,
    "descriptions:CAN" => CAN,
    "descriptions:CANNOT" => CANNOT,
    "descriptions:DOT_AT" => DOT_AT,
    "descriptions:WIDTH" => WIDTH,
    "descriptions:GAP" => GAP,
    "descriptions:NAME_HEIGHT" => NAME_HEIGHT,
    "descriptions:BORDER_FROM" => BORDER_FROM,
    "descriptions:BESIDE" => BESIDE,
    "descriptions:OWNER" => OWNER,
    "descriptions:ABOVE_NAME" => ABOVE_NAME,
    "descriptions:LINE" => LINE,
    "descriptions:REQUIREMENTS" => REQUIREMENTS,
    "descriptions:NUMBER" => NUMBER,
    "descriptions:JOBS" => JOBS,
    "descriptions:STATS" => STATS,
    "descriptions:PITCH" => PITCH,
    "descriptions:HEIGHT" => HEIGHT,
    "descriptions:MOST_PLACES" => MOST_PLACES,
    "descriptions:MOST_BOXES" => MOST_BOXES,
    "descriptions:NAME" => NAME_X,
    "descriptions:ROW" => (-(REQUIREMENTS_ABOVE as i64), REQUIREMENT_PITCH),
    "descriptions:JOB_ROWS" => (-(JOBS_ABOVE as i64), JOBS_HEIGHT as i64 - JOBS_ABOVE as i64),
    "descriptions:MARK" => (MARK_ROW, MARK),
}

/// The numbers of all files here, for the comparison with Python only.
pub(crate) fn every_constant() -> Vec<crate::constants::Constant> {
    [constants(), browser::constants(), edge::constants(), learning::constants(), name::constants(), stats::constants()].concat()
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use picture::{LetterSet, Pixels};

    use super::*;

    /// What is found in a grey picture with so many dots side by side, each with a box's left margin below it, or with an even area of their colour, and
    /// what the reader says of the whole of it.
    fn asked(dots: usize, even: std::ops::Range<usize>, browser: bool) -> (Result<PanelPlace, NotFound>, Vec<Reading>) {
        let picture = Pixels::by_rows(200, 300, |row, into| {
            for (column, pixel) in into.iter_mut().enumerate() {
                let (n, column_of_box) = (column / 30, column % 30);
                *pixel = match (n < dots, column_of_box.checked_sub(10)) {
                    (true, Some(right)) if (20..25).contains(&row) && right < DOT_SIDE && in_dot(row - 20, right) => DOT,
                    (true, None) if row >= 25 && column_of_box >= 7 => [100, 45, 45],
                    _ if even.contains(&row) && even.contains(&column) => DOT,
                    _ => [130; 3],
                };
            }
        });
        let (pointer, refused) = (Cell::new(None), Cell::new(None));
        let start = browser.then_some((0, 0));
        let context = Context { browser, letters: LetterSet::Crossover, whole: picture.view(), start, kept: None, pointer: &pointer, refused: &refused, shop: &Cell::default() };
        (DescriptionPanel.locate(&context), DescriptionReader.read(picture.view(), &context).unwrap_or_default())
    }

    /// Python fails there.
    #[test]
    fn an_empty_picture_shows_no_description() {
        for (height, width) in [(0, 0), (0, 300), (300, 0)] {
            for browser in [false, true] {
                let picture = Pixels::by_rows(height, width, |_, _| ());
                let (pointer, refused) = (Cell::new(None), Cell::new(None));
                let context = Context {
                    browser,
                    letters: LetterSet::Crossover,
                    whole: picture.view(),
                    start: None,
                    kept: None,
                    pointer: &pointer,
                    refused: &refused,
                    shop: &Cell::default(),
                };
                assert!(DescriptionPanel.locate(&context).is_err_and(|why| why.reason == "not_open"), "{height} x {width}, browser: {browser}");
            }
        }
    }

    #[test]
    fn a_picture_with_more_dots_than_the_game_draws_is_given_up() {
        let given_up = |(place, readings): (Result<PanelPlace, NotFound>, Vec<Reading>)| {
            let told = [vec![GAVE_UP], vec![GAVE_UP]];
            (place.is_err_and(|why| why.reason == "gave_up" && why.unread == [GAVE_UP]), readings.iter().map(|one| one.unread.clone()).eq(told))
        };
        for browser in [false, true] {
            let (place, readings) = asked(MOST_BOXES, 0..0, browser);
            assert_eq!(place.as_ref().ok().map(|place| (place.x, place.y)), Some((7, 18)), "browser: {browser}");
            assert_eq!(given_up((place, readings)), (false, false), "browser: {browser}");
            assert_eq!(given_up(asked(MOST_BOXES + 1, 0..0, browser)), (true, true), "browser: {browser}");
        }
        assert_eq!(given_up(asked(0, 20..180, false)), (true, true)); // 24,336 places of the dot
    }
}
