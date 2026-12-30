//! What an NPC shop pays, which version 0.3 did not tell: the evenings with the player's own shop are played beside themselves with it (`evenings`), and nothing
//! may differ but what it adds, and one move: a row's only line of labels goes up to make room for the price below it.

use std::collections::BTreeMap;

use market::proof::evening::Evening;
use market::rows::Row;
use reader::tables::items;
use types::{Json, Object};

use crate::through_overlay::Way;
use crate::visits::differences;

/// The groups that a player can hide.
const GROUPS: [&str; 4] = ["deals", "values", "own_prices", "checks"];
/// How far above the row's middle a line of labels stands, for their size: the only one, and the upper of two. The lower of two stands at the middle.
const ALONE: f64 = 0.6;
const UPPER: f64 = 15.0 / 11.0;
/// How the hovered item's line begins.
const HOVERED: [&str; 2] = ["NPC ", "market sold "];
const EXPLAINED: &str = "NPC: what an NPC shop pays you for one.";
/// The first row's x, y, width and height in the shop's window, and how far apart the rows begin.
const PLACE: [f64; 4] = [5.0, 156.0, 199.0, 36.0];
const PITCH: f64 = 40.0;

/// What was seen in all these evenings.
#[derive(Debug, Default)]
pub struct Seen {
    pub evenings: usize,
    /// Drawings with a price beside a row.
    pub priced: usize,
    /// Drawings with the hovered item's line.
    pub hovered: usize,
    /// Rows whose only line moved, once for each drawing and choice of groups.
    pub moved: usize,
}

/// What an NPC shop pays by the item table, as it has to be written.
fn price_of(name: &str) -> Option<String> {
    let digits = items::npc_price(name)?.to_string();
    let written = match digits.len().checked_sub(3).filter(|at| *at > 0).and_then(|at| digits.split_at_checked(at)) {
        Some((thousands, rest)) => format!("{thousands},{rest}"),
        None => digits,
    };
    let is_star = items::all_named(name).flat_map(|item| item.ids).any(|id| (2_070_000..2_080_000).contains(id));
    Some(written + if is_star { "+" } else { "" })
}

/// A row of the shop: which item it is of, whether it sells several in a bundle, and whether it is sold.
#[derive(Debug, Clone)]
struct InShop {
    name: String,
    bundle: bool,
    sold: bool,
}

/// The rows of an evening's shop, for what stands beside them: where they are, and what they were in the newest picture.
#[derive(Debug, Default)]
pub struct Rows {
    /// The top and the height of each, in the picture's pixels.
    places: BTreeMap<usize, (f64, f64)>,
    now: BTreeMap<usize, InShop>,
    /// The scroll bar's place, and what each row last was at each of its places while this shop was open: a covered row keeps its label, and the page, which is
    /// built less often, may not have it yet.
    scrolled: i64,
    before: BTreeMap<(i64, usize), InShop>,
    /// The item whose description was read last.
    hovered: Option<String>,
}

impl Rows {
    fn follow(&mut self, message: &Json) {
        let value = |name: &str| message.get("values").and_then(|values| values.get(name)).and_then(|value| value.get("value"));
        if let Some(one) = value("equipment_numbers").and_then(Json::list).and_then(<[Json]>::first) {
            self.hovered = Some(text(one, "name").to_owned());
        }
        let shop = value("player_shop").filter(|shop| !shop.is_null());
        let area = message.get("areas").and_then(|areas| areas.get("player_shop"));
        self.now.clear();
        let (Some(shop), Some(area)) = (shop, area) else {
            self.before.clear();
            return;
        };
        let rows = shop.get("rows").and_then(Json::list).unwrap_or_default();
        self.scrolled = number(shop, "scroll_position") as i64;
        let (top, scale) = (number(area, "y"), number(area, "scale"));
        for (k, row) in rows.iter().enumerate() {
            let [_, y, _, height] = PLACE;
            let grid = (y + PITCH * k as f64, height);
            let given = row.get("place").and_then(Json::list).and_then(|place| Some((place.get(1)?.number()?, place.get(3)?.number()?)));
            if given.is_some() || !self.places.contains_key(&k) {
                let (y, height) = given.unwrap_or(grid);
                self.places.insert(k, (top + y * scale, height * scale));
            }
            if let Some(row) = Row::of(row) {
                let row = InShop { bundle: row.bundle() > 1, name: row.name, sold: row.sold };
                self.before.insert((self.scrolled, k), row.clone());
                self.now.insert(k, row);
            }
        }
    }

