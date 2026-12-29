//! Learns items while playing: records each new one once, and which picture belongs to which name. Follows `leafpeek/engine/learning.py`.
//!
//! Readers remember nothing, so they cannot learn. This sees each picture after them, and adds what it learned to the inventory they read. Nothing is
//! learned from a browser's pictures; `name_learned` names items in them by what was learned from the game's own, and `Pointing` the one under the mouse
//! by its description.

use std::borrow::Cow;
use std::cell::{Cell, OnceCell};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet, VecDeque};
use std::sync::Arc;

use picture::{Area, LetterSet, Mask, Pixels, View, any};
use reader::analysis::{NOT_LOOKED_FOR, corner as corner_of, interface};
use reader::descriptions::{has_makers_line, hovered_points};
use reader::inventory::{InventoryWindow, called, nearest, under_hand, unnamed};
use reader::panels::{Context, Fault, Panel};
use reader::tables::item_pictures::{EMPTY, FINGERPRINT, Fingerprint, SIZE, cooled_alike};
use reader::tables::{items, straight};
use reader::{pointer, slots};
use types::{Data, Description, EquipmentNumbers, Event, Inventory, ReadArea, Reading, Shop, ShopItem, Slot, Value, Word};

use crate::resting::{Named, Resting};
use crate::seen::{LearnedPictures, NewItem, SeenItems};

/// Pictures of the game in which an item must look the same.
const OFTEN: u32 = 3;
/// Where a description shows the item at double size, below one to three lines: so far down and right.
const LARGE: [(i64, i64); 6] = [(20, 4), (20, 5), (39, 4), (39, 5), (59, 4), (59, 5)];
/// Looks at each description, of which the last ones are kept, since the mouse may cover the picture in one.
const LOOKS: usize = 3;
/// The fewest pixels that say which item it is.
const SOLID: usize = 40;
/// The fewest of an item's own pixels that the hand must leave in sight, to say that nothing else lies over its slot (`only_the_hand_over`).
const FREE: usize = 12;
/// Pictures of the game in which a description must have the same name.
const TWICE: u32 = 2;
/// Scrolls for equipment share their pictures.
const SHARED: &str = "Scroll: ";
/// The smallest share of each side of a slot's frame that must still be the frame's colour, black or a shadow when an item's own colours reach over it.
/// Python's file says how it was measured.
const HALF: f64 = 0.5;
/// The part of a slot by which items are told apart, and 2 pixels round it, into which a browser blurs the hand's outline.
const TOLD_APART: Area = Area { top: 0, left: 10, height: 20, width: 22 };

pub type Readings = BTreeMap<&'static str, Reading>;
pub type Areas = BTreeMap<&'static str, ReadArea>;
/// The place of a slot in the window, and the name that a description gives it.
pub(crate) type Pointed = ((i64, i64), String);
/// What a description shows at each place where the item's picture can be, halved.
type Looks = Vec<Pixels>;

pub(crate) fn at(value: i64) -> usize {
    usize::try_from(value).unwrap_or(0)
}

fn slot_area(x: i64, y: i64) -> Area {
    Area { top: at(y), left: at(x), height: SIZE, width: SIZE }
}

/// Where the slot is in the window.
fn place(slot: &Slot) -> (i64, i64) {
    slot.place.map_or((0, 0), |(x, y, ..)| (x, y))
}

/// The inventory's window, and where the pointer's hand is over it, which is searched for when it is first asked for.
struct Window<'a> {
    view: View<'a>,
    search: Box<dyn Fn() -> Result<Option<Mask>, Fault> + 'a>,
    found: OnceCell<Option<Mask>>,
    browser: bool,
    letters: LetterSet,
}

impl<'a> Window<'a> {
    fn hand(&self) -> Result<Option<View<'_, 1>>, Fault> {
        if self.found.get().is_none() {
            let _ = self.found.set((self.search)()?);
        }
        Ok(self.found.get().and_then(Option::as_ref).map(Pixels::view))
    }

    /// The hand's mask over the slot.
    fn hand_over(&self, (x, y): (i64, i64)) -> Result<Option<View<'_, 1>>, Fault> {
        Ok(self.hand()?.map(|over| over.cut(slot_area(x, y))))
    }

    fn slot(&self, (x, y): (i64, i64)) -> View<'a> {
        self.view.cut(slot_area(x, y))
    }

    fn count(&self, picture: View, cooldown: bool, at: (i64, i64)) -> Result<Option<i64>, Fault> {
        Ok(slots::count(picture, 0, cooldown, self.hand_over(at)?, self.letters, self.browser))
    }

    fn unnamed(&self, (x, y): (i64, i64)) -> Result<Slot, Fault> {
        Ok(unnamed(self.view, at(x), at(y), self.hand()?, self.browser))
    }
}

pub(crate) fn hand_in(whole: View, window: Area, browser: bool, letters: LetterSet) -> Result<Option<Mask>, Fault> {
    let context = Context { browser, letters, whole, start: None, kept: None, pointer: &Cell::new(None), refused: &Cell::new(None), shop: &Cell::default() };
    pointer::hand_dragging_alone(whole, window, pointer::BESIDE, 0, &context)
}

/// The size of the inventory's window, as its reader is given it.
fn window_size() -> (usize, usize) {
    let area = InventoryWindow.readers().iter().map(|reader| reader.area()).next();
    area.map_or((0, 0), |area| (at(area.y + area.height), at(area.x + area.width)))
}

