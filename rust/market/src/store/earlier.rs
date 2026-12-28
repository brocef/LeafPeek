//! What the visits of a shop before this one saw: the one it is compared with to find what sold, and all of them for the checks of equipment.
//! Follows `Store.previous`, `earlier` and what they call.

use std::collections::BTreeMap;

use python::Json;
use rusqlite::ToSql;

use super::{Answer, Store, Trouble, one_of};
use crate::checks::Check;
use crate::counts::whole;
use crate::dates::{Dates, Visited, same_shop};
use crate::db::Line;
use crate::later::{Earlier, NOT_STORED, Name, Shown};
use crate::rows::Row;
use crate::slot_sales::{PAGE, Place, Sight, can_be_rows, can_be_slot, stored_pages};
use crate::small::Counted;
use crate::stacks::whole_stack;
use crate::visit::Visit;
use crate::visits::Record;

/// A row's item, its price and bundle, and when it was read: by these a slot names its check.
type At = (String, i64, i64, f64);

/// A check's stats out of the database.
pub(super) fn stats_read(text: &str) -> Answer<Vec<(String, i64, i64)>> {
    let stat = |one: &Json| match one.list()? {
        [name, total, added] => Some((name.text()?.to_owned(), whole(total)?, whole(added)?)),
        _ => None,
    };
    let stats = Json::parse(text).ok().and_then(|stats| stats.list()?.iter().map(stat).collect());
    stats.ok_or(Trouble::Broken("a check's stats cannot be read"))
}

/// What a row of `places` says. One that is damaged says nothing. Follows `_sight`.
fn sight(pages: Option<i64>, shown: &str) -> Sight {
    let place = |one: &Json| {
        let (number, its) = one.list()?.split_first()?;
        let place = match its {
            [] => None,
            [name, price, bundle, count, sold, is_whole, ..] => {
                Some(Place { kind: (name.text()?.to_owned(), whole(price)?, whole(bundle)?), count: whole(count), sold: whole(sold)? != 0, whole: whole(is_whole)? != 0 })
            }
            _ => return None,
        };
        Some((whole(number)?, place))
    };
    let places = Json::parse(shown).ok().and_then(|shown| shown.list()?.iter().map(place).collect());
    let kept = |places: BTreeMap<i64, Option<Place>>| places.into_iter().filter(|(number, _)| can_be_slot(*number)).collect();
    places.map_or_else(Sight::default, |places| Sight { places: kept(places), pages: stored_pages(pages) })
}

fn is_text(text: Option<&str>) -> bool {
    text.is_some_and(|text| !text.is_empty())
}

impl Store {
    /// The number of a shop's last finished visit of those that `which` allows. `servers`: what the shop's visits can have as their server (`servers`). Each
    /// is asked for by itself, since the index then gives the last at once. Follows `_last_finished`.
    pub(super) fn last_finished(&self, seller: &str, which: &str, number: Option<i64>, servers: &[Option<String>]) -> Answer<Option<i64>> {
        let query = format!("select id from visits where seller = ? and server is ? and finished = 1 and {which} order by id desc limit 1");
        let mut found = None;
        for one in servers {
            found = found.max(self.ask_one(&query, &[&seller, one, &number], |line| line.whole(0))?);
        }
        Ok(found)
    }

    /// The number of the visit that this one is compared with: the shop's last one before it (`last_before`), but not one that knows no place of the shop, as
    /// after a glimpse or a crash. Such a one has counted no sale, so what sold until then is found against the one before it. Of two openings of the own
    /// shop none is compared with the other. `servers` where they are known already. Follows `_compared_with`.
    pub(super) fn compared_with(&self, visit: &Visit, servers: Option<&[Option<String>]>) -> Answer<Option<i64>> {
        let worked_out;
        let servers = match servers {
            Some(servers) => servers,
            None => {
                worked_out = self.servers(&visit.seller, visit.server.as_deref())?;
                &worked_out
            }
        };
        let Some(mut found) = self.last_before(visit, servers)? else { return Ok(None) };
        while self.ask_one("select shown = '[]' from places where visit = ?", &[&found], |line| line.whole(0))? == Some(1) {
            let Some(older) = self.last_finished(&visit.seller, "id < ?", Some(found), servers)? else { break };
            if self.of_another_opening(found, older)? {
                break;
            }
            found = older;
        }
        // None: nobody saw the opening
        if self.since(found)?.is_none() { self.before_it(visit, found, servers).map(Some) } else { Ok(Some(found)) }
    }