    /// The rows beside which a label of this height and size stands: on their only line, or on the upper or lower of two.
    fn at(&self, y: f64, size: f64) -> Vec<usize> {
        let of = |(top, height): &(f64, f64)| [UPPER, ALONE, 0.0].into_iter().any(|above| (y + above * size - (top + height / 2.0)).abs() < 1e-6);
        self.places.iter().filter(|(_, place)| of(place)).map(|(k, _)| *k).collect()
    }
}

/// The own shop's table on the page: its columns, and each row's cells.
fn table(drawing: &Json) -> Option<(Vec<&str>, Vec<&[Json]>)> {
    let sections = drawing.get("web_panel")?.list()?;
    let own = sections.iter().find(|part| text(part, "title").starts_with("Your shop"))?;
    let table = own.get("parts")?.list()?.iter().find(|part| text(part, "type") == "table")?;
    let cells = |row: &'_ Json| -> Option<()> { row.get("cells")?.list().map(|_| ()) };
    let rows = table.get("rows")?.list()?;
    rows.iter().all(|row| cells(row).is_some()).then(|| {
        let columns = table.get("columns").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).collect();
        (columns, rows.iter().map(|row| row.get("cells").and_then(Json::list).unwrap_or_default()).collect())
    })
}

/// The rows that the page shows, by their places in sight, also those that are covered now. From the drawing without prices, which is as version 0.3 drew it.
fn on_page(plain: &Json) -> BTreeMap<usize, InShop> {
    let row = |(k, cells): (usize, &&[Json])| {
        let [name, deal, price, ..] = cells else { return None };
        let name = Some(text(name, "text")).filter(|name| !name.is_empty())?.to_owned();
        Some((k, InShop { name, bundle: text(price, "note").contains(" for "), sold: text(deal, "text") == "SOLD" }))
    };
    table(plain).map(|(_, rows)| rows.iter().enumerate().filter_map(row).collect()).unwrap_or_default()
}

/// The page's column: in each row what the item table says of its item, and nothing in a sold one.
fn column(plain: &Json, priced: &Json) -> Result<(), String> {
    let Some((columns, rows)) = table(priced) else { return Ok(()) };
    let at = columns.iter().position(|name| *name == "NPC").ok_or("the own shop's table has no column for the price")?;
    let known = on_page(plain);
    for (k, cells) in rows.iter().enumerate() {
        let cell = cells.get(at).ok_or("a row without its cell")?;
        let shown = cell.text().unwrap_or_else(|| text(cell, "text"));
        let right = known.get(&k).filter(|row| !row.sold).and_then(|row| price_of(&row.name)).unwrap_or_else(|| "–".to_owned());
        if shown != right {
            return Err(format!("row {k} of the page has the price {shown}, not {right}"));
        }
    }
    Ok(())
}

/// The first line of the page's section "Under the mouse".
fn under(drawing: &Json) -> &str {
    let sections = drawing.get("web_panel").and_then(Json::list).unwrap_or_default();
    let section = sections.iter().find(|part| text(part, "title") == "Under the mouse");
    section.and_then(|section| section.get("parts")).and_then(Json::list).and_then(<[Json]>::first).map_or("", first_piece)
}

/// The hovered item's words on the page, which begin with what the item table says of it; None where nothing is added.
fn hovered_words<'a>(plain: &Json, priced: &'a Json, own: bool) -> Result<Option<&'a str>, String> {
    let (named, shown) = (under(plain), under(priced));
    let Some(words) = shown.strip_prefix(named).filter(|words| !words.is_empty()) else { return Ok(None) };
    let words = words.strip_prefix(": ").filter(|_| own).ok_or(format!("the page says {shown}"))?;
    let name = named.rsplit_once(" (+").filter(|(_, more)| more.ends_with(')')).map_or(named, |(name, _)| name);
    let price = words.strip_prefix("NPC ").map(|rest| rest.split(", ").next().unwrap_or_default().to_owned());
    if price != price_of(name) {
        return Err(format!("the page says {shown}, and the table {:?}", price_of(name)));
    }
    Ok(Some(words))
}

fn text<'a>(of: &'a Json, name: &str) -> &'a str {
    of.get(name).and_then(Json::text).unwrap_or_default()
}

fn number(of: &Json, name: &str) -> f64 {
    of.get(name).and_then(Json::number).unwrap_or(f64::NAN)
}

/// The text of a row's first piece, on the page or on the panel, whose rows call them parts.
fn first_piece(row: &Json) -> &str {
    row.get("pieces").or_else(|| row.get("parts")).and_then(Json::list).and_then(<[Json]>::first).map_or("", |piece| text(piece, "text"))
}

