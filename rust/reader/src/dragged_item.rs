//! What tells which item of the inventory the player drags: the hand, the item's picture in its description, and the slots whose item can be the one that is drawn
//! at the closed hand. Python has no such reader. One picture alone tells no item: whoever wants to know it follows several (`leafpeek_market::to_sell`).
//!
//! **An item at the hand** is drawn half see-through: each pixel is the middle between the item's and what lies behind, give or take one step for rounding. The slot
//! still shows the item meanwhile. So for each slot one can work out what would have to lie behind, and the item fits when that is a possible colour at every pixel.
//! Items that look alike fit too: a Red Potion at the hand can be an Orange Potion.
//!
//! **In a browser's pictures** the colours are not exact, and only brightness comes for every pixel. So the fit is asked by brightness alone, and items that differ in colour
//! alone fit each other. That costs an answer at most: a slot that fits too much says "not certain". It is read only with the interface at double size, and not beside
//! another player's shop. The search for the hand costs the most, so it is made as small as it can be (`hand_near`).

use picture::colours::{LIGHT, as_sent, light_off};
use picture::{Area, View, dilated, halved};
use types::dragged_item::{PICTURE_COLUMNS, PICTURE_ROWS};
use types::{DraggedItem, Fitting, Reading, Value};

use crate::descriptions::{DescriptionPanel, HAND_OFF, TIPS, hovered_corner, hovered_points};
use crate::inventory::{COLUMNS, FIRST, InventoryPart, InventoryWindow, PITCH, ROWS, TAB_ROW, tab};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::player_shop::{PlayerShopWindow, is_anothers, shop_in};
use crate::pointer::{self, Placed};
use crate::slots;
use crate::tables::item_pictures::{EMPTY, SIZE, farthest};
use crate::to_sell::{self, ToSellWindow};

/// The name of the panel, of its reader and of its value.
pub const NAME: &str = "dragged_item";

/// The only form of the hand that was seen to drag an item.
const DRAGS: &str = "closed";
/// Where the item is drawn: rows and columns from the closed hand's picture. Where the game draws its interface doubled, the hand and the item are rounded apart,
/// each by one pixel at most, when the mouse stands on an odd pixel.
const PLACES: [(i64, i64); 4] = [(-4, -5), (-5, -5), (-4, -6), (-5, -6)];
/// The hand and the item at it lie so far round the hand's corner, in both directions, and the frame of a slot under them counts as covered too.
const BEFORE: i64 = 6;
const AFTER: i64 = 34;
/// The rows and columns of a slot in which an item's own pixels are looked for. Below them stands the count.
const OWN: Area = Area { top: 2, left: 2, height: PICTURE_ROWS, width: PICTURE_COLUMNS };
/// The fewest pixels to compare.
const LEAST: usize = 30;
/// The corners of each slot, as row, column and colour. No item reaches them, and whatever lies over a part of a slot covers one: another window is larger than a
/// slot, and a cooldown's band darkens the lower two.
const CORNERS: [(usize, usize, [u8; 3]); 4] = [(0, 0, [190, 201, 206]), (0, SIZE - 1, [190, 201, 206]), (SIZE - 1, 0, [190, 201, 206]), (SIZE - 1, SIZE - 1, EMPTY)];
/// How dark a shadow can make the empty colour, and how far it may be from that.
const SHADED: std::ops::RangeInclusive<f64> = 0.4..=1.001;
const NEAR_SHADED: f64 = 1.5;

// From a browser
/// The same two for the empty colour and its shadow. Off the blocks of colour a strong colour runs into the empty ground beside it. Under 14 such a pixel passed for the
/// item's own and ruled its own slot out, for 17 of 808 made drags of the shipped items; under 20 for 4, at the price of one more item that fits. `FEW` is for those.
const SHADED_THERE: std::ops::RangeInclusive<f64> = 0.38..=1.03;
const NEAR_SHADED_THERE: f64 = 20.0;
/// How far a slot's corner may be from its colour, in a channel and in brightness.
const NEAR_CORNER: (u8, f32) = (24, 3.0);
/// How far the brightness of what would have to lie behind an item may be outside 0 to 255. The right slot's was at most 2.1 outside, in real pictures and in made ones,
/// and another item's at least 166 at its worst pixel. In single channels the right one is up to 65 outside, so they are not asked.
const BEHIND: f32 = 6.0;
/// With no more pixels than these outside, nobody knows whether the slot's item is the one at the hand. An item's strong colours can run into a few pixels of the empty ground,
/// also in its own slot, and an item whose own slot is ruled out can be taken for another one that fits.
const FEW: usize = 4;
/// The size of the inventory's window and of a player's shop, and so far round them, or round a hand, it is looked for: its picture begins left of and above its tip.
const INVENTORY: (i64, i64) = (174, 276);
const SHOP: (i64, i64) = (512, 440);
const AROUND: i64 = 16;
/// Where a description draws its item, doubled: rows from its own corner, and columns, 5 for equipment and 4 for other items.
const DRAWN: usize = 20;
const DRAWN_ACROSS: [usize; 2] = [5, 4];

