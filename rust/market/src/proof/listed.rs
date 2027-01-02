//! Questions on a shop's list that no answer book asks by themselves: on its rows, on counts, names, worlds and shops, and on what stands between two pictures. `leafpeek-dev market-questions` makes them by chance, and the
//! Market Analyzer that is written with the plugin kit is held to the answers (`plugins/test/market-listed.test.ts`).

use std::cmp::Ordering;

use types::{Json, Object};

use super::{Wrong, all, field, list, point, row, rows, text_of, told_picture, told_text, told_waiting, visited, whole};
use crate::counts::{Counts, Sold};
use crate::dates::{Dates, Visited, same_shop};
use crate::field::{Exact, Field, divided};
use crate::names::{ByName, Name, Names};
use crate::pairing::{self, Place};
use crate::pictures::{Waiting, filled, places_of};
use crate::rows::{Button, Look, Row, Sale};
use crate::shops::{LeftOut, ShopId};
use crate::slot_sales::{can_be_rows, can_be_slot, stored_pages};
use crate::small::Counted;
use crate::spot_price::SpotPrices;
use crate::stocking::Page;
use crate::worlds::{Worlds, counts_for};

const NOT_ITS_FORM: &str = "the question has another form";

fn sign(order: Ordering) -> Json {
    i64::from(order as i8).into()
}

fn database_value(of: &Json) -> Field {
    match of {
        Json::Whole(number) => Field::Int(*number),
        Json::Text(text) => Field::Text(text.clone()),
        _ => of.number().map_or(Field::Null, Field::Real),
    }
}

fn told_field(field: &Field) -> Json {
    field.whole().map(Json::Whole).or_else(|| field.number().map(Json::from)).or_else(|| field.text().map(Json::from)).unwrap_or_default()
}

fn told_page(page: Option<Page>) -> Json {
    page.map_or(Json::Null, |page| all([page.first.into(), page.last.into(), page.position.into()]))
}

fn about_row(row: &Row) -> Json {
    let ((name, price, bundle), (for_sale, left)) = (row.kind(), row.left());
    all([all([name.into(), price.into(), bundle.into()]), row.each().into(), row.items().into(), row.whole_stack().into(), for_sale.into(), left.into()])
}

fn about_look(value: &Json) -> Json {
    let look = Look::of(value);
    let button = match look.button {
        Button::NotAsked => "not asked",
        Button::Unread => "unread",
        Button::Open => "open",
        Button::Stocking => "stocking",
    };
    Object::new()
        .with("seller", told_text(look.seller.as_ref()))
        .with("title", told_text(look.title.as_ref()))
        .with("rows", told_picture(Some(&look.rows)))
        .with("read", whole(look.read().count()))
        .with("page", told_page(look.page()))
        .with("places", told_picture(Some(&places_of(&look))))
        .with("button", button)
        .with("buy_item", look.buy_item)
        .into()
}

fn sold(of: &Json) -> Option<(Sold, i64)> {
    let [name, each, items] = of.list()? else { return None };
    Some(((text_of(name)?, Exact(each.number()?)), items.whole()?))
}

fn counts(of: &[Json]) -> Option<Counts> {
    let mut found = Counts::default();
    for one in of {
        let (one, items) = sold(one)?;
        found.add(one, items);
    }
    Some(found)
}

fn told_sold(((name, each), items): (&Sold, i64)) -> Json {
    all([name.as_str().into(), each.0.into(), items.into()])
}

fn told_counts(counts: &Counts) -> Json {
    all(counts.iter().map(told_sold))
}

fn about_counts(given: &Json) -> Result<Json, Wrong> {
    let its = |name: &str| counts(list(given, name)?).ok_or_else(|| NOT_ITS_FORM.to_owned());
    let (one, other) = (its("one")?, its("other")?);
    let sale = |((name, each), items): (&Sold, i64)| Sale { name: name.clone(), id: None, category: String::new(), each: each.0, items, time: None };
    let sales: Vec<Sale> = one.iter().chain(other.iter()).map(sale).collect();
    let read = |text: &str| Counts::read(text).as_ref().map_or(Json::Null, told_counts);
    Ok(Object::new()
        .with("sold", told_counts(&Counts::sold(&sales)))
        .with("most", told_counts(&one.most(&other)))
        .with("and", told_counts(&one.and(&other)))
        .with("less", told_counts(&one.less(&other)))
        .with("left", told_counts(&one.left()))
        .with("sorted", all(one.sorted().iter().map(|(one, items)| told_sold((one, *items)))))
        .with("equal", one == other)
        .with("empty", one.left().is_empty())
        .with("again", read(&one.written()))
        .with("read", read(field(given, "text")?.text().ok_or(NOT_ITS_FORM)?))
        .into())
}