/// The entries that stay while these groups are shown.
fn staying(entries: Option<&Json>, shown: &[bool; 4]) -> Vec<Object> {
    let is_shown = |group: &str| GROUPS.iter().zip(shown).any(|(name, shown)| *name == group && *shown);
    let holds = |entry: &Object| entry.get("when").and_then(Json::object).is_none_or(|when| when.iter().all(|(group, on)| on.truth() == Some(is_shown(group))));
    let plain = |entry: &Object| entry.iter().filter(|(name, _)| *name != "when").map(|(name, value)| (name, value.clone())).collect();
    entries.and_then(Json::list).unwrap_or_default().iter().filter_map(Json::object).filter(|entry| holds(entry)).map(plain).collect()
}

/// Takes from both what is in both.
fn only_in_each(mut one: Vec<Json>, mut other: Vec<Json>) -> (Vec<Json>, Vec<Json>) {
    one.retain(|entry| match other.iter().position(|found| found == entry) {
        Some(at) => {
            other.remove(at);
            false
        }
        None => true,
    });
    (one, other)
}

/// The rows whose line moved, as it may; an error for anything else that differs in the shapes.
fn shapes(without: Vec<Json>, with: Vec<Json>, shop: &Rows, page: &BTreeMap<usize, InShop>) -> Result<(usize, usize), String> {
    let (prices, others): (Vec<Json>, Vec<Json>) = with.into_iter().partition(|shape| text(shape, "text").starts_with("NPC "));
    let mut beside = Vec::new();
    for price in &prices {
        // In a made-up shop several rows can lie at one place
        let there = shop.at(number(price, "y"), number(price, "size"));
        let right = |k: &usize| -> Vec<String> {
            // A covered row is known from the page, or from an earlier picture
            let rows = match shop.now.get(k) {
                Some(row) => vec![row],
                None => [page.get(k), shop.before.get(&(shop.scrolled, *k))].into_iter().flatten().collect(),
            };
            let words = |row: &InShop| Some(format!("NPC {}{}", price_of(&row.name)?, if row.bundle { " each" } else { "" }));
            rows.into_iter().filter(|row| !row.sold).filter_map(words).collect()
        };
        let k = there.iter().find(|k| !beside.contains(*k) && right(k).iter().any(|words| words == text(price, "text")));
        beside
            .push(*k.ok_or_else(|| format!("{} stands beside the rows {there:?}, where {:?} can stand, once", text(price, "text"), there.iter().map(right).collect::<Vec<_>>()))?);
    }
    let (stood, stand) = only_in_each(without, others);
    if stood.len() != stand.len() {
        return Err(format!("{} labels are gone and {} new: {}", stood.len(), stand.len(), stood.iter().chain(&stand).map(Json::written).collect::<Vec<_>>().join(" ")));
    }
    let near = |one: f64, other: f64| (one - other).abs() < 1e-6;
    let mut rows: Vec<f64> = Vec::new();
    for now in &stand {
        let (size, high) = (number(now, "size"), number(now, "y"));
        let before = high + (UPPER - ALONE) * size;
        let same = |one: &&Json| {
            let but_height = |of: &Json| of.object().map(|of| of.iter().filter(|(name, _)| *name != "y").map(|(name, value)| (name.to_owned(), value.clone())).collect::<Vec<_>>());
            near(number(one, "y"), before) && but_height(one) == but_height(now)
        };
        let below = |price: &Json| near(number(price, "y"), high + UPPER * size) && near(number(price, "size"), size);
        if !stood.iter().any(|one| same(&one)) || !prices.iter().any(below) {
            return Err(format!("a label stands elsewhere: {}", now.written()));
        }
        if !rows.iter().any(|row| near(*row, high)) {
            rows.push(high);
        }
    }
    Ok((prices.len(), rows.len()))
}

/// A part of the page without what the price adds. `own`: within the section of the player's own shop, or of the item under the mouse.
fn without(part: &Json, section: &str) -> Json {
    match part {
        Json::List(parts) => {
            let added = |part: &Json| section.starts_with("Your shop") && first_piece(part).starts_with(EXPLAINED);
            parts.iter().filter(|part| !added(part)).map(|part| without(part, section)).collect()
        }
        Json::Object(fields) => {
            let section = if text(part, "type") == "section" { text(part, "title") } else { section };
            let columns = fields.get("columns").and_then(Json::list).unwrap_or_default();
            let column = columns.iter().position(|name| name.text() == Some("NPC")).filter(|_| section.starts_with("Your shop"));
            let but =
                |list: &Json| -> Json { list.list().unwrap_or_default().iter().enumerate().filter(|(at, _)| Some(*at) != column).map(|(_, one)| without(one, section)).collect() };
            let row = |row: &Json| -> Json {
                let one = |(name, value): (&str, &Json)| (name.to_owned(), if name == "cells" { but(value) } else { without(value, section) });
                row.object().map_or(Json::Null, |row| row.iter().map(one).collect::<Object>().into())
            };
            let field = |(name, value): (&str, &Json)| {
                let plain = match name {
                    "columns" if column.is_some() => but(value),
                    "rows" if column.is_some() => value.list().unwrap_or_default().iter().map(row).collect(),
                    _ => without(value, section),
                };
                (name.to_owned(), plain)
            };
            fields.iter().map(field).collect::<Object>().into()
        }
        Json::Text(words) if section == "Under the mouse" => {
            let end = HOVERED.iter().filter_map(|begins| words.find(&format!(": {begins}"))).min();
            words.get(..end.unwrap_or(words.len())).unwrap_or_default().into()
        }
        other => other.clone(),
    }
}

