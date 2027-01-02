use super::clocks::comparing::{Moved, Places, Times, together, unexpected};
use super::*;

mod places;

fn file(of: Of) -> std::path::PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../books").join(of.file())
}

fn text(of: Of) -> Result<String, String> {
    gzip::text(&file(of))
}

/// What the program plays is what the book has, to the letter: so nobody forgot to write it, and it comes out the same on every system. The version stays that of the
/// book, so that a release changes nothing.
#[test]
fn the_books_are_what_would_be_written_now() -> Result<(), String> {
    for of in Of::ALL {
        let recorded = text(of)?;
        let head = Json::parse(recorded.lines().next().unwrap_or_default())?;
        let now = book(of, head.get("leafpeek").and_then(Json::text).unwrap_or_default())?;
        let first = (1..).zip(recorded.lines().zip(now.lines())).find(|(_, (recorded, now))| recorded != now);
        assert!(first.is_none() && recorded == now, "{}: write it anew if it is to answer otherwise. The first line that differs: {first:?}", of.file());
    }
    Ok(())
}

/// The answers, rows and lines of the log of a run, each answer whole.
fn whole_answers(run: &Run) -> Result<Vec<[Json; 3]>, String> {
    let mut answer = Json::Null;
    let lines = played(run)?;
    let one = |line: &str| {
        let line = Json::parse(line)?;
        let part = |name: &str| line.get(name).cloned().unwrap_or_default();
        let now = part("answer");
        if !now.is_null() {
            answer = changed(&answer, &now)?;
        }
        Ok([if now.is_null() { now } else { answer.clone() }, part("database"), part("log")])
    };
    lines.lines().map(one).collect()
}

/// The evenings, each played with one clock, as it was put together, and with two: by its place, which clock each time of an answer and a row goes with, and what looks like a date
/// and stays. Of what was given only the last, under `given/`.
fn places(of: Of) -> Result<Places, String> {
    let compared = side_by_side::answers(&one_clock(of)?, at_once(), |run| {
        let (mut times, mut places, mut given) = (Times::default(), Places::new(), Places::new());
        clocks::each_time(&mut run.clone(), &mut |clock, time| times.take(clock, time))?;
        let two = clocks::put_apart(run.clone(), times.apart())?;
        let wrong = |number: usize, why: String| format!("{}, message {number}: {why}", run.name);
        for (number, (one, two)) in (1..).zip(run.steps.iter().zip(&two.steps)) {
            let all = |step: &Step| Json::from(Object::new().with("laid", step.beside.laid.clone()).with("message", step.message.clone()));
            times.otherwise(&all(one), &all(two), "given", &mut given).map_or(Ok(()), |why| Err(wrong(number, why)))?;
        }
        together(&mut places, given.into_iter().filter(|(_, moved)| moved.contains(&Moved::Stays)).collect());
        let (before, after) = (whole_answers(run)?, whole_answers(&two)?);
        assert_eq!(before.len(), after.len(), "{}", run.name);
        for (number, (one, two)) in (1..).zip(before.iter().zip(&after)) {
            for (name, (one, two)) in ["answer", "database", "log"].into_iter().zip(one.iter().zip(two)) {
                times.otherwise(one, two, name, &mut places).map_or(Ok(()), |why| Err(wrong(number, why)))?;
            }
        }
        Ok::<_, String>(places)
    });
    let (mut all, mut wrong) = (Places::new(), Vec::new());
    for found in compared {
        found.map_or_else(|why| wrong.push(why), |places| together(&mut all, places));
    }
    if wrong.is_empty() { Ok(all) } else { Err(format!("{} evenings:\n{}", wrong.len(), wrong.join("\n"))) }
}

/// Every time in an answer and in a row goes with its own clock, as it is written in `places`, and nothing else changes: a plugin that takes one clock for the other does otherwise here.
#[test]
fn with_two_clocks_nothing_changes_but_the_times() -> Result<(), String> {
    for of in Of::ALL {
        let wanted: Vec<_> = places::PLACES.into_iter().filter(|(at, ..)| of == Of::Market || places::OF_REFUSED.contains(at)).collect();
        assert_eq!(wanted.len(), if of == Of::Market { places::PLACES.len() } else { places::OF_REFUSED.len() });
        assert_eq!(unexpected(&places(of)?, &wanted), Vec::<String>::new(), "{of:?}");
    }
    Ok(())
}

