//! Writing a visit. Two LeafPeeks on one database see the same shop: what one of them has counted, the other leaves out. Follows `Store.write` and
//! what it calls.

use std::collections::{BTreeMap, BTreeSet, HashSet};

use python::Json;
use rusqlite::ToSql;

use super::{Answer, Store, Trouble};
use crate::counts::{Counts, Sold};
use crate::db::Db;
use crate::field::Exact;
use crate::ordered::Ordered;
use crate::rows::Sale;
use crate::slot_sales::{Place, Sight, most_sold};
use crate::small;
use crate::visit::Visit;
use crate::visits::{Priced, sold_since};

/// Seconds within which two LeafPeeks see one opening of the own shop. Nobody opens a shop, closes it, and stocks and opens another so fast.
const SAME_OPENING: f64 = 5.0;

/// What a record of the own shop says of the time since its opening (the table `counted`).
#[derive(Debug, Clone)]
pub(super) struct Since {
    pub opened: f64,
    pub sold: Counts,
}

impl Since {
    fn read(opened: f64, sold: &str) -> Answer<Self> {
        Ok(Self { opened, sold: Counts::read(sold).ok_or(Trouble::Broken("the table counted holds something else than sales"))? })
    }

    /// Whether both are of one opening.
    pub fn same_opening(&self, other: &Self) -> bool {
        (self.opened - other.opened).abs() <= SAME_OPENING
    }
}

/// Another record of the same shop since the same opening.
#[derive(Debug)]
struct Beside {
    started: f64,
    seen: f64,
    since: Option<Since>,
}

/// What another record says was sold, less the most that it can have seen sold after a visit had this sight of the shop: the next visit finds that against
/// this one once more. So a sale can be left out, and none counts twice. Where nobody can tell how the one sight became the other, the other record says
/// nothing. Follows `_as_of`.
fn as_of(mine: &Sight, theirs: &Sight, sold: &Counts) -> Counts {
    let Some(after) = most_sold(mine, theirs) else { return Counts::default() };
    let mut left = sold.clone();
    for (kind, count) in after {
        let whole = mine.places.values().flatten().any(|place| place.kind == kind && place.whole);
        let (name, price, bundle) = kind;
        left.add((name, Exact(price as f64 / bundle as f64)), if whole { -count } else { -count * bundle });
    }
    left.left()
}

/// As the table `places` has them. Follows `_shown`.
fn shown(sight: &Sight) -> String {
    let place = |(number, place): (&i64, &Option<Place>)| {
        let mut one = vec![Json::Whole(*number)];
        if let Some(place) = place {
            let (name, price, bundle) = &place.kind;
            let count = place.count.map_or(Json::Null, Json::Whole);
            one.extend([Json::Text(name.clone()), Json::Whole(*price), Json::Whole(*bundle), count, Json::Whole(place.sold.into()), Json::Whole(place.whole.into())]);
        }
        Json::List(one)
    };
    Json::List(sight.places.iter().map(place).collect()).dumps(false)
}

/// So many sold of each item, as sales. They are those of `sales`, else those that were `stored`, the last one with fewer or more in it.
/// Follows `_amount`.
fn amount(wanted: impl IntoIterator<Item = (Sold, i64)>, sales: &[Sale], stored: &[Sale]) -> Vec<Sale> {
    let mut found = Vec::new();
    for ((name, each), mut left) in wanted {
        let of = |them: &[Sale]| -> Vec<Sale> { them.iter().filter(|sale| sale.name == name && Exact(sale.each) == each).cloned().collect() };
        let mut its = of(sales);
        if its.is_empty() {
            its = of(stored);
        }
        let many = its.len();
        for (number, sale) in (1..).zip(its) {
            let items = if number == many { left } else { left.min(sale.items) };
            if items > 0 {
                found.push(Sale { items, ..sale });
                left -= items;
            }
        }
    }
    found
}

