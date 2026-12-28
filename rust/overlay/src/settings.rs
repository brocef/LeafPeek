//! What the player chose about the overlay, kept in `overlay.json` beside the settings (docs/displays.md, "The overlay's own settings"): where things
//! stand, which cards are folded, the text size, the wait before a capture, and which plugins and groups of drawings are shown. Follows
//! `leafpeek/host/overlay_settings.py`.
//!
//! Only the overlay reads and writes that file, and it writes no other. The core and the plugins do not know what is in it, but for the text size, which
//! the overlay tells the host.

use std::collections::BTreeSet;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, reason, said};
use python::json::repr_text;
use types::{Json, Object};

use crate::ordered::Ordered;

/// The smallest and the largest text of an overlay, compared with the usual size.
pub const TEXT_SIZES: (f64, f64) = (0.6, 2.5);
/// The most seconds that the Capture button can wait.
pub const MOST_DELAY: i64 = 30;
/// Choices for plugins and their groups, above which no more are taken over from views. What the player chooses is always kept.
const MOST_TAKEN_OVER: usize = 1000;
/// Letters of a plugin's or a group's name that is taken over.
const LONGEST_NAME: usize = 200;
/// Seconds after which a file that could not be written is tried again.
const AGAIN: f64 = 1.0;
/// What this version keeps under `settings`.
const KNOWN: [&str; 4] = ["text_size", "capture_delay", "shown", "groups"];
/// The start of a group's setting in the files of an older LeafPeek.
const GROUP: &str = "show_";

/// Names, each true or false.
pub type Switches = Ordered<bool>;

/// What is to be said about the file.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Note {
    /// A warning in the log.
    Log(String),
    /// A problem that the overlay shows for a while.
    Tell(String),
}

/// The places of what was dragged, for each size of the picture, by what it is; in pixels of the game's interface.
pub type Places = Ordered<Ordered<(f64, f64)>>;

/// The file, and what is needed to write it.
struct Kept {
    files: Arc<dyn Files>,
    path: PathBuf,
    /// Its name while it is being written. Two overlays on one folder never write the same one.
    temporary: PathBuf,
    /// False when the file could not be opened, or was damaged and could not be moved aside, so that it must not be written over.
    writes: bool,
    /// When it could last not be written.
    failed: Option<f64>,
    /// Whether the player was told so since it could last be written.
    told: bool,
}

/// The player's choices. The text size and the delay are None, and a plugin or a group is missing, until the player chose or an earlier choice was taken
/// over.
#[derive(Default)]
pub struct OverlaySettings {
    pub places: Places,
    /// The plugins whose cards are folded, for every size of the picture.
    pub folded: BTreeSet<String>,
    pub text_size: Option<f64>,
    pub delay: Option<i64>,
    /// By plugin; also those that are not there now.
    pub shown: Switches,
    /// By plugin, then by group.
    pub groups: Ordered<Switches>,
    /// What a later LeafPeek kept under `settings`; it is saved again as it was.
    unknown: Object,
    /// What an older LeafPeek kept at the top of the file, until the first view.
    before: Object,
    file: Option<Kept>,
    notes: Vec<Note>,
}

fn text_size(value: &Json) -> Option<f64> {
    value.number().filter(|size| (TEXT_SIZES.0..=TEXT_SIZES.1).contains(size))
}

fn delay(value: &Json) -> Option<i64> {
    value.whole().filter(|seconds| (0..=MOST_DELAY).contains(seconds))
}

impl OverlaySettings {
    /// Settings that are kept nowhere.
    pub fn unkept() -> Self {
        Self::default()
    }

