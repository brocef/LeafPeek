//! Moves and hides the shapes that say what they belong to: a row of a player's shop, or the description of the item under the mouse.
//!
//! A plugin draws them from a look, and pictures between two looks come faster than its next drawing. So the host compares the look that a shape was made
//! from with what every picture shows. A shape at the wrong item is the worst that can happen here, since a player could buy by it. So it stays only where
//! something shows that it still belongs there, and in doubt it is hidden: for one picture at most it waits for the next, so that a single misreading does
//! not make it blink.
//!
//! What is decided belongs to the row of a look and not to one drawing. So a drawing that comes late, or once more, finds what the pictures since its look
//! have shown already.
//!
//! Another panel that shapes can follow is one more kind in `Follows` and one more list in `Following`.

use std::cmp::Ordering;

use engine::now::Showing;
use engine::view::{Looked, Shown};
use types::{Description, Json, PlayerShop, PlayerShopRow, ReadArea, Snapshot, Value};

/// Seconds for which a look's shop and descriptions are kept. A shape of an older one is hidden.
pub const KEPT: f64 = 2.0;

/// So many rows, the label's own among them, must have moved the same way for a label to go along. Two can do so by chance, where a shop has equal rows.
const AGREED: usize = 3;

/// What a shape belongs to, as its `follows` says. `read_at` is that of the value that it was made from.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Follows {
    /// A row of a player's shop, by its number from 0 among those in sight.
    Row { row: usize, read_at: f64 },
    /// The description of the item under the mouse.
    Description { read_at: f64 },
}

impl Follows {
    /// None for what this version does not know.
    pub fn of(follows: &Json) -> Option<Self> {
        let read_at = follows.get("read_at")?.number()?;
        match follows.get("panel")?.text()? {
            "player_shop" => Some(Self::Row { row: follows.get("row")?.whole()?.try_into().ok()?, read_at }),
            "descriptions" => Some(Self::Description { read_at }),
            _ => None,
        }
    }
}

/// How far a shape is to be moved, right and down, in pixels of the picture.
pub type Moved = (i64, i64);

/// What one picture says of what a shape belongs to.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Found {
    /// It was read, and is this far from where it was in its window.
    At(Moved),
    /// The picture reads just as the look did, which did not read it either.
    AsThen,
    /// It was not read, and something shows that it stands where it stood in the look.
    Still,
    /// Something else was read at its place, by this one row alone, so it can be misread.
    Replaced,
    /// The same, and another row speaks for it too.
    SurelyReplaced,
    /// Nothing shows where it is.
    Unsure,
    /// It is elsewhere, or gone.
    Elsewhere,
}

/// Where the shapes of one row, or of one description, are now.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Place {
    shown: bool,
    /// The last picture was unsure.
    unsure: bool,
    /// Something else was read at its place since it was last read itself. That the list stands, or that the place does not read, takes this doubt from
    /// nobody: only the thing itself does, read once more.
    replaced: bool,
    /// How far it is from its old place in its window.
    within: Moved,
    /// How far the shapes are moved in all, with the window.
    by: Moved,
}

impl Place {
    /// As the look has it that the shapes are made from.
    const NEW: Self = Self { shown: true, unsure: false, replaced: false, within: (0, 0), by: (0, 0) };

    /// `window`: how far the window has moved since the look. None without one.
    fn follow(&mut self, found: Found, window: Option<Moved>) {
        let unsure = std::mem::replace(&mut self.unsure, matches!(found, Found::Unsure | Found::Replaced));
        let replaced = self.replaced;
        match found {
            Found::At(within) => (self.shown, self.within, self.replaced) = (true, within, false),
            Found::AsThen => (self.shown, self.within) = (!replaced, (0, 0)),
            // Where the look had it, also when it was elsewhere meanwhile. A hidden one comes back only once it is read again
            Found::Still => (self.shown, self.within) = (self.shown && !replaced, (0, 0)),
            Found::Replaced => (self.shown, self.replaced) = (self.shown && !unsure && !replaced, true),
            Found::SurelyReplaced => (self.shown, self.replaced) = (false, true),
            Found::Unsure => self.shown &= !unsure && !replaced,
            Found::Elsewhere => self.shown = false,
        }
        if let Some((right, down)) = window {
            self.by = (right + self.within.0, down + self.within.1);
        }
    }
}

