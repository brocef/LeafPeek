//! The single functions of the reader for a book of them, which Python wrote: for the comparison only. It is built with the feature `proof` alone, so
//! nothing of it is in what a player gets. It stands in this package so that the same code compares on the desktop and in a browser.
//!
//! A line of the book is `{"function": <name>, "arguments": {…}, "answer": …}`.

pub mod arrays;
mod descriptions;
pub mod engine;
mod engine_learning;
pub mod engine_runs;
pub mod ground;
mod helpers;
mod inventory;
mod market;
mod messages;
pub mod newer;
pub mod overlay;
mod player_shop;
pub mod screens;
pub mod tracker;

use std::cell::Cell;

use picture::{Area, Bits, Grid, LetterSet, Pixels, Shape, colours};
use reader::analysis::ALL;
use reader::panels::{Context, PanelPlace};
use reader::tables::item_pictures::{EMPTY, Fingerprint};
use reader::tables::items::{self, Category};
use reader::{pointer, proof, slots};
use serde_json::{Map, Value, json};

use arrays::{Array, fraction, number, plain};

/// How near an answer must come to the book's.
#[derive(Debug, Clone, Copy, PartialEq)]
enum Rule {
    /// To the last bit.
    Equal,
    /// Each number at most so far away.
    Within(f64),
    /// The book's numbers, rounded, must be Rust's.
    Rounded,
}

/// OpenCV gives other numbers on the PC, where the book was written, than on the Mac, since it calculates with other instructions there. The trial's
/// spec says for each of these functions how far Rust may be from the book, and why ("Where OpenCV differs from itself").
fn rule(function: &str) -> Rule {
    match function {
        "resized" => Rule::Within(1.0),
        "drawn_badge" => Rule::Within(3.0),
        "matched" => Rule::Within(0.00012),
        "blurred" => Rule::Within(0.00005),
        // It counts pixels, so the true answer is a whole number, and only OpenCV has fractions.
        "correlated" => Rule::Rounded,
        _ => screens::rule(function).unwrap_or(Rule::Equal),
    }
}

/// What became of one line of the book.
pub struct Compared {
    pub function: String,
    /// "equal" to the last bit, "allowed" by the rule for this function, "different", or "not asked" when Rust knows no such function or argument.
    pub verdict: &'static str,
    /// How far the farthest number is away; endless when something else than a number differs.
    pub off: f64,
    /// Rust's answer, or why there is none.
    pub answer: Result<Value, String>,
}

impl Compared {
    /// For the worker.
    pub fn written(&self) -> String {
        let (answer, why) = match &self.answer {
            Ok(answer) => (answer.to_string(), None),
            Err(why) => (String::new(), Some(why)),
        };
        // The answer goes as text, so that a checksum of it is the same here and on the desktop. What is endless, JSON cannot say: it becomes null.
        json!({"function": self.function, "verdict": self.verdict, "off": self.off, "answer": answer, "why": why}).to_string()
    }
}

/// Works out a line of the book and compares. The error says what is wrong with the line itself.
pub fn compare(line: &str) -> Result<Compared, String> {
    if let Some(found) = compare_json(line).or_else(|| market::compare(line)) {
        return found;
    }
    let text = line;
    let line: Value = serde_json::from_str(line).map_err(|error| error.to_string())?;
    let (Some(function), Some(arguments), Some(python)) = (line.get("function").and_then(Value::as_str), line.get("arguments").and_then(Value::as_object), line.get("answer"))
    else {
        return Err("the line lacks function, arguments or answer".to_string());
    };
    let mut answer = if function.starts_with("tracker") { tracker::answer(function, text) } else { answer(function, arguments) };
    if let Ok(answer) = &mut answer {
        newer::without_newer(answer);
    }
    let python = &plain(python.clone());
    let (verdict, off) = match &answer {
        Ok(rust) if rust == python => ("equal", 0.0),
        Ok(rust) => {
            let off = distance(python, rust).unwrap_or(f64::INFINITY);
            let fits = match rule(function) {
                Rule::Equal => false, // two equal numbers can be written with other bits: 0 and -0
                Rule::Within(limit) => off <= limit,
                Rule::Rounded => rounds_to(python, rust),
            };
            (if fits { "allowed" } else { "different" }, off)
        }
        Err(_) => ("not asked", 0.0),
    };
    Ok(Compared { function: function.to_string(), verdict, off, answer })
}

