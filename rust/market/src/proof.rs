//! Plays the steps of the answer book of the visits (`tools/answers_market_visits.py`, which tells its form) and says what they gave, in Python's form.

use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;
use std::sync::Arc;

use types::{Json, Object};

use crate::checks::{Check, Checks, Firm, Key, Known, Picture as Given, Sight as Shows, moves, same_page};
use crate::counts::Counts;
use crate::later::{self, Earlier, Name, Names, Shown};
use crate::pictures::{Change, Picture, Waiting, change, confirmed, news, rows_moved_up};
use crate::rows::{Look, Row, Sale};
use crate::slot_sales::{Kind, Place, Sight, most_sold, sold_between};
use crate::small::{Counted, Small};
use crate::spot::{Page, Spot};
use crate::stocking::{self, Listed, Places};
use crate::visit::Visit;
use crate::visits::{Context, Shared, Visits, compare};

/// What went wrong with a line of the book: it is none, or asks something that is not known here.
pub type Wrong = String;

// --- Out of the book ---

fn field<'a>(of: &'a Json, name: &str) -> Result<&'a Json, Wrong> {
    of.get(name).ok_or_else(|| format!("no {name}"))
}

fn number(of: &Json, name: &str) -> Result<f64, Wrong> {
    field(of, name)?.number().ok_or_else(|| format!("{name} is no number"))
}

fn truth(of: &Json, name: &str) -> Result<bool, Wrong> {
    field(of, name)?.truth().ok_or_else(|| format!("{name} is neither true nor false"))
}

fn list<'a>(of: &'a Json, name: &str) -> Result<&'a [Json], Wrong> {
    field(of, name)?.list().ok_or_else(|| format!("{name} is no list"))
}

fn place(of: &Json, name: &str) -> Result<usize, Wrong> {
    field(of, name)?.whole().and_then(|number| usize::try_from(number).ok()).ok_or_else(|| format!("{name} is no place"))
}

fn text_of(of: &Json) -> Option<String> {
    of.text().map(str::to_owned)
}

fn row(of: &Json) -> Option<Row> {
    let [name, id, category, price, per_bundle, count, sold] = of.list()? else { return None };
    Some(Row {
        name: text_of(name)?,
        id: id.whole(),
        category: text_of(category)?,
        price: price.whole()?,
        per_bundle: per_bundle.whole()?,
        count: count.whole()?,
        sold: sold.truth()?,
    })
}

fn rows(of: &Json) -> Option<Picture> {
    of.list().map(|rows| rows.iter().map(row).collect())
}

fn counted(of: &Json) -> Option<Counted<Row>> {
    let mut found = Counted::default();
    for one in of.list()? {
        let [one, times] = one.list()? else { return None };
        found.set(row(one)?, times.whole()?);
    }
    Some(found)
}

fn page_at(of: &Json) -> Option<Page> {
    match of.text()? {
        "top" => Some(Page::Top),
        "bottom" => Some(Page::Bottom),
        position => position.parse().ok().map(Page::At),
    }
}

fn spot(of: &Json) -> Option<Spot> {
    let [page, row] = of.list()? else { return None };
    Some(Spot { page: page_at(page)?, row: usize::try_from(row.whole()?).ok()? })
}

fn stats(of: &Json) -> Option<Vec<(String, i64, i64)>> {
    let stat = |one: &Json| {
        let [name, total, added] = one.list()? else { return None };
        Some((text_of(name)?, total.whole()?, added.whole()?))
    };
    of.list()?.iter().map(stat).collect()
}

fn check(of: &Json) -> Option<Check> {
    let [name, id, price, per_bundle, its_stats, slots, improved, gender, type_shown, read, sold, ended, at, sold_here] = of.list()? else { return None };
    Some(Check {
        name: text_of(name)?,
        id: id.whole(),
        price: price.whole()?,
        per_bundle: per_bundle.whole()?,
        stats: stats(its_stats)?,
        slots: slots.whole()?,
        improved: improved.whole(),
        gender: text_of(gender),
        type_shown: text_of(type_shown),
        read: read.number()?,
        sold: sold.truth()?,
        ended: ended.number(),
        spot: spot(at),
        sold_here: sold_here.truth()?,
    })
}

