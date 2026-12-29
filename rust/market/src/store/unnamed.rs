//! The looks at shops of other players whose seller's name did not read (`crate::looks`): written into two tables of their own, and given as listings without a
//! seller. Python never had them.

use rusqlite::ToSql;

use super::opening::make_looks;
use super::reading::listing;
use super::{Answer, Listing, Store, Trouble, summed};
use crate::field::Field;
use crate::looks::OneLook;
use crate::names::{ByName, Name};
use crate::rows::Row;

/// What a look says of an item, but for the numbers of its records.
fn name_of(row: &Row, seen: f64) -> Name {
    let id = row.id.map_or(Field::Null, Field::Int);
    Name { low: id.clone(), high: id, category: row.category.as_str().into(), seen, records: 0, rows: 0 }
}

fn add(names: &mut ByName, name: String, one: &Name) {
    match names.get_mut(&name) {
        Some(kept) => *kept = kept.and(one),
        None => names.insert(name, one.clone()),
    }
}

impl Store {
    /// Writes a look with its rows, replacing what was written of it before.
    pub fn write_look(&self, look: &mut OneLook) -> Answer<()> {
        if self.read_only {
            return Err(Trouble::refused("this store was opened read-only"));
        }
        self.can_be_read()?; // as for a visit
        let number = self.whole(|db| {
            if self.no_looks.get() {
                make_looks(db)?; // a disk that was full when the file was opened
            }
            let fields: [&dyn ToSql; 7] = [&look.number, &look.server, &look.channel, &look.map, &look.title, &look.started, &look.seen];
            db.change("insert or replace into unnamed (id, server, channel, map, title, started, seen) values (?, ?, ?, ?, ?, ?, ?)", &fields)?;
            let number = db.last_number();
            db.change("delete from unnamed_rows where unnamed = ?", &[&number])?;
            for (row, times) in look.rows.iter() {
                let given: [&dyn ToSql; 9] = [&number, &row.name, &row.id, &row.category, &row.price, &row.per_bundle, &row.count, &row.sold, &times];
                db.change("insert into unnamed_rows (unnamed, name, item_id, category, price, per_bundle, count, sold, rows) values (?, ?, ?, ?, ?, ?, ?, ?, ?)", &given)?;
            }
            Ok(number)
        })?;
        look.number = Some(number);
        self.no_looks.set(false);
        if let Some(kept) = self.in_looks.borrow_mut().as_mut() {
            look.rows.keys().for_each(|row| add(kept, row.name.clone(), &name_of(row, look.seen)));
        }
        self.changes.set(self.changes() + 1);
        *self.written_looks.borrow_mut().entry(look.title.clone()).or_default() += 1;
        Ok(())
    }

    /// The rows of an item in the looks since then, the newest first, each as a listing without a seller. `world`: only those that count for its prices, which is
    /// also a look whose world nobody knew.
    pub fn unnamed_of(&self, name: &str, since: f64, world: Option<&str>) -> Answer<Vec<Listing>> {
        if self.no_looks.get() {
            return Ok(Vec::new());
        }
        let query = "select r.name, r.item_id, r.category, r.price, r.per_bundle, r.count, r.sold, r.rows, null, -u.id, null, u.title, u.server, u.channel, u.map, u.seen, 0
                         from unnamed_rows r join unnamed u on u.id = r.unnamed
                         where r.rows > 0 and r.name = ?1 and u.seen >= ?2 and (?3 is null or u.server is null or u.server = ?3) order by u.seen desc, r.rowid";
        self.ask(query, &[&name, &since, &world], listing)
    }

    /// Adds what the looks say of each item's name. They are read once, and again only after another program wrote to the database, as in `with_worlds`. Written
    /// again, a look has all that it had, so what is kept only needs to take it in. How many records there are is not kept: nobody asks it of the looks.
    pub(super) fn add_names_in_looks(&self, names: &mut ByName) -> Answer<()> {
        if self.no_looks.get() {
            return Ok(());
        }
        let version = self.others_writes()?;
        if self.in_looks.borrow().is_none() || self.in_looks_version.get() != Some(version) {
            self.in_looks.replace(None);
            let query = "select r.name, min(r.item_id), max(r.item_id), max(coalesce(r.category, '')), max(u.seen), 0, 0
                             from unnamed_rows r not indexed join unnamed u on u.id = r.unnamed where r.rows > 0 group by r.name";
            let found = self.ask(query, &[], |line| Ok((line.name(0)?, summed(line, 1)?)))?;
            self.in_looks.replace(Some(found.into_iter().collect()));
            self.in_looks_version.set(Some(version));
        }
        self.in_looks.borrow().iter().flat_map(ByName::iter).for_each(|(name, one)| add(names, name.clone(), one));
        Ok(())
    }

    /// How many rows of each item the looks since then have.
    pub(super) fn rows_in_looks(&self, since: f64) -> Answer<Vec<(String, i64)>> {
        if self.no_looks.get() {
            return Ok(Vec::new());
        }
        let query = "select r.name, sum(r.rows) from unnamed u cross join unnamed_rows r on r.unnamed = u.id where u.seen >= ? group by r.name";
        self.ask(query, &[&since], |line| Ok((line.name(0)?, line.whole(1)?)))
    }

    /// An item's ID and category, as its first look has them.
    pub(super) fn identity_in_looks(&self, name: &str) -> Answer<Option<(Field, Field)>> {
        if self.no_looks.get() {
            return Ok(None);
        }
        self.ask_one("select item_id, category from unnamed_rows where name = ? order by rowid limit 1", &[&name], |line| Ok((line.field(0)?, line.field(1)?)))
    }
}
