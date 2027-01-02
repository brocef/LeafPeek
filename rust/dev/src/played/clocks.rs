//! Two clocks in place of one. The evenings are put together with a single clock, since that is easier to write and to read. But a host has two: LeafPeek's own begins
//! near 0 when LeafPeek starts, and the computer's counts the seconds since 1970. A plugin that takes one for the other would answer every evening rightly as long as
//! both say the same, and would date each visit to 1970 for a player. So before a run is played its clocks are put far apart.
//!
//! - **LeafPeek's** has every `time`, `read_at`, `picture_time` and `new_picture_time` of a message, and the `since` of an event. All of them in a run go back by the
//!   same number of whole seconds, so that the earliest lies between 100 and 101.
//! - **The computer's** has the `clock` beside a message, and every date in a database. It stays as it is, unless that would be before 2001, as in the evenings
//!   of Python's tests, which count from about 1,000,000: then 15,000 days are added to each.
//!
//! Both numbers are whole, so what lay a quarter of a second apart still does.

use std::collections::BTreeMap;

use types::{Json, Object};

use super::Run;

/// Whose clock a time is of.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Clock {
    LeafPeek,
    Computer,
}

/// The beginning of 2001 in seconds since 1970. A computer's clock that says less is none of today's.
pub const YEAR_2001: f64 = 978_307_200.0;
/// 15,000 days in seconds.
const MUCH_LATER: i64 = 1_296_000_000;
/// Where LeafPeek's clock is at the first time of a run.
const BEGINS: i64 = 100;

/// The earliest time of each clock in a run.
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Earliest {
    pub leafpeek: Option<f64>,
    pub computer: Option<f64>,
}

impl Earliest {
    pub fn take(&mut self, clock: Clock, time: f64) {
        let of = match clock {
            Clock::LeafPeek => &mut self.leafpeek,
            Clock::Computer => &mut self.computer,
        };
        *of = Some(of.map_or(time, |before| before.min(time)));
    }

    pub fn apart(&self) -> Apart {
        let back = self.leafpeek.map_or(0, |time| time.floor() as i64 - BEGINS);
        Apart { back, on: if self.computer.is_some_and(|time| time < YEAR_2001) { MUCH_LATER } else { 0 } }
    }
}

/// By how many seconds the times of a run are moved.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Apart {
    /// Taken from LeafPeek's times.
    pub back: i64,
    /// Added to the computer's.
    pub on: i64,
}

impl Apart {
    /// How many seconds the computer's clock is ahead of LeafPeek's afterwards, when both said the same before.
    pub fn ahead(self) -> i64 {
        self.back + self.on
    }

    pub fn moves(self, clock: Clock, time: &mut Json) {
        let by = match clock {
            Clock::LeafPeek => -self.back,
            Clock::Computer => self.on,
        };
        match time {
            Json::Whole(time) => *time += by,
            Json::Fraction(time) => *time += by as f64,
            _ => {}
        }
    }
}

/// What is done with each time that is found.
pub type Each<'a> = &'a mut dyn FnMut(Clock, &mut Json);

/// The run as a host plays it, with the computer's clock so far ahead of LeafPeek's.
pub(super) fn apart(mut run: Run) -> Result<Run, String> {
    let wrong = |why: String, run: &Run| format!("{}: {why}", run.name);
    if run.steps.first().is_none_or(|step| step.beside.clock.is_none()) {
        return Err(wrong("nothing says what the computer's clock is at the first message".to_owned(), &run));
    }
    let mut earliest = Earliest::default();
    each_time(&mut run, &mut |clock, time| earliest.take(clock, time)).map_err(|why| wrong(why, &run))?;
    let apart = earliest.apart();
    put_apart(run, apart)
}

/// Tells every time of the run, and for each state that has no `clock` beside it also the computer's, which it sets to its own time.
pub(super) fn each_time(run: &mut Run, one: &mut dyn FnMut(Clock, f64)) -> Result<(), String> {
    times(run, &mut |clock, time| time.number().into_iter().for_each(|time| one(clock, time)))?;
    let of_states = run.steps.iter().filter(|step| step.beside.clock.is_none() && super::is_state(&step.message));
    of_states.filter_map(|step| step.message.get("time")?.number()).for_each(|time| one(Clock::Computer, time));
    Ok(())
}

