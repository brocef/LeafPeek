//! A made-up year of shops in the old tables, always the same for one seed, and a second store made of it with what the first one lacks. Old visits are summed up in the new tables
//! (`plugins/market_analyzer/store/days.ts`), and by these stores it is shown that no price changes by that (`same`, `tools/market-year.mjs`).
//!
//! The items are the game's, from LeafPeek's own tables. Sellers, titles, prices and stats are made up.
//!
//! **The same on every computer:** only sums, products and quotients of fractions are used here. Each system works out powers by itself, with another last digit at times (`power`).

use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use reader::tables::equipment::{self, Equipment};
use reader::tables::items::{self, Category, Item};
use rusqlite::{Connection, params};

use super::Wrong;
use crate::checks::needs_hover;
use crate::groups::type_name;
use crate::spot_price::SpotPrices;
use crate::store::{Outside, Store};

/// When the last day ends, in seconds since 1970.
const END: f64 = 1_798_700_000.0;
const DAY: f64 = 86_400.0;
pub const WORLDS: [&str; 2] = ["Made-up world A", "Made-up world B"];
const SEED: u64 = 20_261_231;
const SEED_OF_SECOND: u64 = 20_270_101;
const SELLERS: u64 = 3000;
const PAGE: usize = 6;

/// How much is made.
#[derive(Debug, Clone, Copy)]
pub struct Size {
    pub days: u32,
    /// Shops of others that are seen on a day. Four in five of them stand open at once.
    pub shops: u32,
}

pub const YEAR: Size = Size { days: 365, shops: 100 };
pub const SMALL: Size = Size { days: 90, shops: 20 };

/// Always the same numbers for one seed (splitmix64).
struct Chance(u64);

impl Chance {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    /// From 0 to just below 1.
    fn part(&mut self) -> f64 {
        (self.next() >> 11) as f64 / (1_u64 << 53) as f64
    }
    fn below(&mut self, many: u64) -> u64 {
        self.next() % many.max(1)
    }
    fn place(&mut self, many: usize) -> usize {
        self.below(many as u64) as usize
    }
    fn happens(&mut self, often: f64) -> bool {
        self.part() < often
    }
    fn of<T: Copy>(&mut self, all: &[T], otherwise: T) -> T {
        all.get(self.place(all.len())).copied().unwrap_or(otherwise)
    }
}

/// The natural logarithm of a number from 1 on, by a sum.
fn logarithm(of: f64) -> f64 {
    let (mut left, mut halved) = (of, 0.0);
    while left >= 2.0 {
        (left, halved) = (left / 2.0, halved + 1.0);
    }
    let sum = |x: f64| {
        let part = (x - 1.0) / (x + 1.0);
        (0..30).rev().fold(0.0, |sum, n| sum * part * part + 2.0 / f64::from(2 * n + 1)) * part
    };
    sum(left) + halved * sum(2.0)
}

/// `base`, from 1 on, to a power from 0 on, by sums and products alone.
fn power(base: f64, by: f64) -> f64 {
    let (mut small, mut squared) = (logarithm(base) * by, 0);
    while small > 0.5 {
        (small, squared) = (small / 2.0, squared + 1);
    }
    let sum = (1..25).rev().fold(1.0, |sum, n| 1.0 + small / f64::from(n) * sum);
    (0..squared).fold(sum, |found, _| found * found)
}

/// What a shop can have.
struct Thing {
    item: &'static Item,
    piece: Option<&'static Equipment>,
    base: f64,
}

/// Items of one kind, each less often in a shop than the one before.
struct Pool {
    things: Vec<Thing>,
    sums: Vec<f64>,
}

impl Pool {
    fn new(mut things: Vec<Thing>, most: usize, chance: &mut Chance) -> Self {
        for at in (1..things.len()).rev() {
            things.swap(at, chance.place(at + 1));
        }
        things.truncate(most);
        let mut sum = 0.0;
        let next = |at: usize| {
            sum += 1.0 / power((at + 1) as f64, 0.7);
            sum
        };
        Self { sums: (0..things.len()).map(next).collect(), things }
    }
    fn one(&self, chance: &mut Chance) -> Option<&Thing> {
        let at = chance.part() * self.sums.last()?;
        self.things.get(self.sums.partition_point(|sum| *sum < at)).or(self.things.last())
    }
}

