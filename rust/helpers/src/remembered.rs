//! The rows of the open player's shop that were read before and are covered now. Follows `leafpeek/helpers/remembered.py`, whose head tells the rule, its
//! seven parts and the reasons.
//!
//! A reader gives a covered row as None, and the game state keeps whole values only, so a row under the mouse is gone from both. `RememberedShop` follows
//! the states and says which of the rows read before still stand in the shop's window. **It is for showing only:** what a program stores, counts or
//! compares must come from the reader's own value, since a row that is covered can have changed. In doubt nothing old is shown, and nothing is forgotten.
//!
//! In Python several names stand for one page at the same time (the one in sight, the one without a name). Here all pages lie in one list, and the names
//! are numbers into it.

use std::collections::{BTreeMap, BTreeSet};

use reader::tables::items;

use crate::input::{PITCH, PlayerShop, ROW_PLACE, SHOP_ROWS, ShopRow, State};
use crate::shop_slots::{Page, ShopSlots, What, counted, differ, known};

/// Seconds without the shop, and two pictures, after which it is closed: as the Market Analyzer ends a visit.
pub const GONE: f64 = 2.0;
/// Seconds since a page was last read for which one row that agrees brings back all of it.
pub const TRUSTED: f64 = 60.0;

/// One place of the shop's list, as it can be shown now.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct RememberedRow {
    /// The row as the reader gave it; None where nothing is known of it.
    pub entry: Option<ShopRow>,
    /// When it was last read.
    pub read_at: Option<f64>,
    /// When the first picture came that did not show it, after the last one that did; None: it is read now.
    pub covered_since: Option<f64>,
    /// Whether its page was left, or can have been, since it was read: show it as remembered at once.
    pub left: bool,
    /// Whether the scroll bar named its page when it was read as it is here: else only the rows beside it said which page it was.
    pub by_bar: bool,
}

impl RememberedRow {
    pub fn remembered(&self) -> bool {
        self.entry.is_some() && self.covered_since.is_some()
    }
}

/// The rows read in a picture, by their places.
type Read = BTreeMap<usize, What>;

#[derive(Debug, Clone)]
struct Kept {
    kind: What,
    entry: ShopRow,
    read_at: f64,
    since: Option<f64>,
    left: bool,
    /// The same number for the rows that began to wait together.
    batch: u64,
    /// Whether its page was left again since: the bar must name the page then.
    older: bool,
    /// Whether the seller was read with it: else it can be another shop's with the same title.
    sure: bool,
    /// As `RememberedRow` has it.
    by_bar: bool,
}

#[derive(Debug, Clone)]
struct Sheet {
    /// None until the bar reads together with one of its rows.
    name: Option<Page>,
    /// Certain to stand there while the page is not left.
    rows: BTreeMap<usize, Kept>,
    /// From before it was left: hidden until a row agrees.
    waiting: BTreeMap<usize, Kept>,
    /// Its rows are no more than this.
    length: usize,
}

impl Sheet {
    fn new(name: Option<Page>) -> Self {
        Self { name, rows: BTreeMap::new(), waiting: BTreeMap::new(), length: SHOP_ROWS }
    }

    /// What is known of this place: the certain row before the one that waits.
    fn at(&self, place: usize) -> Option<&Kept> {
        self.rows.get(&place).or_else(|| self.waiting.get(&place))
    }

    /// All that is known, one row for each place.
    fn all(&self) -> impl Iterator<Item = (usize, &Kept)> {
        let hidden = self.waiting.iter().filter(|(k, _)| !self.rows.contains_key(k));
        self.rows.iter().chain(hidden).map(|(k, kept)| (*k, kept))
    }

    /// The places that read as before. Rows from before the page was last left (`older`) count only where the bar names it: they are no sign of which
    /// page it is.
    fn agree(&self, read: &Read, older: bool) -> BTreeSet<usize> {
        let same = |(k, kind): &(&usize, &What)| self.at(**k).is_some_and(|kept| kept.kind == **kind && (older || !kept.older));
        read.iter().filter(same).map(|(k, _)| *k).collect()
    }

    fn agrees(&self, read: &Read) -> bool {
        !self.agree(read, false).is_empty()
    }

