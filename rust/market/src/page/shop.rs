//! The shop open now: its section on the page, and the card on the Overview.

use super::cells::{
    self, Deals, NAME, NONE, NONE_CHECKED, NONE_YET, SELLER, TITLE, UNFIT, VERDICT, covered, covered_rows, money, named, noted, percent, price_title, remembered, sold,
    stats_words, words,
};
use super::room::{Draft, neutral};
use super::{CARD, Cell, OPEN_NOW, Page, Place, Row, Section, Table, TableRow, Value, Whose};
use crate::checks::Check;
use crate::db::Answer;
use crate::field::Field;
use crate::npc::NpcPrice;
use crate::prices::{self, EQUIPMENT_DAYS, Few, FewPrices, MarketValue};
use crate::rows::Row as InShop;
use crate::spot_price::{SPOT, SpotPrices};
use crate::stacks::whole_stack;
use crate::store::asked;

/// Letters shown on the card of a shop's title, so that it takes one line, and of a problem.
const CARD_TITLE: usize = 30;
pub const CARD_PROBLEM: usize = 120;

/// Why no shop is shown, or what is not recorded of it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NoShop {
    NoneInSight,
    /// Nothing of it is recorded.
    SellerNotRead,
    /// Its seller does not read either, and its prices are recorded without one.
    PricesKept,
}

impl NoShop {
    fn said(self) -> &'static str {
        match self {
            Self::NoneInSight => "No player shop in sight. Open one in the game, and its rows show here with their market value.",
            Self::SellerNotRead => "The seller's name is not read, so nothing is recorded.",
            Self::PricesKept => "Seller's name not read: prices kept without it.",
        }
    }
}

/// What the player can do where a seller's name does not read. None of the lines promises that it will read then, nor names another player.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Advice {
    /// Nothing covers the name, and the window "Character Info" is not there.
    Click,
    /// Something covers it, and the window is not there.
    Uncover,
    /// The window was there before the shop.
    CloseFirst,
    /// The window's name is not the shop's.
    Another,
    /// The two windows show too little of the name.
    NoHelp,
}

impl Advice {
    /// As long as the overlay's panel has room for.
    pub fn on_the_game(self) -> &'static str {
        match self {
            Self::Click => "For the seller, click SELLER INFO",
            Self::Uncover => "Uncover the name, or click SELLER INFO",
            Self::CloseFirst => "Close Character Info, click SELLER INFO again",
            Self::Another => "Character Info shows another player",
            Self::NoHelp => "Character Info did not help with the name",
        }
    }

    pub fn on_the_page(self) -> &'static str {
        match self {
            Self::Click => "The seller's name cannot be read here. Click SELLER INFO in the shop: the name may be readable there.",
            Self::Uncover => "Something covers the seller's name. Move the mouse or a window off it, or click SELLER INFO in the shop.",
            Self::CloseFirst => "Character Info was open before this shop was in sight, so it can be another player's. Close it, then click SELLER INFO in this shop.",
            Self::Another => "Character Info shows another player. Close it, then click SELLER INFO in this shop.",
            Self::NoHelp => {
                "Character Info did not help: too little of the name can be seen in the two windows. If the mouse or a window covers it, move that away. Otherwise this \
                 shop stays without a seller."
            }
        }
    }
}

/// Why a row has no market value.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Why {
    /// Several items have its name.
    Several,
    /// It was not checked.
    Check,
    /// A check is not kept, since the seller is not known.
    Kept,
    /// What was read fits no piece of its name.
    Unfit,
    /// No other piece like it was checked.
    Alone,
    /// There are too few prices.
    Few,
    /// The database refuses at the moment.
    Unread,
}

