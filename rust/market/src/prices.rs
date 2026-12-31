//! An item's two market values and the rest of what the Market Analyzer's page shows about it. Follows `prices.py`.
//!
//! The sold value is what buyers paid: the middle (median) of the shops' prices, from rows that were sold when seen and sales noticed between two visits. The
//! listed value is what shops ask: the same of what each shop asks in its newest visit that had the item. A shop counts with one price, prices far too low or too
//! high are left out, each value needs 3 shops that are left then, and neither value is ever made from the other's prices. The owner decided on 22 and 23 December 2026: every percent, its
//! colour and the deals compare with the sold value alone, and another player's shop shows nothing of what shops ask (`GroupPrices::beside`). What a scrolled
//! piece costs to make (`verdict`) comes from rows for sale all the same.
//!
//! What a shop asks or got for its spot is no price of the item (`spot_price`): it counts for nothing that is told here, and only its row stays in the lists. It
//! is still what the shop has now, so what the shop asked before does not come back. What was paid before still counts.
//!
//! Of equipment that needs a hover each price group (`groups`) has its own two values, from the pieces of it whose stats were read. What was sold and what is for
//! sale is decided before that, for the whole item (`pieces`), and the group only sorts what that gives (`by_group`). The page has such an item from `checked` and
//! `piece`, and every other one from `item`.
//!
//! The player's own shop's listings and sales count like any other's (they are real); only a shop's own listings and sales are left out of the values its rows are
//! judged against on the game, which can also look back another number of days than the page's week.
//!
//! A shop is a seller, or, where the seller's name did not read, a title (`ShopId`). Which looks at such shops count, `Recorded` alone says.
//!
//! Every price is of one `world`, since each has its own market: the caller says which, and the store then leaves out what does not count for it. So a seller's
//! name is one shop here. No `world` leaves out nothing: that is right while no visit has one.
//!
//! The last own price (`own_last`) is what the player last asked for an item in their own shop, however long ago.

use std::collections::{BTreeMap, HashSet};

use reader::tables::equipment::{self, Shared};
use reader::tables::items::{self, Category};
use types::ui::format::{number_text, short_price};

use crate::checks::{Check, needs_hover};
use crate::db::{Answer, Trouble};
use crate::field::{Exact, Field};
use crate::groups::{CLEAN_AVERAGE, Group, group_of};
use crate::ordered::Ordered;
use crate::shops::{LeftOut, ShopId};
use crate::spot_price::SpotPrices;
use crate::stacks::whole_stack;
use crate::store::{CheckedListing, InPlaces, Listing, Noticed, SoldPiece, Store, each};

pub const DAY: f64 = 86_400.0;
pub const WEEK: f64 = 7.0 * DAY;
/// How far the prices of equipment that needs a hover look back, on the game and on the page: only checked pieces count, and in 7 days no group is seen in 3
/// shops. The player's own `lookback_days` counts where it is longer (`look_back`).
pub const EQUIPMENT_DAYS: i64 = 30;
/// Shops that are left, once prices far too low or too high were left out.
const ENOUGH_SHOPS: usize = 3;
/// A price below a tenth, or above ten times, the first median is left out.
pub const JOKE: f64 = 10.0;
/// Of each of listed and sold in the price history.
const MOST_POINTS: usize = 150;
const MOST_LISTINGS: usize = 30;
/// On the game, in place of a market value that is not known, and of the percent where there is no sold value.
pub const UNKNOWN: &str = "-";

/// Which of an item's two values it is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum What {
    /// What buyers paid.
    Sold,
    /// What shops ask.
    Listed,
}

impl What {
    pub fn word(self) -> &'static str {
        match self {
            Self::Sold => "sold",
            Self::Listed => "listed",
        }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct MarketValue {
    pub price: f64,
    /// How it was found, for the page.
    pub how: String,
    pub what: What,
    /// Of a sold one, and of a group's: when the newest price behind it was seen.
    pub seen: Option<f64>,
}

/// An item's two market values, each None where too few shops give one.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Values {
    pub sold: Option<MarketValue>,
    pub listed: Option<MarketValue>,
}

/// The prices there are where too few shops give a value: one for each shop.
#[derive(Debug, Clone)]
pub struct Few {
    /// The lowest first; one at least.
    pub prices: Vec<f64>,
    pub what: What,
    /// When the newest of them was seen, for the page. Two are equal whatever this is.
    pub seen: Option<f64>,
}

impl PartialEq for Few {
    fn eq(&self, other: &Self) -> bool {
        (&self.prices, self.what) == (&other.prices, other.what)
    }
}

/// A price group's few prices of each kind, None where there is a value, or no price at all.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct FewPrices {
    pub sold: Option<Few>,
    pub listed: Option<Few>,
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct GroupPrices {
    pub values: Values,
    pub few: FewPrices,
}

impl GroupPrices {
    /// What a shop's rows show of them: all in the player's `own` shop, and in another player's only what was seen sold.
    pub fn beside(self, own: bool) -> Self {
        if own {
            return self;
        }
        Self { values: Values { listed: None, ..self.values }, few: FewPrices { listed: None, ..self.few } }
    }
}

/// A row of one of the page's tables: a listing, or one of its checked pieces, or a piece that was seen sold.
#[derive(Debug, Clone, PartialEq)]
pub struct Line {
    pub row: Listing,
    pub check: Option<Check>,
    /// The number of the piece's slot, where that is certain.
    pub slot: Option<i64>,
}

/// The records that say of a shop at what price it had an item.
trait OfShop {
    fn row(&self) -> &Listing;
}

impl OfShop for Listing {
    fn row(&self) -> &Listing {
        self
    }
}

impl<T: OfShop> OfShop for &T {
    fn row(&self) -> &Listing {
        (*self).row()
    }
}

impl OfShop for Line {
    fn row(&self) -> &Listing {
        &self.row
    }
}