/// The shop of one look.
#[derive(Debug, Clone)]
struct Shop {
    read_at: f64,
    area: ReadArea,
    shop: PlayerShop,
    /// The rows, and in the place of one that did not read the one that an earlier look read there, if the list has surely not moved since.
    known: Vec<Option<PlayerShopRow>>,
    places: Vec<Place>,
    /// A picture since then showed no shop, so that another one can have been opened, or showed another one.
    left: bool,
    /// How many looks came after it.
    later: usize,
}

/// The description under the mouse in one look.
#[derive(Debug, Clone)]
struct Described {
    read_at: f64,
    area: ReadArea,
    description: Description,
    /// The shop of the same look, if that showed one: its window and rows, and how far it was scrolled.
    beside: Option<(ReadArea, Vec<Option<PlayerShopRow>>, Option<i64>)>,
    place: Place,
}

/// The shops and descriptions of the last looks, and where they are in the newest picture.
#[derive(Debug, Default)]
pub struct Following {
    shops: Vec<Shop>,
    described: Vec<Described>,
    /// When the picture was taken that was compared last.
    compared: Option<f64>,
}

/// A value that this very picture shows, with its area. The error says that the picture was not looked at for it, so that it says nothing: with a part of
/// a window shared, say.
struct NotLookedAt;

fn read_in<'a>(values: &'a Snapshot, looked: &'a Looked, name: &str, picture: f64, look: bool) -> Result<Option<(f64, &'a Value, &'a ReadArea)>, NotLookedAt> {
    let Some(accepted) = values.get(name).filter(|accepted| accepted.visible) else { return Ok(None) };
    if accepted.read_at < picture {
        // Of a look it was not asked for. What is shown from between can keep an old reading for a while, which is none of this picture
        return if look { Err(NotLookedAt) } else { Ok(None) };
    }
    Ok(accepted.value.as_ref().zip(looked.area(name)).map(|(value, area)| (accepted.read_at, value, area)))
}

fn shop_of<'a>((read_at, value, area): (f64, &'a Value, &'a ReadArea)) -> Option<(f64, &'a PlayerShop, &'a ReadArea)> {
    if let Value::PlayerShop(shop) = value { Some((read_at, shop, area)) } else { None }
}

/// That of the item under the mouse, which is the first.
fn description_of<'a>((read_at, value, area): (f64, &'a Value, &'a ReadArea)) -> Option<(f64, &'a Description, &'a ReadArea)> {
    if let Value::Descriptions(all) = value { all.first().map(|first| (read_at, first, area)) } else { None }
}

impl Following {
    /// Takes the last look, and the picture that is shown now. The two must be of one moment, and never older than those before. A pair that was seen
    /// already changes nothing.
    pub fn see(&mut self, look: &Shown, showing: &Showing) {
        self.keep(look);
        let Some(picture) = showing.picture_time.filter(|picture| self.compared != Some(*picture)) else { return };
        self.compared = Some(picture);
        let read = |name| read_in(&showing.values, &showing.looked, name, picture, showing.look);
        let mut shop = None;
        if let Ok(found) = read("player_shop") {
            let now = found.and_then(shop_of).map(|(_, shop, area)| (shop, area));
            shop = now;
            // The picture that a shape was made from says nothing new of it
            self.shops.iter_mut().filter(|was| was.read_at < picture).for_each(|was| was.follow(now));
        }
        if let Ok(found) = read("descriptions") {
            let now = found.and_then(description_of).map(|(_, description, area)| (description, area));
            self.described.iter_mut().filter(|was| was.read_at < picture).for_each(|was| was.follow(now, shop));
        }
        // What the last look still has is kept however old it is: pictures can come slowly, or without a panel in them
        let current = |name: &str| look.values.get(name).filter(|accepted| accepted.visible).map(|accepted| accepted.read_at);
        let (shop, described) = (current("player_shop"), current("descriptions"));
        self.shops.retain(|one| one.read_at >= picture - KEPT || Some(one.read_at) == shop);
        self.described.retain(|one| one.read_at >= picture - KEPT || Some(one.read_at) == described);
    }

