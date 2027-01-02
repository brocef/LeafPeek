//! A run that writes: what pictures give goes into a store, and after each step all tables are told. No answer book says from which visit rows come, so `leafpeek-dev market-questions written` makes such runs by chance, and the
//! Market Analyzer that is written with the plugin kit is held to the rows (`plugins/test/market-written.test.ts`).
//!
//! It is one LeafPeek on one database. Every record counts as its own, also after a new start, unless the step says otherwise: in play Rust then takes the plugin's own older records for those of another LeafPeek.

use std::cell::Cell;
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};
use std::rc::Rc;
use std::sync::Arc;

use files::Memory;
use types::{Json, Object};

use super::evening::told;
use super::{Its, Run, Wrong, all, context_of, field, number, text_of, truth, whole};
use crate::analyzer::write;
use crate::db::Trouble;
use crate::field::Field;
use crate::looks::Looks;
use crate::rows::Look;
use crate::store::{Outside, Store};
use crate::visits::{Shared, Visits};

/// The place of the item's number and of the old price among the columns of `listings`, behind the row's number.
const VISIT: usize = 1;
const NAME: usize = 2;
const ID: usize = 3;
const WAS: usize = 10;

pub(super) struct Written {
    clock: Rc<Cell<f64>>,
    store: Store,
    looks: Looks,
    /// The tables as they were told last.
    tables: BTreeMap<String, Vec<Vec<Field>>>,
    /// The old price of a stack of throwing stars, as it was when its visit was written. In play Rust works it out at each question, and the new store once.
    stars: BTreeMap<(i64, String), Field>,
}

fn troubled(trouble: Trouble) -> Wrong {
    format!("the store refuses: {trouble}")
}

impl Written {
    pub fn new() -> Result<Self, Wrong> {
        let clock = Rc::new(Cell::new(0.0));
        let time = Rc::clone(&clock);
        let store = Store::in_memory(Outside::new(Rc::new(move || time.get()), Arc::new(Memory::new(|| 0.0)))).map_err(|error| format!("a store in memory: {error:?}"))?;
        Ok(Self { clock, store, looks: Looks::default(), tables: BTreeMap::new(), stars: BTreeMap::new() })
    }

    fn write(&mut self, visits: Vec<(Shared, bool)>) -> Result<(), Wrong> {
        for (visit, ended) in visits {
            if !visit.borrow().recorded && !visit.borrow().stocking {
                continue;
            }
            write(&self.store, &visit, ended).map_err(troubled)?;
            let visit = visit.borrow();
            let Some(number) = visit.number.filter(|_| !visit.stocking) else { continue };
            self.stars.retain(|(other, _), _| *other != number);
            for name in visit.rows.keys().map(|row| row.name.clone()).collect::<BTreeSet<_>>() {
                let was = self.store.stack_was_in(number, &visit.seller, visit.server.as_deref(), &name).map_err(troubled)?;
                self.stars.insert((number, name), was.map_or(Field::Null, Field::Real));
            }
        }
        Ok(())
    }

    /// The tables that are others than after the step before, each with all its rows, the row's own number first.
    fn changed(&mut self) -> Result<Object, Wrong> {
        let mut now = self.store.tables().map_err(troubled)?;
        for row in now.get_mut("listings").into_iter().flatten() {
            let is_stack = row.get(ID).and_then(Field::whole).is_some_and(|id| crate::stacks::whole_stack(Some(id)));
            if !is_stack || row.get(WAS).is_none_or(Field::is_null) {
                continue;
            }
            let (Some(visit), Some(Json::Text(name))) = (row.get(VISIT).and_then(Field::whole), row.get(NAME).cloned().map(told)) else { continue };
            if let (Some(was), Some(old)) = (row.get_mut(WAS), self.stars.get(&(visit, name))) {
                *was = old.clone();
            }
        }
        let changed = now.iter().filter(|(name, rows)| self.tables.get(*name) != Some(rows));
        let told = changed.map(|(name, rows)| (name.clone(), all(rows.iter().map(|row| all(row.iter().cloned().map(told)))))).collect();
        self.tables = now;
        Ok(told)
    }
}

impl Run {
    pub(super) fn play_written(&mut self, what: &str, step: &Json) -> Result<Object, Wrong> {
        let mut its = self.store.take().ok_or("a run without a store")?;
        let found = self.played_written(&mut its, what, step);
        self.store = Some(its);
        found
    }

    fn played_written(&mut self, its: &mut Written, what: &str, step: &Json) -> Result<Object, Wrong> {
        let now = number(step, "now")?;
        its.clock.set(now);
        let Its::Visits(visits) = &mut self.its else { return Err("a run that writes has visits".into()) };
        let mut gave = Object::new();
        match what {
            "begin" => {
                if truth(step, "goodbye")? {
                    let look = its.looks.end();
                    its.write(visits.open.clone().map(|open| (open, true)).into_iter().collect())?;
                    look.map_or(Ok(()), |look| its.store.write_look(&mut look.borrow_mut())).map_err(troubled)?;
                }
                (*visits, its.looks) = (Visits::default(), Looks::default());
                its.store.run("update visits set finished = 1 where finished = 0").map_err(troubled)?;
                let stocked = its.store.tables().map_err(troubled)?.remove("stocked").unwrap_or_default();
                let shop = |row: Vec<Field>| {
                    let mut row = row.into_iter().skip(1).map(told);
                    Some((text_of(&row.next()?)?, text_of(&row.next()?)))
                };
                visits.told(stocked.into_iter().filter_map(shop), now);
                if truth(step, "theirs")? {
                    its.store.pretend(0, HashMap::new(), Vec::new(), HashSet::new());
                }
            }
            "see" => {
                let (value, context) = (field(step, "value")?, context_of(field(step, "context")?));
                let (look, picture) = (value.object().map(|_| Look::of(value)), step.get("picture").and_then(Json::number));
                let unnamed = its.looks.see(look.as_ref(), &context, now, picture);
                visits.parted = field(step, "parted")?.truth();
                let store = &its.store;
                let out = visits.see(look.as_ref(), &context, now, picture, &|seller| store.worlds_of(seller).unwrap_or_default());
                its.write(out.iter().map(|(visit, ended)| (Rc::clone(visit), *ended)).collect())?;
                unnamed.map_or(Ok(()), |look| its.store.write_look(&mut look.borrow_mut())).map_err(troubled)?;
                let open = visits.open.clone();
                let out: Vec<Json> = out.iter().map(|(visit, ended)| all([whole(self.number(visit)), (*ended).into()])).collect();
                let open = open.map_or(Json::Null, |open| whole(self.number(&open)));
                gave = gave.with("out", out).with("open", open);
            }
            _ => {
                let placed = visits.place(field(step, "server")?.text(), field(step, "channel")?.whole().ok_or("no channel")?, number(step, "since")?);
                let placed: Vec<_> = placed.iter().map(|visit| (visit.borrow().number, visit.borrow().channel)).collect();
                its.store.place(&placed).map_err(troubled)?;
            }
        }
        Ok(gave.with("tables", its.changed()?))
    }
}
