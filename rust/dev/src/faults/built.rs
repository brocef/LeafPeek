//! Builds a copy of the packages with the faults in them, in a temporary folder.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::Command;

use types::Json;

use super::rewritten::{Rewritten, blamed, rewritten};
use super::source::Plan;

/// Bytes that the program may hold; it needs far less.
const MEMORY: usize = 2_000_000_000;
/// The exit code of the program that wanted more.
pub const TOO_MUCH: i32 = 99;
/// The variable of the environment with the fault's number, and the one with the file into which the other program writes the places that are asked for.
pub const FAULT: &str = "LEAFPEEK_FAULT";
pub const TOLD: &str = "LEAFPEEK_TOLD";

/// For the comparison with books: a plain static, which `main` sets before anything else. The compiler can take it out of the inner loops; a `LazyLock` or an
/// atomic there made the program three times as slow.
const SWITCHED: &str = "//! Which fault is switched on (leafpeek-dev faults).
static mut ON: u32 = 0;

pub fn switch_on(number: u32) {
    unsafe { ON = number }
}

#[inline(always)]
pub fn on(number: u32) -> bool {
    unsafe { ON == number }
}

#[inline(always)]
pub fn either<T>(number: u32, own: T, other: T) -> T {
    if on(number) { other } else { own }
}
";
/// For test programs, whose `main` is not ours, and for the programs that they start.
const LOOKED_UP: &str = "//! Which fault is switched on (leafpeek-dev faults).
static ON: std::sync::OnceLock<u32> = std::sync::OnceLock::new();

