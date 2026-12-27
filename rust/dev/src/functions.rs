//! Compares single functions with what OpenCV, NumPy or LeafPeek's Python gave for the same input.
//!
//! A line of the book is `{"function": <name>, "arguments": {…}, "answer": …}`.

use std::collections::BTreeMap;
use std::path::Path;

use picture::{Area, Bits, Grid, Pixels, Shape, colours};
use serde::Deserialize;
use serde_json::{Map, Value};

use crate::arrays::{Array, fraction, number};
use crate::book;

/// How far a number may be from the book's, for the functions in which OpenCV itself gives other numbers on the PC, where the book was written, than on
/// the Mac: as far as the two are apart (the trial's spec, "Where OpenCV differs from itself"). Every other function must be equal to the last bit.
const ALLOWED: [(&str, f64); 5] = [("resized", 1.0), ("drawn_badge", 3.0), ("matched", 0.00006), ("correlated", 0.00003), ("blurred", 0.00002)];

fn allowed(function: &str) -> f64 {
    ALLOWED.iter().find(|(name, _)| *name == function).map_or(0.0, |&(_, limit)| limit)
}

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
    /// How many are not equal to the last bit, but within what is allowed.
    near: usize,
    /// The numbers of the lines after the first that differ by more, or could not be worked out.
    different: Vec<usize>,
    /// The largest difference of a number; endless when something else than a number differs.
    furthest: f64,
}

/// Compares, prints for each function how many cases differ and by how much at most, and says whether nothing differs by more than is allowed.
pub fn compare(file: &Path, show: bool) -> Result<bool, String> {
    let mut functions: BTreeMap<String, Cases> = BTreeMap::new();
    for (line, text) in (1..).zip(&book::lines(file, "functions")?) {
        let case: Case = serde_json::from_str(text).map_err(|error| format!("case {line}: {error}"))?;
        let cases = functions.entry(case.function.clone()).or_default();
        cases.compared += 1;
        let ours = match answer(&case.function, &case.arguments) {
            Ok(ours) => ours,
            Err(why) => {
                println!("case {line}, {}: {why}", case.function);
                cases.different.push(line);
                continue;
            }
        };
        if ours == case.answer {
            continue;
        }
        let off = distance(&case.answer, &ours).unwrap_or(f64::INFINITY);
        cases.furthest = cases.furthest.max(off);
        // Two numbers that are equal and yet written with other bits (0 and -0) are only near.
        if off <= allowed(&case.function) && allowed(&case.function) > 0.0 {
            cases.near += 1;
            continue;
        }
        cases.different.push(line);
        if show {
            println!("case {line}, {}:\n  Python {}\n  Rust   {ours}", case.function, case.answer);
        }
    }
    for (name, cases) in &functions {
        let equal = cases.compared - cases.near - cases.different.len();
        let near = if cases.near > 0 { format!(", {} within what is allowed ({:e})", cases.near, allowed(name)) } else { String::new() };
        let numbers = cases.different.iter().map(ToString::to_string).collect::<Vec<_>>().join(", ");
        let different = if cases.different.is_empty() { String::new() } else { format!(", {} DIFFERENT ({numbers})", cases.different.len()) };
        let furthest = if cases.furthest > 0.0 { format!("; by {:.1e} at most", cases.furthest) } else { String::new() };
        println!("{name}: {} cases, {equal} equal{near}{different}{furthest}", cases.compared);
    }
    if functions.is_empty() {
        println!("The book has no case, so nothing was compared.");
    }
    Ok(!functions.is_empty() && functions.values().all(|cases| cases.different.is_empty()))
}

/// How far two numbers are apart. What is no number is endlessly far from one, and not at all from another such.
fn apart(one: f64, other: f64) -> f64 {
    match (one.is_nan(), other.is_nan()) {
        (false, false) => (one - other).abs(),
        (true, true) => 0.0,
        _ => f64::INFINITY,
    }
}

/// How far the numbers of two answers of the same shape are from each other at most. None when they differ in something else.
fn distance(python: &Value, rust: &Value) -> Option<f64> {
    if let (Some(one), Some(other)) = (Array::of(python), Array::of(rust)) {
        let same = one.shape == other.shape && one.kind == other.kind;
        return same.then(|| Some(one.numbers()?.iter().zip(other.numbers()?).map(|(a, b)| apart(*a, b)).fold(0.0, f64::max)))?;
    }
    if let (Some(one), Some(other)) = (number(python), number(rust)) {
        return Some(apart(one, other));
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
        // Rust halves a cut-out of the picture that begins there.
        "halved_from" => {
            let (pixels, top, left) = (given.pixels::<3>("pixels")?, given.whole("down")?, given.whole("across")?);
            let from = Area { top, left, height: pixels.height(), width: pixels.width() };
            array(Array::from_pixels(&picture::halved(pixels.view().cut(from))))
        }
        "every_other" => array(Array::from_pixels(&picture::every_other(given.pixels::<3>("pixels")?.view()))),
        "dilated" => {
            let (mask, kernel) = (given.pixels::<1>("mask")?, given.pixels::<1>("kernel")?);
            let set = picture::count(kernel.view());
            let found = match (kernel.height(), kernel.width()) {
                (tall, wide) if set == tall * wide => picture::dilated(mask.view(), tall, wide),
                (3, 3) if set == 5 && kernel.view().pixel(0, 0) == Some([0]) => picture::dilated_cross(mask.view()),
                _ => return Err("Rust has no dilation by such a shape".to_string()),
            };
            // The book's masks have 1 where Rust's have 255.
            array(Array { kind: "u1".to_string(), ..Array::from_marks(&found) })
        }
        // Python correlates masks of 0 and 1, which counts the pixels that both have. Rust counts them, also where the shape lies partly outside:
        // its place (0, 0) is one side less a pixel above and left of the mask's corner.
        "correlated" => {
            let (mask, part) = (given.pixels::<1>("mask")?, given.pixels::<1>("part")?);
            let (Some(rows), Some(columns), 32, 32) = ((mask.height() + 1).checked_sub(part.height()), (mask.width() + 1).checked_sub(part.width()), part.height(), part.width())
            else {
                return Err("Rust counts shapes of 32 x 32 inside a larger mask only".to_string());
            };
            let (bits, shape) = (Bits::new(mask.view()), Shape::new(part.view()));
            let counts = Grid::made(rows, columns, |row, column| bits.count(&shape, row + 31, column + 31) as f32);
            array(Array::from_f32(vec![rows, columns], counts.values()))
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
        assert_eq!(distance(&fraction(f64::NAN), &fraction(0.5)), Some(f64::INFINITY));
        let array = |text| json!({"array": text, "shape": [1, 3], "kind": "u1"});
        assert_eq!(distance(&array("AQID"), &array("AQIF")), Some(2.0));
    }
}
