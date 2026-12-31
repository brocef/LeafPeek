//! Every recorded item, an item in full, and the newest listings.

use std::collections::{BTreeSet, HashMap};

use plugin::{Chart, Chips, Choice, Reference, Series, TimeRange};
use types::ui::Number;

use super::cells::{
    ASKED, Deals, NAME, NONE, NONE_CHECKED, NOT_CHECKED, STATS, UNFIT, WORLD, age, button, called, code, commas, figure, group_words, is_number, leads_to, lowest, money, named,
    none, note, noted, of_pieces, percent, pieces, place, plain, price_title, said, seen, seller, short, sold, spot, stats, stats_words, stock, value, was, words,
};
use super::room::{AGAIN, Draft, LINES, Lines, OPENING, neutral};
use super::shop::Opened;
use super::{ALL, Action, Cell, IN_FULL, ITEMS, NEWEST, Page, Place, Row, Table, TableRow, Value};
use crate::checks::needs_hover;
use crate::db::{Answer, Trouble};
use crate::field::Field;
use crate::groups::{self, CLEAN_AVERAGE, Group};
use crate::ordered::Ordered;
use crate::prices::{self, DAY, EQUIPMENT_DAYS, Groups, History, JOKE, Line, ListedLine, Pieces, Values, WEEK, What};
use crate::shops::LeftOut;
use crate::spot_price::{SPOT, SpotPrices};
use crate::stacks::whole_stack;
use crate::store::{Item, Listing};
use crate::worlds::counts_for;

/// Rows of a page of items, and of a page of the newest listings.
const ITEMS_SHOWN: i64 = 15;
const NEWEST_SHOWN: i64 = 10;
/// Lines at most of the rows that were not checked, which count for no price.
const UNCHECKED: usize = 5;
/// The items' categories, in the order of the game's inventory.
const KINDS: [&str; 5] = ["Equip", "Use", "Etc", "Setup", "Cash"];
/// The id of the button that ends a search.
const EVERY_ITEM: &str = "all items";
/// Where it is not known in which world a listing was.
const NO_WORLD: &str = "World\u{a0}?";
const NO_AVERAGE: &str = "open it for its stats";
const LEFT: &str = "Enhancements left";

fn columns(titles: &[&str]) -> Vec<String> {
    titles.iter().map(|title| (*title).to_owned()).collect()
}

/// Gives a table's rows their ids: the table, which of the rows of that name it is, and the name, so that a row opened stays with its item when the list changes.
#[derive(Default)]
struct Keys(HashMap<(String, String), i64>);

impl Keys {
    fn next(&mut self, kind: &str, name: &str) -> String {
        let name = words(name, NAME);
        let many = self.0.entry((kind.to_owned(), name.clone())).or_default();
        *many += 1;
        format!("{kind} {many} {name}")
    }
}

/// How long ago a price group was seen: 0 where it was not.
fn last_seen(found: Option<&Pieces>) -> f64 {
    found.and_then(|found| found.every().map(|line| line.row.time).reduce(f64::max)).unwrap_or(0.0)
}

/// Where a page of a table begins, when the list can have become shorter.
fn begins(wanted: i64, total: i64, shown: i64) -> i64 {
    wanted.min((total - 1).max(0) / shown * shown)
}

/// A table of one row, with a title above each cell.
fn figures(cells: Vec<(&str, Value)>, title: String) -> Table {
    let (titles, cells): (Vec<_>, Vec<_>) = cells.into_iter().unzip();
    Table::new(columns(&titles), vec![TableRow::new(cells)]).title(title)
}

/// What the parts of one opened item have in common.
struct Shown<'a> {
    name: &'a str,
    opened: &'a Opened,
    /// The id of the row that it is opened under, "" for the item searched.
    key: &'a str,
    now: f64,
    /// " in Windia", or "".
    here: String,
    /// Whether it is the one opened last.
    last: bool,
}

impl Shown<'_> {
    /// The most lines of each of its tables.
    fn most(&self) -> usize {
        if self.last { LINES[0].0 } else { LINES[0].1 }
    }

    /// What the ids of its buttons begin with after their first word.
    fn place(&self) -> &str {
        let place = self.key.strip_suffix(&format!(" {}", words(self.name, NAME))).unwrap_or(self.key);
        if place.is_empty() { "search" } else { place }
    }

    fn set_to(&self, group: Option<Group>) -> Action {
        Action::SetTo { place: self.opened.place.clone(), group, key: self.key.to_owned() }
    }
}

