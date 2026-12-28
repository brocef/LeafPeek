//! Which of a seller's visits are of one shop, though the computer's clock can have been wrong for some. Follows `Dates` and `same_shop` in
//! `store.py`.

/// Seconds between two visits of a seller, beyond which the shop counts as another one.
pub const LONGEST_GAP: f64 = 7.0 * 86400.0;

/// A stored visit, as far as it says which shop it was.
#[derive(Debug, Clone, PartialEq)]
pub struct Visited {
    pub number: i64,
    /// Its title and map as read.
    pub title: Option<String>,
    pub map: Option<String>,
    /// When it began and when it was last seen.
    pub started: f64,
    pub seen: f64,
}

/// The number of the moment now, which counts as a visit after all others.
const NOW: i64 = i64::MAX;

/// The visits between two steps of the dates.
#[derive(Debug, Clone, Copy)]
struct Stretch {
    first: i64,
    last: i64,
    /// The sum of all steps before it.
    off: f64,
}

/// What the dates of a seller's visits say of the time between them. They stand in the order they were written in. Where a date steps back, or more than
/// `LONGEST_GAP` forward, nobody saw the shop for long or the clock was set. The visits between two such steps are a stretch, and its `off` is the sum of
/// all such steps before it. Two stretches whose sums differ by no more than `LONGEST_GAP` go by the same clock, and nobody was away for longer between
/// them: the steps from one to the other were the clock's. So a gap ends a shop only where no two such stretches stand on its two sides (`near`). A visit
/// whose title was not read makes no stretch, since it can be another shop's.
#[derive(Debug)]
pub struct Dates {
    stretches: Vec<Stretch>,
    /// Each visit's number and sum, when it began.
    off: Vec<(i64, f64)>,
}

fn known(text: Option<&str>) -> Option<&str> {
    text.filter(|text| !text.is_empty())
}

impl Dates {
    /// `visits`: all of the seller's, the last one first. `now` counts as a visit after them: so a last date that is too late is known for wrong.
    pub fn new(visits: &[Visited], now: f64) -> Self {
        let mut made = Self { stretches: Vec::new(), off: Vec::with_capacity(visits.len() + 1) };
        let (mut off, mut before) = (0.0, None);
        let all = visits.iter().rev().map(|visit| (visit.number, known(visit.title.as_deref()).is_some(), visit.started, visit.seen));
        for (number, titled, started, seen) in all.chain([(NOW, true, now, now)]) {
            for (place, date) in [started, seen].into_iter().enumerate() {
                // The clock can be set during a visit too
                let step = before.map_or(0.0, |before| date - before);
                let here = if (0.0..=LONGEST_GAP).contains(&step) { off } else { off + step };
                if place == 0 {
                    made.off.push((number, here));
                }
                if !titled {
                    break;
                }
                match made.stretches.last_mut() {
                    Some(last) if last.off == here => last.last = number,
                    _ => made.stretches.push(Stretch { first: number, last: number, off: here }),
                }
                (off, before) = (here, Some(date));
            }
        }
        made
    }

    /// Whether two visits, one up to `number` and one from `later` on, show that there was no gap between these two, whatever their own dates say.
    fn near(&self, number: i64, later: i64) -> bool {
        let (before, after) = (|one: &&Stretch| one.first <= number, |one: &&Stretch| one.last >= later);
        self.stretches.iter().filter(before).any(|one| self.stretches.iter().filter(after).any(|other| (one.off - other.off).abs() <= LONGEST_GAP))
    }

    /// When a visit began that is dated `started`. The clock was wrong where all visits that go by it stand between visits that go by another one: then it is
    /// the date by that other clock, as if nobody had been away when the clock changed.
    pub fn right(&self, number: i64, started: f64) -> f64 {
        // The visits stand by their numbers, as they were written
        let Some(&(_, off)) = self.off.binary_search_by_key(&number, |(number, _)| *number).ok().and_then(|at| self.off.get(at)) else { return started };
        let (begins, ends) = self.reach(off).unwrap_or((number, number));
        for other in self.stretches.iter().rev().filter(|other| other.first < number && (other.off - off).abs() > LONGEST_GAP) {
            if self.reach(other.off).is_some_and(|(first, last)| first < begins && last > ends) {
                return started + other.off - off;
            }
        }
        started
    }

    /// The first and the last visit that go by a clock, None where no visit with a title does.
    fn reach(&self, off: f64) -> Option<(i64, i64)> {
        let mut same = self.stretches.iter().filter(|stretch| (stretch.off - off).abs() <= LONGEST_GAP);
        let first = same.next()?;
        Some((first.first, same.next_back().unwrap_or(first).last))
    }
}

/// How many of a seller's visits, the last one first, are of the same shop still as one with this title and map that began then. Another title or map ends
/// them, since the shop was set up anew then, and so does a gap of more than `LONGEST_GAP` between two neighbouring ones, unless `dates` say that the clock
/// was wrong. What was not read says nothing. A visit whose title was not read does not count for the gap.
pub fn same_shop(visits: &[Visited], title: Option<&str>, map: Option<&str>, mut began: f64, dates: &Dates) -> usize {
    let differ = |one: Option<&str>, other: Option<&str>| one.is_some() && other.is_some() && one != other;
    let (mut title, mut map) = (known(title), known(map));
    let mut later = NOW; // the number of the visit that began then
    for (many, visit) in visits.iter().enumerate() {
        let (its_title, its_map) = (known(visit.title.as_deref()), known(visit.map.as_deref()));
        let gap = began - visit.seen > LONGEST_GAP && !dates.near(visit.number, later);
        if gap || differ(title, its_title) || differ(map, its_map) {
            return many;
        }
        (title, map) = (title.or(its_title), map.or(its_map));
        if its_title.is_some() {
            (began, later) = (visit.started, visit.number);
        }
    }
    visits.len()
}
