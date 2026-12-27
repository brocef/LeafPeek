//! What does not read, said by the Debugger: an outline at each part's place, a line beside it, and the same line in the panel with all that is known.
//! The parts come from `State::unread`, each picture's as they are. Follows `leafpeek/plugins/debugger/unread.py`.
//!
//! - **A line** says the part, the reason and how far the reading came in plain words, and behind them the reader's own words in brackets, by which the
//!   code is found. The words say what the reader saw where it gives that code, and no more.
//! - **Parts of one kind that fail for one reason are one line,** which names each of them. Every one keeps its outline.
//! - **On the game** the lines stand beside the open boxes, or beside the shop's window, and never over the item details or over a line that is there
//!   already (`free`). Nor do they lie over the other texts that the Debugger draws in that picture (`taken`), such as HP or a row's number. A line that
//!   cannot stand level with its part has a letter, which stands at the part's height too. At most `MOST_LABELS` lines are drawn for one reader, and the
//!   last one says how many more the panel has.
//! - **Without room** a line is shortened before it changes sides, and left out where even that does not fit. A row of a shop then has its number alone,
//!   another part its letter, and where these would lie over something too, the outline stands alone.
//! - **The panel** has every line. A card that is too short for them says itself how many more there are.
//! - **A reader of others** can say anything that it declares. What cannot be drawn is left out and counted, since the host refuses a drawing that is too
//!   large as a whole.

use std::cmp::Ordering;

use python::{count as letters_in, start};
use types::Json;
use types::protocol::{Fact, State, Unread};

use crate::geometry::{Edges, End, LINE, edges, free, higher, least, lower, most, rect, wide};
use crate::shapes::{Outline, Shape, Text};

/// Lines on the game for one reader.
const MOST_LABELS: usize = 6;
/// Of one line.
const MOST_OUTLINES: usize = 60;
/// Outlines of all lines.
pub const MOST_DRAWN: usize = 400;
/// Letters of all lines, on the game and in the panel; the host takes 20,000 in a whole drawing.
pub const MOST_LETTERS: usize = 9_000;
/// Different values of one fact in one line.
const MOST_NAMED: usize = 6;
/// Letters of a fact, of a line's words and of a line; the host takes 500 in one text.
const LONGEST_FACT: usize = 40;
const LONGEST_WORDS: usize = 360;
const LONGEST_LINE: usize = 480;
/// Letters: a line cut to fewer says nothing.
const SHORTEST: usize = 24;
/// Between a box and its lines, in pixels of the interface, and where a letter stands between them.
const GAP: f64 = 4.0;
const TAG: f64 = 14.0;
/// Of a box of item details: from its last line to its end, and from its name to there where the lines do not say it.
const FOOT: f64 = 6.0;
const TALLEST: f64 = 265.0;
/// How far such a box goes to the left of its white line, and to the right of its width.
const SIDE: f64 = 4.0;
const RIM: f64 = 3.0;
/// The host takes no shape farther from 0, nor a larger one. As `leafpeek.host.ui_parts.FARTHEST`.
const FARTHEST: f64 = 20_000.0;
// As in `leafpeek/builtin/descriptions.py`: the rows of a box above its name, how far apart its lines are, and how wide it is, equipment's and any other
const ABOVE_NAME: f64 = 13.0;
const PITCH: f64 = 16.0;
const WIDTH: f64 = 224.0;
const WIDEST: f64 = 282.0;

