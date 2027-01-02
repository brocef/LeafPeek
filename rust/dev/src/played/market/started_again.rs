//! LeafPeek starts while the database has records already. Two closed books had these situations alone, `market-together` and `market-held`, where another LeafPeek or a
//! lock was in the way. Here one plugin is alone with its database, ends, and begins anew on what it wrote: what it knew of the own shop is then only what the
//! database says.

use types::{Json, Object};

use super::evening::{Evening, Offer, START, Scene, Shop, own, shop};
use crate::played::Run;
use crate::played::playing::DATABASE;

const STARS: &str = "Kumbi Throwing Stars";

/// How a plugin stops.
#[derive(Clone, Copy, PartialEq)]
enum Stops {
    WithAGoodbye,
    /// Its program is gone, so it writes nothing more.
    AtOnce,
}

fn starts_again(one: &mut Evening, how: Stops) {
    if how == Stops::WithAGoodbye {
        one.writing.message(types::protocol::send::goodbye());
    }
    one.hello();
}

fn seen(one: &mut Evening, seconds: f64, shop: Shop) {
    one.watch(seconds, &Scene { shop: Some(shop), ..Scene::default() });
}

/// What sold before the first look at the open shop is no sale that LeafPeek saw. What sells afterwards is one.
fn stocked_before(what: &str, own_open: Option<bool>, how: Stops) -> Run {
    let mut one = Evening::new(format!("started again: the own shop was being stocked before, and then {what}"));
    let open = |rows: &[Offer]| Shop { own_open, ..own(true, rows) };
    seen(&mut one, 3.0, own(false, &[("Garnet", 760, 10, 1), ("Opal", 90, 5, 1)]));
    starts_again(&mut one, how);
    seen(&mut one, 3.0, open(&[("Garnet", 760, 4, 1), ("Opal", 90, 5, 1)]));
    seen(&mut one, 3.0, open(&[("Garnet", 760, 3, 1), ("Opal", 90, 5, 1)]));
    one.nothing();
    one.ends()
}

/// The sale before the end is in the records, and the same rows after the new start make no second one of it.
fn sold_before(what: &str, how: Stops, minutes: f64) -> Run {
    let mut one = Evening::new(format!("started again: the own shop had sold something, and {what}"));
    seen(&mut one, 2.0, own(false, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 12.0, own(true, &[("Garnet", 760, 8, 1)]));
    one.now += minutes * 60.0;
    starts_again(&mut one, how);
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 8, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 7, 1)]));
    one.nothing();
    one.ends()
}

/// The shop is stocked and opened a second time: what it sold in the first time is no sale of the second.
fn opened_again() -> Run {
    let mut one = Evening::new("started again: the own shop is stocked and opened once more");
    seen(&mut one, 2.0, own(false, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 12.0, own(true, &[("Garnet", 760, 8, 1)]));
    starts_again(&mut one, Stops::WithAGoodbye);
    seen(&mut one, 2.0, own(false, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 10, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 9, 1)]));
    one.nothing();
    one.ends()
}

/// The plugin ends just after the opening, before any row was read: the record that it began is no empty shop.
fn just_begun() -> Run {
    let mut one = Evening::new("started again: the own shop had just opened, and no row was read yet");
    let rows = [("Garnet", 760, 10, 1), ("Opal", 90, 5, 1)];
    seen(&mut one, 2.0, own(false, &rows));
    seen(&mut one, 0.5, Shop { unread: vec![0, 1], ..own(true, &rows) });
    starts_again(&mut one, Stops::WithAGoodbye);
    seen(&mut one, 3.0, own(true, &rows));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 9, 1), ("Opal", 90, 5, 1)]));
    one.nothing();
    one.ends()
}

