//! Plays the steps of the answer book of the store, the prices and the page (`tools/answers_market_store.py`, which tells its form) and says what they gave.

use std::cell::Cell;
use std::collections::HashSet;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;

use files::{Files, Memory};
use plugin::Given;
use reader::tables::equipment;
use rusqlite::Connection;
use rusqlite::types::Value as Stored;
use types::{Json, Object};

use super::{Wrong, all, check, field, group, list, number, page_at, row, stats, text_of, told_check, told_earlier, told_group, told_held, told_kind, told_row, truth};
use crate::db::{Answer, Trouble};
use crate::field::Field;
use crate::page::{Action, NoShop, Page, Place, Shop, ShopRow, Told, Whose, Why};
use crate::prices::{self, Beside, Few, FewPrices, InFull, Line, ListedLine, MarketValue, OwnLast, Pieces, Values, What};
use crate::scrolling::{self, Choice, Cost, Made};
use crate::shops::LeftOut;
use crate::store::{CheckedListing, Closed, Listing, OpenError, Outside, SoldPiece, Store, USUAL_WAIT};
use crate::verdict::{self, Described, Judgement, Limits, Used, Verdict};
use crate::visit::Visit;
use crate::visits::Record;

/// A store and its pages, while a run is played.
#[derive(Debug)]
pub struct Run {
    clock: Rc<Cell<f64>>,
    store: Rc<Store>,
    pages: Vec<Page>,
    read_only: bool,
}

fn refused(error: impl std::fmt::Display) -> Wrong {
    format!("the book's database cannot be made: {error}")
}

fn stored(of: &Json) -> Stored {
    match of {
        Json::Whole(number) => Stored::Integer(*number),
        Json::Text(text) => Stored::Text(text.clone()),
        _ => of.number().map_or(Stored::Null, Stored::Real),
    }
}

/// Takes away and adds these rows, each with its rowid first.
fn change(db: &Connection, table: &str, gone: &[Json], new: &[Json]) -> Result<(), Wrong> {
    for row in gone {
        let id = row.list().and_then(|row| row.first()?.whole()).ok_or("a row without a number")?;
        db.execute(&format!("delete from \"{table}\" where rowid = ?"), [id]).map_err(refused)?;
    }
    let columns = db.prepare(&format!("select * from \"{table}\"")).map_err(refused)?.column_names().map(|name| format!("\"{name}\"")).collect::<Vec<_>>();
    let insert = format!("insert into \"{table}\" (rowid, {}) values (?{})", columns.join(", "), ", ?".repeat(columns.len()));
    for row in new {
        let values: Vec<Stored> = row.list().ok_or("a row that is no list")?.iter().map(stored).collect();
        db.execute(&insert, rusqlite::params_from_iter(values)).map_err(refused)?;
    }
    Ok(())
}

fn fill(db: &Connection, database: &Json) -> Result<(), Wrong> {
    for sql in list(database, "schema")? {
        db.execute_batch(sql.text().ok_or("a statement that is no text")?).map_err(refused)?;
    }
    for (table, rows) in field(database, "rows")?.object().ok_or("rows that are no object")?.iter() {
        change(db, table, &[], rows.list().unwrap_or_default())?;
    }
    Ok(())
}

/// Writes a book's database to a new file.
pub fn make(path: &Path, database: &Json) -> Result<(), Wrong> {
    let db = Connection::open(path).map_err(refused)?;
    db.execute_batch("pragma foreign_keys = off").map_err(refused)?;
    fill(&db, database)?;
    db.close().map_err(|(_, error)| refused(error))
}

