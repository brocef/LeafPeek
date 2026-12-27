//! Compares `check-rules` with the book that Python wrote (`tools/answers_rules.py`, which tells of its form).

use std::path::Path;

use commands::rules::{Rules, scan};
use types::{Json, Object};

/// What stands in a folder made for one case.
fn found(case: &Json, files: &Object, rules: &Rules) -> Result<Json, String> {
    let above = std::env::temp_dir().canonicalize().map_err(|error| error.to_string())?.join(format!("leafpeek-rules-{}", std::process::id()));
    let root = above.join("case");
    let make = || -> std::io::Result<()> {
        for (name, text) in files.iter() {
            let path = root.join(name);
            std::fs::create_dir_all(path.parent().unwrap_or(&root))?;
            std::fs::write(path, text.text().unwrap_or_default())?;
        }
        Ok(())
    };
    let made = make().map_err(|error| error.to_string());
    let below = case.get("below").and_then(Json::text).unwrap_or_default();
    let found = made.and_then(|()| scan(&root.join(below), rules));
    std::fs::remove_dir_all(&above).map_err(|error| error.to_string())?;
    let shown = |path: &Path| path.strip_prefix(&root).unwrap_or(path).to_string_lossy().replace('\\', "/");
    let row = |(path, found): &(std::path::PathBuf, commands::rules::Finding)| -> Json {
        [Json::from(shown(path)), Json::from(found.line as i64), found.name.as_str().into(), found.wrong.as_str().into()].into_iter().collect()
    };
    Ok(found?.iter().map(row).collect())
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = std::fs::read_to_string(file).map_err(|error| format!("{}: {error}", file.display()))?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("rules"), Some(1)) {
        return Err("this is no book \"rules\" of format 1".to_owned());
    }
    let (rules, mut equal, mut different) = (Rules::new()?, 0, Vec::new());
    for (number, line) in (1..).zip(lines) {
        let case = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let (python, rust): (_, Json) = if let Some(line) = case.get("line").and_then(Json::text) {
            let names = rules.names(line, case.get("python").and_then(Json::truth).unwrap_or_default());
            (case.get("names"), names.into_iter().map(Json::from).collect())
        } else {
            let files = case.get("files").and_then(Json::object).ok_or("a case has neither a line nor files")?;
            (case.get("found"), found(&case, files, &rules)?)
        };
        if Some(&rust) == python {
            equal += 1;
            continue;
        }
        different.push(number);
        if show {
            println!("case {number}: {}\n  Rust   {}", line, rust.written());
        }
        if first {
            break;
        }
    }
    println!("rules: {equal} equal");
    if !different.is_empty() {
        println!("  DIFFERENT: {} of them, {}", different.len(), crate::book::first_ten(different.iter()));
    }
    Ok(equal > 0 && different.is_empty())
}