impl OfShop for CheckedListing {
    fn row(&self) -> &Listing {
        &self.listing
    }
}

impl From<Listing> for Line {
    fn from(row: Listing) -> Self {
        Self { row, check: None, slot: None }
    }
}

impl Line {
    /// A piece that was seen sold, as a row.
    fn of_sold(name: &str, one: SoldPiece) -> Self {
        let row = Listing {
            name: name.to_owned(),
            id: Field::Null,
            category: None,
            price: Field::Int(one.price),
            per_bundle: Field::Int(one.per_bundle),
            count: Field::Null,
            sold: true,
            rows: one.rows,
            was: None,
            visit: one.visit,
            seller: Some(one.seller),
            title: one.title,
            server: one.server,
            channel: one.channel,
            map: one.map,
            time: one.time,
            own: one.own,
            each: one.each,
        };
        Self { row, check: one.check, slot: None }
    }
}

/// The pieces of an item that needs a hover, each once: those seen sold (`Store::sold`) and those for sale now, a line for each checked one (`lines`).
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Pieces {
    pub sold: Vec<Line>,
    pub listed: Vec<Line>,
}

impl Pieces {
    pub fn every(&self) -> impl Iterator<Item = &Line> + Clone {
        self.sold.iter().chain(&self.listed)
    }
}

/// An item's pieces by their price group. None has the lines that count for no price: not checked, or read and of no group.
pub type Groups = Ordered<Option<Group>, Pieces>;

/// The records of an item that needs a hover, by price group.
#[derive(Debug, Clone, PartialEq)]
pub struct Checked {
    /// What was sold, and what is for sale now.
    pub groups: Groups,
    /// Its pieces for sale in every visit, the newest first.
    pub history: Ordered<Option<Group>, Vec<Line>>,
}

/// For how many days an item's prices count, where the player set `days`.
pub fn look_back(name: &str, days: i64) -> i64 {
    if needs_hover(name) { days.max(EQUIPMENT_DAYS) } else { days }
}

/// As Python's `statistics.median`; None of nothing.
pub fn median(prices: impl IntoIterator<Item = f64>) -> Option<f64> {
    let mut prices: Vec<f64> = prices.into_iter().collect();
    prices.sort_by(f64::total_cmp);
    let half = prices.len() / 2;
    let upper = *prices.get(half)?;
    Some(if prices.len().is_multiple_of(2) { (prices.get(half.wrapping_sub(1))? + upper) / 2.0 } else { upper })
}

/// The median, with prices far too low or too high left out. A damaged record can have prices below 0, of which none is left: Python raises there.
pub fn middle(prices: impl IntoIterator<Item = f64>) -> Answer<f64> {
    Ok(middle_of(prices)?.0)
}

/// The same, and how many prices it is the middle of.
fn middle_of(prices: impl IntoIterator<Item = f64>) -> Answer<(f64, usize)> {
    let mut prices: Vec<f64> = prices.into_iter().collect();
    let first = median(prices.iter().copied()).ok_or(NO_MEDIAN)?;
    prices.retain(|price| (first / JOKE..=first * JOKE).contains(price));
    Ok((median(prices.iter().copied()).ok_or(NO_MEDIAN)?, prices.len()))
}

/// What shops give together, and how many of them count for it. None where too few are left: two of three can both be wrong.
fn of_shops(shops: Vec<f64>) -> Answer<Option<(f64, usize)>> {
    if shops.len() < ENOUGH_SHOPS {
        return Ok(None);
    }
    Ok(Some(middle_of(shops)?).filter(|(_, left)| *left >= ENOUGH_SHOPS))
}

const NO_MEDIAN: Trouble = Trouble::Broken("no median for empty data");

/// As Python's `statistics.mean`: the exact sum over the number, rounded once. None of nothing.
pub fn mean(prices: impl IntoIterator<Item = f64>) -> Option<f64> {
    let prices: Vec<f64> = prices.into_iter().collect();
    if prices.is_empty() {
        return None;
    }
    let many = prices.len() as f64;
    let mut found = python::sum(prices.iter().copied()) / many;
    // Whether so many times this number is less than the sum, exactly
    let below = |number: f64, half: f64| {
        let mut parts = Vec::new();
        prices.iter().for_each(|price| add_exactly(&mut parts, *price));
        for part in [number, half] {
            let product = part * many;
            add_exactly(&mut parts, -product);
            add_exactly(&mut parts, -part.mul_add(many, -product));
        }
        parts.iter().rev().copied().find(|part| *part != 0.0).unwrap_or(0.0)
    };
    // The rounded sum over the number is one step off at the most, or two
    for _ in 0..4 {
        let (up, down) = (found.next_up(), found.next_down());
        let (above, under) = (below(found, (up - found) / 2.0), below(found, (down - found) / 2.0));
        let odd = found.to_bits() % 2 == 1;
        if above > 0.0 || (above == 0.0 && odd) {
            found = up;
        } else if under < 0.0 || (under == 0.0 && odd) {
            found = down;
        } else {
            break;
        }
    }
    Some(found)
}

/// Adds a number to a sum that is kept as parts, the smallest first, which together are exactly the sum. The sign of the largest is the sum's.
fn add_exactly(parts: &mut Vec<f64>, mut number: f64) {
    let mut kept = Vec::with_capacity(parts.len() + 1);
    for part in parts.iter().copied() {
        let (large, small) = if number.abs() >= part.abs() { (number, part) } else { (part, number) };
        let sum = large + small;
        let lost = small - (sum - large);
        if lost != 0.0 {
            kept.push(lost);
        }
        number = sum;
    }
    kept.push(number);
    *parts = kept;
}

/// How many whole days, as Python's `//` rounds them down. A damaged record can have more than an `i64` holds, and Python writes all their digits.
pub fn whole_days(seconds: f64) -> f64 {
    let rest = seconds % DAY;
    let days = (seconds - rest) / DAY - if rest < 0.0 { 1.0 } else { 0.0 };
    let whole = days.floor();
    if days - whole > 0.5 { whole + 1.0 } else { whole }
}

