//! The whole engine over pictures, one observation after the other (`tools/answers_engine_runs.py`). Where the pictures come from is the caller's
//! business.

use std::collections::BTreeSet;
use std::path::PathBuf;
use std::sync::{Arc, Mutex, PoisonError};

use engine::asking::{Asking, Taken, check_strip, strip_place};
use engine::inputs::{FrameInput, Stopped};
use engine::observation::reason_named;
use engine::reading_status::ReadingStatus;
use engine::seen::Around;
use engine::view::{Looked, Shown};
use engine::{Engine, Level, Log, Look, Observation, Options, Picture};
use picture::{Area, Pixels};
use reader::analysis::Parts;
use serde_json::{Map, Value, json};
use system::System;

use super::arrays::{fraction, number};
use super::engine::{Told, events, parts, since, wanted_as, window};
use super::engine_learning::{FOLDER, around, write};

/// Gives the picture of this name.
pub type Load<'a> = dyn FnMut(&str) -> Result<Arc<Pixels>, String> + 'a;

/// Has no pictures of its own: they are handed to `Engine::process`. It keeps how many a second were asked for.
struct Input {
    system: Mutex<Option<System>>,
    asked: Mutex<Vec<Option<f64>>>,
}

impl FrameInput for Input {
    fn pictures_from(&self) -> Option<System> {
        *self.system.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn hurry(&self, rate: Option<f64>) {
        self.asked.lock().unwrap_or_else(PoisonError::into_inner).push(rate);
    }

    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(None)
    }
}

/// The picture as the engine gets it: black beside the places that were sent.
fn sent(pixels: &Arc<Pixels>, parts: Option<&Parts>) -> Arc<Pixels> {
    let Some(places) = parts.and_then(|parts| parts.places.as_ref()) else { return pixels.clone() };
    let (times, (down, across)) = parts.and_then(|parts| parts.start).map_or((1, (0, 0)), |start| (2, start));
    let inside = |from: i64, length: i64, start: usize, at: usize| {
        let from = start as i64 + times * from;
        (from..from + times * length).contains(&(at as i64))
    };
    let shows = |row: usize, column: usize| places.iter().any(|(_, (x, y, width, height))| inside(*x, *width, across, column) && inside(*y, *height, down, row));
    Arc::new(Pixels::by_rows(pixels.height(), pixels.width(), |row, into| {
        for (column, (pixel, its)) in into.iter_mut().zip(pixels.view().row(row)).enumerate() {
            if shows(row, column) {
                *pixel = *its;
            }
        }
    }))
}

fn looked_as(looked: &Looked) -> Map<String, Value> {
    let Looked { areas, picture, surface, unread: missing, time, perhaps, taken, over, before_play, played } = looked;
    let all = json!({
        "areas": areas, "picture": picture, "surface": surface.as_deref(), "unread": missing, "time": time.map(fraction), "perhaps": perhaps,
        "taken": taken, "over": over, "before_play": before_play, "played": played,
    });
    if let Value::Object(all) = all { all } else { Map::new() }
}

/// The halved picture that a sender holds, one pixel perhaps another. `exact`: of each block its first pixel, else the mean of all four.
fn halved(full: &Pixels, (down, across): (usize, usize), exact: bool, change: Option<(usize, usize)>) -> Pixels {
    let (height, width) = ((full.height() - down) / 2, (full.width() - across) / 2);
    let view = full.view();
    Pixels::by_rows(height, width, |row, into| {
        let (upper, lower) = (view.row(down + 2 * row), view.row(down + 2 * row + 1));
        let blocks = upper.iter().skip(across).zip(lower.iter().skip(across));
        let (first, second) = (blocks.clone().step_by(2), blocks.skip(1).step_by(2));
        for (column, (pixel, ((a, c), (b, d)))) in into.iter_mut().zip(first.zip(second)).enumerate() {
            let mean = |((a, b), (c, d)): ((u8, u8), (u8, u8))| ((u16::from(a) + u16::from(b) + u16::from(c) + u16::from(d) + 2) / 4) as u8;
            let [[a0, a1, a2], [b0, b1, b2], [c0, c1, c2], [d0, d1, d2]] = [*a, *b, *c, *d];
            *pixel = if exact { *a } else { [mean(((a0, b0), (c0, d0))), mean(((a1, b1), (c1, d1))), mean(((a2, b2), (c2, d2)))] };
            if change == Some((row, column)) {
                pixel.iter_mut().for_each(|value| *value ^= 1);
            }
        }
    })
}

/// What `check_strip` says of a picture that is made here (`strip` in the Python tool). None when the line has another form.
fn strip(told: &Value, load: &mut Load) -> Result<Option<&'static str>, String> {
    let pair = |name: &str| {
        let pair = told.get(name)?;
        Some((pair.get(0)?.as_u64()? as usize, pair.get(1)?.as_u64()? as usize))
    };
    let truth = |name: &str| told.get(name)?.as_bool();
    let asked = || Some((pair("before")?, pair("start")?, truth("exact")?, truth("double")?, told.get("black")?.as_u64()? as usize, told.get("picture")?.as_str()?));
    let Some(((down, across), start, exact, double, black, name)) = asked() else { return Ok(None) };
    let (drawn, times) = (load(name)?, if double { 2 } else { 1 });
    let (rows, columns) = (times * drawn.height(), times * drawn.width());
    let full = Pixels::by_rows(down + rows + black, across + columns, |row, into| {
        if let Some(row) = row.checked_sub(down).filter(|row| *row < rows) {
            let its = drawn.view().row(row / times);
            into.iter_mut().skip(across).zip(its.iter().flat_map(|pixel| std::iter::repeat_n(pixel, times))).for_each(|(to, from)| *to = *from);
        }
    });
    let size = (full.width() as i64, full.height() as i64);
    let (left, top, width, height) = strip_place(size);
    let part = full.view().cut(Area { top: top as usize, left: left as usize, height: height as usize, width: width as usize });
    let part = Pixels::by_rows(part.height(), part.width(), |row, into| into.copy_from_slice(part.row(row)));
    Ok(Some(check_strip(&part, &halved(&full, start, exact, pair("change")), start, exact, size)))
}