/// What differs between a drawing without the prices and one with them, but for what they add.
fn compared(plain: &Json, priced: &Json, shop: &Rows, seen: &mut Seen) -> Result<(), String> {
    column(plain, priced)?;
    let is_own = plain.get("panel").and_then(Json::list).unwrap_or_default().iter().any(|row| first_piece(row).starts_with("Your shop"));
    let (words, page) = (hovered_words(plain, priced, is_own)?, on_page(plain));
    let mut found = Vec::new();
    for name in ["explains", "web_panel", "overview", "data"] {
        let part = |of: &Json| of.get(name).cloned().unwrap_or(Json::Null);
        differences(&part(plain), &without(&part(priced), ""), name, &mut found);
    }
    if let Some((at, why)) = found.first() {
        return Err(format!("{at}: {}", why.replace("Python", "without").replace("Rust", "with")));
    }
    let (mut prices, mut hovered) = (0, 0);
    for choice in 0..1 << GROUPS.len() {
        let shown = std::array::from_fn(|place| choice >> place & 1 == 0);
        let of = |drawing: &Json, name: &str| -> Vec<Json> { staying(drawing.get(name), &shown).into_iter().map(Json::from).collect() };
        let (rows, with) = (of(plain, "panel"), of(priced, "panel"));
        let own = rows.iter().any(|row| first_piece(row).starts_with("Your shop"));
        let (gone, new) = only_in_each(rows, with);
        // The page can be behind; where it has the words, they are the same
        let right = shop.hovered.as_deref().and_then(price_of);
        let is_line = |row: &Json| {
            let line = first_piece(row);
            let price = line.strip_prefix("NPC ").map(|rest| rest.split(", ").next().unwrap_or_default().to_owned());
            own && HOVERED.iter().any(|begins| line.starts_with(begins)) && price == right && words.is_none_or(|words| words == line)
        };
        if !gone.is_empty() || new.len() > 1 || !new.iter().all(is_line) {
            return Err(format!("the page {:?} and {:?}, the panel: {}", under(plain), under(priced), gone.iter().chain(&new).map(Json::written).collect::<Vec<_>>().join(" ")));
        }
        let (labels, moved) = shapes(of(plain, "shapes"), of(priced, "shapes"), shop, &page).map_err(|why| format!("with {shown:?} of {GROUPS:?} shown, {why}"))?;
        let [_, values, ..] = shown;
        if (labels > 0 || !new.is_empty()) && !(own && values) {
            return Err("a price where none may be".to_owned());
        }
        (prices, hovered, seen.moved) = (prices + labels, hovered + new.len(), seen.moved + moved);
    }
    (seen.priced, seen.hovered) = (seen.priced + usize::from(prices > 0), seen.hovered + usize::from(hovered > 0));
    Ok(())
}

/// Plays a step with the prices too. `gave`, `log` and `database`: what came without them.
pub fn step(
    (evening, way): (&mut Evening, &Way),
    (at, message): (f64, &Json),
    (gave, log, database): (Option<&Json>, &Json, &Json),
    shop: &mut Rows,
    seen: &mut Seen,
) -> Result<(), String> {
    shop.follow(message);
    let priced = evening.answer(at, message)?;
    priced.iter().try_for_each(|drawing| way.take("market_analyzer", drawing))?;
    match (gave, priced.map(crate::plugins::without_follows).as_ref()) {
        (None, None) => {}
        (Some(plain), Some(priced)) => compared(plain, priced, shop, seen)?,
        _ => return Err("only one of both draws".to_owned()),
    }
    if Json::from(evening.log()) != *log {
        return Err("the log differs".to_owned());
    }
    if evening.changes()? != *database {
        return Err("the database differs".to_owned());
    }
    Ok(())
}
