//! Which item the game's window "To sell" is for. The window does not say it, so this follows the player's drag from the inventory, picture by picture: the
//! description that was open before, the item at the closed hand, and the slots it can have come from. Where these do not agree, or do not settle it, no item is
//! known: another item's prices would be worse than none. Python has no such rule. docs/design.md says why each part of it is needed.

use std::collections::BTreeSet;

use types::protocol::State;
use types::{DraggedItem, FromJson, Json};

use crate::checks::Check;
use crate::groups::{self, Group};
use crate::hovers::Numbers;
use crate::stacks::whole_stack;

/// Two pictures farther apart than these seconds say nothing of each other. In less time nobody puts one item down and brings another.
const APART: f64 = 0.6;
/// The only form of the hand that drags.
const DRAGS: &str = "closed";
/// The slots of the inventory that are in sight at once.
const SLOTS: i64 = 30;
/// The tab of equipment, in which each piece has a slot of its own, and that of cosmetic pieces.
const EQUIPMENT: &str = "equip";
const COSMETIC: &str = "deco";
/// A pixel of a slot's picture that is not the item's (`types::dragged_item`), and how many letters a pixel has.
const NOT_ITS_OWN: &[u8] = b"------";
const PIXEL: usize = 6;
/// How much blue, green and red count in brightness.
const LIGHT: [f64; 3] = [0.114, 0.587, 0.299];
/// From a browser: how far one item's picture in its description may be from the one in its slot, in the mean over its own pixels: in brightness, and then by how much the
/// one is bluer, greener and redder as a whole. One item was at most 2.1 off, and 5.4, 1.1 and 4.1. Brightness alone took a Speed Potion for a Sniper Potion, which are 1.8
/// off there, and 28 in blue.
const NEAR_LIGHT: f64 = 2.4;
const NEAR_COLOUR: [f64; 3] = [10.0, 3.0, 6.0];

/// The item that the window is for, as its description showed it.
#[derive(Debug, Clone, PartialEq)]
pub struct Item {
    pub name: String,
    /// The number behind its name, or 0.
    pub improved: i64,
    pub id: Option<i64>,
    pub numbers: Option<Numbers>,
    /// It is a piece of equipment or a whole stack, for which the game ticks the box "SELL IN A BUNDLE" itself, and of which one is sold.
    pub whole: bool,
    /// Whether two pictures in a row read this name. One alone can be misread.
    pub twice: bool,
}

impl Item {
    /// "Bazlud (+7)".
    pub fn title(&self) -> String {
        if self.improved == 0 { self.name.clone() } else { format!("{} (+{})", self.name, self.improved) }
    }

    /// Whether this is surely another item. What did not read says nothing.
    fn is_other(&self, other: &Self) -> bool {
        fn differ<T: PartialEq>(one: Option<&T>, other: Option<&T>) -> bool {
            one.zip(other).is_some_and(|(one, other)| one != other)
        }
        let numbers = |one: &Numbers, other: &Numbers| differ(one.stats.as_ref(), other.stats.as_ref()) || differ(one.slots.as_ref(), other.slots.as_ref());
        self.name != other.name || self.improved != other.improved || self.numbers.as_ref().zip(other.numbers.as_ref()).is_some_and(|(one, other)| numbers(one, other))
    }

    fn is_same(&self, other: &Self) -> bool {
        (&self.name, self.improved, self.id, &self.numbers) == (&other.name, other.improved, other.id, &other.numbers)
    }

    /// Its price group; None where its numbers did not read, and for an item that has none.
    pub fn group(&self) -> Option<Group> {
        let numbers = self.numbers.as_ref()?;
        let check = Check {
            name: self.name.clone(),
            id: self.id,
            price: 0,
            per_bundle: 1,
            stats: numbers.stats.clone()?,
            slots: numbers.slots?,
            improved: numbers.improved,
            gender: numbers.gender.clone(),
            type_shown: numbers.type_shown.clone(),
            read: 0.0,
            sold: false,
            ended: None,
            spot: None,
            sold_here: false,
        };
        groups::group_of(&self.name, &check)
    }
}

/// What one picture shows.
#[derive(Debug, Clone, Default)]
pub struct Picture {
    pub time: f64,
    /// Whether the window is open, and whether its box is ticked, None where that does not read.
    pub window: Option<Option<bool>>,
    /// A description is open, or may be.
    pub description: bool,
    /// The item of that description, where it reads.
    pub described: Option<Item>,
    /// The mouse is not where that description puts it, or nobody knows.
    pub elsewhere: bool,
    /// The description's box touches the picture's edge, or may. The game then moves it away from the mouse, so it can be of another moment than the hand.
    pub at_edge: bool,
    /// None where the inventory is not in sight.
    pub inventory: Option<DraggedItem>,
}

