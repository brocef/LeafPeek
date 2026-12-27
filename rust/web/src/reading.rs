//! From a picture's bytes to the answer as text.

use picture::{LetterSet, Pixels};
use reader::analysis::{ALL, PANELS};
use reader::panels::Panel;
use reader::{Asked, Kept, analyse_in_steps};
use serde_json::{Map, Value, json};

/// How the bytes of a picture follow each other.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Form {
    /// Blue, green, red: as OpenCV has them.
    Bgr,
    /// Red, green, blue and opacity: as a canvas gives them. Opacity is left out.
    Rgba,
}

/// How a picture is to be read.
#[derive(Debug, Clone, Copy)]
pub struct How {
    pub browser: bool,
    pub letters: LetterSet,
    /// Whether answers are remembered from one picture to the next.
    pub remember: bool,
}

/// The panels of these names, in their order; without names those of a book that names none: the status bar and the NPC shop.
pub fn panels_named(names: Option<&[String]>) -> Result<Vec<&'static dyn Panel>, String> {
    let Some(names) = names else { return Ok(PANELS.to_vec()) };
    names.iter().map(|name| ALL.iter().copied().find(|panel| panel.name() == name).ok_or_else(|| format!("Rust has no panel {name:?}"))).collect()
}

/// Reads pictures that follow each other, and remembers answers if it is told to.
pub struct Reader {
    kept: Kept,
    /// What to look for in them.
    pub panels: Vec<&'static dyn Panel>,
}

impl Default for Reader {
    fn default() -> Self {
        Self { kept: Kept::default(), panels: PANELS.to_vec() }
    }
}

impl Reader {
    /// Forgets the answers of earlier pictures.
    pub fn forget(&mut self) {
        self.kept = Kept::default();
    }

    /// The answer as JSON: that of an answer book, and beside it `"took"`, the milliseconds of each step by the clock `now`. The first step,
    /// `"pixels"`, puts the bytes into the reader's order. `{"failed": why}` when the bytes are no picture of this size.
    pub fn read(&self, bytes: &[u8], (height, width): (usize, usize), form: Option<Form>, how: How, now: &dyn Fn() -> f64) -> String {
        let mut took = Map::new();
        let mut last = now();
        let mut done = |step: &'static str| {
            let time = now();
            took.insert(step.to_string(), json!(time - last));
            last = time;
        };
        let Some(pixels) = form.and_then(|form| pixels(bytes, height, width, form)) else {
            return json!({"failed": "the bytes do not fit the picture's size"}).to_string();
        };
        done("pixels");
        let asked = Asked { browser: how.browser, letters: how.letters, kept: how.remember.then_some(&self.kept), panels: &self.panels };
        let analysis = analyse_in_steps(&pixels, &asked, &mut done);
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
    use picture::{LetterSet, Pixels};

    use super::{Form, How, Reader, panels_named, pixels};

    #[test]
    fn both_orders_give_the_same_pixels() {
        let expected = Pixels::new(1, 2, vec![[3, 2, 1], [6, 5, 4]]);
        assert_eq!(pixels(&[1, 2, 3, 255, 4, 5, 6, 0], 1, 2, Form::Rgba), expected);
        assert_eq!(pixels(&[3, 2, 1, 6, 5, 4], 1, 2, Form::Bgr), expected);
        assert_eq!((pixels(&[0; 7], 1, 2, Form::Bgr), pixels(&[0; 8], 2, 2, Form::Rgba)), (None, None));
    }

    #[test]
    fn panels_are_found_by_their_names() {
        let names = |given: Option<&[&str]>| {
            let given: Option<Vec<String>> = given.map(|names| names.iter().map(|name| (*name).to_string()).collect());
            panels_named(given.as_deref()).map(|panels| panels.iter().map(|panel| panel.name()).collect::<Vec<_>>())
        };
        assert_eq!(names(None), Ok(vec!["status_bar", "shop"]));
        assert_eq!(names(Some(&["shop"])), Ok(vec!["shop"]));
        assert!(names(Some(&["no such"])).is_err());
    }

    #[test]
    fn bytes_that_are_no_picture_are_said_to_be_none() {
        for form in [None, Some(Form::Rgba)] {
            let how = How { browser: false, letters: LetterSet::Crossover, remember: true };
            assert!(Reader::default().read(&[0; 6], (1, 2), form, how, &|| 0.0).contains("failed"));
        }
    }
}
