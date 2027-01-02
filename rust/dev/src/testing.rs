//! `leafpeek-dev test`: runs LeafPeek's tests in Rust as `cargo test --workspace` does, but several test programs side by side, then the tests of times alone,
//! and compares every answer book. Takes the place of `tools/test.py`.
//!
//! **A test of a time** has `timing_` in its name, such as `timing_a_part_is_quicker_than_a_picture`. It is left out while others run, since their load would
//! decide it, and runs afterwards with nothing beside it. `cargo test` alone runs it among the others.
//!
//! All of them run where they cannot touch the player's files: see `keeping_out`.

use std::collections::{BTreeSet, VecDeque};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::{Mutex, PoisonError};
use std::time::Instant;

use types::Json;

use crate::keeping_out::KeepingOut;
use crate::making::repository::Repository;
use crate::players_files::{Listed, told_by_kind};

pub const HELP: &str = "leafpeek-dev test [<package>...] [--at-once <number>]
    Runs all tests in Rust, then those that measure times, alone, compares all answer books, and lets no warning of clippy pass. With packages (overlay, market, ...) it runs their tests only,
    neither a book nor clippy. --at-once: how many test programs run side by side (default: half of the processors, 5 at most). Start it in rust/ as `cargo dev test`.
leafpeek-dev test --books
    Compares the answer books only.";

/// The mark of a test of a time, anywhere in its name.
const TIMING: &str = "timing_";

/// The books of plugins that are written in TypeScript, each with the test that plays it: `npm test` runs that one.
const IN_TYPESCRIPT: [(&str, &str); 5] = [
    ("debugger-pictures.jsonl.gz", "plugins/test/debugger-book.test.ts"),
    ("debugger.jsonl", "plugins/test/debugger-book.test.ts"),
    ("quester.jsonl", "plugins/test/books.test.ts"),
    ("tracker-played.jsonl.gz", "plugins/test/trackers-book.ts"),
    ("tracker.jsonl", "plugins/test/progression-tracker-bag.test.ts"),
];

/// The test program that compares books, for whoever runs `cargo test` alone. It is left out where all books are compared anyway.
const OF_BOOKS: &str = "program_books";

/// Each answer book in `rust/books/`, with the command that compares it and the folder below the repository in which its pictures lie, if it has any.
const BOOKS: [(&str, &str, Option<&str>); 41] = [
    ("before-play.jsonl", "functions", None),
    ("commands.jsonl.gz", "commands", Some("")),
    ("cutting.jsonl.gz", "cutting", None),
    ("descriptions.jsonl", "functions", None),
    ("development.jsonl.gz", "development", None),
    ("engine.jsonl.gz", "functions", None),
    ("engine_runs.jsonl.gz", "engine", Some("")),
    ("functions.jsonl", "functions", None),
    ("ground.jsonl", "ground", None),
    ("guides.jsonl", "guides", None),
    ("helpers.jsonl", "functions", None),
    ("hidden.jsonl.gz", "hidden", None),
    ("host-loop.jsonl", "host", None),
    ("host-plugins.jsonl.gz", "plugins", None),
    ("host-process.jsonl.gz", "host-books", None),
    ("inventory.jsonl", "functions", None),
    ("mac.jsonl", "mac", None),
    ("made.jsonl", "books", Some("")),
    ("making.jsonl.gz", "making", None),
    ("market-held.jsonl.gz", "evenings", None),
    ("market-played.jsonl.gz", "played", None),
    ("market-refused.jsonl.gz", "played", None),
    ("market-store-now.jsonl.gz", "market-now", None),
    ("market-store.jsonl.gz", "market-store", None),
    ("market-together.jsonl.gz", "together", None),
    ("market-visits-now.jsonl.gz", "market-now", None),
    ("market-visits.jsonl.gz", "visits", None),
    ("market.jsonl.gz", "evenings", None),
    ("messages.jsonl", "functions", None),
    ("overlay.jsonl.gz", "overlay", None),
    ("panels.jsonl", "books", Some("")),
    ("player-shop.jsonl", "functions", None),
    ("plugin-protocol.jsonl.gz", "host-books", None),
    ("recordings.jsonl.gz", "recordings", None),
    ("rules.jsonl", "rules", None),
    ("server.jsonl", "server", None),
    ("settings.jsonl.gz", "host-books", None),
    ("showable.jsonl", "showable", Some("rust/books/showable")),
    ("tracker.jsonl", "through-overlay", None),
    ("windows.jsonl.gz", "windows", None),
    ("words.jsonl", "words", None),
];

