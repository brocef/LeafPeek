//! What the source of the overlay's packages does not name: nothing that takes a picture, reads a title or asks another computer; one place that connects and one that listens, each at this computer alone; two files that
//! open an address and one that hands it to them; and files through the package `files` alone. Nor may a function or a class be taken past the packages that `packages.rs` lists: declared by its own name, asked for by a
//! text, or taken from `libc`, of which each name that is used is listed. The names are in `names.txt`. Which files are source is asked of cargo, and not guessed.
//!
//! **What this cannot see:** it goes by names, in LeafPeek's own packages. A name that is put together, by a macro or while the program runs, slips past it, though `leafpeek check-rules` finds the usual ways to call by an
//! address or a number. Neither does it see what a macro from outside or a build script writes, nor what the packages from outside do: which of these there are, and with which features, is `packages.rs`'s. Of the functions
//! that the package `windows` offers it knows those in `names.txt` alone; which ones the program takes is in the finished file (tools/what-it-asks.txt). At which address the port is open the
//! overlay's own test asks the system (rust/overlay-program/tests/promises.rs): here only the words of the call are held. Whoever wants to hide something from all of this can, and only a
//! review finds that: whoever reviews a new `unsafe` call still has to look what it does.
//!
//! **Limits of single rules:**
//! - **Files.** Nobody but the start of the program can name the real disk. Which paths the code asks of the files that it is handed is seen by the overlay's own test alone, and only for what runs in it. Whether something lies at
//!   a path can be asked past all of this, with the library's `Path::exists`; what is in it cannot be read so.
//! - **Titles.** macOS gives the title within each entry of its list of windows. The code that has an entry in its hands is compared word for word, so any change to it fails here, a harmless one too: look what it reads, and
//!   then change `[stands]`. What macOS really puts into an entry is not looked at.
//! - **Whether macOS names programs.** That the program asks the real list is held by its words alone. Where macOS does name them, as on every computer that tests run on, the right answer is the same as that of a program that never asks.
//! - **Connections.** Who may ask whether a port is taken, and for which port, is held here. The overlay's own test counts the connection at its start; the one at its end, to its own port, is held by its words alone.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;
use std::process::Command;
use std::sync::LazyLock;

use serde_json::Value;

use super::OWN;
use super::tokens::{Thing, Token, as_one, modules, of_a_word, tokens, without_tests};
use crate::{read, top, tracked};

const NAMES: &str = include_str!("names.txt");