impl Run {
    /// `folder`: for the files of a store that is opened for reading alone.
    pub fn new(head: &Json, folder: &Path) -> Result<Self, Wrong> {
        let clock = Rc::new(Cell::new(0.0));
        let time = clock.clone();
        let files: Arc<dyn Files> = Arc::new(Memory::new(|| 0.0));
        let outside = Outside::new(Rc::new(move || time.get()), files);
        let read_only = truth(head, "read_only")?;
        let store = if read_only {
            let path = folder.join("only-read.sqlite3");
            let _ = std::fs::remove_file(&path); // of the run before
            make(&path, field(head, "database")?)?;
            Store::read_only(&path, outside).map_err(|error| format!("{error:?}"))?
        } else {
            let db = Connection::open_in_memory().map_err(refused)?;
            db.execute_batch("pragma foreign_keys = off").map_err(refused)?;
            fill(&db, field(head, "database")?)?;
            Store::as_it_is(db, outside).map_err(|error| error.to_string())?
        };
        Ok(Self { clock, store: Rc::new(store), pages: Vec::new(), read_only })
    }

    /// What a step gives; nothing for one that only changes something.
    pub fn play(&mut self, step: &Json) -> Result<Json, Wrong> {
        self.clock.set(number(step, "at")?);
        if let Some(rows) = step.get("rows").and_then(Json::object) {
            if self.read_only {
                return Err("a store that is only read has other rows now".to_owned());
            }
            for (table, rows) in rows.iter() {
                self.store.connection(|db| change(db, table, list(rows, "gone")?, list(rows, "new")?))?;
            }
            return Ok(Json::Null);
        }
        if let Some(wrote) = step.get("wrote") {
            let seller = |(seller, times): (&str, &Json)| Some((seller.to_owned(), times.whole()? as u64));
            let sellers = field(wrote, "sellers")?.object().into_iter().flat_map(Object::iter).filter_map(seller).collect();
            let last = |one: &Json| {
                let [seller, last, names] = one.list()? else { return None };
                Some((text_of(seller)?, last.whole()? as u64, names.list()?.iter().filter_map(text_of).collect()))
            };
            let mine: HashSet<i64> = list(wrote, "mine")?.iter().filter_map(Json::whole).collect();
            self.store.pretend(number(wrote, "changes")? as u64, sellers, list(wrote, "last")?.iter().filter_map(last).collect(), mine);
            self.store.pretend_until(field(wrote, "until")?.text().unwrap_or_default());
            return Ok(Json::Null);
        }
        if let Some(name) = step.get("ask").and_then(Json::text) {
            return Ok(answered(self.ask(name, field(step, "given")?)?));
        }
        self.page(step)
    }

    fn ask(&self, name: &str, given: &Json) -> Result<Answer<Json>, Wrong> {
        let store = &*self.store;
        let text = |name: &str| field(given, name)?.text().ok_or_else(|| format!("{name} is no text"));
        let world = given.get("world").and_then(Json::text);
        let since = || number(given, "since");
        Ok(match name {
            "counts" => store.counts().map(|(visits, rows)| vec![visits, rows].into()),
            "listing_count" => store.listing_count().map(Json::from),
            "last_seen" => store.last_seen().map(Json::from),
            "worlds" => store.worlds().map(texts),
            "worlds_of" => store.worlds_of(text("seller")?).map(texts),
            "newest_world" => store.newest_world().map(Json::from),
            "items" => store.items(since()?).map(|items| all(items.iter().map(told_item))),
            "listings" => {
                let found = match (given.get("name").and_then(Json::text), given.get("newest").and_then(Json::whole)) {
                    (Some(name), _) => store.listings_of(name, since()?, world),
                    (None, Some(newest)) => store.newest_listings(newest, number(given, "offset")? as i64),
                    (None, None) => store.listings_since(since()?),
                };
                found.map(|rows| all(rows.iter().map(|row| told_listing(row).into())))
            }
            "checked_listings" => store.checked_listings(text("name")?, since()?, world).map(|rows| all(rows.iter().map(told_with_checks))),
            "sold" => store.sold(text("name")?, since()?, world).map(|rows| all(rows.iter().map(told_piece))),
            "sales" => store.sales(text("name")?, since()?, world).map(|sales| {
                let sale = |one: &crate::store::Noticed| {
                    Object::new().with("each", one.each).with("items", told_field(&one.items)).with("time", one.time).with("seller", one.seller.as_str())
                };
                all(sales.iter().map(|one| sale(one).into()))
            }),
            "identity" => store.identity(text("name")?).map(|(id, category)| all([told_field(&id), told_field(&category)])),
            "own_listings" => store.own_listings(text("name")?, world).map(|found| {
                found.map_or(Json::Null, |(seen, rows)| {
                    let row =
                        |one: &crate::store::OwnRow| all([told_field(&one.price), told_field(&one.per_bundle), one.sold.into(), one.category.as_str().into(), told_field(&one.id)]);
                    all([seen.into(), all(rows.iter().map(row))])
                })
            }),
            "_had" => store.had(text("seller")?, text("name")?).map(Json::from),
            "previous" => store.previous(&visit(field(given, "visit")?)?).map(|found| found.as_ref().map_or(Json::Null, told_record)),
            "earlier" => store.earlier(&visit(field(given, "visit")?)?).map(|found| all(found.iter().map(told_earlier))),
            "values" | "low" | "own_last" | "item" | "checked" => self.prices(name, text("name")?, given, world)?,
            _ => return Err(format!("nobody knows how to ask {name}")),
        })
    }

