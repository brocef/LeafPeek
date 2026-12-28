//! One owner's settings file. Follows `leafpeek.host.settings.File`, `parse` and `read_values`.

use std::collections::{BTreeSet, HashSet};
use std::io::ErrorKind;
use std::path::{Path, PathBuf};

use files::{Files, said};
use python::json::repr_text;
use yaml::{Data, Id, Item, Kind};

use super::write::{digits, excerpt, render, shape, too_long};
use super::{ADDED, AUTO, Changed, DEEPEST, SETTLED, Setting, Value, excerpt_of};
use crate::given::Pause;
use crate::held::{Problem, Shelf, TRIES};

/// Seconds over which replacing a file is tried, while another program holds it open (Windows).
const PATIENCE: f64 = 1.0;
/// Seconds between two looks at a file.
const CHECKED: f64 = 1.0;
const HELD: &str = "is open in another program";
const JUST_CHANGED: &str = "it was changed by another program just now";

/// What the pauses of one call are, when not the file's own. Python's `sleep` and `settle` arguments.
pub type Wait<'a> = Option<&'a dyn Fn(f64)>;
/// What a file holds; None when there is none.
type Content = Option<Vec<u8>>;

/// One owner's settings file. `value` always gives a valid value for every setting, and `unsaved` names those that could not be written: the file did
/// not hold them after the last write, which failed. Every change is answered with the values that changed and the problems to report.
///
/// While another program holds the file open, it is neither moved nor written, since what it holds is not known. A change from a display that cannot be
/// written, for this or any other reason, holds meanwhile and is named in `unsaved`. `check` tries again each second, and `finish` at the end.
pub struct File {
    path: PathBuf,
    label: String,
    title: String,
    settings: Vec<Setting>,
    /// One for each setting, in the same order.
    values: Vec<(String, Value)>,
    unsaved: BTreeSet<String>,
    /// The settings whose value is this host's own, as nobody chose one.
    automatic: HashSet<String>,
    /// What the file holds under names that are no setting of this version.
    extras: (Data, Vec<(Id, Id)>),
    /// Settings whose value came from a display, so is shortened when written.
    worked_out: HashSet<String>,
    /// What was last taken in or written; None while there is no file.
    known: Content,
    /// What the last look found, when that differs from `known`.
    seen: Option<Content>,
    /// Whether the file holds what cannot be read, and must be kept as a copy before it is written.
    broken: bool,
    held_back: bool,
    /// Changes from a display that are not written yet, in the order in which they came.
    waiting: Vec<(String, Value)>,
    /// What keeps them from being written, to go on after the file's name.
    why: String,
    checked: f64,
    turned_off_once: bool,
    shelf: Shelf,
    pause: Pause,
}

