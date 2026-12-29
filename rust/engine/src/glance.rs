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

/// Seconds that pictures between two looks show a value at most while no look reads it, counted from the look whose value they replaced first. However often
/// they read it in that time, it does not begin anew: a number that only they read may be a wrong one, and would stay for good.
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
    /// Values that pictures between two looks read and that no look has read since, those that belong together in one.
    newer: Vec<Newer>,
    /// Counts every picture, looks and those between.
    rate: PictureRate,
    per_second: Option<i64>,
}

struct Newer {
    values: Values,
    read_at: f64,
    /// When the look was taken whose value they replaced first.
    since: f64,
    /// Their time is over. They are kept, so that the next picture between does not begin it anew: only a look that reads them can.
    over: bool,
}

impl Glances {
    /// What is shown after a look: the look, and over it the values that it did not read and a picture before it did. `now`: the time by now, since a look
    /// without a picture can have waited long for it.
    pub fn look(&mut self, seen: &Observation, look: &Shown, game: &GameState, now: f64) -> Showing {
        if !look.reading.is_reading() {
            self.rate.end();
            self.per_second = None;
            self.newer.clear(); // the next look can be seconds away, and nothing would end them before
        } else if seen.picture().is_some() {
            self.per_second = self.rate.picture(seen.time);
        }
        self.newer.retain(|newer| game.unread_since(&newer.values, newer.read_at));
        self.end_old(if seen.picture().is_some() { seen.time } else { now.max(seen.time) });
        let mut showing = Showing::of_look(look);
        if look.reading.is_reading() {
            showing.reading = ReadingStatus::Reading { per_second: self.per_second };
        }
        if self.lays_over() {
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
        let Found { analysis, faults, .. } = analyse_wanted(&seen.pixels, &asked, Wanted { needed: with.needed, ..Wanted::default() }, &mut |_| ());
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
        let looked_at = look.picture_time.unwrap_or(seen.time);
        for values in shown.into_iter().flatten() {
            match self.newer.iter_mut().find(|newer| newer.values.names().eq(values.names())) {
                Some(newer) => (newer.values, newer.read_at) = (values, seen.time),
                None => self.newer.push(Newer { values, read_at: seen.time, since: looked_at, over: false }),
            }
        }
        self.end_old(seen.time);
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

    /// What is shown when a look broke off, so that there is no new state: as before, but for what is laid over the last look's values, when its time is over by
    /// now. None when nothing changes.
    pub fn without_a_look(&mut self, look: &Shown, showing: &Showing, now: f64) -> Option<Showing> {
        let ended = self.end_old(now);
        let values = || self.laid_over(&look.values, |name, own| showing.values.get(name).map_or(own.visible, |last| last.visible));
        ended.then(|| Showing { values: values(), ..showing.clone() })
    }

    /// Whether the time of something ended by now.
    fn end_old(&mut self, now: f64) -> bool {
        let mut ended = false;
        for newer in self.newer.iter_mut().filter(|newer| !newer.over && now - newer.since >= LASTS) {
            (newer.over, ended) = (true, true);
        }
        ended
    }

    fn lays_over(&self) -> bool {
        self.newer.iter().any(|newer| !newer.over)
    }

    /// The look's values with the newer ones in their places. `visible`: whether the newest picture shows a value, by its name and what the look has. A name
    /// that the look does not have cannot be among the newer ones, since `GameState::glance` leaves out what no look has accepted.
    fn laid_over(&self, look: &Snapshot, visible: impl Fn(&str, &Accepted) -> bool) -> Arc<Snapshot> {
        let newest = |name: &str| self.newer.iter().find_map(|newer| Some((newer.values.get(name)?, newer)));
        let one = |(name, own): &(&'static str, Accepted)| {
            let accepted = match newest(name) {
                Some((_, newer)) if newer.over => own.clone(), // what the picture read is not what is shown, so it says nothing of it
                Some((value, newer)) => Accepted { value: Some(value.clone()), read_at: newer.read_at, visible: visible(name, own) },
                None => Accepted { visible: visible(name, own), ..own.clone() },
            };
            (*name, accepted)
        };
        Arc::new(Snapshot(look.0.iter().map(one).collect()))
    }
}
