use std::collections::BTreeSet;

use super::*;
use crate::otherwise::Otherwise;
use crate::played::clocks::YEAR_2001;
use crate::played::clocks::comparing::{Moved, Places, mixed, otherwise, together};

fn lines_of(text: &str) -> Vec<String> {
    text.lines().skip(1).map(str::to_owned).collect()
}

/// What a line answers, with the fields of every visit as they are after it.
#[derive(Default)]
struct Following {
    visits: BTreeMap<String, Object>,
}

impl Following {
    fn step(&mut self, line: &Json) -> Json {
        if line.get("run").is_some() {
            self.visits.clear();
        }
        let Some(then) = line.get("then").and_then(Json::object) else { return line.get("answer").cloned().unwrap_or_default() };
        for (visit, changed) in then.get("visits").and_then(Json::object).into_iter().flat_map(Object::iter) {
            self.visits.entry(visit.to_owned()).or_default().update(changed.object().cloned().unwrap_or_default());
        }
        let mut whole = then.clone();
        whole.set("visits", self.visits.iter().map(|(visit, fields)| (visit.clone(), Json::from(fields.clone()))).collect::<Object>());
        whole.into()
    }
}

/// The writer is right where nothing is moved: its book has the answers of the closed one, but for those that are others on purpose.
#[test]
fn without_a_shift_the_answers_are_those_of_the_closed_book() -> Result<(), String> {
    let (now, ..) = visits_now("", false)?;
    let (closed_lines, lines) = (book::lines(&closed("market-visits.jsonl.gz"), "market-visits")?, lines_of(&now));
    assert_eq!(closed_lines.len(), lines.len());
    let (mut before, mut after, mut on_purpose) = (Following::default(), Following::default(), Otherwise::of("market-visits")?);
    for (number, (closed, now)) in (2..).zip(closed_lines.iter().zip(&lines)) {
        let (closed, now) = (Json::parse(closed)?, Json::parse(now)?);
        // A step without an answer sets something: what it set comes in the closed book with the next answer, or not at all
        let sets = closed.get("then").is_none() && closed.get("do").is_some();
        assert_eq!(closed.get("then").is_none(), now.get("then").is_none(), "line {number}");
        if sets {
            continue;
        }
        let mut found = Vec::new();
        visits::differences(&before.step(&closed), &after.step(&now), if closed.get("answer").is_some() { "answer" } else { "then" }, &mut found);
        on_purpose.taken_out(number, &mut found);
        assert!(found.is_empty(), "line {number}: {found:?}");
    }
    on_purpose.told()
}

/// Who plays the book as the closed one is played finds today's answers in it, with nothing that is otherwise.
#[test]
fn the_book_can_be_played_as_the_closed_one() -> Result<(), String> {
    let (now, ..) = visits_now("", true)?;
    assert!(visits::compared(&lines_of(&now), Otherwise::of("a book of today")?, true, false)?);
    Ok(())
}

/// The same with one clock and with two: every time went with its own, and nothing else changed.
#[test]
fn with_two_clocks_nothing_changes_but_the_times() -> Result<(), String> {
    let ((one, ..), (two, _, aparts)) = (visits_now("", false)?, visits_now("", true)?);
    let (one, two) = (lines_of(&one), lines_of(&two));
    assert_eq!(one.len(), two.len());
    let (mut all, mut wrong, mut asked) = (Places::new(), Vec::new(), aparts.into_iter());
    let (mut of, mut apart) = (String::new(), Apart::default());
    for (number, (one, two)) in (2..).zip(one.iter().zip(&two)) {
        let (one, two) = (Json::parse(one)?, Json::parse(two)?);
        let function = one.get("function").and_then(Json::text);
        if let Some(its) = one.get("of").and_then(Json::text).or(function) {
            (of, apart) = (its.to_owned(), asked.next().ok_or("more runs than were written")?);
        }
        let mut places = Places::new();
        for part in ["then", "answer"] {
            let (one, two) = (one.get(part).cloned().unwrap_or_default(), two.get(part).cloned().unwrap_or_default());
            wrong.extend(otherwise(&one, &two, apart, &format!("{of}/{part}"), &mut places).map(|why| format!("line {number}: {why}")));
        }
        together(&mut all, places, apart.on != 0);
    }
    assert!(wrong.is_empty(), "{} lines:\n{}", wrong.len(), wrong.iter().take(20).map(String::as_str).collect::<Vec<_>>().join("\n"));
    all.iter().filter(|(_, moved)| moved.iter().any(|one| *one != Moved::Not)).for_each(|(at, moved)| println!("{at}: {moved:?}"));
    assert_eq!(mixed(&all), Vec::<&str>::new());
    Ok(())
}

