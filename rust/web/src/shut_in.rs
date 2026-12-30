//! The plugins that the page shuts in, as the host sees them (docs/browser-reader.md, "How a plugin is shut in"). Each runs in a worker of its own, to which only
//! the page's worker can speak. So what the host sends gathers in a list that every call of the page's worker takes along, and what a plugin says comes in by a call
//! of its own (`heard`), with the number of its channel. That number alone says whose it is: nothing that a plugin writes is ever asked for its name.
//!
//! **One state at a time.** The next goes out only when the last was answered, and until then the newest waits here. What lies in a channel cannot be taken back, and a
//! plugin that stood still would answer all that wait there at once. Events go out at once, in their order, and none is dropped.
//!
//! **What a plugin draws is looked into only when a view is made,** and only the newest: a flood of drawings costs one look. How much of the host's time that may
//! take is limited as for a program (`Intake`).
//!
//! **The view waits for the drawings** that belong to the step it follows, and once more for those that came too late. How long is the page's worker's to keep
//! (`WAITS` in web/library/src/reader/reading.ts). A plugin that was too late is not waited for again until it has caught up, so one that hangs holds up one view and not all.

use std::collections::{BTreeMap, VecDeque};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};
use std::thread::JoinHandle;

use host::driven::Outside;
use host::given::{Clock, PluginLog};
use host::plugins::{Intake, LONGEST, Manifest, PATIENCE, Run, Start, Starts};
use host::settings::declarations;
use types::protocol::send;
use types::{Json, Object};

/// Letters of a line for a plugin's log that are kept. The kit sends no more (`web/plugin-kit/src/shut-in/log.ts`).
const LINE: usize = 2000;
/// Bytes of the longest text with such a line, each letter written as six at most. A longer one is not the kit's, and reading 2,000 of them at once would hold up the reader.
const LONGEST_SAID: usize = 6 * LINE + 100;

const READY: &str = r#"{"type":"ready"}"#;
const BYE: &str = r#"{"type":"bye"}"#;
/// How each line of a plugin's log begins. The kit writes it by these very letters; one in another form is a drawing that cannot be read.
const LOG: &str = r#"{"type":"log","#;

fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// A plugin's own words on one line, as `oneLine` in web/library/src/reader/plugins/one-line.ts: with a line's end it could write what looks like a line of
/// LeafPeek's own, and with a mark that turns the direction of writing words that read otherwise than they are.
fn one_line(text: &str) -> String {
    let ends = ['\n', '\u{b}', '\u{c}', '\r', '\u{85}', '\u{2028}', '\u{2029}'];
    let mut line = String::with_capacity(text.len());
    for (at, part) in text.split(ends).enumerate() {
        let part = if at == 0 { part.trim_end() } else { part.trim() };
        if at > 0 && !part.is_empty() {
            line.push(' ');
        }
        line.push_str(part);
    }
    let turns = |letter| matches!(letter, '\u{61c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}');
    line.chars()
        .map(|letter| {
            if letter == '\t' {
                ' '
            } else if letter.is_control() || turns(letter) {
                '\u{fffd}'
            } else {
                letter
            }
        })
        .collect()
}

/// What follows from something that came from outside, for the page.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Then {
    Nothing,
    /// There is something to do for the plugins, or the view waits now.
    News,
    /// The view is to be made now.
    View,
}

/// Why the page's worker says that a plugin is gone.
pub enum Gone<'a> {
    /// Its own words for why it could not start, and what it had written by then.
    CouldNotStart(&'a str, Vec<&'a str>),
    /// LeafPeek's own files for it could not be loaded.
    NotLoaded(&'a str),
    /// It was ended for what it sent, in LeafPeek's words.
    Ended(&'a str),
}

/// What the view waits for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Waits {
    No,
    /// The drawings that belong to the last step.
    ForTheStep,
    /// Those that came too late for its view, together.
    ForTheLate,
}

struct View {
    waits: Waits,
    /// No drawing that came too late has brought the view once more since the last step.
    may_come_again: bool,
}

/// What the page has to do, in its order.
type ToDo = Arc<Mutex<Vec<Json>>>;

pub struct ShutIn {
    /// Which of the page's files each plugin is, by its name.
    files: BTreeMap<String, i64>,
    clock: Clock,
    runs: Mutex<BTreeMap<i64, Arc<Shut>>>,
    last: Mutex<i64>,
    to_do: ToDo,
    view: Mutex<View>,
}

impl ShutIn {
    pub fn new(files: BTreeMap<String, i64>, clock: Clock) -> Self {
        let view = Mutex::new(View { waits: Waits::No, may_come_again: true });
        Self { files, clock, runs: Mutex::default(), last: Mutex::new(0), to_do: ToDo::default(), view }
    }