/// Counts of texts, after each thing that is done to them.
fn about_counted(given: &Json) -> Option<Json> {
    let (mut counted, mut before, mut found) = (Counted::<String>::default(), Counted::<String>::default(), Vec::new());
    for step in given.get("steps")?.list()? {
        let [what, one, times] = step.list()? else { return None };
        let (one, times) = (text_of(one)?, times.whole()?);
        match what.text()? {
            "add" => counted.add(one, times),
            "set" => counted.set(one, times),
            "at least" => counted.at_least(one, times),
            "retain" => counted.retain(|_, count| count >= times),
            "without" => counted.retain(|other, _| *other != one),
            "keep" => before = counted.clone(),
            _ => counted.clear(),
        }
        let told = |counted: &Counted<String>| all(counted.iter().map(|(one, times)| all([one.as_str().into(), times.into()])));
        let elements = Counted::of(counted.elements().cloned());
        found.push(all([told(&counted), told(&counted.common(&before)), told(&elements), (counted == before).into(), (elements == counted).into()]));
    }
    Some(all(found))
}

fn by_name(of: &Json) -> Option<ByName> {
    let one = |one: &Json| {
        let [name, low, high, category, seen, records, rows] = one.list()? else { return None };
        let its =
            Name { low: database_value(low), high: database_value(high), category: database_value(category), seen: seen.number()?, records: records.whole()?, rows: rows.whole()? };
        Some((text_of(name)?, its))
    };
    of.list()?.iter().map(one).collect()
}

fn numbered(of: &Json) -> Option<(i64, ByName)> {
    let [number, names] = of.list()? else { return None };
    Some((number.whole()?, by_name(names)?))
}

fn about_names(given: &Json) -> Option<Json> {
    let its = |name: &str| given.get(name)?.list()?.iter().map(numbered).collect::<Option<Vec<_>>>();
    let apart = usize::try_from(given.get("apart")?.whole()?).ok()?;
    let mut names = Names::new(by_name(given.get("older")?)?, its("newest")?.into_iter().collect(), given.get("visits")?.whole()?, apart);
    let told = |names: &Names| {
        let one = |(name, its): (&String, &Name)| {
            let fields = [&its.id(), &its.low, &its.high, &its.category].map(told_field);
            all([Json::from(name.as_str())].into_iter().chain(fields).chain([its.seen.into(), its.records.into(), its.rows.into()]))
        };
        all([names.visits.into(), names.records.into(), names.rows.into(), all(names.every().iter().map(one))])
    };
    let mut found = vec![told(&names)];
    for (visit, its) in its("writes")? {
        let went = names.write(visit, its);
        found.push(all([went.into(), told(&names)]));
    }
    Some(all(found))
}

fn about_worlds(given: &Json) -> Option<Json> {
    let visit = |one: &Json| if let [seller, server, number] = one.list()? { Some((text_of(seller)?, text_of(server)?, number.whole()?)) } else { None };
    let worlds = Worlds::new(given.get("visits")?.list()?.iter().map(visit).collect::<Option<Vec<_>>>()?);
    let texts = |them: &std::collections::BTreeSet<String>| all(them.iter().map(|one| one.as_str().into()));
    let asked = |one: &Json| {
        let [world, seller, server] = one.list()? else { return None };
        let (seller, server) = (seller.text()?, server.text());
        let known = worlds.of(seller);
        Some(all([worlds.within(world.text(), seller, server).into(), counts_for(server, &known).into(), texts(&known)]))
    };
    let asked = given.get("asked")?.list()?.iter().map(asked).collect::<Option<Json>>()?;
    Some(all([told_text(worlds.newest.as_ref()), texts(&worlds.every), asked]))
}

fn about_shops(given: &Json) -> Option<Json> {
    let out = LeftOut::of(given.get("seller")?.text(), given.get("title")?.text());
    let has = |one: &Json| {
        let [of, name] = one.list()? else { return None };
        let name = name.text()?;
        Some(out.has(if of.text() == Some("seller") { ShopId::Seller(name) } else { ShopId::Title(name) }).into())
    };
    given.get("asked")?.list()?.iter().map(has).collect()
}

