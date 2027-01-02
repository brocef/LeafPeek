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
    times(&mut run, &mut |clock, time| time.number().into_iter().for_each(|time| earliest.take(clock, time))).map_err(|why| wrong(why, &run))?;
    // A state without a `clock` beside it sets the computer's clock to its own time
    let of_states = run.steps.iter().filter(|step| step.beside.clock.is_none() && super::is_state(&step.message));
    of_states.filter_map(|step| step.message.get("time")?.number()).for_each(|time| earliest.take(Clock::Computer, time));
    let apart = earliest.apart();
    times(&mut run, &mut |clock, time| apart.moves(clock, time)).map_err(|why| wrong(why, &run))?;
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

/// The columns of the Market Analyzer's tables that hold a date.
const DATES: [&str; 6] = ["started", "seen", "time", "read", "ended", "opened"];

fn of_database(database: &mut Json, each: Each) -> Result<(), String> {
    let columns = market::proof::evening::columns(database)?;
    let Json::Object(database) = database else { return Ok(()) };
    let Some(Json::Object(tables)) = database.get_mut("rows") else { return Ok(()) };
    fields(tables, |table, rows| {
        let columns = columns.get(table).ok_or_else(|| format!("rows of a table {table} that the schema does not make"))?;
        let Json::List(rows) = rows else { return Err(format!("the rows of {table} are no list")) };
        for row in rows {
            let Json::List(row) = row else { return Err(format!("a row of {table} is no list")) };
            if row.len() != columns.len() + 1 {
                return Err(format!("a row of {table} has {} values, and the table {} columns", row.len(), columns.len()));
            }
            // The row's number stands first
            row.iter_mut().skip(1).zip(columns).filter(|(_, column)| DATES.contains(&column.as_str())).for_each(|(value, _)| each(Clock::Computer, value));
        }
        Ok(())
    })
}

/// Compares what was answered with one clock and with two.
#[cfg(test)]
pub mod comparing {
    use std::collections::{BTreeMap, BTreeSet};

    use types::Json;

    use super::Apart;

    /// Whose clock a number of an answer is on, by how it differs between an evening with one clock and the same with two.
    #[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
    pub enum Moved {
        Not,
        WithLeafPeek,
        WithTheComputer,
    }

    /// By the place of a number, without the numbers of rows and entries: how it moved.
    pub type Places = BTreeMap<String, BTreeSet<Moved>>;

    /// What is otherwise with two clocks, beside that each time went with its own.
    pub fn otherwise(one: &Json, two: &Json, apart: Apart, at: &str, places: &mut Places) -> Option<String> {
        let names = |name: &str| if name.parse::<u64>().is_ok() { format!("{at}/*") } else { format!("{at}/{name}") };
        match (one, two) {
            (Json::Object(one), Json::Object(two)) if one.len() == two.len() => {
                one.iter().find_map(|(name, one)| two.get(name).map_or(Some(format!("{at}: no {name}")), |two| otherwise(one, two, apart, &names(name), places)))
            }
            // A row of the database by its columns
            (Json::List(one), Json::List(two)) if one.len() == two.len() => {
                let is_row = at.starts_with("database/") && at.ends_with("/*");
                let at = |place: usize| if is_row { format!("{at}/{}", "column ".to_owned() + &place.to_string()) } else { format!("{at}/*") };
                one.iter().zip(two).enumerate().find_map(|(place, (one, two))| otherwise(one, two, apart, &at(place), places))
            }
            _ => {
                let by = one.number().zip(two.number()).map(|(one, two)| two - one);
                let is = |wanted: i64| by.is_some_and(|by| wanted != 0 && (by - wanted as f64).abs() < 0.00001);
                let moved = match by {
                    _ if one == two || by == Some(0.0) => Moved::Not,
                    _ if is(-apart.back) => Moved::WithLeafPeek,
                    _ if is(apart.on) => Moved::WithTheComputer,
                    _ => return Some(format!("{at}: {} with one clock, {} with two", one.written(), two.written())),
                };
                places.entry(at.to_owned()).or_default().insert(moved);
                None
            }
        }
    }

    /// Puts the places of a run to those of the runs before. `is_later`: the computer's clock was moved. Where it was not, its times cannot be told from other numbers.
    pub fn together(all: &mut Places, places: Places, is_later: bool) {
        for (at, moved) in places {
            all.entry(at).or_default().extend(moved.into_iter().filter(|moved| is_later || *moved != Moved::Not));
        }
    }

    /// The places whose numbers go now with one clock and now with the other: there is a mix-up behind each.
    pub fn mixed(all: &Places) -> Vec<&str> {
        all.iter().filter(|(_, moved)| moved.contains(&Moved::WithLeafPeek) && moved.contains(&Moved::WithTheComputer)).map(|(at, _)| at.as_str()).collect()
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
