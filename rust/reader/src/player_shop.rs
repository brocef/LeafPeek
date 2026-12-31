//! A shop that a player runs, as a visitor or its owner sees it: its title, the seller's name, the visible rows and the scroll bar. Follows
//! `leafpeek/builtin/player_shop.py`, where the reasons for the rules and the numbers stand.
//!
//! The window is found by its coin. Its text is not smoothed and stands on one colour, so any other colour in a line means that something covers it. A line
//! covered only where its text can no longer be is still read, when the text itself shows that it is complete. In a browser's pictures colours are near
//! the game's, never exact; there each line is first put into its own colours, and the same rules read the copy.

use std::sync::LazyLock;

use picture::colours::{LIGHT, NO_COLOUR, light_off, restored, restored_by_rows, within};
use picture::{Area, Finder, Font, LetterError, Mask, PerSet, Pixels, ROUGH, View, any, marked};
use types::{Fact, PlayerShop, PlayerShopRow, Reading, Unread, Value};

use crate::character_info;
use crate::kept;
use crate::name_box::NameBox;
use crate::names::{FONT, item_name, shop_texts, with_capital_i};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, Reasons, ShopPlaces, ValueDefinition};
use crate::pointer;
use crate::shop_bar;
use crate::shop_rows::{self, Layout, Line, TextBox};
use crate::slots;
use crate::tables::item_pictures::{EMPTY, FINGERPRINT, Fingerprint, SIZE, farthest};
use crate::tables::items::{self, Item, Shown};
use crate::tables::templates;

// Everything here is counted from the window's corner.
/// The coin beside the mesos: its column and row.
pub(crate) const COIN: (usize, usize) = (110, 132);
/// How many rows are visible, and how far apart they are.
const ROWS: usize = 6;
const PITCH: usize = 40;
/// A row's name line begins at this row, and its price line so many below; both at this column and this wide.
const NAME_TOP: usize = 161;
pub(crate) const PRICE_BELOW: usize = 17;
const TEXT_X: usize = 42;
const TEXT_WIDTH: usize = 161;
/// The darker line down the left of the place of a row's picture, and how many rows above that place it begins.
const EDGE: [u8; 3] = [190, 201, 206];
const EDGE_ABOVE: usize = 3;
/// How far a browser's pixels may be from it.
const NEAR_EDGE: u8 = 10;
/// The first row's picture, as the inventory's slots are cut: its column and row.
const SLOT: (usize, usize) = (5, 159);
/// The first row: its column, row, width and height.
pub(crate) const ROW_PLACE: (usize, usize, usize, usize) = (5, 156, 199, 36);
/// How many rows below the window's area the pointer's hand is looked for: an item that the owner drags onto the list is drawn up and left of the hand.
const BELOW: usize = 12;
/// The title: its top, left and width. It can go on past the part read when it has ink in so many of its last columns.
const TITLE: (usize, usize, usize) = (10, 17, 493);
const TITLE_END: usize = 8;
/// The column at which the first letter's space begins: the title's, and that of a row's name line and price line.
const TITLE_PEN: i32 = 2;
const ROW_PEN: i32 = 4;
/// The last column where the first letter of a row's line can begin.
const FIRST_INK: usize = ROW_PEN as usize + 3;
/// The seller's name: its top, left and width. It is white and centred, on a blue that darkens down the line.
const SELLER: (usize, usize, usize) = (137, 13, 85);
/// A character's name has at most so many letters.
const LONGEST_NAME: usize = 12;
/// That blue in each row, as blue, green, red. Some pixels are one step off it.
const SELLER_BLUE: [[u8; 3]; 11] =
    [[86, 57, 35], [85, 56, 34], [84, 55, 33], [83, 55, 32], [82, 54, 31], [81, 53, 30], [80, 51, 28], [79, 50, 27], [77, 49, 26], [77, 48, 25], [76, 47, 24]];
/// The height of a line of text.
const LINE: usize = 11;
/// The widest run of empty columns inside any item's name.
const TEXT_GAP: usize = 7;
/// A price line has letters up to this column at least.
const PRICE_LEAST: usize = 76;
/// The scroll bar between its arrows: its column, row, width and height; and the thumb's place at the bottom of the track.
pub(crate) const TRACK: (usize, usize, usize, usize) = (204, 168, 25, 211);
const SCROLL_END: usize = TRACK.3 - 25;
/// The tops of its upper and its lower arrow, and their height.
pub(crate) const ARROWS: (usize, usize) = (154, 380);
pub(crate) const ARROW: usize = 13;
/// A row's ink and background.
pub(crate) type Colours = ([u8; 3], [u8; 3]);
const FOR_SALE: Colours = ([0; 3], [227, 217, 205]);
pub(crate) const SOLD: Colours = ([187; 3], [248, 245, 242]);
const BLACK: [u8; 3] = [0; 3];
const WHITE: [u8; 3] = [255; 3];

// How near a browser's pictures are. "Light" is brightness, the others are for each channel.
/// The coin's largest mean squared difference for each value.
const NEAR_COIN: f64 = 220.0;
const NEAR_LIGHT: f32 = 4.0;
const NEAR_INK: u8 = 24;
const NEAR_GROUND: u8 = 12;
const NEAR_SOLD_INK: u8 = 12;
const NEAR_SELLER: u8 = 20;
const NEAR_SELLER_LIGHT: f32 = 6.0;
const NEAR_SELLER_BLUE: u8 = 22;
const NEAR_SELLER_BLUE_LIGHT: f32 = 3.0;
const NEAR_BAR: u8 = 24;
const NEAR_BAR_LIGHT: f32 = 6.0;
const NEAR_ARROW: u8 = 60;
const NEAR_ARROW_LIGHT: f32 = 10.0;
/// The part of the window that is searched for the pointer's hand there: from this row on, up to this column.
const COUNTS: (usize, usize) = (150, 80);
/// A scroll's tier by its picture: a pixel is off by more than `TIER_OFF` (`TIER_OFF_SOLD` in a sold row); the nearest of the four pictures, with at most
/// `TIER_SAME` pixels off, names it when the next has `TIER_GAP` more.
const TIER_OFF: u8 = 32;
const TIER_OFF_SOLD: u8 = 12;
const TIER_SAME: usize = 72;
const TIER_GAP: usize = 40;

/// The face of the button "Open Store": its column, row, width and height. So much of the pixels that tell a look must be equal to it.
const OPEN_STORE: (usize, usize, usize, usize) = (144, 93, 75, 14);
const ENOUGH_OF_BUTTON: f64 = 0.5;
const NEAR_BUTTON: u8 = 40;
const NEAR_BUTTON_LIGHT: f32 = 8.0;

/// The button SELLER INFO: its column and row. The whole picture of it is compared, since it looks the same in every other player's shop.
const SELLER_INFO: (usize, usize) = (142, 60);

/// The name of the panel, of its reader and of the value it gives.
pub const NAME: &str = "player_shop";
/// Why the window is not found, though it is there: something hides its coin, and another mark of it still stands where it was.
pub const COIN_HIDDEN: &str = "coin_hidden";

// What is said of a row that does not read, beside whether it is covered: how far the reading came.
const READ: &str = "read";
const NOT_READ: &str = "not_read";
const NOT_KNOWN: &str = "not_known";

// A row is read from the part of the window that holds it, with the gap round it. These places are counted from that part's corner.
const PART: Area = Area { top: NAME_TOP - shop_rows::ABOVE, left: ROW_PLACE.0, height: shop_rows::HEIGHT, width: TEXT_X - ROW_PLACE.0 + TEXT_WIDTH + 1 + shop_rows::BESIDE };
const TEXT: TextBox = TextBox { left: TEXT_X - PART.left, top: NAME_TOP - PART.top, width: TEXT_WIDTH };
const LINES: [Line; 2] = [Line { down: 0, right: 0 }, Line { down: PRICE_BELOW, right: 0 }];
const LAYOUT: Layout = Layout { text: TEXT, lines: LINES, place: Area { top: ROW_PLACE.1 - PART.top, left: 0, height: ROW_PLACE.3, width: ROW_PLACE.2 } };
const NAME_LINE: Area = Area { top: TEXT.top, left: TEXT.left, height: LINE, width: TEXT_WIDTH };
const PRICE_LINE: Area = Area { top: TEXT.top + PRICE_BELOW, ..NAME_LINE };
const PICTURE: Area = Area { top: SLOT.1 - PART.top, left: SLOT.0 - PART.left, height: SIZE, width: SIZE };
const EDGE_LINE: Area = Area { top: PICTURE.top - EDGE_ABOVE, left: PICTURE.left, height: EDGE_ABOVE + SIZE, width: 1 };

