//! The minimap's title: which map the player is on, and where the minimap ends. Follows `leafpeek/builtin/minimap.py`, where the measurements behind the
//! numbers are told.
//!
//! The minimap has three states, told apart by its "–" and "+" buttons beside the "WORLD" button:
//!
//! - **full**: the street over the map's name, in smoothed white letters on a light blue panel that the scene shows through a little;
//! - **minimized**: one grey bar, "Street: Name", in the pixel letters of names and gain messages;
//! - **compact**: the map's picture, with no name at all.
//!
//! While an announcement runs across the top of the screen, the buttons are dark. A full title is read then too, the minimized bar's is not. A title is given
//! only when it is read exactly and is in the table of the game's maps.
//!
//! A browser's pictures have no exact colours. At double size the button and the title are read there by near ones, held closely in brightness, which a browser
//! sends for every pixel. At normal size nothing is read from them.

mod frame;
mod learning;
mod title_font;

use std::collections::BTreeMap;
use std::ops::Range;
use std::sync::LazyLock;

use picture::colours::{Ink, brightness, in_inks};
use picture::{Area, Finder, Pixels, Place, View};
use types::{Reading, Value};

use crate::kept;
use crate::line_ink::{self as ink, Column};
use crate::names::{FONT, ROWS};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::tables::{maps, straight, templates};

use frame::EDGE;
pub use learning::full_title;
use title_font::{Near, Read, TITLE_FONT};

/// Columns left of the "WORLD" button that the area takes in: the longest title, "Street: Name", needs about 420.
const REACH: usize = 520;
/// Rows above the "WORLD" button that the area begins, when the picture has them.
const TOP: usize = 5;
/// A pixel inside each of the "–" and "+" buttons (x, y), seen from the "WORLD" button's top left.
const MINUS: (i64, i64) = (-25, 5);
const PLUS: (i64, i64) = (-13, 5);
/// A button that can be pressed, and one that cannot.
const BLUE: [u8; 3] = [221, 170, 51];
const GREY: [u8; 3] = [170, 170, 170];
/// The minimized bar's letters begin a row below the button's top, and end left of the "–" button.
const BAR_TEXT: usize = 1;
const BAR_END: i64 = -29;
/// A row of the bar under its letters, which shows where the bar begins on the left.
const BAR_BELOW: usize = 13;
/// The bar's letters are black; the bar is 136 or lighter.
const DARK: u8 = 68;
/// The bar's grey, which is all there is after its name.
const BAR: u8 = 221;
/// The most empty columns before the bar's colon.
const COLON_GAP: usize = 7;
/// The street's first letter, with the space before it, begins this many columns into the bar, and the name's so many after the colon.
const BAR_START: i32 = 6;
const AFTER_COLON: i32 = 3;
/// The full title's two lines begin this many rows below the button's top.
const LINES: [usize; 2] = [23, 37];
/// Rows that the map's icon takes, left of the full title.
const ICON: (usize, usize) = (19, 56);
/// Of those rows, how many at least are near black in the last column of the icon's dark frame.
const ICON_EDGE: u32 = 20;
/// On a map without an icon: columns from the panel's white left border to where the lines are measured from, and the bare ones asked for after the
/// border's darker column.
const NO_ICON: usize = 5;
const BARE: usize = 8;
/// The title box ends this many columns right of the button's left.
const RIGHT: usize = 38;
/// A full title's line begins this many columns after where the lines are measured from.
const FIRST: Range<usize> = 5..9;
/// Columns right of a full title's letters that its shadow can take.
const SHADOW: usize = 3;
/// In the full title, a pixel is ink when it is at least this much of the way from the panel's colour to white.
const INK: f64 = 0.5;
/// Readings of one line looked at, at most.
const MOST: usize = 64;

// A browser's pictures at double size.

