//! What single cells and texts of the page say.

use std::collections::BTreeSet;

use reader::tables::{equipment, straight};
use types::ui::check::{BIGGEST, EARLIEST_TIME, LATEST_TIME};
use types::ui::format::{number_text, short_price};

use super::{Action, Cell, Value};
use crate::checks::Check;
use crate::db::{Answer, Trouble};
use crate::field::Field;
use crate::groups::{self, CLEAN_AVERAGE, Group};
use crate::prices::{self, DAY, Few, GroupPrices, Line, MarketValue, Pieces, What};
use crate::shops::LeftOut;
use crate::spot_price::SPOT;
use crate::stacks::whole_stack;
use crate::store::Listing;
use crate::under_mouse::stats_text;

/// Letters shown of each text; the longest name of the item table has 54.
pub const NAME: usize = 60;
pub const SELLER: usize = 20;
pub const TITLE: usize = 50;
const MAP: usize = 40;
pub const ASKED: usize = 40;
pub const PROBLEM: usize = 300;
pub const WORLD: usize = 20;
/// Letters shown of a piece's stats: ten of them, as many as an item has, take 175 with three figures and two added to each.
pub const STATS: usize = 180;
/// Letters shown of the verdict on a hovered item, as many as a text can have.
pub const VERDICT: usize = 500;

pub const NONE: &str = "–";
pub const NOT_CHECKED: &str = "not checked";
pub const UNFIT: &str = "its stats fit no such piece";
pub const NONE_CHECKED: &str = "none checked: hover one";
pub const NONE_YET: &str = "none checked";

/// A text from the game, the store or the player as a part can hold it: cut to so many letters.
pub fn words(text: &str, most: usize) -> String {
    if python::count(text) <= most { text.to_owned() } else { format!("{}…", python::start(text, most.saturating_sub(1))) }
}

/// The same, None where it is empty.
pub fn note(text: Option<&str>, most: usize) -> Option<String> {
    text.filter(|text| !text.is_empty()).map(|text| words(text, most))
}

/// A text or a number of the store, as Python writes it.
pub fn said(field: &Field) -> String {
    match field {
        Field::Null => String::new(),
        Field::Int(number) => number.to_string(),
        Field::Real(number) => python::json::repr_number(*number),
        Field::Text(text) => text.clone(),
    }
}

/// Python's `'s' * (n != 1)`.
pub fn s(many: i64) -> &'static str {
    if many == 1 { "" } else { "s" }
}

/// With a comma after every three digits.
pub fn commas(number: i64) -> String {
    number_text(number, 0)
}

/// Whether a part may hold this number.
pub fn is_number(number: f64) -> bool {
    number.is_finite() && number.abs() <= BIGGEST as f64
}

pub fn none() -> Cell {
    Cell::text(NONE)
}

/// A cell with a note, where there is one.
pub fn noted(cell: Cell, note: Option<String>) -> Cell {
    Cell { note, ..cell }
}

/// A price for one item: in mesos, with two decimals below 100 where it has them, and "–" for one that cannot be shown.
pub fn money(price: Option<f64>) -> Cell {
    let Some(n) = price.filter(|n| is_number(*n) && *n >= 0.0) else { return none() };
    if n >= 100.0 || n.fract() == 0.0 {
        return Cell::price(n);
    }
    if n < 0.01 {
        return Cell::text(prices::money(n));
    }
    let rounded: f64 = format!("{n:.2}").parse().unwrap_or(n);
    Cell { decimals: Some(2), ..Cell::number(rounded) }
}

pub fn figure(number: &Field, unit: Option<String>) -> Cell {
    match number {
        Field::Int(n) if n.unsigned_abs() <= BIGGEST.unsigned_abs() => Cell { unit, ..Cell::number(*n) },
        Field::Real(n) if is_number(*n) => Cell { unit, ..Cell::number(*n) },
        _ => none(),
    }
}

pub fn age(time: f64) -> Cell {
    if (EARLIEST_TIME as f64..=LATEST_TIME as f64).contains(&time) { Cell::time(time).time_form("age") } else { none() }
}

