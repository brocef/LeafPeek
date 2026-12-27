//! How long the pictures of a list take.

use std::collections::BTreeMap;
use std::path::Path;

use picture::Pixels;
use serde_json::{Value, json};

use crate::answers::timed;
use crate::book::Asked;
use crate::pictures;
use reader::Kept;

/// Prints JSON: for each way (with and without remembered answers) the milliseconds that a picture takes, as a mean over the list, of which the
/// median of the rounds is taken; the same for each step; and each picture's own median. A picture is known by its number only.
///
/// The list has a line for each picture, in the form of an answer book. A line without a picture, such as a book's first, can name the panels.
pub fn list(file: &Path, root: &Path, rounds: usize) -> Result<(), String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let (mut asked, mut panels) = (Vec::new(), crate::book::panels(&Value::Null)?);
    for (number, line) in (1..).zip(text.lines().filter(|line| !line.trim().is_empty())) {
        let line: Value = serde_json::from_str(line).map_err(|_| format!("line {number} of the list is no JSON"))?;
        if line.get("picture").is_some() {
            asked.push(serde_json::from_value::<Asked>(line).map_err(|_| format!("line {number} of the list lacks picture, browser or letters"))?);
        } else {
            panels = crate::book::panels(&line)?;
        }
    }
    if asked.is_empty() {
        return Err("the list names no picture".to_string());
    }
    let mut ways: [Rounds; 2] = Default::default();
    for _ in 0..rounds {
        for (way, found) in ways.iter_mut().enumerate() {
            let mut memory = Kept::default();
            found.begin();
            for (number, asked) in (1..).zip(&asked) {
                if asked.new {
                    memory = Kept::default();
                }
                // Decoded anew each time: all pictures of a list together would take some gigabytes.
                let pixels = pixels(asked, root).map_err(|why| format!("picture {number}: {why}"))?;
                let (taken, _) = timed(&pixels, &panels, asked.browser, &asked.letters, (way == 1).then_some(&memory)).map_err(|why| format!("picture {number}: {why}"))?;
                found.add(&taken.steps, taken.seconds);
            }
        }
    }
    let [plain, remembered] = ways;
    let told = json!({"pictures": asked.len(), "rounds": rounds, "without remembering": plain.told(asked.len()), "remembering": remembered.told(asked.len())});
    println!("{}", serde_json::to_string_pretty(&told).map_err(|error| error.to_string())?);
    Ok(())
}

fn pixels(asked: &Asked, root: &Path) -> Result<Pixels, String> {
    pictures::decoded(&pictures::bytes(&root.join(&asked.picture))?)
}

/// The times of one way, by round and by picture, in seconds.
#[derive(Default)]
struct Rounds {
    whole: Vec<Vec<f64>>,
    /// The sum over the pictures of each round, by step.
    steps: Vec<BTreeMap<&'static str, f64>>,
}

impl Rounds {
    fn begin(&mut self) {
        self.whole.push(Vec::new());
        self.steps.push(BTreeMap::new());
    }

    fn add(&mut self, steps: &[(&'static str, f64)], seconds: f64) {
        if let (Some(whole), Some(sums)) = (self.whole.last_mut(), self.steps.last_mut()) {
            whole.push(seconds);
            for &(step, seconds) in steps {
                *sums.entry(step).or_default() += seconds;
            }
        }
    }

    fn told(&self, pictures: usize) -> Value {
        let mean = |sum: f64| 1000.0 * sum / pictures as f64;
        let names: Vec<&str> = self.steps.first().into_iter().flat_map(|round| round.keys().copied()).collect();
        let steps: BTreeMap<&str, f64> =
            names.into_iter().map(|name| (name, median(self.steps.iter().map(|round| mean(round.get(name).copied().unwrap_or_default())).collect()))).collect();
        let each: Vec<f64> = (0..pictures).map(|picture| 1000.0 * median(self.whole.iter().filter_map(|round| round.get(picture).copied()).collect())).collect();
        json!({"milliseconds": median(self.whole.iter().map(|round| mean(round.iter().sum())).collect()), "steps": steps, "by picture": each})
    }
}

/// The middle one, or the mean of the two in the middle.
fn median(mut numbers: Vec<f64>) -> f64 {
    numbers.sort_by(f64::total_cmp);
    let half = numbers.len() / 2;
    match (numbers.get(half.wrapping_sub(1)), numbers.get(half)) {
        (Some(&below), Some(&above)) if numbers.len().is_multiple_of(2) => (below + above) / 2.0,
        (_, Some(&middle)) => middle,
        _ => f64::NAN,
    }
}

#[cfg(test)]
#[allow(clippy::indexing_slicing)] // JSON asked for a name that it does not have gives null, and does not end the program
mod tests {
    use super::{Rounds, median};

    #[test]
    fn the_median_of_the_rounds_counts() {
        assert_eq!((median(vec![9.0, 1.0, 2.0]), median(vec![4.0, 1.0]), median(vec![7.0])), (2.0, 2.5, 7.0));
        let mut rounds = Rounds::default();
        for seconds in [0.5, 0.001, 0.003] {
            rounds.begin();
            rounds.add(&[("size", seconds / 2.0)], seconds);
            rounds.add(&[("size", seconds)], seconds);
        }
        let told = rounds.told(2);
        let near = |number: Option<f64>, expected: f64| number.is_some_and(|number| (number - expected).abs() < 1e-9);
        assert!(near(told["milliseconds"].as_f64(), 3.0) && near(told["steps"]["size"].as_f64(), 2.25), "{told}");
        assert_eq!(told["by picture"].as_array().map(Vec::len), Some(2));
    }
}