    /// Those that run or are ending. Nothing is locked afterwards.
    fn all(&self) -> Vec<Arc<Shut>> {
        locked(&self.runs).values().cloned().collect()
    }

    /// A text that came on this channel. One of a channel that is over is dropped.
    pub fn heard(&self, channel: i64, text: &[u8]) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        let drew = run.is_some_and(|run| run.heard(text));
        self.then(drew)
    }

    /// The plugin of this channel does not run any more.
    pub fn gone(&self, channel: i64, why: &Gone) -> Then {
        let run = locked(&self.runs).get(&channel).cloned();
        if let Some(run) = run {
            run.gone(why);
        }
        self.then(false)
    }

    /// `drew`: a drawing came that is in no view yet.
    fn then(&self, drew: bool) -> Then {
        self.forget_the_ended();
        let mut view = locked(&self.view);
        let begins = view.waits == Waits::No && drew && view.may_come_again;
        if begins {
            *view = View { waits: Waits::ForTheLate, may_come_again: false };
        }
        if view.waits != Waits::No && !self.all().iter().any(|run| run.is_waited_for(view.waits)) {
            Then::View
        } else if begins || !locked(&self.to_do).is_empty() {
            Then::News
        } else {
            Then::Nothing
        }
    }

    fn forget_the_ended(&self) {
        locked(&self.runs).retain(|_, run| run.running());
    }
}

impl Starts for ShutIn {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let manifest = start.manifest;
        let file = *self.files.get(&manifest.name).ok_or("the page has no such file")?;
        let hello = start.hello();
        let channel = {
            let mut last = locked(&self.last);
            *last += 1;
            *last
        };
        let list = |names: Vec<&str>| names.into_iter().map(Json::from).collect::<Json>();
        let reads = manifest.names.as_ref().map_or_else(|| "all".into(), |names| list(names.iter().map(String::as_str).collect()));
        let settings = declarations(&manifest.settings.0, manifest.settings.1, &manifest.name, false).0;
        let local = settings.iter().filter(|setting| setting.local).map(|setting| setting.name.as_str()).collect();
        let its = Object::new().with("events", list(manifest.events.iter().map(String::as_str).collect())).with("reads", reads).with("localSettings", list(local));
        let tables = manifest.package.iter().flat_map(|package| &package.tables).map(String::as_str).collect();
        let asks = Object::new().with("start", channel).with("file", file).with("name", manifest.name.as_str()).with("manifest", its).with("tables", list(tables));
        locked(&self.to_do).push(asks.into());
        (start.started)();
        let run = Arc::new(Shut {
            channel,
            name: manifest.name.clone(),
            intake: Intake::new(manifest, start.on_collect, start.hide, start.core_log, start.clock.clone()),
            log: Mutex::new(start.log),
            clock: start.clock,
            to_do: self.to_do.clone(),
            state: Mutex::new(State { behind: true, ..State::default() }),
        });
        run.send(&hello);
        locked(&self.runs).insert(channel, run.clone());
        Ok(run)
    }

    /// Not while the last run of it still saves.
    fn ready(&self, manifest: &Manifest) -> bool {
        !self.all().iter().any(|run| run.name == manifest.name && run.running())
    }
}

impl Outside for ShutIn {
    fn runs(&self, manifest: &Manifest) -> bool {
        self.files.contains_key(&manifest.name)
    }

    fn stepped(&self) {
        let now = (self.clock)();
        self.all().iter().for_each(|run| run.end_if_due(now));
        self.forget_the_ended();
        let waits = if self.all().iter().any(|run| run.is_waited_for(Waits::ForTheStep)) { Waits::ForTheStep } else { Waits::No };
        *locked(&self.view) = View { waits, may_come_again: true };
    }

    fn waits(&self) -> bool {
        locked(&self.view).waits != Waits::No
    }

    fn shown(&self) {
        locked(&self.view).waits = Waits::No;
        self.all().iter().for_each(|run| run.is_shown());
    }

    fn to_do(&self) -> Option<Json> {
        let list = std::mem::take(&mut *locked(&self.to_do));
        (!list.is_empty()).then_some(Json::List(list))
    }
}

/// What a message to a plugin brings back.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Brings {
    /// Nothing, or only that it is ready.
    Nothing,
    Drawing,
    /// A drawing too. It answers a state, of which one alone may be on its way.
    AfterState,
}

