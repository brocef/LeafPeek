//! Whether the player is there, from what the game shows and from nothing else: never from the keys or the mouse. Follows
//! `leafpeek/helpers/presence.py`.
//!
//! A sign is something that seldom happens unless somebody plays: EXP that rises, a gain message, HP or MP that falls, another map, a window that opens
//! or closes, another page of a shop, another item under the pointer, the game coming back. HP and MP that rise are none, nor is EXP that falls, nor the
//! rows of a shop, which change by themselves when somebody buys. In doubt the player is there.

use types::Json;
use types::protocol::{Event, State};

/// Seconds without a sign.
pub const AWAY_AFTER: f64 = 120.0;
/// Seconds between two pictures after which nothing is known of the time between them.
pub const GAP: f64 = 5.0;

/// The windows by their readers, as in a state's areas, with the words for a sign of each. Sorted, as Python names the first one of them.
const WINDOWS: [(&str, &str); 4] = [("descriptions", "an item's details"), ("inventory", "the inventory"), ("player_shop", "a shop"), ("shop", "a shop")];

/// The words for a sign in one of the values.
fn words(value: &str) -> Option<&'static str> {
    Some(match value {
        "exp" => "EXP",
        "hp" => "HP",
        "mp" => "MP",
        "map" => "another map",
        "player_shop" => "another page of a shop",
        "descriptions" => "another item",
        _ => return None,
    })
}

/// A time without a sign, that a sign ended.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Silence {
    pub start: f64,
    pub end: f64,
    /// What ended it, in fixed words: nothing read from the game.
    pub sign: &'static str,
    /// Whether it was long enough to be away.
    pub away: bool,
}

/// Give it each state and each event, in the order in which they come. Each of `see`, `hear` and `sign` gives the silence that a sign just ended, or
/// None. Times are those of the pictures, so that a state which comes before its event makes no difference.
#[derive(Debug, Clone)]
pub struct Presence {
    pub away_after: f64,
    quiet_since: f64,
    last_picture: f64,
    /// The picture that made the time long enough; None while the player is there.
    found_at: Option<f64>,
    /// What was last read of each value, as far as it can hold a sign.
    values: Vec<(String, Json)>,
    windows: Option<Vec<&'static str>>,
}

impl Presence {
    pub fn new(time: f64) -> Self {
        Self::after(time, AWAY_AFTER)
    }

    /// `away_after`: the seconds without a sign after which the player is away.
    pub fn after(time: f64, away_after: f64) -> Self {
        Self { away_after, quiet_since: time, last_picture: time, found_at: None, values: Vec::new(), windows: None }
    }

    /// The last sign, once the player is away.
    pub fn away_since(&self) -> Option<f64> {
        self.found_at.map(|_| self.quiet_since)
    }

    pub fn sign(&mut self, time: f64, name: &'static str) -> Option<Silence> {
        if time <= self.quiet_since {
            return None; // told late, after a newer one
        }
        let ended = Silence { start: self.quiet_since, end: time, sign: name, away: self.found_at.is_some() };
        (self.quiet_since, self.found_at) = (time, None);
        Some(ended)
    }

    pub fn hear(&mut self, event: &Event) -> Option<Silence> {
        let name = match event.kind.as_str() {
            "exp_progress" if event.data.get("amount").and_then(Json::whole).is_some_and(|amount| amount > 0) => "EXP",
            "exp_received" | "mesos_gained" | "item_gained" | "item_not_in_table" => "a gain message",
            "stint_started" => "a new character",
            "game_window_found" => "the game is back",
            "capture_resumed" if event.data.get("reason").and_then(Json::text) == Some("minimized") => "the game is back",
            _ => return None,
        };
        if self.found_at.is_some_and(|found| self.quiet_since < event.time && event.time <= found) {
            // It was in the very picture that made the time long enough, or in one before it, and is told only now: they were not away
            self.found_at = None;
        }
        self.sign(event.time, name)
    }

    /// Nothing without a picture. A picture handed in again, as a browser's share does while the game's window stands still, counts as one: that is time
    /// without a sign.
    pub fn see(&mut self, state: &State) -> Option<Silence> {
        let time = state.picture_time.filter(|time| *time >= self.last_picture)?;
        // Nothing is known of a gap, so the time begins again after it. One as long as the whole time, such as the computer's sleep, is judged by the
        // first picture after it: with a sign in it somebody played meanwhile, and without one they were away.
        let gap = time - self.last_picture;
        if GAP < gap && gap < self.away_after && self.found_at.is_none() {
            self.quiet_since = f64::max(self.quiet_since, time);
        }
        self.last_picture = time;
        if let Some(name) = self.found(state) {
            return self.sign(time, name);
        }
        if self.found_at.is_none() && time - self.quiet_since >= self.away_after {
            self.found_at = Some(time);
        }
        None
    }

    /// The first sign in this state against the one before. Takes in all of it.
    fn found(&mut self, state: &State) -> Option<&'static str> {
        let mut first = None;
        for (name, _) in state.areas.iter().filter(|(_, area)| area.reason == "not_needed") {
            self.values.retain(|(its, _)| its != name); // what it showed before is long past when a plugin that needs it is turned on again
        }
        for (name, current) in state.values.iter().filter(|(_, current)| current.visible) {
            let (Some(words), Some(now)) = (words(name), telling(name, &current.value)) else { continue };
            match self.values.iter_mut().find(|(its, _)| its == name) {
                None => self.values.push((name.to_owned(), now)),
                Some((_, before)) => {
                    if is_sign(name, before, &now) {
                        first = first.or(Some(words));
                    }
                    *before = now;
                }
            }
        }
        // With no area at all nothing was looked at, as while a capture fails for a moment, and that closes no window
        if state.areas.iter().next().is_some() {
            let windows: Vec<&str> = WINDOWS.iter().map(|(name, _)| *name).filter(|name| state.areas.has(name)).collect();
            if let Some(before) = self.windows.replace(windows.clone()) {
                let changed = WINDOWS.iter().find(|(name, _)| before.contains(name) != windows.contains(name));
                first = first.or(changed.map(|(_, words)| *words));
            }
        }
        first
    }
}

/// The part of a value that can hold a sign: where a shop's list stands, the item under the pointer, and all of any other. None when it does not read.
fn telling(name: &str, value: &Json) -> Option<Json> {
    let part = match name {
        "player_shop" => value.get("scroll_position")?,
        "descriptions" => value.list()?.first()?,
        _ => value,
    };
    Some(part).filter(|part| !part.is_null()).cloned()
}

fn is_sign(name: &str, before: &Json, now: &Json) -> bool {
    match name {
        "exp" => now.number() > before.number(),
        "hp" | "mp" => now.number() < before.number(),
        // Of the item under the pointer. Its stats may not read in one picture, so they say something only when both are there
        "descriptions" => {
            let (stats_before, stats_now) = (before.get("equipment"), now.get("equipment"));
            let both = stats_before.is_some_and(|stats| !stats.is_null()) && stats_now.is_some_and(|stats| !stats.is_null());
            before.get("name") != now.get("name") || both && stats_before != stats_now
        }
        _ => before != now,
    }
}