impl From<LetterError> for NotFound {
    fn from(error: LetterError) -> Self {
        Fault::from(error).into()
    }
}

static COIN_FINDER: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(templates::PLAYER_SHOP.colours(), None));

pub struct PlayerShopWindow;

impl Panel for PlayerShopWindow {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let coin = COIN_FINDER.as_ref().ok_or(Fault("the coin's picture is of no use"))?;
        let found = if context.browser { coin.places_or_near(context.whole, NEAR_COIN, ROUGH) } else { coin.places(context.whole) };
        let places = context.shop.get();
        let now = if let [place] = found[..] { Some(PanelPlace { x: place.left as i64 - COIN.0 as i64, y: place.top as i64 - COIN.1 as i64 }) } else { None };
        context.shop.set(ShopPlaces { now: Some(now), ..places });
        let still_there = || found.is_empty() && places.before.is_some_and(|before| a_mark_is_at(before, context));
        now.ok_or_else(still_there).map_err(|still_there| {
            if !still_there {
                return NotFound::because("not_open");
            }
            // Of a window that is not found a plugin is told no reason, but what does not read of it
            NotFound { reason: COIN_HIDDEN, unread: vec![Unread { part: "window", code: COIN_HIDDEN, facts: Vec::new(), place: None }] }
        })
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&PlayerShopReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet(NAME)] }
    }

    /// `row`: 1 is the topmost in sight.
    fn reasons(&self) -> Reasons {
        Reasons {
            parts: &[("row", &["covered", "in_view", "perhaps_covered"]), ("window", &[COIN_HIDDEN])],
            facts: &[("row", None), ("name", Some(&[READ, NOT_READ, NOT_KNOWN])), ("price", Some(&[READ, NOT_READ])), ("count", Some(&[NOT_READ]))],
        }
    }
}

struct PlayerShopReader;

impl Reader for PlayerShopReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: 512, height: 400, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let seen = read_window(area, context)?;
        context.refused.set(seen.refused);
        Ok(vec![Reading::of(Value::PlayerShop(seen.shop)).with_unread(seen.unread)])
    }
}

/// What the window shows, the rows that do not read, and why the seller was left unread, where that is counted (`Refusals`).
#[derive(Debug, Clone, PartialEq)]
pub struct Seen {
    pub shop: PlayerShop,
    pub unread: Vec<Unread>,
    pub refused: Option<Refused>,
}

/// Why a seller's name was left unread, though nothing seems to cover it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refused {
    /// It is not centred as the game centres it, or holds a space.
    Centring,
    /// Its ink is not exactly one text of the names' letters.
    Unmatched,
}

/// The counts of sellers left unread, for the log. Either kind would leave shops unrecorded, and the counts show it; no name is kept. At most one line is
/// written in a minute; what is counted until then waits, and is written at the next reading of a shop's window after it. Follows `_Refusals`; the time
/// is handed in, and the text of the line is given back.
#[derive(Debug, Clone, Default)]
pub struct Refusals {
    centring: usize,
    unmatched: usize,
    logged: Option<f64>,
}

/// Seconds.
const LOG_EVERY: f64 = 60.0;

impl Refusals {
    /// Counts what one reading of a window refused, if anything, at this time in seconds. Gives the line to log, if one is due.
    pub fn count(&mut self, refused: Option<Refused>, now: f64) -> Option<String> {
        match refused {
            Some(Refused::Centring) => self.centring += 1,
            Some(Refused::Unmatched) => self.unmatched += 1,
            None => {}
        }
        if self.centring + self.unmatched == 0 || self.logged.is_some_and(|logged| now - logged < LOG_EVERY) {
            return None;
        }
        let Self { centring, unmatched, .. } = std::mem::replace(self, Self { logged: Some(now), ..Self::default() });
        Some(format!(
            "player shop: {} seller name(s) left unread ({centring} not centred as the game centres them or holding a space, {unmatched} matching no single text in the names font)",
            centring + unmatched
        ))
    }
}

/// Follows `read_window`. `window` is a cut-out of `context.whole`.
pub fn read_window(window: View, context: &Context) -> Result<Seen, Fault> {
    let (mut rows, mut covered, mut ends, mut in_view, mut unread) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let over = hand_over(window, context)?; // once for the window; each row gets its part
    for row in 0..ROWS {
        let part = Area { top: PART.top + row * PITCH, ..PART };
        let hand = over.as_ref().map(|over| over.view().cut(part)).filter(|hand| any(*hand));
        let given = window.cut(part);
        let key = |key: &mut kept::Key| {
            key.pixels(given);
            if let Some(hand) = hand {
                key.pixels(hand);
            }
        };
        // Six windows' rows are remembered
        let Some(mut read) = kept::answer(context, "player shop row", 36, key, || whole_row(given, hand, context))? else { break };
        let (x, y, width, height) = ROW_PLACE;
        let place = [x, y + row * PITCH, width, height].map(|number| number as i64).into();
        if let Some(found) = &mut read.row {
            found.place = Some(place);
        } else {
            let mut facts = vec![("row", Fact::Whole(row as i64 + 1))]; // 1 is the topmost in sight
            facts.extend(read.came.iter().map(|(what, how)| (*what, Fact::Word(how))));
            let code = match read.covered {
                Some(true) => "covered",
                Some(false) => "in_view",
                None => "perhaps_covered",
            };
            unread.push(Unread { part: "row", code, facts, place: Some(place) });
        }
        rows.push(read.row);
        covered.push(read.covered);
        ends.push(read.price_end_covered);
        in_view.push(read.text_in_view);
    }
    let title = title(window, context)?;
    let line = seller_line(window, context);
    let (seller, refused) = line.as_ref().map_or(Ok((None, None)), |(white, blue)| centred(white, blue, context))?;
    let left_unread = line.filter(|_| seller.is_none()).map(|(white, blue)| NameBox::of(white.view(), blue.view()));
    let (at, short) = scrolled(window, context)?;
    // An empty row shows that the list's end is visible, but not its start: a list scrolled to its end shows its last rows and then empty ones
    let last = if short || rows.len() < ROWS { Some(true) } else { at.map(|at| at == SCROLL_END) };
    let shop = PlayerShop {
        title,
        seller,
        rows,
        first_row_visible: at.map(|at| at == 0),
        last_row_visible: last,
        scroll_position: at.map(|at| at as i64),
        covered,
        price_end_covered: ends,
        text_in_view: in_view,
        own_open: own_open(window, context.browser),
        buy_item: buy_item(window, context.browser),
        seller_unread: left_unread.as_ref().map(|line| if line.is_covered() { "covered" } else { "in_view" }.into()),
        seller_letters: left_unread.map(|line| line.whole_letters(context.letters)).unwrap_or_default(),
        seller_info: character_info::is_read(context) && seller_info(window, false),
    };
    Ok(Seen { shop, unread, refused })
}

/// A place as Python writes it: column, row, width and height.
fn area_of((left, top, width, height): (usize, usize, usize, usize)) -> Area {
    Area { top, left, height, width }
}

/// The part of the window at this place, or None when the picture's edge cuts it off.
pub(crate) fn whole_part<'a>(window: View<'a>, area: Area) -> Option<View<'a>> {
    let part = window.cut(area);
    ((part.height(), part.width()) == (area.height, area.width)).then_some(part)
}

