//! What the panel says of the open shop, the labels beside its rows, and the verdict on the piece under the mouse. Follows `_shop`, `_unnamed`, `_beside_rows`,
//! `_verdict` and what they ask in `leafpeek/plugins/market_analyzer/main.py`.

use std::collections::BTreeMap;
use std::rc::Rc;

use helpers::covered::{self, Memory, Rule};
use helpers::shop_window::{PITCH, ROW_PLACE, hovered_points};
use helpers::{RememberedRow, RememberedShop};
use plugin::{About, Drawn, Failure, Row, Shape, Text, same_name};
use reader::tables::equipment;
use types::protocol::{Area, State};
use types::{Json, ToJson};

use super::checking::{ABOVE, place_of};
use super::known::differs;
use super::labels::{Beside, CHOICES, Edges, LETTER, TALL, WHITE, beside_row, by_choice, deal_colour, shown, wide, with_npc};
use super::{Analyzer, GREEN, GREY, Limits, OWN, Place, failed};
use crate::checks::{Check, needs_hover};
use crate::db::{Answer, Trouble};
use crate::groups::{self, Group};
use crate::hovers::stats_of;
use crate::npc;
use crate::page::{Action, NoShop, Shop, ShopRow as Shown, Why};
use crate::pairing::{self, pair};
use crate::prices::{self, FewPrices, GroupPrices, MarketValue, Values, Words};
use crate::rows::Row as ShopRow;
use crate::shops::LeftOut;
use crate::spot::{Spot, slot_of};
use crate::spot_price::{SPOT, SpotPrices};
use crate::store::{Store, asked};
use crate::verdict::{self, Described, Judgement, Verdict};

/// Of the scrolled piece under the mouse, as long as the overlay's panel has room for.
const NO_COST: &str = "No cost to make: not all of its details read";
/// As long as the overlay's panel has room for.
const SELLER_NOT_READ: &str = "Seller's name not read, so nothing is recorded";
/// The same once the store has the look with the rows in sight (`Looks::recorded`).
const PRICES_KEPT: &str = "Seller's name not read: prices kept without it";
/// A monospaced font's line height, for its size: for the verdict's lines.
const LINE: f64 = 1.2;
/// A line of the verdict with no figure, on the white backing.
const LINE_GREY: &str = "#606060";
/// Rows covered at once, or read with the end of their price covered, with no description read, that mean a window over them: "To sell" covers four, the
/// pointer's hand two at most.
const DIALOG_COVERS: usize = 3;
/// Seconds for which a row is covered before the page says so.
const COVERED: f64 = 1.0;
/// What stands beside a row whose item is not known.
const NOT_KNOWN: &str = "?";
/// The seconds before it does: a moving mouse hides a row for a picture or two.
const NOT_KNOWN_AFTER: f64 = 0.3;
/// An equipment description's width, and the gap between it and the verdict's lines, in interface pixels.
const BOX_WIDTH: f64 = 224.0;
const BELOW: f64 = 2.0;
/// The narrowest description's width. As `descriptions.NARROWEST`.
const NARROWEST: f64 = 230.0;

/// A row, None where it is not known, and where it is.
type Placed = (Option<ShopRow>, Option<Place>);

/// A description as far as the verdict asks for it.
#[derive(Debug, Clone, PartialEq)]
pub struct Piece {
    name: String,
    improved: i64,
    gender: Option<String>,
    type_shown: Option<String>,
    stats: Vec<(String, i64, i64)>,
    enhancements: Option<i64>,
}

/// A description and its place, and the row it belongs to: how far down that stands, its name and its price.
pub type Paired = (Piece, types::Place, Option<(f64, Option<String>, Option<f64>)>);

/// All that a verdict is worked out from.
#[derive(Debug, Clone, PartialEq)]
pub struct Asked {
    piece: Piece,
    price: Option<f64>,
    leave_out: LeftOut,
    world: Option<String>,
    days: i64,
    limits: Limits,
}

/// The rows to draw labels beside, and what is known of each.
struct Judged<'a> {
    rows: &'a [Placed],
    held: Vec<Option<Check>>,
    marks: Vec<Option<(&'static str, &'static str)>>,
    seller: Option<&'a str>,
    mine: bool,
    /// The shop's line without its deals.
    plain: Drawn<Action>,
    /// What the verdict said.
    told: Vec<Drawn<Action>>,
}

fn list<'a>(value: &'a Json, name: &str) -> &'a [Json] {
    value.get(name).and_then(Json::list).unwrap_or_default()
}

/// The description with its place, by the name of its field.
fn placed_ones<'a>(state: &'a State, name: &str) -> &'a [Json] {
    state.values.get(name).filter(|value| value.visible).and_then(|value| value.value.list()).unwrap_or_default()
}

fn place_in_shop(row: &Json) -> Option<Place> {
    place_of(row).map(|(x, y, width, height)| (x as f64, y as f64, width as f64, height as f64))
}

