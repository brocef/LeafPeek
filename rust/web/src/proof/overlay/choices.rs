//! The overlay's own settings, on files in memory of which some refuse.

use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{About, Files, Memory};
use overlay::Ordered;
use overlay::settings::{Note, OverlaySettings, Switches};

use super::{Json, Object, list};

/// Files that refuse what they are told to.
#[derive(Debug)]
struct Refusing {
    files: Memory,
    refused: Mutex<Vec<String>>,
}

impl Refusing {
    fn unless(&self, what: &str) -> io::Result<()> {
        let refused = self.refused.lock().unwrap_or_else(PoisonError::into_inner);
        if refused.iter().any(|one| one == what) { Err(ErrorKind::PermissionDenied.into()) } else { Ok(()) }
    }
}

impl Files for Refusing {
    fn read(&self, path: &Path) -> io::Result<Vec<u8>> {
        self.unless("read")?;
        self.files.read(path)
    }
    fn write(&self, path: &Path, data: &[u8]) -> io::Result<()> {
        self.unless("write")?;
        self.files.write(path, data)
    }
    fn replace(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.unless("replace")?;
        self.files.replace(from, to)
    }
    fn move_new(&self, from: &Path, to: &Path) -> io::Result<()> {
        self.unless("move")?;
        self.files.move_new(from, to)
    }
    fn make_folders(&self, path: &Path) -> io::Result<()> {
        self.unless("make")?;
        self.files.make_folders(path)
    }
    fn remove(&self, path: &Path) -> io::Result<()> {
        self.files.remove(path)
    }
    fn about(&self, path: &Path) -> io::Result<About> {
        self.files.about(path)
    }
    fn sync(&self, path: &Path) -> io::Result<()> {
        self.files.sync(path)
    }
    fn list(&self, path: &Path) -> io::Result<Vec<PathBuf>> {
        self.files.list(path)
    }
    // The settings ask for none of these.
    fn write_new_private(&self, _: &Path, _: &[u8]) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
    fn append(&self, _: &Path, _: &[u8]) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
    fn open(&self, _: &Path, _: bool) -> io::Result<Box<dyn files::Open>> {
        Err(ErrorKind::Unsupported.into())
    }
    fn append_line(&self, _: &Path, _: &[u8]) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
    fn make_folder(&self, _: &Path) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
    fn remove_folder(&self, _: &Path) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
    fn remove_all(&self, _: &Path) -> io::Result<()> {
        Err(ErrorKind::Unsupported.into())
    }
}

/// Does one step, and gives its answer.
fn act(step: &[Json], settings: &mut OverlaySettings, files: &Arc<Refusing>) -> Result<Json, String> {
    let name = |at: usize| step.get(at).and_then(Json::text).ok_or("a step lacks a name");
    let amount = |at: usize| step.get(at).and_then(Json::number).ok_or("a step lacks a number");
    match name(0)? {
        "read" => *settings = OverlaySettings::read(files.clone(), Path::new("/lp/overlay.json"), "mark"),
        "unkept" => *settings = OverlaySettings::unkept(),
        "take_over" => return Ok(settings.take_over(step.get(1).ok_or("no view")?).into()),
        "put" => settings.put(name(1)?, name(2)?, (amount(3)?, amount(4)?)),
        "fold" => {
            let name = name(1)?.to_string();
            if !settings.folded.remove(&name) {
                settings.folded.insert(name);
            }
        }
        "resize" => {
            settings.text_size = Some(settings.resized(amount(1)?));
            return Ok(settings.text_size.into());
        }
        "delay" => settings.delay = step.get(1).and_then(Json::whole),
        "show" => {
            let shown = step.get(3).and_then(Json::truth).ok_or("shown or not?")?;
            match step.get(2).and_then(Json::text) {
                None => settings.shown.set(name(1)?, shown),
                Some(group) => settings.show_group(name(1)?, group, shown),
            }
        }
        "is_shown" => return Ok(settings.is_shown(name(1)?).into()),
        "save" => settings.save(amount(1)?),
        "keep_trying" => settings.keep_trying(amount(1)?),
        other => return Err(format!("no step {other}")),
    }
    Ok(Json::Null)
}

pub fn overlay_settings(given: &Json) -> Result<Json, String> {
    let wrong = |error: io::Error| error.to_string();
    let files = Arc::new(Refusing { files: Memory::new(|| 0.0), refused: Mutex::default() });
    let folder = Path::new("/lp");
    files.files.make_folders(folder).map_err(wrong)?;
    if let Some(content) = given.get("content").and_then(Json::text) {
        let bytes: Option<Vec<u8>> = (0..content.len()).step_by(2).map(|at| u8::from_str_radix(content.get(at..at + 2)?, 16).ok()).collect();
        files.files.write(&folder.join("overlay.json"), &bytes.ok_or("no bytes")?).map_err(wrong)?;
    }
    for name in list(given, "beside").iter().filter_map(Json::text) {
        files.files.write(&folder.join(name), b"there").map_err(wrong)?;
    }
    let mut settings = OverlaySettings::unkept();
    let mut found = Vec::new();
    for step in list(given, "steps") {
        *files.refused.lock().unwrap_or_else(PoisonError::into_inner) = list(step, "refused").iter().filter_map(Json::text).map(str::to_string).collect();
        let answer = act(list(step, "do"), &mut settings, &files)?;
        let notes = settings.notes().into_iter().map(|note| match note {
            Note::Log(text) => Json::from(vec!["log".to_string(), text]),
            Note::Tell(text) => Json::from(vec!["tell".to_string(), text]),
        });
        let mut there = Object::new();
        for path in files.files.list(folder).map_err(wrong)? {
            let content: String = files.files.read(&path).map_err(wrong)?.into_iter().map(char::from).collect();
            there.set(path.file_name().unwrap_or_default().to_string_lossy(), content);
        }
        let switches = |given: &Switches| given.iter().map(|(name, on)| (name, Json::from(*on))).collect::<Object>();
        let groups = |given: &Ordered<(f64, f64)>| given.iter().map(|(what, &(x, y))| (what, Json::from(vec![x, y]))).collect::<Object>();
        let answer = Object::new()
            .with("answer", answer)
            .with("notes", notes.collect::<Json>())
            .with("files", there)
            .with("places", Json::from(settings.places.iter().map(|(size, given)| (size, groups(given).into())).collect::<Object>()).written())
            .with("folded", settings.folded.iter().cloned().collect::<Vec<_>>())
            .with("text_size", settings.text_size)
            .with("delay", settings.delay)
            .with("shown", switches(&settings.shown))
            .with("groups", settings.groups.iter().map(|(name, given)| (name, switches(given).into())).collect::<Object>());
        found.push(answer.into());
    }
    Ok(Json::List(found))
}