impl Why {
    /// What the page says of the missing value. `of`: which kind is missing, where that is to be told. Follows `NO_MARKET_VALUE`.
    fn said(self, of: Option<prices::What>) -> &'static str {
        match (self, of) {
            (Self::Few, Some(prices::What::Listed)) => "too few prices yet",
            (Self::Few, _) => "too few seen sold",
            (Self::Several, _) => "several items have this name",
            (Self::Check, _) => "hover to check",
            (Self::Kept, _) => "its stats are not kept here",
            (Self::Unfit, _) => UNFIT,
            (Self::Unread, _) => "the records cannot be read now",
            (Self::Alone, None) => "no other one checked",
            (Self::Alone, Some(prices::What::Sold)) => "no sold one checked",
            (Self::Alone, Some(prices::What::Listed)) => "no listed one checked",
        }
    }
}

/// A row of the open shop, with the same prices as on the game.
#[derive(Debug, Clone, PartialEq)]
pub struct ShopRow {
    pub row: InShop,
    /// For how many seconds it is covered, in steps; None where it reads now.
    pub covered: Option<i64>,
    /// Its item's or its price group's value, with which its price is compared.
    pub sold: Option<MarketValue>,
    /// None in another player's shop.
    pub listed: Option<MarketValue>,
    /// What an NPC shop pays for one, where that is told and known.
    pub npc: Option<NpcPrice>,
    pub few: FewPrices,
    /// Why there is no value.
    pub why: Why,
    /// Of a row that needs a hover, in a shop whose seller is known: its check, None inside while it has none.
    pub check: Option<Option<Check>>,
    /// Its number in the shop, None while that is not certain.
    pub slot: Option<i64>,
    /// Where the list stands.
    pub page: Option<crate::spot::Page>,
    /// Which row in sight it is, from 1.
    pub place: i64,
}

impl ShopRow {
    /// Whether its price is for the shop's spot.
    fn is_spot(&self) -> bool {
        SpotPrices::of(&self.row.name).has(self.row.each())
    }
}

/// What stands in the place of a sold row's percent.
fn sold_for(spot: bool) -> Value {
    if spot { sold().note(SPOT).into() } else { sold().into() }
}

/// The open shop as the page shows it, or why there is none. Follows what `Analyzer._page_shop` gives.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Shop {
    pub open: bool,
    pub why: Option<NoShop>,
    /// Beside a reason, once it has lasted.
    pub advice: Option<Advice>,
    pub seller: Option<String>,
    pub title: String,
    pub own: bool,
    /// Whether it is told what an NPC shop pays: in the own shop.
    pub npc_prices: bool,
    /// How far the prices look back.
    pub days: i64,
    /// None for a row of which nothing is known.
    pub rows: Vec<Option<ShopRow>>,
    /// The number of the list in sight.
    pub list: i64,
}

impl Shop {
    /// What the page is told when there is no shop to show. Follows `_no_shop`.
    pub fn none(why: NoShop, days: i64) -> Self {
        Self { why: Some(why), days, ..Self::default() }
    }

    fn known(&self) -> impl Iterator<Item = &ShopRow> {
        self.rows.iter().flatten()
    }
}

/// Whose the open shop is, and so many letters of its title.
fn whose(shop: &Shop, seller: &str, most: usize) -> String {
    let whose = if shop.own { "Your shop".to_owned() } else { format!("{}'s shop", words(seller, SELLER)) };
    if shop.title.is_empty() { whose } else { format!("{whose} · {}", words(&shop.title, most)) }
}

