//! Compares what the commands print, which files they write and how they end with the book that Python wrote (`tools/answers_commands.py`, which tells of its
//! form). Each case has a folder of its own, a made game, and a clock that moves only when the command waits.

use std::collections::BTreeMap;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use ::engine::png_files::decoded;
use commands::around::{Around, Print};
use commands::program;
use files::{Disk, Files};
use host::given::Pause;
use host::held::Shelf;
use picture::Pixels;
use system::web::{Answer, Web};
use system::{CaptureFailure, CaptureReason, Child, Frame, FrameSource, GameWindow, Permissions, Platform, Processes, Program, Rect, Size, StopRequests, System, WindowFinder};
use telling::logs::Moment;
use types::{Json, Object};

use crate::json_book::told_here;
use crate::words::GONE;

/// Here nobody stops reading.
static ENDS_UNHEARD: AtomicBool = AtomicBool::new(false);

fn held<T>(value: &Mutex<T>) -> MutexGuard<'_, T> {
    value.lock().unwrap_or_else(PoisonError::into_inner)
}

fn said(error: &io::Error) -> String {
    error.to_string()
}

/// Seconds that pass only when somebody waits.
#[derive(Clone)]
struct Clock(Arc<Mutex<f64>>);

struct Game {
    root: PathBuf,
    clock: Clock,
    permitted: bool,
    present: bool,
    asked: &'static AtomicBool,
    state: Mutex<State>,
}

struct State {
    script: std::collections::VecDeque<Json>,
    size: (usize, usize),
}

impl Game {
    fn picture(&self, name: &str) -> Option<Pixels> {
        decoded(&std::fs::read(self.root.join(name)).ok()?)
    }

    fn window(&self, (width, height): (usize, usize)) -> GameWindow {
        let screen = Rect { x: 100.0, y: 50.0, width: width as f64, height: height as f64 };
        GameWindow { id: 7, owner: "wine".into(), title: "MapleStory".into(), screen, drawing: Size { width: width as u32, height: height as u32 }, frame: None }
    }
}

fn size(of: &Json) -> Option<(usize, usize)> {
    let number = |one: &Json| usize::try_from(one.whole()?).ok();
    match of.list()? {
        [width, height] => Some((number(width)?, number(height)?)),
        _ => None,
    }
}

impl WindowFinder for Game {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>> {
        let mut state = held(&self.state);
        if state.script.front().and_then(Json::text) == Some("gone") {
            state.script.pop_front();
            return Ok(None);
        }
        Ok(self.present.then(|| self.window(state.size)))
    }

    fn refresh(&self, _: &GameWindow) -> io::Result<Option<GameWindow>> {
        let mut state = held(&self.state);
        if !self.present || state.script.front().and_then(Json::text) == Some("gone") {
            return Ok(None);
        }
        let next = state
            .script
            .front()
            .and_then(|next| size(next).or_else(|| next.get("picture").and_then(Json::text).and_then(|name| self.picture(name)).map(|pixels| (pixels.width(), pixels.height()))));
        state.size = next.unwrap_or(state.size);
        Ok(Some(self.window(state.size)))
    }
}

impl FrameSource for Game {
    fn grab(&self, _: &GameWindow, _: Duration) -> Result<Frame, CaptureFailure> {
        let mut state = held(&self.state);
        let what = state.script.pop_front().unwrap_or(Json::Null);
        match what.text() {
            Some("stop") => {
                self.asked.store(true, Ordering::SeqCst);
                return Err(CaptureFailure::new(CaptureReason::Failed, "")); // nobody looks at it any more
            }
            Some("minimized") => return Err(CaptureFailure::new(CaptureReason::Minimized, "")),
            _ => {}
        }
        state.size = size(&what).unwrap_or(state.size);
        let pixels = what.get("picture").and_then(Json::text).and_then(|name| self.picture(name));
        let pixels = pixels.unwrap_or_else(|| Pixels::by_rows(state.size.1, state.size.0, |_, row| row.fill([128; 3])));
        state.size = (pixels.width(), pixels.height());
        Frame::new(pixels, *held(&self.clock.0), self.window(state.size)).map_err(|wrong| CaptureFailure::new(CaptureReason::Failed, wrong.to_string()))
    }
}

impl Permissions for Game {
    fn missing(&self) -> Option<String> {
        (!self.permitted).then(|| "allow Screen Recording for the test terminal".to_owned())
    }
}