/// Whether an open description explains why no row reads. One that opens further down does not explain why the rows above it are unread, unless it is that much
/// lower for a line naming a piece's maker, which is not read, with the mouse on the first row. Where its name does not read, `descriptions` has no value and
/// `equipment_numbers` still says where it is, and where the pointer's hand is.
fn description_over_all(state: &State, shop: &Area) -> bool {
    let (whole, numbers) = (placed_ones(state, "descriptions"), placed_ones(state, "equipment_numbers"));
    let placed: Vec<(&Json, types::Place)> = (if whole.is_empty() { numbers } else { whole }).iter().filter_map(|one| Some((one, place_of(one)?))).collect();
    let (Some(area), Some((first, place))) = (state.areas.get("descriptions"), placed.first()) else { return false };
    let (scale, shop_scale) = (area.scale as f64, shop.scale as f64);
    let end = shop.y + (ROW_PLACE.1 + 2.0 * PITCH) * shop_scale;
    if placed.iter().any(|(_, place)| area.y + (place.1 as f64 - ABOVE) * scale < end) {
        return true;
    }
    // The item under the mouse
    let name = first.get("name").and_then(Json::text).unwrap_or_default();
    let mouse = numbers.iter().find(|one| place_of(one).is_some_and(|other| (other.0, other.1) == (place.0, place.1))).and_then(|one| one.get("mouse")?.list()?.get(1)?.number());
    let lacks = |field: &str| first.get(field).is_none_or(|value| *value == Json::Null);
    if !name.is_empty() && lacks("stats") && lacks("equipment") && !prices::may_be_equipment(name) {
        return false;
    }
    let down = mouse.unwrap_or(hovered_points(*place)[1].1 as f64);
    area.y + down * scale < shop.y + (ROW_PLACE.1 + ROW_PLACE.3) * shop_scale
}

/// Whether the mouse on the first row hides the whole list, and nothing says that it moved: the hand lies on that row and an open description on those below.
/// `covered::unmoved` wants a row that is read in both pictures. Here the scroll bar must say it alone, so all of it must be read in both and be the same.
fn all_covered(state: &State, shop: &Area, key: &[Option<Json>], picture: &[Placed], memory: Option<&Memory<ShopRow, Option<Place>, Json>>) -> bool {
    let Some(memory) = memory else { return false };
    let same = !key.contains(&None) && memory.key == key && memory.places.len() == picture.len();
    same && picture.iter().all(|(row, _)| row.is_none()) && description_over_all(state, shop)
}

/// How many places of the list in sight surely hold a row, read or not. A covered place past the list's end looks like a covered row. But a list has no empty place
/// between its rows, so all above a row that is there are there too: one that is read or remembered, here or on the page (`shown`), that is under the mouse, or that
/// is in plain view and does not read. Where the list goes on below, every place is filled. While the scroll bar or the seller does not read, the page's rows can be
/// those of another page or shop, and say nothing of this one.
fn there(value: &Json, judged: &[Placed], shown: &RememberedShop) -> usize {
    let last = value.get("last_row_visible").and_then(Json::truth);
    if last == Some(false) {
        return judged.len();
    }
    let known: &[RememberedRow] = if super::seller_in(value).is_some() && last.is_some() { &shown.rows } else { &[] };
    let read = judged.iter().enumerate().filter(|(_, (row, _))| row.is_some()).map(|(k, _)| k);
    let in_view = list(value, "covered").iter().enumerate().filter(|(_, hidden)| hidden.truth() == Some(false)).map(|(k, _)| k);
    let remembered = known.iter().enumerate().filter(|(_, one)| one.entry.is_some()).map(|(k, _)| k);
    read.chain(in_view).chain(shown.under_mouse).chain(remembered).max().map_or(0, |last| last + 1)
}

/// How many seconds ago a covered row was read, in steps of 10, and of a minute from the first one on, so that the page is not built anew each second. None
/// while the row looks as if it were read: until it was covered for `COVERED` seconds, or the hand would change each row that it passes. A row whose page was
/// left says it at once: it can have changed meanwhile.
fn covered_for(row: &RememberedRow, now: f64) -> Option<i64> {
    let (since, read_at) = (row.covered_since.filter(|_| row.remembered())?, row.read_at?);
    if !row.left && now - since < COVERED {
        return None;
    }
    let age = ((now - read_at) as i64).max(0);
    Some(age - age % if age < 60 { 10 } else { 60 })
}

/// Whether the game's window "To sell" is open. It opens in the player's own shop alone, so nobody needs to know whose shop it is. One partly outside the
/// picture has an area too, without a value.
fn to_sell_open(state: &State) -> bool {
    state.areas.get("to_sell").is_some()
}

/// Whether some window lies where the labels stand: one that LeafPeek does not find, or "To sell" in a browser's pictures at normal size, where it is not
/// looked for. A row with a short name and price is read though the window lies over the end of its price, and counts as well.
fn under_dialog(state: &State, value: &Json) -> bool {
    // No row is true in both
    let covers = list(value, "covered").iter().chain(list(value, "price_end_covered")).filter(|one| one.truth() == Some(true)).count();
    placed_ones(state, "descriptions").is_empty() && covers >= DIALOG_COVERS
}

fn deals(good: usize, bad: usize) -> String {
    format!("{good} good and {bad} bad deal{}", if bad == 1 { "" } else { "s" })
}

fn picture_of(value: &Json) -> Vec<Placed> {
    list(value, "rows").iter().map(|row| (ShopRow::of(row), place_in_shop(row))).collect()
}

/// What one of the page's rows was read as.
fn entry_of(row: &RememberedRow) -> Option<ShopRow> {
    ShopRow::of(&row.entry.as_ref()?.to_json())
}

