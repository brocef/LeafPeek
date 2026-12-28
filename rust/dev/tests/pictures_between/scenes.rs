//! Made pictures of the game, put together from the pieces of `pieces.png`.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::{Arc, Mutex, OnceLock};

use engine::png_files::decoded;
use picture::Pixels;

pub const WIDTH: usize = 1366;
pub const HEIGHT: usize = 768;
const GREY: [u8; 3] = [90; 3];
/// Where the windows stand, unless a scene says otherwise.
pub const SHOP: (i64, i64) = (400, 60);
pub const BAG: (i64, i64) = (760, 60);
const CHANNELS: (i64, i64) = (360, 100);
/// From a box's corner to the place that the mouse points at.
const FROM_THE_MOUSE: (i64, i64) = (9 - 3, 38 - 2);

struct Sheet {
    pixels: Pixels,
    places: BTreeMap<&'static str, [usize; 4]>,
}

fn read(path: &Path) -> Pixels {
    let data = std::fs::read(path).unwrap_or_else(|why| panic!("{}: {why}", path.display()));
    decoded(&data).unwrap_or_else(|| panic!("{} is no picture", path.display()))
}

fn sheet() -> &'static Sheet {
    static SHEET: OnceLock<Sheet> = OnceLock::new();
    SHEET.get_or_init(|| {
        let place = |line: &'static str| {
            let mut parts = line.splitn(5, ' ');
            let numbers = std::array::from_fn(|_| parts.next().unwrap().parse().unwrap());
            (parts.next().unwrap(), numbers)
        };
        let pixels = read(&Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/pictures_between/pieces.png"));
        Sheet { pixels, places: include_str!("pieces.txt").lines().map(place).collect() }
    })
}

/// What stands in the status bar, as the names of its pieces say it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Bar {
    pub level: &'static str,
    pub exp: &'static str,
    pub hp: &'static str,
    pub mp: &'static str,
    pub name: &'static str,
}

pub const BAR: Bar = Bar { level: "47", exp: "428,089[77.04%]", hp: "[1204/1513]", mp: "[527/1242]", name: "Quarmby7" };

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Shop {
    pub at: (i64, i64),
    pub seller: &'static str,
    pub rows: Vec<&'static str>,
    /// "short" for a list that does not scroll, else where its thumb is.
    pub scroll: &'static str,
    /// The button "Open Store" of the player's own shop: grey, or orange while it is being stocked.
    pub button: Option<&'static str>,
}