/// A stat of a piece: its name, how much in all, and how much of it scrolls added.
type Stat = (&'static str, i64, i64);

/// What the piece in a row is, whether or not somebody looks.
struct Piece {
    its: &'static Equipment,
    stats: Vec<Stat>,
    left: i64,
    /// When somebody looked.
    read: Option<f64>,
}

/// A row of a shop.
struct Row {
    name: &'static str,
    id: u32,
    category: &'static str,
    price: i64,
    per_bundle: i64,
    count: i64,
    sold: bool,
    piece: Option<Piece>,
}

impl Row {
    fn alike(&self) -> (&'static str, i64, i64, i64, bool) {
        (self.name, self.price, self.per_bundle, self.count, self.sold)
    }
    fn each(&self) -> f64 {
        self.price as f64 / self.per_bundle as f64
    }
}

struct Shop {
    seller: u64,
    title: String,
    map: String,
    channel: i64,
    world: &'static str,
    closes: f64,
    /// It stands for weeks, and the player walks past it nearly each time.
    is_passed: bool,
    rows: Vec<Row>,
}

/// The stat that scrolls are used for, where it is not an attack.
fn main_stat(shown: &str) -> &'static str {
    match shown {
        "Gloves" => "Weapon Attack",
        "Shoes" => "Speed",
        "Cape" => "STR",
        _ => "DEX",
    }
}

fn scrolled(its: &'static Equipment, chance: &mut Chance) -> Piece {
    let is_attack = |name: &str| matches!(name, "Weapon Attack" | "Magic Attack");
    let slots = its.slots.unwrap_or(0);
    let used = if chance.happens(0.4) { 0 } else { 1 + chance.below(slots.max(1) as u64) as i64 };
    let main = its.stats.iter().map(|(name, _)| *name).find(|name| is_attack(name)).unwrap_or_else(|| main_stat(type_name(its.kind())));
    let worked = (0..used).filter(|_| chance.happens(0.6)).count() as i64;
    let added = worked * if is_attack(main) { 2 } else { 1 };
    let mut stats: Vec<Stat> = its.stats.iter().map(|(name, total)| (*name, *total, 0)).collect();
    if added > 0 {
        match stats.iter_mut().find(|(name, ..)| *name == main) {
            Some(one) => (one.1, one.2) = (one.1 + added, added),
            None => stats.push((main, added, added)),
        }
    }
    Piece { its, stats, left: slots - used, read: None }
}

/// What the shops of a year are made of.
struct Goods {
    equipment: Pool,
    uses: Pool,
    etc: Pool,
}

impl Goods {
    fn new(chance: &mut Chance) -> Self {
        let (mut equipment, mut uses, mut etc) = (Vec::new(), Vec::new(), Vec::new());
        for item in items::table().iter().filter(|item| !item.cash && !item.key.contains('"')) {
            let pieces: Vec<&'static Equipment> = equipment::of(item.key, None, None).collect();
            let base = 1000.0 * power(10.0, 3.2 * chance.part());
            match (item.category, pieces.as_slice()) {
                (Category::Equip, [piece]) if needs_hover(item.key) && piece.slots.is_some() && !type_name(piece.kind()).is_empty() => {
                    equipment.push(Thing { item, piece: Some(piece), base: base * 5.0 });
                }
                (Category::Use, _) if item.npc_price.is_some() => uses.push(Thing { item, piece: None, base }),
                (Category::Etc, _) if item.npc_price.is_some() => etc.push(Thing { item, piece: None, base: base / 20.0 }),
                _ => {}
            }
        }
        Self { equipment: Pool::new(equipment, 500, chance), uses: Pool::new(uses, 300, chance), etc: Pool::new(etc, 400, chance) }
    }

    fn row(&self, chance: &mut Chance) -> Result<Row, Wrong> {
        let which = chance.part();
        let pool = if which < 0.45 {
            &self.equipment
        } else if which < 0.75 {
            &self.uses
        } else {
            &self.etc
        };
        let thing = pool.one(chance).ok_or("the game's tables have no items of a kind")?;
        let piece = thing.piece.map(|its| scrolled(its, chance));
        let added: i64 = piece.iter().flat_map(|piece| &piece.stats).map(|(_, _, added)| added).sum();
        let each = thing.base * (1.0 + 0.25 * added as f64) * (0.7 + 0.6 * chance.part()) * if chance.happens(0.01) { 12.0 } else { 1.0 };
        let per_bundle = if piece.is_some() || chance.happens(0.6) { 1 } else { chance.of(&[10, 50, 100, 200], 1) };
        Ok(Row {
            name: thing.item.key,
            id: *thing.item.ids.first().ok_or("an item without a number")?,
            category: thing.item.category.name(),
            price: ((each * per_bundle as f64 / 100.0).round() * 100.0 - 1.0).max(1.0) as i64,
            per_bundle,
            count: if piece.is_some() { 1 } else { 1 + chance.below(30) as i64 },
            sold: false,
            piece,
        })
    }
}

fn refused(error: rusqlite::Error) -> Wrong {
    format!("the made-up store: {error}")
}

/// Writes one statement's row.
fn put(db: &Connection, sql: &str, given: impl rusqlite::Params) -> Result<(), Wrong> {
    db.prepare_cached(sql).and_then(|mut one| one.execute(given)).map(|_| ()).map_err(refused)
}