/// How near the button is, by the search for something near (`Finder::places_or_near`).
const N_WORLD: f64 = 800.0;
const WORLD_ROUGH: [u8; 3] = [110, 12, 55];
const N_BLUE: Ink = near(BLUE, 4.0, 40);
const N_GREY: Ink = near(GREY, 4.0, 24);
/// The bar, the two columns of its edge, and the white line beside that. Any other pixel counts as ink, as a dark cover does in the own capture.
const N_BAR: [Ink; 3] = [near([BAR; 3], 3.0, 24), near([136; 3], 3.0, 110), near([255; 3], 6.0, 40)];
/// Where nothing is drawn, the panel is far nearer to its colour, so a cover of another colour shows there. Only in the 2 columns beside the icon and the
/// last one does it take some of another colour.
const N_PANEL: Ink = near([204, 187, 153], 3.0, 5);
const N_PANEL_EDGE: Ink = near([204, 187, 153], 3.0, 24);
/// How far an empty pixel of the bar may be off, in every channel.
const EMPTY_BAR: u8 = 1;
/// The darker column beside the panel's left border on a map without an icon.
const N_DARKER: Ink = near([153, 119, 85], 5.0, 28);
/// The icon's frame is darker than this.
const N_DARK: f64 = 24.0;
/// Brighter is ink, darker is not; between them are soft edges that can be either.
const N_INK: (f64, f64) = (215.2, 219.8);
/// The least part of a letter's ink that must be ink for certain.
const SURE: f64 = 2.0 / 3.0;

const fn near(colour: [u8; 3], light: f32, channel: u8) -> Ink {
    Ink { colour, light, channel, redder: false }
}

static WORLD: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(templates::MINIMAP_WORLD.colours(), None));
/// The "WORLD" button under an announcement across the top of the screen, which halves the brightness of what is there, rounded down. It reaches the
/// minimap's buttons and the minimized bar, and leaves a full title as it is.
static DARK_WORLD: LazyLock<Option<Finder>> = LazyLock::new(|| {
    let button = templates::MINIMAP_WORLD.colours();
    let half = Pixels::by_rows(button.height(), button.width(), |row, into| {
        into.iter_mut().zip(button.view().row(row)).for_each(|(made, pixel)| *made = pixel.map(|value| value / 2));
    });
    Finder::new(half, None)
});

/// Where the "WORLD" button is, in the game's own pictures also under an announcement. Follows `_places`.
fn places(pixels: View, browser: bool) -> Result<Vec<Place>, Fault> {
    let missing = Fault("the picture of the minimap's button is missing");
    let world = WORLD.as_ref().ok_or(missing.clone())?;
    if browser {
        return Ok(world.places_or_near(pixels, N_WORLD, WORLD_ROUGH));
    }
    let found = world.places(pixels);
    Ok(if found.is_empty() { DARK_WORLD.as_ref().ok_or(missing)?.places(pixels) } else { found })
}

pub struct Minimap;

impl Panel for Minimap {
    fn name(&self) -> &'static str {
        "minimap"
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let [at] = *places(context.whole, context.browser)? else { return Err(NotFound::because("not_open")) };
        Ok(PanelPlace { x: at.left.saturating_sub(REACH) as i64, y: at.top.saturating_sub(TOP) as i64 })
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&MinimapReader]
    }

    /// The edges make no events: plugins find them in the state, but are not told when they change.
    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet("minimap_edge"), ValueDefinition::quiet("minimap_bottom")] }
    }
}

/// What the "–" and "+" buttons say.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Full,
    Minimized,
    Compact,
}

/// The minimap's state, both buttons bright or both under an announcement; None when they show neither colour. Follows `state`.
fn state(area: View, at: Place, browser: bool) -> Option<State> {
    let seen = |(x, y): (i64, i64)| {
        let left = usize::try_from(at.left as i64 + x).ok()?;
        let button = area.cut(Area { top: at.top + y as usize, left, height: 1, width: 1 });
        if browser { in_inks(button, &[N_BLUE, N_GREY], None).view().pixel(0, 0) } else { button.pixel(0, 0) }
    };
    let (minus, plus) = (seen(MINUS)?, seen(PLUS)?);
    let told = |blue: [u8; 3], grey: [u8; 3]| match (minus == blue, minus == grey, plus == blue, plus == grey) {
        (true, _, _, true) => Some(State::Full),
        (_, true, _, true) | (_, true, true, _) => Some(State::Minimized),
        (true, _, true, _) => Some(State::Compact),
        _ => None,
    };
    told(BLUE, GREY).or_else(|| told(BLUE.map(|value| value / 2), GREY.map(|value| value / 2)))
}

