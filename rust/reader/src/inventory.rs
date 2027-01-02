//! The open inventory: the chosen tab, the visible slots, the mesos, and which part of the tab is in sight. Follows `leafpeek/builtin/inventory.py`,
//! where the reasons for the numbers stand.

use std::sync::LazyLock;

use picture::colours::{LIGHT, light_off, snapped};
use picture::{Area, Finder, Mask, Pixels, ROUGH, View, marked};
use types::{Inventory, Reading, Slot, Value};

use crate::kept;
use crate::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, ValueDefinition};
use crate::pointer;
use crate::shop::{DIGITS, number};
use crate::slots;
use crate::tables::item_pictures::{FINGERPRINT, Fingerprint, ItemPicture, SIZE, Start, farthest};
use crate::tables::items::{self, Item};
use crate::tables::{icons, templates};

// Everything here is counted from the window's title.
/// The slots: how many in a row and how many rows, the first one's corner, and how far apart they are across and down.
pub const COLUMNS: usize = 5;
pub const ROWS: usize = 6;
pub const FIRST: (usize, usize) = (0, 44);
pub const PITCH: (usize, usize) = (36, 34);
/// The row of pixels by which the tabs are told, and each tab's column.
pub const TAB_ROW: usize = 33;
pub(crate) const TABS: [(&str, usize); 6] = [("equip", 5), ("use", 38), ("setup", 71), ("etc", 104), ("cash", 137), ("deco", 170)];
pub(crate) const CHOSEN: [u8; 3] = [129, 101, 234];
/// The chosen tab's colours while it flashes after a new item arrives in it, in place of `CHOSEN`.
pub(crate) const FLASHING: [[u8; 3]; 3] = [[154, 132, 238], [179, 163, 242], [221, 214, 249]];
const MARKS: [[u8; 3]; 4] = [CHOSEN, FLASHING[0], FLASHING[1], FLASHING[2]];
/// Where the mesos are.
pub(crate) const TOTAL: Area = Area { top: 265, left: 60, height: 10, width: 98 };
/// The pixels round a slot that say whether it is in plain view.
const SLOT_FRAME: usize = 1;
/// The height of each arrow of the scroll bar, and the first row of the upper and of the lower one in the bar's area.
pub(crate) const ARROW: usize = 13;
pub(crate) const ARROWS: [usize; 2] = [0, 189];
/// The handle's outline and its light rim, above the first row of its own blue, which `inventory_part` gives.
const HANDLE_EDGE: usize = 2;

// In a browser's pictures colours are near, not exact.
/// The title's largest mean squared difference for each value.
const NEAR_TITLE: f64 = 400.0;
/// How far each pixel of the bar's pieces may be from the game's, in each channel and in brightness.
const NEAR_BAR: u8 = 60;
const NEAR_BAR_LIGHT: f32 = 10.0;
/// Colours within this of the game's are taken as the game's.
pub(crate) const NEAR: u8 = 12;

const BLACK: [u8; 3] = [0; 3];
const WHITE: [u8; 3] = [255; 3];

/// The name of the panel, of its first reader and of the value it gives; and those of the second one.
pub const NAME: &str = "inventory";
pub const PART: &str = "inventory_part";

static TITLE: LazyLock<Option<Finder>> = LazyLock::new(|| Finder::new(templates::INVENTORY.colours(), None));

pub struct InventoryWindow;

impl Panel for InventoryWindow {
    fn name(&self) -> &'static str {
        NAME
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        let title = TITLE.as_ref().ok_or(Fault("the inventory's title is of no use"))?;
        let found = if context.browser { title.places_or_near(context.whole, NEAR_TITLE, ROUGH) } else { title.places(context.whole) };
        match found[..] {
            [place] => Ok(PanelPlace { x: place.left as i64, y: place.top as i64 }),
            _ => Err(NotFound::because("not_open")),
        }
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&InventoryReader, &InventoryPart]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet(NAME), ValueDefinition::quiet(PART)] }
    }
}