/// `prices::percent`, or None where there is nothing to compare.
pub fn percent(each: f64, against: Option<f64>) -> Option<i64> {
    let against = against.filter(|against| is_number(*against) && *against > 0.0)?;
    is_number(each).then(|| prices::percent(each, against))
}

/// The player's thresholds of a deal, in percent.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Deals {
    pub good: i64,
    pub bad: i64,
}

impl Deals {
    /// How far a price is from the sold value, as a chip, or "–" where there is none: ▼ in the tone for good below it and ▲ in the tone for bad above it, at full
    /// strength from the player's threshold on, and at two thirds from half of it. `plain` marks no deal: the percent alone.
    pub fn chip(self, percent: Option<i64>, plain: bool) -> Value {
        let Some(p) = percent else { return NONE.into() };
        let cell = Cell::text(percent_text(p)).chip();
        if plain || p == 0 {
            return cell.into();
        }
        let limit = if p < 0 { self.good } else { self.bad };
        // A threshold of 0: every price below, or above, is a full deal
        let share = if limit.signum() * p.signum() > 0 { p as f64 / limit as f64 } else { 1.0 };
        let strength = if share >= 1.0 {
            3
        } else if share >= 0.5 {
            2
        } else {
            1
        };
        let (tone, mark) = if p < 0 { ("good", "down") } else { ("bad", "up") };
        cell.tone(tone).mark(mark).strength(strength).into()
    }

    /// The same for a place that is looked at for a second: a chip stands only where the threshold is reached, and every other percent is a text.
    pub fn chip_of_a_deal(self, percent: Option<i64>, plain: bool) -> Value {
        match percent {
            Some(p) if plain || !((p < 0 && p <= self.good) || (p > 0 && p >= self.bad)) => percent_text(p).into(),
            _ => self.chip(percent, plain),
        }
    }
}

fn percent_text(p: i64) -> String {
    if p == 0 { "0%".to_owned() } else { format!("{p:+}%") }
}

/// What a hover read of a piece: `DEX 9 (+3), LUK 10 (+10), 0 enhancements left`, the part that scrolls added in brackets.
pub fn stats_words(check: Option<&Check>) -> String {
    check.map_or_else(|| NOT_CHECKED.to_owned(), |check| stats_text(&check.stats, check.slots))
}

pub fn ago(time: f64, now: f64) -> String {
    let days = prices::whole_days(now - time);
    if days < 1.0 { "today".to_owned() } else { format!("{days:.0} day{} ago", if days == 1.0 { "" } else { "s" }) }
}

/// "2 shops list 320K to 410K, newest 12 days ago", the age from one day on: the list's "Last seen" is of any piece of the name.
pub fn few(few: &Few, now: f64) -> String {
    let newest = few.seen.filter(|seen| now - seen >= DAY).map(|seen| format!(", newest {}", ago(seen, now)));
    prices::few_words(few, short, " to ") + &newest.unwrap_or_default()
}

/// "5 pieces, 3 shops".
pub fn pieces<'a>(lines: impl Iterator<Item = &'a Line> + Clone) -> String {
    let many: i64 = lines.clone().map(|line| line.row.rows).sum();
    let shops = lines.map(|line| line.row.shop()).collect::<BTreeSet<_>>().len() as i64;
    format!("{} piece{}, {} shop{}", commas(many), s(many), commas(shops), s(shops))
}

/// The sold and the listed value of a price group, each with the pieces it rests on; else its few prices, or why there is none, `none_checked` where nothing was
/// checked. Follows `_of_pieces`.
pub fn of_pieces(found: &Pieces, now: f64, none_checked: &str) -> Answer<[Cell; 2]> {
    let GroupPrices { values, few: some } = prices::of_group(Some(found), &LeftOut::default())?;
    let any = found.every().next().is_some();
    let cell = |what: What, value: Option<MarketValue>, some: Option<Few>, lines: &[Line]| match (value, some) {
        (Some(value), _) => {
            let newest = ago(value.seen.unwrap_or(now), now);
            money(Some(value.price)).note(format!("{}, newest {newest}", pieces(lines.iter())))
        }
        (None, Some(some)) => none().note(few(&some, now)),
        // "none checked" is wrong where one of the other kind was
        (None, None) => none().note(if any { format!("no {} one checked", what.word()) } else { none_checked.to_owned() }),
    };
    Ok([cell(What::Sold, values.sold, some.sold, &found.sold), cell(What::Listed, values.listed, some.listed, &found.listed)])
}