/// Each pixel of a picture with the one that lies there in another of the same size.
fn beside<'a>(one: View<'a>, other: View<'a>) -> impl Iterator<Item = ([u8; 3], [u8; 3])> {
    one.rows().flatten().copied().zip(other.rows().flatten().copied())
}

/// A look of the button in this place, with the pixels that tell it from the two other looks: "Open Store" has two in the player's own shop, and another player's
/// shop has "BUY ITEM" there.
struct Button {
    look: Pixels,
    tells: Vec<bool>,
}

/// "Open Store" in orange, while the shop is being stocked, and in grey, once it is open; and "BUY ITEM". Follows `_open_store`, which has the first two.
static BUTTONS: LazyLock<[Button; 3]> = LazyLock::new(|| {
    let looks = [templates::OWN_SHOP_OPEN_STORE, templates::OWN_SHOP_OPEN_STORE_GREY, templates::PLAYER_SHOP_BUY_ITEM].map(|look| look.colours());
    let button = |look: &Pixels, others: [&Pixels; 2]| {
        let [one, other] = others.map(|other| beside(look.view(), other.view()).map(|(one, other)| one != other).collect::<Vec<_>>());
        Button { look: look.clone(), tells: one.into_iter().zip(other).map(|(one, other)| one && other).collect() }
    };
    let [orange, grey, buy] = &looks;
    [button(orange, [grey, buy]), button(grey, [orange, buy]), button(buy, [orange, grey])]
});

/// Whether enough of what tells this look is seen in the window.
fn shown(button: &Button, window: View, browser: bool) -> bool {
    let Some(face) = whole_part(window, area_of(OPEN_STORE)) else { return false };
    let same = |seen: [u8; 3], drawn: [u8; 3]| {
        if browser { farthest(seen, drawn) <= NEAR_BUTTON && light_off(seen, drawn, Some(LIGHT)) <= NEAR_BUTTON_LIGHT } else { seen == drawn }
    };
    let telling: Vec<bool> = beside(face, button.look.view()).zip(&button.tells).filter(|(_, tells)| **tells).map(|((seen, drawn), _)| same(seen, drawn)).collect();
    telling.iter().filter(|same| **same).count() as f64 / telling.len() as f64 >= ENOUGH_OF_BUTTON
}

/// What `PlayerShop::own_open` says. Follows `_own_open`.
fn own_open(window: View, browser: bool) -> Option<bool> {
    let [orange, grey, _] = &*BUTTONS;
    if shown(orange, window, browser) { Some(false) } else { shown(grey, window, browser).then_some(true) }
}

/// Where the player's shop is in the same picture. The search is not made again where its own panel was looked for before.
pub(crate) fn shop_in(context: &Context) -> Option<PanelPlace> {
    context.shop.get().now.unwrap_or_else(|| PlayerShopWindow.locate(context).ok())
}

/// Whether the shop with this corner is another player's: it shows BUY ITEM or SELLER INFO, which the player's own has not. False also where both are covered.
pub(crate) fn is_anothers(corner: PanelPlace, context: &Context) -> bool {
    let (Ok(left), Ok(top)) = (usize::try_from(corner.x), usize::try_from(corner.y)) else { return false };
    let window = context.whole.cut(Area { top, left, height: context.whole.height(), width: context.whole.width() });
    buy_item(window, context.browser) || seller_info(window, context.browser)
}

/// What `PlayerShop::buy_item` says. Python never had it.
fn buy_item(window: View, browser: bool) -> bool {
    let [.., buy] = &*BUTTONS;
    shown(buy, window, browser)
}

static SELLER_INFO_BUTTON: LazyLock<Pixels> = LazyLock::new(|| templates::PLAYER_SHOP_SELLER_INFO.colours());

/// Whether the button SELLER INFO is seen as a whole.
fn seller_info(window: View, browser: bool) -> bool {
    let (left, top) = SELLER_INFO;
    let drawn = SELLER_INFO_BUTTON.view();
    let seen = whole_part(window, Area { top, left, height: drawn.height(), width: drawn.width() });
    seen.is_some_and(|seen| seen.rows().zip(drawn.rows()).all(|(seen, drawn)| line_like(seen, drawn, (NEAR_ARROW, NEAR_ARROW_LIGHT), browser)))
}

/// Whether a mark of the shop other than its coin stands in its place in a window with this corner: SELLER INFO, or an arrow of the scroll bar.
fn a_mark_is_at(corner: PanelPlace, context: &Context) -> bool {
    let AreaSpec { width, height, .. } = PlayerShopReader.area();
    let (Ok(left), Ok(top)) = (usize::try_from(corner.x), usize::try_from(corner.y)) else { return false };
    let Some(window) = whole_part(context.whole, Area { top, left, height: height as usize, width: width as usize }) else { return false };
    seller_info(window, context.browser) || [&BAR.blue, &BAR.grey].into_iter().any(|arrows| arrow_in_sight(window, arrows, context.browser))
}

/// Whether a line of the scroll bar looks as drawn: exactly in the game's own pictures, nearly in a browser's. Follows `_lines_like`, whose brightness is a product
/// of matrices; on a Mac that adds blue, green and red in this order for every part of the bar.
pub(crate) fn line_like(line: &[[u8; 3]], drawn: &[[u8; 3]], (near, light): (u8, f32), browser: bool) -> bool {
    if browser { line.iter().zip(drawn).all(|(seen, drawn)| light_off(*seen, *drawn, Some(LIGHT)) <= light && farthest(*seen, *drawn) <= near) } else { line == drawn }
}

/// What the scroll bar is compared with.
pub(crate) struct Bar {
    /// The empty track's one row, and the thumb.
    pub(crate) empty: Pixels,
    pub(crate) thumb: Pixels,
    /// The arrows of a list that can scroll, the lower one below the upper one, and those of one that cannot.
    pub(crate) blue: Pixels,
    pub(crate) grey: Pixels,
}

pub(crate) static BAR: LazyLock<Bar> = LazyLock::new(|| Bar {
    empty: templates::PLAYER_SHOP_TRACK.colours(),
    thumb: templates::PLAYER_SHOP_THUMB.colours(),
    blue: templates::PLAYER_SHOP_ARROWS.colours(),
    grey: templates::PLAYER_SHOP_ARROWS_GREY.colours(),
});

/// Whether either arrow of the scroll bar is whole and looks like these. Follows `_arrow_in_sight`.
fn arrow_in_sight(window: View, arrows: &Pixels, browser: bool) -> bool {
    [ARROWS.0, ARROWS.1].into_iter().zip([0, ARROW]).any(|(top, first)| {
        let seen = window.cut(Area { top, left: TRACK.0, height: ARROW, width: TRACK.2 });
        let drawn = arrows.view().cut(Area { top: first, left: 0, height: ARROW, width: TRACK.2 });
        seen.rows().zip(drawn.rows()).all(|(seen, drawn)| line_like(seen, drawn, (NEAR_ARROW, NEAR_ARROW_LIGHT), browser))
    })
}

/// How far down its track the scroll bar's thumb is, 0 at the top, and whether the list is too short to scroll (its place is then 0). The place is None when
/// neither is certain. Follows `_scrolled`.
fn scrolled(window: View, context: &Context) -> Result<(Option<usize>, bool), Fault> {
    let (at, short) = in_plain_sight(window, context.browser);
    if at.is_some() {
        return Ok((at, short));
    }
    // only then, since it takes far longer
    let bar = Area { top: ARROWS.0, left: TRACK.0, height: ARROWS.1 + ARROW - ARROWS.0, width: TRACK.2 };
    Ok((shop_bar::place(window.cut(bar), context)?, short))
}

