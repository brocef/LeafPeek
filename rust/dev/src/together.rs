//! Compares several LeafPeeks on one database with their book (`tools/answers_market_together.py`), and plays one of them beside Python's.

use std::collections::BTreeMap;
use std::io::{BufRead, Write};
use std::path::Path;

use market::proof::together::Together;
use types::{Json, Object};

use crate::book;
use crate::evenings::DRAWN;
use crate::market_store::bytes;
use crate::plugins::without_follows;
use crate::through_overlay::{Way, some_went};
use crate::visits::differences;

fn put(step: &Json) -> Result<Option<Vec<u8>>, String> {
    let Some(text) = step.get("bytes").and_then(Json::text) else { return Ok(None) };
    let packed = bytes(text).ok_or("a file that is no base64")?;
    miniz_oxide::inflate::decompress_to_vec_zlib(&packed).map(Some).map_err(|error| error.to_string())
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-together-{}", std::process::id()));
    let (mut names, mut steps, mut wrong) = (Vec::new(), 0, Vec::new());
    let mut playing: Option<Together> = None;
    let mut drawn: BTreeMap<i64, Object> = BTreeMap::new();
    let (null, way) = (Json::Null, Way::new()?);
    for (number, text) in (2..).zip(&book::lines(file, "market-together")?) {
        let line = Json::parse(text).map_err(|why| format!("line {number}: {why}"))?;
        if let Some(name) = line.get("together").and_then(Json::text) {
            drop(playing.take()); // before its files
            drawn.clear();
            let _ = std::fs::remove_dir_all(&folder);
            std::fs::create_dir_all(&folder).map_err(|error| error.to_string())?;
            names.push(name.to_owned());
            playing = Some(Together::new(&folder));
            continue;
        }
        let Some(evening) = &mut playing else { continue }; // it differs already
        steps += 1;
        let gave = evening.play(&line, put(&line)?.as_deref()).map_err(|why| format!("line {number}: {why}"))?;
        gave.get("draw").into_iter().try_for_each(|drawing| way.take("market_analyzer", drawing)).map_err(|why| format!("line {number}: {why}"))?;
        let mut found = Vec::new();
        for name in ["notice_said", "error"] {
            differences(line.get(name).unwrap_or(&null), gave.get(name).unwrap_or(&null), name, &mut found);
        }
        match (line.get("draw").and_then(Json::object), gave.get("draw").cloned().map(without_follows)) {
            (None, None) => {}
            (Some(draw), Some(gave)) => {
                let game = line.get("game").and_then(Json::whole).unwrap_or_default();
                let drawn = drawn.entry(game).or_default();
                drawn.update(draw.clone());
                for name in DRAWN {
                    differences(drawn.get(name).unwrap_or(&null), gave.get(name).unwrap_or(&null), name, &mut found);
                }
            }
            (python, _) => found.push(("draw".to_owned(), format!("Python draws {}", if python.is_some() { "and Rust does not" } else { "nothing" }))),
        }
        let database = evening.changes(&line).unwrap_or(Json::Null);
        differences(line.get("database").unwrap_or(&null), &database, "database", &mut found);
        crate::newer::but_for_nothing_yet(&mut found);
        if found.is_empty() {
            continue;
        }
        let name = names.last().cloned().unwrap_or_default();
        if show {
            println!("line {number} {name}");
            for (at, why) in found.iter().take(8) {
                println!("    {at}: {why}");
            }
        }
        wrong.push(name);
        playing = None;
        if first {
            break;
        }
    }
    drop(playing);
    let _ = std::fs::remove_dir_all(&folder);
    println!("{} of {} evenings equal, {steps} steps played", names.len() - wrong.len(), names.len());
    Ok(some_went() && wrong.is_empty() && !names.is_empty())
}

/// Plays the steps that stand on the lines of standard input, in the folder where Python plays the others, and answers each with a line.
pub fn beside(folder: &Path) -> Result<bool, String> {
    let mut evening = Together::new(folder);
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let step = Json::parse(&line.map_err(|error| error.to_string())?)?;
        let answer = evening.play(&step, None)?;
        writeln!(out, "{}", Json::from(answer).written()).and_then(|()| out.flush()).map_err(|error| error.to_string())?;
    }
    Ok(true)
}