    /// Whether a record knows when its shop was opened, and the other one does not, or is of another opening.
    fn of_another_opening(&self, one: i64, other: i64) -> Answer<bool> {
        let (its, theirs) = (self.since(one)?, self.since(other)?);
        Ok(its.is_some_and(|its| !theirs.is_some_and(|theirs| its.same_opening(&theirs))))
    }

    /// The last of the shop's records, from this one back, that is no other LeafPeek's of the time of this visit: what such a one has counted is left out here
    /// (`without_others`), so that it must not be what this visit is compared with as well. It is, where there is none before it. Follows `_before_it`.
    fn before_it(&self, visit: &Visit, last: i64, servers: &[Option<String>]) -> Answer<i64> {
        let mut found = Some(last);
        while let Some(number) = found {
            let query = "select seen, started, exists (select 1 from places where visit = visits.id and shown = '[]') from visits where id = ?";
            let (seen, started, empty) = self.ask_one(query, &[&number], |line| Ok((line.number(0)?, line.number(1)?, line.truth(2)?)))?.ok_or(GONE)?;
            if !empty && (self.mine.borrow().contains(&number) || seen <= visit.started || started > visit.seen) {
                return Ok(if self.since(number)?.is_none() { number } else { last });
            }
            found = self.last_finished(&visit.seller, "id < ?", Some(number), servers)?;
        }
        Ok(last)
    }

    /// The number of the shop's last finished visit before this one. A LeafPeek that starts marks as finished also what another one has only begun and has no
    /// rows of yet, by which no sale could be told. Then it is the last one with rows that saw the shop at the same time as that. Two visits of one LeafPeek
    /// never do, unless the computer's clock was set back between them: so where one of the two knows its shop's opening, the other must know the same.
    /// Follows `_last_before`.
    fn last_before(&self, visit: &Visit, servers: &[Option<String>]) -> Answer<Option<i64>> {
        let Some(last) = self.last_finished(&visit.seller, "id is not ?", visit.number, servers)? else { return Ok(None) };
        if self.ask_number("select exists (select 1 from listings where visit = ?)", &[&last])? != 0 {
            return Ok(Some(last));
        }
        let its = self.ask_one("select started, seen from visits where id = ?", &[&last], |line| Ok((line.number(0)?, line.number(1)?)))?;
        let (started, seen) = its.map(|(started, seen)| (python::json::repr_number(started), python::json::repr_number(seen))).ok_or(GONE)?;
        let beside = format!("id is not ? and seen > {started} and started <= {seen} and exists (select 1 from listings where visit = visits.id)");
        let Some(other) = self.last_finished(&visit.seller, &beside, visit.number, servers)? else { return Ok(Some(last)) };
        Ok(Some(if self.of_another_opening(last, other)? { last } else { other }))
    }

    /// The record of the same shop's last finished visit before this one, or None when there is none. The last by its number, as for `earlier`: one dated later
    /// than now, before the computer's clock was set back, would be compared with every visit until that date, and a sale since counted each time.
    pub fn previous(&self, visit: &Visit) -> Answer<Option<Record>> {
        self.compared_with(visit, None)?.map(|found| self.record(found)).transpose()
    }