    fn prices(&self, asked: &str, name: &str, given: &Json, world: Option<&str>) -> Result<Answer<Json>, Wrong> {
        let (store, now) = (&*self.store, || number(given, "now"));
        let leave_out = &LeftOut::of(given.get("leave_out").and_then(Json::text), None);
        let days = || number(given, "days").map(|days| days as i64);
        Ok(match asked {
            "values" => prices::values(store, name, now()?, leave_out, days()?, world).map(|found| told_values(&found)),
            "low" => prices::low(store, name, now()?, leave_out, days()?, world).map(|found| told_value(found.as_ref())),
            "own_last" => prices::own_last(store, name, world).map(|found| found.as_ref().map_or(Json::Null, told_own)),
            "item" => prices::item(store, name, now()?, world).map(|found| told_in_full(name, &found)),
            _ => prices::checked(store, name, now()?, world).map(|found| {
                let groups = found.groups.iter().map(|(group, its)| all([told_group(group.clone()), told_pieces(its)]));
                let history = found.history.iter().map(|(group, its)| all([told_group(group.clone()), all(its.iter().map(told_line))]));
                Object::new().with("groups", all(groups)).with("history", all(history)).into()
            }),
        })
    }

    fn page(&mut self, step: &Json) -> Result<Json, Wrong> {
        let which = number(step, "page")? as usize;
        if step.get("new").is_some() {
            let time = self.clock.clone();
            self.pages.push(Page::new(self.store.clone(), Rc::new(move || time.get())));
            return Ok(Json::Null);
        }
        let page = self.pages.get_mut(which).ok_or("a page that was not made")?;
        page.world = step.get("world").and_then(text_of);
        page.assumed = truth(step, "assumed")?;
        let (what, given) = (step.get("do").and_then(Json::text).unwrap_or_default(), field(step, "given")?);
        let text = |name: &str| field(given, name)?.text().map(str::to_owned).ok_or_else(|| format!("{name} is no text"));
        let offset = || number(given, "first").map(|first| Given::Offset(first as i64));
        let (action, with) = match what {
            "parts" | "card" => return draw(page, what, given),
            "search" => (Action::Search, Given::Text(text("text")?)),
            "everything" => (Action::Everything, Given::Click),
            "choose" => (Action::Choose, Given::Choice(text("kind")?)),
            "items_page" => (Action::ItemsPage, offset()?),
            "newest_page" => (Action::NewestPage, offset()?),
            "unfold" => (Action::Unfold(text("key")?), Given::Click),
            "set_to" => (Action::SetTo { place: place(field(given, "where")?)?, group: group(field(given, "group")?), key: text("key")? }, Given::Click),
            _ => return Err(format!("nobody knows how to {what} on a page")),
        };
        page.act(action, with);
        Ok(Json::Null)
    }
}