    /// Reads the file. `mark` is a text by chance, for the name of the file while it is written. What went wrong is among the notes.
    ///
    /// Only a missing file means that nothing was chosen yet. One that cannot be opened is left alone and not written this run, and a damaged one is set
    /// aside, so that the player's choices are never written over. A wrong value under `folded` or `settings` costs only itself.
    pub fn read(files: Arc<dyn Files>, path: &Path, mark: &str) -> Self {
        let mut found = Self::default();
        let name = file_name(path);
        let not_saved = "the overlay's places and settings are not saved this run";
        let mut writes = true;
        match files.read(path) {
            Ok(data) => match Self::parsed(&data) {
                Some((places, saved)) => {
                    found.places = places;
                    found.take(&saved, &name);
                }
                None => match set_aside(&*files, path) {
                    Ok(moved) => found.warn(path, format!("{name} could not be read; it is kept as {} and a new one is begun", file_name(&moved))),
                    Err(error) => {
                        writes = false;
                        found.warn(path, format!("{name} could not be read or moved aside ({}); {not_saved}", reason(&error)));
                    }
                },
            },
            Err(error) if files::meant(&error) == io::ErrorKind::NotFound => {}
            Err(error) => {
                writes = false; // it is there, but what it holds is not known
                found.warn(path, format!("{name} could not be opened ({}); {not_saved}", reason(&error)));
            }
        }
        let temporary = path.with_file_name(format!(".{name}.{mark}.tmp"));
        found.file = Some(Kept { files, path: path.to_path_buf(), temporary, writes, failed: None, told: false });
        found
    }

    /// The places and the whole file, or None when it is damaged: no JSON, or not of the form that `save` writes.
    fn parsed(data: &[u8]) -> Option<(Places, Object)> {
        let saved = Json::parse(std::str::from_utf8(data).ok()?).ok()?;
        // Python takes true and false for 1 and 0. It also takes a place whose numbers are texts, such as "12", which only a player's own editing can put
        // there; here that is damage. A whole number that is too large for a fraction is damage there too.
        let number = |value: &Json| match value {
            Json::Bool(truth) => Some(f64::from(u8::from(*truth))),
            Json::Fraction(number) => Some(*number),
            _ => value.number().filter(|number| number.is_finite()),
        };
        let place = |value: &Json| {
            let [x, y] = value.list()? else { return None };
            Some((number(x)?, number(y)?))
        };
        let places = saved.get("places")?.object()?.iter().map(|(size, groups)| {
            let groups = groups.object()?.iter().map(|(group, at)| Some((group.to_string(), place(at)?)));
            Some((size.to_string(), groups.collect::<Option<Ordered<_>>>()?))
        });
        Some((places.collect::<Option<Ordered<_>>>()?, saved.object()?.clone()))
    }

    fn take(&mut self, saved: &Object, file: &str) {
        let nothing = Json::Object(Object::new());
        match saved.get("folded").map(|folded| folded.list()?.iter().map(|name| Some(name.text()?.to_string())).collect::<Option<BTreeSet<_>>>()) {
            None => {}
            Some(Some(folded)) => self.folded = folded, // names of plugins that are not loaded are kept: one turned off and on again keeps its fold
            Some(None) => self.wrong(file, "folded", "a list of names"),
        }
        self.before = KNOWN.iter().take(2).filter_map(|&name| Some((name, saved.get(name)?.clone()))).collect();
        let Some(settings) = saved.get("settings").unwrap_or(&nothing).object() else {
            return self.wrong(file, "settings", "a list of names and values");
        };
        self.unknown = settings.iter().filter(|(name, _)| !KNOWN.contains(name)).map(|(name, value)| (name, value.clone())).collect();
        if let Some(given) = settings.get("text_size") {
            self.text_size = text_size(given);
            if self.text_size.is_none() {
                self.wrong(file, "text_size", &format!("a number from {} to {}", TEXT_SIZES.0, TEXT_SIZES.1));
            }
        }
        if let Some(given) = settings.get("capture_delay") {
            self.delay = delay(given);
            if self.delay.is_none() {
                self.wrong(file, "capture_delay", &format!("a whole number from 0 to {MOST_DELAY}"));
            }
        }
        self.shown = self.switches(file, "shown", settings.get("shown").unwrap_or(&nothing));
        let Some(groups) = settings.get("groups").unwrap_or(&nothing).object() else {
            return self.wrong(file, "groups", "a list of plugins");
        };
        for (plugin, chosen) in groups.iter() {
            let found = self.switches(file, &format!("groups of {plugin}"), chosen);
            if !found.is_empty() {
                self.groups.set(plugin, found);
            }
        }
    }

    fn switches(&mut self, file: &str, what: &str, given: &Json) -> Switches {
        let Some(given) = given.object() else {
            self.wrong(file, what, "a list of names, each true or false");
            return Switches::default();
        };
        let mut found = Switches::default();
        for (name, value) in given.iter() {
            match value.truth() {
                Some(value) => found.set(name, value),
                None => self.wrong(file, &format!("{what}: {name}"), "true or false"),
            }
        }
        found
    }