impl File {
    /// `label` names the file to the player (`settings/core.yaml`). `turned_off_once` is for a plugin of `TURNED_OFF_ONCE`.
    pub fn new(path: &Path, label: &str, title: &str, settings: Vec<Setting>, shelf: Shelf, pause: Pause, turned_off_once: bool) -> Self {
        // With a manifest that has it on at first, `default: true` is no sign of an old file
        let on = settings.iter().any(|one| one.name == ADDED && one.default == Value::Bool(true));
        let mut file = Self {
            path: path.to_path_buf(),
            label: label.to_string(),
            title: title.to_string(),
            settings,
            values: Vec::new(),
            unsaved: BTreeSet::new(),
            automatic: HashSet::new(),
            extras: Default::default(),
            worked_out: HashSet::new(),
            known: None,
            seen: None,
            broken: false,
            held_back: false,
            waiting: Vec::new(),
            why: String::new(),
            checked: f64::NEG_INFINITY,
            turned_off_once: turned_off_once && !on,
            shelf,
            pause,
        };
        file.take_defaults();
        file
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    /// Its settings, in the order declared.
    pub fn settings(&self) -> &[Setting] {
        &self.settings
    }

    /// The setting of this name: Python's `by_name.get(name)`.
    pub fn setting(&self, name: &str) -> Option<&Setting> {
        self.settings.iter().find(|one| one.name == name)
    }

    /// The present values, in the order declared.
    pub fn values(&self) -> &[(String, Value)] {
        &self.values
    }

    pub fn value(&self, name: &str) -> Option<&Value> {
        self.values.iter().find(|(known, _)| known == name).map(|(_, value)| value)
    }

    /// The settings that could not be written.
    pub fn unsaved(&self) -> &BTreeSet<String> {
        &self.unsaved
    }

    /// A plain value that the file holds under a name that is no setting of this version. Python's `undeclared.get(name)`; None also for a list
    /// or mapping, which nobody asks for.
    pub fn undeclared(&self, name: &str) -> Option<Value> {
        let (data, pairs) = &self.extras;
        let found = pairs.iter().find(|&&(key, _)| matches!(data.get(key), Item::Text(text) if text == name))?;
        Value::of(data.get(found.1))
    }

    /// Whether a change from a display is not written yet.
    pub fn waits(&self) -> bool {
        !self.waiting.is_empty()
    }

    /// Whether another program has held the file since the start, so that it was never read.
    pub fn held_back(&self) -> bool {
        self.held_back
    }

    /// At start: makes a missing file, or reads it and adds what it lacks. The problems to tell. When another program holds the file, the defaults hold
    /// until it can be read, and a plugin is off, since the player may have turned it off.
    pub fn open(&mut self, tries: usize, sleep: Wait) -> Vec<String> {
        let mut found = self.read(tries, sleep);
        if matches!(&found, Ok(Some(data)) if data.is_empty()) {
            self.rest(SETTLED, sleep); // a program that saves empties the file first
            found = self.read(tries, sleep);
        }
        match found {
            Err(Problem::StillHeld(..)) => {
                self.held_back = true;
                self.why = HELD.to_string();
                let stays = if self.value(ADDED).is_some() { format!(", and {} stays off", self.title) } else { String::new() };
                self.put_value(ADDED, Value::Bool(false));
                vec![format!("{} {HELD}; until LeafPeek can read it, the defaults are used{stays}", self.label)]
            }
            found => self.use_first(found),
        }
    }

    /// `_open`: uses what the file holds at the start, or once it is free. Nothing is written while changes wait: `catch_up` writes once for all, with one
    /// try, and until then nothing may look saved.
    fn use_first(&mut self, found: Result<Content, Problem>) -> Vec<String> {
        self.held_back = false;
        self.take_defaults();
        let data = match found {
            Err(problem) => return vec![format!("{} cannot be read ({}); using the defaults", self.label, self.told(&problem))],
            Ok(None) => return if self.waits() { Vec::new() } else { self.save(3, None) },
            Ok(Some(data)) => data,
        };
        self.known = Some(data.clone());
        let mut found = match parse_kept(&data) {
            Ok(found) => found,
            Err(why) => {
                self.broken = true;
                return vec![format!("{} cannot be read: {why}; using the defaults", self.label)];
            }
        };
        let mended = if self.turned_off_once { self.turned_off(&data) } else { None };
        if mended.is_some()
            && let Some(started) = found.value(found.root, ADDED).filter(|&started| *found.get(started) == Item::Bool(true))
        {
            let off = found.add(Item::Bool(false));
            let root = found.root;
            if let Some(Item::Map(pairs)) = found.items.get_mut(root) {
                pairs.iter_mut().filter(|pair| pair.1 == started).for_each(|pair| pair.1 = off);
            }
        }
        // `started` can be written in a way that `turned_off` does not know
        let differs = mended.as_ref().is_some_and(|mended| !parse(mended).is_ok_and(|mended| mended.equal(mended.root, &found, found.root)));
        let (mut problems, missing) = self.take(found);
        if self.waits() {
            return problems;
        }
        if missing || differs {
            problems.extend(self.save(3, None));
        } else if let Some(mended) = mended {
            problems.extend(self.write(mended, 3, None));
        }
        problems
    }

    /// `_turned_off`: a file from before the plugin was off at first, with `started: false` and every other line as it is; None for any other file.
    /// LeafPeek itself wrote `started: true` at the first start, so the value does not say whether the player chose it. But the comment above it names the
    /// default of its time. The new comment takes its place, also where the plugin was off already, so that the file is never taken for an old one again:
    /// whoever turns the plugin on afterwards, by a button or in the file, keeps it on.
    fn turned_off(&self, data: &[u8]) -> Option<Vec<u8>> {
        let renewed = self.new_comment(data);
        (renewed != data).then(|| renewed.split_inclusive(|&letter| letter == b'\n').flat_map(started_off).collect())
    }

    /// The file with the comment above `started` that names today's default.
    fn new_comment(&self, data: &[u8]) -> Vec<u8> {
        let Some(started) = self.setting(ADDED) else { return data.to_vec() };
        let comment = |on| Setting { default: Value::Bool(on), ..started.clone() }.comment().into_bytes();
        let (old, new) = (comment(true), comment(false));
        let (mut found, mut rest) = (Vec::new(), data);
        while let Some((&first, after)) = rest.split_first() {
            if let Some(after) = rest.strip_prefix(old.as_slice()) {
                found.extend(&new);
                rest = after;
            } else {
                found.push(first);
                rest = after;
            }
        }
        found
    }

    /// While running, at most once a second: takes in a change once the file is the same at two looks in a row, so that an editor's half-written save is
    /// never read.
    pub fn check(&mut self, now: f64) -> (Changed, Vec<String>) {
        if now - self.checked < CHECKED {
            return Default::default();
        }
        self.checked = now;
        let Ok(data) = self.read(1, None) else {
            self.seen = None;
            return Default::default();
        };
        if data == self.known && !self.held_back {
            self.seen = None;
            return (Vec::new(), if self.waits() { self.catch_up(data, 1, None) } else { Vec::new() });
        }
        if self.seen.as_ref() != Some(&data) {
            self.seen = Some(data);
            return Default::default();
        }
        self.seen = None;
        let before = self.values.clone();
        let mut problems = Vec::new();
        if self.held_back || self.waits() {
            problems = self.catch_up(data, 1, None);
        } else if let Some(data) = data {
            self.known = Some(data.clone());
            let found = match parse_kept(&data) {
                Ok(found) => found,
                Err(why) => {
                    self.broken = true;
                    return (Vec::new(), vec![format!("{} cannot be read: {why}; keeping the values it had", self.label)]);
                }
            };
            self.broken = false;
            problems.extend(self.take(found).0);
            if self.turned_off_once {
                // Saved out of an editor that still held the old file: `started` is the player's word now
                let renewed = self.new_comment(&data);
                if renewed != data {
                    problems.extend(self.write(renewed, 3, None));
                }
            }
        } else {
            // Deleted: back to the defaults, but a plugin stays started or not as the player chose
            let started = self.value(ADDED).cloned();
            self.take_defaults();
            if let Some(started) = started {
                self.put_value(ADDED, started);
            }
            (self.extras, self.broken) = (Default::default(), false);
            problems = self.save(3, None);
        }
        (self.changes(&before), problems)
    }

    /// A change from a display, of a value already checked. A change the player made in the file meanwhile is taken in first. Once the file is known to be
    /// held, a further change is left to `check`, which knows when the file is whole again.
    pub fn set(&mut self, name: &str, value: Value) -> (Changed, Vec<String>) {
        let before = self.values.clone();
        let mut waits = self.held_back || self.waits() && self.why == HELD;
        // First, so that no reading of the file makes it look saved
        match self.waiting.iter_mut().find(|(known, _)| known == name) {
            Some(known) => known.1 = value.clone(),
            None => self.waiting.push((name.to_string(), value.clone())),
        }
        let mut found = Ok(None);
        if !waits {
            found = self.read(TRIES, None);
            match &found {
                Ok(Some(data)) if data.is_empty() && self.known.as_ref() != Some(data) => {
                    (waits, self.why) = (true, "is empty just now".to_string()); // a program that saves empties the file first
                }
                Err(Problem::StillHeld(..)) => (waits, self.why) = (true, HELD.to_string()),
                _ => {}
            }
        }
        if waits {
            self.unsaved.insert(name.to_string());
            self.put(name, value);
            return (self.changes(&before), vec![format!("{} {}, so the change is not saved yet; LeafPeek saves it once it can", self.label, self.why)]);
        }
        let mut problems = found.as_ref().map(|data| self.overruled(data.as_deref())).unwrap_or_default();
        problems.extend(self.refresh(found.ok()));
        problems.extend(self.put_and_save(3, None));
        (self.changes(&before), problems)
    }

    /// `_catch_up`: takes in what the file holds, puts the displays' changes on top and writes them. While they cannot be written they go on waiting, and
    /// only what is new in the file itself is told: that they are not saved yet was said before.
    fn catch_up(&mut self, data: Content, tries: usize, sleep: Wait) -> Vec<String> {
        let mut problems = if self.held_back { self.use_first(Ok(data.clone())) } else { self.overruled(data.as_deref()) };
        if self.waits() {
            let found = self.refresh(Some(data)); // which sets a damaged file aside
            if !self.broken {
                problems.extend(found); // or else it could not be moved, which is tried again
            }
            self.put_and_save(tries, sleep);
        }
        problems
    }

    fn put_and_save(&mut self, tries: usize, sleep: Wait) -> Vec<String> {
        for (name, value) in self.waiting.clone() {
            self.put(&name, value); // after the player's edit, which empties `worked_out`
        }
        let problems = self.save(tries, sleep);
        if self.unsaved.is_empty() {
            self.waiting.clear();
        }
        problems
    }

    /// `_overruled`: the player is told when a setting was changed both in the file and by a display: the display's value is the one that counts.
    fn overruled(&self, data: Option<&[u8]>) -> Vec<String> {
        let Some(now) = data.filter(|&data| self.known.as_deref() != Some(data)) else { return Vec::new() };
        let old = parse(self.known.as_deref().unwrap_or_default()).unwrap_or_default();
        let new = parse(now).unwrap_or_default();
        let mut told = Vec::new();
        for (name, value) in &self.waiting {
            let Some(there) = new.value(new.root, name) else { continue };
            let was = old.value(old.root, name);
            let unchanged = was.map_or(*new.get(there) == Item::Null, |was| new.equal(there, &old, was));
            if !unchanged && !new.get(there).same(&value.item()) {
                let (there, value) = (excerpt(&new, there), excerpt_of(value, super::write::LONGEST_EXCERPT));
                told.push(format!("{}: {name} was also changed in the file, to {there}; {value}, chosen on the page or the overlay, is used", self.label));
            }
        }
        told
    }

    /// At the end: writes the changes that still wait, if the file is free now, and says which are not saved, and why. `sleep` is for the pauses between
    /// tries, and `settle` waits between the two looks, if not the file's own.
    pub fn finish(&mut self, sleep: Wait, settle: Option<&dyn Fn()>) -> Vec<String> {
        if !self.waits() {
            return Vec::new();
        }
        match self.read(TRIES, sleep) {
            Err(Problem::StillHeld(..)) => self.why = HELD.to_string(),
            Err(problem) => self.why = format!("cannot be read ({})", self.told(&problem)),
            Ok(data) => {
                match settle {
                    Some(settle) => settle(),
                    None => self.rest(SETTLED, None),
                }
                match self.read(1, None) {
                    Ok(again) if again == data => {
                        self.catch_up(data, 3, sleep); // the same at two looks, as in `check`
                    }
                    Err(Problem::StillHeld(..)) => self.why = HELD.to_string(),
                    _ => self.why = "was just being changed by another program".to_string(),
                }
            }
        }
        if !self.waits() {
            return Vec::new();
        }
        let names: Vec<&str> = self.waiting.iter().map(|(name, _)| name.as_str()).collect();
        vec![format!("{} {}; not saved: {}", self.label, self.why, names.join(", "))]
    }

    fn put(&mut self, name: &str, value: Value) {
        self.put_value(name, value);
        self.worked_out.insert(name.to_string());
        self.automatic.remove(name);
    }

    /// Changes a value that is there.
    fn put_value(&mut self, name: &str, value: Value) {
        if let Some(one) = self.values.iter_mut().find(|(known, _)| known == name) {
            one.1 = value;
        }
    }

    fn take_defaults(&mut self) {
        self.values = self.settings.iter().map(|one| (one.name.clone(), one.default.clone())).collect();
        self.automatic = self.every_automatic();
        self.worked_out.clear();
    }

    fn every_automatic(&self) -> HashSet<String> {
        self.settings.iter().filter(|one| one.automatic).map(|one| one.name.clone()).collect()
    }

    fn changes(&self, before: &[(String, Value)]) -> Changed {
        self.values.iter().zip(before).filter(|(now, before)| now != before).map(|(now, _)| now.clone()).collect()
    }

    /// `_take`: uses a file's values: the default for one that does not fit or is missing. Says whether any was missing.
    fn take(&mut self, found: Data) -> (Vec<String>, bool) {
        let (mut values, mut problems, mut missing, mut automatic) = (Vec::new(), Vec::new(), false, self.every_automatic());
        for setting in &self.settings {
            let mut value = None;
            if let Some(item) = found.value(found.root, &setting.name) {
                if !(setting.automatic && is_auto(found.get(item))) {
                    value = setting.fit_item(found.get(item));
                    if value.is_some() {
                        automatic.remove(&setting.name);
                    } else {
                        problems.push(setting.problem(&self.label, &found, item));
                    }
                }
            } else {
                missing = true;
            }
            values.push((setting.name.clone(), value.unwrap_or_else(|| setting.default.clone())));
        }
        let declared = |name: Id| matches!(found.get(name), Item::Text(name) if self.setting(name).is_some());
        let extras = found.pairs(found.root).iter().copied().filter(|&(name, _)| !declared(name)).collect();
        (self.values, self.automatic, self.extras) = (values, automatic, (found, extras));
        self.worked_out.clear();
        self.unsaved = self.waiting.iter().map(|(name, _)| name.clone()).collect(); // every other value comes from the file now, or is the default of one it lacks
        (problems, missing)
    }

    fn rest(&self, seconds: f64, sleep: Wait) {
        match sleep {
            Some(sleep) => sleep(seconds),
            None => (self.pause)(seconds),
        }
    }

    /// What the file holds, None for a missing one.
    fn read(&self, tries: usize, sleep: Wait) -> Result<Content, Problem> {
        match self.shelf.read(&self.path, tries, &|seconds| self.rest(seconds, sleep)) {
            Ok(data) => Ok(Some(data)),
            Err(Problem::Other(error)) if files::meant(&error) == ErrorKind::NotFound => Ok(None),
            Err(problem) => Err(problem),
        }
    }

    /// Python's words for an error of this file.
    fn told(&self, problem: &Problem) -> String {
        match problem {
            Problem::StillHeld(_, text) => text.clone(),
            Problem::Other(error) => said(error, &self.path),
        }
    }

    /// `_refresh`, before a write: takes in the player's edit, or keeps a file that cannot be read as a copy beside it. A file that is there but cannot be
    /// opened (`found` is None: no permission to read it, say) counts as damaged too: what it holds is not known, so it is never written over. The copy is made by
    /// giving the file a new name first, so a file already at that name is never replaced, even one made at the same moment. The player is told its name.
    fn refresh(&mut self, found: Option<Content>) -> Vec<String> {
        self.seen = None;
        match found {
            None => self.broken = true,
            Some(None) => {
                self.broken = false; // nothing is left to keep a copy of
                return Vec::new();
            }
            // `broken` may be of an earlier look, which could not read the file at all
            Some(Some(data)) if self.known.as_ref() != Some(&data) || self.broken => {
                let found = parse_kept(&data);
                let changed = self.known.as_ref() != Some(&data);
                (self.known, self.broken) = (Some(data), found.is_err());
                if let Ok(found) = found {
                    return if changed { self.take(found).0 } else { Vec::new() };
                }
            }
            Some(Some(_)) => {}
        }
        if !self.broken {
            return Vec::new();
        }
        let (stem, stamp) = (self.path.file_stem().unwrap_or_default().to_string_lossy().into_owned(), (self.shelf.stamp)());
        let mut number = 0usize;
        loop {
            number += 1;
            let more = if number == 1 { String::new() } else { format!("-{number}") };
            let name = format!("{stem}.broken-{stamp}{more}.yaml");
            let copy = self.path.with_file_name(&name);
            if self.shelf.files.exists(&copy) {
                continue;
            }
            match self.shelf.files.move_new(&self.path, &copy) {
                Ok(()) => {
                    self.broken = false;
                    return vec![format!("{} cannot be read, so it is kept as {name}", self.label)];
                }
                Err(error) if files::meant(&error) == ErrorKind::AlreadyExists => {} // another program made it meanwhile
                Err(error) => {
                    self.why = format!("cannot be read, and could not be kept as {name} ({})", said_of_two(&error, &self.path, &copy));
                    return vec![format!("{} {}; it was not written", self.label, self.why)];
                }
            }
        }
    }

    fn save(&mut self, tries: usize, sleep: Wait) -> Vec<String> {
        if self.broken {
            // Nothing the player wrote is thrown away: only `refresh` may move it aside
            self.unsaved = self.settings.iter().map(|one| one.name.clone()).collect();
            return Vec::new();
        }
        let mut values = self.values.clone();
        values.iter_mut().filter(|(name, _)| self.automatic.contains(name)).for_each(|one| one.1 = Value::Text(AUTO.to_string()));
        let text = render(&self.title, &self.settings, &values, (&self.extras.0, &self.extras.1), &self.worked_out);
        self.write(text.into_bytes(), tries, sleep)
    }

    /// `_write`: through a temporary file that then replaces the old one, so that a crash never leaves half a file. It is brought to the disk itself first, or
    /// a power cut could leave the new name with nothing in it. The file is looked at again just before each try: what another program has saved since it was
    /// last taken in is left there, for `check` to take in.
    fn write(&mut self, data: Vec<u8>, tries: usize, sleep: Wait) -> Vec<String> {
        let files = self.shelf.files.clone();
        let name = self.path.file_name().unwrap_or_default().to_string_lossy().into_owned();
        let temporary = self.path.with_file_name(format!(".{name}.tmp"));
        let folder = self.path.parent().unwrap_or(Path::new(""));
        let mut just_changed = false;
        let made = files.make_folders(folder).map_err(|error| said(&error, folder));
        let error = match made.and_then(|()| files.write(&temporary, &data).map_err(|error| said(&error, &temporary))) {
            Err(error) => error,
            Ok(()) => {
                let mut error = String::new();
                for left in (0..tries).rev() {
                    // On Windows another program may hold the file open for a moment
                    match self.read(1, None) {
                        Ok(there) => {
                            if there.is_some() && there != self.known {
                                (error, just_changed) = (JUST_CHANGED.to_string(), true);
                                break;
                            }
                            match brought_to_disk(&*files, &temporary, left == 0).and_then(|()| files.replace(&temporary, &self.path)) {
                                Ok(()) => {
                                    (self.known, self.seen) = (Some(data), None);
                                    self.unsaved.clear();
                                    return Vec::new();
                                }
                                Err(failed) => error = said_of_two(&failed, &temporary, &self.path),
                            }
                        }
                        Err(Problem::StillHeld(..)) => error = format!("it {HELD}"),
                        Err(problem) => {
                            error = self.told(&problem);
                            break;
                        }
                    }
                    if left > 0 {
                        self.rest(PATIENCE / 2.0, sleep);
                    }
                }
                let _ = files.remove(&temporary); // it is in nobody's way
                error
            }
        };
        self.unsaved = self.lacking(&data);
        self.why = format!("could not be saved ({error})");
        let until = match (self.waits(), just_changed) {
            (true, _) => ", and LeafPeek tries again",
            (false, true) => " until it is read again",
            (false, false) => " until LeafPeek ends",
        };
        vec![format!("{} {}; its values hold{until}", self.label, self.why)]
    }

    /// `_lacking`: the settings whose value in `data`, which could not be written, is not the one in the file as it is now.
    fn lacking(&self, data: &[u8]) -> BTreeSet<String> {
        let now = self.read(1, None).ok().flatten().unwrap_or_default();
        let (wanted, there) = (parse(data).unwrap_or_default(), parse(&now).unwrap_or_default());
        let holds = |setting: &Setting| {
            let Some(item) = there.value(there.root, &setting.name).map(|item| there.get(item)) else { return false };
            let wanted = wanted.value(wanted.root, &setting.name).map(|item| wanted.get(item));
            self.automatic.contains(&setting.name) && is_auto(item) || setting.fit_item(item).is_some_and(|value| wanted.is_some_and(|wanted| value.item().same(wanted)))
        };
        self.settings.iter().filter(|setting| !holds(setting)).map(|setting| setting.name.clone()).collect()
    }
}

/// What the player's file holds, as `parse`. An empty one is damaged: LeafPeek never writes one, but a power cut can leave one, and to take it for a file without
/// settings would send the player's records to another folder without a word.
fn parse_kept(data: &[u8]) -> Result<Data, String> {
    if data.is_empty() { Err("it is empty".to_string()) } else { parse(data) }
}

fn is_auto(item: &Item) -> bool {
    matches!(item, Item::Text(text) if text == AUTO)
}

/// Brings a new file to the disk itself. A disk that cannot do this is no reason not to save, and neither is another program that has the new file open for a
/// moment (a virus scanner on Windows), at the `last` try.
fn brought_to_disk(files: &dyn Files, path: &Path, last: bool) -> std::io::Result<()> {
    files.sync(path).or_else(|error| {
        let cannot = matches!(error.kind(), ErrorKind::InvalidInput | ErrorKind::Unsupported) || matches!(files::windows_number(&error), Some(1 | 50));
        if cannot || last && files::meant(&error) == ErrorKind::PermissionDenied { Ok(()) } else { Err(error) }
    })
}

/// An error of giving a file another name, which Python tells with both names.
fn said_of_two(error: &std::io::Error, from: &Path, to: &Path) -> String {
    let text = said(error, from);
    if text.ends_with(&repr_text(&from.to_string_lossy())) { format!("{text} -> {}", repr_text(&to.to_string_lossy())) } else { text }
}

/// A line of a settings file with false after `started:`, where a word stands there: `STARTED_LINE`.
fn started_off(line: &[u8]) -> Vec<u8> {
    let blank = |rest: &[u8]| rest.iter().take_while(|&&letter| letter == b' ' || letter == b'\t').count();
    let word = || {
        let rest = line.strip_prefix(b"started")?;
        let rest = rest.get(blank(rest)..)?.strip_prefix(b":")?;
        let word = rest.get(blank(rest)..)?;
        let after = word.get(word.iter().take_while(|letter| letter.is_ascii_alphabetic()).count()..)?;
        (after.len() < word.len()).then(|| [line.get(..line.len() - word.len()).unwrap_or_default(), b"false", after].concat())
    };
    word().unwrap_or_else(|| line.to_vec())
}

/// A file's names and values, or why it cannot be read. Notepad's mark at the start and either line end are read.
pub fn parse(data: &[u8]) -> Result<Data, String> {
    let text = std::str::from_utf8(data.strip_prefix(b"\xef\xbb\xbf").unwrap_or(data)).map_err(|_| "it is not UTF-8 text")?;
    let cannot = |why: &str| format!("it has a value that cannot be read ({why})");
    let mut found = yaml::load(text).map_err(|error| match error.kind {
        Kind::Yaml | Kind::NotRead => {
            let place = error.line.map(|line| format!(" on line {}", line + 1)).unwrap_or_default();
            format!("it is not YAML{place} ({})", error.problem.as_ref().unwrap_or(&error.text))
        }
        Kind::Value if error.text.contains("integer string conversion") => cannot(&digits()),
        Kind::Value => cannot(&error.text),
        Kind::Deep => cannot(&format!("lists or mappings nested more than {DEEPEST} deep")),
    })?;
    if too_long(&found, found.root) {
        return Err(cannot(&digits()));
    }
    if let Some(reason) = shape(&found, found.root) {
        return Err(cannot(&reason));
    }
    if *found.root() == Item::Null {
        found.root = found.add(Item::Map(Vec::new()));
    }
    if matches!(found.root(), Item::Map(_)) { Ok(found) } else { Err("it is not a list of names and values".to_string()) }
}

/// A file's names and plain values without checks or reports, or nothing when it is missing, damaged or not allowed to be read. An error when another
/// program keeps it open: what the player chose is then not known, and going on without it could keep their data in another folder.
pub fn read_values(path: &Path, shelf: &Shelf, pause: &Pause) -> Result<Vec<(String, Value)>, Problem> {
    let mut data = shelf.read(path, TRIES, &**pause);
    if data.as_ref().is_ok_and(Vec::is_empty) {
        pause(SETTLED); // a program that saves empties the file first
        data = shelf.read(path, TRIES, &**pause);
    }
    let data = match data {
        Ok(data) => data,
        Err(Problem::StillHeld(..)) => return Err(crate::held::still(path, "your settings, such as where your data is kept")),
        Err(Problem::Other(_)) => return Ok(Vec::new()),
    };
    let Ok(found) = parse(&data) else { return Ok(Vec::new()) };
    let plain = |&(name, value): &(Id, Id)| if let Item::Text(name) = found.get(name) { Some((name.clone(), Value::of(found.get(value))?)) } else { None };
    Ok(found.pairs(found.root).iter().filter_map(plain).collect())
}
