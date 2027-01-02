//! The Market Analyzer itself: it takes in each state, records visits, and draws what stands beside a shop's rows. Follows
//! `leafpeek/plugins/market_analyzer/main.py`, whose head tells what is drawn and why.
//!
//! `shop` draws the open shop, `checking` follows the hovers over it, `labels` places the labels beside its rows, and `to_sell` says what stands beside the window "To sell".

mod checking;
mod known;
mod labels;
mod shop;
mod to_sell;
mod window_name;

#[cfg(feature = "proof")]
pub(crate) use labels::{deal_colour, wide};

use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fmt;
use std::rc::Rc;

use helpers::covered::Memory;
use helpers::{RememberedShop, ShopSlots};
use plugin::{Drawn, Failure, Given, Kit, Part, Plugin, Row};
use types::protocol::{self, State};
use types::{FromJson, Json, Object, PlayerShop};

use crate::db::{Answer, Trouble};
use crate::groups::Group;
use crate::hovers::Places;
use crate::looks::{self, Looks};
use crate::page::{Action, NoShop, Page, Shop, Told};
use crate::prices::{self, GroupPrices, Groups, MarketValue, OwnLast, Values};
use crate::rows::Row as ShopRow;
use crate::shops::LeftOut;
use crate::store::{Outside, Store, asked};
use crate::under_mouse::UnderMouse;
use crate::verdict::Verdict;
use crate::visits::{Context, Look, Shared, Visits, WRITE_EVERY, compare, sold_since};
use crate::worlds::counts_for;

const GREEN: &str = "#40ff80";
/// The player's own shop, here and on the page.
const OWN: &str = "#60c0ff";
/// A shop whose seller is not known.
const GREY: &str = "#c0c0c0";
/// As the host shows a plugin's problems.
const RED: &str = "#ff5050";
/// As plugin.yaml declares them.
const GOOD: i64 = -10;
const BAD: i64 = 10;
const DAYS: i64 = 7;
/// Seconds that prices are kept at most.
const KEPT: f64 = 60.0;
/// Milliseconds for which another program's lock is waited for at the start.
const WAIT: u32 = 5000;

/// A place in the interface's pixels: x, y, width and height.
type Place = (f64, f64, f64, f64);

/// Why a write failed.
#[derive(Debug, Clone)]
struct NotWritten {
    why: Trouble,
    /// Whether a visit was dropped before for an error of its own, which nothing else would tell.
    dropped: bool,
}

impl From<Trouble> for NotWritten {
    fn from(why: Trouble) -> Self {
        Self { why, dropped: false }
    }
}

/// An error of the records as Python names it.
fn failure(trouble: &Trouble) -> Failure {
    use rusqlite::ffi::{SQLITE_CONSTRAINT, SQLITE_INTERNAL, SQLITE_MISMATCH, SQLITE_MISUSE, SQLITE_NOMEM, SQLITE_NOTFOUND, SQLITE_RANGE, SQLITE_TOOBIG};
    let kind = match trouble {
        trouble if trouble.is_refusal() => "OperationalError",
        Trouble::Database { code, .. } => match code & 0xFF {
            SQLITE_CONSTRAINT | SQLITE_MISMATCH => "IntegrityError",
            SQLITE_INTERNAL | SQLITE_NOTFOUND => "InternalError",
            SQLITE_MISUSE | SQLITE_RANGE => "InterfaceError",
            SQLITE_NOMEM => "MemoryError",
            SQLITE_TOOBIG => "DataError",
            _ => "DatabaseError",
        },
        Trouble::Broken(_) => "TypeError",
    };
    Failure::new(kind, trouble.to_string())
}

fn failed(trouble: Trouble) -> Failure {
    failure(&trouble)
}

/// A price's key: the item, the shop that is left out, the world and the days.
type Key = (String, LeftOut, Option<String>, i64);

/// What the prices were worked out from, kept until the store's next write and for `KEPT` seconds at most. The writes of the looks with the open shop's title
/// change nothing here, since these looks are left out: such a shop is written every 10 seconds while it is open.
#[derive(Debug, Default)]
struct Kept {
    /// That title, and the store's count of all other writes; None before anything is kept.
    of: Option<(Option<String>, u64)>,
    /// When they began to be kept.
    since: f64,
    values: HashMap<Key, Values>,
    /// The clean prices.
    low: HashMap<Key, Option<MarketValue>>,
    /// The verdicts built on them, by all that they were worked out from.
    verdicts: Vec<(shop::Asked, Rc<Verdict>)>,
    /// The last own prices.
    own_last: HashMap<(String, Option<String>), Option<OwnLast>>,
}

/// The same for equipment that needs a hover, kept for one seller's shop.
#[derive(Default)]
struct KeptGroups {
    /// That shop and the count of the other sellers' writes; None before anything is kept.
    of: Option<(LeftOut, u64)>,
    since: f64,
    pieces: HashMap<(String, Option<String>, i64), Groups>,
    prices: HashMap<(Group, Option<String>, i64), GroupPrices>,
}

/// The thresholds of a deal, in percent.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Limits {
    good: i64,
    bad: i64,
    /// They are the defaults because the player's are in the wrong order.
    wrong: bool,
}

