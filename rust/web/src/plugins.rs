//! LeafPeek's own plugins, inside the page's program, and which others the page shuts in (`shut_in.rs`).

use std::cell::RefCell;
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::rc::Rc;
use std::sync::Arc;

use files::{Files, Memory};
use host::driven::Speaks;
use host::given::Log;
use host::plugins::{Manifest, find, told_apart};
use plugin::{Around, Runner};
use types::Json;

/// The plugins that are in this program, each with its plugin.yaml. Party Quester is a file that the page hands in (`web/library/src/reader/plugins/own.ts`).
const MANIFESTS: [(&str, &str); 3] = [
    ("debugger", include_str!("../../../leafpeek/plugins/debugger/plugin.yaml")),
    ("market_analyzer", include_str!("../../../leafpeek/plugins/market_analyzer/plugin.yaml")),
    ("progression_tracker", include_str!("../../../leafpeek/plugins/progression_tracker/plugin.yaml")),
];

/// What the plugins are, as the host finds them in a folder. All of them come with LeafPeek: the folder is made here, of `MANIFESTS` alone, and nothing else is
/// ever looked for in a page.
pub fn manifests(log: &Log) -> Result<Vec<Manifest>, String> {
    let (files, folder) = (Memory::new(|| 0.0), PathBuf::from("/plugins"));
    for (name, yaml) in MANIFESTS {
        let its = folder.join(name);
        files.make_folders(&its).and_then(|()| files.write(&its.join("plugin.yaml"), yaml.as_bytes())).map_err(|error| error.to_string())?;
    }
    let mut found = find(&files, &[folder], Path::new("python"), log);
    found.iter_mut().for_each(|manifest| manifest.own = true);
    Ok(found)
}

/// The plugins in these files, each with its number. The manifest's `folder` is the file, whose name is that number.
fn in_files(files: &[(i64, &str)], log: &Log) -> Result<Vec<Manifest>, String> {
    let (held, folder) = (Memory::new(|| 0.0), PathBuf::from("/files"));
    held.make_folders(&folder).map_err(|error| error.to_string())?;
    for (number, file) in files {
        held.write(&folder.join(format!("{number}.js")), file.as_bytes()).map_err(|error| error.to_string())?;
    }
    Ok(find(&held, &[folder], Path::new("python"), log))
}

/// Puts one of `others` in the place of the one that has its name, if there is one, so that the two never run at once. Gives those that stand in for none.
fn stand_in(all: &mut [Manifest], others: Vec<Manifest>) -> Vec<Manifest> {
    let mut rest = Vec::new();
    for other in others {
        match all.iter_mut().find(|one| one.name == other.name) {
            Some(one) => *one = other,
            None => rest.push(other),
        }
    }
    rest
}

/// The plugins of a page.
pub struct Found {
    /// Those that run.
    pub all: Vec<Manifest>,
    /// LeafPeek's own, whether or not another one has the place.
    pub own: Vec<Manifest>,
    /// The numbers of the files, by the plugins' names and whether they are LeafPeek's own.
    pub numbers: Numbers,
}

pub type Numbers = BTreeMap<(String, bool), i64>;

/// The plugins of a page: LeafPeek's own, in the order of their names, whether they are in this program or a file that the page shuts in; and then others' files. With it the number of each one's file.
/// A stranger's file that has the name of an own plugin takes its place. One with anything wrong in its manifest is left out, and the log says why.
///
/// `ours`: the numbers of the files that come with LeafPeek. Only the page's own code can say that, and never a file of itself. When one of those is no plugin, nothing starts: many servers
/// answer with a page where a file is missing, and a plugin would be gone without a word.
pub fn with_files(files: &[&str], ours: &[i64], log: &Log) -> Result<Found, String> {
    let (own, others): (Vec<_>, Vec<_>) = (0..).zip(files.iter().copied()).partition(|(number, _)| ours.contains(number));
    let own: Vec<Manifest> = in_files(&own, log)?.into_iter().map(|one| Manifest { own: true, ..one }).collect();
    if own.len() < ours.len() {
        return Err("The file of one of LeafPeek's own plugins holds no plugin. The web server may have given out something else in its place.".to_owned());
    }
    let mut all = manifests(log)?;
    let more = stand_in(&mut all, own);
    all.extend(more);
    all.sort_by(|one, other| one.name.cmp(&other.name)); // pages and the overlay show them in this order
    let own = all.clone();
    let others = told_apart(in_files(&others, log)?, &all, log);
    let more = stand_in(&mut all, others);
    all.extend(more);
    let number = |one: &Manifest| Some(((one.name.clone(), one.own), one.package.as_ref().and(one.folder.file_stem())?.to_str()?.parse().ok()?));
    let numbers = own.iter().chain(&all).filter_map(number).collect();
    Ok(Found { all, own, numbers })
}