/// A line of the books of what a plugin draws and of the overlay, whose answers are compared as text. None for a line of another book.
fn compare_json(line: &str) -> Option<Result<Compared, String>> {
    let is = |name: &&&str| line.starts_with(&format!("{{\"function\":\"{name}\",\"case\""));
    let of_overlay = overlay::FUNCTIONS.iter().find(is);
    let quick = of_overlay.or_else(|| ground::FUNCTIONS.iter().find(is))?;
    let line = match types::Json::parse(line) {
        Ok(line) => line,
        Err(why) => return Some(Err(why)),
    };
    let (arguments, mut python) = (line.get("arguments")?, line.get("answer")?.written());
    let case = format!("{quick}: {}", line.get("case").and_then(types::Json::text).unwrap_or_default());
    if of_overlay.is_none() && newer::SMALL_LABELS.contains(&case.as_str()) {
        python = newer::TOO_SMALL.to_owned();
    }
    let answer = if of_overlay.is_some() { overlay::answer(quick, arguments, &mut overlay::Made::default()) } else { ground::answer(quick, arguments) };
    let answer = answer.map(|answer| answer.written());
    let verdict = match &answer {
        Ok(rust) if *rust == python => "equal",
        Ok(_) => "different",
        Err(_) => "not asked",
    };
    let off = if verdict == "different" { f64::INFINITY } else { 0.0 };
    Some(Ok(Compared { function: (*quick).to_owned(), verdict, off, answer: answer.map(Value::String) }))
}

