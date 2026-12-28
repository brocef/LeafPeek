//! What was gained while a session ran. Follows `Session` in `main.py`; the items are in `things`.
//! Times are the host's, as in an event.

use helpers::Stretches;
use helpers::presence::{Presence, Silence};
use helpers::rates::RateTracker;
use types::protocol::{Current, Event, State};
use types::{Json, Object};

use crate::bag::Name;
use crate::kept;
use crate::texts::rounded;
use crate::things::Things;

/// Seconds without a sign of the player from which on the log tells of it.
const WORTH_A_LINE: f64 = 30.0;

#[derive(Debug, Clone)]
pub struct Session {
    /// The date, as in the file.
    started: String,
    /// Kept from before LeafPeek was started again.
    pub seconds: f64,
    /// When it was first resumed since then.
    first: Option<f64>,
    /// All that does not count since then: pauses by hand, the time without the game and the time without the player. The length and both rates rest
    /// on it.
    pub left_out: Stretches,
    /// EXP gained less lost; a misread that is corrected later adds nothing.
    net: i64,
    pub mesos: i64,
    /// EXP lost in deaths.
    pub lost: i64,
    /// When the EXP last fell, and by how much.
    fall: (Option<f64>, i64),
    pub things: Things,
    exp_rate: RateTracker,
    meso_rate: RateTracker,
    pub running_since: Option<f64>,
    resumed_at: Option<f64>,
    paused_at: Option<f64>,
    /// Since it was resumed without one.
    waits_for_a_picture: bool,
    /// Looks for signs of the player while the session runs, unless that is turned off.
    presence: Option<Presence>,
    /// When the accepted EXP, and which one, was read as the session was resumed, if it was not up to date, until it is known from when the next gain
    /// counts.
    old_exp: Option<Current>,
    /// Lines for the plugin's log.
    pub log: Vec<String>,
}

impl Session {
    /// `date`: the time now, as the file has it.
    pub fn new(date: String) -> Self {
        Self {
            started: date,
            seconds: 0.0,
            first: None,
            left_out: Stretches::default(),
            net: 0,
            mesos: 0,
            lost: 0,
            fall: (None, 0),
            things: Things::default(),
            exp_rate: RateTracker::default(),
            meso_rate: RateTracker::default(),
            running_since: None,
            resumed_at: None,
            paused_at: None,
            waits_for_a_picture: false,
            presence: None,
            old_exp: None,
            log: Vec::new(),
        }
    }

    pub fn exp(&self) -> i64 {
        self.net.saturating_add(self.lost)
    }

    /// `pictures`: whether the game is in sight; no time counts before it is. `old_exp`: the accepted EXP when it is not up to date. The next gain is
    /// counted from it, so it began before the click.
    pub fn resume(&mut self, now: f64, old_exp: Option<Current>, pictures: bool) {
        if !pictures {
            self.left_out.begin("game", now);
        }
        self.left_out.end("pause", now);
        self.first.get_or_insert(now);
        for (_, bag) in self.things.bags.iter_mut() {
            bag.start = now;
        }
        (self.running_since, self.resumed_at, self.paused_at, self.old_exp) = (Some(now), Some(now), None, old_exp);
        (self.presence, self.waits_for_a_picture) = (Some(Presence::new(now)), !pictures);
    }

    /// What happens to the inventory from now on, until it is seen again, is no gain and no loss. Not part of `pause`: End pauses too, and the
    /// inventory shown just after it still counts. `another`: it can be another character's.
    pub fn forget(&mut self, another: bool) {
        for (_, bag) in self.things.bags.iter_mut() {
            bag.forget(another);
        }
    }

    pub fn pause(&mut self, now: f64) {
        if self.running_since.is_some() {
            self.left_out.begin("pause", now);
            self.left_out.end("away", now); // nobody looks for signs in a pause
            (self.running_since, self.paused_at, self.presence) = (None, Some(now), None);
        }
    }

    /// How long it ran: all the time since it began, but for what is left out.
    pub fn length(&self, now: f64) -> f64 {
        match self.first {
            Some(first) if now > first => self.seconds + now - first - self.left_out.seconds(first, now),
            _ => self.seconds,
        }
    }

    /// Looks for signs of the player in what was just drawn. `after`: the seconds without one from which on they are away, or None for never. Gives
    /// whether they were just found to be away.
    pub fn watch(&mut self, state: &State, after: Option<f64>) -> bool {
        if self.running_since.is_none() {
            return false;
        }
        let Some(after) = after else {
            self.left_out.end("away", state.time);
            self.presence = None;
            return false;
        };
        let presence = self.presence.get_or_insert_with(|| Presence::new(state.time)); // it was just turned on
        presence.away_after = after;
        let silence = presence.see(state);
        let away_since = presence.away_since();
        self.heard(silence);
        match away_since {
            Some(since) if !self.waits() => {
                self.left_out.begin("away", since);
                true
            }
            _ => false,
        }
    }

    /// A click on a button of the session: the player is there.
    pub fn clicked(&mut self, now: f64) {
        let silence = self.presence.as_mut().and_then(|presence| presence.sign(now, "a click"));
        self.heard(silence);
    }

    fn heard(&mut self, silence: Option<Silence>) {
        let Some(silence) = silence else { return };
        if silence.away {
            self.left_out.begin("away", silence.start);
            self.left_out.end("away", silence.end);
        } else {
            self.left_out.cancel("away");
        }
        if silence.end - silence.start > WORTH_A_LINE {
            self.log.push(format!("no sign of the player for {:.0} s, then {}", silence.end - silence.start, silence.sign));
        }
    }

    /// Whether the session waits for the player to come back.
    pub fn waits(&self) -> bool {
        self.left_out.goes_on("away")
    }