/// The lowest price among a price group's pieces for sale, with its own age from one day on: the newest one, of which "Listed" tells, can be another shop's.
pub fn lowest(listed: &[Line], now: f64) -> Cell {
    let less = |one: &Line, other: &Line| one.row.each < other.row.each || (one.row.each == other.row.each && one.row.time > other.row.time);
    let Some(line) = listed.iter().reduce(|best, one| if less(one, best) { one } else { best }) else { return none() };
    noted(money(Some(line.row.each)), (now - line.row.time >= DAY).then(|| format!("seen {}", ago(line.row.time, now))))
}

/// What the pieces of a price group cost, in few words: below a button that sets it. What they sold for, or else what shops ask, always with its word: an item's
/// details are no shop, and there both stand in the figures.
pub fn leads_to(found: &Pieces, now: f64, none_checked: &str) -> Answer<String> {
    let GroupPrices { values, few: some } = prices::of_group(Some(found), &LeftOut::default())?;
    if let Some(value) = values.sold.or(values.listed) {
        let old = value.seen.filter(|seen| now - seen >= DAY).map(|seen| format!(", newest {}", ago(seen, now)));
        return Ok(format!("{} {}{}", value.what.word(), short(value.price), old.unwrap_or_default()));
    }
    Ok(some.sold.or(some.listed).map_or_else(|| none_checked.to_owned(), |some| few(&some, now)))
}

/// The Type of a piece whose name several kinds of equipment have (Blue Moon is a top and an earring), else None.
fn type_of(group: &Group) -> Option<&'static str> {
    let several = equipment::of(&group.name, None, None).any(|piece| piece.kind() != group.kind);
    several.then(|| groups::type_name(group.kind))
}

/// A price group by its full name: "clean, average" with its stats below, or the stats alone.
pub fn called(group: &Group) -> Cell {
    let (kind, stats) = (type_of(group), groups::full(group));
    if groups::is_average(group) {
        return Cell::text(CLEAN_AVERAGE).note(kind.map_or_else(|| stats.clone(), |kind| format!("{kind}, {stats}")));
    }
    noted(Cell::text(stats), kind.map(str::to_owned))
}

/// A price group in few letters, for a button's id: the item's ID, each total and what is left.
pub fn code(group: &Group) -> String {
    let id = equipment::of(&group.name, None, Some(group.kind)).next().map_or(0, |piece| piece.id);
    let numbers: Vec<String> = group.totals.iter().map(|(_, total)| total).chain([&group.left]).map(i64::to_string).collect();
    format!("{id} {}", numbers.join("."))
}

/// A market value with what it rests on, and how old the newest price behind it is, where that is known; or `why` there is none.
pub fn value(value: Option<&MarketValue>, why: &str, now: f64) -> Cell {
    let Some(value) = value else { return none().note(why) };
    let how = value.seen.map_or_else(|| value.how.clone(), |seen| format!("{}, last seen {}", value.how, ago(seen, now)));
    money(Some(value.price)).note(words(&how, NAME))
}

pub fn seen(what: &str, times: i64) -> String {
    match times {
        0 => format!("not seen {what}"),
        1 => format!("seen {what} once"),
        _ => format!("seen {what} {} times", commas(times)),
    }
}

/// The stats of a line of an item in full, with the slot its piece stands in, or how many alike rows were not checked.
pub fn stats(line: &Line) -> Cell {
    let rows = line.row.rows;
    let note = line.slot.filter(|slot| *slot != 0).map(|slot| format!("slot {slot}")).or_else(|| (rows > 1).then(|| format!("{rows} rows")));
    noted(Cell::text(stats_words(line.check.as_ref())), note)
}

/// What a covered row says of itself below its price: "covered now", and from 10 seconds on when it was read. So short that it wraps on no page.
pub fn covered(age: i64) -> String {
    match age {
        ..10 => "covered now".to_owned(),
        10..60 => format!("{age} s ago"),
        _ => format!("{} min ago", age / 60),
    }
}