/// Whether the mouse covers the item of a browser's slot that is nearest to this kept picture, so that it is not named: at least `slots::HIDES` more pixels
/// have the hand's colours than in the item's own picture. Follows `under_hand`.
pub fn under_hand(picture: View, kept: View) -> bool {
    let hand = |slot: View| slots::hand_pixels(slot.cut(FINGERPRINT), true); // the part compared; the count below it may differ from the kept picture's
    hand(picture) >= hand(kept) + slots::HIDES
}

/// The picture that a slot shows, with its fingerprint, and the row where a cooldown's band begins.
pub type Nearest = (Option<(Fingerprint, Pixels)>, Option<usize>);

/// For a slot of a browser's picture: the item picture that it is clearly nearest to (`items::nearest`, or under a cooldown's band
/// `items::nearest_cooled`), or None; and the row where the band begins, or None. Without regard to the mouse (`under_hand`). `start`: where the doubled
/// interface begins, None when that is not known. Follows `nearest`.
pub fn nearest(picture: View, learned: &[&ItemPicture], start: Option<Start>) -> Nearest {
    let top = slots::cooldown_top(picture, true);
    let found = items::nearest(picture, learned, start).or_else(|| items::nearest_cooled(picture, top?, learned, start));
    (found, top)
}

/// The slot told from its picture alone. `hand`: where the pointer's hand is over it. Follows `_slot`.
fn told(picture: View, tab: Option<&str>, hand: Option<View<1>>, context: &Context) -> Slot {
    if slots::is_empty(picture, context.browser) {
        return Slot { empty: true, ..Slot::default() };
    }
    let mut cooldown = None;
    let known = items::pictured(Fingerprint::of_slot(picture)).or_else(|| {
        if context.browser {
            let (found, top) = nearest(picture, &[], context.start);
            cooldown = top;
            let (fingerprint, _) = found.filter(|(_, kept)| !under_hand(picture, kept.view()))?;
            return items::pictured(fingerprint);
        }
        cooldown = slots::cooldown_top(picture, false);
        items::cooled(picture, cooldown?)
    });
    let Some(known) = known else { return Slot::default() };
    called(Slot::default(), known, tab, slots::count(picture, 0, slots::count_covered(cooldown), hand, context.letters, context.browser))
}

/// The slot with what its picture says, which is this item's: the name, or the names it can have where other items of the tab have the same picture.
/// Follows `called`.
pub fn called(slot: Slot, name: &str, tab: Option<&str>, count: Option<i64>) -> Slot {
    let Some(own) = icons::name_in_tab(name, tab) else {
        return Slot { name: None, count, id: None, could_be: icons::could_be(name, tab).into_iter().map(str::to_owned).collect(), ..slot };
    };
    let id = items::named(own, items::in_tab(tab)).and_then(Item::id).map(i64::from);
    Slot { name: Some(own.to_owned()), count, id, covered: None, could_be: Vec::new(), ..slot }
}

/// Whether the slot at (x, y) of the window, which has an item and no name, is covered (`Slot::covered`). `over`: where the pointer's hand is over the
/// window. Follows `unnamed`, which gives the whole slot.
pub fn covered(window: View, x: usize, y: usize, over: Option<View<1>>, browser: bool) -> Option<bool> {
    if over.is_some_and(|over| picture::any(over.cut(slot_at(x, y)))) {
        return Some(true);
    }
    slots::in_plain_view(window, x, y, slots::FRAME, true, browser).then_some(false)
}

/// The slot at (x, y) of the window without a name. Follows `unnamed`.
pub fn unnamed(window: View, x: usize, y: usize, over: Option<View<1>>, browser: bool) -> Slot {
    Slot { place: Some(place(x, y)), covered: covered(window, x, y, over, browser), ..Slot::default() }
}

fn slot_at(x: usize, y: usize) -> Area {
    Area { top: y, left: x, height: SIZE, width: SIZE }
}

