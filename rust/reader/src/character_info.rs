//! The game's window "Character Info", which the button SELLER INFO of a player's shop opens: whether it shows the name of that shop's seller. The game cuts a long
//! name off in the shop, and this window has more room for it. Python has no such reader.
//!
//! **A name is given only where it is proved** to be the seller's: it is whole in this window, agrees with every pixel that is known of the name in the shop, and
//! enough of its letters are whole there. Otherwise one word says what is wrong, and the name of another player, whose window happens to be open, stays here.
//!
//! **How the window is found.** Most of its frame is that of other windows too, since the game draws them alike. Only these are its own: the title, the lower right
//! corner, and the left and the right edge as far as the rim of the panel inside is seen with them. Where the window is, two corners at its width or height from each
//! other tell, or one corner and the title. Its own parts alone say that it is there, and not where: then nothing is read.
//!
//! It is looked for only where a player's shop is in the same picture, so that it costs nothing in all others.

use std::sync::LazyLock;

use picture::{Area, Finder, LetterSet, Mask, Pixels, View, marked};
use types::{CharacterInfo, Reading, Value};

use crate::name_box::{Fit, NameBox};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::player_shop::{self, whole_part};
use crate::tables::templates;

/// The name of the panel, of its reader and of its value.
pub const NAME: &str = "character_info";

/// The window's width and height.
pub(crate) const WINDOW: (i64, i64) = (316, 179);
/// The line with the name: its row, column, height and width. The name stands in the middle of it.
const LINE: Area = Area { top: 130, left: 12, height: 11, width: 106 };
/// The line's ground in each row: the darkest and the lightest grey that was measured. One step more is taken as ground too.
const GROUND: [(u8, u8); LINE.height] = [(135, 136), (134, 135), (132, 133), (130, 131), (127, 128), (124, 126), (122, 123), (118, 119), (115, 116), (114, 115), (112, 114)];
const WHITE: [u8; 3] = [255; 3];
/// The dark line of the frame, which lies one pixel within its white rim.
const DARK: [u8; 3] = [158, 123, 91];
const SIDE: usize = 8;
/// The title's row in the window is not known better than that it stands in so many rows at its top.
const TITLE_ROWS: i64 = 30;
/// So many rows of an edge are one of this window's. In fewer the edges of others can look the same.
const EDGE_ROWS: usize = 4;

/// Whether the window is read from this kind of picture. It is measured on Windows alone. In a Mac's pictures and in a browser's it is not looked for, and no shop says
/// that its button would help. The letters decide: a player who sets those of Windows by hand on a Mac says that the pictures look as they do there.
pub(crate) fn is_read(context: &Context) -> bool {
    !context.browser && context.letters == LetterSet::Windows
}

/// The four corners, from the upper left one to the lower right one.
const CORNERS: [Corner; 4] = [
    Corner { at: (0, 0), dark: (4, 1), behind: [0b0000_0111, 0b0000_0001, 0b0000_0001, 0, 0, 0, 0, 0] },
    Corner { at: (WINDOW.0 - SIDE as i64, 0), dark: (4, 6), behind: [0b1110_0000, 0b1000_0000, 0b1000_0000, 0, 0, 0, 0, 0] },
    Corner { at: (0, WINDOW.1 - SIDE as i64), dark: (0, 1), behind: [0, 0, 0, 0, 0, 0b0000_0001, 0b0000_0001, 0b0000_0111] },
    Corner { at: (WINDOW.0 - SIDE as i64, WINDOW.1 - SIDE as i64), dark: (0, 6), behind: [0b0000_0001, 0b0000_0001, 0, 0, 0, 0b1000_0000, 0b1000_0000, 0b1110_0000] },
];
const LOWER_RIGHT: usize = 3;

struct Corner {
    /// Its column and row in the window.
    at: (i64, i64),
    /// The row and the column of a pixel in it on that dark line, with a white one on its outer side, by which it is looked for.
    dark: (usize, usize),
    /// The pixels of each row that are not compared, the first one lowest: those in which the game shows behind the round corner, and in the lower right one two of
    /// the button SHOW PET INFO, which is grey or orange.
    behind: [u8; SIDE],
}