const OFFER: &str = "insert into listings (visit, name, item_id, category, price, per_bundle, count, sold, rows) values (?, ?, ?, ?, ?, ?, ?, ?, ?)";
const VISIT: &str = "insert into visits (seller, server, channel, map, title, started, seen, finished, own, pages) values (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)";

/// A year as it goes on.
struct Year {
    chance: Chance,
    goods: Goods,
    open: Vec<Shop>,
    /// How many shops have been open.
    number: u64,
}

impl Year {
    /// Somebody opens a shop who has none yet.
    fn opens(&mut self, at: f64) -> Result<(), Wrong> {
        let (chance, sellers) = (&mut self.chance, self.open.iter().map(|shop| shop.seller).collect::<BTreeSet<_>>());
        let seller = loop {
            let one = chance.below(SELLERS);
            if !sellers.contains(&one) {
                break one;
            }
        };
        self.number += 1;
        let many = 6 + chance.below(13);
        let map = format!("Made-up market {}", 1 + chance.below(22));
        let channel = 1 + chance.below(20) as i64;
        // Most stand for a few days, and a few for 10 to 60: by these it shows whether 40 whole days are enough
        let stands = if chance.happens(0.015) { 10.0 + 50.0 * chance.part() } else { 0.5 + 3.5 * chance.part() };
        let (closes, is_passed) = (at + DAY * stands, stands >= 10.0 && chance.happens(0.5));
        let rows = (0..many).map(|_| self.goods.row(chance)).collect::<Result<_, _>>()?;
        let [first, second] = WORLDS;
        self.open.push(Shop {
            seller,
            title: format!("Made-up shop {}", self.number),
            map,
            channel,
            world: if seller % 10 == 9 { second } else { first },
            closes,
            is_passed,
            rows,
        });
        Ok(())
    }

    /// The player looks into one of the open shops. Since the last look some of it sold, and some of what had sold is gone.
    fn looks_into_one(&mut self, db: &Connection, at: f64) -> Result<(), Wrong> {
        let (chance, goods) = (&mut self.chance, &self.goods);
        let passes = |which: usize, chance: &mut Chance| self.open.get(which).is_some_and(|shop| shop.is_passed) && !chance.happens(0.05);
        let mut which = chance.place(self.open.len());
        while passes(which, chance) {
            which = chance.place(self.open.len());
        }
        let shop = self.open.get_mut(which).ok_or("no shop is open")?;
        let mut noticed: Vec<(&'static str, u32, &'static str, f64, i64)> = Vec::new();
        shop.rows.retain(|one| !(one.sold && chance.happens(0.25)));
        for one in shop.rows.iter_mut().filter(|one| !one.sold) {
            if chance.happens(0.12) {
                let gone = if one.count > 1 && chance.happens(0.7) { 1 + chance.below(one.count as u64 - 1) as i64 } else { one.count };
                noticed.push((one.name, one.id, one.category, one.each(), gone * one.per_bundle));
                if gone == one.count { one.sold = true } else { one.count -= gone }
            }
            let is_read = one.piece.as_ref().is_some_and(|piece| piece.read.is_some());
            if !is_read
                && chance.happens(0.5)
                && let Some(piece) = &mut one.piece
            {
                piece.read = Some(at + 1.0);
            }
        }
        if shop.rows.is_empty() {
            shop.rows.push(goods.row(chance)?);
        }
        let seen = at + 5.0 + 40.0 * chance.part();
        let world = (!chance.happens(0.05)).then_some(shop.world);
        let pages = shop.rows.len().div_ceil(PAGE) as i64;
        put(db, VISIT, params![format!("Seller{:05}", shop.seller), world, shop.channel, shop.map, shop.title, at, seen, 0, pages])?;
        let visit = db.last_insert_rowid();
        put_rows(db, visit, seen, &shop.rows)?;
        for (name, id, category, each, pieces) in noticed {
            put(db, "insert into sales (visit, name, item_id, category, each, items, time) values (?, ?, ?, ?, ?, ?, ?)", params![visit, name, id, category, each, pieces, at])?;
        }
        if chance.happens(0.03) {
            // And once more, when the seller's name did not read
            put(
                db,
                "insert into unnamed (id, server, channel, map, title, started, seen) values (?, ?, ?, ?, ?, ?, ?)",
                params![visit, world, shop.channel, shop.map, shop.title, at + 60.0, at + 70.0],
            )?;
            for one in shop.rows.iter().take(PAGE) {
                let sql = "insert into unnamed_rows (unnamed, name, item_id, category, price, per_bundle, count, sold, rows) values (?, ?, ?, ?, ?, ?, ?, ?, 1)";
                put(db, sql, params![visit, one.name, one.id, one.category, one.price, one.per_bundle, one.count, one.sold])?;
            }
        }
        Ok(())
    }

