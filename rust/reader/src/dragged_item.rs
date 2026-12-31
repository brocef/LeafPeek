//! What tells which item of the inventory the player drags: the hand, the item's picture in its description, and the slots whose item can be the one that is drawn
//! at the closed hand. Python has no such reader. One picture alone tells no item: whoever wants to know it follows several (`leafpeek_market::to_sell`).
//!
//! **An item at the hand** is drawn half see-through: each pixel is the middle between the item's and what lies behind, give or take one step for rounding. The slot
//! still shows the item meanwhile. So for each slot one can work out what would have to lie behind, and the item fits when that is a possible colour at every pixel.
//! Items that look alike fit too: a Red Potion at the hand can be an Orange Potion.
//!
//! In a browser's pictures the colours are not exact, so nothing is looked for there.

use picture::{Area, View};
use types::dragged_item::{PICTURE_COLUMNS, PICTURE_ROWS};
use types::{DraggedItem, Fitting, Reading, Value};

use crate::descriptions::{DescriptionPanel, TIPS, hovered_corner};
use crate::inventory::{COLUMNS, FIRST, InventoryPart, InventoryWindow, PITCH, ROWS, TAB_ROW, tab};
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::player_shop::PlayerShopWindow;
use crate::pointer::{self, Placed};
use crate::slots;
use crate::tables::item_pictures::{EMPTY, SIZE};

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
/// Where a description draws its item, doubled: rows from its own corner, and columns, 5 for equipment and 4 for other items.
const DRAWN: usize = 20;
const DRAWN_ACROSS: [usize; 2] = [5, 4];

pub struct DraggedItemPanel;

