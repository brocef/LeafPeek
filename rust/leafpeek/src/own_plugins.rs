//! The plugins that come with LeafPeek. Those written in Rust are in this program: LeafPeek starts itself once more for each, with the word `plugin`, the plugin's name and its
//! version, so that each still is a program of its own, which can fail alone. Those written with the plugin kit are files, which Node runs as it does a stranger's (`with_node`).

use std::ffi::OsString;
use std::hash::{BuildHasher, RandomState};
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;

use development::Development;
use files::{About, Files};
use host::given::{Level, Log, say};
use host::plugins::{Manifest, of_file, told_apart};
use plugin::{Plugin, Runner};

use crate::around::{Around, Ended};
use crate::program::VERSION;
use crate::task_folders;

/// The first of the three words behind `leafpeek`: then come the plugin's name and the version of the LeafPeek that starts it.
pub const WORD: &str = "plugin";

/// The name and the plugin.yaml of each that is in this program.
const OWN: [(&str, &str); 3] = [
    ("debugger", include_str!("../../../leafpeek/plugins/debugger/plugin.yaml")),
    ("market_analyzer", include_str!("../../../leafpeek/plugins/market_analyzer/plugin.yaml")),
    ("progression_tracker", include_str!("../../../leafpeek/plugins/progression_tracker/plugin.yaml")),
];

/// The name and the file of each that is written with the plugin kit. Only its manifest is taken from here: Node reads the file itself, in the copy of the repository.
const WITH_THE_KIT: [(&str, &str); 1] = [("party_quester", include_str!("../../../plugins/built/party_quester.js"))];

/// The plugin of development mode, which nobody else has.
const DEVELOPMENT: (&str, &str) = ("development", include_str!("../../../leafpeek/devtools/development/plugin.yaml"));

/// Those of them that keep records in their folder, which two LeafPeeks would spoil for each other.
const KEEP_DATA: [&str; 2] = ["market_analyzer", "progression_tracker"];

/// Why they stay off where nobody can tell whether another LeafPeek uses the folder.
pub const NOT_ALONE: &str =
    "LeafPeek's folder could not be locked, so LeafPeek cannot see whether another LeafPeek uses it too, and two would spoil each other's records. A new start tries again.";

/// Whether this is one of `KEEP_DATA`. What other people's plugins do with their folder is not known.
pub fn keeps_data(manifest: &Manifest) -> bool {
    manifest.own && KEEP_DATA.contains(&manifest.name.as_str())
}

/// Where the files of those that are written with the kit lie. Without a copy of the repository there are none, and `with_node` says so of each.
fn built(program: &Path) -> PathBuf {
    let copy = task_folders::of_the_copy_with(program).and_then(|tasks| Some(tasks.parent()?.join("plugins/built")));
    copy.unwrap_or_else(|| program.parent().unwrap_or(program).join("plugins"))
}

/// The plugins that come with LeafPeek, in the order of their names, then the others found, of which one with a name or a title that is taken is left out; last the Development plugin, when
/// the folder is given that holds its own.
pub fn with(others: Vec<Manifest>, program: &Path, development: Option<&Path>, log: &Log) -> Result<Vec<Manifest>, Ended> {
    let folder = program.parent().unwrap_or(program).join("plugins"); // no such folder has to be there: it only makes their paths differ
    let unusable = |name: &str, why: String| Ended(format!("the plugin {name} cannot be used: {why}"));
    let own = |(name, yaml): &(&str, &str), folder: &Path| {
        let manifest = Manifest::of(yaml.as_bytes(), &folder.join(name), Path::new("python"), log);
        manifest.map(|manifest| Manifest { own: true, ..manifest }).map_err(|(kind, why)| unusable(name, format!("{kind}: {why}")))
    };
    let files = built(program);
    let with_the_kit = |(name, file): &(&str, &str)| {
        let manifest = of_file(file.as_bytes(), &files.join(format!("{name}.js")));
        manifest.map(|manifest| Manifest { own: true, ..manifest }).map_err(|why| unusable(name, why))
    };
    let mut all: Vec<Manifest> = OWN.iter().map(|one| own(one, &folder)).chain(WITH_THE_KIT.iter().map(with_the_kit)).collect::<Result<_, _>>()?;
    all.sort_by(|one, other| one.name.cmp(&other.name));
    let development = development.map(|folder| own(&DEVELOPMENT, folder)).transpose()?;
    let known: Vec<Manifest> = all.iter().chain(&development).cloned().collect();
    for other in told_apart(others, &known, log).into_iter().chain(development) {
        if !all.iter().any(|one| one.name == other.name) {
            all.push(other);
        } else if other.package.is_some() {
            let text = format!("the plugin in {} is not started: LeafPeek has one of its own with the name {}. Give yours another", other.folder.display(), other.name);
            say(log, Level::Error, "tools.run", text);
        }
    }
    Ok(all)
}

/// This program as it was when LeafPeek started.
pub struct Itself {
    program: PathBuf,
    files: Arc<dyn Files>,
    /// None where it could not be looked at.
    was: Option<About>,
}

impl Itself {
    pub fn new(around: &Around) -> Self {
        let (program, files) = (around.program.clone(), around.shelf.files.clone());
        Self { was: files.about(&program).ok(), program, files }
    }

    /// The words that start it once more as a plugin. Another program in its place could be of another version, or be none at all while it is being written.
    pub fn as_plugin(&self, name: &str) -> Result<Vec<OsString>, String> {
        if self.was.is_some() && self.files.about(&self.program).ok() != self.was {
            return Err("LeafPeek was moved or replaced while it runs, so it has to be started again".to_owned());
        }
        Ok(vec![self.program.clone().into(), WORD.into(), name.into(), VERSION.into()])
    }
}

