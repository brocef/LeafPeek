//! Which pieces of LeafPeek's panels lie in plain view, each told by its own pixels (docs/design.md, section 12.5, "A picture for somebody else"). Follows
//! `leafpeek/host/plain_view.py`, where the measurements behind the numbers are told.
//!
//! A window that lies over a panel can hold another player's name, and LeafPeek does not find every window. So nothing here asks what lies over a piece. **A
//! piece counts only when its own pixels prove that nothing does:**
//!
//! - a slot, and a row of a shop: the whole light gap all round it, its own edges just inside that gap, and in a row nothing but text on the row's own colour,
//!   on its two lines
//! - the chosen slot: the lines of its blue frame, a light, a blue and a dark one
//! - the box with the mesos: its dark border all round, and a number that reads
//! - a coin, an arrow, the scroll bar's handle, the title, the status bar's labels: every pixel is that of LeafPeek's own picture of it
//! - a tab: a few pixels of one colour, which can hold no letter
//! - the status bar's level, job and numbers, which have no border: they read, and all beside the letters is the bar in the colour of its row
//!
//! What is larger than a slot or a row has to cross its border. What is smaller, and lies wholly inside, cannot be told from an item's picture in a slot, and
//! in a row only by its colours and its place.
//!
//! What cannot be proven is left out, also where only the mouse lies over it, and where the picture's edge cuts it. All places are x, y, width and height in
//! pixels of the interface.

use picture::colours::{brightness, light_off};
use picture::{Area, Mask, Pixels, View, dilated, marked};

use crate::panels::{AreaSpec, Context, Fault, PanelPlace, Reader};
use crate::tables::item_pictures::{EMPTY, SIZE, farthest};
use crate::tables::templates;
use crate::{inventory, player_shop, shop, slots, status_bar};

/// A place and its size: x, y, width and height.
pub type Rect = (i64, i64, i64, i64);
type Colour = [u8; 3];

/// How far a pixel may be from the colour that the game draws there: in brightness, which a browser sends for every pixel, and in the channel that is farthest
/// off, which takes some of its neighbours' colour.
const LIGHT: f32 = 5.0;
const CHANNEL: u8 = 40;
/// What breaks a border over fewer pixels than the lowest letters have, away from the corners, is a picture: an item's, or a finger of the mouse's hand.
const BREAK: usize = 4;
/// A line of text.
const TEXT_HIGH: usize = 11;

/// Every piece in plain view of this panel, which was found here in the context's picture, a browser's picture of the interface at its normal size. None for
/// a panel that has no pieces of its own.
pub fn pieces(context: &Context, panel: &str, place: PanelPlace) -> Option<Result<Vec<Rect>, Fault>> {
    let seen = Seen { context, x: place.x, y: place.y };
    let found = match panel {
        status_bar::NAME => of_status_bar(&seen),
        player_shop::NAME => Ok(of_player_shop(&seen)),
        shop::NAME => Ok(of_shop(&seen)),
        inventory::NAME => Ok(of_inventory(&seen)),
        _ => return None,
    };
    Some(found.map(|parts| parts.into_iter().map(|(x, y, width, height)| (x + place.x, y + place.y, width, height)).collect()))
}

/// The picture, asked by places in one panel. Follows `_Panel`.
struct Seen<'a> {
    context: &'a Context<'a>,
    x: i64,
    y: i64,
}

