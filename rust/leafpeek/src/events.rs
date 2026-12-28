//! `leafpeek events`: what changes in the game, from a recording or from the running game. Follows `leafpeek/tools/events.py`.

use std::sync::Arc;

use engine::inputs::Replay;
use engine::{Engine, Observation, Options};
use helpers::whereabouts;
use picture::LetterSet;
use types::{Data, Event, Json, ToJson};

use crate::arguments::Given;
use crate::around::{Around, Done, Ended, Print};
use crate::following::{self, Show};

pub fn run(given: &Given, around: &Around) -> Done {
    let now = around.now.clone();
    let files = around.shelf.files.clone();
    let read = files.clone();
    let with = engine::seen::Around { files, read: Arc::new(move |path| read.read(path)), now: Arc::new(move || now().iso()), log: engine::Log::default() };
    // Its pictures are handed over one by one, so its own input has none
    let nothing = Replay::new(Box::new(std::iter::empty()), None, None);
    let engine = Engine::new(Arc::new(nothing), Options::new(with)).map_err(Ended)?;
    following::run(given, around, &mut Told { engine, out: around.out.clone(), world: None })
}

struct Told {
    engine: Engine,
    out: Print,
    /// The world that was last known.
    world: Option<String>,
}

impl Show for Told {
    fn show(&mut self, seen: &Observation, start: f64, letters: LetterSet) {
        for event in self.engine.process(seen, Some(letters)) {
            self.out.line(format!("{:7.1} s  {}", event.time - start, describe(&event, self.world.as_deref())));
            if event.kind == "whereabouts_changed" {
                self.world = event.get("server").and_then(Data::text).map(str::to_owned);
            }
        }
    }
}

/// A value as Python prints it: a text as it is, and anything else as Python would write it.
pub fn said(value: &Json) -> String {
    value.text().map_or_else(|| value.repr(), str::to_owned)
}

/// A number as Python's `%g` writes it: six digits, without zeros at the end.
pub fn general(number: f64) -> String {
    let written = format!("{number:.5e}");
    let Some((digits, power)) = written.split_once('e').and_then(|(digits, power)| Some((digits, power.parse::<i32>().ok()?))) else { return written };
    let bare = |text: &str| if text.contains('.') { text.trim_end_matches('0').trim_end_matches('.').to_owned() } else { text.to_owned() };
    match usize::try_from(5 - power) {
        Ok(places) if power >= -4 => bare(&format!("{number:.places$}")),
        _ => format!("{}e{}{:02}", bare(digits), if power < 0 { '-' } else { '+' }, power.abs()),
    }
}

/// The event in words. `world`: the one known before an event `whereabouts_changed`.
fn describe(event: &Event, world: Option<&str>) -> String {
    let get = |name: &str| event.get(name).map_or(Json::Null, ToJson::to_json);
    let word = |name: &str| said(&get(name));
    match event.kind {
        "value_changed" => {
            let (old, first) = (get("old"), get("first").truth() == Some(true));
            let change = |(name, new): (&str, &Json)| {
                let before = old.get(name).cloned().unwrap_or(Json::Null);
                if first {
                    return Some(format!("{name} {}", said(new)));
                }
                (before != *new).then(|| format!("{name} {} → {}", said(&before), said(new)))
            };
            let new = get("new");
            let changed: Vec<String> = new.object().map(|new| new.iter().filter_map(change).collect()).unwrap_or_default();
            changed.join(", ") + if get("across_gap").truth() == Some(true) { " (after a gap)" } else { "" }
        }
        "stint_started" => format!("stint {} started", event.stint),
        "stint_ended" => format!("stint {} ended: {}", event.stint, word("reason")),
        "game_window_found" => match event.get("size") {
            Some(Data::Numbers(size)) => format!("game window found, {}", size.iter().map(ToString::to_string).collect::<Vec<_>>().join(" × ")),
            _ => "game window found".to_owned(),
        },
        "game_window_lost" => "game window lost".to_owned(),
        "capture_paused" => format!("pictures stopped: {}", word("reason")),
        "capture_resumed" => format!("pictures are back after {:.1} s", get("length").number().unwrap_or_default()),
        "identity_check_started" => "checking whether this is still the same character".to_owned(),
        "identity_check_ended" => format!("check finished: {}", word("outcome").replace('_', " ")),
        "whereabouts_changed" => whereabouts::said(event.get("server").and_then(Data::text), event.get("channel").and_then(Data::whole), world),
        "problem" => format!("problem: {}", word("text")),
        "problem_ended" => format!("no longer: {}", word("text")),
        other => other.to_owned(), // Python knows no other either; it would end here
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_number_is_written_as_short_as_python_does() {
        let cases = [(100.0, "100"), (1366.0, "1366"), (0.5, "0.5"), (-12.25, "-12.25"), (0.0, "0"), (1234.5678, "1234.57"), (1.0 / 3.0, "0.333333"), (0.0001, "0.0001")];
        let powers = [(0.00001234, "1.234e-05"), (1e6, "1e+06"), (999_999.6, "1e+06"), (99_999.96, "100000"), (-1.5e120, "-1.5e+120")];
        for (number, written) in cases.into_iter().chain(powers) {
            assert_eq!(general(number), written);
        }
    }
}