/// `scrolled` by a whole thumb with nothing over it, or by a grey arrow. Follows `_in_plain_sight`.
fn in_plain_sight(window: View, browser: bool) -> (Option<usize>, bool) {
    let Some(track) = whole_part(window, area_of(TRACK)).filter(|_| window.height() >= ARROWS.1 + ARROW) else { return (None, false) };
    let bar = &*BAR;
    let like = |row: usize, drawn: &[[u8; 3]]| line_like(track.row(row), drawn, (NEAR_BAR, NEAR_BAR_LIGHT), browser);
    let height = bar.thumb.height();
    let found: Vec<usize> = (0..=SCROLL_END).filter(|at| bar.thumb.view().rows().enumerate().all(|(down, drawn)| like(at + down, drawn))).collect();
    let [blue, grey] = [&bar.blue, &bar.grey].map(|arrows| arrow_in_sight(window, arrows, browser));
    match found[..] {
        [] => {
            let short = grey && !blue;
            (short.then_some(0), short)
        }
        [at] => {
            let free = (0..track.height()).all(|row| (at..at + height).contains(&row) || like(row, bar.empty.view().row(0)));
            ((free || blue && !grey).then_some(at), false)
        }
        _ => (None, false),
    }
}

/// The picture with some of its parts replaced, each by a picture that is laid at its corner.
fn with_parts(picture: View, parts: &[(Area, Pixels)]) -> Pixels {
    Pixels::by_rows(picture.height(), picture.width(), |row, into| {
        into.copy_from_slice(picture.row(row));
        for (area, part) in parts {
            if let Some(down) = row.checked_sub(area.top) {
                into.iter_mut().skip(area.left).zip(part.view().row(down)).for_each(|(pixel, its)| *pixel = *its);
            }
        }
    })
}

/// A row's ink and background, each with how far a browser's pixel may be from it. Follows `_row_colours`.
fn row_colours(sold: bool) -> [([u8; 3], u8); 2] {
    let (ink, behind) = if sold { SOLD } else { FOR_SALE };
    [(ink, if sold { NEAR_SOLD_INK } else { NEAR_INK }), (behind, NEAR_GROUND)]
}

/// A browser's row with its two lines in their own colours: those of a sold row or of one for sale, or, with `sold` None, what the row is by its name line. The
/// rest is as given. Follows `_restored_row`.
fn restored_row(part: View, sold: Option<bool>) -> Pixels {
    let line = |area: Area, sold: bool| restored(part.cut(area), &row_colours(sold), NEAR_LIGHT);
    let sold = sold.unwrap_or_else(|| any(within(line(NAME_LINE, true).view(), SOLD.1, 0).view()));
    with_parts(part, &[NAME_LINE, PRICE_LINE].map(|area| (area, line(area, sold))))
}

/// Where the pointer's hand is over the window, or None, with the place where a closed hand draws the item it drags, whether or not there is one. In a browser's
/// pictures, only what lies in `COUNTS`. Follows `_hand_over`.
fn hand_over(window: View, context: &Context) -> Result<Option<Mask>, Fault> {
    let (first, across) = if context.browser { (COUNTS.0, COUNTS.1.min(window.width())) } else { (0, window.width()) };
    let (its, whole) = (window.area(), context.whole.area());
    let searched = Area { top: its.top - whole.top + first, left: its.left - whole.left, height: window.height().saturating_sub(first), width: across };
    let Some(part) = pointer::hand_dragging(context.whole, searched, (0, 0), BELOW, context)? else { return Ok(None) };
    let row = |row: usize, into: &mut [[u8; 1]]| {
        if let Some(down) = row.checked_sub(first) {
            into.iter_mut().zip(part.view().row(down)).for_each(|(pixel, its)| *pixel = *its);
        }
    };
    Ok(Some(Mask::by_rows(window.height(), window.width(), row)))
}

/// The fingerprint of the row's picture. In a browser's picture, which never has it exactly, that of the scroll tier's picture it is clearly nearest to, or None: a
/// fingerprint is only asked for the tier. Follows `_icon`.
fn icon(slot: View, sold: bool, browser: bool) -> Option<Fingerprint> {
    if !browser {
        return Some(Fingerprint::of_slot(slot));
    }
    let (part, limit) = (whole_part(slot, FINGERPRINT)?, if sold { TIER_OFF_SOLD } else { TIER_OFF });
    let off = |icon: &Pixels| beside(part, icon.view()).filter(|(seen, drawn)| farthest(*seen, *drawn) > limit).count();
    let mut every: Vec<(usize, Fingerprint)> = items::icons_for_sale().map(|(stated, icon)| (if sold { off(&items::sold_icon(icon)) } else { off(icon) }, stated)).collect();
    every.sort_unstable();
    let [(fewest, stated), (next, _), ..] = every[..] else { return None };
    (fewest <= TIER_SAME && next - fewest >= TIER_GAP).then_some(stated)
}

/// The columns that hold something, from the first.
fn first_column(mask: View<1>) -> Option<usize> {
    (0..mask.width()).find(|column| any(mask.cut(Area { top: 0, left: *column, height: mask.height(), width: 1 })))
}

fn last_column(mask: View<1>) -> Option<usize> {
    (0..mask.width()).rfind(|column| any(mask.cut(Area { top: 0, left: *column, height: mask.height(), width: 1 })))
}

fn columns<const N: usize>(area: View<N>, from: usize, to: usize) -> View<N> {
    area.cut(Area { top: 0, left: from, height: area.height(), width: to.saturating_sub(from) })
}

/// The only text with this ink, every capital I as l (the font has no I), and the column where its first letter's space begins; or None, also without ink.
/// Follows `_text`.
fn text_of(ink: View<1>, context: &Context) -> Result<Option<(String, i32)>, Fault> {
    let Some(first) = first_column(ink) else { return Ok(None) };
    let texts = shop_texts(columns(ink, first, ink.width()), None, context.letters)?;
    let Ok([text]) = <[String; 1]>::try_from(texts) else { return Ok(None) };
    let letter = text.chars().next().and_then(|letter| FONT.of(context.letters).glyph(letter.encode_utf8(&mut [0; 4])));
    let before = letter.ok_or(Fault("a text begins with a letter that the font lacks"))?.before;
    Ok(Some((text, first as i32 - before)))
}

/// Which pixels are neither the one nor the other; the masks have the same size.
fn neither(one: &Mask, other: &Mask) -> Mask {
    picture::opposite(picture::either(one.view(), other.view()).view())
}

/// The text of a line that nothing covers, as the font reads it; "" when it has none. None when a pixel is neither ink nor background, there is ink in the
/// last `end` columns, or the first letter's space does not begin at `start`. Follows `_only`, for text that is not centred.
fn only(ink: &Mask, background: &Mask, end: usize, start: i32, context: &Context) -> Result<Option<String>, Fault> {
    if any(neither(ink, background).view()) || any(columns(ink.view(), ink.width().saturating_sub(end), ink.width())) {
        return Ok(None);
    }
    if !any(ink.view()) {
        return Ok(Some(String::new()));
    }
    Ok(text_of(ink.view(), context)?.filter(|(_, begins)| *begins == start).map(|(text, _)| text))
}

/// Follows `_title`, and what `_restored_title_and_seller` does for it.
fn title(window: View, context: &Context) -> Result<Option<String>, Fault> {
    let (top, left, width) = TITLE;
    let area = window.cut(Area { top, left, height: LINE, width });
    let own = if context.browser { restored(area, &[(BLACK, NEAR_INK), (WHITE, NEAR_GROUND)], NEAR_LIGHT) } else { area.copied() };
    let found = only(&within(own.view(), BLACK, 0), &within(own.view(), WHITE, 0), TITLE_END, TITLE_PEN, context)?;
    Ok(found.and_then(|raw| with_capital_i(&raw)).filter(|title| !title.is_empty()))
}