    fn wrong(&mut self, file: &str, what: &str, wanted: &str) {
        self.notes.push(Note::Log(format!("{file}: {} is not {wanted}, so it is not used; the rest is", python::start(what, 100))));
    }

    fn warn(&mut self, path: &Path, text: String) {
        self.notes.push(Note::Log(format!("{text} (in {})", path.parent().unwrap_or(Path::new("")).display())));
        self.notes.push(Note::Tell(text));
    }

    /// What is to be logged and shown since it was last asked, in its order.
    pub fn notes(&mut self) -> Vec<Note> {
        std::mem::take(&mut self.notes)
    }

    /// The file's text. Sizes of the picture for which nothing was dragged are left out, and whatever was not chosen.
    fn text(&self) -> String {
        let switches = |given: &Switches| given.iter().map(|(name, on)| (name, Json::from(*on))).collect::<Object>();
        let place = |&(x, y): &(f64, f64)| Json::from(vec![x, y]);
        let groups = |given: &Ordered<(f64, f64)>| given.iter().map(|(group, at)| (group, place(at))).collect::<Object>();
        let places: Object = self.places.iter().filter(|(_, given)| !given.is_empty()).map(|(size, given)| (size, groups(given).into())).collect();
        let mut settings = self.unknown.clone();
        if let Some(size) = self.text_size {
            settings.set("text_size", size);
        }
        if let Some(delay) = self.delay {
            settings.set("capture_delay", delay);
        }
        if !self.shown.is_empty() {
            settings.set("shown", switches(&self.shown));
        }
        if !self.groups.is_empty() {
            settings.set("groups", self.groups.iter().map(|(plugin, chosen)| (plugin, switches(chosen).into())).collect::<Object>());
        }
        let folded: Vec<String> = self.folded.iter().cloned().collect();
        Json::Object(Object::new().with("places", places).with("folded", folded).with("settings", settings)).written()
    }

    /// Writes the file through a temporary one that then takes its place, so that a crash never leaves half a file. One that could not be written is
    /// tried again by `keep_trying`; that is logged once, and told once, until the file can be written again.
    pub fn save(&mut self, now: f64) {
        let text = self.text();
        let Some(file) = self.file.as_mut().filter(|file| file.writes) else { return };
        let written = write(&*file.files, &file.path, &file.temporary, text.as_bytes());
        let Err((words, error)) = written else {
            (file.failed, file.told) = (None, false);
            return;
        };
        if file.failed.is_none() {
            // On Windows another program may hold the file open for a moment, so the player is told only when it fails again.
            self.notes.push(Note::Log(format!("the overlay's places and settings could not be saved: {words}")));
        } else if !file.told {
            file.told = true;
            let name = file_name(&file.path);
            self.notes.push(Note::Tell(format!("{name} could not be saved ({}); what you choose on the overlay holds until it ends", reason(&error))));
        }
        file.failed = Some(now);
        let _ = file.files.remove(&file.temporary); // it may not have been made
    }

    /// At each drawing: writes the file again a second after it could not be written.
    pub fn keep_trying(&mut self, now: f64) {
        if self.file.as_ref().and_then(|file| file.failed).is_some_and(|failed| now - failed >= AGAIN) {
            self.save(now);
        }
    }