#[derive(Default)]
struct State {
    /// It has said that it runs. Before that nothing else of it is taken.
    ready: bool,
    /// Whether it was ever sent a state. Before the first the kit draws nothing.
    knows_a_state: bool,
    /// What it was sent and has not shown to have taken, the oldest first.
    sent: VecDeque<Brings>,
    /// The newest state, which waits until the last was answered. For a plugin that asked for every picture, the newest look.
    state: Option<Arc<Vec<u8>>>,
    /// For such a plugin alone: what is shown since that look, which waits behind it.
    showing: Option<Arc<Vec<u8>>>,
    /// Its newest drawing, not looked into yet, with a line's end.
    newest: Option<Vec<u8>>,
    /// A drawing came since the last view.
    drew: bool,
    /// How it ended, once it has.
    over: Option<String>,
    never_began: Option<String>,
    /// It was told goodbye, and has until then.
    ends_at: Option<f64>,
    /// That time is over.
    forced: bool,
    /// The last view was made without it, or it has only just been started: no view waits for it before it has caught up.
    behind: bool,
    /// What has to wait for its end.
    afterwards: Vec<Box<dyn FnOnce() + Send>>,
}

impl State {
    fn owes(&self) -> bool {
        self.sent.iter().any(|one| *one != Brings::Nothing)
    }
}

/// One run of a plugin that is shut in.
struct Shut {
    channel: i64,
    name: String,
    intake: Intake,
    /// None once the run is silenced, and where there is no log.
    log: Mutex<Option<Arc<dyn PluginLog>>>,
    clock: Clock,
    to_do: ToDo,
    state: Mutex<State>,
}

impl Shut {
    /// Whether a drawing of it came that belongs into a view.
    fn heard(&self, text: &[u8]) -> bool {
        let mut state = locked(&self.state);
        if state.over.is_some() {
            return false;
        }
        if !state.ready {
            if text == READY.as_bytes() {
                state.ready = true;
                state.sent.pop_front(); // the hello
            }
            return false;
        }
        if text == BYE.as_bytes() {
            drop(state);
            self.finish("stopped");
            return false;
        }
        if text.starts_with(LOG.as_bytes()) {
            drop(state);
            if text.len() > LONGEST_SAID {
                self.line("(a line that was too long)");
            } else if let Some(line) = Json::parse_bytes(text).ok().as_ref().and_then(|said| said.get("line")).and_then(Json::text) {
                self.line(line);
            }
            return false;
        }
        if state.ends_at.is_some() {
            return false; // nobody shows it any more
        }
        let mut line = text.to_vec();
        line.push(b'\n');
        line.truncate(LONGEST); // then it is refused as too long
        (state.newest, state.drew) = (Some(line), true);
        // A plugin takes its messages one after the other, so it has taken all up to the one that this answers
        while let Some(taken) = state.sent.pop_front() {
            if taken != Brings::Nothing {
                break;
            }
        }
        self.pass_on(&mut state);
        state.behind &= state.owes();
        true
    }

    fn gone(&self, why: &Gone) {
        match why {
            Gone::CouldNotStart(why, log) => {
                log.iter().copied().chain([*why]).for_each(|line| self.line(line));
                self.over("could not start");
            }
            Gone::NotLoaded(why) => {
                locked(&self.state).never_began = Some(one_line(why));
                self.over("was not loaded");
            }
            Gone::Ended(why) => self.over(&format!("was ended: {}", one_line(why))),
        }
    }

    /// One line of its log, in its own words.
    fn line(&self, text: &str) {
        let end = text.char_indices().nth(LINE).map_or(text.len(), |(at, _)| at);
        let log = locked(&self.log).clone();
        if let Some(log) = log {
            log.line(&format!("| {}", one_line(text.get(..end).unwrap_or(text))), true, end < text.len());
        }
    }

    fn post(&self, text: String) {
        locked(&self.to_do).push(Object::new().with("to", self.channel).with("text", text).into());
    }

    fn push(&self, state: &mut State, text: String, brings: Brings) {
        state.sent.push_back(brings);
        self.post(text);
    }

    /// Sends the state that waits, unless one is on its way.
    fn pass_on(&self, state: &mut State) {
        if state.ends_at.is_some() || state.sent.contains(&Brings::AfterState) {
            return;
        }
        if let Some(line) = state.state.take().or_else(|| state.showing.take()) {
            state.knows_a_state = true;
            self.push(state, String::from_utf8_lossy(&line).trim_end().to_owned(), Brings::AfterState);
        }
    }

    /// The host sends it a state, which replaces one that waits.
    fn new_state(&self, change: impl FnOnce(&mut State)) {
        let mut state = locked(&self.state);
        if state.over.is_none() {
            change(&mut state);
            self.pass_on(&mut state);
        }
    }