    fn keep(&mut self, look: &Shown) {
        let Some(picture) = look.picture_time else { return };
        let read = |name| read_in(&look.values, &look.looked, name, picture, true).ok().flatten();
        if let Some((read_at, shop, area)) = read("player_shop").and_then(shop_of)
            && self.shops.iter().all(|one| one.read_at < read_at)
        {
            self.shops.iter_mut().for_each(|one| one.later += 1);
            let new = Shop::new(read_at, shop, area, self.shops.last());
            self.shops.push(new);
        }
        if let Some((read_at, description, area)) = read("descriptions").and_then(description_of)
            && self.described.iter().all(|one| one.read_at < read_at)
        {
            let beside = self.shops.iter().find(|shop| shop.read_at == read_at).map(|shop| (shop.area.clone(), shop.known.clone(), shop.shop.scroll_position));
            self.described.push(Described { read_at, area: area.clone(), description: description.clone(), beside, place: Place::NEW });
        }
    }

    /// How far a shape is to be moved, or None while it is hidden.
    pub fn place(&self, follows: &Follows) -> Option<Moved> {
        let place = match *follows {
            Follows::Row { row, read_at } => self.shops.iter().find(|one| one.read_at == read_at)?.places.get(row)?,
            Follows::Description { read_at } => &self.described.iter().find(|one| one.read_at == read_at)?.place,
        };
        place.shown.then_some(place.by)
    }
}

/// How far the window has moved. None when the interface is drawn at another scale, so that nothing fits its old size any more.
fn window_moved(was: &ReadArea, now: &ReadArea) -> Option<Moved> {
    (was.scale == now.scale).then_some((now.x - was.x, now.y - was.y))
}

/// The same item at the same price. The number of items for this price counts too, since it changes the price of one.
fn same_item(one: &PlayerShopRow, other: &PlayerShopRow) -> bool {
    (&one.name, one.id, one.price, one.per_bundle) == (&other.name, other.id, other.price, other.per_bundle)
}

fn same_row(one: &PlayerShopRow, other: &PlayerShopRow) -> bool {
    same_item(one, other) && one.sold == other.sold
}

fn row(rows: &[Option<PlayerShopRow>], at: usize) -> Option<&PlayerShopRow> {
    rows.get(at)?.as_ref()
}

/// The numbers of the rows that read, with them.
fn read(rows: &[Option<PlayerShopRow>]) -> impl Iterator<Item = (usize, &PlayerShopRow)> {
    rows.iter().enumerate().filter_map(|(at, row)| Some((at, row.as_ref()?)))
}

/// What the other rows and the scroll bar say of whether the list has moved.
#[derive(Debug, Clone, Copy)]
struct Beside {
    /// Rows that read the same at their places. One of which there are several in the list counts for nothing: after a scroll its equal can stand there.
    same: usize,
    /// Rows that read something else at their places.
    others: usize,
    /// A row stands at another place now.
    shifted: bool,
    /// The rows fit better had they all moved the same way.
    better_elsewhere: bool,
    /// Or as well.
    as_good_elsewhere: bool,
    /// The list is as long in sight as it was. A short one gets shorter when a row is sold and taken off it.
    as_long: bool,
    /// The scroll bar's thumb: `Greater` when it went down. None where it did not read in both.
    bar: Option<Ordering>,
}

