//! Which slots' items can be the one at the hand, in inventories put together from the program's own pictures: the title, the hand and the items.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_reader::analysis::{Asked, analyse_in_steps};
use leafpeek_reader::dragged_item::DraggedItemPanel;
use leafpeek_reader::panels::Panel;
use leafpeek_reader::slots::FRAME;
use leafpeek_reader::tables::item_pictures::{EMPTY, cooled};
use leafpeek_reader::tables::templates::{INVENTORY, ITEM_PICTURES, PLAYER_SHOP, POINTER_HANDS};
use picture::{LetterSet, Pixels};
use types::dragged_item::{PICTURE_COLUMNS, PICTURE_ROWS};
use types::{DraggedItem, Value};

static ONLY: &[&dyn Panel] = &[&DraggedItemPanel];
/// The inventory's corner, as x and y.
const AT: (usize, usize) = (400, 100);
const EDGE: [u8; 3] = [190, 201, 206];
const RED_POTION: &str = "8551b2da3b5633d1";
const ORANGE_POTION: &str = "8188f1cb47fa02a3";
const LEATHER: &str = "1c0eab8caa98a47c";
const SCIMITAR: &str = "2490588774ef3ae1";
/// The place of an item from the closed hand's picture: rows and columns.
const USUAL: (i64, i64) = (-4, -5);

fn item(name: &str) -> Pixels {
    ITEM_PICTURES.iter().find(|(its, _)| *its == name).unwrap().1.colours()
}

/// An item of so many of its own pixels, all in the upper left corner of what is compared.
fn small(pixels: usize) -> Pixels {
    Pixels::by_rows(32, 32, |row, into| {
        for (column, pixel) in into.iter_mut().enumerate() {
            let number = row.checked_sub(2).zip(column.checked_sub(2)).filter(|(_, column)| *column < 10).map(|(row, column)| row * 10 + column);
            *pixel = if number.is_some_and(|number| number < pixels) { [10, 200, 30] } else { EMPTY };
        }
    })
}

struct Made(Pixels);

impl Made {
    /// An open inventory with these items in these slots, on a ground of many colours.
    fn new(items: &[(usize, &Pixels)]) -> Self {
        let mut made = Self(Pixels::by_rows(720, 1280, |row, into| {
            into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [(row * 7 % 256) as u8, (column * 5 % 256) as u8, ((row + column) * 3 % 256) as u8]);
        }));
        made.fill(AT.0 - 6, AT.1 - 4, 200, 290, FRAME);
        let title = INVENTORY.colours();
        made.lay(&title, AT.1 as i64, AT.0 as i64, |_, its| Some(its));
        // The coin by which a player's shop is found
        made.lay(&PLAYER_SHOP.colours(), 40, 60, |_, its| Some(its));
        for slot in 0..30 {
            let (x, y) = corner(slot);
            made.fill(x, y, 32, 32, EMPTY);
        }
        for (slot, item) in items {
            let (x, y) = corner(*slot);
            made.lay(item, y as i64, x as i64, |_, its| Some(its));
        }
        // The upper and the left edge of a slot are darker
        for slot in 0..30 {
            let (x, y) = corner(slot);
            made.fill(x, y, 32, 1, EDGE);
            made.fill(x, y, 1, 32, EDGE);
        }
        made
    }

    fn fill(&mut self, x: usize, y: usize, width: usize, height: usize, colour: [u8; 3]) {
        (y..y + height).for_each(|row| self.0.row_mut(row)[x..x + width].fill(colour));
    }

    fn lay(&mut self, laid: &Pixels, top: i64, left: i64, mut by: impl FnMut([u8; 3], [u8; 3]) -> Option<[u8; 3]>) {
        for (row, pixels) in laid.view().rows().enumerate() {
            for (column, its) in pixels.iter().enumerate() {
                let at = &mut self.0.row_mut((top + row as i64) as usize)[(left + column as i64) as usize];
                *at = by(*at, *its).unwrap_or(*at);
            }
        }
    }

    /// The hand of this form with its picture's corner at this row and column.
    fn hand(mut self, form: &str, (top, left): (i64, i64)) -> Self {
        let hand = POINTER_HANDS.iter().find(|(name, _)| *name == form).unwrap().1.with_see_through();
        for (row, pixels) in hand.view().rows().enumerate() {
            for (column, [blue, green, red, solid]) in pixels.iter().enumerate().filter(|(_, pixel)| pixel[3] > 0) {
                assert!(*solid > 0);
                self.0.row_mut(top as usize + row)[left as usize + column] = [*blue, *green, *red];
            }
        }
        self
    }

    /// The closed hand there, with this item drawn at it as the game does. `more`: what the rounding adds to each half.
    fn dragging(mut self, item: &Pixels, hand: (i64, i64), place: (i64, i64), more: u16) -> Self {
        let half = |behind: u8, its: u8| ((u16::from(behind) + u16::from(its) + more) / 2).min(255) as u8;
        self.lay(item, hand.0 + place.0, hand.1 + place.1, |behind, its| (its != EMPTY).then(|| std::array::from_fn(|channel| half(behind[channel], its[channel]))));
        self.hand("closed", hand)
    }

    fn doubled(&self) -> Pixels {
        Pixels::by_rows(2 * self.0.height(), 2 * self.0.width(), |row, into| {
            into.iter_mut().zip(self.0.view().row(row / 2).iter().flat_map(|pixel| [pixel; 2])).for_each(|(into, pixel)| *into = *pixel);
        })
    }
}

