//! Turns `leafpeek/look/look.json` into the values that the program holds: `values.rs`, with one list of names for each kind of value.

use std::error::Error;
use std::fmt::Write as _;
use std::path::{Path, PathBuf};

#[allow(dead_code)]
#[path = "src/json.rs"]
mod json;
#[allow(dead_code)]
#[path = "src/source.rs"]
mod source;

use json::Json;
use source::{THEME, resolve, rgb, rust_text};

type Made<T = ()> = Result<T, Box<dyn Error>>;

fn main() -> Made {
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/look/look.json");
    println!("cargo::rerun-if-changed={}", file.display());
    let data = source::parse(&std::fs::read_to_string(file)?)?;
    source::check(&data)?;
    std::fs::write(PathBuf::from(std::env::var("OUT_DIR")?).join("values.rs"), values(&data)?)?;
    Ok(())
}

fn get<'a>(entry: &'a Json, key: &str) -> Made<&'a Json> {
    entry.get(key).ok_or_else(|| format!("no {key}").into())
}

fn entries<'a>(data: &'a Json, key: &str) -> Made<Vec<(&'a str, &'a Json)>> {
    Ok(get(data, key)?.object().ok_or("not an object")?.iter().collect())
}

fn number(entry: &Json, key: &str) -> Made<String> {
    Ok(format!("{:?}", get(entry, key)?.number().ok_or("not a number")?))
}

fn text(entry: &Json, key: &str) -> Made<String> {
    Ok(rust_text(get(entry, key)?.text().ok_or("not a text")?))
}

/// The text, or Rust's word for none.
fn perhaps(entry: &Json, key: &str) -> String {
    entry.get(key).and_then(Json::text).map_or("None".to_string(), |text| format!("Some({})", rust_text(text)))
}

/// `chip-ring` as `ChipRing`.
fn camel(name: &str) -> String {
    name.split(['-', '_']).map(|word| word.chars().take(1).flat_map(char::to_uppercase).chain(word.chars().skip(1)).collect::<String>()).collect()
}

fn colour(theme: &Json, value: &Json, opacity: &str) -> Made<String> {
    let hex = resolve(theme, value, "a colour")?;
    let [red, green, blue] = rgb(&hex);
    Ok(format!("Colour {{ hex: \"{hex}\", red: {red}, green: {green}, blue: {blue}, opacity: {opacity} }}"))
}

/// A list of names as a Rust type, with what each of them has. `rows` are the name, what it is for, and its value.
fn list(out: &mut String, kind: &str, about: &str, value: &str, rows: &[(&str, String, String)]) -> Made {
    writeln!(out, "/// {about}\n#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]\npub enum {kind} {{")?;
    for (name, means, _) in rows {
        writeln!(out, "    /// `{name}`: {means}.\n    {},", camel(name))?;
    }
    writeln!(out, "}}\n\nimpl {kind} {{\n    /// All of them, in the order of look.json.\n    pub const ALL: &[Self] = &[")?;
    for (name, ..) in rows {
        writeln!(out, "        Self::{},", camel(name))?;
    }
    writeln!(out, "    ];\n\n    /// Its name in look.json.\n    pub const fn name(self) -> &'static str {{\n        match self {{")?;
    for (name, ..) in rows {
        writeln!(out, "            Self::{} => {},", camel(name), rust_text(name))?;
    }
    writeln!(
        out,
        "        }}\n    }}\n\n    /// The one with this name.\n    pub fn from_name(name: &str) -> Option<Self> {{\n        Self::ALL.iter().copied().find(|one| one.name() == name)\n    }}\n"
    )?;
    writeln!(out, "    /// Its values.\n    pub const fn look(self) -> {value} {{\n        match self {{")?;
    for (name, _, value) in rows {
        writeln!(out, "            Self::{} => {value},", camel(name))?;
    }
    writeln!(out, "        }}\n    }}\n}}\n")?;
    Ok(())
}