/// The line with the seller's name: its white pixels, and those of its ground. None where the picture's edge cuts it off. Follows what
/// `_restored_title_and_seller` does for it.
pub(crate) fn seller_line(window: View, context: &Context) -> Option<(Mask, Mask)> {
    let (top, left, width) = SELLER;
    let area = whole_part(window, Area { top, left, height: LINE, width })?;
    let own = if context.browser {
        let white = restored(area, &[(WHITE, NEAR_SELLER)], NEAR_SELLER_LIGHT);
        let blue = restored_by_rows(area, &SELLER_BLUE, NEAR_SELLER_BLUE, NEAR_SELLER_BLUE_LIGHT);
        Pixels::by_rows(LINE, width, |row, into| {
            for ((made, blue), white) in into.iter_mut().zip(blue.view().row(row)).zip(white.view().row(row)) {
                *made = if *blue == NO_COLOUR { *white } else { *blue };
            }
        })
    } else {
        area.copied()
    };
    // each row's blue, or one step off it
    let blue = Mask::by_rows(LINE, width, |row, into| {
        let its = SELLER_BLUE.get(row).copied().unwrap_or_default();
        into.iter_mut().zip(own.view().row(row)).for_each(|(made, pixel)| *made = [if farthest(*pixel, its) <= 1 { 255 } else { 0 }]);
    });
    Some((marked(own.view(), |pixel| *pixel == WHITE), blue))
}

/// A seller's name in a centred line of any width, or None, and then perhaps why. It may have ink in its first or last two columns only when it has `LONGEST_NAME` letters or digits, all of them whole. It
/// must begin where the game centres it, hold no space, not end in ".." and leave no room for a letter out of sight at each end. Where it cannot be told whether
/// a letter is a capital I or an l, it is kept as the font reads it, with l. Follows `_only` with `centred`.
pub(crate) fn centred(ink: &Mask, background: &Mask, context: &Context) -> Result<(Option<String>, Option<Refused>), Fault> {
    const NOTHING: (Option<String>, Option<Refused>) = (None, None);
    let width = ink.width();
    if any(neither(ink, background).view()) || !any(ink.view()) {
        return Ok(NOTHING);
    }
    let at_an_edge = any(columns(ink.view(), 0, 2)) || any(columns(ink.view(), width.saturating_sub(2), width));
    // the f is stored with an empty last column, which can stand just past the box
    let wider = Mask::by_rows(ink.height(), width + 1, |row, into| into.iter_mut().zip(ink.view().row(row)).for_each(|(made, pixel)| *made = *pixel));
    let Some((raw, begins)) = text_of(wider.view(), context)? else { return Ok((None, Some(Refused::Unmatched))) };
    let letters = raw.chars().count();
    if at_an_edge && !(letters == LONGEST_NAME && raw.chars().all(char::is_alphanumeric)) || raw.ends_with("..") {
        return Ok(NOTHING); // one that ends in dots is perhaps a name that the game shortened
    }
    let advance = FONT.of(context.letters).advance(&raw)?;
    if begins != (width as i32 - advance).div_euclid(2) || raw.contains(' ') {
        return Ok((None, Some(Refused::Centring)));
    }
    if if at_an_edge { may_be_cut(&raw, ink, context)? } else { letters <= LONGEST_NAME - 2 && advance >= width as i32 - 2 } {
        return Ok(NOTHING);
    }
    Ok((Some(with_capital_i(&raw).unwrap_or(raw)), None))
}

/// For each letter, itself and the wider ones that look the same once a part of them is cut off.
type Alike = Vec<(String, Vec<String>)>;

/// With the left part cut off, and with the right part. Follows `_cut_alike`.
static CUT_ALIKE: PerSet<[Alike; 2]> = PerSet::new(|letters| {
    let font = FONT.of(letters);
    // without the f's empty last column
    let inks: Vec<(&str, Mask)> = font
        .letters()
        .filter(|(letter, _)| *letter != " ")
        .map(|(letter, glyph)| (letter, columns(glyph.ink.view(), 0, last_column(glyph.ink.view()).map_or(0, |last| last + 1)).copied()))
        .collect();
    [true, false].map(|cut_left| {
        let same = |ink: &Mask, wide: &Mask| {
            wide.width()
                .checked_sub(ink.width())
                .is_some_and(|more| if cut_left { columns(wide.view(), more, wide.width()) } else { columns(wide.view(), 0, ink.width()) }.copied() == *ink)
        };
        inks.iter().map(|(letter, ink)| ((*letter).to_owned(), inks.iter().filter(|(_, wide)| same(ink, wide)).map(|(other, _)| (*other).to_owned()).collect())).collect()
    })
});

/// Whether another name, with a wider first or last letter that the box's edge cuts off, gives the same ink. Follows `_may_be_cut`.
fn may_be_cut(name: &str, ink: &Mask, context: &Context) -> Result<bool, Fault> {
    const ROOM: usize = 50; // columns drawn left of the box
    let (font, [left, right]): (&Font, _) = (FONT.of(context.letters), CUT_ALIKE.of(context.letters));
    let others = |alike: &'static Alike, letter: Option<char>| {
        let known = letter.and_then(|letter| alike.iter().find(|(one, _)| one.chars().eq([letter])));
        known.map(|(_, others)| others).ok_or(Fault("a letter of the name is not in the font"))
    };
    let mut middle = name.chars();
    let (firsts, lasts) = (others(left, middle.next())?, others(right, middle.next_back())?);
    for first in firsts {
        for last in lasts {
            let other = format!("{first}{}{last}", middle.as_str());
            let start = ROOM as i32 + (ink.width() as i32 - font.advance(&other)?).div_euclid(2);
            let drawn = font.draw(&other, Some(ink.width() + 2 * ROOM), Some(start))?;
            if other != name && columns(drawn.view(), ROOM, ROOM + ink.width()).copied() == *ink {
                return Ok(true);
            }
        }
    }
    Ok(false)
}

/// The numbers of a price line, "N for P mesos": how many are in a bundle, and its price. Something may cover the end: nothing but "mesos" follows the digits, so all of
/// them are in sight once the whole "m" is. Follows `PRICE`. A number of 19 digits or more is none here; no line is wide enough for a price like that.
fn price_of(text: &str) -> Option<(i64, i64)> {
    let digits = |text: &str| !text.is_empty() && text.bytes().all(|c| c.is_ascii_digit());
    let (bundle, rest) = text.split_once(" for ")?;
    let (price, word) = rest.split_once(' ')?;
    if !digits(bundle) || !matches!(word, "m" | "me" | "mes" | "meso" | "mesos") {
        return None;
    }
    let (first, others) = price.split_once(',').map_or((price, None), |(first, others)| (first, Some(others)));
    let grouped = digits(first) && first.len() <= 3 && others.is_none_or(|others| others.split(',').all(|group| group.len() == 3 && digits(group)));
    if !grouped {
        return None;
    }
    Some((bundle.parse().ok()?, price.replace(',', "").parse().ok()?))
}

/// A row's name line (or, with `price`, its price line) as the font reads it, every capital I as l; "" when it has none. With a cover, the text before it when that
/// text shows that it is complete; otherwise None, never "": a covered empty row is not the end of the list. Follows `_row_text`.
fn row_text(area: View, (ink_colour, background): Colours, price: bool, context: &Context) -> Result<Option<String>, Fault> {
    let (ink, plain) = (within(area, ink_colour, 0), within(area, background, 0));
    let Some(edge) = first_column(neither(&ink, &plain).view()) else { return only(&ink, &plain, 2, ROW_PEN, context) };
    if edge == 0 || !any(columns(ink.view(), edge - 1, edge)) {
        return complete(ink.view(), edge, price, context);
    }
    // Ink right against the cover is either the cover's own outline or the text's last column. It is first left out, as an outline; only when that reads nothing, or
    // when a price is whole with it, is it taken as text. Python says why that is safe.
    let without = complete(ink.view(), edge - 1, price, context)?;
    let whole = |text: &Option<String>| text.as_deref().is_some_and(|text| text.ends_with("mesos"));
    if without.is_some() && (!price || whole(&without)) {
        return Ok(without);
    }
    let with = complete(ink.view(), edge, price, context)?;
    Ok(if without.is_none() || whole(&with) { with } else { without })
}

