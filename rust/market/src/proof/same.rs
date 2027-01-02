//! Asks an old store and a new one the same, and says where the answers differ. The new one has the tables of the plugin in TypeScript (`plugins/market_analyzer/store/tables.ts`), made of the
//! old one, with its old visits summed up. Its rows go back into tables of today's form (`old-names.sql`), so the same code asks both: what it shows is that the records still say the same.
//! Whether the new plugin asks them rightly is another question.
//!
//! Some answers have to be other ones: the spec of "The Market Analyzer is written with the plugin kit" names them, and section 1 numbers them. What the old store says itself decides which answers
//! these can be (`Excepted`), and they are counted apart.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use rusqlite::Connection;
use types::{Json, Object};

use super::Wrong;
use super::year::{Sum, WORLDS};
use crate::checks::needs_hover;
use crate::dates::{Dates, Visited, same_shop};
use crate::db::Trouble;
use crate::groups::group_of;
use crate::prices::{self, MarketValue};
use crate::shops::LeftOut;
use crate::store::{Outside, SoldPiece, Store};
use crate::visit::Visit;
use crate::worlds::counts_for;

/// What one question gave: a price, where it is one, and all that was said.
#[derive(Debug, Clone, PartialEq)]
struct Said {
    price: Option<f64>,
    words: String,
}

/// By the kind of question and what was asked, with a `|` between them.
type Found = BTreeMap<String, Said>;

/// So many of the newest listings are asked for.
const NEWEST: i64 = 60_000;
/// So many differences of a kind are shown.
const SHOWN: usize = 3;

fn refused(error: rusqlite::Error) -> Wrong {
    format!("a store that is compared: {error}")
}

fn troubled(trouble: Trouble) -> Wrong {
    format!("a store does not answer: {trouble}")
}

/// Nobody else has this store, and nobody needs it after a failure.
const ALONE: &str = "pragma synchronous = off; pragma journal_mode = off;";

/// The store in this file, taken into memory: nothing in the file changes, and every question is quicker.
fn old_store(path: &Path, now: f64) -> Result<Store, Wrong> {
    let mut db = Connection::open_in_memory().map_err(refused)?;
    let bytes = std::fs::read(path).map_err(|error| format!("{}: {error}", path.display()))?;
    db.deserialize_read_exact("main", bytes.as_slice(), bytes.len(), false).map_err(refused)?;
    Store::as_it_is(db, outside(now)).map_err(troubled)
}

/// The worlds in which each seller was seen.
const SEEN_IN: &str = "insert into visits (id, seller, server, started, seen, finished)
    select -w.seller * 100 - w.world, s.name, n.name, 0, 0, 0 from new.seller_world w join new.seller s on s.id = w.seller join new.world n on n.id = w.world";

/// A store in memory, of today's form, with the rows of the new one in this file. It has the indexes that Rust's questions need, which views over the new tables would not have: with those a day took fifteen times as long.
/// `outlives`: with what is kept of the visits that were summed up. Made-up visits stand for it, which no question for a shop's visits may meet. So without it, only the worlds of each seller are there, in visits that did not end well: no
/// shop is held against such a one.
fn new_store(path: &Path, now: f64, outlives: bool) -> Result<Store, Wrong> {
    let store = Store::in_memory(outside(now)).map_err(|error| format!("a store in memory: {error:?}"))?;
    store.connection(|db| {
        db.execute_batch(ALONE).map_err(refused)?;
        db.execute("attach ? as new", [path.display().to_string()]).map_err(refused)?;
        db.execute_batch(include_str!("old-names.sql")).map_err(refused)?;
        db.execute_batch(if outlives { include_str!("outlives.sql") } else { SEEN_IN }).map_err(refused)
    })?;
    Ok(store)
}

