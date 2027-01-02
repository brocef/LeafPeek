//! The listings and sales that prices are made from, and what the web page lists. Follows the queries at the end of `Store`.

use std::collections::{BTreeMap, HashMap};
use std::hash::Hash;
use std::rc::Rc;

use rusqlite::ToSql;

use super::earlier::{check, visited};
use super::{Answer, Store, Trouble, one_of};
use crate::checks::Check;
use crate::dates::{Dates, Visited, same_shop};
use crate::db::Line;
use crate::field::{Exact, Field, divided};
use crate::names::{Name, Names};
use crate::ordered::Ordered;
use crate::shops::ShopId;
use crate::slot_sales::can_be_rows;
use crate::sold::{Piece, Priced, Seen, Stands, sales};
use crate::spot_price::SpotPrices;
use crate::stacks::whole_stack;
use crate::worlds::counts_for;

/// Every recorded name.
#[derive(Debug, Clone, PartialEq)]
pub struct Item {
    pub name: String,
    /// The item's ID; nothing when it is not known, or the records give more than one.
    pub id: Field,
    /// "" when not known.
    pub category: Field,
    /// When it was last seen.
    pub seen: f64,
    /// How many rows listed it lately.
    pub listings: i64,
}

/// A row of a shop as a visit recorded it, with its visit. What a damaged record can hold in place of a number is passed on as it is.
#[derive(Debug, Clone, PartialEq)]
pub struct Listing {
    pub name: String,
    pub id: Field,
    pub category: Option<String>,
    pub price: Field,
    pub per_bundle: Field,
    pub count: Field,
    pub sold: bool,
    /// How many such rows one picture showed.
    pub rows: i64,
    /// What the same shop asked for one before, where that was another price.
    pub was: Option<f64>,
    /// The visit's number; below 0 that of a look (`Store::unnamed_of`), so that neither is taken for the other.
    pub visit: i64,
    /// None where the seller's name did not read.
    pub seller: Option<String>,
    pub title: Option<String>,
    pub server: Option<String>,
    pub channel: Field,
    pub map: Option<String>,
    /// When the shop was last seen in that visit.
    pub time: f64,
    /// Whether it is the player's own shop; None: not known.
    pub own: Option<bool>,
    /// The price for one.
    pub each: f64,
}

impl Listing {
    /// The shop that it is of.
    pub fn shop(&self) -> ShopId<&str> {
        match &self.seller {
            Some(seller) => ShopId::Seller(seller),
            None => ShopId::Title(self.title.as_deref().unwrap_or_default()),
        }
    }
}

/// A check, and its slot's number, None where that is not certain.
pub type Slotted = (Check, Option<i64>);

/// A listing with what was read of its pieces under the mouse.
#[derive(Debug, Clone, PartialEq)]
pub struct CheckedListing {
    pub listing: Listing,
    pub checks: Vec<Slotted>,
    /// How many such rows the visit saw, on all pages, where `rows` is the most that one picture showed. Of rows for sale it leaves out those that sold during
    /// the visit: 0 when none is left.
    pub alike: i64,
}

/// A piece that was seen sold, or several alike ones without a check that were seen sold together.
#[derive(Debug, Clone, PartialEq)]
pub struct SoldPiece {
    pub visit: i64,
    /// When the visit began that first saw it sold (`Dates::right`).
    pub time: f64,
    pub seller: String,
    /// The world that the visit counts for.
    pub server: Option<String>,
    pub title: Option<String>,
    pub channel: Field,
    pub map: Option<String>,
    pub own: Option<bool>,
    pub price: i64,
    pub per_bundle: i64,
    pub each: f64,
    pub rows: i64,
    pub check: Option<Check>,
}

/// A sale that LeafPeek noticed between two visits.
#[derive(Debug, Clone, PartialEq)]
pub struct Noticed {
    pub each: f64,
    pub items: Field,
    pub time: f64,
    pub seller: String,
}

/// A row of the player's own shop.
#[derive(Debug, Clone, PartialEq)]
pub struct OwnRow {
    pub price: Field,
    pub per_bundle: Field,
    pub sold: bool,
    /// "" when not known.
    pub category: String,
    pub id: Field,
}