fn corner(slot: usize) -> (usize, usize) {
    (AT.0 + slot % 5 * 36, AT.1 + 44 + slot / 5 * 34)
}

fn told(pixels: &Pixels, browser: bool) -> Option<DraggedItem> {
    let analysis = analyse_in_steps(pixels, &Asked { browser, letters: LetterSet::Crossover, kept: None, panels: ONLY }, &mut |_| ());
    match analysis.readings["dragged_item"].value.clone() {
        Some(Value::DraggedItem(value)) => Some(value),
        _ => None,
    }
}

fn read(made: &Made) -> DraggedItem {
    told(&made.0, false).unwrap()
}

fn fits(told: &DraggedItem) -> Vec<i64> {
    told.fits.iter().map(|one| one.slot).collect()
}

/// Far from the inventory: row and column.
const AWAY: (i64, i64) = (300, 200);

#[test]
fn the_dragged_item_fits_its_slot_and_no_other() {
    let (scimitar, red) = (item(SCIMITAR), item(RED_POTION));
    let made = || Made::new(&[(3, &scimitar), (7, &red), (22, &scimitar)]);
    let told = read(&made().dragging(&red, AWAY, USUAL, 0));
    assert_eq!((fits(&told), &told.unknown[..], told.hand.as_deref(), told.mouse, told.description), (vec![7], &[][..], Some("closed"), None, false));
    assert_eq!(told.fits[0].picture.len(), 6 * PICTURE_ROWS * PICTURE_COLUMNS);
    // Two alike both fit, with one picture
    let told = read(&made().dragging(&scimitar, AWAY, USUAL, 1));
    assert_eq!(fits(&told), [3, 22]);
    assert_eq!(told.fits[0].picture, told.fits[1].picture);
    // One that is in no slot
    assert_eq!(fits(&read(&made().dragging(&item(LEATHER), AWAY, USUAL, 0))), Vec::<i64>::new());
}

/// So the fit alone never says which item it is (`leafpeek_market::to_sell`).
#[test]
fn a_red_potion_can_be_an_orange_one() {
    let (red, orange) = (item(RED_POTION), item(ORANGE_POTION));
    let mut made = Made::new(&[(0, &red), (1, &orange)]);
    made.fill(150, 250, 120, 120, [120; 3]);
    let told = read(&made.dragging(&red, AWAY, USUAL, 0));
    assert_eq!(fits(&told), [0, 1]);
    assert_ne!(told.fits[0].picture, told.fits[1].picture);
}

#[test]
fn without_an_item_at_the_closed_hand_nothing_fits_on_a_ground_of_many_colours() {
    let scimitar = item(SCIMITAR);
    let told = read(&Made::new(&[(3, &scimitar)]).hand("closed", AWAY));
    assert_eq!((fits(&told), told.unknown), (vec![], vec![]));
    let told = read(&Made::new(&[(3, &scimitar)]).hand("open", AWAY));
    assert_eq!((told.hand.as_deref(), fits(&told), told.unknown), (Some("open"), vec![], vec![]));
}

#[test]
fn a_slot_under_the_hand_or_a_window_or_with_too_few_pixels_is_not_known() {
    let scimitar = item(SCIMITAR);
    let (x, y) = corner(12);
    let made = Made::new(&[(12, &scimitar), (29, &scimitar)]).dragging(&scimitar, (y as i64 + 8, x as i64 + 6), USUAL, 0);
    let told = read(&made);
    // Each slot that the hand or its item can touch, empty or not: nobody can see it
    assert_eq!((fits(&told), told.mouse), (vec![29], Some(12)));
    assert_eq!(told.unknown, [12, 13, 17, 18]);
    let mut made = Made::new(&[(3, &scimitar), (22, &scimitar)]);
    let (x, y) = corner(22);
    made.fill(x - 3, y + 10, 50, 60, [70, 60, 50]);
    let told = read(&made.dragging(&scimitar, AWAY, USUAL, 0));
    assert_eq!(fits(&told), [3]);
    assert!(told.unknown.contains(&22), "a window over most of its frame");
    for (pixels, known) in [(29, false), (30, true)] {
        let few = small(pixels);
        let told = read(&Made::new(&[(3, &few)]).dragging(&few, AWAY, USUAL, 0));
        assert_eq!((fits(&told) == [3], told.unknown == [3]), (known, !known), "{pixels} pixels");
    }
}

