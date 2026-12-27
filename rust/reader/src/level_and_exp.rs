//! How the level, the EXP, HP and MP of one picture are compared with those of the pictures before. Follows `LevelAndExp` and `_AtMost` in
//! `leafpeek/builtin/status_bar.py`, where the reasons for the rules are told.
//!
//! The group does not need the level. While it is not read, how much EXP each reading's level needs (`exp_need`) tells whether two readings are of the
//! same level, of the next one, or of neither, and the group can be accepted without a level.

use types::Value;

use crate::exp_need::{EXACT, Relation, Told, may_be_same, need, relation};
use crate::panels::{Group, Resolved};

/// A value that is never above its maximum, and that maximum.
pub struct AtMost(pub &'static [&'static str; 2]);

impl Group for AtMost {
    fn values(&self) -> &'static [&'static str] {
        self.0
    }

    fn frequent(&self) -> bool {
        true
    }
}

pub struct LevelAndExp;

/// The group's values as numbers. Its fourth value, how the game writes the EXP, plays no part in the rules.
fn told(values: &[Option<Value>]) -> Told {
    let whole = |at: usize| if let Some(Some(Value::Whole(number))) = values.get(at) { Some(*number) } else { None };
    let percent = if let Some(Some(Value::Fraction(number))) = values.get(2) { Some(*number) } else { None };
    Told { level: whole(0), exp: whole(1), percent }
}

fn with_level(read: &[Option<Value>], level: Option<i64>) -> Vec<Option<Value>> {
    std::iter::once(level.map(Value::Whole)).chain(read.iter().skip(1).cloned()).collect()
}

/// The EXP fell, or the percentage rose by more than one monster gives.
fn jumps(old: Told, new: Told) -> bool {
    new.exp < old.exp || new.percent.zip(old.percent).is_some_and(|(new, old)| new - old > 15.0)
}

fn no_level(told: Told) -> Told {
    Told { level: None, ..told }
}

/// Of the same level by what it needs: a fall of the EXP is confirmed by another lower one, a rise by one as high.
fn by_exp(old: Told, held: Told, later: Told) -> Resolved {
    let confirmed = if held.exp < old.exp { later.exp < old.exp } else { later.exp >= held.exp };
    if confirmed { Resolved::Confirm } else { Resolved::Back }
}

/// Follows `_resolve_by_level`.
fn by_level(old: Told, held: Told, later: Told) -> Resolved {
    if held.level < old.level {
        return Resolved::Back; // levels never go down
    }
    if held.level > old.level {
        if later.level == old.level {
            return Resolved::Back;
        }
        return if later.level == held.level && later.exp >= held.exp { Resolved::Confirm } else { Resolved::Undecided };
    }
    if later.level != old.level { Resolved::Undecided } else { by_exp(old, held, later) }
}

impl Group for LevelAndExp {
    fn values(&self) -> &'static [&'static str] {
        &["level", "exp", "exp_percent", "exp_format"]
    }

    fn frequent(&self) -> bool {
        true
    }

    fn is_unusual(&self, old: &[Option<Value>], new: &[Option<Value>]) -> bool {
        let (old, new) = (told(old), told(new));
        match (old.level, new.level) {
            (Some(before), Some(now)) => now != before || jumps(old, new),
            (None, Some(_)) => true, // the first level read: it waits to be read again
            _ => relation(old, new) != Relation::Same || jumps(old, new),
        }
    }

    fn complete(&self, old: Option<&[Option<Value>]>, read: &[Option<Value>]) -> Option<Vec<Option<Value>>> {
        let new = told(read);
        if new.level.is_some() || read.iter().flatten().count() + 1 < self.values().len() || new.percent? < EXACT {
            return None;
        }
        // Nothing accepted yet: the reading starts the group without a level, if its need can be told.
        let Some(old) = old.map(told) else { return need(new).map(|_| with_level(read, None)) };
        if old.level.is_some() && old.exp.unwrap_or(0) == 0 {
            return Some(with_level(read, old.level)); // an EXP of 0 says nothing about the need, so any reading passes
        }
        if old.level.is_some() && old.percent? < EXACT {
            // Just after a level-up that was read, the accepted need is known only as a range.
            return may_be_same(old, new)?.then(|| with_level(read, old.level));
        }
        match relation(old, new) {
            Relation::NotTold => None,
            Relation::Same => Some(with_level(read, old.level)),
            Relation::Next if old.level.is_some() => Some(with_level(read, old.level.map(|level| level + 1))),
            _ if old.level.is_some() => None,
            _ => Some(with_level(read, None)),
        }
    }

    fn resolve(&self, old: &[Option<Value>], held: &[Option<Value>], later: &[Option<Value>]) -> Resolved {
        let (old, held, later) = (told(old), told(held), told(later));
        if old.level.is_some() && held.level.is_some() {
            return by_level(old, held, later);
        }
        let its = relation(old, held);
        let first_level = old.level.is_none() && held.level.is_some();
        if its == Relation::NotTold || its == Relation::NeedFell && !first_level {
            return Resolved::Back; // nothing to wait for: the next reading is judged on its own
        }
        if first_level {
            if later.level.is_none() {
                return Resolved::Undecided;
            }
            if later.level != held.level {
                return Resolved::Back;
            }
        }
        if its == Relation::Same {
            return if relation(old, later) == Relation::Same { by_exp(old, held, later) } else { Resolved::Undecided };
        }
        // The next level, a change that the need cannot explain, or a first level read whose need is below the accepted one's. The needs are compared
        // with the levels left out too, since `relation` compares only the levels when both are read.
        if relation(held, later) == Relation::Same && relation(no_level(held), no_level(later)) == Relation::Same && later.exp >= held.exp {
            return Resolved::Confirm;
        }
        if relation(old, later) == Relation::Same { Resolved::Back } else { Resolved::Undecided }
    }

    fn identity_signal(&self, old: &[Option<Value>], new: &[Option<Value>]) -> bool {
        let (old, new) = (told(old), told(new));
        if new.exp.is_none() || new.percent.is_none() {
            return false;
        }
        match (old.level, new.level) {
            (Some(before), Some(now)) => now < before,
            _ => relation(old, new) == Relation::NeedFell, // a level that needs less EXP is a lower level
        }
    }

    fn continuity(&self, old: &[Option<Value>], new: &[Option<Value>]) -> Option<bool> {
        let (old, new) = (told(old), told(new));
        if new.exp.is_none() || new.percent.is_none() {
            return None;
        }
        if old.level.is_some() && new.level.is_some() {
            return Some(new.level == old.level && new.exp >= old.exp);
        }
        match relation(old, new) {
            Relation::NotTold => None,
            its => Some(its == Relation::Same && new.exp >= old.exp),
        }
    }
}