impl Store {
    /// Writes a visit with its listings, sales, checks (what was read of its equipment under the mouse) and slots (what each showed last), replacing what was
    /// written of it before. A sale's time is when the visit began, the first sight of the shop since the visit it is compared with, or when it was seen
    /// (`Sale::time`). `was`: the old price of each item whose price changed, by its name and new price.
    pub fn write(&self, visit: &mut Visit, finished: bool, sales: Vec<Sale>, was: &small::Ordered<Priced, f64>) -> Answer<()> {
        if self.read_only {
            return Err(Trouble::refused("this store was opened read-only"));
        }
        self.can_be_read()?; // one that cannot be read takes no write either, and is waited for once, not twice
        let servers = self.servers(&visit.seller, visit.server.as_deref())?;
        let before = visit.number;
        let summed = self.every.borrow().is_some();
        let written = self.whole(|db| {
            let number = self.write_all(db, visit, finished, sales, was, &servers)?;
            let kept = if summed { Some(self.names_of("l.visit = ?", &[&number])?) } else { None };
            Ok((number, kept))
        });
        let (number, kept) = match written {
            Ok(written) => written,
            Err(trouble) => {
                // The database takes the visit back then, and gives the same number to the next shop
                visit.number = before;
                return Err(trouble);
            }
        };
        self.mine.borrow_mut().insert(number);
        if let Some(mut kept) = kept {
            // Only now, since the database can take back what is written above
            let mut every = self.every.borrow_mut();
            if every.as_mut().is_some_and(|every| !every.write(number, kept.remove(&number).unwrap_or_default())) {
                *every = None;
            }
        }
        if let (Some(worlds), Some(server)) = (self.worlds_kept.borrow_mut().as_mut(), &visit.server) {
            worlds.add(&visit.seller, server, number);
        }
        self.changes.set(self.changes() + 1);
        *self.written.borrow_mut().entry(visit.seller.clone()).or_default() += 1;
        let mut last = self.last.borrow_mut();
        last.retain(|(seller, _)| *seller != visit.seller);
        last.push((visit.seller.clone(), self.changes()));
        let mut names = self.names.borrow_mut();
        let names = names.entry(visit.seller.clone()).or_default();
        names.extend(visit.rows.keys().map(|row| row.name.clone()));
        names.extend(visit.checks.iter().map(|check| check.name.clone()));
        names.extend(visit.checks.slots().iter().filter_map(|slot| slot.row).map(|row| row.name.clone()));
        Ok(())
    }

    /// The statements of `write`, inside its transaction. Gives the visit its number.
    fn write_all(&self, db: &Db, visit: &mut Visit, finished: bool, sales: Vec<Sale>, was: &small::Ordered<Priced, f64>, servers: &[Option<String>]) -> Answer<i64> {
        let stocked = (visit.opened || visit.missed) && open_now(db, visit)?;
        if visit.opened && visit.number.is_none() && !stocked {
            self.opened_before(visit)?;
        }
        let (own, pages) = (visit.own(), visit.checks.pages);
        let fields: [&dyn ToSql; 10] = [&visit.seller, &visit.server, &visit.channel, &visit.map, &visit.title, &visit.started, &visit.seen, &finished, &own, &pages];
        let mut stored: Vec<Sale> = Vec::new(); // the sales that its record has until now
        let number = match visit.number {
            None => {
                db.change("insert into visits (seller, server, channel, map, title, started, seen, finished, own, pages) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", &fields)?;
                db.last_number()
            }
            Some(number) => {
                let update = "update visits set seller = ?, server = ?, channel = ?, map = ?, title = ?, started = ?, seen = ?, finished = ?, own = ?, pages = ? where id = ?";
                db.change(update, &[&fields[..], &[&number]].concat())?;
                stored = sales_of(db, number)?;
                for table in ["listings", "sales", "checks", "slots"] {
                    db.change(&format!("delete from {table} where visit = ?"), &[&number])?;
                }
                number
            }
        };
        visit.number = Some(number);
        let sales = self.shared(db, visit, number, servers, sales, &stored)?;
        write_parts(db, visit, number, &sales, was)?;
        Ok(number)
    }

    /// When the shop opened as another LeafPeek has it, if that was since this one last knew it to be stocked (`Visit::shut`), and no later than `until`.
    /// Follows `_others_opening`.
    fn others_opening(&self, visit: &Visit, until: f64) -> Answer<Option<f64>> {
        let Some(shut) = visit.shut else { return Ok(None) };
        let query = "select v.id, c.opened from counted c join visits v on v.id = c.visit where v.seller = ? and (v.server is ? or v.server is null or ? is null)
                                       and c.opened = v.started and c.opened between ? and ?";
        let found = self.rows(query, &[&visit.seller, &visit.server, &visit.server, &shut, &until], |line| Ok((line.whole(0)?, line.number(1)?)))?;
        let mine = self.mine.borrow();
        Ok(found.into_iter().filter(|(number, _)| !mine.contains(number)).map(|(_, opened)| opened).reduce(f64::max))
    }