/// "2 rows are covered: last read up to 20 s ago". `ages`, one or more, are in whole steps of 10 seconds, or of a minute, so the oldest was read before the next
/// step.
pub fn covered_rows(ages: &[i64]) -> String {
    let oldest = ages.iter().copied().max().unwrap_or(0);
    let ago = if oldest < 50 { format!("{} s", oldest + 10) } else { format!("{} min", oldest / 60 + 1) };
    let rows = if ages.len() == 1 { "1 row is".to_owned() } else { format!("{} rows are", ages.len()) };
    format!("{rows} covered: last read up to {ago} ago")
}

/// What was read of a row that is covered now.
pub fn remembered(cell: Cell) -> Cell {
    cell.tone("remembered")
}

/// An item's name with its icon: by its ID, or by its name where no ID is known.
pub fn named(name: &str, id: Option<i64>, note: Option<String>) -> Cell {
    let shown = words(name, NAME);
    let cell = match id.filter(|id| (1..=BIGGEST).contains(id)) {
        Some(id) => Cell::text(shown).item(id),
        None => Cell::text(shown.clone()).item(shown.as_str()),
    };
    noted(cell, note)
}

/// The seller with the shop's title, or that the name did not read.
pub fn seller(row: &Listing) -> Cell {
    let name = row.seller.as_ref().map_or_else(|| Cell::text("Not read").tone("unknown"), |seller| Cell::text(words(seller, SELLER)));
    let cell = noted(name, note(row.title.as_deref(), TITLE));
    if row.own == Some(true) { cell.tone("info").unit("your shop") } else { cell }
}

/// The title of the prices in a table of several items, by the numbers of those in it: a stack of throwing stars has no price for each star.
pub fn price_title(ids: impl IntoIterator<Item = Option<i64>>) -> &'static str {
    if ids.into_iter().any(whole_stack) { "Price, each or stack" } else { "Price, each" }
}

pub fn place(row: &Listing) -> String {
    let or = |text: String, other: &str| if text.is_empty() { other.to_owned() } else { text };
    format!("Ch {} · {}", or(words(&said(&row.channel), 5), "?"), or(words(row.map.as_deref().unwrap_or(""), MAP), "map not read"))
}

pub fn sold() -> Cell {
    Cell::text("SOLD").tone("info").chip()
}

/// In place of a percent, beside the price of a shop's spot.
pub fn spot() -> Cell {
    Cell::text(SPOT).chip().hint("One cheap thing for a very high price: this shop probably sells its spot")
}

pub fn stock(row: &Listing, is_sold: bool) -> Answer<Cell> {
    if is_sold {
        return Ok(sold());
    }
    let size = row.per_bundle.whole().ok_or(Trouble::Broken("a listing has no whole number for its bundle"))?;
    if whole_stack(row.id.whole()) {
        return Ok(figure(&Field::Int(1), Some(format!("stack of {}", commas(size)))));
    }
    Ok(figure(&row.count, (size > 1).then(|| format!("× {}", commas(size)))))
}

pub fn short(n: f64) -> String {
    if n >= 100.0 { short_price(n) } else { prices::money(n) }
}

/// A name as a search compares it: any case, either apostrophe.
pub fn plain(name: &str) -> String {
    straight(name).to_lowercase()
}

/// What the same shop asked before, when it has changed its price.
pub fn was(row: &Listing) -> Option<String> {
    let was = row.was.filter(|was| is_number(*was) && *was > 0.0 && is_number(row.each) && *was != row.each)?;
    Some(format!("{} from {}", if was > row.each { "down" } else { "up" }, short(was)))
}

pub fn group_words(name: &str, check: &Check) -> String {
    match groups::group_of(name, check) {
        None => stats_words(Some(check)),
        Some(group) if groups::is_average(&group) => CLEAN_AVERAGE.to_owned(),
        Some(group) => groups::full(&group),
    }
}

/// A button that sets a price group.
pub fn button(text: impl Into<String>, id: String, action: Action) -> Cell {
    Cell::button(plugin::Button::new(text, action).id(id))
}
