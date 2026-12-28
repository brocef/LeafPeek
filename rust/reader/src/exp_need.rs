//! How two readings of the level and EXP stand to each other, told from the levels or, when either is not read, from each level's need.
//! Follows `leafpeek/builtin/exp_need.py`, where the reasons for the numbers are.
//!
//! A level's need is the EXP it needs, worked out from one reading as EXP x 100 / percentage. Each level needs more than the one before.
//! The analysis of one picture does not ask this; what compares pictures with each other will.

/// Percent: the game rounds the percentage to the nearest hundredth, so the true one is this far from it at most.
const HALF: f64 = 0.005;
/// How much wider a range of needs is taken to be.
const MARGIN: f64 = 1.005;
/// Percent from which the EXP and its percentage tell well enough how much EXP the level needs.
pub const EXACT: f64 = 0.5;

/// What one picture told. None is what was not read.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Told {
    pub level: Option<i64>,
    pub exp: Option<i64>,
    pub percent: Option<f64>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Relation {
    /// The same level.
    Same,
    /// The next level.
    Next,
    /// A lower level, both read.
    Lower,
    /// Two or more levels up, both read.
    Jump,
    /// The readings cannot tell yet.
    NotTold,
    /// The new level needs less than the old one, which levels never do.
    NeedFell,
    /// Anything else.
    Unexplained,
}

/// The EXP and the percentage, when both are there and neither is 0.
fn both(told: Told) -> Option<(f64, f64)> {
    let (exp, percent) = (told.exp?, told.percent?);
    (exp != 0 && percent != 0.0).then_some((exp as f64, percent))
}

/// The EXP that the reading's level needs, or None when its EXP or percentage is missing or 0.
pub fn need(told: Told) -> Option<f64> {
    both(told).map(|(exp, percent)| exp * 100.0 / percent)
}

/// The lowest and the highest need that the percentage, as the game rounds it, allows for the EXP.
fn needs(exp: f64, percent: f64) -> (f64, f64) {
    (exp * 100.0 / (percent + HALF), if percent > HALF { exp * 100.0 / (percent - HALF) } else { f64::INFINITY })
}

/// Whether one need fits both readings, whatever their percentages; None when an EXP or a percentage was not read.
pub fn may_be_same(old: Told, new: Told) -> Option<bool> {
    let (old_low, old_high) = needs(old.exp? as f64, old.percent?);
    let (new_low, new_high) = needs(new.exp? as f64, new.percent?);
    Some(new_low <= old_high * MARGIN && old_low <= new_high * MARGIN)
}

/// How a new reading stands to an old one: by the levels when both are read, otherwise by the needs. Below `EXACT` percent the last digit alone
/// can move the need too far to tell anything.
pub fn relation(old: Told, new: Told) -> Relation {
    if let (Some(before), Some(now)) = (old.level, new.level) {
        return match now - before {
            0 => Relation::Same,
            1 => Relation::Next,
            ..0 => Relation::Lower,
            _ => Relation::Jump,
        };
    }
    let (Some((old_exp, old_percent)), Some((new_exp, new_percent))) = (both(old), both(new)) else { return Relation::NotTold };
    if old_percent < EXACT || new_percent < EXACT {
        return Relation::NotTold;
    }
    if may_be_same(old, new) == Some(true) {
        return Relation::Same;
    }
    let more = (new_exp * 100.0 / new_percent) / (old_exp * 100.0 / old_percent);
    // A level-up takes the EXP back towards 0.
    if 1.03 < more && more < 1.35 && new_exp < old_exp {
        return Relation::Next;
    }
    if more < 1.0 { Relation::NeedFell } else { Relation::Unexplained }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn told(level: i64, exp: i64, percent: f64) -> Told {
        Told { level: (level > 0).then_some(level), exp: Some(exp), percent: Some(percent) }
    }

    /// Python's answers. 200,000 random pairs were compared too (2026-12-27).
    #[test]
    fn two_readings_stand_to_each_other_as_in_python() {
        let old = told(0, 100_000, 50.0);
        for (new, its) in [
            (told(0, 100_100, 50.05), Relation::Same),
            (told(0, 2_200, 1.0), Relation::Next),
            (told(0, 110_000, 50.0), Relation::Unexplained),
            (told(0, 80_000, 50.0), Relation::NeedFell),
            (told(0, 900, 0.49), Relation::NotTold),
            (told(0, 0, 50.0), Relation::NotTold),
        ] {
            assert_eq!(relation(old, new), its, "{new:?}");
        }
        let levels = [40, 41, 42, 43].map(|level| relation(told(41, 1, 1.0), told(level, 1, 1.0)));
        assert_eq!(levels, [Relation::Lower, Relation::Same, Relation::Next, Relation::Jump]);
        // Just after a level-up the range of needs is wide.
        assert_eq!(may_be_same(told(0, 20, 0.01), told(0, 1_500, 0.5)), Some(true));
        assert_eq!((need(old), need(Told::default()), may_be_same(old, Told::default())), (Some(200_000.0), None, None));
    }
}
