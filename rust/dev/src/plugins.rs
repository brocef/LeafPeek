//! Compares the host's settings, plugins and their processes with the book that Python wrote (`tools/answers_host_plugins.py`, which says what its lines
//! hold).

pub mod books;
mod running;
mod settings;

use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::sync::{Mutex, MutexGuard, PoisonError};

use host::plugins::Drawing;
use host::settings::Group;
use types::ui::check::{Drawn, check_view};
use types::{Json, Object};
use yaml::{Data, Id, Item, Kind};

pub fn answer(function: &str, given: &Json) -> Result<Json, String> {
    match function {
        "yaml" => yaml_round(given),
        "declarations" => settings::declarations(given),
        "groups" => settings::groups(given),
        "excerpt" => settings::excerpt(given),
        "parse" => settings::parse(given),
        "file" => settings::file(given),
        "manifests" => running::manifests(given),
        "drawing" => running::drawing(given),
        "plugins" => running::plugins(given),
        _ => Err("Rust does not know this function".to_string()),
    }
}

pub fn locked<T>(what: &Mutex<T>) -> MutexGuard<'_, T> {
    what.lock().unwrap_or_else(PoisonError::into_inner)
}

/// A plugin's drawing without what its shapes follow, which Python's LeafPeek never said: for the comparisons with its answers. `rust/market/tests/labels_follow.rs`
/// looks at what they follow.
pub fn without_follows(mut drawing: Json) -> Json {
    if let Json::Object(message) = &mut drawing
        && let Some(Json::List(shapes)) = message.get_mut("shapes")
    {
        for shape in shapes {
            if let Json::Object(shape) = shape {
                shape.remove("follows");
            }
        }
    }
    drawing
}

/// `leafpeek-dev check-view`: checks each line of the input as the overlay checks a view. For each it writes a line: `{}` when the view and every drawing in it is taken, or why
/// something is refused. False when anything was refused.
pub fn check_views(input: impl BufRead, mut output: impl Write) -> Result<bool, String> {
    let (mut all, mut taken) = (0, 0);
    for line in input.lines() {
        all += 1;
        let view = Json::parse_strictly(line.map_err(|error| error.to_string())?.as_bytes());
        let refused = view.and_then(|view| check_view(&view).map_err(|wrong| wrong.text)).and_then(|found| {
            let refused = found.drawings.iter().find_map(|drawn| match drawn {
                Drawn::Taken => None,
                Drawn::Refused(wrong) => Some(wrong.text.clone()),
                Drawn::TooMuch => Some("too much together with the drawings before it".to_owned()),
            });
            refused.map_or(Ok(()), Err)
        });
        taken += usize::from(refused.is_ok());
        let answer = refused.map_or_else(|why| Object::new().with("refused", why), |()| Object::new());
        writeln!(output, "{}", Json::from(answer).written()).map_err(|error| error.to_string())?;
    }
    if all == 0 {
        return Err("check-view reads views from its input, one a line, and there was none".to_owned());
    }
    Ok(taken == all)
}

/// `leafpeek-dev check-drawing`: checks each line of the input as the host checks a plugin's drawing. The words are the plugin's groups. For each it writes a line: how
/// much of the limits it takes, or why it is refused. After the word `--drawn` it also writes the drawing as LeafPeek makes it, such as with the parts that rows from before parts
/// become. False when one was refused.
pub fn check_drawings(words: &[String], input: impl BufRead, mut output: impl Write) -> Result<bool, String> {
    let group = |name: &String| Group { name: name.clone(), description: name.clone(), shown: true };
    let (drawn, groups) = match words {
        [first, groups @ ..] if first == "--drawn" => (true, groups),
        groups => (false, groups),
    };
    let groups: Vec<Group> = groups.iter().map(group).collect();
    let (mut all, mut taken) = (0, 0);
    for line in input.lines() {
        all += 1;
        let message = Json::parse_strictly(line.map_err(|error| error.to_string())?.as_bytes());
        let answer = match message.and_then(|message| Drawing::counted(&message, &groups)) {
            Ok((drawing, count)) => {
                taken += 1;
                let counted = [
                    ("shapes", count.shapes),
                    ("entries", count.entries),
                    ("points", count.points),
                    ("letters", count.letters),
                    ("ids", count.ids),
                    ("buttons", count.row_buttons),
                ];
                let counted = counted.into_iter().map(|(name, count)| (name, Json::from(i64::try_from(count).unwrap_or(i64::MAX)))).collect::<Object>();
                if drawn { counted.with("drawn", drawing.to_json()) } else { counted }
            }
            Err(why) => Object::new().with("refused", why),
        };
        writeln!(output, "{}", Json::from(answer).written()).map_err(|error| error.to_string())?;
    }
    if all == 0 {
        return Err("check-drawing reads drawings from its input, one a line, and there was none".to_owned());
    }
    Ok(taken == all)
}

fn text<'a>(given: &'a Json, name: &str) -> Result<&'a str, String> {
    given.get(name).and_then(Json::text).ok_or_else(|| format!("no text {name}"))
}

fn yaml_round(given: &Json) -> Result<Json, String> {
    let text = text(given, "text")?;
    let width = given.get("width").and_then(Json::whole).and_then(|width| usize::try_from(width).ok()).ok_or("no width")?;
    Ok(match yaml::load(text) {
        Ok(data) => {
            let answer = Object::new().with("holds", held(&data, data.root, &mut HashMap::new()));
            // Python cannot write a whole number of too many digits
            let too_long = data.items.iter().any(|item| matches!(item, Item::Whole(whole) if whole.too_long()));
            let written = || if too_long { Object::new().with("error", "ValueError").into() } else { Json::from(yaml::dump(&data, data.root, width)) };
            answer.with("written", written()).into()
        }
        Err(error) if matches!(error.kind, Kind::NotRead | Kind::Deep) => Object::new().with("error", error.name).into(),
        Err(error) => Object::new()
            .with("error", error.name)
            .with("text", error.text)
            .with("problem", error.problem.map_or(Json::Null, Json::from))
            .with("line", error.line.and_then(|line| i64::try_from(line).ok()).map_or(Json::Null, Json::from))
            .into(),
    })
}

/// A value from YAML as the book holds it.
fn held(data: &Data, id: Id, seen: &mut HashMap<Id, i64>) -> Json {
    let one = |name: &str, value: String| Object::new().with(name, value).into();
    match data.get(id) {
        Item::Null => Json::Null,
        Item::Bool(value) => Json::Bool(*value),
        Item::Text(value) => value.as_str().into(),
        Item::Whole(value) => one("whole", if value.too_long() { "too long".to_string() } else { value.to_string() }),
        Item::Float(value) => one("f64", if value.is_nan() { "nan".to_string() } else { format!("{:016x}", value.to_bits()) }),
        Item::Date(value) => one("date", value.to_string()),
        Item::DateTime(value) => one("time", value.to_string()),
        holds => {
            if let Some(&number) = seen.get(&id) {
                return Object::new().with("again", number).into();
            }
            let number = i64::try_from(seen.len()).unwrap_or(i64::MAX);
            seen.insert(id, number);
            if let Item::List(items) = holds {
                let items: Vec<Json> = items.iter().map(|&item| held(data, item, seen)).collect();
                return Object::new().with("list", number).with("of", items).into();
            }
            let pairs: Vec<Json> = data.pairs(id).iter().map(|&(name, value)| Json::List(vec![held(data, name, seen), held(data, value, seen)])).collect();
            Object::new().with("map", number).with("of", pairs).into()
        }
    }
}