fn setting(settings: &Object, name: &str, default: i64) -> i64 {
    settings.get(name).and_then(Json::whole).unwrap_or(default)
}

/// What a state has of this name, whether or not it was read in the newest picture.
fn text(state: &State, name: &str) -> Option<String> {
    state.value(name)?.text().map(str::to_owned)
}

/// The world that the player is on, or None. It is mostly out of sight during play, so it is taken as it is: the core drops it when it can be wrong.
fn world(state: &State) -> Option<String> {
    text(state, "server")
}

/// The character's name as last read, with I and l as one letter. It is taken while the status bar is hidden too: the name changes only with the character, and
/// the core forgets it then.
fn player(state: &State) -> Option<String> {
    text(state, "character_name_folded")
}

/// The shop's value when its window is in sight.
fn shop_in(state: &State) -> Option<&Json> {
    state.values.get("player_shop").filter(|shop| shop.visible).map(|shop| &shop.value).filter(|value| value.object().is_some())
}

fn seller_in(value: &Json) -> Option<&str> {
    value.get("seller").and_then(Json::text).filter(|seller| !seller.is_empty())
}

fn plural(many: i64) -> &'static str {
    if many == 1 { "" } else { "s" }
}

fn shop_visits(count: i64) -> String {
    format!("{count} shop visit{}", plural(count))
}

pub struct Analyzer {
    clock: Rc<dyn Fn() -> f64>,
    store: Option<Rc<Store>>,
    visits: Visits,
    /// The shops whose seller does not read.
    looks: Looks,
    /// What the game's window "Character Info" says of the open shop's seller.
    window_name: window_name::WindowName,
    /// The game's window "To sell", and which item it is for.
    to_sell: to_sell::Window,
    /// The web page, once the store is open.
    page: Option<Page>,
    /// The world whose prices are shown (`know_world`), None while none is known.
    world: Option<String>,
    /// Visits still to write, oldest first, each with whether it has ended.
    waiting: Vec<(Shared, bool)>,
    /// The looks still to write. They wait apart, since no visit's sales depend on them.
    waiting_looks: Vec<looks::Shared>,
    /// When the database last refused a write, and why, until it takes one.
    refused: Option<(f64, String)>,
    /// Why the records could not be read, as last written to the log.
    logged: Option<String>,
    /// Visits dropped for an error of their own, and not written since.
    lost: Vec<Shared>,
    /// And the looks.
    lost_looks: Vec<looks::Shared>,
    /// When the shop last taken in was read, which is its picture's own time.
    taken: Option<f64>,
    kept: RefCell<Kept>,
    kept_groups: RefCell<KeptGroups>,
    /// The description and the row it was paired with in the last drawing, and when the description and the shop were read in the first picture that paired them
    /// so.
    hover: Option<(shop::Paired, (f64, f64))>,
    /// The wrong thresholds last written to the log.
    said: Option<(i64, i64)>,
    /// Dropped whenever no shop with a known seller is in sight, so no other shop takes it.
    memory: Option<Memory<ShopRow, Option<Place>, Json>>,
    /// The places whose row is surely there and not known, and since when.
    not_known: BTreeMap<usize, f64>,
    /// Which slots of the open shop are in sight, as the Debugger numbers them.
    slots: ShopSlots,
    /// What was read at each place of the open shop's list, and the hovers that wait for their row.
    places: Places,
    /// The list that `check` last saw.
    list: i64,
    /// The visit whose checks took in the picture before; None once the shop was out of sight.
    followed: Option<Shared>,
    /// The open shop's rows as the page shows them, with those that are covered now; of what is drawn on the game only the labels ask it (`with_the_page`).
    shown: RememberedShop,
    /// What the player is told of the item under the mouse.
    under: UnderMouse,
    /// When the shop last taken in by `check` was read.
    checked: Option<f64>,
    /// The title of the shop in the last drawing, where it is not the player's own. The looks with it are left out of the values that its rows are judged against.
    title: Option<String>,
    /// The open shop, for the page, from the last drawing.
    open_shop: Shop,
    /// What the last drawing said of the item under the mouse, for the page: the verdict in words, why there is none, and what was read of it.
    verdict_words: Option<String>,
    not_priced: Option<String>,
    under_lines: Vec<String>,
    /// What a report says of the hover in the newest picture of a shop (docs/recordings.md, "Reports"); no other player's words.
    report: Option<Object>,
    /// What happened to the database at start, shown on the panel.
    notice: String,
    /// Visits whose channel was read later and is not stored yet.
    placed: Vec<Shared>,
    /// Lines for the plugin's log.
    log: Vec<String>,
    /// Whether the own shop shows what an NPC shop pays: always, but in the comparison with version 0.3, which did not know it.
    npc_prices: bool,
}

impl fmt::Debug for Analyzer {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.debug_struct("Analyzer").field("world", &self.world).field("waiting", &self.waiting.len()).finish_non_exhaustive()
    }
}

