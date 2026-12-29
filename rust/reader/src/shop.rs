//! An open NPC shop: the visible rows, the chosen tabs and the player's mesos. Follows `leafpeek/builtin/shop.py`, where the reasons for the numbers
//! stand.
//!
//! The player can move the window, so it is found by its coin. Its text is dark (white in the row selected in the stock) and not smoothed, on one
//! colour. So any other colour in a row means that the mouse, a description or a dialog covers it, and the row is not read. The exception is the game's
//! own button for recharging throwing stars. A cover of the row's own colour cannot be seen, so each line of a row must also begin where the game
//! begins it.

use std::sync::LazyLock;

use picture::colours::{brightness, near, snapped};
use picture::{Area, Finder, Font, FontFile, Mask, PerSet, ROUGH, SPACE, View, columns, dilated, either, marked};
use types::{Reading, Shop, ShopItem, Value};

use crate::kept;
use crate::names::{FONT, item_name, shop_texts};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::pointer;
use crate::shop_rows::{self, Layout, Line, TextBox};
use crate::slots;
use crate::tables::item_pictures::{FINGERPRINT, Fingerprint};
use crate::tables::items::{self, Category, Item};
use crate::tables::templates;

// Everything here is counted from the window's corner.
/// The coin beside the mesos: its column and row.
pub(crate) const COIN: (usize, usize) = (341, 64);
/// Where the mesos are.
pub(crate) const TOTAL: Area = Area { top: 67, left: 360, height: 10, width: 88 };
/// How many rows each side shows, how far apart they are, and where the first one's name is.
pub(crate) const ROWS: usize = 6;
pub(crate) const PITCH: usize = 40;
const FIRST: usize = 131;
/// The width of a row from its name to the end of its colour.
const WIDTH: usize = 157;
/// The first row's slot begins at this row of the window. A slot is a square of so many pixels; a count begins at its corner, and the picture itself 2
/// pixels further.
const SLOT_FIRST: usize = 126;
const SLOT: usize = 36;

pub(crate) const INK: [u8; 3] = [51; 3];
pub(crate) const WHITE: [u8; 3] = [255; 3];
pub(crate) const BLACK: [u8; 3] = [0; 3];
/// Both lines of every row begin at this column of their place, before the first letter's own empty column.
const ROW_PEN: i32 = 1;
/// The fewest empty columns between a price and the M of "Mesos"; digits are closer together.
const M_GAP: usize = 5;
/// The colours behind the text, of a row and of a selected one.
pub(crate) const PLAIN: [[u8; 3]; 1] = [[227, 217, 205]];
pub(crate) const SELECTED: [[u8; 3]; 3] = [[41, 153, 231], [63, 171, 245], [51, 140, 214]];
/// Where the black edge of the button "Rech." is in a row, and its colours, the second under the mouse.
const BUTTON: usize = 127;
const BUTTON_COLOURS: [[u8; 3]; 2] = [[28, 154, 216], [0, 162, 242]];
pub(crate) const TAB_ROW: usize = 97;
pub(crate) const TABS: [(&str, usize); 4] = [("equip", 261), ("use", 311), ("setup", 351), ("etc", 396)];
/// The two tabs of the left side: the stock, and what was sold.
pub(crate) const ALL: usize = 26;
pub(crate) const BUY_BACK: usize = 91;
pub(crate) const CHOSEN: [u8; 3] = [129, 101, 234];
pub(crate) const NOT_CHOSEN: [u8; 3] = [175, 172, 172];
/// The part of a row's slot cut as the player shop cuts its slots, where the scroll tiers' pictures were measured.
const TIER_CUT: Area = Area { top: 4, left: 0, height: 32, width: 32 };
/// How many rows at the bottom of a scroll's part a count of two digits or more can cover.
const COUNT_ROWS: usize = 2;

