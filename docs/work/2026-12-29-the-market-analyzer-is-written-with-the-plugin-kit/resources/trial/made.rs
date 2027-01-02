//! A made-up year of shops, always the same for one seed. The items are the game's, from LeafPeek's own tables; sellers, titles, prices and stats are made up.

use std::collections::{BTreeMap, BTreeSet};

use market::checks::needs_hover;
use market::groups::type_name;
use reader::tables::equipment::{self, Equipment};
use reader::tables::items::{self, Category, Item};
use rusqlite::{Connection, params};
use types::{Json, Object};

pub const NOW: f64 = 1_798_700_000.0;
pub const DAY: f64 = 86_400.0;
pub const WORLD: &str = "Made-up world A";
const OTHER_WORLD: &str = "Made-up world B";
const DAYS: usize = 365;
const SHOPS_AT_ONCE: usize = 80;
const SELLERS: u64 = 3000;
const PAGE: usize = 6;
/// Shop pages to draw labels for.
const CASES: usize = 400;

/// splitmix64
pub struct Chance(pub u64);

impl Chance {
    pub fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    pub fn part(&mut self) -> f64 {
        (self.next() >> 11) as f64 / (1u64 << 53) as f64
    }
    pub fn below(&mut self, many: u64) -> u64 {
        self.next() % many
    }
    fn happens(&mut self, often: f64) -> bool {
        self.part() < often
    }
}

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
            things.swap(at, chance.below(at as u64 + 1) as usize);
        }
        things.truncate(most);
        let mut sum = 0.0;
        let sums = (0..things.len())
            .map(|at| {
                sum += 1.0 / ((at + 1) as f64).powf(0.7);
                sum
            })
            .collect();
        Self { things, sums }
    }
    fn one(&self, chance: &mut Chance) -> &Thing {
        let at = chance.part() * self.sums.last().unwrap();
        &self.things[self.sums.partition_point(|sum| *sum < at).min(self.things.len() - 1)]
    }
}