/// The item that was searched, as its figures name it.
#[derive(Debug, Clone, Copy)]
struct Titled<'a> {
    id: &'a Field,
}

impl Page {
    /// A row that opens its item under it, and the parts there.
    pub(super) fn row(&mut self, key: String, name: &str, cells: Vec<Value>, opened: Opened) -> (TableRow, Vec<Draft>) {
        let detail = if self.opened.contains(&key) {
            self.apart(IN_FULL, name, |page| page.item(name, &opened, &key, None)).unwrap_or_else(|notice| vec![notice.into()])
        } else {
            vec![Row::text(if self.clicked.contains(&key) { AGAIN } else { OPENING }).tone("neutral").into()]
        };
        let row = TableRow { id: Some(key.clone()), action: Some(Action::Unfold(key)), ..TableRow::new(cells) };
        (row, detail)
    }

    /// Every recorded item, or those with the words searched; the item in full when the words are its whole name, or fit no other.
    pub(super) fn items_section(&mut self, deals: Deals) -> Answer<Draft> {
        let mut found = self.store.items(self.now() - WEEK)?;
        let (mut title, mut parts, mut searched, mut exact) = (ITEMS.to_owned(), Vec::new(), 0, None);
        let asked = words(&self.asked, ASKED);
        if !self.asked.is_empty() {
            let wanted = plain(&self.asked);
            found.retain(|item| plain(&item.name).contains(&wanted));
            let at = found.iter().position(|item| plain(&item.name) == wanted).or((found.len() == 1).then_some(0));
            exact = at.map(|at| found.remove(at));
            title = exact.as_ref().map_or_else(|| format!("Items called “{asked}”"), |item| words(&item.name, NAME));
            if let Some(item) = &exact {
                let opened = Opened::of(&item.name, deals);
                let titled = Titled { id: &item.id };
                parts = self.apart(IN_FULL, &item.name, |page| page.item(&item.name, &opened, "", Some(titled))).unwrap_or_else(|notice| vec![notice.into()]);
                searched = parts.len();
            }
            let button = plugin::Button::new("Show all items", Action::Everything).id(EVERY_ITEM);
            parts.push(Row::new(vec![button.into()]).tone("neutral").into());
            if exact.is_some() && found.is_empty() {
                return Ok(Draft::Section { title, parts, searched });
            }
        }
        let mut empty = if self.asked.is_empty() {
            "Nothing recorded yet. LeafPeek records every player shop you open in the game, once it has read the seller's name or the shop's title.".to_owned()
        } else {
            format!("Nothing recorded is called “{asked}”.")
        };
        if !found.is_empty() {
            parts.push(self.kinds(&found).into());
            if self.kind != ALL {
                found.retain(|item| item.category.text().is_some_and(|category| self.kind == format!("kind {category}")));
                empty = "Nothing recorded in this category.".to_owned();
            }
        }
        let total = found.len() as i64;
        let first = begins(self.first, total, ITEMS_SHOWN);
        let (mut rows, mut details, mut keys) = (Vec::new(), Vec::new(), Keys::default());
        for item in found.iter().skip(usize::try_from(first).unwrap_or(0)).take(ITEMS_SHOWN as usize) {
            let figures = self.figures(item);
            let figures = self.told_of("An item's figures in the list", &item.name, figures).unwrap_or_else(|_| vec![NONE.into(); 5]);
            let average = groups::average(&item.name, None).map(|_| CLEAN_AVERAGE.to_owned());
            let below: Vec<String> = [Some(said(&item.category)).filter(|category| !category.is_empty()), average].into_iter().flatten().collect();
            let mut cells: Vec<Value> = vec![named(&item.name, item.id.whole(), note(Some(&below.join(" · ")), NAME)).into()];
            cells.extend(figures);
            let (row, detail) = self.row(keys.next("item", &item.name), &item.name, cells, Opened::of(&item.name, deals));
            rows.push(row);
            details.push(detail);
        }
        let any = !rows.is_empty();
        let mut table = Table::new(columns(&["Item", "Sold", "Listed", "Lowest now", "7 days", "Last seen"]), rows).empty(empty);
        table.title = exact.map(|_| "Other items with these words".to_owned());
        (table.id, table.total, table.offset, table.page) = (Some("items".to_owned()), Some(total), Some(first), Some(Action::ItemsPage));
        parts.push(Draft::Table { table, details });
        if any {
            let within = self.within_above()?;
            let line = format!("“Sold”, “Listed” and “Lowest now” are of the last 7 days{within}, and of the last {EQUIPMENT_DAYS} days for equipment that takes scrolls.");
            parts.push(neutral(line).into());
        }
        Ok(Draft::Section { title, parts, searched })
    }

