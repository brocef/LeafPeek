//! The items' icons that the overlay draws: those the host has, kept here once drawn, and those still to be asked for.

use std::collections::BTreeMap;
use std::sync::Arc;

use picture::Pixels;
use types::{Json, Object};

use super::IconPixels;
use crate::core::MOST_WANTED;

/// Seconds after which an icon still missing is asked for again: the host forgets what was asked when icons are turned off.
const ASK_AGAIN: f64 = 60.0;

type Drawn = Arc<Pixels<4>>;

#[derive(Default)]
pub(super) struct Kept {
    /// The view's `icons`; None while icons are off or there are none.
    versions: Option<Object>,
    /// Each icon drawn so far: its version and its pixels.
    drawn: BTreeMap<i64, (Json, Drawn)>,
    /// The items of the drawing under way that have no icon yet, in the order they were drawn.
    lacking: Vec<i64>,
    /// Those asked for, and when.
    wanted: Vec<(i64, f64)>,
}

impl Kept {
    /// At the begin of a drawing.
    pub(super) fn see(&mut self, versions: Option<Object>) {
        if versions.is_none() {
            self.wanted.clear(); // the host forgets what was asked for when icons are turned off
        }
        self.versions = versions;
    }

    pub(super) fn on(&self) -> bool {
        self.versions.is_some()
    }

    /// The pixels of the icon of an item that is being drawn, or None while it is not there: then it is asked for afterwards.
    pub(super) fn icon(&mut self, item: i64, pixels: Option<&IconPixels>) -> Option<Drawn> {
        let version = self.versions.as_ref().and_then(|versions| versions.get(&item.to_string())).filter(|version| !version.is_null());
        let Some(version) = version else {
            if !self.lacking.contains(&item) {
                self.lacking.push(item);
            }
            return None;
        };
        if let Some((kept, drawn)) = self.drawn.get(&item)
            && kept == version
        {
            return Some(drawn.clone());
        }
        let found = pixels.and_then(|pixels| pixels(item))?; // None: icons were turned off since this view
        self.drawn.insert(item, (version.clone(), found.clone()));
        Some(found)
    }

    /// The messages that ask the host for the icons that the last drawing lacked, each at most once in `ASK_AGAIN`.
    pub(super) fn ask(&mut self, now: f64) -> Vec<Vec<i64>> {
        self.wanted.retain(|(_, at)| now - at < ASK_AGAIN);
        let mut ids = std::mem::take(&mut self.lacking);
        ids.retain(|item| !self.wanted.iter().any(|(wanted, _)| wanted == item));
        self.wanted.extend(ids.iter().map(|item| (*item, now)));
        ids.chunks(MOST_WANTED).map(<[i64]>::to_vec).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn more_items_than_one_message_may_hold_go_in_several() {
        let mut kept = Kept { lacking: (1..=1001).collect(), ..Kept::default() };
        let asked = kept.ask(0.0);
        assert_eq!(asked.iter().map(Vec::len).collect::<Vec<_>>(), [500, 500, 1]);
        assert_eq!(asked.concat(), (1..=1001).collect::<Vec<i64>>());
    }
}