impl Analyzer {
    pub fn new(clock: Rc<dyn Fn() -> f64>) -> Self {
        let slots = ShopSlots::new();
        Self {
            clock,
            store: None,
            visits: Visits::default(),
            looks: Looks::default(),
            window_name: window_name::WindowName::default(),
            to_sell: to_sell::Window::default(),
            page: None,
            world: None,
            waiting: Vec::new(),
            waiting_looks: Vec::new(),
            refused: None,
            logged: None,
            lost: Vec::new(),
            lost_looks: Vec::new(),
            taken: None,
            kept: RefCell::default(),
            kept_groups: RefCell::default(),
            hover: None,
            said: None,
            memory: None,
            not_known: BTreeMap::new(),
            places: Places::default(),
            list: slots.number,
            slots,
            followed: None,
            shown: RememberedShop::new(),
            under: UnderMouse::default(),
            checked: None,
            title: None,
            open_shop: Shop::none(NoShop::NoneInSight, DAYS),
            verdict_words: None,
            not_priced: None,
            under_lines: Vec::new(),
            report: None,
            notice: String::new(),
            placed: Vec::new(),
            log: Vec::new(),
            npc_prices: true,
        }
    }

    /// As version 0.3 was: nothing is said of what an NPC shop pays, nor of the market value of an item that is on no row.
    #[cfg(feature = "proof")]
    #[must_use]
    pub fn without_npc_prices(self) -> Self {
        Self { npc_prices: false, ..self }
    }

    fn now(&self) -> f64 {
        (self.clock)()
    }

    /// `notice` says what happened to the database, if anything did (`Store::opened`); it is shown on the panel. One that another program holds locked is waited
    /// for, at the start as later: what is seen meanwhile is written once it is free (`take_late`).
    pub fn open(&mut self, store: Rc<Store>, notice: String) -> Answer<()> {
        self.store = Some(Rc::clone(&store));
        self.page = Some(Page::new(Rc::clone(&store), Rc::clone(&self.clock)));
        self.visits.told(store.stocked(), self.now());
        store.until().clone_into(&mut self.under.until);
        asked(store.counts().map(Some), None)?; // reads all visits once, so that no drawing waits for that
        if !notice.is_empty() {
            self.log.push(notice.clone());
        }
        self.notice = notice;
        Ok(())
    }

    pub fn close(&mut self) -> Answer<()> {
        let Some(store) = self.store.clone() else { return Ok(()) };
        store.hurry();
        store.ask_again();
        self.refused = None; // so that what waits is tried once more
        let look = self.looks.end();
        self.wait_for(look);
        let open = self.visits.open.clone().map(|open| (open, true)); // a shop still open is written as ended
        let written = self.write_all(&store, open.into_iter().collect());
        let lost = (self.lost.len() + self.lost_looks.len()) as i64 + self.not_saved();
        if lost > 0 {
            self.log.push(format!("{} could not be kept", shop_visits(lost)));
        }
        if let Err(why) = store.kept() {
            self.log.push(format!("the newest records could not be kept: {why}"));
        }
        store.close();
        written.map_err(|error| error.why)
    }

    /// Once a database that was locked at the start is open: what `open` takes from one that is open then.
    fn take_late(&mut self, store: &Store) {
        if let Some(late) = store.take_late() {
            store.until().clone_into(&mut self.under.until);
            let waiting: Vec<Shared> = self.waiting.iter().map(|(visit, _)| Rc::clone(visit)).collect();
            self.visits.told_late(store.stocked(), &waiting, self.now());
            if !late.is_empty() {
                self.log.push(late.clone());
            }
            self.notice = late;
        }
    }

    /// One being stocked has no record.
    fn not_saved(&self) -> i64 {
        (self.waiting.iter().filter(|(visit, _)| visit.borrow().recorded).count() + self.waiting_looks.len()) as i64
    }

    /// Has a look written with the next visits. One that waits already is written as it is then.
    fn wait_for(&mut self, look: Option<looks::Shared>) {
        let Some(look) = look else { return };
        self.lost_looks.retain(|other| !Rc::ptr_eq(other, &look)); // tried again
        if !self.waiting_looks.iter().any(|other| Rc::ptr_eq(other, &look)) {
            self.waiting_looks.push(look);
        }
    }

