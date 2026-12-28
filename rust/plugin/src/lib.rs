//! What a plugin builds on (docs/plugins.md). Follows `leafpeek/plugin.py`.
//!
//! A plugin is a type that has `Plugin`: its methods are what Python's `plugin.on`, `plugin.draw` and the others register. `Runner` passes it the host's
//! messages and makes its drawings. The same plugin runs in two ways:
//!
//! - as a program of its own: `Runner::serve` reads a message a line and writes a drawing a line;
//! - in the host's own program, as in a browser: the host calls `Runner::receive` with each message, and `Runner::finish` at the end.
//!
//! ```
//! use leafpeek_plugin::{Around, Button, Drawn, Failure, Given, Kit, Plugin, Row, Runner, protocol};
//!
//! #[derive(Clone, PartialEq)]
//! enum Action {
//!     Reset,
//! }
//!
//! #[derive(Default)]
//! struct Kills(Vec<i64>);
//!
//! impl Plugin for Kills {
//!     type Action = Action;
//!
//!     fn event(&mut self, event: &protocol::Event, _: &mut Kit) -> Result<(), Failure> {
//!         self.0.extend(event.data.get("amount").and_then(types::Json::whole));
//!         Ok(())
//!     }
//!
//!     fn act(&mut self, action: Action, _: Given, _: &mut Kit) -> Result<(), Failure> {
//!         match action {
//!             Action::Reset => self.0.clear(),
//!         }
//!         Ok(())
//!     }
//!
//!     fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<Action>>, Failure> {
//!         Ok(vec![Row::text(format!("{} kills", self.0.len())).into(), Row::new(vec![Button::new("Reset", Action::Reset).into()]).into()])
//!     }
//! }
//!
//! let mut runner = Runner::new(Kills::default(), Around::for_tests());
//! let state = types::Json::parse(r#"{"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}"#)?;
//! assert_eq!(runner.receive(&state).map(|sent| sent.len()), Ok(1));
//! # Ok::<(), String>(())
//! ```

mod drawing;
mod errors;
pub mod parts;
mod runner;
mod storage;

use std::path::PathBuf;
use std::sync::Arc;

pub use files::Files;
pub use types::protocol;
pub use types::ui::check::Wrong;
use types::{Json, Object};

pub use drawing::{About, Drawn, When};
pub use errors::Failure;
pub use parts::*;
pub use runner::Runner;
pub use storage::set_aside;

/// What came with the use of a button or another part.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Given {
    /// A click, and nothing with it.
    Click,
    /// The id of the choice that was clicked, of `Chips`.
    Choice(String),
    /// What was typed in an `Input`.
    Text(String),
    /// The row, from 0, at which the wanted page of a `Table` begins.
    Offset(i64),
}

/// What a plugin does. Only `Action` and `draw` are needed.
///
/// An error in any of these is written into the plugin's log, and the plugin goes on. One in `draw`, `web_panel`, `overview` or `data` is also shown in
/// place of what could not be drawn. The same holds for a panic, on a computer; in a browser a panic ends all of LeafPeek, so return errors.
pub trait Plugin {
    /// What the plugin's buttons do, usually an enum. Two actions that are equal count as the same thing (see `overview`).
    type Action: Clone + PartialEq;