    /// Takes over what was chosen before the overlay kept its own settings, where it has no choice of its own: the view's `earlier`, which the host reads
    /// from the settings files; from an older host, the settings themselves; and for the text size and the delay, where the host has none, what an older
    /// LeafPeek kept in this file. Only for plugins that the view lists. Says whether anything was.
    pub fn take_over(&mut self, view: &Json) -> bool {
        let plugins = || view.get("plugins").and_then(Json::list).unwrap_or_default().iter();
        let name_of = |plugin: &Json| plugin.get("name").and_then(Json::text).map(str::to_string);
        let listed: BTreeSet<String> = plugins().filter_map(name_of).filter(|name| python::count(name) <= LONGEST_NAME).collect();
        let nothing = Object::new();
        let fields = |given: Option<&Json>| given.and_then(Json::object).cloned().unwrap_or_default();
        let (core, offered): (Object, Ordered<Object>) = match view.get("earlier").and_then(Json::object) {
            Some(offered) => {
                (fields(offered.get("core")), offered.iter().filter(|(name, _)| *name != "core").map(|(name, given)| (name.to_string(), fields(Some(given)))).collect())
            }
            None => {
                let shown = |plugin: &Json| nothing.clone().with("shown", plugin.get("shown").cloned().unwrap_or(Json::Null));
                (fields(view.get("settings")), plugins().filter_map(|plugin| Some((name_of(plugin)?, shown(plugin)))).collect())
            }
        };
        let before = std::mem::take(&mut self.before);
        let mut taken = false;
        for given in [&core, &before] {
            if self.text_size.is_none() {
                self.text_size = given.get("text_size").and_then(text_size);
                taken |= self.text_size.is_some();
            }
            if self.delay.is_none() {
                self.delay = given.get("capture_delay").and_then(delay);
                taken |= self.delay.is_some();
            }
        }
        let used = self.shown.len() + self.groups.iter().map(|(_, chosen)| chosen.len()).sum::<usize>();
        let mut room = MOST_TAKEN_OVER.saturating_sub(used);
        for (plugin, given) in offered.iter().filter(|(plugin, _)| listed.contains(*plugin)) {
            for (name, value) in given.iter() {
                if room == 0 {
                    return taken;
                }
                let Some(value) = value.truth().filter(|_| python::count(name) <= LONGEST_NAME) else { continue };
                if name == "shown" && self.shown.get(plugin).is_none() {
                    self.shown.set(plugin, value);
                } else if let Some(group) = name.strip_prefix(GROUP).filter(|group| self.groups.get(plugin).is_none_or(|chosen| chosen.get(group).is_none())) {
                    self.groups.entry(plugin).set(group, value);
                } else {
                    continue;
                }
                taken = true;
                room -= 1;
            }
        }
        taken
    }

    pub fn is_shown(&self, plugin: &str) -> bool {
        self.shown.get(plugin).copied().unwrap_or(true)
    }

    /// Whether the overlay draws a group of a plugin's.
    pub fn show_group(&mut self, plugin: &str, group: &str, shown: bool) {
        self.groups.entry(plugin).set(group, shown);
    }

    /// Where something was dragged to, in this size of the picture.
    pub fn put(&mut self, size: &str, what: &str, place: (f64, f64)) {
        self.places.entry(size).set(what, place);
    }

    /// The text size times `factor`, within its limits, rounded as a player would write it.
    pub fn resized(&self, factor: f64) -> f64 {
        let size = f64::min(f64::max(self.text_size.unwrap_or(1.0) * factor, TEXT_SIZES.0), TEXT_SIZES.1);
        format!("{size:.4}").parse().unwrap_or(size)
    }
}

fn file_name(path: &Path) -> String {
    path.file_name().unwrap_or_default().to_string_lossy().into_owned()
}

/// Writes a file through a temporary one. The error comes with its words, as Python has them.
fn write(files: &dyn Files, path: &Path, temporary: &Path, data: &[u8]) -> Result<(), (String, io::Error)> {
    let folder = path.parent().unwrap_or(Path::new(""));
    files.make_folders(folder).map_err(|error| (said(&error, folder), error))?;
    files.write(temporary, data).map_err(|error| (said(&error, temporary), error))?;
    files.replace(temporary, path).map_err(|error| {
        let both = format!("{} -> {}", said(&error, temporary), repr_text(&path.to_string_lossy()));
        (both, error)
    })
}

/// Moves a damaged file to the first free name beside it: `overlay-damaged.json`, `overlay-damaged-2.json` and so on. Never over a file that is there.
/// Follows `set_aside` in `leafpeek/plugin.py`, for a file without companions.
fn set_aside(files: &dyn Files, path: &Path) -> io::Result<PathBuf> {
    let part = |part: Option<&std::ffi::OsStr>| part.unwrap_or_default().to_string_lossy().into_owned();
    let (stem, end) = (part(path.file_stem()), part(path.extension()));
    let mut number = 1;
    loop {
        let count = if number == 1 { String::new() } else { format!("-{number}") };
        let new = path.with_file_name(format!("{stem}-damaged{count}{}{end}", if end.is_empty() { "" } else { "." }));
        number += 1;
        if files.exists(&new) {
            continue;
        }
        match files.move_new(path, &new) {
            Err(error) if files::meant(&error) == io::ErrorKind::AlreadyExists => {}
            moved => return moved.map(|()| new),
        }
    }
}