    /// Before the first record of an opening is written: this LeafPeek may have looked at the open shop only long after another one did. Then the record
    /// begins when the shop opened, by which all records of the opening are known (`evening`), and what had sold until this one looked is known from the
    /// other's. Follows `_opened_before`.
    fn opened_before(&self, visit: &mut Visit) -> Answer<()> {
        let Some(opened) = self.others_opening(visit, visit.seen)?.filter(|opened| (opened - visit.started).abs() > SAME_OPENING) else { return Ok(()) };
        if visit.seen <= visit.started {
            // Else the write comes late, and the other can have counted what this one saw sold as well
            let mut before = Counts::default();
            for one in self.evening(visit, opened)?.values().filter_map(|one| one.since.as_ref()) {
                before = before.most(&one.sold);
            }
            visit.before = before;
        }
        visit.started = opened;
        Ok(())
    }

    /// The sales to store with a record of the own shop, where the shop's opening was seen. Two LeafPeeks on one database see the same shop, so what one of
    /// them has counted, the other leaves out: all records since the opening have together what the one that knows most does, in whatever order the two write,
    /// close and look again. For that each record keeps all that sold since the opening as it knows it (`Since`), also what it leaves out. `sales`: what this
    /// LeafPeek alone would store, and it stores just that where no other one writes. `stored`: what the record has until now. It is asked while the visit is
    /// being written, when no other program can write.
    ///
    /// The first record since the opening never gives up a sale that it has stored: the other LeafPeek has left it out. Follows `_shared`.
    fn shared(&self, db: &Db, visit: &Visit, number: i64, servers: &[Option<String>], sales: Vec<Sale>, stored: &[Sale]) -> Answer<Vec<Sale>> {
        let (its, sales) = if visit.opened {
            let its = Since { opened: visit.started, sold: visit.before.and(&Counts::sold(&sales)) };
            let others = self.not_mine(self.evening(visit, visit.started)?.into_keys());
            if others.is_empty() {
                (its, sales)
            } else {
                let (had, have) = (self.stored(&others)?, Counts::sold(stored));
                let all = its.sold.most(&have);
                let sales = amount(all.iter().map(|(one, _)| (one.clone(), (its.sold.of(one) - had.of(one)).max(have.of(one)))), &sales, stored);
                (its, sales)
            }
        } else {
            let before = self.compared_with(visit, Some(servers))?;
            let last = before.map(|before| self.since(before)).transpose()?.flatten();
            // Else nobody saw the opening
            let (Some(before), Some(last)) = (before, last) else { return self.without_others(visit, before, sales) };
            self.shared_later(visit, before, &last, stored)?
        };
        db.change("insert or replace into counted values (?, ?, ?)", &[&number, &its.opened, &its.sold.written()])?;
        Ok(sales)
    }

    /// The same for a record after the first one since the opening. `before`: the record that it is compared with, and `last` what that one keeps.
    fn shared_later(&self, visit: &Visit, before: i64, last: &Since, stored: &[Sale]) -> Answer<(Since, Vec<Sale>)> {
        let evening = self.evening(visit, last.opened)?;
        let began_with_it = |one: &Beside| one.since.as_ref().is_some_and(|since| since.opened == one.started);
        let openings: Vec<i64> = evening.iter().filter(|(_, one)| began_with_it(one)).map(|(number, _)| *number).collect();
        let (mut its, mut known) = (Counts::default(), Counts::default()); // `known`: what any record knows of
        for one in evening.values().filter_map(|one| one.since.as_ref()) {
            known = known.most(&one.sold);
        }
        let mut seen: Ordered<Sold, Sale> = Ordered::default(); // the sales against a record that this visit can be compared with
        // More than one: another LeafPeek saw the opening too, and can know more
        let also = if openings.len() > 1 { openings } else { Vec::new() };
        for number in std::iter::once(before).chain(also.into_iter().filter(|number| *number != before)) {
            let record = self.record(number)?;
            let new = sold_since(Some(&record), visit);
            let since = self.since(number)?.ok_or(Trouble::Broken("a record of the opening lost what it keeps"))?;
            let mut sold = since.sold.and(&Counts::sold(&new));
            // Another LeafPeek's, which can have seen a place later than this one did
            let theirs = evening.get(&number).filter(|_| !self.mine.borrow().contains(&number));
            if theirs.is_some_and(|theirs| theirs.seen > visit.first.unwrap_or(visit.started)) {
                sold = as_of(&visit.sight(&BTreeSet::new()), &record.sight, &sold);
            }
            its = its.most(&sold);
            for sale in new {
                seen.insert((sale.name.clone(), Exact(sale.each)), sale);
            }
        }
        let total = known.most(&its).less(&self.stored(&evening.into_keys().collect())?);
        let seen: Vec<Sale> = seen.values().cloned().collect();
        Ok((Since { opened: last.opened, sold: its }, amount(total.sorted(), &seen, stored)))
    }

