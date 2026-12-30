//! The plugins that come with LeafPeek. They are in this program: LeafPeek starts itself once more for each, with the word `plugin`, the plugin's name and its version, so
//! that each still is a program of its own, which can fail alone.

use std::ffi::OsString;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;

use files::{About, Files};
use host::given::{Level, Log, say};
use host::plugins::Manifest;
use plugin::{Plugin, Runner};

use crate::around::{Around, Ended};
use crate::development::Development;
use crate::program::VERSION;
use crate::task_folders;

/// The first of the three words behind `leafpeek`: then come the plugin's name and the version of the LeafPeek that starts it.
pub const WORD: &str = "plugin";

/// Each plugin's name and its plugin.yaml, in the order of the names, as they were found in their folder.
const OWN: [(&str, &str); 4] = [
    ("debugger", include_str!("../../../leafpeek/plugins/debugger/plugin.yaml")),
    ("market_analyzer", include_str!("../../../leafpeek/plugins/market_analyzer/plugin.yaml")),
    ("party_quester", include_str!("../../../leafpeek/plugins/party_quester/plugin.yaml")),
    ("progression_tracker", include_str!("../../../leafpeek/plugins/progression_tracker/plugin.yaml")),
];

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

/// The plugins that come with LeafPeek, then the others found, of which one with a name that is taken is left out; last the Development plugin, when
/// the folder is given that holds its own.
pub fn with(others: Vec<Manifest>, program: &Path, development: Option<&Path>, log: &Log) -> Result<Vec<Manifest>, Ended> {
    let folder = program.parent().unwrap_or(program).join("plugins"); // no such folder has to be there: it only makes their paths differ
    let own = |(name, yaml): &(&str, &str), folder: &Path| {
        let manifest = Manifest::of(yaml.as_bytes(), &folder.join(name), Path::new("python"), log);
        manifest.map(|manifest| Manifest { own: true, ..manifest }).map_err(|(kind, why)| Ended(format!("the plugin {name} cannot be used: {kind}: {why}")))
    };
    let mut all: Vec<Manifest> = OWN.iter().map(|one| own(one, &folder)).collect::<Result<_, _>>()?;
    let development = development.map(|folder| own(&DEVELOPMENT, folder)).transpose()?;
    for other in others.into_iter().chain(development) {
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
        "party_quester" => speak(quester::PartyQuester::new(false), around),
        "progression_tracker" => speak(tracker::Progression::new(tracker::Outside { date: Arc::new(move || date().iso()), web_page: false }), around),
        "development" => {
            let tasks = task_folders::beside().unwrap_or_else(|| "tasks".into());
            speak(Development::new(tasks, around.shelf.files.clone()), around)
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

    /// A plugin learns its folder from the kit's `data_folder` alone, whatever it calls the kit. One that begins to use it and is not in the list would run beside another LeafPeek.
    #[test]
    fn the_plugins_that_use_their_folder_are_those_that_keep_data() {
        fn uses(place: &Path) -> bool {
            if place.is_dir() {
                return std::fs::read_dir(place).expect("a folder").any(|one| uses(&one.expect("an entry").path()));
            }
            std::fs::read_to_string(place).expect("a source file").contains("data_folder")
        }
        let sources = [
            ("debugger", "../debugger/src"),
            ("market_analyzer", "../market/src"),
            ("party_quester", "../quester/src"),
            ("progression_tracker", "../tracker/src"),
            ("development", "src/development"),
        ];
        assert!(OWN.iter().chain([&DEVELOPMENT]).all(|(name, _)| sources.iter().any(|(its, _)| its == name)));
        let using: Vec<&str> = sources.iter().filter(|(_, source)| uses(&Path::new(env!("CARGO_MANIFEST_DIR")).join(source))).map(|(name, _)| *name).collect();
        assert_eq!(using, KEEP_DATA);
    }
}