/// All rows that a question gives.
fn rows<T>(db: &Connection, query: &str, given: impl rusqlite::Params, read: impl FnMut(&rusqlite::Row<'_>) -> rusqlite::Result<T>) -> Result<Vec<T>, Wrong> {
    let mut asked = db.prepare(query).map_err(refused)?;
    asked.query_map(given, read).and_then(Iterator::collect).map_err(refused)
}

/// As `Store::servers`: what a shop's visits can have as their world.
fn servers(store: &Store, seller: &str, server: Option<&str>) -> Result<Vec<Option<String>>, Wrong> {
    let mut known = store.worlds_of(seller).map_err(troubled)?;
    known.extend(server.map(str::to_owned));
    let world = counts_for(server, &known).map(str::to_owned);
    let alone = world.is_some() && known.len() == 1;
    Ok(std::iter::once(world).chain(alone.then_some(None)).collect())
}

/// The numbers of the visits that the new store has whole.
fn kept_in(path: &Path) -> Result<BTreeSet<i64>, Wrong> {
    let db = Connection::open(path).map_err(refused)?;
    Ok(rows(&db, "select id from visit", [], |row| row.get(0))?.into_iter().collect())
}

/// What may differ, by the number of its exception in the spec.
#[derive(Debug, Default)]
struct Excepted {
    /// Shops whose last visit is summed up: it is as if they were seen for the first time.
    second: BTreeSet<String>,
    /// The groups of pieces that stood sold in a visit that is summed up, where no whole visit shows that until less than 30 days ago: item, world and group, as in the keys of the answers.
    third: BTreeSet<String>,
    /// The same of pieces that were first seen sold in a whole visit whose date Rust corrects by visits that are summed up, or would correct without them: the clock was wrong in between. Another piece of the item is not excused.
    clock: BTreeSet<String>,
    /// Shops of which whole visits count as another shop's, or no longer do, once those before are summed up. The cause is the same: a wrong clock makes a gap, and only visits on both sides of it show that it is none.
    parted: BTreeSet<String>,
}

impl Excepted {
    /// `new`: what the new store says. A shop whose last visit is summed up counts as new, so its visit before has to be "nothing". Where it is an older visit, which a day that waits has kept, that is counted apart: step 6 has to
    /// bring this number to 0.
    fn of(&self, key: &str, new: Option<&Said>) -> Option<&'static str> {
        let (kind, rest) = key.split_once('|')?;
        let is_of_sold = ["2 equipment by its stats, sold", "2b equipment, the few prices there are", "3b page: a piece in full, 30 days"].contains(&kind);
        match kind.split(' ').next()? {
            "12" if self.second.contains(rest) => Some(if new.is_some_and(|new| new.words == "None") { "2" } else { "older" }),
            "13" if self.parted.contains(rest) => Some("clock"),
            _ if is_of_sold && self.third.contains(rest) => Some("3"),
            _ if is_of_sold && self.clock.contains(rest) => Some("clock"),
            _ => None,
        }
    }
}

/// 30 days in seconds.
const MONTH: f64 = 30.0 * 86400.0;

/// A seller, an item, its price and bundle.
type Priced = (String, String, i64, i64);

/// The third exception, as the old store has it.
fn dated_too_late(store: &Store, now: f64) -> Result<BTreeSet<Priced>, Wrong> {
    let query = "with sold as (select v.id, v.started, v.seller, l.name, l.price, l.per_bundle from listings l join visits v on v.id = l.visit where l.sold = 1)
        select distinct gone.seller, gone.name, gone.price, gone.per_bundle
        from sold gone join (select seller, name, price, per_bundle, min(started) as first from sold where id in (select id from kept) group by 1, 2, 3, 4) whole
            on whole.seller = gone.seller and whole.name = gone.name and whole.price = gone.price and whole.per_bundle = gone.per_bundle
        where gone.id not in (select id from kept) and whole.first >= ?";
    Ok(store.connection(|db| rows(db, query, [now - MONTH], |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?))))?.into_iter().collect())
}

/// The groups, as the keys of the answers name them, of an item's sold pieces for which this holds.
fn groups_of(store: &Store, name: &str, holds: impl Fn(&SoldPiece) -> bool) -> Result<Vec<String>, Wrong> {
    let mut found = Vec::new();
    for world in [Some(WORLDS[0]), Some(WORLDS[1]), None] {
        for piece in store.sold(name, 0.0, world).map_err(troubled)?.iter().filter(|piece| holds(piece)) {
            let group = piece.check.as_ref().and_then(|check| group_of(name, check));
            found.push(format!("{name}|{}|{group:?}", world.unwrap_or("any world")));
        }
    }
    Ok(found)
}