/// The text of the ink before column `edge`, when it begins at `ROW_PEN` and shows that it is complete: a price; a name ending in "..."; or a name followed by more
/// than `TEXT_GAP` empty columns. Otherwise None, never "". Follows `_complete`.
fn complete(ink: View<1>, edge: usize, price: bool, context: &Context) -> Result<Option<String>, Fault> {
    let before = columns(ink, 0, edge);
    let Some(last) = last_column(before) else { return Ok(None) };
    if price {
        return covered_price(before, last, context);
    }
    let found = text_of(before, context)?.filter(|(_, begins)| *begins == ROW_PEN).map(|(text, _)| text);
    Ok(found.filter(|text| text.ends_with("...") || edge - last - 1 > TEXT_GAP))
}

/// What is in sight of a price line in the ink before a cover, whose last column is `last`: "N for P m", or more of it. The letter that the cover cuts reads as nothing, so
/// the ink is also read without it: up to the last empty column. Follows `_covered_price`.
fn covered_price(before: View<1>, last: usize, context: &Context) -> Result<Option<String>, Fault> {
    let empty = (0..last).rfind(|column| !any(columns(before, *column, column + 1)));
    for end in [Some(last + 1), empty].into_iter().flatten() {
        let found = text_of(columns(before, 0, end), context)?;
        if let Some((text, _)) = found.filter(|(text, begins)| *begins == ROW_PEN && price_of(text).is_some()) {
            return Ok(Some(text));
        }
    }
    Ok(None)
}

/// The name that this row of the window shows, with its capital I's put back, or None where there is none or it does not read. `window`: the shop's own part of the
/// game's own picture. For learning letters. Follows `_row_line`, and what `_row_text` of `descriptions.py` gives it.
pub(crate) fn name_in_row(window: View, row: usize, context: &Context) -> Result<Option<String>, Fault> {
    let line = window.cut(Area { top: NAME_TOP + row * PITCH, left: TEXT_X, height: LINE, width: TEXT_WIDTH });
    let look = if any(within(line, SOLD.1, 0).view()) { SOLD } else { FOR_SALE };
    Ok(row_text(line, look, false, context)?.filter(|name| !name.is_empty()).and_then(|name| item_name(&name, None)))
}

/// Which of the window's rows holds this point, counted from the window's corner.
pub(crate) fn row_at((x, y): (i64, i64)) -> Option<usize> {
    let (left, top, width, height) = ROW_PLACE;
    let (across, down) = (usize::try_from(x).ok()?.checked_sub(left)?, usize::try_from(y).ok()?.checked_sub(top)?);
    (across < width && down % PITCH < height && down / PITCH < ROWS).then_some(down / PITCH)
}

/// A row's two lines as `row_text` gives them, a price without its covered end, and whether it is drawn as sold. Follows `_Texts`.
#[derive(Debug, Clone, PartialEq, Eq)]
struct Texts {
    sold: bool,
    name: Option<String>,
    price: Option<String>,
}

impl Texts {
    /// Follows `_texts`.
    fn of(part: View, context: &Context) -> Result<Self, Fault> {
        let line = part.cut(NAME_LINE);
        let sold = any(within(line, SOLD.1, 0).view());
        let look = if sold { SOLD } else { FOR_SALE };
        Ok(Self { sold, name: row_text(line, look, false, context)?, price: row_text(part.cut(PRICE_LINE), look, true, context)? })
    }

    fn look(&self) -> Colours {
        if self.sold { SOLD } else { FOR_SALE }
    }

    /// The name with its capital I's put back by the table of items, when the line has one. Follows `_decided`.
    fn decided(&self) -> Option<String> {
        item_name(self.name.as_deref().filter(|name| !name.is_empty())?, None)
    }

    fn numbers(&self) -> Option<(i64, i64)> {
        price_of(self.price.as_deref()?)
    }

    /// Whether the price line was read to its end, or is empty. Follows `_price_whole`.
    fn price_whole(&self) -> bool {
        self.price.as_deref().is_some_and(|price| price.is_empty() || price.ends_with("mesos"))
    }

    /// The full name in the tables, and its item when one alone has it. Several items may share the name; the picture settles a shortened name of one kind's scrolls.
    fn item(&self, slot: View, browser: bool) -> Option<Shown> {
        items::shown_anywhere(&self.decided()?, || icon(slot, self.sold, browser), None)
    }
}

/// How far the reading of a row came: each step with its outcome.
type Came = Vec<(&'static str, &'static str)>;

/// What `row` finds.
enum Found {
    /// Past the last row.
    End,
    Row(PlayerShopRow),
    Unread(Came),
}

/// The row in this part of the window, without its place. `over`: where the pointer's hand is over the part. Follows `_row`.
fn row(part: View, over: Option<View<1>>, texts: &Texts, context: &Context) -> Found {
    let is_empty = |text: &Option<String>| text.as_deref() == Some("");
    if is_empty(&texts.name) && is_empty(&texts.price) && !texts.sold {
        return Found::End; // an empty slot has the colours of a row for sale
    }
    let (numbers, slot) = (texts.numbers(), part.cut(PICTURE));
    let named = texts.item(slot, context.browser);
    let (Some((per_bundle, price)), Some((name, item))) = (numbers, named) else {
        let name = match (named, &texts.name) {
            (Some(_), _) => READ,
            (None, Some(name)) if !name.is_empty() => NOT_KNOWN,
            _ => NOT_READ,
        };
        return Found::Unread(vec![("name", name), ("price", if numbers.is_some() { READ } else { NOT_READ })]);
    };
    let hand = over.map(|over| over.cut(PICTURE));
    let count = if texts.sold { Some(0) } else { slots::count(slot, 0, false, hand, context.letters, context.browser) };
    let Some(count) = count else { return Found::Unread(vec![("name", READ), ("price", READ), ("count", NOT_READ)]) };
    Found::Row(PlayerShopRow {
        name: name.to_owned(),
        id: item.and_then(Item::id).map(i64::from),
        category: item.map(|item| item.category.name().into()),
        count,
        per_bundle,
        price,
        sold: texts.sold,
        place: None,
    })
}

/// Whether a pixel of the mask, where there is one, is set.
fn is(mask: Option<View<1>>, row: usize, column: usize) -> bool {
    mask.and_then(|mask| mask.pixel(row, column)).is_some_and(|pixel| pixel[0] != 0)
}

/// Whether a row that something covers has no item: the place of its picture is empty and the shop's own, and no letter shows before what covers its lines; or what the
/// hand and the item it drags leave in sight shows it. `over`: where they are. Follows `_empty_under`.
fn empty_under(part: View, over: Option<View<1>>, browser: bool) -> bool {
    if let Some(over) = over.filter(|over| any(over.cut(PICTURE)))
        && empty_beside(part, over, browser)
    {
        return true;
    }
    let limit = if browser { NEAR_EDGE } else { 0 };
    if !slots::is_empty(part.cut(PICTURE), browser) || part.cut(EDGE_LINE).rows().flatten().any(|pixel| farthest(*pixel, EDGE) > limit) {
        return false;
    }
    [NAME_LINE, PRICE_LINE].into_iter().all(|its| {
        let (line, hand) = (part.cut(its), over.map(|over| over.cut(its)));
        let seen = |column: usize| (0..line.height()).filter(move |row| !is(hand, *row, column)).filter_map(move |row| line.pixel(row, column));
        // The first column that is not the row's own colour holds a letter. One further on is none: the text would have begun before it
        let first = (0..line.width()).find(|column| seen(*column).any(|pixel| pixel != FOR_SALE.1));
        first.is_none_or(|first| first > FIRST_INK || !seen(first).any(|pixel| pixel == FOR_SALE.0))
    })
}