/// The inventory's window in the game's own picture, from its corner; a slot's place is from the same corner. Python reads the counts here with a Mac's
/// letters, whatever computer the picture is from. Follows `_window`.
fn own_window<'a>(pixels: &'a Pixels, corner: (i64, i64)) -> Window<'a> {
    let (height, width) = window_size();
    let view = pixels.view().cut(Area { top: at(corner.1), left: at(corner.0), height, width });
    let search = move || hand_in(pixels.view(), view.area(), false, LetterSet::Crossover);
    Window { view, search: Box::new(search), found: OnceCell::new(), browser: false, letters: LetterSet::Crossover }
}

/// The inventory's window in a browser's picture, at the interface's size. Only the window's part of the picture is made smaller. Follows `_sent_window`.
fn sent_window<'a>(part: &'a Pixels, pixels: &'a Pixels, area: &'a ReadArea, letters: LetterSet) -> Window<'a> {
    let search = move || {
        let beside = (pointer::BESIDE.0 as i64, pointer::BESIDE.1 as i64);
        let before = beside.0.min((area.x - area.across).div_euclid(area.scale)); // whole blocks, so that the window's own pixels stay as they are
        let left = area.x - before * area.scale;
        let wider = cut_smaller(pixels, area, left, area.x + area.width + beside.1 * area.scale - left);
        hand_in(wider.view(), Area { top: 0, left: at(before), height: part.height(), width: part.width() }, true, letters)
    };
    Window { view: part.view(), search: Box::new(search), found: OnceCell::new(), browser: true, letters }
}

/// The area's rows of the picture in these columns, at the interface's size.
fn cut_smaller(pixels: &Pixels, area: &ReadArea, left: i64, width: i64) -> Pixels {
    let part = pixels.view().cut(Area { top: at(area.y), left: at(left), height: at(area.height), width: at(width) }).copied();
    match interface(&part, &ReadArea { down: 0, across: 0, ..*area }) {
        Cow::Owned(smaller) => smaller,
        Cow::Borrowed(_) => part,
    }
}

fn inventory_in(readings: &Readings) -> Option<&Inventory> {
    if let Some(Value::Inventory(value)) = readings.get("inventory")?.value.as_ref() { Some(value) } else { None }
}

fn numbers_in(readings: &Readings) -> Option<&[EquipmentNumbers]> {
    if let Some(Value::EquipmentNumbers(value)) = readings.get("equipment_numbers")?.value.as_ref() { Some(value) } else { None }
}

fn descriptions_in(readings: &Readings) -> Option<&[Description]> {
    if let Some(Value::Descriptions(value)) = readings.get("descriptions")?.value.as_ref() { Some(value) } else { None }
}

fn shop_in(readings: &Readings) -> Option<&Shop> {
    if let Some(Value::Shop(value)) = readings.get("shop")?.value.as_ref() { Some(value) } else { None }
}

fn read(value: Inventory) -> Reading {
    Reading::of(Value::Inventory(value))
}

/// Learns from the game's own pictures. Follows `Learner`.
pub struct Learner {
    pub seen: SeenItems,
    /// How often each picture was seen, with its name if one was beside it.
    times: HashMap<(Fingerprint, Option<String>), u32>,
    /// How often each description's name was seen.
    described: HashMap<String, u32>,
    /// What descriptions showed, by name, in the order in which the names came.
    large: Vec<(String, VecDeque<Looks>)>,
    /// Names whose picture was found.
    matched: HashSet<String>,
    /// How often each picture was seen with its slot's whole frame.
    whole: HashMap<Fingerprint, u32>,
    /// What each slot of the open tab showed when nothing covered it, by tab and place.
    plain: HashMap<(Option<Word>, (i64, i64)), Pixels>,
    /// The slot under the mouse in the last picture, and its description's name.
    pointed: Option<Pointed>,
    /// The tab, the slot as its reader gave it, and the name that `complete` gave it by its description in the last picture.
    given: Option<(Option<Word>, Slot, String)>,
    /// What the last looks say of a mouse at rest over the inventory's list.
    resting: Resting,
}

impl Learner {
    pub fn new(seen: SeenItems) -> Self {
        Self {
            seen,
            times: HashMap::new(),
            described: HashMap::new(),
            large: Vec::new(),
            matched: HashSet::new(),
            whole: HashMap::new(),
            plain: HashMap::new(),
            pointed: None,
            given: None,
            resting: Resting::default(),
        }
    }

