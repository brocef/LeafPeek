//! Plugins that a player loaded from a file, in a web page (docs/browser-reader.md, "Plugins from files"): where each one's things lie, what the player is told before one is loaded, and which of them runs.
//!
//! **Everything of such a plugin lies in one folder,** `loaded/<name>/`: its file `plugin.js`, `settings.yaml`, and in `data/` what it keeps. Nothing of LeafPeek's own plugins lies there, also when the plugin has the name
//! of one and stands in for it. The browser saves or holds back such a folder as a whole (`web/library/src/reader/room.ts`), so after a page that closed in the middle there is the plugin of before with its things, or the
//! new one with its own, and never a half of each.
//!
//! **What was stopped stays so.** Which plugins are off, and why, is noted in `settings/loaded.json`. It is a file of LeafPeek's own, so a plugin that has used up its room cannot keep the note from being saved.
//!
//! **What the player agreed to is kept,** in a file `agreed` in that folder, and compared at each start: a newer LeafPeek can give a plugin more than the one that asked. A plugin that would get anything else does not start before the
//! player has agreed to that too.
//!
//! **The copy for a stand-in is made late:** right before its first start, when the run of LeafPeek's own has ended and saved. Until then a file `copy` in its folder says that it is still to be made. Whatever interrupts it,
//! the next start makes it anew.

use std::collections::{BTreeMap, BTreeSet};
use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{Files, Found, Memory, said};
use types::ui::check::is_plugin_name;
use types::{Json, Object};

use super::names_of_others::may_keep_names;
use super::room::{EACH, LARGEST, LOADED, Most, Room};
use super::{Manifest, NamesOfOthers, of_file, one_apart};

const PLUGIN: &str = "plugin.js";
const SETTINGS: &str = "settings.yaml";
const DATA: &str = "data";
/// While it is there, the copy of what LeafPeek's own plugin has is still to be made.
const COPY: &str = "copy";
/// The title of a plugin whose file was removed and whose data stayed, so that whoever loads another one of its name is told whose data it gets.
const TITLE: &str = "title";
/// What the player agreed to that it gets, as a list of the words of `Look::new`.
const AGREED: &str = "agreed";
/// What it gave up of its database, which `rust/web/src/shut_in.rs` writes beside its folder of files.
const NOT_KEPT: &str = "data.not-kept.json";
/// Files that a plugin which was just loaded must have room for: its own, what was agreed to, its settings, and one that it keeps.
const AT_LEAST: u64 = 4;
/// Letters of a file's name in a plugin's folder.
const LONGEST_NAME: usize = 100;

/// Why no plugin from a file runs in some browsers. It follows "… is off: ".
pub const NOT_APART: &str = "this browser does not keep plugins from files apart, so one could read what another has written.";
/// Why one does not run that would get more than the player agreed to. It follows "… is off: ".
pub const NOT_AGREED: &str = "it would get more than you have agreed to. The page on which you load plugins says what, and asks you.";

/// Whether a plugin that a page shuts in may give a file this name. It is one word with an ending and without a folder, and the same on every system.
pub fn is_file_name(name: &str) -> bool {
    let plain = |letter: char| matches!(letter, 'a'..='z' | '0'..='9' | '_' | '-');
    let mut words = name.split('.');
    let first = words.next().unwrap_or_default();
    let mut endings = words.peekable();
    let begins = first.starts_with(|letter: char| letter.is_ascii_lowercase() || letter.is_ascii_digit()) && first.chars().all(plain);
    name.len() <= LONGEST_NAME && begins && endings.peek().is_some() && endings.all(|word| !word.is_empty() && word.chars().all(plain))
}

/// What is noted of a plugin that does not run.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
struct Note {
    /// It stood in for one of LeafPeek's own, which runs again in its place.
    aside: bool,
    /// Why, in words for the player. Empty when the player wanted it so.
    why: String,
}

/// Whether what LeafPeek's own plugin has can be copied for one that stands in for it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Copying {
    /// It stands in for none.
    ForNone,
    Offered,
    /// Why not.
    Refused(String),
}

