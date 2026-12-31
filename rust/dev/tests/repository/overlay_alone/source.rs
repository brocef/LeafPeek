//! What the source of the overlay's packages does not name: nothing that takes a picture, reads a title or asks another computer; one place that connects, and only to this computer; two files that open an address and
//! one that hands it to them; and files through the package `files` alone. The names are in `names.txt`.
//!
//! **What this cannot see:** it goes by names, in LeafPeek's own packages. A function that is reached by a number or by a name that is put together while the program runs slips past it, though `leafpeek check-rules`
//! finds the usual ways to do so. Neither does it see what a macro or a build script writes, nor what the packages from outside do: which of these there are, and with which features, is `packages.rs`'s. Whoever
//! reviews a new `unsafe` call still has to look what it does.

use std::collections::{BTreeMap, BTreeSet};
use std::sync::LazyLock;

use super::OWN;
use super::tokens::{Thing, Token, as_one, of_a_word, tokens, without_tests};
use crate::{read, top, tracked};

const NAMES: &str = include_str!("names.txt");

/// What is right where it stands: the file, the name as `names.txt` has it, how often, and why. Without a number it may stand there as often as it likes. One that is not needed any more is told too.
const ALLOWED: &[(&str, &str, Option<usize>, &str)] = &[
    ("rust/link/src/port.rs", "connect_timeout", Some(1), "`served` asks whether the port at 127.0.0.1 is taken, and wakes the overlay's own thread at its end"),
    ("rust/mac/src/open.rs", "Command", Some(2), "`/usr/bin/open`, the one program that the overlay starts: taken from the library, and called"),
    ("rust/mac/src/open.rs", "arg", Some(1), "the address is that program's only word"),
    ("rust/mac/src/open.rs", "\"/bin/\"", Some(1), "that program's own place"),
    ("rust/windows/src/open.rs", "ShellExecute*", Some(2), "Windows opens an address: taken from the library, and called"),
    ("rust/mac/src/open.rs", "open_address", Some(1), "it is made here"),
    ("rust/windows/src/open.rs", "open_address", Some(1), "it is made here"),
    ("rust/overlay-program/src/computer.rs", "open_address", Some(6), "chooses this system's, and refuses on Linux"),
    ("rust/overlay-program/src/start.rs", "open_address", Some(1), "holds it, so that a test can put its own there"),
    ("rust/overlay-program/src/start.rs", "OpenAddress", Some(2), "the same"),
    ("rust/overlay-program/src/page.rs", "open_address", Some(1), "hands it to `opens`"),
    ("rust/overlay-program/src/opens.rs", "OpenAddress", Some(3), "the one place that calls it, for two addresses alone; its own tests try others"),
    ("rust/files/src/disk.rs", "fs", None, "this is where the overlay's files are read and written"),
    ("rust/files/src/disk.rs", "read_dir", None, "the same"),
    ("rust/files/src/disk.rs", "canonicalize", None, "the same"),
    ("rust/files/src/disk.rs", "symlink_metadata", None, "the same"),
    ("rust/files/src/lib.rs", "fs", Some(1), "a file that is held, which `disk.rs` opened"),
    ("rust/mac/src/posix.rs", "fs", Some(2), "has an open file written to the disk, and asks whether a file that could not be read is there"),
    ("rust/windows/src/disk.rs", "fs", Some(2), "asks how many names a file has"),
    ("rust/system/src/programs.rs", "fs", Some(1), "the kind of file that a program's output is, for the developers' packages: nothing is opened"),
    ("rust/system/src/keep_out.rs", "canonicalize", Some(1), "keeps tests out of the player's files; it does nothing in what is given out"),
    ("rust/look/build.rs", "fs", Some(2), BUILDING),
    ("rust/picture/build.rs", "fs", Some(3), BUILDING),
    ("rust/telling/build.rs", "fs", Some(2), BUILDING),
    ("rust/look/build.rs", "#[path", Some(1), "a file of its own package"),
    ("rust/look/src/lib.rs", "include!", Some(1), WRITTEN),
    ("rust/picture/src/letters.rs", "include!", Some(1), WRITTEN),
    ("rust/telling/src/now/words.rs", "include!", Some(1), WRITTEN),
    (
        "rust/system/src/web.rs",
        "osmsdataexplorer",
        Some(1),
        "the address that the developers' packages ask for items' icons. Nothing here asks it, and the finished program does not hold it",
    ),
];
const BUILDING: &str = "while LeafPeek is built: it writes a file of source into Cargo's own folder, and is in no program";
const WRITTEN: &str = "what its build script wrote";

/// Code that has to stand in a file once, word for word but for spaces, since the rules rest on it: they count that something is called, and here is with what. The file, and the code.
static STANDS: LazyLock<Vec<(&str, &str)>> = LazyLock::new(|| part("stands").into_iter().map(|line| line.split_once(" | ").unwrap()).collect());