/// The pieces of the file, one below the other: the title, the corners, and the two edges.
pub(crate) struct Pieces {
    pub(crate) title: Pixels,
    pub(crate) corners: [Pixels; 4],
    left: Pixels,
    right: Pixels,
}

pub(crate) static PIECES: LazyLock<Pieces> = LazyLock::new(|| {
    let file = templates::CHARACTER_INFO.colours();
    let piece = |top: usize, height: usize, width: usize| file.view().cut(Area { top, left: 0, height, width }).copied();
    Pieces { title: piece(0, 9, 80), corners: [0, 1, 2, 3].map(|which| piece(9 + SIDE * which, SIDE, SIDE)), left: piece(41, 40, SIDE), right: piece(81, 40, SIDE) }
});
static TITLE: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(PIECES.title.clone(), None));

/// Whether a pixel of a corner is the game's behind the window, or the button's in it.
pub(crate) fn is_behind(which: usize, row: usize, column: usize) -> bool {
    CORNERS.get(which).and_then(|corner| corner.behind.get(row)).is_some_and(|row| row >> column & 1 == 1)
}

/// What of such a window is in a picture. Places are a column and a row.
#[derive(Debug, Default)]
struct Seen {
    titles: Vec<(i64, i64)>,
    corners: [Vec<(i64, i64)>; 4],
    left: Vec<(i64, i64)>,
    right: Vec<(i64, i64)>,
}

impl Seen {
    fn of(whole: View) -> Result<Self, Fault> {
        let title = TITLE.as_ref().ok_or(Fault("the title's picture is of no use"))?;
        let mut seen = Self { titles: title.places(whole).into_iter().map(|place| (place.left as i64, place.top as i64)).collect(), ..Self::default() };
        for (y, row) in whole.rows().enumerate() {
            for (x, pair) in row.array_windows::<2>().enumerate() {
                match *pair {
                    [WHITE, DARK] => {
                        seen.corner(whole, 0, (x + 1, y));
                        seen.corner(whole, 2, (x + 1, y));
                        let edge = whole_part(whole, Area { top: y, left: x, height: EDGE_ROWS, width: SIDE });
                        if edge.is_some_and(|edge| is_in(edge, &PIECES.left)) {
                            seen.left.push((x as i64, y as i64));
                        }
                    }
                    [DARK, WHITE] => {
                        seen.corner(whole, 1, (x, y));
                        seen.corner(whole, LOWER_RIGHT, (x, y));
                        let left = (x + 2).checked_sub(SIDE);
                        let edge = left.and_then(|left| whole_part(whole, Area { top: y, left, height: EDGE_ROWS, width: SIDE }));
                        if edge.is_some_and(|edge| is_in(edge, &PIECES.right)) {
                            seen.right.push((x as i64 + 2 - SIDE as i64, y as i64));
                        }
                    }
                    _ => {}
                }
            }
        }
        Ok(seen)
    }

    /// Notes this corner where its dark pixel is at this column and row.
    fn corner(&mut self, whole: View, which: usize, (x, y): (usize, usize)) {
        let (Some(corner), Some(drawn), Some(places)) = (CORNERS.get(which), PIECES.corners.get(which), self.corners.get_mut(which)) else { return };
        let (Some(top), Some(left)) = (y.checked_sub(corner.dark.0), x.checked_sub(corner.dark.1)) else { return };
        let Some(part) = whole_part(whole, Area { top, left, height: SIDE, width: SIDE }) else { return };
        let same = |row: usize| part.row(row).iter().zip(drawn.view().row(row)).enumerate().all(|(column, (seen, drawn))| seen == drawn || is_behind(which, row, column));
        if (0..SIDE).all(same) {
            places.push((left as i64, top as i64));
        }
    }

