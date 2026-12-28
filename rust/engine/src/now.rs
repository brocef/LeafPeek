//! What is made from every picture, for showing alone, beside what is made from looks.
//!
//! A look is a picture that the values, the events and all records go by: an `Observation`. A picture between two looks is a `Between`. The two have nothing
//! in common, so the compiler refuses one where the other is wanted:
//!
//! ```
//! use leafpeek_engine::{Engine, Observation};
//! fn reads(engine: &Engine, look: &Observation) {
//!     engine.process(look, None);
//! }
//! ```
//!
//! ```compile_fail
//! use leafpeek_engine::{Engine, now::Between};
//! fn reads(engine: &Engine, between: &Between) {
//!     engine.process(between, None);
//! }
//! ```

use std::sync::Arc;

use picture::Pixels;
use types::Snapshot;

use crate::observation::GameWindow;
use crate::reading_status::ReadingStatus;
use crate::view::{Looked, Shown};

/// A picture between two looks. One that could not be taken is not told of, so there is no reason in it.
#[derive(Debug, Clone, PartialEq)]
pub struct Between {
    /// When it was asked for, on the clock of the observations' times.
    pub time: f64,
    pub window: GameWindow,
    pub pixels: Arc<Pixels>,
}

/// What displays show now: the last look, with what the pictures since then read laid over it. Nothing may be counted, recorded or decided by it; for that
/// there is `Shown`, which looks alone make.
#[derive(Debug, Clone, Default)]
pub struct Showing {
    /// It is the last look as it is, with nothing laid over it.
    pub look: bool,
    pub values: Arc<Snapshot>,
    pub looked: Arc<Looked>,
    /// As the looks say it, but for the pictures a second, which count every picture that was read.
    pub reading: ReadingStatus,
    /// As in `Shown`, of the newest picture in here.
    pub picture_time: Option<f64>,
    pub new_picture_time: Option<f64>,
}

impl Showing {
    /// A look as it is.
    pub fn of_look(look: &Shown) -> Self {
        let Shown { values, looked, reading, picture_time, new_picture_time, .. } = look.clone();
        Self { look: true, values, looked, reading, picture_time, new_picture_time }
    }
}