    /// Whether a row that no other of the page is like agrees.
    fn clear(&self, read: &Read) -> bool {
        let kinds = counted(self.all().map(|(_, kept)| &kept.kind));
        self.agree(read, false).iter().any(|k| read.get(k).and_then(|kind| kinds.get(kind)) == Some(&1))
    }

    /// Whether this list cannot be the page as it was: another row in a place, one past its end, or its end before a row it had.
    fn differs(&self, read: &Read, places: usize) -> bool {
        read.iter().any(|(k, kind)| *k >= self.length || self.at(*k).is_some_and(|kept| kept.kind != *kind)) || self.all().any(|(k, _)| k >= places)
    }

    /// Makes its rows wait, as a batch of their own. Those that waited already wait on, but for those that can be another shop's.
    fn leave(&mut self, batches: &mut u64) {
        if self.rows.is_empty() {
            return;
        }
        *batches += 1;
        self.waiting.retain(|_, kept| kept.sure);
        for kept in self.waiting.values_mut() {
            kept.older = true;
        }
        for (k, kept) in std::mem::take(&mut self.rows) {
            self.waiting.insert(k, Kept { left: true, batch: *batches, ..kept });
        }
    }

    /// The places of the rows that wait and that what is read there now brings back. The caller has seen to it that no row differs.
    fn spoken_for(&self, read: &Read, looked: f64, bar: bool) -> BTreeSet<usize> {
        let mut agreed = self.agree(read, bar);
        agreed.retain(|k| self.waiting.contains_key(k));
        let batches: BTreeSet<u64> = agreed.iter().filter_map(|k| self.waiting.get(k)).map(|kept| kept.batch).collect();
        let mut back = BTreeSet::new();
        for batch in batches {
            let its = || self.waiting.iter().filter(|(_, kept)| kept.batch == batch);
            let new = looked - its().map(|(_, kept)| kept.read_at).fold(f64::NEG_INFINITY, f64::max) <= TRUSTED;
            let last = its().map(|(k, _)| *k).filter(|k| agreed.contains(k)).max();
            back.extend(its().map(|(k, _)| *k).filter(|k| new || last.is_some_and(|last| *k <= last)));
        }
        back
    }

    /// Takes in what is read there now, and brings back the rows that it speaks for.
    fn take(&mut self, now: &Picture, sure: bool) {
        for k in self.spoken_for(&now.read, now.looked, now.bar.is_some()) {
            if let Some(kept) = self.waiting.remove(&k) {
                // Where one is certain already, it was read since, and what waited is older
                self.rows.entry(k).or_insert(Kept { older: false, ..kept });
            }
        }
        for (k, kind) in &now.read {
            let Some(entry) = now.rows.get(*k).cloned().flatten() else { continue };
            let by_bar = now.bar.is_some() || self.rows.get(k).is_some_and(|before| before.by_bar && before.entry == entry);
            self.rows.insert(*k, Kept { kind: kind.clone(), entry, read_at: now.looked, since: None, left: false, batch: 0, older: false, sure, by_bar });
        }
        self.length = self.length.min(now.rows.len());
    }

    /// Notes since when each row that `read` does not have is not read.
    fn cover(&mut self, read: &Read, now: f64) {
        self.rows.iter_mut().chain(self.waiting.iter_mut()).filter(|(k, kept)| kept.since.is_none() && !read.contains_key(k)).for_each(|(_, kept)| kept.since = Some(now));
    }
}

/// What one picture shows of the shop.
struct Picture {
    /// As the reader gave them, `SHOP_ROWS` at most.
    rows: Vec<Option<ShopRow>>,
    read: Read,
    seller: Option<String>,
    title: Option<String>,
    /// The page that the bar names, as `ShopSlots` has it; None when it does not read.
    bar: Option<Page>,
    /// When it was read.
    looked: f64,
}

/// A page's number in `RememberedShop::sheets`.
type Id = u64;

/// Of which page the rows can be shown, and which of those that wait.
struct Showing {
    page: Id,
    /// None: the certain rows of the page. Else the places of those that wait.
    waiting: Option<BTreeSet<usize>>,
}