// In a browser's pictures colours are near, not exact.
/// The window's pixels within this of its colours are taken as those colours.
pub(crate) const NEAR: u8 = 12;
/// Text is told by brightness there: the ink is 51 bright, the backgrounds at least 149.
const INK_BELOW: f64 = 100.0;
/// A pixel this near a background colour is background; so is one beside ink, which takes some of the ink's colour.
const NEAR_BACKGROUND: u8 = 24;
/// The text's dark pixels are this near its colour; a dark box's are not.
const NEAR_INK: u8 = 16;
/// The coin's largest mean squared difference for each value.
const NEAR_COIN: f64 = 400.0;
/// Every colour that the readers compare exactly.
const COLOURS: [[u8; 3]; 11] = [INK, PLAIN[0], SELECTED[0], SELECTED[1], SELECTED[2], BUTTON_COLOURS[0], BUTTON_COLOURS[1], CHOSEN, NOT_CHOSEN, BLACK, WHITE];

/// The name of the panel, of its reader and of the value it gives.
pub const NAME: &str = "shop";

static COIN_FINDER: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(templates::SHOP.colours(), None));
pub(crate) static DIGITS: PerSet<Font> = PerSet::new(|letters| Font::load(FontFile::Mesos, letters));

pub struct ShopWindow;

impl Panel for ShopWindow {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let coin = COIN_FINDER.as_ref().ok_or(Fault("the coin's picture is of no use"))?;
        let found = if context.browser { coin.places_or_near(context.whole, NEAR_COIN, ROUGH) } else { coin.places(context.whole) };
        match found[..] {
            [place] => Ok(PanelPlace { x: place.left as i64 - COIN.0 as i64, y: place.top as i64 - COIN.1 as i64 }),
            _ => Err(NotFound::because("not_open")),
        }
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&ShopReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition { announced: false, ..ValueDefinition::new("shop") }] }
    }
}

struct ShopReader;

impl Reader for ShopReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: 461, height: 376, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let over = pointer::hand_over(area, false, context)?;
        let over = over.as_ref().map(Mask::view);
        let tabs = Tabs::of(area, context.browser);
        let own_tab = tabs.own();
        // What the player can sell is of the chosen tab's category; the stock may be of any
        let (stock, mut covered) = side(area, Side::Stock, None, over, context)?;
        let (own, own_covered) = side(area, Side::Own, items::in_tab(own_tab), over, context)?;
        covered.extend(own_covered);
        let shop = Shop { stock, own, own_tab: own_tab.map(Into::into), buy_back: tabs.buy_back(), mesos: mesos(area, context), covered };
        Ok(vec![Reading::of(Value::Shop(shop))])
    }
}

/// The left side of the window, which shows the stock or what was sold, and the right side with what the player can sell.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Side {
    Stock,
    Own,
}

impl Side {
    /// The column at which a row's slot begins.
    fn left(self) -> usize {
        match self {
            Self::Stock => 4,
            Self::Own => 234,
        }
    }
}

/// How a row lies in the part of the window that it is told from: its slot, its lines and the gap round it.
const TEXT: TextBox = TextBox { left: 42, top: shop_rows::ABOVE, width: WIDTH };
const SLOT_TOP: usize = SLOT_FIRST + shop_rows::ABOVE - FIRST;
/// The price stands so many rows below the name, and begins so many columns after it, behind the row's small coin.
const LINES: [Line; 2] = [Line { down: 0, right: 0 }, Line { down: 18, right: 15 }];
const LINE_HEIGHT: usize = 11;
const LAYOUT: Layout = Layout { text: TEXT, lines: LINES, place: Area { top: SLOT_TOP, left: 0, height: SLOT, width: TEXT.left + WIDTH } };
/// The row's small coin, counted from the part's top and the name's left: no text, and not the row's one colour.
const COIN_PLACE: Area = Area { top: shop_rows::ABOVE + 15, left: 0, height: 13, width: 13 };

type Rows = (Vec<Option<ShopItem>>, Vec<Option<bool>>);