#[derive(Clone)]
struct Check {
    stats: Vec<(&'static str, i64, i64)>,
    left: i64,
    read: f64,
}

#[derive(Clone)]
struct Slot {
    name: &'static str,
    id: i64,
    category: &'static str,
    price: i64,
    per_bundle: i64,
    count: i64,
    sold: bool,
    piece: Option<&'static Equipment>,
    /// What the piece is, whether or not somebody looked.
    is: Option<(Vec<(&'static str, i64, i64)>, i64)>,
    check: Option<Check>,
}

struct Shop {
    seller: u64,
    title: String,
    map: String,
    channel: i64,
    world: &'static str,
    closes: f64,
    slots: Vec<Slot>,
}

pub struct Made {
    pub visits: usize,
    pub listings: usize,
    pub checks: usize,
    pub cases: Json,
}

const MAIN: [(&str, &[&str]); 4] = [("Gloves", &["Weapon Attack"]), ("Hat", &["DEX"]), ("Shoes", &["Speed"]), ("Cape", &["STR"])];

fn scrolled(piece: &'static Equipment, chance: &mut Chance) -> (Vec<(&'static str, i64, i64)>, i64) {
    let slots = piece.slots.unwrap_or(0);
    let used = if chance.happens(0.4) { 0 } else { 1 + chance.below(slots.max(1) as u64) as i64 };
    let shown = type_name(piece.kind());
    let attack = piece.stats.iter().find(|(name, _)| *name == "Weapon Attack" || *name == "Magic Attack").map(|(name, _)| *name);
    let main = attack.unwrap_or_else(|| MAIN.iter().find(|(name, _)| *name == shown).map_or("DEX", |(_, stats)| stats[0]));
    let worked = (0..used).filter(|_| chance.happens(0.6)).count() as i64;
    let added = worked * if main == "Weapon Attack" || main == "Magic Attack" { 2 } else { 1 };
    let mut stats: Vec<(&'static str, i64, i64)> = piece.stats.iter().map(|(name, total)| (*name, *total, 0)).collect();
    if added > 0 {
        match stats.iter_mut().find(|(name, ..)| *name == main) {
            Some(one) => (one.1, one.2) = (one.1 + added, added),
            None => stats.push((main, added, added)),
        }
    }
    (stats, slots - used)
}

fn slot(pools: &[Pool; 3], chance: &mut Chance) -> Slot {
    let which = chance.part();
    let pool = if which < 0.45 {
        &pools[0]
    } else if which < 0.75 {
        &pools[1]
    } else {
        &pools[2]
    };
    let thing = pool.one(chance);
    let is = thing.piece.map(|piece| scrolled(piece, chance));
    let added: i64 = is.as_ref().map_or(0, |(stats, _)| stats.iter().map(|(_, _, added)| added).sum());
    let each = thing.base * (1.0 + 0.25 * added as f64) * (0.7 + 0.6 * chance.part()) * if chance.happens(0.01) { 12.0 } else { 1.0 };
    let per_bundle = if thing.piece.is_some() || chance.happens(0.6) { 1 } else { [10, 50, 100, 200][chance.below(4) as usize] };
    let price = ((each * per_bundle as f64 / 100.0).round() * 100.0 - 1.0).max(1.0) as i64;
    Slot {
        name: thing.item.key,
        id: i64::from(thing.item.ids[0]),
        category: thing.item.category.name(),
        price,
        per_bundle,
        count: if thing.piece.is_some() { 1 } else { 1 + chance.below(30) as i64 },
        sold: false,
        piece: thing.piece,
        is,
        check: None,
    }
}

fn open(at: f64, sellers: &BTreeSet<u64>, pools: &[Pool; 3], number: &mut u64, chance: &mut Chance) -> Shop {
    let seller = loop {
        let one = chance.below(SELLERS);
        if !sellers.contains(&one) {
            break one;
        }
    };
    *number += 1;
    let many = 6 + chance.below(13) as usize;
    Shop {
        seller,
        title: format!("Made-up shop {number}"),
        map: format!("Made-up market {}", 1 + chance.below(22)),
        channel: 1 + chance.below(20) as i64,
        world: if seller % 10 == 9 { OTHER_WORLD } else { WORLD },
        closes: at + DAY * (0.5 + 3.5 * chance.part()),
        slots: (0..many).map(|_| slot(pools, chance)).collect(),
    }
}

pub fn seller_name(number: u64) -> String {
    format!("Seller{number:05}")
}

fn stats_json(stats: &[(&'static str, i64, i64)]) -> String {
    let all: Vec<String> = stats.iter().map(|(name, total, added)| format!("[\"{name}\", {total}, {added}]")).collect();
    format!("[{}]", all.join(", "))
}

fn places_json(slots: &[Slot]) -> String {
    let all: Vec<String> = slots
        .iter()
        .zip(1..)
        .map(|(one, n)| format!("[{n}, \"{}\", {}, {}, {}, {}, 0]", one.name.replace('"', "\\\""), one.price, one.per_bundle, one.count, u8::from(one.sold)))
        .collect();
    format!("[{}]", all.join(", "))
}

/// Writes the visits into a database that the Market Analyzer has just made, with all its tables and indexes.
pub fn fill(db: &Connection, seed: u64, a_day: usize) -> rusqlite::Result<Made> {
    let chance = &mut Chance(seed);
    let mut kinds: [Vec<Thing>; 3] = Default::default();
    for item in items::table().iter().filter(|item| !item.cash && !item.key.contains('"')) {
        let pieces: Vec<&'static Equipment> = equipment::of(item.key, None, None).collect();
        let base = 1000.0 * (10.0_f64).powf(3.2 * chance.part());
        match item.category {
            Category::Equip if needs_hover(item.key) && pieces.len() == 1 && pieces[0].slots.is_some() && !type_name(pieces[0].kind()).is_empty() => {
                kinds[0].push(Thing { item, piece: Some(pieces[0]), base: base * 5.0 })
            }
            Category::Use if item.npc_price.is_some() => kinds[1].push(Thing { item, piece: None, base }),
            Category::Etc if item.npc_price.is_some() => kinds[2].push(Thing { item, piece: None, base: base / 20.0 }),
            _ => {}
        }
    }
    let [equip, uses, etc] = kinds;
    let pools = [Pool::new(equip, 500, chance), Pool::new(uses, 300, chance), Pool::new(etc, 400, chance)];

    let (mut shops, mut number): (Vec<Shop>, u64) = (Vec::new(), 0);
    let mut made = Made { visits: 0, listings: 0, checks: 0, cases: Json::Null };
    let mut cases: Vec<Json> = Vec::new();
    db.execute_batch("begin")?;
    for day in 0..DAYS {
        let start = NOW - (DAYS - day) as f64 * DAY;
        let mut moments: Vec<f64> = (0..a_day).map(|_| start + 0.3 * DAY + 0.5 * DAY * chance.part()).collect();
        moments.sort_by(f64::total_cmp);
        for at in moments {
            shops.retain(|shop| shop.closes > at);
            while shops.len() < SHOPS_AT_ONCE {
                let sellers = shops.iter().map(|shop| shop.seller).collect();
                let shop = open(at, &sellers, &pools, &mut number, chance);
                shops.push(shop);
            }
            let which = chance.below(shops.len() as u64) as usize;
            let shop = &mut shops[which];
            let mut noticed = Vec::new();
            shop.slots.retain(|one| !(one.sold && chance.happens(0.25)));
            for one in shop.slots.iter_mut().filter(|one| !one.sold) {
                if chance.happens(0.12) {
                    if one.count > 1 && chance.happens(0.7) {
                        let gone = 1 + chance.below(one.count as u64 - 1) as i64;
                        one.count -= gone;
                        noticed.push((one.name, one.id, one.category, one.price as f64 / one.per_bundle as f64, gone * one.per_bundle));
                    } else {
                        one.sold = true;
                        noticed.push((one.name, one.id, one.category, one.price as f64 / one.per_bundle as f64, one.count * one.per_bundle));
                    }
                }
                if one.check.is_none()
                    && chance.happens(0.5)
                    && let Some((stats, left)) = &one.is
                {
                    one.check = Some(Check { stats: stats.clone(), left: *left, read: at + 1.0 });
                }
            }
            if shop.slots.is_empty() {
                let more = slot(&pools, chance);
                shop.slots.push(more);
            }
            let seen = at + 5.0 + 40.0 * chance.part();
            let world = (!chance.happens(0.05)).then_some(shop.world);
            let pages = shop.slots.len().div_ceil(PAGE) as i64;
            db.prepare_cached("insert into visits (seller, server, channel, map, title, started, seen, finished, own, pages) values (?, ?, ?, ?, ?, ?, ?, 1, 0, ?)")?
                .execute(params![seller_name(shop.seller), world, shop.channel, shop.map, shop.title, at, seen, pages])?;
            let visit = db.last_insert_rowid();
            made.visits += 1;
            db.prepare_cached("insert into places values (?, ?, ?)")?.execute(params![visit, pages, places_json(&shop.slots)])?;
            let mut alike: Vec<(&Slot, i64)> = Vec::new();
            for one in &shop.slots {
                let same = |other: &&mut (&Slot, i64)| {
                    (other.0.name, other.0.price, other.0.per_bundle, other.0.count, other.0.sold) == (one.name, one.price, one.per_bundle, one.count, one.sold)
                };
                match alike.iter_mut().find(same) {
                    Some(there) => there.1 += 1,
                    None => alike.push((one, 1)),
                }
            }
            for (one, rows) in alike {
                made.listings += 1;
                db.prepare_cached("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, null)")?.execute(params![
                    visit,
                    one.name,
                    one.id,
                    one.category,
                    one.price,
                    one.per_bundle,
                    one.count,
                    one.sold,
                    rows
                ])?;
            }
            for (name, id, category, each, items) in noticed {
                db.prepare_cached("insert into sales values (?, ?, ?, ?, ?, ?, ?)")?.execute(params![visit, name, id, category, each, items, at])?;
            }
            for (one, n) in shop.slots.iter().zip(1_i64..) {
                if let (Some(check), Some(piece)) = (&one.check, one.piece) {
                    made.checks += 1;
                    db.prepare_cached("insert into checks (visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, null, ?, ?)")?
                        .execute(params![visit, one.name, one.id, one.price, one.per_bundle, stats_json(&check.stats), check.left, piece.slots.unwrap_or(0) - check.left, piece.gender, type_name(piece.kind()), check.read, one.sold, n])?;
                }
                db.prepare_cached("insert into slots values (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)")?.execute(params![
                    visit,
                    n,
                    one.name,
                    one.id,
                    one.price,
                    one.per_bundle,
                    one.count,
                    one.sold,
                    seen,
                    one.check.as_ref().map(|check| check.read)
                ])?;
            }
            if NOW - at < 8.0 * DAY && shop.world == WORLD {
                for page in shop.slots.chunks_exact(PAGE) {
                    cases.push(case(shop, page));
                }
            }
            if chance.happens(0.03) {
                let look = made.visits as i64;
                db.prepare_cached("insert into unnamed (id, server, channel, map, title, started, seen) values (?, ?, ?, ?, ?, ?, ?)")?.execute(params![
                    look,
                    world,
                    shop.channel,
                    shop.map,
                    shop.title,
                    at + 60.0,
                    at + 70.0
                ])?;
                for one in shop.slots.iter().take(PAGE) {
                    db.prepare_cached("insert into unnamed_rows (unnamed, name, item_id, category, price, per_bundle, count, sold, rows) values (?, ?, ?, ?, ?, ?, ?, ?, 1)")?
                        .execute(params![look, one.name, one.id, one.category, one.price, one.per_bundle, one.count, one.sold])?;
                }
            }
        }
        if day % 2 == 0 {
            // The player's own shop
            let at = start + 0.9 * DAY;
            db.prepare_cached("insert into visits (seller, server, channel, map, title, started, seen, finished, own, pages) values ('MadeUpOwner', ?, 1, 'Made-up market 1', 'My made-up shop', ?, ?, 1, 1, 1)")?.execute(params![WORLD, at, at + 100.0])?;
            let visit = db.last_insert_rowid();
            db.prepare_cached("insert into counted values (?, ?, '[]')")?.execute(params![visit, at])?;
            for _ in 0..PAGE {
                let one = slot(&pools, chance);
                db.prepare_cached("insert into listings values (?, ?, ?, ?, ?, ?, ?, 0, 1, null)")?.execute(params![
                    visit,
                    one.name,
                    one.id,
                    one.category,
                    one.price,
                    one.per_bundle,
                    one.count
                ])?;
            }
        }
    }
    db.execute_batch("commit")?;
    // Of the last days, each page once more or less: every n-th, so that they come from many shops
    let apart = (cases.len() / CASES).max(1);
    made.cases = Json::List(cases.into_iter().step_by(apart).take(CASES).collect());
    Ok(made)
}

/// One page of a shop, as the reader gives its rows, with what is known of its pieces.
fn case(shop: &Shop, page: &[Slot]) -> Json {
    let row = |one: &Slot| {
        let check = one.check.as_ref().zip(one.piece).map(|(check, piece)| {
            let stats: Vec<Json> = check.stats.iter().map(|(name, total, added)| Json::List(vec![(*name).into(), (*total).into(), (*added).into()])).collect();
            Json::from(
                Object::new()
                    .with("stats", Json::List(stats))
                    .with("slots", check.left)
                    .with("gender", piece.gender.map_or(Json::Null, Json::from))
                    .with("type", type_name(piece.kind()))
                    .with("read", check.read),
            )
        });
        Json::from(
            Object::new()
                .with("name", one.name)
                .with("id", one.id)
                .with("category", one.category)
                .with("price", one.price)
                .with("per_bundle", one.per_bundle)
                .with("count", one.count)
                .with("sold", one.sold)
                .with("check", check.unwrap_or(Json::Null)),
        )
    };
    Object::new().with("seller", seller_name(shop.seller)).with("title", shop.title.as_str()).with("world", shop.world).with("rows", page.iter().map(row).collect::<Json>()).into()
}

/// The names that were most often listed in the last 30 days, those that need a hover and the others.
pub fn frequent(db: &Connection, many: usize) -> rusqlite::Result<BTreeMap<&'static str, Vec<(String, i64, i64)>>> {
    let mut ask = db.prepare("select l.name, sum(v.seen >= ?1), count(*) from listings l join visits v on v.id = l.visit group by l.name order by 2 desc, 1")?;
    let all: Vec<(String, i64, i64)> = ask.query_map([NOW - 30.0 * DAY], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)))?.collect::<Result<_, _>>()?;
    let (equip, others): (Vec<_>, Vec<_>) = all.into_iter().partition(|(name, ..)| needs_hover(name));
    Ok([("equipment", equip), ("others", others)].map(|(kind, list)| (kind, list.into_iter().take(many).collect())).into())
}
