//! The Market Analyzer's web page, made of UI parts: a search, how much is recorded, the item under the mouse, the shop open now, every recorded item, and the
//! newest listings. Follows `page.py`.
//!
//! A row that names an item opens that item in full under itself: its figures, its history as a chart, and who lists it now. The web page can only unfold a row
//! that has something under it when it is clicked, so every such row holds one line (`room::OPENING`) until the click has reached the plugin and the next drawing
//! has the item in that place.
//!
//! Equipment that takes scrolls has a price for each of its price groups (`groups`), from the pieces whose stats a hover read. The list, and an item just opened,
//! have its clean, average piece; in the item's details the player sets another one (`Page::chosen`), and everything there follows.
//!
//! The parts always stand in the same order and none is left out, since a web page keeps what the player typed, opened or sorted only while a part's place stays
//! the same. So "Shop open now" has its table also while no shop is open, and "Under the mouse" its place while there is nothing to say.
//!
//! The host refuses a whole drawing for one wrong field, so nothing from the game or the store is passed on unchecked: texts are cut, numbers and times that cannot
//! be shown are "–", and each section, and each item in full, is built apart: one that fails leaves a line in its place.
//!
//! `Page::card` is the plugin's card on the web pages' Overview: the rows of the open shop alone, to be read at a glance beside the game.

mod cells;
mod items;
mod room;
mod shop;

use std::collections::{BTreeSet, HashMap};
use std::fmt;
use std::rc::Rc;

use plugin::{Given, Input, Notice, Pairs};
use types::Json;
use types::ui::check::{Count, check_panel};

use crate::db::{Answer, Trouble};
use crate::groups::Group;
use crate::prices::{self, Checked};
use crate::store::{Store, asked};
use cells::{Deals, NONE, PROBLEM, VERDICT, WORLD, age, commas, s, words};
use room::{Draft, LINES, Most};

pub use shop::{Advice, NoShop, Shop, ShopRow, Why};

type Cell = plugin::Cell<Action>;
type Value = plugin::Value<Action>;
type Part = plugin::Part<Action>;
type Row = plugin::Row<Action>;
type Section = plugin::Section<Action>;
type Table = plugin::Table<Action>;
type TableRow = plugin::TableRow<Action>;

/// Seconds what was worked out is kept, even with no write to the store.
const KEPT: f64 = 60.0;
/// Seconds after which a section that could not be drawn is tried again.
const RETRY: f64 = 5.0;
/// The host refuses a drawing of more than 20,000 letters and 1,500 entries, of which the overlay and the panel need some, and the card on the Overview up to 800
/// and 40.
const MOST_LETTERS: usize = 17_200;
const MOST_ENTRIES: usize = 1_410;
/// Rows that hold their item in full: the ones clicked last.
const OPENED: usize = 2;
/// Letters kept of what was searched, so that the longest item's name stays whole in the field.
const TYPED: usize = 100;
const ALL: &str = "kind all";
const RECORDED: &str = "Recorded so far";
const UNDER: &str = "Under the mouse";
const OPEN_NOW: &str = "Shop open now";
const ITEMS: &str = "Items recorded";
const NEWEST: &str = "Newest listings";
const CARD: &str = "The card on the Overview";
/// There the box with the details lies beside the row, which then reads at once.
const NOTHING_UNDER: &str = "Hold the mouse on the right end of a row to read its item.";
/// The section always has as many, so that no row below it moves away from the mouse.
const UNDER_LINES: usize = 4;
/// An empty line would have no height.
const BLANK: &str = "\u{a0}";
const IN_FULL: &str = "An item in full";

/// What the player does on the page.
#[derive(Debug, Clone, PartialEq)]
pub enum Action {
    Search,
    /// Ends the search.
    Everything,
    /// Chooses a category.
    Choose,
    ItemsPage,
    NewestPage,
    /// A row was clicked, by its id.
    Unfold(String),
    /// Another piece of an item was chosen in its details; None: the one that is shown when nothing is set.
    SetTo {
        place: Place,
        group: Option<Group>,
        key: String,
    },
}

/// Whose shop a set piece is in: the seller's, or the list while its seller does not read, by its number.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Whose {
    Seller(String),
    List(i64),
}

