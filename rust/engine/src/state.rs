//! The running state of the game: accepted values, gaps, stints and events. Follows `leafpeek/engine/state.py`.
//!
//! `GameState` is given one observation at a time, either a picture's readings or the reason there was no picture, and returns the events. It has no
//! clock, thread or picture of its own.

use std::collections::{BTreeMap, BTreeSet};

use reader::panels::Panel;
use types::rules::{GroupCheck, Resolved, ValueDefinition};
use types::{Accepted, Data, Event, Reading, Snapshot, Value, Values};

use crate::helping::Said;
use crate::observation::{CaptureReason, GameWindow};

/// Seconds without a reading after which a change counts as crossing a gap.
const GAP: f64 = 1.0;
/// The same between two pictures in a row that both show the value: nothing was out of sight, the pictures are only far apart.
const IN_A_ROW: f64 = 1.25;
/// Seconds without any identifying panel after which the character may be a different one.
const AWAY: f64 = 10.0;
/// Seconds an identity check waits for the name.
const NAME_WAIT: f64 = 30.0;
/// Observations after which a held change is thrown away.
const UNDECIDED: u32 = 3;

/// What one picture told, by the value's name.
type Read<'a> = BTreeMap<&'static str, &'a Value>;

struct Held {
    values: Values,
    time: f64,
    undecided: u32,
    /// Some of its values were not read but worked out by the group's `complete`.
    worked_out: bool,
}

#[derive(Clone, Copy)]
enum Rules {
    Group(&'static dyn GroupCheck),
    Single(ValueDefinition),
}

/// Values that are accepted together: a group's, or a single one.
struct Unit {
    names: Vec<&'static str>,
    rules: Rules,
    accepted: Option<Values>,
    /// When the accepted values were last read.
    read_at: f64,
    /// When the values were last read at all.
    seen_at: Option<f64>,
    /// They were not seen for a while, and nothing has been accepted since.
    gap: bool,
    held: Option<Held>,
    /// A change whose values were partly worked out, not read, was accepted: the values before it, while no reading has read them all since.
    before: Option<Values>,
    /// A reading that takes that change back, waiting for a second one that agrees.
    undoing: Option<Values>,
}

impl Unit {
    fn new(names: Vec<&'static str>, rules: Rules) -> Self {
        Self { names, rules, accepted: None, read_at: 0.0, seen_at: None, gap: false, held: None, before: None, undoing: None }
    }

    fn group(&self) -> Option<&'static dyn GroupCheck> {
        if let Rules::Group(group) = self.rules { Some(group) } else { None }
    }

    fn is_unusual(&self, old: &Values, new: &Values) -> bool {
        match self.rules {
            Rules::Group(group) => group.is_unusual(old, new),
            Rules::Single(one) => old.get(one.name).zip(new.get(one.name)).is_none_or(|(old, new)| (one.is_unusual)(old, new)),
        }
    }

    fn resolve(&self, old: &Values, held: &Values, later: &Values) -> Resolved {
        match self.rules {
            Rules::Group(group) => group.resolve(old, held, later),
            Rules::Single(one) => match (old.get(one.name), held.get(one.name), later.get(one.name)) {
                (Some(old), Some(held), Some(later)) => (one.resolve)(old, held, later),
                _ => Resolved::Undecided,
            },
        }
    }

    /// Those of this unit's values that were read.
    fn read(&self, read: &Read) -> Values {
        Values(self.names.iter().map(|name| (*name, read.get(name).map(|value| (*value).clone()))).collect())
    }

    /// This unit's values in a picture, or None when they are not known.
    fn complete(&self, read: &Read) -> Option<Values> {
        let found = self.read(read);
        if found.0.iter().all(|(_, value)| value.is_some()) {
            return Some(found);
        }
        if found.0.iter().all(|(_, value)| value.is_none()) {
            return None;
        }
        // In the order of the names, so that two that are equal compare as equal. One with another name counts for nothing.
        let mut all = self.group()?.complete(self.accepted.as_ref(), &found)?;
        let whole = all.0.len() == self.names.len() && self.names.iter().all(|name| all.has(name));
        all.0.sort_by_key(|(name, _)| self.names.iter().position(|its| its == name));
        whole.then_some(all)
    }

    fn forget(&mut self) {
        *self = Self { read_at: self.read_at, ..Self::new(std::mem::take(&mut self.names), self.rules) };
    }
}

