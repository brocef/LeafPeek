//! The settings: what is declared, what a file holds, and what `File` does while other programs change its file, hold it and refuse it.

use std::collections::HashMap;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use files::{About, AsWindows, Files, Memory, Refusal};
use host::held::Shelf;
use host::settings::{self, Setting, Value};
use types::{Json, Object};
use yaml::Data;

use super::{held, text};

fn plain(value: &Value) -> Json {
    let mut data = Data::default();
    let item = data.add(value.item());
    held(&data, item, &mut HashMap::new())
}

pub(super) fn texts(texts: Vec<String>) -> Json {
    Json::List(texts.into_iter().map(Json::from).collect())
}

pub(super) fn truth(given: &Json, name: &str) -> bool {
    given.get(name) == Some(&Json::Bool(true))
}

fn read(given: &Json, name: &str) -> Result<Data, String> {
    yaml::load(text(given, name)?).map_err(|error| error.to_string())
}

pub fn declarations(given: &Json) -> Result<Json, String> {
    let data = read(given, "text")?;
    let (found, problems) = settings::declarations(&data, Some(data.root), "tester", truth(given, "core"));
    let one = |one: &Setting| -> Json {
        let limit = |limit: &Option<Value>| limit.as_ref().map_or(Json::Null, plain);
        let kind = match one.kind {
            settings::Type::Boolean => "boolean",
            settings::Type::Integer => "integer",
            settings::Type::Number => "number",
            settings::Type::Text => "text",
        };
        let found = Object::new().with("name", one.name.as_str()).with("type", kind).with("default", plain(&one.default));
        let found = found.with("description", one.description.as_str()).with("minimum", limit(&one.minimum)).with("maximum", limit(&one.maximum));
        found.with("restart", one.restart).with("local", one.local).with("allowed", one.allowed()).with("comment", one.comment()).into()
    };
    Ok(Object::new().with("found", found.iter().map(one).collect::<Vec<_>>()).with("problems", texts(problems)).into())
}

pub fn groups(given: &Json) -> Result<Json, String> {
    let data = read(given, "text")?;
    let (found, problems) = settings::groups(&data, Some(data.root), "tester");
    let found: Vec<Json> = found.into_iter().map(|one| Json::List(vec![one.name.into(), one.description.into(), one.shown.into()])).collect();
    Ok(Object::new().with("found", found).with("problems", texts(problems)).into())
}

pub fn excerpt(given: &Json) -> Result<Json, String> {
    let data = read(given, "text")?;
    Ok(settings::excerpt(&data, data.root).into())
}

pub(super) fn of_content(given: Option<&Json>) -> Result<Vec<u8>, String> {
    let given = given.ok_or("no content")?;
    if let Some(text) = given.text() {
        return Ok(text.as_bytes().to_vec());
    }
    let digits = text(given, "hex")?;
    let byte = |at: usize| u8::from_str_radix(digits.get(at..at + 2)?, 16).ok();
    (0..digits.len()).step_by(2).map(byte).collect::<Option<_>>().ok_or("no hexadecimal digits".to_string())
}

fn content(data: Vec<u8>) -> Json {
    match String::from_utf8(data) {
        Ok(text) => text.into(),
        Err(error) => Object::new().with("hex", error.as_bytes().iter().map(|byte| format!("{byte:02x}")).collect::<String>()).into(),
    }
}

pub fn parse(given: &Json) -> Result<Json, String> {
    Ok(match settings::parse(&of_content(given.get("content"))?) {
        Ok(found) => held(&found, found.root, &mut HashMap::new()),
        Err(why) => why.into(),
    })
}

/// How the file is refused from now on; the names and meanings are those of `file_steps` in Python.
#[derive(Debug, Default)]
pub(super) struct State {
    pub held: i64,
    refused: bool,
    stuck: i64,
    unmovable: bool,
    unwritable: bool,
    at_pause: Vec<Json>,
    at_write: Vec<Json>,
    /// After so many looks at the file, another program writes this into it.
    pub after_looks: Option<(usize, Vec<u8>)>,
    /// Each replacing fails, in the words `[Errno 13] refused`.
    pub refuses_replacing: bool,
}

/// Files in memory, of which one is refused now and then.
#[derive(Debug)]
pub(super) struct Shaky {
    pub files: Memory,
    path: PathBuf,
    state: Mutex<State>,
    /// Refuses as Windows does, with its own numbers, and not in Python's words.
    windows: Option<Refusal>,
}

impl Shaky {
    pub fn new(path: &Path) -> Self {
        Self { files: Memory::new(|| 0.0), path: path.to_path_buf(), state: Mutex::default(), windows: None }
    }