/// The finished and unfinished visits of a seller that count for one of these worlds, the last one first.
fn visits_of(db: &Connection, seller: &str, servers: &[Option<String>]) -> Result<Vec<(Visited, bool)>, Wrong> {
    let mut found = Vec::new();
    for server in servers {
        let query = "select id, title, map, started, seen, finished from visits where seller = ? and server is ? and id > 0";
        found.extend(rows(db, query, rusqlite::params![seller, server], |row| {
            Ok((Visited { number: row.get(0)?, title: row.get(1)?, map: row.get(2)?, started: row.get(3)?, seen: row.get(4)? }, row.get(5)?))
        })?);
    }
    found.sort_by_key(|(visit, _)| std::cmp::Reverse(visit.number));
    Ok(found)
}

/// What the old store says of the answers that can be other ones.
fn excepted(path: &Path, shops: &[Shop], (now, oldest): (f64, f64), kept: &BTreeSet<i64>) -> Result<Excepted, Wrong> {
    let store = old_store(path, now)?;
    store.connection(|db| {
        db.execute_batch("create temp table kept (id integer primary key)").map_err(refused)?;
        let mut one = db.prepare("insert into kept values (?)").map_err(refused)?;
        kept.iter().try_for_each(|id| one.execute([id]).map(|_| ())).map_err(refused)
    })?;
    let (mut found, mut moved) = (Excepted::default(), BTreeSet::new());
    let late = dated_too_late(&store, now)?;
    for name in late.iter().map(|(_, name, ..)| name).collect::<BTreeSet<_>>() {
        found.third.extend(groups_of(&store, name, |piece| !kept.contains(&piece.visit) && late.contains(&(piece.seller.clone(), name.clone(), piece.price, piece.per_bundle)))?);
    }
    for [seller, server, title, map] in shops {
        let seller = seller.as_deref().unwrap_or_default();
        let servers = servers(&store, seller, server.as_deref())?;
        store.connection(|db| {
            let all = visits_of(db, seller, &servers)?;
            if all.iter().find(|(_, finished)| *finished).is_some_and(|(last, _)| !kept.contains(&last.number)) {
                found.second.insert(shop_key(seller, server.as_deref()));
            }
            // As `earlier` asks it, and compared as far back as visits are whole
            let same = |only_kept: bool| {
                let its: Vec<Visited> = all.iter().filter(|(visit, finished)| *finished && (!only_kept || kept.contains(&visit.number))).map(|(visit, _)| visit.clone()).collect();
                let many = same_shop(&its, title.as_deref(), map.as_deref(), now, &Dates::new(&its, now));
                its.iter().take(many).filter(|visit| visit.seen >= oldest).map(|visit| visit.number).collect::<Vec<_>>()
            };
            if same(true) != same(false) {
                found.parted.insert(shop_key(seller, server.as_deref()));
            }
            let all: Vec<Visited> = all.into_iter().map(|(visit, _)| visit).collect();
            let whole: Vec<Visited> = all.iter().filter(|visit| kept.contains(&visit.number)).cloned().collect();
            let (before, after) = (Dates::new(&all, now), Dates::new(&whole, now));
            for visit in &whole {
                if before.right(visit.number, visit.started) != after.right(visit.number, visit.started) {
                    let names = rows(db, "select name from listings where visit = ? and sold = 1", [visit.number], |row| row.get::<_, String>(0))?;
                    moved.extend(names.into_iter().filter(|name| needs_hover(name)).map(|name| (name, visit.number)));
                }
            }
            Ok(())
        })?;
    }
    for (name, visit) in moved {
        found.clock.extend(groups_of(&store, &name, |piece| piece.visit == visit)?);
    }
    Ok(found)
}

fn shop_key(seller: &str, server: Option<&str>) -> String {
    format!("{seller}|{server:?}")
}

fn outside(now: f64) -> Outside {
    Outside::new(Rc::new(move || now), Arc::new(files::Memory::new(|| 0.0)))
}

fn says(into: &mut Found, key: String, words: String) {
    into.insert(key, Said { price: None, words });
}

fn value(into: &mut Found, key: String, one: Option<&MarketValue>) {
    if let Some(one) = one {
        into.insert(key, Said { price: Some(one.price), words: format!("{} {:?}", one.how, one.seen) });
    }
}

/// The world that stands in a visit can be another, as long as it counts for the same: a summed up visit without a world keeps the one that was known then.
fn without_worlds(mut words: String) -> String {
    for world in [None, Some(WORLDS[0]), Some(WORLDS[1])] {
        words = words.replace(&format!("server: {world:?}"), "server");
    }
    words
}