/// What a file holds, before any of its code runs: what the player is asked about.
#[derive(Debug, Clone)]
pub struct Look {
    /// As it will run. One that stands in for another has that one's title here.
    pub manifest: Manifest,
    /// The title that the file itself gives.
    pub title: String,
    /// The checksum of the whole file. `Loaded::take` takes only the file that was looked at.
    pub checksum: String,
    /// Title and version of the one that is there already.
    pub before: Option<(String, String)>,
    /// The title of an earlier plugin of this name whose file is gone and whose data or settings are still there: this one would get them.
    pub left_by: Option<String>,
    /// What it asks for that the one before it did not, in a word each: `reads:shop`, `events:died`, `every_picture`, `names`, `database`, `title`, and `data` with `left_by`.
    pub new: Vec<String>,
    /// The title of LeafPeek's own plugin whose place it takes.
    pub stands_in_for: Option<String>,
    pub copying: Copying,
}

/// How a plugin that has its place among the others stands now.
#[derive(Debug, Clone, Default)]
pub struct Now {
    pub on: bool,
    /// The title under which it is shown, with which LeafPeek's words for its problem begin.
    pub called: String,
    pub problem: String,
    /// It keeps a database and has not begun for a while (`Running::still_starting`).
    pub starting: bool,
    /// Milliseconds that it needs for a drawing, where that is known.
    pub takes: Option<u32>,
}

pub struct Loaded {
    files: Arc<Memory>,
    /// LeafPeek's.
    folder: PathBuf,
    room: Arc<Room>,
    names: NamesOfOthers,
    /// LeafPeek's own plugins, whichever of them runs.
    own: Vec<Manifest>,
    /// Whether this browser keeps strangers' plugins apart. None until the page's worker has found out.
    apart: Mutex<Option<bool>>,
}

/// Bytes as the player reads them, and never less than there are.
fn megabytes(bytes: u64) -> String {
    format!("{:.1} MB", bytes.div_ceil(100_000) as f64 / 10.0)
}

fn no_room(lacks: Most) -> String {
    if lacks.bytes > 0 {
        format!("LeafPeek has no room for it in this browser: {} are missing.", megabytes(lacks.bytes))
    } else {
        format!("LeafPeek has no room for it in this browser: it already keeps too many files, by {}.", lacks.files)
    }
}

/// The same for one that was not there before, which needs as much free as it may keep.
fn no_room_for_a_new_one(lacks: Most) -> String {
    if lacks.bytes == 0 {
        return no_room(lacks);
    }
    format!(
        "LeafPeek has no room for it in this browser: each plugin from a file needs {} free for what it keeps, and {} are missing.",
        megabytes(EACH.bytes),
        megabytes(lacks.bytes)
    )
}

/// What a manifest asks for, each in a word.
fn asks(manifest: &Manifest, sees_names: bool) -> Vec<String> {
    let reads = manifest.names.iter().flatten().map(|panel| format!("reads:{panel}")); // one with `reads: all` names every panel
    let events = manifest.events.iter().map(|event| format!("events:{event}"));
    let mut all: Vec<String> = reads.chain(events).collect();
    if manifest.every_picture() {
        all.push("every_picture".to_owned());
    }
    if sees_names {
        all.push("names".to_owned());
    }
    if manifest.keeps_a_database() {
        all.push("database".to_owned());
    }
    all
}

fn agreed_text(asks: Vec<String>) -> String {
    asks.into_iter().map(Json::from).collect::<Json>().written()
}

fn version(manifest: &Manifest) -> String {
    manifest.package.as_ref().map(|package| package.version.clone()).unwrap_or_default()
}

impl Loaded {
    pub fn new(files: Arc<Memory>, folder: &Path, room: Arc<Room>, names: NamesOfOthers, own: Vec<Manifest>) -> Self {
        Self { files, folder: folder.to_owned(), room, names, own, apart: Mutex::new(None) }
    }

    pub fn names(&self) -> NamesOfOthers {
        self.names
    }

    /// LeafPeek's own plugin of this name.
    pub fn own(&self, name: &str) -> Option<&Manifest> {
        self.own.iter().find(|one| one.name == name)
    }