impl Beside {
    /// Leaves out the row `of`, which cannot speak for itself.
    fn of(of: usize, was: &PlayerShop, known: &[Option<PlayerShopRow>], now: &PlayerShop) -> Self {
        let alone = |row: &PlayerShopRow| read(known).filter(|(_, other)| same_item(other, row)).count() == 1;
        let bar = was.scroll_position.zip(now.scroll_position).map(|(was, now)| now.cmp(&was));
        let mut found = Self { same: 0, others: 0, shifted: false, better_elsewhere: false, as_good_elsewhere: false, as_long: was.rows.len() == now.rows.len(), bar };
        for (at, its) in read(known).filter(|(at, _)| *at != of) {
            let there = row(&now.rows, at).map(|there| same_item(there, its));
            found.same += usize::from(there == Some(true) && alone(its));
            found.others += usize::from(there == Some(false));
            found.shifted |= there != Some(true) && alone(its) && read(&now.rows).any(|(_, one)| same_item(one, its));
        }
        let here = fits(known, &now.rows, 0);
        let elsewhere = ways(known, &now.rows).filter(|down| *down != 0).map(|down| fits(known, &now.rows, down)).max();
        found.better_elsewhere = elsewhere.is_some_and(|elsewhere| elsewhere > here);
        found.as_good_elsewhere = elsewhere.is_some_and(|elsewhere| elsewhere >= here);
        found
    }

    fn bar_moved(&self) -> bool {
        self.bar.is_some_and(Ordering::is_ne)
    }

    /// Something shows that the list has not moved, and nothing speaks against it.
    fn still(&self) -> bool {
        (self.same > 0 || self.bar == Some(Ordering::Equal)) && self.others == 0 && !self.shifted && self.as_long && !self.moved()
    }

    /// The list has surely moved. One row alone that reads something else can be misread, and one that reads the same can be an equal one that came from out
    /// of sight. The scroll bar's thumb is the surest sign.
    fn moved(&self) -> bool {
        self.better_elsewhere || self.bar_moved() || self.same == 0 && (self.others > 1 || self.shifted)
    }
}

/// How well the list fits what is read, had every row moved so many places down: the rows that fit, less those that do not.
fn fits(known: &[Option<PlayerShopRow>], now: &[Option<PlayerShopRow>], down: isize) -> isize {
    let one = |(at, its): (usize, &PlayerShopRow)| Some(if same_item(row(now, at.checked_add_signed(down)?)?, its) { 1 } else { -1 });
    read(known).filter_map(one).sum()
}

/// All ways in which some row of the list as it was can still be in sight: so many places down, or up where it is below 0.
fn ways(known: &[Option<PlayerShopRow>], now: &[Option<PlayerShopRow>]) -> impl Iterator<Item = isize> {
    1 - known.len().cast_signed()..now.len().cast_signed()
}

impl Shop {
    fn new(read_at: f64, shop: &PlayerShop, area: &ReadArea, before: Option<&Self>) -> Self {
        let mut known = shop.rows.clone();
        if let Some(before) = before.filter(|before| !before.left && !before.another(shop)) {
            for (at, its) in known.iter_mut().enumerate().filter(|(_, its)| its.is_none()) {
                *its = row(&before.known, at).filter(|_| Beside::of(at, &before.shop, &before.known, shop).still()).cloned();
            }
        }
        let mut places = vec![Place::NEW; shop.rows.len()];
        if let Some(before) = before.filter(|before| !before.another(shop)) {
            // A plugin can draw a label beside a row that this look did not read, by what it remembers of the looks. It does not know what the pictures between
            // them read there
            for (at, place) in places.iter_mut().enumerate().filter(|(at, _)| row(&shop.rows, *at).is_none()) {
                let replaced = before.places.get(at).is_some_and(|was| was.replaced) && !Beside::of(at, &before.shop, &before.known, shop).moved();
                (place.shown, place.replaced) = (!replaced, replaced);
            }
        }
        Self { read_at, area: area.clone(), places, known, shop: shop.clone(), left: false, later: 0 }
    }