/// Something to run: a test program, the examples in the documentation, or a book.
struct Job {
    name: String,
    command: Command,
}

struct Ran {
    name: String,
    well: bool,
    said: String,
    seconds: f64,
}

impl Ran {
    /// How many tests of this kind the program names in its last lines, such as "12 passed".
    fn tests(&self, kind: &str) -> usize {
        let results = self.said.lines().filter(|line| line.starts_with("test result"));
        results.filter_map(|line| line.split([';', '.']).find_map(|part| part.trim().strip_suffix(kind)?.trim().parse::<usize>().ok())).sum()
    }
}

/// With these words a test says that it could look at nothing on this computer: which test, and what is missing. It passes all the same.
const NOTHING: &str = "LOOKED AT NOTHING: ";

/// What tests said so.
fn looked_at_nothing(ran: &[Ran]) -> BTreeSet<&str> {
    ran.iter().flat_map(|ran| ran.said.lines()).filter_map(|line| line.strip_prefix(NOTHING)).collect()
}

struct Asked {
    packages: Vec<String>,
    at_once: usize,
    only_books: bool,
}

fn asked(words: &[String]) -> Result<Asked, String> {
    let processors = std::thread::available_parallelism().map_or(1, usize::from);
    let (mut found, mut words) = (Asked { packages: Vec::new(), at_once: (processors / 2).clamp(1, 5), only_books: false }, words.iter());
    while let Some(word) = words.next() {
        match word.as_str() {
            "--books" => found.only_books = true,
            "--at-once" => {
                let number = words.next().and_then(|number| number.parse().ok()).filter(|&number| number > 0);
                found.at_once = number.ok_or("--at-once needs a whole number above 0")?;
            }
            option if option.starts_with('-') => return Err(format!("unknown option {option}\n\n{HELP}")),
            package if package.starts_with("leafpeek") => found.packages.push(package.to_owned()),
            package => found.packages.push(format!("leafpeek-{package}")),
        }
    }
    if found.only_books && !found.packages.is_empty() {
        return Err(format!("--books compares all books, and takes no package\n\n{HELP}"));
    }
    Ok(found)
}

/// What a build made: programs, and the names of the packages with a library, whose documentation can hold examples.
#[derive(Default)]
struct Built {
    /// Each test program's name and the folder of its package.
    tests: Vec<(String, PathBuf, PathBuf)>,
    libraries: BTreeSet<String>,
    /// This program, as it is built from the files as they are now.
    own: Option<PathBuf>,
}

/// The features of the package for web pages. The full run has them, since `leafpeek-dev` asks for them. For that package alone cargo would leave them out, and with them most of its tests.
const OF_WEB: [&str; 4] = ["leafpeek-web/page", "leafpeek-web/proof", "leafpeek-web/tried", "leafpeek-web/development"];

/// The features that these packages are tested with. Not `--all-features`: that would hold for every package that is named.
fn features(packages: &[String]) -> impl Iterator<Item = &'static str> {
    let web = packages.iter().any(|name| name == "leafpeek-web");
    OF_WEB.into_iter().filter(move |_| web).flat_map(|feature| ["--features", feature])
}

/// Runs cargo in `rust/`, which says which compiler and options count. Its warnings and its progress go to the terminal.
fn build(rust: &Path, words: &[&str], packages: &[String]) -> Result<Built, String> {
    let mut command = cargo(rust);
    command.args(words).arg("--message-format=json-render-diagnostics").args(packages.iter().flat_map(|name| ["-p", name.as_str()])).args(features(packages));
    let done = command.stdin(Stdio::null()).stderr(Stdio::inherit()).output().map_err(|error| format!("cargo cannot be started: {error}"))?;
    if !done.status.success() {
        return Err("the build failed".to_owned());
    }
    let mut built = Built::default();
    for line in String::from_utf8_lossy(&done.stdout).lines().filter(|line| line.starts_with('{')) {
        let told = Json::parse(line)?;
        if told.get("reason").and_then(Json::text) != Some("compiler-artifact") {
            continue;
        }
        let of = |object: &str, name: &str| told.get(object).and_then(|found| found.get(name)).cloned();
        let text = |name: &str| told.get(name).and_then(Json::text).map(PathBuf::from);
        let name = of("target", "name").and_then(|name| name.text().map(str::to_owned)).unwrap_or_default();
        let (Some(manifest), folder) = (text("manifest_path"), rust) else { continue };
        let Some(package) = manifest.parent().filter(|package| package.starts_with(folder)) else { continue };
        let kinds = of("target", "kind").and_then(|kinds| kinds.list().map(<[Json]>::to_vec)).unwrap_or_default();
        if kinds.iter().any(|kind| kind.text() == Some("lib")) {
            built.libraries.insert(told.get("package_id").and_then(Json::text).unwrap_or_default().to_owned());
        }
        match text("executable") {
            Some(program) if of("profile", "test").and_then(|test| test.truth()) == Some(true) => built.tests.push((name, program, package.to_owned())),
            Some(program) if name == env!("CARGO_PKG_NAME") => built.own = Some(program),
            _ => {}
        }
    }
    Ok(built)
}

