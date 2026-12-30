use super::*;

/// A drawing with each part, and each value of the data, under a key of its own, as `rust/books/tracker.jsonl` has them.
fn flat(drawing: &Json) -> Object {
    let mut found = Object::new();
    for place in ["panel", "overview"] {
        for (i, part) in drawing.get(place).and_then(Json::list).unwrap_or_default().iter().enumerate() {
            found.set(format!("{place} {i}"), part.clone());
        }
    }
    for (name, value) in drawing.get("data").and_then(Json::object).into_iter().flat_map(Object::iter) {
        found.set(format!("data {name}"), value.clone());
    }
    found
}

/// The 91 runs of the older book: the messages as the host sends them bring the drawings, files and log that the short ones brought.
#[test]
fn the_earlier_runs_are_answered_as_in_their_own_book() -> Result<(), String> {
    let (cases, runs) = (tracker::earlier::cases()?, tracker::earlier::runs()?);
    assert_eq!((cases.len(), runs.len()), (91, 91));
    let mut compared = 0;
    for ((name, arguments, answers), run) in cases.iter().zip(&runs) {
        let mut playing = Playing::new(Of::Tracker, run.web)?;
        let (mut expected, mut now, mut files, mut messages) = (Object::new(), Object::new(), Object::new(), run.steps.iter());
        let steps = arguments.get("steps").and_then(Json::list).unwrap_or_default();
        for (step, answer) in steps.iter().zip(answers.list().unwrap_or_default()) {
            for (key, value) in answer.object().into_iter().flat_map(Object::iter) {
                if value.is_null() { _ = expected.remove(key) } else { expected.set(key, value.clone()) }
            }
            let kind = step.list().and_then(|step| step.first()?.text()).unwrap_or_default();
            if ["date", "file", "folder"].contains(&kind) {
                continue; // told with the next message
            }
            let step = messages.next().ok_or("fewer messages than steps")?;
            for (key, what) in step.beside.laid.iter() {
                files.set(key, what.clone());
            }
            let became = playing.tell(&step.beside, &step.message)?;
            if kind == "hello" {
                now = Object::new();
            } else if !became.answer.is_null() {
                now = flat(&became.answer);
            }
            files.update(became.files);
            let mut all = now.clone();
            for (key, what) in files.iter().filter(|(_, what)| !what.is_null()) {
                all.set(format!("file {key}"), if what.get("folder").is_some() { Json::Whole(0) } else { what.clone() });
            }
            if !became.log.is_empty() {
                all.set("log", became.log.join("\n") + "\n");
            }
            let why = difference(("book", "now"), &Json::from(expected.clone()), &Json::from(all), "");
            assert_eq!(why, None, "{name}");
            expected.remove("log");
            compared += 1;
        }
    }
    assert!(compared > 2000, "{compared}");
    Ok(())
}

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

#[test]
fn the_evenings_have_what_the_books_are_for() -> Result<(), String> {
    // As the plugin itself asks for them
    let mut kinds = ["stint_started", "exp_progress", "exp_received", "item_not_in_table", "died", "death_updated", "mesos_gained", "item_gained"].to_vec();
    kinds.extend(["capture_paused", "capture_resumed", "game_window_lost", "game_window_found"]);
    let messages = |of: Of| -> Result<Vec<Json>, String> { Ok(runs(of)?.into_iter().flat_map(|run| run.steps).map(|step| step.message).collect()) };
    let tracker = messages(Of::Tracker)?;
    let told: Vec<&str> = tracker.iter().filter_map(|message| message.get("event")?.get("kind")?.text()).collect();
    for kind in kinds {
        assert!(told.contains(&kind), "no {kind}");
    }
    let market = messages(Of::Market)?;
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
            return differs(of, &run);
        }
    }
    Err(format!("no line with {field}"))
}

#[test]
fn a_book_with_another_answer_file_row_or_line_of_the_log_is_told_of() -> Result<(), String> {
    let gone = |field: &'static str| move |line: &mut Object| _ = line.remove(field);
    for (of, field) in [(Of::Tracker, "files"), (Of::Tracker, "log"), (Of::Market, "database")] {
        let why = with_a_change(of, field, gone(field))?;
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

#[test]
fn the_values_of_a_json_file_count_and_the_bytes_of_another() {
    let files = |name: &str, what: &str| plain(&files_by_what_counts(&Object::new().with(name, what).into()), false);
    let differ = |name, one, other| difference(("one", "other"), &files(name, one), &files(name, other), "").is_some();
    assert!(!differ("a.json", r#"{"a": 1.0, "b": 2}"#, r#"{"b":2,"a":1}"#));
    assert!(!differ("a.jsonl", "[1.0]\n[2]\n", "[1]\n[2]"));
    assert!(differ("a.jsonl", "[1]\n[2]\n", "[1]\n"));
    assert!(differ("a.json", r#"{"a": 1}"#, r#"{"a": 2}"#));
    assert!(differ("a.json", r#"{"a": "#, r#"{"a":"#)); // damaged, so its bytes
    assert!(differ("a.txt", "1.0", "1"));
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
/// what the state says of it, when it was read and whether it is visible. So nothing of a state is made up by hand and wrong. The older runs of the Tracker are Python's.
#[test]
fn every_state_is_one_that_the_core_makes() -> Result<(), String> {
    use seen::{Core, Looked, Whereabouts};
    let (mut compared, mut in_window) = (0, 0);
    let runs = tracker::runs()?.into_iter().map(|run| (Of::Tracker, run)).chain(market::runs()?.into_iter().map(|run| (Of::Market, run)));
    let older = tracker::earlier::runs()?.len();
    for (of, run) in runs.skip(older) {
        let (mut core, mut last_picture, mut since) = (Core::new()?, None, None);
        for (number, message) in run.steps.iter().map(|step| &step.message).enumerate() {
            let wrong = |what: &str| format!("{}, message {}: {what}", run.name, number + 1);
            match message.get("type").and_then(Json::text).unwrap_or_default() {
                "hello" => (core, last_picture, since) = (Core::new()?, None, None),
                "event" => {
                    let event = message.get("event").ok_or("no event")?;
                    let kind = event.get("kind").and_then(Json::text).unwrap_or_default();
                    assert!(web::plugins::hears(of.plugin(), kind), "{}", wrong(kind));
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
    assert!(compared > 20_000 && in_window > 0, "{compared} states, {in_window} with the window");
    Ok(())
}