fn draw(page: &mut Page, what: &str, given: &Json) -> Result<Json, Wrong> {
    let texts = |name: &str| Ok::<Vec<String>, Wrong>(list(given, name)?.iter().filter_map(text_of).collect());
    let (good, bad, shop) = (number(given, "good")? as i64, number(given, "bad")? as i64, shop(field(given, "shop")?)?);
    let found = if what == "card" {
        page.card(shop.as_ref(), &texts("problems")?, good, bad)
    } else {
        let told = Told { problems: texts("problems")?, shop, verdict: given.get("verdict").and_then(text_of), under: texts("under")? };
        page.parts(&told, good, bad)
    };
    Ok(answered(found.map(|parts| all(parts.iter().map(|part| part.message().into())))))
}

fn answered(found: Answer<Json>) -> Json {
    match found {
        Ok(found) => found,
        Err(trouble) => Object::new().with("raises", if trouble.is_refusal() { "refused" } else { "broken" }).into(),
    }
}

// --- Out of the book ---

fn visit(of: &Json) -> Result<Visit, Wrong> {
    let mut found = Visit::new(field(of, "seller")?.text().unwrap_or_default(), number(of, "started")?);
    found.title = of.get("title").and_then(text_of).unwrap_or_default();
    found.server = of.get("server").and_then(text_of);
    found.map = of.get("map").and_then(text_of);
    found.seen = number(of, "seen")?;
    found.number = of.get("number").and_then(Json::whole);
    Ok(found)
}

fn what(of: &Json) -> Option<What> {
    match of.text()? {
        "sold" => Some(What::Sold),
        "listed" => Some(What::Listed),
        _ => None,
    }
}

fn value(of: &Json) -> Option<MarketValue> {
    let [price, how, kind, seen] = of.list()? else { return None };
    Some(MarketValue { price: price.number()?, how: text_of(how)?, what: what(kind)?, seen: seen.number() })
}

fn few(of: &Json) -> Option<Few> {
    let [prices, kind, seen] = of.list()? else { return None };
    Some(Few { prices: prices.list()?.iter().filter_map(Json::number).collect(), what: what(kind)?, seen: seen.number() })
}

fn both<'a>(of: &'a Json, name: &str) -> Result<(&'a Json, &'a Json), Wrong> {
    match list(of, name)? {
        [sold, listed] => Ok((sold, listed)),
        _ => Err(format!("{name} is no pair")),
    }
}

fn few_prices(of: &Json) -> Result<FewPrices, Wrong> {
    let (sold, listed) = both(of, "few")?;
    Ok(FewPrices { sold: few(sold), listed: few(listed) })
}

fn why(of: &Json) -> Option<Why> {
    Some(match of.text()? {
        "several" => Why::Several,
        "check" => Why::Check,
        "kept" => Why::Kept,
        "unfit" => Why::Unfit,
        "alone" => Why::Alone,
        "few" => Why::Few,
        "unread" => Why::Unread,
        _ => return None,
    })
}

fn shop(of: &Json) -> Result<Option<Shop>, Wrong> {
    if of.is_null() {
        return Ok(None);
    }
    let shown = |one: &Json| -> Result<Option<ShopRow>, Wrong> {
        if one.is_null() {
            return Ok(None);
        }
        let whole = |name: &str| one.get(name).and_then(Json::whole);
        Ok(Some(ShopRow {
            row: row(field(one, "row")?).ok_or("a row of the shop that is none")?,
            covered: whole("covered"),
            sold: value(field(one, "sold")?),
            listed: value(field(one, "listed")?),
            npc: None,
            few: few_prices(one)?,
            why: why(field(one, "why")?).ok_or("a reason that nobody knows")?,
            check: one.get("check").map(check),
            slot: whole("slot"),
            page: one.get("page").and_then(page_at),
            place: whole("place").ok_or("a row without a place")?,
        }))
    };
    Ok(Some(Shop {
        open: truth(of, "open")?,
        why: match of.get("why").and_then(Json::text) {
            Some("none in sight") => Some(NoShop::NoneInSight),
            Some("seller not read") => Some(NoShop::SellerNotRead),
            _ => None,
        },
        advice: None, // nor this
        seller: of.get("seller").and_then(text_of),
        title: of.get("title").and_then(text_of).unwrap_or_default(),
        own: field(of, "own")?.truth().unwrap_or(false),
        npc_prices: false, // version 0.3 did not know them
        days: number(of, "days")? as i64,
        rows: list(of, "rows")?.iter().map(shown).collect::<Result<_, _>>()?,
        list: number(of, "list")? as i64,
    }))
}