/// An item that is no equipment.
fn of_item(store: &Store, name: &str, now: f64, world: Option<&str>, key: &str, out: &mut Found) -> Result<(), Trouble> {
    for days in [7, 14, 30] {
        let found = prices::values(store, name, now, &LeftOut::default(), days, world)?;
        value(out, format!("1 beside a row, {days} days, sold|{key}"), found.sold.as_ref());
        value(out, format!("1 beside a row, {days} days, listed|{key}"), found.listed.as_ref());
    }
    let full = prices::item(store, name, now, world)?;
    says(out, format!("3 page: an item in full, 7 days|{key}"), without_worlds(format!("{:?} {:?} {:?} {}", full.summary, full.listings, full.history, full.for_spots)));
    says(out, format!("7 page: number and category|{key}"), format!("{:?} {:?}", full.id, full.category));
    Ok(())
}

/// Equipment, whose prices go by its stats.
fn of_equipment(store: &Store, name: &str, now: f64, world: Option<&str>, key: &str, out: &mut Found) -> Result<(), Trouble> {
    for days in [7, 30] {
        let low = prices::low(store, name, now, &LeftOut::default(), days, world)?;
        value(out, format!("4 clean price for the cost to make, {days} days|{key}"), low.as_ref());
    }
    let found = prices::checked(store, name, now, world)?;
    for (group, _) in found.groups.iter() {
        let (piece, key) = (prices::piece(&found, group.as_ref(), now)?, format!("{key}|{group:?}"));
        value(out, format!("2 equipment by its stats, sold|{key}"), piece.values.sold.as_ref());
        value(out, format!("2 equipment by its stats, listed|{key}"), piece.values.listed.as_ref());
        if piece.few.sold.is_some() || piece.few.listed.is_some() {
            says(out, format!("2b equipment, the few prices there are|{key}"), format!("{:?}", piece.few));
        }
        if group.is_none() && piece.pieces.every().next().is_none() && piece.listings.is_empty() {
            continue; // stands there where nothing is known of the item
        }
        says(out, format!("3b page: a piece in full, 30 days|{key}"), without_worlds(format!("{:?} {:?} {:?}", piece.pieces, piece.listings, piece.history)));
    }
    Ok(())
}

/// A seller, the world, the title and the map of their last visit there.
type Shop = [Option<String>; 4];

/// All of the old store: both stores are asked for these.
fn shops_of(path: &Path) -> Result<Vec<Shop>, Wrong> {
    let db = Connection::open(path).map_err(refused)?;
    let last = "select seller, server, title, map from visits where id in (select max(id) from visits group by seller, server) order by seller, server";
    rows(&db, last, [], |row| Ok([row.get(0)?, row.get(1)?, row.get(2)?, row.get(3)?]))
}

/// What a shop's next visit would be held against: the last one before it with its places, all earlier ones of the same shop, and whether a seller had an item. Of each seller that the old store has, in each world in which a visit of
/// theirs was. And how many visits and rows there are. `gone`: the shops whose last visit is summed up.
fn of_shops(store: &Store, shops: &[Shop], (now, whole): (f64, f64), kept: &BTreeSet<i64>, gone: &BTreeSet<String>, is_new: bool, out: &mut Found) -> Result<(), Wrong> {
    for [seller, server, title, map] in shops.iter().cloned() {
        let seller = seller.unwrap_or_default();
        let servers = servers(store, &seller, server.as_deref())?;
        let shop = shop_key(&seller, server.as_deref());
        let visit = Visit { title: title.unwrap_or_default(), map, server, ..Visit::new(&seller, now) };
        says(out, format!("12 the visit before|{shop}"), format!("{:?}", store.previous(&visit).map_err(troubled)?));
        if gone.contains(&shop) {
            continue;
        }
        let its = store.connection(|db| visits_of(db, &seller, &servers))?;
        let finished: Vec<&Visited> = its.iter().filter(|(_, finished)| *finished).map(|(visit, _)| visit).collect();
        if let Some(last) = finished.first() {
            // The seventh exception: no visit from before this moment is asked for
            let earlier = store.earlier(&visit).map_err(troubled)?;
            let asked: Vec<_> = earlier.iter().zip(&finished).filter(|(_, visit)| visit.seen >= whole).map(|(one, _)| one).collect();
            says(out, format!("13 the visits before, for a second hover|{shop}"), format!("{asked:?}"));
            let has = "select distinct name from listings where visit = ? order by name limit 3";
            for name in store.connection(|db| rows(db, has, [last.number], |row| row.get::<_, String>(0)))? {
                says(out, format!("14 whether a seller had an item|{shop}|{name}"), store.had(&seller, &name).map_err(troubled)?.to_string());
            }
        }
    }
    let (mut visits, mut rows_) = store.counts().map_err(troubled)?;
    if is_new {
        let summed = |what: &str| store.connection(|db| rows(db, "select many from new.total where what = ?", [what], |row| row.get::<_, i64>(0)));
        let made = store.connection(|db| rows(db, "select count(*) from visits where id < 0", [], |row| row.get::<_, i64>(0)))?.iter().sum::<i64>();
        (visits, rows_) = (visits - made + summed("visits")?.iter().sum::<i64>(), rows_ + summed("rows")?.iter().sum::<i64>());
    }
    says(out, "11 how many visits and rows|all".into(), format!("{visits} {rows_}"));
    // The first exception: "Newest listings" has the pages of whole visits alone
    let listed = if is_new {
        store.listing_count().map_err(troubled)?
    } else {
        store.connection(|db| {
            let mut asked = db.prepare("select count(*) from listings where rows > 0 and visit = ?").map_err(refused)?;
            kept.iter().map(|visit| asked.query_row([visit], |row| row.get::<_, i64>(0))).sum::<Result<i64, _>>().map_err(refused)
        })?
    };
    says(out, "11 how many visits and rows|listings".into(), listed.to_string());
    Ok(())
}