pub(super) fn put_apart(mut run: Run, apart: Apart) -> Result<Run, String> {
    times(&mut run, &mut |clock, time| apart.moves(clock, time)).map_err(|why| format!("{}: {why}", run.name))?;
    run.apart = apart;
    Ok(run)
}

fn times(run: &mut Run, each: Each) -> Result<(), String> {
    for step in &mut run.steps {
        if let Some(clock) = &mut step.beside.clock {
            let mut time = Json::Fraction(*clock);
            each(Clock::Computer, &mut time);
            *clock = time.number().unwrap_or(*clock);
        }
        let names: Vec<String> = step.beside.laid.names().map(str::to_owned).collect();
        for name in names {
            if let Some(Json::Object(laid)) = step.beside.laid.get_mut(&name)
                && let Some(database) = laid.get_mut("database")
            {
                of_database(database, each)?;
            }
        }
        of_message(&mut step.message, each)?;
    }
    Ok(())
}

/// Every field of this object, with its name.
fn fields<'a>(object: &'a mut Object, mut one: impl FnMut(&str, &mut Json) -> Result<(), String> + 'a) -> Result<(), String> {
    let names: Vec<String> = object.names().map(str::to_owned).collect();
    names.iter().try_for_each(|name| object.get_mut(name).map_or(Ok(()), |value| one(name, value)))
}

fn of_message(message: &mut Json, each: Each) -> Result<(), String> {
    let kind = message.get("type").and_then(Json::text).unwrap_or_default().to_owned();
    let Json::Object(message) = message else { return Err("a message that is none".to_owned()) };
    match kind.as_str() {
        "state" => fields(message, |name, value| match (name, value) {
            ("time" | "picture_time" | "new_picture_time", time) => {
                each(Clock::LeafPeek, time);
                Ok(())
            }
            ("values", Json::Object(values)) => fields(values, |of, value| {
                let Json::Object(value) = value else { return Err(format!("the value {of} is no object")) };
                fields(value, |name, field| match name {
                    "read_at" => {
                        each(Clock::LeafPeek, field);
                        Ok(())
                    }
                    "value" | "visible" => Ok(()),
                    _ => Err(format!("nobody knows whether {of}/{name} is a time")),
                })
            }),
            ("type" | "areas" | "scale" | "text_size" | "unread", _) => Ok(()),
            _ => Err(format!("nobody knows whether {name} of a state is a time")),
        }),
        "event" => {
            let Some(Json::Object(event)) = message.get_mut("event") else { return Err("an event without its fields".to_owned()) };
            if event.get("kind").and_then(Json::text) != Some("whereabouts_changed") {
                return Err("an event of which nobody knows what in it is a time".to_owned());
            }
            fields(event, |name, value| match (name, value) {
                ("time", time) => {
                    each(Clock::LeafPeek, time);
                    Ok(())
                }
                ("data", Json::Object(data)) => fields(data, |name, value| match name {
                    "since" => {
                        each(Clock::LeafPeek, value);
                        Ok(())
                    }
                    "server" | "channel" => Ok(()),
                    _ => Err(format!("nobody knows whether {name} of this event is a time")),
                }),
                ("kind" | "sequence" | "stint", _) => Ok(()),
                _ => Err(format!("nobody knows whether {name} of an event is a time")),
            })
        }
        "hello" | "settings" | "click" | "input" | "page" | "goodbye" => Ok(()),
        _ => Err(format!("nobody knows what is a time in a message \"{kind}\"")),
    }
}

type Columns = &'static [(&'static str, bool)];