    /// The sales of a visit of a shop whose opening nobody saw, less what another LeafPeek has counted in a visit of its own at the same time: both can be
    /// compared with one earlier record, and find the same sales. A sale that only one of them can have seen is left out at times too, since nothing tells the
    /// two apart. Follows `_without_others`.
    fn without_others(&self, visit: &Visit, before: Option<i64>, sales: Vec<Sale>) -> Answer<Vec<Sale>> {
        let query = "select id from visits where seller = ? and (server is ? or server is null or ? is null) and id is not ? and id is not ?
                                                                and seen > ? and started <= ?";
        let given: [&dyn ToSql; 7] = [&visit.seller, &visit.server, &visit.server, &visit.number, &before, &visit.started, &visit.seen];
        let beside = self.not_mine(self.rows(query, &given, |line| line.whole(0))?);
        if beside.is_empty() {
            return Ok(sales);
        }
        // Nothing is kept only because the record has it already: a sale that was none would then stay for good
        let left = Counts::sold(&sales).less(&self.stored(&beside)?);
        Ok(amount(left.iter().map(|(one, items)| (one.clone(), items)), &sales, &[]))
    }

    fn not_mine(&self, visits: impl IntoIterator<Item = i64>) -> HashSet<i64> {
        let mine = self.mine.borrow();
        visits.into_iter().filter(|number| !mine.contains(number)).collect()
    }

    /// What a record keeps of the time since the opening, None where nobody saw it, or an older LeafPeek wrote the record. Follows `_since`.
    pub(super) fn since(&self, number: i64) -> Answer<Option<Since>> {
        self.row("select opened, sold from counted where visit = ?", &[&number], |line| Since::read(line.number(0)?, &line.name(1)?))
    }

    /// All other records of the shop since an opening at that time, whoever wrote them. One that began with the opening is among them though it keeps nothing
    /// of it: another LeafPeek can have started just then, or be an older one. Follows `_evening`.
    fn evening(&self, visit: &Visit, opened: f64) -> Answer<BTreeMap<i64, Beside>> {
        let query = "select v.id, v.started, v.seen, c.opened, c.sold from visits v left join counted c on c.visit = v.id where v.seller = ? and (v.server is ? or v.server is null or ? is null)
                                       and v.id is not ? and (abs(c.opened - ?) <= ? or (v.own = 1 and abs(v.started - ?) <= ?)) order by v.id";
        let given: [&dyn ToSql; 8] = [&visit.seller, &visit.server, &visit.server, &visit.number, &opened, &SAME_OPENING, &opened, &SAME_OPENING];
        let found = self.rows(query, &given, |line| {
            let since = match line.text(4)? {
                Some(sold) => Some(Since::read(line.number(3)?, &sold)?),
                None => None,
            };
            Ok((line.whole(0)?, Beside { started: line.number(1)?, seen: line.number(2)?, since }))
        })?;
        Ok(found.into_iter().collect())
    }

    /// The sales that these records have together. The table is gone through once, however many they are. Follows `_stored`.
    fn stored(&self, visits: &HashSet<i64>) -> Answer<Counts> {
        let first = visits.iter().copied().min().unwrap_or(0);
        let query = "select visit, name, each, items from sales where visit >= ?";
        let mut found = Counts::default();
        for (visit, name, each, items) in self.rows(query, &[&first], |line| Ok((line.whole(0)?, line.name(1)?, line.number(2)?, line.field(3)?)))? {
            if visits.contains(&visit) {
                found.add((name, Exact(each)), items.whole().ok_or(Trouble::Broken("a sale of no whole number of items"))?);
            }
        }
        Ok(found)
    }