/// An item's records since some time that count for its prices, from one reading: the listings of the visits and of the looks at shops whose seller did not read
/// (`crate::looks`), the newest first, and the noticed sales.
///
/// Looks with one title are one shop. They give way where a seller has the item under that title, whichever is the newer: it is most likely the same shop, and the
/// seller's own price stands. So a shop counts once, however often its name was covered. The player's own shop takes no look away, since others' shops can have
/// its title. This is the one place that says so, for everything that is told of an item.
#[derive(Debug, Clone, PartialEq)]
pub struct Recorded {
    listings: Vec<Listing>,
    sales: Vec<Noticed>,
    spots: SpotPrices,
}

impl Recorded {
    pub fn of(store: &Store, name: &str, since: f64, world: Option<&str>) -> Answer<Self> {
        let (mut listings, looks) = (store.listings_of(name, since, world)?, store.unnamed_of(name, since, world)?);
        if !looks.is_empty() {
            listings.extend(looks);
            listings.sort_by(|one, two| two.time.total_cmp(&one.time));
        }
        Ok(Self { listings, sales: store.sales(name, since, world)?, spots: SpotPrices::of(name) })
    }

    /// The listings without the looks whose title one of these sellers has in a listing of the item.
    fn without_those_of(&self, seller: impl Fn(&str) -> bool) -> impl Iterator<Item = &Listing> {
        let others = self.listings.iter().filter(|row| row.own != Some(true) && row.seller.as_deref().is_some_and(&seller));
        let titles: HashSet<&str> = others.filter_map(|row| row.title.as_deref()).collect();
        self.listings.iter().filter(move |row| match row.shop() {
            ShopId::Seller(_) => true,
            ShopId::Title(title) => !titles.contains(title),
        })
    }

    /// For what is said of the item for sale. Its sold rows are among them, since a shop that has sold out asks no price any more, and so are those for a spot.
    pub fn offered(&self) -> Vec<&Listing> {
        self.without_those_of(|_| true).collect()
    }

    /// Its sold rows, for what is said of what was sold. Here only a seller of whom something was sold takes looks away, or one who only offers the item would take
    /// away a price that was paid. Such a seller does so by the title of every listing of the item, also of one for sale. A sold spot is none of them.
    pub fn sold(&self) -> Vec<&Listing> {
        let was_sold = |row: &&Listing| row.sold && !self.spots.has(row.each);
        let rows = self.listings.iter().filter(was_sold).filter_map(|row| row.seller.as_deref());
        let sellers: HashSet<&str> = rows.chain(self.noticed().map(|sale| sale.seller.as_str())).collect();
        self.without_those_of(|seller| sellers.contains(seller)).filter(was_sold).collect()
    }

    /// The noticed sales, but for those of a spot.
    fn noticed(&self) -> impl Iterator<Item = &Noticed> {
        self.sales.iter().filter(|sale| !self.spots.has(sale.each))
    }

    /// The rows for sale that ask a price for the item, in every visit, the newest first.
    pub fn asked(&self) -> Vec<&Listing> {
        self.offered().into_iter().filter(|row| !row.sold && !self.spots.has(row.each)).collect()
    }

    /// The lowest price for one in each shop's newest visit that had the item, or None when no shop lists it.
    pub fn lowest_now(&self) -> Option<f64> {
        lowest_of_shops(&self.offered(), &LeftOut::default(), self.spots).into_iter().reduce(f64::min)
    }

    /// How many prices were for a spot: one for each shop and price, whether it was only asked or paid too.
    fn for_spots(&self) -> usize {
        let asked = self.offered().into_iter().map(|row| (row.shop().owned(), Exact(row.each)));
        let paid = self.sales.iter().map(|sale| (ShopId::Seller(sale.seller.clone()), Exact(sale.each)));
        asked.chain(paid).filter(|(_, each)| self.spots.has(each.0)).collect::<HashSet<_>>().len()
    }

    /// The sold value, from the sold rows and the noticed sales. Each shop has one price, the middle of the different prices it sold at, so that a sale seen in
    /// several visits, or both noticed and seen as a sold row, counts once.
    pub fn sold_value(&self, leave_out: &LeftOut) -> Answer<Option<MarketValue>> {
        let paid: Vec<Paid> = self.sold().into_iter().map(Paid::row).chain(self.noticed().map(Paid::sale)).collect();
        value_of_paid(&paid, leave_out)
    }

    /// The listed value, from the rows for sale: the lowest price in each shop's newest visit that had the item.
    pub fn listed_value(&self, leave_out: &LeftOut) -> Answer<Option<MarketValue>> {
        value_of_asked(&self.offered(), leave_out, self.spots)
    }

    /// What LeafPeek saw sold of the item: for each shop and price the most sold rows of one visit, or the noticed sales where they are more. It counts what was
    /// seen, not pieces, which nothing stored tells: a noticed sale is one, however many went. The number never falls when a stack sells out.
    pub fn seen_sold(&self, places: &InPlaces) -> CountedSeen {
        let mut found = most_in_a_visit(&self.sold(), places);
        let mut noticed: Ordered<(ShopId, Exact), i64> = Ordered::default();
        for sale in self.noticed() {
            let key = (ShopId::Seller(sale.seller.clone()), Exact(sale.each));
            let many = noticed.or_default(key.clone());
            *many += 1;
            let (first, times) = found.or_insert_with(key, || (sale.time, 0));
            (*first, *times) = (first.min(sale.time), (*times).max(*many));
        }
        found
    }

    /// What LeafPeek saw for sale of the item, counted in the same way: a row is one, however many visits saw it.
    pub fn seen_listed(&self, places: &InPlaces) -> CountedSeen {
        most_in_a_visit(&self.asked(), places)
    }
}