    /// The parts that no other window has, each as an area.
    fn own(&self) -> impl Iterator<Item = (i64, i64, i64, i64)> {
        let sized = |places: &[(i64, i64)], width: usize, height: usize| places.iter().map(move |(x, y)| (*x, *y, width as i64, height as i64)).collect::<Vec<_>>();
        let title = PIECES.title.view();
        let [.., lower_right] = &self.corners;
        [sized(&self.titles, title.width(), title.height()), sized(lower_right, SIDE, SIDE), sized(&self.left, SIDE, EDGE_ROWS), sized(&self.right, SIDE, EDGE_ROWS)]
            .into_iter()
            .flatten()
    }

    /// Whether this part, which no other window has, is one of the window with this corner.
    fn belongs(&self, (x, y, width, height): (i64, i64, i64, i64), window: (i64, i64)) -> bool {
        let (across, down) = (x - window.0, y - window.1);
        let inside = across >= 0 && down >= 0 && across + width <= WINDOW.0 && down + height <= WINDOW.1;
        let in_its_column = height != EDGE_ROWS as i64 || across == if self.left.contains(&(x, y)) { 0 } else { WINDOW.0 - SIDE as i64 };
        let is_the_corner = !self.corners.last().is_some_and(|corners| corners.contains(&(x, y))) || CORNERS.last().is_some_and(|corner| corner.at == (across, down));
        inside && in_its_column && is_the_corner
    }

    /// Where such a window is by two of its corners, or by one and the title.
    fn windows(&self) -> Vec<(i64, i64)> {
        let mut by_corners: Vec<(i64, i64)> =
            CORNERS.iter().zip(&self.corners).flat_map(|(corner, places)| places.iter().map(|(x, y)| (x - corner.at.0, y - corner.at.1))).collect();
        by_corners.sort_unstable();
        let titled = |(x, y): (i64, i64)| self.titles.iter().any(|(left, top)| (0..TITLE_ROWS).contains(&(top - y)) && (0..WINDOW.0 - 80).contains(&(left - x)));
        let mut found: Vec<(i64, i64)> = by_corners
            .chunk_by(|one, other| one == other)
            .filter_map(|same| Some((same.len(), *same.first()?)))
            .filter(|(corners, place)| *corners > 1 || titled(*place))
            .map(|(_, place)| place)
            .collect();
        found.dedup();
        found
    }
}

/// Whether these rows of an edge are some rows of this window's.
fn is_in(edge: View, drawn: &Pixels) -> bool {
    (0..=drawn.height() - edge.height()).any(|from| (0..edge.height()).all(|row| edge.row(row) == drawn.view().row(from + row)))
}

/// What a picture shows of the window.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Shown {
    Nothing,
    /// One whole window, with its corner here.
    Whole(PanelPlace),
    /// A part of one, a window that the picture's edge cuts off, or more than one. A place in it.
    Part(PanelPlace),
}

fn shown(whole: View) -> Result<Shown, Fault> {
    let seen = Seen::of(whole)?;
    let windows = seen.windows();
    let place = |(x, y): (i64, i64)| PanelPlace { x: x.max(0), y: y.max(0) };
    if let [(x, y)] = windows[..]
        && seen.titles.len() <= 1
        && seen.own().all(|part| seen.belongs(part, (x, y)))
    {
        let inside = x >= 0 && y >= 0 && x + WINDOW.0 <= whole.width() as i64 && y + WINDOW.1 <= whole.height() as i64;
        return Ok(if inside { Shown::Whole(PanelPlace { x, y }) } else { Shown::Part(place((x, y))) });
    }
    let first = windows.first().copied().or_else(|| seen.own().next().map(|(x, y, ..)| (x, y)));
    Ok(first.map_or(Shown::Nothing, |first| Shown::Part(place(first))))
}

pub struct CharacterInfoWindow;

impl Panel for CharacterInfoWindow {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        if !is_read(context) || shop_in(context).is_none() {
            return Err(NotFound::because("not_open"));
        }
        match shown(context.whole)? {
            Shown::Nothing => Err(NotFound::because("not_open")),
            Shown::Whole(place) | Shown::Part(place) => Ok(place),
        }
    }

    fn only_when_needed(&self) -> bool {
        true
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&CharacterInfoReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet(NAME)] }
    }
}