#[inline]
pub fn on(number: u32) -> bool {
    *ON.get_or_init(|| std::env::var(\"LEAFPEEK_FAULT\").ok().and_then(|number| number.parse().ok()).unwrap_or(0)) == number
}

#[inline]
pub fn either<T>(number: u32, own: T, other: T) -> T {
    if on(number) { other } else { own }
}
";
/// Another program, in which no fault can be switched on, tells once of each whose place is asked for. It tells a file: what a test prints is kept back.
const TELLING: &str = "//! Which places are asked for (leafpeek-dev faults).
static SAID: std::sync::Mutex<std::collections::BTreeSet<u32>> = std::sync::Mutex::new(std::collections::BTreeSet::new());
// Most places are asked for again and again, by several threads, which would wait for each other at the lock
static KNOWN: [std::sync::atomic::AtomicBool; 1 << 17] = [const { std::sync::atomic::AtomicBool::new(false) }; 1 << 17];

pub fn switch_on(_: u32) {}

pub fn on(number: u32) -> bool {
    let known = KNOWN.get(number as usize);
    if known.is_some_and(|known| known.load(std::sync::atomic::Ordering::Relaxed)) {
        return false;
    }
    if let Some(known) = known {
        known.store(true, std::sync::atomic::Ordering::Relaxed);
    }
    if SAID.lock().is_ok_and(|mut said| said.insert(number)) {
        if let Some(file) = std::env::var_os(\"LEAFPEEK_TOLD\").and_then(|file| std::fs::OpenOptions::new().create(true).append(true).open(file).ok()) {
            _ = std::io::Write::write_all(&mut &file, format!(\"{number}\\n\").as_bytes());
        }
    }
    false
}

pub fn either<T>(number: u32, own: T, _: T) -> T {
    on(number);
    own
}
";
/// The beginning of `main` in `main.rs`, behind which the fault is switched on.
pub const MAIN: &str = concat!("fn main()", " -> ExitCode {\n");
const MODULE: &str = "\npub mod faults;\n";
/// A fault can make a list grow without end, which would fill the computer's memory long before the time is over.
const BOUNDED: &str = "
struct Bounded;
static HELD: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
fn more(bytes: usize) {
    if HELD.fetch_add(bytes, std::sync::atomic::Ordering::Relaxed) + bytes > MEMORY {
        std::process::exit(TOO_MUCH);
    }
}
fn less(bytes: usize) {
    HELD.fetch_sub(bytes, std::sync::atomic::Ordering::Relaxed);
}
unsafe impl std::alloc::GlobalAlloc for Bounded {
    unsafe fn alloc(&self, layout: std::alloc::Layout) -> *mut u8 {
        more(layout.size());
        unsafe { std::alloc::System.alloc(layout) }
    }
    unsafe fn alloc_zeroed(&self, layout: std::alloc::Layout) -> *mut u8 {
        more(layout.size());
        unsafe { std::alloc::System.alloc_zeroed(layout) }
    }
    unsafe fn realloc(&self, old: *mut u8, layout: std::alloc::Layout, size: usize) -> *mut u8 {
        more(size);
        less(layout.size());
        unsafe { std::alloc::System.realloc(old, layout, size) }
    }
    unsafe fn dealloc(&self, old: *mut u8, layout: std::alloc::Layout) {
        less(layout.size());
        unsafe { std::alloc::System.dealloc(old, layout) }
    }
}
#[global_allocator]
static BOUNDED: Bounded = Bounded;
";

fn bounded() -> String {
    BOUNDED.replace("MEMORY", &MEMORY.to_string()).replace("TOO_MUCH", &TOO_MUCH.to_string())
}

fn failed(path: &Path) -> impl Fn(std::io::Error) -> String {
    move |error| files::said(&error, path)
}

fn read(path: &Path) -> Result<String, String> {
    std::fs::read_to_string(path).map_err(failed(path))
}

fn write(path: &Path, text: &str) -> Result<(), String> {
    std::fs::write(path, text).map_err(failed(path))
}

/// The programs of one build that are asked.
pub enum Wanted<'a> {
    /// `leafpeek-dev`, which compares books.
    Books,
    /// The test programs of these packages.
    Tests(&'a [String]),
}

/// A program that was built, and its package's folder.
#[derive(Clone)]
pub struct Program {
    pub name: String,
    pub path: PathBuf,
    pub package: PathBuf,
}

/// The copy in which the faults are planted.
pub struct Copy<'a> {
    pub rust: PathBuf,
    packages: &'a [String],
    wanted: Wanted<'a>,
    /// What stands behind the text of some files, by their names below `rust/`.
    added: BTreeMap<String, String>,
}

/// What came of a plan.
pub struct Built {
    /// With all faults that can be planted.
    pub programs: Vec<Program>,
    /// The ones that tell which places are asked for.
    pub telling: Vec<Program>,
    /// The other faults, each with what the compiler says.
    pub dropped: BTreeMap<u32, String>,
}

enum Build {
    Programs(Vec<Program>),
    Errors(Vec<Json>),
}

impl<'a> Copy<'a> {
    /// Copies what is needed of the repository, with every lint that denies turned off: for books, `rust/`, what its packages read while they are built (all of
    /// `leafpeek/`, since lists of its parts went out of date), and the pictures that books of sessions name; for tests everything, since they read other files too.
    pub fn new(top: &Path, folder: &Path, packages: &'a [String], wanted: Wanted<'a>) -> Result<Self, String> {
        let listed = Command::new("git").arg("-C").arg(top).args(["ls-files", "-z", "--cached", "--others", "--exclude-standard"]).output();
        let listed = listed.map_err(|error| format!("git cannot be started: {error}"))?;
        let names = String::from_utf8_lossy(&listed.stdout);
        let needed = |name: &&str| {
            let of_rust = name.starts_with("rust/") && (!name.starts_with("rust/books/") || name.starts_with("rust/books/pictures/"));
            !name.is_empty() && (matches!(wanted, Wanted::Tests(_)) || of_rust || name.starts_with("leafpeek/"))
        };
        for name in names.split('\0').filter(needed) {
            let (from, to) = (top.join(name), folder.join(name));
            if !from.is_file() {
                continue; // deleted, and Git not told of it yet
            }
            to.parent().map_or(Ok(()), |parent| std::fs::create_dir_all(parent).map_err(failed(parent)))?;
            std::fs::copy(&from, &to).map_err(failed(&from))?;
        }
        let mut one = Self { rust: folder.join("rust"), packages, wanted, added: BTreeMap::new() };
        one.without_lints()?;
        match one.wanted {
            Wanted::Books => one.with_a_switch()?,
            Wanted::Tests(packages) => packages.iter().try_for_each(|package| one.bound_tests(package))?,
        }
        Ok(one)
    }

    fn without_lints(&self) -> Result<(), String> {
        let path = self.rust.join("Cargo.toml");
        let text = read(&path)?;
        let (head, rest) = text.split_once("[workspace.lints").ok_or("rust/Cargo.toml has no lints")?;
        let end = rest.find("[profile").unwrap_or(rest.len());
        let (lints, rest) = rest.split_at_checked(end).unwrap_or((rest, ""));
        let lints = lints.replace("\"deny\"", "\"allow\"").replace("\"forbid\"", "\"allow\"");
        write(&path, &format!("{head}[workspace.lints{lints}{rest}"))
    }

    /// Lets each test program of a package end itself when it wants too much memory.
    fn bound_tests(&mut self, package: &str) -> Result<(), String> {
        let folder = self.rust.join(package);
        for name in ["src/lib.rs", "src/main.rs"] {
            let path = folder.join(name);
            if path.is_file() {
                // Only where the package itself is tested: a test program of its own can hold this library as well as its own limit
                let text = format!("\n#[cfg(test)]\nmod bounded {{{}}}\n", bounded());
                write(&path, &(read(&path)? + &text))?;
                self.added.insert(format!("{package}/{name}"), text);
            }
        }
        for one in std::fs::read_dir(folder.join("tests")).into_iter().flatten().flatten().map(|one| one.path()) {
            let root = if one.is_dir() { one.join("main.rs") } else { one };
            if root.is_file() && root.extension().is_some_and(|end| end == "rs") {
                write(&root, &(read(&root)? + &bounded()))?;
            }
        }
        Ok(())
    }

    /// Lets `leafpeek-dev` switch a fault on when it starts.
    fn with_a_switch(&self) -> Result<(), String> {
        let main = self.rust.join("dev/src/main.rs");
        let text = read(&main)?.replace("\r\n", "\n");
        if !text.contains(MAIN) {
            return Err("main.rs of leafpeek-dev has another beginning of `main` than this command knows".to_owned());
        }
        let on = format!("    let on = std::env::var(\"{FAULT}\").ok().and_then(|number| number.parse().ok()).unwrap_or(0);\n");
        let switched: String = self.packages.iter().map(|package| format!("    ::{package}::faults::switch_on(on);\n")).collect();
        write(&main, &(text.replacen(MAIN, &format!("{MAIN}{on}{switched}"), 1) + &bounded()))?;
        let manifest = self.rust.join("dev/Cargo.toml");
        let text = read(&manifest)?;
        let is_there = |package: &&String| text.lines().any(|line| line.strip_prefix(package.as_str()).is_some_and(|rest| rest.starts_with(['.', ' ', '='])));
        let names: String = self.packages.iter().filter(|package| !is_there(package)).map(|package| format!("{package}.workspace = true\n")).collect();
        write(&manifest, &text.replacen("[dependencies]\n", &format!("[dependencies]\n{names}"), 1))
    }

    pub fn build(&self, plan: &Plan) -> Result<Built, String> {
        let mut dropped = BTreeMap::new();
        loop {
            let texts = rewritten(plan, &dropped);
            for (name, text) in &texts {
                let (module, added) = (if name.ends_with("src/lib.rs") { MODULE } else { "" }, self.added.get(name).map_or("", String::as_str));
                write(&self.rust.join(name), &format!("{}{module}{added}", text.text))?;
            }
            let errors = match self.cargo(TELLING, false)? {
                Build::Errors(errors) => errors,
                Build::Programs(telling) => {
                    let telling = self.set_aside(telling)?;
                    match self.cargo(if matches!(self.wanted, Wanted::Books) { SWITCHED } else { LOOKED_UP }, true)? {
                        Build::Programs(programs) => return Ok(Built { programs, telling, dropped }),
                        Build::Errors(errors) => errors,
                    }
                }
            };
            drop_blamed(&errors, &texts, &mut dropped)?;
        }
    }

    /// The next build may write over them.
    fn set_aside(&self, programs: Vec<Program>) -> Result<Vec<Program>, String> {
        let folder = self.rust.join("telling");
        std::fs::create_dir_all(&folder).map_err(failed(&folder))?;
        let aside = |(number, program): (usize, Program)| {
            let to = folder.join(format!("{number}-{}", program.path.file_name().unwrap_or_default().to_string_lossy()));
            std::fs::copy(&program.path, &to).map_err(failed(&program.path))?;
            Ok(Program { path: to, ..program })
        };
        programs.into_iter().enumerate().map(aside).collect()
    }

    /// Builds with this text as `faults.rs`. `quick`: the program is, and not its building.
    fn cargo(&self, faults: &str, quick: bool) -> Result<Build, String> {
        for package in self.packages {
            write(&self.rust.join(package).join("src/faults.rs"), faults)?;
        }
        let mut cargo = Command::new(std::env::var_os("CARGO").unwrap_or_else(|| "cargo".into()));
        cargo.current_dir(&self.rust).env("CARGO_TARGET_DIR", self.rust.join("target"));
        if !quick {
            cargo.env("CARGO_PROFILE_RELEASE_LTO", "off").env("CARGO_PROFILE_RELEASE_CODEGEN_UNITS", "16");
        }
        match self.wanted {
            Wanted::Books => cargo.args(["build", "-p", "leafpeek-dev"]),
            Wanted::Tests(packages) => cargo.args(["test", "--no-run"]).args(packages.iter().flat_map(|package| ["-p".to_owned(), format!("leafpeek-{package}")])),
        };
        let done = cargo.args(["--profile", "books", "--offline", "--message-format=json"]).output().map_err(|error| format!("cargo cannot be started: {error}"))?;
        let said = String::from_utf8_lossy(&done.stdout);
        let said = said.lines().filter(|line| line.starts_with('{')).map(Json::parse).collect::<Result<Vec<_>, _>>()?;
        if done.status.success() {
            let programs: Vec<Program> = said.iter().filter_map(|one| self.program(one)).collect();
            return if programs.is_empty() { Err("cargo names no program".to_owned()) } else { Ok(Build::Programs(programs)) };
        }
        let is_error = |message: &&Json| {
            let error = message.get("level").and_then(Json::text).is_some_and(|level| level.starts_with("error"));
            error && message.get("spans").and_then(Json::list).is_some_and(|spans| !spans.is_empty())
        };
        let errors: Vec<Json> =
            said.iter().filter(|one| one.get("reason").and_then(Json::text) == Some("compiler-message")).filter_map(|one| one.get("message")).filter(is_error).cloned().collect();
        if errors.is_empty() {
            let why = String::from_utf8_lossy(&done.stderr);
            let end = why.char_indices().rev().nth(2999).map_or(0, |(at, _)| at);
            return Err(format!("cargo failed:\n{}", why.get(end..).unwrap_or_default()));
        }
        Ok(Build::Errors(errors))
    }

    /// The program that a line of cargo names, if it is one that is asked.
    fn program(&self, line: &Json) -> Option<Program> {
        let path = PathBuf::from(line.get("executable")?.text()?);
        let name = line.get("target")?.get("name")?.text()?.to_owned();
        let is_test = line.get("profile").and_then(|profile| profile.get("test")).and_then(Json::truth) == Some(true);
        let wanted = if matches!(self.wanted, Wanted::Books) { name == "leafpeek-dev" } else { is_test };
        let package = Path::new(line.get("manifest_path")?.text()?).parent()?.to_path_buf();
        wanted.then_some(Program { name, path, package })
    }
}

fn drop_blamed(errors: &[Json], texts: &BTreeMap<String, Rewritten>, dropped: &mut BTreeMap<u32, String>) -> Result<(), String> {
    let before = dropped.len();
    for error in errors {
        let why = error.get("message").and_then(Json::text).and_then(|message| message.lines().next()).unwrap_or_default();
        for number in blamed(error, texts) {
            dropped.entry(number).or_insert_with(|| why.to_owned());
        }
    }
    if dropped.len() == before {
        let told: Vec<&str> = errors.iter().take(3).filter_map(|error| error.get("rendered").or(error.get("message"))?.text()).collect();
        return Err(format!("the changed source does not build, and no fault is to blame:\n{}", told.join("\n")));
    }
    println!("the compiler refuses {} faults; building again without them", dropped.len() - before);
    Ok(())
}