impl Page {
    /// The open shop's rows for the Overview. Follows `_card`.
    pub(super) fn card_section(&mut self, shop: Option<&Shop>, problem: &str, deals: Deals) -> Answer<Section> {
        let shown = shop.filter(|shop| shop.open);
        let unnamed = shown.is_some_and(|shop| shop.seller.is_none());
        let plain = unnamed || shown.is_some_and(|shop| shop.own);
        let (mut rows, mut ages) = (Vec::new(), Vec::new());
        for one in shown.iter().flat_map(|shop| &shop.rows) {
            let Some(one) = one else {
                rows.push(TableRow::new(vec![Cell::text("Not read").tone("unknown").into(), NONE.into(), NONE.into()]));
                continue;
            };
            let (mut name, mut price) = (Cell::text(words(&one.row.name, NAME)), money(Some(one.row.each())));
            if let Some(age) = one.covered {
                (name, price) = (remembered(name), remembered(price));
                ages.push(age);
            }
            let of_it: Value = if one.row.sold {
                sold_for(one.is_spot())
            } else if one.is_spot() {
                cells::spot().into()
            } else if one.why == Why::Check {
                Cell::text("hover").tone("unknown").mark("none").hint("hold the mouse on it in the game").into()
            } else {
                deals.chip_of_a_deal(percent(one.row.each(), one.sold.as_ref().map(|sold| sold.price)), plain)
            };
            rows.push(TableRow::new(vec![name.into(), of_it, price.into()]));
        }
        let last = if !problem.is_empty() {
            Row::text(problem).tone("bad").mark("auto").wrap()
        } else if unnamed {
            let kept = shown.is_some_and(|shop| shop.why == Some(NoShop::PricesKept));
            neutral(format!("Its seller is not known: {}, and no deal is marked", if kept { "prices are kept without it" } else { "nothing is recorded" }))
        } else if !ages.is_empty() {
            Row::text(covered_rows(&ages)).tone("remembered").wrap()
        } else if plain {
            neutral("No deal is marked in your own shop")
        } else {
            neutral(self.recorded()?)
        };
        let title = price_title(shown.iter().flat_map(|shop| shop.known()).map(|one| one.row.id));
        let first = match shown.map(|shop| (shop, &shop.seller)) {
            None => "No player shop in sight".to_owned(),
            Some((_, None)) => "A player's shop".to_owned(),
            Some((shop, Some(seller))) => whose(shop, seller, CARD_TITLE),
        };
        let columns = ["Item", "Deal", title].map(str::to_owned).to_vec();
        let table = Table::new(columns, rows).empty("Open a player's shop in the game, and its rows show here.");
        Ok(Section::new(CARD, vec![neutral(first).into(), table.into(), last.into()]))
    }

    fn recorded(&mut self) -> Answer<String> {
        Ok(match asked(self.counted().map(Some), None)? {
            Some(counted) => format!("{counted} recorded{}", self.store.until()),
            None => {
                self.unread = true;
                "The records cannot be read at the moment".to_owned()
            }
        })
    }

    /// The shop open now, its rows as they stand in the game. In the player's own shop no deal is marked, nor in an item opened there, since good and bad are the
    /// buyer's view; nor in one whose seller is not known, which can be the player's own. Its title has no tone: a web page would write the tone's word before
    /// "Your shop".
    pub(super) fn shop_section(&mut self, shop: Option<&Shop>, verdict: Option<&str>, deals: Deals) -> Answer<Draft> {
        let Some(shop) = shop.filter(|shop| shop.open) else {
            let why = shop.and_then(|shop| shop.why).unwrap_or(NoShop::NoneInSight);
            let table = Table::new(["Item", "Deal", "Recorded", "Market value"].map(str::to_owned).to_vec(), Vec::new()).empty(why.said());
            return Ok(Section::new(OPEN_NOW, vec![table.into()]).into());
        };
        let unnamed = shop.seller.is_none();
        let both = shop.own; // another player's shop shows nothing of what shops ask
        let mut columns = vec!["Item", "Deal", if unnamed { "Price" } else { "Recorded" }];
        columns.extend(shop.npc_prices.then_some("NPC"));
        columns.extend(if both { &["Market, sold", "Market, listed"][..] } else { &["Market value"] });
        let (mut rows, mut details) = (Vec::new(), Vec::new());
        for one in &shop.rows {
            let (row, detail) = match one {
                None => {
                    let cells = std::iter::once("Not read".into()).chain(columns.iter().skip(1).map(|_| NONE.into())).collect();
                    (TableRow::new(cells).tone("unknown"), Vec::new())
                }
                Some(one) => self.shop_row(shop, one, deals),
            };
            rows.push(row);
            details.push(detail);
        }
        let mut below: Vec<String> = Vec::new();
        below.extend(unnamed.then(|| shop.why.unwrap_or(NoShop::SellerNotRead).said().to_owned()));
        below.extend(shop.advice.filter(|_| unnamed).map(|advice| advice.on_the_page().to_owned()));
        below.extend(verdict.filter(|verdict| !verdict.is_empty()).map(str::to_owned));
        below.push(self.below_the_shop(shop)?);
        if shop.npc_prices {
            let stacks = shop.known().any(|one| one.npc.is_some_and(|price| price.stack));
            below.push(format!("NPC: what an NPC shop pays you for one.{}", if stacks { " “+”: more with each star in the stack." } else { "" }));
        }
        let title = shop.seller.as_ref().map_or_else(|| OPEN_NOW.to_owned(), |seller| whose(shop, seller, TITLE));
        let table = Table::new(columns.into_iter().map(str::to_owned).collect(), rows).empty("No row of this shop is read.");
        let lines = below.iter().map(|line| neutral(words(line, VERDICT)).into());
        Ok(Draft::Section { title, parts: std::iter::once(Draft::Table { table, details }).chain(lines).collect(), searched: 0 })
    }