/// The rows of one side, and what `Shop::covered` says of each. `over`: where the pointer's hand is over the window. Follows `_side`.
fn side(window: View, side: Side, among: Option<Category>, over: Option<View<1>>, context: &Context) -> Result<Rows, Fault> {
    let (mut found, mut covered) = (Vec::new(), Vec::new());
    for row in 0..ROWS {
        let part = Area { top: FIRST + row * PITCH - shop_rows::ABOVE, left: side.left(), height: shop_rows::HEIGHT, width: TEXT.left + WIDTH + 1 + shop_rows::BESIDE };
        let hand = over.map(|over| over.cut(part)).filter(|hand| hand.rows().flatten().any(|pixel| pixel[0] != 0));
        let given = window.cut(part);
        let key = |key: &mut kept::Key| {
            key.pixels(given).number(usize::from(side == Side::Stock)).number(among.map_or(0, |category| category as usize + 1));
            if let Some(hand) = hand {
                key.pixels(hand);
            }
        };
        // Two windows' rows and as many again are remembered
        let Some((mut item, its)) = kept::answer(context, "shop row", 48, key, || read_row(given, side, among, hand, context))? else { break };
        if let Some(item) = &mut item {
            let numbers = [side.left(), SLOT_FIRST + row * PITCH, TEXT.left + WIDTH, SLOT].map(|number| number as i64);
            item.place = Some(numbers.into());
        }
        found.push(item);
        covered.push(its);
    }
    Ok((found, covered))
}

/// A row that was read, or None, and what `Shop::covered` says of it.
type Row = (Option<ShopItem>, Option<bool>);

/// The row in this part of the window, without its place, and what `Shop::covered` says of it; or None where the list has ended. `over`: where the
/// pointer's hand is over the part. Follows `_row`.
fn read_row(given: View, side: Side, among: Option<Category>, over: Option<View<1>>, context: &Context) -> Result<Option<Row>, Fault> {
    let browser = context.browser;
    let exact = if browser { Some(snapped(given, &COLOURS, NEAR)) } else { None };
    let part = exact.as_ref().map_or(given, |exact| exact.view());
    // `more`: rows of pixels above and below the line
    let line =
        |line: Line, more: usize| part.cut(Area { top: TEXT.top + line.down - more, left: TEXT.left + line.right, height: LINE_HEIGHT + 2 * more, width: WIDTH - line.right });
    let [first, second] = LINES;
    let recharge = rechargeable(line(first, 0), browser);
    // A line of dark text has no white pixel. A browser's white was never measured.
    let white = side == Side::Stock && !browser && line(first, 0).rows().flatten().any(|pixel| *pixel == WHITE);
    let read = |place: Line, until: usize| if white { white_line(first_columns(line(place, 1), until), context) } else { dark_line(first_columns(line(place, 0), until), context) };

    let name = read(first, if recharge { BUTTON - 1 } else { WIDTH })?;
    if name.as_deref() == Some("") {
        return Ok(None);
    }
    let name = name.and_then(|name| item_name(&name, among));
    let price = if recharge {
        price_before_recharge(line(second, usize::from(white)), context)?.as_deref().and_then(number)
    } else {
        read(second, WIDTH)?.as_deref().and_then(|text| number(text.strip_suffix(" Mesos")?))
    };
    let (Some(name), Some(price)) = (name, price) else { return Ok(Some((None, covered(part, given, over, browser)))) };
    let inside = Area { top: SLOT_TOP, left: 0, height: SLOT, width: SLOT };
    let slot = part.cut(inside);
    let count = slots::count(slot, 0, false, over.map(|over| over.cut(inside)), context.letters, browser);
    let (name, item) = named(name, among, slot, count);
    Ok(Some((Some(ShopItem { name, price, count, id: item.and_then(Item::id).map(i64::from), place: None }), None)))
}

fn first_columns<const N: usize>(area: View<N>, width: usize) -> View<N> {
    area.cut(Area { top: 0, left: 0, height: area.height(), width })
}

/// The number that a text such as "24,500" shows, or None for any other text.
pub(crate) fn number(text: &str) -> Option<i64> {
    let digits = |group: &str| group.bytes().all(|c| c.is_ascii_digit());
    let mut groups = text.split(',');
    let first = groups.next().filter(|first| (1..=3).contains(&first.len()) && digits(first))?;
    let mut whole = first.to_owned();
    for group in groups {
        if group.len() != 3 || !digits(group) {
            return None;
        }
        whole.push_str(group);
    }
    whole.parse().ok()
}