type Words = &'static [(&'static str, &'static str)];
// The words for each part and code of LeafPeek's own readers. One that is not here is said by its own words (`other`)
const BOX: Words = &[
    ("covered", "the pointer lies on the place of the name's dot: nothing reads"),
    ("no_dot", "no dot is found before the name: nothing reads"),
    ("gave_up", "too many places look like an item's details: none is read"),
    ("normal_size", "item details are not read in a browser's picture with the game's interface at its normal size"),
];
const NAME: Words = &[
    ("covered", "the pointer lies on its line"),
    ("no_ink", "nothing white or orange where it begins"),
    ("letters_unread", "the known letters do not fit all of it"),
    ("several_texts", "it reads in more than one way"),
    ("no_such_item", "it reads, but LeafPeek's list has no such item"),
    ("wrong_colour", "it reads, but is orange without a (+N), or white with one"),
    ("end_hidden", "it reads, but something right after it may hide another word"),
];
const STAT: Words = &[
    ("label_unread", "label not read"),
    ("no_value", "nothing white in it, so no value; label not tried"), // the reader looks for the value first
    ("value_unread", "label read, value not"),
    ("change_unread", "label and value read, what stands after them not"),
    ("sum_differs", "all read, but the value is not the sum of what is in brackets"),
    ("word_unread", "label read, no known word after it"),
];
const NEEDS: Words = &[("level", "level"), ("str", "STR"), ("dex", "DEX"), ("int", "INT"), ("luk", "LUK"), ("fame", "fame")];
const ROW: Words = &[("covered", "covered"), ("in_view", "in plain view, but not read"), ("perhaps_covered", "not read, perhaps covered")];
const SHORT_ROW: Words = &[("covered", "covered"), ("in_view", "not read"), ("perhaps_covered", "perhaps covered")];
const NO_OUTLINE: &str = "outside the picture as far as is known, or of size 0, so perhaps without an outline to see";
const CAME: Words = &[("read", "read"), ("not_read", "not read"), ("not_known", "fits no item, or several")];

fn word(words: Words, code: &str) -> Option<&'static str> {
    words.iter().find(|(name, _)| *name == code).map(|(_, words)| *words)
}

fn fact_word<'a>(one: &'a Unread, name: &str) -> Option<&'a str> {
    if let Some(Fact::Word(word)) = one.fact(name) { Some(word) } else { None }
}

pub fn fact_number(one: &Unread, name: &str) -> Option<i64> {
    if let Some(Fact::Whole(number)) = one.fact(name) { Some(*number) } else { None }
}

// --- what is said

/// Which description a part is of: 1 is the item under the mouse. Only LeafPeek's own reader means that by its fact `box`.
fn box_of(one: &Unread) -> Option<i64> {
    fact_number(one, "box").filter(|found| one.reader == "descriptions" && *found >= 1)
}

/// One line: the parts it is of, which are of one kind and fail for one reason.
#[derive(Debug, Clone)]
pub struct Said<'a> {
    pub parts: Vec<&'a Unread>,
    words: String,
    /// What only the panel says.
    more: String,
    /// The words where the line has to be cut.
    short: String,
    /// Those that are outlined.
    pub places: Vec<Edges>,
    reader: &'a str,
    code: String,
    of_box: Option<i64>,
}

/// The place, if the host takes an outline there.
pub fn drawable(place: Option<(f64, f64, f64, f64)>) -> Option<(f64, f64, f64, f64)> {
    let (far, large) = (-FARTHEST..=FARTHEST, 0.0..=FARTHEST);
    place.filter(|(x, y, width, height)| far.contains(x) && far.contains(y) && large.contains(width) && large.contains(height))
}

/// `a`, `a and b`, `a, b and c`.
pub fn listed<T: AsRef<str>>(words: &[T]) -> String {
    let join = |words: &[T]| words.iter().map(AsRef::as_ref).collect::<Vec<_>>().join(", ");
    match words {
        [first @ .., last] if !first.is_empty() => format!("{} and {}", join(first), last.as_ref()),
        few => join(few),
    }
}

fn cut(text: &str, longest: usize) -> String {
    if letters_in(text) <= longest { text.to_owned() } else { format!("{}…", start(text, longest.saturating_sub(1))) }
}

/// A fact that is a count or a number of a line, or None where it is anything else.
fn count(one: &Unread, name: &str) -> Option<i64> {
    fact_number(one, name).filter(|found| (0..1000).contains(found))
}

fn fact(value: &Fact) -> String {
    match value {
        Fact::Whole(number) => number.to_string(),
        Fact::Word(word) => cut(word, LONGEST_FACT),
    }
}

