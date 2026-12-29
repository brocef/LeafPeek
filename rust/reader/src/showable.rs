//! Which parts of a picture of the game may be shown to somebody else, and which hold other players' names (docs/design.md, section 12.5, "A picture for
//! somebody else"). Follows `leafpeek/host/showable.py`.
//!
//! It is a list of what may be shown, not of what must be hidden: everything else is covered, so a name that nobody thought of is covered too. The panels
//! are looked for in the picture itself, not taken from what the engine read. **Where it is not sure, it covers.**
//!
//! Of each panel only the pieces are shown whose own pixels prove that nothing lies over them. What is `hidden` is for the player's frame, which shows the
//! rest of the picture: the names whose place LeafPeek knows.
//!
//! All numbers are pixels of the interface, as x, y, width and height from the panel's place.

use std::cell::Cell;
use std::collections::BTreeSet;
use std::sync::LazyLock;

use picture::{Area, Grid, LetterSet, Pixels, View, any, eroded, halved, marked};

use crate::analysis::{ALL, locate};
use crate::panels::{Context, FAILED, PanelPlace};
use crate::scale::{Source, decided_start};
use crate::tables::templates;
use crate::{character_info, descriptions, inventory, player_shop, shop, status_bar};

pub type Rect = (i64, i64, i64, i64);

/// The one colour of all that is covered: no text, no empty slot and no description's box has it.
pub const COVER: [u8; 3] = [120; 3];

const SHOP_ROWS: Rect = (5, 154, 224, 242);
const SHOP_COIN: Rect = (110, 132, 14, 18);
/// Where in each window no name of its own stands.
pub const SHOWN: [(&str, &[Rect]); 4] = [
    // The badge, by which the bar and the double size are found; the level; the job; HP, MP and EXP with their labels
    (status_bar::NAME, &[(0, 0, 27, 13), (33, 0, 34, 13), (67, -6, 128, 11), (207, -7, 107, 12), (316, -7, 109, 12), (428, -7, 129, 12)]),
    (player_shop::NAME, &[SHOP_COIN, SHOP_ROWS]),
    (shop::NAME, &[(0, 0, 461, 376)]),
    (inventory::NAME, &[(0, 0, 174, 276), (180, 44, 14, 206)]),
];

/// The window of a player's shop, and how much more is covered around it, since a browser mixes neighbours' colours.
const SHOP_WINDOW: Rect = (0, 0, 523, 406);
const MARGIN: i64 = 4;
/// Its letters are in rows 8 to 18. The job's part, which is shown, ends above it, and the level's beside it.
const CHARACTER_NAME: Rect = (67, 6, 130, 15);

/// The shop's coin is looked for more loosely to cover than to read, since from a Mac at normal size the shop does not read, and its names are there all
/// the same. The mean squared difference per value.
const ANY_COIN: f64 = 1000.0;
/// How near the second mark of a shop's window must be: an arrow of the scroll bar, or so many of the tabs.
const NEAR_ARROW: f64 = 400.0;
const NEAR_TAB: u8 = 40;
const FEWEST_TABS: usize = 4;

/// The line with the name of an item's maker stands above the item's name, in a box that begins as much higher.
const MAKER_ABOVE: i64 = (descriptions::ABOVE_NAME + descriptions::OWNER) as i64;
const MAKER_MARGIN: i64 = 6;
/// Where is looked for that box, from the box's left edge and the name's top, and how little of its colours says that there is none.
const MAKER_LOOK: Rect = (4, -34, 216, 18);
const NO_BOX: f64 = 0.15;
const WIDEST: i64 = descriptions::WIDEST as i64;
/// More than any description has below its name.
const BOX_HEIGHT: i64 = 420;
/// So many columns and rows in the box's own colours, without a letter between, are a box.
const STRIP: (usize, usize) = (60, 6);

/// Where the 2 x 2 blocks of a doubled interface can start: row, column.
const STARTS: [(usize, usize); 4] = [(0, 0), (1, 0), (0, 1), (1, 1)];