/// The files of the overlay's packages that `rust/approved.toml` lets use the network, without those of tests. `leafpeek check-rules` finds any other that does.
const NETWORK: &[&str] = &[
    "link/Cargo.toml",
    "link/src/page_link.rs",
    "link/src/page_link/handshake.rs",
    "link/src/page_link/tests.rs",
    "link/src/page_link/wire.rs",
    "link/src/port.rs",
    "link/src/sending.rs",
    "overlay-program/Cargo.toml", // for its tests alone, which packages.rs shows: they are not among what the program is built from
    "overlay-program/src/ports.rs",
    "windows/src/ports.rs",
];

/// One line of a part of `names.txt`: a word, or several things one behind the other. `begins`: any word that begins so.
struct Name {
    written: &'static str,
    things: Vec<Thing>,
    begins: bool,
}

struct Rule {
    says: &'static str,
    in_texts: bool,
    names: Vec<Name>,
}

/// The lines of the file, each part under its head.
fn parts() -> Vec<(&'static str, Vec<&'static str>)> {
    let mut parts: Vec<(&str, Vec<&str>)> = Vec::new();
    for line in NAMES.lines().filter(|line| !line.is_empty() && *line != "#" && !line.starts_with("# ")) {
        match (line.strip_prefix('[').and_then(|line| line.strip_suffix(']')), parts.last_mut()) {
            (Some(head), _) => parts.push((head, Vec::new())),
            (None, Some((_, lines))) => lines.push(line),
            (None, None) => panic!("{line} stands under no rule"),
        }
    }
    parts
}

fn part(name: &str) -> Vec<&'static str> {
    parts().into_iter().find(|(head, _)| *head == name).unwrap_or_else(|| panic!("there is no [{name}]")).1
}

fn name(written: &'static str) -> Name {
    let mut things: Vec<Thing> = tokens(written).unwrap().into_iter().map(|token| token.thing).collect();
    let begins = things.last() == Some(&Thing::Sign('*'));
    if begins {
        things.pop();
    }
    assert!(!things.is_empty(), "{written:?} is no name");
    Name { written, things, begins }
}

static RULES: LazyLock<Vec<Rule>> = LazyLock::new(|| {
    let rule = |(head, lines): (&'static str, Vec<&'static str>)| {
        let says = head.strip_suffix(", also in texts");
        Rule { says: says.unwrap_or(head), in_texts: says.is_some(), names: lines.into_iter().map(name).collect() }
    };
    parts().into_iter().filter(|(head, _)| !["stands", "planted"].contains(head)).map(rule).collect()
});

impl Name {
    /// Whether this is what `code` begins with.
    fn begins(&self, code: &[Token], in_texts: bool) -> bool {
        let same = |(place, (wanted, token)): (usize, (&Thing, &Token))| match (wanted, &token.thing) {
            (Thing::Word(wanted), Thing::Word(word)) => word == wanted || self.begins && place + 1 == self.things.len() && word.starts_with(wanted.as_str()),
            (Thing::Text(wanted), Thing::Text(text)) => text.contains(wanted.as_str()),
            (wanted, thing) => wanted == thing,
        };
        if let ([Thing::Word(wanted)], Some(Thing::Text(text)), true) = (self.things.as_slice(), code.first().map(|token| &token.thing), in_texts) {
            return text.split(|letter| !of_a_word(letter)).any(|word| word == wanted || self.begins && word.starts_with(wanted.as_str()));
        }
        code.len() >= self.things.len() && self.things.iter().zip(code).enumerate().all(same)
    }
}

/// The source of the overlay's packages by the files' names: each `.rs` below `src/`, and what builds the package. Their folders `tests` are left out, which are in no program.
fn sources() -> BTreeMap<String, String> {
    let folders: Vec<String> = OWN.iter().map(|package| format!("rust/{package}")).collect();
    let files = tracked(&top(), &folders.iter().map(String::as_str).collect::<Vec<_>>());
    let ours = |name: &String| name.ends_with(".rs") && folders.iter().any(|folder| !name.starts_with(&format!("{folder}/tests/")) && name.starts_with(&format!("{folder}/")));
    let found: BTreeMap<String, String> = files.into_iter().filter(ours).map(|name| (name.clone(), read(&top().join(&name)))).collect();
    for folder in folders {
        assert!(["lib.rs", "main.rs"].iter().any(|file| found.contains_key(&format!("{folder}/src/{file}"))), "{folder} has no source");
    }
    found
}