/// The rows for sale of each shop's newest visit that had the item, for sale or sold (listings come newest first). So a shop that has sold out gives none, and
/// does not come back with what it asked before. Follows `_newest_by_shop`.
fn newest_by_shop<'a, T: OfShop>(listings: &'a [T], leave_out: &LeftOut) -> Vec<&'a T> {
    let mut newest: Ordered<ShopId<&str>, i64> = Ordered::default();
    for row in listings.iter().map(OfShop::row).filter(|row| !leave_out.has(row.shop())) {
        newest.or_insert_with(row.shop(), || row.visit);
    }
    let is_newest = |row: &Listing| !row.sold && newest.get(&row.shop()) == Some(&row.visit);
    listings.iter().filter(|one| is_newest(one.row())).collect()
}

/// What each shop asks for one now, at the least. A shop that has only its spot for sale now asks nothing. Follows `_lowest_of_shops`.
fn lowest_of_shops<T: OfShop>(listings: &[T], leave_out: &LeftOut, spots: SpotPrices) -> Vec<f64> {
    let mut shops: Ordered<ShopId<&str>, f64> = Ordered::default();
    for row in newest_by_shop(listings, leave_out).into_iter().map(OfShop::row).filter(|row| !spots.has(row.each)) {
        let lowest = shops.or_insert_with(row.shop(), || row.each);
        *lowest = lowest.min(row.each);
    }
    shops.values().copied().collect()
}

/// What was paid for one: in which shop, how much, and when.
struct Paid<'a> {
    shop: ShopId<&'a str>,
    each: f64,
    time: f64,
}

impl<'a> Paid<'a> {
    fn row(row: &'a Listing) -> Self {
        Self { shop: row.shop(), each: row.each, time: row.time }
    }

    fn sale(sale: &'a Noticed) -> Self {
        Self { shop: ShopId::Seller(&sale.seller), each: sale.each, time: sale.time }
    }
}

/// What was paid for one in each shop: the middle of the different prices it sold at. Follows `_paid_in_shops`.
fn paid_in_shops(sold: &[Paid], leave_out: &LeftOut) -> Vec<f64> {
    let mut shops: Ordered<ShopId<&str>, Vec<f64>> = Ordered::default();
    for one in sold.iter().filter(|one| !leave_out.has(one.shop)) {
        let prices = shops.or_default(one.shop);
        if !prices.contains(&one.each) {
            prices.push(one.each);
        }
    }
    shops.values().filter_map(|prices| median(prices.iter().copied())).collect()
}

fn latest(times: impl Iterator<Item = f64>) -> Option<f64> {
    times.reduce(f64::max)
}

fn value_of_paid(sold: &[Paid], leave_out: &LeftOut) -> Answer<Option<MarketValue>> {
    let Some((price, shops)) = of_shops(paid_in_shops(sold, leave_out))? else { return Ok(None) };
    let seen = latest(sold.iter().filter(|one| !leave_out.has(one.shop)).map(|one| one.time));
    Ok(Some(MarketValue { price, how: format!("sold in {shops} shops"), what: What::Sold, seen }))
}

fn value_of_asked<T: OfShop>(listings: &[T], leave_out: &LeftOut, spots: SpotPrices) -> Answer<Option<MarketValue>> {
    let Some((price, shops)) = of_shops(lowest_of_shops(listings, leave_out, spots))? else { return Ok(None) };
    Ok(Some(MarketValue { price, how: format!("listed by {shops} shops"), what: What::Listed, seen: None }))
}

/// An item's two market values in a `world`, looking back `days`, from one reading of its records. `leave_out`: the shop that these values judge.
pub fn values(store: &Store, name: &str, now: f64, leave_out: &LeftOut, days: i64, world: Option<&str>) -> Answer<Values> {
    let recorded = Recorded::of(store, name, now - days as f64 * DAY, world)?;
    Ok(Values { sold: recorded.sold_value(leave_out)?, listed: recorded.listed_value(leave_out)? })
}

/// What was sold and what is for sale of an item that needs a hover, since then, for the page's tables and for every price. `listings`: the item's
/// (`Store::checked_listings`), where they were read already, in the same `world`.
pub fn pieces(store: &Store, name: &str, since: f64, listings: Option<&[CheckedListing]>, world: Option<&str>) -> Answer<Pieces> {
    let read;
    let listings = match listings {
        Some(listings) => listings,
        None => {
            read = store.checked_listings(name, since, world)?;
            &read
        }
    };
    let sold = store.sold(name, since, world)?.into_iter().map(|one| Line::of_sold(name, one)).collect();
    Ok(Pieces { sold, listed: newest_by_shop(listings, &LeftOut::default()).into_iter().flat_map(lines).collect() })
}

/// An item's pieces by their price group, None for those that were not checked. The shop's newest visit is chosen before this: a shop that now has the item with
/// other stats only gives no price for what it had before.
pub fn by_group(name: &str, found: Pieces) -> Groups {
    let mut groups = Groups::default();
    let group = |line: &Line| line.check.as_ref().and_then(|check| group_of(name, check));
    for line in found.sold {
        groups.or_default(group(&line)).sold.push(line);
    }
    for line in found.listed {
        groups.or_default(group(&line)).listed.push(line);
    }
    groups
}

/// The two values of a price group, each with the time of its newest price, or its few prices. `found`: the group's pieces, None where it has none.
pub fn of_group(found: Option<&Pieces>, leave_out: &LeftOut) -> Answer<GroupPrices> {
    let Some(found) = found else { return Ok(GroupPrices::default()) };
    let newest = |lines: &[Line]| latest(lines.iter().filter(|line| !leave_out.has(line.row.shop())).map(|line| line.row.time));
    let paid: Vec<Paid> = found.sold.iter().map(|line| Paid::row(&line.row)).collect();
    let sold = value_of_paid(&paid, leave_out)?;
    let listed = value_of_asked(&found.listed, leave_out, SpotPrices::NONE)?.map(|value| MarketValue { seen: newest(&found.listed), ..value });
    let few = |what, known: bool, mut prices: Vec<f64>, lines: &[Line]| {
        prices.sort_by(f64::total_cmp);
        (!prices.is_empty() && !known).then(|| Few { prices, what, seen: newest(lines) })
    };
    let few = FewPrices {
        sold: few(What::Sold, sold.is_some(), paid_in_shops(&paid, leave_out), &found.sold),
        listed: few(What::Listed, listed.is_some(), lowest_of_shops(&found.listed, leave_out, SpotPrices::NONE), &found.listed),
    };
    Ok(GroupPrices { values: Values { sold, listed }, few })
}