/// What the description last told: the picture's certain page and the item named, the page over which that description opened, and in how many pictures of
/// it since.
#[derive(Debug, Clone, Default)]
struct Told {
    page: Option<Page>,
    item: Option<String>,
    over: Option<Page>,
    times: u32,
}

/// The item under the mouse in a picture, the places that it can be on, and when it was read.
#[derive(Debug, Clone)]
struct Pointed {
    item: String,
    places: BTreeSet<usize>,
    read_at: f64,
}

/// Follows the open player's shop, state by state.
#[derive(Debug, Clone, Default)]
pub struct RememberedShop {
    /// The shop's places as they can be shown now.
    pub rows: Vec<RememberedRow>,
    /// Where the list stands; None while not known.
    pub page: Option<Page>,
    /// The place of the row whose description is open, from 0, where that is certain.
    pub under_mouse: Option<usize>,
    /// The first place, from 0, whose remembered row that description took away in the last picture: what else remembers the list must forget the covered
    /// rows from there on too.
    pub moved_from: Option<usize>,
    /// Says when the bar shows another list; it is given only what is certain.
    slots: ShopSlots,
    /// When the shop last taken in was read.
    looked: Option<f64>,
    /// When the shop was last in sight, and that picture's time.
    last: Option<f64>,
    shown: Option<f64>,
    /// The first state without it: its time, and its picture's.
    gone: Option<(f64, Option<f64>)>,
    seller: Option<String>,
    title: Option<String>,
    told: Told,
    pointed: Option<Pointed>,
    sheets: BTreeMap<Id, Sheet>,
    /// How many pages and batches there were, for the next one's number.
    made: u64,
    batches: u64,
    /// The pages known, by their names. One without a name is here only after `moved_from` left it alone.
    pages: Vec<(Option<Page>, Id)>,
    /// The last one whose name is not known.
    loose: Option<Id>,
    /// The page last certain.
    now: Option<Id>,
    /// Whether nothing says that it was left since.
    stayed: bool,
}

impl RememberedShop {
    pub fn new() -> Self {
        Self::default()
    }

    /// How many pages the shop has; None while not known.
    pub fn pages(&self) -> Option<i64> {
        self.slots.pages
    }

    pub fn forget(&mut self) {
        self.begin_anew();
        (self.seller, self.title, self.page) = (None, None, None);
        self.rows.clear();
        (self.under_mouse, self.moved_from) = (None, None);
        (self.told, self.pointed) = (Told::default(), None);
    }

    fn begin_anew(&mut self) {
        self.pages.clear();
        (self.loose, self.now, self.stayed) = (None, None, false);
        self.slots.forget();
    }

    /// The numbers of the pages known, with the one without a name.
    fn ids(&self) -> impl Iterator<Item = Id> + use<> {
        let ids: Vec<Id> = self.pages.iter().map(|(_, id)| *id).chain(self.loose).collect();
        ids.into_iter()
    }

    fn every(&self) -> impl Iterator<Item = (Id, &Sheet)> {
        self.ids().filter_map(|id| Some((id, self.sheets.get(&id)?)))
    }

    fn add(&mut self, name: Option<Page>) -> Id {
        self.made += 1;
        self.sheets.insert(self.made, Sheet::new(name));
        self.made
    }

    fn sheet(&self, id: Option<Id>) -> Option<&Sheet> {
        self.sheets.get(&id?)
    }

    fn leave(&mut self, id: Id) {
        if let Some(sheet) = self.sheets.get_mut(&id) {
            sheet.leave(&mut self.batches);
        }
    }

    // Following the states