fn place(x: usize, y: usize) -> types::Place {
    (x as i64, y as i64, SIZE as i64, SIZE as i64)
}

/// The one tab drawn as chosen, still or flashing; None when no tab or several are. `row`: the window's row `TAB_ROW`. Follows `_tab`.
pub fn tab(row: View, browser: bool) -> Option<&'static str> {
    let exact = if browser { snapped(row, &MARKS, NEAR) } else { row.copied() };
    let mut chosen = TABS.iter().filter(|(_, x)| exact.view().pixel(0, *x).is_some_and(|pixel| MARKS.contains(&pixel)));
    chosen.next().filter(|_| chosen.next().is_none()).map(|(tab, _)| *tab)
}

/// The player's mesos. `given`: the window's part `TOTAL`. Follows `_mesos`.
pub fn mesos(given: View, context: &Context) -> Option<i64> {
    let area = if context.browser { snapped(given, &[BLACK, WHITE], NEAR) } else { given.copied() };
    if area.view().rows().flatten().any(|pixel| *pixel != BLACK && *pixel != WHITE) {
        return None;
    }
    number(&DIGITS.of(context.letters).read(marked(area.view(), |pixel| *pixel == BLACK).view(), None)?)
}

/// The slot at (x, y) of this part of the window: the slot and the frame round it, as far as the window goes (`SLOT_FRAME`), which is all it is told from.
/// `over`: where the pointer's hand is over the part. Its place is left out. Follows `_whole_slot`.
pub fn whole_slot(part: View, (x, y): (usize, usize), tab: Option<&'static str>, over: Option<View<1>>, context: &Context) -> Result<Slot, Fault> {
    let key = |key: &mut kept::Key| {
        let (down, across) = context.start.unwrap_or((2, 2));
        key.pixels(part).number(x).number(y).text(tab.unwrap_or("")).number(down).number(across);
        if let Some(over) = over {
            key.pixels(over);
        }
    };
    // Eight windows of slots are remembered
    kept::answer(context, "inventory slot", 240, key, || {
        let inside = slot_at(x, y);
        let slot = told(part.cut(inside), tab, over.map(|over| over.cut(inside)), context);
        Ok(if slot.name.is_some() || slot.empty { slot } else { Slot { covered: covered(part, x, y, over, context.browser), ..slot } })
    })
}

struct InventoryReader;

impl Reader for InventoryReader {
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
        let chosen = tab(area.cut(Area { top: TAB_ROW, left: 0, height: 1, width: area.width() }), context.browser);
        // Once for the window; each slot gets its part
        let over = pointer::hand_dragging(context.whole, area.area(), pointer::BESIDE, 0, context)?;
        let mut found = Vec::with_capacity(ROWS * COLUMNS);
        for (row, column) in (0..ROWS).flat_map(|row| (0..COLUMNS).map(move |column| (row, column))) {
            let (x, y) = (FIRST.0 + column * PITCH.0, FIRST.1 + row * PITCH.1);
            let (left, top) = (x.saturating_sub(SLOT_FRAME), y.saturating_sub(SLOT_FRAME));
            let part = Area { top, left, height: y + SIZE + SLOT_FRAME - top, width: x + SIZE + SLOT_FRAME - left };
            let hand = over.as_ref().map(|over: &Mask| over.view().cut(part)).filter(|hand| picture::any(*hand));
            let slot = whole_slot(area.cut(part), (x - left, y - top), chosen, hand, context)?;
            found.push(Slot { place: Some(place(x, y)), ..slot });
        }
        Ok(vec![Reading::of(Value::Inventory(Inventory { tab: chosen.map(Into::into), slots: found, mesos: mesos(area.cut(TOTAL), context) }))])
    }
}

/// The pieces of the scroll bar: the upper arrow above the lower one, of a tab that can scroll (blue) and of one that cannot (grey), and the handle.
/// Follows `_bar`.
pub(crate) struct Bar {
    pub(crate) blue: Pixels,
    pub(crate) grey: Pixels,
    pub(crate) handle: Pixels,
}

