//! Plugins that are one file in JavaScript, for who writes one: LeafPeek starts each with the developer's own Node and the kit's program for it, `web/plugin-kit/built/node.mjs`.
//! That program, and the game's tables, lie in the copy of the repository from which this LeafPeek was built.

use std::ffi::{OsStr, OsString};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Once, OnceLock};
use std::time::Duration;

use host::plugins::{Manifest, Package, room};
use host::settings;
use system::{CommandLine, Input, Output, Processes, Program, System};
use telling::logs::shown;
use types::{Json, Object};

use crate::around::Around;
use crate::task_folders;

/// The first version of Node that has all that the kit's program uses, and with which it is tested.
const LEAST: u32 = 24;
/// How long Node may take to say its version.
const PATIENCE: Duration = Duration::from_secs(10);

/// What starts such a plugin.
struct Found {
    node: PathBuf,
    /// The kit's program.
    kit: PathBuf,
    /// The folder with the game's tables.
    tables: PathBuf,
}

/// Looks for Node when the first plugin needs it, and once for as long as LeafPeek runs. A thread of its own does so, since a Node can take long to say its version, and
/// LeafPeek's start waits for nobody's.
pub struct WithNode {
    places: Arc<Places>,
    asked: Once,
    found: Arc<OnceLock<Result<Found, String>>>,
}

/// Where it is looked for, and with what.
struct Places {
    program: PathBuf,
    home: PathBuf,
    folders: OsString,
    system: System,
    environment: Vec<(OsString, OsString)>,
    processes: Arc<dyn Processes>,
}

/// The folders in which a system looks for programs, as the environment has them. Windows calls the variable `Path`, and any other spelling is the same there.
fn folders(environment: &[(OsString, OsString)], system: System) -> OsString {
    let is_path = |name: &OsStr| name == "PATH" || system == System::Windows && name.eq_ignore_ascii_case("PATH");
    environment.iter().find(|(name, _)| is_path(name)).map(|(_, value)| value.clone()).unwrap_or_default()
}

/// The number before the first point of what `node --version` prints, such as `v24.1.0`.
fn major(version: &str) -> Option<u32> {
    version.trim().strip_prefix('v')?.split('.').next()?.parse().ok()
}

impl WithNode {
    pub fn new(around: &Around) -> Self {
        let places = Places {
            program: around.program.clone(),
            home: around.home.clone(),
            folders: folders(&around.environment, around.system),
            system: around.system,
            environment: around.environment.clone(),
            processes: around.processes.clone(),
        };
        Self { places: Arc::new(places), asked: Once::new(), found: Arc::default() }
    }

    /// None until it is known.
    fn found(&self) -> Option<&Result<Found, String>> {
        self.asked.call_once(|| {
            let (places, found) = (self.places.clone(), self.found.clone());
            let look = move || _ = found.set(places.look());
            if std::thread::Builder::new().name("leafpeek node".to_owned()).spawn(look).is_err() {
                _ = self.found.set(self.places.look());
            }
        });
        self.found.get()
    }

    /// Whether it is known how this plugin is started, or that it cannot be.
    pub fn ready(&self, manifest: &Manifest) -> bool {
        manifest.package.is_none() || self.found().is_some()
    }

    /// Why this plugin cannot run here; None too while that is not known.
    pub fn barred(&self, manifest: &Manifest) -> Option<String> {
        manifest.package.as_ref().and_then(|_| self.found()?.as_ref().err().cloned())
    }

    /// The words that start this plugin; None for one that is no such file.
    pub fn command(&self, manifest: &Manifest) -> Result<Option<Vec<OsString>>, String> {
        let Some(package) = &manifest.package else { return Ok(None) };
        let Found { node, kit, tables } = self.found().ok_or("Node has not said its version yet")?.as_ref().map_err(Clone::clone)?;
        Ok(Some(vec![node.into(), kit.into(), Json::from(given(manifest, package, tables)).written().into()]))
    }
}

