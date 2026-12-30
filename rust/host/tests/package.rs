//! Plugins that are one file in JavaScript, among the folders of the others: which are found, and why the log says that one is not.
//! What a manifest may say is held against the kit's own answers beside the code (`src/plugins/package.rs`).

use std::io;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Level, Line, Log};
use leafpeek_host::plugins::{Manifest, find};

mod hooked;
use hooked::{Hook, Hooked};

type Tried = Result<(), Box<dyn std::error::Error>>;

#[derive(Default)]
struct Told(Mutex<Vec<Line>>);

impl CoreLog for Told {
    fn take(&self, line: Line) {
        self.0.lock().unwrap_or_else(PoisonError::into_inner).push(line);
    }
}

fn plugin(name: &str, more: &str) -> Vec<u8> {
    format!("/* leafpeek-plugin\nname: {name}\ntitle: The Title\nversion: 1.2.3\nkit: 1\nreads: []\n{more}*/\nexport default () => {{}};\n").into_bytes()
}

/// What is found in `/first` and `/second` with these files, and the errors in the log, with `/` between folders on every system. This one cannot be read.
fn found(content: &[(&str, Vec<u8>)], refused: &'static str) -> Result<(Vec<Manifest>, Vec<String>), Box<dyn std::error::Error>> {
    let files = Arc::new(Memory::new(|| 0.0));
    for (path, content) in content {
        files.make_folders(Path::new(path).parent().ok_or("no folder")?)?;
        files.write(Path::new(path), content)?;
    }
    let hook: Hook = Box::new(move |what, path| if (what, path) == ("read", Path::new(refused)) { Err(io::ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    let told = Arc::new(Told::default());
    let log: Log = told.clone();
    let found = find(&Hooked { files, hook }, &[PathBuf::from("/first"), PathBuf::from("/second")], Path::new("python"), &log);
    let told = std::mem::take(&mut *told.0.lock().unwrap_or_else(PoisonError::into_inner));
    assert!(told.iter().all(|line| line.level == Level::Error), "{:?}", told.iter().map(|line| &line.text).collect::<Vec<_>>());
    Ok((found, told.into_iter().map(|line| line.text.replace('\\', "/")).collect()))
}

#[test]
fn a_file_is_found_beside_folders_and_is_called_what_its_manifest_says() -> Tried {
    let file = plugin("mine", "events: [exp_received, died]\ntables: [items]\n");
    let yaml = b"title: Two\ncommand: [x]\n".to_vec();
    let others = ["/first/notes.txt", "/first/._some.js", "/first/some.mjs", "/first/folder.js/inside.txt"].map(|path| (path, b"no plugin".to_vec()));
    let (found, told) = found(&[&[("/first/any Name.js", file), ("/first/two/plugin.yaml", yaml)], others.as_slice()].concat(), "")?;
    assert_eq!(told, Vec::<String>::new());
    let [mine, two] = found.as_slice() else { return Err(format!("{} found", found.len()).into()) };
    assert_eq!([&mine.name, &mine.title, &two.name], ["mine", "The Title", "two"]);
    let package = mine.package.as_ref().ok_or("no package")?;
    assert_eq!((package.version.as_str(), package.tables.as_slice()), ("1.2.3", ["items".to_owned()].as_slice()));
    assert!(two.package.is_none());
    // It named no panel, and gets the ones that its events are told from
    assert!(mine.names.as_ref().is_some_and(|names| names.is_empty()) && mine.reads.as_ref().is_some_and(|reads| !reads.is_empty()), "{:?}", mine.reads);
    Ok(())
}

#[test]
fn a_file_that_cannot_be_used_is_told_with_its_reason() -> Tried {
    let long = |more: usize| {
        let mut file = plugin("long", "");
        file.resize(2_000_000 + more, b' ');
        file
    };
    let no_name = b"/* leafpeek-plugin\ntitle: A\nversion: 1.0.0\nkit: 1\nreads: []\n*/".to_vec();
    for (file, why) in [
        (no_name, "the manifest: "),
        (plugin("mine", "colour: red\n"), "the manifest: "),
        (b"export default () => {};".to_vec(), "the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin"),
        (Vec::new(), "the plugin's file does not begin with a manifest: "),
        (long(1), "the plugin's file has more than 2 MB"),
    ] {
        let (found, told) = found(&[("/first/a.js", file), ("/first/b.js", plugin("b", ""))], "")?;
        assert_eq!(found.iter().map(|one| one.name.as_str()).collect::<Vec<_>>(), ["b"]);
        assert!(matches!(told.as_slice(), [text] if text.starts_with(&format!("the plugin in /first/a.js cannot be used: {why}"))), "{told:?}");
    }
    let (longest, told) = found(&[("/first/a.js", long(0))], "")?;
    assert_eq!((longest.len(), told), (1, Vec::new()));
    let (none, told) = found(&[("/first/a.js", plugin("a", ""))], "/first/a.js")?;
    assert!(none.is_empty() && matches!(told.as_slice(), [text] if text.starts_with("the plugin in /first/a.js cannot be used: ")), "{told:?}");
    Ok(())
}

#[test]
fn of_two_with_one_name_the_first_is_taken_and_the_other_is_told() -> Tried {
    let yaml = b"title: Two\ncommand: [x]\n".to_vec();
    for (first, second) in [
        (("/first/a.js", plugin("same", "")), ("/first/b.js", plugin("same", ""))),
        (("/first/a.js", plugin("same", "")), ("/second/same/plugin.yaml", yaml.clone())),
        (("/first/same/plugin.yaml", yaml.clone()), ("/second/a.js", plugin("same", ""))),
    ] {
        let place = |path: &str| path.trim_end_matches("/plugin.yaml").to_owned();
        let (kept, left) = (place(first.0), place(second.0));
        let is_file = first.0.ends_with(".js");
        let (found, told) = found(&[first, second], "")?;
        assert_eq!(found.iter().map(|one| one.package.is_some()).collect::<Vec<_>>(), [is_file]);
        assert_eq!(told, [format!("the plugin in {left} is not started: the one in {kept} has the same name, same")]);
    }
    Ok(())
}