pub struct DraggedItemPanel;

impl Panel for DraggedItemPanel {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        if context.browser && (context.start.is_none() || shop_in(context).is_none_or(|shop| is_anothers(shop, context))) {
            return Err(NotFound::because("not_open"));
        }
        // Only over a player's shop does it matter which item is dragged
        PlayerShopWindow.locate(context)?;
        InventoryWindow.locate(context)
    }

    fn only_when_needed(&self) -> bool {
        true
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&DraggedItemReader]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet(NAME)] }
    }
}

struct DraggedItemReader;

impl Reader for DraggedItemReader {
    fn name(&self) -> &'static str {
        NAME
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: INVENTORY.0, height: INVENTORY.1, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let corner = (area.area().left as i64, area.area().top as i64);
        let description = match DescriptionPanel.locate(context) {
            Err(why) if why.reason == "not_open" => None,
            place => Some(place.ok().and_then(|_| hovered_corner(context))),
        };
        let hands = if context.browser { hand_near(corner, description.is_some(), context)? } else { pointer::finds(context.whole, context)? };
        let hand = if let [hand] = hands[..] { Some(hand) } else { None };
        let mut found = DraggedItem {
            hand: hand.map(|hand| hand.name().into()),
            mouse: hand.and_then(|hand| pointed_at(hand, corner)),
            tab: tab(area.cut(Area { top: TAB_ROW, left: 0, height: 1, width: area.width() }), context.browser).map(Into::into),
            part: part(corner, context)?,
            near: context.browser,
            ..DraggedItem::default()
        };
        if let Some(place) = description {
            found.description = true;
            found.described = place.and_then(|place| described(context, place));
            found.at_description = place.zip(hand).filter(|_| context.browser).map(|(place, hand)| is_at(hand, place));
        } else if let Some(hand) = hand.filter(|hand| hand.name() == DRAGS) {
            slots_that_fit(context, corner, hand, &mut found);
        }
        // Over the window "To sell" the mouse is on no slot, since the window covers those under it. With a description open it is on the item that is described
        if description.is_none() && found.mouse.is_some() && hand.is_some_and(|hand| is_on_to_sell(hand, context)) {
            found.mouse = None;
        }
        Ok(vec![Reading::of(Value::DraggedItem(found))])
    }
}

/// The hands in a browser's picture that matter for the inventory with this corner. A search of the whole picture for every form takes as long as all other reading, so:
/// - with an item's description open the hand is over the inventory, and is looked for over the shop too only where it is not there. One farther off is none;
/// - without one only a closed hand says anything, so that form alone is looked for, and all forms where one was found. It is looked for everywhere: on its way to the shop
///   it can pass beside both windows, and a picture without it would end the drag.
fn hand_near(corner: (i64, i64), description: bool, context: &Context) -> Result<Vec<Placed>, Fault> {
    let all_forms = |left: i64, top: i64, right: i64, bottom: i64| -> Result<Vec<Placed>, Fault> {
        let from = |place: i64| usize::try_from(place - AROUND).unwrap_or(0);
        let to = |place: i64, from: usize| usize::try_from(place + AROUND).unwrap_or(0).saturating_sub(from);
        let (left, top) = (from(left), from(top));
        let area = context.whole.cut(Area { top, left, height: to(bottom, top), width: to(right, left) });
        let (down, across) = (area.area().top as i64, area.area().left as i64);
        Ok(pointer::finds(area, context)?.into_iter().map(|hand| hand.moved(down, across)).collect())
    };
    let end = (corner.0 + INVENTORY.0, corner.1 + INVENTORY.1);
    if description {
        let found = all_forms(corner.0, corner.1, end.0, end.1)?;
        if !found.is_empty() {
            return Ok(found);
        }
        let shop = shop_in(context).unwrap_or(PanelPlace { x: corner.0, y: corner.1 });
        return all_forms(corner.0.min(shop.x), corner.1.min(shop.y), end.0.max(shop.x + SHOP.0), end.1.max(shop.y + SHOP.1));
    }
    let closed = pointer::form_near(DRAGS, context.whole);
    let [one] = closed[..] else { return Ok(closed) };
    let there = all_forms(one.left, one.top, one.left + SIZE as i64, one.top + SIZE as i64)?;
    // At the edge of what is searched here a few pale pixels can pass for another closed hand, so only one at the place where it was found counts
    Ok(there.into_iter().filter(|hand| hand.name() == DRAGS && (hand.left, hand.top) == (one.left, one.top)).collect())
}

