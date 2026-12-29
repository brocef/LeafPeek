//! What LeafPeek tells of the messages at a number of looks a second.

use std::sync::Arc;

use engine::inputs::Replay;
use engine::{Engine, Look, Observation, Options, Picture};
use files::Memory;
use picture::LetterSet;
use types::{Data, Event, GainKind};

use super::KINDS;
use super::truth::{Message, What};
use crate::replay_live::game::Film;

/// The first picture is shown so long before, so that LeafPeek knows the character when the game goes on, as it does while somebody plays.
const BEFORE: f64 = 3.0;

/// The pictures that so many looks a second get: at each look the newest one.
pub fn looks(shown: &[(f64, usize)], rate: u32, start: f64) -> Vec<(f64, usize)> {
    let end = shown.last().map_or(0.0, |(time, _)| *time);
    let at = (0..).map(|look| start + f64::from(look) / f64::from(rate)).take_while(|time| *time <= end + 1e-9);
    at.filter_map(|time| shown.get(shown.partition_point(|(shown, _)| *shown <= time + 1e-9).checked_sub(1)?).copied()).collect()
}

/// Reads these pictures with LeafPeek's own engine, and gives the messages that it tells, each with the time of the picture.
pub fn run(film: &Film, pictures: &[(f64, usize)], letters: LetterSet) -> Result<Vec<(f64, What)>, String> {
    let files = Arc::new(Memory::new(|| 0.0));
    let read = files.clone();
    let around = engine::seen::Around { files, read: Arc::new(move |path| files::Files::read(&*read, path)), now: Arc::new(String::new), log: engine::Log::default() };
    let nothing = Replay::new(Box::new(std::iter::empty()), None, None);
    let names: Vec<&str> = helpers::BUILT_IN.iter().map(|helper| helper.name).collect();
    let engine = Engine::new(Arc::new(nothing), Options { helpers: (helpers::BUILT_IN, &names), ..Options::new(around) })?;
    let Some((first, number)) = pictures.first().copied() else { return Ok(Vec::new()) };
    let every = pictures.get(1).map_or(BEFORE, |(next, _)| next - first).max(0.01);
    let before = (1..=(BEFORE / every).ceil() as u32).rev().map(|look| (first - f64::from(look) * every, number));
    let mut told = Vec::new();
    for (time, number) in before.chain(pictures.iter().copied()) {
        let Some(picture) = film.pictures.get(number) else { continue };
        let picture = Picture { window: picture.window.clone(), pixels: picture.pixels.clone(), again: false, parts: None, surface: None };
        told.extend(engine.process(&Observation { time, look: Look::Picture(picture) }, Some(letters)).iter().filter_map(|event| Some((time, said(event)?))));
    }
    Ok(told)
}

fn said(event: &Event) -> Option<What> {
    let whole = |name| if let Some(Data::Whole(number)) = event.get(name) { Some(*number) } else { None };
    let item = || event.get("item").and_then(Data::text).unwrap_or_default().to_owned();
    Some(match event.kind {
        "exp_received" => {
            let party = matches!(event.get("party_bonus"), Some(Data::Truth(true)));
            What { kind: if party { GainKind::PartyExp } else { GainKind::Exp }, amount: whole("amount")?, item: String::new() }
        }
        "mesos_gained" => What { kind: GainKind::Mesos, amount: whole("amount")?, item: String::new() },
        "item_gained" | "item_not_in_table" => What { kind: GainKind::Item, amount: whole("count")?, item: item() },
        _ => return None,
    })
}

/// Of one kind: how many there were, how many of them were told, and how many were told that were none, or not again.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Count {
    pub there: usize,
    pub told: usize,
    pub more: usize,
}

pub type Told = [Count; KINDS.len()];

/// Holds what was told against the truth. A message counts only when it came after the first of these pictures and by the last, since only then LeafPeek could tell
/// it. Each that was told is taken for the oldest equal one that was there by then and is not told yet.
pub fn compared(truth: &[Message], told: &[(f64, What)], pictures: &[(f64, usize)]) -> Told {
    let (first, last) = (pictures.first().map_or(0.0, |(time, _)| *time), pictures.last().map_or(0.0, |(time, _)| *time));
    let there: Vec<&Message> = truth.iter().filter(|message| message.first > first && message.first <= last).collect();
    let mut found = vec![false; there.len()];
    let mut counts = Told::default();
    let place = |kind: GainKind| KINDS.iter().position(|(_, kinds)| kinds.contains(&kind)).unwrap_or(0);
    let mut add = |kind, to: fn(&mut Count) -> &mut usize| {
        if let Some(count) = counts.get_mut(place(kind)) {
            *to(count) += 1;
        }
    };
    for (time, what) in told {
        let one = there.iter().zip(&mut found).find(|(message, found)| !**found && message.what == *what && message.first <= *time);
        if let Some((_, found)) = one {
            *found = true;
            add(what.kind, |count| &mut count.told);
        } else {
            add(what.kind, |count| &mut count.more);
        }
    }
    there.iter().for_each(|message| add(message.what.kind, |count| &mut count.there));
    counts
}