    /// All of LeafPeek's own.
    pub fn all_own(&self) -> &[Manifest] {
        &self.own
    }

    /// Whether this plugin gets to see other players' names, for which the player has to be asked. One that stands in for LeafPeek's own can also get them by a copy of what that one has kept, and by what a page hands over.
    pub fn sees_names(&self, manifest: &Manifest) -> bool {
        self.names == NamesOfOthers::Shown && (self.names.seen_with(manifest.names.as_ref(), &manifest.events) || self.own(&manifest.name).is_some())
    }

    /// The switch for this one plugin: nothing with a name in it goes to one that never asked for them.
    pub fn names_for(&self, manifest: &Manifest) -> NamesOfOthers {
        if self.sees_names(manifest) { NamesOfOthers::Shown } else { NamesOfOthers::Hidden }
    }

    fn asks(&self, manifest: &Manifest) -> Vec<String> {
        asks(manifest, self.sees_names(manifest))
    }

    /// What the player agreed to for the plugin of this name. Nothing where that cannot be read, so that they are asked once more.
    fn agreed(&self, name: &str) -> Vec<String> {
        let said = self.files.read(&self.of(name).join(AGREED)).ok().and_then(|content| Json::parse_bytes(&content).ok());
        said.as_ref().and_then(Json::list).unwrap_or_default().iter().filter_map(|one| one.text().map(str::to_owned)).collect()
    }

    /// What this plugin would get beyond what the player has agreed to.
    pub fn not_agreed(&self, manifest: &Manifest) -> Vec<String> {
        let agreed = self.agreed(&manifest.name);
        self.asks(manifest).into_iter().filter(|one| !agreed.contains(one)).collect()
    }

    fn keep_agreed(&self, manifest: &Manifest) -> io::Result<()> {
        self.files.write(&self.of(&manifest.name).join(AGREED), agreed_text(self.asks(manifest)).as_bytes())
    }

    /// Whether anything of a plugin from a file is kept under this name.
    pub fn knows(&self, name: &str) -> bool {
        self.names_there().contains(name)
    }

    /// Whether plugins from files may run here. None while nobody knows.
    pub fn apart(&self) -> Option<bool> {
        *super::locked(&self.apart)
    }

    pub fn found_out(&self, apart: bool) {
        *super::locked(&self.apart) = Some(apart);
    }

    fn of(&self, name: &str) -> PathBuf {
        self.folder.join(LOADED).join(name)
    }

    pub fn settings(&self, name: &str) -> PathBuf {
        self.of(name).join(SETTINGS)
    }

    pub fn data(&self, name: &str) -> PathBuf {
        self.of(name).join(DATA)
    }

    /// Whether settings are kept for a plugin from a file of this name, which nothing takes the place of.
    pub fn has_settings(&self, name: &str) -> bool {
        self.files.is_file(&self.settings(name))
    }

    /// The path of a plugin's file.
    pub fn file(&self, name: &str) -> PathBuf {
        self.of(name).join(PLUGIN)
    }

    // What is noted

    fn notes_file(&self) -> PathBuf {
        self.folder.join("settings").join("loaded.json")
    }

    /// The notes by the plugins' names. The error is for a file that is there and cannot be understood: then nobody knows what was stopped.
    fn notes(&self) -> Result<BTreeMap<String, Note>, String> {
        let path = self.notes_file();
        if !self.files.is_file(&path) {
            return Ok(BTreeMap::new());
        }
        let wrong = || "LeafPeek cannot read which plugins from files were stopped, so it starts none of them by itself. Load it again to use it.".to_owned();
        let found = self.files.read(&path).ok().and_then(|content| Json::parse_bytes(&content).ok()).ok_or_else(wrong)?;
        let one = |(name, note): (&str, &Json)| Some((name.to_owned(), Note { aside: note.get("aside")?.truth()?, why: note.get("why")?.text()?.to_owned() }));
        found.object().and_then(|all| all.iter().map(one).collect()).ok_or_else(wrong)
    }

    fn note_of(&self, name: &str) -> Option<Note> {
        match self.notes() {
            Ok(mut notes) => notes.remove(name),
            Err(why) => Some(Note { aside: self.own(name).is_some(), why }),
        }
    }