impl Analyzer {
    /// What the panel says of the open shop, and the labels beside its rows.
    pub(super) fn shop(&mut self, store: &Rc<Store>, state: &State, days: i64, limits: Limits) -> Result<Vec<Drawn<Action>>, Failure> {
        let whole = super::completed(state);
        self.slots.follow(whole.as_ref().unwrap_or(state));
        self.shown.follow(whole.as_ref().unwrap_or(state));
        // Each is kept again below only where a shop's seller is known, a description is paired, labels are drawn, or a shop is in sight
        let (mut memory, hover, not_known) = (self.memory.take(), self.hover.take(), std::mem::take(&mut self.not_known));
        let page = std::mem::replace(&mut self.open_shop, Shop::none(NoShop::NoneInSight, days));
        (self.verdict_words, self.not_priced) = (None, None);
        self.under_lines.clear();
        let (Some(value), Some(area)) = (super::shop_in(state), state.areas.get("player_shop")) else {
            if page.seller.as_ref().is_some_and(|seller| !self.window_name.refuses(seller)) && self.visits.open.is_some() && state.picture_time.is_some() {
                self.open_shop = page; // out of sight for less than 2 seconds (`visits::GONE`), or in one picture
            }
            self.places.forget(&self.slots);
            (self.followed, self.report, self.title) = (None, None, None);
            return Ok(Vec::new());
        };
        let seller = self.seller(value);
        self.title = self.title_left_out(state, value, seller.as_deref());
        let Some(seller) = seller else {
            self.places.forget(&self.slots);
            self.under.forget();
            (self.followed, self.report) = (None, None);
            return self.unnamed(store, state, area, value, &not_known, days, limits);
        };
        self.check(store, state, area, value).map_err(failed)?;
        if state.picture_time.is_none() {
            self.under.pause(state.time);
        }
        self.under_lines = self.under.lines(state.time);
        let picture = picture_of(value);
        // A covered place stands in for the row remembered there, while the list has surely not moved. A scroll bar unread in either picture counts as a move:
        // its labels are drawn unmarked, so the rule must be strict on what says where the list is
        let known = |name: &str| value.get(name).filter(|field| **field != Json::Null).cloned();
        let key = [Some(Json::from(seller.as_str())), known("first_row_visible"), known("last_row_visible"), known("scroll_position")];
        if let (Some(memory), Some(from)) = (&mut memory, self.shown.moved_from) {
            memory.places.iter_mut().skip(from).for_each(|place| place.entry = None); // the item under the mouse says that the list changed there
        }
        let strict = memory.as_ref().is_some_and(|memory| !key.contains(&None) && memory.key == key);
        let merged: Vec<Placed> = if let Some(memory) = memory.take_if(|memory| all_covered(state, area, &key, &picture, Some(memory))) {
            self.memory.insert(memory).places.iter().map(|one| (one.entry.clone(), one.place)).collect()
        } else {
            let rule = Rule { unknown_differs: true, ..Rule::new(&|one: &ShopRow, other: &ShopRow| one.shows_as(other)) };
            let (memory, merged) = covered::remember(memory.as_ref(), &key, &picture, state.time, &rule);
            self.memory = Some(memory);
            merged.into_iter().map(|one| (one.entry, one.place)).collect()
        };
        // For the labels and their count of deals alone: the verdict goes by `merged`
        let some_read = picture.iter().any(|(row, _)| row.is_some());
        let judged = if key.contains(&None) || !(some_read || description_over_all(state, area)) { merged.clone() } else { self.with_the_page(&merged) };
        let mine = same_name(Some(&seller), super::player(state).as_deref()) == Some(true);
        let hovered = if mine { self.hovered_words(store, state.time, &seller, days).map_err(failed)? } else { None };
        if let (Some(name), Some(words)) = (self.under_lines.first_mut(), &hovered) {
            *name += &format!(": {words}");
        }
        let spots: Vec<Option<Spot>> = (0..judged.len()).map(|number| self.slots.spot(number)).collect();
        let each = || judged.iter().map(|(row, _)| row.as_ref()).zip(&spots);
        // Once, so that all that is said of a row is of one check
        let held: Vec<Option<Check>> = each().map(|(row, spot)| self.held(row?, *spot)).collect();
        if state.picture_time.is_some() {
            // None: no picture of the game arrives, and the values are the last one's
            let page = self.shown.page;
            let rows = self.shown.rows.iter().enumerate().map(|(row, one)| (entry_of(one), page.map(|page| Spot { page, row }), covered_for(one, state.time))).collect();
            self.open_shop = self.page_shop(store, Some(&seller), value, mine, rows, days).map_err(failed)?;
        }
        let stocking = self.visits.open.as_ref().is_some_and(|open| open.borrow().stocking);
        let plain = match (mine, stocking) {
            (true, true) => Row::text("Your shop, not open yet").colour(OWN),
            (true, false) => Row::text("Your shop").colour(OWN),
            _ => Row::text(format!("{seller}'s shop")).colour(GREEN),
        };
        if to_sell_open(state) || mine && under_dialog(state, value) {
            return Ok(vec![plain.into()]);
        }
        // The verdict uses a remembered row only when every field of the key was read in both pictures and is unchanged: the rows alone can keep a wrong row when
        // the scroll bar is unread (`covered`, "the weak case"), and a wrong row here names a wrong asking price. It is worked out first, since the values keep
        // clear of its lines, and drawn last
        let rows = if strict { &merged } else { &picture };
        let told = if mine { Vec::new() } else { self.verdict(store, state, area, &seller, rows, hover, days, limits).map_err(failed)? };
        let mut found = Vec::new();
        if let Some(line) = self.under.line(state.time) {
            let of = self.under.tells().into_iter().map(|(reader, part, code)| About::all(&reader, &part, &code));
            found.push(Drawn::when(vec![Drawn::explains(Row::text(line).colour(GREY), of)], "checks", true));
        }
        found.extend(hovered.map(|words| Drawn::when(vec![Row::text(words).into()], "values", true)));
        self.follow_not_known(state, value, &judged, &not_known);
        let marks = each().map(|(row, spot)| self.mark(row?, *spot)).collect();
        let judged = Judged { rows: &judged, held, marks, seller: Some(&seller), mine, plain: plain.into(), told };
        found.extend(self.beside_rows(store, state, area, judged, days, limits).map_err(failed)?);
        Ok(found)
    }