/// Where the player's shop is in the same picture. The shop's own panel is looked for before this one.
fn shop_in(context: &Context) -> Option<PanelPlace> {
    context.shop.get().now.unwrap_or_else(|| player_shop::PlayerShopWindow.locate(context).ok())
}

struct CharacterInfoReader;

impl Reader for CharacterInfoReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: WINDOW.0, height: WINDOW.1, cut: true }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let (seller, answer) = match shown(context.whole)? {
            Shown::Whole(_) => compared(area, context)?,
            Shown::Nothing | Shown::Part(_) => (None, "in_part"),
        };
        Ok(vec![Reading::of(Value::CharacterInfo(CharacterInfo { seller, answer: answer.into() }))])
    }
}

/// The name in this window where it is the seller's of the shop in sight, and otherwise why it is not given.
fn compared(window: View, context: &Context) -> Result<(Option<String>, &'static str), Fault> {
    const NOT_ENOUGH: (Option<String>, &str) = (None, "not_enough");
    let Some((white, ground)) = name_line(window) else { return Ok(NOT_ENOUGH) };
    let (Some(name), _) = player_shop::centred(&white, &ground, context)? else { return Ok(NOT_ENOUGH) };
    let Some(shop) = shop_in(context) else { return Ok(NOT_ENOUGH) };
    let (Ok(left), Ok(top)) = (usize::try_from(shop.x), usize::try_from(shop.y)) else { return Ok(NOT_ENOUGH) };
    let shop = context.whole.cut(Area { top, left, height: context.whole.height(), width: context.whole.width() });
    let Some((white, ground)) = player_shop::seller_line(shop, context) else { return Ok(NOT_ENOUGH) };
    Ok(match NameBox::of(white.view(), ground.view()).fit(&name, context.letters) {
        Some(Fit::Same) => (Some(name), "same"),
        Some(Fit::Another) => (None, "other"),
        Some(Fit::NotEnough) | None => NOT_ENOUGH,
    })
}

/// The white pixels of the name's line, and those of its ground.
pub(crate) fn name_line(window: View) -> Option<(Mask, Mask)> {
    let line = whole_part(window, LINE)?;
    let ground = Mask::by_rows(LINE.height, LINE.width, |row, into| {
        let (dark, light) = GROUND.get(row).copied().unwrap_or_default();
        let is_ground = |[blue, green, red]: [u8; 3]| blue == green && green == red && (dark.saturating_sub(1)..=light.saturating_add(1)).contains(&blue);
        into.iter_mut().zip(line.row(row)).for_each(|(made, pixel)| *made = [if is_ground(*pixel) { 255 } else { 0 }]);
    });
    Some((marked(line, |pixel| *pixel == WHITE), ground))
}

// For a picture that somebody else gets. It comes from a browser, whose colours are only near the game's, so the window is looked for by itself there, on every
// computer. Where a part is seen and not where its window is, all of the picture is given where that window can be. The lower right corner and the right edge alone
// say nothing there: in near colours those of other windows look the same. No name stands near them.

/// How far a pixel may be from the game's, in each channel, and one pixel of how many of a part may be further off, beside two. The left edges of other windows are
/// further off in one of 8.
const NEAR: u8 = 30;
const ONE_OF: usize = 16;
/// The rows of the left edge that are compared there.
const NEAR_EDGE_ROWS: usize = 8;

