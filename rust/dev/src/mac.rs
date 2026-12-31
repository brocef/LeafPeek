//! Compares the package `mac`, and what of `system` it stands on, with what Python gave: the book `rust/books/mac.jsonl`, which `tools/answers_mac.py`
//! writes. What macOS draws and measures is compared on a Mac alone, and letters only under the macOS that the book was written on.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;

use mac_dev::choose::{self, WindowInfo};
use mac_dev::grab::{self, Asks, Screen, Shot};
use mac_dev::titled::Titled;
use picture::Pixels;
use serde_json::{Value, json};
use system::{
    Action, Button, CaptureFailure, CaptureReason, Colour, Dialog, Dot, Face, GameWindow, Line, Outline, Picture, Place, Rect, RoundedBox, ScrollArea, Shape, Size, Text, Wheel,
    WindowFinder,
};
use web::proof::arrays::{Array, fraction, number};

use crate::book;

/// What became of a case.
pub enum Found {
    Equal,
    /// Rust's answer.
    Different(Value),
    /// It can be compared on another computer only.
    Elsewhere,
}

#[derive(Default)]
struct Counts {
    equal: usize,
    elsewhere: usize,
    different: Vec<usize>,
}

/// Compares the whole book, prints the counts for each function, and says whether nothing differs.
pub fn compare(file: &Path, show: bool) -> Result<bool, String> {
    compare_with(file, show, |head| {
        let same_macos = text_of(head, "macos").is_some_and(here);
        move |function, line| case(function, line, same_macos)
    })
}

/// The same for any book of this form. `with` is given the book's first line, and gives what answers a case; that gives None for one that it cannot read.
pub fn compare_with<C: Fn(&str, &Value) -> Option<Found>>(file: &Path, show: bool, with: impl FnOnce(&Value) -> C) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let head: Value = text.lines().next().and_then(|line| serde_json::from_str(line).ok()).ok_or("the book has no first line")?;
    let case = with(&head);
    let mut functions: BTreeMap<String, Counts> = BTreeMap::new();
    for (at, line) in (1..).zip(book::lines(file, "functions")?.iter()) {
        let line: Value = serde_json::from_str(line).map_err(|error| format!("case {at}: {error}"))?;
        let function = text_of(&line, "function").ok_or(format!("case {at} names no function"))?;
        let found = case(function, &line).ok_or(format!("case {at}, {function}: Rust does not know the function, or an argument is missing"))?;
        let counts = functions.entry(function.to_owned()).or_default();
        match found {
            Found::Equal => counts.equal += 1,
            Found::Elsewhere => counts.elsewhere += 1,
            Found::Different(rust) => {
                counts.different.push(at);
                if show {
                    println!("case {at}, {function}: {}\n  Python {}\n  Rust   {rust}", line.get("arguments").unwrap_or(&Value::Null), line.get("answer").unwrap_or(&Value::Null));
                }
            }
        }
    }
    for (name, counts) in &functions {
        let elsewhere = if counts.elsewhere > 0 { format!(", {} not compared here", counts.elsewhere) } else { String::new() };
        println!("{name}: {} equal{elsewhere}", counts.equal);
        if !counts.different.is_empty() {
            println!("  DIFFERENT: {}", book::first_ten(counts.different.iter()));
        }
    }
    Ok(functions.values().any(|counts| counts.equal > 0) && functions.values().all(|counts| counts.different.is_empty()))
}

/// Whether this is a Mac with this version of macOS.
fn here(version: &str) -> bool {
    #[cfg(unix)]
    return mac_dev::posix::system_details().starts_with(&format!("macOS {version} ("));
    #[cfg(not(unix))]
    {
        let _ = version;
        false
    }
}

fn case(function: &str, line: &Value, same_macos: bool) -> Option<Found> {
    let (given, python) = (line.get("arguments")?, line.get("answer")?);
    let rust = match function {
        "drawn" if !cfg!(target_os = "macos") || !same_macos && has_text(given) => return Some(Found::Elsewhere),
        "text_widths" if !same_macos => return Some(Found::Elsewhere),
        _ => answer(function, given)?,
    };
    Some(if rust == *python { Found::Equal } else { Found::Different(rust) })
}

pub fn text_of<'a>(value: &'a Value, name: &str) -> Option<&'a str> {
    value.get(name)?.as_str()
}

pub fn number_of(value: &Value, name: &str) -> Option<f64> {
    number(value.get(name)?)
}

pub fn whole<T: TryFrom<u64>>(value: &Value, name: &str) -> Option<T> {
    value.get(name)?.as_u64()?.try_into().ok()
}

