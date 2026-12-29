//! Runs a plugin: passes it the host's messages and makes its drawings.

use std::io::{self, BufRead, Write};
use std::panic::Location;

use types::broke::caught;
use types::protocol::{Now, State, ToPlugin};
use types::{FromJson, Json};

use crate::drawing::{Drawing, Known};
use crate::errors::{Errors, place};
use crate::parts::Kind;
use crate::{Around, Failure, Given, Kit, Plugin};

/// What the plugin was given last, to draw from.
enum Last {
    State(State),
    Now(Now),
}

/// One run of a plugin.
pub struct Runner<P: Plugin> {
    plugin: P,
    kit: Kit,
    last: Option<Last>,
    actions: Vec<Known<P::Action>>,
    errors: Errors,
    /// Of its own, so that a draw function and a web panel that both fail are each written once, and not in turn at every drawing.
    web_errors: Errors,
    card_errors: Errors,
    /// Where in the program the errors were made that the last message brought into the log.
    places: Vec<String>,
    finished: bool,
}

/// Runs a piece of the plugin's code. On a computer a panic in it becomes an error like any other; in a browser it ends the program.
fn safely<T>(work: impl FnOnce() -> Result<T, Failure>) -> Result<T, Failure> {
    caught(work).unwrap_or_else(|why| Err(Failure::new("Panic", why)))
}

/// Writes an error, if there is one, into the plugin's log.
fn log(errors: &mut Errors, places: &mut Vec<String>, why: Option<&Failure>, kit: &mut Kit) {
    let Some(why) = why else { return };
    let (lines, place) = errors.met(why, kit.steady());
    lines.iter().for_each(|line| kit.log(line));
    places.extend(place);
}

impl<P: Plugin> Runner<P> {
    pub fn new(plugin: P, around: Around) -> Self {
        let (errors, web_errors, card_errors) = Default::default();
        Self { plugin, kit: Kit::new(around), last: None, actions: Vec::new(), errors, web_errors, card_errors, places: Vec::new(), finished: false }
    }

    /// The plugin itself, for tests.
    pub fn plugin(&mut self) -> &mut P {
        &mut self.plugin
    }