/// The text with each lowercase l also as a capital I, which the pixel letters draw the same; of more than 8 only the first 8. Follows `_spellings`.
fn spellings(text: &str) -> Vec<String> {
    let mut found = vec![String::new()];
    let mut tried = 0;
    for letter in text.chars() {
        let both = letter == 'l' && tried < 8;
        tried += usize::from(both);
        let capitals: Vec<String> = found.iter().filter(|_| both).map(|begun| format!("{begun}I")).collect();
        found.iter_mut().for_each(|begun| begun.push(letter));
        found.extend(capitals);
    }
    found
}

/// The one map, or one shared title, that the readings can be; otherwise why there is none. Follows `_titled`.
fn titled<T: AsRef<str>>(streets: &[T], names: &[T]) -> Reading {
    let mut titles: BTreeMap<(&str, &str), Vec<&'static maps::Map>> = BTreeMap::new();
    for street in streets {
        for name in names {
            let title = (street.as_ref(), name.as_ref());
            let found: Vec<_> = maps::titled(title.0, title.1).collect();
            if !found.is_empty() {
                titles.insert(title, found);
            }
        }
    }
    if titles.len() > 1 {
        return Reading::none("unreadable");
    }
    let Some(((street, name), found)) = titles.pop_first() else {
        return Reading::none(if streets.is_empty() || names.is_empty() { "unreadable" } else { "not_in_table" });
    };
    if let [map] = found.as_slice() {
        let map = types::Map { id: map.id.into(), name: map.name.to_owned(), street: map.street.to_owned(), region: map.region.to_owned(), town: map.town };
        return Reading::of(Value::Map(map));
    }
    let ids = found.iter().map(|map| map.id.into()).collect();
    Reading::of(Value::MapTitle(types::MapTitle { street: street.to_owned(), name: name.to_owned(), ids, id: () }))
}

/// The rows of a line of text, from its first row, between two columns.
fn line<'a>(area: View<'a>, top: usize, columns: Range<usize>) -> View<'a> {
    area.cut(Area { top, left: columns.start, height: ROWS, width: columns.end.saturating_sub(columns.start) })
}

/// Which pixels of a line are so.
fn marked(line: View, is: impl Fn([u8; 3]) -> bool) -> ink::Ink {
    let mut found = vec![0; line.width()];
    for (row, pixels) in line.rows().take(ROWS).enumerate() {
        found.iter_mut().zip(pixels).for_each(|(column, pixel)| *column |= Column::from(is(*pixel)) << row);
    }
    found
}