fn kind_of(name: &Json, price: &Json, bundle: &Json) -> Option<Kind> {
    // The database gives a price with a fraction, 800.0
    let whole = |of: &Json| of.number().filter(|number| number.fract() == 0.0).map(|number| number as i64);
    Some((text_of(name)?, whole(price)?, whole(bundle)?))
}

fn key(of: &Json) -> Option<Key> {
    let [name, price, bundle, sold] = of.list()? else { return None };
    Some((kind_of(name, price, bundle)?, sold.truth()?))
}

fn names(of: &Json) -> Option<Names> {
    let name = |one: &Json| {
        let [name, price, bundle, read, its_stats, slots] = one.list()? else { return None };
        Some(Name { kind: kind_of(name, price, bundle)?, read: read.number()?, stats: stats(its_stats)?, slots: slots.whole()? })
    };
    of.list()?.iter().map(name).collect()
}

fn earlier(of: &Json) -> Option<Earlier> {
    let slot = |one: &Json| {
        let [slot, what, certain, held] = one.list()? else { return None };
        Some((slot.whole()?, Shown { what: key(what), certain: certain.truth()?, check: check(held) }))
    };
    let listing = |one: &Json| {
        let [name, price, bundle, times] = one.list()? else { return None };
        Some((kind_of(name, price, bundle)?, times.whole()?))
    };
    Some(Earlier {
        slots: of.get("slots")?.list()?.iter().map(slot).collect::<Option<_>>()?,
        loose: of.get("loose")?.list()?.iter().map(check).collect::<Option<_>>()?,
        listings: of.get("listings")?.list()?.iter().map(listing).collect::<Option<_>>()?,
        ended: names(of.get("ended")?)?,
        sold: names(of.get("sold")?)?,
        pages: of.get("pages")?.whole(),
        gives: of.get("gives")?.truth()?,
    })
}

fn sight(of: &Json) -> Option<Sight> {
    let place = |one: &Json| {
        let [name, price, bundle, count, sold, whole] = one.list()? else { return None };
        Some(Place { kind: kind_of(name, price, bundle)?, count: count.whole(), sold: sold.truth()?, whole: whole.truth()? })
    };
    let numbered = |one: &Json| {
        let [at, its] = one.list()? else { return None };
        Some((at.whole()?, place(its)))
    };
    Some(Sight { places: of.get("places")?.list()?.iter().map(numbered).collect::<Option<_>>()?, pages: of.get("pages")?.whole() })
}

fn shops(of: &[Json]) -> Option<Vec<(String, Option<String>)>> {
    let shop = |one: &Json| {
        let [seller, server] = one.list()? else { return None };
        Some((text_of(seller)?, text_of(server)))
    };
    of.iter().map(shop).collect()
}

fn page_of_list(of: &Json) -> Option<stocking::Page> {
    let [first, last, position] = of.list()? else { return None };
    Some(stocking::Page { first: first.truth()?, last: last.truth()?, position: position.whole()? })
}

// --- Into Python's form ---

fn whole(number: usize) -> Json {
    Json::Whole(number as i64)
}

fn all(them: impl IntoIterator<Item = Json>) -> Json {
    them.into_iter().collect()
}

/// A list whose order says nothing, as the book has it: by the texts of its entries.
fn sorted(them: impl IntoIterator<Item = Json>) -> Json {
    let mut them: Vec<Json> = them.into_iter().collect();
    them.sort_by_cached_key(Json::written);
    Json::List(them)
}

fn told_text(text: Option<&String>) -> Json {
    text.map_or(Json::Null, |text| Json::Text(text.clone()))
}

fn told_kind(kind: &Kind) -> Vec<Json> {
    vec![kind.0.clone().into(), kind.1.into(), kind.2.into()]
}

fn told_key(key: &Key) -> Vec<Json> {
    let mut found = told_kind(&key.0);
    found.push(key.1.into());
    found
}

fn told_row(row: &Row) -> Json {
    all([row.name.clone().into(), row.id.into(), row.category.clone().into(), row.price.into(), row.per_bundle.into(), row.count.into(), row.sold.into()])
}

fn told_rows<'a>(rows: impl IntoIterator<Item = Option<&'a Row>>) -> Json {
    all(rows.into_iter().map(|row| row.map_or(Json::Null, told_row)))
}

fn told_picture(picture: Option<&Picture>) -> Json {
    picture.map_or(Json::Null, |rows| told_rows(rows.iter().map(Option::as_ref)))
}