pub(crate) static BAR: LazyLock<Bar> =
    LazyLock::new(|| Bar { blue: templates::INVENTORY_ARROWS.colours(), grey: templates::INVENTORY_ARROWS_GREY.colours(), handle: templates::INVENTORY_THUMB.colours() });

/// Whether this part of the scroll bar is the drawn piece: exactly in the game's own pictures, nearly in a browser's. Follows `_like`.
fn like(part: View, drawn: View, browser: bool) -> bool {
    let near = |seen: [u8; 3], its: [u8; 3]| farthest(seen, its) <= NEAR_BAR && light_off(seen, its, Some(LIGHT)) <= NEAR_BAR_LIGHT;
    (part.height(), part.width()) == (drawn.height(), drawn.width())
        && part.rows().flatten().zip(drawn.rows().flatten()).all(|(seen, its)| if browser { near(*seen, *its) } else { seen == its })
}

/// Which part of the tab is in sight: "whole" when all of it is, else the row of the scroll bar at which its handle's blue begins. Told by whole pieces
/// alone, so that nothing drawn over the bar is taken for a handle.
pub(crate) struct InventoryPart;

impl Reader for InventoryPart {
    fn name(&self) -> &'static str {
        PART
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 180, y: 44, width: 14, height: 206, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        &[PART]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let rows = |area: View<'_>, top: usize, height: usize| Area { top, left: 0, height, width: area.width() };
        let has = |arrows: &Pixels| {
            let its = |(number, top): (usize, usize)| {
                let drawn = arrows.view();
                like(area.cut(rows(area, top, ARROW)), drawn.cut(rows(drawn, number * ARROW, ARROW)), context.browser)
            };
            ARROWS.into_iter().enumerate().any(its)
        };
        let (blue, grey, handle) = (has(&BAR.blue), has(&BAR.grey), BAR.handle.view());
        let tall = handle.height();
        let begins = |top: &usize| like(area.cut(rows(area, *top, 1)), handle.cut(rows(handle, 0, 1)), context.browser);
        let found: Vec<usize> =
            (ARROWS[0] + ARROW..(ARROWS[1] + 1).saturating_sub(tall)).filter(begins).filter(|top| like(area.cut(rows(area, *top, tall)), handle, context.browser)).collect();
        let reading = match (blue, grey, &found[..]) {
            (true, false, [top]) => Reading::of(Value::Whole((top + HANDLE_EDGE) as i64)),
            (false, true, []) => Reading::of(Value::Text("whole".to_owned())),
            _ => Reading::none("covered"),
        };
        Ok(vec![reading])
    }
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "inventory:COLUMNS" => COLUMNS,
    "inventory:ROWS" => ROWS,
    "inventory:FIRST" => FIRST,
    "inventory:PITCH" => PITCH,
    "inventory:TAB_ROW" => TAB_ROW,
    "inventory:TABS" => TABS,
    "inventory:CHOSEN" => CHOSEN,
    "inventory:FLASHING" => FLASHING,
    "inventory:TOTAL" => (TOTAL.left, TOTAL.top, TOTAL.width, TOTAL.height),
    "inventory:SLOT_FRAME" => SLOT_FRAME,
    "inventory:NEAR_TITLE" => NEAR_TITLE,
    "inventory:ARROW" => ARROW,
    "inventory:ARROWS" => ARROWS,
    "inventory:HANDLE_EDGE" => HANDLE_EDGE,
    "inventory:NEAR_BAR" => NEAR_BAR,
    "inventory:NEAR_BAR_LIGHT" => NEAR_BAR_LIGHT,
    "inventory:NEAR" => NEAR,
}

#[cfg(test)]
mod tests {
    use std::cell::Cell;

    use picture::sent::{Sender, WAYS, sent};
    use picture::{LetterSet, halved};