/// What is stored of the player's own shops beside their visits: what each one has sold since it opened, as far back as visits are whole (an opening before that is forgotten, the spec's sixth
/// exception), and which are being stocked. No answer shows it, but without it the next visit would count sales twice, or none.
fn of_own_shops(store: &Store, whole: f64, out: &mut Found) -> Result<(), Wrong> {
    let openings =
        "select c.visit, quote(v.seller) || ' ' || quote(v.server), c.opened, c.sold from counted c left join visits v on v.id = c.visit where c.opened >= ? order by c.visit";
    let stocked = "select quote(seller) || ' ' || quote(server) from stocked order by 1";
    store.connection(|db| {
        let mut asked = db.prepare(openings).map_err(refused)?;
        let mut rows = asked.query([whole]).map_err(refused)?;
        while let Some(row) = rows.next().map_err(refused)? {
            let visit: i64 = row.get(0).map_err(refused)?;
            let (shop, opened, sold): (Option<String>, f64, String) = (row.get(1).map_err(refused)?, row.get(2).map_err(refused)?, row.get(3).map_err(refused)?);
            says(out, format!("10 own shops: sold since the opening|{visit}"), format!("{shop:?} {opened:?} {sold}"));
        }
        let mut asked = db.prepare(stocked).map_err(refused)?;
        let mut rows = asked.query([]).map_err(refused)?;
        let mut at = 0;
        while let Some(row) = rows.next().map_err(refused)? {
            says(out, format!("10b own shops: being stocked|{at}"), row.get(0).map_err(refused)?);
            at += 1;
        }
        Ok(())
    })
}