/// The only text with this ink that begins at `ROW_PEN`, every capital I as l (the font has no I), or None. A text that begins elsewhere has lost its
/// beginning under a cover of the row's own colour, which cannot be seen: "500 Mesos" of "24,500 Mesos". Follows `_text`.
fn text_of(ink: View<1>, context: &Context) -> Result<Option<String>, Fault> {
    let texts = shop_texts(ink, Some(ROW_PEN), context.letters).map_err(|_| Fault("the letters of the shop's rows are of no use"))?;
    // spaces could explain what is hidden: "   Elixir"
    Ok(<[String; 1]>::try_from(texts).ok().map(|[text]| text).filter(|text| !text.starts_with(' ')))
}

/// The text's pixels: exactly its colour in the game's own pictures; dark ones in a browser's, where its edges take some of the background's colour.
fn ink_of(area: View, browser: bool) -> Mask {
    if browser { marked(area, |pixel| brightness(*pixel) < INK_BELOW) } else { marked(area, |pixel| *pixel == INK) }
}

/// Whether everything that is not text is one of these backgrounds, so nothing covers the text. Follows `_free`.
fn free(area: View, ink: &Mask, backgrounds: &[[u8; 3]], browser: bool) -> bool {
    let beside = browser.then(|| dilated(ink.view(), 3, 3));
    let (text, limit) = (beside.as_ref().unwrap_or(ink), if browser { NEAR_BACKGROUND } else { 0 });
    let ground = near(area, backgrounds, limit);
    text.view().rows().flatten().zip(ground.view().rows().flatten()).all(|(text, ground)| text[0] != 0 || ground[0] != 0)
}

fn uncovered(area: View, ink: &Mask, browser: bool) -> bool {
    free(area, ink, &PLAIN, browser) || free(area, ink, &SELECTED, browser)
}

fn any(mask: View<1>) -> bool {
    mask.rows().flatten().any(|pixel| pixel[0] != 0)
}

/// Whether there is ink in the last two columns: such a text may go on.
fn reaches_the_end(ink: &Mask) -> bool {
    any(ink.view().cut(Area { top: 0, left: ink.width().saturating_sub(2), height: ink.height(), width: 2 }))
}

/// The text as the font reads it, every capital I as l; "" when there is none, or None when something covers it or it cannot be read. Follows `_line`.
fn dark_line(area: View, context: &Context) -> Result<Option<String>, Fault> {
    let ink = ink_of(area, context.browser);
    if !uncovered(area, &ink, context.browser) || reaches_the_end(&ink) {
        return Ok(None);
    }
    if any(ink.view()) { text_of(ink.view(), context) } else { Ok(Some(String::new())) }
}

/// The name that a row of this side shows at the first of its lines, or None where there is none or it does not read. `window`: the shop's own part of the game's own
/// picture. For learning letters. Follows `_name_line`, and what `_row_text` of `descriptions.py` gives it.
pub(crate) fn name_in_row(window: View, own: bool, row: usize, among: Option<Category>, context: &Context) -> Result<Option<String>, Fault> {
    let left = if own { Side::Own } else { Side::Stock }.left();
    let text = dark_line(window.cut(Area { top: FIRST + row * PITCH, left: left + TEXT.left, height: LINE_HEIGHT, width: WIDTH }), context)?;
    Ok(text.filter(|text| !text.is_empty()).and_then(|text| item_name(&text, among)))
}

/// What each row of a side shows, and its slot as a 32 x 32 picture, up to the end of the list, whatever its category. `window`: the shop's own part of the game's own
/// picture; `over`: where the pointer's hand is over it. For the tool that learns the items' pictures. Follows `_rows` and `slot`.
pub fn rows_with_slots<'a>(window: View<'a>, own: bool, over: Option<View<1>>, context: &Context) -> Result<Vec<(Option<ShopItem>, Area, View<'a>)>, Fault> {
    let which = if own { Side::Own } else { Side::Stock };
    let (rows, _) = side(window, which, None, over, context)?;
    let slot = |row: usize| Area { top: SLOT_FIRST + row * PITCH + 2, left: which.left() + 2, height: 32, width: 32 };
    Ok(rows.into_iter().enumerate().map(|(row, item)| (item, slot(row), window.cut(slot(row)))).collect())
}