impl<'a> Seen<'a> {
    /// This part of the panel; None when not all of it is in the picture.
    fn cut(&self, (x, y, width, height): Rect) -> Option<View<'a>> {
        let whole = self.context.whole;
        let (left, top) = (usize::try_from(x + self.x).ok()?, usize::try_from(y + self.y).ok()?);
        let (width, height) = (usize::try_from(width).ok()?, usize::try_from(height).ok()?);
        (left + width <= whole.width() && top + height <= whole.height()).then(|| whole.cut(Area { top, left, height, width }))
    }

    /// Whether every pixel of this part is there and has one of these colours.
    fn has(&self, part: Rect, its: &[Colour], channel: u8) -> bool {
        self.cut(part).is_some_and(|area| area.rows().flatten().all(|&pixel| near(pixel, its, LIGHT, channel)))
    }

    /// Whether this line has only these colours, but for one break of at most BREAK pixels away from its ends: there a large item's own picture reaches over
    /// it. When it is more than one pixel wide, the breaks in all of its width count together.
    fn closed(&self, line: Rect, its: &[Colour], channel: u8) -> bool {
        let Some(area) = self.cut(line) else { return false };
        let other = |pixel: Option<Colour>| pixel.is_some_and(|pixel| !near(pixel, its, LIGHT, channel));
        let (rows, columns) = (0..area.height(), 0..area.width());
        let broken: Vec<bool> = if line.3 < line.2 {
            columns.map(|column| rows.clone().any(|row| other(area.pixel(row, column)))).collect()
        } else {
            rows.map(|row| columns.clone().any(|column| other(area.pixel(row, column)))).collect()
        };
        one_break(&broken)
    }

    /// Whether a slot itself begins just inside this part's edges, with its own dark line above and on the left, and its ground on the right and below. A
    /// window with the gap's own colour could else lie over all of it. On the left the count of the item can stand over the line, and below the item's shadow.
    /// A wide item's picture may reach over more of a side than BREAK, but then nothing there is as light as the gap.
    fn edged(&self, (x, y, width, height): Rect) -> bool {
        let its = [SLOT_LINE[0], SLOT_LINE[1], EMPTY];
        self.side((x, y, width, 1), &SLOT_LINE, false)
            && self.side((x, y, 1, height), &SLOT_LINE, true)
            && self.side((x + width - 1, y, 1, height), &its, false)
            && self.side((x, y + height - 1, width, 1), &its, false)
    }

    /// `count`: from the row COUNT_FROM on the count's dark outline can stand on this line.
    fn side(&self, line: Rect, its: &[Colour], count: bool) -> bool {
        let Some(area) = self.cut(line) else { return false };
        let sides = area.rows().flatten().enumerate().map(|(at, &pixel)| {
            let light = brightness(pixel) > LIGHTER;
            let other = !near(pixel, its, LIGHT, CHANNEL) && !slots::is_shadow(pixel, EMPTY, slots::NEAR_SHADOW);
            (other && (light || !count || at < COUNT_FROM), light)
        });
        let (broken, light): (Vec<bool>, Vec<bool>) = sides.unzip();
        let at_an_end = broken.first() == Some(&true) || broken.last() == Some(&true);
        one_break(&broken) || !(at_an_end || broken.iter().zip(&light).any(|(broken, light)| *broken && *light))
    }

    /// Whether this part is this picture, pixel for pixel.
    fn like(&self, part: Rect, look: View) -> bool {
        self.cut(part).is_some_and(|area| {
            (area.height(), area.width()) == (look.height(), look.width())
                && area.rows().flatten().zip(look.rows().flatten()).all(|(&seen, &its)| near(seen, &[its], ALIKE_LIGHT, ALIKE_CHANNEL))
        })
    }

    /// The part at this place that is this picture, if it is.
    fn picture(&self, x: i64, y: i64, look: View) -> Option<Rect> {
        Some((x, y, look.width() as i64, look.height() as i64)).filter(|part| self.like(*part, look))
    }
}

const ALIKE_LIGHT: f32 = 8.0;
const ALIKE_CHANNEL: u8 = 160;

fn one_break(broken: &[bool]) -> bool {
    let Some(first) = broken.iter().position(|broken| *broken) else { return true };
    let last = broken.iter().rposition(|broken| *broken).unwrap_or(first);
    first > 0 && last + 1 < broken.len() && last - first < BREAK
}

/// Whether the pixel has one of these colours. Follows `near`.
fn near(pixel: Colour, its: &[Colour], light: f32, channel: u8) -> bool {
    its.iter().any(|&colour| farthest(pixel, colour) <= channel && light_off(pixel, colour, None) <= light)
}

/// `count` rows of a picture, from this one on.
fn rows_of(look: &Pixels, top: usize, height: usize) -> View<'_> {
    look.view().cut(Area { top, left: 0, height, width: look.width() })
}

// The inventory.