    /// In the player's own shop, what is known of the price of the item under the mouse, which can still be in the inventory: what an NPC shop pays, and the two
    /// market values, without those of equipment whose price depends on the piece.
    fn hovered_words(&self, store: &Store, now: f64, seller: &str, days: i64) -> Answer<Option<String>> {
        let Some(name) = self.under.name(now).filter(|_| self.npc_prices) else { return Ok(None) };
        Ok(npc::under_mouse(self.npc(name), &asked(self.market(store, name, Some(seller), days), Values::default())?))
    }

    /// A shop whose seller is not known: the rows that read in this picture. None is remembered, since nothing tells for certain that the shop is still the same
    /// one. It can be the player's own, so nothing is said of whose it is and no deal is marked. There is no visit to keep a check: one that is open is of the shop
    /// before. What its rows cost is kept once it is surely another player's (`crate::looks`).
    #[allow(clippy::too_many_arguments)]
    fn unnamed(
        &mut self,
        store: &Store,
        state: &State,
        area: &Area,
        value: &Json,
        not_known: &BTreeMap<usize, f64>,
        days: i64,
        limits: Limits,
    ) -> Result<Vec<Drawn<Action>>, Failure> {
        let picture = picture_of(value);
        if state.picture_time.is_some() {
            let page = self.shown.page;
            let rows = picture.iter().enumerate().map(|(row, (one, _))| (one.clone(), page.map(|page| Spot { page, row }), None)).collect();
            self.open_shop = self.page_shop(store, None, value, false, rows, days).map_err(failed)?;
        }
        let advice = self.window_name.advice().map(|advice| Row::text(advice.on_the_game()).colour(GREY).into());
        let plain = Drawn::explains(Row::text(if self.looks.recorded() { PRICES_KEPT } else { SELLER_NOT_READ }).colour(GREY), [About::all("player_shop", "seller", "unread")]);
        if to_sell_open(state) || under_dialog(state, value) {
            return Ok(std::iter::once(plain).chain(advice).collect());
        }
        self.follow_not_known(state, value, &picture, not_known);
        let judged = Judged { held: vec![None; picture.len()], marks: vec![None; picture.len()], rows: &picture, seller: None, mine: false, plain, told: Vec::new() };
        let mut found = self.beside_rows(store, state, area, judged, days, limits).map_err(failed)?;
        found.extend(advice); // the shop's line is the last one there, since no verdict is given
        Ok(found)
    }

    /// The rows, and in the place of each that is not known the one that the page's memory has there. A price beside a wrong row is worse than none, so only while
    /// the scroll bar reads and names the page that the row was read on, by the bar too, and only while nothing says that this page, or the shop, was left since.
    /// Where no row reads now, an open description must explain it: the caller asks that.
    fn with_the_page(&self, judged: &[Placed]) -> Vec<Placed> {
        let sure = |k: usize| self.shown.rows.get(k).filter(|one| one.by_bar && !one.left).and_then(|one| one.entry.as_ref()).map(ToJson::to_json);
        let one = |(k, (row, place)): (usize, &Placed)| match sure(k).filter(|_| row.is_none()) {
            Some(entry) => (ShopRow::of(&entry), place_in_shop(&entry)),
            None => (row.clone(), *place),
        };
        judged.iter().enumerate().map(one).collect()
    }

    /// Notes since when each row that is surely there has not been known.
    fn follow_not_known(&mut self, state: &State, value: &Json, judged: &[Placed], before: &BTreeMap<usize, f64>) {
        let places = judged.iter().take(there(value, judged, &self.shown)).enumerate();
        self.not_known = places.filter(|(_, (row, _))| row.is_none()).map(|(k, _)| (k, before.get(&k).copied().unwrap_or(state.time))).collect();
    }