    /// The player's own shop, with one page that never sells.
    fn own_shop(&mut self, db: &Connection, at: f64) -> Result<(), Wrong> {
        put(db, VISIT, params!["MadeUpOwner", WORLDS.first(), 1, "Made-up market 1", "My made-up shop", at, at + 100.0, 1, 1])?;
        let visit = db.last_insert_rowid();
        put(db, "insert into counted (visit, opened, sold) values (?, ?, '[]')", params![visit, at])?;
        for _ in 0..PAGE {
            let one = self.goods.row(&mut self.chance)?;
            put(db, OFFER, params![visit, one.name, one.id, one.category, one.price, one.per_bundle, one.count, false, 1])?;
        }
        Ok(())
    }
}

/// What a visit says of its rows: the offers, of which alike ones are one, the looks at equipment, and the places.
fn put_rows(db: &Connection, visit: i64, seen: f64, rows: &[Row]) -> Result<(), Wrong> {
    let place = |(one, n): (&Row, i64)| format!("[{n}, \"{}\", {}, {}, {}, {}, 0]", one.name, one.price, one.per_bundle, one.count, u8::from(one.sold));
    let places: Vec<String> = rows.iter().zip(1..).map(place).collect();
    put(db, "insert into places (visit, pages, shown) values (?, ?, ?)", params![visit, rows.len().div_ceil(PAGE) as i64, format!("[{}]", places.join(", "))])?;
    let mut alike: Vec<(&Row, i64)> = Vec::new();
    for one in rows {
        match alike.iter_mut().find(|(other, _)| other.alike() == one.alike()) {
            Some((_, times)) => *times += 1,
            None => alike.push((one, 1)),
        }
    }
    for (one, times) in alike {
        put(db, OFFER, params![visit, one.name, one.id, one.category, one.price, one.per_bundle, one.count, one.sold, times])?;
    }
    for (one, n) in rows.iter().zip(1_i64..) {
        let read = one.piece.as_ref().and_then(|piece| Some((piece, piece.read?)));
        if let Some((piece, read)) = read {
            let stats: Vec<String> = piece.stats.iter().map(|(name, total, added)| format!("[\"{name}\", {total}, {added}]")).collect();
            let sql = "insert into checks (visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, null, ?, ?)";
            let improved = piece.its.slots.unwrap_or(0) - piece.left;
            put(
                db,
                sql,
                params![
                    visit,
                    one.name,
                    one.id,
                    one.price,
                    one.per_bundle,
                    format!("[{}]", stats.join(", ")),
                    piece.left,
                    improved,
                    piece.its.gender,
                    type_name(piece.its.kind()),
                    read,
                    one.sold,
                    n
                ],
            )?;
        }
        let sql = "insert into slots (visit, slot, certain, name, item_id, price, per_bundle, count, sold, seen, read) values (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)";
        put(db, sql, params![visit, n, one.name, one.id, one.price, one.per_bundle, one.count, one.sold, seen, read.map(|(_, read)| read)])?;
    }
    Ok(())
}

/// Puts the year into a store that has its tables and no rows.
fn fill(db: &Connection, size: Size) -> Result<(), Wrong> {
    let mut chance = Chance(SEED);
    let goods = Goods::new(&mut chance);
    let mut year = Year { chance, goods, open: Vec::new(), number: 0 };
    let at_once = (size.shops as usize * 4).div_ceil(5);
    db.execute_batch("begin").map_err(refused)?;
    for day in 0..size.days {
        let start = END - f64::from(size.days - day) * DAY;
        let mut moments: Vec<f64> = (0..size.shops).map(|_| start + 0.3 * DAY + 0.5 * DAY * year.chance.part()).collect();
        moments.sort_by(f64::total_cmp);
        for at in moments {
            year.open.retain(|shop| shop.closes > at);
            while year.open.len() < at_once {
                year.opens(at)?;
            }
            year.looks_into_one(db, at)?;
        }
        if day % 2 == 0 {
            year.own_shop(db, start + 0.9 * DAY)?;
        }
    }
    db.execute_batch("commit").map_err(refused)
}

/// From which price for one each of these items' prices are for a shop's spot. The number itself is the plugin's own, so it is looked for.
fn spots(names: &[String]) -> BTreeMap<String, f64> {
    let from = |name: &String| {
        let spots = SpotPrices::of(name);
        let (mut low, mut high) = (0_u64, 1 << 50);
        while spots.has(high as f64) && high - low > 1 {
            let middle = low.midpoint(high);
            if spots.has(middle as f64) { high = middle } else { low = middle }
        }
        spots.has(high as f64).then(|| (name.clone(), high as f64))
    };
    names.iter().filter_map(from).collect()
}