/// An identity check in progress.
#[derive(Default)]
struct Check {
    /// A different name, read once.
    name: Option<Value>,
    /// Whether the level and EXP look like the same character, when they last could tell.
    same: Option<bool>,
    /// Seconds with a visible status bar.
    visible: f64,
    /// The last picture, if it showed one.
    seen_at: Option<f64>,
}

/// One observation's events before they have numbers, which depend on their order.
#[derive(Default)]
struct Events {
    stint: Vec<Event>,
    other: Vec<Event>,
    values: Vec<Event>,
}

/// What an observation says beside its readings.
#[derive(Default, Clone, Copy)]
pub struct Beside<'a> {
    /// The picture is the last one once more. Its readings keep the values current but are no second reading: they neither confirm a held change or a
    /// different name, nor count against it.
    pub again: bool,
    /// The values that were not looked for, in a picture sent in parts. They stay as they are, and a group that has one of them is not judged.
    pub unseen: Option<&'a BTreeSet<&'static str>>,
    /// The values that were not read since nobody needs them. They are forgotten, with the groups that have one of them.
    pub unneeded: Option<&'a BTreeSet<&'static str>>,
}

fn read_in<'a>(readings: &'a BTreeMap<&'static str, Reading>) -> Read<'a> {
    readings.iter().filter_map(|(name, reading)| Some((*name, reading.value.as_ref()?))).collect()
}

fn among(names: Option<&BTreeSet<&'static str>>, name: &str) -> bool {
    names.is_some_and(|names| names.contains(name))
}

pub struct GameState {
    units: Vec<Unit>,
    identity: Option<&'static str>,
    /// The values that share a panel with the identifying one: when none of them is read, the panel is away.
    panel: BTreeSet<&'static str>,
    sequence: i64,
    stint: i64,
    window: Option<GameWindow>,
    paused: Option<(f64, CaptureReason)>,
    panel_seen: Option<f64>,
    check: Option<Check>,
    visible: BTreeSet<&'static str>,
    again: bool,
    /// When the picture before was taken; None when there was none since a failed capture.
    last_picture: Option<f64>,
}

impl GameState {
    /// For the values of these panels.
    pub fn new(panels: &[&dyn Panel]) -> Self {
        let mut units: Vec<Unit> = Vec::new();
        let definitions: Vec<ValueDefinition> = panels.iter().flat_map(|panel| panel.values()).copied().collect();
        let mut taken: BTreeSet<&str> = panels.iter().flat_map(|panel| panel.checks()).flat_map(|group| group.values()).copied().collect();
        for panel in panels {
            units.extend(panel.checks().iter().map(|group| Unit::new(group.values().to_vec(), Rules::Group(*group))));
            for name in panel.readers().iter().flat_map(|reader| reader.produces()) {
                if taken.insert(name) {
                    let its = definitions.iter().rev().find(|one| one.name == *name).copied();
                    units.push(Unit::new(vec![name], Rules::Single(its.unwrap_or(ValueDefinition::new(name)))));
                }
            }
        }
        let identity = definitions.iter().find(|one| one.identity).map(|one| one.name);
        let produced = |panel: &&&dyn Panel| panel.readers().iter().flat_map(|reader| reader.produces()).copied().collect::<BTreeSet<_>>();
        let panel = panels.iter().map(|panel| produced(&panel)).find(|names| identity.is_some_and(|name| names.contains(name))).unwrap_or_default();
        Self {
            units,
            identity,
            panel,
            sequence: 0,
            stint: 0,
            window: None,
            paused: None,
            panel_seen: None,
            check: None,
            visible: BTreeSet::new(),
            again: false,
            last_picture: None,
        }
    }

    /// The accepted values. One accepted as not known is left out, as if never accepted.
    pub fn snapshot(&self) -> Snapshot {
        let mut all = Vec::new();
        for unit in &self.units {
            for (name, value) in unit.accepted.iter().flat_map(|values| &values.0).filter(|(_, value)| value.is_some()) {
                all.push((*name, Accepted { value: value.clone(), read_at: unit.read_at, visible: self.visible.contains(name) }));
            }
        }
        Snapshot(all)
    }