    /// The data folder and the settings are known now. Follows `on_start`.
    fn start(&mut self, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// An event of a kind that plugin.yaml lists under `events`. Follows `on`.
    fn event(&mut self, _event: &protocol::Event, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// A button or another part of the last drawing was used.
    fn act(&mut self, _action: Self::Action, _given: Given, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// A click with an id that no button of the last drawing has, such as one that a plugin's own web page sends. Follows `on_click`.
    fn clicked(&mut self, _id: &str, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// What the page that runs LeafPeek hands the plugin to show. It comes from outside the game and may be of other people: look at everything in it
    /// before using it, keep it in memory alone, and let no error quote it. Follows `on_handed`.
    fn handed(&mut self, _data: &Json, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// The player changed a setting; `kit.settings` has the new ones. Follows `on_settings`.
    fn settings_changed(&mut self, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// The plugin is turned off or the host ends: the time to save, 2 seconds. Follows `on_end`.
    fn end(&mut self, _kit: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    /// Everything that the plugin shows now, several times a second. Follows `draw`.
    fn draw(&mut self, state: &protocol::State, kit: &mut Kit) -> Result<Vec<Drawn<Self::Action>>, Failure>;

    /// Everything that the plugin shows now, for one that only shows something and has `every_picture: true` in plugin.yaml. It is then given what every
    /// picture shows, in place of every state, and is drawn by this alone: it has no `web_panel` and no `overview`. Only LeafPeek's own plugins can ask for it
    /// in this version.
    ///
    /// Nothing may be counted, recorded or decided by a `Now`, so a function that takes a `State` refuses it:
    ///
    /// ```compile_fail,E0308
    /// use leafpeek_plugin::protocol::{Now, State};
    /// fn records(_: &State) {}
    /// fn draws(now: &Now) {
    ///     records(now);
    /// }
    /// ```
    ///
    /// What the plugin remembers from one drawing to the next goes by those that are a look (`Now::is_look`).
    fn draw_now(&mut self, _now: &protocol::Now, _kit: &mut Kit) -> Result<Vec<Drawn<Self::Action>>, Failure> {
        Err(Failure::new("NotImplementedError", "a plugin with every_picture draws in draw_now, which this one does not have"))
    }

    /// What web pages draw in place of the panel; None to have them draw the panel. Asked right after `draw`, with the same state. No id may be in both.
    /// Follows `web_panel`.
    fn web_panel(&mut self, _state: &protocol::State, _kit: &mut Kit) -> Result<Option<Vec<Part<Self::Action>>>, Failure> {
        Ok(None)
    }

    /// What web pages draw on the plugin's card on their Overview; None to have the first parts of its panel there. Asked last, and not after an error in
    /// `draw`, which the card then shows; the card of a plugin without one stays without one (`has_overview`). An id may be in it and in the panel or the
    /// web panel, if its action is the same there. Follows `overview`.
    fn overview(&mut self, _state: &protocol::State, _kit: &mut Kit) -> Result<Option<Vec<Part<Self::Action>>>, Failure> {
        Ok(None)
    }

    /// Whether the plugin draws a card of its own: true when it has `overview`.
    fn has_overview(&self) -> bool {
        false
    }

    /// For programs and web pages that show the plugin. Asked before `draw`, so it tells of the drawing before. Follows `data`.
    fn data(&mut self, _kit: &mut Kit) -> Result<Json, Failure> {
        Ok(Json::Null)
    }

    /// What `data` gave, once all is drawn. In Python a plugin can go on filling in what it gave while it draws, and it is sent as it is at the end; one
    /// that does so gives the newer data here.
    fn data_at_the_end(&mut self, asked: Json, _kit: &mut Kit) -> Json {
        asked
    }

    /// A message that the kit does not know, as the host's answers to the Development plugin's `collect`. Whether the plugin is to be drawn anew.
    fn other(&mut self, _message: &Object, _kit: &mut Kit) -> Result<bool, Failure> {
        Ok(false)
    }
}

/// What a plugin runs in: the clocks, the files and the place for its log. It is handed in, so that a test can give others. All of it can go to another thread, as the host in a browser asks.
pub struct Around {
    /// Seconds that only go forward, from any beginning. Python's `time.monotonic()`.
    pub steady: Box<dyn Fn() -> f64 + Send>,
    /// Seconds since 1970. Python's `time.time()`.
    pub clock: Box<dyn Fn() -> f64 + Send>,
    pub files: Arc<dyn Files>,
    /// Takes one line for the plugin's log.
    pub log: Box<dyn FnMut(&str) + Send>,
}

impl Around {
    /// Clocks that stand still at 0, files in memory, and no log.
    pub fn for_tests() -> Self {
        Self { steady: Box::new(|| 0.0), clock: Box::new(|| 0.0), files: Arc::new(files::Memory::new(|| 0.0)), log: Box::new(|_| ()) }
    }
}

/// What a plugin is given with every call.
pub struct Kit {
    /// For the plugin's own files; known from `Plugin::start` on.
    pub data_folder: PathBuf,
    /// Its declared settings, as the player set them; known from `Plugin::start` on.
    pub settings: Object,
    /// LeafPeek's version; None from an older host.
    pub leafpeek_version: Option<String>,
    /// The host's first message, with what only the Development plugin gets.
    pub hello: protocol::Hello,
    pub files: Arc<dyn Files>,
    around: Around,
    /// Messages of the plugin's own that wait to be sent.
    sending: Vec<Json>,
}

impl Kit {
    fn new(around: Around) -> Self {
        let files = around.files.clone();
        Self { data_folder: PathBuf::new(), settings: Object::new(), leafpeek_version: None, hello: protocol::Hello::default(), files, around, sending: Vec::new() }
    }

    /// Seconds that only go forward.
    pub fn steady(&self) -> f64 {
        (self.around.steady)()
    }

    /// Seconds since 1970.
    pub fn clock(&self) -> f64 {
        (self.around.clock)()
    }

    /// Writes into the plugin's log, as `print` does in Python. Each line of the text becomes a line there.
    pub fn log(&mut self, text: &str) {
        text.split('\n').for_each(|line| (self.around.log)(line));
    }

    /// Sends the host a message of the plugin's own, such as the Development plugin's `collect`.
    pub fn send(&mut self, message: Json) {
        self.sending.push(message);
    }
}

/// Whether two names are the same once every capital I in each is written as a lowercase l, since the status bar's font gives the two letters the same
/// pixels. `folded` is usually `character_name_folded`; `name` another name read with the letters told apart, such as a player shop's seller. None when
/// either is missing or empty. Follows `same_name`.
pub fn same_name(name: Option<&str>, folded: Option<&str>) -> Option<bool> {
    let (name, folded) = (name.filter(|name| !name.is_empty())?, folded.filter(|name| !name.is_empty())?);
    Some(name.replace('I', "l") == folded.replace('I', "l"))
}