    /// The categories to choose from.
    fn kinds(&self, found: &[Item]) -> Chips<Action> {
        let mut choices = vec![Choice { id: ALL.to_owned(), text: "All".to_owned(), count: Some((found.len() as i64).into()) }];
        for kind in KINDS {
            let (id, many) = (format!("kind {kind}"), found.iter().filter(|item| item.category.text() == Some(kind)).count() as i64);
            if many > 0 || self.kind == id {
                choices.push(Choice { id, text: kind.to_owned(), count: Some(many.into()) });
            }
        }
        let chosen = if choices.iter().any(|choice| choice.id == self.kind) { &self.kind } else { ALL };
        Chips { action: Some(Action::Choose), ..Chips::new(choices).chosen(chosen) }
    }

    /// An item's cells in the list, after its name: its two market values with how often it was seen sold and listed, and the rest. Of equipment that takes scrolls
    /// all but the last are of its clean, average piece; where nobody can say what that is, there are none. Follows `_figures`.
    fn figures(&mut self, item: &Item) -> Answer<Vec<Value>> {
        let (name, now) = (item.name.as_str(), self.now());
        let seen_last = age(item.seen);
        let (values, lowest, days) = if needs_hover(name) {
            let Some(average) = groups::average(name, None).map(Some) else {
                let none_known = none().note(NO_AVERAGE);
                return Ok(vec![none_known.clone().into(), none_known.into(), none().into(), none().into(), seen_last.into()]);
            };
            let records = self.checked(name)?;
            let found = records.groups.get(&average).cloned().unwrap_or_default();
            let lately = records.history.get(&average).into_iter().flatten().map(|line| &line.row).filter(|row| row.time >= now - WEEK);
            (of_pieces(&found, now, NONE_CHECKED)?, lowest(&found.listed, now), prices::days(lately, now)?)
        } else {
            let world = self.world.as_deref();
            let (recorded, nobody) = (prices::Recorded::of(&self.store, name, now - WEEK, world)?, LeftOut::default());
            let places = self.store.in_places(name, now - WEEK)?;
            let cell = |what: What, value: Option<prices::MarketValue>, times| money(value.map(|value| value.price)).note(seen(what.word(), times));
            let values = [
                cell(What::Sold, recorded.sold_value(&nobody)?, prices::how_many(&recorded.seen_sold(&places))),
                cell(What::Listed, recorded.listed_value(&nobody)?, prices::how_many(&recorded.seen_listed(&places))),
            ];
            (values, money(recorded.lowest_now()), prices::days(recorded.asked(), now)?)
        };
        let days: Vec<f64> = days.into_iter().filter(|day| is_number(*day)).collect();
        let line = match days.as_slice() {
            [first, .., last] => {
                // Neutral: a dearer item is good for who sells it
                let change = percent(*last, Some(*first)).map(|change| match change {
                    0 => "no change".to_owned(),
                    _ => format!("{} {}%", if change > 0 { "↑" } else { "↓" }, change.abs()),
                });
                noted(Cell { spark: Some(days.iter().copied().map(Number::from).collect()), ..Cell::text("The middle price of each day") }, change)
            }
            _ => none(),
        };
        let [sold, listed] = values;
        Ok(vec![sold.into(), listed.into(), lowest.into(), line.into(), seen_last.into()])
    }