    /// Notes something of a plugin, or that there is nothing to note any more.
    fn note(&self, name: &str, note: Option<Note>) {
        let mut notes = self.notes().unwrap_or_else(|why| {
            let all = self.names_there().into_iter().map(|name| (name.clone(), Note { aside: self.own(&name).is_some(), why: why.clone() }));
            all.collect()
        });
        let before = notes.get(name).cloned();
        match note {
            Some(note) => _ = notes.insert(name.to_owned(), note),
            None => _ = notes.remove(name),
        }
        if notes.get(name) == before.as_ref() {
            return;
        }
        let one = |(name, note): (&String, &Note)| (name.clone(), Json::from(Object::new().with("aside", note.aside).with("why", note.why.as_str())));
        let text = Json::Object(notes.iter().map(one).collect()).written();
        let path = self.notes_file();
        let written = self.files.make_folders(&self.folder.join("settings")).and_then(|()| self.files.write(&path, text.as_bytes()));
        debug_assert!(written.is_ok(), "{written:?}"); // in a browser it lies in memory, where only a folder of this name could be in the way
    }

    /// Why this plugin was stopped, if it was: it stays off until the player starts it.
    pub fn stopped(&self, name: &str) -> Option<String> {
        self.note_of(name).filter(|note| !note.aside).map(|note| note.why)
    }

    pub fn was_stopped(&self, name: &str, why: &str) {
        self.note(name, Some(Note { aside: false, why: why.to_owned() }));
    }

    /// The player turned it on or off, which its settings say.
    pub fn is_turned(&self, name: &str) {
        self.note(name, None);
    }

    /// LeafPeek's own runs again in the place of this one. What this one has stays.
    pub fn steps_aside(&self, name: &str, why: &str) {
        self.note(name, Some(Note { aside: true, why: why.to_owned() }));
    }

    // What there is

    /// The names of the folders that have a file in them.
    fn names_there(&self) -> BTreeSet<String> {
        let all = self.files.walk(&self.folder.join(LOADED));
        all.into_iter().filter_map(|file| file.path.split_once('/').map(|(name, _)| name.to_owned())).filter(|name| is_plugin_name(name)).collect()
    }

    fn is_there(&self, name: &str) -> bool {
        self.files.is_file(&self.file(name))
    }

    /// The plugin that is kept under this name, or why it cannot be used, such as by a LeafPeek that has a newer rule.
    fn kept(&self, name: &str) -> Result<Manifest, String> {
        let path = self.file(name);
        let manifest = of_file(&self.files.read(&path).map_err(|error| said(&error, &path))?, &path)?;
        if manifest.name == name { Ok(manifest) } else { Err("its file has another name than its folder".to_owned()) }
    }

    /// The title of the plugin that left data or settings under this name, or the name itself where nobody knows it. None: there are none.
    fn left_by(&self, name: &str) -> Option<String> {
        let left = self.files.walk(&self.of(name)).iter().any(|file| file.path == SETTINGS || file.path.starts_with("data/"));
        left.then(|| self.title_left(name).unwrap_or_else(|| name.to_owned()))
    }

    fn title_left(&self, name: &str) -> Option<String> {
        String::from_utf8(self.files.read(&self.of(name).join(TITLE)).ok()?).ok()
    }

    /// The plugins from files that take their places at LeafPeek's start, in the order of their names. One that stands aside, cannot be used, or stands in for one of LeafPeek's own and would get more than was agreed to is not
    /// among them, so that LeafPeek's own runs.
    pub fn placed(&self) -> Vec<Manifest> {
        let apart = self.apart() != Some(false); // else the own ones run, and one that stands in for none says why it is off
        let names = self.names_there().into_iter().filter(|name| self.is_there(name) && (apart || self.own(name).is_none()) && self.note_of(name).is_none_or(|note| !note.aside));
        let kept = names.filter_map(|name| one_apart(self.kept(&name).ok()?, &self.own).ok()).map(|(manifest, _)| manifest);
        kept.filter(|manifest| self.own(&manifest.name).is_none() || self.not_agreed(manifest).is_empty()).collect()
    }

