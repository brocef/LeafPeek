//! Turns `leafpeek/reasons.yaml` into the constants of `src/now/words.rs`.

use std::error::Error;
use std::path::{Path, PathBuf};

use yaml::{Data, Item};

type Made<T> = Result<T, Box<dyn Error>>;

fn main() -> Made<()> {
    let from = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek/reasons.yaml");
    println!("cargo::rerun-if-changed={}", from.display());
    let words = yaml::load(&std::fs::read_to_string(from)?).map_err(|error| error.to_string())?;
    std::fs::write(PathBuf::from(std::env::var("OUT_DIR")?).join("words.rs"), written(&words)?)?;
    Ok(())
}

fn text(words: &Data, id: usize) -> Made<&str> {
    if let Item::Text(text) = words.get(id) { Ok(text) } else { Err("not a text".into()) }
}

/// The text under a name, as Rust writes it; None without one.
fn quoted(words: &Data, of: usize, name: &str) -> Made<Option<String>> {
    words.value(of, name).map(|id| Ok(format!("{:?}", text(words, id)?))).transpose()
}

fn under(words: &Data, of: usize, name: &str) -> Made<usize> {
    words.value(of, name).ok_or_else(|| format!("no {name}").into())
}

fn needed(words: &Data, of: usize, name: &str) -> Made<String> {
    quoted(words, of, name)?.ok_or_else(|| format!("no {name}").into())
}

fn listed(words: &Data, id: Option<usize>) -> &[usize] {
    if let Some(Item::List(list)) = id.map(|id| words.get(id)) { list } else { &[] }
}

fn written(words: &Data) -> Made<String> {
    let (other, panels) = (under(words, words.root, "other")?, under(words, words.root, "panels")?);
    let mut made = format!("pub(super) const OTHER_SAY: &str = {};\npub(super) const OTHER_MANY: &str = {};\n", needed(words, other, "say")?, needed(words, other, "many")?);
    made += "pub(super) static PANELS: &[PanelWords] = &[\n";
    for &(name, panel) in words.pairs(panels) {
        let name = format!("{:?}", text(words, name)?);
        let reads: Made<Vec<_>> =
            words.value(panel, "reads").map_or(&[][..], |reads| words.pairs(reads)).iter().map(|&(what, say)| Ok((text(words, what)?, text(words, say)?))).collect();
        let reader = quoted(words, panel, "reader")?.unwrap_or_else(|| name.clone());
        made += &format!("PanelWords {{ panel: {name}, title: {}, reads: &{:?}, reader: {reader}, parts: &[\n", needed(words, panel, "title")?, reads?);
        for &part in listed(words, words.value(panel, "parts")) {
            made += &one(words, part)?;
        }
        made += "] },\n";
    }
    Ok(made + "];\n")
}

fn one(words: &Data, part: usize) -> Made<String> {
    let codes: Made<Vec<_>> = listed(words, words.value(part, "codes")).iter().map(|&code| text(words, code)).collect();
    let maybe = |name| Ok::<_, Box<dyn Error>>(quoted(words, part, name)?.map_or("None".to_string(), |text| format!("Some({text})")));
    let holds = match words.value(part, "holds").map(|id| words.get(id)) {
        None => "HOLDS".to_string(),
        Some(Item::Whole(number)) => format!("{:?}", number.to_float().ok_or("a number that is too large")?),
        Some(Item::Float(number)) => format!("{number:?}"),
        Some(_) => return Err("holds is no number".into()),
    };
    Ok(format!(
        "Words {{ part: {}, codes: &{:?}, with: {}, say: {}, many: {}, todo: {}, short: {}, short_many: {}, holds: {holds} }},\n",
        needed(words, part, "part")?,
        codes?,
        maybe("with")?,
        needed(words, part, "say")?,
        maybe("many")?,
        quoted(words, part, "do")?.unwrap_or_else(|| "\"\"".to_string()),
        maybe("short")?,
        maybe("short_many")?,
    ))
}