/// A part or code without words here: the part by its own name, and its facts, so that one of a newer reader or of others is told too.
fn other(parts: &[&Unread]) -> String {
    let mut values: Vec<(&str, Vec<String>)> = Vec::new();
    for one in parts {
        for (name, value) in one.facts.iter().filter(|(name, _)| name != "box" || box_of(one).is_none()) {
            let shown = fact(value);
            match values.iter_mut().find(|(known, _)| known == name) {
                Some((_, found)) if found.contains(&shown) => {}
                Some((_, found)) => found.push(shown),
                None => values.push((name, vec![shown])),
            }
        }
    }
    let part = parts.first().map_or(String::new(), |one| one.part.replace('_', " "));
    let places = if parts.len() > 1 { format!(" in {} places", parts.len()) } else { String::new() };
    let mut said = vec![format!("{part} does not read{places}")];
    for (name, found) in values {
        let named = found.iter().take(MOST_NAMED).map(String::as_str).collect::<Vec<_>>().join(", ");
        let more = if found.len() > MOST_NAMED { format!(" and {} more", found.len() - MOST_NAMED) } else { String::new() };
        said.push(format!("{} {named}{more}", name.replace('_', " ")));
    }
    said.join("; ")
}

/// The words for parts of one box that fail for one reason, and what the panel adds. `names`: whether they name the stats. Follows `_description`.
fn description(parts: &[&Unread], names: bool) -> (String, String) {
    let Some(first) = parts.first() else { return Default::default() };
    let (lines, read) = (count(first, "lines"), count(first, "read"));
    let of_code = |words| word(words, &first.code);
    let plain = |words: String| Some((words, String::new()));
    let found = match first.part.as_str() {
        "box" => of_code(BOX).and_then(|words| plain(words.to_owned())),
        "name" => of_code(NAME).and_then(|words| plain(format!("name: {words}"))),
        "stat" => of_code(STAT).and_then(|words| {
            let line = |one: &&Unread| {
                let stat = one.fact("stat").filter(|_| names).map_or(String::new(), |stat| format!(" ({})", fact(stat)));
                Some(format!("{}{stat}", count(one, "line")?))
            };
            let its: Vec<String> = parts.iter().map(line).collect::<Option<_>>()?;
            // A line whose mark is hidden is not counted, nor those below it
            let of = lines.map_or(String::new(), |lines| format!(" of {lines} found"));
            let more = lines.zip(read).map_or(String::new(), |(lines, read)| format!("{read} of the {lines} read"));
            Some((format!("line{} {}{of}: {words}", if its.len() > 1 { "s" } else { "" }, listed(&its)), more))
        }),
        "stats" => lines.and_then(|lines| match first.code.as_str() {
            "no_type" => plain(format!("stats: none of the {lines} lines found is the Type")),
            "no_last_line" => plain(format!("stats: the last of the {lines} lines found is not Remaining Enhancements, so some can be missing")),
            _ => None,
        }),
        "requirement" if first.code == "unread" => {
            let needs: Option<Vec<&str>> = parts.iter().map(|one| word(NEEDS, fact_word(one, "need")?)).collect();
            needs.and_then(|needs| plain(format!("the {} it needs: not read", listed(&needs))))
        }
        "jobs" if first.code == "unread" => plain("the row of its jobs: not read".to_owned()),
        _ => None,
    };
    found.unwrap_or_else(|| (other(parts), String::new()))
}

/// Why a row of a player's shop does not read, and how far the reading came.
pub fn row_words(one: &Unread) -> String {
    let Some(reason) = word(ROW, &one.code).filter(|_| one.part == "row") else { return cut(&other(&[one]), LONGEST_WORDS) };
    let mut came: Vec<(String, Vec<&str>)> = Vec::new();
    for name in ["name", "price", "count"] {
        let Some(its) = one.fact(name) else { continue };
        let how = fact_word(one, name).and_then(|its| word(CAME, its)).map_or_else(|| fact(its), str::to_owned);
        match came.iter_mut().find(|(known, _)| *known == how) {
            Some((_, names)) => names.push(name),
            None => came.push((how, vec![name])),
        }
    }
    if one.code == "covered" && matches!(came.as_slice(), [(how, names)] if how == "not read" && *names == ["name", "price"]) {
        return "covered, nothing read".to_owned();
    }
    if came.is_empty() {
        return reason.to_owned();
    }
    format!("{reason}: {}", came.iter().map(|(how, names)| format!("{} {how}", listed(names))).collect::<Vec<_>>().join(", "))
}

/// Whether no outline can be seen there, as far as is known (`picture_end`).
fn hidden((left, top, right, bottom): Edges, end: End) -> bool {
    right <= 0.0 || bottom <= 0.0 || left >= end.0 || top >= end.1 || (left, top) == (right, bottom)
}