    /// One item in full: its figures, what makes them less certain, its history, and who lists it now; equipment that takes scrolls as `equipment` has it.
    /// `titled`: the item is named in the figures, where no row above does. The player's own listing never has a deal marked: good and bad are the buyer's view.
    /// `key`: the id of the row it is opened under, "" for the item searched.
    fn item(&mut self, name: &str, opened: &Opened, key: &str, titled: Option<Titled>) -> Answer<Vec<Draft>> {
        let shown = Shown { name, opened, key, now: self.now(), here: String::new(), last: key == self.last };
        if needs_hover(name) {
            return self.equipment(shown, titled);
        }
        let now = shown.now;
        let found = prices::item(&self.store, name, now, self.world.as_deref())?;
        let (summary, stack) = (&found.summary, whole_stack(found.id.whole()));
        let mut cells: Vec<(&str, Value)> = titled.map(|titled| ("Item", titled.cell(name, &found.id, &found.category))).into_iter().collect();
        cells.extend([
            ("Sold", value(summary.values.sold.as_ref(), "too few seen sold", now).into()),
            ("Listed", value(summary.values.listed.as_ref(), "too few prices yet", now).into()),
            ("Your last price", self.own_last(name, now)?.into()),
            ("Lowest now", money(summary.lowest_listed).into()),
            ("Highest now", money(summary.highest_listed).into()),
            ("Average sold", money(summary.average_sold).into()),
            ("Average listed", money(summary.average_listed).into()),
            ("Seen sold", figure(&Field::Int(summary.seen_sold), None).into()),
            ("Seen listed", figure(&Field::Int(summary.seen_listed), None).into()),
        ]);
        let title = format!("{}, every shop's prices, for {}", self.above("the last 7 days")?, if stack { "a stack" } else { "one" });
        let mut parts: Vec<Draft> = vec![figures(cells, title).into()];
        if found.several_items {
            let line = "Several of the game's items have this name, and a shop does not say which one it sells, so these prices can be of different items.";
            parts.push(Row::text(line).tone("warning").wrap().into());
        }
        match found.for_spots {
            0 => {}
            1 => parts.push(neutral("1 price is left out: a shop that sells its spot.").into()),
            many => parts.push(neutral(format!("{many} prices are left out: shops that sell their spot.")).into()),
        }
        let shown = Shown { here: self.within()?, ..shown };
        let of = if stack { "Price of a stack, last 7 days" } else { "Price of one, last 7 days" };
        parts.push(chart(&found.history, &summary.values, &shown, of, format!("No prices{} in this time", shown.here), None).into());
        let kind = if stack { Listings::Stacks } else { Listings::Plain };
        parts.push(listings(&found.listings, &shown, "Listed now", format!("Not listed{} in the last 7 days.", shown.here), kind)?);
        Ok(parts)
    }

    /// Which piece of an item its details show, and which when nothing is set: the clean, average one, or, where nobody can say what that is, the piece seen last
    /// (None when none was). Follows `_shown`.
    fn shown(&mut self, name: &str, place: &Place) -> Answer<(Option<Group>, Option<Group>)> {
        let usual = match groups::average(name, None) {
            Some(average) => Some(average),
            None => {
                let records = self.checked(name)?;
                let seen = records.groups.iter().filter_map(|(group, found)| Some((group.clone()?, last_seen(Some(found)))));
                seen.reduce(|best, one| if one.1 > best.1 { one } else { best }).map(|(group, _)| group)
            }
        };
        Ok((self.chosen.get(place).cloned().or_else(|| usual.clone()), usual))
    }

    /// A piece of equipment that takes scrolls, in full: the one that is set, by its price group, or the clean, average one. Its figures, which pieces count, the two
    /// tables that set another, its history, who lists it now, what was sold lately, and the item's rows that count for no price. Follows `_equipment`.
    fn equipment(&mut self, one: Shown, titled: Option<Titled>) -> Answer<Vec<Draft>> {
        let (name, now, none_checked) = (one.name, one.now, one.opened.none);
        let records = self.checked(name)?;
        let (group, usual) = self.shown(name, &one.opened.place)?;
        let average = groups::average(name, None);
        let shown = Shown { here: self.within()?, ..one };
        let here = shown.here.as_str();
        let found = prices::piece(&records, group.as_ref(), now)?;
        let days = format!("the last {EQUIPMENT_DAYS} days");
        let mut cells: Vec<(&str, Value)> = Vec::new();
        if let Some(titled) = titled {
            let (known, category) = self.store.identity(name)?;
            cells.push(("Item", titled.cell(name, &known, &category)));
        }
        let [sold_for, listed_for] = of_pieces(&found.pieces, now, none_checked)?;
        let any = found.pieces.every().next().is_some();
        cells.extend([
            ("Shown", group.as_ref().map_or_else(none, called).into()),
            ("Sold", sold_for.into()),
            ("Listed", listed_for.into()),
            ("Your last price", self.own_last(name, now)?.into()),
            ("Lowest now", lowest(&found.pieces.listed, now).into()),
            ("Highest now", money(found.highest_listed).into()),
            ("Checked", if any { pieces(found.pieces.every()) } else { NONE.to_owned() }.into()),
        ]);
        let count = match &group {
            None => {
                let hover = if none_checked == NONE_CHECKED { " Hover one in a shop, and its price counts here." } else { "" };
                format!("No piece of this item was checked{here} in {days}.{hover}")
            }
            Some(group) if !any => {
                let stats = groups::full(group);
                let (stats, left) = stats.rsplit_once(", ").map_or(("", stats.as_str()), |(stats, left)| (stats, left));
                format!("No price of a piece with {stats}{}{left} was checked{here} in {days}.", if stats.is_empty() { "" } else { " and " })
            }
            Some(_) => "Only pieces with the stats under “Shown” count here, once those were read under the mouse. Their other stats may differ.".to_owned(),
        };
        let mut line = neutral(count);
        if let Some(group) = group.as_ref().filter(|_| group != usual) {
            let text = if average.is_some() { "Back to clean, average" } else { "Back to the one seen last" };
            line.parts.push(plugin::Button::new(text, shown.set_to(None)).id(format!("back {} {}", shown.place(), code(group))).into());
        }
        let title = format!("{}, every shop's prices for one piece with these stats", self.above(&days)?);
        let empty = format!("No checked piece with these stats was listed{here} in {days}.");
        Ok(vec![
            figures(cells, title).into(),
            line.into(),
            by_stats(&records.groups, group.as_ref(), average.as_ref(), &shown)?,
            by_number(&records.groups, group.as_ref(), &shown)?.into(),
            chart(&found.history, &found.values, &shown, "Price of one with these stats, last 7 days", format!("No checked price{here} in this time"), Some(EQUIPMENT_DAYS)).into(),
            listings(&found.listings, &shown, "Listed now with these stats", empty, Listings::Stats)?,
            were_sold(&found.pieces.sold, &shown, &format!("Sold in {days} with these stats"))?,
            unchecked(&found.unchecked, &shown, format!("{here} in {days}").trim_start())?,
        ])
    }

