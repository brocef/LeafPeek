//! How many pictures a second are read, as the dock's grip says it.

use overlay::{NO_FPS, fps};
use types::Json;

/// Seconds for which a number stands there before another one takes its place, so that it can be read and the overlay is not drawn anew for it all the time.
const STANDS: f64 = 1.0;

/// The text beside the grip's mark.
#[derive(Debug, Default)]
pub struct Pace {
    /// The number in it, or None while nothing is read, and since when it stands there. Without any, the view says nothing of reading.
    now: Option<(Option<i64>, f64)>,
}

impl Pace {
    /// Takes the view's `reading`; an older host sends none. That reading began or stopped is shown at once.
    pub fn see(&mut self, reading: Option<&Json>, now: f64) {
        let Some(reading) = reading.filter(|reading| reading.object().is_some()) else {
            self.now = None;
            return;
        };
        let reads = reading.get("state").and_then(Json::text) == Some("reading");
        let new = reading.get("per_second").and_then(Json::whole).filter(|_| reads);
        let stays = self.now.is_some_and(|(old, since)| old == new || old.is_some() && new.is_some() && (0.0..STANDS).contains(&(now - since)));
        if !stays {
            self.now = Some((new, now));
        }
    }

    pub fn shown(&self) -> Option<String> {
        self.now.map(|(number, _)| number.map_or_else(|| NO_FPS.to_owned(), fps))
    }
}

#[cfg(test)]
#[allow(clippy::expect_used, clippy::indexing_slicing)]
mod tests {
    use super::*;

    fn reading(state: &str, per_second: &str) -> Json {
        Json::parse(&format!(r#"{{"state": "{state}", "reason": null, "per_second": {per_second}, "missed": false}}"#)).expect("a reading")
    }

    fn says(pace: &mut Pace, reading: Option<Json>, now: f64) -> Option<String> {
        pace.see(reading.as_ref(), now);
        pace.shown()
    }

    #[test]
    fn it_says_the_number_or_a_dash_and_nothing_for_an_older_host() {
        for (state, per_second, text) in [
            ("reading", "4", "4 FPS"),
            ("reading", "0", "<1 FPS"),
            ("reading", "null", NO_FPS),
            ("waiting", "null", NO_FPS),
            ("no_picture", "null", NO_FPS),
            ("no_picture", "4", NO_FPS),
        ] {
            assert_eq!(says(&mut Pace::default(), Some(reading(state, per_second)), 0.0).as_deref(), Some(text), "{state} {per_second}");
        }
        for none in [None, Some(Json::Null)] {
            assert_eq!(says(&mut Pace::default(), none, 0.0), None);
        }
    }

    #[test]
    fn a_number_stands_for_a_second_and_the_newest_follows() {
        let mut pace = Pace::default();
        let mut texts = Vec::new();
        for tenth in 0..100 {
            texts.push(says(&mut pace, Some(reading("reading", &(tenth % 7 + 4).to_string())), f64::from(tenth) / 10.0));
        }
        assert!(texts.windows(2).filter(|two| two[0] != two[1]).count() < 10);
        assert_eq!(says(&mut pace, Some(reading("reading", "20")), 11.5).as_deref(), Some("20 FPS"));
    }

    #[test]
    fn a_stop_and_a_start_are_shown_at_once() {
        let mut pace = Pace::default();
        assert_eq!(says(&mut pace, Some(reading("reading", "4")), 0.0).as_deref(), Some("4 FPS"));
        assert_eq!(says(&mut pace, Some(reading("no_picture", "null")), 0.1).as_deref(), Some(NO_FPS));
        assert_eq!(says(&mut pace, Some(reading("reading", "5")), 0.2).as_deref(), Some("5 FPS"));
        assert_eq!(says(&mut pace, None, 0.3), None);
    }
}