    /// What is stored of a visit for the comparison with a later one. An older LeafPeek kept what each slot showed last, though perhaps in one picture alone: the
    /// best there is. A listing that no row can show, in a damaged record, is left out. Follows `_record`.
    pub(super) fn record(&self, number: i64) -> Answer<Record> {
        let query = "select name, item_id, category, price, per_bundle, count, sold, rows from listings where visit = ?";
        let listed = self.ask(query, &[&number], |line| {
            let (price, per_bundle, count) = (line.field(3)?.whole(), line.field(4)?.whole(), line.field(5)?.whole());
            let (name, id, category, sold) = (line.name(0)?, line.field(1)?.whole(), line.name(2)?, line.truth(6)?);
            let row = price.zip(per_bundle).zip(count).map(|((price, per_bundle), count)| Row { name, id, category, price, per_bundle, count, sold });
            Ok((row, line.whole(7)?))
        })?;
        let mut rows = Counted::default();
        for (row, times) in listed.into_iter().filter_map(|(row, times)| Some((row?, times))).filter(|(_, times)| can_be_rows(*times)) {
            rows.set(row, times);
        }
        let places = self.ask_one("select pages, shown from places where visit = ?", &[&number], |line| Ok(sight(line.field(0)?.whole(), &line.name(1)?)))?;
        if let Some(sight) = places {
            return Ok(Record { rows, sight, by_places: true });
        }
        let query = "select slot, name, item_id, price, per_bundle, count, sold from slots where visit = ? order by slot";
        let slots = self.ask(query, &[&number], |line| {
            let Some(name) = line.text(1)? else { return Ok((line.whole(0)?, None)) };
            let (id, price, per_bundle, sold) = (line.field(2)?.whole(), line.whole(3)?, line.whole(4)?, line.truth(6)?);
            // Its count is asked for by itself, since a damaged one costs only itself
            let row = Row { name, id, category: String::new(), price, per_bundle, count: 0, sold };
            Ok((line.whole(0)?, Some(Place { kind: row.kind(), count: line.field(5)?.whole(), sold, whole: whole_stack(id) })))
        })?;
        let pages = self.ask_one("select pages from visits where id = ?", &[&number], |line| Ok(line.field(0)?.whole()))?.ok_or(GONE)?;
        Ok(Record { rows, sight: Sight { places: slots.into_iter().filter(|(number, _)| can_be_slot(*number)).collect(), pages: stored_pages(pages) }, by_places: false })
    }

    /// What the finished visits of the same shop before this one saw, the last one first (`same_shop`): none without a title. They go by their numbers, the
    /// order they were written in, since the computer's clock can have been set back. One dated later than this one gives no check, since nobody knows how long
    /// ago it was, and neither does one whose title was not read; both speak against a check like any other.
    pub fn earlier(&self, visit: &Visit) -> Answer<Vec<Earlier>> {
        let title = Some(visit.title.as_str());
        if !is_text(title) {
            return Ok(Vec::new());
        }
        let servers = self.servers(&visit.seller, visit.server.as_deref())?;
        let query = format!(
            "select id, title, map, started, seen from visits where seller = ? and {} and finished = 1 and id is not ?
                            order by id desc",
            one_of("server", &servers)
        );
        let mut given: Vec<&dyn ToSql> = vec![&visit.seller];
        given.extend(servers.iter().map(|one| one as &dyn ToSql));
        given.push(&visit.number);
        let rows = self.ask(&query, &given, visited)?;
        let many = same_shop(&rows, title, visit.map.as_deref(), visit.started, &Dates::new(&rows, visit.started));
        let its = rows.iter().take(many);
        its.map(|one| {
            let gives = is_text(one.title.as_deref()) && one.started <= visit.started;
            Ok(Earlier { gives, ..self.saw(one.number, one.started)? })
        })
        .collect()
    }