struct Nobody;

impl StopRequests for Nobody {
    fn handle(&self, _: &'static AtomicBool) -> io::Result<()> {
        Ok(())
    }

    fn ignore(&self) -> io::Result<()> {
        Ok(())
    }
}

impl Processes for Nobody {
    fn start(&self, _: Program) -> io::Result<Box<dyn Child>> {
        Err(io::Error::other("no program is started here"))
    }
}

impl Web for Nobody {
    fn get(&self, _: &str) -> Result<Answer, String> {
        Err("no web site is asked here".to_owned())
    }
}

/// What is typed on standard input. The case's clock waits until all of it was read, as in Python's cases, where it is all there at the start.
struct Typed {
    text: io::Cursor<Vec<u8>>,
    read: Arc<(Mutex<bool>, Condvar)>,
}

impl io::Read for Typed {
    fn read(&mut self, into: &mut [u8]) -> io::Result<usize> {
        let count = self.text.read(into)?;
        if count == 0 {
            *held(&self.read.0) = true;
            self.read.1.notify_all();
        }
        Ok(count)
    }
}

/// A folder of its own that is gone afterwards.
struct Folder(PathBuf);

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Writes the files that a case begins with.
fn put(folder: &Path, root: &Path, files: &Object) -> Result<(), String> {
    for (name, what) in files.iter() {
        let path = folder.join(name);
        std::fs::create_dir_all(path.parent().unwrap_or(folder)).map_err(|error| said(&error))?;
        let text = |key| what.get(key).and_then(Json::text);
        let written = if what.get("folder").is_some() {
            std::fs::create_dir_all(&path)
        } else if let Some(text) = text("text") {
            std::fs::write(&path, text.replace("{folder}", &slashed(folder)))
        } else if let Some(picture) = text("picture") {
            std::fs::copy(root.join(picture), &path).map(drop)
        } else if let Some(database) = what.get("database") {
            market::proof::store::make(&path, database)?;
            Ok(())
        } else {
            return Err(format!("{name}: this kind of file is not known"));
        };
        written.map_err(|error| format!("{name}: {error}"))?;
    }
    Ok(())
}

type Below = BTreeMap<String, Option<Vec<u8>>>;

/// Every file and folder below, a folder with None.
fn state(folder: &Path, below: &Path, found: &mut Below) -> Result<(), String> {
    for entry in std::fs::read_dir(below).map_err(|error| said(&error))? {
        let path = entry.map_err(|error| said(&error))?.path();
        let name = path.strip_prefix(folder).unwrap_or(&path).to_string_lossy().replace('\\', "/");
        if path.is_dir() {
            found.insert(name, None);
            state(folder, &path, found)?;
        } else {
            found.insert(name, Some(std::fs::read(&path).map_err(|error| said(&error))?));
        }
    }
    Ok(())
}

/// The folder with `/`, which Windows takes as well and which no form of text has a use of its own for.
fn slashed(folder: &Path) -> String {
    folder.to_string_lossy().replace('\\', "/")
}

fn plain(text: &str, folder: &Path) -> String {
    text.replace(&*folder.to_string_lossy(), "{folder}").replace(&slashed(folder), "{folder}").replace(program::VERSION, "{version}")
}

/// A new file as the book has it. `given`: the pictures that the case names.
fn written(name: &str, content: Option<&[u8]>, given: &BTreeMap<String, Pixels>) -> Json {
    let Some(content) = content else { return Object::new().with("folder", true).into() };
    if name.ends_with(".png") {
        let Some(pixels) = decoded(content) else { return "no picture".into() };
        let size: Json = [pixels.width() as i64, pixels.height() as i64].into_iter().map(Json::from).collect();
        let same = given.iter().rfind(|(_, one)| **one == pixels);
        let said = Object::new().with("size", size);
        return if let Some((same, _)) = same { said.with("same as", same.as_str()) } else { said }.into();
    }
    let mut text = String::from_utf8_lossy(content).into_owned();
    if cfg!(windows) {
        text = text.replace("\r\n", "\n"); // as Python's texts have there too; the book was made on a Mac
    }
    let Some((head, rest)) = text.split_once('\n').filter(|_| name.ends_with("recording.jsonl") && text.starts_with('{')) else { return Object::new().with("text", text).into() };
    let mut head = head.to_owned();
    if let Ok(Json::Object(header)) = Json::parse(&head) {
        let words = [("created", "{time}"), ("platform", "{system}"), ("os", "{details}"), ("leafpeek", "{version}")];
        let changed = header.iter().map(|(key, value)| {
            let word = words.iter().find(|(name, _)| *name == key).filter(|_| !matches!(value.text(), Some("made" | "0.2.0")));
            (key.to_owned(), word.map_or_else(|| value.clone(), |(_, word)| Json::from(*word)))
        });
        head = Json::Object(changed.collect()).written_in_letters();
    }
    Object::new().with("text", format!("{head}\n{rest}")).into()
}