/// In every run the clocks are at least 30 years apart, and LeafPeek's stays below 1 billion. So a plugin that takes one for the other is far off.
#[test]
fn in_every_evening_the_clocks_are_far_apart() -> Result<(), String> {
    for of in Of::ALL {
        for run in runs(of)? {
            assert!(run.apart.ahead() as f64 > 30.0 * 365.25 * 86_400.0, "{}", run.name);
            let times: Vec<f64> = run.steps.iter().filter(|step| is_state(&step.message)).filter_map(|step| step.message.get("time")?.number()).collect();
            assert!(!times.is_empty() && times.iter().all(|time| *time < 1e9 && time + run.apart.ahead() as f64 > clocks::YEAR_2001), "{}", run.name);
        }
    }
    Ok(())
}

/// The kit's player means the same by a book (`web/plugin-kit/src/book.ts`): a plugin may look at the clock while it starts, before any state.
#[test]
fn the_computer_s_clock_is_ahead_from_the_start() -> Result<(), String> {
    let runs = runs(Of::Market)?;
    let state = runs.iter().flat_map(|run| &run.steps).map(|step| &step.message).find(|message| is_state(message)).ok_or("no state")?;
    let time = state.get("time").and_then(Json::number).ok_or("no time")?;
    let (mut playing, hello) = (Playing::new(1_296_000_000)?, messages::hello(Of::Market, Object::default()));
    let beside = |clock| Beside { clock, ..Beside::default() };
    assert_eq!(playing.clock.get(), 1_296_000_000.0);
    playing.tell(&beside(None), &hello)?;
    assert_eq!(playing.clock.get(), 1_296_000_000.0);
    playing.tell(&beside(None), state)?;
    assert_eq!(playing.clock.get(), 1_296_000_000.0 + time);
    playing.tell(&beside(Some(7.0)), &hello)?;
    assert_eq!(playing.clock.get(), 7.0);
    Ok(())
}

/// With the computer's clock ahead a visit is dated by it, whatever LeafPeek's says.
#[test]
fn a_visit_is_dated_by_the_computer_s_clock() -> Result<(), String> {
    let first = runs(Of::Market)?.into_iter().find(|run| run.name == "to sell: a thing").ok_or("no such evening")?;
    let (mut dated, mut last) = (0, 0.0);
    for line in played(&first)?.lines() {
        let line = Json::parse(line)?;
        last = line.get("given").and_then(|given| given.get("~").unwrap_or(given).get("time")?.number()).unwrap_or(last);
        let rows = line.get("database").and_then(|tables| tables.get("visits")?.get("new")?.list()).unwrap_or_default();
        for seen in rows.iter().filter_map(|row| row.list()?.get(8)?.number()) {
            let now = last + first.apart.ahead() as f64;
            assert!((now - 10.0..=now).contains(&seen), "seen {seen}, and the clock says {now}");
            dated += 1;
        }
    }
    assert!(dated > 3, "{dated}");
    Ok(())
}

/// What LeafPeek did not see sell is no sale, and a sale that it wrote down before a new start is not written once more.
#[test]
fn after_a_new_start_each_sale_counts_once() -> Result<(), String> {
    let (_, lines) = opened(&text(Of::Market)?)?;
    let sold = |run: &[Line]| {
        let tables = run.iter().filter_map(|(_, line)| line.get("database")?.get("sales"));
        let items = |part: &str| tables.clone().filter_map(|sales| sales.get(part)?.list()).flatten().filter_map(|row| row.list()?.get(6)?.whole()).sum::<i64>();
        items("new") - items("gone")
    };
    let found: Vec<(&str, i64)> = by_run(&lines)?.into_iter().filter_map(|(name, run)| Some((name.strip_prefix("started again: ")?, sold(run)))).collect();
    let expected = [
        ("the own shop was being stocked before, and then is seen open", 1),
        ("the own shop was being stocked before, and then its button is covered", 0),
        ("the own shop was being stocked before, and then is seen open after the program had gone", 1),
        ("the own shop had sold something, and is still open", 3),
        ("the own shop had sold something, and is still open after the program had gone", 3),
        ("the own shop had sold something, and is looked at again after 2 hours", 3),
        ("the own shop is stocked and opened once more", 3),
        ("the own shop had just opened, and no row was read yet", 1),
        ("a stack of the second page had sold before a late look at it", 4),
        ("a set of throwing stars of the second page had sold before a late look at it", 1),
        ("on the records of the first LeafPeek", 5),
    ];
    assert_eq!(found, expected);
    Ok(())
}