    /// All that is kept, for the page: `{"apart", "plugins": [{"name", "title", "version", "stands_in_for", "aside", "why", "asks", "on", "called", "starting", "takes", "there", "files", "bytes"}]}`. `there`: its file is kept, and not only
    /// what it had saved. `aside`: LeafPeek's own runs in its place, and `why` says why, or is empty when the player went back to it. `asks`: what it would get beyond what was agreed to, for which it does not run.
    /// @param now how the plugin from a file of this name stands, where it has its place
    pub fn list(&self, now: impl Fn(&str) -> Option<Now>) -> Json {
        let one = |name: String| {
            let all = self.files.walk(&self.of(&name));
            let found = if self.is_there(&name) { Some(self.kept(&name).and_then(|kept| one_apart(kept.clone(), &self.own).map(|_| kept))) } else { None };
            let note = self.note_of(&name).unwrap_or_default();
            let (kept, wrong) = match found {
                Some(Ok(kept)) => (Some(kept), None),
                Some(Err(why)) => (None, Some(why)),
                None => (None, None),
            };
            let stands_in_for = self.own(&name).map(|own| own.title.clone());
            let asks = kept.as_ref().map(|kept| self.not_agreed(kept)).unwrap_or_default();
            let aside = wrong.is_some() || note.aside || self.apart() == Some(false) || !asks.is_empty();
            let now = now(&name);
            let why = if let Some(wrong) = wrong {
                wrong
            } else if self.is_there(&name) && self.apart() == Some(false) {
                format!("It is off: {NOT_APART}")
            } else if !note.why.is_empty() {
                note.why
            } else if asks.is_empty() {
                now.as_ref().map(|now| now.problem.clone()).unwrap_or_default()
            } else {
                format!("It is off: {NOT_AGREED}")
            };
            Json::from(
                Object::new()
                    .with("name", name.as_str())
                    .with("title", kept.as_ref().map(|kept| kept.title.clone()).or_else(|| self.title_left(&name)))
                    .with("version", kept.as_ref().map(version))
                    .with("aside", aside && stands_in_for.is_some())
                    .with("stands_in_for", stands_in_for)
                    .with("why", why)
                    .with("asks", asks.into_iter().map(Json::from).collect::<Json>())
                    .with("on", now.as_ref().is_some_and(|now| now.on))
                    .with("called", now.as_ref().map(|now| now.called.clone()))
                    .with("starting", now.as_ref().is_some_and(|now| now.starting))
                    .with("takes", now.and_then(|now| now.takes).map(i64::from))
                    .with("there", self.is_there(&name))
                    .with("files", all.len() as i64)
                    .with("bytes", all.iter().map(|file| file.size).sum::<u64>() as i64),
            )
        };
        Object::new().with("apart", self.apart()).with("plugins", self.names_there().into_iter().map(one).collect::<Json>()).into()
    }

    // Loading

    /// What a file holds, or why it is not taken. Nothing of it runs, and nothing is changed.
    pub fn look(&self, content: &[u8]) -> Result<Look, String> {
        let kept = of_file(content, &PathBuf::from(LOADED))?;
        let (name, title) = (kept.name.clone(), kept.title.clone());
        let (manifest, _) = one_apart(Manifest { folder: self.file(&name), ..kept }, &self.own)?;
        let before = if self.is_there(&name) { self.kept(&name).ok() } else { None };
        let mut new = self.asks(&manifest);
        if let Some(before) = &before {
            let had = self.agreed(&name); // and not what the one before asks for: it may never have been agreed to
            new.retain(|one| !had.contains(one));
            if before.title != title {
                new.push("title".to_owned()); // it may be somebody else's plugin, which would get what the other one kept
            }
        }
        let left_by = if before.is_none() { self.left_by(&name) } else { None };
        new.extend(left_by.iter().map(|_| "data".to_owned()));
        let more = self.needs(&name, content.len() as u64, agreed_text(self.asks(&manifest)).len() as u64);
        if more != Most::default()
            && let Some(lacks) = self.room.lacks(&self.of(&name), more)
        {
            return Err(if self.is_there(&name) { no_room(lacks) } else { no_room_for_a_new_one(lacks) });
        }
        let own = self.own(&name);
        let copying = own.map_or(Copying::ForNone, |own| self.copying(own, more).map_or_else(Copying::Refused, |_| Copying::Offered));
        Ok(Look {
            manifest,
            title,
            checksum: python::sha256::of(content),
            before: before.map(|before| (before.title.clone(), version(&before))),
            left_by,
            new,
            stands_in_for: own.map(|own| own.title.clone()),
            copying,
        })
    }