/// The lines for one reader's parts, the hovered item's box first, and from the top down. `outlines`: how many places may be drawn at most. `end`: the
/// picture's.
pub fn said<'a>(unread: &[&'a Unread], mut outlines: usize, end: End) -> Vec<Said<'a>> {
    type Key<'a> = (i64, &'a str, &'a str);
    let mut together: Vec<(Key, Vec<&'a Unread>)> = Vec::new();
    for one in unread {
        let key: Key = (box_of(one).unwrap_or(0), &one.part, &one.code);
        match together.iter_mut().find(|(known, _)| *known == key) {
            Some((_, parts)) => parts.push(one),
            None => together.push((key, vec![one])),
        }
    }
    let top = |parts: &[&Unread]| least(parts.iter().filter_map(|part| drawable(part.place)).map(|place| place.1)).unwrap_or(0.0);
    together.sort_by(|((a, ..), its), ((b, ..), others)| a.cmp(b).then(top(its).partial_cmp(&top(others)).unwrap_or(Ordering::Equal)));
    let mut found = Vec::new();
    for (_, parts) in together {
        let Some(first) = parts.first().copied() else { continue };
        let own = first.reader == "descriptions";
        let (words, more) = if own { description(&parts, true) } else { (other(&parts), String::new()) };
        let places = parts.iter().filter(|part| part.place.is_some()).count();
        let drawn: Vec<Edges> = parts.iter().filter_map(|part| drawable(part.place)).map(edges).take(MOST_OUTLINES.min(outlines)).collect();
        outlines -= drawn.len();
        let mut adds = vec![more];
        if drawn.len() < places {
            adds.push(format!("{} of its {places} place{} not outlined", places - drawn.len(), if places > 1 { "s" } else { "" }));
        }
        let unseen = drawn.iter().filter(|place| hidden(**place, end)).count();
        if unseen > 0 {
            adds.push(if places > 1 { format!("{unseen} of its {places} places {NO_OUTLINE}") } else { format!("its place {NO_OUTLINE}") });
        }
        adds.retain(|one| !one.is_empty());
        let short = if own { description(&parts, false).0 } else { words.clone() };
        let (reader, code, of_box) = (first.reader.as_str(), format!("{} {}", first.part, first.code), box_of(first));
        found.push(Said { parts, words: cut(&words, LONGEST_WORDS), more: adds.join("; "), short, places: drawn, reader, code, of_box });
    }
    found
}

/// A line's letter, from 0.
fn tag(number: usize) -> String {
    match u8::try_from(number) {
        Ok(place @ 0..26) => char::from(b'a' + place).to_string(),
        _ => format!("z{}", number - 25),
    }
}

fn whose(line: &Said) -> String {
    match line.of_box {
        None => String::new(),
        Some(1) => "under the mouse, ".to_owned(),
        Some(2) => "worn, ".to_owned(),
        Some(number) => format!("box {number}, "),
    }
}

/// A line with all that is known, for the panel.
pub fn in_panel(number: usize, line: &Said) -> String {
    let more = if line.more.is_empty() { String::new() } else { format!(" ({})", line.more) };
    cut(&format!("{}. {}{}{more} [{} {}]", tag(number), whose(line), line.words, line.reader, line.code), LONGEST_LINE)
}

/// How many of the first of these lines have no more letters than that, on the game and in the panel together, and how many letters are left.
pub fn within(lines: &[Said], mut letters: usize) -> (usize, usize) {
    for (number, line) in lines.iter().enumerate() {
        match letters.checked_sub(2 * letters_in(&in_panel(number, line))) {
            Some(left) => letters = left,
            None => return (number, letters),
        }
    }
    (lines.len(), letters)
}

// --- where it stands

/// How far the picture goes at least to the right and down: a plugin is not told its size, but every area lies in it. Without an area nothing is known
/// of it.
pub fn picture_end(state: &State) -> End {
    let areas = || state.areas.iter().map(|(_, area)| area);
    (most(areas().map(|area| area.x + area.width)).unwrap_or(FARTHEST), most(areas().map(|area| area.y + area.height)).unwrap_or(FARTHEST))
}

fn outlines(line: &Said, colour: &'static str) -> impl Iterator<Item = Shape> {
    line.places.iter().map(move |(left, top, right, bottom)| Shape::Outline(Outline { x: *left, y: *top, width: right - left, height: bottom - top, colour }))
}