/// Which row of this side holds this point, counted from the window's corner. As `name_in_row`.
pub(crate) fn row_at((x, y): (i64, i64), own: bool) -> Option<usize> {
    let left = if own { Side::Own } else { Side::Stock }.left();
    let (across, down) = (usize::try_from(x).ok()?.checked_sub(left)?, usize::try_from(y).ok()?.checked_sub(SLOT_FIRST)?);
    (across < TEXT.left + WIDTH && down % PITCH < SLOT && down / PITCH < ROWS).then_some(down / PITCH)
}

/// The same for white text, which counts only on a selected row's colours. `area` has one more row of pixels above the text and one below it: they hold no
/// text, so white in them is something white that reaches into the line. Follows `_white_line`.
fn white_line(area: View, context: &Context) -> Result<Option<String>, Fault> {
    let ink = marked(area, |pixel| *pixel == WHITE);
    let rows = |top: usize, height: usize| ink.view().cut(Area { top, left: 0, height, width: area.width() });
    let last = area.height().saturating_sub(1);
    if any(rows(0, 1)) || any(rows(last, 1)) || reaches_the_end(&ink) || !free(area, &ink, &SELECTED, false) {
        return Ok(None);
    }
    if any(ink.view()) { text_of(rows(1, last.saturating_sub(1)), context) } else { Ok(Some(String::new())) }
}

/// Whether the row of this name has the button for recharging. The mouse may cover a part of it. Follows `_rechargeable`.
fn rechargeable(line: View, browser: bool) -> bool {
    let column = |left: usize| line.cut(Area { top: 1, left, height: 8, width: 1 });
    // In a browser's picture the column beside the black edge takes some of its colour; two in, the button's own colour comes through
    let (edge, inside) = (column(BUTTON), column(BUTTON + if browser { 2 } else { 1 }));
    let black = edge.rows().flatten().all(|pixel| if browser { brightness(*pixel) < INK_BELOW } else { *pixel == BLACK });
    black && BUTTON_COLOURS.iter().any(|colour| inside.rows().flatten().all(|pixel| pixel == colour))
}

/// The price's number, where the game writes the price of recharging over the end of "Mesos". Everything up to the M must be free. Follows
/// `_price_before_recharge`.
fn price_before_recharge(area: View, context: &Context) -> Result<Option<String>, Fault> {
    let font = FONT.of(context.letters);
    let m = font.glyph("M").ok_or(Fault("the letters have no M"))?;
    let ink = ink_of(area, context.browser);
    let runs = columns(ink.view());
    for (end, left) in runs.iter().zip(runs.iter().skip(1)).map(|(one, next)| (one.end, next.start)) {
        if left - end < M_GAP {
            continue;
        }
        let its = ink.view().cut(Area { top: 0, left, height: ink.height(), width: m.ink.width() }).copied();
        let before = first_columns(ink.view(), left + m.ink.width()).copied();
        if its != m.ink || !uncovered(first_columns(area, before.width()), &before, context.browser) {
            return Ok(None);
        }
        let price = text_of(first_columns(ink.view(), left), context)?;
        let gap = |price: &String| Some(font.glyph(price.get(price.len().checked_sub(1)?..)?)?.after + SPACE + m.before);
        return Ok(price.filter(|price| gap(price) == i32::try_from(left - end).ok()));
    }
    Ok(None)
}

/// The fingerprint of the tier's icon that a row's slot shows. Under a count of two digits or more, which covers the part's last rows, the icon whose
/// other rows are exactly the same, or None. Otherwise the part's own fingerprint. Follows `_tier_icon`.
fn tier_icon(slot: View, count: Option<i64>) -> Option<Fingerprint> {
    let part = slot.cut(TIER_CUT).cut(FINGERPRINT);
    if count.is_none_or(|count| count < 10) {
        return Some(Fingerprint::of_part(part));
    }
    items::icon_above(part.cut(Area { top: 0, left: 0, height: FINGERPRINT.height - COUNT_ROWS, width: FINGERPRINT.width }))
}