fn told_counted(rows: &Counted<Row>) -> Json {
    all(rows.iter().map(|(row, times)| all([told_row(row), times.into()])))
}

fn told_spot(spot: Spot) -> Json {
    all([spot.page.to_string().into(), whole(spot.row)])
}

fn told_stats(stats: &[(String, i64, i64)]) -> Json {
    all(stats.iter().map(|(name, total, added)| all([name.clone().into(), (*total).into(), (*added).into()])))
}

fn told_check(check: &Check) -> Json {
    all([
        check.name.clone().into(),
        check.id.into(),
        check.price.into(),
        check.per_bundle.into(),
        told_stats(&check.stats),
        check.slots.into(),
        check.improved.into(),
        told_text(check.gender.as_ref()),
        told_text(check.type_shown.as_ref()),
        check.read.into(),
        check.sold.into(),
        check.ended.into(),
        check.spot.map_or(Json::Null, told_spot),
        check.sold_here.into(),
    ])
}

fn told_held(check: Option<&Check>) -> Json {
    check.map_or(Json::Null, told_check)
}

fn told_shown(shown: &Shown) -> Vec<Json> {
    vec![shown.what.as_ref().map_or(Json::Null, |key| all(told_key(key))), shown.certain.into(), told_held(shown.check.as_ref())]
}

fn told_names(names: &Names) -> Json {
    let name = |name: &Name| {
        let mut found = told_kind(&name.kind);
        found.extend([name.read.into(), told_stats(&name.stats), name.slots.into()]);
        all(found)
    };
    sorted(names.iter().map(name))
}

fn told_earlier(earlier: &Earlier) -> Json {
    let slot = |(slot, shown): (&i64, &Shown)| all([Json::Whole(*slot)].into_iter().chain(told_shown(shown)));
    let listing = |(kind, times): (&Kind, &i64)| all(told_kind(kind).into_iter().chain([(*times).into()]));
    let found = Object::new()
        .with("slots", all(earlier.slots.iter().map(slot)))
        .with("loose", all(earlier.loose.iter().map(told_check)))
        .with("listings", all(earlier.listings.iter().map(listing)))
        .with("ended", told_names(&earlier.ended))
        .with("sold", told_names(&earlier.sold));
    found.with("pages", earlier.pages).with("gives", earlier.gives).into()
}

fn told_sight(sight: &Sight) -> Json {
    let place = |place: &Place| all(told_kind(&place.kind).into_iter().chain([place.count.into(), place.sold.into(), place.whole.into()]));
    let numbered = |(number, its): (&i64, &Option<Place>)| all([(*number).into(), its.as_ref().map_or(Json::Null, place)]);
    Object::new().with("places", all(sight.places.iter().map(numbered))).with("pages", sight.pages).into()
}

fn told_waiting(waiting: Option<&Waiting>) -> Json {
    waiting.map_or(Json::Null, |one| Object::new().with("rows", told_picture(Some(&one.rows))).with("since", one.since.clone()).into())
}

fn told_sales<'a>(sales: impl IntoIterator<Item = &'a Sale>) -> Json {
    all(sales.into_iter().map(|sale| all([sale.name.clone().into(), sale.id.into(), sale.category.clone().into(), sale.each.into(), sale.items.into(), sale.time.into()])))
}

fn by_spot<V>(them: &Small<Spot, V>, form: impl Fn(&V) -> Json) -> Json {
    all(them.iter().map(|(spot, one)| all([told_spot(*spot), form(one)])))
}

fn told_firm(firm: &Firm) -> Json {
    all([told_row(&firm.row), firm.counted.into()])
}

fn told_known(known: &Known) -> Object {
    let tried = |(at, key): &(Option<Spot>, Key)| all([at.map_or(Json::Null, told_spot)].into_iter().chain(told_key(key)));
    Object::new()
        .with("held", all(known.held.iter().map(told_check)))
        .with("tried", sorted(known.tried.iter().map(tried)))
        .with("seen", by_spot(&known.seen, |key| all(told_key(key))))
        .with("rows", by_spot(&known.rows, |(row, when)| all([row.as_ref().map_or(Json::Null, told_row), (*when).into()])))
        .with("gone", sorted(known.gone.iter().map(told_check)))
        .with("last", by_spot(&known.last, told_row))
        .with("firm", by_spot(&known.firm, told_firm))
}