/// Where the mouse points with this hand, as a column and a row.
fn tip(hand: Placed) -> Option<(i64, i64)> {
    TIPS.iter().find(|(form, ..)| *form == hand.name()).map(|(_, right, down)| (hand.left + right, hand.top + down))
}

/// Whether this hand points where the description with this corner says that the mouse is.
fn is_at(hand: Placed, corner: PanelPlace) -> bool {
    let near = |here: (i64, i64), point: (i64, i64)| (here.0 - point.0).abs() <= HAND_OFF && (here.1 - point.1).abs() <= HAND_OFF;
    tip(hand).is_some_and(|here| hovered_points((corner.x, corner.y, 0, 0)).into_iter().any(|point| near(here, point)))
}

/// Whether the mouse points at the window "To sell" with this hand.
fn is_on_to_sell(hand: Placed, context: &Context) -> bool {
    let within = |place: i64, start: i64, length: i64| (start..start + length).contains(&place);
    tip(hand).zip(ToSellWindow.locate(context).ok()).is_some_and(|((x, y), window)| within(x, window.x, to_sell::WINDOW.0) && within(y, window.y, to_sell::WINDOW.1))
}

/// The slot that the mouse points at with this hand.
fn pointed_at(hand: Placed, corner: (i64, i64)) -> Option<i64> {
    let (x, y) = tip(hand)?;
    let (x, y) = (x - corner.0 - FIRST.0 as i64, y - corner.1 - FIRST.1 as i64);
    let (column, row) = (x.div_euclid(PITCH.0 as i64), y.div_euclid(PITCH.1 as i64));
    ((0..COLUMNS as i64).contains(&column) && (0..ROWS as i64).contains(&row)).then_some(row * COLUMNS as i64 + column)
}

fn part(corner: (i64, i64), context: &Context) -> Result<Option<String>, Fault> {
    let spec = InventoryPart.area();
    let Some(bar) = cut(context.whole, corner.0 + spec.x, corner.1 + spec.y, spec.width as usize, spec.height as usize) else { return Ok(None) };
    Ok(match InventoryPart.read(bar, context)?.pop().and_then(|reading| reading.value) {
        Some(Value::Text(all)) => Some(all),
        Some(Value::Whole(row)) => Some(row.to_string()),
        _ => None,
    })
}