    /// The labels beside the rows of the open shop, then its line on the panel, and what the verdict said. The shop's line has no deals in the player's own shop, and
    /// where the seller is not known.
    fn beside_rows(&self, store: &Store, state: &State, area: &Area, judged: Judged<'_>, days: i64, limits: Limits) -> Answer<Vec<Drawn<Action>>> {
        let Limits { good, bad, .. } = limits;
        let cost: Vec<Edges> = judged.told.iter().filter_map(|one| if let Drawn::Shape(Shape::Text(text)) = one { Some(text) } else { None }).map(edges).collect();
        let (seller, mine) = (judged.seller, judged.mine);
        let no_deals = mine || seller.is_none();
        // The host moves each label with its row, and the verdict's lines with the description, from picture to picture
        let read_at = |name: &str| state.values.get(name).map_or(0.0, |value| value.read_at);
        let (shop_read_at, description) = (read_at("player_shop"), plugin::Follows::Description { read_at: read_at("descriptions") });
        let (mut counts, mut unread, mut drawing) = ([(0, 0); CHOICES], false, Vec::new());
        let shapes = |texts: Vec<Text>| -> Vec<Drawn<Action>> { texts.into_iter().map(|text| Drawn::Shape(Shape::Text(text))).collect() };
        for (number, ((row, place), (held, mark))) in judged.rows.iter().zip(judged.held.iter().zip(&judged.marks)).enumerate() {
            let its_row = plugin::Follows::ShopRow { row: number, read_at: shop_read_at };
            if self.not_known.get(&number).is_some_and(|since| state.time - since >= NOT_KNOWN_AFTER) {
                let (x, y, width, height) = ROW_PLACE;
                let its_place = (x, y + number as f64 * PITCH, width, height);
                // In place of the percent and the prices, which nearly every row has: hidden only with both
                drawing.extend(
                    by_choice((0..CHOICES).map(|choice| {
                        let [deals, values, ..] = shown(choice);
                        let sign = Beside { good, bad, cost: if deals { &cost } else { &[] }, sign: NOT_KNOWN, ..Beside::default() };
                        if deals || values { shapes(beside_row(its_place, &sign, area, state).1) } else { Vec::new() }
                    }))
                    .into_iter()
                    .map(|label| label.following(its_row)),
                );
            }
            let (Some(row), Some(place)) = (row, place) else { continue };
            let group = held.as_ref().and_then(|check| groups::group_of(&row.name, check));
            let found = asked(self.prices(store, row, group.as_ref(), seller, days, mine).map(Some), None)?;
            let read = found.is_some();
            unread |= !read;
            let GroupPrices { values: known, few } = found.unwrap_or_default();
            let average = asked(self.average(store, group.as_ref(), seller, days, mine), None)?;
            // In the own shop both values of its own group come before it
            let second = average.filter(|_| !(mine && known.sold.is_some() && known.listed.is_some()));
            let spot = SpotPrices::of(&row.name).has(row.each());
            let percent = known.sold.as_ref().filter(|_| !row.sold && !spot).map(|sold| prices::percent(row.each(), sold.price));
            let now = group.as_ref().map(|_| self.now());
            let asked_words = prices::Beside { each: row.each(), bundled: row.bundle() > 1, own: mine && second.is_none(), sold: row.sold, now, read };
            let words = prices::value_words(asked_words, &known, &few);
            let last = if mine || row.sold { Vec::new() } else { asked(self.own_words(store, row), Vec::new())? };
            let names = group.as_ref().filter(|_| known.sold.is_none()).map(|group| vec![groups::named(group), groups::short(group)]).unwrap_or_default();
            let npc = if mine && !row.sold { self.npc(&row.name).map(|price| price.beside(row.bundle() > 1)) } else { None };
            let clean = second.map(|average| prices::average_words(&average, self.now())).unwrap_or_default();

            // Whether the row counts as a deal, if its percent says so, and its labels, while these groups are shown
            let beside = |[deals, values, own_prices, marks]: [bool; 4]| -> (bool, Vec<Text>) {
                let given = Beside {
                    percent: percent.filter(|_| deals),
                    values: if values { words.clone() } else { Words::default() },
                    own: if own_prices { &last } else { &[] },
                    good,
                    bad,
                    mine: no_deals,
                    sold: row.sold,
                    mark: mark.filter(|_| marks),
                    names: if marks { &names } else { &[] },
                    second: if values { &clean } else { &[] },
                    cost: if deals { &cost } else { &[] },
                    sign: if spot && deals { SPOT } else { "" },
                };
                let (counted, mut drawn) = beside_row(*place, &given, area, state);
                // Else its price group is not known, and there is no mark to say so
                let too_few = seller.is_some() || !needs_hover(&row.name);
                if deals && !row.sold && !spot && given.percent.is_none() && read && given.mark.is_none() && given.names.is_empty() && too_few {
                    // A mark or a name says more than the sign for too few sales
                    let (_, signed) = beside_row(*place, &Beside { sign: prices::UNKNOWN, ..given.clone() }, area, state);
                    if signed.iter().skip(1).map(|text| &text.text).eq(drawn.iter().map(|text| &text.text)) {
                        drawn = signed; // else the sign cost another label its place or a word
                    }
                }
                if let Some(npc) = npc.as_ref().filter(|_| values) {
                    drawn = with_npc(*place, drawn, npc, area, state); // last, so that nothing else gives way to it
                }
                // A deal counts too where its percent gave way to the verdict's lines
                let gave_way = || !given.cost.is_empty() && given.percent.is_some() && beside_row(*place, &Beside { cost: &[], ..given.clone() }, area, state).0;
                (counted || gave_way(), drawn)
            };

            // By the groups that can make a difference to this row: most rows have no mark and no own price
            let mut made: BTreeMap<[bool; 4], (bool, Vec<Text>)> = BTreeMap::new();
            let mut drawn_by = Vec::with_capacity(CHOICES);
            for (choice, count) in counts.iter_mut().enumerate() {
                let [deals, values, own_prices, marks] = shown(choice);
                let key = [deals && (!cost.is_empty() || !row.sold || spot), values, own_prices && !last.is_empty(), marks && (mark.is_some() || !names.is_empty())];
                let (counted, drawn) = made.entry(key).or_insert_with(|| beside(key));
                if let Some(percent) = percent.filter(|_| *counted) {
                    count.0 += usize::from(percent < 0 && percent <= good);
                    count.1 += usize::from(percent > 0 && percent >= bad);
                }
                drawn_by.push(shapes(drawn.clone()));
            }
            drawing.extend(by_choice(drawn_by).into_iter().map(|label| label.following(its_row)));
        }
        if let Some(seller) = seller.filter(|_| !no_deals && !unread) {
            let line = |(choice, (good, bad)): (usize, (usize, usize))| {
                let [with_deals, ..] = shown(choice);
                vec![if with_deals { Row::text(format!("{seller}'s shop: {}", deals(good, bad))).colour(GREEN).into() } else { judged.plain.clone() }]
            };
            drawing.extend(by_choice(counts.into_iter().enumerate().map(line)));
        } else {
            drawing.push(judged.plain); // with a price that could not be read, nobody knows how many deals there are
        }
        if !judged.told.is_empty() {
            drawing.push(Drawn::when(judged.told, "deals", true).following(description));
        }
        Ok(drawing)
    }

