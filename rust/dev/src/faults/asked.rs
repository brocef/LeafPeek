//! Asks the program with one fault switched on whether a book has another answer, or whether a test fails. Follows `Books` of `tools/rust_faults.py`; asking the
//! tests is new.

use std::collections::{BTreeMap, BTreeSet};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use types::Json;

use super::built::{FAULT, MEMORY, Program, TOLD, TOO_MUCH};
use crate::keeping_out::KeepingOut;
use crate::{gzip, side_by_side};

/// How long the program may take when no fault is on.
const PATIENCE: Duration = Duration::from_secs(600);

/// How a program ended.
enum End {
    /// Its exit code, if it was not killed, and what it printed on standard output.
    Code(Option<i32>, String),
    Endless,
    TooMuchMemory,
}

/// Bytes that a program holds now; None where `ps` does not say.
fn held(program: u32) -> Option<usize> {
    let told = Command::new("ps").args(["-o", "rss=", "-p", &program.to_string()]).output().ok()?;
    Some(String::from_utf8_lossy(&told.stdout).trim().parse::<usize>().ok()? * 1024)
}

fn run(command: &mut Command, limit: Duration) -> Result<End, String> {
    let mut child = command.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().map_err(|error| format!("the program cannot be started: {error}"))?;
    fn reader(from: Option<impl Read + Send + 'static>) -> std::thread::JoinHandle<String> {
        std::thread::spawn(move || {
            let mut found = Vec::new();
            _ = from.map(|mut from| from.read_to_end(&mut found));
            String::from_utf8_lossy(&found).into_owned()
        })
    }
    let (output, errors) = (reader(child.stdout.take()), reader(child.stderr.take()));
    let (begun, mut looked) = (Instant::now(), Instant::now());
    let mut stopped = None;
    let code = loop {
        if let Some(status) = child.try_wait().map_err(|error| error.to_string())? {
            break status.code();
        }
        if begun.elapsed() > limit {
            stopped = Some(End::Endless);
        } else if looked.elapsed() > Duration::from_secs(1) {
            looked = Instant::now();
            if held(child.id()).is_some_and(|held| held > MEMORY) {
                stopped = Some(End::TooMuchMemory);
            }
        }
        if stopped.is_some() {
            _ = child.kill();
            _ = child.wait();
            break None;
        }
        std::thread::sleep(Duration::from_millis(3));
    };
    if let Some(stopped) = stopped {
        return Ok(stopped); // a program that it started may still hold its output open, so that is not waited for
    }
    _ = errors.join();
    Ok(End::Code(code, output.join().unwrap_or_default()))
}

/// Something that can be asked with a fault switched on: a book, or a test program.
struct Asked {
    /// The command of `leafpeek-dev` that reads the book, or "tests".
    what: String,
    program: Program,
    /// The same program, but telling which places are asked for.
    telling: Program,
    words: Vec<String>,
    limit: Duration,
}

const TESTS: &str = "tests";

impl Asked {
    fn command(&self, program: &Program, words: &[String], kept: &KeepingOut) -> Command {
        let mut command = Command::new(&program.path);
        command.args(words).current_dir(&program.package).env("CARGO_MANIFEST_DIR", &program.package);
        kept.around(&command, false)
    }

    /// What becomes of it with this fault on; "" for nothing.
    fn ask(&self, words: &[String], number: u32, kept: &KeepingOut) -> Result<String, String> {
        let end = run(self.command(&self.program, words, kept).env(FAULT, number.to_string()), self.limit)?;
        Ok(match end {
            End::Endless => "no end".to_owned(),
            End::TooMuchMemory | End::Code(Some(TOO_MUCH), _) => "too much memory".to_owned(),
            End::Code(Some(0), _) => String::new(),
            End::Code(code, output) => {
                let told = |starts: &[&str]| output.lines().any(|line| starts.iter().any(|start| line.starts_with(start)));
                let noticed = if self.what == TESTS { told(&["test result: FAILED"]) } else { code == Some(1) && told(&["different, ", "  DIFFERENT", "  NOT ASKED"]) };
                if noticed { self.what.clone() } else { "broke".to_owned() }
            }
        })
    }

