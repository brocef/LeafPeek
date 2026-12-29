//! Compares the overlay's part of the package `windows` with what Python gave: the book `rust/books/windows.jsonl.gz`, which `tools/answers_windows.py`
//! writes. What GDI measures and draws is compared only under the version of Windows that the book was written on.

use std::cell::Cell;
use std::path::Path;
use std::rc::Rc;

use leafpeek_windows::mouse::{button_at, meaning, scroll_at, steps};
use leafpeek_windows::paint::{Clip, Cover, Font, Letters, Painter, compare as compared, overhang};
use leafpeek_windows::stacking::{Above, Move, moved, walk};
use serde_json::{Value, json};
use system::{Rect, Shape};
use web::proof::arrays::fraction;

#[cfg(windows)]
use crate::mac::face;
use crate::mac::{Found, compare_with, list, number_of, perhaps, shapes, text_of, whole};

/// The width and the ink of a text worked out from it, as `measure` and `coverage` in the tool.
struct Made;

impl Letters for Made {
    fn measure(&mut self, text: &str, font: Font, size: i32) -> (i32, i32) {
        let font = font.at_size(size);
        let width = |letter: char| (letter as i32 * 7 + font.weight / 100 + font.name().chars().count() as i32) % size + 1;
        (text.chars().map(width).sum(), size + size / 4)
    }

    fn cover(&mut self, text: &str, font: Font, size: i32) -> Rc<Cover> {
        let (width, height) = self.measure(text, font, size);
        let (width, letters) = (width + 2 * overhang(size), text.chars().count() as i32);
        let values = (0..height).flat_map(|row| (0..width).map(move |column| ((column * 37 + row * 11 + letters * 5 + size) % 256) as u8)).collect();
        Rc::new(Cover { width: width as usize, values })
    }
}

/// Compares the whole book, prints the counts for each function, and says whether nothing differs.
pub fn compare(file: &Path, show: bool) -> Result<bool, String> {
    let spared = Rc::new(Cell::new(0_usize));
    let counts = spared.clone();
    let equal = compare_with(file, show, |head| {
        let same_windows = text_of(head, "windows").is_some_and(here);
        move |function, line| {
            let (given, python) = (line.get("arguments")?, line.get("answer")?);
            let of_gdi = function == "text_widths" || text_of(given, "letters") == Some("gdi");
            if of_gdi && !same_windows {
                return Some(Found::Elsewhere);
            }
            let rust = if of_gdi { by_gdi(function, given)? } else { answer(function, given)? };
            // Rust leaves both windows where Python put them on top once more, on purpose. The answer has to be so in just the cases of `lies_right`
            let expected = if function == "moved" && *python == json!("Topmost") && lies_right(given)? {
                counts.set(counts.get() + 1);
                json!("Stay")
            } else {
                python.clone()
            };
            Some(if rust == expected { Found::Equal } else { Found::Different(rust) })
        }
    })?;
    println!("moved: in {} of them Rust leaves the windows where Python puts them on top again, on purpose; {LIE_RIGHT} are expected", spared.get());
    Ok(equal && spared.get() == LIE_RIGHT)
}

/// In so many cases of the book Python puts both windows on top although they lie right.
const LIE_RIGHT: usize = 417;

/// Whether the overlay's windows (1 is the drawing, 2 the controls) lie right over a game that nothing covers. Written from the design (docs/design.md, section
/// 5.3a) and apart from `moved`, so that a mistake there is not made here too: by places in the list and by whole pixels.
fn lies_right(given: &Value) -> Option<bool> {
    let is = |window: &Value, name: &str| window.get(name).and_then(Value::as_bool) == Some(true);
    let windows = given.get("above")?.as_array()?;
    let place = |handle: i64| windows.iter().position(|window| window.get("handle").and_then(Value::as_i64) == Some(handle) && is(window, "topmost"));
    let (Some(drawing), Some(controls)) = (place(1), place(2)) else { return Some(false) };
    if windows.iter().any(|window| is(window, "overlay")) {
        return Some(false); // Python has a rule of its own there, which Rust follows
    }
    let pixels = |rect: &Value, from: &str, size: &str| Some(number_of(rect, from)? as i64..(number_of(rect, from)? + number_of(rect, size)?) as i64);
    let game = given.get("game")?;
    let (columns, rows) = (pixels(game, "x", "width")?, pixels(game, "y", "height")?);
    let over_the_game = |window: &Value| {
        let Some(rect) = window.get("rect").filter(|rect| !rect.is_null()) else { return true };
        let (Some(wide), Some(high)) = (pixels(rect, "x", "width"), pixels(rect, "y", "height")) else { return true };
        wide.into_iter().any(|column| columns.contains(&column)) && high.into_iter().any(|row| rows.contains(&row))
    };
    let seen = |window: &Value| is(window, "visible") && !["own", "minimized", "cloaked"].iter().any(|name| is(window, name));
    Some(drawing < controls && !windows.iter().skip(drawing + 1).any(|window| seen(window) && over_the_game(window)))
}

/// Whether this is that version of Windows, such as "10.0.26300".
fn here(version: &str) -> bool {
    #[cfg(windows)]
    return leafpeek_windows::details::version() == version;
    #[cfg(not(windows))]
    {
        let _ = version;
        false
    }
}

#[cfg(windows)]
fn by_gdi(function: &str, given: &Value) -> Option<Value> {
    let mut letters = leafpeek_windows::letters::GdiLetters::new().ok()?;
    if function == "drawn" {
        return drawn(given, &mut letters);
    }
    let texts = list(given, "texts", |asked| {
        let [text, face_name, weight, size] = asked.as_array()?.as_slice() else { return None };
        let size = leafpeek_windows::paint::font_pixels(web::proof::arrays::number(size)?, 1.0);
        Some((text.as_str()?.to_owned(), Font::of(face(face_name)?, weight.as_u64()?.try_into().ok()?), size))
    })?;
    Some(texts.iter().map(|(text, font, size)| fraction(f64::from(letters.measure(text, *font, *size).0))).collect())
}