/// An item's records by price group, looking back as far as its prices count, from one reading. The page takes the item's line in the list, its details and all its
/// pieces' prices from it.
pub fn checked(store: &Store, name: &str, now: f64, world: Option<&str>) -> Answer<Checked> {
    let since = now - look_back(name, 7) as f64 * DAY;
    let listings = store.checked_listings(name, since, world)?;
    let every = Pieces { sold: Vec::new(), listed: listings.iter().filter(|one| !one.listing.sold).flat_map(lines).collect() };
    let groups = by_group(name, pieces(store, name, since, Some(&listings), world)?);
    let history = by_group(name, every);
    Ok(Checked { groups, history: history.iter().map(|(group, found)| (group.clone(), found.listed.clone())).collect() })
}

/// By shop and price for one: when it was first seen, and how many.
pub type CountedSeen = Ordered<(ShopId, Exact), (f64, i64)>;

/// The most of these rows that one visit saw, for each shop and price: on all pages of another player's shop, and in the player's own the most that
/// one picture showed, as 0.3 counted in every shop.
fn most_in_a_visit(rows: &[&Listing], places: &InPlaces) -> CountedSeen {
    let key = |row: &Listing| (row.shop().owned(), Exact(row.each));
    let visits = places.rows(rows.iter().copied(), key);
    let mut found = CountedSeen::default();
    for row in rows {
        let (first, _) = found.or_insert_with(key(row), || (row.time, 0));
        *first = first.min(row.time);
    }
    for ((key, _), times) in visits.iter() {
        if let Some((_, most)) = found.get_mut(key) {
            *most = (*most).max(*times);
        }
    }
    found
}

pub fn how_many(counted: &CountedSeen) -> i64 {
    counted.values().map(|(_, times)| times).sum()
}

/// The middle price of each of the last 7 days that has one, oldest first, from an item's listings of that time.
pub fn days<'a>(listings: impl IntoIterator<Item = &'a Listing>, now: f64) -> Answer<Vec<f64>> {
    let mut found: BTreeMap<i64, Vec<f64>> = BTreeMap::new();
    for row in listings.into_iter().filter(|row| !row.sold) {
        found.entry(whole_days(now - row.time).clamp(0.0, 6.0) as i64).or_default().push(row.each);
    }
    found.into_values().rev().map(middle).collect()
}

/// A low figure for an item whose listings mix cheap and dear ones of the same name, such as a clean piece of equipment beside scrolled ones (shop rows do not
/// show stats): the lower quartile of each shop's lowest price in its newest visit that had the item, over `days`, with `leave_out`'s shop left out. That is the
/// price at position floor((n - 1) / 4) of the n shops' prices, sorted from 0: the lowest for 3 or 4 shops, leaving out the single lowest from 5 shops and the
/// lowest two from 9, so one misread or joke listing does not make it. No ten-times rule, which would leave the clean ones out when most are scrolled, and no
/// sales (a sale of a name is as mixed as a listing). None below `ENOUGH_SHOPS` shops. It cannot tell apart different items of one name, so `verdict::judge` does
/// not ask it for those.
pub fn low(store: &Store, name: &str, now: f64, leave_out: &LeftOut, days: i64, world: Option<&str>) -> Answer<Option<MarketValue>> {
    let recorded = Recorded::of(store, name, now - days as f64 * DAY, world)?;
    let mut shops = lowest_of_shops(&recorded.offered(), leave_out, recorded.spots);
    if shops.len() < ENOUGH_SHOPS {
        return Ok(None);
    }
    shops.sort_by(f64::total_cmp);
    let how = format!("lowest quarter of {} shops", shops.len());
    Ok(shops.get((shops.len() - 1) / 4).map(|price| MarketValue { price: *price, how, what: What::Listed, seen: None }))
}

/// The last price the player listed an item for.
#[derive(Debug, Clone, PartialEq)]
pub struct OwnLast {
    /// The lowest and the highest price for one item; two when it was listed at several prices. None for equipment that needs a hover, since a shop's list does
    /// not show its stats, and for a name of equipment and of another item (Leaf): nothing says which piece a price was for.
    pub prices: Option<(f64, f64)>,
    /// The price and size of the bundle, when every row had the same.
    pub bundle: Option<(i64, i64)>,
    /// When the shop was last seen so.
    pub time: f64,
}

/// Whether any of the game's items with this name is equipment. Asked of the item table: the reader gives no category for a name that is in two (Leaf is an Etc
/// item and a hat).
pub fn may_be_equipment(name: &str) -> bool {
    items::all_named(name).any(|item| item.category == Category::Equip)
}