    /// Takes in a state, each picture of the shop once. Give it every state, also those without a shop.
    pub fn follow(&mut self, state: &State) {
        let (now, picture) = (state.time, state.picture_time);
        if let (Some(shop), Some(looked)) = (state.player_shop(), state.looked_at("player_shop")) {
            if self.last.is_some_and(|last| now - last > GONE) {
                (self.stayed, self.pointed) = (false, None); // nobody told it what was in sight meanwhile
            }
            let new = self.looked != Some(looked);
            // Else no picture comes, and the values are the last one's
            if new || picture.is_some() {
                if new || self.last.is_none() {
                    if let Some((_, first)) = self.gone {
                        if first.is_none() && self.last.is_some_and(|last| now - last >= GONE) {
                            self.forget(); // after a pause: no picture says that the shop stayed
                        }
                        self.stayed = false;
                    }
                    self.looked = Some(looked);
                    self.take(&shop, looked, state);
                }
                (self.last, self.shown, self.gone) = (Some(now), picture, None);
                return;
            }
        }
        let Some(last) = self.last else { return };
        self.pointed = None;
        let (since, first) = match self.gone {
            Some((since, first)) if picture.is_none() || !(first.is_none() || first == self.shown) => (since, first),
            before => {
                self.cover(&Read::new(), now, None);
                (before.map_or(now, |(since, _)| since), picture)
            }
        };
        self.gone = Some((since, first));
        let over = if picture.is_some() && picture == self.shown {
            now - since >= GONE // no picture without the shop yet
        } else {
            now - last >= GONE && (picture.is_none() || picture != first)
        };
        if over {
            self.forget();
            (self.last, self.gone) = (None, None);
        }
    }

    /// Notes since when each row is not read. `page` is the one that `read` is of.
    fn cover(&mut self, read: &Read, now: f64, page: Option<Id>) {
        for id in self.ids() {
            if let Some(sheet) = self.sheets.get_mut(&id) {
                sheet.cover(if page == Some(id) { read } else { const { &Read::new() } }, now);
            }
        }
    }

    // One picture

    fn take(&mut self, value: &PlayerShop, looked: f64, state: &State) {
        let rows: Vec<_> = value.rows.iter().take(SHOP_ROWS).cloned().collect();
        let read = rows.iter().enumerate().filter_map(|(k, row)| Some((k, What::of(row.as_ref()?)))).collect();
        let bar = Page::shown(value.first_row_visible, value.last_row_visible, value.scroll_position);
        let now = Picture { rows, read, seller: known(value.seller.as_ref()), title: known(value.title.as_ref()), bar, looked };
        let places = now.rows.len();
        let learns = self.same_shop(&now);
        let (name, under) = self.hovered(state, looked);
        let (mut page, mut showing) = (None, None);
        if learns {
            page = if let Some(bar) = bar { Some(self.by_bar(bar, value, &now)) } else { self.by_rows(&now) };
            if page.is_none() && now.read.is_empty() && bar.is_none() && now.seller.is_some() && self.is_under_mouse(name.as_deref(), &under) {
                page = self.now;
            }
            if self.sheet(page).is_some_and(|sheet| now.seller.is_some() || sheet.agrees(&now.read)) {
                showing = page.map(|page| Showing { page, waiting: None });
            }
        } else if now.title.is_some() && now.title == self.title {
            page = match bar {
                Some(bar) => self.named(bar),
                None => self.only(&now.read, SHOP_ROWS),
            };
            page = page.filter(|id| self.sheets.get(id).is_some_and(|sheet| sheet.agrees(&now.read) && !sheet.differs(&now.read, places)));
            if let Some(id) = page {
                self.leave(id);
                let waiting = self.sheets.get(&id).map(|sheet| sheet.spoken_for(&now.read, looked, false));
                showing = Some(Showing { page: id, waiting: Some(waiting.unwrap_or_default()) });
            }
        }
        self.hear(name, &under, showing.as_ref().filter(|_| learns).map(|showing| showing.page), &now, value);
        if let (Some(from), Some(id)) = (self.moved_from, page)
            && let Some(sheet) = self.sheets.get_mut(&id)
        {
            let stays = |k: &usize| *k < from || now.read.contains_key(k);
            sheet.rows.retain(|k, _| stays(k));
            sheet.waiting.retain(|k, _| stays(k));
            (self.pages, self.loose) = (vec![(sheet.name, id)], None);
        }
        if now.seller.is_none() {
            self.stayed = false; // the next picture can be of another shop with the same title
        }
        self.cover(&now.read, state.time, page.filter(|_| learns));
        let sheet = showing.as_ref().and_then(|showing| self.sheets.get(&showing.page));
        let at = match sheet {
            Some(sheet) => sheet.name,
            None => bar.or_else(|| self.likely(&now.read, places)),
        };
        let old = |k: usize| {
            let kept = match &showing.as_ref()?.waiting {
                None => sheet?.rows.get(&k)?,
                Some(waiting) => sheet?.waiting.get(&k).filter(|_| waiting.contains(&k))?,
            };
            Some(RememberedRow { entry: Some(kept.entry.clone()), read_at: Some(kept.read_at), covered_since: kept.since, left: kept.left, by_bar: kept.by_bar })
        };
        let row = |(k, row): (usize, &Option<ShopRow>)| match row {
            Some(row) => RememberedRow { entry: Some(row.clone()), read_at: Some(looked), covered_since: None, left: false, by_bar: bar.is_some() },
            None => old(k).unwrap_or_default(),
        };
        let rows = now.rows.iter().enumerate().take(sheet.map_or(places, |sheet| sheet.length)).map(row).collect();
        (self.page, self.rows) = (at, rows);
        // The pages that nothing names any more
        let named: BTreeSet<Id> = self.ids().chain(self.now).collect();
        self.sheets.retain(|id, _| named.contains(id));
    }