fn cargo(rust: &Path) -> Command {
    let mut command = Command::new(std::env::var_os("CARGO").unwrap_or_else(|| "cargo".into()));
    command.current_dir(rust);
    command
}

/// A test program started as cargo starts it: in its package's folder, which it is told of.
fn test((name, program, package): &(String, PathBuf, PathBuf), words: &[&str], kept: &KeepingOut) -> Job {
    let mut command = Command::new(program);
    command.args(words).arg("-q").current_dir(package).env("CARGO_MANIFEST_DIR", package);
    let folder = package.file_name().unwrap_or_default().to_string_lossy();
    Job { name: format!("{folder}: {name}"), command: kept.around(&command, false) }
}

/// A job for each book. The error: a file in `rust/books/` that this list lacks would never be compared.
fn books(top: &Path, own: &Path) -> Result<Vec<Job>, String> {
    let folder = top.join("rust/books");
    let entries = std::fs::read_dir(&folder).map_err(|error| format!("{}: {error}", folder.display()))?;
    let there: BTreeSet<String> = entries.flatten().map(|entry| entry.file_name().to_string_lossy().into_owned()).filter(|name| is_book(name)).collect();
    let listed: BTreeSet<String> = BOOKS.iter().map(|(name, ..)| *name).chain(IN_TYPESCRIPT.iter().map(|(name, _)| *name)).map(str::to_owned).collect();
    if there != listed {
        let wrong: Vec<&str> = there.symmetric_difference(&listed).map(String::as_str).collect();
        return Err(format!("the list of books in rust/dev/src/testing.rs and the folder rust/books differ: {}", wrong.join(", ")));
    }
    let job = |(book, how, pictures): &(&str, &str, Option<&str>)| {
        let mut command = Command::new(own);
        command.arg(how).arg(folder.join(book)).current_dir(top);
        if let Some(pictures) = pictures {
            command.arg("--pictures").arg(top.join(pictures));
        }
        Job { name: if *how == "through-overlay" { format!("book {book} through the overlay's check") } else { format!("book {book}") }, command }
    };
    Ok(BOOKS.iter().map(job).collect())
}

fn is_book(name: &str) -> bool {
    name.ends_with(".jsonl") || name.ends_with(".jsonl.gz")
}

fn run_one(job: Job) -> Ran {
    let (Job { name, mut command }, begun) = (job, Instant::now());
    let done = command.stdin(Stdio::null()).output();
    let seconds = begun.elapsed().as_secs_f64();
    match done {
        Ok(done) => {
            let said = format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr));
            Ran { name, well: done.status.success(), said: if done.status.success() { said } else { format!("{said}\nended with {}", done.status) }, seconds }
        }
        Err(error) => Ran { name, well: false, said: format!("cannot be started: {error}"), seconds },
    }
}

/// Runs the jobs, so many side by side, and tells of each that failed or took long.
fn run_all(jobs: Vec<Job>, at_once: usize) -> Vec<Ran> {
    let (waiting, done) = (Mutex::new(VecDeque::from(jobs)), Mutex::new(Vec::new()));
    std::thread::scope(|scope| {
        for _ in 0..at_once {
            scope.spawn(|| {
                loop {
                    let next = waiting.lock().unwrap_or_else(PoisonError::into_inner).pop_front();
                    let Some(job) = next else { break };
                    let ran = run_one(job);
                    if !ran.well {
                        println!("=== {} FAILED\n{}", ran.name, ran.said);
                    } else if ran.seconds > 10.0 {
                        println!("{:6.1} s  {}", ran.seconds, ran.name);
                    }
                    done.lock().unwrap_or_else(PoisonError::into_inner).push(ran);
                }
            });
        }
    });
    done.into_inner().unwrap_or_else(PoisonError::into_inner)
}