    /// The inventory with the names that were learned, when it is to take the place of the one read, and what is new. Pictures from a browser's screen
    /// sharing are left alone: their colours are near the game's, never exact. `again`: the picture is the last one, sent again. Follows `complete`.
    pub fn complete(&mut self, whole: &Arc<Pixels>, readings: &Readings, areas: &Areas, again: bool) -> Result<(Option<Reading>, Vec<NewItem>), Fault> {
        let mut new = Vec::new();
        let before = self.pointed.take(); // so a picture without a description ends what the one before said
        self.given = None;
        let mut resting = std::mem::take(&mut self.resting); // so a picture without the inventory ends what was seen of its list
        let Some(first) = areas.values().next().filter(|_| !areas.values().any(|area| area.browser)) else { return Ok((None, new)) };
        let place_of = |name| areas.get(name).map(corner_of);
        let inventory = place_of("inventory").zip(inventory_in(readings));
        let shop = place_of("shop").zip(shop_in(readings));
        if inventory.is_none() && shop.is_none() {
            return Ok((None, new)); // skills have descriptions too
        }
        let descriptions = place_of("descriptions").zip(descriptions_in(readings));
        let pixels = &*interface(whole, first); // every area of one picture has the same scale and block start
        // With the mouse on an item, a description covers a part of it. In a picture sent in parts the reason is never `not_open`, since one could be
        // open where nothing was sent: so items' pictures are learned from whole pictures only.
        let free = readings.get("descriptions").is_none_or(|reading| reading.reason == "not_open");
        if let Some((corner, value)) = descriptions {
            self.descriptions(pixels, corner, value, &mut new)?;
        }
        if let Some((corner, value)) = shop {
            self.shop(pixels, corner, value, free, &mut new);
        }
        let Some((corner, value)) = inventory else { return Ok((None, new)) };
        let window = own_window(pixels, corner);
        let mut look = |boxes, mouse| resting.see((whole, pixels), (corner, &value.tab), boxes, mouse, again);
        let mut pointed = None;
        if let Some((its, described)) = descriptions {
            look(named_places(its, described), by_the_hand(pixels, readings, (its, described), corner))?;
            self.resting = resting;
            pointed = self.under_mouse(pixels, (its, described), (corner, value), &window, before)?;
        } else {
            if free {
                look(Vec::new(), None)?;
            } else {
                resting.stir(); // a description that does not read: the list of the next one that does is compared with the picture before this one
            }
            self.resting = resting;
        }
        let slot = |(at, name): &Pointed| Some((value.tab.clone(), value.slots.iter().find(|slot| place(slot) == *at)?.clone(), name.clone()));
        let given = pointed.as_ref().and_then(slot);
        let named = self.inventory(pixels, corner, value, &window, free, pointed)?;
        self.given = given;
        Ok((Some(read(named)), new))
    }

    /// The inventory of a picture between two looks with the names that were learned before, when it is to take the place of the one read. Nothing is learned
    /// from it. The item under the mouse keeps the name that the last look gave it by its description, while its slot reads the same.
    pub fn known(&self, pixels: &Pixels, readings: &Readings, areas: &Areas) -> Result<Option<Reading>, Fault> {
        let Some(first) = areas.values().next().filter(|_| !areas.values().any(|area| area.browser)) else { return Ok(None) };
        let Some((corner, value)) = areas.get("inventory").map(corner_of).zip(inventory_in(readings)) else { return Ok(None) };
        let pixels = &*interface(pixels, first);
        let (window, doubted, tab) = (own_window(pixels, corner), self.seen.doubted(), value.tab.as_deref());
        let named = |slot: &Slot| {
            let its = place(slot);
            let picture = pixels.view().cut(slot_area(corner.0 + its.0, corner.1 + its.1));
            let same = |(tab, given, _): &&(Option<Word>, Slot, String)| *tab == value.tab && place(given) == its && given == slot;
            if let Some((.., name)) = self.given.as_ref().filter(same) {
                return described(slot, name, tab, picture, &window);
            }
            let slot = if in_doubt(slot, &doubted) { window.unnamed(its)? } else { slot.clone() };
            if slot.name.is_none() && !slot.empty { self.named(picture, slot, tab, &window) } else { Ok(slot) }
        };
        let slots = value.slots.iter().map(named).collect::<Result<_, _>>()?;
        Ok(Some(read(Inventory { slots, ..value.clone() })))
    }

    /// The place of the slot under the mouse and the name that its description gives it, when both are certain: the description shows that slot's
    /// picture, it could belong to no other slot, and the picture before said the same. While the hand hides another slot under one of the two points, the
    /// item can have come to that one, and the one that fits only look like it. Then, and where both fit, only the hand says which one it is, while it
    /// rests (`Resting`).
    fn under_mouse(
        &mut self,
        pixels: &Pixels,
        (its, described): ((i64, i64), &[Description]),
        (corner, value): ((i64, i64), &Inventory),
        window: &Window,
        before: Option<Pointed>,
    ) -> Result<Option<Pointed>, Fault> {
        let item = described.first().ok_or(Fault("there is no description of the item under the mouse"))?;
        let Some(points) = item.place.map(hovered_points).filter(|_| !item.at_edge) else { return Ok(None) };
        let Some(large) = large(pixels, its, item)? else { return Ok(None) };
        let points = points.map(|(x, y)| (its.0 + x - corner.0, its.1 + y - corner.1));
        let (mut found, mut doubt) = (Vec::new(), false);
        for slot in under(&points, value) {
            let at = place(slot);
            if slot.empty {
                continue;
            }
            let now = pixels.view().cut(slot_area(corner.0 + at.0, corner.1 + at.1));
            let kept = self.plain.get(&(value.tab.clone(), at)).map(Pixels::view); // the hand may cover it now
            let whole = |shown: &View| (shown.height(), shown.width()) == (SIZE, SIZE);
            let shows = |shown: &View| whole(shown) && shows(std::iter::once(&large), *shown);
            match [Some(now), kept].into_iter().flatten().find(shows) {
                Some(shown) => found.push((at, shown, kept.filter(shows))),
                None => doubt = doubt || names_beside_the_hand(slot, window, true)?.is_none(),
            }
        }
        if doubt || found.len() > 1 {
            // Nothing is learned here. The picture kept from before can be another item's, which lay there until this one came under the hand.
            let Some(mouse) = self.resting.mouse() else { return Ok(None) };
            let hand = window.hand()?;
            let its = found.iter().find(|(at, ..)| slot_holds(*at, mouse));
            let its = its.filter(|(at, _, kept)| kept.is_some_and(|kept| only_the_hand_over(window.view, *at, kept, hand)));
            let pointed = its.map(|(at, ..)| (*at, item.name.clone()));
            return Ok(if self.resting.sure(&pointed) { pointed } else { None });
        }
        let [(place, shown, _)] = found[..] else { return Ok(None) };
        let shown = Fingerprint::of_slot(shown);
        let pointed = Some((place, item.name.clone()));
        self.pointed.clone_from(&pointed);
        if before != pointed {
            return Ok(None);
        }
        if !item.name.contains(SHARED) {
            self.seen.picture(shown, None, Some(&item.name), false);
        }
        Ok(pointed)
    }