/// All names that the store has, in the order of their letters.
fn names(db: &Connection) -> Result<Vec<String>, Wrong> {
    list(db, "select name from listings union select name from sales union select name from checks union select name from unnamed_rows order by name", [], |row| row.get(0))
}

fn list<T>(db: &Connection, sql: &str, given: impl rusqlite::Params, one: impl FnMut(&rusqlite::Row<'_>) -> rusqlite::Result<T>) -> Result<Vec<T>, Wrong> {
    let mut ask = db.prepare(sql).map_err(refused)?;
    ask.query_map(given, one).and_then(Iterator::collect).map_err(refused)
}

/// Gives a year what it lacks:
///
/// - prices for the spot, among offers, sales and looks without a seller;
/// - own shops of four characters, in two worlds and without one, with own rows that were not seen again, and a shop being stocked;
/// - sellers who are seen in both worlds and without one;
/// - shops without a seller that have the title of one with a seller, seen on another day;
/// - old prices, looks at equipment that ended, and places whose number is not certain or that did not read;
/// - throwing stars that get cheaper from visit to visit;
/// - evenings on which the clock was 60 days behind, and around each of them ten shops that sold the same glove, and ten that sold the same shoes;
/// - shops in which a cape stood sold for four weeks, and only the first visit and the last showed it.
fn add_what_it_lacks(db: &Connection) -> Result<(), Wrong> {
    let chance = &mut Chance(SEED_OF_SECOND);
    let [first, second] = WORLDS;
    db.execute_batch("begin").map_err(refused)?;
    let own = list(db, "select id from visits where own = 1 order by id", [], |row| row.get::<_, i64>(0))?;
    for (k, visit) in own.iter().enumerate() {
        let (seller, world) = match k {
            k if k % 4 == 1 => ("Second own", Some(second)),
            k if k % 8 == 2 => ("Third own", None),
            k if k % 8 == 6 => ("Third own", Some(if k % 3 == 1 { second } else { first })),
            k if k % 12 == 3 => ("MadeUpOwner", None),
            k if k % 16 == 7 => ("Fourth own", None),
            _ => continue,
        };
        put(db, "update visits set seller = ?, server = ? where id = ?", params![seller, world, visit])?;
    }
    for seller in list(db, "select distinct seller from visits where own = 0 order by seller", [], |row| row.get::<_, String>(0))? {
        if !chance.happens(1.0 / 12.0) {
            continue;
        }
        for visit in list(db, "select id from visits where seller = ? order by id", [&seller], |row| row.get::<_, i64>(0))? {
            if chance.happens(0.4) {
                put(db, "update visits set server = ? where id = ?", params![chance.of(&[Some(first), Some(second), None], None), visit])?;
            }
        }
    }
    let spots = spots(&names(db)?);
    for (ask, change, often) in [
        (
            "select l.rowid, l.name, v.own = 1 from listings l join visits v on v.id = l.visit order by l.rowid",
            "update listings set price = ?, per_bundle = 1 where rowid = ?",
            0.03,
        ),
        ("select rowid, name, 0 from sales order by rowid", "update sales set each = ? where rowid = ?", 0.02),
        ("select rowid, name, 0 from unnamed_rows order by rowid", "update unnamed_rows set price = ?, per_bundle = 1 where rowid = ?", 0.05),
    ] {
        for (row, name, is_own) in list(db, ask, [], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?, row.get::<_, bool>(2)?)))? {
            if let Some(spot) = spots.get(&name)
                && chance.happens(if is_own { 0.25 } else { often })
            {
                put(db, change, params![*spot as i64 * chance.of(&[1, 1, 2, 9], 1), row])?;
            }
        }
    }
    for visit in own.iter().step_by(5) {
        put(db, "update listings set rows = 0 where rowid = (select min(rowid) from listings where visit = ?)", [visit])?;
    }
    for (look, started) in list(db, "select id, started from unnamed where id % 3 = 0 order by id", [], |row| Ok((row.get::<_, i64>(0)?, row.get::<_, f64>(1)?)))? {
        let near = "select title from visits where own = 0 and started between ?1 - 432000 and ?1 + 432000 order by abs(started - ?1), id limit 1 offset ?2";
        if let Some(title) = list(db, near, params![started, chance.below(31) as i64], |row| row.get::<_, String>(0))?.first() {
            put(db, "update unnamed set title = ? where id = ?", params![title, look])?;
        }
    }
    // What is stored is the price of a single star, as an older LeafPeek did: the right one is that of the stack in the visit before
    let stars = "from listings where item_id between 2070000 and 2079999 and visit in (select id from visits where own = 0)";
    put(db, &format!("update listings set price = max(1, price - 7 * (visit % 1009)), was = 1.5 where rowid in (select rowid {stars})"), [])?;
    for (ask, change, often) in [
        (
            "select rowid from listings where not coalesce(item_id between 2070000 and 2079999, 0) order by rowid",
            "update listings set was = price * 1.5 / per_bundle where rowid = ?",
            0.05,
        ),
        ("select rowid from checks order by rowid", "update checks set ended = read + 2 where rowid = ?", 0.03),
        ("select rowid from slots order by rowid", "update slots set certain = 0 where rowid = ?", 0.01),
        (
            "select rowid from slots order by rowid",
            "update slots set name = null, item_id = null, price = null, per_bundle = null, count = null, sold = null, read = null where rowid = ?",
            0.01,
        ),
    ] {
        for row in list(db, ask, [], |row| row.get::<_, i64>(0))? {
            if chance.happens(often) {
                put(db, change, [row])?;
            }
        }
    }
    // A look that ended stays with the visit it ended in: no later one takes it over (`Checks::end`)
    put(db, "create temp table over (name, read, visit, primary key (name, read))", [])?;
    put(db, "insert into over select name, read, min(visit) from checks where ended is not null group by name, read", [])?;
    let carried = "exists (select 1 from over where over.name = it.name and over.read = it.read and over.visit < it.visit)";
    put(db, &format!("update slots as it set read = null where {carried}"), [])?;
    put(db, &format!("delete from checks as it where {carried}"), [])?;
    put(db, "drop table over", [])?;
    put(db, "insert into stocked values ('Maker', ?)", [first])?;
    long_sold(db)?;
    clock_behind(db)?;
    db.execute_batch("commit").map_err(refused)
}