/// Everything that a player is told of these items at this moment. `whole`: from when on visits are not summed up. "Newest listings" goes back no further, which the spec wants so (its first exception).
fn all(store: &Store, now: f64, whole: f64, names: &[String], is_new: bool) -> Result<Found, Trouble> {
    let mut out = Found::new();
    for world in [Some(WORLDS[0]), Some(WORLDS[1]), None] {
        for name in names {
            let key = format!("{name}|{}", world.unwrap_or("any world"));
            if needs_hover(name) {
                of_equipment(store, name, now, world, &key, &mut out)?
            } else {
                of_item(store, name, now, world, &key, &mut out)?
            }
            says(&mut out, format!("5 your last price|{key}"), format!("{:?}", prices::own_last(store, name, world)?));
            says(&mut out, format!("5b whether your shop had it|{key}"), format!("{:?}", store.own_had(name, world)?));
        }
    }
    says(&mut out, "8 worlds|every".into(), format!("{:?}", store.worlds()?));
    says(&mut out, "8 worlds|newest".into(), format!("{:?}", store.newest_world()?));
    says(&mut out, "8 worlds|last seen".into(), format!("{:?}", store.last_seen()?));
    for (at, mut one) in store.newest_listings(NEWEST, 0)?.into_iter().take_while(|one| one.time >= whole).enumerate() {
        let known = store.worlds_of(one.seller.as_deref().unwrap_or_default())?;
        one.server = counts_for(one.server.as_deref(), &known).map(str::to_owned);
        // Rust works the old price of throwing stars out of the visit before, which can be gone. The new store keeps what it was
        if let (true, Some(row)) = (is_new, one.id.whole().filter(|id| (2_070_000..=2_079_999).contains(id)).and(one.price.whole())) {
            let query = "select was from listings where visit = ? and name = ? and price = ? and per_bundle is ? and sold = ? limit 1";
            one.was = store
                .connection(|db| rows(db, query, rusqlite::params![one.visit, one.name, row, one.per_bundle.whole(), one.sold], |row| row.get(0)))
                .map_err(|_| Trouble::Broken("a star's old price"))?
                .into_iter()
                .next()
                .flatten();
        }
        says(&mut out, format!("9 the newest listings|{at:05}"), format!("{one:?}"));
    }
    for one in store.items(now - prices::WEEK)? {
        says(&mut out, format!("6 page: the list of items|{}", one.name), format!("{one:?}"));
    }
    Ok(out)
}

/// All answers of the old store.
fn of_old(path: &Path, moments: (f64, f64), kept: &BTreeSet<i64>, shops: &[Shop], gone: &BTreeSet<String>, names: &[String]) -> Result<Found, Wrong> {
    let ((now, whole), store) = (moments, old_store(path, moments.0)?);
    let mut out = all(&store, now, whole, names, false).map_err(troubled)?;
    of_own_shops(&store, whole, &mut out)?;
    of_shops(&store, shops, moments, kept, gone, false, &mut out)?;
    Ok(out)
}

/// The same of the new one.
fn of_new(path: &Path, moments: (f64, f64), kept: &BTreeSet<i64>, shops: &[Shop], gone: &BTreeSet<String>, names: &[String]) -> Result<Found, Wrong> {
    let (now, whole) = moments;
    let mut out = all(&new_store(path, now, true)?, now, whole, names, true).map_err(troubled)?;
    let store = new_store(path, now, false)?;
    of_own_shops(&store, whole, &mut out)?;
    of_shops(&store, shops, moments, kept, gone, true, &mut out)?;
    Ok(out)
}

/// Answers that may differ: how many, and a checksum over their keys and what both stores say, in the order of the keys. An answer that may be another one may not be any other, so the tests hold both numbers.
#[derive(Debug, PartialEq)]
struct Excused {
    many: i64,
    sum: Sum,
}

/// How the answers of one kind compare.
#[derive(Debug, Default, PartialEq)]
struct Kind {
    /// How many the old store gives.
    compared: i64,
    /// Another price; the same price with other words, or other words alone; none any more; one that was not there.
    price: i64,
    words: i64,
    gone: i64,
    new: i64,
    /// By how many parts in a hundred a price is another one at most.
    most: f64,
    /// Those that differ as an exception of the spec says, by its number. They are in none of the numbers above but the first.
    excepted: BTreeMap<&'static str, Excused>,
    shown: Vec<String>,
}

fn compared(old: &Found, new: &Found, excepted: &Excepted) -> BTreeMap<String, Kind> {
    let mut told: BTreeMap<String, Kind> = BTreeMap::new();
    for key in old.keys().chain(new.keys().filter(|key| !old.contains_key(*key))) {
        let kind = told.entry(key.split('|').next().unwrap_or_default().to_owned()).or_default();
        let (one, other) = (old.get(key), new.get(key));
        kind.compared += i64::from(one.is_some());
        if one == other {
            continue;
        }
        if let Some(exception) = excepted.of(key, other) {
            let its = kind.excepted.entry(exception).or_insert_with(|| Excused { many: 0, sum: Sum::default() });
            its.many += 1;
            its.sum.take(format!("{key}: {one:?}, {other:?}\n").as_bytes());
            continue;
        }
        match (one, other) {
            (Some(_), None) => kind.gone += 1,
            (None, _) => kind.new += 1,
            (Some(Said { price: Some(one), .. }), Some(Said { price: Some(other), .. })) if one != other => {
                kind.price += 1;
                kind.most = kind.most.max((other / one - 1.0).abs() * 100.0);
            }
            _ => kind.words += 1,
        }
        if kind.shown.len() < SHOWN {
            let words = |said: Option<&Said>| said.map_or("nothing".to_owned(), |said| format!("{:?} {}", said.price, said.words).chars().take(600).collect());
            kind.shown.push(format!("{key}: {} before, {} now", words(one), words(other)));
        }
    }
    told
}