pub fn shop(seller: &'static str, rows: &[&'static str]) -> Shop {
    Shop { at: SHOP, seller, rows: rows.to_vec(), scroll: "short", button: None }
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Bag {
    pub window: &'static str,
    pub slots: Vec<(usize, &'static str)>,
}

pub fn bag(slots: &[(usize, &'static str)]) -> Bag {
    Bag { window: "bag use", slots: slots.to_vec() }
}

/// One picture. The later fields lie over the earlier ones.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
pub struct Scene {
    pub black: bool,
    pub bar: Option<Bar>,
    pub map: Option<&'static str>,
    /// The newest first, each with its strength in thousandths.
    pub messages: Vec<(&'static str, u32)>,
    pub bag: Option<Bag>,
    pub npc: Option<&'static str>,
    pub shop: Option<Shop>,
    /// The window "Change Channel".
    pub window: Option<&'static str>,
    /// A screen before play, by its sign, and the world with its channels on that of the channels.
    pub before: Option<&'static str>,
    pub channels: Option<&'static str>,
    /// An item's description, and where the mouse points.
    pub item: Option<(&'static str, (i64, i64))>,
    /// Something lies over these places: x, y, width and height.
    pub covers: Vec<(i64, i64, i64, i64)>,
}

fn paste(on: &mut Pixels, name: &str, (x, y): (i64, i64)) {
    let sheet = sheet();
    let [left, top, width, height] = *sheet.places.get(name).unwrap_or_else(|| panic!("there is no piece {name:?}"));
    for (down, row) in (y..).zip(top..top + height).filter(|(down, _)| (0..HEIGHT as i64).contains(down)) {
        let to = on.row_mut(down as usize);
        for (across, pixel) in (x..).zip(&sheet.pixels.view().row(row)[left..left + width]).filter(|(across, _)| (0..WIDTH as i64).contains(across)) {
            to[across as usize] = *pixel;
        }
    }
}

/// A line of text that has faded to this strength, over the plain ground, as `write` in `tests/test_gain_messages.py` draws it.
fn message(on: &mut Pixels, name: &str, slot: i64, strength: u32) {
    let sheet = sheet();
    let [left, top, width, height] = sheet.places[format!("message {name}").as_str()];
    let share = f64::from(strength) / 1000.0;
    for row in 0..height {
        let to = &mut on.row_mut(606 - 14 * slot as usize + row)[1060..1060 + width];
        for (to, full) in to.iter_mut().zip(&sheet.pixels.view().row(top + row)[left..left + width]) {
            for (to, (full, ground)) in to.iter_mut().zip(full.iter().zip(GREY)) {
                *to = (f64::from(*full) * share + f64::from(ground) * (1.0 - share)).round() as u8;
            }
        }
    }
}

impl Scene {
    fn drawn(&self) -> Pixels {
        let mut on = Pixels::by_rows(HEIGHT, WIDTH, |_, row| row.fill(if self.black { [0; 3] } else { GREY }));
        let on = &mut on;
        if let Some(sign) = self.before {
            paste(on, "book", (0, 0));
            paste(on, &format!("sign {sign}"), (176, 96));
        }
        if let Some(bar) = self.bar {
            paste(on, &format!("bar {}", bar.level), (290, 734));
            for (what, text, at) in [("exp", bar.exp, (747, 737)), ("hp", bar.hp, (520, 737)), ("mp", bar.mp, (631, 737)), ("name", bar.name, (363, 752))] {
                paste(on, &format!("{what} {text}"), at);
            }
        }
        if let Some(map) = self.map {
            paste(on, &format!("map {map}"), (0, 0));
        }
        for (slot, (text, strength)) in (0..).zip(&self.messages) {
            message(on, text, slot, *strength);
        }
        if let Some(bag) = &self.bag {
            paste(on, bag.window, BAG);
            for (slot, what) in &bag.slots {
                let (row, column) = (*slot as i64 / 5, *slot as i64 % 5);
                paste(on, &format!("slot {what}"), (BAG.0 + 36 * column, BAG.1 + 44 + 34 * row));
            }
        }
        if let Some(npc) = self.npc {
            paste(on, &format!("npc {npc}"), SHOP);
        }
        if let Some(shop) = &self.shop {
            let (x, y) = shop.at;
            paste(on, "shop", shop.at);
            paste(on, &format!("seller {}", shop.seller), (x, y + 8));
            paste(on, &format!("bar {}", shop.scroll), (x + 203, y));
            if let Some(button) = shop.button {
                paste(on, &format!("button {button}"), (x + 138, y + 88));
            }
            for (at, row) in (0..).zip(&shop.rows) {
                paste(on, &format!("row {row}"), (x, y + 154 + 40 * at));
            }
        }
        if let Some(window) = self.window {
            paste(on, &format!("channel {window}"), CHANNELS);
        }
        if let Some(channels) = self.channels {
            paste(on, &format!("channels {channels}"), (400, 340));
        }
        if let Some((item, (x, y))) = self.item {
            paste(on, &format!("item {item}"), (x + FROM_THE_MOUSE.0, y + FROM_THE_MOUSE.1));
        }
        for (x, y, width, height) in &self.covers {
            for row in *y..y + height {
                on.row_mut(row as usize)[*x as usize..(x + width) as usize].fill([30, 60, 90]);
            }
        }
        std::mem::replace(on, Pixels::by_rows(1, 1, |_, _| ()))
    }

    /// Each picture is drawn once.
    pub fn pixels(&self) -> Arc<Pixels> {
        static DRAWN: Mutex<BTreeMap<String, Arc<Pixels>>> = Mutex::new(BTreeMap::new());
        let name = format!("{self:?}");
        let known = DRAWN.lock().unwrap().get(&name).cloned();
        known.unwrap_or_else(|| {
            let drawn = Arc::new(self.drawn());
            DRAWN.lock().unwrap().insert(name, drawn.clone());
            drawn
        })
    }
}