/// The row's name and item. A name that the game shortened ("Return Scroll - Nearest To...") is given in full when the tables leave one name that it can
/// be. Otherwise the shown text and None, as for a name that is not in the tables. Follows `_named`.
fn named(shown: String, among: Option<Category>, slot: View, count: Option<i64>) -> (String, Option<&'static Item>) {
    if shown.ends_with("...") {
        return items::shown_anywhere(&shown, || tier_icon(slot, count), among).map_or((shown, None), |(name, item)| (name.to_owned(), item));
    }
    let item = items::named(&shown, among);
    (item.map_or(shown, |item| item.name.to_owned()), item) // the table's spelling, which can have a curly apostrophe
}

/// Which pixels of a row's part have a colour that the row itself can have: its text's, its background's, and the coin. Follows `_known`.
fn known(part: View, browser: bool) -> Mask {
    let area = part.cut(TEXT.part());
    let selected = part.cut(Area { top: TEXT.top - 2, left: TEXT.left, height: 1, width: WIDTH }).rows().flatten().any(|pixel| *pixel == SELECTED[0]);
    let backgrounds: &[[u8; 3]] = if selected { &SELECTED } else { &PLAIN };
    let known = if browser {
        // Beside the text, a pixel takes some of its colour. White text was never recorded there, so it is not known
        let text = near(area, &[INK], NEAR_INK);
        either(dilated(text.view(), 3, 3).view(), near(area, backgrounds, NEAR_BACKGROUND).view())
    } else {
        marked(area, |pixel| *pixel == INK || selected && *pixel == WHITE || backgrounds.contains(pixel))
    };
    let coin = |row: usize, column: usize| (COIN_PLACE.top..COIN_PLACE.top + COIN_PLACE.height).contains(&row) && column < COIN_PLACE.width;
    let values = known.view().rows().enumerate().flat_map(|(row, pixels)| pixels.iter().enumerate().map(move |(column, pixel)| if coin(row, column) { [255] } else { *pixel }));
    Mask::new(known.height(), known.width(), values.collect()).unwrap_or_default()
}

/// What `Shop::covered` says of the row in this part of the window, which could not be read. `given` is the part before its near colours were put onto the
/// exact ones. Any unknown colour in either line leaves the row unread. Follows `_covered`.
fn covered(part: View, given: View, over: Option<View<1>>, browser: bool) -> Option<bool> {
    shop_rows::covered(given, &LAYOUT, known(part, browser).view(), &LINES, over, browser)
}

/// The window's row of tabs, in exact colours.
struct Tabs(Vec<[u8; 3]>);

impl Tabs {
    fn of(window: View, browser: bool) -> Self {
        let row = window.cut(Area { top: TAB_ROW, left: 0, height: 1, width: window.width() });
        Self(if browser { snapped(row, &COLOURS, NEAR).view().row(0).to_vec() } else { row.row(0).to_vec() })
    }

    fn is(&self, x: usize, colour: [u8; 3]) -> bool {
        self.0.get(x) == Some(&colour)
    }

    /// The chosen tab of the player's side, when it and the others are all seen. Follows `_own_tab`.
    fn own(&self) -> Option<&'static str> {
        let mut chosen = TABS.iter().filter(|(_, x)| self.is(*x, CHOSEN));
        let others = TABS.iter().filter(|(_, x)| self.is(*x, NOT_CHOSEN)).count();
        chosen.next().filter(|_| others == TABS.len() - 1).map(|(tab, _)| *tab)
    }

    /// Whether the left side lists what was sold. Follows `_buy_back`.
    fn buy_back(&self) -> Option<bool> {
        if self.is(BUY_BACK, CHOSEN) { Some(true) } else { self.is(ALL, CHOSEN).then_some(false) }
    }
}