/// What Rust's engine says after each step of a run. The error says what is wrong with the line, or which picture is missing.
pub fn answers(run: &Value, load: &mut Load) -> Result<Vec<Value>, String> {
    let wrong = || "the run has another form than Rust knows".to_owned();
    if let Some(strips) = run.get("strips").and_then(Value::as_array) {
        return strips.iter().map(|one| Ok(json!({"strip": strip(one, load)?.ok_or_else(wrong)?}))).collect();
    }
    let said: Arc<Mutex<Vec<Value>>> = Arc::default();
    let lines = said.clone();
    let log = Log::with_parts(move |level, part, line| {
        let level = match level {
            Level::Debug => return,
            Level::Info => "info",
            Level::Warning => "warning",
            Level::Error => "error",
        };
        lines.lock().unwrap_or_else(PoisonError::into_inner).push(json!([level, part, line]));
    });
    let around = Around { log, ..around() };
    let files = around.files.clone();
    let from = |told: &Value| match told.as_str() {
        Some("windows") => Some(System::Windows),
        Some("mac") => Some(System::Mac),
        _ => None,
    };
    let system = Mutex::new(run.get("from").and_then(from));
    let truth = |name| run.get(name).and_then(Value::as_bool).ok_or_else(wrong);
    let (input, asking) = (Arc::new(Input { system, asked: Mutex::default() }), Arc::new(Asking::default()));
    let (browser, items) = (truth("browser")?, Some(PathBuf::from(FOLDER)));
    let learn = items.clone().filter(|_| !browser);
    let helpers: Vec<&str> = run.get("helpers").and_then(Value::as_array).into_iter().flatten().filter_map(Value::as_str).collect();
    let engine =
        Engine::new(input.clone(), Options { helpers: (helpers::BUILT_IN, &helpers), browser, learn, learned: items, asking: Some(asking.clone()), ..Options::new(around) })?;
    let (mut values, mut looked, mut found, mut shown_at) = (Told::default(), Map::new(), Vec::new(), 0.0);
    for step in run.get("steps").and_then(Value::as_array).ok_or_else(wrong)? {
        let time = step.get("time").and_then(number).ok_or_else(wrong)?;
        if let Some(told) = step.get("items") {
            write(&*files, told).ok_or_else(wrong)?; // another program learned something
        }
        if let Some(told) = step.get("from") {
            *input.system.lock().unwrap_or_else(PoisonError::into_inner) = from(told);
        }
        if let Some(need) = step.get("need") {
            let names: Option<BTreeSet<&str>> = need.as_array().map(|names| names.iter().filter_map(Value::as_str).collect());
            engine.need(names);
        }
        let look = match step.get("picture").and_then(Value::as_str) {
            Some(name) => {
                let pixels = load(name)?;
                let size = (pixels.width() as i64, pixels.height() as i64);
                let parts = step.get("parts").filter(|parts| !parts.is_null()).map(|told| parts(told).ok_or_else(wrong)).transpose()?;
                asking.still().taken(match &parts {
                    None => Taken::Full(size),
                    Some(parts) if parts.places.is_none() => Taken::Whole,
                    Some(_) => Taken::Part,
                });
                let window = window(&json!([step.get("window"), size.0, size.1])).ok_or_else(wrong)?;
                let again = step.get("again").and_then(Value::as_bool).unwrap_or(false);
                let surface = step.get("surface").and_then(Value::as_str).map(Arc::from);
                Look::Picture(Picture { window, pixels: sent(&pixels, parts.as_ref()), again, parts: parts.map(Arc::new), surface })
            }
            None => Look::Nothing { reason: step.get("reason").and_then(Value::as_str).and_then(reason_named).ok_or_else(wrong)?, window: None },
        };
        let told = engine.process(&Observation { time, look }, None);
        let Shown { values: accepted, looked: its, reading, picture_time, new_picture_time, .. } = engine.state().now();
        let now = looked_as(&its);
        let changed: Map<_, _> = now.iter().filter(|(name, it)| looked.get(*name) != Some(it)).map(|(name, it)| (name.clone(), it.clone())).collect();
        looked = now;
        let reading = match reading {
            ReadingStatus::Waiting => json!(["waiting", null, null]),
            ReadingStatus::Reading { per_second } => json!(["reading", null, per_second]),
            ReadingStatus::NoPicture { reason } => json!(["no_picture", reason.word(), null]),
        };
        let asks = asking.still().current(time).map(|wanted| wanted_as(&wanted));
        let hurry: Vec<_> = std::mem::take(&mut *input.asked.lock().unwrap_or_else(PoisonError::into_inner)).into_iter().map(|rate| rate.map(fraction)).collect();
        let log = std::mem::take(&mut *said.lock().unwrap_or_else(PoisonError::into_inner));
        let mut answer = json!({
            "events": events(&told), "values": since(&mut values, &accepted), "looked": changed, "reading": reading,
            "times": [picture_time.map(fraction), new_picture_time.map(fraction)], "asks": asks, "in_play": [engine.state().now().in_play(time), engine.state().now().in_play(shown_at)], "hurry": hurry, "log": log,
        });
        super::newer::without_button(&mut answer);
        found.push(answer);
        if step.get("picture").is_some_and(Value::is_string) {
            shown_at = time;
        }
    }
    Ok(found)
}
