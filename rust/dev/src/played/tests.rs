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