fn told_shows(sight: &Shows) -> Json {
    all([by_spot(&sight.at, |shown| all(told_shown(shown))), told_earlier(&sight.earlier)])
}

fn told_checks(checks: &Checks) -> Object {
    let mut found = told_known(&checks.now);
    let page = |page: Page| Json::Text(page.to_string());
    found.set("sure", told_known(&checks.sure));
    found.set("first", all(checks.first.iter().map(|(at, when)| all([page(*at), (*when).into()]))));
    found.set("sold_at", sorted(checks.sold_at.iter().map(|(spot, when)| all([page(spot.page), whole(spot.row), (*when).into()]))));
    found.set("once", sorted(checks.once.iter().map(|spot| told_spot(*spot))));
    found.set("page", checks.page.map(|page| page.to_string()));
    found.set("lengths", all(checks.lengths.iter().map(|(at, length)| all([page(*at), whole(*length)]))));
    found.set("maybe", all(checks.maybe.iter().map(|(at, gone)| all([page(*at), all(gone.iter().map(|one| whole(*one)))]))));
    found.set("pages", checks.pages);
    found.set("top_gone", checks.top_gone);
    found.set("many", checks.many);
    found.set("count", checks.count);
    found.set("number", checks.number);
    found.set("apart", checks.apart);
    found.set("bar", checks.bar);
    found.set("over", by_spot(&checks.over, told_check));
    found.set("sights", all(checks.sights.iter().map(told_shows)));
    found.set("others", whole(checks.others));
    found.set("last_sight", checks.last.as_ref().map_or(Json::Null, told_shows));
    let slots = checks.slots();
    let row = |row: Option<&Row>| row.map_or(Json::Null, told_row);
    found.set("slots", all(slots.iter().map(|slot| all([slot.number.into(), slot.certain.into(), row(slot.row), slot.when.into(), told_held(slot.check)]))));
    found.set("last_slot", checks.last_slot());
    let surely = checks.firm();
    found.set("surely", all(surely.iter().map(|(number, (spot, firm))| all([(*number).into(), told_spot(*spot), firm.map_or(Json::Null, told_firm)]))));
    let state = |(row, spot): (&Row, Spot)| all([told_row(row), checks.state(row, Some(spot)).into(), told_held(checks.held(row, Some(spot))), told_held(checks.held(row, None))]);
    found.set("states", all(slots.iter().filter_map(|slot| Some((slot.row?, slot.spot))).map(state)));
    found
}

fn told_list(listed: &Listed) -> Object {
    let place = |place: &Option<stocking::Place>| place.as_ref().map_or(Json::Null, |place| all([told_row(&place.row), place.twice.into()]));
    let places = |places: &Places| all(places.iter().map(place));
    let page = |page: stocking::Page| all([page.first.into(), page.last.into(), page.position.into()]);
    Object::new()
        .with("rows", listed.rows.as_ref().map_or(Json::Null, places))
        .with("pages", all(listed.pages.iter().map(|(at, rows)| all([(*at).into(), places(rows)]))))
        .with("page", listed.page.map_or(Json::Null, page))
        .with("ends", listed.ends)
        .with("between", listed.between)
        .with("known", listed.known().map_or(Json::Null, |rows| told_rows(rows.iter().map(Some))))
        .with("certain", listed.certain())
}