    /// Whether this is surely another shop.
    fn another(&self, now: &PlayerShop) -> bool {
        let differ = |was: &Option<String>, now: &Option<String>| was.as_ref().zip(now.as_ref()).is_some_and(|(was, now)| was != now);
        differ(&self.shop.seller, &now.seller) || differ(&self.shop.title, &now.title)
    }

    fn follow(&mut self, now: Option<(&PlayerShop, &ReadArea)>) {
        let Some((now, area)) = now else {
            self.left = true;
            self.places.iter_mut().for_each(|place| place.follow(Found::Unsure, None));
            return;
        };
        let window = window_moved(&self.area, area);
        // Once no shop or another one was seen, only its seller's name tells that it is this one again
        let another = self.another(now);
        self.left |= another;
        let sure = !self.left || self.shop.seller.is_some() && self.shop.seller == now.seller;
        let all = window.is_some() && sure && !another;
        let found: Vec<Found> = (0..self.places.len()).map(|at| if all { self.find(at, now) } else { Found::Elsewhere }).collect();
        for (place, found) in self.places.iter_mut().zip(found) {
            place.follow(found, window);
        }
    }

    /// Whether the picture reads just as the look did, also in what does not read. The plugin would draw the same from it, so without this a label that it
    /// draws beside a covered row would go and come with each look. Where nothing read at all, that holds for this look and the next: from then on the plugin
    /// has drawn anew, or says nothing.
    fn reads_as_then(&self, now: &PlayerShop) -> bool {
        let same = |(was, now): (&Option<PlayerShopRow>, &Option<PlayerShopRow>)| match (was, now) {
            (Some(was), Some(now)) => same_row(was, now),
            (None, None) => true,
            _ => false,
        };
        let blind = self.shop.scroll_position.is_none() && self.shop.rows.iter().all(Option::is_none);
        !(blind && self.later > 1) && self.shop.rows.len() == now.rows.len() && self.shop.scroll_position == now.scroll_position && self.shop.rows.iter().zip(&now.rows).all(same)
    }

    /// Where the row is now that stood at this place.
    fn find(&self, at: usize, now: &PlayerShop) -> Found {
        if self.reads_as_then(now) {
            return if row(&now.rows, at).is_some() { Found::At((0, 0)) } else { Found::AsThen };
        }
        let beside = Beside::of(at, &self.shop, &self.known, now);
        let there = row(&now.rows, at);
        let nothing_beside = beside.same == 0 && beside.bar != Some(Ordering::Equal);
        let Some(its) = row(&self.known, at) else {
            // Nobody knows what the row was, so nothing that reads there now can speak for it
            return match there {
                _ if beside.moved() => Found::Elsewhere,
                None if beside.still() => Found::Still,
                Some(_) if beside.others > 0 => Found::Elsewhere,
                _ => Found::Unsure,
            };
        };
        let equal = |other: usize| row(&self.known, other).is_some_and(|other| same_row(other, its));
        let has_equal = (0..self.known.len()).any(|other| other != at && equal(other));
        if there.is_some_and(|there| same_row(there, its)) {
            return if beside.moved() {
                Found::Elsewhere // its equal, which stood elsewhere before
            } else if nothing_beside && (beside.others > 0 || has_equal) || beside.others > 0 && (beside.as_good_elsewhere || !beside.as_long) {
                Found::Unsure // it can be its equal
            } else {
                Found::At((0, 0))
            };
        }
        // Where the list has not moved, an equal row that stood there before is no sign of this one
        let seen: Vec<usize> = read(&now.rows).filter(|(other, one)| *other != at && same_row(one, its) && (beside.moved() || !equal(*other))).map(|(other, _)| other).collect();
        if let [to] = seen[..]
            && !has_equal
            && let Some(moved) = self.went(at, to, now, &beside)
        {
            return Found::At(moved);
        }
        if !seen.is_empty() || beside.moved() {
            return Found::Elsewhere;
        }
        match there {
            Some(_) if beside.others > 0 => Found::SurelyReplaced,
            Some(_) => Found::Replaced,
            None if beside.still() => Found::Still,
            None => Found::Unsure,
        }
    }