/// What the piece that is set in an item's details is kept by.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Place {
    Item(String),
    /// A row of the open shop: the item, and the slot or the place in sight (`Page::settle`).
    Row {
        whose: Whose,
        name: String,
        place: String,
    },
}

/// What a section was built from: it is built again when this is another.
#[derive(Debug, Clone, PartialEq)]
enum Source {
    Recorded { changes: u64, world: Option<String>, assumed: bool, problems: Vec<String> },
    Under(Vec<String>),
    Shop { now: Now, shop: Option<Shop>, verdict: Option<String> },
    Items(Now),
    Newest(Now),
    Card { changes: u64, shop: Option<Shop>, problem: String, deals: Deals },
}

#[derive(Debug, Clone, PartialEq)]
struct Now {
    changes: u64,
    /// How much the player did.
    done: u64,
    world: Option<String>,
    assumed: bool,
    deals: Deals,
}

/// A section as last built.
#[derive(Debug)]
struct Built {
    from: Source,
    when: f64,
    /// For how many seconds it is kept.
    kept: f64,
    draft: Draft,
    /// For each of `LINES` asked for: the part and how much it holds.
    cut: Vec<(Most, Part, Count)>,
}

/// The records of an item of equipment, with the store's writes and the time that they are of.
#[derive(Debug, Clone)]
struct Read {
    changes: u64,
    when: f64,
    records: Rc<Checked>,
}

/// What `Page::parts` is given besides the player's thresholds.
#[derive(Debug, Clone, Default)]
pub struct Told {
    /// The ones the panel says.
    pub problems: Vec<String>,
    /// The shop open now.
    pub shop: Option<Shop>,
    /// What the panel says of the item under the mouse.
    pub verdict: Option<String>,
    /// The lines about its reading.
    pub under: Vec<String>,
}

/// What the player chose on the page, and its parts.
pub struct Page {
    store: Rc<Store>,
    clock: Rc<dyn Fn() -> f64>,
    /// What was searched.
    asked: String,
    /// The id of the category chosen.
    kind: String,
    /// Where the page of items and the page of newest listings begin.
    first: i64,
    newest: i64,
    /// The ids of the rows that hold their item in full, the one clicked last first.
    opened: Vec<String>,
    /// Of these the one opened last, or "" for the item that was searched.
    last: String,
    /// The ids of every row that was clicked: one let go of can still be open in the browser.
    clicked: BTreeSet<String>,
    /// The piece of equipment the player set.
    chosen: HashMap<Place, Group>,
    /// The last list whose seller read, by its number, and the seller.
    seller_of: Option<(i64, String)>,
    /// The world whose prices are shown.
    pub world: Option<String>,
    /// Whether it is only the last one known, since nothing says on which the player is.
    pub assumed: bool,
    read: HashMap<(String, Option<String>), Read>,
    done: u64,
    built: HashMap<&'static str, Built>,
    /// Whether something in the section being built could not be read from the database.
    unread: bool,
    /// The last error of each section and item written to the log, until it can be drawn again.
    told: HashMap<(&'static str, String), String>,
    /// Lines for the plugin's log.
    pub log: Vec<String>,
}

impl fmt::Debug for Page {
    fn fmt(&self, to: &mut fmt::Formatter<'_>) -> fmt::Result {
        to.debug_struct("Page").field("asked", &self.asked).field("kind", &self.kind).field("opened", &self.opened).finish_non_exhaustive()
    }
}

impl Page {
    pub fn new(store: Rc<Store>, clock: Rc<dyn Fn() -> f64>) -> Self {
        Self {
            store,
            clock,
            asked: String::new(),
            kind: ALL.to_owned(),
            first: 0,
            newest: 0,
            opened: Vec::new(),
            last: String::new(),
            clicked: BTreeSet::new(),
            chosen: HashMap::new(),
            seller_of: None,
            world: None,
            assumed: false,
            read: HashMap::new(),
            done: 0,
            built: HashMap::new(),
            unread: false,
            told: HashMap::new(),
            log: Vec::new(),
        }
    }

    fn now(&self) -> f64 {
        (self.clock)()
    }