/// The player's mesos. Follows `_mesos`.
fn mesos(window: View, context: &Context) -> Option<i64> {
    let (given, browser) = (window.cut(TOTAL), context.browser);
    let area = if browser { snapped(given, &COLOURS, NEAR) } else { given.copied() };
    let ink = ink_of(area.view(), browser);
    if !free(area.view(), &ink, &[WHITE], browser) {
        return None;
    }
    number(&DIGITS.of(context.letters).read(ink.view(), None)?)
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "shop:COIN" => COIN,
    "shop:TOTAL" => (TOTAL.left, TOTAL.top, TOTAL.width, TOTAL.height),
    "shop:ROWS" => ROWS,
    "shop:PITCH" => PITCH,
    "shop:FIRST" => FIRST,
    "shop:WIDTH" => WIDTH,
    "shop:INK" => INK[0],
    "shop:WHITE" => WHITE,
    "shop:ROW_PEN" => ROW_PEN,
    "shop:M_GAP" => M_GAP,
    "shop:PLAIN" => PLAIN,
    "shop:SELECTED" => SELECTED,
    "shop:BUTTON" => BUTTON,
    "shop:BUTTON_COLOURS" => BUTTON_COLOURS,
    "shop:TAB_ROW" => TAB_ROW,
    "shop:TABS" => TABS,
    "shop:NEAR" => NEAR,
    "shop:INK_BELOW" => INK_BELOW,
    "shop:NEAR_BACKGROUND" => NEAR_BACKGROUND,
    "shop:NEAR_COIN" => NEAR_COIN,
    "shop:ALL" => ALL,
    "shop:BUY_BACK" => BUY_BACK,
    "shop:CHOSEN" => CHOSEN,
    "shop:NOT_CHOSEN" => NOT_CHOSEN,
    "shop:TIER_CUT" => TIER_CUT,
    "shop:COUNT_ROWS" => COUNT_ROWS,
    "shop:TEXT" => TEXT.left,
    "shop:SLOT_TOP" => SLOT_TOP,
    "shop:NEAR_INK" => NEAR_INK,
    "shop:COLOURS" => COLOURS,
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use picture::{Grid, LetterError, LetterSet, Pixels};

    use super::*;

    /// A row's part of the window on its plain colour, with its two lines, of which the first `hidden` columns after the pen are covered in the row's colour.
    fn row(name: &str, price: &str, hidden: usize) -> Result<Pixels, LetterError> {
        let mut drawn = Grid::filled(shop_rows::HEIGHT, TEXT.left + WIDTH + 1 + shop_rows::BESIDE, PLAIN[0]);
        for (text, line) in [(name, LINES[0]), (price, LINES[1])].into_iter().filter(|(text, _)| !text.is_empty()) {
            let ink = FONT.of(LetterSet::Crossover).draw(text, Some(WIDTH - line.right), Some(ROW_PEN))?;
            for (down, its) in ink.view().rows().enumerate() {
                let pixels = drawn.row_mut(TEXT.top + line.down + down).iter_mut().skip(TEXT.left + line.right);
                pixels.zip(its).skip(hidden).filter(|(_, ink)| ink[0] != 0).for_each(|(pixel, _)| *pixel = INK);
            }
        }
        Ok(Pixels::new(drawn.height(), drawn.width(), drawn.values().to_vec()).unwrap_or_default())
    }

    #[test]
    fn a_row_is_read_and_one_whose_beginning_is_hidden_is_not() -> Result<(), String> {
        for browser in [false, true] {
            let read = |name: &str, price: &str, hidden: usize| {
                let (row, pointer) = (row(name, price, hidden).map_err(|error| error.to_string())?, Cell::new(None));
                let context = Context {
                    browser,
                    letters: LetterSet::Crossover,
                    whole: row.view(),
                    start: None,
                    kept: None,
                    pointer: &pointer,
                    refused: &Cell::new(None),
                    shop: &Cell::default(),
                };
                read_row(row.view(), Side::Own, Some(Category::Etc), None, &context).map_err(|fault| fault.0.to_owned())
            };
            let found = read("lron Ore", "24,500 Mesos", 0)?.and_then(|(item, _)| item).map(|item| (item.name, item.price, item.count, item.id));
            assert_eq!(found, Some(("Iron Ore".to_owned(), 24_500, None, Some(4_010_001))));
            assert_eq!(read("Mana Elixir", "24,500 Mesos", 17)?.map(|(item, _)| item), Some(None)); // "500 Mesos" is a whole text too
            assert_eq!(read("", "", 0)?, None);
        }
        Ok(())
    }

    #[test]
    fn a_number_has_its_commas_where_they_belong() {
        let cases = [("7", Some(7)), ("1,203,456", Some(1_203_456)), ("1203", None), ("12,34", None), (",123", None), ("", None), ("+12", None)];
        for (text, expected) in cases {
            assert_eq!(number(text), expected, "{text}");
        }
    }
}