/// Is a plugin for a LeafPeek of this version, which is another program only when this one took its place meanwhile. Gives the exit code.
pub fn serve(name: &str, version: &str, around: &Around) -> i32 {
    if version != VERSION {
        around.errors.line(format!("LeafPeek {version} runs, and its program is now LeafPeek {VERSION}, so it has to be started again"));
        return 2;
    }
    speak_as(name, around)
}

/// Is the plugin of this name until the host says goodbye. Gives the exit code.
fn speak_as(name: &str, around: &Around) -> i32 {
    let (now, date) = (around.now.clone(), around.now.clone());
    let time = move || now().seconds;
    match name {
        "debugger" => speak(debugger::Debugger::default(), around),
        "market_analyzer" => speak(market::analyzer::Analyzer::new(Rc::new(time)), around),
        "progression_tracker" => speak(tracker::Progression::new(tracker::Outside { date: Arc::new(move || date().iso()), web_page: false }), around),
        "development" => {
            let first = RandomState::new().hash_one(name) >> 16; // so far below the largest number that it can count up
            speak(Development::new(first as i64), around)
        }
        other => {
            around.errors.line(format!("LeafPeek has no plugin {other}"));
            2
        }
    }
}

fn speak(plugin: impl Plugin, around: &Around) -> i32 {
    let (steady, now, errors) = (around.clock.clone(), around.now.clone(), around.errors.clone());
    let within = plugin::Around {
        steady: Box::new(move || steady()),
        clock: Box::new(move || now().seconds),
        files: around.shelf.files.clone(),
        log: Box::new(move |line| errors.line(line)), // the host reads it into the plugin's log
    };
    match Runner::new(plugin, within).serve(std::io::stdin().lock(), std::io::stdout()) {
        Ok(()) => 0,
        Err(error) => {
            around.errors.line(files::reason(&error));
            1
        }
    }
}

#[cfg(test)]
mod tests {
    #![allow(clippy::unwrap_used, clippy::expect_used)]

    use super::*;

    struct Told(std::sync::Mutex<Vec<String>>);

    impl host::given::CoreLog for Told {
        fn take(&self, line: host::given::Line) {
            self.0.lock().unwrap().push(line.text);
        }
    }

    #[test]
    fn a_plugin_from_the_folder_is_never_leafpeek_s_own_and_takes_no_title_of_its() {
        let told = Arc::new(Told(std::sync::Mutex::default()));
        let log: Log = told.clone();
        let other =
            |name: &str, title: &str| Manifest::of(format!("title: {title}\ncommand: [x]").as_bytes(), &Path::new("/plugins").join(name), Path::new("python"), &log).unwrap();
        let others = vec![other("kills", "Kill Counter"), other("market", "market  ANALYZER"), other("tasks", "Development"), other("debugger", "Something Else")];
        let found = with(others, Path::new("/leafpeek"), Some(Path::new("/devtools")), &log).unwrap();
        let found: Vec<(&str, &str, bool)> = found.iter().map(|one| (one.name.as_str(), one.title.as_str(), one.own)).collect();
        // One with an own plugin's name still gives way to that one
        let own = [("debugger", "Debugger"), ("market_analyzer", "Market Analyzer"), ("party_quester", "Party Quester"), ("progression_tracker", "Progression Tracker")];
        let wanted: Vec<_> = own.iter().map(|&(name, title)| (name, title, true)).chain([("kills", "Kill Counter", false), ("development", "Development", true)]).collect();
        assert_eq!(found, wanted);
        let told = told.0.lock().unwrap();
        assert!(told.len() == 2 && told.iter().all(|line| line.ends_with("its title is the name of LeafPeek or of a plugin that comes with it")), "{told:?}");
    }

    /// A plugin in Rust learns its folder from the kit's `data_folder` alone, whatever it calls the kit, and one in TypeScript gets at its files only by the word `files`, as in `leafpeek.files` or
    /// `({ files })`. One that begins to use it and is not in the list would run beside another LeafPeek. A comment with that word counts too: then use another one there.
    #[test]
    fn the_plugins_that_use_their_folder_are_those_that_keep_data() {
        fn uses(place: &Path) -> bool {
            if place.is_dir() {
                return std::fs::read_dir(place).expect("a folder").any(|one| uses(&one.expect("an entry").path()));
            }
            let word = if place.extension().is_some_and(|ending| ending == "rs") { "data_folder" } else { "files" };
            std::fs::read_to_string(place).expect("a source file").split(|letter: char| !letter.is_alphanumeric() && letter != '_').any(|one| one == word)
        }
        assert!(uses(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../examples/plugins/shopping-list.js")), "the example keeps a file");
        let sources = [
            ("debugger", "../debugger/src"),
            ("market_analyzer", "../market/src"),
            ("party_quester", "../../plugins/party_quester"),
            ("progression_tracker", "../tracker/src"),
            ("development", "../development/src"),
        ];
        assert!(OWN.iter().chain(&WITH_THE_KIT).chain([&DEVELOPMENT]).all(|(name, _)| sources.iter().any(|(its, _)| its == name)));
        let using: Vec<&str> = sources.iter().filter(|(_, source)| uses(&Path::new(env!("CARGO_MANIFEST_DIR")).join(source))).map(|(name, _)| *name).collect();
        assert_eq!(using, KEEP_DATA);
    }
}