    /// The faults whose places are asked for.
    fn told(&self, words: &[String], file: &Path, kept: &KeepingOut) -> Result<BTreeSet<u32>, String> {
        _ = std::fs::remove_file(file);
        if let End::Endless | End::TooMuchMemory = run(self.command(&self.telling, words, kept).env(TOLD, file), PATIENCE)? {
            return Err(format!("{}: the program that tells which places are asked for finds no end", self.what));
        }
        let told = std::fs::read_to_string(file).unwrap_or_default();
        _ = std::fs::remove_file(file);
        Ok(told.lines().filter_map(|number| number.parse().ok()).collect())
    }

    /// Sees that nothing is different without a fault, and takes from the time that this needs how long it may take with one.
    fn passes(&mut self, kept: &KeepingOut) -> Result<(), String> {
        let begun = Instant::now();
        let became = self.ask(&self.words, 0, kept)?;
        let name = if self.what == TESTS { format!("the tests {}", self.program.name) } else { format!("the book \"{}\"", self.what) };
        if !became.is_empty() {
            return Err(format!("with no fault switched on, the changed program does not pass {name}: {became}"));
        }
        let took = begun.elapsed();
        self.limit = Duration::from_secs(10) + 6 * took;
        println!("without a fault {name} passes, in {:.2} s", took.as_secs_f64());
        Ok(())
    }
}

/// The pictures of `made.jsonl`, which are asked one by one.
struct Pictures {
    asked: Asked,
    first: String,
    lines: Vec<String>,
    /// The program does not accept a book in which nothing was read, so each has this picture at its end.
    sure: String,
    /// For each fault the pictures, by their places in `lines`, that ask for its place.
    by_fault: BTreeMap<u32, Vec<usize>>,
}

/// All that is asked. For each fault only what asks for its place is, since the rest cannot tell of it.
pub struct Questions {
    /// In the order in which they are asked, each with the faults whose places it asks for.
    whole: Vec<(Asked, BTreeSet<u32>)>,
    pictures: Option<Pictures>,
    folder: PathBuf,
    kept: KeepingOut,
}

fn written(folder: &Path, name: &str, lines: &[&str]) -> Result<PathBuf, String> {
    let file = folder.join(format!("{name}.jsonl"));
    std::fs::write(&file, lines.join("\n") + "\n").map_err(|error| files::said(&error, &file))?;
    Ok(file)
}

/// The lines of a book of single functions, which may be packed.
fn lines(books: &Path, name: &str) -> Result<Vec<String>, String> {
    let packed = books.join(format!("{name}.jsonl.gz"));
    let text = gzip::text(&if packed.exists() { packed } else { books.join(format!("{name}.jsonl")) })?;
    Ok(text.lines().map(str::to_owned).collect())
}

/// Books, and how they are asked.
struct Books<'a> {
    top: &'a Path,
    folder: &'a Path,
    program: &'a Program,
    telling: &'a Program,
}

