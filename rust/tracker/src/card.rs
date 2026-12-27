//! The card on the web pages' Overview. Follows `Tracker.overview`, `_card` and `_numbers`, and `_an_hour`, in `main.py`.

use helpers::rates::SHORTEST;

use crate::kit::{Cell, Part, Piece, Row, short_price};
use crate::panel::all_items;
use crate::texts::{duration, grouped, grouped_whole, in_minutes};
use crate::tracker::Tracker;

/// Seconds: its numbers per hour are made anew at most so often, all at once. At every drawing they changed several times a second.
const NEW_NUMBERS: f64 = 10.0;
/// Seconds: the time to the next level is left out from here on: in town it rises to days, which tells nothing.
const FAR: f64 = 10.0 * 3600.0;
/// A figure on the card always has a line below it, so that nothing moves when one comes or goes.
const NOTHING_BELOW: &str = "\u{a0}";
const NAMES: [&str; 4] = ["EXP gained", "EXP per hour", "Mesos gained", "Mesos per hour"];

/// The card's numbers per hour, which stay for `NEW_NUMBERS` seconds.
#[derive(Debug, Clone)]
pub struct PerHour {
    of: Of,
    made: f64,
    /// Over the last 10 minutes.
    exp: Option<f64>,
    mesos: Option<f64>,
    /// Over the session, without its pauses.
    exp_average: Option<f64>,
    mesos_average: Option<f64>,
    /// Seconds.
    to_level: Option<f64>,
}

/// With another of these they are made anew at once.
#[derive(Debug, Clone, PartialEq)]
struct Of {
    session: u64,
    running_since: Option<f64>,
    stands_since: Option<f64>,
    ended: bool,
}

/// A figure per hour in a session: large the rate of the last 10 minutes, below it the average, both to three figures, and exact when pointed at.
/// Follows `_an_hour`.
fn an_hour(rate: Option<f64>, average: Option<f64>) -> Cell {
    let exact = [(rate, "in the last 10 minutes"), (average, "over the session")];
    let exact: Vec<String> = exact.into_iter().filter_map(|(number, of)| Some(format!("{} {of}", grouped_whole(number?)))).collect();
    Cell {
        text: Some(rate.map_or("–".to_owned(), short_price)),
        unit: Some("last 10 min"),
        note: Some(average.map_or(NOTHING_BELOW.to_owned(), |average| format!("{} over the session", short_price(average)))),
        hint: (!exact.is_empty()).then(|| format!("Per hour: {}", exact.join(", "))),
        ..Cell::default()
    }
}

impl Tracker {
    /// From the drawing just made: always the same six parts, so that nothing on the page moves. It changes nothing that the panel or the kept session
    /// shows.
    pub fn overview(&mut self) -> Vec<Part> {
        let (numbers, waiting, status) = (self.numbers(), self.waiting(), self.status());
        let notice = (!self.notice.is_empty()).then(|| vec![Piece::from(self.notice.as_str())]);
        let (Some(session), Some(numbers)) = (&mut self.session, numbers) else {
            let none = || Cell { text: Some("–".to_owned()), note: Some(NOTHING_BELOW.to_owned()), ..Cell::default() };
            let last = notice.unwrap_or_else(|| vec!["A session counts the EXP, mesos and items that you gain".into()]);
            return self.card("no session", [none(), none(), none(), none()], last);
        };
        let unread = self.found.unread;
        let lost = if session.lost != 0 { format!("lost {}", grouped(session.lost)) } else { NOTHING_BELOW.to_owned() };
        let figures = [
            Cell { number: Some(session.exp()), note: Some(unread.map_or(lost, str::to_owned)), tone: unread.map(|_| "warning"), ..Cell::default() },
            an_hour(numbers.exp, numbers.exp_average),
            Cell { number: Some(session.mesos), note: Some(NOTHING_BELOW.to_owned()), ..Cell::default() },
            an_hour(numbers.mesos, numbers.mesos_average),
        ];
        let (at_least, items) = all_items(session);
        let level = numbers.to_level.filter(|seconds| (0.0..FAR).contains(seconds)).map_or(String::new(), |seconds| format!(", level in {}", duration(seconds)));
        let gained = || format!("{at_least}{} item{} gained{level}", grouped(items), if items == 1 { "" } else { "s" });
        let length = in_minutes(session.length(self.now).max(0.0));
        let request = Some(self.found.request.clone()).filter(|request| !request.is_empty());
        let last = notice.or(waiting.map(|waiting| vec![waiting.into()])).or(request).unwrap_or_else(|| vec![gained().into()]);
        self.card(&format!("{status}, {length}"), figures, last)
    }

    /// Follows `_card`.
    fn card(&self, status: &str, figures: [Cell; 4], last: Vec<Piece>) -> Vec<Part> {
        let mut first = self.buttons();
        first.push(format!("  {status}").into());
        let tone = if self.notice.is_empty() { "neutral" } else { "bad" };
        let mut parts = vec![Part::Row(Row { pieces: first, tone: Some("neutral"), wrap: true, ..Row::default() })];
        parts.extend(NAMES.into_iter().zip(figures).map(|(name, figure)| Part::Stat(name, figure)));
        parts.push(Part::Row(Row { pieces: last, tone: Some(tone), mark: Some("auto"), wrap: true, colour: None }));
        parts
    }

    /// Those of the last drawing in which they were made, until `NEW_NUMBERS` seconds have passed or the session began, paused, went on or ended, or the
    /// game or the player went away or came back. None without a session. Follows `_numbers`.
    fn numbers(&mut self) -> Option<PerHour> {
        let session = self.session.as_ref()?;
        let of = Of { session: self.session_number, running_since: session.running_since, stands_since: session.left_out.since(), ended: self.ended };
        let kept = self.per_hour.take().filter(|kept| kept.of == of && (0.0..NEW_NUMBERS).contains(&(self.now - kept.made)));
        self.per_hour = Some(kept.unwrap_or_else(|| {
            let seconds = session.length(self.now);
            let average = |gained: i64| (seconds >= SHORTEST).then(|| (gained * 3600) as f64 / seconds);
            let (exp_average, mesos_average) = (average(session.exp()), average(session.mesos));
            PerHour { of, made: self.now, exp: self.found.exp, mesos: self.found.mesos, exp_average, mesos_average, to_level: self.found.to_level }
        }));
        self.per_hour.clone()
    }
}
