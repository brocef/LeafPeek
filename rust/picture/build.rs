//! Turns the letters that LeafPeek stores as JSON files into Rust tables while the package is built, so that a running program reads no file.
//!
//! The files stay where Python has them (`leafpeek/builtin/templates`). Some letters look different on Windows. For these, a file of the
//! same name in the folder `windows` holds only what differs, and is laid over the shared file here, as `merged` in
//! `leafpeek/engine/glyphs.py` does it.

use std::error::Error;
use std::fmt::{Formatter, Write};
use std::marker::PhantomData;
use std::path::Path;
use std::{env, fs};

use serde::Deserialize;
use serde::de::{DeserializeOwned, Deserializer, MapAccess, Visitor};

type Outcome<T> = Result<T, Box<dyn Error>>;

/// The entries of a JSON object in the order of the file. The search for texts tries the letters in that order, and where it stops early the
/// order decides what it finds, so it must not be lost.
struct InOrder<T>(Vec<(String, T)>);

impl<T> Default for InOrder<T> {
    fn default() -> Self {
        Self(Vec::new())
    }
}

impl<'de, T: Deserialize<'de>> Deserialize<'de> for InOrder<T> {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        struct Entries<T>(PhantomData<T>);

        impl<'de, T: Deserialize<'de>> Visitor<'de> for Entries<T> {
            type Value = InOrder<T>;

            fn expecting(&self, formatter: &mut Formatter) -> std::fmt::Result {
                formatter.write_str("an object")
            }

            fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<InOrder<T>, A::Error> {
                let mut entries = Vec::new();
                while let Some(entry) = map.next_entry()? {
                    entries.push(entry);
                }
                Ok(InOrder(entries))
            }
        }

        deserializer.deserialize_map(Entries(PhantomData))
    }
}

/// A letter with the empty columns it keeps on its sides.
#[derive(Deserialize)]
struct Letter {
    rows: Vec<String>,
    before: i32,
    after: i32,
}

/// What a file for Windows holds.
#[derive(Deserialize)]
#[serde(bound = "T: DeserializeOwned")]
struct Overlay<T> {
    #[serde(default)]
    letters: InOrder<T>,
    #[serde(default)]
    left_out: Vec<String>,
}

/// The distances between the letters of the minimap's title. A file for Windows has its own, which replace the shared ones as a whole.
#[derive(Deserialize)]
struct Gaps {
    letter_gaps: Vec<i32>,
    space_gaps: Vec<i32>,
    pair_gaps: InOrder<i32>,
    word_pair_gaps: InOrder<i32>,
}

fn main() -> Outcome<()> {
    let templates = Path::new(&env::var("CARGO_MANIFEST_DIR")?).join("../../leafpeek/builtin/templates");
    println!("cargo::rerun-if-changed=build.rs");
    let mut code = String::new();
    for name in ["bold12", "bold14", "changes", "mesos", "names", "numbers"] {
        let written = |letters: InOrder<Letter>| written(letters.0.iter().map(|(c, letter)| (c, &letter.rows, letter.before, letter.after)));
        let (shared, windows) = (letters::<Letter>(&templates, name, false)?, letters(&templates, name, true)?);
        writeln!(code, "pub static {}: BothSets<&[Stored]> = BothSets {{ crossover: {}, windows: {} }};", name.to_uppercase(), written(shared)?, written(windows)?)?;
    }
    for name in ["counts", "level", "requirements", "minimap"] {
        let written = |letters: InOrder<Vec<String>>| written(letters.0.iter().map(|(c, rows)| (c, rows, 0, 0)));
        let (shared, windows) = (letters(&templates, name, false)?, letters(&templates, name, true)?);
        writeln!(code, "pub static {}: BothSets<&[Stored]> = BothSets {{ crossover: {}, windows: {} }};", name.to_uppercase(), written(shared)?, written(windows)?)?;
    }
    let gaps = |file: &str| -> Outcome<String> {
        let Gaps { letter_gaps, space_gaps, pair_gaps, word_pair_gaps } = read(&templates.join(file))?.ok_or("no gaps for the minimap's title")?;
        Ok(format!("StoredGaps {{ letters: &{letter_gaps:?}, spaces: &{space_gaps:?}, pairs: &{:?}, word_pairs: &{:?} }}", pair_gaps.0, word_pair_gaps.0))
    };
    let (shared, windows) = (gaps("minimap.json")?, gaps("windows/minimap.json")?);
    writeln!(code, "pub static MINIMAP_GAPS: BothSets<StoredGaps> = BothSets {{ crossover: {shared}, windows: {windows} }};")?;
    fs::write(Path::new(&env::var("OUT_DIR")?).join("letters.rs"), code)?;
    Ok(())
}

/// A JSON file, or None when there is none. Either way the package is built again when that changes. For a file that is not there Cargo watches
/// its folder: told to watch the file itself, it would build this package, and all that use it, again each time.
fn read<T: DeserializeOwned>(path: &Path) -> Outcome<Option<T>> {
    let there = path.exists();
    println!("cargo::rerun-if-changed={}", if there { path } else { path.parent().ok_or("a file without a folder")? }.display());
    if !there {
        return Ok(None);
    }
    serde_json::from_str(&fs::read_to_string(path)?).map(Some).map_err(|error| format!("{}: {error}", path.display()).into())
}

/// The letters of a file, for Windows with its own laid over them: a letter that both have stays at its place in the order, and one that only
/// Windows has comes at the end.
fn letters<T: DeserializeOwned>(templates: &Path, name: &str, windows: bool) -> Outcome<InOrder<T>> {
    #[derive(Deserialize)]
    #[serde(bound = "T: DeserializeOwned")]
    struct Nested<T> {
        letters: InOrder<T>,
    }

    let path = templates.join(format!("{name}.json"));
    let InOrder(mut letters) = if name == "minimap" { read::<Nested<T>>(&path)?.map(|file| file.letters) } else { read(&path)? }.ok_or("a file of letters is missing")?;
    if windows && let Some(overlay) = read::<Overlay<T>>(&templates.join("windows").join(format!("{name}.json")))? {
        for (c, letter) in overlay.letters.0 {
            match letters.iter_mut().find(|(known, _)| *known == c) {
                Some((_, place)) => *place = letter,
                None => letters.push((c, letter)),
            }
        }
        letters.retain(|(c, _)| !overlay.left_out.contains(c));
    }
    Ok(InOrder(letters))
}

/// The letters as Rust source.
fn written<'a>(letters: impl Iterator<Item = (&'a String, &'a Vec<String>, i32, i32)>) -> Outcome<String> {
    let mut code = "&[".to_owned();
    for (c, rows, before, after) in letters {
        let columns = rows.first().map_or(0, String::len);
        if rows.iter().any(|row| row.len() != columns || row.contains(|pixel| pixel != '#' && pixel != '.')) {
            return Err(format!("the letter {c:?} has rows of different lengths, or something other than # and . in them").into());
        }
        write!(code, "Stored {{ letter: {c:?}, rows: {}, columns: {columns}, ink: {:?}, before: {before}, after: {after} }}, ", rows.len(), rows.concat())?;
    }
    code.push(']');
    Ok(code)
}