/// Every column of the Market Analyzer's tables, in their order, and whether it holds a date. Each date is the computer's.
const TABLES: [(&str, Columns); 10] = [
    (
        "visits",
        &[
            ("id", false),
            ("seller", false),
            ("server", false),
            ("channel", false),
            ("map", false),
            ("title", false),
            ("started", true),
            ("seen", true),
            ("finished", false), // 1 or 0
            ("own", false),
            ("pages", false),
        ],
    ),
    (
        "listings",
        &[
            ("visit", false),
            ("name", false),
            ("item_id", false),
            ("category", false),
            ("price", false),
            ("per_bundle", false),
            ("count", false),
            ("sold", false),
            ("rows", false),
            ("was", false), // the price before
        ],
    ),
    ("sales", &[("visit", false), ("name", false), ("item_id", false), ("category", false), ("each", false), ("items", false), ("time", true)]),
    (
        "checks",
        &[
            ("visit", false),
            ("name", false),
            ("item_id", false),
            ("price", false),
            ("per_bundle", false),
            ("stats", false),
            ("slots", false),
            ("improved", false),
            ("gender", false),
            ("type", false),
            ("read", true),
            ("ended", true),
            ("sold", false),
            ("slot", false),
        ],
    ),
    (
        "slots",
        &[
            ("visit", false),
            ("slot", false),
            ("certain", false),
            ("name", false),
            ("item_id", false),
            ("price", false),
            ("per_bundle", false),
            ("count", false),
            ("sold", false),
            ("seen", true),
            ("read", true),
        ],
    ),
    ("stocked", &[("seller", false), ("server", false)]),
    ("counted", &[("visit", false), ("opened", true), ("sold", false)]),
    ("places", &[("visit", false), ("pages", false), ("shown", false)]),
    ("unnamed", &[("id", false), ("server", false), ("channel", false), ("map", false), ("title", false), ("started", true), ("seen", true)]),
    (
        "unnamed_rows",
        &[
            ("unnamed", false),
            ("name", false),
            ("item_id", false),
            ("category", false),
            ("price", false),
            ("per_bundle", false),
            ("count", false),
            ("sold", false),
            ("rows", false),
        ],
    ),
];

fn columns_of(table: &str) -> Option<Columns> {
    TABLES.iter().find(|(name, _)| *name == table).map(|(_, columns)| *columns)
}

/// For each of these columns whether it holds a date. One that is not known here is refused, since its dates would stay on the wrong clock.
fn dates_of(table: &str, columns: &[String]) -> Result<Vec<bool>, String> {
    let known = columns_of(table).ok_or_else(|| format!("nobody knows which columns of the table {table} are dates"))?;
    let is_date = |column: &String| known.iter().find(|(name, _)| name == column).map(|(_, is_date)| *is_date);
    columns.iter().map(|column| is_date(column).ok_or_else(|| format!("nobody knows whether {column} of the table {table} is a date"))).collect()
}

fn of_database(database: &mut Json, each: Each) -> Result<(), String> {
    let columns = market::proof::evening::columns(database)?;
    // Of every table, also of one that has no rows yet
    let dates = columns.iter().map(|(table, columns)| Ok((table.as_str(), dates_of(table, columns)?))).collect::<Result<BTreeMap<_, _>, String>>()?;
    let Json::Object(database) = database else { return Ok(()) };
    let Some(Json::Object(tables)) = database.get_mut("rows") else { return Ok(()) };
    fields(tables, |table, rows| {
        let dates = dates.get(table).ok_or_else(|| format!("rows of a table {table} that the schema does not make"))?;
        let Json::List(rows) = rows else { return Err(format!("the rows of {table} are no list")) };
        for row in rows {
            let Json::List(row) = row else { return Err(format!("a row of {table} is no list")) };
            if row.len() != dates.len() + 1 {
                return Err(format!("a row of {table} has {} values, and the table {} columns", row.len(), dates.len()));
            }
            // The row's number stands first
            row.iter_mut().skip(1).zip(dates).filter(|(_, is_date)| **is_date).for_each(|(value, _)| each(Clock::Computer, value));
        }
        Ok(())
    })
}

/// Compares what was answered with one clock and with two.
#[cfg(test)]
pub mod comparing {
    use std::collections::{BTreeMap, BTreeSet};

    use types::Json;

    use super::{Apart, BEGINS, Clock, Earliest, MUCH_LATER, YEAR_2001, columns_of};

    /// The evenings and most runs that are not of this century count from about 1,000,000. Other runs begin at 1 or 100, where a time cannot be told from a price.
    const EVENINGS_COUNT_FROM: f64 = 900_000.0;