    fn own_last(&self, name: &str, now: f64) -> Answer<Cell> {
        let Some(last) = prices::own_last(&self.store, name, self.world.as_deref())? else {
            let only_spots = self.store.own_had(name, self.world.as_deref())?;
            return Ok(none().note(if only_spots { "only for your spot".to_owned() } else { format!("not seen in your shop{}", self.within()?) }));
        };
        let Some((low, high)) = last.prices else { return Ok(none().note("not for equipment")) };
        let days = prices::whole_days(now - last.time);
        let cell = if low == high || !(is_number(low) && is_number(high) && low >= 0.0) {
            money(Some(low))
        } else if low < 100.0 {
            Cell::text(prices::own_price(&last)) // a range of prices has no decimals
        } else {
            Cell { price_range: Some((low.into(), high.into())), ..Cell::default() }
        };
        Ok(cell.tone("info").note(if days >= 1.0 { format!("{days:.0} d ago") } else { "today".to_owned() }))
    }

    /// What was recorded last, back to the first listing.
    pub(super) fn newest_section(&mut self, deals: Deals) -> Answer<Draft> {
        let total = self.store.listing_count()?;
        let first = begins(self.newest, total, NEWEST_SHOWN);
        let found = self.store.newest_listings(NEWEST_SHOWN, first)?;
        let several = self.several()?;
        let checked = self.groups_of(&found)?;
        let (mut rows, mut details, mut keys) = (Vec::new(), Vec::new(), Keys::default());
        for (row, checked) in found.iter().zip(checked) {
            let bundle = prices::bundle_words(&row.price, &row.per_bundle, row.id.whole());
            let spot = SpotPrices::of(&row.name).has(row.each).then(|| SPOT.to_owned());
            let below = [spot, bundle].into_iter().flatten().reduce(|spot, bundle| format!("{spot} · {bundle}"));
            let cells = vec![
                named(&row.name, row.id.whole(), checked).into(),
                noted(money(Some(row.each)), below).into(),
                stock(row, row.sold)?.into(),
                seller(row).into(),
                self.place_in(row, several)?.into(),
                age(row.time).into(),
            ];
            let (row, detail) = self.row(keys.next(&format!("new {}", row.visit), &row.name), &row.name, cells, Opened::of(&row.name, deals));
            rows.push(row);
            details.push(detail);
        }
        let price = price_title(found.iter().map(|row| row.id.whole()));
        let empty = "The rows of every recorded shop come here, newest first.";
        let mut table = Table::new(columns(&["Item", price, "In stock", "Seller", "Where", "Seen"]), rows).empty(empty);
        (table.id, table.total, table.offset, table.page) = (Some("newest".to_owned()), Some(total), Some(first), Some(Action::NewestPage));
        Ok(Draft::Section { title: NEWEST.to_owned(), parts: vec![Draft::Table { table, details }], searched: 0 })
    }