fn place(of: &Json) -> Result<Place, Wrong> {
    if let Some(name) = text_of(of) {
        return Ok(Place::Item(name));
    }
    let Some([whose, name, place]) = of.list() else { return Err("a place that is none".to_owned()) };
    let whose = whose.whole().map(Whose::List).or_else(|| text_of(whose).map(Whose::Seller)).ok_or("a shop that is nobody's")?;
    Ok(Place::Row { whose, name: text_of(name).unwrap_or_default(), place: text_of(place).unwrap_or_default() })
}

fn read_field(of: &Json) -> Field {
    match stored(of) {
        Stored::Integer(number) => Field::Int(number),
        Stored::Real(number) => Field::Real(number),
        Stored::Text(text) => Field::Text(text),
        Stored::Null | Stored::Blob(_) => Field::Null,
    }
}

// --- In Python's form ---

fn texts(them: impl IntoIterator<Item = String>) -> Json {
    all(them.into_iter().map(Json::from))
}

fn told_field(field: &Field) -> Json {
    match field {
        Field::Null => Json::Null,
        Field::Int(number) => (*number).into(),
        Field::Real(number) => (*number).into(),
        Field::Text(text) => text.as_str().into(),
    }
}

fn told_item(item: &crate::store::Item) -> Json {
    let found = Object::new().with("name", item.name.as_str()).with("id", told_field(&item.id)).with("category", told_field(&item.category));
    found.with("seen", item.seen).with("listings", item.listings).into()
}

fn told_listing(row: &Listing) -> Object {
    Object::new()
        .with("name", row.name.as_str())
        .with("id", told_field(&row.id))
        .with("category", row.category.clone())
        .with("price", told_field(&row.price))
        .with("per_bundle", told_field(&row.per_bundle))
        .with("count", told_field(&row.count))
        .with("sold", row.sold)
        .with("rows", row.rows)
        .with("was", row.was)
        .with("visit", row.visit)
        .with("seller", row.seller.clone().unwrap_or_default())
        .with("title", row.title.clone())
        .with("server", row.server.clone())
        .with("channel", told_field(&row.channel))
        .with("map", row.map.clone())
        .with("time", row.time)
        .with("own", row.own)
        .with("each", row.each)
}

fn told_with_checks(one: &CheckedListing) -> Json {
    let checks = one.checks.iter().map(|(check, slot)| all([told_check(check), (*slot).into()]));
    told_listing(&one.listing).with("checks", all(checks)).with("alike", one.alike).into()
}

fn told_piece(one: &SoldPiece) -> Json {
    Object::new()
        .with("visit", one.visit)
        .with("time", one.time)
        .with("seller", one.seller.as_str())
        .with("server", one.server.clone())
        .with("title", one.title.clone())
        .with("channel", told_field(&one.channel))
        .with("map", one.map.clone())
        .with("own", one.own)
        .with("price", one.price)
        .with("per_bundle", one.per_bundle)
        .with("each", one.each)
        .with("rows", one.rows)
        .with("check", told_held(one.check.as_ref()))
        .into()
}

fn told_line(line: &Line) -> Json {
    told_listing(&line.row).with("check", told_held(line.check.as_ref())).with("slot", line.slot).into()
}

/// What was sold has fewer fields in Python.
fn told_sold_line(line: &Line) -> Json {
    let row = told_listing(&line.row);
    let names = ["visit", "time", "seller", "server", "title", "channel", "map", "own", "price", "per_bundle", "each", "rows"];
    let mut found = Object::new();
    for name in names {
        found.set(name, row.get(name).cloned().unwrap_or(Json::Null));
    }
    found.with("check", told_held(line.check.as_ref())).into()
}