    /// Does what the player did.
    pub fn act(&mut self, action: Action, given: Given) {
        match (action, given) {
            (Action::Search, Given::Text(text)) => self.search(&text),
            (Action::Everything, _) => self.search(""),
            (Action::Choose, Given::Choice(kind)) => (self.kind, self.first) = (kind, 0),
            (Action::ItemsPage, Given::Offset(first)) => self.first = first,
            (Action::NewestPage, Given::Offset(first)) => self.newest = first,
            (Action::Unfold(key), _) => self.unfold(key),
            (Action::SetTo { place, group, key }, _) => self.set_to(place, group, key),
            _ => return,
        }
        self.done += 1;
    }

    fn search(&mut self, text: &str) {
        self.asked = python::start(text.trim_matches(python::is_space), TYPED).to_owned();
        (self.kind, self.first) = (ALL.to_owned(), 0);
        self.chosen.clear();
        self.last = if self.asked.is_empty() { self.opened.first().cloned().unwrap_or_default() } else { String::new() };
    }

    /// A row was clicked, to open it or to fold it: which of the two only the browser knows, so its item is made ready either way.
    fn unfold(&mut self, key: String) {
        self.put_first(&key);
        self.opened.truncate(OPENED);
        self.last.clone_from(&key);
        self.clicked.insert(key);
    }

    fn put_first(&mut self, key: &str) {
        self.opened.retain(|one| one != key);
        self.opened.insert(0, key.to_owned());
    }

    /// Another piece of an item was chosen in its details, opened under the row `key` ("" for the item searched). That item counts as the one opened last.
    fn set_to(&mut self, place: Place, group: Option<Group>, key: String) {
        match group {
            None => self.chosen.remove(&place),
            Some(group) => self.chosen.insert(place, group),
        };
        if self.opened.contains(&key) {
            self.put_first(&key);
        }
        self.last = key;
    }

    /// An item's records by price group, read once until a seller who ever had it is written (`Store::written_of`). So a click reads none of them again, and a
    /// shop's write only those of its own items. They are kept for `KEPT` seconds at most, since with time alone visits leave the days that count; a section drawn
    /// from them stands for as long again, so what the page shows is never older than twice that.
    pub fn checked(&mut self, name: &str) -> Answer<Rc<Checked>> {
        let (now, changes) = (self.now(), self.store.changes());
        self.read.retain(|_, kept| (now - kept.when).abs() < KEPT);
        let key = (name.to_owned(), self.world.clone());
        let kept = match self.read.get(&key) {
            Some(kept) if !self.store.written_of(name, kept.changes)? => Read { changes, ..kept.clone() },
            _ => Read { changes, when: now, records: Rc::new(prices::checked(&self.store, name, now, self.world.as_deref())?) },
        };
        let records = kept.records.clone();
        self.read.insert(key, kept);
        Ok(records)
    }

    /// Whether two worlds are on record. Until then the page says nothing of worlds, since there is only one market to speak of.
    fn several(&self) -> Answer<bool> {
        Ok(self.store.worlds()?.len() > 1)
    }

    /// " in Windia", for a text about its prices, or "" while the page says nothing of worlds. Follows `_in`.
    fn within(&self) -> Answer<String> {
        let Some(world) = &self.world else { return Ok(String::new()) };
        Ok(if self.several()? { format!(" in {}", words(world, WORLD)) } else { String::new() })
    }

    /// The same for a text that stands above prices, which says too that the world is assumed.
    fn within_above(&self) -> Answer<String> {
        let within = self.within()?;
        Ok(if within.is_empty() || !self.assumed { within } else { within + " (assumed)" })
    }

    /// How the title above an item's figures begins: "In Windia, the last 7 days". The world comes first, since a narrow window cuts such a title at its end.
    /// Follows `_over`.
    fn above(&self, days: &str) -> Answer<String> {
        let within = self.within_above()?;
        let said = if within.is_empty() { days.to_owned() } else { format!("{}, {days}", within.trim_start()) };
        let mut letters = said.chars();
        Ok(letters.next().map(|first| first.to_uppercase().chain(letters).collect()).unwrap_or_default())
    }