/// Whether each number of the book's array, rounded, is Rust's.
fn rounds_to(python: &Value, rust: &Value) -> bool {
    let (Some(one), Some(other)) = (Array::of(python), Array::of(rust)) else { return false };
    one.shape == other.shape && one.numbers().map(|numbers| numbers.iter().map(|number| number.round()).collect()) == other.numbers()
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

    fn truth(&self, name: &str) -> Result<bool, String> {
        self.get(name, Value::as_bool)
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

/// Asks a step of a reader about these pixels alone, as if they were the whole picture and nothing was remembered.
fn with_context<T>(pixels: &Pixels, browser: bool, ask: impl FnOnce(&Context) -> T) -> T {
    ask(&Context {
        browser,
        letters: LetterSet::Crossover,
        whole: pixels.view(),
        start: None,
        kept: None,
        pointer: &Cell::new(None),
        refused: &Cell::new(None),
        shop: &Cell::default(),
    })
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
        "spread" => {
            let place = PanelPlace { x: given.whole::<i64>("left")?, y: given.whole::<i64>("top")? };
            Ok(fraction(proof::spread(given.pixels("pixels")?.view(), place, (given.whole("down")?, given.whole("across")?))))
        }
        "constant" => {
            let name = given.get("name", |value| value.as_str().map(str::to_owned))?;
            let parts = proof::constant(&name).ok_or_else(|| format!("Rust has no constant {name} for the book"))?;
            Ok(parts
                .into_iter()
                .map(|part| match part {
                    proof::Part::Number(number) => fraction(number),
                    proof::Part::Text(text) => json!(text),
                })
                .collect())
        }
        "read_area" => {
            let (name, pixels) = (given.get("reader", |value| value.as_str().map(str::to_owned))?, given.pixels::<3>("pixels")?);
            let reader = ALL.iter().flat_map(|panel| panel.readers()).find(|reader| reader.name() == name).ok_or("Rust has no such reader")?;
            let found = with_context(&pixels, given.truth("browser")?, |context| reader.read(pixels.view(), context)).map_err(|fault| format!("{fault:?}"))?;
            Ok(Value::Object(reader.produces().iter().zip(found).map(|(name, reading)| ((*name).to_owned(), json!(reading))).collect()))
        }
        "hands" => {
            let pixels = given.pixels::<3>("pixels")?;
            let found = with_context(&pixels, given.truth("browser")?, |context| pointer::search(pixels.view(), context)).map_err(|fault| format!("{fault:?}"))?;
            Ok(found.iter().map(|hand| json!([hand.name(), hand.top, hand.left])).collect())
        }
        "count" => Ok(json!(slots::count(given.pixels("slot")?.view(), 0, false, None, LetterSet::Crossover, given.truth("browser")?))),
        "shadow" => {
            let (colour, within) = (given.get("colour", |value| serde_json::from_value(value.clone()).ok())?, given.number("within")?);
            array(Array::from_marks(&picture::marked(given.pixels::<3>("pixels")?.view(), |pixel| slots::is_shadow(*pixel, colour, within))))
        }
        "in_plain_view" => {
            let (x, y) = (given.whole("x")?, given.whole("y")?);
            Ok(json!(slots::in_plain_view(given.pixels("pixels")?.view(), x, y, EMPTY, given.truth("left")?, given.truth("browser")?)))
        }
        "exactly_doubled" => Ok(json!(proof::exactly_doubled(given.pixels("pixels")?.view()))),
        "shown_anywhere" => {
            let text = |name| given.get(name, |value| Some(value.as_str().map(str::to_owned)));
            let shown = text("shown")?.ok_or("no name")?;
            let icon = text("icon")?.map(|icon| u64::from_str_radix(&icon, 16)).transpose().map_err(|error| error.to_string())?;
            let among = match text("category")? {
                Some(name) => Some(Category::ALL.into_iter().find(|one| format!("{one:?}") == name).ok_or("Rust has no such category")?),
                None => None,
            };
            let found = items::shown_anywhere(&shown, || icon.map(Fingerprint), among);
            Ok(found.map_or(Value::Null, |(name, item)| json!([name, item.is_some()])))
        }
        "default_scales" => {
            let found = proof::default_scales(given.whole("width")?, given.whole("height")?);
            Ok(found.into_iter().map(|at| json!([fraction(at.scale), fraction(at.x), fraction(at.y)])).collect())
        }
        "drawn_badge" => {
            let filtered = given.truth("filtered")?;
            array(Array::from_pixels(&proof::drawn_badge(given.number("scale")?, filtered)))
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
        name if name.starts_with("player_shop") || name.starts_with("shop_bar") => player_shop::answer(name, &given),
        name if name.starts_with("helper_") || name.starts_with("table_") => helpers::answer(name, arguments),
        name if name.starts_with("engine_") => engine::answer(name, arguments),
        _ => descriptions::answer(function, &given)
            .or_else(|| inventory::answer(function, &given))
            .or_else(|| messages::answer(function, &given))
            .or_else(|| screens::answer(function, &given))
            .unwrap_or_else(|| Err(format!("Rust has no function {function} for the book"))),
    }
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::arrays::fraction;
    use super::{compare, distance};

    #[test]
    fn the_distance_is_that_of_the_numbers() {
        assert_eq!(distance(&json!([1, fraction(0.5)]), &json!([1, fraction(0.75)])), Some(0.25));
        assert_eq!(distance(&json!([1, 2]), &json!([1])), None);
        assert_eq!(distance(&fraction(f64::NAN), &fraction(0.5)), Some(f64::INFINITY));
        let array = |text| json!({"array": text, "shape": [1, 3], "kind": "u1"});
        assert_eq!(distance(&array("AQID"), &array("AQIF")), Some(2.0));
    }

    #[test]
    fn a_line_is_compared_by_the_rule_of_its_function() {
        let verdict = |line: serde_json::Value| compare(&line.to_string()).map(|found| found.verdict);
        // The median of 1 and 4 is 2.5. Nothing is allowed there, not even the last bit.
        let median =
            |answer: f64| json!({"function": "median", "arguments": {"values": {"array": "AAAAAAAA8D8AAAAAAAAQQA==", "shape": [2], "kind": "f8"}}, "answer": fraction(answer)});
        assert_eq!(verdict(median(2.5)), Ok("equal"));
        assert_eq!(verdict(median(2.5000000000000004)), Ok("different"));
        // A single pixel stays as it is at any size; one step off is allowed, two are not.
        let resized = |value: &str| {
            let one = |array: &str| json!({"array": array, "shape": [1, 1], "kind": "u1"});
            json!({"function": "resized", "arguments": {"pixels": one("Bw=="), "height": 1, "width": 1}, "answer": one(value)})
        };
        assert_eq!([resized("Bw=="), resized("CA=="), resized("CQ==")].map(verdict), [Ok("equal"), Ok("allowed"), Ok("different")]);
        assert_eq!(verdict(json!({"function": "unknown", "arguments": {}, "answer": 1})), Ok("not asked"));
        assert!(verdict(json!({"function": "median"})).is_err());
    }
}
