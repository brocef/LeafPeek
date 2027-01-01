use super::*;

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
    assert!(compared > 20_000 && in_window > 0, "{compared} states, {in_window} with the window");
    Ok(())
}