    /// The page. Each section is built again only after a write to the store, something the player did, a change of what it is given, or `KEPT` seconds, with as
    /// many lines as the page has room for (`LINES`). `good` and `bad` are the thresholds of a deal in percent.
    pub fn parts(&mut self, told: &Told, good: i64, bad: i64) -> Answer<Vec<Part>> {
        let deals = Deals { good, bad };
        let changes = self.store.changes();
        let now = Now { changes, done: self.done, world: self.world.clone(), assumed: self.assumed, deals };
        let search = Input::new("search", "Search", Action::Search).placeholder("Search an item, for example Meat").value(self.asked.as_str());
        let mut under = match told.shop.as_ref().map_or(Some(NoShop::NoneInSight), |shop| shop.why) {
            Some(NoShop::NoneInSight) => vec!["No player shop in sight.".to_owned()],
            Some(NoShop::SellerNotRead | NoShop::PricesKept) => vec!["The seller's name is not read, so nothing is kept.".to_owned()],
            None if told.under.is_empty() => vec![NOTHING_UNDER.to_owned()],
            None => told.under.clone(),
        };
        under.resize(under.len().max(UNDER_LINES), String::new());
        under.iter_mut().filter(|line| line.is_empty()).for_each(|line| BLANK.clone_into(line));
        let sections = [
            (RECORDED, Source::Recorded { changes, world: self.world.clone(), assumed: self.assumed, problems: told.problems.clone() }),
            (UNDER, Source::Under(under)),
            (OPEN_NOW, Source::Shop { now: now.clone(), shop: told.shop.clone(), verdict: told.verdict.clone() }),
            (ITEMS, Source::Items(now.clone())),
            (NEWEST, Source::Newest(now)),
        ];
        let titles = sections.each_ref().map(|(title, _)| *title);
        for (title, from) in sections {
            self.section(title, from)?;
        }
        let search = Part::Input(search);
        let first = count(&search)?;
        let mut found = Vec::new();
        for most in LINES {
            found = titles.iter().map(|title| self.cut(title, most)).collect::<Answer<Vec<_>>>()?;
            let all = |of: fn(&Count) -> usize| of(&first) + found.iter().map(|(_, count)| of(count)).sum::<usize>();
            if all(|count| count.letters) <= MOST_LETTERS && all(|count| count.entries) <= MOST_ENTRIES {
                break;
            }
        }
        Ok(std::iter::once(search).chain(found.into_iter().map(|(part, _)| part)).collect())
    }

    /// The plugin's card on the Overview, from what `parts` is given: whose shop is open, its rows as they stand in the game, and one more line. It always has the
    /// same three parts, so that nothing on the page moves, and is kept as a section of the page is.
    pub fn card(&mut self, shop: Option<&Shop>, problems: &[String], good: i64, bad: i64) -> Answer<Vec<Part>> {
        let problem = problems.first().map(|problem| words(problem, shop::CARD_PROBLEM)).unwrap_or_default();
        self.section(CARD, Source::Card { changes: self.store.changes(), shop: shop.cloned(), problem, deals: Deals { good, bad } })?;
        let (part, _) = self.cut(CARD, LINES[0])?;
        Ok(if let Part::Section(section) = part { section.parts } else { vec![part] })
    }

    /// Builds a section where that is due. While the database cannot be read, a section stays as it is, however old, until something else is asked of it. What is
    /// missing in it for that reason comes at the first drawing after.
    fn section(&mut self, title: &'static str, from: Source) -> Answer<()> {
        let now = self.now();
        if let Some(kept) = self.built.get(title)
            && kept.from == from
            && (self.store.unread().is_some() || (now - kept.when).abs() < kept.kept)
        {
            return Ok(());
        }
        self.unread = false;
        let (draft, drawn) = match self.apart(title, "", |page| Ok(vec![page.draw(&from)?])) {
            Ok(mut found) => (found.pop().unwrap_or_else(|| Section::new(title, Vec::new()).into()), true),
            Err(notice) => (Section::new(title, vec![notice.into()]).into(), false),
        };
        let kept = if self.unread {
            0.0
        } else if drawn {
            KEPT
        } else {
            RETRY
        };
        self.built.insert(title, Built { from, when: now, kept, draft, cut: Vec::new() });
        Ok(())
    }

    fn draw(&mut self, from: &Source) -> Answer<Draft> {
        match from {
            Source::Recorded { problems, .. } => self.status(problems).map(Draft::from),
            Source::Under(lines) => Ok(Section::new(UNDER, lines.iter().map(|line| Row::text(words(line, VERDICT)).wrap().into()).collect()).into()),
            Source::Shop { now, shop, verdict } => self.shop_section(shop.as_ref(), verdict.as_deref(), now.deals),
            Source::Items(now) => self.items_section(now.deals),
            Source::Newest(now) => self.newest_section(now.deals),
            Source::Card { shop, problem, deals, .. } => self.card_section(shop.as_ref(), problem, *deals).map(Draft::from),
        }
    }