/// What the kit's program is told of this plugin.
fn given(manifest: &Manifest, package: &Package, tables: &Path) -> Object {
    let list = |names: &mut dyn Iterator<Item = &str>| Json::from(names.map(Json::from).collect::<Vec<_>>());
    let settings = settings::declarations(&manifest.settings.0, manifest.settings.1, &manifest.name, false).0;
    Object::new()
        .with("file", manifest.folder.to_string_lossy().into_owned())
        .with("events", list(&mut manifest.events.iter().map(String::as_str)))
        .with("reads", list(&mut manifest.names.iter().flatten().map(String::as_str)))
        .with("local_settings", list(&mut settings.iter().filter(|setting| setting.local).map(|setting| setting.name.as_str())))
        .with("room_for_databases", manifest.own.then(|| room::Row::Databases.most().bytes as i64))
        .with("database", package.database)
        .with("tables", list(&mut package.tables.iter().map(String::as_str)))
        .with("tables_folder", tables.to_string_lossy().into_owned())
        .with("manifest", package.checksum.clone())
        .with("leafpeek", f64::from(std::process::id())) // by it the program notices that LeafPeek is gone
}

impl Places {
    fn look(&self) -> Result<Found, String> {
        let top = task_folders::of_the_copy_with(&self.program).and_then(|tasks| tasks.parent().map(Path::to_path_buf));
        let (kit, tables) = top.map(|top| (top.join("web/plugin-kit/built/node.mjs"), top.join("leafpeek/tables"))).unwrap_or_default();
        if !kit.is_file() {
            return Err("it is written with the plugin kit, and only a LeafPeek that was built in a copy of its repository, and lies there, can start such a plugin".to_owned());
        }
        let name = if self.system == System::Windows { "node.exe" } else { "node" };
        // One that is too old may stand before a newer one. The first is named, as it is the one that the word `node` starts
        let mut first = None;
        for node in std::env::split_paths(&self.folders).filter(|folder| folder.is_absolute()).map(|folder| folder.join(name)).filter(|path| path.is_file()) {
            let version = self.version(&node);
            if version.as_deref().and_then(major).is_some_and(|major| major >= LEAST) {
                return Ok(Found { node, kit, tables });
            }
            first.get_or_insert((node, version));
        }
        let (node, version) = first.ok_or_else(|| format!("it needs Node {LEAST}, and no folder of PATH has a Node. Install it and start LeafPeek again"))?;
        let version = version.as_deref().map(str::trim).filter(|version| major(version).is_some()).unwrap_or("one that does not say its version");
        Err(format!("it needs Node {LEAST}, and the one found, {}, is {version}. Start LeafPeek again with a newer one", shown(&node, Some(&self.home))))
    }

    /// What it prints as its version; None when it cannot be started or takes too long.
    fn version(&self, node: &Path) -> Option<String> {
        let command = CommandLine::words([node.as_os_str(), OsStr::new("--version")]);
        let environment = Some(self.environment.clone());
        let child = self.processes.start(Program { environment, input: Input::Nothing, output: Output::Pipe, errors: Output::Nothing, ..Program::new(command) }).ok()?;
        let output = child.take_output();
        let ended = child.wait(PATIENCE).ok().flatten();
        _ = child.end_all(); // what it may have started holds the output open
        let mut said = String::new();
        output.filter(|_| ended == Some(0))?.take(100).read_to_string(&mut said).ok()?;
        Some(said)
    }
}

#[cfg(test)]
mod tests {
    #![allow(clippy::expect_used)]

    use host::plugins::of_file;

    use super::*;

    #[test]
    fn the_folders_of_programs_are_found_by_the_name_that_each_system_has() {
        let environment = [("Other".into(), "x".into()), ("Path".into(), "C:\\Program Files\\nodejs".into())];
        assert_eq!(folders(&environment, System::Windows), "C:\\Program Files\\nodejs");
        assert_eq!(folders(&environment, System::Mac), "");
        assert_eq!(folders(&[("PATH".into(), "/a b".into())], System::Mac), "/a b");
    }

    #[test]
    fn only_leafpeek_s_own_plugins_have_a_room_for_databases_beside_their_small_files() {
        let file = b"/* leafpeek-plugin\nname: keeps\ntitle: Keeps\nversion: 1.0.0\nkit: 1\nreads: []\ndatabase: true\n*/";
        let other = of_file(file, Path::new("/plugins/keeps.js")).expect("a manifest");
        let own = Manifest { own: true, ..other.clone() };
        let room = |manifest: &Manifest| given(manifest, manifest.package.as_ref().expect("a file"), Path::new("/tables")).get("room_for_databases").cloned();
        assert_eq!([room(&own), room(&other)], [Some(Json::from(180_000_000_i64)), Some(Json::Null)]);
    }

    #[test]
    fn a_version_is_read_by_its_first_number() {
        assert_eq!(["v24.22.3\n", "v9.1.0\r\n", "v100.0.0", "24.1.0", "", "v"].map(major), [Some(24), Some(9), Some(100), None, None, None]);
    }
}