    /// The new items that these events' messages name. Follows `gained`.
    pub fn gained(&mut self, events: &[Event]) -> Vec<NewItem> {
        let mut new = Vec::new();
        for event in events.iter().filter(|event| event.kind == "item_gained") {
            let text = |name| event.get(name).and_then(Data::text);
            let (Some(item), Some(category)) = (text("item"), text("category")) else { continue };
            if items::Category::named(category).and_then(|category| items::identify(item, category)).is_none() {
                self.name(item, Some(category), "message", &mut new);
            }
        }
        new
    }

    fn name(&mut self, name: &str, category: Option<&str>, seen_in: &'static str, new: &mut Vec<NewItem>) {
        if self.seen.add(name, category, seen_in) {
            new.push((name.to_owned(), category.map(str::to_owned), seen_in));
        }
    }

    fn often(&mut self, fingerprint: Fingerprint, name: Option<&str>) -> bool {
        let times = self.times.entry((fingerprint, name.map(str::to_owned))).or_default();
        *times += 1;
        *times == OFTEN
    }

    fn descriptions(&mut self, pixels: &Pixels, corner: (i64, i64), value: &[Description], new: &mut Vec<NewItem>) -> Result<(), Fault> {
        for item in value {
            let times = self.described.entry(item.name.clone()).or_default();
            if *times < TWICE {
                *times += 1; // the mouse can make a letter look like another for a moment
                if *times < TWICE {
                    continue;
                }
            }
            self.name(&item.name, item.equipment.as_ref().map(|_| "Equip"), "description", new);
            if self.matched.contains(&item.name) || item.name.contains(SHARED) {
                continue;
            }
            let Some(large) = large(pixels, corner, item)? else { continue };
            let same: Vec<_> = self.seen.pictures().filter(|(_, art)| shows(std::iter::once(&large), art.view())).map(|(fingerprint, _)| fingerprint).collect();
            match self.large.iter_mut().find(|(name, _)| *name == item.name) {
                Some((_, looks)) => {
                    if looks.len() == LOOKS {
                        looks.pop_front();
                    }
                    looks.push_back(large);
                }
                None => self.large.push((item.name.clone(), [large].into())),
            }
            if let [same] = same[..] {
                self.matched.insert(item.name.clone());
                self.seen.picture(same, None, Some(&item.name), false);
            }
        }
        Ok(())
    }

    fn shop(&mut self, pixels: &Pixels, corner: (i64, i64), value: &Shop, free: bool, new: &mut Vec<NewItem>) {
        let own_tab = value.own_tab.as_deref().map(capitalized);
        let sides: [(&[Option<ShopItem>], Option<&str>); 2] = [(&value.stock, None), (&value.own, own_tab.as_deref())];
        for (rows, category) in sides {
            for item in rows.iter().flatten() {
                self.name(&item.name, category, "shop", new);
                let its = item.place.map_or((0, 0), |(x, y, ..)| (x, y));
                let (x, y) = (corner.0 + its.0 + 2, corner.1 + its.1 + 2);
                if free && !item.name.ends_with("...") && !item.name.contains(SHARED) && framed(pixels, (x, y), EMPTY, false) {
                    let picture = pixels.view().cut(slot_area(x, y));
                    let fingerprint = Fingerprint::of_slot(picture);
                    if self.often(fingerprint, Some(&item.name)) {
                        self.seen.picture(fingerprint, Some(picture), Some(&item.name), false);
                    }
                }
            }
        }
    }

    /// With the names that were learned, and without those that turned out to be another item's too. Unknown pictures are recorded, but not told: they are
    /// told when their name is seen. `pointed`: what `under_mouse` found. Follows `_inventory`.
    fn inventory(&mut self, pixels: &Pixels, corner: (i64, i64), value: &Inventory, window: &Window, free: bool, pointed: Option<Pointed>) -> Result<Inventory, Fault> {
        let mut done = Vec::with_capacity(value.slots.len());
        let doubted = self.seen.doubted();
        if free {
            // What the hand hides now keeps the picture from before: the hand is often there before the description comes.
            let mut hidden = HashSet::new();
            for slot in &value.slots {
                if names_beside_the_hand(slot, window, false)?.is_none() {
                    hidden.insert((value.tab.clone(), place(slot)));
                }
            }
            self.plain.retain(|at, _| hidden.contains(at));
        }
        for slot in &value.slots {
            let its = place(slot);
            let at = (corner.0 + its.0, corner.1 + its.1);
            let picture = pixels.view().cut(slot_area(at.0, at.1));
            if free && !slot.empty {
                self.plain.entry((value.tab.clone(), its)).or_insert_with(|| picture.copied());
            }
            if let Some((_, name)) = pointed.as_ref().filter(|(place, _)| *place == its) {
                done.push(described(slot, name, value.tab.as_deref(), picture, window)?);
                continue;
            }
            let slot = if in_doubt(slot, &doubted) { window.unnamed(its)? } else { slot.clone() };
            done.push(if slot.name.is_none() && !slot.empty { self.unknown((pixels, at), picture, slot, value.tab.as_deref(), window, free)? } else { slot });
        }
        Ok(Inventory { slots: done, ..value.clone() })
    }

