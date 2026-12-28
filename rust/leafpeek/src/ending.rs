//! The console's word on an end that takes long, so that an impatient player knows what a second Ctrl+C would cost.

use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;

use engine::inputs::Stopped;
use host::core::locked;
use system::StopRequests;

use crate::around::{Around, Print};

/// Seconds that the end may take before the console says so.
const MOMENT: f64 = 2.0;
const RECORDINGS: &str = "LeafPeek is still writing recordings to the disk, and ends when that is done. Ctrl+C ends it now and cuts them off.";
const OTHERWISE: &str = "LeafPeek is still shutting down, and ends when everything is saved. Ctrl+C ends it now, and what is not saved yet is lost.";

/// Whether recordings are still being written.
type Writes = Arc<dyn Fn() -> bool + Send + Sync>;

/// The end of a command. It is made before anything else that ends with the command, so that it is over last.
pub struct Ending {
    writes: Writes,
    stops: Arc<dyn StopRequests>,
    errors: Print,
    over: Arc<Stopped>,
    /// Whether the console has said that Ctrl+C ends LeafPeek now.
    told: Arc<Mutex<bool>>,
    waiting: Mutex<Option<JoinHandle<()>>>,
}

impl Ending {
    pub fn new(around: &Around, writes: impl Fn() -> bool + Send + Sync + 'static) -> Self {
        let (stops, errors) = (around.stops.clone(), around.errors.clone());
        Self { writes: Arc::new(writes), stops, errors, over: Arc::default(), told: Arc::default(), waiting: Mutex::default() }
    }

    /// The end begins. When it is not over in a moment, the console says so, and Ctrl+C then ends LeafPeek at once, by the system's own way. This is said on a
    /// thread of its own that needs neither the log nor the disk: one that hangs can hold up LeafPeek's own code anywhere.
    pub fn begin(&self) {
        let (over, stops, errors, writes, told) = (self.over.clone(), self.stops.clone(), self.errors.clone(), self.writes.clone(), self.told.clone());
        let says = move || {
            // A closed window of Windows ends the program soon anyway, and nobody would read it
            if over.wait(MOMENT) || stops.soon() {
                return;
            }
            let line = if writes() { RECORDINGS } else { OTHERWISE };
            {
                let mut told = locked(&told);
                _ = stops.leave_ctrl_c();
                *told = true;
            }
            errors.line(line);
        };
        // Without a thread it ends the same, and says nothing
        *locked(&self.waiting) = std::thread::Builder::new().name("leafpeek end".to_owned()).spawn(says).ok();
    }

    /// The player's settings, the plugins' records and the page are done with. From now on a request to stop changes nothing, unless the console has said that it
    /// does.
    pub fn all_but_recordings(&self) {
        let told = locked(&self.told);
        if !*told {
            _ = self.stops.ignore(); // whoever cannot ignore a request ends at it, which is what is happening anyway
        }
    }
}

impl Drop for Ending {
    fn drop(&mut self) {
        self.over.set();
        if let Some(waiting) = locked(&self.waiting).take() {
            _ = waiting.join();
        }
    }
}