pub fn list<T>(value: &Value, name: &str, read: impl Fn(&Value) -> Option<T>) -> Option<Vec<T>> {
    value.get(name)?.as_array()?.iter().map(read).collect()
}

/// None, or what `read` makes of it.
pub fn perhaps<T>(value: &Value, name: &str, read: impl Fn(&Value) -> Option<T>) -> Option<Option<T>> {
    match value.get(name)? {
        Value::Null => Some(None),
        value => read(value).map(Some),
    }
}

/// A rectangle as Python has it: in macOS' names, or as x, y, width and height.
fn bounds(value: &Value) -> Option<Rect> {
    Some(Rect { x: number_of(value, "X")?, y: number_of(value, "Y")?, width: number_of(value, "Width")?, height: number_of(value, "Height")? })
}

fn rect(value: &Value) -> Option<Rect> {
    let [x, y, width, height] = value.as_array()?.iter().map(number).collect::<Option<Vec<_>>>()?.try_into().ok()?;
    Some(Rect { x, y, width, height })
}

/// A field of the book is left out where macOS gives none.
fn info(value: &Value) -> Option<WindowInfo> {
    let whole = |name: &str| value.get(name).and_then(Value::as_i64);
    let text = |name: &str| text_of(value, name).map(str::to_owned);
    Some(WindowInfo {
        number: whole("kCGWindowNumber"),
        owner: text("kCGWindowOwnerName"),
        process: whole("kCGWindowOwnerPID"),
        layer: whole("kCGWindowLayer"),
        alpha: number_of(value, "kCGWindowAlpha"),
        on_screen: value.get("kCGWindowIsOnscreen").and_then(Value::as_bool).unwrap_or(false),
        bounds: value.get("kCGWindowBounds").and_then(bounds),
    })
}

/// The list of windows that a case makes up, and what macOS would say of a title: the players' finder reads none, so the developers' finder is asked.
struct Listed(Vec<WindowInfo>);

impl WindowFinder for Listed {
    fn find_game_window(&self) -> std::io::Result<Option<GameWindow>> {
        Ok(choose::choose(&self.0))
    }

    fn refresh(&self, window: &GameWindow) -> std::io::Result<Option<GameWindow>> {
        Ok(self.0.iter().filter_map(choose::window_from_info).find(|one| one.id == window.id))
    }

    fn backing_scale(&self, _window: &GameWindow) -> Option<f64> {
        None
    }
}

fn finder(entries: &[&Value]) -> Option<Titled<Listed, impl Fn(u64) -> Option<String> + Send + Sync + use<>>> {
    let titles: Vec<(u64, String)> = entries.iter().filter_map(|entry| Some((whole(entry, "kCGWindowNumber")?, text_of(entry, "kCGWindowName")?.to_owned()))).collect();
    let title = move |id| titles.iter().find(|(number, _)| *number == id).map(|(_, title)| title.clone());
    Some(Titled { plain: Listed(entries.iter().map(|entry| info(entry)).collect::<Option<_>>()?), title })
}

fn game_window(value: &Value) -> Option<GameWindow> {
    let place = value.get("screen")?;
    let screen = Rect { x: number_of(place, "x")?, y: number_of(place, "y")?, width: number_of(place, "width")?, height: number_of(place, "height")? };
    let size = value.get("drawing")?;
    let drawing = Size { width: whole(size, "width")?, height: whole(size, "height")? };
    Some(GameWindow { id: whole(value, "id")?, owner: text_of(value, "owner")?.to_owned(), title: text_of(value, "title")?.to_owned(), screen, drawing, frame: None })
}

/// Python gives whole numbers for what was rounded, so numbers without a fraction are compared as such.
fn written_window(window: &GameWindow) -> Value {
    let place = |place: &Rect, size: fn(f64) -> Value| json!({"x": fraction(place.x), "y": fraction(place.y), "width": size(place.width), "height": size(place.height)});
    json!({
        "id": window.id, "owner": window.owner, "title": window.title, "screen": place(&window.screen, |side| json!(side as i64)),
        "drawing": {"width": window.drawing.width, "height": window.drawing.height}, "frame": window.frame.as_ref().map(|frame| place(frame, fraction)),
    })
}

/// `((x, y, width, height), scale)`.
fn screen(value: &Value) -> Option<Screen> {
    let [place, scale] = value.as_array()?.as_slice() else { return None };
    Some(Screen { place: rect(place)?, scale: scale.as_u64()? as usize })
}

fn colour(value: &Value) -> Option<Colour> {
    value.as_str()?.parse().ok()
}

