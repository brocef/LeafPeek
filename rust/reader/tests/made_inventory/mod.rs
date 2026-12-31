//! Pictures of an open inventory beside a player's shop, put together from the program's own pictures: the title, the hands and the items.
#![allow(dead_code, clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_reader::dragged_item::DraggedItemPanel;
use leafpeek_reader::slots::FRAME;
use leafpeek_reader::tables::item_pictures::EMPTY;
use leafpeek_reader::tables::templates::{INVENTORY, ITEM_PICTURES, PLAYER_SHOP, POINTER_HANDS};
use picture::Pixels;
use picture::sent::Sender;
use types::{DraggedItem, Value};

#[path = "../from_a_browser/mod.rs"]
pub mod from_a_browser;

/// The inventory's corner, as x and y.
pub const AT: (usize, usize) = (400, 100);
pub const EDGE: [u8; 3] = [190, 201, 206];
/// The place of an item from the closed hand's picture: rows and columns.
pub const USUAL: (i64, i64) = (-4, -5);

pub fn item(name: &str) -> Pixels {
    ITEM_PICTURES.iter().find(|(its, _)| *its == name).unwrap().1.colours()
}

pub struct Made(pub Pixels);

impl Made {
    /// An open inventory with these items in these slots, on a ground of many colours.
    pub fn new(items: &[(usize, &Pixels)]) -> Self {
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
    pub fn coin(&mut self, x: usize, y: usize) {
        let coin = PLAYER_SHOP.colours();
        self.fill(x - 4, y - 4, coin.width() + 8, coin.height() + 8, coin.view().pixel(0, 0).unwrap());
        coin.view().rows().enumerate().for_each(|(row, pixels)| self.fill(x + coin.width(), y + row, 8, 1, *pixels.last().unwrap()));
        self.lay(&coin, y as i64, x as i64, |_, its| Some(its));
    }

    pub fn fill(&mut self, x: usize, y: usize, width: usize, height: usize, colour: [u8; 3]) {
        (y..y + height).for_each(|row| self.0.row_mut(row)[x..x + width].fill(colour));
    }

    pub fn lay(&mut self, laid: &Pixels, top: i64, left: i64, mut by: impl FnMut([u8; 3], [u8; 3]) -> Option<[u8; 3]>) {
        for (row, pixels) in laid.view().rows().enumerate() {
            for (column, its) in pixels.iter().enumerate() {
                let at = &mut self.0.row_mut((top + row as i64) as usize)[(left + column as i64) as usize];
                *at = by(*at, *its).unwrap_or(*at);
            }
        }
    }

    /// An item's description with this corner, up to its picture: the dot before the name, and the item doubled.
    pub fn description(&mut self, (left, top): (usize, usize), its: &Pixels) {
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
    pub fn hand(mut self, form: &str, (top, left): (i64, i64)) -> Self {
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
    pub fn dragging(mut self, item: &Pixels, hand: (i64, i64), place: (i64, i64), more: u16) -> Self {
        let half = |behind: u8, its: u8| ((u16::from(behind) + u16::from(its) + more) / 2).min(255) as u8;
        self.lay(item, hand.0 + place.0, hand.1 + place.1, |behind, its| (its != EMPTY).then(|| std::array::from_fn(|channel| half(behind[channel], its[channel]))));
        self.hand("closed", hand)
    }

    pub fn doubled(&self) -> Pixels {
        Pixels::by_rows(2 * self.0.height(), 2 * self.0.width(), |row, into| {
            into.iter_mut().zip(self.0.view().row(row / 2).iter().flat_map(|pixel| [pixel; 2])).for_each(|(into, pixel)| *into = *pixel);
        })
    }
}

pub fn corner(slot: usize) -> (usize, usize) {
    (AT.0 + slot % 5 * 36, AT.1 + 44 + slot / 5 * 34)
}

/// Far from the inventory: row and column.
pub const AWAY: (i64, i64) = (300, 200);

pub type Way = (Sender, (usize, usize));

pub fn from_a_browser(made: &Made, way: Way) -> Result<DraggedItem, &'static str> {
    from_a_browser::read(&made.0, &DraggedItemPanel, Some(way)).map(|(_, value)| if let Value::DraggedItem(value) = value { value } else { unreachable!() })
}
