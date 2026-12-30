//! Joins what the engine and the package `telling` offer to what the host wants to be handed. The logs themselves are in the package `around`. Nothing here decides anything.

use std::collections::BTreeSet;
use std::sync::{Arc, Mutex, Weak};

use engine::Engine;
use engine::inputs::{FrameInput, PushInput};
use engine::now::Showing;
use engine::subscriptions::Subscription;
use engine::view::{Looked, Shown, Wakes};
use telling::logs::{self, Record};
use telling::now::{Known, Now, Told};
use types::{Event, Json, Snapshot};

use crate::core::{Reads, Saying, Subscribed, locked};
use crate::driven::Steps;
use crate::plugins::Drawing;

pub use around::log::{Console, CoreLogs, Hiding, Places, Prints};

impl Subscribed for Subscription {
    fn poll(&self) -> Vec<Event> {
        Self::poll(self)
    }

    fn end(&self) {
        Self::end(self);
    }
}

/// An engine with its input, as the host uses the two.
pub struct Reader<I> {
    pub engine: Engine,
    pub input: Arc<I>,
}

impl<I: FrameInput> Reads for Reader<I> {
    fn now(&self) -> Shown {
        self.engine.state().now()
    }

    fn both(&self) -> (Shown, Showing) {
        self.engine.state().both()
    }

    fn wake(&self, wakes: Wakes) {
        self.engine.state().wake(wakes);
    }

    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        self.engine.subscribe(kinds)
    }

    fn need(&self, panels: Option<BTreeSet<String>>) {
        self.engine.need(panels);
    }

    fn set_rate(&self, pictures: i64) {
        self.input.set_rate(pictures as f64);
    }

    fn start(&self) -> Result<(), String> {
        self.engine.start()
    }

    fn stop(&self) {
        self.engine.stop();
    }
}

impl Steps for Reader<PushInput> {
    fn open(&self) {
        // A program hands the pictures over, so there is nothing that could be missing
        _ = self.input.open();
    }

    fn take(&self) {
        self.engine.take(|| Ok(self.input.poll()));
    }
}

/// The sentences for the view, from the engine's own form of a look.
pub struct Sentences {
    state: Mutex<(Now, Option<Arc<Looked>>, u64)>,
}

impl Sentences {
    /// The panels are those that the engine looks for.
    pub fn new(panels: &[&dyn reader::panels::Panel]) -> Self {
        let panel_of = panels.iter().flat_map(|panel| panel.readers().iter().map(|reader| (reader.name().to_owned(), panel.name().to_owned())));
        Self { state: Mutex::new((Now::new(panel_of.collect()), None, 0)) }
    }
}

/// What a plugin tells, as its drawing holds it.
type Marked = (String, String, String, Option<Vec<(String, Json)>>);

fn known(value: &Json) -> Known {
    match value {
        Json::Whole(number) => Known::Whole(*number),
        Json::Text(word) => Known::Word(word.clone()),
        other => Known::Word(other.written()),
    }
}

impl Saying for Sentences {
    fn see(&self, looked: &Arc<Looked>, values: &Snapshot) {
        let mut state = locked(&self.state);
        let (now, last, number) = &mut *state;
        // Python asks whether it is the same record. Each look of the engine makes a new one
        if !last.as_ref().is_some_and(|last| Arc::ptr_eq(last, looked)) {
            *last = Some(looked.clone());
            *number += 1;
        }
        let looked = telling::now::Looked {
            number: *number,
            time: looked.time,
            taken: looked.taken,
            over: looked.over,
            areas: looked.areas.iter().map(|(name, area)| (*name, area.reason)).collect(),
            unread: looked.unread.clone(),
            perhaps: looked.perhaps.clone(),
        };
        now.see(&looked, telling::now::Values::of(values));
    }

    fn missed(&self) -> bool {
        locked(&self.state).0.missed()
    }

    fn entries(&self, telling: &[(&str, &Drawing)]) -> Json {
        let told = |(reader, part, code, facts): &Marked| Told {
            code: (reader.clone(), part.clone(), code.clone()),
            facts: facts.as_ref().map(|facts| facts.iter().map(|(name, value)| (name.clone(), known(value))).collect()),
        };
        let of_one = |drawing: &Drawing| drawing.explains.iter().map(|(at, marks)| (*at, marks.iter().map(told).collect())).collect();
        let telling: Vec<_> = telling.iter().map(|(name, drawing)| ((*name).to_owned(), of_one(drawing))).collect();
        locked(&self.state).0.entries(&telling).iter().map(Json::from).collect()
    }
}

/// The engine's log as lines of the core's, each with the part that wrote it. Weak, since the logs outlive the engine and not the other way round.
pub fn for_engine(logs: &Arc<CoreLogs>) -> engine::Log {
    let logs: Weak<CoreLogs> = Arc::downgrade(logs);
    engine::Log::with_parts(move |level, part, line| {
        let level = match level {
            engine::Level::Debug => logs::Level::Debug,
            engine::Level::Info => logs::Level::Info,
            engine::Level::Warning => logs::Level::Warning,
            engine::Level::Error => logs::Level::Error,
        };
        if let Some(logs) = logs.upgrade() {
            logs.write(&Record::new(level, part, line));
        }
    })
}