    /// One slot that has no name: named by what was learned, or recorded.
    fn unknown(&mut self, (pixels, at): (&Pixels, (i64, i64)), picture: View, slot: Slot, tab: Option<&str>, window: &Window, free: bool) -> Result<Slot, Fault> {
        let its = place(&slot);
        let fingerprint = Fingerprint::of_slot(picture);
        if slots::cooldown_top(picture, false).is_some() {
            return self.named(picture, slot, tab, window); // a cooldown's band, which moves: its picture is never kept
        }
        let whole = framed(pixels, at, slots::FRAME, true);
        if free && tab.is_some() && (whole || spilled(pixels, at, slots::FRAME, || near(window, its))?) {
            // A picture first kept through `spilled` may have a covered corner: the first picture seen OFTEN times with its whole frame takes its place,
            // so a corner's cover is never kept for good.
            let first = self.often(fingerprint, None);
            let seen_whole = whole && {
                let times = self.whole.entry(fingerprint).or_default();
                *times += 1;
                *times == OFTEN
            };
            if first || seen_whole {
                let shown: Vec<_> = self.large.iter().filter(|(name, looks)| !self.matched.contains(name) && shows(looks, picture)).map(|(name, _)| name.clone()).collect();
                let one = if let [one] = &shown[..] { Some(one.clone()) } else { None };
                self.seen.picture(fingerprint, Some(picture), one.as_deref(), !whole);
                self.matched.extend(one);
            }
        }
        self.named(picture, slot, tab, window)
    }

    /// One slot that has no name, with the name that was learned for its picture, if there is one. Nothing is learned here.
    fn named(&self, picture: View, slot: Slot, tab: Option<&str>, window: &Window) -> Result<Slot, Fault> {
        let its = place(&slot);
        if let Some(top) = slots::cooldown_top(picture, false) {
            let alike = self.seen.pictures().filter(|(_, art)| cooled_alike(picture, top, art.view()));
            let found: BTreeSet<Option<&str>> = alike.map(|(fingerprint, _)| self.seen.named(fingerprint)).collect();
            let one = if found.len() == 1 { found.first().copied().flatten().filter(|name| !name.is_empty()) } else { None };
            return Ok(match one {
                Some(name) => called(slot, name, tab, window.count(picture, slots::count_covered(Some(top)), its)?),
                None => slot,
            });
        }
        Ok(match self.seen.named(Fingerprint::of_slot(picture)).filter(|name| !name.is_empty()) {
            Some(name) => called(slot, name, tab, window.count(picture, false, its)?),
            None => slot,
        })
    }
}

/// Python's `str.capitalize`, for the words of a tab.
fn capitalized(word: &str) -> String {
    let mut letters = word.chars();
    letters.next().map_or_else(String::new, |first| first.to_uppercase().chain(letters.flat_map(char::to_lowercase)).collect())
}

/// Whether another item was seen to have this slot's picture.
fn in_doubt(slot: &Slot, doubted: &BTreeSet<&'static str>) -> bool {
    slot.name.iter().chain(&slot.could_be).any(|name| doubted.contains(name.as_str()))
}

/// The hand's mask over the slot and its frame of one pixel, cut off where the frame lies outside the window.
fn near<'a>(window: &'a Window, (x, y): (i64, i64)) -> Result<Option<View<'a, 1>>, Fault> {
    let (top, left, end) = (at((y - 1).max(0)), at((x - 1).max(0)), SIZE + 1);
    Ok(window.hand()?.map(|over| over.cut(Area { top, left, height: at(y) + end - top, width: at(x) + end - left })))
}

/// The slot with the name that the description of the item under the mouse gives it, also where other items have its picture. Follows `_pointed_at`.
fn pointed_at(slot: &Slot, name: &str, tab: Option<&str>, count: Option<i64>) -> Slot {
    let id = items::named(name, items::in_tab(tab)).and_then(items::Item::id).map(i64::from);
    Slot { name: Some(name.to_owned()), count, id, covered: None, could_be: Vec::new(), ..slot.clone() }
}

/// The slot under the mouse in the game's own picture, with the name that its description gives it.
fn described(slot: &Slot, name: &str, tab: Option<&str>, picture: View, window: &Window) -> Result<Slot, Fault> {
    if slot.name.as_deref() == Some(name) {
        return Ok(slot.clone());
    }
    let band = slots::count_covered(slots::cooldown_top(picture, false));
    Ok(pointed_at(slot, name, tab, window.count(picture, band, place(slot))?))
}

/// What a description shows at each place where the item's picture at double size can be, halved; None when all go over the picture's edge. Follows
/// `_large`.
fn large(pixels: &Pixels, corner: (i64, i64), item: &Description) -> Result<Option<Looks>, Fault> {
    let (x, y, ..) = item.place.ok_or(Fault("a description has no place"))?;
    let part = |(down, right): (i64, i64)| {
        let area = Area { top: at(corner.1 + y + down), left: at(corner.0 + x + right), height: 2 * SIZE, width: 2 * SIZE };
        picture::every_other(pixels.view().cut(area))
    };
    let parts: Looks = LARGE.into_iter().map(part).filter(|part| (part.height(), part.width()) == (SIZE, SIZE)).collect();
    Ok((!parts.is_empty()).then_some(parts))
}