    /// Where a listing was, with the world that it counts for where there are `several`. Follows `_where`.
    fn place_in(&self, row: &Listing, several: bool) -> Answer<String> {
        if !several {
            return Ok(place(row));
        }
        let worlds = row.seller.as_deref().map(|seller| self.store.worlds_of(seller)).transpose()?.unwrap_or_default();
        let world = counts_for(row.server.as_deref(), &worlds).filter(|world| !world.is_empty()).map_or_else(|| NO_WORLD.to_owned(), |world| words(world, WORLD));
        Ok(format!("{world} · {}", place(row)))
    }

    /// The price group of each of these listings, or `not checked`; of alike rows in one listing every group there is. None of what needs no hover, and of a line
    /// for sale whose rows all sold while the shop was open (`alike` is 0): their sold line has it. Follows `_groups_of`.
    fn groups_of(&self, found: &[Listing]) -> Answer<Vec<Option<String>>> {
        let mut told: Vec<Option<String>> = vec![None; found.len()];
        let names: BTreeSet<&str> = found.iter().map(|row| row.name.as_str()).filter(|name| needs_hover(name)).collect();
        for name in names {
            let since = found.iter().filter(|row| row.name == name).map(|row| row.time).fold(f64::INFINITY, f64::min);
            for one in self.store.checked_listings(name, since, None)? {
                let mut every: Ordered<String, i64> = Ordered::default();
                for (check, _) in &one.checks {
                    *every.or_default(group_words(name, check)) += 1;
                }
                *every.or_default(NOT_CHECKED.to_owned()) += one.alike - one.checks.len() as i64;
                let there = every.iter().filter(|(_, times)| **times > 0);
                let words_of: Vec<String> = there.map(|(what, times)| if *times > 1 && what != NOT_CHECKED { format!("{times} × {what}") } else { what.clone() }).collect();
                let said = note(Some(&words_of.join("; ")), STATS);
                for (_, told) in found.iter().zip(&mut told).filter(|(row, _)| same_record(row, &one.listing)) {
                    told.clone_from(&said);
                }
            }
        }
        Ok(told)
    }
}

impl Titled<'_> {
    fn cell(self, name: &str, known: &Field, category: &Field) -> Value {
        // Nothing and 0 stand for an ID that is not known
        let id = if matches!(self.id, Field::Null | Field::Int(0)) { known } else { self.id };
        named(name, id.whole(), note(Some(&said(category)), NAME)).into()
    }
}

/// A visit has one listing for all rows alike in these.
fn same_record(one: &Listing, other: &Listing) -> bool {
    (one.visit, &one.name, &one.id, &one.category, one.sold) == (other.visit, &other.name, &other.id, &other.category, other.sold)
        && (&one.price, &one.per_bundle, &one.count) == (&other.price, &other.per_bundle, &other.count)
}

/// How the table of who lists an item now is made.
#[derive(Clone, Copy, PartialEq)]
enum Listings {
    Plain,
    Stacks,
    /// With the stats of each piece.
    Stats,
}

/// The line at this place, which a table asks for only where there is one.
fn line_at<T>(lines: &[T], at: usize) -> Answer<&T> {
    lines.get(at).ok_or(Trouble::Broken("a table of the page has a line too many"))
}

/// Who lists an item now, the cheapest first.
fn listings(found: &[ListedLine], shown: &Shown, title: &str, empty: String, kind: Listings) -> Answer<Draft> {
    let row = |at: usize| {
        let one = line_at(found, at)?;
        let (line, opened) = (&one.line, shown.opened);
        let mut cells: Vec<Value> = vec![seller(&line.row).into(), noted(money(Some(line.row.each)), was(&line.row)).into()];
        if kind == Listings::Stats {
            cells.push(stats(line).into());
        }
        cells.push(if one.spot { spot().into() } else { opened.deals.chip(one.against_sold, opened.plain || line.row.own == Some(true)) });
        cells.extend([stock(&line.row, false)?.into(), place(&line.row).into(), age(line.row.time).into()]);
        Ok(TableRow::new(cells))
    };
    let mut titles = vec!["Seller", if kind == Listings::Stacks { "Price of a stack" } else { "Price, each" }];
    titles.extend((kind == Listings::Stats).then_some("Stats"));
    titles.extend(["Against sold", "In stock", "Where", "Seen"]);
    let table = Table { sort: Some(1), ..Table::new(columns(&titles), Vec::new()).title(format!("{title}, cheapest first")).empty(empty) };
    Ok(Draft::Lines(Lines::new(table, found.len(), row, shown.most(), shown.last, format!("{title}, the {{}} cheapest"), Vec::new())?))
}