/// The map on the minimized bar. Follows `_minimized`.
fn minimized(area: View, at: Place, context: &Context) -> Result<Reading, Fault> {
    let unreadable = Ok(Reading::none("unreadable"));
    if at.top + BAR_BELOW >= area.height() {
        return Err(Fault("the picture ends inside the minimap's bar"));
    }
    // With the button nearer to the left edge there is no bar, and Python finds nothing in it either.
    let Ok(end) = usize::try_from(at.left as i64 + BAR_END) else { return unreadable };
    // From the letters' first row to the one below them, up to the "–" button.
    let own = area.cut(Area { top: at.top + BAR_TEXT, left: 0, height: BAR_BELOW + 1 - BAR_TEXT, width: end });
    let near = context.browser.then(|| in_inks(own, &N_BAR, None));
    let seen = near.as_ref().map_or(own, Pixels::view);
    let grey = |[blue, green, red]: &[u8; 3]| blue == green && green == red && *blue >= 130;
    let left = end - seen.row(BAR_BELOW - BAR_TEXT).iter().rev().take_while(|pixel| grey(pixel)).count();
    let inked = marked(line(seen, 0, left..end), |pixel| pixel.iter().any(|value| *value < DARK));
    let runs = ink::runs(&inked);
    let Some(last) = runs.last() else { return unreadable };
    let off = if context.browser { EMPTY_BAR } else { 0 };
    let bare = |pixel: &[u8; 3]| pixel.iter().all(|value| value.abs_diff(BAR) <= off);
    if !line(own, 0, left + last.end + 1..end).rows().flatten().all(bare) {
        return unreadable; // something covers the bar after the name, or its end
    }
    let letters = FONT.of(context.letters);
    let colon = ink::of(letters.glyph(":").ok_or(Fault("the letters have no colon"))?.ink.view());
    let Some(split) = runs.iter().find(|run| inked.get((*run).clone()) == Some(colon.as_slice())) else { return unreadable };
    let street_end = runs.iter().map(|run| run.end).filter(|end| *end <= split.start).max().unwrap_or(0);
    // The game's gap before the colon is not fixed: 2 columns in "Dungeon:", 4 or 5 in "Hidden Street :". So the street is read up to its last ink, alone. No
    // street begins with another, so a cover over a street's end cannot leave another real street.
    if !(1..=COLON_GAP).contains(&(split.start - street_end)) {
        return unreadable;
    }
    // Both parts must begin exactly where the game puts them, so that a cover over a beginning cannot leave a shorter title. A space has no ink, so a reading
    // that begins with one would let the first letter begin anywhere.
    let read = |part: Option<&[Column]>, start: i32| letters.texts(ink::mask(part.unwrap_or(&[])).view(), Some(start), Some(MOST + 1));
    let (mut streets, mut names) = (read(inked.get(..street_end), BAR_START)?, read(inked.get(split.end..), AFTER_COLON)?);
    if streets.len() > MOST || names.len() > MOST {
        return unreadable; // the search stopped: the true reading may be among those left out
    }
    streets.retain(|street| !street.starts_with(' ') && !street.ends_with(' '));
    names.retain(|name| !name.starts_with(' '));
    let spelled = |texts: &[String]| texts.iter().flat_map(|text| spellings(text)).collect::<Vec<_>>();
    Ok(titled(&spelled(&streets), &spelled(&names)))
}

/// Where the full title's lines are measured from: 2 columns right of the icon's dark frame, or as far left of the ink on a map without an icon; None when
/// neither place is certain. `dark` says whether a pixel is as dark as the frame. Follows `_title_left`.
fn title_left(area: View, at: Place, browser: bool, dark: impl Fn([u8; 3]) -> bool) -> Option<usize> {
    if at.top + ICON.1 > area.height() {
        return None;
    }
    let icon = area.cut(Area { top: at.top + ICON.0, left: 0, height: ICON.1 - ICON.0, width: at.left });
    let mut darkness = vec![0; icon.width()];
    for row in icon.rows() {
        darkness.iter_mut().zip(row).for_each(|(sum, pixel)| *sum += u32::from(dark(*pixel)));
    }
    let frame = darkness.iter().rposition(|sum| *sum >= ICON_EDGE);
    // What is dark left of a border is the scene.
    let border = bare_border(area, frame.map_or(0, |frame| frame + 1), at, browser);
    border.map(|border| border + NO_ICON).or(frame.map(|frame| frame + 2))
}

