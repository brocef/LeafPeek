//! Takes from the tables of the game's items and maps what they say of themselves: where they come from, of which day, and what was left out. `leafpeek
//! items` prints it. The tables themselves are in the package `reader`. It also lists the files of the built web app, which go into the program, so that
//! LeafPeek is one file.

use std::error::Error;
use std::path::{Path, PathBuf};

use python::Json;

type Made<T> = Result<T, Box<dyn Error>>;

fn table(name: &str) -> Made<Json> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/tables").join(name);
    println!("cargo::rerun-if-changed={}", path.display());
    Ok(Json::parse(&std::fs::read_to_string(path)?)?)
}

fn get<'a>(from: &'a Json, key: &str) -> Made<&'a Json> {
    from.get(key).ok_or_else(|| format!("the table has no {key}").into())
}

fn text<'a>(from: &'a Json, key: &str) -> Made<&'a str> {
    get(from, key)?.text().ok_or_else(|| format!("{key} is no text").into())
}

/// The day of a time such as 2026-12-09T10:00:00Z.
fn day(file: &Json) -> Made<String> {
    Ok(text(file, "updated_at")?.chars().take(10).collect())
}

/// Every file below a folder, by its path in it with `/` between the parts.
fn below(folder: &Path, before: &str, found: &mut Vec<(String, PathBuf)>) -> Made<()> {
    println!("cargo::rerun-if-changed={}", folder.display());
    for entry in std::fs::read_dir(folder)? {
        let entry = entry?;
        let name = format!("{before}{}", entry.file_name().to_string_lossy());
        if entry.file_type()?.is_dir() {
            below(&entry.path(), &format!("{name}/"), found)?;
        } else {
            found.push((name, entry.path()));
        }
    }
    Ok(())
}

fn web_app() -> Made<String> {
    let mut files = Vec::new();
    below(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/host/web/app"), "", &mut files)?;
    files.sort();
    let lines: String = files.iter().map(|(name, path)| format!("    ({name:?}, include_bytes!({path:?})),\n")).collect();
    Ok(format!("pub static FILES: &[(&str, &[u8])] = &[\n{lines}];\n"))
}

fn main() -> Made<()> {
    let (items, maps, equipment) = (table("items.json")?, table("maps.json")?, table("equipment.json")?);
    let about = get(&items, "about")?;
    let mut lines = vec![
        format!("Source: {}, {}, {} ({})", text(about, "source")?, text(about, "url")?, text(about, "licence")?, text(about, "licence_url")?),
        format!("Credit: {}", text(about, "credit")?),
        text(about, "names")?.to_owned(),
        format!("Game client build: {}", text(about, "client_build")?),
    ];
    for of in [about, get(&maps, "about")?] {
        for (name, file) in get(of, "files")?.object().ok_or("files is no list by name")?.iter() {
            let number = |key| Ok::<_, Box<dyn Error>>(get(file, key)?.number().ok_or("not a number")?);
            lines.push(format!("  {name:16} {:5} records of {}, {} left out for having no name", number("records")?, day(file)?, number("left_out")?));
        }
    }
    let from = get(get(get(&equipment, "about")?, "files")?, "items.json")?;
    let many = |key| Ok::<_, Box<dyn Error>>(get(&equipment, key)?.list().ok_or("not a list")?.len());
    let kept = format!(
        "Equipment and scrolls (equipment.json, from items.json of {}): {} pieces of equipment with their standard stats and slots, {} equipment scrolls with their effects",
        day(from)?,
        many("equipment")?,
        many("scrolls")?
    );
    let made = format!("pub const SOURCE: [&str; {}] = {lines:?};\npub const EQUIPMENT: &str = {kept:?};\n", lines.len());
    let out = PathBuf::from(std::env::var("OUT_DIR")?);
    std::fs::write(out.join("about.rs"), made)?;
    std::fs::write(out.join("web_app.rs"), web_app()?)?;
    Ok(())
}