    /// The fifth entry of a piece says when it was read. `pieces_sold` gets no clock and uses it only to tell which piece was read before which, and the book asks with 1 and 2, which
    /// look like no date. So these places are noted wherever a number stands there.
    const ONLY_AN_ORDER: [&str; 2] = ["asked/pieces_sold/arguments/visits/*/checks/*/0/4", "pieces_sold/answer/*/3/4"];

    /// What became of a number that is a time, or looks like one.
    #[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
    pub enum Moved {
        WithLeafPeek,
        WithTheComputer,
        /// It stays the same with two clocks, though it looks like a date.
        Stays,
    }

    /// By the place of a number: how it moved. Entries of a list whose entries are all of one kind have one place, `*`, and so have the fields of an object that are numbers.
    pub type Places = BTreeMap<String, BTreeSet<Moved>>;

    /// The times that a run begins with, by which another number is known that looks like one.
    #[derive(Debug, Clone, Copy, Default)]
    pub struct Times {
        earliest: Earliest,
        latest: Option<f64>,
    }

    impl Times {
        pub fn take(&mut self, clock: Clock, time: f64) {
            self.earliest.take(clock, time);
            self.latest = Some(self.latest.map_or(time, |latest| latest.max(time)));
        }

        /// By how much the clocks are put apart for the comparison: each one moves, also where the book leaves it as it is. So nothing that stays is a time that went with its clock.
        pub fn apart(&self) -> Apart {
            let back = self.earliest.leafpeek.map_or(0, |time| time.floor() as i64 - BEGINS);
            Apart { back: if back == 0 && self.earliest.leafpeek.is_some() { -1 } else { back }, on: self.earliest.computer.map_or(0, |_| MUCH_LATER) }
        }

        /// A number of this century, or one among the times of the run.
        fn has(&self, number: f64) -> bool {
            let first = self.earliest.leafpeek.into_iter().chain(self.earliest.computer).reduce(f64::min);
            number >= YEAR_2001 || number >= EVENINGS_COUNT_FROM && first.zip(self.latest).is_some_and(|(first, latest)| (first..=latest).contains(&number))
        }

        /// What is otherwise with two clocks, beside that each time went with its own.
        pub fn otherwise(&self, one: &Json, two: &Json, at: &str, places: &mut Places) -> Option<String> {
            let found = |at: &str, moved: Moved, places: &mut Places| _ = places.entry(at.to_owned()).or_default().insert(moved);
            match (one, two) {
                (Json::Object(one), Json::Object(two)) if one.len() == two.len() => one.iter().find_map(|(name, one)| {
                    let inner = if name.parse::<u64>().is_ok() { format!("{at}/*") } else { format!("{at}/{name}") };
                    two.get(name).map_or(Some(format!("{at}: no {name}")), |two| self.otherwise(one, two, &inner, places))
                }),
                (Json::List(one), Json::List(two)) if one.len() == two.len() => {
                    let names = names_of(at, one);
                    one.iter().zip(two).enumerate().find_map(|(place, (one, two))| {
                        let name = names.as_ref().map_or("*".to_owned(), |names| names.get(place).cloned().unwrap_or_else(|| place.to_string()));
                        self.otherwise(one, two, &format!("{at}/{name}"), places)
                    })
                }
                _ if one == two || one.number().zip(two.number()).is_some_and(|(one, two)| one == two) => {
                    let in_text = |text: &str| text.split(|letter: char| !letter.is_ascii_digit() && letter != '.').any(|part| part.parse().is_ok_and(|number| self.has(number)));
                    if one.number().is_some_and(|number| self.has(number) || ONLY_AN_ORDER.contains(&at)) || one.text().is_some_and(in_text) {
                        found(at, Moved::Stays, places);
                    }
                    None
                }
                _ => {
                    let (by, apart) = (one.number().zip(two.number()).map(|(one, two)| two - one), self.apart());
                    let is = |wanted: i64| by.is_some_and(|by| wanted != 0 && (by - wanted as f64).abs() < 0.00001);
                    let moved = match by {
                        _ if is(-apart.back) => Moved::WithLeafPeek,
                        _ if is(apart.on) => Moved::WithTheComputer,
                        _ => return Some(format!("{at}: {} with one clock, {} with two", one.written(), two.written())),
                    };
                    found(at, moved, places);
                    None
                }
            }
        }
    }