fn count(ran: &[Ran], kind: &str) -> usize {
    ran.iter().map(|ran| ran.tests(kind)).sum()
}

/// True when every test passed and every book is equal.
pub fn run(words: &[String]) -> Result<bool, String> {
    let asked = asked(words)?;
    if cfg!(debug_assertions) {
        return Err("start it in rust/ as `cargo dev test`: this program was built without speed, and on Windows the build could not replace it while it runs".to_owned());
    }
    let top = Repository::own().map_err(|refusal| format!("test: {refusal}"))?.top().to_owned();
    let (rust, begun) = (top.join("rust"), Instant::now());
    let kept = KeepingOut::new()?;
    let (mut jobs, mut tests) = (Vec::new(), Vec::new());
    if !asked.only_books {
        let mut built = build(&rust, &["test", "--no-run"], &asked.packages)?;
        if asked.packages.is_empty() {
            built.tests.retain(|(name, ..)| name != OF_BOOKS);
        }
        if built.tests.is_empty() {
            return Err("there is no test program".to_owned());
        }
        if !built.libraries.is_empty() {
            let mut examples = cargo(&rust);
            examples.args(["test", "--doc", "-q"]).args(built.libraries.iter().flat_map(|name| ["-p", name.as_str()]));
            jobs.push(Job { name: "examples in the documentation".to_owned(), command: kept.around(&examples, true) });
        }
        if asked.packages.is_empty() {
            let mut warnings = cargo(&rust);
            warnings.args(["clippy", "-q", "--workspace", "--all-targets"]).env("CARGO_BUILD_WARNINGS", "deny");
            jobs.push(Job { name: "clippy, of which a warning counts as an error".to_owned(), command: kept.around(&warnings, true) });
        }
        jobs.extend(built.tests.iter().map(|program| test(program, &["--skip", TIMING], &kept)));
        tests = built.tests;
    }
    let mut compared = 0;
    if asked.packages.is_empty() {
        // Nothing to do when `cargo dev` has just built it; otherwise the books would be compared by an older program.
        let own = build(&rust, &["build", "--profile", "books"], &[env!("CARGO_PKG_NAME").to_owned()])?.own.ok_or("cargo did not say where leafpeek-dev is")?;
        let books = books(&top, &own)?;
        compared = books.len();
        jobs.extend(books.into_iter().map(|job| Job { command: kept.around(&job.command, false), ..job }));
    }
    println!("{} test programs and {compared} books, {} side by side", tests.len(), asked.at_once);
    let before = if kept.by_the_system() { None } else { Some(Listed::now()?) };
    if let Some(before) = &before {
        println!("{}", before.told());
    }
    let mut ran = run_all(jobs, asked.at_once);
    let alone = run_all(tests.iter().map(|program| test(program, &[TIMING, "--test-threads=1"], &kept)).collect(), 1);
    let times = count(&alone, "passed");
    ran.extend(alone);
    let failed: BTreeSet<&str> = ran.iter().filter(|ran| !ran.well).map(|ran| ran.name.as_str()).collect();
    let nothings = looked_at_nothing(&ran);
    let told = if nothings.is_empty() { String::new() } else { format!(", {} of those that passed looked at nothing (below)", nothings.len()) };
    println!(
        "{} tests passed ({times} of them of times, alone), {} failed, {} left out{told}, in {:.0} s",
        count(&ran, "passed"),
        count(&ran, "failed"),
        count(&ran, "ignored"),
        begun.elapsed().as_secs_f64()
    );
    for line in &nothings {
        println!("{NOTHING}{line}");
    }
    for name in &failed {
        println!("FAILED: {name}");
    }
    // Nothing that passed is no test that passed. The tests of times are in some packages only, so with packages named there can be none
    let nothing = !asked.only_books && (count(&ran, "passed") == 0 || (asked.packages.is_empty() && times == 0));
    if nothing {
        println!("FAILED: no test ran, or none of times");
    }
    let written = kept.written();
    if !written.is_empty() {
        println!("FAILED: a test wrote into the home folder, which is the player's outside this command:{}", told_by_kind(&written));
    }
    let changed = before.and_then(|before| before.again().since(&before));
    if let Some((told, _)) = &changed {
        println!("{told}");
    }
    Ok(failed.is_empty() && written.is_empty() && !nothing && !changed.is_some_and(|(_, fails)| fails))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ran(said: &str) -> Ran {
        Ran { name: String::new(), well: true, said: said.to_owned(), seconds: 0.0 }
    }

    #[test]
    fn the_numbers_of_tests_are_read_from_what_a_program_says() {
        let said = "running 3 tests\n...\ntest result: ok. 12 passed; 1 failed; 3 ignored; 0 measured; 4 filtered out; finished in 0.10s\n12 passed\ntest result: FAILED. 5 passed; 0 failed; 0 ignored";
        assert_eq!([ran(said).tests("passed"), ran(said).tests("failed"), ran(said).tests("ignored")], [17, 1, 3]);
        assert_eq!(ran("").tests("passed"), 0);
    }

    #[test]
    fn a_test_that_looked_at_nothing_is_told() {
        let ran = ["LOOKED AT NOTHING: b, since x\ntest result: ok. 2 passed", "test result: ok. 1 passed\nLOOKED AT NOTHING: a, since y\n", "it looked at nothing"].map(ran);
        assert_eq!(looked_at_nothing(&ran).into_iter().collect::<Vec<_>>(), ["a, since y", "b, since x"]);
    }

    #[test]
    fn every_book_is_on_the_list() -> Result<(), String> {
        let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        assert_eq!(books(&top, Path::new("leafpeek-dev"))?.len(), BOOKS.len());
        for (book, test) in IN_TYPESCRIPT {
            let text = std::fs::read_to_string(top.join(test)).map_err(|error| format!("{test}: {error}"))?;
            assert!(text.contains(&format!("rust/books/{book}")), "{test} does not play {book}");
        }
        Ok(())
    }

    /// A comparison that is equal when it had nothing to compare would hold for ever.
    #[test]
    fn a_book_without_a_case_is_not_equal() -> Result<(), String> {
        let top = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let folder = std::env::temp_dir().join(format!("leafpeek-dev-empty-{}", std::process::id()));
        std::fs::create_dir_all(&folder).map_err(|error| error.to_string())?;
        let mut equal = Vec::new();
        for (book, how, pictures) in BOOKS {
            let text = crate::gzip::text(&top.join("rust/books").join(book))?;
            let empty = folder.join(book.trim_end_matches(".gz"));
            std::fs::write(&empty, format!("{}\n", text.lines().next().unwrap_or_default())).map_err(|error| error.to_string())?;
            let words = [how.to_owned(), empty.display().to_string()].into_iter();
            let pictures = pictures.into_iter().flat_map(|pictures| ["--pictures".to_owned(), top.join(pictures).display().to_string()]);
            if crate::run(words.chain(pictures).collect()) == Ok(true) {
                equal.push(book);
            }
        }
        std::fs::remove_dir_all(&folder).map_err(|error| error.to_string())?;
        assert_eq!(equal, Vec::<&str>::new());
        Ok(())
    }

    #[test]
    fn the_package_for_web_pages_is_tested_with_all_its_features() {
        let manifest = include_str!("../../web/Cargo.toml");
        let its = manifest.split_once("[features]\n").and_then(|(_, rest)| rest.split("\n[").next()).unwrap_or_default();
        let named: Vec<String> = its.lines().filter(|line| !line.starts_with('#')).filter_map(|line| Some(format!("leafpeek-web/{}", line.split_once(" = ")?.0))).collect();
        assert_eq!(named, OF_WEB);
        let given = |packages: &[&str]| features(&packages.iter().map(|&name| name.to_owned()).collect::<Vec<_>>()).collect::<Vec<_>>();
        assert_eq!(
            given(&["leafpeek-host", "leafpeek-web"]),
            ["--features", "leafpeek-web/page", "--features", "leafpeek-web/proof", "--features", "leafpeek-web/tried", "--features", "leafpeek-web/development"]
        );
        assert!(given(&["leafpeek-host"]).is_empty() && given(&[]).is_empty());
    }

    #[test]
    fn the_words_are_packages_and_options() -> Result<(), String> {
        let words = |words: &str| asked(&words.split_whitespace().map(str::to_owned).collect::<Vec<_>>());
        let found = words("overlay leafpeek --at-once 2")?;
        assert_eq!((found.packages, found.at_once, found.only_books), (vec!["leafpeek-overlay".to_owned(), "leafpeek".to_owned()], 2, false));
        assert!(words("--at-once 0").is_err() && words("--other").is_err() && words("--books overlay").is_err() && words("--books")?.only_books);
        Ok(())
    }
}