    /// Passes a message on, and gives what the plugin sends for it: messages of its own, then at most one drawing. A message of a type that the kit does
    /// not know goes to `Plugin::other`, so that a newer host can send more. An error for one of a known type that lacks something: a program then ends,
    /// as in Python. A goodbye ends the plugin as `finish` does.
    pub fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        self.places.clear();
        let Some(message) = ToPlugin::from_json(message) else {
            self.places.extend(place(Location::caller()));
            return Err("the host sent a message that cannot be read".to_owned());
        };
        let draws = match message {
            ToPlugin::Hello(hello) => {
                self.kit.data_folder = hello.data_folder.clone().into();
                self.kit.settings = hello.settings.clone();
                self.kit.leafpeek_version = hello.leafpeek.clone();
                self.kit.hello = hello;
                self.ask(|plugin, kit| plugin.start(kit));
                false
            }
            ToPlugin::Event(event) => {
                self.ask(|plugin, kit| plugin.event(&event, kit));
                false
            }
            ToPlugin::Click(id) => {
                match self.known(Kind::Click, &id) {
                    Some((action, true)) => self.ask(|plugin, kit| plugin.act(action, Given::Choice(id), kit)),
                    Some((action, false)) => self.ask(|plugin, kit| plugin.act(action, Given::Click, kit)),
                    // The button may be gone by now, or the id is the plugin's page's own, or a table row's without an action.
                    None => self.ask(|plugin, kit| plugin.clicked(&id, kit)),
                }
                true
            }
            ToPlugin::Input { id, text } => {
                if let Some((action, _)) = self.known(Kind::Input, &id) {
                    self.ask(|plugin, kit| plugin.act(action, Given::Text(text), kit));
                }
                true
            }
            ToPlugin::Page { id, offset } => {
                if let Some((action, _)) = self.known(Kind::Page, &id) {
                    self.ask(|plugin, kit| plugin.act(action, Given::Offset(offset), kit));
                }
                true
            }
            ToPlugin::Handed(data) => {
                self.ask(|plugin, kit| plugin.handed(&data, kit));
                true
            }
            ToPlugin::Settings(settings) => {
                self.kit.settings = settings;
                self.ask(|plugin, kit| plugin.settings_changed(kit));
                false
            }
            ToPlugin::State(state) => {
                self.last = Some(Last::State(state));
                true
            }
            ToPlugin::Now(now) => {
                self.last = Some(Last::Now(now));
                true
            }
            ToPlugin::Goodbye => {
                self.finish();
                false
            }
            ToPlugin::Other(message) => {
                let mut draws = false;
                self.ask(|plugin, kit| plugin.other(&message, kit).map(|wanted| draws = wanted));
                draws
            }
        };
        let drawing = if draws { self.drawing() } else { None };
        let mut sent = std::mem::take(&mut self.kit.sending);
        sent.extend(drawing);
        Ok(sent)
    }

    /// Where in LeafPeek's program the errors were made that the last `receive` wrote into the plugin's log, for LeafPeek's own: the files' names and lines, and
    /// nothing that the plugin read. An error that is only counted once more is not among them.
    pub fn broke(&self) -> &[String] {
        &self.places
    }

    /// The plugin's end: its `end`, then the errors still counted. A second call does nothing.
    pub fn finish(&mut self) {
        if std::mem::replace(&mut self.finished, true) {
            return;
        }
        self.ask(|plugin, kit| plugin.end(kit));
        let now = self.kit.steady();
        for errors in [&mut self.errors, &mut self.web_errors, &mut self.card_errors] {
            errors.flush(now).iter().for_each(|line| self.kit.log(line));
        }
    }

    /// Answers the host until it says goodbye or closes the input, as it does when it has crashed. Follows `Plugin.run`.
    pub fn serve(&mut self, input: impl BufRead, mut output: impl Write) -> io::Result<()> {
        for line in input.split(b'\n') {
            let broken = |why: String| io::Error::new(io::ErrorKind::InvalidData, why);
            let message = Json::parse(std::str::from_utf8(&line?).map_err(|error| broken(error.to_string()))?).map_err(|why| broken(why.to_string()))?;
            for one in self.receive(&message).map_err(broken)? {
                output.write_all((one.written() + "\n").as_bytes())?;
                output.flush()?;
            }
            if self.finished {
                break;
            }
        }
        self.finish();
        Ok(())
    }

    fn known(&self, kind: Kind, id: &str) -> Option<(P::Action, bool)> {
        let found = self.actions.iter().find(|one| one.kind == kind && one.id == id)?;
        Some((found.action.clone()?, found.choice))
    }

    /// Calls the plugin, and writes its error, if there is one, into its log.
    fn ask(&mut self, work: impl FnOnce(&mut P, &mut Kit) -> Result<(), Failure>) {
        if let Err(why) = safely(|| work(&mut self.plugin, &mut self.kit)) {
            log(&mut self.errors, &mut self.places, Some(&why), &mut self.kit);
        }
    }

    /// The message with everything that the plugin shows now; None before the first state or `Now`.
    fn drawing(&mut self) -> Option<Json> {
        let last = self.last.as_ref()?;
        let (plugin, kit, places) = (&mut self.plugin, &mut self.kit, &mut self.places);
        let data = safely(|| plugin.data(kit));
        let state = match last {
            Last::State(state) => state,
            Last::Now(now) => {
                let (drawing, why) = Drawing::new(data, || safely(|| plugin.draw_now(now, kit)));
                log(&mut self.errors, places, why.as_ref(), kit);
                let (message, actions) = drawing.finish(|asked| plugin.data_at_the_end(asked, kit));
                self.actions = actions;
                return Some(message);
            }
        };
        let (mut drawing, why) = Drawing::new(data, || safely(|| plugin.draw(state, kit)));
        log(&mut self.errors, places, why.as_ref(), kit);
        let why = drawing.web_panel(safely(|| plugin.web_panel(state, kit)));
        log(&mut self.web_errors, places, why.as_ref(), kit);
        if !drawing.failed() {
            let why = drawing.overview(safely(|| plugin.overview(state, kit)));
            log(&mut self.card_errors, places, why.as_ref(), kit);
        } else if plugin.has_overview() {
            drawing.failed_overview();
        }
        let (message, actions) = drawing.finish(|asked| plugin.data_at_the_end(asked, kit));
        self.actions = actions;
        Some(message)
    }
}