/// Compares what both stores say at this moment of these items: for each kind of question how many answers there are and how many differ.
pub fn same(old: &Path, new: &Path, now: f64, whole: f64, names: &[String]) -> Result<Json, Wrong> {
    let (kept, shops) = (&kept_in(new)?, &shops_of(old)?);
    let excepted = excepted(old, shops, (now, whole), kept)?;
    let (moments, gone) = ((now, whole), &excepted.second);
    let (old, new) = std::thread::scope(|scope| {
        let (old, new) = (scope.spawn(move || of_old(old, moments, kept, shops, gone, names)), scope.spawn(move || of_new(new, moments, kept, shops, gone, names)));
        let ended = |_| "a question to a store ended the program".to_owned();
        Ok::<_, Wrong>((old.join().map_err(ended)??, new.join().map_err(ended)??))
    })?;
    let kind = |one: Kind| -> Json {
        let shown: Json = one.shown.into_iter().map(Json::from).collect();
        let excepted =
            one.excepted.into_iter().fold(Object::new(), |all, (number, its)| all.with(number, Json::from(vec![Json::from(its.many), format!("{:016x}", its.sum.0).into()])));
        Object::new()
            .with("compared", one.compared)
            .with("price", one.price)
            .with("words", one.words)
            .with("gone", one.gone)
            .with("new", one.new)
            .with("most", one.most)
            .with("excepted", excepted)
            .with("shown", shown)
            .into()
    };
    Ok(compared(&old, &new, &excepted).into_iter().fold(Object::new(), |all, (name, one)| all.with(name.as_str(), kind(one))).into())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn said(all: &[(&str, Option<f64>, &str)]) -> Found {
        all.iter().map(|(key, price, words)| ((*key).to_owned(), Said { price: *price, words: (*words).to_owned() })).collect()
    }

    #[test]
    fn each_difference_is_counted_by_what_it_is() {
        let old = said(&[("a|1", Some(100.0), ""), ("a|2", Some(100.0), ""), ("a|3", Some(5.0), "x"), ("a|4", Some(5.0), ""), ("b|1", None, "x"), ("b|2", None, "x")]);
        let new = said(&[("a|1", Some(100.0), ""), ("a|2", Some(90.0), ""), ("a|3", Some(5.0), "y"), ("a|5", Some(5.0), ""), ("b|1", None, "x"), ("b|2", None, "y")]);
        let found = compared(&old, &new, &Excepted::default());
        let numbers: Vec<_> = found.iter().map(|(name, one)| (name.as_str(), one.compared, one.price, one.words, one.gone, one.new, one.most.round(), one.shown.len())).collect();
        assert_eq!(numbers, [("a", 4, 1, 1, 1, 1, 10.0, 3), ("b", 2, 0, 1, 0, 0, 0.0, 1)]);
        assert!(compared(&old, &old, &Excepted::default()).values().all(|one| one.shown.is_empty()));
    }

    #[test]
    fn only_the_group_whose_sale_has_another_date_is_excused() {
        let excepted = Excepted { clock: BTreeSet::from(["Shoes|any world|Some(5 left)".to_owned()]), ..Excepted::default() };
        let (sold, listed) = ("2 equipment by its stats, sold", "2 equipment by its stats, listed");
        let keys = ["Shoes|any world|Some(5 left)", "Shoes|any world|Some(4 left)", "Shoes|World A|Some(5 left)", "Gloves|any world|Some(5 left)"];
        let all = |price| keys.iter().flat_map(|key| [sold, listed].map(|kind| (format!("{kind}|{key}"), Said { price: Some(price), words: String::new() }))).collect::<Found>();
        let found = compared(&all(100.0), &all(90.0), &excepted);
        let numbers: Vec<_> = found.iter().map(|(name, one)| (name.as_str(), one.price, one.excepted.get("clock").map(|its| its.many))).collect();
        assert_eq!(numbers, [(listed, 4, None), (sold, 3, Some(1))]);
    }
}