fn told_visit(visit: &Visit) -> Object {
    let some_rows = |rows: &[Row]| told_rows(rows.iter().map(Some));
    let mut unsure = visit.unsure.clone();
    unsure.sort_by(|one, other| one.0.cmp(&other.0).then(one.1.total_cmp(&other.1)));
    let watched = visit.watched.pages.iter().map(|(at, (taken, read))| all([(*at).into(), told_picture(Some(taken)), told_picture(Some(read))]));
    let places = visit.places().into_iter().map(|(number, (spot, row, counted))| all([number.into(), told_spot(spot), row.as_ref().map_or(Json::Null, told_row), counted.into()]));
    Object::new()
        .with("seller", visit.seller.clone())
        .with("title", visit.title.clone())
        .with("server", told_text(visit.server.as_ref()))
        .with("channel", visit.channel)
        .with("map", told_text(visit.map.as_ref()))
        .with("started", visit.started)
        .with("seen", visit.seen)
        .with("rows", told_counted(&visit.rows))
        .with("unsure", all(unsure.into_iter().map(|(name, each)| all([name.into(), each.into()]))))
        .with("written", Some(visit.written).filter(|written| written.is_finite()))
        .with("player", told_text(visit.player.as_ref()))
        .with("top", told_picture(visit.top.as_ref()))
        .with("held", told_waiting(visit.held.as_ref()))
        .with("earlier", told_waiting(visit.earlier.as_ref()))
        .with("last", told_counted(&visit.last))
        .with("stacks", all(visit.stacks.iter().map(|stack| all([told_row(&stack.first), told_row(&stack.newest)]))))
        .with("order", some_rows(&visit.order))
        .with("together", all(visit.together.iter().map(|(kind, times)| all([all(told_kind(kind)), times.into()]))))
        .with("parted", visit.parted)
        .with("compared", visit.compared)
        .with("began", visit.began)
        .with("first", visit.first)
        .with("length", visit.length.map(|length| length as i64))
        .with("taken", visit.taken)
        .with("recorded", visit.recorded)
        .with("stocking", visit.stocking)
        .with("opened", visit.opened)
        .with("orange", visit.orange)
        .with("missed", visit.missed)
        .with("shut", visit.shut)
        .with("unread", visit.unread)
        .with("stocked", by_spot(&visit.stocked, told_row))
        .with("listed", told_list(&visit.listed))
        .with("certain", visit.certain.as_ref().map_or(Json::Null, |rows| some_rows(rows)))
        .with("sold", told_sales(&visit.seen_sold()))
        .with("watched", all(watched))
        .with("places", all(places))
        .with("sight", told_sight(&visit.sight(&BTreeSet::new())))
        .with("checks", told_checks(&visit.checks))
}

// --- Runs ---

/// Which kind of object a run is of.
enum Its {
    Visits(Visits),
    Checks(Box<Checks>),
    Listed(Listed),
}

/// One run of the book: an object that has just been made, and the visits that it has shown.
pub struct Run {
    its: Its,
    visits: Vec<Shared>,
}

impl Run {
    pub fn new(of: &str) -> Result<Self, Wrong> {
        let its = match of {
            "visits" => Its::Visits(Visits::default()),
            "checks" => Its::Checks(Box::default()),
            "listed" => Its::Listed(Listed::default()),
            _ => return Err(format!("a run of {of}")),
        };
        Ok(Self { its, visits: Vec::new() })
    }

    /// The number of a visit, by which the book knows it.
    fn number(&mut self, visit: &Shared) -> usize {
        self.visits.iter().position(|one| Rc::ptr_eq(one, visit)).unwrap_or_else(|| {
            self.visits.push(Rc::clone(visit));
            self.visits.len() - 1
        })
    }

    /// Every field of a visit, or of the one object that the run is of.
    pub fn told(&self, visit: usize) -> Option<Object> {
        match &self.its {
            Its::Visits(_) => self.visits.get(visit).map(|visit| told_visit(&visit.borrow())),
            Its::Checks(checks) => Some(told_checks(checks)),
            Its::Listed(listed) => Some(told_list(listed)),
        }
    }

    fn with_checks<T>(&mut self, step: &Json, ask: impl FnOnce(&mut Checks) -> T) -> Result<T, Wrong> {
        match &mut self.its {
            Its::Checks(checks) => Ok(ask(checks)),
            _ => Ok(ask(&mut self.visits.get(place(step, "visit")?).ok_or("a visit that is not known")?.borrow_mut().checks)),
        }
    }

    /// What the step gave: all but the fields of the visits.
    pub fn play(&mut self, step: &Json) -> Result<Object, Wrong> {
        let what = field(step, "do")?.text().unwrap_or_default();
        match what {
            "take" | "forget" => {
                let Its::Listed(listed) = &mut self.its else { return Err(format!("{what} of no list")) };
                match what {
                    "take" => listed.take(&rows(field(step, "rows")?).ok_or("no rows")?, page_of_list(field(step, "page")?), truth(step, "stocking")?),
                    _ => listed.forget(),
                }
                Ok(Object::new())
            }
            "see" | "still" | "told" | "told_late" | "place" => self.play_visits(what, step),
            "set" | "seen before" => {
                let visit = &mut *self.visits.get(place(step, "visit")?).ok_or("a visit that is not known")?.borrow_mut();
                if what == "seen before" {
                    if truth(step, "any")? { visit.before.add((String::new(), crate::field::Exact(1.0)), 1) } else { visit.before = Counts::default() }
                }
                visit.started = step.get("started").and_then(Json::number).unwrap_or(visit.started);
                visit.seen = step.get("seen").and_then(Json::number).unwrap_or(visit.seen);
                visit.shut = step.get("shut").map_or(visit.shut, Json::number);
                Ok(Object::new())
            }
            _ => self.play_checks(what, step),
        }
    }