    /// What the prices beside the open shop's rows rest on.
    fn below_the_shop(&self, shop: &Shop) -> Answer<String> {
        let days = if shop.days == 1 { "day".to_owned() } else { format!("{} days", shop.days) };
        let stacks = if shop.known().any(|one| whole_stack(one.row.id)) { ", and for throwing stars for a whole stack" } else { "" };
        // Nobody knows which are its own where the seller is not known, but for those that were kept under its title
        let others = match (&shop.seller, shop.why) {
            (Some(_), _) => "without this shop's own prices",
            (None, Some(NoShop::PricesKept)) => "this shop's own among them, if any were recorded with its seller's name",
            (None, _) => "this shop's own among them, if it has any on record",
        };
        let unread = if shop.known().any(|one| one.why == Why::Unread) { " or the records cannot be read now" } else { "" };
        let mut said = format!(
            "Prices are for one item{stacks}. Market value: the last {days}{}, {others}. The percent compares with the sold value; it is “{NONE}” where too few were seen sold{unread}.",
            self.within_above()?
        );
        if shop.known().any(|one| one.check.is_some()) {
            said += &format!(
                " Equipment that takes scrolls: the last {} days, only pieces whose stats were read under the mouse, with the same enhancements left and the same stats that count \
                 for the price. “Shown” in its details names those stats.",
                shop.days.max(EQUIPMENT_DAYS)
            );
        }
        Ok(said)
    }

    fn shop_row(&mut self, shop: &Shop, one: &ShopRow, deals: Deals) -> (TableRow, Vec<Draft>) {
        let (row, now) = (&one.row, self.now());
        let plain = shop.own || shop.seller.is_none();
        let known = one.sold.is_some() || one.listed.is_some() || one.few.sold.is_some() || one.few.listed.is_some();
        // Which kind is missing: always told but where no piece of either kind was checked, which only the own shop can say
        let tells_kind = one.why == Why::Few || (one.why == Why::Alone && (!shop.own || known));
        let value = |what, value: Option<&MarketValue>, few: Option<&Few>| match few {
            Some(few) if value.is_none() => cells::none().note(cells::few(few, now)),
            _ => cells::value(value, one.why.said(tells_kind.then_some(what)), now),
        };
        let mut values = vec![value(prices::What::Sold, one.sold.as_ref(), one.few.sold.as_ref())];
        if shop.own {
            values.push(value(prices::What::Listed, one.listed.as_ref(), one.few.listed.as_ref()));
        }
        let note = one.check.as_ref().map(|check| stats_words(check.as_ref()));
        let (place, shown) = self.settle(shop.seller.as_deref(), shop.list, one);
        let mut name = named(&row.name, row.id, note);
        let mut price = noted(money(Some(row.each())), prices::bundle_words(&Field::Int(row.price), &Field::Int(row.per_bundle), row.id));
        if let Some(age) = one.covered {
            // What was read of the row takes the tone, and the deal's chip keeps its own. The words stand below the price, where the market value beside it has a
            // line already, so no row gets higher under the mouse. A bundle has its own words there, and says it when it is pointed at
            (name, price) = (remembered(name), remembered(price));
            price = if price.note.is_some() { price.hint(covered(age)) } else { price.note(covered(age)) };
        }
        let deal: Value = if row.sold {
            sold_for(one.is_spot())
        } else if one.is_spot() {
            cells::spot().into()
        } else {
            deals.chip(percent(row.each(), one.sold.as_ref().map(|sold| sold.price)), plain)
        };
        let mut cells: Vec<Value> = vec![name.into(), deal, price.into()];
        cells.extend(shop.npc_prices.then(|| one.npc.map_or_else(|| NONE.into(), |price| Cell::text(price.figure()).into())));
        cells.extend(values.into_iter().map(Value::from));
        let none = if shop.seller.is_none() { NONE_YET } else { NONE_CHECKED }; // a hover is not kept where the seller is not known
        self.row(format!("shop {shown} {}", words(&row.name, NAME)), &row.name, cells, Opened { deals, plain, place, none })
    }