impl Picture {
    /// The newest picture; None while no picture arrives.
    pub fn of(state: &State) -> Option<Self> {
        let time = state.picture_time?;
        let now = |name: &str| state.values.get(name).filter(|value| value.visible && value.read_at >= time).map(|value| &value.value);
        let first = |name: &str| now(name).and_then(Json::list).and_then(<[Json]>::first);
        let inventory = now("dragged_item").and_then(DraggedItem::from_json);
        let numbers = first("equipment_numbers");
        // Taken as one at the edge unless both say that it is not
        let at_edge = [first("descriptions"), numbers].iter().any(|one| one.and_then(|one| one.get("at_edge")).and_then(Json::truth) != Some(false));
        // From a browser the numbers never say it, but the inventory does. At the picture's edge the box is not beside the mouse, and any hand counts, as there
        let at_description = inventory.as_ref().and_then(|inventory| inventory.at_description).is_some_and(|there| there || at_edge);
        let elsewhere = !at_description && numbers.and_then(|numbers| numbers.get("mouse")).is_none_or(|mouse| *mouse == Json::Null);
        let described = first("descriptions").and_then(|one| {
            let (name, id) = (one.get("name")?.text().filter(|name| !name.is_empty())?, one.get("id").and_then(Json::whole));
            let tab = inventory.as_ref().and_then(|inventory| inventory.tab.as_deref());
            let whole = matches!(tab, Some(EQUIPMENT | COSMETIC)) || whole_stack(id);
            let improved = one.get("improved").and_then(Json::whole).unwrap_or(0);
            Some(Item { name: name.to_owned(), improved, id, numbers: numbers.map(Numbers::of), whole, twice: false })
        });
        Some(Self {
            time,
            // One partly outside the picture has an area and no value
            window: state.areas.has("to_sell").then(|| now("to_sell").and_then(|value| value.get("bundle")).and_then(Json::truth)),
            description: numbers.is_some() || first("descriptions").is_some() || inventory.as_ref().is_some_and(|inventory| inventory.description),
            described,
            elsewhere,
            at_edge,
            inventory,
        })
    }
}

/// Whether the slot holds the item that the description showed: each pixel that is the item's own in the slot is the same there. `near`: from a browser, where they are only
/// alike as a whole.
pub fn same_item(described: &str, slot: &str, near: bool) -> bool {
    let (described, slot) = (described.as_bytes().as_chunks::<PIXEL>().0, slot.as_bytes().as_chunks::<PIXEL>().0);
    let mut own = described.iter().zip(slot).filter(|(_, pixel)| *pixel != NOT_ITS_OWN).peekable();
    let all_there = described.len() == slot.len() && own.peek().is_some();
    all_there && if near { alike(own) } else { own.all(|(one, other)| one == other) }
}

/// Whether these pixels, each in both pictures, are of one item, as far as a browser's pictures tell it.
fn alike<'a>(own: impl Iterator<Item = (&'a [u8; PIXEL], &'a [u8; PIXEL])>) -> bool {
    let (mut count, mut light, mut colour) = (0.0, 0.0, [0.0; 3]);
    for (one, other) in own {
        let (Some(one), Some(other)) = (colour_of(one), colour_of(other)) else { return false };
        let off = [one[0] - other[0], one[1] - other[1], one[2] - other[2]];
        count += 1.0;
        light += off.iter().zip(LIGHT).map(|(off, weight)| off * weight).sum::<f64>().abs();
        colour.iter_mut().zip(off).for_each(|(sum, off)| *sum += off);
    }
    light <= NEAR_LIGHT * count && colour.iter().zip(NEAR_COLOUR).all(|(sum, most)| sum.abs() <= most * count)
}

/// Blue, green and red of a written pixel.
fn colour_of(pixel: &[u8; PIXEL]) -> Option<[f64; 3]> {
    let [_, blue, green, red] = u32::from_str_radix(std::str::from_utf8(pixel).ok()?, 16).ok()?.to_be_bytes();
    Some([blue, green, red].map(f64::from))
}

/// A tab of the inventory and the part of it in sight.
type InSight = (Option<String>, Option<String>);

/// The item whose description was open last, while it can still be the one that is dragged.
#[derive(Debug, Clone)]
struct Note {
    item: Item,
    slot: i64,
    picture: String,
    view: Option<InSight>,
    /// The description was surely of the hand's moment: away from the picture's edge, or the same in two pictures in a row.
    sure: bool,
    /// From a browser. There a picture of the item is no proof that the description was of the hand's moment, so only one that is `sure` counts.
    near: bool,
    /// No picture of the drag was seen yet.
    first: bool,
    /// The first one showed the closed hand on the slot, after a description that was `sure`.
    seen: bool,
    /// The item at the hand can be this one, and the slot still showed it then.
    confirmed: bool,
    /// The other slots that the newest picture of the drag does not rule out.
    others: BTreeSet<i64>,
}

/// A description that can have been drawn already when the inventory was scrolled or its tab changed: any in the first picture that shows the change. The game can
/// draw it for another picture or two, over another item that looks the same. So it counts for nothing until it is gone in one picture, or surely has another item.
#[derive(Debug, Default)]
struct LeftOver {
    /// Which part of the inventory was in sight when that was last read.
    view: Option<InSight>,
    /// Whether the last picture had a description.
    stood: bool,
    /// The item of the description in sight, as last read.
    item: Option<Item>,
    /// The newest one is such a description.
    now: bool,
}