    /// What the places of a list are called, if each has a meaning of its own: in a row of the database its columns, in a chart's point what it is, and else its numbers from 0 where the
    /// entries are of several kinds. A row that did not read is null beside the time of that.
    fn names_of(at: &str, entries: &[Json]) -> Option<Vec<String>> {
        let table = at.strip_prefix("database/").and_then(|rest| rest.split_once('/')).and_then(|(table, rest)| columns_of(table).filter(|_| rest.ends_with("/*")));
        if let Some(columns) = table {
            return Some(std::iter::once("rowid").chain(columns.iter().map(|(name, _)| *name)).map(str::to_owned).collect());
        }
        if at.ends_with("/points/*") {
            return Some(["time", "price"].map(str::to_owned).to_vec());
        }
        if at.ends_with("/cells") {
            return None; // each cell says itself what it holds
        }
        let kinds: BTreeSet<u8> = entries
            .iter()
            .filter_map(|entry| match entry {
                Json::Null => None,
                Json::Bool(_) => Some(0),
                Json::Whole(_) | Json::Huge(_) | Json::Fraction(_) => Some(1),
                Json::Text(_) | Json::HalfLetter(_) => Some(2),
                Json::List(_) => Some(3),
                Json::Object(_) => Some(4),
            })
            .collect();
        let is_unread_row = matches!(entries, [Json::Null, when] if when.number().is_some());
        (kinds.len() > 1 || is_unread_row).then(|| (0..entries.len()).map(|place| place.to_string()).collect())
    }

    pub fn together(all: &mut Places, places: Places) {
        places.into_iter().for_each(|(at, moved)| all.entry(at).or_default().extend(moved));
    }