    /// A section with at most so many lines, and how much it holds.
    fn cut(&mut self, title: &str, most: Most) -> Answer<(Part, Count)> {
        let built = self.built.get_mut(title).ok_or(Trouble::Broken("a section of the page was not built"))?;
        if let Some((_, part, count)) = built.cut.iter().find(|(one, ..)| *one == most) {
            return Ok((part.clone(), *count));
        }
        let part = built.draft.cut(most);
        let count = count(&part)?;
        built.cut.push((most, part.clone(), count));
        Ok((part, count))
    }

    /// What `build` gives, or a line in its place when it fails. The log then has what kind of error it was, once until it can be drawn again, and never a player's
    /// name or the `item`. A database that cannot be read now is no such error. Follows `_apart`.
    fn apart(&mut self, what: &'static str, item: &str, build: impl FnOnce(&mut Self) -> Answer<Vec<Draft>>) -> Result<Vec<Draft>, Notice> {
        let found = build(self).and_then(|parts| {
            // Python looks at each part when it is made
            parts.iter().try_for_each(|part| part.cut(LINES[0]).check()).map_err(|_| Trouble::Broken("a part of the page cannot be shown"))?;
            Ok(parts)
        });
        self.told_of(what, item, found)
    }

    fn told_of<T>(&mut self, what: &'static str, item: &str, found: Answer<T>) -> Result<T, Notice> {
        let key = (what, item.to_owned());
        let said = match found {
            Ok(found) => {
                self.told.remove(&key);
                return Ok(found);
            }
            Err(trouble) if trouble.is_refusal() => {
                self.unread = true;
                return Err(Notice::new("The records cannot be read at the moment. This part comes back by itself.").tone("warning"));
            }
            Err(Trouble::Broken(why)) => why.to_owned(),
            Err(Trouble::Database { code, .. }) => format!("the database's error {code}"),
        };
        if self.told.get(&key) != Some(&said) {
            self.log.push(format!("the page's part \"{what}\" could not be drawn: {said}"));
            self.told.insert(key, said);
        }
        Err(Notice::new("This part could not be drawn. The Market Analyzer's log says where it went wrong.").tone("bad"))
    }

    /// "12 shop visits, 60 listings", with until when they are kept. Follows the words that `status` and `_recorded` have in common.
    fn counted(&self) -> Answer<String> {
        let (visits, listings) = self.store.counts()?;
        Ok(format!("{} shop visit{}, {} listing{}", commas(visits), s(visits), commas(listings), s(listings)))
    }

    fn status(&mut self, problems: &[String]) -> Answer<Pairs<Action>> {
        let read = self.store.last_seen().and_then(|seen| Ok(Some((seen, self.counted()?, self.within()?))));
        let (last, recorded, market): (Value, String, String) = match asked(read, None)? {
            None => {
                self.unread = true;
                (NONE.into(), NONE.to_owned(), String::new())
            }
            Some((seen, counted, market)) => (seen.map_or_else(|| "none yet".into(), |seen| age(seen).into()), counted + self.store.until(), market),
        };
        let mut pairs = vec![("Last shop recorded".to_owned(), last), (RECORDED.to_owned(), recorded.into())];
        if !market.is_empty() {
            let assumed = if self.assumed { " (assumed): yours was not read, so the last one known" } else { "" };
            pairs.push(("Prices from".to_owned(), format!("{}{assumed}", market.strip_prefix(" in ").unwrap_or(&market)).into()));
        }
        pairs.extend(problems.iter().map(|problem| ("Problem".to_owned(), Cell::text(words(problem, PROBLEM)).tone("bad").into())));
        Ok(Pairs::new(pairs))
    }
}

/// How much of the host's limits a part takes.
fn count(part: &Part) -> Answer<Count> {
    let mut count = Count::default();
    let panel = Json::List(vec![part.message().into()]);
    check_panel(&panel, &mut count, "panel", None, &|_| None).map_err(|_| Trouble::Broken("a part of the page cannot be shown"))?;
    Ok(count)
}