/// Where the open item details lie, the hovered item's box first. Where its stats do not read, a line of them that has its place tells where the box
/// ends, and without one it is taken at its tallest. A box of which nothing reads is known by its own part.
pub fn boxes(state: &State) -> Vec<Edges> {
    let (area, end) = (state.areas.get("descriptions"), picture_end(state));
    let its = || state.unread.iter().filter(|one| one.reader == "descriptions").filter_map(|one| Some((one, drawable(one.place)?)));
    let numbers = state.values.get("equipment_numbers").filter(|numbers| numbers.visible);
    let (Some(area), Some(numbers)) = (area, numbers) else {
        let scale = area.map_or(state.scale, |area| area.scale) as f64;
        let of_part = |(_, (x, y, width, height))| (x, y, x + width, lower(y + TALLEST * scale, higher(end.1, y + height)));
        return its().filter(|(one, _)| one.part == "box").map(of_part).collect();
    };
    let scale = area.scale as f64;
    let ends = |number| {
        let of_line = |(one, place): (&Unread, (f64, f64, f64, f64))| Some(place.1 + (count(one, "lines")? - count(one, "line")? + 1) as f64 * PITCH * scale);
        its().filter(|(one, _)| box_of(one) == Some(number)).filter_map(of_line).next_back()
    };
    let equipment = |number| its().any(|(one, _)| one.part != "name" && box_of(one) == Some(number));
    let of_entry = |one: &Json| {
        let [x, y, width, height] = one.get("place")?.list()? else { return None };
        Some((x.number()?, y.number()?, width.number()?, height.number()?, one.get("stats").is_some_and(|stats| !stats.is_null())))
    };
    let entries: Vec<_> = numbers.value.list().unwrap_or_default().iter().filter_map(of_entry).collect();
    let many = entries.len() > 1;
    let mut found = Vec::new();
    for (number, (x, y, width, height, stats)) in (1..).zip(entries) {
        let (left, top) = (area.x + x * scale, area.y + y * scale);
        let foot = if stats { top + height * scale } else { ends(number).unwrap_or(top + (TALLEST - FOOT) * scale) };
        // Only equipment has a worn one beside it, and its box is narrower
        let narrowest = if stats || many || equipment(number) { WIDTH } else { WIDEST };
        let (right, bottom) = (left + higher(width, narrowest) * scale, foot + FOOT * scale);
        found.push((left, top, higher(lower(right, end.0), left), higher(lower(bottom, end.1), top)));
    }
    found
}

/// A box of item details with its margins.
fn whole((left, top, right, bottom): Edges, unit: f64) -> Edges {
    (left - SIDE * unit, top - ABOVE_NAME * unit, right + RIM * unit, bottom)
}

/// The open item details (`boxes`) with their margins, over which no line may lie.
pub fn details(around: &[Edges], unit: f64) -> Vec<Edges> {
    around.iter().map(|one| whole(*one, unit)).collect()
}

/// Where the texts among these shapes are, over which no other line may lie.
pub fn texts<'a>(drawn: impl IntoIterator<Item = &'a Shape>) -> Vec<Edges> {
    drawn.into_iter().filter_map(|one| if let Shape::Text(text) = one { Some(text.edges()) } else { None }).collect()
}

/// On which side of what they are about the lines stand. A list stands below or above.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Side {
    Right,
    Left,
    List,
}

/// Lines of text, each with its place.
type Column = Vec<(f64, f64, String)>;