    /// Writes the visits, after those still waiting. When the database refuses one (it is locked or full, say), that one and all after it wait, and none is tried
    /// for `WRITE_EVERY` seconds. Until all are written, each try waits for a lock 1 second at most, not 5 (`Store::hurry`), since nothing is drawn meanwhile.
    /// They are written in order, because a visit's sales are worked out from the same shop's visit before it. Any other error is the visit's own: it is dropped,
    /// or it would hold up the rest for good, and is told once the rest are written. The own shop has no record while it is being stocked: then only that is kept
    /// (`Store::stocks`). The looks that wait come after the visits, by the same rules.
    fn write_all(&mut self, store: &Store, visits: Vec<(Shared, bool)>) -> Result<(), NotWritten> {
        for (visit, finished) in visits {
            if !visit.borrow().recorded && !visit.borrow().stocking {
                continue;
            }
            self.waiting.retain(|(other, _)| !Rc::ptr_eq(other, &visit));
            self.lost.retain(|other| !Rc::ptr_eq(other, &visit)); // tried again
            self.waiting.push((visit, finished));
        }
        if self.refused.as_ref().is_some_and(|(when, _)| (self.now() - when).abs() < WRITE_EVERY) {
            return Ok(());
        }
        self.refused = None;
        let (mut taken, mut wrong) = (false, None);
        if !self.waiting.is_empty() || !self.waiting_looks.is_empty() {
            if let Err(why) = store.ready() {
                if why.is_refusal() {
                    self.refused = Some((self.now(), why.to_string()));
                }
                return Err(why.into());
            }
            self.take_late(store); // before the first write, which goes by what the store has
        }
        while !self.waiting.is_empty() {
            let (visit, finished) = self.waiting.remove(0);
            match write(store, &visit, finished) {
                Ok(()) => taken = true,
                Err(why) if why.is_refusal() => {
                    self.waiting.insert(0, (visit, finished));
                    self.refused = Some((self.now(), why.to_string()));
                    store.hurry();
                    return Err(NotWritten { why, dropped: wrong.is_some() });
                }
                Err(why) => {
                    self.lost.push(visit);
                    wrong = wrong.or(Some(why));
                }
            }
        }
        while !self.waiting_looks.is_empty() {
            let look = self.waiting_looks.remove(0);
            let written = store.write_look(&mut look.borrow_mut());
            match written {
                Ok(()) => taken = true,
                Err(why) if why.is_refusal() => {
                    self.waiting_looks.insert(0, look);
                    self.refused = Some((self.now(), why.to_string()));
                    store.hurry();
                    return Err(NotWritten { why, dropped: wrong.is_some() });
                }
                Err(why) => {
                    self.lost_looks.push(look);
                    wrong = wrong.or(Some(why));
                }
            }
        }
        if let Err(why) = store.kept() {
            // In a browser: the database has them all, and only its file is tried again
            self.refused = Some((self.now(), why.to_string()));
            return Err(NotWritten { why, dropped: wrong.is_some() });
        }
        if taken {
            store.unhurry();
        }
        wrong.map_or(Ok(()), |why| Err(why.into()))
    }

    /// Takes in the shop of a new picture, once: the host sends its state more often than pictures are taken, and the plugin draws again after a click or typing,
    /// and a picture seen twice would confirm its own misreading (`Visits`). A picture is known by the shop's own `read_at`. The state's `picture_time` can still
    /// be the last picture's beside the new one's values. A picture that a browser's share sends again is read again, with a new `read_at`, but is no second look
    /// (`State::looked_at`): it only shows that the shop is still open. What waits to be written is tried again all the same.
    fn step(&mut self, store: &Store, state: &State) -> Result<(), NotWritten> {
        self.take_late(store);
        let value = shop_in(state);
        let look = value.map(Look::of);
        let map = state.values.get("map").filter(|map| map.visible).and_then(|map| map.value.get("name")).and_then(Json::text).map(str::to_owned);
        let context = Context { server: world(state), channel: state.value("channel").and_then(Json::whole), map, character: player(state) };
        // Before the visits' first write, which can end this early. A picture that is sent again adds nothing to a look, and shows that the shop is still there
        let picture = state.values.get("player_shop").filter(|_| value.is_some()).map(|shop| shop.read_at).or(state.picture_time);
        let unnamed = self.looks.see(look.as_ref(), &context, self.now(), picture);
        self.wait_for(unnamed);
        let read_at = state.values.get("player_shop").map(|shop| shop.read_at).filter(|_| value.is_some_and(|value| seller_in(value).is_some()));
        // Without a seller, only time passes, which ends a visit with no new picture too
        if let (Some(read_at), Some(looked)) = (read_at, state.looked_at("player_shop")) {
            if let Some(taken) = self.taken.filter(|taken| looked <= *taken && *taken <= read_at) {
                if read_at > taken {
                    self.visits.still(self.now(), Some(read_at));
                }
                return self.write_all(store, Vec::new());
            }
            self.taken = Some(read_at);
        }
        let broken = RefCell::new(None);
        let known = |seller: &str| -> BTreeSet<String> {
            asked(store.worlds_of(seller), BTreeSet::new()).unwrap_or_else(|why| {
                broken.replace(Some(why));
                BTreeSet::new()
            })
        };
        let found = self.visits.see(look.as_ref(), &context, self.now(), read_at.or(state.picture_time), &known);
        if let Some(why) = broken.take() {
            return Err(why.into());
        }
        self.write_all(store, found)?;
        if !self.placed.is_empty() && self.refused.is_none() {
            // Tried again with the next picture when the database refuses it
            let placed: Vec<_> = self.placed.iter().map(|visit| (visit.borrow().number, visit.borrow().channel)).collect();
            if let Err(why) = store.place(&placed) {
                if why.is_refusal() {
                    self.refused = Some((self.now(), why.to_string()));
                }
                return Err(why.into());
            }
            self.placed.clear();
        }
        Ok(())
    }

    /// The event `whereabouts_changed`: visits from before a channel was read are on it too, if it cannot have changed since (`since`).
    fn moved(&mut self, data: &Object) {
        let channel = data.get("channel").and_then(Json::whole);
        if let (Some(channel), Some(since)) = (channel, data.get("since").and_then(Json::number)) {
            self.placed.extend(self.visits.place(data.get("server").and_then(Json::text), channel, since));
        }
    }