/// So nobody takes a clock out of the list without a word, and every kind of time is there to be moved.
#[test]
fn each_kind_of_time_is_moved_so_often() -> Result<(), String> {
    let mut all = asked(&book::lines(&closed("market-visits.jsonl.gz"), "market-visits")?)?;
    let mut counted = Counted::default();
    for one in &mut all {
        let apart = one.earliest(&mut counted)?.apart();
        one.lines.iter_mut().try_for_each(|line| times_of(line, &mut |_, clock, time| apart.moves(clock, time)))?;
        // At least 30 years apart where there are both, and LeafPeek's below 1 billion
        let after = one.earliest(&mut Counted::default())?;
        assert!(after.leafpeek.is_none_or(|time| (100.0..101.0).contains(&time)), "{after:?}");
        assert!(after.computer.is_none_or(|time| time > YEAR_2001), "{after:?}");
        if after.leafpeek.is_some() && after.computer.is_some() {
            one.lines.iter_mut().try_for_each(|line| times_of(line, &mut |_, clock, time| assert!(clock == Clock::Computer || time.number().is_none_or(|time| time < 1e9))))?;
        }
    }
    let runs =
        [("checks", [0, 70, 0, 0]), ("function", [0, 365, 0, 1167]), ("hovers", [0, 0, 154, 0]), ("listed", [0, 0, 0, 32]), ("under", [16, 0, 93, 1]), ("visits", [254, 44, 0, 0])];
    assert_eq!(counted.runs, runs.into_iter().map(|(of, many)| (of.to_owned(), many)).collect());
    let times = [
        ("add, check", 370),
        ("changed, now", 2),
        ("changed, then", 2),
        ("dates, now", 154),
        ("dates, visits", 1398),
        ("earlier, earlier", 567),
        ("follow under, now", 662),
        ("follow, now", 13_532),
        ("group_of, check", 11),
        ("look over, now", 2261),
        ("look, now", 6994),
        ("miss, now", 876),
        ("origins, earlier", 43),
        ("origins, now", 7),
        ("pause, now", 26),
        ("place, since", 9),
        ("see under, now", 670),
        ("see, now", 7936),
        ("see, picture", 6883),
        ("set, seen", 2),
        ("set, started", 3),
        ("speaks against, check", 30),
        ("still, now", 9),
        ("still, picture", 9),
        ("taken_over, earlier", 790),
        ("taken_over, now", 2),
        ("taken_over, own", 2),
        ("told, now", 252),
        ("told_late, now", 9),
    ];
    assert_eq!(counted.times, times.into_iter().map(|(at, many)| (at.to_owned(), many)).collect());
    Ok(())
}

#[test]
fn what_is_not_known_here_is_refused() -> Result<(), String> {
    for (line, why) in [
        (r#"{"do": "see", "now": 5, "seen_at": 5}"#, "seen_at"),
        (r#"{"do": "looks around"}"#, "looks around"),
        (r#"{"function": "a new one", "arguments": {}}"#, "a new one"),
        (r#"{"function": "news", "arguments": {"top": null, "now": [], "at": 5}}"#, "at"),
        (r#"{"do": "set", "visit": 0, "shut": 5}"#, "shut"),
        (r#"{"do": "add", "visit": 0, "check": [1, 2, 3]}"#, "14 entries"),
        (r#"{"do": "follow", "visit": 0, "now": "five"}"#, "no number"),
    ] {
        let found = times_of(&mut Json::parse(line)?, &mut |_, _, _| ());
        assert!(found.as_ref().is_err_and(|found| found.contains(why)), "{line}: {found:?}");
    }
    Ok(())
}

/// Each of its lines names one of the closed book, and only once.
#[test]
fn the_store_s_book_names_lines_of_the_closed_one() -> Result<(), String> {
    let text = store_now("")?;
    let many = book::lines(&closed("market-store.jsonl.gz"), "market-store")?.len();
    let numbers = lines_of(&text).iter().map(|line| Json::parse(line).map(|line| line.get("line").and_then(Json::whole))).collect::<Result<Vec<_>, _>>()?;
    let all: BTreeSet<i64> = numbers.iter().copied().flatten().collect();
    assert_eq!((all.len(), text.lines().next().map(Json::parse).transpose()?.and_then(|head| head.get("lines")?.whole())), (numbers.len(), Some(numbers.len() as i64)));
    assert!(all.len() > 400 && all.iter().all(|number| (2..=many as i64 + 1).contains(number)));
    Ok(())
}