    /// What one visit's own slots showed and what was hovered in it. A slot names its check by the time that was read. A check that no slot names is without one,
    /// unless the visit only took it over, which it did when the check is older than the visit. Where slots were stored, a sold check without one is left out:
    /// its piece can be gone from the shop, which nothing stored would say. Of both the visit still says that they were `sold`. Follows `_saw`.
    fn saw(&self, number: i64, started: f64) -> Answer<Earlier> {
        let query = "select slot, certain, name, price, per_bundle, sold, read from slots where visit = ? order by slot";
        let rows = self.ask(query, &[&number], |line| {
            let kind = match line.text(2)? {
                Some(name) => Some((name, line.whole(3)?, line.whole(4)?)),
                None => None,
            };
            Ok((line.whole(0)?, line.truth(1)?, kind, line.truth(5)?, line.number_or_none(6)?))
        })?;
        let named: Vec<At> =
            rows.iter().filter_map(|(_, _, kind, _, read)| Some((kind.clone()?, (*read)?))).map(|((name, price, bundle), read)| (name, price, bundle, read)).collect();
        let query = "select name, item_id, price, per_bundle, stats, slots, improved, gender, type, read, ended, sold from checks where visit = ?";
        let checks = self.ask(query, &[&number], |line| Ok((check(line, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11])?, line.number_or_none(10)?)))?;
        let mut held: Vec<(At, Check)> = Vec::new();
        let mut found = Earlier::default();
        for (check, end) in checks {
            let at: At = (check.name.clone(), check.price, check.per_bundle, check.read);
            let here = end.is_none() && named.contains(&at) && !held.iter().any(|(one, _)| *one == at);
            if check.sold {
                found.sold.insert(Name::of(&check));
            }
            if end.is_none() && !here && (check.read < started || (!rows.is_empty() && check.sold)) {
                continue;
            }
            if end.is_some() {
                found.ended.insert(Name::of(&check));
            } else if here {
                held.push((at, check));
            } else {
                found.loose.push(check);
            }
        }
        for (slot, certain, kind, sold, read) in rows.into_iter().filter(|(slot, ..)| can_be_slot(*slot)) {
            let its = |(at, _): &&(At, Check)| kind.as_ref().zip(read).is_some_and(|(kind, read)| (&at.0, at.1, at.2, at.3) == (&kind.0, kind.1, kind.2, read));
            let check = held.iter().find(its).map(|(_, check)| check.clone());
            found.slots.insert(slot, Shown { what: kind.map(|kind| (kind, sold)), certain, check });
        }
        if found.slots.values().all(|one| one.what.is_none()) {
            let query = "select name, price, per_bundle, rows from listings where visit = ? and rows > 0";
            for (kind, times) in self.ask(query, &[&number], |line| Ok(((line.name(0)?, line.whole(1)?, line.whole(2)?), line.whole(3)?)))? {
                *found.listings.entry(kind).or_default() += times;
            }
        }
        let pages = self.ask_one("select pages from visits where id = ?", &[&number], |line| line.field(0))?.ok_or(GONE)?;
        let past_first = found.slots.iter().any(|(slot, one)| *slot > PAGE as i64 && one.certain);
        // A damaged number agrees with no other visit's either
        found.pages = if pages.is_null() { past_first.then_some(NOT_STORED) } else { Some(pages.whole().unwrap_or(NOT_STORED)) };
        Ok(found)
    }
}

const GONE: Trouble = Trouble::Broken("a visit was taken away while it was read");

/// A visit's number, title, map, and when it began and was last seen, from the first columns of an answer.
pub(super) fn visited(line: &Line) -> Answer<Visited> {
    Ok(Visited { number: line.whole(0)?, title: line.text(1)?, map: line.text(2)?, started: line.number(3)?, seen: line.number(4)? })
}

/// A check from these columns: name, ID, price, bundle, stats, slots, improved, gender, type, read, sold. Follows `_check`.
pub(super) fn check(line: &Line, at: [usize; 11]) -> Answer<Check> {
    let [name, id, price, per_bundle, stats, slots, improved, gender, type_shown, read, sold] = at;
    Ok(Check {
        name: line.name(name)?,
        id: line.field(id)?.whole(),
        price: line.whole(price)?,
        per_bundle: line.whole(per_bundle)?,
        stats: stats_read(&line.name(stats)?)?,
        slots: line.whole(slots)?,
        improved: line.whole_or_none(improved)?,
        gender: line.text(gender)?,
        type_shown: line.text(type_shown)?,
        read: line.number(read)?,
        sold: line.truth(sold)?,
        ended: None,
        spot: None,
        sold_here: false,
    })
}
