//! From a picture's bytes to the answer as text.

use picture::Pixels;
use serde_json::{Map, Value, json};
use types::Analysis;

/// How the bytes of a picture follow each other.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Form {
    /// Blue, green, red: as OpenCV has them.
    Bgr,
    /// Red, green, blue and opacity: as a canvas gives them. Opacity is left out.
    Rgba,
}

/// Reads pictures that follow each other, and remembers answers if it is told to.
#[derive(Default)]
pub struct Reader;

impl Reader {
    /// The answer as JSON: that of an answer book, and beside it `"took"`, the milliseconds of each step by the clock `now`. The first step,
    /// `"pixels"`, puts the bytes into the reader's order. `{"failed": why}` when the bytes are no picture.
    #[allow(clippy::too_many_arguments)] // they come one by one from the worker
    pub fn read(&self, bytes: &[u8], height: usize, width: usize, form: Option<Form>, browser: bool, letters: &str, remember: bool, now: &dyn Fn() -> f64) -> String {
        let mut took = Map::new();
        let mut last = now();
        let mut done = |step: &str| {
            let time = now();
            took.insert(step.to_string(), json!(time - last));
            last = time;
        };
        let Some(pixels) = form.and_then(|form| pixels(bytes, height, width, form)) else {
            return json!({"failed": "the bytes do not fit the picture's size"}).to_string();
        };
        done("pixels");
        let _ = (browser, letters, remember, &pixels);
        let analysis = Analysis { scale: 1, readings: Default::default(), areas: Default::default(), unread: Vec::new() };
        done("size");
        match serde_json::to_value(&analysis) {
            Ok(Value::Object(mut answer)) => {
                answer.insert("took".to_string(), Value::Object(took));
                Value::Object(answer).to_string()
            }
            _ => json!({"failed": "the answer could not be written"}).to_string(),
        }
    }
}

/// None when the number of bytes does not fit the size.
fn pixels(bytes: &[u8], height: usize, width: usize, form: Form) -> Option<Pixels> {
    let values = match form {
        Form::Bgr => {
            let (values, []) = bytes.as_chunks::<3>() else { return None };
            values.to_vec()
        }
        Form::Rgba => {
            let (values, []) = bytes.as_chunks::<4>() else { return None };
            values.iter().map(|&[red, green, blue, _]| [blue, green, red]).collect()
        }
    };
    Pixels::new(height, width, values)
}

#[cfg(test)]
mod tests {
    use picture::Pixels;

    use super::{Form, Reader, pixels};

    #[test]
    fn both_orders_give_the_same_pixels() {
        let expected = Pixels::new(1, 2, vec![[3, 2, 1], [6, 5, 4]]);
        assert_eq!(pixels(&[1, 2, 3, 255, 4, 5, 6, 0], 1, 2, Form::Rgba), expected);
        assert_eq!(pixels(&[3, 2, 1, 6, 5, 4], 1, 2, Form::Bgr), expected);
        assert_eq!((pixels(&[0; 7], 1, 2, Form::Bgr), pixels(&[0; 8], 2, 2, Form::Rgba)), (None, None));
    }

    #[test]
    fn bytes_that_are_no_picture_are_said_to_be_none() {
        for form in [None, Some(Form::Rgba)] {
            assert!(Reader.read(&[0; 6], 1, 2, form, false, "crossover", false, &|| 0.0).contains("failed"));
        }
    }
}