/// Every place, as column, row, width and height, where such a window is or can be.
pub(crate) fn near_windows(whole: View) -> Vec<(i64, i64, i64, i64)> {
    let every = |_: usize, _: usize| true;
    let edge = PIECES.left.view().cut(Area { top: 0, left: 0, height: NEAR_EDGE_ROWS, width: SIDE }); // its rows are all the same
    let mut which = 0..CORNERS.len();
    let seen = Seen {
        titles: near_places(whole, PIECES.title.view(), &every),
        corners: PIECES.corners.each_ref().map(|drawn| {
            let its = which.next().unwrap_or_default();
            near_places(whole, drawn.view(), &|row, column| !is_behind(its, row, column))
        }),
        left: near_places(whole, edge, &every),
        right: Vec::new(),
    };
    let (width, height) = WINDOW;
    let title = PIECES.title.width() as i64;
    let known = seen.windows();
    let elsewhere = |place: &&(i64, i64)| !known.iter().any(|(x, y)| (*x..x + width).contains(&place.0) && (*y..y + height).contains(&place.1));
    let by_title = seen.titles.iter().filter(elsewhere).map(|(x, y)| (x + title - width, y - TITLE_ROWS, 2 * width - title, height + TITLE_ROWS));
    let by_edge = seen.left.iter().filter(elsewhere).map(|(x, y)| (*x, y + NEAR_EDGE_ROWS as i64 - height, width, 2 * height - NEAR_EDGE_ROWS as i64));
    let mut found: Vec<_> = known.iter().map(|(x, y)| (*x, *y, width, height)).chain(by_title).chain(by_edge).collect();
    found.sort_unstable();
    found.dedup();
    found
}

/// Where the picture is as near this piece, compared in the pixels that count.
fn near_places(whole: View, drawn: View, counts: &dyn Fn(usize, usize) -> bool) -> Vec<(i64, i64)> {
    let every = drawn.rows().enumerate().flat_map(|(row, pixels)| pixels.iter().enumerate().map(move |(column, pixel)| (row, column, *pixel)));
    let (white, others): (Vec<_>, Vec<_>) = every.filter(|(row, column, _)| counts(*row, *column)).partition(|(.., pixel)| *pixel == WHITE);
    // One of each in turn, so that a place on one colour is soon passed over
    let longest = white.len().max(others.len());
    let its: Vec<(usize, usize, [u8; 3])> = (0..longest).flat_map(|at| [others.get(at), white.get(at)]).flatten().copied().collect();
    let tops = 0..(whole.height() + 1).saturating_sub(drawn.height());
    let lefts = 0..(whole.width() + 1).saturating_sub(drawn.width());
    let is_near = |top: usize, left: usize| {
        let mut further = 0;
        its.iter().enumerate().all(|(before, (row, column, drawn))| {
            let seen = whole.row(top + row).get(left + column);
            further += usize::from(!seen.is_some_and(|seen| seen.iter().zip(drawn).all(|(one, other)| one.abs_diff(*other) <= NEAR)));
            further <= 2 + before / ONE_OF
        })
    };
    tops.flat_map(|top| lefts.clone().map(move |left| (top, left))).filter(|(top, left)| is_near(*top, *left)).map(|(top, left)| (left as i64, top as i64)).collect()
}

/// Steps from inside this reader, for the counts over recordings alone.
pub mod proof {
    use super::*;

    /// Of the shop's line and of the window's: the letters that are whole, and how many pixels are known in each column. None where the picture's edge cuts a line off.
    pub type Known = Option<(usize, Vec<u32>)>;

    /// Where a picture for somebody else is covered for this window.
    pub fn near_windows(whole: View) -> Vec<(i64, i64, i64, i64)> {
        super::near_windows(whole)
    }

    /// What is known of the name in the shop and in the window, where both are in the picture. Without the name.
    pub fn known(whole: View, context: &Context) -> Result<Option<[Known; 2]>, Fault> {
        let (Some(shop), Shown::Whole(window)) = (shop_in(context), shown(whole)?) else { return Ok(None) };
        let at =
            |place: PanelPlace| Some(whole.cut(Area { top: usize::try_from(place.y).ok()?, left: usize::try_from(place.x).ok()?, height: whole.height(), width: whole.width() }));
        let told = |line: Option<(Mask, Mask)>| {
            let line = line.map(|(white, ground)| NameBox::of(white.view(), ground.view()))?;
            Some((line.whole_letters(context.letters).len(), line.known_columns()))
        };
        Ok(Some([told(at(shop).and_then(|shop| player_shop::seller_line(shop, context))), told(at(window).and_then(name_line))]))
    }
}