/// The readings of a browser's picture with the inventory's items named by the pictures that come with LeafPeek and the learned ones compared together. A
/// learned picture can add its own name, or leave a slot unnamed that the others alone had named. It never makes one that comes with LeafPeek name a slot
/// that the reader left unnamed. None when the inventory stays as it was read. Follows `name_learned`.
pub fn name_learned(pixels: &Pixels, readings: &Readings, areas: &Areas, learned: &LearnedPictures, letters: LetterSet) -> Result<Option<Reading>, Fault> {
    let Some((area, value)) = areas.get("inventory").filter(|area| area.browser).zip(inventory_in(readings)) else { return Ok(None) };
    let part = cut_smaller(pixels, area, area.x, area.width);
    let window = sent_window(&part, pixels, area, letters);
    let start = (area.scale == 2).then_some((at(area.down), at(area.across)));
    let pictures = learned.pictures();
    let mut done = Vec::with_capacity(value.slots.len());
    for slot in &value.slots {
        let its = place(slot);
        if in_doubt(slot, learned.doubted()) {
            done.push(window.unnamed(its)?);
            continue;
        }
        let picture = window.slot(its);
        // One whose picture is exact is in no doubt.
        if slot.empty || slot.name.is_some() && items::pictured(Fingerprint::of_slot(picture)) == slot.name.as_deref() {
            done.push(slot.clone());
            continue;
        }
        let (found, top) = nearest(picture, &pictures, start);
        if found.as_ref().is_some_and(|(fingerprint, _)| items::shipped(*fingerprint)) {
            done.push(slot.clone()); // as the reader has it, which left it unnamed when the mouse covers it
            continue;
        }
        let name = found.filter(|(_, kept)| !under_hand(picture, kept.view())).and_then(|(fingerprint, _)| learned.named(fingerprint)).filter(|name| !name.is_empty());
        done.push(match name {
            Some(name) => called(window.unnamed(its)?, name, value.tab.as_deref(), window.count(picture, slots::count_covered(top), its)?),
            None if slot.name.is_some() || !slot.could_be.is_empty() => window.unnamed(its)?,
            None => slot.clone(),
        });
    }
    Ok(Some(read(Inventory { slots: done, ..value.clone() })))
}

/// The slots under these points, given from the window's corner.
fn under<'a>(points: &[(i64, i64)], value: &'a Inventory) -> impl Iterator<Item = &'a Slot> {
    value.slots.iter().filter(move |slot| points.iter().any(|point| slot_holds(place(slot), *point)))
}

/// Whether the slot at this place holds the point.
fn slot_holds((x, y): (i64, i64), (right, down): (i64, i64)) -> bool {
    let inside = |from: i64, point: i64| (from..from + SIZE as i64).contains(&point);
    inside(x, right) && inside(y, down)
}

/// The name that each description shows, and its place in the picture: the one of the item under the mouse first. Follows `_boxes`.
fn named_places(its: (i64, i64), described: &[Description]) -> Vec<Named> {
    described.iter().filter_map(|item| item.place.map(|(x, y, ..)| (item.name.clone(), (its.0 + x, its.1 + y)))).collect()
}

/// Where the mouse points, from the inventory's corner, when two things agree: the hand stands at one of the two places from which the first description can
/// hang, and the box has a line with the item's maker, or has none, as it must for that place. The box alone would not say whether it is a picture late, nor
/// the hand alone whether it has just moved up or down by as much as that line is high. Follows `_by_the_hand`, which knew the hand alone.
fn by_the_hand(pixels: &Pixels, readings: &Readings, (its, described): ((i64, i64), &[Description]), corner: (i64, i64)) -> Option<(i64, i64)> {
    let (mouse, place) = (numbers_in(readings)?.first()?.mouse?, described.first()?.place?);
    let [without, with] = hovered_points(place);
    if mouse != without && mouse != with {
        return None;
    }
    let line = has_makers_line(pixels.view(), (its.0 + place.0, its.1 + place.1))?;
    (line == (mouse == with)).then_some((its.0 + mouse.0 - corner.0, its.1 + mouse.1 - corner.1))
}

/// Whether the slot still shows, wherever the hand leaves it free, what it showed before the hand came (`kept`), and the item itself at `FREE` pixels at
/// least. Another window can lie over the slot, and the description belong to an item in that one; it can have a pixel of the same colour by chance. Only the
/// part of the slot counts that the fingerprint covers. Follows `_only_the_hand_over`, which left the pixels beside the item out.
fn only_the_hand_over(window: View, (x, y): (i64, i64), kept: View, hand: Option<View<1>>) -> bool {
    let (left, top) = (at(x), at(y));
    let free = |row: usize, column: usize| !hand.is_some_and(|hand| hand.pixel(top + row, left + column).is_some_and(|[over]| over != 0));
    let same = |row: usize, column: usize| window.pixel(top + row, left + column) == kept.pixel(row, column);
    let Area { top: first, left: begin, height, width } = FINGERPRINT;
    let rows = first..first + height;
    rows.flat_map(|row| (begin..begin + width).map(move |column| (row, column))).all(|(row, column)| !free(row, column) || same(row, column))
        && solid(kept).filter(|(row, column, _)| free(*row, *column)).count() >= FREE
}