/// The lines of one reader on the game: an outline at each place, and the words beside `around`, the boxes they are about. They lie over none of
/// `others`, nor, like the letters, over the texts at `taken`. Where there is no room for the words, each part has its letter, and the panel says the rest.
pub fn beside(lines: &[Said], around: &[Edges], state: &State, colour: &'static str, others: &[Edges], taken: &[Edges]) -> Vec<Shape> {
    let unit = state.scale as f64;
    let (size, end) = (10.0 * unit * state.text_size, picture_end(state));
    let placed: Vec<(usize, &Said)> = lines.iter().enumerate().filter(|(_, line)| !line.places.is_empty()).collect();
    let mut found: Vec<Shape> = placed.iter().flat_map(|(_, line)| outlines(line, colour)).collect();
    if placed.is_empty() {
        return found;
    }
    let every: Vec<Edges> = around.iter().copied().chain(placed.iter().flat_map(|(_, line)| line.places.iter().copied())).collect();
    let (Some(left), Some(right)) = (least(every.iter().map(|one| one.0)), most(every.iter().map(|one| one.2))) else { return found };
    let shown: Vec<(usize, &Said)> = placed.iter().take(if placed.len() <= MOST_LABELS { MOST_LABELS } else { MOST_LABELS - 1 }).copied().collect();
    let two = placed.iter().any(|(_, line)| placed.first().is_some_and(|(_, first)| first.of_box != line.of_box)) || around.len() > 1;
    let begin = |number: usize, line: &Said, words: &str| format!("{}. {}{words}", tag(number), if two { whose(line) } else { String::new() });
    let mut plain: Vec<String> = shown.iter().map(|(number, line)| begin(*number, line, &line.words)).collect();
    let mut short: Vec<String> = shown.iter().map(|(number, line)| begin(*number, line, &line.short)).collect();
    let mut full: Vec<String> = plain.iter().zip(&shown).map(|(text, (_, line))| format!("{text} [{}]", line.code)).collect();
    if shown.len() < placed.len() {
        let more = format!("{} more in the Debugger's panel", placed.len() - shown.len());
        for texts in [&mut full, &mut plain, &mut short] {
            texts.push(more.clone());
        }
    }
    let wanted: Vec<f64> = shown.iter().filter_map(|(_, line)| line.places.first()).map(|place| (place.1 + place.3 - size * LINE) / 2.0).collect();
    let blocked: Vec<Edges> = others.iter().chain(taken).copied().chain(details(around, unit)).collect();
    let texts = Texts { full, plain, cuttable: short, wanted: &wanted };
    let fits = |side: Side, column: &Column| column.iter().all(|(x, y, text)| free(rect(*x, *y, text, size, side == Side::Left), end, &blocked));
    let (side, column) = texts.place(&every, !around.is_empty(), unit, size, end, fits).unwrap_or((Side::List, Vec::new()));
    let (mut filled, mut levels) = (taken.to_vec(), Vec::new());
    for (x, y, text) in column {
        let text = Text { x, y, text, colour, size, right: side == Side::Left };
        levels.push(y);
        filled.push(text.edges());
        found.push(Shape::Text(text));
    }
    for (n, (number, line)) in placed.iter().enumerate() {
        let own = box_around(line, around);
        let beside_it = side == Side::Right && own.2 >= right - 1.0 || side == Side::Left && own.0 <= left + 1.0;
        let level = levels.get(n).zip(wanted.get(n)).is_some_and(|(at, wanted)| (at - wanted).abs() <= unit);
        if n < shown.len() && line.places.len() <= 1 && beside_it && level {
            continue;
        }
        for place in &line.places {
            if let Some(letter) = letter(&tag(*number), *place, own, unit, colour, end, &filled) {
                filled.push(letter.edges());
                found.push(Shape::Text(letter));
            }
        }
    }
    found
}

/// The texts of one reader: whole, and without the reader's own words. `cuttable` has less before the reason, and `wanted` says at which height each
/// would stand level with its part; the last text can be one that belongs to no part.
struct Texts<'a> {
    full: Vec<String>,
    plain: Vec<String>,
    cuttable: Vec<String>,
    wanted: &'a [f64],
}