impl LeftOver {
    /// `view`: what is in sight, where that reads.
    fn follow(&mut self, view: Option<&InSight>, description: bool, item: Option<&Item>) {
        // Where nobody knows what was in sight before, only a description that stood there already is doubted
        let changed = view.is_some_and(|view| self.view.as_ref().map_or(self.stood, |before| before != view));
        let is_other = self.item.as_ref().zip(item).is_some_and(|(before, item)| before.is_other(item));
        self.now = description && (changed || self.now && !is_other);
        self.item = item.cloned().or(self.item.take()).filter(|_| description); // one that did not read may still be the last that did
        self.stood = description;
        self.view = view.cloned().or(self.view.take());
    }
}

/// Follows the pictures, each given once.
#[derive(Debug, Default)]
pub struct Following {
    before: Option<f64>,
    /// The name in the last picture, if a description read there.
    named: Option<String>,
    note: Option<Note>,
    /// What was last read of which part of the inventory is in sight.
    view: Option<InSight>,
    left_over: LeftOver,
    was_open: bool,
    item: Option<Item>,
}

impl Following {
    /// The item that the open window is for; None where that is not certain, and without a window.
    pub fn item(&self) -> Option<&Item> {
        self.item.as_ref().filter(|_| self.was_open)
    }

    /// Takes in the newest picture. One that was taken in before changes nothing.
    pub fn take(&mut self, picture: &Picture) {
        if self.before == Some(picture.time) {
            return;
        }
        if self.before.is_some_and(|before| (picture.time - before).abs() > APART) {
            // What makes the rule stricter stays
            *self = Self { left_over: std::mem::take(&mut self.left_over), ..Self::default() };
        }
        self.before = Some(picture.time);
        let Picture { window, description, described, elsewhere, at_edge, inventory, .. } = picture;
        let inventory = inventory.as_ref();
        let before = std::mem::replace(&mut self.named, described.as_ref().map(|item| item.name.clone()));
        let note = self.note.take();
        let view = inventory
            .filter(|inventory| window.is_none() && inventory.tab.is_some() && inventory.part.is_some())
            .map(|inventory| (inventory.tab.as_deref().map(str::to_owned), inventory.part.clone()));
        self.left_over.follow(view.as_ref(), *description, described.as_ref());
        self.view = view.or(self.view.take());
        if let Some(ticked) = *window {
            if !self.was_open {
                self.item = note.and_then(|note| note.known(ticked));
            } else if inventory.is_some_and(|inventory| inventory.hand.as_deref() == Some(DRAGS) && (!inventory.fits.is_empty() || *description || inventory.mouse.is_some())) {
                // Something is dragged, so by the next picture this can be another window. While a description still stands no slot is tried, and a hand that is still on the
                // slot covers it, but then something was just picked up. A closed hand anywhere else is a click, as on the window's own buttons
                self.item = None;
            }
        } else if *description {
            let counts = !elsewhere && !self.left_over.now;
            let noted = described.as_ref().filter(|_| counts).zip(inventory).and_then(|(item, inventory)| {
                let item = Item { twice: before.as_ref() == Some(&item.name), ..item.clone() };
                let slot = inventory.mouse?;
                let again = note.as_ref().is_some_and(|last| last.first && last.slot == slot && last.item.is_same(&item));
                Some(Note {
                    item,
                    slot,
                    picture: inventory.described.clone()?,
                    view: self.view.clone(),
                    sure: again || !at_edge,
                    near: inventory.near,
                    first: true,
                    seen: false,
                    confirmed: false,
                    others: (0..SLOTS).collect(),
                })
            });
            self.note = noted;
        } else {
            self.note = note.zip(inventory).and_then(|(note, inventory)| note.dragged(inventory));
        }
        self.was_open = window.is_some();
        if !self.was_open {
            self.item = None;
        }
    }
}

impl Note {
    /// The note after a picture without a description; None where this is not, or not surely, a drag of its item.
    fn dragged(mut self, now: &DraggedItem) -> Option<Self> {
        let view = (now.tab.as_deref().map(str::to_owned), now.part.clone());
        if now.hand.as_deref() != Some(DRAGS) || self.view != Some(view) {
            return None;
        }
        if now.unknown.contains(&self.slot) {
            self.seen |= self.first && self.sure && now.mouse == Some(self.slot);
        } else {
            let fitting = now.fits.iter().find(|fitting| fitting.slot == self.slot)?;
            if !same_item(&self.picture, &fitting.picture, self.near) {
                return None;
            }
            self.confirmed = true;
        }
        self.others = now.fits.iter().map(|fitting| fitting.slot).chain(now.unknown.iter().copied()).filter(|slot| *slot != self.slot).collect();
        self.first = false;
        Some(self)
    }

