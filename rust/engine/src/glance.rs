//! Reads a picture between two looks, and makes what is shown from it (`now::Showing`). It is given nothing that it could change: no events, no log, no files,
//! and the game's state and the learner for reading alone. What it remembers itself is used for showing alone.

use std::collections::BTreeSet;
use std::sync::Arc;

use picture::LetterSet;
use reader::analysis::{Asked, Found, Wanted, analyse_wanted};
use reader::kept::Kept;
use reader::panels::{FAILED, Fault, Panel};
use types::{Accepted, ReadArea, Snapshot, Values};

use crate::learning::Learner;
use crate::now::{Between, Showing};
use crate::observation::Observation;
use crate::reading_status::{PictureRate, ReadingStatus};
use crate::state::GameState;
use crate::view::{Looked, Shown};

/// Seconds that a value of a picture between two looks is shown at most, counted from when it was read, while no look reads it.
const LASTS: f64 = 1.0;

/// What a picture between two looks is read with.
pub(crate) struct With<'a> {
    pub panels: &'static [&'static dyn Panel],
    /// The panels whose contents are read; None for all.
    pub needed: Option<&'a BTreeSet<&'static str>>,
    pub letters: LetterSet,
    pub game: &'a GameState,
    pub learner: Option<&'a Learner>,
}

/// What is remembered for showing alone.
#[derive(Default)]
pub(crate) struct Glances {
    /// The answers of the readers' slow steps. Some go by the picture before, so the looks have a memory of their own.
    pub steps: Kept,
    /// Values that pictures between two looks showed and that no look has read since, those that belong together in one, each with its time.
    newer: Vec<(Values, f64)>,
    /// Counts every picture, looks and those between.
    rate: PictureRate,
    per_second: Option<i64>,
}

impl Glances {
    /// What is shown after a look: the look, and over it the values that it did not read and a picture before it did.
    pub fn look(&mut self, seen: &Observation, look: &Shown, game: &GameState) -> Showing {
        if !look.reading.is_reading() {
            self.rate.end();
            self.per_second = None;
        } else if seen.picture().is_some() {
            self.per_second = self.rate.picture(seen.time);
        }
        self.newer.retain(|(values, read_at)| game.unread_since(values, *read_at));
        self.forget_old(seen.time);
        let mut showing = Showing::of_look(look);
        if look.reading.is_reading() {
            showing.reading = ReadingStatus::Reading { per_second: self.per_second };
        }
        if !self.newer.is_empty() {
            (showing.look, showing.values) = (false, self.laid_over(&look.values, |_, own| own.visible));
        }
        showing
    }

    /// What is shown after a picture between two looks; None when it is dropped unread. The error says which reader broke down.
    pub fn between(&mut self, seen: &Between, (look, now): (&Shown, &Showing), with: &With) -> Result<Option<Showing>, String> {
        let size = (seen.pixels.width() as i64, seen.pixels.height() as i64);
        let newer = now.picture_time.is_some_and(|newest| seen.time > newest);
        if !look.looked.taken || look.looked.picture != Some(size) || !newer {
            return Ok(None);
        }
        // Only the game's own pictures have any between: a page's are all looks.
        let asked = Asked { browser: false, letters: with.letters, kept: Some(&self.steps), panels: with.panels };
        let Found { analysis, faults, .. } = analyse_wanted(&seen.pixels, &asked, Wanted { parts: None, needed: with.needed }, &mut |_| ());
        if let Some((reader, Fault(why))) = faults.first() {
            return Err(format!("the reader {reader} failed ({why})"));
        }
        let (mut readings, areas) = (analysis.readings, analysis.areas);
        if let Some((name, _)) = readings.iter().find(|(_, reading)| reading.reason == FAILED) {
            return Err(format!("the search for {name} failed")); // a panel whose search breaks off is in no list of faults
        }
        self.per_second = self.rate.picture(seen.time);
        // A fault leaves the items as they were read, as in a look, which also tells of it.
        if let Some(named) = with.learner.and_then(|learner| learner.known(&seen.pixels, &readings, &areas).ok().flatten()) {
            readings.insert(reader::inventory::NAME, named);
        }
        let shown = with.game.glance(seen.time, &seen.window, &readings);
        let of_it = shown.is_some();
        for values in shown.into_iter().flatten() {
            self.newer.retain(|(old, _)| !old.names().eq(values.names()));
            self.newer.push((values, seen.time));
        }
        self.forget_old(seen.time);
        let reading = ReadingStatus::Reading { per_second: self.per_second };
        if !of_it {
            // It may be of another character: all stays as it was last shown, but for what is too old by now.
            let values = self.laid_over(&look.values, |name, own| now.values.get(name).map_or(own.visible, |last| last.visible));
            return Ok(Some(Showing { look: false, values, reading, ..now.clone() }));
        }
        // A value of no reader, such as the channel, is as the look has it.
        let values = self.laid_over(&look.values, |name, own| readings.get(name).map_or(own.visible, |reading| reading.value.is_some()));
        // Why something does not read follows the looks: a part that reads in every other picture would flicker.
        let area = |(name, area): (&'static str, ReadArea)| {
            let reason = look.looked.area(name).map_or(area.reason, |of_look| of_look.reason);
            (name, ReadArea { reason, ..area })
        };
        let mut areas = areas;
        let in_order = with.panels.iter().flat_map(|panel| panel.readers()).filter_map(|reader| areas.remove_entry(reader.name()));
        let looked = Looked { areas: in_order.map(area).collect(), time: Some(seen.time), ..(*look.looked).clone() };
        let time = Some(seen.time);
        Ok(Some(Showing { look: false, values, looked: Arc::new(looked), reading, picture_time: time, new_picture_time: time }))
    }

    fn forget_old(&mut self, now: f64) {
        self.newer.retain(|(_, read_at)| now - read_at < LASTS);
    }

    /// The look's values with the newer ones in their places. `visible`: whether the newest picture shows a value, by its name and what the look has. A name
    /// that the look does not have cannot be among the newer ones, since `GameState::glance` leaves out what no look has accepted.
    fn laid_over(&self, look: &Snapshot, visible: impl Fn(&str, &Accepted) -> bool) -> Arc<Snapshot> {
        let newest = |name: &str| self.newer.iter().find_map(|(values, read_at)| Some((values.get(name)?, *read_at)));
        let one = |(name, own): &(&'static str, Accepted)| {
            let visible = visible(name, own);
            let accepted = match newest(name) {
                Some((value, read_at)) => Accepted { value: Some(value.clone()), read_at, visible },
                None => Accepted { visible, ..own.clone() },
            };
            (*name, accepted)
        };
        Arc::new(Snapshot(look.0.iter().map(one).collect()))
    }
}