/// The column, from `first` on, of the panel's white left border on a map without an icon: the border, a darker column, and then the bare panel up to where
/// the title begins, whole in every row an icon would take. None where that is not so: beside an icon only 4 columns are bare. Follows `_bare_border`.
fn bare_border(area: View, first: usize, at: Place, browser: bool) -> Option<usize> {
    // The last row has the light line under the title.
    let part = area.cut(Area { top: at.top + ICON.0, left: first, height: ICON.1 - 1 - ICON.0, width: at.left.saturating_sub(first) });
    let whole = |of: View, column: usize, is: &dyn Fn([u8; 3]) -> bool| of.rows().all(|row| row.get(column).is_some_and(|pixel| is(*pixel)));
    let near = |ink: Ink| browser.then(|| in_inks(part, &[ink], None));
    let (darker, panel) = (near(N_DARKER), near(N_PANEL_EDGE));
    let seen = |near: &Option<Pixels>, column: usize, colour: [u8; 3]| whole(near.as_ref().map_or(part, Pixels::view), column, &|pixel| pixel == colour);
    let white = |column: usize| if browser { whole(part, column, &|pixel| brightness(pixel) > N_INK.1) } else { seen(&None, column, frame::WHITE) };
    let bare = |border: usize| {
        let colour = if browser { Some(N_PANEL_EDGE.colour) } else { part.pixel(0, border + 2) };
        colour.is_some_and(|colour| (border + 2..border + 2 + BARE).all(|column| seen(&panel, column, colour)))
    };
    (0..part.width()).rev().find(|border| white(*border) && seen(&darker, border + 1, frame::DARKER) && bare(*border)).map(|border| first + border)
}

/// The full title's two lines as ink, or None when it is not certain where they begin, or something covers a line's end. Follows `title_lines`.
fn title_lines(area: View, at: Place) -> Result<Option<[ink::Ink; 2]>, Fault> {
    let lowest = |pixel: &[u8; 3]| pixel.iter().copied().fold(u8::MAX, u8::min);
    let Some(left) = title_left(area, at, false, |pixel| lowest(&pixel) < 30) else { return Ok(None) };
    let [first, second] = LINES;
    let title = area.cut(Area { top: at.top + first, left, height: second + ROWS - first, width: (at.left + RIGHT).saturating_sub(left) });
    // The panel's brightness is the one that most pixels have, and of several the one that comes first. For each: how many, and the first one's place.
    let mut seen: BTreeMap<u8, (usize, usize)> = BTreeMap::new();
    for (place, value) in title.rows().flatten().map(lowest).enumerate() {
        seen.entry(value).or_insert((0, place)).0 += 1;
    }
    let most = seen.into_iter().max_by_key(|(_, (count, place))| (*count, std::cmp::Reverse(*place)));
    let (panel, _) = most.ok_or(Fault("a title without a pixel"))?;
    if panel >= 230 {
        return Ok(None);
    }
    let least = INK * (255.0 - f64::from(panel));
    let read = |top: usize| {
        let pixels = area.cut(Area { top: at.top + top, left, height: ROWS, width: title.width() });
        let inked = marked(pixels, |pixel| f64::from(lowest(&pixel)) - f64::from(panel) >= least);
        let bare = |columns: Option<&[[u8; 3]]>| columns.unwrap_or(&[]).iter().all(|pixel| lowest(pixel) == panel);
        // The line must begin where the game puts it, with only the panel before it (but for one column of soft edge), and only the panel may follow its last
        // letter and its shadow; otherwise something covers its beginning or its end, and what is left could be a shorter title.
        let (begin, end) = ink::ends(&inked).filter(|(begin, _)| FIRST.contains(begin))?;
        pixels.rows().all(|row| bare(row.get(..begin - 1)) && bare(row.get(end + SHADOW..))).then_some(inked)
    };
    Ok(read(first).zip(read(second)).map(|(street, name)| [street, name]))
}

/// `title_lines` for a browser's picture. Follows `near_title_lines`.
fn near_title_lines(area: View, at: Place) -> Option<[Near; 2]> {
    let left = title_left(area, at, true, |pixel| brightness(pixel) < N_DARK)?;
    Some(LINES.map(|top| {
        let pixels = line(area, at.top + top, left..at.left + RIGHT);
        let near = |ink: Ink| marked(in_inks(pixels, &[ink], None).view(), |pixel| pixel == ink.colour);
        let (mut panel, edge) = (near(N_PANEL), near(N_PANEL_EDGE));
        let last = panel.len().saturating_sub(1);
        panel.iter_mut().zip(edge).enumerate().filter(|(column, _)| *column < 2 || *column == last).for_each(|(_, (panel, edge))| *panel = edge);
        Near { sure: marked(pixels, |pixel| brightness(pixel) > N_INK.1), may_be: marked(pixels, |pixel| brightness(pixel) >= N_INK.0), panel }
    }))
}