    /// The item, when the window opens with its box ticked or not.
    fn known(self, ticked: Option<bool>) -> Option<Item> {
        let certain = self.confirmed && (self.sure || !self.near) && (self.seen || self.others.is_empty());
        (certain && ticked.is_none_or(|ticked| ticked == self.item.whole)).then_some(self.item)
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;
    use types::Fitting;

    /// Looks of items, as pictures of three pixels.
    const SCIMITAR: &str = "aaaaaabbbbbb------";
    const RED: &str = "111111222222------";
    const ORANGE: &str = "333333222222------";
    const EVERY: f64 = 0.25;

    fn item(name: &str, improved: i64, whole: bool) -> Item {
        Item { name: name.into(), improved, id: None, numbers: None, whole, twice: false }
    }

    fn inventory(tab: &str) -> DraggedItem {
        DraggedItem { hand: Some("open".into()), tab: Some(tab.to_owned().into()), part: Some("whole".into()), ..DraggedItem::default() }
    }

    fn shown(look: &str) -> String {
        look.replace("------", "e1dfd5")
    }

    /// The item's description, with the mouse on this slot. Scimitars are in the tab of equipment.
    fn described(name: &str, look: &str, slot: i64) -> Picture {
        let whole = look == SCIMITAR;
        let inventory = DraggedItem { mouse: Some(slot), description: true, described: Some(shown(look)), ..inventory(if whole { "equip" } else { "use" }) };
        Picture { description: true, described: Some(item(name, 0, whole)), inventory: Some(inventory), ..Picture::default() }
    }

    /// The closed hand on this slot, or on none.
    fn dragged(tab: &str, mouse: Option<i64>, fits: &[(i64, &str)], unknown: &[i64]) -> Picture {
        let fits = fits.iter().map(|(slot, look)| Fitting { slot: *slot, picture: (*look).to_owned() }).collect();
        Picture { inventory: Some(DraggedItem { hand: Some(DRAGS.into()), mouse, fits, unknown: unknown.to_vec(), ..inventory(tab) }), ..Picture::default() }
    }

    fn window(ticked: Option<bool>) -> Picture {
        Picture { window: Some(ticked), inventory: Some(inventory("equip")), ..Picture::default() }
    }

    fn nothing() -> Picture {
        Picture { inventory: Some(inventory("equip")), ..Picture::default() }
    }

    /// The hand on the noted slot, which it covers with the ones beside it.
    fn on_slot(tab: &str) -> Picture {
        dragged(tab, Some(8), &[], &[7, 8, 9])
    }

    /// The item's name after each of these pictures, a quarter of a second apart.
    fn each(pictures: &[Picture]) -> Vec<Option<String>> {
        played(pictures, EVERY)
    }

    /// The same from a browser: each pixel of a description is a little off.
    fn from_a_browser(picture: &Picture) -> Picture {
        let mut picture = picture.clone();
        if let Some(inventory) = &mut picture.inventory {
            inventory.near = true;
            let off = |pixel: &[u8]| format!("{:06x}", u32::from_str_radix(std::str::from_utf8(pixel).unwrap(), 16).unwrap() ^ 0x0001_0201);
            inventory.described = inventory.described.take().map(|shown| shown.as_bytes().chunks(PIXEL).map(off).collect::<String>());
        }
        picture
    }

    /// In both kinds of pictures. From a browser it can be none where there is one else, but only with a description at the picture's edge.
    fn played(pictures: &[Picture], every: f64) -> Vec<Option<String>> {
        let exact = played_as_they_are(pictures, every);
        let near = played_as_they_are(&pictures.iter().map(from_a_browser).collect::<Vec<_>>(), every);
        let edge = pictures.iter().any(|one| one.at_edge);
        assert!(near.iter().zip(&exact).all(|(near, exact)| near == exact || edge && near.is_none()), "{near:?} from a browser, {exact:?} else");
        exact
    }

    fn played_as_they_are(pictures: &[Picture], every: f64) -> Vec<Option<String>> {
        let (mut following, mut time) = (Following::default(), 100.0);
        let mut take = |picture: &Picture| {
            time += every;
            following.take(&Picture { time, ..picture.clone() });
            following.item().map(Item::title)
        };
        pictures.iter().map(&mut take).collect()
    }

    fn last(pictures: &[Picture]) -> Option<String> {
        each(pictures).pop().unwrap()
    }

    fn a_drag() -> Vec<Picture> {
        vec![described("Scimitar", SCIMITAR, 8), on_slot("equip"), dragged("equip", None, &[(8, SCIMITAR)], &[]), window(Some(true)), window(Some(true))]
    }

    fn with(change: impl FnOnce(&mut Vec<Picture>)) -> Option<String> {
        let mut pictures = a_drag();
        change(&mut pictures);
        last(&pictures)
    }

    const FOUND: Option<&str> = Some("Scimitar");

    #[test]
    fn a_drag_names_its_item_while_the_window_is_open_and_a_new_window_needs_a_new_drag() {
        let mut pictures = a_drag();
        pictures.extend([nothing(), window(Some(true)), window(Some(true))]);
        assert_eq!(each(&pictures).iter().map(Option::as_deref).collect::<Vec<_>>(), [None, None, None, FOUND, FOUND, None, None, None]);
        // After a cancelled one, with another item
        let mut both = vec![described("Red Potion", RED, 3), dragged("use", None, &[(3, RED)], &[]), window(Some(false)), nothing()];
        both.extend(a_drag());
        assert_eq!(each(&both).iter().map(Option::as_deref).collect::<Vec<_>>(), [None, None, Some("Red Potion"), None, None, None, None, FOUND, FOUND]);
    }

    #[test]
    fn what_changes_between_the_description_and_the_drag_ends_it() {
        assert_eq!(with(|_| ()).as_deref(), FOUND);
        let other = |change: fn(&mut DraggedItem)| with(|all| all.iter_mut().skip(1).take(2).filter_map(|one| one.inventory.as_mut()).for_each(change));
        assert_eq!(other(|one| one.tab = Some("use".into())), None, "another tab");
        assert_eq!(other(|one| one.part = Some("40".into())), None, "scrolled");
        assert_eq!(other(|one| one.part = None), None, "nobody knows whether it was scrolled");
        assert_eq!(other(|one| one.fits.iter_mut().for_each(|fit| fit.picture = RED.into())), None, "sorted");
        assert_eq!(other(|one| (one.fits, one.unknown) = (Vec::new(), Vec::new())), None, "the slot is empty");
        assert_eq!(with(|all| all.insert(1, Picture { description: true, ..nothing() })), None, "a description that does not read");
        assert_eq!(with(|all| all.insert(2, Picture::default())), None, "the inventory was closed");
        assert_eq!(with(|all| all.insert(3, nothing())), None, "let go, and the window opens later");
        assert_eq!(with(|all| all.insert(3, dragged("equip", None, &[], &[]))), None, "a closed hand with nothing");
        assert_eq!(with(|all| all.remove(0).time = 0.0), None, "no description");
    }

    /// Two scrolls of one kind have one picture, so the slot can show the same one after the tab was scrolled.
    #[test]
    fn scrolling_ends_it_in_every_tab() {
        let mut pictures = vec![described("Red Potion", RED, 8), on_slot("use"), dragged("use", None, &[(8, RED)], &[]), window(Some(false))];
        if let Some(inventory) = &mut pictures.get_mut(2).unwrap().inventory {
            inventory.part = Some("40".into());
        }
        assert_eq!(last(&pictures), None);
    }

    #[test]
    fn where_another_slot_fits_the_hand_must_have_been_seen_on_the_noted_one() {
        for (name, look, other, tab, ticked) in
            [("Red Potion", RED, ORANGE, "use", false), ("Orange Potion", ORANGE, RED, "use", false), ("Scimitar", SCIMITAR, SCIMITAR, "equip", true)]
        {
            let drag = dragged(tab, None, &[(8, look), (9, other)], &[]);
            let pictures = [described(name, look, 8), on_slot(tab), drag.clone(), window(Some(ticked))];
            assert_eq!(last(&pictures).as_deref(), Some(name));
            let pictures = [described(name, look, 8), drag.clone(), window(Some(ticked))];
            assert_eq!(last(&pictures), None, "{name}: not seen");
            // Only the first picture after the description says it: later the hand can have come back
            let pictures = [described(name, look, 8), drag.clone(), on_slot(tab), drag, window(Some(ticked))];
            assert_eq!(last(&pictures), None, "{name}: seen later");
        }
    }

    /// At the picture's edge the box of one Bazlud can still be drawn while the hand is on the other already.
    #[test]
    fn a_description_at_the_edge_counts_for_the_hand_on_the_slot_only_when_two_pictures_say_it() {
        let at_edge = |improved, slot| {
            let one = described("Bazlud", SCIMITAR, slot);
            Picture { described: Some(item("Bazlud", improved, true)), at_edge: true, ..one }
        };
        let drag = |fits: &[(i64, &str)]| [on_slot("equip"), dragged("equip", None, fits, &[]), window(Some(true))];
        let after = |before: &[Picture], fits: &[(i64, &str)]| last(&[before, &drag(fits)].concat());
        let twins = [(8, SCIMITAR), (9, SCIMITAR)];
        assert_eq!(after(&[at_edge(7, 9), at_edge(7, 8)], &twins), None, "the box of the other one");
        assert_eq!(after(&[at_edge(0, 8), at_edge(7, 8)], &twins), None, "another number");
        assert_eq!(after(&[at_edge(7, 8)], &twins), None);
        assert_eq!(after(&[at_edge(7, 8), nothing(), at_edge(7, 8)], &twins), None, "not in a row");
        assert_eq!(after(&[at_edge(7, 8), at_edge(7, 8)], &twins).as_deref(), Some("Bazlud (+7)"));
        assert_eq!(after(&[at_edge(7, 8)], &twins[..1]).as_deref(), Some("Bazlud (+7)"), "no other slot fits");
        assert_eq!(after(&[Picture { at_edge: false, ..at_edge(7, 8) }], &twins).as_deref(), Some("Bazlud (+7)"));
    }

    /// Two vials that differ in colour alone fit each other from a browser. The box of the one can still stand there at the edge while the hand is on the other.
    #[test]
    fn from_a_browser_a_description_at_the_edge_counts_only_when_two_pictures_say_it() {
        let (red, blue) = ("404070------", "be4040------");
        let at_edge = |name, look, slot| Picture { at_edge: true, ..described(name, look, slot) };
        let drag = |look| [dragged("use", None, &[(9, look)], &[]), window(Some(false))];
        let after = |before: &[Picture], look| played_as_they_are(&[before, &drag(look)].concat().iter().map(from_a_browser).collect::<Vec<_>>(), EVERY).pop().unwrap();
        let red_vial = at_edge("Red Vial", red, 9);
        assert_eq!(after(std::slice::from_ref(&red_vial), red), None, "once");
        assert_eq!(after(&[red_vial.clone(), nothing(), red_vial.clone()], red), None, "not in a row");
        assert_eq!(after(&[red_vial.clone(), red_vial.clone()], red).as_deref(), Some("Red Vial"));
        assert_eq!(after(&[Picture { at_edge: false, ..red_vial.clone() }], red).as_deref(), Some("Red Vial"), "away from the edge");
        // The hand is on the blue one already, whose slot is the one that fits
        assert_eq!(after(&[at_edge("Red Vial", red, 8), red_vial.clone()], blue), None);
        assert_eq!(after(&[at_edge("Red Vial", red, 8), red_vial.clone(), at_edge("Blue Vial", blue, 9)], blue), None);
        assert_eq!(after(&[red_vial.clone(), red_vial], blue), None, "they are not one item, though as bright");
    }

    /// The window is cancelled and the next item picked up while its description still stands, and its window opens before any picture without one.
    #[test]
    fn an_item_does_not_outlive_its_window() {
        let closed = |mut one: Picture| {
            one.inventory.as_mut().unwrap().hand = Some(DRAGS.into());
            Picture { window: Some(Some(true)), ..one }
        };
        let mut pictures = a_drag();
        pictures.extend([closed(described("Bazlud", RED, 3)), window(Some(true)), window(Some(true))]);
        assert_eq!(each(&pictures).iter().map(Option::as_deref).collect::<Vec<_>>(), [None, None, None, FOUND, FOUND, None, None, None]);
        // One that does not read counts as well
        assert_eq!(with(|all| all.push(closed(Picture { description: true, ..nothing() }))), None);
        // Nor does a description have to stand, where the hand is still on the slot that it picked from
        let mut pictures = a_drag();
        pictures.extend([Picture { window: Some(Some(true)), ..dragged("equip", Some(3), &[], &[2, 3, 4]) }, window(Some(true)), window(Some(true))]);
        assert_eq!(each(&pictures).iter().map(Option::as_deref).collect::<Vec<_>>(), [None, None, None, FOUND, FOUND, None, None, None]);
        // The open hand over an item is no drag, and a closed one beside every slot is a click
        assert_eq!(with(|all| all.push(Picture { window: Some(Some(true)), ..described("Bazlud", RED, 3) })).as_deref(), FOUND);
        assert_eq!(with(|all| all.push(closed(nothing()))).as_deref(), FOUND);
    }

    #[test]
    fn a_description_from_before_the_inventory_was_scrolled_or_its_tab_changed_counts_for_nothing() {
        let bazlud = |improved, part: &str, at_edge| {
            let mut one = Picture { described: Some(item("Bazlud", improved, true)), at_edge, ..described("Bazlud", SCIMITAR, 8) };
            one.inventory.as_mut().unwrap().part = Some(part.into());
            one
        };
        let in_tab = |mut one: Picture, tab: &str| {
            one.inventory.as_mut().unwrap().tab = Some(tab.to_owned().into());
            one
        };
        let twins = [(8, SCIMITAR), (9, SCIMITAR)];
        let after = |before: &[Picture], fits: &[(i64, &str)], tab: &str| {
            let mut drag = [on_slot(tab), dragged(tab, None, fits, &[]), window(Some(true))];
            drag.iter_mut().take(2).filter_map(|one| one.inventory.as_mut()).for_each(|one| one.part = Some("2".into()));
            last(&[before, &drag].concat())
        };
        let found = Some("Bazlud (+7)".to_owned());
        let (old, still) = (bazlud(7, "1", true), bazlud(7, "2", true));
        assert_eq!(after(&[still.clone(), still.clone()], &twins, "equip"), found, "nothing was scrolled");
        assert_eq!(after(&[old.clone(), still.clone(), still.clone()], &twins, "equip"), None, "two pictures after it");
        assert_eq!(after(&[old.clone(), still.clone()], &twins[..1], "equip"), None, "no other slot fits");
        assert_eq!(after(&[bazlud(7, "1", false), bazlud(7, "2", false)], &twins, "equip"), None, "away from the edge");
        let other_tab = |one: &Picture| in_tab(one.clone(), "deco");
        assert_eq!(after(&[still.clone(), other_tab(&still), other_tab(&still)], &twins, "deco"), None, "the tab changed");
        // In between it did not read, or the mouse was not where it puts it
        let unread = Picture { described: None, ..still.clone() };
        assert_eq!(after(&[old.clone(), unread.clone(), still.clone()], &twins[..1], "equip"), None);
        assert_eq!(after(&[Picture { elsewhere: true, ..old.clone() }, still.clone()], &twins[..1], "equip"), None);
        // It counts again once it was gone in one picture, or shows another item
        let mut gone = nothing();
        gone.inventory.as_mut().unwrap().part = Some("2".into());
        assert_eq!(after(&[old.clone(), still.clone(), gone, still.clone(), still.clone()], &twins, "equip"), found);
        assert_eq!(after(&[bazlud(0, "1", true), bazlud(0, "2", true), still.clone(), still.clone()], &twins, "equip"), found);
        // One that comes first in the very picture that shows the change can be as old
        let mut before = nothing();
        before.inventory.as_mut().unwrap().part = Some("1".into());
        assert_eq!(after(&[before.clone(), still.clone(), still.clone()], &twins, "equip"), None);
        assert_eq!(after(&[before.clone(), still.clone()], &twins[..1], "equip"), None);
        assert_eq!(after(&[bazlud(0, "1", true), still.clone(), still.clone()], &twins, "equip"), None);
        before.inventory.as_mut().unwrap().part = Some("2".into());
        assert_eq!(after(&[before, still.clone(), still.clone()], &twins, "equip"), found);
    }

    #[test]
    fn a_scroll_while_no_picture_came_makes_the_description_void_too() {
        let named = |part: &str| {
            let mut following = Following::default();
            let mut pictures = a_drag();
            pictures.insert(0, described("Scimitar", SCIMITAR, 8));
            pictures.iter_mut().skip(1).filter_map(|one| one.inventory.as_mut()).for_each(|one| one.part = Some(part.into()));
            for (number, picture) in pictures.into_iter().enumerate() {
                following.take(&Picture { time: if number == 0 { 0.0 } else { 1.0 + number as f64 / 4.0 }, ..picture });
            }
            following.item().map(Item::title)
        };
        assert_eq!((named("whole").as_deref(), named("2")), (FOUND, None));
    }

    #[test]
    fn every_other_slot_must_be_ruled_out_in_the_last_picture_of_the_drag() {
        let covered = dragged("equip", None, &[(8, SCIMITAR)], &[20]);
        assert_eq!(last(&[described("Scimitar", SCIMITAR, 8), covered.clone(), window(None)]), None);
        let alone = dragged("equip", None, &[(8, SCIMITAR)], &[]);
        assert_eq!(last(&[described("Scimitar", SCIMITAR, 8), covered.clone(), alone.clone(), window(None)]).as_deref(), FOUND);
        // Each picture judges anew: what fits, or is covered, in the last one can be what is dragged
        let both = dragged("equip", None, &[(8, SCIMITAR), (9, SCIMITAR)], &[]);
        for later in [covered, both] {
            assert_eq!(last(&[described("Scimitar", SCIMITAR, 8), alone.clone(), later, window(None)]), None);
        }
    }

    #[test]
    fn a_slot_that_was_never_in_sight_during_the_drag_is_not_confirmed() {
        assert_eq!(last(&[described("Scimitar", SCIMITAR, 8), on_slot("equip"), window(Some(true))]), None);
    }

    #[test]
    fn the_box_must_not_disagree_when_the_window_opens() {
        for (ticked, found) in [(Some(true), FOUND), (None, FOUND), (Some(false), None)] {
            assert_eq!(with(|all| all.iter_mut().skip(3).for_each(|one| one.window = Some(ticked))).as_deref(), found, "{ticked:?}");
        }
        // Later the player can tick it
        let pictures = [described("Red Potion", RED, 8), dragged("use", None, &[(8, RED)], &[]), window(Some(false)), window(Some(true))];
        assert_eq!(last(&pictures).as_deref(), Some("Red Potion"));
    }

    #[test]
    fn pictures_far_apart_end_everything_also_the_open_window_s_item() {
        assert_eq!(played(&a_drag(), 0.6 - 1e-6).pop().unwrap().as_deref(), FOUND);
        assert_eq!(played(&a_drag(), 0.7).pop().unwrap(), None);
        let mut following = Following::default();
        for (number, picture) in a_drag().into_iter().enumerate() {
            following.take(&Picture { time: number as f64 / 4.0, ..picture });
        }
        assert!(following.item().is_some());
        following.take(&Picture { time: 1.0, ..Picture::default() }); // the same picture, told again
        assert!(following.item().is_some());
        following.take(&Picture { time: 1.7, ..window(Some(true)) });
        assert!(following.item().is_none());
    }

    #[test]
    fn a_window_that_was_open_from_the_start_and_one_during_a_new_drag_have_no_item() {
        assert_eq!(last(&[window(Some(true)), window(Some(true))]), None);
        assert_eq!(with(|all| all.push(Picture { window: Some(None), ..dragged("equip", None, &[(3, RED)], &[]) })), None);
        // A closed hand alone is no drag
        assert_eq!(with(|all| all.push(Picture { window: Some(None), ..dragged("equip", None, &[], &[4]) })).as_deref(), FOUND);
    }

    #[test]
    fn a_name_counts_as_read_twice_only_when_the_picture_before_has_it_too() {
        let twice = |names: &[&str]| {
            let mut following = Following::default();
            let mut pictures: Vec<Picture> = names.iter().map(|name| described(name, SCIMITAR, 8)).collect();
            pictures.extend(a_drag().into_iter().skip(1));
            for (number, picture) in pictures.into_iter().enumerate() {
                following.take(&Picture { time: number as f64 / 4.0, ..picture });
            }
            following.item().unwrap().twice
        };
        assert_eq!([twice(&["Scimitar"]), twice(&["Scimitar", "Scimitar"]), twice(&["Saber", "Scimitar"])], [false, true, false]);
    }

    #[test]
    fn from_a_browser_a_slot_shows_the_item_when_it_is_as_bright_and_of_the_colour() {
        let same = |described: &str, slot: &str| same_item(described, slot, true);
        assert!(same("424041808080", "404040808080") && !same_item("424041808080", "404040808080", false));
        assert!(!same("4a4a4a", "404040"), "brighter");
        assert!(!same("504040", "404040"), "as bright, and bluer");
        assert!(same("504040304040", "404040404040"), "once bluer and once less, as at an edge of colour");
        assert!(same("ffffff404040", "------404040") && !same("ffffff", "------") && !same("", "") && !same("404040", "404040404040"));
    }

    #[test]
    fn a_slot_shows_the_item_by_its_own_pixels_alone() {
        assert!(same_item(&shown(RED), RED, false));
        assert!(!same_item(&shown(RED), ORANGE, false) && !same_item(&shown(RED), "------------------", false) && !same_item("", "", false));
        assert!(!same_item(&shown(RED), "111111222222", false));
    }

    fn state(time: f64, areas: &str, values: &str) -> State {
        let text = format!(
            r#"{{"type": "state", "time": {time}, "scale": 1, "text_size": 1.0, "picture_time": {time}, "new_picture_time": {time}, "unread": [], "areas": {{{areas}}}, "values": {{{values}}}}}"#
        );
        State::from_json(&Json::parse(&text).unwrap()).unwrap()
    }

    #[test]
    fn only_what_the_newest_picture_shows_counts() {
        let area = r#""to_sell": {"x": 200, "y": 180, "width": 232, "height": 142, "reason": "", "scale": 1}"#;
        let value = r#""to_sell": {"value": {"bundle": true, "room": [900, 400]}, "read_at": 5.0, "visible": true}"#;
        let seen = |time, areas: &str, values: &str| Picture::of(&state(time, areas, values)).unwrap().window;
        assert_eq!(seen(5.0, area, value), Some(Some(true)));
        assert_eq!(seen(5.0, area, ""), Some(None), "partly outside the picture");
        assert_eq!(seen(5.25, "", &value.replace("true}", "false}")), None, "closed: its last value stays");
        assert_eq!(seen(5.25, area, &value.replace("\"visible\": true", "\"visible\": false")), Some(None));
        assert!(Picture::of(&State::at(5.0)).is_none());
    }

    #[test]
    fn an_item_is_noted_only_where_the_mouse_is_where_its_description_puts_it() {
        let values = |mouse: &str, tab: &str, id: &str| {
            format!(
                r#""descriptions": {{"read_at": 5.0, "visible": true, "value": [{{"name": "Bazlud", "improved": 7, "gender": null, "id": {id}, "equipment": null, "place": [1, 2, 3, 4], "at_edge": false}}]}},
                "equipment_numbers": {{"read_at": 5.0, "visible": true, "value": [{{"name": "Bazlud", "improved": 7, "gender": null, "type": null, "stats": null, "enhancements": null, "place": [1, 2, 3, 4], "at_edge": false, "mouse": {mouse}}}]}},
                "dragged_item": {{"read_at": 5.0, "visible": true, "value": {{"hand": "open", "mouse": 8, "tab": "{tab}", "part": "whole", "description": true, "described": "aaaaaa", "fits": [], "unknown": []}}}}"#
            )
        };
        let whole = |mouse: &str, tab: &str, id: &str| {
            let picture = Picture::of(&state(5.0, "", &values(mouse, tab, id))).unwrap();
            assert!(picture.description && picture.inventory.is_some());
            picture.described.map(|item| (item.title(), item.whole))
        };
        let elsewhere = |mouse: &str| Picture::of(&state(5.0, "", &values(mouse, "equip", "null"))).unwrap().elsewhere;
        let named = |whole| Some(("Bazlud (+7)".to_owned(), whole));
        assert_eq!(whole("[10, 20]", "equip", "null"), named(true));
        assert_eq!(whole("[10, 20]", "use", "2070003"), named(true), "throwing stars");
        assert_eq!(whole("[10, 20]", "use", "2000000"), named(false));
        assert!(elsewhere("null") && !elsewhere("[10, 20]"));
        // From a browser the numbers have no mouse, and the inventory says it. At the edge any hand counts, as there
        let near = |at_description: &str, at_edge: bool| {
            let told = values("null", "equip", "null").replace("\"unknown\": []", &format!("\"unknown\": [], \"near\": true, \"at_description\": {at_description}"));
            Picture::of(&state(5.0, "", &told.replace("\"at_edge\": false", &format!("\"at_edge\": {at_edge}")))).unwrap().elsewhere
        };
        assert_eq!(["true", "false", "null"].map(|there| (near(there, false), near(there, true))), [(false, false), (true, false), (true, true)]);
        let edge = |change: fn(String) -> String| Picture::of(&state(5.0, "", &change(values("[10, 20]", "equip", "null")))).unwrap().at_edge;
        assert!(!edge(|values| values) && edge(|values| values.replacen("\"at_edge\": false", "\"at_edge\": true", 1)));
        assert!(edge(|values| values.replace("\"at_edge\": false, \"mouse\"", "\"at_edge\": true, \"mouse\"")) && edge(|values| values.replace(", \"at_edge\": false", "")));
    }
}
