//! Folders of plugins that cannot be opened, or whose plugin.yaml cannot: the player reads in the log why a plugin is not there.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Level, Line, Log};
use leafpeek_host::plugins::find;

mod hooked;
use hooked::{Hook, Hooked};

type Tried = Result<(), Box<dyn std::error::Error>>;
/// The names of the plugins, and what the log says.
type Found = (Vec<String>, Vec<(Level, String)>);

#[derive(Default)]
struct Told(Mutex<Vec<Line>>);

impl CoreLog for Told {
    fn take(&self, line: Line) {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).push(line);
    }
}

/// The names of the plugins found in `/first` and `/second`, with one in each, when this call for this path is refused; and what the log says.
fn found(refused: (&'static str, &'static str)) -> Result<Found, Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 0.0));
    for folder in ["/first/one", "/second/two"] {
        files.make_folders(Path::new(folder))?;
        files.write(&Path::new(folder).join("plugin.yaml"), b"title: One\ncommand: [x]\n")?;
    }
    let hook: Hook = Box::new(move |what, path| if (what, path) == (refused.0, Path::new(refused.1)) { Err(io::ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    let found = find(&Hooked { files, hook }, &[PathBuf::from("/first"), PathBuf::from("/second")], Path::new("python"), &log);
    let told = std::mem::take(&mut *told.0.lock().unwrap_or_else(PoisonError::into_inner));
    Ok((found.into_iter().map(|one| one.name).collect(), told.into_iter().map(|line| (line.level, line.text)).collect()))
}

#[test]
fn a_plugin_yaml_that_cannot_be_opened_is_told() -> Tried {
    let (names, told) = found(("read", "/first/one/plugin.yaml"))?;
    assert_eq!(names, ["two"]);
    let start = "the plugin in /first/one cannot be used: PermissionError: "; // on Windows with its own mark between folders
    assert!(matches!(told.as_slice(), [(Level::Error, text)] if text.replace('\\', "/").starts_with(start)), "{told:?}");
    Ok(())
}

/// Python ends there (the epic's `spec/wanted-differences.md`).
#[test]
fn a_folder_of_plugins_that_cannot_be_opened_is_told_and_the_others_are_found() -> Tried {
    let (names, told) = found(("list", "/first"))?;
    assert_eq!(names, ["two"]);
    assert!(matches!(told.as_slice(), [(Level::Error, text)] if text.starts_with("the plugins in /first cannot be found: ")), "{told:?}");
    Ok(())
}

/// Nor does it take one in which a plugin has another name than these, or that of the core's settings.
#[test]
fn the_name_of_a_plugin_s_folder_has_1_to_40_plain_letters() -> Tried {
    let files = Memory::new(|| 0.0);
    let (longest, longer) = ("a".repeat(40), "a".repeat(41));
    let (good, wrong) = (["my-plugin_2", longest.as_str()], ["My Plugin", "my plugin", "my.plugin", "größe", longer.as_str()]);
    for name in good.iter().chain(&wrong).chain(&["core"]) {
        let folder = Path::new("/plugins").join(name);
        files.make_folders(&folder)?;
        files.write(&folder.join("plugin.yaml"), b"title: One\ncommand: [x]\n")?;
    }
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    let mut names: Vec<String> = find(&files, &[PathBuf::from("/plugins")], Path::new("python"), &log).into_iter().map(|one| one.name).collect();
    names.sort();
    assert_eq!(names, [longest.as_str(), "my-plugin_2"]);
    let told = std::mem::take(&mut *told.0.lock().unwrap_or_else(PoisonError::into_inner));
    assert!(told.iter().all(|line| line.level == Level::Error));
    let said = |what: &str| told.iter().filter(|line| line.text.contains(what)).count();
    assert_eq!(
        (said("cannot be used: ValueError: the name of its folder must be 1 to 40 of the letters a to z, digits, _ and -"), said("names the core's settings")),
        (wrong.len(), 1)
    );
    Ok(())
}

/// The overlay takes no view in which one title is empty or longer, so such a plugin would cost the others their drawings.
#[test]
fn a_title_has_1_to_40_letters() -> Tried {
    let files = Memory::new(|| 0.0);
    for (name, letters) in [("a", 0), ("b", 1), ("c", 40), ("d", 41)] {
        let folder = Path::new("/plugins").join(name);
        files.make_folders(&folder)?;
        files.write(&folder.join("plugin.yaml"), format!("title: \"{}\"\ncommand: [x]\n", "é".repeat(letters)).as_bytes())?;
    }
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    let names: Vec<String> = find(&files, &[PathBuf::from("/plugins")], Path::new("python"), &log).into_iter().map(|one| one.name).collect();
    assert_eq!(names, ["b", "c"]);
    let told = std::mem::take(&mut *told.0.lock().unwrap_or_else(PoisonError::into_inner));
    assert!(told.len() == 2 && told.iter().all(|line| line.text.contains("its title must have 1 to 40 letters")), "{:?}", told.iter().map(|line| &line.text).collect::<Vec<_>>());
    Ok(())
}
