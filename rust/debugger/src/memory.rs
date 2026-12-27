//! The Debugger's own memory of the lists that it drew, so that a place which the mouse covers now can be drawn as it was read before. Follows
//! `Remembered` in `leafpeek/plugins/debugger/main.py`.

use helpers::covered::{self, Kept, Memory, Rule, pairs};
use helpers::{RememberedShop, ShopSlots};
use types::protocol::State;
use types::{Json, Object};

/// An entry of a list as it is remembered: it, and its place.
pub type Slot = Kept<Json, Json>;

/// A list as it reads now.
pub struct Picture {
    /// What says where the list is, None where that does not read: first its tab, then what says as well that the list is another one or has changed.
    pub key: Vec<Option<Json>>,
    /// Each entry that reads, and where it is.
    pub places: Vec<(Option<Json>, Json)>,
    /// Which places are certainly in plain view.
    pub in_view: Vec<bool>,
    pub read_at: f64,
    /// As in `covered::Rule`.
    pub shifts: Option<Vec<isize>>,
}

/// The memories of the lists, one for each (`shop.stock`, `shop.own`, `inventory`). A player's shop has a helper of its own, which knows that its bar turns
/// whole pages, and says by itself when the shop is closed.
#[derive(Default)]
pub struct Remembered {
    memories: Vec<(&'static str, Memory<Json, Json, Json>)>,
    pub player_shop: RememberedShop,
    /// Numbers the rows of a player's shop by their true place in it.
    pub slots: ShopSlots,
}

fn is_empty(entry: &Json) -> bool {
    entry.get("empty").is_some_and(truthy)
}

/// What Python takes for true.
pub fn truthy(value: &Json) -> bool {
    match value {
        Json::Null => false,
        Json::Bool(truth) => *truth,
        Json::Whole(number) => *number != 0,
        Json::Fraction(number) => *number != 0.0,
        Json::Text(text) => !text.is_empty(),
        Json::List(values) => !values.is_empty(),
        Json::Object(fields) => !fields.is_empty(),
        Json::Huge(_) | Json::HalfLetter(_) => true,
    }
}

/// Two entries are the same where both are known: a field that is None on either side, as a count that the pointer hides, is no difference.
fn same(one: &Json, other: &Json) -> bool {
    let (Some(one), Some(other)) = (one.object(), other.object()) else { return one == other };
    let fields = |entry: &Object| entry.names().filter(|name| *name != "place").count();
    let agrees = |(name, value): (&str, &Json)| name == "place" || other.get(name).is_some_and(|then| value.is_null() || then.is_null() || value == then);
    fields(one) == fields(other) && one.iter().all(agrees)
}

/// An entry read now with the fields that it lacks taken from the one remembered; None when there was none to take.
fn complete(now: &Json, then: &Json) -> Option<Json> {
    let mut filled = now.object()?.clone();
    for (name, value) in now.object()?.iter().filter(|(name, value)| value.is_null() && *name != "place") {
        filled.set(name, then.get(name).unwrap_or(value).clone());
    }
    let filled = Json::Object(filled);
    (filled != *now).then_some(filled)
}

/// The state with a player's shop from an older LeafPeek, whose value lacks what came later, as one that says nothing of it; None when nothing lacks.
fn completed(state: &State) -> Option<State> {
    let shop = state.value("player_shop")?.object()?;
    let lists = ["covered", "price_end_covered", "text_in_view"];
    let singles = ["first_row_visible", "last_row_visible", "scroll_position", "own_open"];
    if lists.iter().chain(&singles).all(|name| shop.has(name)) {
        return None;
    }
    let nothing = lists.map(|name| (name, Json::List(Vec::new()))).into_iter().chain(singles.map(|name| (name, Json::Null)));
    let shop = nothing.filter(|(name, _)| !shop.has(name)).fold(shop.clone(), |shop, (name, nothing)| shop.with(name, nothing));
    let mut whole = state.clone();
    whole.values.0.iter_mut().filter(|(name, _)| name == "player_shop").for_each(|(_, current)| current.value = Json::Object(shop.clone()));
    Some(whole)
}

impl Remembered {
    /// Every state, also those without a shop.
    pub fn follow(&mut self, state: &State) {
        let whole = completed(state);
        let state = whole.as_ref().unwrap_or(state);
        self.player_shop.follow(state);
        self.slots.follow(state);
    }

    /// The rule of `helpers::covered`, and four of the Debugger's own, since these lists have no title and change under the cover:
    ///
    /// - while the tab does not read, or no item does, nothing old is drawn: the memory waits, unless the picture speaks against it;
    /// - what else is in the key counts from when each was last read: one that is covered now and then reads otherwise is a change;
    /// - empty places that agree do not say that the list stood still;
    /// - a place in plain view that does not read never shows what was there, which is forgotten.
    pub fn keep(&mut self, name: &'static str, picture: Picture) -> Vec<Slot> {
        let Picture { mut key, places, in_view, read_at, shifts } = picture;
        let memory = self.take(name).filter(|memory| {
            let differs = memory.key.iter().zip(&key).any(|(then, now)| then.is_some() && now.is_some() && then != now);
            memory.places.len() == places.len() && !differs && pairs(&memory.places, &places, 0).all(|(now, then)| same(now, then))
        });
        let no_tab = key.first().is_none_or(Option::is_none);
        if let Some(memory) = &memory {
            key = key.into_iter().zip(&memory.key).map(|(now, then)| now.or_else(|| then.clone())).collect();
        }
        let hidden = |place: usize| in_view.get(place) == Some(&true) && places.get(place).is_some_and(|(entry, _)| entry.is_none());
        let waits = no_tab || memory.is_some() && !places.iter().any(|(entry, _)| entry.as_ref().is_some_and(|entry| !is_empty(entry)));
        let (mut memory, kept) = if waits {
            let kept = places.iter().map(|(entry, place)| Kept { entry: entry.clone(), place: place.clone(), read_at, remembered: false }).collect();
            let Some(memory) = memory else { return kept };
            (Memory { key, ..memory }, kept)
        } else {
            let memory = memory.filter(|memory| !pairs(&memory.places, &places, 0).all(|(now, _)| is_empty(now)));
            let rule = Rule { same: &same, complete: &complete, shifts: shifts.as_deref(), unknown_differs: false };
            let (memory, mut kept) = covered::remember(memory.as_ref(), &key, &places, read_at, &rule);
            for (_, one) in kept.iter_mut().enumerate().filter(|(place, _)| hidden(*place)) {
                (one.entry, one.read_at, one.remembered) = (None, read_at, false);
            }
            (memory, kept)
        };
        memory.places.iter_mut().enumerate().filter(|(place, _)| hidden(*place)).for_each(|(_, one)| one.entry = None);
        self.memories.push((name, memory));
        kept
    }

    fn take(&mut self, name: &str) -> Option<Memory<Json, Json, Json>> {
        let at = self.memories.iter().position(|(own, _)| *own == name)?;
        Some(self.memories.swap_remove(at).1)
    }

    /// Drops the memories of one value, whenever it is not drawn, so that no other shop or inventory takes them.
    pub fn forget(&mut self, value: &str) {
        self.memories.retain(|(name, _)| name.split('.').next() != Some(value));
    }
}
