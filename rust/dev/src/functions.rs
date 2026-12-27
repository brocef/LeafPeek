//! Compares single functions with what OpenCV, NumPy or LeafPeek's Python gave for the same input.
//!
//! A line of the book is `{"function": <name>, "arguments": {…}, "answer": …}`.

use std::collections::BTreeMap;
use std::path::Path;

use picture::{Grid, Pixels, colours};
use serde::Deserialize;
use serde_json::{Map, Value};

use crate::arrays::{Array, fraction, number};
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

/// The arguments of a case, by name. What is missing or has another form is told by its name.
struct Arguments<'a>(&'a Map<String, Value>);

impl Arguments<'_> {
    fn get<T>(&self, name: &str, read: impl FnOnce(&Value) -> Option<T>) -> Result<T, String> {
        self.0.get(name).and_then(read).ok_or_else(|| format!("the argument {name} is missing or has another form"))
    }

    fn pixels<const N: usize>(&self, name: &str) -> Result<Pixels<N>, String> {
        self.get(name, |value| Array::of(value)?.pixels())
    }

    fn whole<T: TryFrom<u64>>(&self, name: &str) -> Result<T, String> {
        self.get(name, |value| value.as_u64()?.try_into().ok())
    }

    fn number(&self, name: &str) -> Result<f64, String> {
        self.get(name, number)
    }

    fn numbers(&self, name: &str) -> Result<Vec<f64>, String> {
        self.get(name, |value| Array::of(value)?.numbers())
    }

    fn colours(&self) -> Result<Vec<[u8; 3]>, String> {
        self.get("colours", |value| serde_json::from_value(value.clone()).ok())
    }

    /// Whether a picture has one value for each pixel, and not three.
    fn is_single(&self, name: &str) -> Result<bool, String> {
        self.get(name, |value| Some(Array::of(value)?.shape.len() == 2))
    }
}

/// What the function of this name gives in Rust, in the book's form.
fn answer(function: &str, arguments: &Map<String, Value>) -> Result<Value, String> {
    let given = Arguments(arguments);
    let single = |found: Option<f64>| found.map(fraction).ok_or("no answer from no values".to_string());
    let array = |found: Array| Ok(found.written());
    match function {
        "grey" => array(Array::from_pixels(&picture::grey(given.pixels("pixels")?.view()))),
        "halved" if given.is_single("pixels")? => array(Array::from_pixels(&picture::halved(given.pixels::<1>("pixels")?.view()))),
        "halved" => array(Array::from_pixels(&picture::halved(given.pixels::<3>("pixels")?.view()))),
        "resized" => {
            let (height, width) = (given.whole("height")?, given.whole("width")?);
            array(match given.is_single("pixels")? {
                true => Array::from_pixels(&picture::resized(given.pixels::<1>("pixels")?.view(), height, width)),
                false => Array::from_pixels(&picture::resized(given.pixels::<3>("pixels")?.view(), height, width)),
            })
        }
        "blurred" => {
            let picture = given.get("pixels", |value| {
                let array = Array::of(value)?;
                let &[height, width, 3] = array.shape.as_slice() else { return None };
                let values: Vec<f32> = array.numbers()?.into_iter().map(|number| number as f32).collect();
                Grid::new(height, width, values.as_chunks::<3>().0.to_vec())
            })?;
            let found = picture::blurred(&picture, given.number("sigma")?);
            array(Array::from_f32(vec![found.height(), found.width(), 3], found.values().as_flattened()))
        }
        "matched" => {
            let found = picture::matched(given.pixels("large")?.view(), given.pixels("small")?.view());
            array(Array::from_f32(vec![found.height(), found.width()], found.values()))
        }
        "mean" => single(picture::mean(&given.numbers("values")?)),
        "median" => single(picture::median(&given.numbers("values")?)),
        "percentile" => single(picture::percentile(&given.numbers("values")?, given.number("percent")?)),
        "brightness" => {
            let pixels = given.pixels::<3>("pixels")?;
            let found: Vec<f64> = pixels.view().rows().flatten().map(|&pixel| colours::brightness(pixel)).collect();
            array(Array::from_f64(vec![pixels.height(), pixels.width()], &found))
        }
        // Rust marks a pixel with 255, and NumPy says True, which is 1.
        "near" => array(Array::from_marks(&colours::near(given.pixels("pixels")?.view(), &given.colours()?, given.whole("limit")?))),
        "snapped" => array(Array::from_pixels(&colours::snapped(given.pixels("pixels")?.view(), &given.colours()?, given.whole("limit")?))),
        _ => Err(format!("Rust has no function {function} for the book")),
    }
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