    /// Takes what was read from a picture, and gives the events.
    pub fn observe(&mut self, time: f64, window: &GameWindow, readings: &BTreeMap<&'static str, Reading>, beside: Beside) -> Vec<Event> {
        self.again = beside.again;
        for unit in &mut self.units {
            if unit.names.iter().any(|name| among(beside.unneeded, name)) {
                unit.forget();
            }
        }
        let mut out = Events::default();
        if self.window.as_ref().is_some_and(|known| known.id != window.id) {
            self.lose_window(&mut out, time, "another_window");
        }
        if self.window.is_none() {
            self.start(&mut out, time, window);
            out.other.push(self.event("game_window_found", time, [("size", size(window))]));
        }
        self.window = Some(window.clone());
        if let Some((since, reason)) = self.paused.take() {
            out.other.push(self.event("capture_resumed", time, [("reason", reason.word().into()), ("length", (time - since).into())]));
        }
        let read = read_in(readings);
        let still = self.visible.iter().filter(|name| among(beside.unseen, name)).copied();
        self.visible = still.chain(read.keys().copied()).filter(|name| !among(beside.unneeded, name)).collect();
        let bar = self.panel.iter().any(|name| read.contains_key(name));
        if !bar && let Some(check) = &mut self.check {
            check.seen_at = None;
        }
        if self.same_character(&mut out, time, &read, bar) {
            for at in 0..self.units.len() {
                let Some(unit) = self.units.get(at) else { continue };
                if unit.names.iter().any(|name| among(beside.unseen, name) || among(beside.unneeded, name)) {
                    continue;
                }
                if let Some(new) = unit.complete(&read) {
                    let worked_out = unit.names.iter().any(|name| !read.contains_key(name));
                    self.judge(&mut out, time, at, new, worked_out);
                }
            }
        } else {
            self.visible.clear(); // nothing read now is accepted, so no old value is current
        }
        if bar {
            self.panel_seen = Some(time);
        }
        self.last_picture = Some(time);
        self.number(out)
    }

    /// What of a picture between two looks may be shown: the values that a look would take from it at once, those that belong together in one `Values`. It
    /// goes by the same rules as `observe` and can change nothing, so it never confirms a change that has to wait: only the looks do. None when nothing of the
    /// picture may be shown, since it can be of another character or of another window.
    ///
    /// Values that no look has accepted yet are left out, so the first of a character always come from a look.
    pub fn glance(&self, time: f64, window: &GameWindow, readings: &BTreeMap<&'static str, Reading>) -> Option<Vec<Values>> {
        let here = self.paused.is_none() && self.window.as_ref().is_some_and(|known| known.id == window.id);
        let read = read_in(readings);
        let bar = self.panel.iter().any(|name| read.contains_key(name));
        let (known, name) = self.names(&read);
        let same = known.is_some() && known == name || !self.doubtful(time, &read, bar);
        if !here || self.check.is_some() || !same {
            return None;
        }
        let shown = |unit: &Unit| {
            let (old, new) = (unit.accepted.as_ref()?, unit.complete(&read)?);
            // It speaks against a change that was accepted by values never read: `judge` waits for a second such reading too.
            let against = unit.before.as_ref().is_some_and(|before| unit.resolve(before, old, &new) == Resolved::Back);
            (!against && !unit.is_unusual(old, &new)).then_some(new)
        };
        Some(self.units.iter().filter_map(shown).collect())
    }

    /// Whether these values, which `glance` gave for a picture taken then, are newer than all that the looks know: no look has read them since, and the
    /// character is still the same.
    pub fn unread_since(&self, values: &Values, time: f64) -> bool {
        let its = |unit: &&Unit| values.0.first().is_some_and(|(name, _)| unit.names.contains(name));
        self.units.iter().find(its).and_then(|unit| unit.seen_at).is_some_and(|seen| seen < time)
    }

    /// Takes that there was no picture, and gives the events.
    pub fn no_picture(&mut self, time: f64, reason: CaptureReason) -> Vec<Event> {
        let mut out = Events::default();
        self.visible.clear();
        self.last_picture = None;
        if self.window.is_none() {
            return Vec::new();
        }
        if let Some(check) = &mut self.check {
            check.seen_at = None;
        }
        if reason == CaptureReason::WindowGone {
            self.lose_window(&mut out, time, "window_gone");
        } else if self.paused.is_none() {
            self.paused = Some((time, reason));
            out.other.push(self.event("capture_paused", time, [("reason", reason.word().into())]));
        }
        self.number(out)
    }

    /// An event of another part of the engine, with the next number.
    pub fn make(&mut self, kind: &'static str, time: f64, frequent: bool, data: impl Into<Said>) -> Event {
        self.sequence += 1;
        Event { frequent, sequence: self.sequence, ..self.event(kind, time, data) }
    }

