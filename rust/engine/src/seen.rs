//! The items that were seen and that the tables do not have: each one once, in a folder of the player's own. `SeenItems` writes that folder;
//! `LearnedPictures` reads the one another program writes, and changes nothing there. Follows `leafpeek/tables/seen.py`.

use std::collections::{BTreeSet, HashMap};
use std::io::{self, ErrorKind};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;
use picture::{Pixels, View};
use reader::slots;
use reader::tables::item_pictures::{Fingerprint, ItemPicture, SIZE};
use reader::tables::{icons, items, straight};
use types::{Json, Object};

use crate::log::Log;
use crate::png_files;

/// Reads a whole file.
pub type ReadFile = Arc<dyn Fn(&Path) -> io::Result<Vec<u8>> + Send + Sync>;

/// What the learning needs of the program around it.
#[derive(Clone)]
pub struct Around {
    pub files: Arc<dyn Files>,
    /// Reads a file that another program may hold for a moment; an error of the kind `NotFound` or `NotADirectory` says that there is none.
    pub read: ReadFile,
    /// The time now with its zone, to the second, as "2026-12-27T21:04:05+01:00".
    pub now: Arc<dyn Fn() -> String + Send + Sync>,
    pub log: Log,
}

impl Around {
    /// The same for another part of LeafPeek, by whose name the log tells its lines.
    pub fn of(self, part: &'static str) -> Self {
        Self { log: self.log.of(part), ..self }
    }
}

/// Whether a new file at this path has room, with so many bytes.
pub type HasRoom = Arc<dyn Fn(&Path, usize) -> bool + Send + Sync>;

/// The fingerprint that a picture's key in the list stands for. The list allows keys of any length; one of another than LeafPeek's stands for none.
fn fingerprint_of(key: &str) -> Option<Fingerprint> {
    u64::from_str_radix(key, 16).ok().filter(|_| key.len() == 16).map(Fingerprint)
}

fn pictured(key: &str) -> Option<&'static str> {
    items::pictured(fingerprint_of(key)?)
}

fn has_picture(key: &str) -> bool {
    fingerprint_of(key).is_some_and(items::has_picture)
}

/// Whether two names can be one item. The game shortens long names, to different lengths. Follows `_same`.
fn same(one: &str, other: &str) -> bool {
    let rank = |name: &str| (!name.ends_with("..."), name.chars().count());
    let (short, long) = if rank(other) < rank(one) { (other, one) } else { (one, other) };
    one == other || short.strip_suffix("...").is_some_and(|start| long.strip_suffix("...").unwrap_or(long).starts_with(start))
}

fn in_table(name: &str, category: Option<&str>) -> bool {
    match category {
        Some(category) if name.ends_with("...") => items::Category::named(category).is_some_and(|category| items::known(name, Some(category))),
        _ => items::known(name, None),
    }
}

/// Whether the file holds only entries of the right kind, so that a wrong one is refused when the file is read rather than failing later. Other fields
/// in an entry are allowed. A picture's key is used as a file name, so it must be a fingerprint, never a path. Follows `_check`.
fn check(kept: &Json) -> Result<(Object, Object), String> {
    let part = |name| kept.get(name).and_then(Json::object);
    let (Some(names), Some(pictures)) = (part("names"), part("pictures")) else { return Err("it is not a list of names and a list of pictures".to_owned()) };
    let text = |entry: &Json, name| matches!(entry.get(name), Some(Json::Text(_)));
    let text_or_none = |entry: &Json, name| matches!(entry.get(name), None | Some(Json::Null | Json::Text(_)));
    let start = |name: &str| name.chars().take(100).collect::<String>();
    for (name, entry) in names.iter() {
        if entry.object().is_none() || !(text_or_none(entry, "category") && text(entry, "seen_in") && text(entry, "first_seen")) {
            return Err(format!("the entry of the name '{}' is not of the right kind", start(name)));
        }
    }
    for (key, entry) in pictures.iter() {
        if key.is_empty() || !key.bytes().all(|letter| matches!(letter, b'0'..=b'9' | b'a'..=b'f')) {
            return Err(format!("the picture '{}' is not named by a fingerprint", start(key)));
        }
        let whole = text_or_none(entry, "name") && entry.get("shared").and_then(Json::truth).is_some() && text(entry, "first_seen") && text_or_none(entry, "other");
        if entry.object().is_none() || !whole {
            return Err(format!("the entry of the picture {key} is not of the right kind"));
        }
    }
    Ok((names.clone(), pictures.clone()))
}