/// The plugins as the host finds them, with what each gets of a state.
#[cfg(feature = "proof")]
static FOUND: std::sync::LazyLock<Vec<(Manifest, host::plugins::Portion)>> = std::sync::LazyLock::new(|| {
    struct Nobody;
    impl host::given::CoreLog for Nobody {
        fn take(&self, _: host::given::Line) {}
    }
    let log: Log = Arc::new(Nobody);
    manifests(&log).unwrap_or_default().into_iter().map(|one| (one.clone(), host::plugins::Portion::of(&one))).collect()
});

/// A state as the core hands it to the plugin of this name: with what its `reads` names, and nothing else that somebody reads. So a book fails
/// where a plugin does not name something that its answers there rest on; what no answer rests on does not show, as the Tracker's `descriptions`.
#[cfg(feature = "proof")]
pub fn as_it_gets(name: &str, message: &Json) -> Json {
    let mut message = message.clone();
    let portion = FOUND.iter().find(|(its, _)| its.name == name).map(|(_, portion)| portion);
    match (portion, &mut message) {
        (Some(portion), Json::Object(fields)) => portion.cut(fields),
        (None, _) => return Json::Null, // no book may be compared with a plugin that is not there
        _ => {}
    }
    message
}

/// Whether the plugin of this name asks for the events of this kind.
#[cfg(feature = "proof")]
pub fn hears(name: &str, kind: &str) -> bool {
    FOUND.iter().any(|(its, _)| its.name == name && its.events.iter().any(|event| event == kind))
}

/// A plugin that stays on its thread: unlike `Speaks`, it need not be `Send`.
trait Answers {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String>;
    fn broke(&self) -> Vec<String>;
}

impl<P: plugin::Plugin> Answers for Runner<P> {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        Self::receive(self, message)
    }

    fn broke(&self) -> Vec<String> {
        Self::broke(self).to_vec()
    }
}

#[derive(Default)]
struct Running {
    last: usize,
    plugins: BTreeMap<usize, Box<dyn Answers>>,
}

thread_local! {
    /// The plugins that run. The host is written for several threads and wants to hold only what can go from one to another, but the Market Analyzer
    /// shares its parts in a way that cannot. A worker has one thread, so the plugins stay here and the host gets their number.
    static RUNNING: RefCell<Running> = RefCell::default();
}

/// A plugin's number. When it is dropped, so is the plugin with all that it holds.
struct Here(usize);

impl Speaks for Here {
    fn receive(&mut self, message: &Json) -> Result<Vec<Json>, String> {
        // It is taken out while it works, so that nothing is borrowed meanwhile
        let mut plugin = RUNNING.with_borrow_mut(|running| running.plugins.remove(&self.0)).ok_or("the plugin runs on another thread")?;
        let sent = plugin.receive(message);
        RUNNING.with_borrow_mut(|running| running.plugins.insert(self.0, plugin));
        sent
    }

    fn broke(&self) -> Vec<String> {
        RUNNING.with_borrow(|running| running.plugins.get(&self.0).map(|plugin| plugin.broke()).unwrap_or_default())
    }
}

impl Drop for Here {
    fn drop(&mut self) {
        // The plugin itself is dropped after the borrow. Nothing is left to do once the thread itself is ending
        let plugin = RUNNING.try_with(|running| running.try_borrow_mut().ok().and_then(|mut running| running.plugins.remove(&self.0)));
        drop(plugin);
    }
}