fn were_sold(found: &[Line], shown: &Shown, title: &str) -> Answer<Draft> {
    let row = |at: usize| {
        let line = line_at(found, at)?;
        Ok(TableRow::new(vec![
            money(Some(line.row.each)).into(),
            stats_words(line.check.as_ref()).into(),
            seller(&line.row).into(),
            place(&line.row).into(),
            age(line.row.time).into(),
        ]))
    };
    let table = Table::new(columns(&["Price, each", "Stats", "Seller", "Where", "Sold"]), Vec::new()).title(title);
    let table = table.empty(format!("No checked piece with these stats was seen sold{}.", shown.here));
    Ok(Draft::Lines(Lines::new(table, found.len(), row, shown.most(), shown.last, format!("{title}, the {{}} newest"), Vec::new())?))
}

/// The rows of an item that count for no price, the cheapest first: nobody read their stats. `when`: in which world and days.
fn unchecked(lines: &[Line], shown: &Shown, when: &str) -> Answer<Draft> {
    let row = |at: usize| {
        let line = line_at(lines, at)?;
        let rows = line.row.rows;
        let below = if rows > 1 { Some(format!("{rows} rows")) } else { line.check.as_ref().map(|_| UNFIT.to_owned()) };
        let state: Value = match below {
            below if line.row.sold => noted(sold(), below).into(),
            Some(below) => Cell::text("for sale").note(below).into(),
            None => "for sale".into(),
        };
        Ok(TableRow::new(vec![seller(&line.row).into(), money(Some(line.row.each)).into(), state, place(&line.row).into(), age(line.row.time).into()]))
    };
    let mut title = "Not checked".to_owned();
    if let (Some(first), Some(last)) = (lines.first(), lines.last()) {
        let many: i64 = lines.iter().map(|line| line.row.rows).sum();
        let (low, high) = (short(first.row.each), short(last.row.each));
        let (rows, counts) = (if many > 1 { "rows" } else { "row" }, if many == 1 { "counts" } else { "count" });
        title += &format!(": {} {rows} that {counts} for no price, {}", commas(many), if low == high { low } else { format!("{low} to {high}") });
    }
    let cut = format!("{title}, the {{}} cheapest");
    let table = Table::new(columns(&["Seller", "Price, each", "For sale or sold", "Where", "Seen"]), Vec::new());
    let table = Table { sort: Some(1), ..table.title(title).empty(format!("No unchecked row {when}.")) };
    Ok(Draft::Lines(Lines::new(table, lines.len(), row, shown.most().min(UNCHECKED), shown.last, cut, Vec::new())?))
}

/// A line for each price group that was seen, with a button that sets it, in an order in which neighbours stand beside each other. Where there are too many, the
/// clean, average one stays, the one shown, and those seen last. Follows `_by_stats`.
fn by_stats(seen: &Groups, group: Option<&Group>, average: Option<&Group>, shown: &Shown) -> Answer<Draft> {
    let mut every: Vec<&Group> = Vec::new();
    for one in seen.keys().filter_map(Option::as_ref).chain(average).chain(group) {
        if !every.contains(&one) {
            every.push(one);
        }
    }
    every.sort_by_cached_key(|one| groups::order(one));
    let found = |one: &Group| seen.get(&Some(one.clone()));
    let row = |at: usize| -> Answer<TableRow> {
        let one = *line_at(&every, at)?;
        let its = found(one);
        let set: Value = if Some(one) == group {
            Cell::text("shown").tone("info").chip().into()
        } else {
            button("Show", format!("show {} {}", shown.place(), code(one)), shown.set_to(Some(one.clone()))).into()
        };
        let [sold, listed] = of_pieces(its.unwrap_or(&Pieces::default()), shown.now, shown.opened.none)?;
        let last: Value = its.map_or_else(|| NONE.into(), |its| age(last_seen(Some(its))).into());
        Ok(TableRow::new(vec![called(one).into(), sold.into(), listed.into(), last, set]))
    };
    let mut before: Vec<(usize, &Group)> = every.iter().copied().enumerate().collect();
    let first = |one: &Group| (Some(one) != average, Some(one) != group);
    before.sort_by(|(_, one), (_, other)| first(one).cmp(&first(other)).then(last_seen(found(other)).total_cmp(&last_seen(found(one)))));
    let title = format!("Prices by stats, the last {EQUIPMENT_DAYS} days");
    let cut = format!("{title}: {{}} of {}", every.len());
    let table = Table::new(columns(&["Stats", "Sold", "Listed", "Last seen", ""]), Vec::new()).title(title).empty("None was checked yet.");
    Ok(Draft::Lines(Lines::new(table, every.len(), row, shown.most(), shown.last, cut, before.into_iter().map(|(at, _)| at).collect())?))
}

