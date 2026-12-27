//! Reads one picture for each line it is given, so that a script can let Python and Rust take turns on the same pictures.

use std::io::{BufRead, Write};
use std::path::Path;
use std::time::Instant;

use picture::Pixels;
use serde::Deserialize;
use serde_json::{Map, Value, json};

use crate::{pictures, reading};
use reader::Kept;
use reader::panels::Panel;
use web::panels_named;

#[derive(Deserialize)]
struct Line {
    picture: String,
    browser: bool,
    letters: String,
    /// The names of the panels to read; without them the status bar and the NPC shop.
    panels: Option<Vec<String>>,
    /// Whether answers are remembered from one picture to the next.
    #[serde(default)]
    remember: bool,
    /// Everything remembered is forgotten first.
    #[serde(default)]
    new: bool,
    /// Whether the readings are wanted too, and not the time alone.
    #[serde(default)]
    answer: bool,
}

/// How long one reading took.
pub struct Taken {
    pub seconds: f64,
    /// By the step's name.
    pub steps: Vec<(&'static str, f64)>,
}

/// Reads a picture against the clock.
pub fn timed(pixels: &Pixels, panels: &[&dyn Panel], browser: bool, letters: &str, memory: Option<&Kept>) -> Result<(Taken, types::Analysis), String> {
    let mut steps = Vec::new();
    let start = Instant::now();
    let mut last = start;
    let analysis = reading::read(pixels, panels, browser, letters, memory, &mut |step| {
        let now = Instant::now();
        steps.push((step, (now - last).as_secs_f64()));
        last = now;
    })?;
    Ok((Taken { seconds: start.elapsed().as_secs_f64(), steps }, analysis))
}

/// Answers each line with one line: `{"seconds": …, "steps": {…}}` and, if asked for, `"answer"` as a book has it; or `{"failed": why}`.
pub fn serve(asked: impl BufRead, mut told: impl Write) -> Result<(), String> {
    let mut memory = Kept::default();
    for line in asked.lines() {
        let line = line.map_err(|error| error.to_string())?;
        let answer = answer(&line, &mut memory).unwrap_or_else(|why| json!({ "failed": why }));
        writeln!(told, "{answer}").and_then(|()| told.flush()).map_err(|error| error.to_string())?;
    }
    Ok(())
}

fn answer(line: &str, memory: &mut Kept) -> Result<Value, String> {
    let asked: Line = serde_json::from_str(line).map_err(|error| error.to_string())?;
    if asked.new {
        *memory = Kept::default();
    }
    let pixels = pictures::decoded(&pictures::bytes(Path::new(&asked.picture))?)?;
    let (taken, analysis) = timed(&pixels, &panels_named(asked.panels.as_deref())?, asked.browser, &asked.letters, asked.remember.then_some(&*memory))?;
    let steps: Map<String, Value> = taken.steps.iter().map(|&(step, seconds)| (step.to_string(), json!(seconds))).collect();
    let mut answer = json!({"seconds": taken.seconds, "steps": steps});
    if asked.answer
        && let Some(object) = answer.as_object_mut()
    {
        object.insert("answer".to_string(), serde_json::to_value(analysis).map_err(|error| error.to_string())?);
    }
    Ok(answer)
}