/// One visit in all that is known of a shop, with how much of its list was in sight.
#[derive(Debug, Clone)]
struct Sighting {
    visit: Visited,
    channel: Field,
    own: Option<bool>,
    /// The last slot in sight, how many were read, and whether each one's number is certain.
    last: i64,
    read: i64,
    certain: bool,
}

/// The visits of one shop, with what the dates of all its seller's visits say.
type OneShop = (Rc<Dates>, Vec<Sighting>);

/// What a listing's rows are alike in: their visit, price and bundle, and whether they are sold.
type Alike = (i64, Field, Field, bool);
/// And how many there are of each.
type Times = Vec<(Alike, i64)>;

/// How many places of a shop's list, on all its pages, showed an item's rows, by the visit.
#[derive(Debug, Default)]
pub struct InPlaces(HashMap<i64, Times>);

impl InPlaces {
    fn of(&self, key: &Alike) -> i64 {
        self.0.get(&key.0).and_then(|its| its.iter().find(|(one, _)| one == key)).map_or(0, |(_, times)| *times)
    }

    /// How many rows the visits of these listings saw, for each of `by`. A picture shows one page, so where the places tell of more rows than any one picture
    /// showed, they count. Not in the player's own shop: its visit is cut into parts, and a part can have a row at two places after another was taken out.
    pub fn rows<'a, T: Eq + Hash + Clone>(&self, listings: impl Iterator<Item = &'a Listing>, by: impl Fn(&Listing) -> T) -> Ordered<(T, i64), i64> {
        let mut listed: Ordered<(T, i64), (bool, Times)> = Ordered::default();
        for row in listings {
            let (own, its) = listed.or_default((by(row), row.visit));
            *own = row.own == Some(true);
            if let Some(times) = entry(its, &alike(row)) {
                *times += row.rows;
            }
        }
        let rows = |own: bool, (one, times): &(Alike, i64)| if own { *times } else { self.of(one).max(*times) };
        listed.iter().map(|(key, (own, its))| (key.clone(), its.iter().map(|one| rows(*own, one)).sum())).collect()
    }
}

fn alike(row: &Listing) -> Alike {
    (row.visit, row.price.clone(), row.per_bundle.clone(), row.sold)
}

/// The price for one of a listing. Python raises for a text or a bundle of 0.
pub(crate) fn each(id: &Field, price: &Field, per_bundle: &Field) -> Answer<f64> {
    let bundle = if whole_stack(id.whole()) { &Field::Int(1) } else { per_bundle };
    if let (Some(price), Some(bundle)) = (price.whole(), bundle.whole()) {
        return divided(price, bundle).ok_or(Trouble::Broken("a listing is in bundles of 0"));
    }
    match (price.number(), bundle.number()) {
        (Some(price), Some(bundle)) if bundle != 0.0 => Ok(price / bundle),
        _ => Err(Trouble::Broken("a listing has no price for one")),
    }
}

/// The columns of `Store::listing_query`, or of `Store::unnamed_of`, where no seller is.
pub(super) fn listing(line: &Line) -> Answer<Listing> {
    let (id, price, per_bundle) = (line.field(1)?, line.field(3)?, line.field(4)?);
    Ok(Listing {
        each: each(&id, &price, &per_bundle)?,
        name: line.name(0)?,
        id,
        category: line.text(2)?,
        price,
        per_bundle,
        count: line.field(5)?,
        sold: line.truth(6)?,
        rows: line.whole(7)?,
        was: line.number_or_none(8)?,
        visit: line.whole(9)?,
        seller: line.text(10)?,
        title: line.text(11)?,
        server: line.text(12)?,
        channel: line.field(13)?,
        map: line.text(14)?,
        time: line.number(15)?,
        own: truth_or_none(line, 16)?,
    })
}

fn truth_or_none(line: &Line, at: usize) -> Answer<Option<bool>> {
    Ok(if line.field(at)?.is_null() { None } else { Some(line.truth(at)?) })
}