/// A line for each number that makes the price: the average piece's, the one shown, and buttons for the next lower and higher one that was seen of any piece, each
/// with what it leads to. A stat that neither the average piece nor any other has is left out. Follows `_by_number`.
fn by_number(seen: &Groups, group: Option<&Group>, shown: &Shown) -> Answer<Table> {
    let mut rows = Vec::new();
    if let Some(group) = group {
        let average = groups::average(&group.name, Some(group.kind));
        let others: Vec<&Group> = seen.keys().filter_map(Option::as_ref).chain(&average).chain([group]).filter(|one| one.kind == group.kind).collect();
        for at in 0..=group.totals.len() {
            let number = |one: &Group| one.totals.get(at).map_or(one.left, |(_, total)| *total);
            let stat = group.totals.get(at).map(|(stat, _)| *stat);
            let (here, numbers) = (number(group), others.iter().map(|one| number(one)).collect::<Vec<_>>());
            if stat.is_some() && numbers.iter().all(|number| *number == 0) {
                continue;
            }
            let to = |number: Option<i64>| -> Answer<Value> {
                let Some(number) = number else { return Ok(NONE.into()) };
                let mut other = group.clone();
                match other.totals.get_mut(at) {
                    Some((_, total)) => *total = number,
                    None => other.left = number,
                }
                let text = stat.map_or_else(|| format!("{number} left"), |stat| format!("{stat} {number}"));
                let leads = leads_to(seen.get(&Some(other.clone())).unwrap_or(&Pieces::default()), shown.now, shown.opened.none)?;
                Ok(button(text, format!("set {} {}", shown.place(), code(&other)), shown.set_to(Some(other))).note(leads).into())
            };
            let lower = to(numbers.iter().copied().filter(|number| *number < here).max())?;
            let higher = to(numbers.iter().copied().filter(|number| *number > here).min())?;
            let usual = average.as_ref().map_or_else(|| NONE.to_owned(), |average| number(average).to_string());
            rows.push(TableRow::new(vec![stat.unwrap_or(LEFT).into(), usual.into(), here.to_string().into(), lower, higher]));
        }
    }
    Ok(Table::new(columns(&["Stat", "Average piece", "Shown", "Lower", "Higher"]), rows).title("Or change one number").empty("None was checked yet."))
}

/// An item's history. `days`: of how many its two values are, where that is not the chart's own week.
fn chart(history: &History, values: &Values, shown: &Shown, title: &str, empty: String, days: Option<i64>) -> Chart {
    let points = |points: &[prices::Point]| -> Vec<prices::Point> { points.iter().copied().filter(|(time, price)| is_number(*time) && is_number(*price)).collect() };
    let (listed, sold) = (points(&history.listed), points(&history.sold));
    let every: Vec<f64> = listed.iter().chain(&sold).map(|(_, price)| *price).collect();
    let mut references = Vec::new();
    if let (Some(highest), Some(low)) = (every.iter().copied().reduce(f64::max), every.iter().copied().reduce(f64::min)) {
        let mut line = |name: String, price: f64| references.push(Reference { name: format!("{name} {}", short(price)), value: price.into(), tone: None });
        line("Highest".to_owned(), highest);
        for (name, value) in [("Sold", &values.sold), ("Listed", &values.listed)] {
            if let Some(value) = value.as_ref().filter(|value| is_number(value.price)) {
                line(days.map_or_else(|| name.to_owned(), |days| format!("{name}, {days} days")), value.price);
            }
        }
        line("Lowest".to_owned(), low);
    }
    let middle = prices::median(every).unwrap_or(0.0);
    let series = |name: &str, points: Vec<prices::Point>| Series {
        points: points.into_iter().map(|(time, price)| (time.into(), price.into())).collect(),
        ..Series { name: name.to_owned(), ..Series::default() }.style("dots")
    };
    let range = |text: &str, seconds: f64| TimeRange { text: text.to_owned(), seconds: Some(seconds.into()) };
    Chart {
        series: vec![series("Listed", listed), series("Sold", sold).tone("info").mark("up")],
        references,
        ranges: vec![range("Week", WEEK), range("3 days", 3.0 * DAY), range("24 h", DAY)],
        end: Some(shown.now.into()),
        clip: (middle > 0.0 && is_number(middle * JOKE)).then(|| (Some((middle / JOKE).into()), Some((middle * JOKE).into()))),
        ..Chart::default().title(title).kind("price").empty(empty)
    }
}