/// Whether a row has no item whose picture's place lies under the hand or the item it drags (`over`): what is left of that place is empty and the shop's own, both lines
/// show nothing but the row's colour, and the price line shows that in all its rows in more columns together than any gap in a price has, where even the shortest
/// price has letters. Follows `_empty_beside`.
fn empty_beside(part: View, over: View<1>, browser: bool) -> bool {
    let (near, edge) = if browser { (slots::NEAR_EMPTY, NEAR_EDGE) } else { (0, 0) };
    // whether each pixel of this place in sight, but for so many on each side, is as near its colour
    let shows = |its: Area, without: usize, colour: [u8; 3], limit: u8| {
        let (seen, hand) = (part.cut(its), over.cut(its));
        let inside = |at: usize, length: usize| (without..length - without).contains(&at);
        seen.rows()
            .enumerate()
            .filter(|(row, _)| inside(*row, its.height))
            .all(|(row, pixels)| pixels.iter().enumerate().all(|(column, pixel)| !inside(column, its.width) || is(Some(hand), row, column) || farthest(*pixel, colour) <= limit))
    };
    let own = shows(PICTURE, 2, EMPTY, near) && shows(EDGE_LINE, 0, EDGE, edge);
    if !own || !shows(NAME_LINE, 0, FOR_SALE.1, 0) || !shows(PRICE_LINE, 0, FOR_SALE.1, 0) {
        return false;
    }
    let line = part.cut(PRICE_LINE);
    let (mut together, mut most) = (0, 0);
    for column in ROW_PEN as usize..=PRICE_LEAST {
        let bare = (0..line.height()).all(|row| line.pixel(row, column) == Some(FOR_SALE.1));
        together = if bare { together + 1 } else { 0 };
        most = most.max(together);
    }
    most > TEXT_GAP
}

/// Whether the row's name and price read as text, the price to its end, and both lines show over their whole width only the row's own ink and background, or the
/// pointer's hand. Follows `_text_in_view`.
fn text_in_view(part: View, texts: &Texts, over: Option<View<1>>) -> bool {
    let hand = |line: Area| over.map(|over| over.cut(line));
    // The hand may lie over the last letters of "mesos"
    let to_its_end = texts.price.as_deref().is_some_and(|price| price.ends_with("mesos")) || hand(PRICE_LINE).is_some_and(any);
    if texts.name.as_deref().is_none_or(str::is_empty) || texts.numbers().is_none() || !to_its_end {
        return false;
    }
    let (ink, background) = texts.look();
    [NAME_LINE, PRICE_LINE].into_iter().all(|its| {
        let rows = part.cut(its);
        rows.rows().enumerate().all(|(row, pixels)| pixels.iter().enumerate().all(|(column, pixel)| *pixel == ink || *pixel == background || is(hand(its), row, column)))
    })
}

/// Whether something lies over the row, as `shop_rows::covered` tells it from those of its lines that are not whole. Follows `_lines_covered`.
fn lines_covered(part: View, over: Option<View<1>>, texts: &Texts, browser: bool) -> Option<bool> {
    let area = part.cut(TEXT.part());
    let known = if browser {
        marked(restored(area, &row_colours(texts.sold), NEAR_LIGHT).view(), |pixel| *pixel != NO_COLOUR)
    } else {
        let (ink, background) = texts.look();
        marked(area, |pixel| *pixel == ink || *pixel == background)
    };
    // a price whose end is covered counts here as a line that is not whole: what lies over it shows that something lies over the row
    let unread: Vec<Line> = LINES.into_iter().zip([texts.name.is_some(), texts.price_whole()]).filter(|(_, whole)| !whole).map(|(line, _)| line).collect();
    shop_rows::covered(part, &LAYOUT, known.view(), &unread, over, browser)
}

/// Whether the row for sale has an item and a price, so that it was not read for its count alone, and the hand is over its picture. Follows `_only_count_missing`.
fn only_count_missing(part: View, texts: &Texts, over: Option<View<1>>, browser: bool) -> bool {
    !texts.sold && texts.numbers().is_some() && over.is_some_and(|over| any(over.cut(PICTURE))) && texts.item(part.cut(PICTURE), browser).is_some()
}

/// A row that was read, without its place, or None, what the fields of the same names in `PlayerShop` say of it, and how far the reading of one that is None came.
#[derive(Debug, Clone, PartialEq)]
struct RowSeen {
    row: Option<PlayerShopRow>,
    covered: Option<bool>,
    price_end_covered: bool,
    text_in_view: bool,
    came: Came,
}

/// The row in this part of the window, or None past the last row. `over`: where the pointer's hand is over the part. Follows `_whole_row`.
fn whole_row(given: View, over: Option<View<1>>, context: &Context) -> Result<Option<RowSeen>, Fault> {
    let browser = context.browser;
    let own = browser.then(|| restored_row(given, None));
    let part = own.as_ref().map_or(given, Pixels::view);
    let texts = Texts::of(part, context)?;
    let in_view = || text_in_view(part, &texts, over);
    Ok(match row(part, over, &texts, context) {
        Found::End => None,
        Found::Row(row) => {
            let end_covered = !texts.price_whole() && lines_covered(part, over, &texts, browser) == Some(true);
            Some(RowSeen { row: Some(row), covered: None, price_end_covered: end_covered, text_in_view: in_view(), came: Vec::new() })
        }
        Found::Unread(came) => {
            // an empty slot has the colours of a row for sale, though a light pixel of the hand can make a browser's row look sold
            let for_sale = browser.then(|| restored_row(given, Some(false)));
            if empty_under(for_sale.as_ref().map_or(given, Pixels::view), over, browser) {
                return Ok(None);
            }
            let covered = if only_count_missing(part, &texts, over, browser) { Some(true) } else { lines_covered(part, over, &texts, browser) };
            Some(RowSeen { row: None, covered, price_end_covered: false, text_in_view: in_view(), came })
        }
    })
}

/// Steps from inside this reader, for the comparison with Python only.
pub mod proof {
    use super::*;

    /// A row's part with the hand over it: None past the last row; else the row, `covered`, `price_end_covered`, `text_in_view`, and how far it came.
    pub type RowTold = Option<(Option<PlayerShopRow>, Option<bool>, bool, bool, Vec<(&'static str, &'static str)>)>;

    pub fn whole_row(part: View, over: Option<View<1>>, context: &Context) -> Result<RowTold, Fault> {
        let found = super::whole_row(part, over, context)?;
        Ok(found.map(|one| (one.row, one.covered, one.price_end_covered, one.text_in_view, one.came)))
    }

    /// The first three are the parts of a window that these steps look at, and the rest of the window is not asked for.
    pub fn title(window: View, context: &Context) -> Result<Option<String>, Fault> {
        super::title(window, context)
    }

    pub fn seller(window: View, context: &Context) -> Result<(Option<String>, Option<Refused>), Fault> {
        // As `_seller`
        seller_line(window, context).map_or(Ok((None, None)), |(white, blue)| centred(&white, &blue, context))
    }

    pub fn own_open(window: View, browser: bool) -> Option<bool> {
        super::own_open(window, browser)
    }

    pub fn scrolled(window: View, context: &Context) -> Result<(Option<usize>, bool), Fault> {
        super::scrolled(window, context)
    }

