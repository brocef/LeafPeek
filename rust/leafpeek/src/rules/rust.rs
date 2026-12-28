//! What is looked for in Rust beside the shared names. Follows `leafpeek/tools/rust_rules.py`.
//!
//! - **Source** (`.rs`): the names that Rust's own packages give to such calls, calls by an address looked up while running or written as machine code, and
//!   the network, which only the files named in the folder's list may use.
//! - **Packages** (`Cargo.toml`, `Cargo.lock`): each one from outside must be on the folder's list, `approved.toml` beside `Cargo.lock`, with the reason
//!   that it is there, and come from crates.io with its checksum.
//! - **Nothing beside what is read here:** source may not be taken from outside the folder, or from a file whose name does not end in `.rs`. Data may, and
//!   so may what a build script writes (`OUT_DIR`).
//!
//! Comments are not looked through: they call nothing.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};

use super::list::{Rules, cut};
use super::pattern::Fit;
use super::toml::{Table, Toml, read};
use super::{resolved, text_of};

const APPROVED: &str = "approved.toml";
const CRATES_IO: &str = "registry+https://github.com/rust-lang/crates.io-index";
const FORBIDDEN: &str = "which LeafPeek's rules forbid";
const NETWORK: &str = "which uses the network, and the file is not named for that in approved.toml";
const ELSEWHERE: &str = "Rust source that is not looked through: it lies outside the folder, or its name does not end in .rs";
const OUTSIDE: &str = "a package that lies outside the folder";
const NOT_FROM_CRATES_IO: &str = "a package that does not come from crates.io";
const NOT_APPROVED: &str = "a package that is not in approved.toml";

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub struct Finding {
    pub line: usize,
    pub name: String,
    pub wrong: String,
}

impl Finding {
    fn new(line: usize, name: impl Into<String>, wrong: impl Into<String>) -> Self {
        Self { line, name: name.into(), wrong: wrong.into() }
    }

    pub fn forbidden(line: usize, name: String) -> Self {
        Self::new(line, name, FORBIDDEN)
    }
}

/// Why a file cannot be judged, in the words that Python has for such an error.
type Judged<T> = Result<T, &'static str>;

const NO_TOML: &str = "TOMLDecodeError";
const NO_KEY: &str = "KeyError";
const OTHER_KIND: &str = "TypeError";
const LACKS: &str = "AttributeError";

fn letters(text: &str) -> Vec<char> {
    text.chars().collect()
}

/// The source with every comment as spaces, each thing still on its line.
pub fn code(text: &str, rules: &Rules) -> String {
    let mut text = letters(text);
    for (first, last) in rules.comment.all(&text).iter().filter_map(|fit| rules.comment.named(fit, "comment")) {
        text.get_mut(first..last).into_iter().flatten().filter(|letter| **letter != '\n').for_each(|letter| *letter = ' ');
    }
    text.into_iter().collect()
}

fn number(text: &[char], place: usize) -> usize {
    text.iter().take(place).filter(|letter| **letter == '\n').count() + 1
}

/// Whether a file of source that is named from `folder` is one that the scan of `root` reads.
fn read_here(folder: &Path, name: &str, root: &Path) -> bool {
    name.ends_with(".rs") && resolved(&folder.join(name)).starts_with(root)
}