/// The part of the picture at this place, if all of it lies in the picture.
fn cut(picture: View<'_>, x: i64, y: i64, width: usize, height: usize) -> Option<View<'_>> {
    let part = picture.cut(Area { top: usize::try_from(y).ok()?, left: usize::try_from(x).ok()?, height, width });
    ((part.height(), part.width()) == (height, width)).then_some(part)
}

/// Whether the pixel of a slot is the item's own: neither the empty colour nor a shadow on it.
fn is_own(pixel: [u8; 3], browser: bool) -> bool {
    let (shaded, near) = if browser { (SHADED_THERE, NEAR_SHADED_THERE) } else { (SHADED, NEAR_SHADED) };
    let (seen, empty) = (pixel.map(f64::from), EMPTY.map(f64::from));
    let times = seen.iter().zip(empty).map(|(seen, empty)| seen / empty).sum::<f64>() / 3.0;
    !(shaded.contains(&times) && seen.iter().zip(empty).all(|(seen, empty)| (seen - times * empty).abs() <= near))
}

/// The item's picture as a text (`types::dragged_item`), of a slot or of the same place in a description, where nobody knows which pixels are the item's. `only_own`: leave
/// out what is not the item's, in a browser's picture or in the game's own.
fn written(picture: View, only_own: Option<bool>) -> String {
    let pixel = |[blue, green, red]: &[u8; 3]| {
        if only_own.is_some_and(|browser| !is_own([*blue, *green, *red], browser)) { "------".to_owned() } else { format!("{blue:02x}{green:02x}{red:02x}") }
    };
    picture.cut(OWN).rows().flatten().map(pixel).collect()
}

/// The item's picture in the description with this corner, at its normal size. Of the two places where it can stand it is the one at which its pixels are alike by twos; what
/// lies behind the see-through box is not doubled. From a browser no two are quite alike, so there it is the one at which they differ less.
///
/// It is drawn twice as large there as in the slot, so its colours come cleaner. It is given as a slot would show it, to be compared with one.
fn described(context: &Context, corner: PanelPlace) -> Option<String> {
    let doubled = |across: usize| cut(context.whole, corner.x + across as i64, corner.y + DRAWN as i64, 2 * SIZE, 2 * SIZE);
    // The less, the more alike
    let unlike = |picture: View| {
        let own = picture.cut(Area { top: 2 * OWN.top, left: 2 * OWN.left, height: 2 * OWN.height, width: 2 * OWN.width });
        let twos = own.rows().flat_map(|row| row.as_chunks::<2>().0);
        if context.browser { twos.map(|[one, other]| light_off(*one, *other, Some(LIGHT)).powi(2)).sum() } else { twos.filter(|[one, other]| one != other).count() as f32 }
    };
    let [one, other] = DRAWN_ACROSS.map(|across| doubled(across).map(|picture| (unlike(picture), picture)));
    let picture = match (one, other) {
        (Some((one, picture)), Some((other, _))) if one < other => picture,
        (Some((one, _)), Some((other, picture))) if other < one => picture,
        _ => return None,
    };
    if !context.browser {
        return Some(written(picture::every_other(picture).view(), None));
    }
    let (down, across) = context.start.unwrap_or_default();
    Some(written(as_sent(halved(picture).view(), down, across).view(), None))
}

/// Each slot with an item that can be the one at this closed hand, and each of which that is not known.
fn slots_that_fit(context: &Context, corner: (i64, i64), hand: Placed, found: &mut DraggedItem) {
    // From a browser the hand's colours run over its edge
    let solid = if context.browser { dilated(hand.solid().view(), 3, 3) } else { hand.solid() };
    let places = if context.start.is_some() { &PLACES[..] } else { &PLACES[..1] };
    // What is drawn at each place where the item can stand, and which of its pixels the hand leaves in sight
    let drawn: Vec<_> = places.iter().map(|(down, right)| (cut(context.whole, hand.left + right, hand.top + down, SIZE, SIZE), (*down, *right))).collect();
    for number in 0..ROWS * COLUMNS {
        let (x, y) = (corner.0 + (FIRST.0 + number % COLUMNS * PITCH.0) as i64, corner.1 + (FIRST.1 + number / COLUMNS * PITCH.1) as i64);
        let near = |slot: i64, hand: i64| slot + AFTER >= hand - BEFORE && slot <= hand + AFTER;
        let covered = near(x, hand.left) && near(y, hand.top);
        let slot = cut(context.whole, x, y, SIZE, SIZE).filter(|slot| !covered && in_sight(*slot, context.browser));
        if slot.is_some_and(|slot| slots::is_empty(slot, context.browser)) {
            continue;
        }
        let fit = slot.map(|slot| (slot, drawn.iter().map(|(drawn, place)| fits(slot, (*drawn)?, solid.view(), *place, context.browser)).collect::<Vec<_>>()));
        match fit {
            Some((slot, fit)) if fit.contains(&Some(true)) => found.fits.push(Fitting { slot: number as i64, picture: written(slot, Some(context.browser)) }),
            Some((_, fit)) if !fit.contains(&None) => {}
            _ => found.unknown.push(number as i64),
        }
    }
}

/// Whether nothing lies over any part of the slot, not even a cooldown's band.
fn in_sight(slot: View, browser: bool) -> bool {
    let (channel, light) = NEAR_CORNER;
    let same = |seen: [u8; 3], drawn: [u8; 3]| if browser { farthest(seen, drawn) <= channel && light_off(seen, drawn, Some(LIGHT)) <= light } else { seen == drawn };
    CORNERS.iter().all(|(row, column, colour)| slot.pixel(*row, *column).is_some_and(|seen| same(seen, *colour)))
}

/// Whether what is drawn here can be the slot's item over something, with the hand over a part of it; None where nobody can tell. `solid`: the hand's pixels.
fn fits(slot: View, drawn: View, solid: View<1>, (down, right): (i64, i64), browser: bool) -> Option<bool> {
    let (mut compared, mut impossible) = (0, 0);
    for (row, (own, drawn)) in slot.rows().zip(drawn.rows()).enumerate().skip(OWN.top).take(OWN.height) {
        for (column, (own, drawn)) in own.iter().zip(drawn).enumerate().skip(OWN.left).take(OWN.width) {
            let hand = usize::try_from(row as i64 + down).ok().zip(usize::try_from(column as i64 + right).ok());
            if !is_own(*own, browser) || hand.and_then(|(row, column)| solid.pixel(row, column)).is_some_and(|[solid]| solid != 0) {
                continue;
            }
            compared += 1;
            let possible = if browser {
                let light = |pixel: &[u8; 3]| pixel.iter().zip(LIGHT).map(|(value, weight)| f32::from(*value) * weight).sum::<f32>();
                (-BEHIND..=255.0 + BEHIND).contains(&(2.0 * light(drawn) - light(own)))
            } else {
                own.iter().zip(drawn).all(|(own, drawn)| (-1..=256).contains(&(2 * i16::from(*drawn) - i16::from(*own))))
            };
            impossible += usize::from(!possible);
        }
    }
    let nobody_knows = compared < LEAST || browser && (1..=FEW).contains(&impossible);
    (!nobody_knows).then_some(impossible == 0)
}
