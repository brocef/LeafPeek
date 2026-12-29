//! The name of a shop's seller, taken from the game's window "Character Info" where the shop itself does not show it as a whole (docs/design.md, 6.5). A wrong name
//! gives one player's prices to another, so a name is taken only where all of this holds:
//!
//! - The reader proved it: it compared both windows in one picture (`character_info` in `state.values`).
//! - The window came while this shop was in sight, so one that was left open from the shop before says nothing.
//! - Two new pictures in a row gave the same name.
//! - The shop has the button SELLER INFO, and the name is not the player's own.
//!
//! It holds while the shop stays in sight, also with the window closed. Nothing of it is stored. A picture in which the title does not read gets it only with a row
//! that the visit saw (`Analyzer::rows`), since it can show the next shop already.
//!
//! **Doubt.** A letter that is seen whole in the shop and that a name does not have speaks against the name. That can be another shop, opened without a picture
//! between the two. The name then counts for nothing until the letter in that place is seen and fits, and the second time it is forgotten. This holds as well for a
//! name that the shop's own line gave, which the visit that is open would lend to a shop with the same title and a row in common.

use plugin::same_name;
use reader::name_box::{Seen, said_of};
use types::protocol::State;
use types::{FromJson, Json};

use super::{seller_in, shop_in};
use crate::page::Advice;

/// Seconds without a picture of the shop after which it counts as gone. A player can choose one picture a second, and one of them may be missing.
const GONE: f64 = 2.5;
/// Seconds for which the name must have been unread before the player is told what to do. They are between two pictures at least.
const ADVISED_AFTER: f64 = 2.0;
/// The columns of the name's line in a shop.
const LINE: usize = 85;

/// What speaks against a name.
#[derive(Debug, Clone)]
struct Doubt {
    name: String,
    /// The places in the name where another letter was seen, and none that fits since.
    places: Vec<usize>,
    /// In how many pictures one was. After the second the name is out until the window proves it anew.
    times: u32,
}

/// Since when something has been so without a break, by the pictures' own times.
#[derive(Debug, Clone, Copy, Default)]
struct Lasting(Option<f64>);

impl Lasting {
    fn see(&mut self, is_so: bool, at: f64) {
        self.0 = is_so.then(|| self.0.unwrap_or(at));
    }

    fn is_long(self, at: f64) -> bool {
        self.0.is_some_and(|since| at - since >= ADVISED_AFTER)
    }
}

/// What is known of the shop in sight since it came in sight.
#[derive(Debug, Default)]
struct InSight {
    title: Option<String>,
    /// When the newest picture was taken that shows it, or in which its coin alone was hidden.
    seen: Option<f64>,
    /// The button SELLER INFO was seen.
    button: bool,
    /// The shop was seen without the window: one that is there later came while the shop was in sight.
    without_the_window: bool,
    /// The name that the picture before proved.
    before: Option<String>,
    /// The name that holds.
    name: Option<String>,
    doubts: Vec<Doubt>,
    unread: Lasting,
    both_windows: Lasting,
    advice: Option<Advice>,
}

/// See the module's own words.
#[derive(Debug, Default)]
pub(super) struct WindowName {
    shop: InSight,
    /// When the newest picture that was taken in was taken.
    taken: Option<f64>,
    /// Names that were forgotten, or in doubt when their shop went out of sight. A visit with one can still be open, and must not give it back.
    forgotten: Vec<String>,
}

impl WindowName {
    /// Takes in a state, and gives it with the seller's name where that is known from the window. `of_visit`: the seller of the visit that is open. `player`: the
    /// player's own name.
    pub(super) fn take(&mut self, state: &State, of_visit: Option<&str>, player: Option<&str>) -> Option<State> {
        let Some((value, read_at)) = shop_in(state).zip(state.values.get("player_shop").map(|shop| shop.read_at)) else {
            self.without_the_shop(state);
            return None;
        };
        if value.get("own_open").and_then(Json::truth).is_some() {
            self.leave(); // the player's own shop: nothing of the one before holds for it
            return None;
        }
        let title = value.get("title").and_then(Json::text).filter(|title| !title.is_empty());
        let another = title.is_some_and(|title| self.shop.title.as_deref().is_some_and(|before| before != title));
        if another || self.is_too_long_ago(read_at) || state.time - read_at > GONE {
            self.leave();
        }
        self.shop.title = title.map(str::to_owned).or(self.shop.title.take());
        self.shop.seen = Some(read_at);
        let looked = state.looked_at("player_shop").unwrap_or(read_at);
        // A picture that is sent again shows nothing new. A clock can also have been set back
        if !self.taken.is_some_and(|taken| looked <= taken && taken <= read_at) {
            self.taken = Some(read_at);
            self.see(state, value, of_visit, player, read_at);
        }
        let name = self.shop.name.as_ref().filter(|name| seller_in(value).is_none() && !self.refuses(name))?;
        let mut state = state.clone();
        let (_, shop) = state.values.0.iter_mut().find(|(name, _)| name == "player_shop")?;
        let mut fields = shop.value.object()?.clone();
        fields.set("seller", name.as_str());
        shop.value = fields.into();
        Some(state)
    }

    /// What the player is told, under the line that says that the name is not read.
    pub(super) fn advice(&self) -> Option<Advice> {
        self.shop.advice
    }

    /// Whether this name must not be given to the shop in sight, wherever it comes from: it is in doubt, or it was forgotten and not proved again.
    pub(super) fn refuses(&self, name: &str) -> bool {
        self.is_in_doubt(name) || self.forgotten.iter().any(|forgotten| forgotten == name)
    }