fn told_pieces(pieces: &Pieces) -> Json {
    Object::new().with("sold", all(pieces.sold.iter().map(told_sold_line))).with("listed", all(pieces.listed.iter().map(told_line))).into()
}

fn told_record(record: &Record) -> Json {
    let place = |place: &crate::slot_sales::Place| all(told_kind(&place.kind).into_iter().chain([place.count.into(), place.sold.into(), place.whole.into()]));
    let places = record.sight.places.iter().map(|(at, its)| all([(*at).into(), its.as_ref().map_or(Json::Null, place)]));
    Object::new()
        .with("rows", all(record.rows.iter().map(|(row, times)| all([told_row(row), times.into()]))))
        .with("places", all(places))
        .with("pages", record.sight.pages)
        .with("by_places", record.by_places)
        .into()
}

fn told_value(value: Option<&MarketValue>) -> Json {
    value.map_or(Json::Null, |value| all([value.price.into(), value.how.as_str().into(), value.what.word().into(), value.seen.into()]))
}

fn told_values(values: &Values) -> Json {
    all([told_value(values.sold.as_ref()), told_value(values.listed.as_ref())])
}

fn told_own(last: &OwnLast) -> Json {
    let (low, high) = last.prices.map_or((None, None), |(low, high)| (Some(low), Some(high)));
    all([low.into(), high.into(), last.bundle.map(|(price, size)| vec![price, size]).into(), last.time.into()])
}

fn told_points(points: &[prices::Point]) -> Json {
    all(points.iter().map(|(time, price)| vec![*time, *price].into()))
}

fn told_in_full(name: &str, found: &InFull) -> Json {
    let summary = &found.summary;
    let told = Object::new()
        .with("sold", told_value(summary.values.sold.as_ref()))
        .with("listed", told_value(summary.values.listed.as_ref()))
        .with("average_sold", summary.average_sold)
        .with("average_listed", summary.average_listed)
        .with("lowest_listed", summary.lowest_listed)
        .with("highest_listed", summary.highest_listed)
        .with("seen_sold", summary.seen_sold)
        .with("seen_listed", summary.seen_listed);
    let line = |one: &ListedLine| {
        let row = told_listing(&one.line.row);
        let mut found = Object::new();
        for name in ["id", "time", "seller", "title", "map", "channel", "count", "per_bundle", "each", "was", "own", "rows"] {
            found.set(name, row.get(name).cloned().unwrap_or(Json::Null));
        }
        found.with("check", told_held(one.line.check.as_ref())).with("slot", one.line.slot).with("vs_sold", one.against_sold).into()
    };
    Object::new()
        .with("name", name)
        .with("id", told_field(&found.id))
        .with("category", told_field(&found.category))
        .with("several_items", found.several_items)
        .with("summary", told)
        .with("listings", all(found.listings.iter().map(line)))
        .with("history", Object::new().with("listed", told_points(&found.history.listed)).with("sold", told_points(&found.history.sold)))
        .into()
}

// --- Functions of plain values ---

fn told_cost(cost: &Cost) -> Json {
    Object::new().with("expected", cost.expected).with("first", cost.first.clone()).into()
}

fn told_made(made: &Made) -> Json {
    match made {
        Made::Cost(cost) => told_cost(cost),
        Made::Unreachable => "Unreachable".into(),
        Made::TooMany => "TooMany".into(),
    }
}

fn told_used(used: &[Used]) -> Json {
    all(used.iter().map(|(name, value, counted)| all([name.as_str().into(), told_value(value.as_ref()), (*counted).into()])))
}