#[cfg(not(windows))]
fn by_gdi(_function: &str, _given: &Value) -> Option<Value> {
    None
}

struct Sheet {
    pixels: Vec<[u8; 4]>,
    width: i32,
    height: i32,
    scale: f64,
}

impl Sheet {
    fn new(given: &Value) -> Option<Self> {
        let size: Vec<i32> = list(given, "size", |side| side.as_i64()?.try_into().ok())?;
        let [width, height] = size.as_slice() else { return None };
        // Not clear at first: what is painted anew has to be cleared
        Some(Self { pixels: vec![[7; 4]; (width * height) as usize], width: *width, height: *height, scale: number_of(given, "scale")? })
    }

    fn whole(&self) -> Clip {
        Clip::new(0, 0, self.width, self.height)
    }

    fn paint(&mut self, kind: &str, shapes: &[Shape], area: Clip, letters: &mut dyn Letters) {
        let mut painter = Painter { pixels: &mut self.pixels, width: self.width, height: self.height, scale: self.scale, letters };
        match kind {
            "drawing" => painter.drawing(shapes, area),
            _ => painter.controls(shapes, area, kind == "dragging"),
        }
    }

    fn checksum(&self) -> String {
        python::sha256::of(self.pixels.as_flattened())
    }
}

fn drawn(given: &Value, letters: &mut dyn Letters) -> Option<Value> {
    let mut sheet = Sheet::new(given)?;
    sheet.paint(text_of(given, "kind")?, &shapes(given.get("shapes")?)?, sheet.whole(), letters);
    Some(json!(sheet.checksum()))
}

/// A second drawing into the picture of the first.
fn again(given: &Value) -> Option<Value> {
    let (kind, before, after) = (text_of(given, "kind")?, shapes(given.get("before")?)?, shapes(given.get("after")?)?);
    let mut sheet = Sheet::new(given)?;
    sheet.paint(kind, &before, sheet.whole(), &mut Made);
    let (_, kept) = compared(&[], &[], &before, sheet.scale, &mut Made);
    let (changed, rects) = compared(&before, &kept, &after, sheet.scale, &mut Made);
    if let Some(changed) = changed {
        sheet.paint(kind, &after, changed, &mut Made);
    }
    let clip = |clip: Option<Clip>| clip.map(|clip| [clip.left, clip.top, clip.right, clip.bottom]);
    Some(json!({"changed": clip(changed), "rects": rects.into_iter().map(clip).collect::<Vec<_>>(), "picture": sheet.checksum()}))
}

/// What `at` finds at each point of the case.
fn at_points(given: &Value, at: impl Fn(&[Shape], i32, i32, f64) -> Value) -> Option<Value> {
    let (shapes, scale) = (shapes(given.get("shapes")?)?, number_of(given, "scale")?);
    let points: Vec<[i32; 2]> = serde_json::from_value(given.get("points")?.clone()).ok()?;
    Some(points.iter().map(|&[x, y]| at(&shapes, x, y, scale)).collect())
}

fn rect(value: &Value) -> Option<Rect> {
    Some(Rect { x: number_of(value, "x")?, y: number_of(value, "y")?, width: number_of(value, "width")?, height: number_of(value, "height")? })
}

fn above(value: &Value) -> Option<Above> {
    let is = |name: &str| value.get(name)?.as_bool();
    Some(Above {
        handle: whole(value, "handle")?,
        own: is("own")?,
        overlay: is("overlay")?,
        visible: is("visible")?,
        minimized: is("minimized")?,
        cloaked: is("cloaked")?,
        click_through: is("click_through")?,
        topmost: is("topmost")?,
        rect: perhaps(value, "rect", rect)?,
    })
}

fn answer(function: &str, given: &Value) -> Option<Value> {
    Some(match function {
        "drawn" => drawn(given, &mut Made)?,
        "again" => again(given)?,
        "meaning" => json!(format!("{:?}", meaning(whole(given, "message")?, whole(given, "keys")?, given.get("dragging")?.as_bool()?))),
        "steps" => fraction(steps(whole(given, "word")?)),
        "buttons_at" => at_points(given, |shapes, x, y, scale| json!(button_at(shapes, x, y, scale).map(|button| (fraction(button.x), fraction(button.y), &button.text))))?,
        "scrolls_at" => at_points(given, |shapes, x, y, scale| json!(scroll_at(shapes, x, y, scale).map(|area| (fraction(area.x), fraction(area.y)))))?,
        "moved" => match moved(&list(given, "above", above)?, &rect(given.get("game")?)?, given.get("topmost")?.as_bool()?, 1, 2) {
            Move::Stay => json!("Stay"),
            Move::Topmost => json!("Topmost"),
            Move::Beneath(other) => json!({"Beneath": other}),
            Move::BeneathThenOrdinary(other) => json!({"BeneathThenOrdinary": other}),
        },
        "walk" => {
            let chain: Vec<isize> = serde_json::from_value(given.get("chain")?.clone()).ok()?;
            let there = given.get("there")?.as_bool()?;
            // As a dictionary in Python: of a window that stands twice in the chain, the last one's follower counts
            let step = |from: isize| chain.windows(2).rev().find_map(|pair| if let [one, next] = pair { (*one == from).then_some(*next) } else { None });
            json!(walk(1, step, |_| there))
        }
        _ => return None,
    })
}