    /// Whose prices are shown from now on: those of the world that the player is on, or, while that is not known, of the likely one (`likely_world`). While the
    /// database cannot be read, they stay what they were. All prices that are kept have the world beside them.
    fn know_world(&mut self, store: &Store, state: &State) -> Answer<()> {
        let before = self.world.clone();
        let assumed = self.page.as_ref().is_some_and(|page| page.assumed);
        let (now, assumed) = match world(state).filter(|world| !world.is_empty()) {
            Some(world) => (Some(world), false),
            None => asked(self.likely_world(store, state), (before.clone(), assumed))?,
        };
        if before.is_some() && now.is_some() && before != now {
            self.open_shop = Shop::none(NoShop::NoneInSight, self.open_shop.days); // it has the prices of the other world
        }
        if let Some(page) = &mut self.page {
            (page.world, page.assumed) = (now.clone(), assumed);
        }
        self.world = now;
        Ok(())
    }

    /// The world to take while nobody knows on which the player is, and whether it is only assumed. The open shop comes first: its visit's own world, or the only
    /// one in which its seller was ever seen, since by the other one's prices a row that is too dear can look like a bargain. Else it is the world of the last
    /// visit that has one, and that is assumed. A shop stays the open one for as long as its visit lasts, so nothing changes in the pictures that do not show it.
    fn likely_world(&self, store: &Store, state: &State) -> Answer<(Option<String>, bool)> {
        let visit = self.visits.open.as_ref().map(|visit| visit.borrow());
        let seller = match shop_in(state) {
            Some(value) => self.seller(value),
            None => visit.as_ref().map(|visit| visit.seller.clone()).filter(|seller| !self.window_name.is_in_doubt(seller)),
        };
        if let Some(seller) = seller {
            let own_world = visit.as_ref().filter(|visit| visit.seller == seller).and_then(|visit| visit.server.clone());
            let worlds = store.worlds_of(&seller)?;
            if let Some(its) = counts_for(own_world.as_deref(), &worlds) {
                return Ok((Some(its.to_owned()), false));
            }
        }
        let newest = store.newest_world()?;
        let assumed = newest.is_some();
        Ok((newest, assumed))
    }

    /// Begins the kept prices again after a write to the store that can change them, or once `KEPT` seconds have passed, so that no price is used long after its listings left the
    /// look-back. The seconds are counted either way, so a clock set back begins them again too rather than keeping them until it has caught up.
    fn keep(&self, store: &Store) {
        let (now, of) = (self.now(), Some((self.title.clone(), store.changes_but_looks(self.title.as_deref()))));
        let mut kept = self.kept.borrow_mut();
        if kept.of != of || (now - kept.since).abs() >= KEPT {
            *kept = Kept { of, since: now, ..Kept::default() };
        }
    }

    /// What makes no value for the rows of the open shop, which is this seller's.
    fn left_out(&self, seller: Option<&str>) -> LeftOut {
        LeftOut::of(seller, self.title.as_deref())
    }

    fn key(&self, name: &str, seller: Option<&str>, days: i64) -> Key {
        (name.to_owned(), self.left_out(seller), self.world.clone(), days)
    }

    /// An item's two market values for the rows of this seller's shop, looking back `days`, kept until the next write and for a minute at most.
    fn values(&self, store: &Store, name: &str, seller: Option<&str>, days: i64) -> Answer<Values> {
        self.keep(store);
        let key = self.key(name, seller, days);
        if let Some(found) = self.kept.borrow().values.get(&key) {
            return Ok(found.clone());
        }
        let found = prices::values(store, name, self.now(), &key.1, days, self.world.as_deref())?;
        self.kept.borrow_mut().values.insert(key, found.clone());
        Ok(found)
    }

    /// The clean price of a piece of equipment (`prices::low`), kept as `values` are.
    fn low(&self, store: &Store, name: &str, seller: Option<&str>, days: i64) -> Answer<Option<MarketValue>> {
        self.keep(store);
        let key = self.key(name, seller, days);
        if let Some(found) = self.kept.borrow().low.get(&key) {
            return Ok(found.clone());
        }
        let found = prices::low(store, name, self.now(), &key.1, days, self.world.as_deref())?;
        self.kept.borrow_mut().low.insert(key, found.clone());
        Ok(found)
    }

    /// The last price the player listed an item for (`prices::own_last`), kept as `values` are, also when there is none.
    fn own_last(&self, store: &Store, name: &str) -> Answer<Option<OwnLast>> {
        self.keep(store);
        let key = (name.to_owned(), self.world.clone());
        if let Some(found) = self.kept.borrow().own_last.get(&key) {
            return Ok(found.clone());
        }
        let found = prices::own_last(store, name, self.world.as_deref())?;
        self.kept.borrow_mut().own_last.insert(key, found.clone());
        Ok(found)
    }

    /// The prices of a price group for the rows of this seller's shop. An item's pieces are read once for all its groups, which takes long with many records. So
    /// they are kept for a minute at most, but over the writes of this seller's own shop, every 10 seconds while it is open: its pieces are left out here.
    fn group(&self, store: &Store, group: &Group, seller: Option<&str>, days: i64) -> Answer<GroupPrices> {
        let now = self.now();
        let leave_out = self.left_out(seller);
        let others = Some((leave_out.clone(), store.changes_of_others(seller)));
        let kept = &mut *self.kept_groups.borrow_mut();
        if kept.of != others || (now - kept.since).abs() >= KEPT {
            *kept = KeptGroups { of: others, since: now, ..KeptGroups::default() };
        }
        let days = prices::look_back(&group.name, days);
        let key = (group.clone(), self.world.clone(), days);
        if let Some(found) = kept.prices.get(&key) {
            return Ok(found.clone());
        }
        let of_item = (group.name.clone(), self.world.clone(), days);
        let pieces = match kept.pieces.entry(of_item) {
            std::collections::hash_map::Entry::Occupied(found) => found.into_mut(),
            std::collections::hash_map::Entry::Vacant(place) => {
                let found = prices::pieces(store, &group.name, now - days as f64 * prices::DAY, None, self.world.as_deref())?;
                place.insert(prices::by_group(&group.name, found))
            }
        };
        let found = prices::of_group(pieces.get(&Some(group.clone())), &leave_out)?;
        kept.prices.insert(key, found.clone());
        Ok(found)
    }