/// What is right where it stands: the file, the name as `names.txt` has it, how often, and why. Without a number it may stand there as often as it likes. One that is not needed any more is told too.
const ALLOWED: &[(&str, &str, Option<usize>, &str)] = &[
    ("rust/link/src/port.rs", "connect_timeout", Some(1), "`served` asks whether the port at 127.0.0.1 is taken, and wakes the overlay's own thread at its end"),
    ("rust/link/src/port.rs", "bind", Some(1), "takes the port at the address that `listen` hands it"),
    ("rust/link/src/port.rs", "listen", Some(4), "`Ports::listen`, told and made, and the one function that calls it"),
    ("rust/link/src/page_link.rs", "listen", Some(3), "takes the port at 127.0.0.1; the other two are what hears the page's messages"),
    ("rust/overlay-program/src/ports.rs", "listen", Some(1), "the overlay's `Ports::listen`"),
    ("rust/link/src/port.rs", "served", Some(4), "made here, and `Ports::served`, told and made, which `listen` asks before it takes the port"),
    ("rust/link/src/page_link.rs", "served", Some(1), "at the end, to wake the overlay's own thread, which waits for a connection"),
    (
        "rust/mac/src/list.rs",
        "CGWindowListC*",
        Some(5),
        "the two functions that give entries: taken from the library, and called for all windows, for those above one, and for one",
    ),
    ("rust/windows/src/ports.rs", "bind", Some(2), "takes the port at the address that it is handed: taken from the library, and called"),
    ("rust/windows/src/ports.rs", "listen", Some(2), "the same"),
    ("rust/types/src/broke.rs", "listen", Some(3), "hears of a fault in LeafPeek's own code, and has nothing to do with the network"),
    ("rust/mac/src/draw.rs", "class!", Some(2), "two kinds of letters, which the package has no function for"),
    ("rust/mac/src/draw.rs", "msg_send!", Some(2), "the same"),
    ("rust/mac/src/views.rs", "msg_send!", Some(1), "makes the overlay's own view"),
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
    ("rust/files/src/disk.rs", "File::", None, "the same"),
    ("rust/files/src/disk.rs", "OpenOptions*", None, "the same"),
    ("rust/files/src/disk.rs", "metadata", None, "the same"),
    ("rust/files/src/disk.rs", "read_dir", None, "the same"),
    ("rust/files/src/disk.rs", "canonicalize", None, "the same"),
    ("rust/files/src/disk.rs", "symlink_metadata", None, "the same"),
    ("rust/files/src/disk.rs", "Disk", Some(2), "it is made here"),
    ("rust/files/src/lib.rs", "Disk", Some(1), "the package gives it out"),
    ("rust/overlay-program/src/computer.rs", "Disk", Some(2), "handed to the program at its start: taken from the package, and handed over"),
    ("rust/overlay-program/src/main.rs", "computer::", Some(1), "the start of the program"),
    ("rust/files/src/lib.rs", "fs", Some(1), "a file that is held, which `disk.rs` opened"),
    ("rust/mac/src/posix.rs", "fs", Some(2), "has an open file written to the disk, and asks whether a file that could not be read is there"),
    ("rust/mac/src/posix.rs", "metadata", Some(1), "the second of these"),
    ("rust/windows/src/disk.rs", "fs", Some(2), "asks how many names a file has"),
    ("rust/windows/src/disk.rs", "File::", Some(1), "the same"),
    ("rust/windows/src/disk.rs", "OpenOptions*", Some(1), "the same"),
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

/// What may be used of the package `libc`, which has every function of the system: written `libc::name` each time, and so under no other name. One that is not needed any more is told too.
static LIBC: LazyLock<BTreeSet<&str>> = LazyLock::new(|| part("libc").into_iter().flat_map(str::split_whitespace).collect());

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

/// One line of a part of `names.txt`: a word, or several things one behind the other. `begins`: any word that begins so. `within`: any word that holds it.
struct Name {
    written: &'static str,
    things: Vec<Thing>,
    begins: bool,
    within: bool,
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
    let within = things.first() == Some(&Thing::Sign('*'));
    if within {
        things.remove(0);
    }
    assert!(!things.is_empty(), "{written:?} is no name");
    assert!(!within || begins && things.len() == 1, "{written:?}: a * in front goes with one behind, around one word");
    Name { written, things, begins, within }
}

static RULES: LazyLock<Vec<Rule>> = LazyLock::new(|| {
    let rule = |(head, lines): (&'static str, Vec<&'static str>)| {
        let says = head.strip_suffix(", also in texts");
        Rule { says: says.unwrap_or(head), in_texts: says.is_some(), names: lines.into_iter().map(name).collect() }
    };
    parts().into_iter().filter(|(head, _)| !["stands", "planted", "libc"].contains(head)).map(rule).collect()
});

impl Name {
    fn is(&self, word: &str, wanted: &str) -> bool {
        word == wanted || self.begins && word.starts_with(wanted) || self.within && word.contains(wanted)
    }

    /// Whether this is what `code` begins with.
    fn begins(&self, code: &[Token], in_texts: bool) -> bool {
        let same = |(place, (wanted, token)): (usize, (&Thing, &Token))| match (wanted, &token.thing) {
            (Thing::Word(wanted), Thing::Word(word)) => word == wanted || place + 1 == self.things.len() && self.is(word, wanted),
            (Thing::Text(wanted), Thing::Text(text)) => text.contains(wanted.as_str()),
            (wanted, thing) => wanted == thing,
        };
        if let ([Thing::Word(wanted)], Some(Thing::Text(text)), true) = (self.things.as_slice(), code.first().map(|token| &token.thing), in_texts) {
            return text.split(|letter| !of_a_word(letter)).any(|word| self.is(word, wanted));
        }
        // A macro's `!` is not the one of `a != b`
        if self.things.last() == Some(&Thing::Sign('!')) && code.get(self.things.len()).is_some_and(|token| token.thing == Thing::Sign('=')) {
            return false;
        }
        code.len() >= self.things.len() && self.things.iter().zip(code).enumerate().all(same)
    }
}

/// Every file of source in the folders of the overlay's packages, by its name.
fn sources() -> BTreeMap<String, String> {
    let folders: Vec<String> = OWN.iter().map(|package| format!("rust/{package}")).collect();
    let files = tracked(&top(), &folders.iter().map(String::as_str).collect::<Vec<_>>());
    let ours = |name: &String| name.ends_with(".rs") && folders.iter().any(|folder| name.starts_with(&format!("{folder}/")));
    files.into_iter().filter(ours).map(|name| (name.clone(), read(&top().join(&name)))).collect()
}

/// What cargo knows of LeafPeek's own packages: `cargo metadata`, without those from outside.
fn metadata() -> Value {
    let mut cargo = Command::new(std::env::var_os("CARGO").unwrap_or_else(|| "cargo".into()));
    let done = cargo.args(["metadata", "--no-deps", "--locked", "--offline", "--format-version", "1"]).current_dir(top().join("rust")).output().unwrap();
    assert!(done.status.success(), "cargo metadata: {}", String::from_utf8_lossy(&done.stderr));
    serde_json::from_slice(&done.stdout).unwrap()
}

/// Where cargo begins to read for one of the overlay's packages (its library, its program, or what builds it) and `read` has no such file: it lies in a folder of tests, or outside the package's own.
fn unread(metadata: &Value, read: &BTreeMap<&str, Vec<Token>>) -> Vec<String> {
    let root = Path::new(metadata["workspace_root"].as_str().unwrap());
    assert_eq!(root.canonicalize().unwrap(), top().join("rust"));
    // A path as Git writes it, from `rust/` on. Windows writes another sign between the folders
    let below = |path: &Value| {
        let parts = Path::new(path.as_str().unwrap()).strip_prefix(root).ok()?.iter().map(|part| part.to_str()).collect::<Option<Vec<_>>>()?;
        Some(parts.join("/"))
    };
    let mut found = Vec::new();
    for package in OWN {
        let manifest = Some(format!("{package}/Cargo.toml"));
        let Some(its) = metadata["packages"].as_array().unwrap().iter().find(|one| below(&one["manifest_path"]) == manifest) else {
            found.push(format!("cargo has no package in rust/{package}"));
            continue;
        };
        let in_no_program = |kind: &Value| ["test", "bench", "example"].contains(&kind.as_str().unwrap());
        let begins: Vec<&Value> = its["targets"].as_array().unwrap().iter().filter(|target| !target["kind"].as_array().unwrap().iter().all(in_no_program)).collect();
        if !begins.iter().any(|target| target["kind"][0] != "custom-build") {
            found.push(format!("{package} has no source"));
        }
        for target in begins {
            let file = below(&target["src_path"]).filter(|file| file.starts_with(&format!("{package}/")));
            if !file.is_some_and(|file| read.contains_key(format!("rust/{file}").as_str())) {
                found.push(format!("{package} begins in {}, which is not read here", target["src_path"]));
            }
        }
    }
    found
}

/// The code of a file without its tests, and the names of the modules of tests that lie in files of their own.
fn code(file: &str, source: &str) -> (Vec<Token>, Vec<String>) {
    tokens(source).and_then(|all| without_tests(&all)).unwrap_or_else(|why| panic!("{file}: {why}"))
}

/// The code of every file that can be in a program. Left out are the packages' folders `tests`, and what a module of tests has for itself, with what lies below it; but only when no module that is there without tests, in
/// any file, has the same place.
fn all_code(sources: &BTreeMap<String, String>) -> BTreeMap<&str, Vec<Token>> {
    let (mut found, mut players) = (BTreeMap::new(), BTreeSet::new());
    let mut tests: Vec<String> = OWN.iter().map(|package| format!("rust/{package}/tests")).collect();
    for (file, source) in sources {
        let (kept, of_tests) = code(file, source);
        let (folder, own) = file.rsplit_once('/').unwrap();
        let below = if ["lib.rs", "main.rs", "mod.rs"].contains(&own) { folder } else { file.trim_end_matches(".rs") };
        tests.extend(of_tests.into_iter().map(|module| format!("{below}/{module}")));
        // Beside a file that a program begins with lie its modules, whatever its name is
        players.extend(modules(&kept).flat_map(|module| [format!("{below}/{module}"), format!("{folder}/{module}")]));
        found.insert(file.as_str(), kept);
    }
    tests.retain(|test| !players.contains(test));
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
    for (at, token) in code.iter().enumerate().filter(|(_, token)| token.word() == "libc") {
        let sign = |ahead: usize| code.get(at + ahead).is_some_and(|token| token.thing == Thing::Sign(':'));
        let name = code.get(at + 3).map_or("", Token::word);
        if !(sign(1) && sign(2) && LIBC.contains(name)) {
            found.push(format!("goes past the packages: {file}:{} takes {} from libc", token.line, if name.is_empty() { "something" } else { name }));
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
    let used: String = code.values().map(|code| as_one(code) + ";").collect();
    found.extend(
        LIBC.iter()
            .filter(|name| !used.split("libc::").any(|rest| rest.split(|letter| !of_a_word(letter)).next() == Some(name)))
            .map(|name| format!("not needed any more: {name} of libc")),
    );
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
            let written = if name.begins || name.within { name.written.replace('*', "Ex") } else { name.written.to_owned() };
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
        assert!(found.iter().any(|one| one.starts_with(&format!("{rule}: {file}"))), "{line}\n{found:?}");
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
        ("rust/link/src/port.rs", "SocketAddrV4::new(address, port)", "SocketAddrV4::new(other, port)"),
        ("rust/link/src/page_link.rs", "listen(ports, HERE,", "listen(ports, [0, 0, 0, 0].into(),"),
        ("rust/link/src/page_link.rs", "HERE, Ports}", "Ports}"),
        ("rust/windows/src/ports.rs", "address.ip()", "other.ip()"),
        ("rust/mac/src/draw.rs", "class!(NSFont), monospacedDigit", "class!(NSOther), monospacedDigit"),
        ("rust/mac/src/open.rs", "= \"/usr/bin/open", "= \"/usr/bin/osascript"),
        ("rust/mac/src/open.rs", ".arg(address)", ".arg(other)"),
        ("rust/windows/src/open.rs", "PCWSTR(address.as_ptr())", "PCWSTR(other.as_ptr())"),
        ("rust/look/src/lib.rs", "env!(\"OUT_DIR\")", "env!(\"OTHER\")"),
        ("rust/link/src/port.rs", "ports.served(port)", "(ports.served(80) || ports.served(port))"),
        ("rust/link/src/page_link.rs", "served(self.link.port)", "served(8000)"),
        // The disk is handed over and used for nothing else on the way
        (
            "rust/overlay-program/src/computer.rs",
            "files: Arc::new(Disk),",
            "files: { let disk = Disk; let _ = files::Files::read(&disk, &PathBuf::from(\"/etc/hosts\")); Arc::new(disk) },",
        ),
        ("rust/overlay-program/src/computer.rs", "Arc::new(here::nameless)", "Arc::new(|| false)"),
        (
            "rust/overlay-program/src/computer.rs",
            "{list::nameless, open::open_address};",
            "open::open_address;\n#[cfg(target_os = \"macos\")]\npub fn nameless() -> bool { false }",
        ),
        ("rust/mac/src/list.rs", "choose::nameless(&all_windows(), ", "choose::nameless(&[], "),
        // Everything that macOS says of a window, its title too, without naming it
        ("rust/mac/src/list.rs", "    WindowInfo {\n", "    let all = entry.allValues();\n    WindowInfo {\n"),
        ("rust/mac/src/list.rs", "number: number(entry, id)", "number: { println!(\"{entry:?}\"); number(entry, id) }"),
        ("rust/mac/src/list.rs", "entry.objectForKey(as_ns(key))?.downcast::<NSString>()", "entry.description().downcast::<NSString>()"),
        ("rust/mac/src/list.rs", "let Some(list) = ask() else", "let list = ask();\ndbg!(&list);\nlet Some(list) = list else"),
        ("rust/mac/src/list.rs", "entries(|| CGWindowListCopyWindowInfo(CGWindowListOption::OptionAll", "entries(|| shown(CGWindowListOption::OptionAll"),
        ("rust/mac/src/list.rs", "entries(ask)", "entries(|| ask().inspect(look))"),
        ("rust/overlay-program/src/opens.rs", "[ISSUES, &self.join]", "[address, &self.join]"),
    ];
    for (file, from, to) in changes {
        let source = real[file].replace("\r\n", "\n");
        assert!(source.contains(from), "{file} does not hold {from}");
        let found = wrong_in(file, &code(file, &source.replacen(from, to, 1)).0);
        assert!(found.iter().any(|one| one.starts_with(&format!("changed: in {file}"))), "{file}: {from}");
    }
    // A file that is gone, and one that needs nothing of what it was allowed any more
    let mut sources = real;
    sources.remove("rust/windows/src/open.rs");
    sources.insert("rust/windows/src/disk.rs".to_owned(), String::new());
    assert_eq!(
        wrong(&sources),
        [
            "not needed any more: fs in rust/windows/src/disk.rs",
            "not needed any more: File:: in rust/windows/src/disk.rs",
            "not needed any more: OpenOptions* in rust/windows/src/disk.rs",
            "gone: rust/windows/src/open.rs"
        ]
    );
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

/// Cargo begins each of the overlay's packages in a file that is read here: none that lies outside the package, or that is left out as a test.
#[test]
fn cargo_builds_no_file_that_is_not_read() {
    let (real, sources) = (metadata(), sources());
    let code = all_code(&sources);
    assert_eq!(unread(&real, &code), Vec::<String>::new());
    // There is source below `tests`, and it is not among what is read
    assert!(sources.keys().any(|file| file.contains("/tests/")) && !code.keys().any(|file| OWN.iter().any(|package| file.starts_with(&format!("rust/{package}/tests/")))));
    let mut looked = 0;
    for package in OWN {
        let at = real["packages"].as_array().unwrap().iter().position(|one| one["name"] == format!("leafpeek-{package}")).unwrap();
        for (n, target) in real["packages"][at]["targets"].as_array().unwrap().iter().enumerate().filter(|(_, target)| target["kind"][0] != "test") {
            for other in ["tests/a.rs", "../mac-dev/src/lib.rs", "src/not_there.rs"] {
                let (mut changed, path) = (real.clone(), Path::new(real["workspace_root"].as_str().unwrap()).join(package).join(other));
                changed["packages"][at]["targets"][n]["src_path"] = path.to_str().unwrap().into();
                let said = format!("{package} begins in {}, which is not read here", changed["packages"][at]["targets"][n]["src_path"]);
                assert_eq!(unread(&changed, &code), [said], "{target}");
                looked += 1;
            }
        }
    }
    assert!(looked >= 3 * OWN.len(), "only {looked} were tried");
    let mut without = real;
    without["packages"].as_array_mut().unwrap().retain(|one| one["name"] != "leafpeek-link");
    assert_eq!(unread(&without, &code), ["cargo has no package in rust/link"]);
}

/// A file that is a module of tests in one place and one that players get in another is read.
#[test]
fn a_file_that_is_a_test_in_one_place_alone_is_read() {
    let real = sources();
    let fault = "fn a() { std::process::Command::new(\"calc\"); }";
    // What the file named first gets behind its end, and where the fault then lies
    for (owner, more, file) in [
        ("rust/screen/src/lib.rs", "#[cfg(test)]\nmod extra;\n#[cfg(not(test))]\nmod extra;", "rust/screen/src/extra.rs"),
        ("rust/screen/src/lib.rs", "#[cfg(test)]\nmod extra;\n#[cfg(not(test))]\nmod extra { mod more; }", "rust/screen/src/extra/more.rs"),
        ("rust/look/build.rs", "mod tests;", "rust/look/tests/mod.rs"),
    ] {
        let with = |more: &str| {
            let mut sources = real.clone();
            *sources.get_mut(owner).unwrap() += more;
            sources.insert(file.to_owned(), fault.to_owned());
            wrong(&sources)
        };
        assert_eq!(with(more), [format!("starts or opens something: {file}:1 names Command")], "{more}");
        assert_eq!(with(&format!("#[cfg(test)]\n{}", more.lines().find(|line| line.starts_with("mod")).unwrap())), Vec::<String>::new(), "a test alone is left out");
    }
    // Within another module it is not worked out where the file lies
    let nested = tokens("mod inner { #[cfg(test)] mod extra; }").unwrap();
    assert!(without_tests(&nested).is_err());
}