    fn play_visits(&mut self, what: &str, step: &Json) -> Result<Object, Wrong> {
        let Its::Visits(visits) = &mut self.its else { return Err(format!("{what} of no visits")) };
        let picture = step.get("picture").and_then(Json::number);
        let mut found = Vec::new();
        match what {
            "see" => {
                let (value, context) = (field(step, "value")?, field(step, "context")?);
                let look = value.object().map(|_| Look::of(value));
                let text = |name: &str| context.get(name).and_then(text_of);
                let context = Context { server: text("server"), channel: context.get("channel").and_then(Json::whole), map: text("map"), character: text("character") };
                let worlds: BTreeSet<String> = list(step, "known")?.iter().filter_map(text_of).collect();
                visits.parted = field(step, "parted")?.truth();
                let out = visits.see(look.as_ref(), &context, number(step, "now")?, picture, &|_| worlds.clone());
                let open = visits.open.clone();
                let out: Vec<Json> = out.iter().map(|(visit, ended)| all([whole(self.number(visit)), (*ended).into()])).collect();
                let open = open.map_or(Json::Null, |open| whole(self.number(&open)));
                return Ok(Object::new().with("out", out).with("open", open));
            }
            "still" => visits.still(number(step, "now")?, picture),
            "told" => visits.told(shops(list(step, "stocked")?).ok_or("no shops")?, number(step, "now")?),
            "told_late" => {
                let waiting: Option<Vec<Shared>> = list(step, "waiting")?.iter().map(|one| self.visits.get(usize::try_from(one.whole()?).ok()?).cloned()).collect();
                visits.told_late(shops(list(step, "stocked")?).ok_or("no shops")?, &waiting.ok_or("a visit that is not known")?, number(step, "now")?);
            }
            _ => found = visits.place(field(step, "server")?.text(), field(step, "channel")?.whole().ok_or("no channel")?, number(step, "since")?),
        }
        let stocked = sorted(visits.stocked.iter().map(|(seller, server)| all([seller.clone().into(), told_text(server.as_ref())])));
        let open = visits.open.clone();
        let found: Vec<Json> = found.iter().map(|visit| whole(self.number(visit))).collect();
        if let Some(open) = open {
            self.number(&open);
        }
        Ok(Object::new().with("found", found).with("stocked", stocked))
    }

    fn play_checks(&mut self, what: &str, step: &Json) -> Result<Object, Wrong> {
        let at = |name: &str| step.get(name).and_then(spot);
        match what {
            "earlier" => {
                let them: Vec<Earlier> = list(step, "earlier")?.iter().map(earlier).collect::<Option<_>>().ok_or("no earlier visits")?;
                let asked = truth(step, "asked")?;
                self.with_checks(step, |checks| {
                    checks.earlier = Arc::new(them);
                    if !asked {
                        checks.asked = None;
                    }
                })?;
            }
            "ask again" => self.with_checks(step, |checks| checks.asked = None)?,
            "look" => {
                let read = rows(field(step, "rows")?).ok_or("no rows")?;
                let spots: Vec<Option<Spot>> = list(step, "spots")?.iter().map(spot).collect();
                let given = Given {
                    rows: &read,
                    whole: truth(step, "whole")?,
                    spots: &spots,
                    now: number(step, "now")?,
                    page: page_at(field(step, "page")?),
                    pages: field(step, "pages")?.whole(),
                    number: field(step, "number")?.whole(),
                    followed: truth(step, "followed")?,
                    taken: truth(step, "taken")?,
                };
                self.with_checks(step, |checks| checks.see(&given))?;
            }
            "add" => {
                let given = check(field(step, "check")?).ok_or("no check")?;
                self.with_checks(step, |checks| checks.add(given))?;
            }
            "tried" => {
                let given = row(field(step, "row")?).ok_or("no row")?;
                self.with_checks(step, |checks| checks.tried(&given, at("spot")))?;
            }
            "follow" => {
                let now = number(step, "now")?;
                self.with_checks(step, |checks| later::follow(checks, now))?;
            }
            "seen_then" => {
                let spot = at("spot").ok_or("no slot")?;
                // Whether a check fits is another part's to tell; the book says what it said. Without an answer Python had none to ask of
                let fits = step.get("fits").and_then(Json::truth).unwrap_or(true);
                let found = self.with_checks(step, |checks| later::seen_then(checks, spot, |_| fits))?;
                return Ok(Object::new().with("found", told_held(found.as_ref())));
            }
            _ => return Err(format!("{what} is not known")),
        }
        Ok(Object::new())
    }
}