impl Texts<'_> {
    /// The best place in which they fit: right of all that they are about, level with it, then left, then as a list below or above. On each side the
    /// whole texts come before the short ones, and at last the list is cut to the picture's width: a line without room gives way to its one of
    /// `cuttable`. Follows `_columns`.
    fn place(&self, every: &[Edges], about_boxes: bool, unit: f64, size: f64, end: End, fits: impl Fn(Side, &Column) -> bool) -> Option<(Side, Column)> {
        let left = lower(higher(least(every.iter().map(|one| one.0))?, 0.0), end.0);
        let top = lower(higher(least(every.iter().map(|one| one.1))?, 0.0), end.1) - if about_boxes { ABOVE_NAME * unit } else { 0.0 };
        let right = lower(higher(most(every.iter().map(|one| one.2))?, 0.0), end.0);
        let bottom = lower(higher(most(every.iter().map(|one| one.3))?, 0.0), end.1);
        let (step, count) = (size * LINE + unit, self.full.len());
        let levels = self.levels(step, end.1 - size * LINE);
        for (side, x) in [(Side::Right, right + (GAP + TAG) * unit), (Side::Left, left - GAP * unit)] {
            for texts in [&self.full, &self.plain] {
                let column = levels.iter().zip(texts).map(|(y, text)| (x, *y, text.clone())).collect();
                if fits(side, &column) {
                    return Some((side, column));
                }
            }
        }
        let list = |texts: &[String]| {
            let widest = most(texts.iter().map(|text| wide(text, size)))?;
            let x = higher(0.0, lower(left, end.0 - widest));
            [bottom + GAP * unit, top - GAP * unit - count as f64 * step].into_iter().find_map(|start| {
                let column = texts.iter().enumerate().map(|(n, text)| (x, start + n as f64 * step, text.clone())).collect();
                fits(Side::List, &column).then_some((Side::List, column))
            })
        };
        let narrow = |(text, less): (&String, &String)| if wide(text, size) <= end.0 { text.clone() } else { fitting(less, size, end.0) };
        list(&self.full).or_else(|| list(&self.plain)).or_else(|| list(&self.plain.iter().zip(&self.cuttable).map(narrow).collect::<Vec<_>>()))
    }

    /// At which height each text stands: from the top down, each below the one before, and up again where they go past the picture's end.
    fn levels(&self, step: f64, mut high: f64) -> Vec<f64> {
        let mut order: Vec<(usize, Option<f64>)> = self.wanted.iter().copied().map(Some).enumerate().collect();
        order.sort_by(|(_, a), (_, b)| a.partial_cmp(b).unwrap_or(Ordering::Equal));
        order.extend((self.wanted.len()..self.full.len()).map(|n| (n, None)));
        let (mut low, mut found) = (0.0, Vec::new());
        for (n, wanted) in order {
            low = wanted.map_or(low, |wanted| higher(wanted, low));
            found.push((n, low));
            low += step;
        }
        for (_, at) in found.iter_mut().rev() {
            *at = lower(*at, high);
            high = *at - step;
        }
        found.sort_by_key(|(n, _)| *n);
        found.into_iter().map(|(_, at)| at).collect()
    }
}

/// The text cut to that width, or whole where less than `SHORTEST` letters of it would be left.
fn fitting(text: &str, size: f64, room: f64) -> String {
    (SHORTEST..=letters_in(text)).rev().map(|longest| cut(text, longest)).find(|text| wide(text, size) <= room).unwrap_or_else(|| text.to_owned())
}

/// A part's letter, at its height: right of its box, else right of the part, else left of the box, smaller where it must be. None without room: the
/// outline stands alone then.
fn letter(text: &str, place: Edges, own: Edges, unit: f64, colour: &'static str, end: End, drawn: &[Edges]) -> Option<Text> {
    let spots = [(own.2 + unit, false), (place.2 + unit, false), (own.0 - unit, true), (place.0 - unit, true)];
    [8.0 * unit, 6.0 * unit].into_iter().find_map(|size| {
        let y = higher(0.0, lower(place.1, end.1 - size * LINE));
        let (x, right) = spots.into_iter().find(|(x, right)| free(rect(*x, y, text, size, *right), end, drawn))?;
        Some(Text { x, y, text: text.to_owned(), colour, size, right })
    })
}

/// The box that a line's parts are in, or its first place where that is not known.
fn box_around(line: &Said, around: &[Edges]) -> Edges {
    let number = usize::try_from(line.of_box.unwrap_or(1) - 1).ok();
    number.and_then(|number| around.get(number)).or(line.places.first()).copied().unwrap_or_default()
}

/// What is said on the game of a row of a shop.
#[derive(Debug, Clone)]
pub struct ShopRow<'a> {
    pub place: Edges,
    pub number: String,
    pub one: &'a Unread,
    pub words: String,
    pub colour: &'static str,
    /// How old what is shown there is, for a row that is remembered.
    pub since: Option<String>,
    /// Said of a place that was empty when it was last seen.
    pub past: Option<&'static str>,
}