    /// Whether the picture is certainly of the shop remembered, or of the first one. Another one makes it forget.
    fn same_shop(&mut self, now: &Picture) -> bool {
        if differ(&self.seller, &now.seller) || differ(&self.title, &now.title) {
            self.forget();
        } else if self.seller.is_some() && now.seller.is_none() {
            return false;
        } else if self.seller.is_none()
            && self.title.is_some()
            && (now.title.is_none() || (now.seller.is_some() && !self.every().any(|(_, sheet)| sheet.agrees(&now.read))))
        {
            if now.seller.is_none() {
                return false;
            }
            self.forget(); // its seller never read, and nothing says that this is the same one
        }
        self.seller = now.seller.clone().or(self.seller.take());
        self.title = now.title.clone().or(self.title.take());
        self.seller.is_some() || self.title.is_some()
    }

    fn named(&self, name: Page) -> Option<Id> {
        self.pages.iter().find(|(its, _)| *its == Some(name)).map(|(_, id)| *id)
    }

    fn by_bar(&mut self, bar: Page, value: &PlayerShop, now: &Picture) -> Id {
        let places = now.rows.len();
        // Covered empty places look like more rows
        let rows = now.rows.iter().cloned().chain(std::iter::repeat(None)).take(SHOP_ROWS).collect();
        let given = PlayerShop { rows, seller: None, title: None, ..value.clone() };
        let (number, mut page, loose, mut before) = (self.slots.number, self.named(bar), self.loose, self.now);
        self.slots.take(&given);
        if self.slots.number != number || self.sheet(page).is_some_and(|sheet| sheet.differs(&now.read, places)) {
            self.begin_anew();
            self.slots.take(&given);
            page = None;
        }
        self.loose = None;
        if let Some(id) = loose
            && let Some(mut rest) = self.sheets.get(&id).filter(|sheet| sheet.agrees(&now.read) && !sheet.differs(&now.read, places)).cloned()
        {
            if let Some(into) = page {
                let another = self.sheets.get(&into).is_some_and(|sheet| rest.all().any(|(k, kept)| sheet.at(k).is_some_and(|its| its.kind != kept.kind)));
                if another {
                    page = None; // one of the two is of another page, or of the list as it was
                } else {
                    if !(before == Some(id) && self.stayed) {
                        rest.leave(&mut self.batches);
                    }
                    self.leave(into);
                    if let Some(sheet) = self.sheets.get_mut(&into) {
                        sheet.waiting.retain(|k, _| rest.at(*k).is_none());
                        sheet.waiting.append(&mut rest.waiting);
                        (sheet.rows, sheet.length) = (rest.rows, sheet.length.min(rest.length));
                    }
                    (before, self.stayed) = (Some(into), true);
                }
            } else {
                if let Some(sheet) = self.sheets.get_mut(&id) {
                    sheet.name = Some(bar);
                }
                page = Some(id);
            }
        }
        let page = match page {
            None => self.add(Some(bar)),
            Some(page) => {
                if !(before == Some(page) && self.stayed) {
                    self.leave(page);
                }
                page
            }
        };
        self.pages.retain(|(name, _)| *name != Some(bar));
        self.pages.push((Some(bar), page));
        self.stay(page, now)
    }

