//! Compares single functions with what OpenCV, NumPy or LeafPeek's Python gave for the same input.
//!
//! A line of the book is `{"function": <name>, "arguments": {…}, "answer": …}`.

use std::collections::BTreeMap;
use std::path::Path;

use serde::Deserialize;
use serde_json::{Map, Value};

use crate::arrays::{Array, number};
use crate::book;

#[derive(Deserialize)]
struct Case {
    function: String,
    arguments: Map<String, Value>,
    answer: Value,
}

/// The cases of one function.
#[derive(Default)]
struct Cases {
    compared: usize,
    /// The numbers of the lines that differ or could not be worked out.
    different: Vec<usize>,
    /// The largest difference of a number, where the answers differ in numbers alone.
    furthest: f64,
}

/// Compares, prints for each function how many cases differ and by how much at most, and says whether nothing differs.
pub fn compare(file: &Path, show: bool) -> Result<bool, String> {
    let mut functions: BTreeMap<String, Cases> = BTreeMap::new();
    for (line, text) in (1..).zip(&book::lines(file, "functions")?) {
        let case: Case = serde_json::from_str(text).map_err(|error| format!("case {line}: {error}"))?;
        let cases = functions.entry(case.function.clone()).or_default();
        cases.compared += 1;
        let ours = answer(&case.function, &case.arguments);
        if ours.as_ref() == Ok(&case.answer) {
            continue;
        }
        cases.different.push(line);
        match &ours {
            Ok(ours) => {
                cases.furthest = cases.furthest.max(distance(&case.answer, ours).unwrap_or(f64::INFINITY));
                if show {
                    println!("case {line}, {}:\n  Python {}\n  Rust   {ours}", case.function, case.answer);
                }
            }
            Err(why) => println!("case {line}, {}: {why}", case.function),
        }
    }
    for (name, cases) in &functions {
        let numbers = cases.different.iter().map(ToString::to_string).collect::<Vec<_>>().join(", ");
        match cases.different.len() {
            0 => println!("{name}: {} cases, no difference", cases.compared),
            some => println!("{name}: {} cases, {some} different, by at most {:e} ({numbers})", cases.compared, cases.furthest),
        }
    }
    if functions.is_empty() {
        println!("The book has no case, so nothing was compared.");
    }
    Ok(!functions.is_empty() && functions.values().all(|cases| cases.different.is_empty()))
}

/// How far the numbers of two answers of the same shape are from each other at most. None when they differ in something else.
fn distance(python: &Value, rust: &Value) -> Option<f64> {
    if let (Some(one), Some(other)) = (Array::of(python), Array::of(rust)) {
        let same = one.shape == other.shape && one.kind == other.kind;
        return same.then(|| Some(one.numbers()?.iter().zip(other.numbers()?).map(|(a, b)| (a - b).abs()).fold(0.0, f64::max)))?;
    }
    if let (Some(one), Some(other)) = (number(python), number(rust)) {
        return Some((one - other).abs());
    }
    match (python, rust) {
        (Value::Array(one), Value::Array(other)) if one.len() == other.len() => {
            one.iter().zip(other).map(|(a, b)| distance(a, b)).try_fold(0.0, |most, one| Some(f64::max(most, one?)))
        }
        _ => (python == rust).then_some(0.0),
    }
}

/// What the function of this name gives in Rust, in the book's form.
fn answer(function: &str, _arguments: &Map<String, Value>) -> Result<Value, String> {
    Err(format!("Rust has no function {function} yet"))
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::distance;
    use crate::arrays::fraction;

    #[test]
    fn the_distance_is_that_of_the_numbers() {
        assert_eq!(distance(&json!([1, fraction(0.5)]), &json!([1, fraction(0.75)])), Some(0.25));
        assert_eq!(distance(&json!([1, 2]), &json!([1])), None);
        let array = |text| json!({"array": text, "shape": [1, 3], "kind": "u1"});
        assert_eq!(distance(&array("AQID"), &array("AQIF")), Some(2.0));
    }
}
