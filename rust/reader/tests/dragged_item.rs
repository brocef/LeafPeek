//! Which slots' items can be the one at the hand, in inventories put together from the program's own pictures: the title, the hand and the items.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_reader::analysis::{Asked, analyse_in_steps};
use leafpeek_reader::dragged_item::DraggedItemPanel;
use leafpeek_reader::panels::Panel;
use leafpeek_reader::slots::FRAME;
use leafpeek_reader::tables::item_pictures::{EMPTY, cooled};
use leafpeek_reader::tables::templates::{INVENTORY, ITEM_PICTURES, PLAYER_SHOP, PLAYER_SHOP_BUY_ITEM, POINTER_HANDS};
use picture::sent::{Sender, WAYS};
use picture::{LetterSet, Pixels};
use types::dragged_item::{PICTURE_COLUMNS, PICTURE_ROWS};
use types::{DraggedItem, Value};

mod from_a_browser;

static ONLY: &[&dyn Panel] = &[&DraggedItemPanel];
/// The inventory's corner, as x and y.
const AT: (usize, usize) = (400, 100);
const EDGE: [u8; 3] = [190, 201, 206];
const RED_POTION: &str = "8551b2da3b5633d1";
const ORANGE_POTION: &str = "8188f1cb47fa02a3";
/// Its strong colours run farther into the empty ground beside them.
const STRONG: &str = "ce319f40203be148";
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
        made.coin(60, 40);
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

    /// The coin by which a player's shop is found, on the shop's own ground and with the frame round it going on to the right: a browser lets the colours beside it run
    /// into it.
    fn coin(&mut self, x: usize, y: usize) {
        let coin = PLAYER_SHOP.colours();
        self.fill(x - 4, y - 4, coin.width() + 8, coin.height() + 8, coin.view().pixel(0, 0).unwrap());
        coin.view().rows().enumerate().for_each(|(row, pixels)| self.fill(x + coin.width(), y + row, 8, 1, *pixels.last().unwrap()));
        self.lay(&coin, y as i64, x as i64, |_, its| Some(its));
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

    /// An item's description with this corner, up to its picture: the dot before the name, and the item doubled.
    fn description(&mut self, (left, top): (usize, usize), its: &Pixels) {
        const DOT: [u8; 3] = [255, 204, 85];
        self.fill(left, top, 230, 200, [90, 40, 30]);
        for row in 0..5_usize {
            let out = row.abs_diff(2);
            self.fill(left + 3 + out, top + 2 + row, 5 - 2 * out, 1, DOT);
        }
        for (row, pixels) in its.view().rows().enumerate() {
            pixels.iter().enumerate().for_each(|(column, pixel)| self.fill(left + 5 + 2 * column, top + 20 + 2 * row, 2, 2, *pixel));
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
    let (scimitar, leather) = (item(SCIMITAR), item(LEATHER));
    let shown = |hovered: usize, worn: Option<usize>| {
        let mut made = Made::new(&[(3, &scimitar)]);
        for (left, top, its) in [Some((700, hovered, &scimitar)), worn.map(|top| (700 + 238, top, &leather))].into_iter().flatten() {
            made.description((left, top), its);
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

type Way = (Sender, (usize, usize));

fn from_a_browser(made: &Made, way: Way) -> Result<DraggedItem, &'static str> {
    from_a_browser::read(&made.0, &DraggedItemPanel, Some(way)).map(|(_, value)| if let Value::DraggedItem(value) = value { value } else { unreachable!() })
}

/// How far two pictures of an item are apart in the mean, in brightness and in each channel, over the pixels that are the item's own in the second.
fn apart(one: &str, other: &str) -> [f64; 4] {
    let pixels = |text: &str| text.as_bytes().chunks(6).map(|pixel| u32::from_str_radix(std::str::from_utf8(pixel).unwrap(), 16).ok().map(u32::to_be_bytes)).collect::<Vec<_>>();
    let own: Vec<_> = pixels(one).into_iter().zip(pixels(other)).filter_map(|(one, other)| one.zip(other)).collect();
    let off = own.iter().map(|(one, other)| [1, 2, 3].map(|channel| f64::from(one[channel]) - f64::from(other[channel])));
    let sums = off.fold([0.0; 4], |[light, blue, green, red], [b, g, r]| [light + (0.114 * b + 0.587 * g + 0.299 * r).abs(), blue + b, green + g, red + r]);
    sums.map(|sum: f64| (sum / own.len() as f64).abs())
}

#[test]
fn from_a_browser_the_dragged_item_fits_its_slots_at_each_place_and_in_each_way_of_sending() {
    let (scimitar, red) = (item(SCIMITAR), item(RED_POTION));
    let made = || Made::new(&[(3, &scimitar), (7, &red), (22, &scimitar)]);
    for way in WAYS {
        for place in [USUAL, (-5, -5), (-4, -6), (-5, -6)] {
            for more in [0, 1] {
                let told = from_a_browser(&made().dragging(&red, AWAY, place, more), way).unwrap();
                assert_eq!((fits(&told), &told.unknown[..], told.hand.as_deref(), told.near), (vec![7], &[][..], Some("closed"), true), "{way:?} {place:?} {more}");
                let told = from_a_browser(&made().dragging(&scimitar, AWAY, place, more), way).unwrap();
                assert_eq!(fits(&told), [3, 22], "{way:?} {place:?} {more}");
                let [light, ..] = apart(&told.fits[0].picture, &told.fits[1].picture);
                assert!(light < 1.0, "{way:?}: two of one item, {light} apart");
            }
        }
        let strong = item(STRONG);
        let told = from_a_browser(&Made::new(&[(3, &scimitar), (7, &strong)]).dragging(&strong, AWAY, USUAL, 0), way).unwrap();
        // Off the blocks in both ways it is still ruled out, which costs an answer and never gives a wrong one
        let known = if way.1 == (1, 1) { vec![] } else { vec![7] };
        assert_eq!((fits(&told), told.unknown), (known, vec![]), "{way:?}: strong colours");
        let told = from_a_browser(&made().dragging(&item(LEATHER), AWAY, USUAL, 0), way).unwrap();
        assert_eq!((fits(&told), told.unknown), (vec![], vec![]), "{way:?}: in no slot");
        // Beside both windows, where a drag can pass on its way
        let told = from_a_browser(&made().dragging(&red, (600, 900), USUAL, 0), way).unwrap();
        assert_eq!((fits(&told), told.hand.as_deref()), (vec![7], Some("closed")), "{way:?}: far from the shop and the inventory");
        // Any other form says as much as no hand while nothing is described
        let told = from_a_browser(&made().hand("open", AWAY), way).unwrap();
        assert_eq!((fits(&told), told.hand, told.mouse, told.unknown), (vec![], None, None, vec![]), "{way:?}");
    }
}

#[test]
fn from_a_browser_a_slot_of_which_anything_covers_a_part_is_not_known() {
    let scimitar = item(SCIMITAR);
    let (x, y) = corner(7);
    for way in WAYS {
        let told = |change: &dyn Fn(&mut Made)| {
            let mut made = Made::new(&[(7, &scimitar), (22, &scimitar)]);
            change(&mut made);
            let told = from_a_browser(&made.dragging(&scimitar, AWAY, USUAL, 0), way).unwrap();
            (fits(&told), told.unknown.contains(&7))
        };
        assert_eq!(told(&|_| ()), (vec![7, 22], false), "{way:?}");
        for (left, top) in [(x + 21, y - 14), (x - 49, y - 14), (x - 14, y + 21), (x - 14, y - 49)] {
            assert_eq!(told(&|made| made.fill(left, top, 60, 60, [70, 60, 50])), (vec![22], true), "{way:?}: a window at {left}, {top}");
        }
        for first in [4, 16, 28] {
            let band = |made: &mut Made| (y + first..y + 32).for_each(|row| made.0.row_mut(row)[x..x + 32].iter_mut().for_each(|pixel| *pixel = cooled(*pixel)));
            assert_eq!(told(&band), (vec![22], true), "{way:?}: a cooldown from row {first}");
        }
        let (x, y) = corner(12);
        let hand = from_a_browser(&Made::new(&[(12, &scimitar), (29, &scimitar)]).dragging(&scimitar, (y as i64 + 8, x as i64 + 6), USUAL, 0), way).unwrap();
        assert_eq!((fits(&hand), hand.mouse, &hand.unknown[..]), (vec![29], Some(12), &[12, 13, 17, 18][..]), "{way:?}: the hand");
    }
}

/// The mouse is 6 columns left of the description's corner and 36 rows above it, or 60 with a line naming the item's maker.
#[test]
fn from_a_browser_the_description_says_which_item_it_is_and_whether_the_mouse_is_there() {
    let (scimitar, red) = (item(SCIMITAR), item(RED_POTION));
    let (x, y) = corner(29);
    let (left, top) = (x + 10, y + 10);
    let hand = |(right, down): (i64, i64)| (top as i64 + down - 6, left as i64 + right - 8); // the tip of the open one
    for way in WAYS {
        let told = |description: (usize, usize), worn: Option<(usize, usize)>, at: (i64, i64)| {
            let mut made = Made::new(&[(29, &scimitar)]);
            worn.into_iter().for_each(|corner| made.description(corner, &red));
            made.description(description, &scimitar);
            from_a_browser(&made.hand("open", at), way).unwrap()
        };
        let slot = from_a_browser(&Made::new(&[(29, &scimitar)]).dragging(&scimitar, AWAY, USUAL, 0), way).unwrap().fits.remove(0).picture;
        let below = (left + 6, top + 36);
        for (name, one) in [
            ("alone", told(below, None, hand((0, 0)))),
            ("one of a worn item beside it", told(below, Some((below.0 + 238, below.1)), hand((0, 0)))),
            ("with a maker's line, the worn one's begins higher", told((below.0, below.1 + 24), Some((below.0 + 238, below.1)), hand((0, 0)))),
            ("the worn one's begins lower", told(below, Some((below.0 + 238, below.1 + 24)), hand((0, 0)))),
        ] {
            assert_eq!((one.description, one.at_description, one.mouse, one.hand.as_deref()), (true, Some(true), Some(29), Some("open")), "{way:?}: {name}");
            let [light, blue, green, red] = apart(one.described.as_deref().unwrap(), &slot);
            assert!(light < 2.4 && blue < 10.0 && green < 3.0 && red < 6.0, "{way:?}: {name}: {light} {blue} {green} {red}");
        }
        assert_eq!(told(below, None, hand((-40, 0))).at_description, Some(false), "{way:?}: over another slot");
        // Outside of the inventory it is found too, over the shop
        let away = told(below, None, AWAY);
        assert_eq!((away.hand.as_deref(), away.mouse, away.at_description), (Some("open"), None, Some(false)), "{way:?}");
        let mut without_a_hand = Made::new(&[(29, &scimitar)]);
        without_a_hand.description(below, &scimitar);
        assert_eq!(from_a_browser(&without_a_hand, way).unwrap().at_description, None, "{way:?}");
    }
}

#[test]
fn nothing_is_read_without_the_inventory_or_a_player_s_shop() {
    let drawn = |without: &dyn Fn(&mut Made)| {
        let mut made = Made::new(&[(3, &item(SCIMITAR))]);
        without(&mut made);
        made.dragging(&item(SCIMITAR), AWAY, USUAL, 0)
    };
    let (whole, no_shop) = (drawn(&|_| ()), drawn(&|made| made.fill(60, 40, 40, 40, [0; 3])));
    let no_inventory = drawn(&|made| made.fill(AT.0, AT.1, 170, 20, [0; 3]));
    assert_eq!([&whole, &no_inventory, &no_shop].map(|made| told(&made.0, false).is_some()), [true, false, false]);
    // Nothing can be sold in another player's shop. Its coin is 110 columns and 132 rows from its corner, and its button BUY ITEM 144 and 93
    let anothers = drawn(&|made| {
        made.coin(180, 210);
        made.fill(60, 40, 40, 40, [0; 3]);
        made.lay(&PLAYER_SHOP_BUY_ITEM.colours(), 210 - 132 + 93, 180 - 110 + 144, |_, its| Some(its));
    });
    for way in WAYS {
        assert_eq!([&whole, &no_inventory, &no_shop, &anothers].map(|made| from_a_browser(made, way).is_ok()), [true, false, false, false], "{way:?}");
    }
    assert!(from_a_browser::read(&whole.0, &DraggedItemPanel, None).is_err(), "at normal size from a browser");
}