/// The pieces of a panel, by its name and its place, that lie in plain view: `leafpeek.host.plain_view.pieces`.
pub type Pieces<'a> = &'a dyn Fn(&str, PanelPlace, &Context) -> Vec<Rect>;

/// Places in the picture's own pixels, cut at its edges. What is in `hidden` is covered last, over everything else, so its order says nothing.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Showable {
    pub shown: Vec<Rect>,
    pub hidden: Vec<Rect>,
}

/// What of this picture of a browser's share may be shown. None when a panel could not be looked for, or when more places look like a description than
/// the game draws: then nothing is known of the picture, and nobody should get it. Follows `showable`.
pub fn showable(pixels: &Pixels, letters: LetterSet, pieces: Pieces) -> Option<Showable> {
    let decided = decided_start(pixels, true);
    let whole = decided.pixels.view();
    let (pointer, refused) = (Cell::new(None), Cell::new(None));
    let context = Context { browser: true, letters, whole, start: decided.start, kept: None, pointer: &pointer, refused: &refused, shop: &Cell::default() };
    let look = |name: &str| decided.bar.clone().filter(|_| name == status_bar::NAME);
    let places: Vec<_> = ALL.iter().map(|panel| (panel.name(), look(panel.name()).unwrap_or_else(|| locate(*panel, &context)))).collect();
    if places.iter().any(|(_, place)| place.as_ref().is_err_and(|missing| missing.reason == FAILED)) {
        return None;
    }
    let place_of = |name: &str| places.iter().find(|(own, _)| *own == name).and_then(|(_, place)| place.as_ref().ok()).copied();
    let boxes = boxes(whole)?;

    let (mut shown, mut hidden) = (Vec::new(), Vec::new());
    for (name, parts) in SHOWN {
        let Some(place) = place_of(name) else { continue };
        let its: Vec<Rect> = parts.iter().map(|part| moved(*part, place.x, place.y)).collect();
        if name == status_bar::NAME || is_its_window(name, whole, place) && !its.iter().any(|part| under_a_box(whole, *part, &boxes)) {
            shown.extend(pieces(name, place, &context));
        } else {
            hidden.extend(its);
        }
    }
    hidden.extend(boxes.iter().filter_map(|one| maker(whole, one)));
    let mut shops = shops(whole);
    if let Some(found) = place_of(player_shop::NAME) {
        // The same window can be a pixel off by the looser search.
        shops.retain(|(x, y)| (x - found.x).abs().max((y - found.y).abs()) > 2);
        hidden.extend(around(SHOP_WINDOW, &[SHOP_COIN, SHOP_ROWS]).into_iter().map(|part| moved(part, found.x, found.y)));
    }
    hidden.extend(shop_windows(&shops));
    hidden.extend(character_windows(whole));
    let bar = place_of(status_bar::NAME);
    hidden.extend(bar.map(|bar| moved(CHARACTER_NAME, bar.x, bar.y)));

    let picture = |parts: Vec<Rect>| parts.into_iter().filter_map(|part| in_the_picture(part, decided.start, pixels)).collect::<Vec<_>>();
    let (shown, mut hidden) = (picture(shown), picture(hidden));
    if bar.is_none() {
        hidden.extend(where_the_size_is_not_known(pixels));
    }
    Some(Showable { shown, hidden })
}

/// What is covered without the status bar, by which the interface's size is told: the character's name where the bar usually is, and players' shops, both
/// at either size.
fn where_the_size_is_not_known(pixels: &Pixels) -> Vec<Rect> {
    let name = |source: Source| {
        let (x, y) = status_bar::expected_place(source);
        moved(CHARACTER_NAME, x, y)
    };
    let mut found: Vec<Rect> = in_the_picture(name(Source::Whole(pixels.view())), None, pixels).into_iter().collect();
    if pixels.height() < 1440 {
        return found;
    }
    for (down, across) in STARTS {
        let blocks = |length: usize, start: usize| length.saturating_sub(start) / 2 * 2;
        let half = halved(pixels.view().cut(Area { top: down, left: across, height: blocks(pixels.height(), down), width: blocks(pixels.width(), across) }));
        let parts = [name(Source::Whole(half.view()))].into_iter().chain(shop_windows(&shops(half.view()))).chain(character_windows(half.view()));
        found.extend(parts.filter_map(|part| in_the_picture(part, Some((down, across)), pixels)));
    }
    found
}