/// The columns of a check, in the order in which `check` takes them.
const CHECK: &str = "c.name, c.item_id, c.price, c.per_bundle, c.stats, c.slots, c.improved, c.gender, c.type, c.read, c.sold";

/// The check that stands from this column on.
fn check_from(line: &Line, first: usize) -> Answer<Check> {
    check(line, std::array::from_fn(|at| first + at))
}

/// The same check as one piece in all visits.
fn piece_from(line: &Line, first: usize) -> Answer<Piece> {
    let priced = (line.whole(first + 2)?, line.whole(first + 3)?);
    Ok(Piece { priced, stats: line.name(first + 4)?, left: line.whole(first + 5)?, read: Exact(line.number(first + 9)?) })
}

/// The entry of a key, of which there are few.
fn entry<'a, T: Default>(of: &'a mut Vec<(Alike, T)>, key: &Alike) -> Option<&'a mut T> {
    if !of.iter().any(|(one, _)| one == key) {
        of.push((key.clone(), T::default()));
    }
    of.iter_mut().find(|(one, _)| one == key).map(|(_, its)| its)
}

/// Takes the entry of a key away.
fn take<T>(of: &mut Vec<(Alike, T)>, key: &Alike) -> Option<T> {
    of.iter().position(|(one, _)| one == key).map(|at| of.swap_remove(at).1)
}

impl Store {
    /// How many visits there are, and how many rows they saw.
    pub fn counts(&self) -> Answer<(i64, i64)> {
        self.with_names(|names| (names.visits, names.rows))
    }

    /// How many records `listings_since` gives in all: alike rows of one visit are one of them.
    pub fn listing_count(&self) -> Answer<i64> {
        self.with_names(|names| names.records)
    }

    /// When a shop was last seen, or None before the first.
    pub fn last_seen(&self) -> Answer<Option<f64>> {
        Ok(self.ask_one("select max(seen) from visits", &[], |line| line.number_or_none(0))?.flatten())
    }

    /// Every recorded name, the one listed most since then first. The looks at shops whose seller did not read count too.
    pub fn items(&self, since: f64) -> Answer<Vec<Item>> {
        let mut every = self.with_names(Names::every)?;
        self.add_names_in_looks(&mut every)?;
        let query = "select l.name, sum(l.rows) from visits v cross join listings l on l.visit = v.id where v.seen >= ? group by l.name";
        let mut lately: HashMap<String, i64> = self.ask(query, &[&since], |line| Ok((line.name(0)?, line.whole(1)?)))?.into_iter().collect();
        for (name, rows) in self.rows_in_looks(since)? {
            *lately.entry(name).or_default() += rows;
        }
        let item = |(name, one): (&String, &Name)| {
            let listings = lately.get(name).copied().unwrap_or(0);
            Item { name: name.clone(), id: one.id(), category: one.category.clone(), seen: one.seen, listings }
        };
        let mut found: Vec<Item> = every.iter().map(item).collect();
        found.sort_by(|one, two| two.listings.cmp(&one.listings).then(two.seen.total_cmp(&one.seen)).then_with(|| one.name.cmp(&two.name)));
        Ok(found)
    }

    /// Those of the records, of which `shop` says the seller and the server, that count for the prices of a world (`Worlds::within`): all where no `world` is
    /// given. Follows `_of_world`.
    fn of_world<T>(&self, world: Option<&str>, mut found: Vec<T>, shop: impl Fn(&T) -> (&str, Option<&str>)) -> Answer<Vec<T>> {
        if world.is_some() {
            self.with_worlds(|worlds| {
                found.retain(|one| {
                    let (seller, server) = shop(one);
                    worlds.within(world, seller, server)
                });
            })?;
        }
        Ok(found)
    }

    /// The question for listings with their visit. `visits_first`: SQLite goes through the visits, and else through the listings.
    fn listing_query(&self, visits_first: bool) -> String {
        let own = if self.lacks.own { "null as own" } else { "v.own" };
        let from = if visits_first { "from visits v cross join listings l on l.visit = v.id" } else { "from listings l join visits v on v.id = l.visit" };
        format!(
            "select l.name, l.item_id, l.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, v.id, v.seller, v.title,
    v.server, v.channel, v.map, v.seen, {own} {from}"
        )
    }