/// Each of these evenings says in its log that the shop was refused, and goes on to write the others.
#[test]
fn every_refused_evening_logs_it_and_writes_the_others() -> Result<(), String> {
    let (_, lines) = opened(&text(Of::Refused)?)?;
    let runs = by_run(&lines)?;
    assert_eq!(runs.len(), 36);
    for (name, run) in runs {
        let laid = run.first().and_then(|(_, line)| line.get("laid")).map(Json::written).unwrap_or_default();
        let refused = laid.split_once("new.seller = '").and_then(|(_, rest)| rest.split_once('\'')).map(|(seller, _)| seller).ok_or(format!("{name}: nobody is refused"))?;
        let logs = |line: &Json| line.get("log").is_some_and(|log| log.written().contains("no visits of this seller"));
        let at = run.iter().position(|(_, line)| logs(line)).ok_or(format!("{name}: no word of it in the log"))?;
        let sellers: Vec<&str> =
            run.iter().filter_map(|(_, line)| line.get("database")?.get("visits")?.get("new")?.list()).flatten().filter_map(|row| row.list()?.get(2)?.text()).collect();
        assert!(!sellers.is_empty() && !sellers.contains(&refused), "{name}: {refused} is refused, and written are {sellers:?}");
        let after = run.iter().skip(at + 1).any(|(_, line)| line.get("database").and_then(|tables| tables.get("visits")?.get("new")).is_some());
        assert!(after || name.starts_with("before: "), "{name}: nothing is written after the refusal");
    }
    Ok(())
}

/// Each version of a book stays in the repository's history for good.
#[test]
fn the_books_are_no_larger_than_was_reckoned_with() -> Result<(), String> {
    for (book, most) in [("market-visits-now", 2_200_000), ("market-store-now", 200_000), ("market-played", 3_400_000), ("market-refused", 500_000)] {
        let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books").join(format!("{book}.jsonl.gz"));
        let size = std::fs::metadata(&file).map_err(|error| files::said(&error, &file))?.len();
        assert!(size <= most, "{book}: {size} bytes");
    }
    Ok(())
}

#[test]
fn the_evenings_have_what_the_book_is_for() -> Result<(), String> {
    let market: Vec<Json> = runs(Of::Market)?.into_iter().flat_map(|run| run.steps).map(|step| step.message).collect();
    let values: Vec<&Object> = market.iter().filter_map(|message| message.get("values")?.object()).collect();
    for value in ["to_sell", "dragged_item", "character_info"] {
        assert!(values.iter().any(|values| values.has(value)), "no {value}");
    }
    let no_name = |values: &&Object| values.get("player_shop").and_then(|shop| shop.get("value")?.get("seller")).is_some_and(Json::is_null);
    assert!(values.iter().any(no_name));
    let book = text(Of::Market)?;
    // Labels beside a row, and a verdict beside a description
    for part in ["\"panel\": \"player_shop\"", "\"panel\": \"descriptions\"", "\"unnamed_rows\"", "\"unnamed\""] {
        assert!(book.contains(part), "no {part}");
    }
    Ok(())
}

/// The first run of a book, with its first line that has this field changed by `change`.
fn with_a_change(of: Of, field: &str, change: impl Fn(&mut Object)) -> Result<Option<String>, String> {
    let (_, lines) = opened(&text(of)?)?;
    for (_, run) in by_run(&lines)? {
        let mut run = run.to_vec();
        let wanted = run.iter_mut().map(|(_, line)| line).find(|line| line.get(field).is_some_and(|value| !value.is_null()));
        if let Some(Json::Object(line)) = wanted {
            change(line);
            return differs(&run);
        }
    }
    Err(format!("no line with {field}"))
}

#[test]
fn a_book_with_another_answer_row_or_line_of_the_log_is_told_of() -> Result<(), String> {
    let gone = |field: &'static str| move |line: &mut Object| _ = line.remove(field);
    for field in ["log", "database"] {
        let why = with_a_change(Of::Market, field, gone(field))?;
        assert!(why.as_ref().is_some_and(|why| why.contains(field)), "{field}: {why:?}");
    }
    for of in Of::ALL {
        let why = with_a_change(of, "answer", |line| line.set("answer", Json::Null))?;
        assert!(why.is_some_and(|why| why.contains("answer")));
        assert_eq!(with_a_change(of, "answer", |_| ())?, None);
    }
    Ok(())
}

#[test]
fn a_book_that_was_cut_off_is_no_book() -> Result<(), String> {
    for of in Of::ALL {
        let whole = text(of)?;
        let (all_but_one, _) = whole.trim_end().rsplit_once('\n').ok_or("one line")?;
        assert!(opened(&whole).is_ok());
        assert!(opened(all_but_one).is_err_and(|why| why.contains("messages")));
    }
    Ok(())
}