    /// Keeps that a shop is being stocked, until the first record since its opening is written. Nothing that is shown is built from it, so it is no change.
    pub fn stocks(&self, visit: &Visit) -> Answer<()> {
        self.ready()?;
        self.whole(|db| {
            if self.others_opening(visit, self.now())?.is_some() {
                return Ok(()); // old news: another LeafPeek has seen it open since
            }
            open_now(db, visit)?;
            db.change("insert into stocked values (?, ?)", &[&visit.seller, &visit.server]).map(|_| ())
        })
    }

    /// Writes the channel of visits that were stored without one. `visits`: the number of each, and its channel; one that has no number is passed over.
    pub fn place(&self, visits: &[(Option<i64>, Option<i64>)]) -> Answer<()> {
        self.ready()?;
        self.whole(|db| {
            for (number, channel) in visits.iter().filter_map(|(number, channel)| Some(((*number)?, channel))) {
                db.change("update visits set channel = ? where id = ? and channel is null", &[channel, &number])?;
            }
            Ok(())
        })?;
        self.changes.set(self.changes() + 1);
        Ok(())
    }
}

/// The shop is stocked no more. Whether the database said that it was: no LeafPeek has written a record of this opening then. Follows `_opened`.
fn open_now(db: &Db, visit: &Visit) -> Answer<bool> {
    let statement = "delete from stocked where seller = ?1 and (server is ?2 or server is null or ?2 is null)";
    Ok(db.change(statement, &[&visit.seller, &visit.server])? > 0)
}

/// The sales that a record has.
fn sales_of(db: &Db, number: i64) -> Answer<Vec<Sale>> {
    db.rows("select name, item_id, category, each, items, time from sales where visit = ? order by rowid", &[&number], |line| {
        let (name, id, category) = (line.name(0)?, line.whole_or_none(1)?, line.name(2)?);
        Ok(Sale { name, id, category, each: line.number(3)?, items: line.whole(4)?, time: line.number_or_none(5)? })
    })
}

/// What stands in the other tables of a visit: its places, listings, sales, checks and slots.
fn write_parts(db: &Db, visit: &Visit, number: i64, sales: &[Sale], was: &small::Ordered<Priced, f64>) -> Answer<()> {
    let sight = visit.sight(&BTreeSet::new());
    db.change("insert or replace into places values (?, ?, ?)", &[&number, &sight.pages, &shown(&sight)])?;
    for (row, times) in visit.rows.iter() {
        let old = was.get(&(row.name.clone(), row.each())).copied();
        let given: [&dyn ToSql; 10] = [&number, &row.name, &row.id, &row.category, &row.price, &row.per_bundle, &row.count, &row.sold, &times, &old];
        db.change("insert into listings values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", &given)?;
    }
    for sale in sales {
        let time = sale.time.unwrap_or(visit.started);
        db.change("insert into sales values (?, ?, ?, ?, ?, ?, ?)", &[&number, &sale.name, &sale.id, &sale.category, &sale.each, &sale.items, &time])?;
    }
    for check in visit.checks.iter() {
        let (stats, slot) = (stats_written(&check.stats), visit.checks.slot(check));
        #[rustfmt::skip]
        let given: [&dyn ToSql; 14] = [&number, &check.name, &check.id, &check.price, &check.per_bundle, &stats, &check.slots, &check.improved, &check.gender, &check.type_shown,
                                       &check.read, &check.ended, &check.sold, &slot];
        db.change(
            "insert into checks (visit, name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold, slot)
                                 values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            &given,
        )?;
    }
    for slot in visit.checks.slots() {
        let row = slot.row;
        let read = slot.check.map(|check| check.read); // of the check that holds there
        let (name, id) = (row.map(|row| row.name.as_str()), row.and_then(|row| row.id));
        let (price, per_bundle, count, sold) = (row.map(|row| row.price), row.map(|row| row.per_bundle), row.map(|row| row.count), row.map(|row| row.sold));
        let given: [&dyn ToSql; 11] = [&number, &slot.number, &slot.certain, &name, &id, &price, &per_bundle, &count, &sold, &slot.when, &read];
        db.change("insert into slots values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", &given)?;
    }
    Ok(())
}

/// A check's stats as the database has them: a list with the name, the total and what was added of each.
fn stats_written(stats: &[(String, i64, i64)]) -> String {
    let stat = |(name, total, added): &(String, i64, i64)| Json::List(vec![Json::Text(name.clone()), Json::Whole(*total), Json::Whole(*added)]);
    Json::List(stats.iter().map(stat).collect()).dumps(false)
}