/// The code of a file without its tests, and the names of the modules of tests that lie in files of their own.
fn code(file: &str, source: &str) -> (Vec<Token>, Vec<String>) {
    tokens(source).and_then(|all| without_tests(&all)).unwrap_or_else(|why| panic!("{file}: {why}"))
}

/// The code of every file. One that a module of tests has for itself is left out whole, with what lies below it.
fn all_code(sources: &BTreeMap<String, String>) -> BTreeMap<&str, Vec<Token>> {
    let (mut found, mut tests) = (BTreeMap::new(), Vec::new());
    for (file, source) in sources {
        let (kept, modules) = code(file, source);
        let (folder, own) = file.rsplit_once('/').unwrap();
        let below = if ["lib.rs", "main.rs", "mod.rs"].contains(&own) { folder } else { file.trim_end_matches(".rs") };
        tests.extend(modules.into_iter().map(|module| format!("{below}/{module}")));
        found.insert(file.as_str(), kept);
    }
    found.retain(|file, _| !tests.iter().any(|test| file.strip_prefix(test.as_str()).is_some_and(|rest| rest == ".rs" || rest.starts_with('/'))));
    found
}

/// What breaks a rule in this file, each with the rule's name first.
fn wrong_in(file: &str, code: &[Token]) -> Vec<String> {
    let mut found = Vec::new();
    for (rule, name) in RULES.iter().flat_map(|rule| rule.names.iter().map(move |name| (rule, name))) {
        let lines: Vec<usize> = (0..code.len()).filter(|at| name.begins(&code[*at..], rule.in_texts)).map(|at| code[at].line).collect();
        match ALLOWED.iter().find(|(its, written, ..)| *its == file && *written == name.written) {
            None => found.extend(lines.iter().map(|line| format!("{}: {file}:{line} names {}", rule.says, name.written))),
            Some(_) if lines.is_empty() => found.push(format!("not needed any more: {} in {file}", name.written)),
            Some((_, _, Some(times), _)) if *times != lines.len() => {
                found.push(format!("{}: {file} names {} {} times, in lines {lines:?}, where {times} are allowed", rule.says, name.written, lines.len()));
            }
            Some(_) => {}
        }
    }
    let line = as_one(code);
    let changed = STANDS.iter().filter(|(its, piece)| *its == file && line.matches(piece).count() != 1);
    found.extend(changed.map(|(_, piece)| format!("changed: in {file} does not stand once: {piece}")));
    found
}

fn wrong(sources: &BTreeMap<String, String>) -> Vec<String> {
    let code = all_code(sources);
    let mut found: Vec<String> = code.iter().flat_map(|(file, code)| wrong_in(file, code)).collect();
    let named: BTreeSet<&str> = ALLOWED.iter().map(|(file, ..)| *file).chain(STANDS.iter().map(|(file, _)| *file)).collect();
    found.extend(named.iter().filter(|file| !code.contains_key(*file)).map(|file| format!("gone: {file}")));
    let names: BTreeSet<&str> = RULES.iter().flat_map(|rule| &rule.names).map(|name| name.written).collect();
    found.extend(ALLOWED.iter().filter(|(_, name, ..)| !names.contains(name)).map(|(file, name, ..)| format!("no rule has {name}, which is allowed in {file}")));
    found
}

#[test]
fn the_source_of_the_overlay_s_packages_keeps_every_rule() {
    let found = wrong(&sources());
    assert!(found.is_empty(), "{}", found.join("\n"));
}

/// Every name of every rule, written behind the code of a file where nothing is allowed: as a call, and in a text where that counts.
#[test]
fn every_name_is_found() {
    let mut looked = 0;
    for rule in RULES.iter() {
        assert!(!rule.names.is_empty(), "{} has no names", rule.says);
        for name in &rule.names {
            let written = if name.begins { name.written.replace('*', "Ex") } else { name.written.to_owned() };
            let mut lines = vec![format!("fn a() {{ {written} (b); }}")];
            if rule.in_texts && matches!(name.things.as_slice(), [Thing::Word(_)]) {
                lines.push(format!("const A: &CStr = c\"b.{written}\";"));
            }
            for line in lines {
                let found = wrong_in("a.rs", &code("a.rs", &line).0);
                assert!(found.contains(&format!("{}: a.rs:1 names {}", rule.says, name.written)), "{line}: {found:?}");
                looked += 1;
            }
        }
    }
    assert!(looked > 200, "only {looked} were tried");
}