    /// The verdict on the scrolled item under the mouse, beside its description, and its row on the panel; nothing when no description is read, it is not equipment,
    /// the box is at the picture's edge, or it cannot be paired with one row. It is drawn only once two pictures in a row paired the same description with the same
    /// row (`hover`); one picture is usually drawn more than once, so a picture is known by when its description and its shop were read, and both must be new.
    #[allow(clippy::too_many_arguments)]
    fn verdict(
        &mut self,
        store: &Store,
        state: &State,
        area: &Area,
        seller: &str,
        rows: &[Placed],
        hover: Option<(Paired, (f64, f64))>,
        days: i64,
        limits: Limits,
    ) -> Answer<Vec<Drawn<Action>>> {
        let descriptions = placed_ones(state, "descriptions");
        let (Some(hovered), Some(shown)) = (descriptions.first(), state.areas.get("descriptions")) else { return Ok(Vec::new()) };
        let Some(place) = place_of(hovered) else { return Ok(Vec::new()) };
        if hovered.get("at_edge").is_none_or(|edge| edge.truth() == Some(true)) {
            return Ok(Vec::new());
        }
        let name = hovered.get("name").and_then(Json::text).unwrap_or_default();
        let kit = hovered.get("equipment").filter(|kit| **kit != Json::Null);
        let improved = hovered.get("improved").and_then(Json::whole).unwrap_or(0);
        if kit.is_none() && (improved == 0 || equipment::of(name, None, None).next().is_none()) {
            return Ok(Vec::new()); // a clean piece has no cost to make in any case
        }
        let (scale, shop_scale) = (shown.scale as f64, area.scale as f64);
        let points = hovered_points(place).map(|(x, y)| (shown.x / scale + x as f64, shown.y / scale + y as f64));
        let (x, y, width, height) = ROW_PLACE;
        let places: Vec<pairing::Place> = rows
            .iter()
            .enumerate()
            .map(|(k, (row, _))| {
                let here = pairing::Place::new((area.x / shop_scale + x, area.y / shop_scale + y + k as f64 * PITCH, width, height));
                match row {
                    None => here,
                    Some(row) => pairing::Place { name: Some(row.name.clone()), price: Some(row.each()), sold: row.sold, equip: row.category == "Equip", ..here },
                }
            })
            .collect();
        let paired = pair(&points, &places, name).and_then(|at| places.get(at));
        let Some(kit) = kit else {
            let same = |one: &Json| one.get("stats").is_some_and(|stats| *stats != Json::Null) && place_of(one).is_some_and(|other| (other.0, other.1) == (place.0, place.1));
            if paired.is_some() && placed_ones(state, "equipment_numbers").iter().any(same) {
                // Where the numbers did not read, `under` says so for a piece whose stats count
                self.not_priced = Some(format!("Can't price {name}: its description was not read in full"));
                return Ok(vec![Row::text(NO_COST).colour(GREY).into()]);
            }
            return Ok(Vec::new());
        };
        let words = |of: &Json, field: &str| of.get(field).and_then(Json::text).map(str::to_owned);
        let piece = Piece {
            name: name.to_owned(),
            improved,
            gender: words(hovered, "gender"),
            type_shown: words(kit, "type"),
            stats: stats_of(kit).unwrap_or_default(),
            enhancements: kit.get("enhancements").and_then(Json::whole),
        };
        let now = (piece.clone(), place, paired.map(|paired| (paired.y, paired.name.clone(), paired.price)));
        let read_at = |name: &str| state.values.get(name).map_or(0.0, |value| value.read_at);
        let first = hover.filter(|(before, _)| *before == now).map_or_else(|| (read_at("descriptions"), read_at("player_shop")), |(_, first)| first);
        self.hover = Some((now, first));
        let new = |name: &str, first: f64| state.looked_at(name).is_some_and(|looked| looked > first);
        // The description follows the mouse one picture late
        let Some(paired) = paired.filter(|_| new("descriptions", first.0) && new("player_shop", first.1)) else { return Ok(Vec::new()) };
        self.keep(store);
        let wanted = Asked { piece, price: paired.price, leave_out: self.left_out(Some(seller)), world: self.world.clone(), days, limits };
        let kept = self.kept.borrow().verdicts.iter().find(|(of, _)| *of == wanted).map(|(_, judged)| Rc::clone(judged));
        let judged = match kept {
            Some(judged) => judged,
            None => {
                let piece = &wanted.piece;
                let one = Described {
                    name,
                    gender: piece.gender.as_deref(),
                    type_shown: piece.type_shown.as_deref(),
                    improved: Some(improved),
                    stats: &piece.stats,
                    enhancements: piece.enhancements.unwrap_or(0),
                    record: None,
                };
                let listed = |name: &str| self.values(store, name, Some(seller), days).map(|values| values.listed);
                let low = |name: &str| self.low(store, name, Some(seller), days);
                let judged = verdict::judge(one, paired.price, listed, low, verdict::Limits { good: limits.good, bad: limits.bad });
                let Some(judged) = asked(judged.map(Some), None)? else { return Ok(Vec::new()) }; // the prices it needs cannot be read now
                let judged = Rc::new(judged);
                self.kept.borrow_mut().verdicts.push((wanted, Rc::clone(&judged)));
                judged
            }
        };
        self.verdict_words = verdict::sentence(name, improved, &judged);
        let mut told: Vec<Drawn<Action>> = self.verdict_words.iter().map(|words| Row::text(words.clone()).into()).collect();
        let size = 10.0 * scale * state.text_size;
        let lines = verdict::lines(&judged, ((BOX_WIDTH / (LETTER * 10.0 * state.text_size)).floor() as usize).max(1));
        let longest = lines.iter().map(|line| line.chars().count()).max().unwrap_or(0) as f64;
        let (x, y, _, height) = (place.0 as f64, place.1 as f64, place.2, place.3 as f64);
        let (mut left, mut top) = (shown.x + (x + NARROWEST + BELOW) * scale, shown.y + y * scale);
        if descriptions.len() > 1 || left + longest * LETTER * size > shown.x + shown.width {
            // The worn item's box stands there, or the picture may end: below the box
            left = shown.x + x * scale;
            top += (height + BELOW) * scale;
        }
        if lines.is_empty() || top + lines.len() as f64 * LINE * size > shown.y + shown.height {
            return Ok(told); // past the area's bottom, where the picture may end: the panel alone says it
        }
        for (number, line) in lines.into_iter().enumerate() {
            let colour = match &*judged {
                Verdict::Priced(priced) if number > 0 && priced.judgement == Some(Judgement::More) => deal_colour(priced.percent.unwrap_or(0), limits.good, limits.bad),
                Verdict::Priced(_) => super::labels::BLACK.to_owned(),
                _ => LINE_GREY.to_owned(),
            };
            let text = Text { colour, size: size.into(), background: Some(WHITE.to_owned()), ..Text::new(left, top + number as f64 * LINE * size, line) };
            told.push(Drawn::Shape(Shape::Text(text)));
        }
        Ok(told)
    }