/// The map on the full minimap. Follows `_full`.
fn full(area: View, at: Place, context: &Context) -> Result<Reading, Fault> {
    let letters = TITLE_FONT.of(context.letters);
    if context.browser {
        let Some(lines) = near_title_lines(area, at) else { return Ok(Reading::none("unreadable")) };
        let parts: Vec<&[Column]> = lines.iter().flat_map(|line| [&line.sure, &line.may_be, &line.panel]).map(Vec::as_slice).collect();
        return titled_by(context, &parts, || lines.each_ref().map(|line| letters.near_readings(line)));
    }
    let Some(lines) = title_lines(area, at)? else { return Ok(Reading::none("unreadable")) };
    titled_by(context, &lines.each_ref().map(Vec::as_slice), || lines.each_ref().map(|line| letters.readings(line)))
}

/// The map with these two lines of title, whose readings `read` gives. The lines seldom change while a player stays on a map, and finding their letters and the
/// map takes longest of all here, so the answer is remembered. Follows `_titled_by`.
fn titled_by(context: &Context, lines: &[&[Column]], read: impl FnOnce() -> [Option<Vec<Read>>; 2]) -> Result<Reading, Fault> {
    let key = |key: &mut kept::Key| {
        for line in lines {
            key.number(line.len());
            line.iter().for_each(|column| _ = key.number(usize::from(*column)));
        }
    };
    kept::answer(context, "minimap_title", 8, key, || {
        // None is too many readings to be sure that the true one is among them.
        let [Some(street), Some(name)] = read() else { return Ok(Reading::none("unreadable")) };
        if street.is_empty() || name.is_empty() {
            return Ok(Reading::none("unreadable"));
        }
        // The letters have only the straight apostrophe.
        let known = |text: fn(&maps::Map) -> &'static str| maps::table().iter().map(|map| straight(text(map))).collect::<std::collections::BTreeSet<_>>();
        let (streets, names) = (known(|map| map.street), known(|map| map.name));
        let letters = TITLE_FONT.of(context.letters);
        let (streets, names) = (letters.fitting(&street, streets.iter().map(String::as_str)), letters.fitting(&name, names.iter().map(String::as_str)));
        Ok(if streets.is_empty() || names.is_empty() { Reading::none("not_in_table") } else { titled(&streets, &names) })
    })
}

/// The map, from the area that the panel gives and the button's place in it. Follows `read_title`.
fn title(area: View, at: Place, shown: Option<State>, context: &Context) -> Result<Reading, Fault> {
    match shown {
        Some(State::Compact) => Ok(Reading::none("no_name_shown")),
        Some(State::Minimized) => minimized(area, at, context),
        Some(State::Full) => full(area, at, context),
        None => Ok(Reading::none("unreadable")),
    }
}

/// The map, and where the minimap ends, in pixels of the interface from the area's left and top edges: `minimap_edge` on the right, the WORLD button's x plus
/// 40, and `minimap_bottom` below, from its frame. The overlay keeps clear of the minimap up to there, puts its dock beside it and its cards below it. The map
/// comes first: an area's reason is taken from the first output listed that has no value.
///
/// The frame reaches below the area, which stays as high as the title, since every display keeps clear of the areas it is given. So it is looked for in the
/// whole picture.
struct MinimapReader;

impl Reader for MinimapReader {
    fn name(&self) -> &'static str {
        "minimap"
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: (REACH + EDGE) as i64, height: 66, cut: true }
    }

    fn produces(&self) -> &'static [&'static str] {
        &["map", "minimap_edge", "minimap_bottom"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let [at] = *places(area, context.browser)? else { return Ok(vec![Reading::none("not_open"); 3]) };
        let (shown, corner) = (state(area, at, context.browser), area.area());
        let below = frame::bottom(context.whole, corner.left + at.left, corner.top + at.top, shown, context.browser);
        // With no reason: with one, the area would count as not read although its map was, and the Debugger would draw it red.
        let below = below.map_or(Reading::none(""), |below| Reading::of(Value::Whole(below as i64 - corner.top as i64)));
        Ok(vec![title(area, at, shown, context)?, Reading::of(Value::Whole((at.left + EDGE) as i64)), below])
    }
}

