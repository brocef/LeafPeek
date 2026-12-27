//! The Progression Tracker: EXP, mesos and items in sessions, which the player starts, pauses and ends.
//! Follows `leafpeek/plugins/progression_tracker/`.

pub mod bag;
mod card;
mod kept;
pub mod looks;
mod panel;
mod session;
mod texts;
mod things;
mod tracker;

use plugin::protocol::{Event, State};
use plugin::{Drawn, Failure, Given, Kit, Part, Plugin};
use types::Json;

pub use tracker::{Action, Outside};

/// The plugin, as the end of `main.py` puts it together.
pub struct Progression(tracker::Tracker);

impl Progression {
    pub fn new(outside: Outside) -> Self {
        Self(tracker::Tracker::new(outside))
    }

    /// Hands on what the tracker has to say in the plugin's log.
    fn tell(&mut self, kit: &mut Kit) {
        for line in self.0.log() {
            kit.log(&line);
        }
    }
}

impl Plugin for Progression {
    type Action = Action;

    fn start(&mut self, kit: &mut Kit) -> Result<(), Failure> {
        self.0.open(kit.files.clone(), kit.data_folder.clone());
        Ok(())
    }

    fn event(&mut self, event: &Event, kit: &mut Kit) -> Result<(), Failure> {
        self.0.add(event);
        self.tell(kit);
        Ok(())
    }

    fn act(&mut self, action: Action, _: Given, kit: &mut Kit) -> Result<(), Failure> {
        self.0.act(action);
        self.tell(kit);
        Ok(())
    }

    fn end(&mut self, _: &mut Kit) -> Result<(), Failure> {
        self.0.close();
        Ok(())
    }

    /// The settings are read at each drawing, so a change applies at the next.
    fn draw(&mut self, state: &State, kit: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
        let rows = self.0.rows(state, &kit.settings);
        self.tell(kit);
        Ok(rows.into_iter().map(Drawn::from).collect())
    }

    fn overview(&mut self, _: &State, _: &mut Kit) -> Result<Option<Vec<Part<Action>>>, Failure> {
        Ok(Some(self.0.overview()))
    }

    fn has_overview(&self) -> bool {
        true
    }

    fn data(&mut self, _: &mut Kit) -> Result<Json, Failure> {
        Ok(self.0.data())
    }
}
