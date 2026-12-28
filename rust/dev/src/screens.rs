//! Compares what is told of recorded pictures of the screens before play, the Cash Shop and the window "Change Channel" with Python's answers, which
//! `tools/answers_before_play.py kept` writes into the data folder. It prints counts and the pictures' numbers, never a value or a name.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::atomic::{AtomicUsize, Ordering};

use serde_json::Value;
use web::proof::screens::{screen, window};

use python::sha256;

use crate::{book, pictures};

/// What differs for one line of the book.
fn different(line: &str, root: &Path) -> Result<Vec<&'static str>, String> {
    let line: Value = serde_json::from_str(line).map_err(|error| error.to_string())?;
    let name = line.get("picture").and_then(Value::as_str).ok_or("a line without a picture")?;
    let data = pictures::bytes(&root.join(name))?;
    if line.get("sha256").and_then(Value::as_str) != Some(sha256::of(&data).as_str()) {
        return Err("it is another file than the one that Python read".to_string());
    }
    let pixels = pictures::decoded(&data)?;
    let answers = [("screen", screen(&pixels)), ("own", window(&pixels, false)?), ("sent", window(&pixels, true)?)];
    Ok(answers.into_iter().filter(|(part, answer)| line.get(part) != Some(answer)).map(|(part, _)| part).collect())
}

/// Compares every picture, on all cores, and says whether nothing differs.
pub fn compare(file: &Path, root: &Path) -> Result<bool, String> {
    let lines = book::lines(file, "screens")?;
    let next = AtomicUsize::new(0);
    let work = || {
        let mut found = Vec::new();
        loop {
            let number = next.fetch_add(1, Ordering::Relaxed);
            let Some(line) = lines.get(number) else { return found };
            found.push((number + 1, different(line, root)));
        }
    };
    let workers = std::thread::available_parallelism().map_or(1, usize::from);
    let found = std::thread::scope(|scope| {
        let workers: Vec<_> = (0..workers).map(|_| scope.spawn(work)).collect();
        workers.into_iter().map(|worker| worker.join().map_err(|_| "a worker broke".to_string())).collect::<Result<Vec<_>, _>>()
    })?;
    let mut differences: BTreeMap<String, Vec<usize>> = BTreeMap::new();
    for (number, one) in found.into_iter().flatten() {
        match one {
            Ok(parts) => parts.into_iter().for_each(|part| differences.entry(part.to_string()).or_default().push(number)),
            Err(why) => differences.entry(why).or_default().push(number),
        }
    }
    println!("{} pictures compared", lines.len());
    for (what, numbers) in &mut differences {
        numbers.sort_unstable();
        println!("different, {what}: {}", book::first_ten(numbers.iter()));
    }
    Ok(!lines.is_empty() && differences.is_empty())
}