    /// A picture taken then: the game is in sight. An event says so too, but a click can come between it and the picture's state.
    pub fn picture(&mut self, time: f64) {
        if self.left_out.begun("game").is_some_and(|since| time > since) {
            self.left_out.end("game", time);
        }
        if self.waits_for_a_picture && self.resumed_at.is_some_and(|resumed| time > resumed) {
            self.waits_for_a_picture = false;
            if self.presence.is_some() {
                self.presence = Some(Presence::new(time)); // nobody could give a sign before it
            }
        }
    }

    /// The same the other way round, for a session that began after the event, or that no event reached.
    pub fn no_picture(&mut self, now: f64) {
        self.left_out.begin("game", now);
    }

    /// The accepted EXP at each drawing. When the old one was read again unchanged, nothing was gained before that reading, so the next gain counts. A
    /// different EXP says nothing yet: the event of its gain can still be on its way.
    pub fn exp_read(&mut self, exp: &Current) {
        if self.old_exp.as_ref().is_some_and(|old| exp.value == old.value && exp.read_at > old.read_at) {
            self.old_exp = None;
        }
    }

    /// Whether this is the gain counted from the old EXP. Only the first one is. A new stint starts from an EXP of its own. Follows `_from_old_exp`.
    fn is_of_the_old_exp(&mut self, event: &Event) -> bool {
        let is = matches!(event.kind.as_str(), "exp_progress" | "stint_started") && self.old_exp.as_ref().is_some_and(|old| event.time > old.read_at);
        if is {
            self.old_exp = None;
        }
        is
    }

    pub fn add(&mut self, event: &Event) {
        // Time without the game does not count
        match event.kind.as_str() {
            "capture_paused" | "game_window_lost" => self.left_out.begin("game", event.time),
            "capture_resumed" | "game_window_found" => self.left_out.end("game", event.time),
            _ => {}
        }
        let silence = self.presence.as_mut().and_then(|presence| presence.hear(event));
        self.heard(silence); // before its gain is counted, so that this counts in full
        let is_of_the_old_exp = self.is_of_the_old_exp(event); // also for an event from before the click: the next gain is counted from its EXP
        // Events can arrive a moment after the button was clicked
        let too_late = self.running_since.is_none() && self.paused_at.is_some_and(|paused| event.time > paused);
        if self.resumed_at.is_none_or(|resumed| event.time < resumed) || too_late {
            return;
        }
        let before = self.exp();
        let amount = event.data.get("amount").and_then(Json::whole);
        match event.kind.as_str() {
            "exp_progress" => {
                let Some(amount) = amount.filter(|_| !is_of_the_old_exp) else { return }; // that one was partly gained before the session was resumed
                self.net = self.net.saturating_add(amount);
                if amount < 0 {
                    self.fall = (Some(event.time), amount.saturating_neg());
                    self.exp_rate.add(event.time, 0.0, &self.left_out); // starts the clock, so that what a death gives back below is not taken for a gain
                }
            }
            // The fall that was counted just now, from the same picture, was this death's
            "died" | "death_updated" if self.fall.0 == Some(event.time) => {
                self.lost = self.lost.saturating_add(self.fall.1);
                self.fall = (None, 0);
            }
            "mesos_gained" => {
                let Some(amount) = amount else { return };
                self.mesos = self.mesos.saturating_add(amount);
                self.meso_rate.add(event.time, amount as f64, &self.left_out);
            }
            "item_gained" => {
                let text = |name| event.data.get(name).and_then(Json::text);
                let whole = |name| event.data.get(name).and_then(Json::whole);
                if let (Some(name), Some(count)) = (text("item"), whole("count")) {
                    self.things.gained(event.time, &Name::from(name), count, &text("category").unwrap_or("").to_lowercase(), whole("id"));
                }
            }
            _ => {}
        }
        if self.exp() != before {
            self.exp_rate.add(event.time, self.exp().saturating_sub(before) as f64, &self.left_out);
        }
    }

    /// EXP and mesos per hour over the last minutes. They stand still while no time counts.
    pub fn per_hour(&self, now: f64) -> (Option<f64>, Option<f64>) {
        (self.exp_rate.per_hour(now, &self.left_out), self.meso_rate.per_hour(now, &self.left_out))
    }

    pub fn as_kept(&mut self, now: f64) -> Object {
        Object::new()
            .with("started", self.started.as_str())
            .with("seconds", rounded(self.length(now)))
            .with("exp", self.exp())
            .with("exp_lost", self.lost)
            .with("mesos", self.mesos)
            .with("items", self.things.saved())
    }

    /// A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between. None for one that
    /// cannot be used. Follows `of_json`.
    pub fn of_json(saved: &Json) -> Option<Self> {
        let kept = kept::check(saved)?;
        let mut session = Self::new(kept.started.to_owned());
        (session.seconds, session.mesos) = (kept.seconds.max(0.0), kept.mesos);
        (session.net, session.lost) = (kept.net, kept.exp_lost);
        session.things.keep(kept.items);
        Some(session)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The old EXP was read at 9.5; the event of that very reading arrives after the click, and the gain after it is the one left out. After the Python
    /// test of this name.
    #[test]
    fn an_event_the_state_at_the_click_already_held_does_not_use_up_the_old_exp() {
        let mut session = Session::new(String::new());
        session.resume(10.0, Some(Current { value: 1400.into(), read_at: 9.5, visible: true }), true);
        for (sequence, (time, amount)) in (1..).zip([(9.5, 400), (10.25, 70), (10.5, 5)]) {
            let data = Object::new().with("amount", amount).with("across_gap", false);
            session.add(&Event { kind: "exp_progress".to_owned(), stint: 1, time, sequence, data });
        }
        assert_eq!(session.exp(), 5);
    }
}