/// The list in this file, and why it cannot be used: the name of Python's error and what it says. A list that is nested too deep has other words there.
fn parsed(data: Vec<u8>) -> Result<(Object, Object), String> {
    let text = files::read_text(&data).map_err(|why| format!("UnicodeDecodeError: {why}"))?;
    let list = Json::parse(&text).map_err(|why| format!("{}: {why}", if why.contains("nested") { "RecursionError" } else { "JSONDecodeError" }))?;
    check(&list).map_err(|why| format!("ValueError: {why}"))
}

fn is_missing(error: &io::Error) -> bool {
    matches!(files::meant(error), ErrorKind::NotFound | ErrorKind::NotADirectory)
}

fn text<'a>(entry: &'a Object, name: &str) -> Option<&'a str> {
    entry.get(name).and_then(Json::text)
}

fn is_true(entry: &Object, name: &str) -> bool {
    entry.get(name).and_then(Json::truth) == Some(true)
}

/// Whether this name, seen beside a picture that comes with LeafPeek, says that another item has the picture too. Only a whole name that the tables have
/// does: a letter can be misread. Not when the list of shared pictures knows both. Follows `_contradicts`.
fn contradicts(key: &str, other: Option<&str>) -> bool {
    let (Some(own), Some(other)) = (pictured(key), other) else { return false };
    !other.ends_with("...") && items::known(other, None) && straight(other) != straight(own) && !icons::same_picture(own, other)
}

/// The names of the pictures of this list that come with LeafPeek and that another item was seen to have. Asked anew each time, so that a name comes back
/// when the tables of a later LeafPeek settle it. Follows `_taken`.
fn taken<'a>(pictures: impl Iterator<Item = (&'a str, &'a Object)>) -> BTreeSet<&'static str> {
    let doubted = pictures.filter(|(key, entry)| is_true(entry, "shared") && contradicts(key, text(entry, "other")));
    doubted.filter_map(|(key, _)| pictured(key)).collect()
}

/// `<name>-damaged<ending>` beside the file, or `<name>-damaged-2<ending>`, and so on: the first name that is free. Gives where the file went. Follows
/// `set_aside` in `leafpeek/plugin.py`.
fn set_aside(files: &dyn Files, path: &Path) -> io::Result<PathBuf> {
    let part = |part: Option<&std::ffi::OsStr>| part.unwrap_or_default().to_string_lossy().into_owned();
    let (stem, ending) = (part(path.file_stem()), part(path.extension()));
    let mut number = 1;
    loop {
        let again = if number == 1 { String::new() } else { format!("-{number}") };
        let new = path.with_file_name(format!("{stem}-damaged{again}.{ending}"));
        number += 1;
        if files.exists(&new) {
            continue;
        }
        match files.move_new(path, &new) {
            Err(error) if files::meant(&error) == ErrorKind::AlreadyExists => {}
            done => return done.map(|()| new),
        }
    }
}

