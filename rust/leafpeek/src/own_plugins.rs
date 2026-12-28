//! The plugins that come with LeafPeek. They are in this program: LeafPeek starts itself once more for each, with the word `plugin` and the plugin's name, so
//! that each still is a program of its own, which can fail alone.

use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use host::given::Log;
use host::plugins::Manifest;
use plugin::{Plugin, Runner};

use crate::around::{Around, Ended};
use crate::development::Development;
use crate::task_folders;

/// The first of the two words behind `leafpeek`.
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
        }
    }
    Ok(all)
}

/// Is the plugin of this name until the host says goodbye. Gives the exit code.
pub fn serve(name: &str, around: &Around) -> i32 {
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