    fn stay(&mut self, page: Id, now: &Picture) -> Id {
        let sure = self.seller.is_some();
        if let Some(sheet) = self.sheets.get_mut(&page) {
            sheet.take(now, sure);
        }
        (self.now, self.stayed) = (Some(page), true);
        page
    }

    fn fits(&self, read: &Read, places: usize) -> Vec<Id> {
        self.every().filter(|(_, sheet)| sheet.agrees(read) && !sheet.differs(read, places)).map(|(id, _)| id).collect()
    }

    /// The only page that these rows fit, where one of them has no other like it on it.
    fn only(&self, read: &Read, places: usize) -> Option<Id> {
        if let [id] = self.fits(read, places)[..] { Some(id).filter(|id| self.sheets.get(id).is_some_and(|sheet| sheet.clear(read))) } else { None }
    }

    fn by_rows(&mut self, now: &Picture) -> Option<Id> {
        if now.read.is_empty() {
            return None;
        }
        let places = now.rows.len();
        let page = match self.only(&now.read, places) {
            None if !self.fits(&now.read, places).is_empty() => {
                self.stayed = false; // it can be another page
                return None;
            }
            None => {
                let page = self.add(None);
                self.loose = Some(page);
                page
            }
            Some(page) => {
                self.loose = self.loose.filter(|loose| *loose == page);
                page
            }
        };
        if !(self.now == Some(page) && self.stayed) {
            self.leave(page);
        }
        Some(self.stay(page, now))
    }

    /// In doubt, for the numbers of the rows that are read now: the last page while each of them was read there before, as `ShopSlots` has it.
    fn likely(&self, read: &Read, places: usize) -> Option<Page> {
        let sheet = self.sheet(self.now)?;
        if !read.is_empty() && sheet.agree(read, false).len() == read.len() && !sheet.differs(read, places) { sheet.name } else { None }
    }

    /// Works out `under_mouse` and `moved_from` from what `hovered` gave. `page` is the one in sight, None where that is not certain.
    fn hear(&mut self, name: Option<String>, places: &BTreeSet<usize>, page: Option<Id>, now: &Picture, value: &PlayerShop) {
        let before = std::mem::take(&mut self.told);
        let sheet = self.sheet(page);
        let at = sheet.and_then(|sheet| sheet.name);
        let certain = name.is_some() && at.is_some();
        let (over, times) = if name != before.item {
            // A page turned under the mouse leaves its description for a moment, so the first picture of another page says nothing yet
            (at, if !certain { 0 } else if at == before.page { 2 } else { 1 })
        } else {
            let over = before.over.or(at);
            (over, if certain && at == over { before.times + 1 } else { 0 })
        };
        let found = sheet.zip(name.as_deref()).filter(|_| times >= 2).and_then(|(sheet, name)| under(sheet, name, places, now, value));
        self.told = Told { page: at, item: name, over, times };
        (self.under_mouse, self.moved_from) = found.unwrap_or_default();
    }

    /// The name of the item under the mouse in this picture, and the places of the list that the mouse can be on. None and none where that is not told.
    /// Call it once for each picture: at the picture's edge it tells no place before the picture before had the same.
    fn hovered(&mut self, state: &State, looked: f64) -> (Option<String>, BTreeSet<usize>) {
        let before = self.pointed.take();
        let nothing = (None, BTreeSet::new());
        let (Some(found), Some(read_at)) = (state.value("equipment_numbers"), state.looked_at("equipment_numbers")) else { return nothing };
        let (Some(from), Some(shop)) = (state.area("descriptions"), state.area("player_shop")) else { return nothing };
        let Some(one) = found.value.get(0).filter(|_| found.visible && read_at >= looked) else { return nothing };
        let Some(item) = one.get("name").and_then(|name| name.as_str()).filter(|name| !name.is_empty()).map(str::to_owned) else { return nothing };
        let numbers = |name: &str| -> Option<Vec<f64>> { one.get(name)?.as_array()?.iter().map(|number| number.as_f64()).collect() };
        let at_edge = one.get("at_edge").is_none_or(|edge| edge.as_bool() == Some(true));
        let points = match (numbers("mouse").as_deref(), numbers("place").as_deref()) {
            (Some(&[across, down]), _) => vec![(across, down)],
            (_, Some(&[x, y, ..])) if !at_edge => hovered_points(x, y).to_vec(),
            _ => return (Some(item), BTreeSet::new()),
        };
        let (x, y, width, height) = ROW_PLACE;
        let on_row = |(across, down): (f64, f64)| {
            let (across, down) = ((from.x + across * from.scale - shop.x) / shop.scale, (from.y + down * from.scale - shop.y) / shop.scale);
            let row = ((down - y) / PITCH).floor();
            let on = 0.0 <= row && row < SHOP_ROWS as f64 && x <= across && across < x + width && (down - y).rem_euclid(PITCH) < height;
            on.then_some(row as usize)
        };
        let places: BTreeSet<usize> = points.into_iter().filter_map(on_row).collect();
        let twice = before.is_some_and(|before| before.item == item && before.places == places && before.read_at < read_at);
        self.pointed = Some(Pointed { item: item.clone(), places: places.clone(), read_at });
        (Some(item), if at_edge && !twice { BTreeSet::new() } else { places })
    }