/// A new item, for the event about it: its name, its category and where it was seen.
pub type NewItem = (String, Option<String>, &'static str);

/// Names, and pictures with or without a name.
pub struct SeenItems {
    folder: PathBuf,
    around: Around,
    names: Object,
    /// By the picture's key. `Object` finds a field by going through all of them, and here can be hundreds, asked for many times a picture.
    pictures: Vec<(String, Object)>,
    place: HashMap<String, usize>,
    art: HashMap<String, Pixels>,
    unsaved: BTreeSet<String>,
    changed: bool,
    room: Option<HasRoom>,
    /// The log says already that there is no room.
    told: bool,
    /// False when a damaged seen.json could not be moved aside, so it must not be written over.
    writes: bool,
}

impl SeenItems {
    /// The error is one of reading the list, which is left as it is: it may be good, and must not be begun anew.
    pub fn new(folder: &Path, around: Around) -> io::Result<Self> {
        let mut found = Self {
            folder: folder.to_owned(),
            around: around.of("tables.seen"),
            names: Object::new(),
            pictures: Vec::new(),
            place: HashMap::new(),
            art: HashMap::new(),
            unsaved: BTreeSet::new(),
            changed: false,
            room: None,
            told: false,
            writes: true,
        };
        let path = folder.join("seen.json");
        match (found.around.read)(&path).map(parsed) {
            Err(error) if is_missing(&error) => {}
            Err(error) => return Err(error),
            Ok(Ok((names, pictures))) => {
                found.names = names;
                for (key, entry) in pictures {
                    if let Json::Object(entry) = entry {
                        found.insert(key, entry);
                    }
                }
            }
            Ok(Err(why)) => found.begin_anew(&path, &why),
        }
        for key in found.pictures.iter().map(|(key, _)| key.clone()).collect::<Vec<_>>() {
            if let Some(art) = found.around.files.read(&folder.join(format!("{key}.png"))).ok().and_then(|data| png_files::decoded(&data)) {
                found.share_scroll(&key, art.view());
                found.art.insert(key, art);
            }
        }
        Ok(found)
    }

    pub fn with_room(self, room: Option<HasRoom>) -> Self {
        Self { room, ..self }
    }

    /// The damaged list is kept for a person to look at.
    fn begin_anew(&mut self, path: &Path, why: &str) {
        let (log, shown) = (&self.around.log, path.display());
        log.error(&format!("{shown} is damaged, so a new one is begun: {why}"));
        match set_aside(&*self.around.files, path) {
            Ok(moved) => log.error(&format!("the damaged {shown} is kept as {}", moved.file_name().unwrap_or_default().to_string_lossy())),
            Err(error) => {
                log.error(&format!("{shown} is damaged and could not be moved aside ({}); it is not written over", files::said(&error, path)));
                self.writes = false;
            }
        }
    }

    fn insert(&mut self, key: String, entry: Object) {
        self.place.insert(key.clone(), self.pictures.len());
        self.pictures.push((key, entry));
    }

    fn entry(&self, key: &str) -> Option<&Object> {
        self.pictures.get(*self.place.get(key)?).map(|(_, entry)| entry)
    }

    fn entry_mut(&mut self, key: &str) -> Option<&mut Object> {
        self.pictures.get_mut(*self.place.get(key)?).map(|(_, entry)| entry)
    }

    /// Marks a kept picture that every equipment scroll of one tier shares, so that it has no name, also when one was kept: the learner leaves scrolls' names
    /// out, so the first other item with the picture would name every scroll of the tier. Follows `_share_scroll`.
    fn share_scroll(&mut self, key: &str, art: View) {
        let Some(entry) = self.entry_mut(key) else { return };
        if (text(entry, "name").is_some() || !is_true(entry, "shared")) && items::scroll_picture(art) {
            entry.set("name", Json::Null);
            entry.set("shared", true);
            self.changed = true;
        }
    }

    /// Records a name. Whether it was new.
    pub fn add(&mut self, name: &str, category: Option<&str>, seen_in: &str) -> bool {
        if in_table(name, category) {
            return false;
        }
        let of = |entry: &Json| entry.get("category").and_then(Json::text).map(str::to_owned);
        let fits = |entry: &Json| category.is_none() || of(entry).is_none_or(|its| Some(its.as_str()) == category);
        let known = self.names.iter().filter(|(its, entry)| *its == name || same(name, its) && fits(entry)).map(|(its, _)| its);
        let longest = known.min_by_key(|its| (its.ends_with("..."), -(its.chars().count() as i64))).map(str::to_owned);
        if let Some(longest) = longest {
            let its = self.names.get(&longest).and_then(of);
            let better = longest.ends_with("...") && (!name.ends_with("...") || name.chars().count() > longest.chars().count());
            if better || its.is_none() && category.is_some_and(|category| !category.is_empty()) {
                let mut entry = self.names.remove(&longest).and_then(|entry| if let Json::Object(entry) = entry { Some(entry) } else { None }).unwrap_or_default();
                let its = its.filter(|its| !its.is_empty()).or_else(|| category.map(str::to_owned));
                entry.set("category", its);
                self.names.set(if better { name.to_owned() } else { longest }, entry);
                self.changed = true;
            }
            return false;
        }
        let entry = Object::new().with("category", category.map(str::to_owned)).with("seen_in", seen_in).with("first_seen", (self.around.now)());
        self.names.set(name, entry);
        self.changed = true;
        true
    }

    pub fn named(&self, fingerprint: Fingerprint) -> Option<&str> {
        text(self.entry(&fingerprint.to_string())?, "name")
    }

    /// The pictures that lie in the folder, each with its key.
    pub fn pictures(&self) -> impl Iterator<Item = (Fingerprint, &Pixels)> {
        self.art.iter().filter_map(|(key, art)| Some((fingerprint_of(key)?, art)))
    }

    /// Records a picture, or its name. A picture that two items have gets no name, and neither does one that equipment scrolls share. Whether the picture
    /// was new.
    ///
    /// `spilled` says that the picture was kept while its slot's frame was not wholly seen: something may cover a corner of it. The entry says so, and the
    /// first picture of the same fingerprint kept with its whole frame seen takes its place. Of a picture that comes with LeafPeek only one thing is
    /// recorded: that it was seen with another item's name (`doubted`).
    pub fn picture(&mut self, fingerprint: Fingerprint, art: Option<View>, name: Option<&str>, spilled: bool) -> bool {
        let key = fingerprint.to_string();
        if items::has_picture(fingerprint) {
            self.contradict(&key, name);
            return false;
        }
        if self.entry(&key).is_none() {
            let Some(art) = art else { return false };
            let mut entry = Object::new().with("name", name.map(str::to_owned)).with("shared", false).with("first_seen", (self.around.now)());
            if spilled {
                entry.set("spilled", true);
            }
            self.insert(key.clone(), entry);
            self.keep(&key, art);
            self.share_scroll(&key, art);
            return true;
        }
        if let Some(art) = art {
            self.share_scroll(&key, art);
            if !spilled && self.entry_mut(&key).is_some_and(|entry| is_true(entry, "spilled") && entry.remove("spilled").is_some()) {
                self.keep(&key, art);
            }
        }
        let (Some(name), Some(entry)) = (name.filter(|name| !name.is_empty()), self.entry_mut(&key)) else { return false };
        // A name kept from before the table had the item has the straight apostrophe, as it was read; the table's may have the curly one.
        let own = text(entry, "name").map(str::to_owned);
        let other = own.as_ref().is_none_or(|own| straight(name) != straight(own) && !icons::same_picture(own, name));
        if other && !is_true(entry, "shared") {
            if own.is_none() {
                entry.set("name", name);
            } else {
                entry.set("name", Json::Null);
                entry.set("shared", true);
            }
            self.changed = true;
        }
        false
    }

    fn keep(&mut self, key: &str, art: View) {
        self.art.insert(key.to_owned(), art.copied());
        self.unsaved.insert(key.to_owned());
        self.changed = true;
    }

    /// Marks a picture that comes with LeafPeek under another item's name than this one: two items have it, so it names neither, as long as that holds.
    fn contradict(&mut self, key: &str, name: Option<&str>) {
        let doubted = self.entry(key).is_some_and(|entry| is_true(entry, "shared") && contradicts(key, text(entry, "other")));
        if doubted || !contradicts(key, name) {
            return;
        }
        let entry = Object::new().with("name", Json::Null).with("shared", true).with("first_seen", (self.around.now)()).with("other", name.map(str::to_owned));
        match self.entry_mut(key) {
            Some(old) => *old = entry,
            None => self.insert(key.to_owned(), entry),
        }
        self.changed = true;
        let (own, name) = (pictured(key).unwrap_or_default(), name.unwrap_or_default());
        self.around.log.info(&format!("the picture of {own} was seen with the name {name}, so it names neither from now on"));
    }

    /// The names of the pictures that come with LeafPeek and that another item was seen to have.
    pub fn doubted(&self) -> BTreeSet<&'static str> {
        taken(self.pictures.iter().map(|(key, entry)| (key.as_str(), entry)))
    }

    /// Name, category ("" when not known) and when it was first seen, for names that are not in the table; shortened names first.
    pub fn waiting(&self) -> Vec<(String, String, String)> {
        let of = |entry: &Json, name| entry.get(name).and_then(Json::text).map(str::to_owned);
        let left = self.names.iter().map(|(name, entry)| (name.to_owned(), of(entry, "category"), of(entry, "first_seen")));
        let left = left.filter(|(name, category, _)| !in_table(name, category.as_deref()));
        let mut left: Vec<_> = left.map(|(name, category, first)| (name, category.unwrap_or_default(), first.unwrap_or_default())).collect();
        left.sort_by(|one, other| (!one.0.ends_with("..."), one).cmp(&(!other.0.ends_with("..."), other)));
        left
    }

    /// The pictures of items that have no name yet.
    pub fn unnamed(&self) -> Vec<PathBuf> {
        let nameless = self.pictures.iter().filter(|(key, entry)| text(entry, "name").is_none_or(str::is_empty) && !has_picture(key));
        nameless.map(|(key, _)| self.folder.join(format!("{key}.png"))).collect()
    }

    /// Writes what is new. After an error, the next call tries again.
    ///
    /// A new picture for which there is no room waits, and its item is known by it meanwhile. The list does not name it before its file is there: with the name alone nothing would bring the picture
    /// back after the next start.
    pub fn save(&mut self) -> Result<(), String> {
        let waiting = !self.unsaved.is_empty();
        if !self.writes || !self.changed && !waiting {
            return Ok(());
        }
        let files = &self.around.files;
        let said = |path: &Path| {
            let path = path.to_owned();
            move |error: io::Error| format!("{}: {}", files::kind(&error), files::said(&error, &path))
        };
        files.make_folders(&self.folder).map_err(said(&self.folder))?;
        for key in self.unsaved.clone() {
            if let Some(art) = self.art.get(&key) {
                let (path, data) = (self.folder.join(format!("{key}.png")), png_files::encoded(art)?);
                if !files.exists(&path) && self.room.as_ref().is_some_and(|has_room| !has_room(&path, data.len())) {
                    break; // nor for the others, and each would have to be encoded to ask
                }
                files.write(&path, &data).map_err(said(&path))?;
                self.changed = true; // the list names it from now on
            }
            self.unsaved.remove(&key);
        }
        if self.unsaved.is_empty() {
            self.told = false;
        } else if !std::mem::replace(&mut self.told, true) {
            self.around.log.info("there is no room for new pictures of items; they are kept once there is, and until then LeafPeek knows them only while it runs");
        }
        if !self.changed {
            return Ok(());
        }
        let pictures: Object = self.pictures.iter().filter(|(key, _)| !self.unsaved.contains(key)).map(|(key, entry)| (key.as_str(), Json::Object(entry.clone()))).collect();
        let whole = Json::from(Object::new().with("names", self.names.clone()).with("pictures", pictures));
        let mut text = String::new();
        indented(&whole, Json::written_in_letters, 0, &mut text);
        text.push('\n');
        let (new, path) = (self.folder.join("seen.json.new"), self.folder.join("seen.json"));
        files.write(&new, text.as_bytes()).map_err(said(&new))?;
        files.replace(&new, &path).map_err(said(&path))?;
        self.changed = false;
        Ok(())
    }
}