fn values(data: &Json) -> Made<String> {
    let theme = get(get(data, "themes")?, THEME)?;
    let plain = |entry: &Json, key| Ok::<_, Box<dyn Error>>(get(entry, key)?.text().ok_or("not a text")?.to_string());
    let mut out = String::new();

    let mut rows = Vec::new();
    for (name, entry) in entries(theme, "colours")? {
        rows.push((name, plain(entry, "use")?, colour(theme, get(entry, "hex")?, "1.0")?));
    }
    for (name, entry) in entries(theme, "with_opacity")? {
        rows.push((name, plain(entry, "use")?, colour(theme, get(entry, "colour")?, &number(entry, "opacity")?)?));
    }
    list(&mut out, "Named", "The colours that have a name, those with an opacity among them.", "Colour", &rows)?;

    let mut rows = Vec::new();
    for (name, tone) in entries(theme, "tones")? {
        let own = get(tone, "colour")?;
        let ages = tone.get("shows_age") == Some(&Json::Truth(true));
        let full = format!("Chip {{ fill: {}, text: {} }}", colour(theme, tone.get("chip_fill").unwrap_or(own), "1.0")?, colour(theme, get(tone, "chip_text")?, "1.0")?);
        let mut weaker = String::new();
        if let Some(levels) = get(theme, "strengths")?.get(name) {
            for level in ["1", "2"] {
                let chip = get(levels, level)?;
                write!(weaker, "Chip {{ fill: {}, text: {} }}, ", colour(theme, get(chip, "fill")?, "1.0")?, colour(theme, get(chip, "text")?, "1.0")?)?;
            }
        }
        let weaker = if weaker.is_empty() { "None".to_string() } else { format!("Some([{weaker}])") };
        let value = format!(
            "ToneLook {{ colour: {}, chip: {full}, weaker: {weaker}, mark: {}, price_mark: {}, shows_age: {ages} }}",
            colour(theme, own, "1.0")?,
            perhaps(tone, "mark"),
            perhaps(tone, "price_mark")
        );
        rows.push((name, plain(tone, "means")?, value));
    }
    list(&mut out, "Tone", "What a colour says.", "ToneLook", &rows)?;

    let mut rows = Vec::new();
    for (name, entry) in entries(data, "faces")? {
        let value = format!("FaceLook {{ web: {}, mac: {}, windows: {} }}", text(entry, "web")?, text(entry, "mac")?, text(entry, "windows")?);
        rows.push((name, "on the Mac ".to_string() + &plain(entry, "mac")?, value));
    }
    list(&mut out, "Face", "The fonts.", "FaceLook", &rows)?;

    let mut rows = Vec::new();
    for (name, entry) in entries(data, "steps")? {
        let overlay = get(entry, "overlay")?;
        if *overlay != Json::Null {
            let value = format!(
                "StepLook {{ size: {}, line: {}, weight: {}, face: Face::{} }}",
                number(overlay, "size")?,
                number(overlay, "line")?,
                get(entry, "weight")?.dumps(true),
                camel(&plain(entry, "face")?)
            );
            rows.push((name, plain(entry, "use")?, value));
        }
    }
    list(&mut out, "Step", "The sizes of type on the overlay. Those for web pages alone are left out.", "StepLook", &rows)?;

    let mut rows = Vec::new();
    for (name, entry) in entries(data, "corners")? {
        rows.push((name, plain(entry, "use")?, format!("CornersLook {{ large: {}, small: {} }}", number(entry, "large")?, number(entry, "small")?)));
    }
    list(&mut out, "Corners", "What has rounded corners.", "CornersLook", &rows)?;

    let steps: Vec<String> =
        get(data, "spacing")?.list().ok_or("no list")?.iter().map(|one| one.number().map(|number| format!("{number:?}")).ok_or("not a number")).collect::<Result<_, _>>()?;
    writeln!(out, "/// The steps of spacing, in interface pixels.\npub const SPACING: &[f64] = &[{}];", steps.join(", "))?;
    for (name, entry) in entries(data, "sizes")? {
        writeln!(out, "/// {}, in interface pixels.\npub const {}: f64 = {};", plain(entry, "use")?, name.replace('-', "_").to_uppercase(), number(entry, "value")?)?;
    }
    for (name, entry) in entries(data, "opacities")? {
        writeln!(out, "/// The opacity of {}.\npub const {}: f64 = {};", plain(entry, "use")?, name.replace('-', "_").to_uppercase(), number(entry, "value")?)?;
    }
    Ok(out)
}