pub fn face(value: &Value) -> Option<Face> {
    Face::ALL.iter().copied().find(|face| Some(face.name()) == value.as_str())
}

pub fn shapes(value: &Value) -> Option<Vec<Shape>> {
    value.as_array()?.iter().map(shape).collect()
}

fn pixels(value: &Value) -> Option<Arc<Pixels<4>>> {
    Some(Arc::new(Array::of(value)?.pixels()?))
}

/// A shape as `shape_of` in `tools/answers_mac.py` writes it.
fn shape(value: &Value) -> Option<Shape> {
    let n = |name: &str| number_of(value, name);
    let owned = |name: &str| text_of(value, name).map(str::to_owned);
    Some(match text_of(value, "shape")? {
        "Box" => Outline {
            colour: colour(value.get("colour")?)?,
            thickness: perhaps(value, "thickness", number)?,
            dash: n("dash")?,
            opacity: n("opacity")?,
            ..Outline::new(n("x")?, n("y")?, n("width")?, n("height")?)
        }
        .into(),
        "Line" => Line {
            colour: colour(value.get("colour")?)?,
            thickness: perhaps(value, "thickness", number)?,
            dash: n("dash")?,
            opacity: n("opacity")?,
            ..Line::new(n("x1")?, n("y1")?, n("x2")?, n("y2")?)
        }
        .into(),
        "Text" => Text {
            colour: colour(value.get("colour")?)?,
            size: n("size")?,
            right: value.get("right")?.as_bool()?,
            background: perhaps(value, "background", colour)?,
            face: face(value.get("face")?)?,
            weight: whole(value, "weight")?,
            backed: value.get("backed")?.as_bool()?,
            line: n("line")?,
            opacity: n("opacity")?,
            ..Text::new(n("x")?, n("y")?, owned("text")?)
        }
        .into(),
        "RoundedBox" => RoundedBox {
            fill: perhaps(value, "fill", colour)?,
            opacity: n("opacity")?,
            large: n("large")?,
            small: n("small")?,
            border: perhaps(value, "border", colour)?,
            border_width: n("border_width")?,
            border_opacity: n("border_opacity")?,
            ..RoundedBox::new(n("x")?, n("y")?, n("width")?, n("height")?)
        }
        .into(),
        "Dot" => Dot {
            fill: perhaps(value, "fill", colour)?,
            opacity: n("opacity")?,
            ring: perhaps(value, "ring", colour)?,
            ring_width: n("ring_width")?,
            ..Dot::new(n("x")?, n("y")?, n("diameter")?)
        }
        .into(),
        "Picture" => Picture { opacity: n("opacity")?, ..Picture::new(n("x")?, n("y")?, n("width")?, n("height")?, pixels(value.get("pixels")?)?) }.into(),
        "Button" => Button {
            size: n("size")?,
            detail: owned("detail")?,
            face: face(value.get("face")?)?,
            weight: whole(value, "weight")?,
            drawn: shapes(value.get("drawn")?)?,
            ..Button::new(n("x")?, n("y")?, n("width")?, n("height")?, owned("text")?, Action::Nothing)
        }
        .into(),
        "Dialog" => {
            Dialog { framed: value.get("framed")?.as_bool()?, ..Dialog::new(n("x")?, n("y")?, n("width")?, n("height")?, value.get("contents").map_or(Some(Vec::new()), shapes)?) }
                .into()
        }
        "ScrollArea" => ScrollArea { x: n("x")?, y: n("y")?, width: n("width")?, height: n("height")?, wheel: Wheel { card: String::new(), most: 0 } }.into(),
        _ => return None,
    })
}

/// A shape at the same place, with everything else as it is when nothing is given.
fn with_defaults(shape: &Shape) -> Shape {
    match shape {
        Shape::Outline(one) => Outline::new(one.x, one.y, one.width, one.height).into(),
        Shape::Line(one) => Line::new(one.x1, one.y1, one.x2, one.y2).into(),
        Shape::Text(one) => Text::new(one.x, one.y, one.text.clone()).into(),
        Shape::RoundedBox(one) => RoundedBox::new(one.x, one.y, one.width, one.height).into(),
        Shape::Dot(one) => Dot::new(one.x, one.y, one.diameter).into(),
        Shape::Picture(one) => Picture::new(one.x, one.y, one.width, one.height, one.pixels.clone()).into(),
        Shape::Button(one) => Button::new(one.x, one.y, one.width, one.height, one.text.clone(), one.action.clone()).into(),
        Shape::Dialog(one) => Dialog::new(one.x, one.y, one.width, one.height, Vec::new()).into(),
        Shape::ScrollArea(_) => shape.clone(),
    }
}