/// The lines under `[planted]`, each put behind the tests at the end of the real file that it names, where what stands there counts again.
#[test]
fn each_planted_fault_is_found() {
    let real = sources();
    let planted = part("planted");
    for line in &planted {
        let [rule, file, fault] = line.splitn(3, " | ").collect::<Vec<_>>()[..] else { panic!("{line}") };
        let source = real.get(file).unwrap_or_else(|| panic!("there is no {file}"));
        let found = wrong_in(file, &code(file, &(source.clone() + &fault.replace("\\n", "\n"))).0);
        assert!(matches!(found.as_slice(), [one] if one.starts_with(&format!("{rule}: {file}"))), "{line}\n{found:?}");
    }
    for rule in RULES.iter() {
        assert!(planted.iter().any(|line| line.starts_with(rule.says)), "nothing was planted for: {}", rule.says);
    }
}

/// The same line in a comment, in a test and in a file of tests is no fault.
#[test]
fn what_no_player_gets_is_no_fault() {
    let real = sources();
    let call = "Stream::connect(there)";
    for line in [format!("// {call}\n"), format!("/* {call} */"), format!("#[cfg(test)]\nmod more {{ fn a() {{ {call} }} }}\n")] {
        let mut sources = real.clone();
        sources.get_mut("rust/link/src/page_link/wire.rs").unwrap().push_str(&line);
        assert_eq!(wrong(&sources), Vec::<String>::new(), "{line}");
    }
    let tests = "rust/link/src/page_link/tests.rs";
    assert!(real[tests].contains("Stream::connect(") && !all_code(&real).contains_key(tests));
    // Without the line that says so it is a file like any other
    let mut sources = real.clone();
    let owner = sources.get_mut("rust/link/src/page_link.rs").unwrap();
    *owner = owner.replace("\r\n", "\n").replace("#[cfg(test)]\nmod tests;", "mod tests;");
    assert!(wrong(&sources).iter().any(|one| one.starts_with(&format!("opens a connection: {tests}"))));
}

/// What the rules rest on is changed: another address, another program, another choice.
#[test]
fn a_change_of_what_the_rules_rest_on_is_found() {
    let real = sources();
    let changes = [
        ("rust/link/src/port.rs", "Ipv4Addr::LOCALHOST", "Ipv4Addr::BROADCAST"),
        ("rust/link/src/port.rs", "(HERE, port)", "(there, port)"),
        ("rust/mac/src/open.rs", "= \"/usr/bin/open", "= \"/usr/bin/osascript"),
        ("rust/mac/src/open.rs", ".arg(address)", ".arg(other)"),
        ("rust/windows/src/open.rs", "PCWSTR(address.as_ptr())", "PCWSTR(other.as_ptr())"),
        ("rust/look/src/lib.rs", "env!(\"OUT_DIR\")", "env!(\"OTHER\")"),
        ("rust/overlay-program/src/opens.rs", "[ISSUES, &self.join]", "[address, &self.join]"),
    ];
    for (file, from, to) in changes {
        assert!(real[file].contains(from), "{file} does not hold {from}");
        let found = wrong_in(file, &code(file, &real[file].replacen(from, to, 1)).0);
        assert!(found.iter().any(|one| one.starts_with(&format!("changed: in {file}"))), "{file}: {from}");
    }
    // A file that is gone, and one that needs nothing of what it was allowed any more
    let mut sources = real;
    sources.remove("rust/windows/src/open.rs");
    sources.insert("rust/windows/src/disk.rs".to_owned(), String::new());
    assert_eq!(wrong(&sources), ["not needed any more: fs in rust/windows/src/disk.rs", "gone: rust/windows/src/open.rs"]);
}

/// The files under `[network]` that lie in the overlay's packages, without their folders `tests`.
fn network(approved: &str) -> Vec<&str> {
    let part = approved.lines().skip_while(|line| *line != "[network]").skip(1).take_while(|line| !line.starts_with('['));
    let mut files: Vec<&str> = part.filter_map(|line| line.strip_prefix('"')?.split('"').next()).collect();
    files.retain(|file| file.split_once('/').is_some_and(|(package, rest)| OWN.contains(&package) && !rest.starts_with("tests/")));
    files.sort_unstable();
    files
}

#[test]
fn only_the_link_and_what_takes_its_port_may_use_the_network() {
    let approved = read(&top().join("rust/approved.toml")).replace("\r\n", "\n");
    assert_eq!(network(&approved), NETWORK);
    let more = approved.replace("[network]\n", "[network]\n\"mac/src/draw.rs\" = \"for a trial\"\n");
    assert!(network(&more).contains(&"mac/src/draw.rs"));
}

/// A package can name a file of source outside its own folder, which nothing above would read.
#[test]
fn no_package_takes_a_file_from_outside_its_folder() {
    let outside = |manifest: &str| manifest.lines().any(|line| line.split('#').next().unwrap_or_default().contains(".."));
    for package in OWN {
        assert!(!outside(&read(&top().join(format!("rust/{package}/Cargo.toml")))), "{package}");
    }
    assert!(outside("[lib]\npath = \"../mac-dev/src/lib.rs\""));
}
