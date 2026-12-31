//! The Development plugin: the collection tasks of the repository's folder `tasks`, one at a time, with buttons that ask the host to record or capture for
//! them (docs/recordings.md, "Collection tasks"). Only `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1` starts it (design section 12.5). Follows
//! `leafpeek/devtools/development/`. It reads no disk: what it shows of the tasks comes in the host's message `tasks`.

mod menu;
mod panel;

use plugin::protocol::State;
use plugin::{Drawn, Failure, Given, Kit, Plugin};
use types::Object;

use panel::{Action, Panel};

pub use panel::NO_FOLDER;

pub struct Development {
    panel: Panel,
}

impl Development {
    /// `first`: the number of its first request. A new one each time that the plugin's program starts, so that an answer to a request of an earlier run ends no wait of this one.
    pub fn new(first: i64) -> Self {
        Self { panel: Panel::new(false, None, first) }
    }

    /// Sends what the panel asks for.
    fn ask(&mut self, kit: &mut Kit) {
        self.panel.asked().into_iter().for_each(|message| kit.send(message.into()));
    }
}

impl Plugin for Development {
    type Action = Action;

    fn start(&mut self, kit: &mut Kit) -> Result<(), Failure> {
        let collects = kit.hello.tasks_folder.is_some();
        self.panel = Panel::new(collects, kit.hello.pictures_from.as_deref(), self.panel.next);
        if collects {
            // Only this plugin can record, so a recording that still runs was left by a run of it that crashed: it ends
            kit.send(Object::new().with("type", "collect").with("task", "").with("kind", "stop").into());
            kit.send(Object::new().with("type", "collect").with("kind", "tasks").into());
        }
        Ok(())
    }

    fn act(&mut self, action: Action, _: Given, kit: &mut Kit) -> Result<(), Failure> {
        self.panel.act(action);
        self.ask(kit);
        Ok(())
    }

    fn other(&mut self, message: &Object, _: &mut Kit) -> Result<bool, Failure> {
        match message.get("type").and_then(types::Json::text) {
            Some("collected") => self.panel.answered(message),
            Some("tasks") => self.panel.told(message),
            _ => return Ok(false),
        }
        Ok(true)
    }

    fn draw(&mut self, state: &State, kit: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
        self.panel.tick(state.time);
        self.ask(kit);
        Ok(self.panel.rows(state.time).into_iter().map(Drawn::from).collect())
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use plugin::{Around, Runner};
    use types::Json;

    use super::*;

    /// What it sends at a start: each message's kind and number.
    fn asks(plugin: &mut Runner<Development>, folder: &str) -> Vec<(String, Option<i64>)> {
        let hello = format!(r#"{{"type": "hello", "protocol": 1, "data_folder": "/own", "leafpeek": "0", "settings": {{}}{folder}}}"#);
        let sent = plugin.receive(&Json::parse(&hello).unwrap()).unwrap();
        sent.iter().map(|one| (one.get("kind").and_then(Json::text).unwrap_or_default().to_owned(), one.get("number").and_then(Json::whole))).collect()
    }

    #[test]
    fn at_each_start_it_ends_what_was_left_and_asks_for_the_tasks() {
        let mut plugin = Runner::new(Development::new(7), Around::for_tests());
        for _ in 0..2 {
            assert_eq!(asks(&mut plugin, r#", "tasks_folder": "/data/tasks""#), [("stop".to_owned(), None), ("tasks".to_owned(), None)]);
        }
    }

    #[test]
    fn a_host_that_lets_it_collect_nothing_is_asked_for_nothing() {
        assert!(asks(&mut Runner::new(Development::new(7), Around::for_tests()), "").is_empty());
    }
}