/// Whether letters are drawn.
fn has_text(value: &Value) -> bool {
    match value {
        Value::Object(fields) => matches!(fields.get("shape").and_then(Value::as_str), Some("Text" | "Button")) || fields.values().any(has_text),
        Value::Array(items) => items.iter().any(has_text),
        _ => false,
    }
}

/// A made-up macOS that gives what the case says, and keeps how large a picture was asked for.
struct MadeUp {
    permitted: bool,
    info: Option<WindowInfo>,
    screens: Vec<Screen>,
    /// The bytes of the picture that it gives, with its height and width; or what went wrong.
    shot: Result<(Vec<u8>, usize, usize), String>,
    asked: std::cell::RefCell<Vec<usize>>,
}

impl Asks for MadeUp {
    fn permitted(&self) -> bool {
        self.permitted
    }

    fn window(&self, _id: u64) -> Option<WindowInfo> {
        self.info.clone()
    }

    fn screens(&self) -> Vec<Screen> {
        self.screens.clone()
    }

    fn shot(&self, _id: u64, width: usize, height: usize, _timeout: Duration) -> Result<Shot, CaptureFailure> {
        self.asked.borrow_mut().extend([width, height]);
        let (bytes, height, width) = self.shot.clone().map_err(|why| CaptureFailure::new(CaptureReason::Failed, why))?;
        Ok(made_shot(bytes, height, width))
    }
}

/// A picture as macOS gives it, of blue, green, red and one more byte for each pixel.
fn made_shot(bytes: Vec<u8>, height: usize, width: usize) -> Shot {
    Shot { bytes: Box::new(bytes), height, width, bytes_per_row: 4 * width, bits_per_pixel: 32, arranged: 0x2002, time: 0.0 }
}

fn grabbed(given: &Value) -> Option<Value> {
    let shot = match given.get("shot")? {
        Value::Null => Err(text_of(given, "error").unwrap_or("None").to_owned()),
        size => {
            let [height, width] = size.as_array()?.iter().map(|side| side.as_u64().map(|side| side as usize)).collect::<Option<Vec<_>>>()?.try_into().ok()?;
            Ok((Array::of(given.get("picture")?)?.bytes, height, width))
        }
    };
    let macos = MadeUp {
        permitted: given.get("permitted")?.as_bool()?,
        info: perhaps(given, "info", info)?,
        screens: list(given, "screens", screen)?,
        shot,
        asked: std::cell::RefCell::default(),
    };
    let window = GameWindow {
        id: 5,
        owner: String::new(),
        title: String::new(),
        screen: Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 },
        drawing: Size { width: 1, height: 1 },
        frame: None,
    };
    let found = grab::grab(&macos, &window, Duration::from_secs(1));
    let asked = macos.asked.borrow();
    Some(match found {
        Ok(frame) => json!({"reason": null, "detail": "", "asked": *asked, "pixels": Array::from_pixels(frame.pixels()).written(), "window": written_window(frame.window())}),
        Err(failure) => json!({"reason": failure.reason.word(), "detail": failure.detail, "asked": *asked, "pixels": null, "window": null}),
    })
}

