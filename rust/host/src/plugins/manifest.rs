//! What a plugin's `plugin.yaml` says, or the manifest at the head of its file (`package.rs`). Follows `Manifest` and `find`.

use std::collections::BTreeSet;
use std::io::ErrorKind;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::Files;
use types::protocol::RENAMED;
use types::ui::check::{LONGEST_NAME, LONGEST_TITLE, SHORT_TITLE, is_plugin_name, is_title, same_title};
use yaml::{Data, Id, Item};

use super::{CORE, PANELS, PART, Package, package};
use crate::given::{Level, Log, say};
use crate::settings::{self, Group, excerpt};

/// The panels without which these events are never told. A new item is told from four of them, since a description is only looked at for one while the
/// inventory or an NPC's shop is read too.
const TOLD_FROM: [(&str, &[&str]); 5] = [
    ("exp_received", &["gain_messages"]),
    ("mesos_gained", &["gain_messages"]),
    ("item_gained", &["gain_messages"]),
    ("item_not_in_table", &["gain_messages"]),
    ("new_item", &["shop", "descriptions", "gain_messages", "inventory"]),
];

#[derive(Debug, Clone)]
pub struct Manifest {
    pub name: String,
    pub title: String,
    /// Empty for a plugin that is one file: LeafPeek itself knows how it is started.
    pub command: Vec<String>,
    /// Where its plugin.yaml lies. For a plugin that is one file the file itself, below which there is nothing, so no page of its own either.
    pub folder: PathBuf,
    pub events: Vec<String>,
    pub on: bool,
    /// The whole plugin.yaml, and where its `settings:` stand in it, for `settings::declarations`. The host leaves out what is wrong with them and
    /// says so, and the plugin still starts.
    pub settings: (Arc<Data>, Option<Id>),
    /// Whether it may ask the host to record or capture. Only the host sets it, for the Development plugin; never plugin.yaml.
    pub collects: bool,
    /// It comes with LeafPeek, so it may say something for a report of development mode, and displays show it without the sign "file" (the view's `from`). Only who
    /// finds the plugins sets it, never plugin.yaml: nothing that a plugin says of itself, nor its name, changes it.
    pub own: bool,
    pub short_title: Option<String>,
    pub groups: Vec<Group>,
    pub group_problems: Vec<String>,
    /// The panels whose contents it uses, with those that its events are told from. None when it does not say, or not so that LeafPeek understands
    /// it: everything is then read while it is on, so that it never misses anything without a word.
    pub reads: Option<BTreeSet<String>>,
    /// The panels that its `reads` itself names: what it gets of a state (`Portion`). An event brings its panels to be read, and not to the plugin. None as
    /// for `reads`: it then gets everything.
    pub names: Option<BTreeSet<String>>,
    /// False: plugin.yaml has no `reads` line.
    pub says_reads: bool,
    /// Only for a plugin that is one file.
    pub package: Option<Package>,
}