/// The last price the player listed an item for, from the newest record of their own shop that lists it: of its rows for sale, or of the sold ones when all are
/// sold. Any of the player's characters counts, and only visits marked as the own shop. None when there is none, or only prices for the player's own spot. It knows nothing of shops on the screen, so that
/// it can be asked for an item seen anywhere.
pub fn own_last(store: &Store, name: &str, world: Option<&str>) -> Answer<Option<OwnLast>> {
    let Some((time, mut rows)) = store.own_listings(name, world)? else { return Ok(None) };
    if needs_hover(name) || (may_be_equipment(name) && equipment::shared(name) == Some(Shared::Different)) {
        return Ok(Some(OwnLast { prices: None, bundle: None, time }));
    }
    if rows.iter().any(|row| !row.sold) {
        rows.retain(|row| !row.sold);
    }
    let mut prices: Option<(f64, f64)> = None;
    for row in &rows {
        let each = each(&row.id, &row.price, &row.per_bundle)?;
        prices = Some(prices.map_or((each, each), |(low, high)| (low.min(each), high.max(each))));
    }
    let bundle = rows.first().filter(|first| rows.iter().all(|row| (&row.price, &row.per_bundle) == (&first.price, &first.per_bundle)));
    let bundle = bundle.and_then(|row| row.price.whole().zip(row.per_bundle.whole()));
    Ok(Some(OwnLast { prices, bundle, time }))
}

/// A price for one item: whole, but with up to two decimals below 100, where a bundle's price for one can be a small part.
pub fn money(n: f64) -> String {
    if n >= 100.0 {
        let whole = (n + 0.5).floor();
        // A damaged record can have more than an `i64` holds, and Python writes all its digits
        return if whole < 9e18 { number_text(whole as i64, 0) } else { commas_in(&format!("{whole:.0}")) };
    }
    if n < 0.01 {
        return "<0.01".to_owned();
    }
    format!("{n:.2}").trim_end_matches('0').trim_end_matches('.').to_owned()
}

/// A bundle's size and price, "700 for 299,999"; None for a single item. Of what is sold as a whole stack, only how many it holds: its price is told already. A 1
/// there says no number, since a sold stack often stands as one.
pub fn bundle_words(price: &Field, size: &Field, item: Option<i64>) -> Option<String> {
    let (said, several) = (in_threes(size), size.number().is_some_and(|size| size > 1.0));
    if whole_stack(item) {
        return Some(if several { format!("a stack of {said}") } else { "a whole stack".to_owned() });
    }
    several.then(|| format!("{said} for {}", in_threes(price)))
}

fn commas_in(digits: &str) -> String {
    let mut found = String::new();
    for (at, digit) in digits.chars().enumerate() {
        if at > 0 && (digits.len() - at).is_multiple_of(3) {
            found.push(',');
        }
        found.push(digit);
    }
    found
}

/// As Python's `f"{number:,}"`. A damaged record can have a fraction.
fn in_threes(number: &Field) -> String {
    let written = match number {
        Field::Int(number) => return number_text(*number, 0),
        Field::Real(number) => python::json::repr_number(*number),
        Field::Text(_) | Field::Null => return String::new(),
    };
    match written.split_once('.') {
        Some((whole, rest)) if !written.contains('e') => whole.parse().map_or_else(|_| written.clone(), |whole: i64| format!("{}.{rest}", number_text(whole, 0))),
        _ => written,
    }
}

/// A price for one item beside a row on the game: as `money` below 100,000, so that it looks the same as the price in the row, and from there in three figures
/// (744K, 1.05M), as UI parts write prices.
pub fn brief(n: f64) -> String {
    if (n + 0.5).floor() < 100_000.0 { money(n) } else { short_price(n) }
}

/// What to say of a row's values on the game. A line takes the first of its texts that has room, the fullest first.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Words {
    /// On the row's line, or on the upper of two.
    pub beside: Vec<String>,
    /// In the player's own shop, where a value is known: both, on a line below.
    pub both: Vec<String>,
    /// There too: the value that is left where both have no room.
    pub one: Vec<String>,
    /// There too: the upper and the lower of two lines that have one value each, where the lower has no room for both.
    pub shared: Vec<String>,
}

/// Whether one of the texts of `value_words` has a price besides the row's own.
pub fn tells_market(words: &str) -> bool {
    words.contains("sold") || words.contains("list")
}

/// The words with the age of the value's newest price in whole days, when that is a day old or more, and without. No `now`: the age is not told.
fn with_age(words: String, value: &MarketValue, now: Option<f64>) -> Vec<String> {
    let days = now.zip(value.seen).map_or(0.0, |(now, seen)| whole_days(now - seen));
    if days >= 1.0 { vec![format!("{words}, {days:.0}d ago"), words] } else { vec![words] }
}

/// "2 shops list 320K-410K", or "1 shop sold 241K". `write`: how a price is written, and `to` stands between two.
pub fn few_words(few: &Few, write: fn(f64) -> String, to: &str) -> String {
    let price = |one: Option<&f64>| one.copied().map(write).unwrap_or_default();
    let (low, high, shops) = (price(few.prices.first()), price(few.prices.last()), few.prices.len());
    let does = match few.what {
        What::Sold => "sold",
        What::Listed if shops > 1 => "list",
        What::Listed => "lists",
    };
    format!("{shops} shop{} {does} {}", if shops > 1 { "s" } else { "" }, if low == high { low } else { format!("{low}{to}{high}") })
}

/// What an item's clean, average piece goes for, beside another piece of it, the fullest first.
pub fn average_words(value: &MarketValue, now: f64) -> Vec<String> {
    with_age(format!("{CLEAN_AVERAGE}: {} {}", value.what.word(), brief(value.price)), value, Some(now))
}

/// The row whose values `value_words` tells of.
#[derive(Debug, Clone, Copy)]
pub struct Beside {
    /// Its recorded price for one.
    pub each: f64,
    /// All that is said is for one item of a row that sells several.
    pub bundled: bool,
    /// In the player's own shop.
    pub own: bool,
    pub sold: bool,
    /// Asks for the age of a value.
    pub now: Option<f64>,
    /// False while the records refuse: nothing is said of the market.
    pub read: bool,
}

/// The sold and the listed value in words, each with its age, where it has one, and without.
fn told(values: &Values, now: Option<f64>) -> ((String, String), (String, String)) {
    let one = |what: What, value: &Option<MarketValue>| {
        let said = format!("{} {}", what.word(), value.as_ref().map_or_else(|| UNKNOWN.to_owned(), |value| brief(value.price)));
        let aged = value.as_ref().and_then(|value| with_age(said.clone(), value, now).into_iter().next());
        (aged.unwrap_or_else(|| said.clone()), said)
    };
    (one(What::Sold, &values.sold), one(What::Listed, &values.listed))
}