impl crate::constants::Parts for Ink {
    fn add_to(&self, parts: &mut Vec<crate::constants::Part>) {
        (self.colour, self.light, i64::from(self.channel)).add_to(parts);
    }
}

/// For the comparison with Python only (`constants.rs`).
pub fn constants() -> Vec<crate::constants::Constant> {
    own::constants().into_iter().chain(frame::constants()).collect()
}

mod own {
    use super::*;

    crate::constants::constants! {
        "minimap:REACH" => REACH,
        "minimap:TOP" => TOP,
        "minimap:MINUS" => MINUS,
        "minimap:PLUS" => PLUS,
        "minimap:BLUE" => BLUE,
        "minimap:GREY" => GREY,
        "minimap:BAR_TEXT" => BAR_TEXT,
        "minimap:BAR_END" => BAR_END,
        "minimap:BAR_BELOW" => BAR_BELOW,
        "minimap:DARK" => DARK,
        "minimap:BAR" => BAR,
        "minimap:COLON_GAP" => COLON_GAP,
        "minimap:BAR_START" => BAR_START,
        "minimap:AFTER_COLON" => AFTER_COLON,
        "minimap:LINES" => LINES,
        "minimap:LINE_ROWS" => ROWS,
        "minimap:ICON" => ICON,
        "minimap:ICON_EDGE" => ICON_EDGE,
        "minimap:NO_ICON" => NO_ICON,
        "minimap:BARE" => BARE,
        "minimap:RIGHT" => RIGHT,
        "minimap:FIRST" => FIRST,
        "minimap:SHADOW" => SHADOW,
        "minimap:INK" => INK,
        "minimap:MOST" => MOST,
        "minimap:N_WORLD" => N_WORLD,
        "minimap:WORLD_ROUGH" => WORLD_ROUGH,
        "minimap:N_BLUE" => N_BLUE,
        "minimap:N_GREY" => N_GREY,
        "minimap:N_BAR" => N_BAR,
        "minimap:N_PANEL" => N_PANEL,
        "minimap:N_PANEL_EDGE" => N_PANEL_EDGE,
        "minimap:N_DARKER" => N_DARKER,
        "minimap:EMPTY_BAR" => EMPTY_BAR,
        "minimap:N_DARK" => N_DARK,
        "minimap:N_INK" => N_INK,
        "minimap:SURE" => SURE,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn letters_that_could_be_two_titles_give_none() {
        assert_eq!(titled(&["Dungeon"], &["Ant Tunnel I", "Ant Tunnel II"]).reason, "unreadable");
        // One of these spellings alone is a title.
        let one = titled(&["Dungeon"], &["Ant Tunnel II", "Ant Tunnel Il"]);
        assert!(matches!(one.value, Some(Value::Map(map)) if map.name == "Ant Tunnel II"));
        assert_eq!(titled::<&str>(&["Dungeon"], &[]).reason, "unreadable");
        assert_eq!(titled(&["Dungeon"], &["Nowhere"]).reason, "not_in_table");
    }

    #[test]
    fn no_street_begins_or_ends_with_another() {
        // What is read rests on this: a cover over an end of a street could otherwise leave another real one.
        let streets: std::collections::BTreeSet<&str> = maps::table().iter().map(|map| map.street).collect();
        assert!(!streets.iter().any(|one| streets.iter().any(|other| one != other && (one.ends_with(other) || one.starts_with(other)))));
    }

    #[test]
    fn only_the_first_eight_l_are_tried_as_capitals() {
        assert_eq!(spellings("al"), ["al", "aI"]);
        assert_eq!((spellings(&"l".repeat(8)).len(), spellings(&"l".repeat(9)).len()), (256, 256));
    }
}