/// What is wrong in a file of source without its comments, whole, since a path can be written over several lines.
fn source(text: &str, path: &Path, root: &Path, network: bool, rules: &Rules) -> Vec<Finding> {
    let (text, mut found) = (letters(text), Vec::new());
    for (pattern, wrong) in [(&rules.rust_names, FORBIDDEN), (&rules.network, NETWORK), (&rules.used_together, NETWORK)] {
        if network && wrong == NETWORK {
            continue;
        }
        for fit in pattern.all(&text) {
            let Some(at) = (1..=pattern.groups()).find_map(|group| fit.group(group)) else { continue };
            let name: String = cut(&text, at).chars().filter(|letter| !python::is_space(*letter)).collect();
            found.push(Finding::new(number(&text, at.0), name, wrong));
        }
    }
    let named = |pattern: &super::pattern::Pattern, fit: &Fit, names: &[&str]| names.iter().find_map(|name| pattern.named(fit, name)).map(|at| cut(&text, at));
    for fit in rules.started.all(&text) {
        let program = named(&rules.started, &fit, &["raw", "text"]).unwrap_or_default();
        let program = program.rsplit(['/', '\\']).next().unwrap_or_default().chars().map(python::lower).collect::<String>();
        let program = program.strip_suffix(".exe").unwrap_or(&program);
        if rules.listing_programs.contains(&program) {
            found.push(Finding::new(number(&text, fit.end()), program, FORBIDDEN));
        } else if rules.network_programs.contains(&program) && !network {
            found.push(Finding::new(number(&text, fit.end()), program, NETWORK));
        }
    }
    for fit in rules.taken.all(&text) {
        let line = number(&text, fit.start());
        match named(&rules.taken, &fit, &["raw", "text", "raw2", "text2"]) {
            // Put together from pieces: only what the build script wrote
            None if rules.out_dir.at(&text, fit.end()).is_none() => found.push(Finding::new(line, "include!", ELSEWHERE)),
            Some(name) if !read_here(path.parent().unwrap_or(root), &name, root) => found.push(Finding::new(line, name, ELSEWHERE)),
            _ => {}
        }
    }
    found
}

fn table(value: Option<&Toml>) -> Judged<Table> {
    match value {
        None => Ok(Table::new()),
        Some(Toml::Table(table, _)) => Ok(table.clone()),
        Some(_) => Err(LACKS),
    }
}

fn text(value: &Toml) -> Judged<&str> {
    if let Toml::Text(text) = value { Ok(text) } else { Err(OTHER_KIND) }
}

fn list(value: Option<&Toml>) -> Judged<&[Toml]> {
    match value {
        None => Ok(&[]),
        Some(Toml::List(all)) => Ok(all),
        Some(_) => Err(OTHER_KIND),
    }
}

fn toml(path: &Path) -> Judged<Table> {
    let text = text_of(path).map_err(|_| OTHER_KIND)?;
    read(text.strip_prefix('\u{feff}').unwrap_or(&text)).map_err(|_| NO_TOML)
}

/// The folder's list: the packages from outside, and the files that may use the network, each with a reason.
struct Approved {
    packages: Table,
    network: Table,
    unknown: Vec<String>,
}

impl Approved {
    fn new(root: &Path) -> Judged<Self> {
        let path = root.join(APPROVED);
        let all = if path.is_file() { toml(&path)? } else { Table::new() };
        let unknown = all.keys().filter(|name| !["packages", "network"].contains(&name.as_str())).cloned().collect();
        Ok(Self { packages: table(all.get("packages"))?, network: table(all.get("network"))?, unknown })
    }

    /// An entry without a reason approves nothing.
    fn wrong(&self) -> Vec<Finding> {
        let mut found = Vec::new();
        for (kind, entries) in [("packages", &self.packages), ("network", &self.network)] {
            let without = entries.iter().filter(|(_, reason)| !matches!(reason, Toml::Text(reason) if reason.chars().any(|letter| !python::is_space(letter))));
            found.extend(without.map(|(name, _)| Finding::new(1, name, format!("in [{kind}] without a reason"))));
        }
        found.extend(self.unknown.iter().map(|name| Finding::new(1, name, "which this list has no part for")));
        found
    }
}

/// The first line on which a package is named, or 1.
fn line_of(text: &str, name: &str) -> usize {
    let part = |letter: char| python::is_alphanumeric(letter) || letter == '_' || letter == '-';
    let whole = |line: &str| {
        line.match_indices(name).any(|(at, _)| {
            let (before, after) = (line.get(..at).unwrap_or_default(), line.get(at + name.len()..).unwrap_or_default());
            !before.ends_with(part) && !after.starts_with(part)
        })
    };
    super::lines(text).position(whole).map_or(1, |at| at + 1)
}

