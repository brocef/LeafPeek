//! Helpers: analyses that many programs need, built on the events and values. They run after each observation's events. Follows
//! `leafpeek/engine/helping.py` and the class `Helper` of `leafpeek/helpers/__init__.py`.

use std::panic::{AssertUnwindSafe, catch_unwind};

use picture::LetterSet;
use types::{Data, Event, Snapshot};

use crate::log::Log;
use crate::state::GameState;

/// What an event tells, by name.
pub type Said = Vec<(&'static str, Data)>;

/// Takes an event that a helper makes: its kind, which must be among those the helper produces, and what it tells.
pub type Emit<'a> = dyn FnMut(&'static str, Said) + 'a;

/// One observation, as a helper sees it. Python hides the last two in variables of the running thread (`font_set()`, `from_browser()`).
#[derive(Clone, Copy)]
pub struct Now<'a> {
    /// Its events, and after them those of the required helpers.
    pub events: &'a [Event],
    /// The current values.
    pub state: &'a Snapshot,
    /// Whose letters the picture was read with.
    pub letters: LetterSet,
    /// The picture came through a browser's screen sharing.
    pub browser: bool,
}

/// One helper at work for one stream of pictures.
pub trait Helper: Send {
    /// Called for every observation. Must be quick.
    /// The error is told once, and the other helpers go on.
    fn on_observation(&mut self, now: &Now, emit: &mut Emit) -> Result<(), String>;
}

/// What a helper is, before it runs.
#[derive(Clone, Copy)]
pub struct HelperKind {
    pub name: &'static str,
    /// The names of the helpers whose events this one needs. They are turned on by themselves.
    pub requires: &'static [&'static str],
    /// Each kind of event it makes, and whether it happens many times a minute.
    pub produces: &'static [(&'static str, bool)],
    pub make: fn() -> Box<dyn Helper>,
}

/// The helpers of one engine.
pub struct Running {
    helpers: Vec<(HelperKind, Box<dyn Helper>)>,
    failed: Vec<&'static str>,
    log: Log,
}

impl Running {
    /// `known`: all helpers there are, in the order in which they run, each after those it requires. `asked`: the names of those that are wanted.
    /// The error names one that does not exist.
    pub fn new(known: &[HelperKind], asked: &[&str], log: Log) -> Result<Self, String> {
        let kinds = in_order(known, asked)?;
        Ok(Self { helpers: kinds.into_iter().map(|kind| (kind, (kind.make)())).collect(), failed: Vec::new(), log: log.of("engine.helping") })
    }

    /// The helpers' events for an observation with these events.
    pub fn run(&mut self, game: &mut GameState, time: f64, events: &[Event], letters: LetterSet, browser: bool) -> Vec<Event> {
        let state = game.snapshot();
        let mut made: Vec<(&'static str, Vec<Event>)> = Vec::new();
        for (kind, helper) in &mut self.helpers {
            let mut seen = events.to_vec();
            for required in kind.requires {
                seen.extend(made.iter().filter(|(name, _)| name == required).flat_map(|(_, its)| its.iter().cloned()));
            }
            let mut own = Vec::new();
            let mut unknown = None;
            let mut emit = |its: &'static str, data: Said| match kind.produces.iter().find(|(name, _)| *name == its) {
                Some((_, frequent)) => own.push(game.make(its, time, *frequent, data)),
                None => unknown = Some(its),
            };
            let done = catch_unwind(AssertUnwindSafe(|| helper.on_observation(&Now { events: &seen, state: &state, letters, browser }, &mut emit)))
                .unwrap_or_else(|_| Err("it broke off".to_owned()));
            let done = done.and_then(|()| unknown.map_or(Ok(()), |its| Err(format!("it does not say that it makes events of the kind {its}"))));
            if let Err(why) = done
                && !self.failed.contains(&kind.name)
            {
                self.failed.push(kind.name);
                self.log.error(&format!("the helper {} failed: {why}", kind.name));
                own.extend(game.report(time, &format!("The helper {} failed: {why}", kind.name)));
            }
            made.push((kind.name, own));
        }
        made.into_iter().flat_map(|(_, its)| its).collect()
    }
}

/// The helpers asked for and those they require, in the order of `known`. Follows `_in_order`.
fn in_order(known: &[HelperKind], asked: &[&str]) -> Result<Vec<HelperKind>, String> {
    let mut wanted: Vec<&str> = Vec::new();
    let mut open: Vec<&str> = asked.to_vec();
    while let Some(name) = open.pop() {
        let names = || known.iter().map(|kind| kind.name).collect::<Vec<_>>().join(", ");
        let kind = known.iter().find(|kind| kind.name == name).ok_or_else(|| format!("there is no helper '{name}'; there are {}", names()))?;
        if !wanted.contains(&kind.name) {
            wanted.push(kind.name);
            open.extend(kind.requires);
        }
    }
    Ok(known.iter().filter(|kind| wanted.contains(&kind.name)).copied().collect())
}