    /// The thresholds to use: the defaults where the player's are in the wrong order.
    fn thresholds(&mut self, settings: &Object) -> Limits {
        let (good, bad) = (setting(settings, "good_deal_percent", GOOD), setting(settings, "bad_deal_percent", BAD));
        if good < bad {
            self.said = None;
            return Limits { good, bad, wrong: false };
        }
        if self.said != Some((good, bad)) {
            // Once per change, not at every drawing
            self.said = Some((good, bad));
            self.log.push(format!("good_deal_percent ({good}) must be below bad_deal_percent ({bad}); using -10 and 10"));
        }
        Limits { good: GOOD, bad: BAD, wrong: true }
    }

    /// What the player should know is wrong, for the panel and the page. `wrong`: the thresholds are in the wrong order.
    fn problems(&self, wrong: bool) -> Vec<String> {
        let mut found = Vec::new();
        if !self.notice.is_empty() {
            found.push(self.notice.clone());
        }
        if let Some(why) = self.store.as_ref().and_then(|store| store.unread()) {
            found.push(format!("The records cannot be read at the moment ({why}); trying again every {WRITE_EVERY} seconds"));
        }
        if let Some(why) = self.store.as_ref().and_then(|store| store.unkept()) {
            found.push(format!("The newest records are not kept yet ({why}); trying again every {WRITE_EVERY} seconds"));
        } else if let Some((_, why)) = &self.refused {
            found.push(format!("{} not saved yet ({why}); trying again every {WRITE_EVERY} seconds", shop_visits(self.not_saved())));
        }
        if wrong {
            found.push("good_deal_percent must be below bad_deal_percent; using -10 and 10".to_owned());
        }
        found
    }

    /// The panel's rows and the labels beside a shop's rows, those that a display can hide in their groups. A setting that is missing takes its default. What is
    /// wrong is said last and stands first: the database can refuse any read of the drawing.
    fn rows(&mut self, state: &State, settings: &Object) -> Result<Vec<Drawn<Action>>, Failure> {
        // Before all else, so that everything here goes by the name as if it had read in the shop
        let of_visit = self.visits.open.as_ref().map(|visit| visit.borrow().seller.clone());
        let named = self.window_name.take(state, of_visit.as_deref(), player(state).as_deref());
        // Without a title it can be the next shop already. The name is left out of such a picture, and not forgotten
        let named = named.filter(|named| shop_in(named).is_some_and(|value| self.has_its_title_or_a_row_of_the_visit(value)));
        let state = named.as_ref().unwrap_or(state);
        self.to_sell.take(state);
        let Some(store) = self.store.clone() else { return Ok(Vec::new()) };
        let limits = self.thresholds(settings);
        let days = setting(settings, "lookback_days", DAYS);
        match self.step(&store, state) {
            // The database takes no write now. What waits is written later, and the panel says so
            Err(NotWritten { why, dropped: false }) if why.is_refusal() => self.log.push(format!("a shop visit could not be saved yet: {why}")),
            other => other.map_err(|error| failed(error.why))?,
        }
        let counted = asked(store.counts().map(Some), None).map_err(failed)?;
        self.know_world(&store, state).map_err(failed)?;
        let mut shown = self.shop(&store, state, days, limits)?;
        shown.extend(self.beside_the_window(&store, state, days).map_err(failed)?);
        let unread = store.unread();
        if unread != self.logged {
            self.log.push(match &unread {
                None => "the records can be read again".to_owned(),
                Some(why) => format!("the records cannot be read at the moment: {why}"),
            });
            self.logged = unread;
        }
        // The card's title says whose line it is. At its usual width a line has room for `under_mouse::LETTERS` letters
        let first = match counted {
            None => "Market Analyzer".to_owned(),
            Some((visits, listings)) => {
                let listings = format!("{listings} listing{}", plural(listings));
                if store.until().is_empty() { format!("{}, {listings} kept", shop_visits(visits)) } else { format!("Until it stops: {visits} visit{}, {listings}", plural(visits)) }
            }
        };
        let mut found = vec![Row::text(first).into()];
        found.extend(self.problems(limits.wrong).into_iter().map(|problem| Row::text(problem).colour(RED).into()));
        found.extend(shown);
        Ok(found)
    }

    /// Hands the plugin's log what was said since.
    fn tell(&mut self, kit: &mut Kit) {
        let of_page = self.page.as_mut().map(|page| std::mem::take(&mut page.log)).unwrap_or_default();
        self.log.drain(..).chain(of_page).for_each(|line| kit.log(&line));
    }
}

