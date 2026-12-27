//! Deaths (design section 8.3). Follows `leafpeek/helpers/deaths.py`.

use engine::{Emit, Helper, Now};
use reader::{Relation, relation};
use types::{Accepted, Data, Event, Value};

use crate::exp::{changes, is_true};

/// Looks at an HP of 0 for which a death waits for the EXP loss.
const PATIENCE: i64 = 3;
/// Seconds. An identity check this short that finds the same character hid no death: a death and its revival take longer (HP stays 0 until the death
/// dialog is answered, then the move to town). Twice `GAP` on purpose.
const SHORT_CHECK: f64 = 2.0;
/// At 1 picture a second, the fewest a player can choose, a check of this many pictures lasts a little more than `SHORT_CHECK` and is as short.
const SHORT_LOOKS: i64 = 2;
/// Seconds without a reading after which a change counts as crossing a gap. As `GAP` and `IN_A_ROW` in `leafpeek/engine/state.py`.
const GAP: f64 = 1.0;
/// The same between two pictures in a row that both show the value.
const IN_A_ROW: f64 = 1.25;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
enum Life {
    #[default]
    Alive,
    PossiblyDead,
    Dead,
}

#[derive(Debug, Clone, Default)]
pub struct Deaths {
    /// When an identity check began, and whether HP was out of sight then.
    check_began: Option<(f64, bool)>,
    /// The pictures of the check so far.
    check_looks: i64,
    /// Whether pictures came more than `GAP` apart when it began, as they do at 1 a second.
    check_slow: bool,
    state: Life,
    /// Whether this death was told.
    announced: bool,
    waited: i64,
    lost: i64,
    /// The last death was told without its EXP loss.
    loss_to_come: bool,
    /// HP was out of sight at some time since the EXP last changed.
    hp_unseen: bool,
    /// When HP was last read, in the last observation that showed it.
    hp_seen_at: Option<f64>,
}

/// An HP that the last picture showed, and when it was read.
fn shown(hp: Option<&Accepted>) -> Option<(i64, f64)> {
    match hp? {
        Accepted { value: Some(Value::Whole(hp)), read_at, visible: true } => Some((*hp, *read_at)),
        _ => None,
    }
}

impl Deaths {
    fn start(&mut self) {
        *self = Self { check_looks: self.check_looks, check_slow: self.check_slow, ..Self::default() };
    }

    fn hear(&mut self, event: &Event, hp: Option<i64>) {
        match event.kind {
            "stint_started" => self.start(),
            "identity_check_started" => {
                // Measured from the check's first frame, as at the usual rate the frame before it showed HP; after frames far apart, from the last frame
                // that showed HP, since nothing was seen in between either.
                let since = self.hp_seen_at.map(|seen_at| event.time - seen_at);
                let far = since.is_some_and(|since| since > IN_A_ROW);
                let began = self.hp_seen_at.filter(|_| far).unwrap_or(event.time);
                self.check_began = Some((began, self.hp_unseen));
                (self.check_looks, self.check_slow) = (0, !far && since.is_some_and(|since| since > GAP));
            }
            "identity_check_ended" => {
                if let Some((began, unseen)) = self.check_began.take()
                    && event.get("outcome").and_then(Data::text) == Some("same_character")
                    && self.is_short(event.time - began, hp)
                {
                    // A short check held HP back, but a death in it would still show HP 0 now, so its frames count for nothing.
                    self.hp_unseen = unseen;
                }
            }
            "value_changed" if is_true(event, "first") && event.get("new").and_then(Data::values).and_then(|new| new.get("hp")) == Some(&Value::Whole(0)) => {
                self.state = Life::Dead; // it died before the stint started
            }
            _ => {}
        }
    }

    fn is_short(&self, length: f64, hp: Option<i64>) -> bool {
        // A longer check with an HP of 0 before it or at its end is no misread name: the character died about then.
        let alive = self.state == Life::Alive && hp != Some(0);
        length <= SHORT_CHECK || alive && self.check_slow && self.check_looks <= SHORT_LOOKS && length <= SHORT_LOOKS as f64 * IN_A_ROW
    }

    fn follow_hp(&mut self, hp: Option<i64>, new: bool, emit: &mut Emit) {
        if hp == Some(0) {
            if self.state == Life::Alive {
                (self.state, self.waited, self.lost) = (Life::PossiblyDead, 0, 0);
            }
            self.waited += i64::from(new);
        } else if hp.is_some() && self.state != Life::Alive {
            if self.announced {
                emit("revived", Vec::new());
            }
            self.loss_to_come = self.announced && self.lost == 0;
            (self.state, self.announced) = (Life::Alive, false);
        }
    }

    fn fall(&mut self, loss: i64, across_gap: bool, emit: &mut Emit) {
        if self.state == Life::Dead {
            if self.announced {
                self.lost += loss;
                emit("death_updated", vec![("exp_lost", self.lost.into())]);
            }
        } else if self.loss_to_come {
            emit("death_updated", vec![("exp_lost", loss.into())]);
        } else if self.state == Life::PossiblyDead || self.hp_unseen {
            self.lost = loss;
            self.die(Some(loss), across_gap, emit);
        }
        // Otherwise HP was above 0 all the time, so the EXP had been misread.
    }

    fn die(&mut self, exp_lost: Option<i64>, across_gap: bool, emit: &mut Emit) {
        (self.state, self.announced) = (Life::Dead, true);
        emit("died", vec![("exp_lost", exp_lost.into()), ("across_gap", across_gap.into())]);
    }
}

impl Helper for Deaths {
    fn on_observation(&mut self, now: &Now, emit: &mut Emit) -> Result<(), String> {
        let shown = shown(now.state.get("hp"));
        let hp = shown.map(|(hp, _)| hp);
        for event in now.events {
            self.hear(event, hp);
        }
        self.check_looks += i64::from(self.check_began.is_some());
        // False when this picture was not searched for the status bar
        let new = shown.is_some_and(|(_, read_at)| Some(read_at) != self.hp_seen_at);
        self.hp_unseen |= shown.is_none();
        if let Some((_, read_at)) = shown {
            // Frames that arrive far apart with nothing between: a death and its revival take more than SHORT_CHECK, so a longer time between two frames
            // showing HP may hide one. A check that ended in this observation has already decided for its own frames.
            let ended = now.events.iter().any(|event| event.kind == "identity_check_ended");
            self.hp_unseen |= !ended && self.hp_seen_at.is_some_and(|seen_at| read_at - seen_at > SHORT_CHECK);
            self.hp_seen_at = Some(read_at);
        }
        self.follow_hp(hp, new, emit);
        // A death never lowers the level: a fall that comes with a lower level, or a need that fell, takes back EXP counted for a level-up that gave way.
        // It is no death, and leaves a death that still waits for its loss waiting.
        let undone = changes(now.events).any(|change| matches!(relation(change.old, change.new), Relation::Lower | Relation::NeedFell));
        for event in now.events.iter().filter(|event| event.kind == "exp_progress" && !undone) {
            if let Some(amount) = event.get("amount").and_then(Data::whole).filter(|amount| *amount < 0) {
                self.fall(-amount, is_true(event, "across_gap"), emit);
            }
            (self.loss_to_come, self.hp_unseen) = (false, false);
        }
        if self.state == Life::PossiblyDead && self.waited > PATIENCE {
            self.die(None, false, emit);
        }
        Ok(())
    }
}