/// Rust's answer in the book's form.
fn answered(case: &Json, root: &Path, number: usize) -> Result<Json, String> {
    let folder = Disk.resolved(&std::env::temp_dir()).join(format!("leafpeek-commands-{}-{number}", std::process::id()));
    let folder = Folder(folder);
    let folder = folder.0.as_path();
    for name in ["data", "work"] {
        std::fs::create_dir_all(folder.join(name)).map_err(|error| said(&error))?;
    }
    let none = Object::new();
    let files = case.get("files").and_then(Json::object).unwrap_or(&none);
    put(folder, root, files)?;
    let mut before = Below::new();
    state(folder, folder, &mut before)?;
    let game = case.get("game").cloned().unwrap_or(Json::Null);
    let script: std::collections::VecDeque<Json> = game.get("script").and_then(Json::list).unwrap_or_default().iter().cloned().collect();
    let pictures = files.iter().map(|(_, what)| what).chain(&script).filter_map(|what| what.get("picture")?.text());
    let pictures: BTreeMap<String, Pixels> = pictures.filter_map(|name| Some((name.to_owned(), decoded(&std::fs::read(root.join(name)).ok()?)?))).collect();
    let clock = Clock(Arc::new(Mutex::new(1000.0)));
    let asked: &'static AtomicBool = Box::leak(Box::default());
    let truth = |name| game.get(name).and_then(Json::truth).unwrap_or(true);
    let state_of_game = Mutex::new(State { script, size: (32, 24) });
    let game = Arc::new(Game { root: root.to_owned(), clock: clock.clone(), permitted: truth("permitted"), present: truth("present"), asked, state: state_of_game });
    let platform = move || {
        let game = game.clone();
        Ok(Platform { windows: game.clone(), frames: game.clone(), permissions: game, overlay: || Err("no window opens here".to_owned()) })
    };
    let printed = || {
        let text = Arc::new(Mutex::new(String::new()));
        let to = text.clone();
        (Print(Arc::new(move |line: &str| held(&to).push_str(line))), text)
    };
    let ((out, told), (errors, wrong)) = (printed(), printed());
    let now = case.get("now").and_then(Json::number).unwrap_or(0.0);
    let (reads, waits) = (clock.clone(), clock);
    let typed: String = case.get("typed").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(|line| format!("{line}\n")).collect();
    let all_read = Arc::new((Mutex::new(true), Condvar::new()));
    let typing = all_read.clone();
    let pause: Pause = Arc::new(move |seconds| *held(&waits.0) += seconds.max(0.0));
    let around = Around {
        out,
        errors,
        leafpeek: folder.join("data"),
        home: folder.join("home"),
        shelf: Shelf::plain(Arc::new(Disk), Arc::new(|| "20270115-080000".to_owned())),
        clock: Arc::new(move || {
            drop(all_read.1.wait_while(held(&all_read.0), |read| !*read));
            *held(&reads.0)
        }),
        ends_unheard: &ENDS_UNHEARD,
        hear_breaks: |_| (),
        sleep: pause.clone(),
        pause,
        now: Arc::new(move || Moment { seconds: now, offset: 0 }),
        ahead: Arc::new(|_| Some(0)),
        input: Box::new(move || {
            *held(&typing.0) = false;
            Box::new(io::BufReader::new(Typed { text: io::Cursor::new(typed.clone().into_bytes()), read: typing.clone() }))
        }),
        messages: Box::new(|| Box::new(io::sink())),
        system: System::Windows, // the book's computer
        platform: Box::new(platform),
        details: "a book".to_owned(),
        processes: Arc::new(Nobody),
        opener: None,
        ports: Arc::new(commands::ports::Own),
        web: Arc::new(Nobody),
        program: PathBuf::new(),
        environment: Vec::new(),
        stops: Arc::new(Nobody),
        alone: false,
        asked,
    };
    let words = case.get("command").and_then(Json::list).ok_or("a case has no command")?;
    let words: Vec<String> = words.iter().filter_map(Json::text).map(|word| word.replace("{folder}", &slashed(folder))).collect();
    let code = program::main(&words, 200, &around);
    let mut answer = Object::new().with("exit", i64::from(code));
    let told = [("out", told), ("err", wrong)].map(|(name, text)| (name, plain(&held(&text), folder)));
    let python = case.get("answer").ok_or("a case has no answer")?;
    if python.get("words").is_some() {
        answer = answer.with("words", false);
        for (name, text) in told {
            answer = answer.with(name, !text.is_empty());
        }
    } else {
        for (name, text) in told.into_iter().filter(|(_, text)| !text.is_empty()) {
            let mut lines: Vec<Json> = text.split('\n').map(Json::from).collect();
            lines.pop();
            answer = answer.with(name, lines.into_iter().collect::<Json>());
        }
    }
    let mut after = Below::new();
    state(folder, folder, &mut after)?;
    let mut changed = Object::new();
    for name in before.keys().chain(after.keys()).collect::<std::collections::BTreeSet<_>>() {
        match (before.get(name), after.get(name)) {
            (Some(was), Some(is)) if was == is => {}
            (_, Some(is)) => changed = changed.with(name.as_str(), written(name, is.as_deref(), &pictures)),
            (_, None) => changed = changed.with(name.as_str(), Json::Null),
        }
    }
    Ok(if changed.iter().next().is_some() { answer.with("files", changed) } else { answer }.into())
}

