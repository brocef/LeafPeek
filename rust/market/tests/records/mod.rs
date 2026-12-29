//! What the tests of shops without a seller share: records written straight into a store.
#![allow(clippy::unwrap_used, dead_code)]

use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use leafpeek_market::looks::OneLook;
use leafpeek_market::rows::Row;
use leafpeek_market::store::{Outside, Store};
use leafpeek_market::visit::Visit;

pub const NOW: f64 = 1_790_000_000.0;
pub const ME: &str = "Hero A";

/// An item, its price, and whether it is sold.
pub type Priced<'a> = (&'a str, i64, bool);

pub fn row((name, price, sold): Priced) -> Row {
    Row { name: name.into(), id: None, category: "Etc".into(), price, per_bundle: 1, count: i64::from(!sold), sold }
}

pub fn outside() -> Outside {
    Outside::new(Rc::new(|| NOW), Arc::new(Disk))
}

pub fn store() -> Store {
    Store::in_memory(outside()).map_err(|error| format!("{error:?}")).unwrap()
}

/// So many seconds before now.
pub fn visit(seller: &str, title: &str, ago: f64, rows: &[Priced]) -> Visit {
    let mut visit = Visit::new(seller, NOW - ago);
    (visit.title, visit.player) = (title.to_owned(), Some(ME.to_owned()));
    rows.iter().for_each(|one| visit.rows.add(row(*one), 1));
    visit
}

pub fn look(title: &str, ago: f64, rows: &[Priced]) -> OneLook {
    let mut look = OneLook::new(title, NOW - ago);
    rows.iter().for_each(|one| look.rows.add(row(*one), 1));
    look
}

pub fn visited(store: &Store, seller: &str, title: &str, ago: f64, rows: &[Priced]) {
    store.write(&mut visit(seller, title, ago, rows), true, Vec::new(), &Default::default()).unwrap();
}

pub fn looked(store: &Store, title: &str, ago: f64, rows: &[Priced]) {
    store.write_look(&mut look(title, ago, rows)).unwrap();
}