/// The first part after the own shop's opening has no sales against the shop before, since it was put up anew, but only those seen in it, and is stored as
/// finished from the start: the next visit is compared with it, whatever becomes of this one.
pub(crate) fn write(store: &Store, visit: &Shared, finished: bool) -> Answer<()> {
    let visit = &mut *visit.borrow_mut();
    if visit.stocking {
        return store.stocks(visit);
    }
    let before = store.previous(visit)?;
    let (_, was) = compare(before.as_ref().filter(|_| visit.compared).map(|before| &before.rows), &visit.rows, &visit.unsure);
    let sales = if visit.opened { visit.seen_sold() } else { sold_since(before.as_ref(), visit) };
    let finished = finished || visit.opened;
    store.write(visit, finished, sales, &was)
}

/// The state with a shop's value as LeafPeek gives it now, where it comes from an older one that did not say all of it: the helpers read only whole values. The
/// visits get it as it came, since they tell a missing button from one that does not read. None where nothing is missing.
fn completed(state: &State) -> Option<State> {
    let value = shop_in(state).filter(|value| PlayerShop::from_json(value).is_none())?;
    let with = |mut object: Object, fields: &[(&str, Json)]| {
        for (name, missing) in fields {
            if !object.has(name) {
                object.set(*name, missing.clone());
            }
        }
        object
    };
    let row = |row: &Json| match row.object() {
        Some(row) => with(row.clone(), &[("id", Json::Null), ("category", Json::Null), ("sold", false.into()), ("place", Json::Null)]).into(),
        None => Json::Null,
    };
    let mut whole = value.object()?.clone();
    whole.set("rows", value.get("rows").and_then(Json::list).unwrap_or_default().iter().map(row).collect::<Json>());
    let names = ["title", "seller", "first_row_visible", "last_row_visible", "scroll_position", "own_open"];
    let mut missing: Vec<(&str, Json)> = names.map(|name| (name, Json::Null)).into();
    missing.extend(["covered", "price_end_covered", "text_in_view"].map(|name| (name, Json::List(Vec::new()))));
    missing.extend([("buy_item", false.into()), ("seller_unread", Json::Null), ("seller_letters", Json::List(Vec::new())), ("seller_info", false.into())]);
    let mut state = state.clone();
    let (_, shop) = state.values.0.iter_mut().find(|(name, _)| name == "player_shop")?;
    shop.value = with(whole, &missing).into();
    Some(state)
}

impl Plugin for Analyzer {
    type Action = Action;

    fn start(&mut self, kit: &mut Kit) -> Result<(), Failure> {
        let outside = Outside::new(Rc::clone(&self.clock), kit.files.clone());
        let (store, notice) = Store::opened(&kit.data_folder.join("scans.sqlite3"), WAIT, outside).map_err(|error| match error {
            crate::store::OpenError::Refused(trouble) => failure(&trouble),
            crate::store::OpenError::Damaged(why) => Failure::new("DatabaseError", why),
        })?;
        let opened = self.open(Rc::new(store), notice).map_err(failed);
        self.tell(kit);
        opened
    }

    fn event(&mut self, event: &protocol::Event, _: &mut Kit) -> Result<(), Failure> {
        if event.kind == "whereabouts_changed" {
            self.moved(&event.data);
        }
        Ok(())
    }

    fn act(&mut self, action: Action, given: Given, _: &mut Kit) -> Result<(), Failure> {
        if let Some(page) = &mut self.page {
            page.act(action, given);
        }
        Ok(())
    }

    fn end(&mut self, kit: &mut Kit) -> Result<(), Failure> {
        let closed = self.close().map_err(failed);
        self.tell(kit);
        closed
    }

    fn draw(&mut self, state: &State, kit: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
        let found = self.rows(state, &kit.settings);
        self.tell(kit);
        found
    }

    /// The parts of the web page (`Page`). `draw` has been asked just before and has taken in the picture.
    fn web_panel(&mut self, _: &State, kit: &mut Kit) -> Result<Option<Vec<Part<Action>>>, Failure> {
        let limits = self.thresholds(&kit.settings);
        let problems = self.problems(limits.wrong).into_iter().chain(self.not_priced.clone()).collect();
        let told = Told { problems, shop: Some(self.open_shop.clone()), verdict: self.verdict_words.clone(), under: self.under_lines.clone() };
        let parts = self.page.as_mut().map_or(Ok(Vec::new()), |page| page.parts(&told, limits.good, limits.bad));
        self.tell(kit);
        parts.map(Some).map_err(failed)
    }

    /// The plugin's card on the web pages' Overview (`Page::card`), of the shop that the last drawing found, with the problems that the panel says.
    fn overview(&mut self, _: &State, kit: &mut Kit) -> Result<Option<Vec<Part<Action>>>, Failure> {
        let limits = self.thresholds(&kit.settings);
        let problems = self.problems(limits.wrong);
        let parts = self.page.as_mut().map_or(Ok(Vec::new()), |page| page.card(Some(&self.open_shop), &problems, limits.good, limits.bad));
        self.tell(kit);
        parts.map(Some).map_err(failed)
    }

    fn has_overview(&self) -> bool {
        true
    }