/// A stack of the second page sells out and is written. After the new start that page is looked at late, and it still counts once.
fn on_another_page(what: &str, last: Offer) -> Run {
    let mut one = Evening::new(format!("started again: {what} of the second page had sold before a late look at it"));
    let first: [Offer; 5] = [("Garnet", 760, 10, 1), ("Opal", 90, 5, 1), ("Topaz", 300, 2, 1), ("Pearl", 400, 3, 1), ("Leaf", 70, 9, 1)];
    let gone = (last.0, last.1, 0, last.3);
    let on = |open, page, rows: &[Offer]| Shop { page: (page, 2), ..own(open, rows) };
    seen(&mut one, 2.0, on(false, 0, &first));
    seen(&mut one, 2.0, on(false, 1, &[last]));
    seen(&mut one, 2.0, on(true, 0, &first));
    seen(&mut one, 3.0, on(true, 1, &[last]));
    seen(&mut one, 12.0, on(true, 1, &[gone]));
    starts_again(&mut one, Stops::WithAGoodbye);
    seen(&mut one, 12.0, on(true, 0, &first));
    seen(&mut one, 3.0, on(true, 1, &[gone]));
    one.nothing();
    one.ends()
}

/// The tables of the first LeafPeek, without what came later: no column says whose shop it was, and no table keeps places, openings or checks.
fn of_an_older_version() -> Run {
    let schema = [
        "create table visits (id integer primary key, seller text not null, server text, channel integer, map text, title text, started real not null, seen real not null, finished integer not null)",
        "create table listings (visit integer not null, name text not null, item_id integer, category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null, rows integer not null, was real)",
        "create table sales (visit integer not null, name text not null, item_id integer, category text, each real not null, items integer not null, time real not null)",
    ];
    const DAY: f64 = 86_400.0;
    let visit = |number: i64, seller: &str, title: &str, days: f64| -> Json {
        let seen = START - days * DAY;
        [number.into(), number.into(), seller.into(), "Windia".into(), 1.into(), "Free Market <1>".into(), title.into(), (seen - 30.0).into(), seen.into(), 1.into()]
            .into_iter()
            .collect()
    };
    let listing = |number: i64, visit: i64, name: &str, price: i64, count: i64| -> Json {
        [number.into(), visit.into(), name.into(), Json::Null, "etc".into(), price.into(), 1.into(), count.into(), 0.into(), 1.into(), Json::Null].into_iter().collect()
    };
    let sale: Json = [1.into(), 1.into(), "Garnet".into(), Json::Null, "etc".into(), 800.0.into(), 2.into(), (START - 2.0 * DAY).into()].into_iter().collect();
    let rows = Object::new()
        .with("visits", vec![visit(1, "SellerA", "Wares", 2.0), visit(2, "HeroA", "My wares", 1.0)])
        .with("listings", vec![listing(1, 1, "Garnet", 800, 10), listing(2, 1, "Opal", 100, 3), listing(3, 2, "Garnet", 760, 10)])
        .with("sales", vec![sale]);
    let database = Object::new().with("schema", schema.to_vec()).with("rows", rows);
    let mut one = Evening::start("started again: on the records of the first LeafPeek");
    one.writing.beside().laid.set(DATABASE, Object::new().with("database", database));
    one.hello();
    one.visit(shop("Wares", Some("SellerA"), &[("Garnet", 800, 7, 1), ("Opal", 100, 3, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 9, 1)]));
    seen(&mut one, 3.0, own(true, &[("Garnet", 760, 8, 1)]));
    one.nothing();
    one.searches("Garnet");
    one.ends()
}

pub fn runs() -> Vec<Run> {
    vec![
        stocked_before("is seen open", Some(true), Stops::WithAGoodbye),
        stocked_before("its button is covered", None, Stops::WithAGoodbye),
        stocked_before("is seen open after the program had gone", Some(true), Stops::AtOnce),
        sold_before("is still open", Stops::WithAGoodbye, 0.0),
        sold_before("is still open after the program had gone", Stops::AtOnce, 0.0),
        sold_before("is looked at again after 2 hours", Stops::WithAGoodbye, 120.0),
        opened_again(),
        just_begun(),
        on_another_page("a stack", ("Lupin Doll", 130, 4, 1)),
        on_another_page("a set of throwing stars", (STARS, 1_000, 1, 500)),
        of_an_older_version(),
    ]
}