/// As Python's `json.dumps(value, indent=1)` writes it. `plain` writes what has no parts.
pub fn indented(value: &Json, plain: fn(&Json) -> String, depth: usize, out: &mut String) {
    let line = |out: &mut String, depth: usize| {
        out.push('\n');
        out.extend(std::iter::repeat_n(' ', depth));
    };
    let mut each = |marks: [char; 2], all: Vec<(Option<&str>, &Json)>| {
        out.push(marks[0]);
        for (number, (name, value)) in all.into_iter().enumerate() {
            if number > 0 {
                out.push(',');
            }
            line(out, depth + 1);
            if let Some(name) = name {
                out.push_str(&plain(&Json::from(name)));
                out.push_str(": ");
            }
            indented(value, plain, depth + 1, out);
        }
        line(out, depth);
        out.push(marks[1]);
    };
    match value {
        Json::Object(fields) if !fields.is_empty() => each(['{', '}'], fields.iter().map(|(name, value)| (Some(name), value)).collect()),
        Json::List(values) if !values.is_empty() => each(['[', ']'], values.iter().map(|value| (None, value)).collect()),
        other => out.push_str(&plain(other)),
    }
}

/// A picture that was looked at: None when it is left out for good.
type LookedAt = Option<Arc<ItemPicture>>;