    /// How much more its folder may come to have than now: its file, the note of what was agreed to, and for a new one all that it may keep.
    fn needs(&self, name: &str, size: u64, agreed: u64) -> Most {
        let all = self.files.walk(&self.of(name));
        let had = |path: &str| all.iter().find(|file| file.path == path).map(|file| file.size);
        let grows = size.saturating_sub(had(PLUGIN).unwrap_or_default()) + agreed.saturating_sub(had(AGREED).unwrap_or_default());
        if had(PLUGIN).is_some() {
            return Most { bytes: grows, files: u64::from(had(AGREED).is_none()) };
        }
        let keeps: u64 = all.iter().map(|file| file.size).sum();
        Most { bytes: grows + EACH.bytes.saturating_sub(keeps), files: AT_LEAST.saturating_sub(all.len() as u64) }
    }

    /// What of LeafPeek's own plugin's files a stand-in would get, or why none. Only one of which nothing is there yet gets any, or one whose copy is still to be made: the copy would take the place of what it has.
    /// @param more what the stand-in needs besides
    fn copying(&self, own: &Manifest, more: Most) -> Result<Vec<Found>, String> {
        let its = self.files.walk(&self.of(&own.name));
        if !its.is_empty() && !self.files.is_file(&self.of(&own.name).join(COPY)) {
            return Err("It goes on with what it has kept before.".to_owned());
        }
        let mut found = self.files.walk(&self.folder.join("plugin-data").join(&own.name));
        found.retain(|file| is_file_name(&file.path));
        if !found.is_empty() && self.names == NamesOfOthers::Hidden && may_keep_names(own.names.as_ref()) {
            return Err("What LeafPeek's own plugin has kept can hold the names of other players, which a plugin from a file does not get.".to_owned());
        }
        let bytes: u64 = found.iter().map(|file| file.size).sum();
        if bytes > EACH.bytes || found.iter().any(|file| file.size > LARGEST) {
            return Err(format!(
                "What LeafPeek's own plugin has kept is too large: {}. A plugin from a file may keep {}, and no file above {}.",
                megabytes(bytes),
                megabytes(EACH.bytes),
                megabytes(LARGEST)
            ));
        }
        let files = found.len() as u64;
        if files > EACH.files {
            return Err(format!("What LeafPeek's own plugin has kept are {files} files, and a plugin from a file may keep {}.", EACH.files));
        }
        // At loading these bytes are among those that every plugin needs room for
        match self.room.lacks(&self.of(&own.name), Most { bytes: more.bytes.max(bytes), files: more.files.max(AT_LEAST) + files }) {
            Some(lacks) => Err(no_room(lacks)),
            None => Ok(found),
        }
    }