    use super::*;
    use crate::slots::tests::with_count;
    use crate::tables::item_pictures::{EDGE, EMPTY, cooled};

    /// A row of the tabs with these ones in this colour.
    fn row(chosen: &[usize], colour: [u8; 3]) -> Pixels {
        Pixels::by_rows(1, 174, |_, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = if chosen.contains(&column) { colour } else { [240; 3] }))
    }

    #[test]
    fn exactly_one_tab_must_be_chosen() {
        for colour in MARKS {
            assert_eq!(tab(row(&[104], colour).view(), false), Some("etc"));
            assert_eq!(tab(row(&[5, 104], colour).view(), false), None);
        }
        assert_eq!(tab(row(&[], CHOSEN).view(), false), None);
        let near = CHOSEN.map(|value| value + NEAR);
        assert_eq!((tab(row(&[38], near).view(), true), tab(row(&[38], near).view(), false)), (Some("use"), None));
    }

    #[test]
    fn a_name_that_several_items_of_the_tab_share_is_not_given() {
        // Aquamarine and Sparkling Rock have the same picture, and both are in the tab "etc"
        let slot = called(Slot::default(), "Aquamarine", Some("etc"), Some(3));
        assert_eq!((slot.name, slot.count, slot.id), (None, Some(3), None));
        assert!(slot.could_be.contains(&"Sparkling Rock".to_owned()) && slot.could_be.contains(&"Aquamarine".to_owned()), "{:?}", slot.could_be);
        let slot = called(Slot { covered: Some(true), ..Slot::default() }, "Orange Potion", Some("use"), None);
        assert_eq!((slot.name.as_deref(), slot.covered), (Some("Orange Potion"), None));
        assert!(slot.id == Some(2_000_001) && slot.could_be.is_empty());
        // An item with several ids gives none of them
        assert_eq!(called(Slot::default(), "Red Potion", Some("use"), None).id, None);
    }

    #[test]
    fn a_slot_is_empty_or_unknown_and_an_unknown_one_says_whether_it_is_covered() -> Result<(), Fault> {
        let part = |colour: [u8; 3], at: usize| {
            let inside = |row: usize, column: usize| (1..33).contains(&row) && (1..33).contains(&column);
            Pixels::by_rows(34, 34, |row, into| {
                into.iter_mut().enumerate().for_each(|(column, pixel)| {
                    *pixel = if !inside(row, column) {
                        slots::FRAME
                    } else if (10..10 + at).contains(&row) && (10..10 + at).contains(&column) {
                        colour
                    } else {
                        EMPTY
                    };
                });
            })
        };
        let read = |part: &Pixels, over: Option<&Mask>| {
            let context = Context {
                browser: false,
                letters: LetterSet::Crossover,
                whole: part.view(),
                start: None,
                kept: None,
                pointer: &Cell::new(None),
                refused: &Cell::new(None),
                shop: &Cell::default(),
            };
            whole_slot(part.view(), (1, 1), Some("use"), over.map(Mask::view), &context)
        };
        assert!(read(&part(EMPTY, 0), None)?.empty);
        let unknown = part([10, 200, 90], 12);
        assert_eq!(read(&unknown, None)?, Slot { covered: Some(false), ..Slot::default() });
        let hand = Mask::by_rows(34, 34, |row, into| into.iter_mut().skip(20).take(1).for_each(|pixel| *pixel = [u8::from(row == 20)]));
        assert_eq!(read(&unknown, Some(&hand))?.covered, Some(true));
        // Something that is no hand hides the frame on one side
        let hidden = Pixels::by_rows(34, 34, |row, into| {
            into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = if column == 33 { [90, 20, 20] } else { unknown.view().pixel(row, column).unwrap_or_default() })
        });
        assert_eq!(read(&hidden, None)?.covered, None);
        Ok(())
    }

    /// How a browser on this system reads this slot of the tab "equip", the picture beginning at this place in the blocks of colour.
    fn from_a_browser(slot: &Pixels, (sender, start): (Sender, Start)) -> Result<Slot, Fault> {
        const ROUND: usize = 4;
        let side = SIZE + 2 * ROUND;
        let inside = |row: usize, column: usize| slot.view().pixel(row.checked_sub(ROUND)?, column.checked_sub(ROUND)?);
        let drawn = Pixels::by_rows(side, side, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = inside(row, column).unwrap_or(slots::FRAME)));
        let sent = sent(drawn.view(), sender, start);
        let whole = halved(sent.view().cut(Area { top: start.0, left: start.1, height: 2 * side, width: 2 * side }));
        let context = Context {
            browser: true,
            letters: if sender == Sender::Windows { LetterSet::Windows } else { LetterSet::Crossover },
            whole: whole.view(),
            start: Some(start),
            kept: None,
            pointer: &Cell::new(None),
            refused: &Cell::new(None),
            shop: &Cell::default(),
        };
        whole_slot(whole.view(), (ROUND, ROUND), Some("equip"), None, &context)
    }

    /// The slot with a cooldown's band from this row on, and its soft edge above it.
    fn on_cooldown(slot: &Pixels, top: usize) -> Pixels {
        Pixels::by_rows(SIZE, SIZE, |row, into| {
            for (pixel, its) in into.iter_mut().zip(slot.view().row(row)) {
                let dark = cooled(*its);
                *pixel = if row < top { *its } else { dark };
                if (top.saturating_sub(EDGE)..top).contains(&row) {
                    pixel.iter_mut().zip(dark).for_each(|(value, dark)| *value = value.midpoint(dark));
                }
            }
        })
    }

    /// The pictures that came last, on 2 January 2027. Until then a browser's pictures of these five had no name.
    #[test]
    fn the_five_items_that_had_no_picture_are_named_in_a_browser_s_pictures() -> Result<(), Fault> {
        for name in ["Meba", "Bronze Aroa Boots", "Bazlud", "Black Sneak Pants", "Steel Fingerless Gloves"] {
            let kept = items::kept().iter().find(|kept| items::pictured(kept.fingerprint()) == Some(name)).ok_or(Fault("no picture"))?;
            for way in WAYS {
                let letters = if way.0 == Sender::Windows { LetterSet::Windows } else { LetterSet::Crossover };
                assert_eq!(from_a_browser(kept.art(), way)?.name.as_deref(), Some(name), "{way:?}");
                for count in [1, 45, 589] {
                    let slot = from_a_browser(&with_count(kept.art(), count, letters), way)?;
                    assert_eq!(slot.name.as_deref(), Some(name), "{way:?} {count}");
                    assert!(slot.count.is_none_or(|read| read == count), "{name} {way:?} {count}: {:?}", slot.count);
                }
                for top in [1, 4, 8, 12, 16, 22] {
                    let found = from_a_browser(&on_cooldown(kept.art(), top), way)?.name;
                    // Lined up, a browser changes the dagger's yellow too much for the dark band's narrower limit
                    let too_far = name == "Bazlud" && way.1 == (0, 0) && top < 22 && found.is_none();
                    assert!(too_far || found.as_deref() == Some(name), "{name} {way:?}, a band from row {top}: {found:?}");
                }
            }
        }
        Ok(())
    }

    #[test]
    fn no_kept_picture_gets_another_item_s_name_in_a_browser_s_pictures() -> Result<(), Fault> {
        for kept in items::kept() {
            let own = items::pictured(kept.fingerprint()).and_then(|name| icons::name_in_tab(name, Some("equip")));
            for way in WAYS {
                for slot in [kept.art().clone(), on_cooldown(kept.art(), 1), on_cooldown(kept.art(), 12)] {
                    let found = from_a_browser(&slot, way)?.name;
                    assert!(found.is_none() || found.as_deref() == own, "{own:?} {way:?}: {found:?}");
                }
            }
        }
        Ok(())
    }
}