/// The value as the core has it, if the host sends one of this name in just this form.
fn read_back(name: &str, given: &Json) -> Option<types::Value> {
    use types::ToJson;
    messages::value(name, given).filter(|value| plain(&value.to_json(), true).written() == plain(given, true).written())
}

/// What the core believes only with a second picture where it changes oddly, such as a level. No state tells of the first one, so the core of the test cannot
/// follow. `Writing` has no way to put any value into a state but through the core.
const HELD_BACK: [&str; 7] = ["level", "exp", "exp_percent", "exp_format", "character_name", "character_name_folded", "job"];

/// Every state of every run is one that a host sends: the values of a picture are given to a core that knows nothing else, and it has to say of each value
/// what the state says of it, when it was read and whether it is visible. So nothing of a state is made up by hand and wrong.
#[test]
fn every_state_is_one_that_the_core_makes() -> Result<(), String> {
    use seen::{Core, Looked, Whereabouts};
    let (mut compared, mut in_window) = (0, 0);
    for run in runs(Of::Market)? {
        let (mut core, mut last_picture, mut since) = (Core::new()?, None, None);
        for (number, message) in run.steps.iter().map(|step| &step.message).enumerate() {
            let wrong = |what: &str| format!("{}, message {}: {what}", run.name, number + 1);
            match message.get("type").and_then(Json::text).unwrap_or_default() {
                "hello" => (core, last_picture, since) = (Core::new()?, None, None),
                "event" => {
                    let event = message.get("event").ok_or("no event")?;
                    let kind = event.get("kind").and_then(Json::text).unwrap_or_default();
                    assert!(web::plugins::hears(Of::Market.plugin(), kind), "{}", wrong(kind));
                    if kind == "stint_started" {
                        core = Core::new()?; // another character, of whom the core knows nothing yet
                    }
                    if kind == "whereabouts_changed" {
                        since = event.get("data").and_then(|data| data.get("since")?.number());
                    }
                }
                "state" => {
                    let number_of = |name: &str| message.get(name).and_then(Json::number);
                    let values = message.get("values").and_then(Json::object).ok_or("no values")?;
                    let visible = |name: &str| values.get(name).and_then(|value| value.get("visible")).and_then(Json::truth) == Some(true);
                    assert!(!visible("server"), "{}", wrong("the world counts as visible"));
                    let kept = |name: &str| values.get(name).and_then(|value| value.get("value"));
                    match number_of("picture_time") {
                        Some(taken) if last_picture != Some(taken) => {
                            let mut looked = Looked { again: number_of("new_picture_time") != Some(taken), ..Looked::default() };
                            for name in values.names().filter(|name| visible(name) && !["server", "channel"].contains(name)) {
                                let its = messages::known(name).ok_or_else(|| wrong(name))?;
                                if values.get(name).and_then(|value| value.get("read_at")?.number()) == Some(taken) {
                                    let value = kept(name).and_then(|value| read_back(name, value)).ok_or_else(|| wrong(&format!("no host sends such a {name}")))?;
                                    looked.readings.insert(its, value);
                                } else {
                                    looked.unseen.insert(its);
                                }
                            }
                            let (server, channel) = (kept("server").and_then(Json::text).map(str::to_owned), kept("channel").and_then(Json::whole));
                            in_window += usize::from(visible("channel"));
                            core.picture(taken, &looked, &Whereabouts { server, channel, in_window: visible("channel"), since });
                            last_picture = Some(taken);
                        }
                        Some(_) => {} // the same picture once more
                        None => _ = core.nothing(number_of("time").ok_or("no time")?, engine::CaptureReason::Minimized),
                    }
                    let now = types::ToJson::to_json(&core.values());
                    for (name, told) in values.iter().filter(|(name, _)| !HELD_BACK.contains(name)) {
                        let made = now.get(name).cloned().unwrap_or_default();
                        assert_eq!(difference(("told", "the core"), &plain(told, false), &plain(&made, false), name), None, "{}", wrong(name));
                    }
                    for name in message.get("areas").and_then(Json::object).into_iter().flat_map(Object::names) {
                        assert!(messages::known(name).is_some(), "{}", wrong(&format!("no reader is called {name}")));
                    }
                    compared += 1;
                }
                _ => {}
            }
        }
    }
    assert!(compared > 15_000 && in_window > 0, "{compared} states, {in_window} with the window");
    Ok(())
}