/// Equipment by its name, its number and its stats.
type Sold = (&'static str, u32, &'static Equipment);

/// Equipment of this kind that the made-up shops sell.
fn piece_of(db: &Connection, kind: &str) -> Result<Sold, Wrong> {
    let found = names(db)?.into_iter().find_map(|name| {
        let its = equipment::of(&name, None, None).next().filter(|its| type_name(its.kind()) == kind && its.slots.is_some())?;
        let item = items::table().iter().find(|item| item.key == name)?;
        Some((item.key, *item.ids.first()?, its))
    });
    found.ok_or_else(|| format!("no shop sells {kind}"))
}

/// Ten visits from this moment on, within a day, after so many others, are made ones to ten other shops. Each sells a potion and this piece, which stands for sale, or sold, or is not shown.
fn rewrite(db: &Connection, (from, after): (f64, i64), (group, price): (&str, i64), (name, id, its): Sold, sold: Option<bool>) -> Result<(), Wrong> {
    let [world, _] = WORLDS;
    let visits =
        list(db, "select id, started, seen from visits where own = 0 and seen >= ? and seen < ? order by id limit 10 offset ?", params![from, from + DAY, after], |row| {
            Ok((row.get::<_, i64>(0)?, row.get::<_, f64>(1)?, row.get::<_, f64>(2)?))
        })?;
    for (shop, (visit, started, seen)) in (1_i64..).zip(visits) {
        for (table, its) in
            [("listings", "visit"), ("sales", "visit"), ("checks", "visit"), ("slots", "visit"), ("places", "visit"), ("unnamed_rows", "unnamed"), ("unnamed", "id")]
        {
            put(db, &format!("delete from {table} where {its} = ?"), [visit])?;
        }
        let change = "update visits set seller = ?, server = ?, title = ?, map = 'Made-up market 2', channel = 2, pages = 1 where id = ?";
        put(db, change, params![format!("{group} {shop}"), world, format!("Made-up shop of {group} {shop}"), visit])?;
        let stats = its.stats.iter().map(|(name, total)| (*name, *total, 0)).collect();
        let piece = Piece { its, stats, left: its.slots.unwrap_or(0), read: Some(started + 1.0) };
        let shown = |sold| Row { name, id, category: "Equip", price: price + 1000 * shop, per_bundle: 1, count: 1, sold, piece: Some(piece) };
        let other = Row { name: "Red Potion", id: 2_000_000, category: "Use", price: 100 + shop, per_bundle: 1, count: 1, sold: false, piece: None };
        let rows: Vec<Row> = sold.map(shown).into_iter().chain([other]).collect();
        put_rows(db, visit, seen, &rows)?;
    }
    Ok(())
}

/// When the first and the last visit was seen.
fn span(db: &Connection) -> Result<(f64, f64), Wrong> {
    list(db, "select min(seen), max(seen) from visits", [], |row| Ok((row.get(0)?, row.get(1)?)))?.into_iter().next().ok_or_else(|| "a store without a visit".to_owned())
}