/// Between the slots, and between the rows of a shop.
const GAP: [Colour; 1] = [slots::FRAME];
/// How far the gap may be from its colour, in the channel farthest off. As far as CHANNEL a pale ink, such as a light cream, would pass for the gap, and a
/// name in it would break nothing.
const GAP_CHANNEL: u8 = 20;
const SLOT_LINE: [Colour; 2] = [[193, 201, 206], [191, 202, 204]];
/// The gap is 246 bright, and the slot's ground 222.
const LIGHTER: f64 = 236.0;
/// The first row that the count's outline can have.
const COUNT_FROM: usize = slots::DIGITS_TOP - 1;
/// The blue frame of the chosen slot lies over the gap round it. Its light line is the last row that the slot above has, and its dark one the first of the slot
/// below.
const CHOSEN: [Colour; 6] = [[204, 136, 72], [198, 137, 85], [204, 152, 90], [220, 169, 123], [205, 152, 102], [169, 102, 49]];
const CHOSEN_LIGHT: [Colour; 3] = [[218, 170, 124], [234, 203, 174], [212, 168, 129]];
const CHOSEN_DARK: [Colour; 4] = [[122, 52, 7], [114, 51, 10], [169, 102, 49], [75, 19, 2]];
/// Along each side of that frame, the first pixel and the number of those in which all its three lines can be seen: a badge lies over its upper left corner,
/// and the lines of the next side begin at the others.
const ALONG: (i64, i64) = (8, 23);
/// The item and the yellow frame of a slot that the mouse points at touch these lines, so their colour may be farther off.
const CHOSEN_CHANNEL: u8 = 90;
const TAB_COLOURS: [Colour; 5] = [inventory::CHOSEN, inventory::FLASHING[0], inventory::FLASHING[1], inventory::FLASHING[2], [187, 187, 187]];
/// The box with the mesos, in the inventory and in the game's shop: its dark border, and what shows at its round corners.
const BOX_LINE: [Colour; 3] = [[109, 84, 54], [105, 83, 57], [101, 83, 59]];
const BOX_CORNER: [Colour; 2] = [[201, 178, 155], [221, 224, 218]];
const INVENTORY_BOX: Rect = (16, 261, 145, 16);
const SHOP_BOX: Rect = (358, 63, 92, 16);
const SLOT: i64 = SIZE as i64;

/// Follows `_inventory`.
fn of_inventory(seen: &Seen) -> Vec<Rect> {
    let mut found: Vec<Rect> = seen.picture(0, 0, templates::INVENTORY.colours().view()).into_iter().collect();
    let tabs = inventory::TABS.map(|(_, x)| (x as i64 - 2, inventory::TAB_ROW as i64, 5, 1));
    found.extend(tabs.into_iter().filter(|part| of_one_colour(seen, *part, &TAB_COLOURS, inventory::NEAR)));
    for (row, column) in (0..inventory::ROWS).flat_map(|row| (0..inventory::COLUMNS).map(move |column| (row, column))) {
        let (x, y) = ((inventory::FIRST.0 + column * inventory::PITCH.0) as i64, (inventory::FIRST.1 + row * inventory::PITCH.1) as i64);
        if slot(seen, x, y) {
            found.push((x - 1, y - 1, SLOT + 2, SLOT + 2));
        }
    }
    if number_box(seen, INVENTORY_BOX, inventory::TOTAL) {
        found.push(INVENTORY_BOX);
    }
    let AreaSpec { x, y, width, .. } = inventory::InventoryPart.area();
    let (bar, arrow) = (&*inventory::BAR, inventory::ARROW);
    for (n, down) in inventory::ARROWS.into_iter().enumerate() {
        let part = (x, y + down as i64, width, arrow as i64);
        if [&bar.blue, &bar.grey].into_iter().any(|look| seen.like(part, rows_of(look, n * arrow, arrow))) {
            found.push(part);
        }
    }
    let handle = bar.handle.height();
    let places = (arrow..=inventory::ARROWS[1].saturating_sub(handle)).map(|down| (x, y + down as i64, width, handle as i64));
    found.extend(places.filter(|part| seen.like(*part, bar.handle.view())));
    found
}

/// Whether all of this part has the same one of these colours.
fn of_one_colour(seen: &Seen, part: Rect, colours: &[Colour], channel: u8) -> bool {
    colours.iter().any(|colour| seen.has(part, &[*colour], channel))
}