type Names = BTreeSet<String>;

/// The names that the slot's item can have, with straight apostrophes: none for an empty slot and for an item in plain view that is not known, and None
/// where the slot does not read. Follows `_names`.
fn names(slot: &Slot) -> Option<Names> {
    let written = |name: &String| straight(name);
    if let Some(name) = slot.name.as_ref().filter(|name| !name.is_empty()) {
        return Some([written(name)].into());
    }
    if !slot.could_be.is_empty() {
        return Some(slot.could_be.iter().map(written).collect());
    }
    (slot.empty || slot.covered == Some(false)).then(Names::new)
}

/// As `names`, where nothing but the pointer's hand can cover the slot: so one that is not known, and shows no hand, is another item than those LeafPeek
/// knows. `by_mask`: a slot of which the hand's mask leaves `TOLD_APART` free counts as in plain view too. Follows `_names_beside_the_hand`.
fn names_beside_the_hand(slot: &Slot, window: &Window, by_mask: bool) -> Result<Option<Names>, Fault> {
    if let Some(names) = names(slot) {
        return Ok(Some(names));
    }
    let its = place(slot);
    if slot.covered.is_none() {
        return Ok((!slots::hand_hides(window.slot(its), false, window.browser)).then(Names::new));
    }
    let over = if by_mask { window.hand_over(its)? } else { None };
    Ok(over.filter(|over| !any(over.cut(TOLD_APART))).map(|_| Names::new()))
}

/// Names the slot under the mouse in a browser's pictures, by its description, where its picture alone does not say which of several items it is.
/// `Learner` does this for the game's own pictures.
///
/// The hand lies over the item that it points at, often so much that the slot does not read. So what each slot showed when it last read is kept, while
/// the window stays open at the same tab. Follows `Pointing`.
#[derive(Default)]
pub struct Pointing {
    tab: Option<Word>,
    /// By the slot's place in the window: its names when it last read.
    read: HashMap<(i64, i64), Names>,
    /// The item under the mouse, and its reader's area's corner.
    described: Option<(Description, (i64, i64))>,
    /// What the last new picture said: the slot's place and the name.
    last: Option<Pointed>,
    /// Whether the new picture before it said the same.
    sure: bool,
}

impl Pointing {
    /// The inventory with the name of the slot under the mouse, from the second new picture on that gives it; None while it stays as it was read. `again`:
    /// the picture is the last one, sent again, and so no second look. Follows `name`.
    pub fn name(&mut self, pixels: &Pixels, readings: &Readings, areas: &Areas, again: bool, letters: LetterSet) -> Result<Option<Reading>, Fault> {
        if readings.get("inventory").is_some_and(|reading| reading.reason == NOT_LOOKED_FOR) {
            return Ok(None); // a part of a picture without it: it is as it was
        }
        let Some((area, value)) = areas.get("inventory").filter(|area| area.browser).zip(inventory_in(readings)) else {
            *self = Self::default();
            return Ok(None);
        };
        if value.tab != self.tab {
            *self = Self { tab: value.tab.clone(), ..Self::default() };
        }
        self.see(readings, areas)?;
        let part = cut_smaller(pixels, area, area.x, area.width);
        let window = sent_window(&part, pixels, area, letters);
        self.keep(value, &window)?;
        let found = self.slot(value, &window, corner_of(area))?;
        if !again {
            self.sure = found.is_some() && found == self.last;
            self.last.clone_from(&found);
        }
        let Some((at, name)) = found.filter(|found| self.sure && Some(found) == self.last.as_ref()) else { return Ok(None) };
        let named = value.slots.iter().map(|slot| if place(slot) == at { named(slot, &name, value.tab.as_deref(), &window) } else { Ok(slot.clone()) });
        Ok(Some(read(Inventory { slots: named.collect::<Result<_, _>>()?, ..value.clone() })))
    }

    fn keep(&mut self, value: &Inventory, window: &Window) -> Result<(), Fault> {
        let mut now = HashMap::new();
        for slot in &value.slots {
            // A description covers slots too.
            let its = if self.described.is_some() { names(slot) } else { names_beside_the_hand(slot, window, false)? };
            if let Some(its) = its {
                now.insert(place(slot), its);
            }
        }
        // Scrolled or sorted: a slot that is covered can be another too.
        if now.iter().filter(|(at, names)| self.read.get(at).is_some_and(|before| before != *names)).count() > 1 {
            self.read.clear();
        }
        self.read.extend(now);
        Ok(())
    }

    fn see(&mut self, readings: &Readings, areas: &Areas) -> Result<(), Fault> {
        if readings.get("descriptions").is_some_and(|reading| reading.reason == NOT_LOOKED_FOR) {
            return Ok(());
        }
        let shown = descriptions_in(readings).and_then(<[_]>::first).zip(areas.get("descriptions"));
        self.described = shown.map(|(item, area)| (item.clone(), corner_of(area))); // the item under the mouse comes first
        Ok(())
    }