/// The item pictures learned in a folder that another program writes (`SeenItems`), to compare a browser's pictures with. It only reads, also when the
/// list is damaged.
///
/// Left out are the pictures that come with LeafPeek, those that cannot be read or are not the picture their name says, and those kept under a cooldown's
/// dark band, which show an item in a passing state. Follows `LearnedPictures`.
pub struct LearnedPictures {
    folder: PathBuf,
    around: Around,
    /// The list as it was when all of it was read: its time and size.
    read: Option<(f64, u64)>,
    art: HashMap<String, LookedAt>,
    /// Whether the log says that the list cannot be read, until it can be again.
    told: bool,
    held: Vec<(Arc<ItemPicture>, Option<String>)>,
    doubted: BTreeSet<&'static str>,
}

impl LearnedPictures {
    pub fn new(folder: &Path, around: Around) -> Self {
        Self { folder: folder.to_owned(), around: around.of("tables.seen"), read: None, art: HashMap::new(), told: false, held: Vec::new(), doubted: BTreeSet::new() }
    }

    /// The name of a picture held, or None when it has none (nobody named it yet, or two items share it).
    pub fn named(&self, fingerprint: Fingerprint) -> Option<&str> {
        self.held.iter().find(|(picture, _)| picture.fingerprint() == fingerprint)?.1.as_deref()
    }