/// Whether all the gap between this slot and those beside it is in plain view, and the slot begins inside it; or the line round it belongs to the frame of the
/// chosen slot. Follows `_slot`.
fn slot(seen: &Seen, x: i64, y: i64) -> bool {
    let round = [(x - 1, y - 1, SLOT + 2, 1), (x - 1, y + SLOT, SLOT + 2, 1), (x - 1, y, 1, SLOT), (x + SLOT, y, 1, SLOT)];
    if round.into_iter().all(|side| seen.has(side, &CHOSEN, CHANNEL)) {
        return chosen_frame(seen, x, y);
    }
    if !seen.edged((x, y, SLOT, SLOT)) {
        return false;
    }
    let (across, down) = (inventory::PITCH.0 as i64 - SLOT, inventory::PITCH.1 as i64 - SLOT);
    // Above and on the left; below and on the right.
    [(CHOSEN_DARK.as_slice(), -1, -1), (CHOSEN_LIGHT.as_slice(), SLOT, 1)].into_iter().all(|(frame, first, way)| {
        let rows: Vec<Rect> = (0..down).map(|out| (x - 1, y + first + way * out, SLOT + 2, 1)).collect();
        let columns: Vec<Rect> = (0..across).map(|out| (x + first + way * out, y, 1, SLOT)).collect();
        gap(seen, &rows, frame) && gap(seen, &columns, frame)
    })
}

/// Whether the gap on one side of a slot is closed: all its lines, from the slot outwards, with their breaks counted together. One line can fall between two
/// letters of a name without a plate; the whole gap is wider than what is between them. When the slot there is the chosen one, two lines of its `frame` lie
/// over the last two. Follows `_gap`.
fn gap(seen: &Seen, lines: &[Rect], frame: &[Colour]) -> bool {
    let Some(areas) = lines.iter().map(|line| seen.cut(*line)).collect::<Option<Vec<View>>>() else { return false };
    let long = areas.first().map_or(0, |area| area.width() * area.height());
    let (mut plain, mut beside) = (vec![false; long], vec![false; long]);
    for (outwards, area) in areas.iter().enumerate() {
        let (its, channel) = match areas.len() - outwards {
            1 => (CHOSEN.as_slice(), CHANNEL),
            2 => (frame, CHANNEL),
            _ => (GAP.as_slice(), GAP_CHANNEL),
        };
        for ((&pixel, plain), beside) in area.rows().flatten().zip(&mut plain).zip(&mut beside) {
            *plain |= !near(pixel, &GAP, LIGHT, GAP_CHANNEL);
            *beside |= !near(pixel, its, LIGHT, channel);
        }
    }
    one_break(&plain) || one_break(&beside)
}

/// Whether the blue line round this slot is the middle one of the chosen slot's frame: on every side a light line lies before it, above or on the left, and a
/// dark one after it. Blue alone proves nothing, since the game's dialogs have a ground of that blue in which a whole slot has room. The dark line below is not
/// asked for: the yellow frame of the slot there lies over it. Follows `_chosen_frame`.
fn chosen_frame(seen: &Seen, x: i64, y: i64) -> bool {
    let (first, long) = ALONG;
    let lines = |its: &[Colour], rows: &[i64], columns: &[i64]| {
        rows.iter().all(|row| seen.has((x + first, y + row, long, 1), its, CHOSEN_CHANNEL))
            && columns.iter().all(|column| seen.has((x + column, y + first, 1, long), its, CHOSEN_CHANNEL))
    };
    lines(&CHOSEN_LIGHT, &[-2, SLOT - 1], &[-2, SLOT - 1]) && lines(&CHOSEN_DARK, &[0], &[0, SLOT + 1])
}

/// A white box with a dark border, and in it nothing but a number at its place. Follows `_number_box`.
fn number_box(seen: &Seen, (x, y, width, height): Rect, number: Area) -> bool {
    let (right, bottom) = (x + width - 1, y + height - 1);
    let sides = [(x + 1, y, width - 2, 1), (x + 1, bottom, width - 2, 1), (x, y + 1, 1, height - 2), (right, y + 1, 1, height - 2)];
    let corners = [(x, y), (right, y), (x, bottom), (right, bottom)];
    if !sides.into_iter().all(|side| seen.has(side, &BOX_LINE, CHANNEL)) || !corners.into_iter().all(|(x, y)| seen.has((x, y, 1, 1), &BOX_CORNER, CHANNEL)) {
        return false;
    }
    let Some(inside) = seen.cut((x + 1, y + 1, width - 2, height - 2)) else { return false };
    let its = Area { top: number.top - y as usize - 1, left: number.left - x as usize - 1, ..number };
    let is_ink = |pixel: Colour| near(pixel, &[shop::BLACK, shop::INK], LIGHT, CHANNEL);
    let in_place = |row: usize, column: usize| (its.top..its.top + its.height).contains(&row) && (its.left..its.left + its.width).contains(&column);
    let only_number = inside
        .rows()
        .enumerate()
        .all(|(row, pixels)| pixels.iter().enumerate().all(|(column, &pixel)| near(pixel, &[shop::WHITE], LIGHT, CHANNEL) || (in_place(row, column) && is_ink(pixel))));
    let ink = || marked(inside.cut(its), |pixel| is_ink(*pixel));
    only_number && shop::DIGITS.of(seen.context.letters).read(ink().view(), None).is_some()
}