    /// The place of the one slot that the description can be of, and the name it says. None while the hand hides a slot under one of the mouse's two
    /// points that did not show the item before. What a slot showed before says only that it can be the item, never that it is not. Follows `_slot`.
    fn slot(&self, value: &Inventory, window: &Window, corner: (i64, i64)) -> Result<Option<Pointed>, Fault> {
        let Some((item, its)) = self.described.as_ref().filter(|(item, _)| !item.at_edge) else { return Ok(None) };
        let Some(points) = item.place.map(hovered_points) else { return Ok(None) };
        let points = points.map(|(x, y)| (its.0 + x - corner.0, its.1 + y - corner.1));
        let name = straight(&item.name);
        let mut fits = Vec::new();
        for slot in under(&points, value) {
            if self.read.get(&place(slot)).is_some_and(|names| names.contains(&name)) {
                fits.push(place(slot));
            } else if names_beside_the_hand(slot, window, true)?.is_none() {
                return Ok(None);
            }
        }
        Ok(if let [one] = fits[..] { Some((one, item.name.clone())) } else { None })
    }
}

fn named(slot: &Slot, name: &str, tab: Option<&str>, window: &Window) -> Result<Slot, Fault> {
    if slot.name.is_some() || !slot.could_be.is_empty() {
        return Ok(pointed_at(slot, name, tab, slot.count));
    }
    let picture = window.slot(place(slot));
    let band = slots::count_covered(slots::cooldown_top(picture, true));
    Ok(pointed_at(slot, name, tab, window.count(picture, band, place(slot))?))
}

/// One side of a slot's frame: whether every pixel is the frame's colour, whether every one is that, black or a shadow, and the share that is.
struct Side {
    plain: bool,
    clear: bool,
    share: f64,
}

/// The sides of a slot's frame of one pixel (top, bottom, right and, with `left`, left); None when the slot is at the picture's edge. Follows `_sides`.
fn sides(pixels: &Pixels, (x, y): (i64, i64), colour: [u8; 3], left: bool) -> Option<Vec<Side>> {
    let end = SIZE as i64;
    if x < 1 || y < 1 || y + end >= pixels.height() as i64 || x + end >= pixels.width() as i64 {
        return None;
    }
    let across = |y| Area { top: at(y), left: at(x), height: 1, width: SIZE };
    let down = |x| Area { top: at(y), left: at(x), height: SIZE, width: 1 };
    let mut areas = vec![across(y - 1), across(y + end), down(x + end)];
    areas.extend(left.then(|| down(x - 1)));
    let side = |area| {
        let part: Vec<_> = pixels.view().cut(area).rows().flatten().copied().collect();
        let seen = part.iter().filter(|pixel| **pixel == colour || **pixel == [0; 3] || slots::is_shadow(**pixel, colour, 1.5)).count();
        Side { plain: part.iter().all(|pixel| *pixel == colour), clear: seen == part.len(), share: seen as f64 / part.len() as f64 }
    };
    Some(areas.into_iter().map(side).collect())
}

/// How many pixels of the slot and its frame have the hand's colours.
fn hand_on(pixels: &Pixels, (x, y): (i64, i64)) -> usize {
    slots::hand_pixels(pixels.view().cut(Area { top: at(y - 1), left: at(x - 1), height: SIZE + 2, width: SIZE + 2 }), false)
}

/// Whether the frame round a slot can be seen, so that nothing covers the item. In shops, the count is on its left side. Some items reach over the
/// frame: their black outline, and their shadow, are no cover. Follows `_framed`.
fn framed(pixels: &Pixels, at: (i64, i64), colour: [u8; 3], left: bool) -> bool {
    let Some(sides) = sides(pixels, at, colour, left) else { return false };
    sides.iter().all(|side| side.plain) || sides.iter().all(|side| side.clear) && hand_on(pixels, at) == 0
}

/// Whether an item's own colours reach over its slot's frame with nothing covering it, for a frame that `framed` refused: on each side at least `HALF`
/// still is the frame's, the hand found over the window touches neither the slot nor its frame, and they hold fewer than `slots::HIDES` pixels of the
/// hand's colours. Python works the hand's mask out before it asks, so a fault in that is one here too. Follows `_spilled`.
fn spilled<'a>(pixels: &Pixels, at: (i64, i64), colour: [u8; 3], near: impl FnOnce() -> Result<Option<View<'a, 1>>, Fault>) -> Result<bool, Fault> {
    let near = near()?;
    let Some(sides) = sides(pixels, at, colour, true) else { return Ok(false) };
    if sides.iter().all(|side| side.clear) || sides.iter().any(|side| side.share < HALF) || near.is_some_and(any) {
        return Ok(false);
    }
    Ok(hand_on(pixels, at) < slots::HIDES)
}

/// The item's own pixels, in the part that the fingerprint covers, each with its row and column. A see-through pixel, such as a soft edge or a shadow, is
/// left out, since in a description it darkens the description's own colour instead. Follows `_solid`.
fn solid<'a>(art: View<'a>) -> impl Iterator<Item = (usize, usize, [u8; 3])> + 'a {
    let rows = art.cut(FINGERPRINT).rows().enumerate();
    let all = rows.flat_map(|(row, pixels)| pixels.iter().enumerate().map(move |(column, pixel)| (row + FINGERPRINT.top, column + FINGERPRINT.left, *pixel)));
    all.filter(|(_, _, pixel)| *pixel != EMPTY && !slots::is_shadow(*pixel, EMPTY, 1.5))
}

/// Whether a description shows this item. Only the item's own pixels count, since the description is see-through. Follows `_shows`.
fn shows<'a>(looks: impl IntoIterator<Item = &'a Looks>, art: View) -> bool {
    let own: Vec<_> = solid(art).collect();
    let fits = |look: &Pixels| own.iter().all(|(row, column, pixel)| look.view().pixel(*row, *column) == Some(*pixel));
    own.len() >= SOLID && looks.into_iter().flatten().any(fits)
}
