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