/// What Rust gives, in the book's form.
fn answer(function: &str, given: &Value) -> Option<Value> {
    Some(match function {
        "choose" => {
            let entries: Vec<&Value> = given.get("infos")?.as_array()?.iter().collect();
            json!(finder(&entries)?.find_game_window().ok()?.as_ref().map(written_window))
        }
        "window_from_info" => {
            let entry = given.get("info")?;
            let plain = choose::window_from_info(&info(entry)?);
            let titled = plain.map(|window| finder(&[entry])?.refresh(&window).ok()?);
            json!(titled.flatten().as_ref().map(written_window))
        }
        "is_covered" => json!(choose::is_covered(&info(given.get("game")?)?, &list(given, "above", info)?, given.get("own")?.as_i64()?)),
        "backing_scale" => {
            let screens = list(given, "screens", |screen| {
                let [place @ .., scale] = screen.as_array()?.as_slice() else { return None };
                Some((rect(&json!(place))?, number(scale)?))
            })?;
            json!(choose::backing_scale(&game_window(given.get("window")?)?, &screens).map(fraction))
        }
        "canvas_scale" => fraction(system::canvas_scale(&game_window(given.get("window")?)?)),
        "reason_without_capture" => {
            let screens = list(given, "screens", |place| Some(Screen { place: rect(place)?, scale: 1 }))?;
            // Python's `written` gives the name of an enum's member, which is the word in capitals.
            json!(grab::reason_without_capture(perhaps(given, "info", info)?.as_ref(), &screens).map(|reason| reason.word().to_uppercase()))
        }
        "scale_at" => json!(grab::scale_at(bounds(given.get("bounds")?)?, &list(given, "screens", screen)?)),
        "game_pixels" => {
            let pixels: Pixels = Array::of(given.get("pixels")?)?.pixels()?;
            let bytes = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [blue, green, red, 255]).collect();
            let shot = made_shot(bytes, pixels.height(), pixels.width());
            Array::from_pixels(&shot.taken().ok()?.game_pixels(whole(given, "scale")?).pixels()).written()
        }
        "cgimage_to_bgr" => {
            let shot = Shot {
                bytes: Box::new(Array::of(given.get("bytes")?)?.bytes),
                height: whole(given, "height")?,
                width: whole(given, "width")?,
                bytes_per_row: whole(given, "bytes_per_row")?,
                bits_per_pixel: whole(given, "bits_per_pixel")?,
                arranged: whole(given, "arranged")?,
                time: 0.0,
            };
            shot.taken().map_or_else(|why| json!({"error": why}), |taken| Array::from_pixels(&taken.pixels()).written())
        }
        "grab" => grabbed(given)?,
        "open_command" => {
            let place = Place::ALL.into_iter().find(|place| Some(place.word()) == text_of(given, "kind"))?;
            json!(mac_dev::opener::command(place, text_of(given, "where")?))
        }
        "command_line" => {
            let system = match text_of(given, "system")? {
                "Darwin" => system::System::Mac,
                "Windows" => system::System::Windows,
                _ => system::System::Other,
            };
            let pairs: Vec<(String, String)> = serde_json::from_value(given.get("variables")?.clone()).ok()?;
            let words: Vec<&str> = given.get("words")?.as_array()?.iter().map(Value::as_str).collect::<Option<_>>()?;
            json!(system::command_line(&words, &pairs.iter().map(|(name, value)| (name.as_str(), value.as_str())).collect::<Vec<_>>(), system))
        }
        "permission" => json!(mac_dev::permissions::explanation(mac_dev::permissions::host_application(text_of(given, "terminal")?, text_of(given, "program")?))),
        "picture_at" => {
            let picture = Picture::new(0.0, 0.0, 1.0, 1.0, pixels(given.get("pixels")?)?);
            Array::from_pixels(&picture.at(whole(given, "columns")?, whole(given, "rows")?)).written()
        }
        "colour" => json!(text_of(given, "text")?.parse::<Colour>().is_ok()),
        "defaults" => {
            let shape = shape(given.get("shape")?)?;
            json!(with_defaults(&shape) == shape)
        }
        "check" => json!(shape(given.get("shape")?)?.check().is_ok()),
        "drawn" => return drawn(given),
        "text_widths" => return text_widths(given),
        _ => return None,
    })
}

#[cfg(target_os = "macos")]
fn drawn(given: &Value) -> Option<Value> {
    use mac_dev::Content;

    let content = given.get("content")?;
    let content = match (text_of(given, "kind")?, content) {
        ("shapes", content) => Content::Shapes(shapes(content)?, (0.0, 0.0)),
        ("button", Value::Null) => Content::EmptyButton,
        (_, content) => match shape(content)? {
            Shape::Button(button) => Content::Button(button),
            Shape::Dialog(dialog) => Content::Dialog(dialog),
            _ => return None,
        },
    };
    let found = mac_dev::in_memory(content, (whole(given, "width")?, whole(given, "height")?), number_of(given, "scale")?, whole(given, "per_point")?)?;
    let bytes: Vec<u8> = found.view().rows().flatten().flatten().copied().collect();
    Some(json!(python::sha256::of(&bytes)))
}

#[cfg(target_os = "macos")]
fn text_widths(given: &Value) -> Option<Value> {
    let texts = list(given, "texts", |asked| {
        let [text, face_name, weight, size] = asked.as_array()?.as_slice() else { return None };
        Some((text.as_str()?.to_owned(), face(face_name)?, weight.as_u64()?.try_into().ok()?, number(size)?))
    })?;
    Some(mac_dev::text_widths(texts.iter().map(|(text, face, weight, size)| (text.as_str(), *face, *weight, *size))).into_iter().map(fraction).collect())
}

#[cfg(not(target_os = "macos"))]
fn drawn(_given: &Value) -> Option<Value> {
    None
}

#[cfg(not(target_os = "macos"))]
fn text_widths(_given: &Value) -> Option<Value> {
    None
}