    /// What the piece set in a row of the open shop is kept by: the seller, the item and the slot's number, or, while that is not certain, the row's place in sight,
    /// which is given by itself too. When a place gets its number, what was set there goes along, and so does the row where it is open. So alike rows are set apart.
    /// While the seller does not read, the list's number stands for them, since the next such shop is another one; what was set goes along once they do, and stays
    /// when the name is covered again. Follows `_settle`.
    fn settle(&mut self, seller: Option<&str>, number: i64, one: &ShopRow) -> (Place, String) {
        let name = &one.row.name;
        let mut places = vec![format!("? {}", one.place)];
        places.extend(one.page.map(|page| format!("{page} {}", one.place)));
        places.extend(one.slot.map(|slot| slot.to_string()));
        let now = places.last().cloned().unwrap_or_default();
        if let Some(seller) = seller {
            self.seller_of = Some((number, seller.to_owned()));
        }
        let list = Whose::List(number);
        let whose = match &self.seller_of {
            Some((list, seller)) if *list == number => Whose::Seller(seller.clone()),
            _ => list.clone(),
        };
        let kept = |whose: &Whose, place: &String| Place::Row { whose: whose.clone(), name: name.clone(), place: place.clone() };
        let settled = kept(&whose, &now);
        for who in [&whose, &list] {
            for place in &places {
                let before = kept(who, place);
                if before != settled
                    && let Some(group) = self.chosen.remove(&before)
                {
                    self.chosen.insert(settled.clone(), group);
                }
            }
        }
        let new = format!("shop {now} {}", words(name, NAME));
        for place in places.iter().filter(|place| **place != now) {
            let old = format!("shop {place} {}", words(name, NAME));
            if self.clicked.remove(&old) {
                self.clicked.insert(new.clone());
                let mut opened: Vec<String> = Vec::new();
                for key in self.opened.drain(..) {
                    let key = if key == old { new.clone() } else { key };
                    if !opened.contains(&key) {
                        opened.push(key);
                    }
                }
                self.opened = opened;
                if self.last == old {
                    self.last.clone_from(&new);
                }
            }
        }
        (settled, now)
    }
}

/// How an item is shown that is opened under a row, or searched.
#[derive(Debug, Clone)]
pub struct Opened {
    pub deals: Deals,
    /// Marks no deal.
    pub plain: bool,
    /// What the piece that is set in it is kept by.
    pub place: Place,
    /// What stands where no piece was checked.
    pub none: &'static str,
}

impl Opened {
    pub fn of(name: &str, deals: Deals) -> Self {
        Self { deals, plain: false, place: Place::Item(name.to_owned()), none: NONE_CHECKED }
    }
}