impl Panel for DraggedItemPanel {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        if context.browser {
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
        AreaSpec { x: 0, y: 0, width: 174, height: 276, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[NAME]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let corner = (area.area().left as i64, area.area().top as i64);
        let hands = pointer::finds(context.whole, context)?;
        let hand = if let [hand] = hands[..] { Some(hand) } else { None };
        let mut found = DraggedItem {
            hand: hand.map(|hand| hand.name().into()),
            mouse: hand.and_then(|hand| pointed_at(hand, corner)),
            tab: tab(area.cut(Area { top: TAB_ROW, left: 0, height: 1, width: area.width() }), false).map(Into::into),
            part: part(corner, context)?,
            ..DraggedItem::default()
        };
        match DescriptionPanel.locate(context) {
            Err(why) if why.reason == "not_open" => {
                if let Some(hand) = hand.filter(|hand| hand.name() == DRAGS) {
                    slots_that_fit(context, corner, hand, &mut found);
                }
            }
            place => {
                found.description = true;
                found.described = place.ok().and_then(|_| described(context.whole, hovered_corner(context)?));
            }
        }
        Ok(vec![Reading::of(Value::DraggedItem(found))])
    }
}

/// The slot that the mouse points at with this hand.
fn pointed_at(hand: Placed, corner: (i64, i64)) -> Option<i64> {
    let (_, right, down) = TIPS.iter().find(|(form, ..)| *form == hand.name())?;
    let (x, y) = (hand.left + right - corner.0 - FIRST.0 as i64, hand.top + down - corner.1 - FIRST.1 as i64);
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
fn is_own(pixel: [u8; 3]) -> bool {
    let (seen, empty) = (pixel.map(f64::from), EMPTY.map(f64::from));
    let times = seen.iter().zip(empty).map(|(seen, empty)| seen / empty).sum::<f64>() / 3.0;
    !(SHADED.contains(&times) && seen.iter().zip(empty).all(|(seen, empty)| (seen - times * empty).abs() <= NEAR_SHADED))
}

/// The item's picture as a text (`types::dragged_item`), of a slot or of the same place in a description, where nobody knows which pixels are the item's.
fn written(picture: View, only_own: bool) -> String {
    let pixel = |[blue, green, red]: &[u8; 3]| if only_own && !is_own([*blue, *green, *red]) { "------".to_owned() } else { format!("{blue:02x}{green:02x}{red:02x}") };
    picture.cut(OWN).rows().flatten().map(pixel).collect()
}

/// The item's picture in the description with this corner, at its normal size. Of the two places where it can stand it is the one at which more pixels are alike by
/// twos; what lies behind the see-through box is not doubled.
fn described(whole: View, place: PanelPlace) -> Option<String> {
    let doubled = |across: usize| cut(whole, place.x + across as i64, place.y + DRAWN as i64, 2 * SIZE, 2 * SIZE);
    let alike = |picture: View| {
        let own = picture.cut(Area { top: 2 * OWN.top, left: 2 * OWN.left, height: 2 * OWN.height, width: 2 * OWN.width });
        own.rows().map(|row| row.as_chunks::<2>().0.iter().filter(|[one, other]| one == other).count()).sum::<usize>()
    };
    let [one, other] = DRAWN_ACROSS.map(|across| doubled(across).map(|picture| (alike(picture), picture)));
    let picture = match (one, other) {
        (Some((one, picture)), Some((other, _))) if one > other => picture,
        (Some((one, _)), Some((other, picture))) if other > one => picture,
        _ => return None,
    };
    Some(written(picture::every_other(picture).view(), false))
}

/// Each slot with an item that can be the one at this closed hand, and each of which that is not known.
fn slots_that_fit(context: &Context, corner: (i64, i64), hand: Placed, found: &mut DraggedItem) {
    let solid = hand.solid();
    let places = if context.start.is_some() { &PLACES[..] } else { &PLACES[..1] };
    // What is drawn at each place where the item can stand, and which of its pixels the hand leaves in sight
    let drawn: Vec<_> = places.iter().map(|(down, right)| (cut(context.whole, hand.left + right, hand.top + down, SIZE, SIZE), (*down, *right))).collect();
    for number in 0..ROWS * COLUMNS {
        let (x, y) = (corner.0 + (FIRST.0 + number % COLUMNS * PITCH.0) as i64, corner.1 + (FIRST.1 + number / COLUMNS * PITCH.1) as i64);
        let near = |slot: i64, hand: i64| slot + AFTER >= hand - BEFORE && slot <= hand + AFTER;
        let covered = near(x, hand.left) && near(y, hand.top);
        let slot = cut(context.whole, x, y, SIZE, SIZE).filter(|slot| !covered && in_sight(*slot));
        if slot.is_some_and(|slot| slots::is_empty(slot, false)) {
            continue;
        }
        let fit = slot.map(|slot| (slot, drawn.iter().map(|(drawn, place)| fits(slot, (*drawn)?, solid.view(), *place)).collect::<Vec<_>>()));
        match fit {
            Some((slot, fit)) if fit.contains(&Some(true)) => found.fits.push(Fitting { slot: number as i64, picture: written(slot, true) }),
            Some((_, fit)) if !fit.contains(&None) => {}
            _ => found.unknown.push(number as i64),
        }
    }
}

/// Whether nothing lies over any part of the slot, not even a cooldown's band.
fn in_sight(slot: View) -> bool {
    CORNERS.iter().all(|(row, column, colour)| slot.pixel(*row, *column) == Some(*colour))
}

/// Whether what is drawn here can be the slot's item over something, with the hand over a part of it; None with too few pixels to tell. `solid`: the hand's pixels.
fn fits(slot: View, drawn: View, solid: View<1>, (down, right): (i64, i64)) -> Option<bool> {
    let mut compared = 0;
    let mut possible = true;
    for (row, (own, drawn)) in slot.rows().zip(drawn.rows()).enumerate().skip(OWN.top).take(OWN.height) {
        for (column, (own, drawn)) in own.iter().zip(drawn).enumerate().skip(OWN.left).take(OWN.width) {
            let hand = usize::try_from(row as i64 + down).ok().zip(usize::try_from(column as i64 + right).ok());
            if !is_own(*own) || hand.and_then(|(row, column)| solid.pixel(row, column)).is_some_and(|[solid]| solid != 0) {
                continue;
            }
            compared += 1;
            possible &= own.iter().zip(drawn).all(|(own, drawn)| (-1..=256).contains(&(2 * i16::from(*drawn) - i16::from(*own))));
        }
    }
    (compared >= LEAST).then_some(possible)
}