    /// The pictures held, to compare a slot with.
    pub fn pictures(&self) -> Vec<&ItemPicture> {
        self.held.iter().map(|(picture, _)| &**picture).collect()
    }

    /// As `SeenItems::doubted`.
    pub fn doubted(&self) -> &BTreeSet<&'static str> {
        &self.doubted
    }

    /// Reads what is new since the last time; nothing but the list's status when it has not changed. A list that cannot be read is left as it is, and the
    /// pictures read before stay in use; it is tried again the next time, and so is a picture that cannot be read, since another program may just be
    /// writing it.
    pub fn refresh(&mut self) {
        let path = self.folder.join("seen.json");
        // Its status before reading: a change made meanwhile is then seen the next time.
        let status = self.around.files.about(&path).map(|about| (about.changed, about.size));
        if status.as_ref().is_ok_and(|now| self.read.as_ref() == Some(now)) {
            return;
        }
        let entries = match status.and_then(|now| Ok((now, self.around.files.read(&path)?))) {
            Err(error) if is_missing(&error) => {
                (self.read, self.told) = (None, false); // nothing was learned on this computer
                self.hold(&Object::new());
                return;
            }
            Err(error) => Err(format!("{}: {}", files::kind(&error), files::said(&error, &path))),
            Ok((now, data)) => parsed(data).map(|(_, pictures)| (now, pictures)),
        };
        match entries {
            Err(why) => {
                if !self.told {
                    let (shown, log) = (path.display(), &self.around.log);
                    log.warning(&format!("the items learned in {shown} cannot be read ({why}); the file is left as it is, and those read before are used"));
                }
                self.told = true;
            }
            Ok((now, entries)) => {
                self.told = false;
                for key in entries.names() {
                    if !self.art.contains_key(key)
                        && let Some(found) = self.look(key)
                    {
                        self.art.insert(key.to_owned(), found);
                    }
                }
                self.hold(&entries);
                self.read = entries.names().all(|key| self.art.contains_key(key)).then_some(now);
            }
        }
    }

    /// Reads one picture. None for one that cannot be read whole, so that it is tried again. Follows `_look`.
    fn look(&self, key: &str) -> Option<LookedAt> {
        let file = self.folder.join(format!("{key}.png"));
        // Of one that is in the tables without its picture only the name was contradicted, so no picture will come.
        if fingerprint_of(key).is_some_and(items::shipped) || has_picture(key) && !self.around.files.exists(&file) {
            return Some(None);
        }
        let art = png_files::decoded(&self.around.files.read(&file).ok()?)?;
        let fingerprint = Fingerprint::of_slot(art.view());
        if (art.height(), art.width()) != (SIZE, SIZE) || fingerprint.to_string() != key {
            return None;
        }
        // The pictures have the game's exact colours.
        Some(slots::cooldown_top(art.view(), false).is_none().then(|| Arc::new(ItemPicture::new(fingerprint, art))))
    }

    fn hold(&mut self, entries: &Object) {
        let all = || entries.iter().filter_map(|(key, entry)| Some((key, entry.object()?)));
        let taken_keys = |key: &str, entry: &Object| is_true(entry, "shared") && contradicts(key, text(entry, "other"));
        self.doubted = taken(all());
        self.held.clear();
        for (key, entry) in all() {
            let Some(Some(picture)) = self.art.get(key) else { continue };
            let name = if taken_keys(key, entry) {
                None
            } else if has_picture(key) {
                pictured(key)
            } else if is_true(entry, "shared") || items::scroll_picture(picture.art().view()) {
                None // a scroll's: a file that `SeenItems` has not corrected yet
            } else {
                text(entry, "name")
            };
            self.held.push((picture.clone(), name.map(str::to_owned)));
        }
    }
}