impl Books<'_> {
    fn asked(&self, command: &str, file: &Path) -> Asked {
        let own = file.with_extension(""); // a folder of the book's name, else the one it lies in
        let pictures = match command {
            "books" => Some(self.folder.join("unpacked")),
            "engine" | "commands" => Some(self.top.to_path_buf()),
            "showable" => Some(if own.is_dir() { own } else { file.parent().unwrap_or(file).to_path_buf() }),
            _ => None,
        };
        let mut words = vec![command.to_owned(), file.display().to_string(), "--first".to_owned()];
        words.extend(pictures.into_iter().flat_map(|folder| ["--pictures".to_owned(), folder.display().to_string()]));
        Asked { what: command.to_owned(), program: self.program.clone(), telling: self.telling.clone(), words, limit: PATIENCE }
    }

    /// The book of single functions, of the lines of several.
    fn functions(&self, lines: &[&str]) -> Result<Asked, String> {
        Ok(self.asked("functions", &written(self.folder, "functions", lines)?))
    }

    /// The pictures of `made.jsonl`, unpacked once, since that is most of a run's work.
    fn pictures(&self, kept: &KeepingOut) -> Result<Pictures, String> {
        let (books, unpacked) = (self.top.join("rust/books"), self.folder.join("unpacked"));
        let mut unpack = self.asked("books", &books.join("made.jsonl"));
        let words = ["unpack".to_owned(), books.join("made.jsonl").display().to_string(), "--pictures".to_owned(), self.top.display().to_string()];
        unpack.words = [&words[..], &["--to".to_owned(), unpacked.display().to_string()]].concat();
        if let End::Code(Some(0), _) = run(&mut unpack.command(self.program, &unpack.words, kept), PATIENCE)? {
        } else {
            return Err("the pictures cannot be unpacked".to_owned());
        }
        let text = gzip::text(&books.join("made.jsonl"))?;
        let mut lines = text.lines();
        let first = lines.next().unwrap_or_default().to_owned();
        let (mut pictures, mut sure) = (Vec::new(), None);
        for (number, line) in lines.enumerate() {
            let mut line = Json::parse(line)?;
            let is_read =
                line.get("readings").and_then(Json::object).is_some_and(|readings| readings.iter().any(|(_, one)| one.get("value").is_some_and(|value| !value.is_null())));
            if let Json::Object(line) = &mut line {
                line.remove("sha256"); // another file of the same pixels has another one
            }
            pictures.push((number as f64 * 0.618_033_988_7 % 1.0, line.written(), is_read));
        }
        // In an order spread over their kinds, so that most faults are noticed soon
        pictures.sort_by(|one, other| one.0.total_cmp(&other.0));
        for (_, line, is_read) in &pictures {
            if *is_read && sure.is_none() {
                sure = Some(line.clone());
            }
        }
        let lines: Vec<String> = pictures.into_iter().map(|(_, line, _)| line).collect();
        let all: Vec<&str> = std::iter::once(first.as_str()).chain(lines.iter().map(String::as_str)).collect();
        let asked = self.asked("books", &written(self.folder, "whole", &all)?);
        Ok(Pictures { asked, sure: sure.ok_or("made.jsonl has no picture in which something was read")?, first, lines, by_fault: BTreeMap::new() })
    }
}

impl Questions {
    /// The answer books. `all`: the packages of the trial are planted, so its two books are asked, and `more` stands beside them; else only `more`, each the name of a
    /// book of single functions, or a command of `leafpeek-dev` and its book.
    pub fn of_books(top: &Path, folder: &Path, (program, telling): (&Program, &Program), at_once: usize, more: &[String], all: bool) -> Result<Self, String> {
        let (kept, books) = (KeepingOut::new()?, top.join("rust/books"));
        let of = Books { top, folder, program, telling };
        let (mut whole, mut pictures) = (Vec::new(), None);
        let (named, plain): (Vec<_>, Vec<_>) = more.iter().partition(|one| one.contains(':'));
        let mut functions: Vec<String> = Vec::new();
        for name in all.then_some("functions").into_iter().chain(plain.into_iter().map(String::as_str)) {
            functions.extend(lines(&books, name)?.into_iter().skip(usize::from(!functions.is_empty())));
        }
        if all {
            // These compare a number with itself, and say nothing of its use
            let is_other = |line: &String| Json::parse(line).is_ok_and(|line| line.get("function").and_then(Json::text) != Some("constant"));
            functions.retain(is_other);
            pictures = Some(of.pictures(&kept)?);
        }
        for one in named {
            let (command, name) = one.split_once(':').unwrap_or((one, ""));
            whole.push((of.asked(command, &books.join(name)), BTreeSet::new()));
        }
        if !functions.is_empty() {
            whole.push((of.functions(&functions.iter().map(String::as_str).collect::<Vec<_>>())?, BTreeSet::new()));
        }
        let mut one = Self { whole, pictures, folder: folder.to_path_buf(), kept };
        one.prepare(at_once)?;
        Ok(one)
    }