/// "market sold 130, listed 150", the fullest first. `unit`: " each", or nothing.
fn both_words(values: &Values, now: Option<f64>, unit: &str) -> Vec<String> {
    let ((old_buyers, buyers), (old_sellers, sellers)) = told(values, now);
    let mut both = Vec::new();
    if (&old_buyers, &old_sellers) != (&buyers, &sellers) {
        both.push(format!("market {old_buyers}, {old_sellers}"));
    }
    both.push(format!("market {buyers}, {sellers}{unit}"));
    both
}

/// What to say of the market where the item stands in no row: both values, or the few prices there are, or that nothing is known, the fullest first.
pub fn market_words(values: &Values, few: &FewPrices, now: Option<f64>, each: bool) -> Vec<String> {
    if values.sold.is_some() || values.listed.is_some() {
        return both_words(values, now, if each { " each" } else { "" });
    }
    let some = few.sold.as_ref().or(few.listed.as_ref()).map(|few| few_words(few, brief, "-"));
    vec![some.unwrap_or_else(|| format!("market {UNKNOWN}"))]
}

/// What to say of a row's recorded value and the item's market values, `UNKNOWN` for one that is not known. Another player's shop has the sold one alone
/// (`GroupPrices::beside`); in the player's own both have a line. Where only one value has room, it is the sold one, which the percent compares with, or the listed
/// one where no sold one is known. The recorded value gives way first, since the row itself shows its price, and then the word "market". Beside a sold row that
/// word stays, since "sold 1,190" would read as what this row went for. Of a price group, `few` are the prices there are where it has no value; its age gives way
/// before all else.
pub fn value_words(row: Beside, values: &Values, few: &FewPrices) -> Words {
    let unit = if row.bundled { " each" } else { "" };
    let recorded = format!("{}{unit}", brief(row.each));
    let only = |beside: Vec<String>| Words { beside, ..Words::default() };
    let Some(value) = values.sold.as_ref().or(values.listed.as_ref()) else {
        if !row.read {
            return only(vec![recorded]);
        }
        return only(match few.sold.as_ref().or(few.listed.as_ref()).map(|few| few_words(few, brief, "-")) {
            None => vec![format!("{recorded}, market {UNKNOWN}")],
            Some(some) => vec![format!("{recorded}, {some}"), some],
        });
    };
    let said = format!("{} {}", value.what.word(), brief(value.price));
    let one = vec![format!("market {said}{unit}"), if row.sold { recorded.clone() } else { format!("{said}{unit}") }];
    if !row.own {
        return only([with_age(format!("{recorded}, market {said}"), value, row.now), one].concat());
    }
    let ((_, buyers), (_, sellers)) = told(values, row.now);
    let mut both = both_words(values, row.now, unit);
    if !row.sold {
        both.push(format!("{buyers}, {sellers}{unit}"));
    }
    let shared = vec![format!("{recorded}, market {buyers}"), format!("market {sellers}{unit}")];
    Words { beside: vec![recorded], both, one, shared }
}

/// The last own price in figures: "1,050", or the lowest and the highest, "900-1,200". "" where nothing says of which piece it was.
pub fn own_price(last: &OwnLast) -> String {
    let Some((low, high)) = last.prices.map(|(low, high)| (money(low), money(high))) else { return String::new() };
    if low == high { low } else { format!("{low}-{high}") }
}

/// What to say of the last own price on the game, the fullest first: with its age in whole days, when it is a day old or more, and without. `each` says that the
/// price is for one item, beside a row that sells several in a bundle.
pub fn own_words(last: &OwnLast, now: f64, each: bool) -> Vec<String> {
    let (words, days) = (format!("yours {}{}", own_price(last), if each { " each" } else { "" }), whole_days(now - last.time));
    if days >= 1.0 { vec![format!("{words}, {days:.0}d ago"), words] } else { vec![words] }
}

/// How far a price for one item is from a market value, in whole percent, halves rounded away from zero: 975 against 1000 is -3. Worked out as
/// (each - market) * 100 / market, so that 1025 against 1000 is exactly 2.5.
pub fn percent(each: f64, market: f64) -> i64 {
    let exact = (each - market) * 100.0 / market;
    let rounded = (exact.abs() + 0.5).floor() as i64;
    if exact < 0.0 { -rounded } else { rounded }
}

/// A time and a price.
pub type Point = (f64, f64);

/// At most `MOST_POINTS`: when there are more, the median of each of that many equal spans of time. Follows `_points`.
fn thinned(points: Vec<Point>, start: f64, end: f64) -> Vec<Point> {
    if points.len() <= MOST_POINTS {
        return points;
    }
    let width = (end - start) / MOST_POINTS as f64;
    let mut spans: BTreeMap<i64, Vec<f64>> = BTreeMap::new();
    for (time, price) in points {
        spans.entry((((time - start) / width) as i64).min(MOST_POINTS as i64 - 1)).or_default().push(price);
    }
    spans.into_iter().filter_map(|(span, prices)| Some((start + (span as f64 + 0.5) * width, median(prices)?))).collect()
}

fn in_order(mut points: Vec<Point>) -> Vec<Point> {
    points.sort_by(|one, two| one.0.total_cmp(&two.0).then(one.1.total_cmp(&two.1)));
    points
}

/// A listing with a line for each of its checked pieces, and one for its other rows: alike rows can have other stats. Follows `_lines`.
fn lines(one: &CheckedListing) -> Vec<Line> {
    let with = |rows: i64| Listing { rows, ..one.listing.clone() };
    let mut found: Vec<Line> = one.checks.iter().map(|(check, slot)| Line { row: with(1), check: Some(check.clone()), slot: *slot }).collect();
    let others = one.alike - one.checks.len() as i64;
    if others > 0 {
        found.push(with(others).into());
    }
    found
}

