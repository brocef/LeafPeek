//! Asks an old store and a new one the same, and says where the answers differ. The new one has the tables of the plugin in TypeScript (`plugins/market_analyzer/store/tables.ts`), made of the
//! old one, with its old visits summed up. Its rows go back into tables of today's form (`old-names.sql`), so the same code asks both: what it shows is that the records still say the same.
//! Whether the new plugin asks them rightly is another question.

use std::collections::BTreeMap;
use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use rusqlite::Connection;
use types::{Json, Object};

use super::Wrong;
use super::year::WORLDS;
use crate::checks::needs_hover;
use crate::db::Trouble;
use crate::prices::{self, MarketValue};
use crate::shops::LeftOut;
use crate::store::{Outside, Store};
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
const NEWEST: i64 = 20_000;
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

/// A store in memory, of today's form, with the rows of the new one in this file. It has the indexes that Rust's questions need, which views over the new tables would not have: with those a day took fifteen times as long.
fn new_store(path: &Path, now: f64) -> Result<Store, Wrong> {
    let store = Store::in_memory(outside(now)).map_err(|error| format!("a store in memory: {error:?}"))?;
    store.connection(|db| {
        db.execute_batch(ALONE).map_err(refused)?;
        db.execute("attach ? as new", [path.display().to_string()]).map_err(refused)?;
        db.execute_batch(include_str!("old-names.sql")).map_err(refused)
    })?;
    Ok(store)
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
        says(out, format!("3b page: a piece in full, 30 days|{key}"), without_worlds(format!("{:?} {:?} {:?}", piece.pieces, piece.listings, piece.history)));
    }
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
fn all(store: &Store, now: f64, whole: f64, names: &[String]) -> Result<Found, Trouble> {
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
        says(&mut out, format!("9 the newest listings|{at:05}"), format!("{one:?}"));
    }
    for one in store.items(now - prices::WEEK)? {
        says(&mut out, format!("6 page: the list of items|{}", one.name), format!("{one:?}"));
    }
    Ok(out)
}

/// The same, and what is stored of the own shops.
fn everything(store: &Store, now: f64, whole: f64, names: &[String]) -> Result<Found, Wrong> {
    let mut out = all(store, now, whole, names).map_err(troubled)?;
    of_own_shops(store, whole, &mut out)?;
    Ok(out)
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
    shown: Vec<String>,
}

fn compared(old: &Found, new: &Found) -> BTreeMap<String, Kind> {
    let mut told: BTreeMap<String, Kind> = BTreeMap::new();
    for key in old.keys().chain(new.keys().filter(|key| !old.contains_key(*key))) {
        let kind = told.entry(key.split('|').next().unwrap_or_default().to_owned()).or_default();
        let (one, other) = (old.get(key), new.get(key));
        kind.compared += i64::from(one.is_some());
        if one == other {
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
    let (old, new) = std::thread::scope(|scope| {
        let old = scope.spawn(move || everything(&old_store(old, now)?, now, whole, names));
        let new = scope.spawn(move || everything(&new_store(new, now)?, now, whole, names));
        let found = |one: std::thread::ScopedJoinHandle<'_, Result<Found, Wrong>>| one.join().unwrap_or_else(|_| Err("a question to a store ended the program".to_owned()));
        (found(old), found(new))
    });
    let kind = |one: Kind| -> Json {
        let shown: Json = one.shown.into_iter().map(Json::from).collect();
        Object::new()
            .with("compared", one.compared)
            .with("price", one.price)
            .with("words", one.words)
            .with("gone", one.gone)
            .with("new", one.new)
            .with("most", one.most)
            .with("shown", shown)
            .into()
    };
    Ok(compared(&old?, &new?).into_iter().fold(Object::new(), |all, (name, one)| all.with(name.as_str(), kind(one))).into())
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
        let found = compared(&old, &new);
        let numbers: Vec<_> = found.iter().map(|(name, one)| (name.as_str(), one.compared, one.price, one.words, one.gone, one.new, one.most.round(), one.shown.len())).collect();
        assert_eq!(numbers, [("a", 4, 1, 1, 1, 1, 10.0, 3), ("b", 2, 0, 1, 0, 0, 0.0, 1)]);
        assert!(compared(&old, &old).values().all(|one| one.shown.is_empty()));
    }
}