/// Python calls a folder that is not there clean (the epic's `spec/wanted-differences.md`).
const REFUSED_NOW: &str = "check-rules of a folder that is not there";

/// Python's answer with what `items` advises now, where the command `tables` is no longer (the same list).
fn with_new_advice(python: &str) -> String {
    let lacking = python.replace("(run `leafpeek tables update`; if they stay, the source lacks them)", "(a newer LeafPeek may have them)");
    lacking.replace("Bring the tables up to date with `leafpeek tables update`.", "The tables come with LeafPeek: a newer one brings newer tables.")
}

/// Whether the answers are equal. Where Python ends with a traceback, Rust says in one line what is wrong.
fn equal(name: &str, python: &Json, rust: &Json) -> bool {
    if name == REFUSED_NOW {
        return rust.get("exit").and_then(Json::whole) == Some(1) && rust.get("err").is_some();
    }
    if python.get("fails").is_none() {
        return python == rust || told_here(with_new_advice(&python.written())) == told_here(rust.written());
    }
    let one_line = rust.get("err").and_then(Json::list).is_some_and(|lines| lines.len() == 1);
    rust.get("exit") == python.get("exit") && one_line && rust.get("files") == python.get("files")
}

pub fn compare(file: &Path, root: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("commands"), Some(1)) {
        return Err("this is no book \"commands\" of format 1".to_owned());
    }
    let (mut same, mut gone, mut different) = (0, 0, Vec::new());
    for (number, line) in (1..).zip(lines) {
        let case = Json::parse(line).map_err(|why| format!("case {number}: {why}"))?;
        let name = case.get("case").and_then(Json::text).unwrap_or_default();
        let python = case.get("answer").ok_or("a case has no answer")?;
        let rust = answered(&case, root, number)?;
        // It is refused now, and changes nothing
        let of_the_gone = case.get("command").and_then(Json::list).and_then(|words| words.first()?.text()) == Some(GONE);
        if of_the_gone && rust.get("exit").and_then(Json::whole) == Some(2) && rust.get("files").is_none() {
            gone += 1;
            continue;
        }
        if equal(name, python, &rust) {
            same += 1;
            continue;
        }
        different.push(number);
        if show {
            println!("case {number}, {name}\n  Python {}\n  Rust   {}", python.written(), rust.written());
        } else {
            println!("  {number} {name}");
        }
        if first {
            break;
        }
    }
    println!("commands: {same} equal, {} different; {gone} of `leafpeek {GONE}`, which is a program of its own", different.len());
    Ok(same > 0 && different.is_empty())
}