/// Whether a second mark says so too, for the two shops, which are found by their coin alone. Follows `_is_its_window`.
fn is_its_window(name: &str, whole: View, place: PanelPlace) -> bool {
    match name {
        player_shop::NAME => [player_shop::ARROWS.0, player_shop::ARROWS.1].into_iter().any(|top| {
            let (left, _, width, _) = player_shop::TRACK;
            let part = piece(whole, (place.x + left as i64, place.y + top as i64, width as i64, player_shop::ARROW as i64));
            ARROWS.iter().flatten().any(|look| off(part, look.view()).is_some_and(|off| off <= NEAR_ARROW))
        }),
        shop::NAME => {
            let columns = shop::TABS.iter().map(|(_, x)| *x).chain([shop::ALL, shop::BUY_BACK]);
            let points = columns.filter_map(|x| piece(whole, (place.x + x as i64, place.y + shop::TAB_ROW as i64, 1, 1)).pixel(0, 0));
            let near = |point: [u8; 3], colour: [u8; 3]| point.iter().zip(colour).all(|(one, other)| one.abs_diff(other) <= NEAR_TAB);
            points.filter(|point| near(*point, shop::CHOSEN) || near(*point, shop::NOT_CHOSEN)).count() >= FEWEST_TABS
        }
        _ => true,
    }
}

/// The upper and the lower arrow of a list that can scroll, then those of one that cannot. Follows `leafpeek.builtin.player_shop._arrows`.
static ARROWS: LazyLock<[[Pixels; 2]; 2]> = LazyLock::new(|| {
    [templates::PLAYER_SHOP_ARROWS, templates::PLAYER_SHOP_ARROWS_GREY].map(|picture| {
        let both = picture.colours();
        [0, player_shop::ARROW].map(|top| both.view().cut(Area { top, left: 0, height: player_shop::ARROW, width: both.width() }).copied())
    })
});

/// The corner of every window that can be a player's shop: by its coin, or where something lies over that, by both arrows of its scroll bar. In the order
/// of their columns, where Python has none.
fn shops(whole: View) -> BTreeSet<(i64, i64)> {
    let mut found = by_coin(whole);
    found.extend(by_arrows(whole));
    found
}

fn shop_windows(shops: &BTreeSet<(i64, i64)>) -> Vec<Rect> {
    shops.iter().flat_map(|(x, y)| around(SHOP_WINDOW, &[]).into_iter().map(|part| moved(part, *x, *y))).collect()
}

/// Every window "Character Info", which shows a player's name and can lie over a shop's rows, with the margin round it. Python has nothing of this kind.
fn character_windows(whole: View) -> Vec<Rect> {
    character_info::near_windows(whole).into_iter().flat_map(|window| around(window, &[])).collect()
}

/// Other lists have the same arrows, but not as far apart. Python first looks at the green alone, to be quicker; what then counts is the same. Follows
/// `_by_arrows`.
fn by_arrows(whole: View) -> BTreeSet<(i64, i64)> {
    let ((left, _, width, _), (first, second), high) = (player_shop::TRACK, player_shop::ARROWS, player_shop::ARROW);
    let apart = second - first;
    if whole.height() < apart + high || whole.width() < width {
        return BTreeSet::new();
    }
    let looks = |top: usize, x: usize, which: usize| {
        let part = whole.cut(Area { top, left: x, height: high, width });
        ARROWS.iter().filter_map(|pair| pair.get(which)).any(|look| off_below(part, look.view(), NEAR_ARROW).is_some())
    };
    let places = (0..=whole.height() - apart - high).flat_map(|y| (0..=whole.width() - width).map(move |x| (x, y)));
    places.filter(|(x, y)| looks(*y, *x, 0) && looks(y + apart, *x, 1)).map(|(x, y)| (x as i64 - left as i64, y as i64 - first as i64)).collect()
}