    /// The shop's seller: the one read now, or while it is covered, the open visit's, as long as the visit lasts (2 seconds after the seller was last read) and the
    /// picture shows the same shop, not another one opened meanwhile. The title, when read, must be the visit's, and one of the rows read must be one the visit saw.
    /// Two shops can have the same title, but of 54 shops opened one after another none showed a row of the one before. With no row read, the title must be read.
    /// `step` has brought the visit up to date. A name that the letters in sight speak against is not given back from there, nor one that has to be proved again
    /// (`WindowName`). None when not known.
    pub(super) fn seller(&self, value: &Json) -> Option<String> {
        if let Some(seller) = super::seller_in(value) {
            return Some(seller.to_owned());
        }
        let visit = self.visits.open.as_ref().map(|visit| visit.borrow()).filter(|visit| !self.window_name.refuses(&visit.seller))?;
        let title = value.get("title").and_then(Json::text).filter(|title| !title.is_empty());
        if title.is_some_and(|title| title != visit.title) {
            return None;
        }
        let mut rows = list(value, "rows").iter().filter_map(ShopRow::of).peekable();
        let same = if rows.peek().is_none() { title.is_some() } else { rows.any(|row| visit.rows.contains(&row) || visit.last.contains(&row)) };
        same.then(|| visit.seller.clone())
    }

    /// Whether the title of this shop, which has a seller, reads, or one of its rows is one that the open visit of that seller saw.
    pub(super) fn has_its_title_or_a_row_of_the_visit(&self, value: &Json) -> bool {
        let title = value.get("title").and_then(Json::text).is_some_and(|title| !title.is_empty());
        let visit = self.visits.open.as_ref().map(|visit| visit.borrow()).filter(|visit| super::seller_in(value) == Some(visit.seller.as_str()));
        title || visit.is_some_and(|visit| list(value, "rows").iter().filter_map(ShopRow::of).any(|row| visit.rows.contains(&row) || visit.last.contains(&row)))
    }