/// Every 30 days there is a cape that sells, and its shop shows it again only 28 days later: by then the first visit that showed it sold is summed up on the days on which the stores are asked.
fn long_sold(db: &Connection) -> Result<(), Wrong> {
    let (first, last) = span(db)?;
    let mut evening = ((first - END) / DAY).floor() * DAY + END + 18.0 * DAY;
    while evening + 29.0 * DAY <= last {
        let group = format!("Caper of {evening}");
        for (days, sold) in [(-1.0, Some(false)), (0.0, Some(true)), (5.0, None), (11.0, None), (17.0, None), (23.0, None), (28.0, Some(true))] {
            rewrite(db, (evening + days * DAY, 0), (&group, 880_000), piece_of(db, "Cape")?, sold)?;
        }
        evening += 30.0 * DAY;
    }
    Ok(())
}

/// Every 30 days there is an evening on which the computer's clock was 60 days behind. Ten shops had the same glove two days before it, sold it that evening, and had it no more two days later: so a price hangs on visits that seem to be old. Ten
/// others sold shoes three days before.
fn clock_behind(db: &Connection) -> Result<(), Wrong> {
    let (first, last) = span(db)?;
    let mut evening = ((first - END) / DAY).floor() * DAY + END + 22.0 * DAY;
    while evening + 3.0 * DAY <= last {
        let group = format!("Glover of {evening}");
        for (days, sold) in [(-2.0, Some(false)), (0.0, Some(true)), (2.0, None)] {
            rewrite(db, (evening + days * DAY, 0), (&group, 770_000), piece_of(db, "Gloves")?, sold)?;
        }
        // By the first of these visits and the last, the clock seems to have been wrong between them, and Rust dates the sale weeks too early. Once the first is summed up it does not
        let group = format!("Booter of {evening}");
        for (days, sold) in [(-61.0, None), (-9.0, Some(false)), (-3.0, Some(true)), (0.0, None)] {
            rewrite(db, (evening + days * DAY, 10), (&group, 990_000), piece_of(db, "Shoes")?, sold)?;
        }
        // What was read that evening has the wrong time in later visits too, and what was read before keeps its own
        for table in ["checks", "slots"] {
            put(db, &format!("update {table} set read = read - ?2 where read >= ?1 and read < ?1 + 86400.0"), params![evening, 60.0 * DAY])?;
        }
        // A look without a seller has the number of its visit
        for visit in list(db, "select id from visits where seen >= ? and seen < ?", [evening, evening + DAY], |row| row.get::<_, i64>(0))? {
            for change in [
                "update visits set started = started - ?2, seen = seen - ?2 where id = ?1",
                "update sales set time = time - ?2 where visit = ?1",
                "update checks set ended = ended - ?2 where visit = ?1",
                "update slots set seen = seen - ?2 where visit = ?1",
                "update counted set opened = opened - ?2 where visit = ?1",
                "update unnamed set started = started - ?2, seen = seen - ?2 where id = ?1",
            ] {
                put(db, change, params![visit, 60.0 * DAY])?;
            }
        }
        evening += 30.0 * DAY;
    }
    Ok(())
}

/// A store on this connection with the tables that the Market Analyzer makes, as it makes them today.
fn with_tables(db: Connection) -> Result<Store, Wrong> {
    Store::on(db, Outside::new(Rc::new(|| END), Arc::new(files::Memory::new(|| 0.0)))).map_err(|error| format!("the made-up store has no tables: {error:?}"))
}

/// Changes a store in this file, which is made where there is none, and gives its checksum and the names of its items.
fn writes(file: &Path, does: impl FnOnce(&Connection) -> Result<(), Wrong>) -> Result<(u64, Vec<String>), Wrong> {
    with_tables(Connection::open(file).map_err(refused)?)?.connection(|db| {
        db.execute_batch("pragma synchronous = off").map_err(refused)?; // nobody needs half a store after a failure of the computer
        does(db)?;
        Ok((checksum(db)?, names(db)?))
    })
}

/// Writes year.sqlite3, second.sqlite3, and names.txt with all items into this folder. Gives the checksums of both stores.
pub fn write(folder: &Path, size: Size) -> Result<(u64, u64), Wrong> {
    let said = |error: std::io::Error| format!("the made-up store: {error}");
    let (first, second) = (folder.join("year.sqlite3"), folder.join("second.sqlite3"));
    if let Some(there) = [&first, &second].into_iter().find(|file| file.exists()) {
        return Err(format!("{} is there already", there.display()));
    }
    let (sum, names) = writes(&first, |db| fill(db, size))?;
    fs::copy(&first, &second).map_err(said)?;
    let (of_second, more) = writes(&second, add_what_it_lacks)?;
    let names: BTreeSet<String> = names.into_iter().chain(more).collect();
    fs::write(folder.join("names.txt"), names.into_iter().collect::<Vec<_>>().join("\n")).map_err(said)?;
    Ok((sum, of_second))
}

