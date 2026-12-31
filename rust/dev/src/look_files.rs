//! `leafpeek-dev look`: writes what is made from look.json, after a change of it. Follows `leafpeek/look/build.py`, whose texts are in `look::source`.

use std::path::{Path, PathBuf};

use look::source::{css_text, kit_text, mark_text, parse, tables_text, with_tables};

use crate::making::repository::Repository;

pub const HELP: &str = "leafpeek-dev look [--copy <repository>] [--check]
    Writes look.css, mark.svg, the tables of docs/look.md, the web library's copies and the plugin kit's look.ts from leafpeek/look/look.json. With --check it
    writes nothing, and fails when one of them is not what it would write.";

const LOOK: &str = "leafpeek/look";
const COPIES: &str = "web/library/look";
const DOCUMENT: &str = "docs/look.md";
const KIT: &str = "web/plugin-kit/src/look.ts";

pub fn read(path: &Path) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(|error| format!("{}: {error}", path.display()))
}

/// Every file that is made from look.json, below the repository's top folder, and what belongs in it. A look with a mistake in it gives none.
fn made(top: &Path) -> Result<Vec<(PathBuf, String)>, String> {
    let source = read(&top.join(LOOK).join("look.json"))?;
    let data = parse(&source)?;
    let (css, mark, kit) = (css_text(&data)?, mark_text(&data)?, kit_text(&data)?);
    // A checkout on Windows may have other ends of lines; what is written has Git's own.
    let document = with_tables(&read(&top.join(DOCUMENT))?.replace("\r\n", "\n"), &tables_text(&data)?)?;
    let (look, copies) = (Path::new(LOOK), Path::new(COPIES));
    Ok(vec![
        (look.join("look.css"), css.clone()),
        (look.join("mark.svg"), mark.clone()),
        (DOCUMENT.into(), document),
        (copies.join("look.css"), css),
        (copies.join("mark.svg"), mark),
        (copies.join("look.json"), source),
        (KIT.into(), kit),
    ])
}

/// The repository's top folder that such a command is about, and whether it only checks. `command` is its name, before a refusal.
pub fn words_of(words: &[String], command: &str, help: &str) -> Result<(PathBuf, bool), String> {
    let (mut copy, mut check, mut words) = (None, false, words.iter());
    while let Some(word) = words.next() {
        match word.as_str() {
            "--check" => check = true,
            "--copy" => copy = Some(PathBuf::from(words.next().ok_or("--copy needs a folder")?)),
            other => return Err(format!("unknown word {other}\n\n{help}")),
        }
    }
    let top = match copy {
        Some(copy) => copy,
        None => Repository::own().map_err(|refusal| format!("{command}: {refusal}"))?.top().to_owned(),
    };
    Ok((top, check))
}

/// Writes these files below the repository's top folder, or only says which of them are not so. `source` is what they are made from. True when everything was
/// written, or nothing has to be.
pub fn write_or_check(top: &Path, made: Vec<(PathBuf, String)>, check: bool, source: &str, command: &str) -> Result<bool, String> {
    let mut current = true;
    for (path, text) in made {
        let path = top.join(path);
        if check {
            if read(&path).ok().map(|found| found.replace("\r\n", "\n")).as_ref() != Some(&text.replace("\r\n", "\n")) {
                println!("not what {source} gives: {}", path.display());
                current = false;
            }
        } else {
            let folder = path.parent().map_or(Ok(()), std::fs::create_dir_all);
            folder.and_then(|()| std::fs::write(&path, text)).map_err(|error| format!("{}: {error}", path.display()))?;
            println!("wrote {}", path.display());
        }
    }
    if !current {
        println!("run leafpeek-dev {command}");
    }
    Ok(current)
}

/// True when everything was written, or with `--check` when nothing has to be.
pub fn run(words: &[String]) -> Result<bool, String> {
    let (top, check) = words_of(words, "look", HELP)?;
    let made = made(&top)?;
    write_or_check(&top, made, check, "look.json", "look")
}