    /// A problem outside the game, as an event.
    pub fn report(&mut self, time: f64, text: &str) -> Vec<Event> {
        vec![self.make("problem", time, false, [("text", text.into())])]
    }

    // Stints

    fn start(&mut self, out: &mut Events, time: f64, window: &GameWindow) {
        self.stint += 1;
        self.units.iter_mut().for_each(Unit::forget);
        (self.check, self.panel_seen) = (None, None);
        out.stint.push(self.event("stint_started", time, [("size", size(window))]));
    }

    fn end(&self, out: &mut Events, time: f64, reason: &str) {
        let name = self.accepted("character_name").cloned();
        out.stint.push(self.event("stint_ended", time, [("reason", reason.into()), ("character_name", name.into())]));
    }

    fn lose_window(&mut self, out: &mut Events, time: f64, reason: &str) {
        self.end(out, time, reason);
        out.other.push(self.event("game_window_lost", time, []));
        (self.window, self.paused) = (None, None);
    }

    fn accepted(&self, name: &str) -> Option<&Value> {
        let unit = self.units.iter().find(|unit| unit.names.contains(&name))?;
        unit.accepted.as_ref()?.get(name)
    }

    /// The accepted value that tells characters apart, and the one of this picture.
    fn names<'a>(&'a self, read: &Read<'a>) -> (Option<&'a Value>, Option<&'a Value>) {
        (self.identity.and_then(|identity| self.accepted(identity)), self.identity.and_then(|identity| read.get(identity).copied()))
    }

    /// The identifying panel comes back after so long that the character may be a different one.
    fn away(&self, time: f64, bar: bool) -> bool {
        bar && self.panel_seen.is_some_and(|seen| time - seen > AWAY)
    }

    /// Whether a picture that does not show the known name may be of another character.
    fn doubtful(&self, time: f64, read: &Read, bar: bool) -> bool {
        let (known, name) = self.names(read);
        self.away(time, bar) || known.is_some() && name.is_some() || self.asked(read, |group, old, new| group.identity_signal(old, new)).contains(&true)
    }

    /// Whether this picture's values may be judged, which an identity check prevents. `bar`: something of the identifying panel was read.
    fn same_character(&mut self, out: &mut Events, time: f64, read: &Read, bar: bool) -> bool {
        let (known, name) = self.names(read);
        let (known, name) = (known.cloned(), name.cloned());
        if known.is_some() && name == known {
            if self.check.is_some() {
                self.finish(out, time, "same_character");
            }
            return true;
        }
        let another = known.is_some() && name.is_some();
        let away = self.away(time, bar);
        if self.check.is_none() {
            if !self.doubtful(time, read, bar) {
                return true;
            }
            out.other.push(self.event("identity_check_started", time, []));
        }
        let answers = self.asked(read, |group, old, new| group.continuity(old, new));
        let now = if answers.contains(&Some(false)) { Some(false) } else { answers.contains(&Some(true)).then_some(true) };
        // After the panel was away it may be yet another character, so what was seen before does not count.
        let check = self.check.take().filter(|_| !away).unwrap_or_default();
        let check = self.check.insert(check);
        if bar {
            check.visible += check.seen_at.map_or(0.0, |seen| time - seen);
            check.seen_at = Some(time);
        }
        let waited = check.visible >= NAME_WAIT;
        check.same = now.or(check.same);
        let same = check.same == Some(true);
        if another {
            if name == check.name && !self.again {
                self.replace(out, time, "character_changed");
                return true;
            }
            check.name.clone_from(&name);
        }
        let named = known.is_none() && name.is_some();
        if !waited && !(named && now.is_some()) {
            return false;
        }
        if waited && !named {
            let text = "The character's name could not be read, so its level and EXP decided whether it is the same character.";
            out.other.push(self.event("problem", time, [("text", text.into())]));
        }
        if same && !another {
            self.finish(out, time, "same_character");
        } else {
            self.replace(out, time, "character_unknown");
        }
        true
    }

    /// The answers of the groups' identity rules: of those with accepted values and at least one value read.
    fn asked<T>(&self, read: &Read, ask: impl Fn(&dyn GroupCheck, &Values, &Values) -> T) -> Vec<T> {
        let mut answers = Vec::new();
        for unit in &self.units {
            if let (Some(group), Some(old)) = (unit.group(), &unit.accepted) {
                let new = unit.read(read);
                if new.0.iter().any(|(_, value)| value.is_some()) {
                    answers.push(ask(group, old, &new));
                }
            }
        }
        answers
    }

    fn finish(&mut self, out: &mut Events, time: f64, outcome: &str) {
        out.other.push(self.event("identity_check_ended", time, [("outcome", outcome.into())]));
        self.check = None;
    }

    fn replace(&mut self, out: &mut Events, time: f64, reason: &str) {
        self.end(out, time, reason);
        if let Some(window) = self.window.clone() {
            self.start(out, time, &window);
        }
        self.finish(out, time, "different_character");
    }

    // Values

    fn judge(&mut self, out: &mut Events, time: f64, at: usize, new: Values, worked_out: bool) {
        let (again, last) = (self.again, self.last_picture);
        let Some(unit) = self.units.get_mut(at) else { return };
        let limit = if unit.seen_at == last { IN_A_ROW } else { GAP };
        unit.gap = unit.gap || unit.seen_at.is_some_and(|seen| time - seen > limit);
        unit.seen_at = Some(time);
        let Some(mut accepted) = unit.accepted.clone() else { return self.accept(out, time, at, new, time) };
        if again && (unit.held.is_some() || unit.undoing.is_some()) {
            return; // the same picture as the one that made it held: neither a second reading nor one against it
        }
        if let Some(before) = unit.before.clone() {
            // `new` can be a reading against a change whose values were partly worked out. The rules are asked as if that change were still held: a
            // reading they would take it back with waits, and a second that agrees with it replaces the accepted values. Follows `_undo`.
            if unit.resolve(&before, &accepted, &new) == Resolved::Back {
                if unit.undoing.as_ref().is_some_and(|undoing| unit.resolve(&before, undoing, &new) == Resolved::Confirm) {
                    (unit.before, unit.undoing, unit.held) = (None, None, None);
                    self.accept(out, time, at, new, time);
                } else {
                    unit.undoing = Some(new);
                }
                return;
            }
            unit.undoing = None;
            if !worked_out {
                unit.before = None; // every value read, and not against the change: it holds as a read one does
            }
        }
        if let Some(mut held) = unit.held.take() {
            match unit.resolve(&accepted, &held.values, &new) {
                Resolved::Undecided => {
                    held.undecided += 1;
                    if held.undecided < UNDECIDED {
                        unit.held = Some(held);
                    }
                    return;
                }
                Resolved::Back => {}
                Resolved::Confirm => {
                    if held.worked_out && worked_out {
                        unit.before = Some(accepted); // confirmed by values never read: a later reading may still undo them
                    }
                    accepted = held.values.clone();
                    self.accept(out, time, at, held.values, held.time);
                }
            }
        }
        let Some(unit) = self.units.get_mut(at) else { return };
        if new == accepted {
            (unit.read_at, unit.gap) = (time, false);
        } else if unit.is_unusual(&accepted, &new) {
            unit.held = Some(Held { values: new, time, undecided: 0, worked_out });
        } else {
            self.accept(out, time, at, new, time);
        }
    }

    fn accept(&mut self, out: &mut Events, time: f64, at: usize, new: Values, read_at: f64) {
        let Some(unit) = self.units.get_mut(at) else { return };
        let (old, across_gap) = (unit.accepted.replace(new.clone()), unit.gap);
        (unit.read_at, unit.gap) = (read_at, false);
        let frequent = match unit.rules {
            Rules::Group(group) => group.frequent(),
            Rules::Single(ValueDefinition { announced: false, .. }) => return,
            Rules::Single(one) => one.frequent,
        };
        let first = old.is_none();
        let data = [("old", old.into()), ("new", new.into()), ("first", first.into()), ("across_gap", across_gap.into())];
        let event = self.event("value_changed", time, data);
        out.values.push(Event { frequent, ..event });
    }

    // Events

    /// An event that still needs its number.
    fn event(&self, kind: &'static str, time: f64, data: impl Into<Said>) -> Event {
        Event { kind, stint: self.stint, time, sequence: 0, data: data.into(), frequent: false }
    }

    fn number(&mut self, out: Events) -> Vec<Event> {
        let mut events = [out.stint, out.other, out.values].concat();
        for event in &mut events {
            self.sequence += 1;
            event.sequence = self.sequence;
        }
        events
    }
}

fn size(window: &GameWindow) -> Data {
    Data::Numbers(vec![window.drawing.width.into(), window.drawing.height.into()])
}