// The two shops, whose rows are drawn alike.

/// Of a row: the item's picture, and the box with its text beside it, from the row's corner.
const ROW_HIGH: i64 = 35;
const SLOT_WIDE: i64 = 35;
const TEXT_LEFT: i64 = 37;
const TEXT_WIDE: i64 = 162;
/// The light line above a sold row, left of it, and between its picture and its text.
const SOLD_GAP: [Colour; 1] = [[253, 253, 252]];
/// The first row of the name, how far below it the game's shop has the price, and the first column in which a letter was seen.
const NAME_LINE: usize = 5;
const NPC_PRICE_BELOW: usize = 18;
const TEXT_FROM: usize = 2;
/// The row of the thin line between the two lines of text.
const DIVIDER: usize = 17;
const DIVIDER_COLOUR: [Colour; 1] = [[255, 255, 253]];
/// How many columns of the gap's colour stand beside a row.
const GAP_LEFT: i64 = 3;
const GAP_RIGHT: i64 = 5;
/// The small coin in the text of a row of the game's shop.
const NPC_COIN: Area = Area { top: 20, left: 42 - TEXT_LEFT as usize, height: 13, width: 13 };
/// Where the first row's picture is on the two sides of the game's shop. Follows `shop.PICTURE`.
const NPC_ROWS: [(i64, i64); 2] = [(4, 126), (234, 126)];

/// Whether the gap all round the row and between its picture and its text is there, the row's own edges stand inside it, and nothing but text on the row's own
/// colour is in the box. Follows `_row`.
fn row(seen: &Seen, x: i64, y: i64, ink: Colour, npc: bool) -> bool {
    let (wide, down) = (TEXT_LEFT + TEXT_WIDE + 2, ROW_HIGH + 2);
    let in_the_gap = |lines: &[Rect]| lines.iter().all(|line| seen.closed(*line, &GAP, GAP_CHANNEL));
    if !in_the_gap(&[(x - 1, y - 2, wide, 1), (x - 1, y + ROW_HIGH, wide, 2), (x - GAP_LEFT, y - 1, GAP_LEFT - 1, down), (x + TEXT_LEFT + TEXT_WIDE, y - 1, GAP_RIGHT, down)]) {
        return false;
    }
    let text = |width: i64, height: i64, ink: &[Colour], ground: &[Colour]| seen.cut((x + TEXT_LEFT, y, width, height)).is_some_and(|area| only_text(area, ink, ground, npc));
    if in_the_gap(&[(x - 1, y - 1, wide, 1), (x - GAP_LEFT, y - 1, GAP_LEFT, down), (x + SLOT_WIDE, y - 1, 2, down)]) {
        return seen.edged((x, y, SLOT_WIDE, ROW_HIGH))
            && (text(TEXT_WIDE, ROW_HIGH, &[ink], &shop::PLAIN) || text(TEXT_WIDE, ROW_HIGH, &[shop::INK, shop::WHITE], &shop::SELECTED));
    }
    // A sold row is as light as the gap. Its text's box has a darker line on the right and at the bottom, and its slot at the bottom.
    let light = [(x - 1, y - 1, wide - 2, 1), (x - 1, y - 1, 1, down - 2), (x + SLOT_WIDE, y - 1, 2, down - 2)];
    let dark = [(x + TEXT_LEFT + TEXT_WIDE - 1, y, 1, ROW_HIGH), (x + TEXT_LEFT, y + ROW_HIGH - 1, TEXT_WIDE, 1)];
    let (sold_ink, sold_ground) = player_shop::SOLD;
    light.into_iter().all(|line| seen.closed(line, &SOLD_GAP, CHANNEL))
        && dark.into_iter().all(|line| seen.has(line, &shop::PLAIN, CHANNEL))
        && seen.closed((x + 1, y + ROW_HIGH - 1, SLOT_WIDE - 1, 1), &[EMPTY], CHANNEL)
        && text(TEXT_WIDE - 1, ROW_HIGH - 1, &[sold_ink], &[sold_ground])
}