/// Why a plugin.yaml cannot be used: the name of Python's error, and its text.
type Wrong = (&'static str, String);

fn wrong<T>(text: impl Into<String>) -> Result<T, Wrong> {
    Err(("ValueError", text.into()))
}

impl Manifest {
    /// Whether its plugin.yaml asks for every picture: `every_picture: true`. Such a plugin only shows something. It gets the message `now` in place of each
    /// `state`, never both.
    pub fn every_picture(&self) -> bool {
        let data = &self.settings.0;
        data.value(data.root, "every_picture").map(|said| data.get(said)) == Some(&Item::Bool(true))
    }

    /// Whether its page is of use without a shared game: LeafPeek's own whose plugin.yaml says `without_game: true`. Only such a one runs in a host that
    /// looks at what is kept (`Plugins::look`). Whatever a plugin from a file says of itself, it is none.
    pub fn without_game(&self) -> bool {
        let data = &self.settings.0;
        self.own && data.value(data.root, "without_game").map(|said| data.get(said)) == Some(&Item::Bool(true))
    }

    /// Whether its manifest says `database: true`. Only a plugin that is one file can have one.
    pub fn keeps_a_database(&self) -> bool {
        self.package.as_ref().is_some_and(|package| package.database)
    }

    /// What a plugin.yaml says. Follows `Manifest.read`. `folder` is the plugin's, whose name is the plugin's.
    pub fn of(content: &[u8], folder: &Path, python: &Path, log: &Log) -> Result<Self, Wrong> {
        let name = folder.file_name().unwrap_or_default().to_string_lossy().into_owned();
        // As with the title below: for one such name the overlay takes nothing of a view
        if !is_plugin_name(&name) {
            return wrong(format!("the name of its folder must be 1 to {LONGEST_NAME} of the letters a to z, digits, _ and -"));
        }
        let text = files::decoded(content).map_err(|why| ("UnicodeDecodeError", why))?;
        let text = text.replace("\r\n", "\n").replace('\r', "\n"); // as Python reads a text file
        let data = yaml::load(&text).map_err(|error| (error.name, error.text))?;
        let root = data.root;
        if !matches!(data.root(), Item::Map(_)) {
            return wrong("its plugin.yaml is not a list of names and values");
        }
        let entry = |name: &str| data.value(root, name);
        let Some(title) = entry("title").and_then(|title| word(data.get(title))) else { return wrong("its title must be text") };
        // The overlay takes no view with such a title, and so none of the other plugins' drawings
        if title.as_ref().is_ok_and(|title| !(1..=LONGEST_TITLE).contains(&title.chars().count())) {
            return wrong(format!("its title must have 1 to {LONGEST_TITLE} letters"));
        }
        if title.as_ref().is_ok_and(|title| !is_title(title)) {
            return wrong("its title must have letters that can be seen, and no line break or hidden sign, such as one that turns the writing direction");
        }
        let Some(command) = entry("command").and_then(|command| words(&data, command)) else { return wrong("its command must be a list of words") };
        let command = command.into_iter().map(|part| part.map(|part| if part == "python" { python.to_string_lossy().into_owned() } else { part }));
        let command = command.collect::<Result<Vec<_>, _>>()?;
        if command.is_empty() {
            return wrong("its command is empty");
        }
        let Some(events) = entry("events").map_or(Some(Vec::new()), |events| words(&data, events)) else { return wrong("its events must be a list of names") };
        // YAML 1.1 reads the key `on` as true; written in quotes it is the text "on"
        let on = entry("on").or_else(|| data.pairs(root).iter().find(|&&(name, _)| data.get(name).same(&Item::Bool(true))).map(|&(_, on)| on));
        let on = match on.map(|on| (on, data.get(on))) {
            None => true,
            Some((_, Item::Bool(on))) => *on,
            Some((on, _)) => return wrong(format!("its `on` must be true or false, not {}", excerpt(&data, on))),
        };
        let warn = |text: String| say(log, Level::Warning, PART, format!("the plugin {name}'s {text}"));
        let short_title = match entry("short_title").map(|short| data.get(short)) {
            None | Some(Item::Null) => None,
            Some(Item::Text(short)) if !short.is_empty() && short.chars().count() <= SHORT_TITLE && !is_title(short) => {
                warn("short_title is left out: it must have letters that can be seen, and no line break or hidden sign".to_owned());
                None
            }
            Some(Item::Text(short)) if short.chars().count() <= SHORT_TITLE => Some(short.clone()),
            Some(_) => {
                warn(format!("short_title is left out: it must be text of at most {SHORT_TITLE} letters")); // not worth the plugin
                None
            }
        };
        let (groups, group_problems) = settings::groups(&data, entry("groups"), &name);
        let names = entry("reads").and_then(|said| match reads(&data, said) {
            Ok(reads) => Some(reads),
            Err(wrong) => {
                let must = format!("`reads` must be `all` or a list of {}", PANELS.join(", "));
                warn(format!("{must}, not {}; everything is read while it is on", excerpt(&data, wrong)));
                None
            }
        });
        let (title, events) = (title?, events.into_iter().collect::<Result<Vec<_>, _>>()?);
        let reads = names.as_ref().map(|names| told_from(&events, names));
        let (says_reads, settings) = (entry("reads").is_some(), entry("settings"));
        let settings = (Arc::new(data), settings);
        Ok(Self {
            name,
            title,
            command,
            folder: folder.to_path_buf(),
            events,
            on,
            settings,
            collects: false,
            own: false,
            short_title,
            groups,
            group_problems,
            reads,
            names,
            says_reads,
            package: None,
        })
    }
}

/// These panels, with those that the events are told from.
pub(super) fn told_from(events: &[String], names: &BTreeSet<String>) -> BTreeSet<String> {
    let told = TOLD_FROM.iter().filter(|(kind, _)| events.iter().any(|event| event == kind));
    names.iter().cloned().chain(told.flat_map(|(_, panels)| panels.iter()).map(|&panel| panel.to_owned())).collect()
}

/// A text, or a number, true or false, which are written as text. None for anything else. The error is for a number that Python does not write out.
pub(super) fn word(item: &Item) -> Option<Result<String, Wrong>> {
    Some(Ok(match item {
        Item::Text(text) => text.clone(),
        Item::Bool(value) => if *value { "True" } else { "False" }.to_string(),
        Item::Whole(value) if value.too_long() => {
            return Some(wrong("Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit"));
        }
        Item::Whole(value) => value.to_string(),
        Item::Float(value) => python::json::repr_number(*value),
        _ => return None,
    }))
}

/// `_words`: the words of a list that holds nothing else.
fn words(data: &Data, item: Id) -> Option<Vec<Result<String, Wrong>>> {
    let Item::List(items) = data.get(item) else { return None };
    items.iter().map(|&one| word(data.get(one))).collect()
}

/// `_reads`: the panels that a plugin.yaml says the plugin uses, or what in it is none.
fn reads(data: &Data, said: Id) -> Result<BTreeSet<String>, Id> {
    let panel = |&one: &Id| match data.get(one) {
        Item::Text(text) if PANELS.contains(&text.as_str()) => Ok(text.clone()),
        _ => Err(one),
    };
    match data.get(said) {
        Item::Text(text) if text == "all" => Ok(PANELS.map(str::to_owned).into()),
        Item::List(items) => items.iter().map(panel).collect(),
        _ => Err(said),
    }
}

/// Whether this is a plugin that is one file. What a computer hides, such as the `._kill-counter.js` that a Mac writes on some disks, is none.
fn is_package(files: &dyn Files, path: &Path) -> bool {
    let name = path.file_name().unwrap_or_default().to_string_lossy();
    name.ends_with(".js") && !name.starts_with('.') && files.is_file(path)
}

/// LeafPeek's own name, which stands on the overlay for the program itself.
const LEAFPEEK: &str = "LeafPeek";

/// Other people's plugins beside those that come with LeafPeek (`own`), so that none passes for one of these by its title. Whoever puts the two together calls this
/// first, with all of `own`.
///
/// - One with the name of an own plugin stands in for it, and gets its title and short title: a player finds it where the other was, with the sign "file".
/// - Any other whose title is LeafPeek's or an own plugin's is left out, and the log says why.
/// - One whose short title alone is such a name, or an own plugin's short title, loses only that: the dock then shows its title.
pub fn told_apart(others: Vec<Manifest>, own: &[Manifest], log: &Log) -> Vec<Manifest> {
    let apart = |other: Manifest| {
        let (folder, name) = (other.folder.clone(), other.name.clone());
        match one_apart(other, own) {
            Ok((other, short_title_goes)) => {
                if short_title_goes {
                    say(log, Level::Warning, PART, format!("the plugin {name}'s short_title is left out: it is the name of LeafPeek or of a plugin that comes with it"));
                }
                Some(other)
            }
            Err(why) => {
                say(log, Level::Error, PART, format!("the plugin in {} cannot be used: {why}", folder.display()));
                None
            }
        }
    };
    others.into_iter().filter_map(apart).collect()
}

/// The same for one plugin, with whether its short title went; or why it is left out.
pub fn one_apart(mut other: Manifest, own: &[Manifest]) -> Result<(Manifest, bool), String> {
    let title_taken = |title: &str| same_title(title, LEAFPEEK) || own.iter().any(|one| same_title(title, &one.title));
    let short_taken = |short: &str| title_taken(short) || own.iter().filter_map(|one| one.short_title.as_deref()).any(|taken| same_title(short, taken));
    other.own = false;
    if let Some(replaced) = own.iter().find(|one| one.name == other.name) {
        (other.title, other.short_title) = (replaced.title.clone(), replaced.short_title.clone());
        return Ok((other, false));
    }
    if title_taken(&other.title) {
        return Err("its title is the name of LeafPeek or of a plugin that comes with it".to_owned());
    }
    let short_title_goes = other.short_title.as_deref().is_some_and(short_taken);
    if short_title_goes {
        other.short_title = None;
    }
    Ok((other, short_title_goes))
}

/// The title and the short title under which each of these plugins is shown. Two of strangers with one title would look the same on a page and on the overlay, so each of them gets its name behind it, as in
/// "Kill Counter (kills_2)": no two plugins have the same name. A short title that two have goes, and the title stands in its place.
pub fn shown_titles(all: &[&Manifest]) -> Vec<(String, Option<String>)> {
    let named = |one: &Manifest| {
        let room = LONGEST_TITLE.saturating_sub(one.name.chars().count() + 3); // a space and the brackets
        match one.title.chars().count() {
            length if length <= room => format!("{} ({})", one.title, one.name),
            _ if room > 4 => format!("{}… ({})", one.title.chars().take(room - 1).collect::<String>().trim_end(), one.name),
            _ => one.name.clone(),
        }
    };
    let mut titles: Vec<String> = all.iter().map(|one| one.title.clone()).collect();
    let twice = |titles: &[String], at: usize| titles.iter().enumerate().any(|(other, title)| other != at && titles.get(at).is_some_and(|its| same_title(its, title)));
    // Again, since a title can be the very text that another one just got. Each time at least one more gets its name, which no title of a stranger's can take from it
    for _ in all {
        let same: Vec<usize> = (0..all.len()).filter(|&at| all.get(at).is_some_and(|one| !one.own) && twice(&titles, at)).collect();
        for at in same {
            if let (Some(title), Some(one)) = (titles.get_mut(at), all.get(at)) {
                *title = named(one);
            }
        }
    }
    let shorts: Vec<Option<&str>> = all.iter().map(|one| one.short_title.as_deref().filter(|short| !short.is_empty())).collect();
    let short = |at: usize, one: &Manifest| {
        let its = shorts.get(at).copied().flatten()?;
        let taken = shorts.iter().enumerate().any(|(other, short)| other != at && short.is_some_and(|short| same_title(its, short)));
        let is_a_title = titles.iter().enumerate().any(|(other, title)| other != at && same_title(its, title));
        (one.own || !taken && !is_a_title).then(|| its.to_owned())
    };
    let shorts: Vec<_> = all.iter().enumerate().map(|(at, one)| if one.short_title.as_deref() == Some("") { one.short_title.clone() } else { short(at, one) }).collect();
    titles.into_iter().zip(shorts).collect()
}

/// The plugins in these folders. One with a wrong plugin.yaml, or one that cannot be read, is left out, and the log says why. A folder without a
/// plugin.yaml is no plugin. A file whose name ends in `.js` is one too, and is left out for the same reasons. `python` stands for the word `python` in a command: the player's own Python, for plugins of others.
pub fn find(files: &dyn Files, folders: &[PathBuf], python: &Path, log: &Log) -> Vec<Manifest> {
    let mut found: Vec<Manifest> = Vec::new();
    // Told where one of the two is a file, whose name nobody sees from outside
    let same_name = |path: &Path, first: &Manifest| {
        say(log, Level::Error, PART, format!("the plugin in {} is not started: the one in {} has the same name, {}", path.display(), first.folder.display(), first.name));
    };
    for folder in folders.iter().filter(|folder| files.is_folder(folder)) {
        let inside = files.list(folder).unwrap_or_else(|error| {
            say(log, Level::Error, PART, format!("the plugins in {} cannot be found: {}", folder.display(), files::said(&error, folder)));
            Vec::new()
        });
        for path in inside {
            let shown = path.display();
            if is_package(files, &path) {
                let manifest = files.read_start(&path, package::LONGEST_FILE + 1).map_err(|error| files::said(&error, &path)).and_then(|content| package::of(&content, &path));
                match manifest {
                    Err(why) => say(log, Level::Error, PART, format!("the plugin in {shown} cannot be used: {why}")),
                    Ok(manifest) => match found.iter().find(|one| one.name == manifest.name) {
                        Some(first) => same_name(&path, first),
                        None => found.push(manifest),
                    },
                }
                continue;
            }
            let yaml = path.join("plugin.yaml");
            let manifest = match files.read(&yaml) {
                Err(error) if matches!(files::meant(&error), ErrorKind::NotFound | ErrorKind::NotADirectory) => continue,
                Err(error) => Err((files::kind(&error), files::said(&error, &yaml))),
                Ok(content) => Manifest::of(&content, &path, python, log),
            };
            let manifest = match manifest {
                Ok(manifest) => manifest,
                Err((kind, text)) => {
                    say(log, Level::Error, PART, format!("the plugin in {shown} cannot be used: {kind}: {text}"));
                    continue;
                }
            };
            if manifest.name == CORE {
                say(log, Level::Error, PART, format!("the plugin in {shown} is not started: `{CORE}` names the core's settings"));
                continue;
            }
            let mut renamed: Vec<_> = RENAMED.iter().filter(|(old, _)| manifest.events.iter().any(|event| event == old)).collect();
            renamed.sort();
            for (old, new) in renamed {
                say(log, Level::Warning, PART, format!("the plugin in {shown} asks for {old}, which is now called {new}"));
            }
            match found.iter().find(|one| one.name == manifest.name) {
                Some(first) if first.package.is_some() => same_name(&path, first),
                Some(_) => {} // a folder of the player's own plugins may stand in for one that is found later
                None => found.push(manifest),
            }
        }
    }
    found
}