/// A line for each number of looks a second, all its starting points together. 0 stands for every picture.
pub fn table(runs: &[(u32, Told)]) -> String {
    let mut lines = vec!["What LeafPeek tells, all starting points together: missed and told too often, of those that came".to_owned()];
    let mut rates: Vec<u32> = runs.iter().map(|(rate, _)| *rate).collect();
    rates.dedup();
    for rate in rates {
        let own: Vec<&Told> = runs.iter().filter(|(one, _)| *one == rate).map(|(_, told)| told).collect();
        let kinds = KINDS.iter().enumerate().map(|(kind, (name, _))| {
            let sum = |of: fn(&Count) -> usize| own.iter().filter_map(|told| told.get(kind)).map(of).sum::<usize>();
            let (there, told, more) = (sum(|count| count.there), sum(|count| count.told), sum(|count| count.more));
            format!("{name} {} missed, {more} too often, of {there}", there - told)
        });
        let name = if rate == 0 { "every picture".to_owned() } else { format!("{rate:2} looks a second, {} starts", own.len()) };
        lines.push(format!("  {name}: {}", kinds.collect::<Vec<_>>().join("; ")));
    }
    lines.join("\n")
}

#[cfg(test)]
#[allow(clippy::indexing_slicing)]
mod tests {
    use super::*;

    fn exp(amount: i64) -> What {
        What { kind: GainKind::Exp, amount, item: String::new() }
    }

    fn message(first: f64, amount: i64) -> Message {
        Message { what: exp(amount), first, last: first + 1.0, read: 60, not_read: 0, strength: 1.0, cut: false }
    }

    #[test]
    fn each_look_gets_the_newest_picture() {
        let shown: Vec<(f64, usize)> = (0..61).map(|number| (number as f64 / 60.0, number)).collect();
        let numbers = |rate, start| looks(&shown, rate, start).into_iter().map(|(_, number)| number).collect::<Vec<_>>();
        assert_eq!(numbers(5, 0.0), [0, 12, 24, 36, 48, 60]);
        assert_eq!(numbers(5, 0.108), [6, 18, 30, 42, 54]);
        assert_eq!(numbers(2, 0.25), [15, 45]);
    }

    #[test]
    fn a_missed_one_and_one_too_many_are_counted_apart() {
        let truth = [message(0.1, 45), message(1.0, 45), message(2.0, 69), message(3.0, 45), message(9.0, 45)];
        let pictures = [(0.5, 0), (5.0, 1)];
        // The first came before the first look and the last after the last. 45 is told once too often, and of 69 nothing is told
        let told = [(1.1, exp(45)), (1.2, exp(45)), (3.2, exp(45))];
        assert_eq!(compared(&truth, &told, &pictures)[0], Count { there: 3, told: 2, more: 1 });
        let table = table(&[(5, compared(&truth, &told, &pictures)), (5, compared(&truth, &[], &pictures)), (0, Told::default())]);
        assert!(table.contains(" 5 looks a second, 2 starts: EXP 4 missed, 1 too often, of 6; mesos 0 missed"), "{table}");
        assert!(table.contains("every picture: EXP 0 missed, 0 too often, of 0"), "{table}");
    }

    #[test]
    fn what_is_told_before_its_message_came_is_one_too_many() {
        assert_eq!(compared(&[message(2.0, 45)], &[(1.5, exp(45))], &[(0.0, 0), (5.0, 1)])[0], Count { there: 1, told: 0, more: 1 });
    }

    #[test]
    fn a_party_s_bonus_is_exp_of_its_own() {
        let truth = [message(1.0, 45)];
        let bonus = What { kind: GainKind::PartyExp, ..exp(45) };
        assert_eq!(compared(&truth, &[(1.1, bonus)], &[(0.0, 0), (5.0, 1)])[0], Count { there: 1, told: 0, more: 1 });
    }
}