    fn refused(&self, why: &str) -> io::Error {
        let found = self.windows.and_then(|refusal| {
            let files = AsWindows::new(|| 0.0);
            files.refuse(&self.path, Some(refusal));
            files.read(&self.path).err()
        });
        found.unwrap_or_else(|| io::Error::new(io::ErrorKind::PermissionDenied, why))
    }

    pub fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Another program writes the file, or deletes it. A case with a content of another form is told as one that differs.
    fn put(&self, given: &Json) {
        if given.is_null() {
            let _ = self.files.remove(&self.path);
        } else if let (Some(folder), Ok(data)) = (self.path.parent(), of_content(Some(given))) {
            let _ = self.files.make_folders(folder).and_then(|()| self.files.write(&self.path, &data));
        }
    }

    fn put_next(&self, waiting: fn(&mut State) -> &mut Vec<Json>) {
        let next = {
            let mut state = self.state();
            let waiting = waiting(&mut state);
            (!waiting.is_empty()).then(|| waiting.remove(0))
        };
        next.iter().for_each(|next| self.put(next));
    }
}

impl Files for Shaky {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        let mut state = self.state();
        if path == self.path && self.files.exists(path) && (state.held > 0 || state.refused) {
            state.held = (state.held - 1).max(0);
            return Err(self.refused("refused"));
        }
        if path == self.path
            && let Some((looks, data)) = state.after_looks.take()
        {
            if looks == 0 {
                self.files.write(path, &data)?;
            } else {
                state.after_looks = Some((looks - 1, data));
            }
        }
        self.files.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        if self.state().unwritable {
            return Err(self.refused("the disk is full"));
        }
        self.put_next(|state| &mut state.at_write);
        self.files.write(path, data)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        let mut state = self.state();
        if state.refuses_replacing {
            return Err(self.refused("[Errno 13] refused"));
        }
        if state.stuck > 0 {
            state.stuck -= 1;
            return Err(self.refused("in use"));
        }
        self.files.replace(from, to)
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        if self.state().unmovable { Err(self.refused("stays")) } else { self.files.move_new(from, to) }
    }
    fn write_new_private(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.write_new_private(path, data)
    }
    fn append(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.files.append(path, data)
    }
    fn open(&self, path: &Path, anew: bool) -> io::Result<Box<dyn files::Open>> {
        self.files.open(path, anew)
    }
    fn append_line(&self, path: &Path, line: &[u8]) -> io::Result<()> {
        self.files.append_line(path, line)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.files.remove(path)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.files.make_folders(path)
    }
    fn make_folder(&self, path: &Path) -> io::Result<()> {
        self.files.make_folder(path)
    }
    fn remove_folder(&self, path: &Path) -> io::Result<()> {
        self.files.remove_folder(path)
    }
    fn remove_all(&self, path: &Path) -> io::Result<()> {
        self.files.remove_all(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.files.list(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.files.sync(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.files.about(path)
    }
}

/// `file_steps`: what a settings file does, step by step. With the errors that Windows gives for a file that another program holds, and for one that the player
/// may not write, it does the same in every step.
pub fn file(given: &Json) -> Result<Json, String> {
    let found = file_with(given, None)?;
    for refusal in [Refusal::Denied, Refusal::Held, Refusal::Locked] {
        let of_windows = file_with(given, Some(refusal))?;
        if without_reasons(&of_windows) != without_reasons(&found) {
            return Ok(Object::new().with(format!("with Windows' error {refusal:?}"), of_windows).into());
        }
    }
    Ok(found)
}

/// The answer without the words that say why a file was refused. Those of Windows run from its number to the end of the path or paths.
fn without_reasons(answer: &Json) -> String {
    let text = answer.written();
    let mut parts = text.split("[WinError ");
    let mut found = parts.next().unwrap_or_default().to_owned();
    for part in parts {
        found.push_str("why)");
        found.push_str(part.split_once("')").map_or(part, |(_, rest)| rest));
    }
    ["refused", "in use", "stays", "the disk is full"].into_iter().fold(found, |text, word| text.replace(word, "why"))
}

fn file_with(given: &Json, windows: Option<Refusal>) -> Result<Json, String> {
    let data = read(given, "settings")?;
    let mut declared = settings::declarations(&data, Some(data.root), "tester", true).0;
    let automatic = given.get("automatic").and_then(Json::list).ok_or("no automatic")?;
    for one in &mut declared {
        one.automatic = automatic.iter().any(|name| name.text() == Some(&one.name));
    }
    if let Some(on) = given.get("on").and_then(Json::truth) {
        declared = settings::for_plugin(on, declared);
    }
    let path = Path::new("/settings/one.yaml");
    let files = Arc::new(Shaky { windows, ..Shaky::new(path) });
    let pauses = Arc::new(Mutex::new(Vec::new()));
    let pause: host::given::Pause = {
        let (files, pauses) = (files.clone(), pauses.clone());
        Arc::new(move |seconds| {
            pauses.lock().unwrap_or_else(PoisonError::into_inner).push(Json::from(types::fraction_text(seconds)));
            files.put_next(|state| &mut state.at_pause);
        })
    };
    let refusing = files.clone();
    let shelf = Shelf { files: files.clone(), may_not_read: Arc::new(move |_, _| refusing.state().refused), stamp: Arc::new(|| "20261227-174500".to_string()) };
    let mut file = settings::File::new(path, "settings/one.yaml", "one", declared, shelf.clone(), pause.clone(), truth(given, "turned_off_once"));
    let (mut answers, mut told) = (Vec::new(), Json::from(Object::new()));
    let pairs = |pairs: &[(String, Value)]| Json::List(pairs.iter().map(|(name, value)| Json::List(vec![name.as_str().into(), plain(value)])).collect());
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        let step = step.list().ok_or("a step is no list")?;
        let (what, one, other) = (step.first().and_then(Json::text).ok_or("a step without a name")?, step.get(1), step.get(2));
        let (mut changed, mut problems) = (Vec::new(), Vec::new());
        match what {
            "file" => files.put(one.ok_or("no content")?),
            "state" => {
                let mut state = files.state();
                let other = other.ok_or("no value")?;
                match one.and_then(Json::text).unwrap_or_default() {
                    "held" => state.held = other.whole().ok_or("held is no number")?,
                    "stuck" => state.stuck = other.whole().ok_or("stuck is no number")?,
                    "refused" => state.refused = *other == Json::Bool(true),
                    "unmovable" => state.unmovable = *other == Json::Bool(true),
                    "unwritable" => state.unwritable = *other == Json::Bool(true),
                    "at_pause" => state.at_pause = other.list().ok_or("no list")?.to_vec(),
                    "at_write" => state.at_write = other.list().ok_or("no list")?.to_vec(),
                    name => return Err(format!("no state {name}")),
                }
            }
            "open" => problems = file.open(one.and_then(Json::whole).and_then(|tries| tries.try_into().ok()).ok_or("no tries")?, None),
            "check" => (changed, problems) = file.check(one.and_then(Json::number).ok_or("no time")?),
            "set" => {
                let name = one.and_then(Json::text).ok_or("no name")?;
                let data = other.and_then(Json::text).and_then(|text| yaml::load(text).ok()).ok_or("no value")?;
                let value = Value::of(data.root()).and_then(|value| file.setting(name)?.fit(&value)).ok_or("the value does not fit")?;
                (changed, problems) = file.set(name, value);
            }
            "finish" => problems = file.finish(None, None),
            _ if files.state().held > 0 => {}
            _ => changed = settings::read_values(path, &shelf, &pause).unwrap_or_default(),
        }
        let mut now = Object::new();
        for one in files.files.list(Path::new("/settings")).unwrap_or_default() {
            now.set(one.file_name().unwrap_or_default().to_string_lossy(), content(files.files.read(&one).map_err(|error| error.to_string())?));
        }
        let now = Json::from(now);
        let undeclared: Vec<(String, Value)> = ["old", "a"].into_iter().filter_map(|name| Some((name.to_string(), file.undeclared(name)?))).collect();
        answers.push(Json::from(
            Object::new()
                .with("changed", pairs(&changed))
                .with("problems", texts(problems))
                .with("values", pairs(file.values()))
                .with("unsaved", texts(file.unsaved().iter().cloned().collect()))
                .with("waits", file.waits())
                .with("held_back", file.held_back())
                .with("undeclared", pairs(&undeclared))
                .with("pauses", std::mem::take(&mut *pauses.lock().unwrap_or_else(PoisonError::into_inner)))
                .with("files", if now == told { "as before".into() } else { now.clone() }),
        ));
        told = now;
    }
    Ok(answers.into())
}

#[cfg(test)]
mod tests {
    use host::settings::core_declarations;

    #[test]
    fn every_setting_of_the_core_is_declared_well() {
        let (found, problems) = core_declarations();
        assert!(problems.is_empty() && found.len() == 10, "{problems:?}");
    }
}