/// Where the shop's coin can be: the best place of its neighbourhood, and no more like the coin of the game's own shop. Follows `_by_coin`.
fn by_coin(whole: View) -> BTreeSet<(i64, i64)> {
    let (coin, other) = (templates::PLAYER_SHOP.colours(), templates::SHOP.colours());
    let (coin, other) = (coin.view(), other.view());
    if whole.height() < coin.height() || whole.width() < coin.width() {
        return BTreeSet::new();
    }
    let (rows, columns) = (whole.height() - coin.height() + 1, whole.width() - coin.width() + 1);
    // What is not below the limit counts as endlessly far away: it can never be the better one of two.
    let offs = Grid::made(rows, columns, |top, left| {
        let part = whole.cut(Area { top, left, height: coin.height(), width: coin.width() });
        off_below(part, coin, ANY_COIN).filter(|off| *off < ANY_COIN).unwrap_or(f64::INFINITY)
    });
    let mut found = BTreeSet::new();
    for (y, row) in offs.rows().enumerate() {
        for (x, off) in row.iter().enumerate().filter(|(_, off)| off.is_finite()) {
            let near = (y.saturating_sub(2)..=y + 2).flat_map(|row| (x.saturating_sub(2)..=x + 2).map(move |column| (row, column)));
            let best = near.filter_map(|(row, column)| offs.at(row, column)).all(|near| *off <= near);
            if best && *off <= as_other(whole, x as i64, y as i64, other) {
                found.insert((x as i64 - player_shop::COIN.0 as i64, y as i64 - player_shop::COIN.1 as i64));
            }
        }
    }
    found
}

/// How near the coin of the game's own shop comes, up to 3 pixels from here.
fn as_other(whole: View, x: i64, y: i64, other: View) -> f64 {
    let around = piece(whole, (x - 3, y - 3, other.width() as i64 + 6, other.height() as i64 + 6));
    let places = |length: usize, own: usize| 0..(length + 1).saturating_sub(own);
    let tops = places(around.height(), other.height()).flat_map(|top| places(around.width(), other.width()).map(move |left| (top, left)));
    tops.filter_map(|(top, left)| off(around.cut(Area { top, left, height: other.height(), width: other.width() }), other)).fold(f64::INFINITY, f64::min)
}

/// A description: its left edge, and the first and the last row in which its name can begin.
struct Box {
    left: i64,
    first: i64,
    last: i64,
}

/// Every description, by its dot, or by its white line where the dot is not seen. None when the search gives up. Follows `_descriptions`.
fn boxes(whole: View) -> Option<Vec<Box>> {
    let (dots, lines) = (descriptions::dots(whole, true), descriptions::near_line_boxes(whole)?);
    let (left, top) = descriptions::DOT_AT;
    let by_dot = dots.iter().map(|(x, y)| Box { left: *x as i64 - left as i64, first: *y as i64 - top as i64, last: *y as i64 - top as i64 });
    let by_line = lines.iter().filter(|(x, line)| !descriptions::has_its_dot(*x, *line, &dots));
    let by_line = by_line.map(|(x, line)| Box { left: *x as i64, first: *line as i64 - descriptions::LINE.end as i64, last: *line as i64 - descriptions::LINE.start as i64 });
    Some(by_dot.chain(by_line).collect())
}

/// What is covered for the maker's line of this box: its whole place, unless it is certain that no box is there. Follows `_maker`.
fn maker(whole: View, one: &Box) -> Option<Rect> {
    let look = piece(whole, moved(MAKER_LOOK, one.left, one.first));
    let every = look.height() * look.width();
    let its = look.rows().flatten().filter(|pixel| descriptions::tinted(**pixel, descriptions::NEAR_TINT)).count();
    if one.first == one.last && every > 0 && (its as f64 / every as f64) < NO_BOX {
        return None;
    }
    let top = one.first - MAKER_ABOVE;
    Some((one.left - MAKER_MARGIN, top, WIDEST + 2 * MAKER_MARGIN, one.last - top))
}