    /// What is otherwise than in a written list of places, each with its clock and what it is: every place has to be there, and each of the list has to come.
    pub fn unexpected(places: &Places, wanted: &[(&str, Moved, &str)]) -> Vec<String> {
        let named: BTreeMap<&str, Moved> = wanted.iter().map(|(at, moved, _)| (*at, *moved)).collect();
        let twice = (named.len() != wanted.len()).then(|| "a place is in the list twice".to_owned());
        let found = places.iter().filter_map(|(at, moved)| {
            let is_right = named.get(at.as_str()).is_some_and(|wanted| moved.iter().eq([wanted]));
            (!is_right).then(|| format!("{at}: {moved:?}, and the list says {:?}", named.get(at.as_str())))
        });
        let missing = named.iter().filter(|(at, _)| !places.contains_key(**at)).map(|(at, moved)| format!("{at}: does not come, and the list says {moved:?}"));
        twice.into_iter().chain(found).chain(missing).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::played::playing::{Beside, DATABASE};
    use crate::played::{Click, Step};

    fn run(steps: &[(Option<f64>, &str, &str)]) -> Result<Run, String> {
        let step = |(clock, laid, message): &(Option<f64>, &str, &str)| {
            let laid = if laid.is_empty() { Object::new() } else { Object::new().with(DATABASE, Object::new().with("database", Json::parse(laid)?)) };
            Ok(Step { beside: Beside { clock: *clock, laid }, message: Json::parse(message)?, click: Click::default() })
        };
        Ok(Run { name: "a run".to_owned(), apart: Apart::default(), steps: steps.iter().map(step).collect::<Result<_, String>>()? })
    }

    fn message(run: &Run, number: usize) -> String {
        run.steps.get(number).map_or_else(String::new, |step| step.message.written())
    }

    #[test]
    fn a_state_goes_back_to_100_and_the_computer_s_clock_stays() -> Result<(), String> {
        const STATE: &str = r#"{"type": "state", "time": 1798000000.75, "picture_time": 1798000000.5, "new_picture_time": null, "values": {"level": {"value": 1798000000, "read_at": 1798000000.25, "visible": true}}, "scale": 1}"#;
        let found = apart(run(&[(Some(1_798_000_000.0), "", r#"{"type": "hello"}"#), (None, "", STATE)])?)?;
        assert_eq!(found.apart.ahead(), 1_797_999_900);
        assert_eq!(found.steps.first().and_then(|step| step.beside.clock), Some(1_798_000_000.0));
        // The times are 0.25 s apart as before, and a value is no time
        let expected = r#"{"type": "state", "time": 100.75, "picture_time": 100.5, "new_picture_time": null, "values": {"level": {"value": 1798000000, "read_at": 100.25, "visible": true}}, "scale": 1}"#;
        assert_eq!(message(&found, 1), expected);
        Ok(())
    }

    #[test]
    fn a_clock_before_2001_goes_on_by_15_000_days() -> Result<(), String> {
        const STATE: &str = r#"{"type": "state", "time": 1000002.5, "picture_time": 1000002.5, "new_picture_time": 1000002.5, "values": {}}"#;
        // By the clock that is given, or by the time of a state that sets it
        for clock in [1_000_000.0, 1_500_000_000.0] {
            let found = apart(run(&[(Some(clock), "", r#"{"type": "hello"}"#), (None, "", STATE), (Some(clock), "", r#"{"type": "goodbye"}"#)])?)?;
            assert_eq!(found.apart.ahead(), 1_296_000_000 + 999_902);
            assert_eq!(found.steps.iter().map(|step| step.beside.clock).collect::<Vec<_>>(), [Some(clock + 1_296_000_000.0), None, Some(clock + 1_296_000_000.0)]);
            assert!(message(&found, 1).starts_with(r#"{"type": "state", "time": 100.5,"#));
        }
        Ok(())
    }

    #[test]
    fn the_time_and_the_since_of_an_event_go_back_and_since_can_be_the_earliest() -> Result<(), String> {
        const EVENT: &str =
            r#"{"type": "event", "event": {"kind": "whereabouts_changed", "time": 1798000009, "sequence": 1, "data": {"server": "Windia", "channel": 3, "since": 1798000005.5}}}"#;
        let found = apart(run(&[(Some(1_798_000_000.0), "", r#"{"type": "hello"}"#), (Some(1_798_000_009.0), "", EVENT)])?)?;
        let expected = r#"{"type": "event", "event": {"kind": "whereabouts_changed", "time": 104, "sequence": 1, "data": {"server": "Windia", "channel": 3, "since": 100.5}}}"#;
        assert_eq!(message(&found, 1), expected);
        Ok(())
    }

    #[test]
    fn the_dates_of_a_laid_database_go_with_the_computer_s_clock() -> Result<(), String> {
        const LAID: &str = r#"{"schema": ["create table visits (id integer primary key, seller text, started real, seen real)", "create table listings (visit integer, price integer, was real)", "create table checks (visit integer, read real, ended real)", "create table counted (visit integer, opened real)", "create table sales (visit integer, time real)"],
            "rows": {"visits": [[7, 7, "SellerA", 1000.25, 2000]], "listings": [[1, 7, 500, 400.0]], "checks": [[1, 7, 1500.5, null]], "counted": [[1, 7, 900]], "sales": [[1, 7, 1600.0]]}}"#;
        let found = apart(run(&[(Some(5000.0), LAID, r#"{"type": "hello"}"#)])?)?;
        let rows = found.steps.first().and_then(|step| step.beside.laid.get(DATABASE)?.get("database")?.get("rows")).map(Json::written);
        let expected = r#"{"visits": [[7, 7, "SellerA", 1296001000.25, 1296002000]], "listings": [[1, 7, 500, 400.0]], "checks": [[1, 7, 1296001500.5, null]], "counted": [[1, 7, 1296000900]], "sales": [[1, 7, 1296001600.0]]}"#;
        assert_eq!(rows.as_deref(), Some(expected));
        Ok(())
    }

    /// Also where it has no rows yet, and a table too.
    #[test]
    fn a_column_that_is_not_known_is_refused() -> Result<(), String> {
        for (schema, rows, why) in [
            ("create table visits (id integer primary key, left_at real)", r#"{"visits": [[1, 1, 1000.0]]}"#, "left_at of the table visits"),
            ("create table visits (id integer primary key, left_at real)", "{}", "left_at of the table visits"),
            ("create table offers (id integer primary key, seen real)", r#"{"offers": [[1, 1, 1000.0]]}"#, "table offers"),
        ] {
            let laid = format!(r#"{{"schema": ["{schema}"], "rows": {rows}}}"#);
            let found = apart(run(&[(Some(5000.0), &laid, r#"{"type": "hello"}"#)])?);
            assert!(found.as_ref().is_err_and(|found| found.contains(why)), "{schema}: {found:?}");
        }
        Ok(())
    }

    /// A time goes with its clock, a price stays and is none, and a date that stays is noted. What looks like none is not.
    #[test]
    fn each_place_is_noted_with_its_clock_or_as_a_date_that_stays() -> Result<(), String> {
        use comparing::{Moved, Places, Times, unexpected};
        let (mut times, mut places) = (Times::default(), Places::new());
        times.take(Clock::LeafPeek, 1_000_000.0);
        times.take(Clock::Computer, 1_000_500.0);
        let apart = times.apart();
        assert_eq!((apart.back, apart.on), (999_900, 1_296_000_000));
        let text = |own: f64, computer: f64| {
            Json::parse(&format!(r#"{{"own": {own:?}, "seen": [{computer:?}], "price": 500, "stays": 1000200, "said": "at 1000200.5", "two": [null, {computer:?}]}}"#))
        };
        let (one, two) = (text(1_000_001.5, 1_000_400.0)?, text(101.5, 1_297_000_400.0)?);
        assert_eq!(times.otherwise(&one, &two, "a", &mut places), None);
        let wanted = [
            ("a/own", Moved::WithLeafPeek, ""),
            ("a/seen/*", Moved::WithTheComputer, ""),
            ("a/stays", Moved::Stays, ""),
            ("a/said", Moved::Stays, ""),
            ("a/two/1", Moved::WithTheComputer, ""),
        ];
        assert_eq!(unexpected(&places, &wanted), Vec::<String>::new());
        // On the wrong clock, too many, too few, and twice
        assert_eq!(unexpected(&places, &wanted.map(|(at, moved, why)| (at, if at == "a/own" { Moved::WithTheComputer } else { moved }, why))).len(), 1);
        assert_eq!(unexpected(&places, wanted.split_at(1).1).len(), 1);
        assert_eq!(unexpected(&places, &[&wanted[..], &[("a/more", Moved::Stays, "")]].concat()).len(), 1);
        assert_eq!(unexpected(&places, &[&wanted[..], &wanted[..1]].concat()).len(), 1);
        // By anything else than a clock no number moves
        assert!(times.otherwise(&one, &text(102.5, 1_297_000_400.0)?, "a", &mut places).is_some_and(|why| why.contains("a/own")));
        // Where the book leaves a clock as it is, it moves here too
        let mut late = Times::default();
        late.take(Clock::LeafPeek, 100.5);
        late.take(Clock::Computer, 1_798_000_000.0);
        assert_eq!((late.apart().back, late.apart().on), (-1, 1_296_000_000));
        Ok(())
    }

    /// A time in a place that is not known here would stay on the wrong clock, and no one would see it.
    #[test]
    fn a_field_that_is_not_known_is_refused() -> Result<(), String> {
        for message in [
            r#"{"type": "state", "time": 5, "drawn_at": 5}"#,
            r#"{"type": "state", "time": 5, "values": {"level": {"value": 1, "read_at": 5, "visible": true, "first_read": 4}}}"#,
            r#"{"type": "event", "event": {"kind": "stint_started", "time": 5}}"#,
            r#"{"type": "event", "event": {"kind": "whereabouts_changed", "time": 5, "data": {"until": 5}}}"#,
            r#"{"type": "something new"}"#,
        ] {
            assert!(apart(run(&[(Some(1.0), "", message)])?).is_err(), "{message}");
        }
        assert!(apart(run(&[(None, "", r#"{"type": "hello"}"#)])?).is_err(), "no clock");
        Ok(())
    }
}