fn told_verdict(found: &Verdict) -> Json {
    let of = |kind: &str| Object::new().with("kind", kind);
    let told = match found {
        Verdict::Priced(one) => {
            let judgement = one.judgement.map(|judgement| match judgement {
                Judgement::More => "more",
                Judgement::Less => "less",
                Judgement::About => "about",
            });
            of("Priced")
                .with("figure", told_cost(&one.figure))
                .with("lucky", told_made(&one.lucky))
                .with("unlucky", told_made(&one.unlucky))
                .with("clean", told_value(Some(&one.clean)))
                .with("asking", one.asking)
                .with("percent", one.percent)
                .with("judgement", judgement)
                .with("chaos_left_out", one.chaos_left_out)
                .with("wanted", all(one.wanted.iter().map(|(stat, amount)| all([stat.as_str().into(), (*amount).into()]))))
                .with("ends", all([one.ends.0.clone().into(), one.ends.1.clone().into()]))
                .with("range", verdict::range_text(one))
                .with("used", told_used(&one.used))
        }
        Verdict::Missing { names, used } => of("Missing").with("used", told_used(used)).with("names", texts(names.clone())),
        Verdict::CannotMake { why, lucky } => of("CannotMake").with("why", *why).with("lucky", lucky.as_ref().map_or(Json::Null, told_cost)),
        Verdict::TooMany => of("TooMany"),
        Verdict::Unmatched(why) => of("Unmatched").with("why", *why),
        Verdict::Clean => of("Clean"),
    };
    let lines = [12, 38, 200].map(|width| texts(verdict::lines(found, width)));
    told.with("lines", all(lines)).with("sentence", all([0, 3].map(|improved| verdict::sentence("Hat", improved, found).into()))).into()
}

fn judged(given: &Json) -> Result<Answer<Json>, Wrong> {
    let text = |name: &str| given.get(name).and_then(Json::text);
    let whole = |name: &str| given.get(name).and_then(Json::whole);
    let price = |which: &'static str| move |name: &str| Ok(given.get(which).and_then(|prices| value(prices.get(name)?)));
    let stats = stats(field(given, "stats")?).ok_or("stats that are none")?;
    let described = Described {
        name: text("name").ok_or("no name")?,
        gender: text("gender"),
        type_shown: text("type"),
        improved: whole("improved"),
        stats: &stats,
        enhancements: whole("enhancements").ok_or("no enhancements")?,
        record: whole("record").and_then(|id| equipment::by_id(u32::try_from(id).ok()?)),
    };
    let limits = Limits { good: whole("good").ok_or("no good")?, bad: whole("bad").ok_or("no bad")? };
    Ok(verdict::judge(described, given.get("asking").and_then(Json::number), price("scrolls"), price("clean"), limits).map(|found| told_verdict(&found)))
}

fn choices(of: &Json) -> Option<Vec<Choice>> {
    let choice = |one: &Json| {
        let [name, price, success, destroy, adds] = one.list()? else { return None };
        let adds = adds.list()?.iter().filter_map(Json::whole).collect();
        Some(Choice { name: text_of(name)?, price: price.number()?, success: success.number()?, destroy: destroy.number()?, adds })
    };
    of.list()?.iter().map(choice).collect()
}