/// Whether the box has the row's own colour everywhere, but for letters on its two lines. Follows `_only_text`.
fn only_text(area: View, ink: &[Colour], ground: &[Colour], npc: bool) -> bool {
    let price = NAME_LINE + if npc { NPC_PRICE_BELOW } else { player_shop::PRICE_BELOW };
    let on_a_line = |row: usize| [NAME_LINE, price].into_iter().any(|top| (top..top + TEXT_HIGH).contains(&row));
    let in_the_coin =
        |row: usize, column: usize| npc && (NPC_COIN.top..NPC_COIN.top + NPC_COIN.height).contains(&row) && (NPC_COIN.left..NPC_COIN.left + NPC_COIN.width).contains(&column);
    area.rows().enumerate().all(|(row, pixels)| {
        let (text, divider) = (on_a_line(row), row.abs_diff(DIVIDER) <= 1);
        pixels.iter().enumerate().all(|(column, &pixel)| {
            let has = |its: &[Colour]| near(pixel, its, LIGHT, CHANNEL);
            has(ground) || (text && column >= TEXT_FROM && has(ink)) || (divider && has(&DIVIDER_COLOUR)) || in_the_coin(row, column)
        })
    })
}

/// Follows `_rows`.
fn rows(seen: &Seen, (x, top): (i64, i64), ink: Colour, npc: bool, found: &mut Vec<Rect>) {
    let wide = TEXT_LEFT + TEXT_WIDE + 2;
    for y in (0..shop::ROWS).map(|row| top + (row * shop::PITCH) as i64) {
        if row(seen, x, y, ink, npc) {
            found.push((x - 1, y - 2, wide, ROW_HIGH + 4));
            // By this a reader tells that nothing covers the row.
            let beside = (x - 1 + wide, y - 2, crate::shop_rows::BESIDE as i64, ROW_HIGH + 4);
            if seen.has(beside, &GAP, GAP_CHANNEL) {
                found.push(beside);
            }
        }
    }
}

/// Follows `_player_shop`.
fn of_player_shop(seen: &Seen) -> Vec<Rect> {
    let (x, y) = player_shop::COIN;
    let Some(coin) = seen.picture(x as i64, y as i64, templates::PLAYER_SHOP.colours().view()) else { return Vec::new() };
    let mut found = vec![coin];
    let (first_x, first_y, ..) = player_shop::ROW_PLACE;
    rows(seen, (first_x as i64, first_y as i64), shop::BLACK, false, &mut found);
    let (bar, arrow) = (&*player_shop::BAR, player_shop::ARROW);
    let (left, top, width, height) = player_shop::TRACK;
    let (left, top, width) = (left as i64, top as i64, width as i64);
    for (n, down) in [player_shop::ARROWS.0, player_shop::ARROWS.1].into_iter().enumerate() {
        let part = (left, down as i64, width, arrow as i64);
        if [&bar.blue, &bar.grey].into_iter().any(|look| seen.like(part, rows_of(look, n * arrow, arrow))) {
            found.push(part);
        }
    }
    let mut plain: Vec<bool> = (0..height).map(|down| seen.like((left, top + down as i64, width, 1), bar.empty.view())).collect();
    let thumb = bar.thumb.height();
    for down in 0..(height + 1).saturating_sub(thumb) {
        if seen.like((left, top + down as i64, width, thumb as i64), bar.thumb.view()) {
            plain.iter_mut().skip(down).take(thumb).for_each(|plain| *plain = true);
        }
    }
    let mut first = 0;
    for stretch in plain.chunk_by(|one, next| one == next) {
        // A window of nearly the track's grey can look like it in single lines.
        if stretch.first() == Some(&true) && stretch.len() > TEXT_HIGH {
            found.push((left, top + first, width, stretch.len() as i64));
        }
        first += stretch.len() as i64;
    }
    found
}