/// A description draws its item doubled, 5 columns and 20 rows from its corner. Of two beside each other the left one is the hovered item's, and the right one the
/// worn item's. One with a line naming the item's maker begins 24 rows lower than the other, by its name.
#[test]
fn the_picture_in_a_description_is_the_hovered_item_s_whichever_box_begins_higher() {
    const DOT: [u8; 3] = [255, 204, 85];
    let (scimitar, leather) = (item(SCIMITAR), item(LEATHER));
    let shown = |hovered: usize, worn: Option<usize>| {
        let mut made = Made::new(&[(3, &scimitar)]);
        for (left, top, its) in [Some((700, hovered, &scimitar)), worn.map(|top| (700 + 238, top, &leather))].into_iter().flatten() {
            made.fill(left, top, 230, 200, [90, 40, 30]);
            for row in 0..5_usize {
                let out = row.abs_diff(2);
                made.fill(left + 3 + out, top + 2 + row, 5 - 2 * out, 1, DOT);
            }
            for (row, pixels) in its.view().rows().enumerate() {
                pixels.iter().enumerate().for_each(|(column, pixel)| made.fill(left + 5 + 2 * column, top + 20 + 2 * row, 2, 2, *pixel));
            }
        }
        let told = read(&made);
        assert!(told.description);
        told.described.map(|picture| picture.to_string())
    };
    let alone = shown(300, None);
    let compared = scimitar.view().rows().skip(2).take(PICTURE_ROWS).flat_map(|row| &row[2..2 + PICTURE_COLUMNS]);
    assert_eq!(alone, Some(compared.map(|[blue, green, red]| format!("{blue:02x}{green:02x}{red:02x}")).collect()));
    for (hovered, worn) in [(300, 300), (324, 300), (300, 324)] {
        assert_eq!(shown(hovered, Some(worn)), alone, "the hovered item's name at row {hovered}, the worn one's at {worn}");
    }
}

/// Its item does not fit there, yet it can be the one that is dragged: ruled out, the prices of the other one would show.
#[test]
fn a_slot_of_which_anything_covers_a_part_is_not_known() {
    let scimitar = item(SCIMITAR);
    let (x, y) = corner(7);
    let told = |change: &dyn Fn(&mut Made)| {
        let mut made = Made::new(&[(7, &scimitar), (22, &scimitar)]);
        change(&mut made);
        let told = read(&made.dragging(&scimitar, AWAY, USUAL, 0));
        (fits(&told), told.unknown.contains(&7))
    };
    assert_eq!(told(&|_| ()), (vec![7, 22], false));
    // A window from each side over a third of it, in its own colours or in those round the slots
    for colour in [[70, 60, 50], FRAME, EMPTY] {
        for (left, top) in [(x + 21, y - 14), (x - 49, y - 14), (x - 14, y + 21), (x - 14, y - 49)] {
            assert_eq!(told(&|made| made.fill(left, top, 60, 60, colour)), (vec![22], true), "{colour:?} at {left}, {top}");
        }
    }
    // A cooldown's band
    for first in [4, 16, 28] {
        let band = |made: &mut Made| (y + first..y + 32).for_each(|row| made.0.row_mut(row)[x..x + 32].iter_mut().for_each(|pixel| *pixel = cooled(*pixel)));
        assert_eq!(told(&band), (vec![22], true), "from row {first}");
    }
}

#[test]
fn at_double_size_the_item_can_stand_one_pixel_further() {
    let scimitar = item(SCIMITAR);
    for place in [USUAL, (-5, -5), (-4, -6), (-5, -6), (-3, -5), (-4, -4), (-6, -5)] {
        let made = Made::new(&[(3, &scimitar)]).dragging(&scimitar, AWAY, place, 0);
        assert_eq!(fits(&read(&made)) == [3], place == USUAL, "{place:?} at normal size");
        let rounded = (-5..=-4).contains(&place.0) && (-6..=-5).contains(&place.1);
        assert_eq!(fits(&told(&made.doubled(), false).unwrap()) == [3], rounded, "{place:?} at double size");
    }
}

#[test]
fn the_mouse_points_at_a_slot_by_the_tip_of_its_hand() {
    // Each form's tip: rows and columns from its picture's corner
    for (form, down, right) in [("open", 6, 8), ("closed", 9, 12), ("pointing", 3, 5), ("closed-thumb-out", 8, 10)] {
        let (x, y) = corner(13);
        let at = |x: usize, y: usize| read(&Made::new(&[]).hand(form, (y as i64 - down, x as i64 - right))).mouse;
        assert_eq!((at(x, y), at(x + 31, y + 31), at(x - 5, y), at(x, y - 3)), (Some(13), Some(13), Some(12), Some(8)), "{form}");
        assert_eq!(at(AT.0 + 5 * 36, y), None, "{form}");
    }
}

#[test]
fn nothing_is_read_without_the_inventory_or_a_player_s_shop_or_from_a_browser() {
    let made = Made::new(&[(3, &item(SCIMITAR))]).dragging(&item(SCIMITAR), AWAY, USUAL, 0);
    assert_eq!(told(&made.0, true), None);
    let mut without = Made::new(&[]);
    without.fill(AT.0, AT.1, 170, 20, [0; 3]);
    assert_eq!(told(&without.0, false), None);
    let mut no_shop = Made::new(&[]);
    assert!(told(&no_shop.0, false).is_some());
    no_shop.fill(60, 40, 40, 40, [0; 3]);
    assert_eq!(told(&no_shop.0, false), None);
}