/// Each package that a Cargo.toml names, wherever it may stand: for running, tests and building, for one system, for the workspace, and replaced.
fn dependencies(within: &Table, found: &mut Vec<(String, Toml)>) -> Judged<()> {
    let all = |table: &Table| table.iter().map(|(name, how)| (name.clone(), how.clone())).collect::<Vec<_>>();
    for (key, value) in within {
        let Toml::Table(value, _) = value else { continue };
        match key.as_str() {
            "dependencies" | "dev-dependencies" | "dev_dependencies" | "build-dependencies" | "build_dependencies" | "replace" => found.extend(all(value)),
            "patch" => {
                for replaced in value.values() {
                    found.extend(all(&table(Some(replaced))?));
                }
            }
            "target" | "workspace" => dependencies(value, found)?,
            _ if value.keys().cloned().collect::<Vec<_>>().join(" ").contains("dependencies") => dependencies(value, found)?,
            _ => {}
        }
    }
    Ok(())
}

/// The files of source that a Cargo.toml names itself.
fn built(manifest: &Table) -> Judged<Vec<String>> {
    let mut found = Vec::new();
    for kind in ["lib", "bin", "example", "test", "bench"] {
        let targets = match manifest.get(kind) {
            None => continue,
            Some(Toml::List(targets)) => targets.clone(),
            Some(one) => vec![one.clone()],
        };
        for target in targets {
            if let Some(path) = table(Some(&target)).map_err(|_| OTHER_KIND)?.get("path") {
                found.push(text(path)?.to_owned());
            }
        }
    }
    if let Some(Toml::Text(build)) = table(manifest.get("package"))?.get("build") {
        found.push(build.clone());
    }
    Ok(found)
}

fn in_manifest(whole: &str, folder: &Path, root: &Path, approved: &Approved) -> Judged<Vec<Finding>> {
    let manifest = read(whole).map_err(|_| NO_TOML)?;
    let mut found = Vec::new();
    for name in built(&manifest)?.iter().filter(|name| !read_here(folder, name, root)) {
        found.push(Finding::new(line_of(whole, name), name, ELSEWHERE));
    }
    let inside = |name: &str| resolved(&folder.join(name)).starts_with(root);
    for name in list(table(manifest.get("workspace"))?.get("members"))? {
        let name = if let Toml::Text(name) = name { name } else { return Err(LACKS) };
        if !inside(name.split('*').next().unwrap_or_default()) {
            found.push(Finding::new(line_of(whole, name), name, OUTSIDE));
        }
    }
    let mut all = Vec::new();
    dependencies(&manifest, &mut all)?;
    for (name, how) in all {
        let how = if let Toml::Table(how, _) = how { how } else { Table::new() };
        if how.get("workspace") == Some(&Toml::Truth(true)) {
            continue; // it is judged where the workspace names it
        }
        let real = how.get("package").map_or(Ok(name.as_str()), |real| text(real).map_err(|_| LACKS))?;
        let (real, line) = (real.split(':').next().unwrap_or_default(), line_of(whole, &name));
        if let Some(path) = how.get("path") {
            if !inside(text(path)?) {
                found.push(Finding::new(line, real, OUTSIDE));
            }
        } else if how.contains_key("git") || how.contains_key("registry-index") || how.get("registry").is_some_and(|from| text(from) != Ok("crates-io")) {
            found.push(Finding::new(line, real, NOT_FROM_CRATES_IO));
        } else if !approved.packages.contains_key(real) {
            found.push(Finding::new(line, real, NOT_APPROVED));
        }
    }
    Ok(found)
}