    /// The test programs. A test that fails in the copy without a fault is left out, and so is a test of a time.
    pub fn of_tests(folder: &Path, programs: &[Program], telling: &[Program], at_once: usize) -> Result<Self, String> {
        let kept = KeepingOut::new()?;
        let mut whole = Vec::new();
        for program in programs {
            let telling = telling.iter().find(|one| (&one.name, &one.package) == (&program.name, &program.package));
            let telling = telling.ok_or_else(|| format!("the tests {} were built only once", program.name))?.clone();
            let mut one = Asked { what: TESTS.to_owned(), program: program.clone(), telling, words: vec!["--exact".to_owned()], limit: PATIENCE };
            let listed = match run(&mut one.command(program, &["--list".to_owned()], &kept), PATIENCE)? {
                End::Code(_, output) => output,
                End::Endless | End::TooMuchMemory => return Err(format!("{} does not name its tests", program.name)),
            };
            let names: Vec<&str> = listed.lines().filter_map(|line| line.strip_suffix(": test")).collect();
            let mut leave_out: Vec<&str> = names.iter().copied().filter(|name| name.contains("timing_")).collect();
            if let End::Code(Some(101), output) = run(&mut one.command(program, &[], &kept), PATIENCE)? {
                let failed = names.iter().copied().filter(|name| output.lines().any(|line| line == format!("test {name} ... FAILED")) && !leave_out.contains(name));
                let failed: Vec<&str> = failed.collect();
                println!("{}: left out, since they fail in the copy without a fault: {}", program.name, failed.join(", "));
                leave_out.extend(failed);
            }
            if leave_out.len() == names.len() {
                continue;
            }
            one.words.extend(leave_out.iter().flat_map(|name| ["--skip".to_owned(), (*name).to_owned()]));
            whole.push((one, BTreeSet::new()));
        }
        let mut one = Self { whole, pictures: None, folder: folder.to_path_buf(), kept };
        one.prepare(at_once)?;
        Ok(one)
    }

    /// Asks everything once without a fault, and which places it asks for.
    fn prepare(&mut self, at_once: usize) -> Result<(), String> {
        for (asked, places) in &mut self.whole {
            asked.passes(&self.kept)?;
            *places = asked.told(&asked.words, &self.folder.join("told"), &self.kept)?;
        }
        let Some(pictures) = &mut self.pictures else { return Ok(()) };
        pictures.asked.passes(&self.kept)?;
        // A program of its own for each picture: what is worked out once and kept would else be put down to the first picture alone
        let one = |number: &usize| {
            let line = pictures.lines.get(*number).map_or("", String::as_str);
            let file = written(&self.folder, &format!("picture-{number}"), &[&pictures.first, line])?;
            pictures.asked.told(&with_file(&pictures.asked.words, &file), &self.folder.join(format!("told-{number}")), &self.kept)
        };
        let numbers: Vec<usize> = (0..pictures.lines.len()).collect();
        let told = side_by_side::answers(&numbers, at_once, one).into_iter().collect::<Result<Vec<_>, _>>()?;
        for (number, faults) in told.into_iter().enumerate() {
            faults.into_iter().for_each(|fault| pictures.by_fault.entry(fault).or_default().push(number));
        }
        Ok(())
    }

    /// What becomes of a fault: what notices it ("functions", "books" or "tests"), or how the program fails, or that nothing does.
    pub fn became(&self, number: u32) -> Result<String, String> {
        let asking: Vec<&Asked> = self.whole.iter().filter(|(_, places)| places.contains(&number)).map(|(asked, _)| asked).collect();
        let pictures = self.pictures.as_ref().and_then(|pictures| Some((pictures, pictures.by_fault.get(&number)?)));
        if asking.is_empty() && pictures.is_none() {
            return Ok("never asked for".to_owned());
        }
        for asked in asking {
            let became = asked.ask(&asked.words, number, &self.kept)?;
            if !became.is_empty() {
                let is_own = became == asked.what && !["functions", TESTS].contains(&became.as_str());
                return Ok(if is_own { "books".to_owned() } else { became });
            }
        }
        if let Some((pictures, places)) = pictures {
            let mut lines = vec![pictures.first.as_str()];
            lines.extend(places.iter().filter_map(|place| pictures.lines.get(*place)).map(String::as_str));
            lines.push(&pictures.sure);
            let file = written(&self.folder, &format!("fault-{number}"), &lines)?;
            let became = pictures.asked.ask(&with_file(&pictures.asked.words, &file), number, &self.kept)?;
            _ = std::fs::remove_file(&file);
            if !became.is_empty() {
                return Ok(became);
            }
        }
        Ok("not noticed".to_owned())
    }
}

/// The words of a comparison with another book.
fn with_file(words: &[String], file: &Path) -> Vec<String> {
    words.iter().enumerate().map(|(at, word)| if at == 1 { file.display().to_string() } else { word.clone() }).collect()
}