impl ShopRow<'_> {
    /// Whether the place can be past the list's end: it was empty when last seen, and nothing reads there now. An empty place in plain view is no unread
    /// row.
    fn empty(&self) -> bool {
        let reads = |name| matches!(fact_word(self.one, name), Some("read" | "not_known"));
        self.past.is_some() && self.one.code != "in_view" && !["name", "price", "count"].into_iter().any(reads)
    }

    /// Its line, whole and ever shorter, each with the reason. Where nothing says that an item is at a place that was empty, each says so.
    fn forms(&self) -> Vec<String> {
        let (number, code) = (&self.number, &self.one.code);
        let past = self.past.map_or(String::new(), |past| format!("; {past}"));
        let words = format!("{number}. {}{past}", self.words);
        if self.empty() {
            return vec![cut(&format!("{words} [row {code}]"), LONGEST_LINE), cut(&words, LONGEST_LINE), format!("{number}. perhaps past the list's end")];
        }
        let long = self.since.as_ref().map_or_else(|| words.clone(), |since| format!("{words}; {since}"));
        let how = |name| fact_word(self.one, name).filter(|how| matches!(*how, "not_read" | "not_known")).and_then(|how| word(CAME, how));
        let failed: Vec<String> = ["name", "price", "count"].into_iter().filter_map(|name| Some(format!("{name} {}", how(name)?))).collect();
        let short = word(ROW, code).filter(|reason| self.words.starts_with(reason) && !failed.is_empty()).and_then(|_| word(SHORT_ROW, code));
        let reason = short.map(|short| format!("{number}. {short}: {}", failed.join(", "))).filter(|reason| letters_in(reason) < letters_in(&words));
        let mut found: Vec<String> = Vec::new();
        for text in [format!("{} [row {code}]", cut(&long, LONGEST_WORDS)), long, words].into_iter().chain(reason) {
            let text = cut(&text, LONGEST_LINE);
            if !found.contains(&text) {
                found.push(text);
            }
        }
        found
    }

    fn short(&self) -> String {
        format!("{}. {}", self.number, if self.empty() { "no item?" } else { word(SHORT_ROW, &self.one.code).unwrap_or("not read") })
    }
}

/// The words of the rows of a shop, each level with its row and over nothing of `others`: left of the shop's window, since the item details open on the
/// right, else right of it. A line is shortened before it changes sides, as long as it keeps its reason. Then comes the short word alone, and at last
/// the row's number, which a remembered row has already.
pub fn rows_beside(rows: &[ShopRow], window: Edges, state: &State, others: &[Edges]) -> Vec<Shape> {
    let unit = state.scale as f64;
    let (size, end) = (10.0 * unit * state.text_size, picture_end(state));
    // At the largest text size a line is lower than a row, so no two lines meet
    let (gap, height, small) = (GAP * unit, size * LINE, 8.0 * unit);
    let sides = [(window.0 - gap, true), (window.2 + gap, false)];
    let mut drawn = Vec::new();
    for row in rows {
        let (_, top, _, bottom) = row.place;
        let middle = (top + bottom - height) / 2.0;
        let levels = if height < bottom - top { vec![middle, top, bottom - height] } else { vec![middle] };
        let (lowest, highest) = (higher(bottom, middle + height), lower(top, middle));
        let near: Vec<Edges> = others.iter().filter(|one| one.1 < lowest && one.3 > highest).copied().collect();
        let text = |x: f64, y: f64, text: &str, size: f64, right: bool, others: &[Edges]| {
            free(rect(x, y, text, size, right), end, others).then(|| Shape::Text(Text { x, y, text: text.to_owned(), colour: row.colour, size, right }))
        };
        let level = |words: &str, (x, over): (f64, bool)| levels.iter().find_map(|y| text(x, *y, words, size, over, &near));
        let (forms, short) = (row.forms(), row.short());
        let found = sides.iter().find_map(|side| forms.iter().find_map(|words| level(words, *side)));
        let found = found.or_else(|| sides.iter().find_map(|side| level(&short, *side))).or_else(|| {
            if row.since.is_some() {
                return None;
            }
            let y = higher(0.0, lower(top + unit, end.1 - small * LINE));
            let spots = [&[(row.place.0 - unit, true)][..], &sides, &[(row.place.2 + unit, false)]].concat();
            spots.into_iter().find_map(|(x, over)| text(x, y, &row.number, small, over, others))
        });
        drawn.extend(found);
    }
    drawn
}

#[cfg(test)]
mod tests;