/// Follows `_shop`.
fn of_shop(seen: &Seen) -> Vec<Rect> {
    let (x, y) = shop::COIN;
    let Some(coin) = seen.picture(x as i64, y as i64, templates::SHOP.colours().view()) else { return Vec::new() };
    let mut found = vec![coin];
    if number_box(seen, SHOP_BOX, shop::TOTAL) {
        found.push(SHOP_BOX);
    }
    let tabs = shop::TABS.into_iter().map(|(_, x)| x).chain([shop::ALL, shop::BUY_BACK]).map(|x| (x as i64 - 2, shop::TAB_ROW as i64, 5, 1));
    found.extend(tabs.filter(|part| of_one_colour(seen, *part, &[shop::CHOSEN, shop::NOT_CHOSEN], shop::NEAR)));
    NPC_ROWS.into_iter().for_each(|first| rows(seen, first, shop::INK, true, &mut found));
    found
}

// The status bar.

/// The columns of the level's two orange tiles, in all rows of its place.
const TILES: [std::ops::Range<usize>; 2] = [0..11, 12..23];
/// The rows of the numbers after each label.
const NUMBER_ROWS: (i64, i64) = (-7, 12);
/// The bar beside the level's tiles is at most 35 bright.
const DARK: f64 = 60.0;
/// How far the bar may be from its colour: at most 4.3 in brightness, and 74 in a channel at normal size, beside a green bracket.
const BAR_LIGHT: f32 = 5.0;
const BAR_CHANNEL: u8 = 90;
/// The bar's colour in the first of the numbers' rows; in the others it is that behind the job.
const BEHIND_FIRST: Colour = [98, 93, 88];

/// The status bar's texts stand on the bar without a border of their own, and the character's name is written there too. So each has to read as what belongs
/// there: a level, a job that LeafPeek knows, a number. Follows `_status_bar`.
fn of_status_bar(seen: &Seen) -> Result<Vec<Rect>, Fault> {
    let label = |its: &status_bar::Label| seen.picture(its.x, its.y, its.picture.view());
    let Some(badge) = label(&status_bar::LV) else { return Ok(Vec::new()) };
    let mut found = vec![badge];
    let place = |reader: &dyn Reader| {
        let AreaSpec { x, y, width, height, .. } = reader.area();
        (x, y, width, height)
    };
    let reads = |reader: &dyn Reader| match seen.cut(place(reader)) {
        Some(area) => reader.read(area, seen.context).map(|readings| readings.first().is_some_and(|reading| reading.value.is_some())),
        None => Ok(false),
    };
    let level = place(&status_bar::Level);
    if reads(&status_bar::Level)? && seen.cut(level).is_some_and(beside_the_tiles) {
        found.push(level);
    }
    if reads(&status_bar::Job)? {
        found.push(place(&status_bar::Job));
    }
    // After each label, as far as the bar is of one colour in each row.
    let numbers: [(&status_bar::Label, &dyn Reader, i64, i64); 3] =
        [(&status_bar::HP, &status_bar::HP_TEXT, 225, 89), (&status_bar::MP, &status_bar::MP_TEXT, 335, 90), (&status_bar::EXP, &status_bar::Exp, 451, 102)];
    let (top, height) = NUMBER_ROWS;
    for (its, reader, left, width) in numbers {
        let Some(its) = label(its) else { continue };
        found.push(its);
        let part = (left, top, width, height);
        if reads(reader)? && seen.cut(part).is_some_and(on_the_bar) {
            found.push(part);
        }
    }
    Ok(found)
}

/// Whether all but the level's two tiles is the dark bar. Follows `_beside_the_tiles`.
fn beside_the_tiles(area: View) -> bool {
    area.rows().all(|pixels| pixels.iter().enumerate().all(|(column, &pixel)| TILES.iter().any(|tile| tile.contains(&column)) || brightness(pixel) < DARK))
}

/// Whether everything but the bright letters and the pixels beside them is the bar. Follows `_on_the_bar`.
fn on_the_bar(area: View) -> bool {
    let beside: Mask = dilated(status_bar::number_ink(area).view(), 3, 3);
    let behind = std::iter::once(BEHIND_FIRST).chain(status_bar::JOB.rows.map(|colour| colour.map(|value| value as u8)));
    area.rows()
        .zip(beside.view().rows())
        .zip(behind)
        .all(|((pixels, skip), colour)| pixels.iter().zip(skip).all(|(&pixel, &[skip])| skip != 0 || near(pixel, &[colour], BAR_LIGHT, BAR_CHANNEL)))
}
