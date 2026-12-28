//! The Development plugin: the collection tasks of the repository's folder `tasks`, one at a time, with buttons that ask the host to record or capture for
//! them (docs/recordings.md, "Collection tasks"). Only `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1` starts it (design section 12.5). Follows
//! `leafpeek/devtools/development/`.

mod menu;
mod panel;
pub mod tasks;

use std::path::PathBuf;
use std::sync::Arc;

use files::Files;
use plugin::protocol::State;
use plugin::{Drawn, Failure, Given, Kit, Plugin};
use types::Object;

use panel::{Action, Panel};

pub struct Development {
    /// The folder of the task files.
    tasks: PathBuf,
    panel: Panel,
}

impl Development {
    pub fn new(tasks: PathBuf, files: Arc<dyn Files>) -> Self {
        Self { panel: Panel::new(files, &tasks, None, None), tasks }
    }

    /// Sends what the panel asks for.
    fn ask(&mut self, kit: &mut Kit) {
        self.panel.asked().into_iter().for_each(|message| kit.send(message.into()));
    }
}

impl Plugin for Development {
    type Action = Action;

    fn start(&mut self, kit: &mut Kit) -> Result<(), Failure> {
        let (results, from) = (kit.hello.tasks_folder.clone().map(PathBuf::from), kit.hello.pictures_from.as_deref());
        let collects = results.is_some();
        self.panel = Panel::new(kit.files.clone(), &self.tasks, results, from); // read again at each start
        if collects {
            // Only this plugin can record, so a recording that still runs was left by a run of it that crashed: it ends
            kit.send(Object::new().with("type", "collect").with("task", "").with("kind", "stop").into());
        }
        Ok(())
    }

    fn act(&mut self, action: Action, _: Given, kit: &mut Kit) -> Result<(), Failure> {
        self.panel.act(action);
        self.ask(kit);
        Ok(())
    }

    fn other(&mut self, message: &Object, _: &mut Kit) -> Result<bool, Failure> {
        let answer = message.get("type").and_then(types::Json::text) == Some("collected");
        if answer {
            self.panel.answered(message);
        }
        Ok(answer)
    }

    fn draw(&mut self, state: &State, kit: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
        self.panel.tick(state.time);
        self.ask(kit);
        Ok(self.panel.rows(state.time).into_iter().map(Drawn::from).collect())
    }
}
