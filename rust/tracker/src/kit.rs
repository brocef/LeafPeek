//! A stand-in for what `rust/plugin/` will give; to be thrown away.

use types::{Json, Object};

use crate::tracker::Action;

#[derive(Debug, Clone, PartialEq)]
pub struct Button(pub &'static str, pub Action);

#[derive(Debug, Clone, PartialEq)]
pub enum Piece {
    Text(String),
    Button(Button),
}

impl From<String> for Piece {
    fn from(text: String) -> Self {
        Self::Text(text)
    }
}
impl From<&str> for Piece {
    fn from(text: &str) -> Self {
        Self::Text(text.to_owned())
    }
}
impl From<Button> for Piece {
    fn from(button: Button) -> Self {
        Self::Button(button)
    }
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct Row {
    pub pieces: Vec<Piece>,
    pub colour: Option<&'static str>,
    pub tone: Option<&'static str>,
    pub mark: Option<&'static str>,
    pub wrap: bool,
}

impl Row {
    pub fn message(&self) -> Json {
        let piece = |piece: &Piece| match piece {
            Piece::Text(text) => Object::new().with("text", text.as_str()).into(),
            Piece::Button(Button(text, _)) => Object::new().with("button", *text).with("id", *text).into(),
        };
        let pieces: Json = self.pieces.iter().map(piece).collect();
        if self.tone.is_none() && self.mark.is_none() && !self.wrap {
            return Object::new().with("parts", pieces).with("colour", self.colour.unwrap_or("#ffe060")).into();
        }
        let mut found = Object::new().with("type", "row").with("pieces", pieces);
        if self.wrap {
            found.set("wrap", true);
        }
        for (name, value) in [("mark", self.mark), ("tone", self.tone)] {
            if let Some(value) = value {
                found.set(name, value);
            }
        }
        found.into()
    }
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct Cell {
    pub text: Option<String>,
    pub number: Option<i64>,
    pub unit: Option<&'static str>,
    pub note: Option<String>,
    pub tone: Option<&'static str>,
    pub hint: Option<String>,
}

#[derive(Debug, Clone, PartialEq)]
pub enum Part {
    Row(Row),
    Stat(&'static str, Cell),
}

impl Part {
    pub fn message(&self) -> Json {
        match self {
            Self::Row(row) => row.message(),
            Self::Stat(label, cell) => {
                let mut value = Object::new();
                if let Some(text) = &cell.text {
                    value.set("text", text.as_str());
                }
                if let Some(number) = cell.number {
                    value.set("number", number);
                }
                for (name, given) in [("unit", cell.unit), ("note", cell.note.as_deref()), ("tone", cell.tone), ("hint", cell.hint.as_deref())] {
                    if let Some(given) = given {
                        value.set(name, given);
                    }
                }
                Object::new().with("type", "stat").with("label", *label).with("value", value).into()
            }
        }
    }
}

/// `leafpeek.host.ui_parts.short_price`, for numbers that are not below 0.
pub fn short_price(price: f64) -> String {
    let whole = price.round() as i64;
    if whole.abs() < 1000 {
        return whole.to_string();
    }
    let mut figures = whole.abs().ilog10();
    let step = 10_i64.pow(figures - 2);
    let mut kept = (whole + step / 2) / step;
    if kept >= 1000 {
        (figures, kept) = (figures + 1, kept / 10);
    }
    let unit = (figures / 3).min(3);
    let decimals = (2 + 3 * unit).saturating_sub(figures);
    let shown = kept as f64 * 10_f64.powi(figures as i32 - 2 - 3 * unit as i32);
    format!("{shown:.*}{}", decimals as usize, ["", "K", "M", "B"].get(unit as usize).unwrap_or(&""))
}

pub fn set_aside(files: &dyn files::Files, path: &std::path::Path) -> std::io::Result<std::path::PathBuf> {
    let (stem, ending) = (path.file_stem().unwrap_or_default().to_string_lossy(), path.extension().unwrap_or_default().to_string_lossy());
    let mut number = 1;
    loop {
        let new = path.with_file_name(if number == 1 { format!("{stem}-damaged.{ending}") } else { format!("{stem}-damaged-{number}.{ending}") });
        number += 1;
        if files.exists(&new) {
            continue;
        }
        match files.move_new(path, &new) {
            Err(error) if error.kind() == std::io::ErrorKind::AlreadyExists => {}
            Err(error) => return Err(error),
            Ok(()) => return Ok(new),
        }
    }
}

pub fn buttons(panel: &[Row], overview: &[Part]) -> Vec<(String, Action)> {
    let rows = panel.iter().chain(overview.iter().filter_map(|part| if let Part::Row(row) = part { Some(row) } else { None }));
    rows.flat_map(|row| &row.pieces).filter_map(|piece| if let Piece::Button(Button(text, action)) = piece { Some(((*text).to_owned(), *action)) } else { None }).collect()
}