/// A checksum that is the same on every computer (FNV-1a).
#[derive(Debug, PartialEq)]
pub struct Sum(pub u64);

impl Default for Sum {
    fn default() -> Self {
        Self(0xCBF2_9CE4_8422_2325)
    }
}

impl Sum {
    pub fn take(&mut self, bytes: &[u8]) {
        bytes.iter().for_each(|byte| self.0 = (self.0 ^ u64::from(*byte)).wrapping_mul(0x0100_0000_01B3));
    }
}

/// A number for all rows of all tables, with each row's place. Two stores with the same one have the same rows.
fn checksum(db: &Connection) -> Result<u64, Wrong> {
    let mut sum = Sum::default();
    let mut take = |bytes: &[u8]| sum.take(bytes);
    for table in list(db, "select name from sqlite_master where type = 'table' and name not like 'sqlite_%' order by name", [], |row| row.get::<_, String>(0))? {
        take(table.as_bytes());
        let mut ask = db.prepare(&format!("select rowid, * from \"{table}\" order by rowid")).map_err(refused)?;
        let wide = ask.column_count();
        let mut rows = ask.query([]).map_err(refused)?;
        while let Some(row) = rows.next().map_err(refused)? {
            for at in 0..wide {
                match row.get_ref(at).map_err(refused)? {
                    rusqlite::types::ValueRef::Null => take(b"n"),
                    rusqlite::types::ValueRef::Integer(number) => take(&number.to_le_bytes()),
                    rusqlite::types::ValueRef::Real(number) => take(&number.to_bits().to_le_bytes()),
                    rusqlite::types::ValueRef::Text(bytes) | rusqlite::types::ValueRef::Blob(bytes) => take(bytes),
                }
                take(b"|");
            }
        }
    }
    Ok(sum.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    const TINY: Size = Size { days: 12, shops: 10 };

    fn made(size: Size, second: bool) -> Result<(u64, Vec<i64>), Wrong> {
        with_tables(Connection::open_in_memory().map_err(refused)?)?.connection(|db| {
            fill(db, size)?;
            if second {
                add_what_it_lacks(db)?;
            }
            let many = list(db, "select (select count(*) from visits), (select count(*) from listings), (select count(*) from sales), (select count(*) from checks)", [], |row| {
                Ok((0..4).map(|at| row.get(at)).collect::<Result<Vec<i64>, _>>())
            })?;
            Ok((checksum(db)?, many.into_iter().next().ok_or("no answer")?.map_err(refused)?))
        })
    }

    #[test]
    fn the_same_seed_gives_the_same_rows() -> Result<(), Wrong> {
        let (first, many) = made(TINY, false)?;
        assert_eq!((first, &many), (made(TINY, false)?.0, &many));
        // The same number on every computer. Another one means that the made-up year is another: after a change here, or when the game's tables have other items. Then the whole comparison runs once more (tools/market-year.mjs)
        assert_eq!((format!("{first:016x}"), many), ("0113a0765456dc03".to_owned(), vec![126, 1465, 165, 452]));
        let (second, _) = made(TINY, true)?;
        assert_eq!((format!("{second:016x}"), second == first), ("aeca4aaa2ed34ac8".to_owned(), false));
        Ok(())
    }

    #[test]
    fn a_checksum_tells_of_one_other_value() -> Result<(), Wrong> {
        let sum = |change: &str| -> Result<u64, Wrong> {
            with_tables(Connection::open_in_memory().map_err(refused)?)?.connection(|db| {
                fill(db, Size { days: 1, shops: 3 })?;
                db.execute_batch(change).map_err(refused)?;
                checksum(db)
            })
        };
        let all =
            [sum("")?, sum("update visits set seen = seen + 0.001 where id = 2")?, sum("update listings set was = 0 where rowid = 1")?, sum("delete from slots where rowid = 1")?];
        assert_eq!(BTreeSet::from(all).len(), all.len());
        Ok(())
    }

    #[test]
    fn a_power_is_that_of_the_system_but_for_its_last_digits() {
        for (base, by) in [(10.0, 0.0), (10.0, 0.001), (10.0, 1.7), (10.0, 3.2), (1.0, 0.7), (2.0, 0.7), (3.0, 0.7), (499.0, 0.7)] {
            let (ours, its) = (power(base, by), f64::powf(base, by));
            assert!((ours / its - 1.0).abs() < 1e-14, "{base} to the power of {by}: {ours}, and not {its}");
        }
    }

    #[test]
    fn a_price_for_a_spot_begins_where_the_plugin_has_it() {
        let names = ["Silver Ore", "Amethyst Ore", "Work Gloves", "An item that no table has"].map(str::to_owned);
        assert_eq!(spots(&names), BTreeMap::from([("Silver Ore".to_owned(), 100_000.0), ("Amethyst Ore".to_owned(), 200_000.0)]));
    }
}