/// Whether a description lies over this part of a window that was not found, whose maker's line would stay. Follows `_under_a_box`.
fn under_a_box(whole: View, part: Rect, boxes: &[Box]) -> bool {
    let (x, y) = (part.0.max(0), part.1.max(0));
    let piece = piece(whole, part);
    let (wide, high) = STRIP;
    if piece.height() < high || piece.width() < wide {
        return false;
    }
    let mut its = marked(piece, |pixel| descriptions::tinted(*pixel, descriptions::NEAR_TINT));
    for one in boxes {
        let inside = |end: i64, start: i64| (end - start).max(0) as usize;
        let (left, right) = (inside(one.left - MAKER_MARGIN, x), inside(one.left + WIDEST + MAKER_MARGIN, x).min(its.width()));
        for row in inside(one.first - MAKER_ABOVE, y)..inside(one.last + BOX_HEIGHT, y).min(its.height()) {
            if let Some(known) = its.row_mut(row).get_mut(left..right) {
                known.fill([0]);
            }
        }
    }
    any(eroded(its.view(), high, wide, false).view())
}

fn squares(one: &[[u8; 3]], other: &[[u8; 3]]) -> u32 {
    one.as_flattened().iter().zip(other.as_flattened()).map(|(one, other)| u32::from(one.abs_diff(*other)).pow(2)).sum()
}

/// The mean squared difference per value, of two pictures of one size. Follows `_off`.
fn off(part: View, look: View) -> Option<f64> {
    off_below(part, look, f64::INFINITY)
}

/// The same when it is at most `limit`. It gives up at the row where that can no longer be.
fn off_below(part: View, look: View, limit: f64) -> Option<f64> {
    if (part.height(), part.width()) != (look.height(), look.width()) {
        return None;
    }
    let values = (3 * look.height() * look.width()) as f64;
    let mut sum = 0_u32;
    for (one, other) in part.rows().zip(look.rows()) {
        sum += squares(one, other);
        if f64::from(sum) / values > limit {
            return None;
        }
    }
    Some(f64::from(sum) / values)
}

/// This part of the picture, as far as it lies in it.
fn piece(whole: View<'_>, (x, y, width, height): Rect) -> View<'_> {
    let along = |start: i64, length: i64| (start.max(0) as usize, ((start + length).max(0) - start.max(0)).max(0) as usize);
    let ((left, width), (top, height)) = (along(x, width), along(y, height));
    whole.cut(Area { top, left, height, width })
}

fn moved((left, top, width, height): Rect, x: i64, y: i64) -> Rect {
    (left + x, top + y, width, height)
}

/// The window and MARGIN around it, without the holes. Follows `_around`.
fn around((x, y, width, height): Rect, holes: &[Rect]) -> Vec<Rect> {
    let (left, top, right, bottom) = (x - MARGIN, y - MARGIN, x + width + MARGIN, y + height + MARGIN);
    let rows: BTreeSet<i64> = [top, bottom].into_iter().chain(holes.iter().flat_map(|(_, at, _, high)| [*at, at + high])).collect();
    let mut holes = holes.to_vec();
    holes.sort_unstable();
    let mut parts = Vec::new();
    for (above, below) in rows.iter().zip(rows.iter().skip(1)) {
        let mut start = left;
        for (at, _, wide, _) in holes.iter().filter(|(_, at, _, high)| at <= above && *below <= at + high) {
            parts.push((start, *above, at - start, below - above));
            start = at + wide;
        }
        parts.push((start, *above, right - start, below - above));
    }
    parts.retain(|(_, _, width, _)| *width > 0);
    parts
}

/// A part of the interface in the picture's own pixels, cut at its edges; None when nothing of it is in the picture. `start`: where the blocks of a
/// doubled interface begin. Follows `_in_the_picture`.
fn in_the_picture((x, y, width, height): Rect, start: Option<(usize, usize)>, pixels: &Pixels) -> Option<Rect> {
    let (scale, down, across) = start.map_or((1, 0, 0), |(down, across)| (2, down as i64, across as i64));
    let (left, top) = ((scale * x + across).max(0), (scale * y + down).max(0));
    let right = (scale * (x + width) + across).min(pixels.width() as i64);
    let bottom = (scale * (y + height) + down).min(pixels.height() as i64);
    (right > left && bottom > top).then_some((left, top, right - left, bottom - top))
}
