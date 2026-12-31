//! The Report menu (docs/recordings.md, "Reports"): Report, then Unrecognized element and what was not recognized, or Hover not counted; after a countdown the
//! host saves the game's picture with everything that LeafPeek read from it. Follows `leafpeek/devtools/development/menu.py`.

use plugin::{Button, Piece, Row};
use python::general;
use types::Object;

use crate::panel::Action;

/// What a report can be about: its id (sent as `about`), its button's text, and the readers that it concerns (sent as `readers`).
pub type Kind = (&'static str, &'static str, &'static [&'static str]);

/// Every reader that comes with LeafPeek is named by some kind.
pub const KINDS: [Kind; 10] = [
    ("item", "Item", &["inventory", "inventory_part", "shop", "player_shop", "descriptions", "to_sell", "dragged_item"]),
    ("map", "Map", &["minimap", "change_channel"]),
    ("level", "Level", &["level_badge"]),
    ("hp-mp", "HP or MP", &["hp_text", "mp_text"]),
    ("exp", "EXP", &["exp_text"]),
    ("mesos", "Mesos", &["inventory", "shop"]),
    ("job", "Job", &["job_text"]),
    ("name", "Name", &["name_text", "name_folded_text", "character_info"]),
    ("gain", "Gain message", &["gain_lines"]),
    ("other", "Something else", &[]),
];
/// An offer in a player's shop that the Market Analyzer still marks after the mouse rested on it.
const HOVER: Kind = ("hover", "Hover not counted", &["player_shop", "descriptions"]);
/// Seconds to put the mouse where it should be before the picture is taken.
const DELAY: f64 = 5.0;
/// Seconds for which a report's answer is waited for.
const ANSWER_WAIT: f64 = 60.0;
/// Buttons in one row.
const PER_ROW: usize = 4;

#[derive(Debug, Default, Clone, Copy, PartialEq)]
enum Level {
    #[default]
    Closed,
    Report,
    Kinds,
    /// Down to the picture, which is asked for at this time.
    Counting(Kind, f64),
    /// Until the host answers the request with this number, or until this time. No number yet: it is just being asked for.
    Saving(f64, Option<i64>),
}

#[derive(Default)]
pub struct Menu {
    level: Level,
}

/// A row that the overlay wraps when it is too long for one line, so that a button that does not fit begins the next line and is not cut.
fn row(parts: Vec<Piece<Action>>) -> Row<Action> {
    Row::new(parts).tone("neutral").wrap()
}

fn button(text: &str, action: Action) -> Piece<Action> {
    Button::new(text, action).into()
}

impl Menu {
    /// A report counts down or is being saved: the task's Capture and Start Recording wait.
    pub fn busy(&self) -> bool {
        matches!(self.level, Level::Counting(..) | Level::Saving(..))
    }

    /// `blocked`: a task's capture counts down, so the menu waits.
    pub fn rows(&mut self, now: f64, blocked: bool) -> Vec<Row<Action>> {
        if blocked && !self.busy() {
            self.level = Level::Closed; // one countdown at a time
        }
        match self.level {
            Level::Closed => vec![row(vec![button("Report", Action::Report)])],
            Level::Report => {
                let ways = [button("Unrecognized element", Action::Unrecognized), button(HOVER.1, Action::Hover), button("Back", Action::Back)];
                vec![row(std::iter::once("Report:".into()).chain(ways).collect())]
            }
            Level::Kinds => {
                let buttons: Vec<_> = KINDS.iter().enumerate().map(|(number, kind)| button(kind.1, Action::Kind(number))).collect();
                let first = row(vec!["What was not recognized?".into(), button("Back", Action::Back)]);
                std::iter::once(first).chain(buttons.chunks(PER_ROW).map(|some| row(some.to_vec()))).collect()
            }
            Level::Counting(kind, due) => vec![row(vec![format!("Report ({}) in {}", kind.1, whole_seconds(due - now)).into(), button("Cancel", Action::CancelReport)])],
            Level::Saving(..) => vec![row(vec!["Saving the report…".into()])],
        }
    }

    /// Does what one of its buttons says; every other action is none of its own.
    pub fn act(&mut self, action: Action, now: f64, blocked: bool) {
        self.level = match (action, self.level) {
            (Action::Report, Level::Closed) if !blocked => Level::Report,
            (Action::Unrecognized, Level::Report) => Level::Kinds,
            (Action::Back, Level::Report) | (Action::CancelReport, Level::Counting(..)) => Level::Closed,
            (Action::Back, Level::Kinds) => Level::Report,
            (Action::Hover, Level::Report) if !blocked => Level::Counting(HOVER, now + DELAY),
            (Action::Kind(number), Level::Kinds) if !blocked => KINDS.get(number).map_or(self.level, |kind| Level::Counting(*kind, now + DELAY)),
            (_, level) => level,
        };
    }

    /// The message that asks for the report once its countdown ends, or the red line that says that its answer did not come. Called with each new state.
    pub fn tick(&mut self, now: f64) -> (Option<Object>, Option<String>) {
        match self.level {
            Level::Counting((about, _, readers), due) if now >= due => {
                self.level = Level::Saving(now + ANSWER_WAIT, None);
                let readers: Vec<String> = readers.iter().map(|name| (*name).to_owned()).collect();
                (Some(Object::new().with("type", "collect").with("kind", "report").with("about", about).with("readers", readers)), None)
            }
            Level::Saving(until, _) if now >= until => {
                self.level = Level::Closed;
                let after = general(ANSWER_WAIT);
                let line = format!("No answer from LeafPeek about the report after {after} seconds; check the core's log and reports/ in the data folder, then try again");
                (None, Some(line))
            }
            _ => (None, None),
        }
    }

    /// The report that `tick` gave was asked for with this number.
    pub fn asked(&mut self, number: i64) {
        if let Level::Saving(until, None) = self.level {
            self.level = Level::Saving(until, Some(number));
        }
    }

    /// The host answered the request with this number. One of another request leaves the menu as it is.
    pub fn answered(&mut self, number: i64) {
        if matches!(self.level, Level::Saving(_, Some(own)) if own == number) {
            self.level = Level::Closed;
        }
    }
}

/// What a countdown shows: at least 1.
pub fn whole_seconds(left: f64) -> i64 {
    (left.ceil() as i64).max(1)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_reader_that_comes_with_leafpeek_is_named_by_a_kind() {
        let named: Vec<&str> = KINDS.iter().flat_map(|kind| kind.2).copied().collect();
        for panel in reader::analysis::ALL {
            for name in panel.readers().iter().map(|reader| reader.name()) {
                assert!(named.contains(&name), "no kind of report names {name}");
            }
        }
    }
}