    pub(super) fn is_in_doubt(&self, name: &str) -> bool {
        self.shop.doubts.iter().any(|doubt| doubt.name == name && (doubt.times > 1 || !doubt.places.is_empty()))
    }

    fn is_too_long_ago(&self, now: f64) -> bool {
        self.shop.seen.is_some_and(|seen| (now - seen).abs() > GONE)
    }

    /// No shop is found in this picture, or no picture comes.
    fn without_the_shop(&mut self, state: &State) {
        let Some(picture) = state.picture_time else {
            if self.is_too_long_ago(state.time) {
                self.leave();
            }
            return;
        };
        let hidden = state.unread.iter().any(|one| (one.reader.as_str(), one.code.as_str()) == ("player_shop", "coin_hidden"));
        if !hidden || self.is_too_long_ago(picture) {
            self.leave();
        } else if self.shop.seen.is_some() {
            self.shop.seen = Some(picture);
            self.shop.before = None;
        }
    }

    fn leave(&mut self) {
        let in_doubt: Vec<String> = self.shop.doubts.iter().map(|doubt| doubt.name.clone()).filter(|name| self.is_in_doubt(name)).collect();
        let shop = std::mem::take(&mut self.shop);
        shop.name.into_iter().chain(in_doubt).for_each(|name| self.forget(name));
    }

    fn forget(&mut self, name: String) {
        if !self.forgotten.contains(&name) {
            self.forgotten.push(name);
        }
    }

    /// The window has to be opened anew before a name is taken from it.
    fn begin_anew(&mut self) {
        (self.shop.without_the_window, self.shop.before) = (false, None);
    }

    /// A new picture of the shop.
    fn see(&mut self, state: &State, value: &Json, of_visit: Option<&str>, player: Option<&str>, at: f64) {
        self.shop.button |= value.get("seller_info").and_then(Json::truth) == Some(true);
        let own_line = seller_in(value);
        if own_line.is_none() {
            let letters = value.get("seller_letters").and_then(Vec::<Seen>::from_json).unwrap_or_default();
            self.compare(&letters, of_visit);
        } else {
            // What the shop shows counts
            self.shop.name = None;
            self.forgotten.retain(|name| Some(name.as_str()) != own_line);
            self.shop.doubts.retain(|doubt| Some(doubt.name.as_str()) != own_line);
            self.begin_anew();
        }
        let info = state.values.get("character_info").filter(|info| info.visible).map(|info| &info.value);
        // One that is found and not read is there all the same
        let is_there = info.is_some() || state.areas.get("character_info").is_some();
        let answer = info.and_then(|info| info.get("answer")).and_then(Json::text).unwrap_or_default();
        let proved = info.filter(|_| answer == "same").and_then(seller_in).filter(|name| same_name(Some(name), player) != Some(true));
        self.shop.without_the_window |= !is_there;
        match proved.filter(|_| own_line.is_none() && self.shop.without_the_window && self.shop.button) {
            Some(name) if self.shop.before.as_deref() == Some(name) => self.accept(name),
            name => self.shop.before = name.map(str::to_owned),
        }
        let is_read = own_line.is_some() || self.shop.name.as_ref().is_some_and(|name| !self.refuses(name));
        self.shop.unread.see(!is_read, at);
        self.shop.both_windows.see(!is_read && is_there, at);
        let covered = value.get("seller_unread").and_then(Json::text) == Some("covered");
        self.shop.advice = self.advise(is_there, answer, covered, at);
    }

    /// Compares the letters that are whole in the shop with the names that it could be given.
    fn compare(&mut self, letters: &[Seen], of_visit: Option<&str>) {
        let mut names: Vec<String> = self.shop.name.iter().cloned().chain(of_visit.map(str::to_owned)).collect();
        names.dedup();
        for name in names {
            let said = said_of(&name, letters, LINE);
            let known = self.shop.doubts.iter_mut().find(|doubt| doubt.name == name);
            if said.against.is_empty() {
                if let Some(doubt) = known {
                    doubt.places.retain(|place| !said.agree.contains(place));
                }
                continue;
            }
            if let Some(doubt) = known {
                doubt.times += 1;
                doubt.places.extend(said.against);
            } else {
                self.shop.doubts.push(Doubt { name, places: said.against, times: 1 });
            }
            // It can be another shop than the one in which the window came
            self.begin_anew();
        }
    }

    /// Two pictures in a row proved this name.
    fn accept(&mut self, name: &str) {
        if let Some(held) = self.shop.name.clone().filter(|held| held != name && !self.is_in_doubt(held)) {
            self.shop.name = None; // two names for one shop: neither is certain
            self.forget(held);
            self.begin_anew();
            return;
        }
        self.shop.name = Some(name.to_owned());
        self.shop.doubts.retain(|doubt| doubt.name != name);
        self.forgotten.retain(|forgotten| forgotten != name);
    }

    fn advise(&self, is_there: bool, answer: &str, covered: bool, at: f64) -> Option<Advice> {
        let InSight { button, without_the_window, unread, both_windows, .. } = self.shop;
        if !button || !unread.is_long(at) {
            return None;
        }
        match (is_there, without_the_window) {
            (false, _) => Some(if covered { Advice::Uncover } else { Advice::Click }),
            (true, false) => Some(Advice::CloseFirst),
            (true, true) if !both_windows.is_long(at) => None,
            (true, true) => Some(if answer == "other" { Advice::Another } else { Advice::NoHelp }),
        }
    }
}