    fn is_waited_for(&self, waits: Waits) -> bool {
        let state = locked(&self.state);
        let counts = match waits {
            Waits::No => false,
            Waits::ForTheStep => !state.behind,
            Waits::ForTheLate => !state.drew,
        };
        counts && state.over.is_none() && state.ends_at.is_none() && state.owes()
    }

    /// The view is made now: with its newest drawing, as far as its share of the time allows, and else with the one before.
    fn is_shown(&self) {
        let newest = {
            let mut state = locked(&self.state);
            state.behind = state.owes();
            state.drew = false;
            if self.intake.has_room() { state.newest.take() } else { None }
        };
        if let Some(line) = newest {
            self.intake.read_line(&line);
        }
        self.intake.check_once(false);
    }

    fn end_if_due(&self, now: f64) {
        {
            let mut state = locked(&self.state);
            if state.over.is_some() || state.ends_at.is_none_or(|until| now < until) {
                return;
            }
            state.forced = true;
        }
        self.finish("was ended");
    }

    /// Ends it, and has the page take it away.
    fn finish(&self, how: &str) {
        if locked(&self.state).over.is_none() {
            locked(&self.to_do).push(Object::new().with("end", self.channel).into());
        }
        self.over(how);
    }

    /// Every end comes through here, and only the first counts. What waited for it is done now, with nothing locked.
    fn over(&self, how: &str) {
        let afterwards = {
            let mut state = locked(&self.state);
            state.over.get_or_insert_with(|| how.to_owned());
            (state.state, state.showing, state.newest) = (None, None, None);
            std::mem::take(&mut state.afterwards)
        };
        afterwards.into_iter().for_each(|work| work());
    }
}

impl Run for Shut {
    fn intake(&self) -> &Intake {
        &self.intake
    }

    fn running(&self) -> bool {
        locked(&self.state).over.is_none()
    }

    fn never_began(&self) -> Option<String> {
        locked(&self.state).never_began.clone()
    }

    /// Nobody looks yet whether it hangs. It holds up nothing: the view does not wait for it again, and once its events are too many it is started anew.
    fn stuck(&self) -> bool {
        false
    }

    fn waiting(&self) -> usize {
        locked(&self.state).sent.len()
    }

    fn send(&self, message: &Json) {
        let mut state = locked(&self.state);
        if state.over.is_some() || state.ends_at.is_some() {
            return;
        }
        let draws = matches!(message.get("type").and_then(Json::text), Some("click" | "input" | "page" | "handed"));
        let brings = if draws && state.knows_a_state { Brings::Drawing } else { Brings::Nothing };
        self.push(&mut state, message.written(), brings);
    }

    fn send_state(&self, line: &Arc<Vec<u8>>) {
        self.new_state(|state| state.state = Some(line.clone()));
    }

    fn send_look(&self, look: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        self.new_state(|state| (state.state, state.showing) = (Some(look.clone()), showing.cloned()));
    }

    fn send_showing(&self, line: &Arc<Vec<u8>>) {
        self.new_state(|state| state.showing = Some(line.clone()));
    }

    fn stepped(&self, now: f64) {
        self.intake.stepped(now);
    }

    fn silence(&self) {
        *locked(&self.log) = None;
    }

    /// Always: what it wrote before its end came before that.
    fn output_ended(&self, _longest: f64) -> bool {
        true
    }

    fn how_it_ended(&self) -> String {
        locked(&self.state).over.clone().unwrap_or_else(|| "still running".to_owned())
    }

    /// Its goodbye. It ends once it has said "bye", or when its time is over, whichever comes first.
    fn ask_to_end(&self) {
        self.send(&send::goodbye());
        let mut state = locked(&self.state);
        state.ends_at.get_or_insert_with(|| (self.clock)() + PATIENCE);
        (state.state, state.showing) = (None, None);
    }

    /// At once, since nothing can wait here. What may wait for its end asks `aside`.
    fn end(&self, _until: f64) -> bool {
        let forced = locked(&self.state).forced;
        self.finish("was ended");
        forced
    }

    /// Once a plugin was told goodbye, what is to be done after its end waits for that. Else it is done at once.
    fn aside(&self, work: Box<dyn FnOnce() + Send>, _name: String) -> Option<JoinHandle<()>> {
        {
            let mut state = locked(&self.state);
            if state.over.is_none() && state.ends_at.is_some() {
                state.afterwards.push(work);
                return None;
            }
        }
        work();
        None
    }
}

#[cfg(test)]
mod tests;