// --- Functions ---

/// The answer of a function that takes plain values.
pub fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    let picture = |name: &str| rows(given.get(name)?);
    let need = |name: &str| picture(name).ok_or_else(|| format!("{name} is no picture"));
    let seen = |name: &str| sight(field(given, name)?).ok_or_else(|| format!("{name} is no sight"));
    let sold = |found: BTreeMap<Kind, i64>| all(found.iter().map(|(kind, times)| all(told_kind(kind).into_iter().chain([(*times).into()]))));
    Ok(match name {
        "sold_between" => sold(sold_between(&seen("then")?, &seen("now")?)),
        "most_sold" => most_sold(&seen("then")?, &seen("beside")?).map_or(Json::Null, sold),
        "change" => match change(picture("before").as_ref(), &need("now")?) {
            Change::Same => "same",
            Change::InPlace => "changed in place",
            Change::Otherwise => "changed otherwise",
        }
        .into(),
        "news" => news(picture("top").as_ref(), &need("now")?).into(),
        "confirmed" => told_picture(confirmed(picture("top").as_ref(), &need("held")?, &need("now")?).as_ref()),
        "rows_moved_up" => {
            let several = |one: &Json| if let [name, price, bundle] = one.list()? { kind_of(name, price, bundle) } else { None };
            let several: Vec<Kind> = list(given, "several")?.iter().map(several).collect::<Option<_>>().ok_or("no kinds")?;
            rows_moved_up(&need("before")?, &need("now")?, &several).into()
        }
        "moves" => {
            let before = |one: &Json| {
                if let [k, name, price, bundle, sold] = one.list()? { Some((usize::try_from(k.whole()?).ok()?, (kind_of(name, price, bundle)?, sold.truth()?))) } else { None }
            };
            let before: BTreeMap<usize, Key> = list(given, "before")?.iter().map(before).collect::<Option<_>>().ok_or("no rows before")?;
            let maybe: BTreeSet<usize> = list(given, "maybe")?.iter().filter_map(|one| usize::try_from(one.whole()?).ok()).collect();
            let ways = moves(&before, place(given, "length")?, &need("rows")?, &maybe);
            let mut ways: Vec<Vec<(usize, i64)>> = ways.into_iter().map(|way| way.into_iter().collect()).collect();
            ways.sort();
            all(ways.into_iter().map(|way| all(way.into_iter().map(|(k, at)| all([whole(k), at.into()])))))
        }
        "same_page" => {
            let (now, then) = (need("now")?, need("then")?);
            let read = |rows: &Picture| -> Vec<Option<Row>> { rows.clone() };
            let (now, then) = (read(&now), read(&then));
            same_page(&now.iter().map(Option::as_ref).collect::<Vec<_>>(), &then.iter().map(Option::as_ref).collect::<Vec<_>>()).into()
        }
        "compare" => {
            let unsure = |one: &Json| if let [name, each] = one.list()? { Some((text_of(name)?, each.number()?)) } else { None };
            let unsure: Vec<(String, f64)> = list(given, "unsure")?.iter().map(unsure).collect::<Option<_>>().ok_or("no items")?;
            let (sales, was) = compare(counted(field(given, "previous")?).as_ref(), &counted(field(given, "now")?).ok_or("no rows")?, &unsure);
            all([told_sales(&sales), all(was.iter().map(|((name, each), before)| all([name.clone().into(), (*each).into(), (*before).into()])))])
        }
        _ => return Err(format!("the function {name} is not known")),
    })
}