fn kept(plugin: Box<dyn Answers>) -> Box<dyn Speaks> {
    Box::new(Here(RUNNING.with_borrow_mut(|running| {
        running.last += 1;
        running.plugins.insert(running.last, plugin);
        running.last
    })))
}

/// The clocks that some plugins are given when they are made.
pub struct Clocks {
    /// The date and time now with its zone, to the second.
    pub date: Arc<dyn Fn() -> String + Send + Sync>,
    /// Seconds since 1970.
    pub seconds: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Whether LeafPeek runs in a web page, which some plugins say otherwise.
    pub web_page: bool,
}

/// Starts the plugin of this name. None for one that is not in this program.
pub fn made(name: &str, around: Around, clocks: &Clocks) -> Option<Box<dyn Speaks>> {
    Some(match name {
        "debugger" => kept(Box::new(Runner::new(debugger::Debugger::default(), around))),
        "market_analyzer" => {
            let clock = clocks.seconds.clone();
            kept(Box::new(Runner::new(market::analyzer::Analyzer::new(Rc::new(move || clock())), around)))
        }
        "progression_tracker" => kept(Box::new(Runner::new(tracker::Progression::new(tracker::Outside { date: clocks.date.clone(), web_page: clocks.web_page }), around))),
        // Its first request's number is of its own in each run: the milliseconds since 1970
        #[cfg(feature = "development")]
        "development" => kept(Box::new(Runner::new(development::Development::new(((clocks.seconds)() * 1000.0) as i64), around))),
        _ => return None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn where_a_plugin_broke_reaches_the_host() {
        let clocks = Clocks { date: Arc::new(String::new), seconds: Arc::new(|| 0.0), web_page: true };
        let mut plugin = made("debugger", Around::for_tests(), &clocks);
        let plugin = plugin.as_mut().map(|plugin| (plugin.receive(&Json::Null).is_err(), plugin.broke()));
        assert!(matches!(&plugin, Some((true, places)) if matches!(places.as_slice(), [one] if one.starts_with("plugin/src/runner.rs:"))), "{plugin:?}");
    }

    struct Nowhere;

    impl host::given::CoreLog for Nowhere {
        fn take(&self, _: host::given::Line) {}
    }

    /// As from a server that answers with its first page where a file is missing.
    #[test]
    fn a_page_in_the_place_of_an_own_plugin_s_file_is_told_and_a_stranger_s_is_only_left_out() {
        let log: Log = Arc::new(Nowhere);
        let page = "<!doctype html>\n<title>A site</title>\n";
        assert!(with_files(&[page], &[0], &log).is_err_and(|why| why.contains("holds no plugin")));
        assert!(with_files(&[page], &[], &log).is_ok_and(|found| found.all.len() == MANIFESTS.len() && found.numbers.is_empty()));
    }

    /// As in LeafPeek on a computer: they may ask for every picture. What a label belongs to anybody's plugin may say.
    #[test]
    fn the_plugins_of_a_page_are_leafpeek_s_own() -> Result<(), String> {
        let log: Log = Arc::new(Nowhere);
        let found = manifests(&log)?;
        assert_eq!(found.iter().map(|one| one.name.as_str()).collect::<Vec<_>>(), MANIFESTS.map(|(name, _)| name));
        assert!(found.iter().all(|one| one.own));
        assert!(found.iter().any(|one| one.name == "debugger" && one.every_picture()));
        let label =
            br#"{"type": "draw", "panel": [], "shapes": [{"shape": "label", "x": 5, "y": 6, "text": "+5%", "follows": {"panel": "player_shop", "row": 1, "read_at": 9.5}}]}"#;
        let taken = |manifest: &Manifest| {
            let intake = host::plugins::Intake::new(manifest, Arc::new(|_| ()), None, log.clone(), Arc::new(|| 0.0));
            intake.read_line(label);
            intake.check_once(true);
            (intake.drawing().shapes.len(), intake.refused())
        };
        for manifest in found {
            assert_eq!(taken(&manifest), (1, String::new()), "{}", manifest.name);
            // The same plugin.yaml in somebody else's folder
            assert_eq!(taken(&Manifest { own: false, ..manifest }), (1, String::new()));
        }
        Ok(())
    }
}