    /// The open shop's title, or None in the player's own shop: others' shops can have that title. While it does not read, it is that of the open visit, or of the
    /// open look where the seller is not known.
    fn title_left_out(&self, state: &State, value: &Json, seller: Option<&str>) -> Option<String> {
        let own = value.get("own_open").and_then(Json::truth).is_some() || same_name(seller, super::player(state).as_deref()) == Some(true);
        let read = value.get("title").and_then(Json::text).filter(|title| !title.is_empty()).map(str::to_owned);
        let kept = || if seller.is_some() { self.visits.open.as_ref().map(|visit| visit.borrow().title.clone()) } else { self.looks.title() };
        read.or_else(kept).filter(|_| !own)
    }

    /// The open shop for the page, with the same prices as on the game. `rows` come with their slots, by the page of `RememberedShop`, and for how long each is
    /// covered; those covered now have their check too, so that a row that reads again has the check it had. Without a `seller` the shop says why nothing of it is
    /// recorded, and equipment that needs a hover has no check, since none is kept.
    fn page_shop(&self, store: &Store, seller: Option<&str>, value: &Json, mine: bool, rows: Vec<(Option<ShopRow>, Option<Spot>, Option<i64>)>, days: i64) -> Answer<Shop> {
        let mut found = Vec::new();
        for (place, (row, spot, covered)) in (1..).zip(rows) {
            let Some(row) = row else {
                found.push(None);
                continue;
            };
            let check = seller.and_then(|_| self.held(&row, spot));
            let (hover, group) = (needs_hover(&row.name), check.as_ref().and_then(|check| groups::group_of(&row.name, check)));
            let prices = asked(self.prices(store, &row, group.as_ref(), seller, days, mine).map(Some), None)?;
            let why = match () {
                () if prices.is_none() => Why::Unread,
                () if hover && seller.is_none() => Why::Kept,
                () if hover && check.is_none() => Why::Check,
                () if hover && group.is_none() => Why::Unfit,
                () if hover => Why::Alone,
                () if differs(&row.name) => Why::Several,
                () => Why::Few,
            };
            let GroupPrices { values, few } = prices.unwrap_or_default();
            let npc = if mine && !row.sold { self.npc(&row.name) } else { None };
            let slot = slot_of(spot, self.shown.pages()).filter(|(_, certain)| *certain).map(|(slot, _)| slot);
            let check = (hover && seller.is_some()).then_some(check);
            found.push(Some(Shown { row, covered, sold: values.sold, listed: values.listed, npc, few, why, check, slot, page: spot.map(|spot| spot.page), place }));
        }
        let title = value.get("title").and_then(Json::text).unwrap_or_default().to_owned();
        let of_visit = || self.visits.open.as_ref().filter(|_| seller.is_some()).map(|visit| visit.borrow().title.clone()).unwrap_or_default();
        Ok(Shop {
            open: true,
            why: seller.is_none().then(|| if self.looks.recorded() { NoShop::PricesKept } else { NoShop::SellerNotRead }),
            advice: self.window_name.advice().filter(|_| seller.is_none()),
            seller: seller.map(str::to_owned),
            title: if title.is_empty() { of_visit() } else { title },
            own: mine,
            npc_prices: mine && self.npc_prices,
            days,
            rows: found,
            list: self.slots.number,
        })
    }

    /// What a row shows of its item's prices (`GroupPrices::beside`). For equipment that needs a hover, those of its piece's `group`, and none while that is not
    /// known; for any other item, cosmetic pieces too, its market values. None for a name of different items, since they can be the other item's. Refused too while
    /// the shop's earlier visits cannot be read, since they can have the piece's check.
    fn prices(&self, store: &Store, row: &ShopRow, group: Option<&Group>, seller: Option<&str>, days: i64, mine: bool) -> Answer<GroupPrices> {
        if needs_hover(&row.name) {
            let Some(group) = group else {
                let not_asked = self.visits.open.as_ref().is_some_and(|visit| visit.borrow().checks.earlier_of.is_none());
                return match store.unread().filter(|_| seller.is_some() && not_asked) {
                    Some(why) => Err(Trouble::refused(why)),
                    None => Ok(GroupPrices::default()),
                };
            };
            return Ok(self.group(store, group, seller, days)?.beside(mine));
        }
        Ok(GroupPrices { values: self.market(store, &row.name, seller, days)?, few: FewPrices::default() }.beside(mine))
    }

    /// The value of the item's clean, average piece, for a row whose piece is another: the sold one, or in the player's own shop the listed one where no sold one is
    /// known.
    fn average(&self, store: &Store, group: Option<&Group>, seller: Option<&str>, days: i64, mine: bool) -> Answer<Option<MarketValue>> {
        let Some(average) = group.and_then(|group| groups::average(&group.name, Some(group.kind)).filter(|average| average != group)) else { return Ok(None) };
        let values = self.group(store, &average, seller, days)?.beside(mine).values;
        Ok(values.sold.or(values.listed))
    }

    /// The last price the player listed the row's item for, the fullest words first. None for equipment that needs a hover, and for a name of different items,
    /// which may not be the player's.
    fn own_words(&self, store: &Store, row: &ShopRow) -> Answer<Vec<String>> {
        Ok(self.own(store, &row.name)?.map(|last| prices::own_words(&last, self.now(), row.bundle() > 1)).unwrap_or_default())
    }
}

/// Where a line of the verdict lies.
fn edges(text: &Text) -> Edges {
    let (x, y, size) = (text.x.value(), text.y.value(), text.size.value());
    (x, y, x + wide(&text.text, false) * size, y + TALL * size)
}