fn about_waiting(given: &Json) -> Option<Json> {
    let picture = |name: &str| rows(given.get(name)?);
    let (one, other, top, view) = (picture("one")?, picture("other")?, picture("top")?, picture("view")?);
    let at = |name: &str| given.get(name)?.number();
    let (newer, older) = (Waiting::new(&one, at("now")?), Waiting::new(&other, at("before")?));
    let both = newer.clone().over(Some(&older));
    Some(
        Object::new()
            .with("over", told_waiting(Some(&both)))
            .with("alone", told_waiting(Some(&newer.over(None))))
            .with("at", told_waiting(Some(&both.at(&view))))
            .with("without", told_waiting(both.without(&view, Some(&top)).as_ref()))
            .with("without_a_view", told_waiting(both.without(&view, None).as_ref()))
            .with("began", both.began(&top, &view))
            .with("filled", told_picture(Some(&filled(&one, &other))))
            .into(),
    )
}

/// As `dates`, for a shop whose title and map can be unknown. The last number is of a visit that none of them has.
fn about_same_shop(given: &Json) -> Option<Json> {
    let visits: Vec<Visited> = given.get("visits")?.list()?.iter().map(visited).collect::<Option<_>>()?;
    let now = given.get("now")?.number()?;
    let dates = Dates::new(&visits, now);
    Some(all([whole(same_shop(&visits, given.get("title")?.text(), given.get("map")?.text(), now, &dates)), dates.right(5, now).into()]))
}

fn place_of(one: &Json) -> Option<Place> {
    let [x, y, width, height, ..] = one.list()? else { return None };
    Some(Place::new((x.number()?, y.number()?, width.number()?, height.number()?)))
}

fn about_places(given: &Json) -> Option<Json> {
    let places: Vec<Place> = given.get("places")?.list()?.iter().map(place_of).collect::<Option<_>>()?;
    let looked = |one: &Json| Some(all(pairing::looked_at(point(one)?, &places).into_iter().map(whole)));
    given.get("points")?.list()?.iter().map(looked).collect()
}

/// The answer to one of these questions.
pub(super) fn answer(name: &str, given: &Json) -> Result<Json, Wrong> {
    let found = match name {
        "row" => row(field(given, "row")?).as_ref().map(about_row),
        "two_rows" => row(field(given, "one")?)
            .zip(row(field(given, "other")?))
            .map(|(one, other)| all([one.same_kind(&other).into(), one.shows_as(&other).into(), (one == other).into(), sign(one.left().cmp(&other.left()))])),
        "same_shop" => about_same_shop(given),
        "look" => Some(about_look(field(given, "value")?)),
        "counts" => Some(about_counts(given)?),
        "counted" => about_counted(given),
        "names" => about_names(given),
        "worlds" => about_worlds(given),
        "shops" => about_shops(given),
        "waiting" => about_waiting(given),
        "looked_at" => about_places(given),
        "unread_place" => {
            let place = place_of(field(given, "place")?).ok_or("no place")?;
            Some(all([place.name.into(), place.price.into(), place.sold.into(), place.equip.into()]))
        }
        "shows" => {
            Some(all(list(given, "shown")?.iter().filter_map(Json::text).map(|shown| pairing::shows(shown, given.get("name").and_then(Json::text).unwrap_or_default()).into())))
        }
        "spot_price" => {
            let prices = SpotPrices::of(field(given, "name")?.text().unwrap_or_default());
            Some(all(list(given, "prices")?.iter().filter_map(Json::number).map(|each| prices.has(each).into())))
        }
        "texts" => {
            let mut texts: Vec<&str> = list(given, "texts")?.iter().filter_map(Json::text).collect();
            texts.sort_unstable();
            Some(all(texts.into_iter().map(Json::from)))
        }
        "fields" => {
            let fields: Vec<Field> = list(given, "fields")?.iter().map(database_value).collect();
            Some(all(fields.iter().map(|one| all(fields.iter().map(|other| sign(one.order(other)))))))
        }
        "divided" => Some(divided(field(given, "one")?.whole().ok_or(NOT_ITS_FORM)?, field(given, "other")?.whole().ok_or(NOT_ITS_FORM)?).into()),
        "limits" => {
            let its = field(given, "number")?.whole().ok_or(NOT_ITS_FORM)?;
            Some(all([can_be_slot(its).into(), can_be_rows(its).into(), stored_pages(Some(its)).into(), stored_pages(None).into()]))
        }
        _ => return Err(format!("the function {name} is not known")),
    };
    found.ok_or_else(|| format!("{name}: {NOT_ITS_FORM}"))
}