/// Cargo.lock names every package that is built, also those that the others bring.
fn locked(whole: &str, own: &BTreeSet<String>, approved: &Approved) -> Judged<Vec<Finding>> {
    let mut found = Vec::new();
    for package in list(read(whole).map_err(|_| NO_TOML)?.get("package"))? {
        let package = table(Some(package)).map_err(|_| OTHER_KIND)?;
        let name = text(package.get("name").ok_or(NO_KEY)?)?;
        let wrong = match package.get("source") {
            None if own.contains(name) => continue,
            None => "a package that comes from nowhere in this folder",
            Some(source) if text(source) != Ok(CRATES_IO) => NOT_FROM_CRATES_IO,
            Some(_) if !approved.packages.contains_key(name) => NOT_APPROVED,
            Some(_) if matches!(package.get("checksum"), None | Some(Toml::Truth(false))) || package.get("checksum") == Some(&Toml::Text(String::new())) => {
                "a package without a checksum"
            }
            Some(_) => continue,
        };
        found.push(Finding::new(line_of(whole, name), name, wrong));
    }
    Ok(found)
}

/// The folder that a file is judged in: the outermost above it with a list, or else with a Cargo.lock, or else with a Cargo.toml, or its own. The outermost,
/// since a folder inside can be locked by itself.
fn root_of(path: &Path) -> PathBuf {
    let above: Vec<&Path> = path.ancestors().skip(1).collect();
    let holds = |name: &str| above.iter().rev().find(|folder| folder.join(name).is_file()).copied();
    [APPROVED, "Cargo.lock", "Cargo.toml"].into_iter().find_map(holds).or(above.first().copied()).unwrap_or(path).to_owned()
}

fn named(path: &Path, name: &str) -> bool {
    path.file_name().is_some_and(|own| own == name)
}

/// The files of Rust among these, without what Cargo builds: the folder `target` beside a Cargo.lock.
pub fn files(all: &[PathBuf]) -> Vec<&PathBuf> {
    let is = |path: &&PathBuf| path.is_file() && (path.extension().is_some_and(|end| end == "rs") || ["Cargo.toml", "Cargo.lock", APPROVED].iter().any(|name| named(path, name)));
    let found: Vec<&PathBuf> = all.iter().filter(is).collect();
    let built: Vec<PathBuf> = found.iter().filter(|path| named(path, "Cargo.lock")).map(|path| path.with_file_name("target")).collect();
    found.into_iter().filter(|path| !path.ancestors().skip(1).any(|above| built.iter().any(|built| built == above))).collect()
}

fn judged(path: &Path, text: &str, rules: &Rules) -> Judged<Vec<Finding>> {
    let root = root_of(path);
    let approved = Approved::new(&root)?;
    let folder = path.parent().unwrap_or(&root);
    if path.extension().is_some_and(|end| end == "rs") {
        let from_root = path.strip_prefix(&root).unwrap_or(path).to_string_lossy().replace('\\', "/");
        return Ok(source(&code(text, rules), path, &root, approved.network.contains_key(&from_root), rules));
    }
    if named(path, APPROVED) {
        return Ok(Approved::new(folder)?.wrong());
    }
    if named(path, "Cargo.toml") {
        return in_manifest(text, folder, &root, &approved);
    }
    let (mut all, mut own) = (Vec::new(), BTreeSet::new());
    super::below(&root, &mut all);
    all.sort();
    for manifest in files(&all).into_iter().filter(|path| named(path, "Cargo.toml")) {
        if let Some(Toml::Text(name)) = table(toml(manifest)?.get("package"))?.get("name") {
            own.insert(name.clone());
        }
    }
    locked(text, &own, &approved)
}

/// What is wrong in one of `files`, whose path is a whole one, in the order of its lines. The names of the shared list are not looked for here.
pub fn findings(path: &Path, text: &str, rules: &Rules) -> Vec<Finding> {
    match judged(path, text, rules) {
        Ok(found) => found.into_iter().collect::<BTreeSet<_>>().into_iter().collect(),
        // What cannot be read cannot be judged
        Err(why) => {
            let name = path.file_name().unwrap_or_default().to_string_lossy();
            vec![Finding::new(1, name, format!("which cannot be read, or {APPROVED} beside it ({why})"))]
        }
    }
}