/// A row of the page's table of who lists an item now, with its percent against the sold value.
#[derive(Debug, Clone, PartialEq)]
pub struct ListedLine {
    pub line: Line,
    pub against_sold: Option<i64>,
    /// It is the price of the shop's spot, and is compared with nothing.
    pub spot: bool,
}

fn listed_lines(cheapest: &[Line], sold: Option<&MarketValue>, spots: SpotPrices) -> Vec<ListedLine> {
    let line = |line: &Line| {
        let spot = spots.has(line.row.each);
        ListedLine { line: line.clone(), against_sold: sold.filter(|_| !spot).map(|sold| percent(line.row.each, sold.price)), spot }
    };
    cheapest.iter().take(MOST_LISTINGS).map(line).collect()
}

fn cheapest_first(mut rows: Vec<Line>) -> Vec<Line> {
    rows.sort_by(|one, two| one.row.each.total_cmp(&two.row.each).then(two.row.time.total_cmp(&one.row.time)));
    rows
}

/// The prices of the last 7 days, the first one first.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct History {
    pub listed: Vec<Point>,
    pub sold: Vec<Point>,
}

/// The figures of an item that needs no hover.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Summary {
    pub values: Values,
    pub average_sold: Option<f64>,
    pub average_listed: Option<f64>,
    pub lowest_listed: Option<f64>,
    pub highest_listed: Option<f64>,
    pub seen_sold: i64,
    pub seen_listed: i64,
}

/// Everything the page shows about an item that needs no hover, but for the player's own last price (`own_last`).
#[derive(Debug, Clone, PartialEq)]
pub struct InFull {
    pub id: Field,
    pub category: Field,
    /// Several of the game's items have this name, so the prices can be of different ones.
    pub several_items: bool,
    pub summary: Summary,
    pub listings: Vec<ListedLine>,
    pub history: History,
    /// How many prices were for a spot, and count for nothing else here.
    pub for_spots: usize,
}

/// Everything the page shows about an item that needs no hover (else `piece`), from the last 7 days.
pub fn item(store: &Store, name: &str, now: f64, world: Option<&str>) -> Answer<InFull> {
    let since = now - WEEK;
    let (recorded, nobody) = (Recorded::of(store, name, since, world)?, LeftOut::default());
    let offered = recorded.offered();
    let current = cheapest_first(newest_by_shop(&offered, &nobody).into_iter().copied().cloned().map(Line::from).collect());
    let (id, category) = store.identity(name)?;
    // Never one for all pieces of a name
    let values = if needs_hover(name) { Values::default() } else { Values { sold: recorded.sold_value(&nobody)?, listed: recorded.listed_value(&nobody)? } };
    let places = store.in_places(name, since)?;
    let (were_sold, were_listed) = (recorded.seen_sold(&places), recorded.seen_listed(&places));
    let average = |seen: &CountedSeen| mean(seen.keys().map(|(_, each)| each.0));
    let asked = recorded.asked().iter().rev().map(|row| (row.time, row.each)).collect();
    let mut priced = current.iter().map(|line| line.row.each).filter(|each| !recorded.spots.has(*each));
    let paid = in_order(were_sold.iter().map(|((_, each), (first, _))| (*first, each.0)).collect());
    Ok(InFull {
        id,
        category,
        several_items: matches!(equipment::shared(name), Some(Shared::Different | Shared::NotKnown)),
        listings: listed_lines(&current, values.sold.as_ref(), recorded.spots),
        summary: Summary {
            values,
            average_sold: average(&were_sold),
            average_listed: average(&were_listed),
            highest_listed: priced.clone().next_back(),
            lowest_listed: priced.next(),
            seen_sold: how_many(&were_sold),
            seen_listed: how_many(&were_listed),
        },
        history: History { listed: thinned(asked, since, now), sold: thinned(paid, since, now) },
        for_spots: recorded.for_spots(),
    })
}

/// Everything the page shows about the pieces of one price group.
#[derive(Debug, Clone, PartialEq)]
pub struct Piece {
    pub values: Values,
    pub highest_listed: Option<f64>,
    pub few: FewPrices,
    pub pieces: Pieces,
    pub listings: Vec<ListedLine>,
    /// The item's lines that count for no price, the cheapest first.
    pub unchecked: Vec<Line>,
    pub history: History,
}

/// Everything the page shows about the pieces of one price group, of an item that needs a hover: all of it from these pieces alone, but for `unchecked`. The
/// history is of the last 7 days, all else of as many as `found` has. No `group`: of an item of which none is known.
pub fn piece(found: &Checked, group: Option<&Group>, now: f64) -> Answer<Piece> {
    let group = group.cloned().map(Some); // the lines without a group are never a piece's
    let own = group.as_ref().and_then(|group| found.groups.get(group)).cloned().unwrap_or_default();
    let GroupPrices { values, few } = of_group(Some(&own), &LeftOut::default())?;
    let since = now - WEEK;
    let nobody = found.groups.get(&None).cloned().unwrap_or_default();
    let seen = group.as_ref().and_then(|group| found.history.get(group)).map_or(&[][..], Vec::as_slice);
    let point = |line: &Line| (line.row.time >= since).then_some((line.row.time, line.row.each));
    let asked = seen.iter().rev().filter_map(point).collect();
    let paid = in_order(own.sold.iter().filter_map(point).collect());
    Ok(Piece {
        highest_listed: own.listed.iter().map(|line| line.row.each).reduce(f64::max),
        listings: listed_lines(&cheapest_first(own.listed.clone()), values.sold.as_ref(), SpotPrices::NONE),
        unchecked: cheapest_first([nobody.sold, nobody.listed].concat()),
        history: History { listed: thinned(asked, since, now), sold: thinned(paid, since, now) },
        values,
        few,
        pieces: own,
    })
}