    /// Whether the item under the mouse is the row remembered there on the last page, which has it once, and on no other page has it there.
    fn is_under_mouse(&self, name: Option<&str>, under: &BTreeSet<usize>) -> bool {
        let (Some(name), Some(now), true) = (name, self.now, self.stayed) else { return false };
        let Some(sheet) = self.sheets.get(&now) else { return false };
        let has = |sheet: &Sheet, k: usize| sheet.at(k).is_some_and(|kept| is_named(&kept.entry, name));
        let here: Vec<(Id, usize)> = self.every().flat_map(|(id, sheet)| under.iter().filter(move |k| has(sheet, **k)).map(move |k| (id, *k))).collect();
        let once = sheet.all().filter(|(_, kept)| is_named(&kept.entry, name)).count() == 1; // else a page turned unseen can have another of its name there
        once && matches!(here[..], [(id, k)] if id == now && sheet.rows.contains_key(&k))
    }
}

/// The place under the mouse, and the first place whose row is gone, for an item that was named over this page often enough. None where that is not
/// certain.
fn under(sheet: &Sheet, name: &str, places: &BTreeSet<usize>, now: &Picture, value: &PlayerShop) -> Option<(Option<usize>, Option<usize>)> {
    let k = *places.first().filter(|_| places.len() == 1)?;
    let plain = |row: usize| value.covered.get(row) == Some(&Some(false)); // in plain view, though not read
    if k >= value.rows.len() || !(0..k.saturating_sub(1)).all(|row| now.read.contains_key(&row) || plain(row)) {
        return None; // it is of no row, or another window may lie there
    }
    let there = sheet.at(k);
    if now.read.contains_key(&k) {
        return there.filter(|kept| is_named(&kept.entry, name)).map(|_| (Some(k), None));
    }
    if !there.is_some_and(|kept| is_another(&kept.entry, name)) {
        return Some((Some(k), None));
    }
    let above = k.checked_sub(1).filter(|above| !now.read.contains_key(above)); // the one above can be the one that is gone
    Some((Some(k), Some(above.unwrap_or(k))))
}

/// Whether a row's name, whole or shortened by the game, is this one. Follows `remembered._named`.
fn is_named(row: &ShopRow, name: &str) -> bool {
    row.name == name || row.name.strip_suffix("...").is_some_and(|stem| name.starts_with(stem))
}

/// Whether a row is surely not of the item that a description names. A name that the tables do not have can be misread, and one that only begins as the
/// other does can be read in part. Follows `remembered._another`.
fn is_another(row: &ShopRow, name: &str) -> bool {
    let shown = row.name.strip_suffix("...").unwrap_or(&row.name);
    items::known(name, None) && !name.starts_with(shown) && !shown.starts_with(name)
}

/// The two points that the mouse can be on while a description whose box begins here shows. Follows `descriptions.hovered_points`; **for now** its numbers
/// stand here, until the reader of the descriptions has them.
fn hovered_points(x: f64, y: f64) -> [(f64, f64); 2] {
    let (across, down) = (x + 3.0 - 9.0, y + 2.0 - 38.0);
    [(across, down), (across, down - 24.0)]
}
