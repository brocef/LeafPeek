//! Level-ups and EXP progress (design sections 8.1 and 8.2). Follows `leafpeek/helpers/exp.py`.

use engine::{Emit, Helper, Now};
use reader::{Relation, Told, need, relation};
use types::{Data, Event, Value};

/// A change of level and EXP that was accepted.
pub(crate) struct Change {
    pub old: Told,
    pub new: Told,
    pub across_gap: bool,
}

fn told(event: &Event, side: &str) -> Told {
    let values = event.get(side).and_then(Data::values);
    let value = |name| values.and_then(|values| values.get(name));
    let whole = |name| if let Some(Value::Whole(number)) = value(name) { Some(*number) } else { None };
    let percent = if let Some(Value::Fraction(number)) = value("exp_percent") { Some(*number) } else { None };
    Told { level: whole("level"), exp: whole("exp"), percent }
}

/// Whether the event says that this is so.
pub(crate) fn is_true(event: &Event, name: &str) -> bool {
    event.get(name).and_then(Data::truth) == Some(true)
}

/// The accepted changes of level and EXP. First values are not changes. Follows `_changes`.
pub(crate) fn changes(events: &[Event]) -> impl Iterator<Item = Change> {
    let with_level = |event: &Event| event.get("new").and_then(Data::values).is_some_and(|values| values.has("level"));
    let its = events.iter().filter(move |event| event.kind == "value_changed" && with_level(event) && !is_true(event, "first"));
    its.map(|event| Change { old: told(event, "old"), new: told(event, "new"), across_gap: is_true(event, "across_gap") })
}

#[derive(Debug, Clone, Copy, Default)]
pub struct LevelUps;

impl Helper for LevelUps {
    fn on_observation(&mut self, now: &Now, emit: &mut Emit) -> Result<(), String> {
        for Change { old, new, across_gap } in changes(now.events) {
            if !matches!(relation(old, new), Relation::Next | Relation::Jump) {
                continue;
            }
            // The levels where known. Told by the need alone, the level-up is one level: with one level known, the other is one apart, and with neither
            // known, both are None.
            let before = old.level.or(new.level.map(|level| level - 1));
            let after = new.level.or(old.level.map(|level| level + 1));
            emit("level_up", vec![("old", before.into()), ("new", after.into()), ("across_gap", across_gap.into())]);
        }
        Ok(())
    }
}

/// The EXP between two readings.
struct Amount {
    /// None when it cannot be told.
    exp: Option<i64>,
    estimated: bool,
    /// Why there is no amount.
    reason: Option<&'static str>,
}

impl Amount {
    fn of(exp: i64, estimated: bool) -> Self {
        Self { exp: Some(exp), estimated, reason: None }
    }

    fn none(reason: &'static str) -> Self {
        Self { exp: None, estimated: false, reason: Some(reason) }
    }

    /// The levels decide when both are known; otherwise how much EXP each reading's level needs. Follows `ExpProgress._amount`.
    fn between(old: Told, new: Told, told: Relation) -> Result<Self, String> {
        let exp = |of: Told| of.exp.ok_or("a change of level and EXP without the EXP");
        Ok(match told {
            Relation::Same => Self::of(exp(new)? - exp(old)?, false),
            Relation::Next if old.percent.is_none_or(|percent| percent == 0.0) => Self::none("table_missing"),
            // Without a table, the EXP and its percentage tell how much the old level needed. The need is None only for an EXP of 0
            Relation::Next => {
                let left = (need(old).unwrap_or(0.0) - exp(old)? as f64).round_ties_even() as i64;
                Self::of(left.max(0) + exp(new)?, true)
            }
            Relation::Jump | Relation::Lower => Self::none("table_missing"),
            _ => Self::none("level_unknown"), // the change cannot be told without the level
        })
    }
}

#[derive(Debug, Clone, Default)]
pub struct ExpProgress {
    gained: i64,
    lost: i64,
    /// The values before the last level-up counted, and the EXP counted since them. A level worked out from the EXP can give way to the old level read
    /// twice (design 7.2): the change back to it then takes back what was counted for nothing.
    up: Option<(Told, i64)>,
}

impl Helper for ExpProgress {
    fn on_observation(&mut self, now: &Now, emit: &mut Emit) -> Result<(), String> {
        if now.events.iter().any(|event| event.kind == "stint_started") {
            *self = Self::default();
        }
        for Change { old, new, across_gap } in changes(now.events) {
            let told = relation(old, new);
            let mut amount = Amount::between(old, new, told)?;
            match self.up {
                Some((before, counted)) if matches!(told, Relation::Lower | Relation::NeedFell) && relation(before, new) == Relation::Same => {
                    let (now, before) = new.exp.zip(before.exp).ok_or("a level-up without its EXP")?;
                    amount = Amount::of(now - before - counted, true);
                    self.up = None;
                }
                _ if matches!(told, Relation::Next | Relation::Jump) => self.up = amount.exp.map(|exp| (old, exp)),
                up => self.up = up.zip(amount.exp).map(|((before, counted), exp)| (before, counted + exp)),
            }
            if amount.exp == Some(0) {
                continue;
            }
            if let Some(exp) = amount.exp {
                self.gained += exp.max(0);
                self.lost += (-exp).max(0);
            }
            let data = vec![
                ("amount", amount.exp.into()),
                ("estimated", amount.estimated.into()),
                ("reason", amount.reason.into()),
                ("across_gap", across_gap.into()),
                ("gained", self.gained.into()),
                ("lost", self.lost.into()),
                ("net", (self.gained - self.lost).into()),
            ];
            emit("exp_progress", data);
        }
        Ok(())
    }
}