    pub fn price_of(text: &str) -> Option<(i64, i64)> {
        super::price_of(text)
    }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "player_shop:COIN" => COIN,
    "player_shop:ROWS" => ROWS,
    "player_shop:PITCH" => PITCH,
    "player_shop:NAME_TOP" => NAME_TOP,
    "player_shop:PRICE_BELOW" => PRICE_BELOW,
    "player_shop:TEXT_X" => TEXT_X,
    "player_shop:TEXT_WIDTH" => TEXT_WIDTH,
    "player_shop:EDGE" => EDGE,
    "player_shop:EDGE_ABOVE" => EDGE_ABOVE,
    "player_shop:NEAR_EDGE" => NEAR_EDGE,
    "player_shop:SLOT" => SLOT,
    "player_shop:ROW_PLACE" => ROW_PLACE,
    "player_shop:BELOW" => BELOW,
    "player_shop:TITLE" => TITLE,
    "player_shop:TITLE_END" => TITLE_END,
    "player_shop:TITLE_PEN" => TITLE_PEN,
    "player_shop:ROW_PEN" => ROW_PEN,
    "player_shop:FIRST_INK" => FIRST_INK,
    "player_shop:SELLER" => SELLER,
    "player_shop:LONGEST_NAME" => LONGEST_NAME,
    "player_shop:SELLER_BLUE" => SELLER_BLUE,
    "player_shop:LINE" => LINE,
    "player_shop:TEXT_GAP" => TEXT_GAP,
    "player_shop:PRICE_LEAST" => PRICE_LEAST,
    "player_shop:TRACK" => TRACK,
    "player_shop:SCROLL_END" => SCROLL_END,
    "player_shop:ARROWS" => ARROWS,
    "player_shop:ARROW" => ARROW,
    "player_shop:FOR_SALE" => FOR_SALE,
    "player_shop:SOLD" => SOLD,
    "player_shop:NEAR_COIN" => NEAR_COIN,
    "player_shop:NEAR_LIGHT" => NEAR_LIGHT,
    "player_shop:NEAR_INK" => NEAR_INK,
    "player_shop:NEAR_GROUND" => NEAR_GROUND,
    "player_shop:NEAR_SOLD_INK" => NEAR_SOLD_INK,
    "player_shop:NEAR_SELLER" => NEAR_SELLER,
    "player_shop:NEAR_SELLER_LIGHT" => NEAR_SELLER_LIGHT,
    "player_shop:NEAR_SELLER_BLUE" => NEAR_SELLER_BLUE,
    "player_shop:NEAR_SELLER_BLUE_LIGHT" => NEAR_SELLER_BLUE_LIGHT,
    "player_shop:NEAR_BAR" => NEAR_BAR,
    "player_shop:NEAR_BAR_LIGHT" => NEAR_BAR_LIGHT,
    "player_shop:NEAR_ARROW" => NEAR_ARROW,
    "player_shop:NEAR_ARROW_LIGHT" => NEAR_ARROW_LIGHT,
    "player_shop:TIER_OFF" => TIER_OFF,
    "player_shop:TIER_OFF_SOLD" => TIER_OFF_SOLD,
    "player_shop:TIER_SAME" => TIER_SAME,
    "player_shop:TIER_GAP" => TIER_GAP,
    "player_shop:OPEN_STORE" => OPEN_STORE,
    "player_shop:ENOUGH_OF_BUTTON" => ENOUGH_OF_BUTTON,
    "player_shop:NEAR_BUTTON" => NEAR_BUTTON,
    "player_shop:NEAR_BUTTON_LIGHT" => NEAR_BUTTON_LIGHT,
    "player_shop:LOG_EVERY" => LOG_EVERY,
}

#[cfg(test)]
#[allow(clippy::indexing_slicing)]
mod tests {
    use super::*;

    /// An empty window with a picture in the button's place. The first `covered` of the pixels that tell it lie under something black, and a browser's colours are off.
    fn with_button(which: usize, covered: usize, browser: bool) -> Pixels {
        let button = &BUTTONS[which];
        let (place, (height, width)) = (area_of(OPEN_STORE), (button.look.view().height(), button.look.view().width()));
        let telling: Vec<usize> = button.tells.iter().enumerate().filter(|(_, tells)| **tells).map(|(at, _)| at).take(covered).collect();
        let face = Pixels::by_rows(height, width, |row, into| {
            for (column, (pixel, drawn)) in into.iter_mut().zip(button.look.view().row(row)).enumerate() {
                let off = if browser { [3, 0, 4][(row + column) % 3] } else { 0 };
                *pixel = if telling.contains(&(row * width + column)) { BLACK } else { drawn.map(|value| value.saturating_add(off)) };
            }
        });
        with_parts(Pixels::by_rows(400, 512, |_, into| into.fill([90; 3])).view(), &[(place, face)])
    }

    fn telling(which: usize) -> usize {
        BUTTONS[which].tells.iter().filter(|tells| **tells).count()
    }

    #[test]
    fn buy_item_is_seen_in_another_player_s_shop_alone() {
        for browser in [false, true] {
            let [orange, grey, buy] = [0, 1, 2].map(|which| with_button(which, 0, browser));
            assert_eq!([&orange, &grey, &buy].map(|window| buy_item(window.view(), browser)), [false, false, true], "browser: {browser}");
            assert_eq!([&orange, &grey, &buy].map(|window| own_open(window.view(), browser)), [Some(false), Some(true), None], "browser: {browser}");
        }
    }

    #[test]
    fn no_pixel_that_tells_a_look_is_in_another() {
        for (which, button) in BUTTONS.iter().enumerate() {
            for other in BUTTONS.iter().enumerate().filter(|(other, _)| *other != which).map(|(_, other)| other) {
                assert!(beside(button.look.view(), other.look.view()).zip(&button.tells).all(|((one, other), tells)| !tells || one != other), "look {which}");
            }
        }
    }

    /// So many that a change of a few says nothing, and so far apart that a browser's colours do not make one look of two.
    #[test]
    fn each_look_has_enough_pixels_that_tell_it_from_the_others() {
        let found: Vec<(usize, usize)> = BUTTONS
            .iter()
            .enumerate()
            .map(|(which, button)| {
                let others = BUTTONS.iter().enumerate().filter(|(other, _)| *other != which).map(|(_, other)| other);
                let far = others.map(|other| {
                    let pixels = beside(button.look.view(), other.look.view()).zip(&button.tells).filter(|(_, tells)| **tells);
                    pixels.filter(|((one, other), _)| farthest(*one, *other) > NEAR_BUTTON || light_off(*one, *other, Some(LIGHT)) > NEAR_BUTTON_LIGHT).count()
                });
                (telling(which), far.min().unwrap_or(0))
            })
            .collect();
        assert!(found.iter().all(|(all, far)| *all >= 400 && 2 * far > *all), "{found:?}");
    }

    #[test]
    fn a_button_covered_by_more_than_half_says_nothing() {
        for browser in [false, true] {
            let half = telling(2) / 2;
            assert!(buy_item(with_button(2, half, browser).view(), browser), "browser: {browser}");
            assert!(!buy_item(with_button(2, half + 1, browser).view(), browser), "browser: {browser}");
            for own in [0, 1] {
                for covered in [telling(own) / 2, telling(own) / 2 + 1, telling(own)] {
                    assert!(!buy_item(with_button(own, covered, browser).view(), browser), "own look {own}, {covered} covered, browser: {browser}");
                }
            }
        }
        let cut = with_button(2, 0, false);
        assert!(!buy_item(cut.view().cut(Area { top: 0, left: 0, height: 100, width: 512 }), false));
    }

    #[test]
    fn a_price_is_a_whole_line_up_to_its_m() {
        let cases = [
            ("1 for 1 m", Some((1, 1))),
            ("690 for 49 mesos", Some((690, 49))),
            ("1 for 1,234,567 meso", Some((1, 1_234_567))),
            ("1 for 1234 mesos", None),
            ("1 for 12,34 mesos", None),
            ("1 for 1,234, mesos", None),
            ("1 for ,123 mesos", None),
            ("1 for 5 mesosm", None),
            ("1 for 5 ", None),
            (" for 5 mesos", None),
            ("1 for 5  mesos", None),
            ("", None),
        ];
        for (text, expected) in cases {
            assert_eq!(price_of(text), expected, "{text}");
        }
    }

    /// As `tests/test_player_shop.py` has it for the log.
    #[test]
    fn refused_sellers_are_told_at_most_once_a_minute() {
        let mut refusals = Refusals::default();
        assert_eq!(refusals.count(None, 0.0), None);
        let first = refusals.count(Some(Refused::Centring), 100.0);
        assert_eq!(
            first.as_deref(),
            Some("player shop: 1 seller name(s) left unread (1 not centred as the game centres them or holding a space, 0 matching no single text in the names font)")
        );
        assert_eq!(refusals.count(Some(Refused::Unmatched), 110.0), None);
        assert_eq!(refusals.count(Some(Refused::Centring), 159.9), None);
        assert!(refusals.count(None, 160.0).is_some_and(|line| line.contains(" 2 seller") && line.contains("(1 not") && line.contains(" 1 matching")));
        assert_eq!(refusals.count(None, 300.0), None);
    }
}