    /// Of the drawing before: a report says how old it is.
    fn data(&mut self, _: &mut Kit) -> Result<Json, Failure> {
        Ok(self.report.clone().map_or(Json::Null, |report| Object::new().with("report", report).into()))
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::cell::{Cell, RefCell};
    use std::path::Path;
    use std::rc::Rc;
    use std::sync::Arc;

    use files::{Files, Memory};

    use super::{Analyzer, DAYS, WRITE_EVERY};
    use crate::groups::Group;
    use crate::looks::OneLook;
    use crate::rows::Row;
    use crate::store::{Outside, Store};
    use crate::visit::Visit;

    /// In a browser, where we write the database's file ourselves. Nothing of the visit waits, since the database has it.
    #[test]
    fn a_file_that_could_not_be_written_is_told_and_tried_again_and_the_visit_is_not() {
        let (now, files, folder) = (Rc::new(Cell::new(1_000_000.0)), Arc::new(Memory::new(|| 1.0)), Path::new("/data"));
        files.make_folders(folder).unwrap();
        let clock = {
            let now = Rc::clone(&now);
            Rc::new(move || now.get())
        };
        let store = Store::open_as(&folder.join("scans.sqlite3"), 0, Outside::new(clock.clone(), files.clone()), false);
        let store = Rc::new(store.map_err(|error| format!("{error:?}")).unwrap());
        let mut analyzer = Analyzer::new(clock);
        analyzer.open(Rc::clone(&store), String::new()).unwrap();
        files.remove_all(folder).unwrap();
        let mut visit = Visit::new("Seller", now.get());
        visit.rows.add(Row { name: "Opal".into(), id: None, category: "Etc".into(), price: 700, per_bundle: 1, count: 1, sold: false }, 1);
        let visit = Rc::new(RefCell::new(visit));
        assert!(analyzer.write_all(&store, vec![(Rc::clone(&visit), false)]).is_err_and(|error| error.why.is_refusal() && !error.dropped));
        assert_eq!((analyzer.not_saved(), store.counts().unwrap(), visit.borrow().number), (0, (1, 1), Some(1)));
        assert!(analyzer.problems(false).iter().all(|said| said.starts_with("The newest records are not kept yet (")) && analyzer.problems(false).len() == 1);
        files.make_folders(folder).unwrap();
        assert!(analyzer.write_all(&store, Vec::new()).is_ok() && !files.is_file(&folder.join("scans.sqlite3"))); // not yet
        now.set(now.get() + WRITE_EVERY);
        assert!(analyzer.write_all(&store, Vec::new()).is_ok() && files.is_file(&folder.join("scans.sqlite3")));
        assert_eq!((analyzer.problems(false), store.counts().unwrap(), store.changes()), (Vec::new(), (1, 1), 1));
    }

    /// The open shop's own look is written every 10 seconds, and its prices are left out of what stands beside its rows.
    #[test]
    fn the_writes_of_a_look_drop_only_the_prices_that_it_can_change() {
        const NOW: f64 = 1_000_000.0;
        let clock: Rc<dyn Fn() -> f64> = Rc::new(|| NOW);
        let store = Store::in_memory(Outside::new(Rc::clone(&clock), Arc::new(Memory::new(|| 1.0)))).map_err(|error| format!("{error:?}")).unwrap();
        let mut analyzer = Analyzer::new(clock);
        let opal = Row { name: "Opal".into(), id: None, category: "Etc".into(), price: 700, per_bundle: 1, count: 1, sold: false };
        let look = |title: &str| {
            let mut look = OneLook::new(title, NOW);
            look.rows.add(opal.clone(), 1);
            store.write_look(&mut look).unwrap();
        };
        let visit = || {
            let mut visit = Visit::new("Seller", NOW);
            visit.rows.add(opal.clone(), 1);
            store.write(&mut visit, true, Vec::new(), &Default::default()).unwrap();
        };
        let group = Group { name: "Blue Avenger".into(), kind: 104, totals: Vec::new(), left: 0 };
        // Whether the prices and the pieces of equipment are still kept after a write
        let kept = |analyzer: &Analyzer, write: &dyn Fn()| {
            analyzer.values(&store, "Opal", None, DAYS).unwrap();
            analyzer.group(&store, &group, None, DAYS).unwrap();
            write();
            analyzer.keep(&store);
            let prices = !analyzer.kept.borrow().values.is_empty();
            analyzer.kept_groups.borrow_mut().prices.clear(); // so that the next question needs the pieces
            let before = analyzer.kept_groups.borrow().of.clone();
            analyzer.group(&store, &group, None, DAYS).unwrap();
            (prices, before == analyzer.kept_groups.borrow().of)
        };
        analyzer.title = Some("Wares".into());
        assert_eq!(kept(&analyzer, &|| look("Wares")), (true, true));
        assert_eq!(kept(&analyzer, &|| look("Another")), (false, true));
        assert_eq!(kept(&analyzer, &visit), (false, false));
        // As many other writes under another title are no sign that nothing changed
        analyzer.values(&store, "Opal", None, DAYS).unwrap();
        analyzer.title = Some("Another".into());
        analyzer.keep(&store);
        assert!(analyzer.kept.borrow().values.is_empty());
        analyzer.title = None;
        assert_eq!(kept(&analyzer, &|| look("Wares")), (false, true));
    }
}