    /// Keeps a file that the player wants loaded. Whatever is wrong is found before anything is changed.
    ///
    /// `seen`: the checksum of the file that the player was told about. `agreed`: what of `Look::new` they were told. So a file that was changed meanwhile, or one that asks for more without a word to the player, is not taken.
    pub fn take(&self, content: &[u8], seen: &str, agreed: &[&str], copy: bool) -> Result<Look, String> {
        let look = self.look(content)?;
        if look.checksum != seen {
            return Err("The file has changed since you looked at it. Look at it once more.".to_owned());
        }
        if look.new.iter().any(|new| !agreed.contains(&new.as_str())) {
            return Err("The file asks for more than you were told. Look at it once more.".to_owned());
        }
        if copy {
            match &look.copying {
                Copying::Offered => {}
                Copying::Refused(why) => return Err(why.clone()),
                Copying::ForNone => return Err("There is nothing to copy for it.".to_owned()),
            }
        }
        let name = &look.manifest.name;
        let failed = |error: io::Error| said(&error, &self.file(name));
        self.files.make_folders(&self.of(name)).map_err(failed)?;
        let to_copy = self.of(name).join(COPY);
        if copy {
            self.files.write(&to_copy, b"").map_err(failed)?;
        } else if self.files.is_file(&to_copy) {
            // One that was never made, and that the player does not want any more
            self.files.remove(&to_copy).map_err(failed)?;
            self.empty(&self.data(name)).map_err(failed)?;
        }
        self.files.write(&self.file(name), content).map_err(failed)?; // in one step: until then the one of before is whole
        self.keep_agreed(&look.manifest).map_err(failed)?; // after it, so that whatever breaks off in between leaves one that asks, and never one that gets more than was agreed to
        let title = self.of(name).join(TITLE);
        if self.files.is_file(&title) {
            self.files.remove(&title).map_err(failed)?;
        }
        self.note(name, None);
        Ok(look)
    }

    /// The player starts the plugin that is kept under this name, without its file: one that stands aside or was stopped, or that would get more than was agreed to. `agreed`: what of that they were told.
    pub fn take_again(&self, name: &str, agreed: &[&str]) -> Result<Manifest, String> {
        if !self.is_there(name) {
            return Err("There is no such plugin from a file.".to_owned());
        }
        let (manifest, _) = one_apart(self.kept(name)?, &self.own)?;
        let not_agreed = self.not_agreed(&manifest);
        if not_agreed.iter().any(|one| !agreed.contains(&one.as_str())) {
            return Err("It asks for more than you were told. Look at it once more.".to_owned());
        }
        if !not_agreed.is_empty() {
            self.keep_agreed(&manifest).map_err(|error| said(&error, &self.of(name)))?;
        }
        self.note(name, None);
        Ok(manifest)
    }

    fn empty(&self, folder: &Path) -> io::Result<()> {
        if self.files.is_folder(folder) { self.files.remove_all(folder) } else { Ok(()) }
    }

    /// Makes the copy for a stand-in, if it is still to be made. Called right before it starts, when nothing of the plugin before it runs any more.
    pub fn make_the_copy(&self, name: &str) -> Result<(), String> {
        let to_copy = self.of(name).join(COPY);
        let Some(own) = self.own(name).filter(|_| self.files.is_file(&to_copy)) else { return Ok(()) };
        let found = self.copying(own, Most::default())?;
        let (from, to) = (self.folder.join("plugin-data").join(name), self.data(name));
        let copied = self.empty(&to).and_then(|()| self.files.make_folders(&to)).and_then(|()| {
            found.iter().try_for_each(|file| self.files.write(&to.join(&file.path), &self.files.read(&from.join(&file.path))?))?;
            self.files.remove(&to_copy)
        });
        copied.map_err(|error| said(&error, &to))
    }

    /// Takes a plugin's file away, with all that it has kept or without. Nothing of it may run any more when its data go.
    pub fn remove(&self, name: &str, data: bool) -> Result<(), String> {
        if !self.knows(name) {
            return Err("There is no such plugin from a file.".to_owned());
        }
        let failed = |error: io::Error| said(&error, &self.of(name));
        if data {
            self.files.remove_all(&self.of(name)).map_err(failed)?;
        } else {
            // With a copy that was never made there is nothing of its own yet
            if self.files.is_file(&self.of(name).join(COPY)) {
                self.empty(&self.data(name)).map_err(failed)?;
            }
            let title = self.kept(name).ok().map(|kept| kept.title);
            for file in [PLUGIN, COPY, AGREED, NOT_KEPT].map(|file| self.of(name).join(file)).iter().filter(|path| self.files.is_file(path)) {
                self.files.remove(file).map_err(failed)?;
            }
            if let Some(title) = title.filter(|_| self.knows(name)) {
                self.files.write(&self.of(name).join(TITLE), title.as_bytes()).map_err(failed)?;
            }
        }
        self.note(name, None);
        Ok(())
    }
}