/// The answer of a function that takes plain values.
pub fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    let numbers = |name: &str| Ok::<Vec<f64>, Wrong>(list(given, name)?.iter().filter_map(Json::number).collect());
    let n = || number(given, "n");
    let now = given.get("now").and_then(Json::number);
    Ok(answered(match name {
        "judge" => judged(given)?,
        "cost" | "reachable" => {
            let choices = choices(field(given, "choices")?).ok_or("choices that are none")?;
            let target: Vec<i64> = list(given, "target")?.iter().filter_map(Json::whole).collect();
            let slots = number(given, "slots")? as i64;
            if name == "reachable" {
                Ok(scrolling::reachable(&choices, &target, slots).into())
            } else {
                scrolling::cost(number(given, "clean")?, &choices, &target, slots).map(|made| told_made(&made))
            }
        }
        "money" => Ok(prices::money(n()?).into()),
        "brief" => Ok(prices::brief(n()?).into()),
        "mesos" => Ok(verdict::money(n()?).into()),
        "percent" => Ok(prices::percent(number(given, "each")?, number(given, "market")?).into()),
        "middle" => prices::middle(numbers("prices")?).map(Json::from),
        "mean" => Ok(prices::mean(numbers("prices")?).into()),
        "bundle_words" => Ok(prices::bundle_words(&read_field(field(given, "price")?), &read_field(field(given, "size")?), field(given, "item")?.whole()).into()),
        "value_words" => {
            let (sold, listed) = both(given, "values")?;
            let row = Beside {
                each: number(given, "each")?,
                bundled: truth(given, "bundled")?,
                own: truth(given, "own")?,
                sold: truth(given, "sold")?,
                now,
                read: truth(given, "read")?,
            };
            let words = prices::value_words(row, &Values { sold: value(sold), listed: value(listed) }, &few_prices(given)?);
            Ok(all([words.beside, words.both, words.one, words.shared].map(texts)))
        }
        "own_words" => {
            let last = numbers("last")?;
            let [low, high, time] = last[..] else { return Err("a last price that is none".to_owned()) };
            Ok(texts(prices::own_words(&OwnLast { prices: Some((low, high)), bundle: None, time }, now.unwrap_or(0.0), truth(given, "each")?)))
        }
        "average_words" => Ok(texts(prices::average_words(&value(field(given, "value")?).ok_or("a value that is none")?, now.unwrap_or(0.0)))),
        _ => return Err(format!("nobody knows the function {name}")),
    }))
}

// --- Files that are opened ---

fn closed(why: Closed, path: &Path) -> Json {
    let (kind, said) = match why {
        Closed::Missing(said) => ("Missing", said),
        Closed::Damaged(said) => ("Damaged", said),
        Closed::NotRollbackMode(said) => ("NotRollbackMode", said),
        Closed::NeedsRecovery(said) => ("NeedsRecovery", said),
        Closed::Unreadable(said) => ("OSError", said),
        Closed::Refused(trouble) => ("OperationalError", trouble.to_string()),
    };
    all([kind.into(), said.replace(&path.display().to_string(), "PATH").into()])
}

/// What becomes of a file with these bytes when it is opened for reading alone, and what `Store::opened` then says and makes of it.
pub fn opening(data: &[u8], folder: &Path, files: Arc<dyn Files>) -> Result<(Json, Json), Wrong> {
    let said = |error: std::io::Error| error.to_string();
    let _ = files.remove_all(folder); // of the file before
    files.make_folders(folder).map_err(said)?;
    let path: PathBuf = folder.join("scans.sqlite3");
    files.write(&path, data).map_err(said)?;
    let outside = Outside::new(Rc::new(|| 0.0), files.clone());
    let only_read = match Store::read_only(&path, outside.clone()) {
        Ok(store) => answered(store.counts().map(|(visits, rows)| vec![visits, rows].into())),
        Err(why) => closed(why, &path),
    };
    let (store, notice) = Store::opened(&path, USUAL_WAIT, outside).map_err(|error| match error {
        OpenError::Damaged(why) => why,
        OpenError::Refused(trouble) => trouble.to_string(),
    })?;
    let told = |trouble: Trouble| trouble.to_string();
    let tables = store.tables().map_err(told)?;
    let mut found = Object::new();
    for (table, rows) in tables.iter().filter(|(table, _)| !super::is_of_looks(table)) {
        found.set(table.as_str(), all(rows.iter().map(|row| all(row.iter().map(told_field)))));
    }
    let answer = Object::new()
        .with("notice", notice)
        .with("until", store.until())
        .with("stocked", super::sorted(store.stocked().into_iter().map(|(seller, server)| all([seller.into(), server.into()]))))
        .with("tables", found)
        .with(
            "schema",
            store.schema().map(|made| all(made.into_iter().filter(|[_, name, _]| !super::is_of_looks(name)).map(|one| all(one.into_iter().map(Json::from))))).map_err(told)?,
        )
        .with("files", files.list(folder).map_err(said)?.len() as i64);
    store.close();
    Ok((only_read, answer.into()))
}