    /// How far the row went that stood at one place and reads at another one alone. None when it can be an equal one that was out of sight before: other rows
    /// must have gone the same way and none another, and the rows may fit no other way at all. The scroll bar alone does not do, since nobody knows how long the list is.
    fn went(&self, at: usize, to: usize, now: &PlayerShop, beside: &Beside) -> Option<Moved> {
        let down = to.checked_signed_diff(at)?;
        // With the thumb further down, the rows stand higher
        let by_bar = beside.bar.filter(|bar| bar.is_ne()).map(|bar| bar.is_gt() == (down < 0));
        // How many rows fit when all go this way, if none speaks against it
        let agreed = |down: isize| {
            let read_there = read(&self.known).filter(|(at, _)| at.checked_add_signed(down).is_some_and(|there| row(&now.rows, there).is_some())).count();
            Some(read_there).filter(|read_there| fits(&self.known, &now.rows, down) == read_there.cast_signed())
        };
        let other_way = || ways(&self.known, &now.rows).any(|other| other != down && agreed(other).is_some_and(|agreed| agreed > 0));
        if agreed(down).is_none_or(|agreed| agreed < AGREED) || by_bar == Some(false) || other_way() {
            return None;
        }
        let place = |rows: &[Option<PlayerShopRow>], at: usize| row(rows, at)?.place;
        let (was, is) = (place(&self.known, at)?, place(&now.rows, to)?);
        Some(((is.0 - was.0) * self.area.scale, (is.1 - was.1) * self.area.scale))
    }
}

impl Described {
    /// `shop`: the player's shop that the same picture shows.
    fn follow(&mut self, now: Option<(&Description, &ReadArea)>, shop: Option<(&PlayerShop, &ReadArea)>) {
        let Some((now, area)) = now else { return self.place.follow(Found::Unsure, None) };
        let window = window_moved(&self.area, area);
        let mut found = if window.is_some() { self.find(now) } else { Found::Elsewhere };
        if let (Found::At(within), Some(window)) = (found, window)
            && self.can_be_of_another_row((window.0 + within.0, window.1 + within.1), shop)
        {
            found = Found::Elsewhere;
        }
        self.place.follow(found, window);
    }

    /// Whether the mouse can have come to another row, whose piece reads just the same but has another price: the box, which moved so far, moved against the
    /// shop's window, or the list moved under it, and the shop has such a row. Where the shop does not read now, its window counts as unmoved.
    fn can_be_of_another_row(&self, moved: Moved, shop: Option<(&PlayerShop, &ReadArea)>) -> bool {
        let Some((area, rows, scrolled)) = &self.beside else { return false };
        let with_the_window = moved == shop.map_or((0, 0), |(_, now)| (now.x - area.x, now.y - area.y));
        let list_moved = scrolled.zip(shop.and_then(|(shop, _)| shop.scroll_position)).is_some_and(|(was, now)| was != now);
        let mut prices = read(rows).filter(|(_, row)| row.name == self.description.name).map(|(_, row)| (row.price, row.per_bundle));
        let first = prices.next();
        (!with_the_window || list_moved) && prices.any(|other| Some(other) != first)
    }

    fn find(&self, now: &Description) -> Found {
        let was = &self.description;
        if (&was.name, was.improved, &was.gender, was.id) != (&now.name, now.improved, &now.gender, now.id) {
            return Found::Elsewhere;
        }
        match (&was.equipment, &now.equipment) {
            (Some(was), Some(now)) if was != now => return Found::Elsewhere, // two pieces of one name
            // A part of it did not read in one of the two, so nobody can tell
            (Some(_), None) | (None, Some(_)) => return Found::Unsure,
            _ => {}
        }
        match (was.place, now.place) {
            (Some(was), Some(now)) => Found::At(((now.0 - was.0) * self.area.scale, (now.1 - was.1) * self.area.scale)),
            _ => Found::Elsewhere,
        }
    }
}