    /// The listings of an item since then, newest first. `world`: only those that count for its prices.
    pub fn listings_of(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<Listing>> {
        // Only the visits from the first one seen since then on, by their numbers: none seen since then has a lower one, whatever the clock did
        let which = "where l.rows > 0 and v.seen >= ? and l.name = ? and l.visit >= (select min(+id) from visits where seen >= ?) order by v.seen desc, l.rowid";
        self.listings(&format!("{} {which}", self.listing_query(false)), &[&since, &name, &since], world)
    }

    /// The listings of all items since then, newest first.
    pub fn listings_since(&self, since: f64) -> Answer<Vec<Listing>> {
        self.listings(&format!("{} where l.rows > 0 and v.seen >= ? order by v.seen desc, l.rowid", self.listing_query(true)), &[&since], None)
    }

    /// So many of the newest listings of all items, after the first `offset`.
    pub fn newest_listings(&self, many: i64, offset: i64) -> Answer<Vec<Listing>> {
        let which = format!("where l.rows > 0 and v.seen >= ? order by v.seen desc, l.rowid limit {many} offset {offset}");
        self.listings(&format!("{} {which}", self.listing_query(true)), &[&0.0], None)
    }

    fn listings(&self, query: &str, given: &[&dyn ToSql], world: Option<&str>) -> Answer<Vec<Listing>> {
        let found = self.ask(query, given, listing)?;
        let mut found = self.of_world(world, found, |one| (one.seller.as_deref().unwrap_or_default(), one.server.as_deref()))?;
        for row in found.iter_mut().filter(|row| row.was.is_some() && whole_stack(row.id.whole())) {
            row.was = self.stack_was(row)?;
        }
        Ok(found)
    }

    /// The old price of a listing of throwing stars, as `compare` finds it. The stored one can be the price of a single star, by which an older LeafPeek
    /// compared: it also took a stack with fewer stars for a new price. Follows `_stack_was`.
    fn stack_was(&self, row: &Listing) -> Answer<Option<f64>> {
        self.stack_was_in(row.visit, row.seller.as_deref().unwrap_or_default(), row.server.as_deref(), &row.name)
    }

    /// The same by its visit, the visit's seller and world, and the item's name.
    pub(crate) fn stack_was_in(&self, visit: i64, seller: &str, server: Option<&str>, name: &str) -> Answer<Option<f64>> {
        let servers = self.servers(seller, server)?;
        let earlier = self.last_finished(seller, "id < ?", Some(visit), &servers)?;
        let prices = |visit: Option<i64>| self.ask("select price from listings where visit = ? and name = ?", &[&visit, &name], |line| line.number(0));
        let (before, now) = (prices(earlier)?, prices(Some(visit))?);
        Ok(before.iter().copied().reduce(f64::min).filter(|_| !before.iter().any(|price| now.contains(price))))
    }

    /// In how many places the visits since then showed an item's rows. Nothing where an older LeafPeek did not keep the places.
    pub fn in_places(&self, name: &str, since: f64) -> Answer<InPlaces> {
        let mut found = InPlaces::default();
        if self.lacks.checks {
            return Ok(found);
        }
        let query = "select visit, price, per_bundle, sold, count(*) from slots where name = ?
                        and visit in (select l.visit from listings l join visits v on v.id = l.visit where l.name = ? and v.seen >= ?) group by 1, 2, 3, 4";
        for (key, times) in self.ask(query, &[&name, &name, &since], |line| Ok(((line.whole(0)?, line.field(1)?, line.field(2)?, line.truth(3)?), line.whole(4)?)))? {
            found.0.entry(key.0).or_default().push((key, times));
        }
        Ok(found)
    }

    /// As `listings_of`, each with what was read of its pieces and did not end. Follows `checked_listings`.
    pub fn checked_listings(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<CheckedListing>> {
        let mut checks: Vec<(Alike, Vec<Slotted>)> = Vec::new();
        if !self.lacks.checks {
            let query = format!(
                "select c.visit, c.slot, {CHECK} from checks c join visits v on v.id = c.visit
                                                         where c.name = ? and v.seen >= ? and c.ended is null order by c.slot is null, c.slot, c.read"
            );
            for (visit, slot, check) in self.ask(&query, &[&name, &since], |line| Ok((line.whole(0)?, line.whole_or_none(1)?, check_from(line, 2)?)))? {
                let key = (visit, Field::Int(check.price), Field::Int(check.per_bundle), check.sold);
                if let Some(its) = entry(&mut checks, &key) {
                    its.push((check, slot));
                }
            }
        }
        let places = self.in_places(name, since)?;
        let found = self.listings_of(name, since, world)?;
        let mut listed: Times = Vec::new();
        for row in &found {
            if let Some(times) = entry(&mut listed, &alike(row)) {
                *times += row.rows;
            }
        }
        let with_checks = |listing: Listing| {
            // Alike rows that differ in their count are two listings: the first has the checks
            let key = alike(&listing);
            let its = take(&mut checks, &key).unwrap_or_default();
            let alike = take(&mut listed, &key).map_or(listing.rows, |times| {
                let others = times - listing.rows;
                // A row that sold while the shop was open is listed for sale too
                let gone = if listing.sold { 0 } else { places.of(&(key.0, key.1.clone(), key.2.clone(), true)) };
                (times - gone).max(places.of(&key)).max(its.len() as i64 + others) - others
            });
            CheckedListing { listing, checks: its, alike }
        };
        Ok(found.into_iter().map(with_checks).collect())
    }

    /// The pieces of an item that were seen sold since then, the newest first, each once however many visits saw it (`sold::sales`). A shop set up anew
    /// (`same_shop`) is another one, whose sold rows count from nothing. Follows `Store.sold`.
    pub fn sold(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<SoldPiece>> {
        let shops = self.shops_that_sold(name, since, world)?;
        let mut sellers: Vec<&String> = Vec::new();
        for (seller, _) in &shops {
            if !sellers.contains(&seller) {
                sellers.push(seller);
            }
        }
        let theirs = format!("v.seller in ({})", vec!["?"; sellers.len()].join(", "));
        let mut given: Vec<&dyn ToSql> = vec![&name];
        given.extend(sellers.iter().map(|one| one as &dyn ToSql));
        let mut records = Records::default();
        let query = format!(
            "select v.id, l.price, l.per_bundle, sum(l.rows), max(l.item_id) from listings l join visits v on v.id = l.visit
                where l.name = ? and l.sold = 1 and {theirs} group by 1, 2, 3"
        );
        for (visit, priced, times, its) in self.ask(&query, &given, |line| Ok((line.whole(0)?, (line.whole(1)?, line.whole(2)?), line.whole(3)?, line.field(4)?)))? {
            if can_be_rows(times) {
                records.of(visit).sold.insert(priced, times); // a list with a place for each of them is made of it (`sold::sales`)
            }
            if !matches!(its, Field::Null | Field::Int(0)) {
                records.item = its;
            }
        }
        if !self.lacks.checks {
            let query = format!("select v.id, c.ended, c.slot, {CHECK} from checks c join visits v on v.id = c.visit where c.name = ? and {theirs}");
            let read = |line: &Line| Ok((line.whole(0)?, !line.field(1)?.is_null(), line.whole_or_none(2)?, piece_from(line, 3)?, check_from(line, 3)?));
            for (visit, ended, slot, piece, check) in self.ask(&query, &given, read)? {
                let its = records.of(visit);
                its.checks.insert(piece.clone(), Stands { sold: check.sold, ended });
                if let Some(slot) = slot {
                    its.places.insert(piece.clone(), slot);
                }
                records.checks.insert(piece, check);
            }
        }
        let mut found = Vec::new();
        for (seller, server) in &shops {
            found.extend(self.sold_in(name, seller, server.as_deref(), &mut records)?);
        }
        found.retain(|one: &SoldPiece| one.time >= since);
        found.sort_by(|one, two| two.time.total_cmp(&one.time));
        Ok(found)
    }

    /// The shops that showed one of these sold since then, in a visit written after the first one dated so: its own date can be wrong. All their visits are
    /// asked afterwards, since an older one can have seen the piece sold. In the own shop a listing can still say for sale what its slot, or its check, says is
    /// sold. Each shop stands with the world that it counts for, so that a seller's visits with and without a world are gone through once.
    fn shops_that_sold(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<(String, Option<String>)>> {
        let mut shows = vec!["listings one join visits v on v.id = one.visit"];
        if !self.lacks.checks {
            shows.extend(["checks one join visits v on v.id = one.visit", "visits v cross join slots one on one.visit = v.id"]);
        }
        let one = |table: &&str| format!("select v.seller, v.server from {table} where one.name = ? and one.sold = 1 and v.id >= (select min(id) from visits where started >= ?)");
        let query = shows.iter().map(one).collect::<Vec<_>>().join(" union ");
        let given: Vec<&dyn ToSql> = shows.iter().flat_map(|_| [&name as &dyn ToSql, &since]).collect();
        let shops = self.ask(&query, &given, |line| Ok((line.name(0)?, line.text(1)?)))?;
        let mut found: Vec<(String, Option<String>)> = Vec::new();
        for (seller, server) in shops {
            // Python asks for the worlds here even where none is given
            if self.with_worlds(|worlds| worlds.within(world, &seller, server.as_deref()))? {
                let world = counts_for(server.as_deref(), &self.worlds_of(&seller)?).map(str::to_owned);
                let shop = (seller, world);
                if !found.contains(&shop) {
                    found.push(shop);
                }
            }
        }
        Ok(found)
    }

    /// The pieces sold in all shops of one seller in one world.
    fn sold_in(&self, name: &str, seller: &str, server: Option<&str>, records: &mut Records) -> Answer<Vec<SoldPiece>> {
        self.sold_slots(name, seller, server, records)?;
        let mut found = Vec::new();
        for (dates, visits) in self.visits_of(seller, server)? {
            let seen: Vec<Seen> = visits.iter().map(|at| Seen { last: at.last, read: at.read, certain: at.certain, ..records.of(at.visit.number).clone() }).collect();
            for sale in sales(&seen) {
                let Some(at) = visits.get(sale.visit) else { continue };
                let (price, per_bundle) = sale.priced;
                found.push(SoldPiece {
                    visit: at.visit.number,
                    time: dates.right(at.visit.number, at.visit.started),
                    seller: seller.to_owned(),
                    server: server.map(str::to_owned),
                    title: at.visit.title.clone(),
                    channel: at.channel.clone(),
                    map: at.visit.map.clone(),
                    own: at.own,
                    price,
                    per_bundle,
                    each: each(&records.item, &Field::Int(price), &Field::Int(per_bundle))?,
                    rows: sale.rows,
                    check: sale.piece.and_then(|piece| records.checks.get(&piece)).map(|check| Check { sold: true, ..check.clone() }),
                });
            }
        }
        Ok(found)
    }

    /// Adds what the slots of a shop's visits showed of an item.
    fn sold_slots(&self, name: &str, seller: &str, server: Option<&str>, records: &mut Records) -> Answer<()> {
        if self.lacks.checks {
            return Ok(());
        }
        let servers = self.servers(seller, server)?;
        let query = format!(
            "select v.id, s.slot, s.certain, s.price, s.per_bundle, s.sold from visits v
                    cross join slots s on s.visit = v.id where v.seller = ? and {} and s.name = ?",
            one_of("v.server", &servers)
        );
        let mut given: Vec<&dyn ToSql> = vec![&seller];
        given.extend(servers.iter().map(|one| one as &dyn ToSql));
        given.push(&name);
        let mut shown: Ordered<(i64, Priced), i64> = Ordered::default(); // how many slots of a visit showed it sold, by price and bundle
        let read = |line: &Line| Ok((line.whole(0)?, line.whole(1)?, line.truth(2)?, (line.whole(3)?, line.whole(4)?), line.truth(5)?));
        for (visit, slot, certain, priced, sold) in self.ask(&query, &given, read)? {
            *shown.or_default((visit, priced)) += i64::from(sold);
            if certain {
                records.of(visit).slots.insert(slot, (priced, sold));
            }
        }
        for (&(visit, priced), &times) in shown.iter().filter(|(_, times)| **times != 0) {
            let rows = records.of(visit).sold.or_default(priced);
            *rows = times.max(*rows); // a listing has the most that one page showed
        }
        Ok(())
    }

    /// All visits of a seller that count for one world, or for none that is known, the first one first, by their numbers as for `earlier`, those of each shop
    /// set up (`same_shop`) by themselves. Follows `_visits_of`.
    fn visits_of(&self, seller: &str, server: Option<&str>) -> Answer<Vec<OneShop>> {
        let (sight, slots) =
            if self.lacks.checks { ("0, 0, 1", "") } else { ("coalesce(max(s.slot), 0), count(s.name), coalesce(min(s.certain), 1)", "left join slots s on s.visit = v.id") };
        let own = if self.lacks.own { "null" } else { "v.own" };
        let servers = self.servers(seller, server)?;
        let query = format!(
            "select v.id, v.title, v.map, v.started, v.seen, v.channel, {own}, {sight}
                                                         from visits v {slots} where v.seller = ? and {} group by v.id order by v.id desc",
            one_of("v.server", &servers)
        );
        let mut given: Vec<&dyn ToSql> = vec![&seller];
        given.extend(servers.iter().map(|one| one as &dyn ToSql));
        let found = self.ask(&query, &given, |line| {
            let (visit, channel, own) = (visited(line)?, line.field(5)?, truth_or_none(line, 6)?);
            Ok(Sighting { visit, channel, own, last: line.whole(7)?, read: line.whole(8)?, certain: line.truth(9)? })
        })?;
        let every: Vec<Visited> = found.iter().map(|one| one.visit.clone()).collect();
        let dates = Rc::new(Dates::new(&every, self.now()));
        let (mut left, mut found, mut shops) = (every.as_slice(), found.as_slice(), Vec::new());
        while let Some(last) = left.first() {
            // By its dates it can end before it began: the clock was set back meanwhile
            let many = same_shop(left, None, None, last.started.min(last.seen), &dates).max(1);
            let (its, others) = found.split_at_checked(many).unwrap_or((found, &[]));
            shops.push((dates.clone(), its.iter().rev().cloned().collect()));
            (left, found) = (left.get(many..).unwrap_or(&[]), others);
        }
        Ok(shops)
    }

    /// The rows of an item in the newest record of the player's own shop that lists it, and when that record was last seen. None when no visit marked as the own
    /// shop lists it, and in an older database opened for reading only, where no visit is marked. Rows for the player's own spot are passed over, and so is a record
    /// that has no other.
    pub fn own_listings(&self, name: &str, world: Option<&str>) -> Answer<Option<(f64, Vec<OwnRow>)>> {
        if self.lacks.own {
            return Ok(None);
        }
        let query = "select v.id, v.seen, v.seller, v.server, l.price, l.per_bundle, l.sold, l.category, l.item_id from listings l join visits v on v.id = l.visit
               where l.name = ? and v.own = 1 order by v.seen desc, v.id desc";
        let rows = self.ask(query, &[&name], |line| {
            let row = OwnRow { price: line.field(4)?, per_bundle: line.field(5)?, sold: line.truth(6)?, category: line.name(7)?, id: line.field(8)? };
            Ok((line.whole(0)?, line.number(1)?, line.name(2)?, line.text(3)?, row))
        })?;
        let mut rows = self.of_world(world, rows, |(_, _, seller, server, _)| (seller, server.as_deref()))?;
        let spots = SpotPrices::of(name);
        rows.retain(|(.., row)| !each(&row.id, &row.price, &row.per_bundle).is_ok_and(|each| spots.has(each)));
        let Some(&(newest, seen, ..)) = rows.first() else { return Ok(None) };
        Ok(Some((seen, rows.into_iter().filter(|(visit, ..)| *visit == newest).map(|(.., row)| row).collect())))
    }

    /// Whether the player's own shop had the item at all, for whatever price.
    pub fn own_had(&self, name: &str, world: Option<&str>) -> Answer<bool> {
        if self.lacks.own {
            return Ok(false);
        }
        let query = "select distinct v.seller, v.server from listings l join visits v on v.id = l.visit where l.name = ? and v.own = 1";
        let shops = self.ask(query, &[&name], |line| Ok((line.name(0)?, line.text(1)?)))?;
        Ok(!self.of_world(world, shops, |(seller, server)| (seller, server.as_deref()))?.is_empty())
    }

    /// An item's noticed sales since then, the first one first.
    pub fn sales(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<Noticed>> {
        let query =
            "select s.each, s.items, s.time, v.seller, v.server, s.visit, s.item_id from sales s join visits v on v.id = s.visit where s.name = ? and s.time >= ? order by s.time";
        let rows = self.ask(query, &[&name, &since], |line| {
            let noticed = Noticed { each: line.number(0)?, items: line.field(1)?, time: line.number(2)?, seller: line.name(3)? };
            Ok((noticed, line.text(4)?, line.whole(5)?, line.field(6)?))
        })?;
        let mut found = Vec::new();
        for (mut one, _, visit, item) in self.of_world(world, rows, |(one, server, ..)| (&one.seller, server.as_deref()))? {
            if whole_stack(item.whole()) {
                let items = one.items.whole().ok_or(Trouble::Broken("a sale of no whole number of stacks"))?;
                let (each, items) = self.stacks_sold(name, visit, one.each, items)?;
                (one.each, one.items) = (each, Field::Int(items));
            }
            if one.items.number() != Some(0.0) {
                found.push(one);
            }
        }
        Ok(found)
    }

    /// The price and the number of the stacks of throwing stars in a stored sale. One that an older LeafPeek stored can have the price of a single star, and can be
    /// a stack that only held fewer stars than before. A stack that was sold is a sold row of the visit, so there are no more than those: than all of them at its
    /// price, or, by the price of a single star, than those that held as many stars, since the others have a sale of their own. Follows `_stacks_sold`.
    fn stacks_sold(&self, name: &str, visit: i64, each: f64, items: i64) -> Answer<(f64, i64)> {
        let query = "select price, per_bundle, rows from listings where visit = ? and name = ? and sold = 1";
        let rows = self.ask(query, &[&visit, &name], |line| Ok((line.number(0)?, line.number(1)?, line.whole(2)?)))?;
        let priced = |of_it: &dyn Fn(f64, f64) -> bool| -> Vec<(f64, i64)> {
            rows.iter().filter(|(price, bundle, _)| of_it(*price, *bundle)).map(|(price, _, times)| (*price, *times)).collect()
        };
        let mut its = priced(&|price, _| price == each);
        if its.is_empty() {
            its = priced(&|price, bundle| price / bundle == each);
        }
        let whole = its.first().map_or(each, |(price, _)| *price);
        Ok((whole, items.min(its.iter().filter(|(price, _)| *price == whole).map(|(_, times)| times).sum())))
    }

    /// An item's ID and category, as its first record has them.
    pub fn identity(&self, name: &str) -> Answer<(Field, Field)> {
        let query = "select item_id, category from listings where name = ? order by rowid limit 1";
        let found = self.ask_one(query, &[&name], |line| Ok((line.field(0)?, line.field(1)?)))?;
        Ok(match found {
            Some(found) => found,
            None => self.identity_in_looks(name)?.unwrap_or((Field::Null, "".into())),
        })
    }
}

/// What the visits of some sellers saw of one item, and every check of it.
#[derive(Default)]
struct Records {
    visits: BTreeMap<i64, Seen>,
    checks: HashMap<Piece, Check>,
    /// The item's ID, where a listing that sold has one.
    item: Field,
}

impl Records {
    fn of(&mut self, visit: i64) -> &mut Seen {
        self.visits.entry(visit).or_default()
    }
}
