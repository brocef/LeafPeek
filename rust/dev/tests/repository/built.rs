//! The local web app that the program holds, the reader's worker, and what runs a plugin's file in Node are built from their sources as they are now. Asked without Node, so that who never
//! installs it cannot break them unseen. Follows `tests/test_built_app.py` and `tests/test_built_worker.py`; `web/local-app/scripts/inputs.mjs` lists the same files.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use python::sha256;
use types::Json;

use crate::{Folder, read, top, tracked};

const RULES: &str = "web/local-app/built-from-rules.json";
const APP: &str = "leafpeek/host/web/app";
const RECORD: &str = "built-from.json";
/// Raising it is a decision of its own.
const MOST_BYTES: u64 = 600 * 1024;

struct Rules(Json);

impl Rules {
    fn of(root: &Path) -> Self {
        Self(Json::parse(&read(&root.join(RULES))).unwrap())
    }

    fn list(&self, name: &str) -> Vec<&str> {
        self.0.get(name).and_then(Json::list).unwrap_or_else(|| panic!("{RULES} has no {name}")).iter().filter_map(Json::text).collect()
    }

    fn leave_out(&self, path: &str) -> bool {
        let (folders, name) = path.rsplit_once('/').unwrap_or(("", path));
        self.list("left_out_folders").iter().any(|folder| path == *folder || path.strip_prefix(folder).is_some_and(|rest| rest.starts_with('/')))
            || folders.split('/').any(|part| self.list("left_out_folder_names").contains(&part))
            || self.list("left_out_file_names").contains(&name)
    }

    /// A file's checksum. In a text every end of a line is Git's own.
    fn checksum(&self, path: &Path) -> String {
        let data = std::fs::read(path).unwrap_or_else(|error| panic!("{}: {error}", path.display()));
        if !self.list("text_extensions").contains(&ending(&path.to_string_lossy()).as_str()) {
            return sha256::of(&data);
        }
        let mut plain = data.clone();
        plain.clear();
        for (at, byte) in data.iter().enumerate() {
            if *byte != b'\r' || data.get(at + 1) != Some(&b'\n') {
                plain.push(*byte);
            }
        }
        sha256::of(&plain)
    }
}

fn ending(path: &str) -> String {
    let name = path.rsplit(['/', '\\']).next().unwrap_or_default();
    name.rfind('.').filter(|&at| at > 0).and_then(|at| name.get(at..)).unwrap_or_default().to_lowercase()
}

fn below(folder: &Path, before: &str, found: &mut Vec<String>) {
    for entry in std::fs::read_dir(folder).unwrap_or_else(|error| panic!("{}: {error}", folder.display())).flatten() {
        let name = format!("{before}{}", entry.file_name().to_string_lossy());
        if entry.path().is_dir() {
            below(&entry.path(), &format!("{name}/"), found);
        } else if !["DS_Store", "Thumbs.db"].iter().any(|own| name.ends_with(own)) {
            found.push(name); // the two are what Finder and Explorer leave in a folder that they show
        }
    }
}

fn differences(root: &Path) -> Vec<String> {
    let rules = Rules::of(root);
    let record = Json::parse(&read(&root.join(APP).join(RECORD))).unwrap();
    let asked = [rules.list("input_folders"), rules.list("input_files")].concat();
    let inputs: Vec<String> = tracked(root, &asked).into_iter().filter(|path| !rules.leave_out(path) && root.join(path).is_file()).collect();
    let known = [rules.list("text_extensions"), rules.list("binary_extensions")].concat();
    let unknown = inputs.iter().filter(|path| !known.contains(&ending(path).as_str()));
    let mut found: Vec<String> = unknown.map(|path| format!("{path} is of a kind that the build does not know: add its ending to {RULES}")).collect();
    if record.get("rules").and_then(Json::text) != Some(&rules.checksum(&root.join(RULES))) {
        found.push(format!("{RULES} changed"));
    }
    let mut outputs = Vec::new();
    below(&root.join(APP), "", &mut outputs);
    outputs.retain(|path| path != RECORD);
    for (kind, folder, files) in [("inputs", root.to_owned(), inputs), ("outputs", root.join(APP), outputs)] {
        let now: BTreeMap<String, String> = files.into_iter().map(|path| (path.clone(), rules.checksum(&folder.join(path)))).collect();
        let then = record.get(kind).and_then(Json::object).unwrap_or_else(|| panic!("{RECORD} has no {kind}"));
        let then: BTreeMap<String, String> = then.iter().map(|(path, checksum)| (path.to_owned(), checksum.text().unwrap_or_default().to_owned())).collect();
        let names: BTreeSet<&String> = now.keys().chain(then.keys()).collect();
        found.extend(names.into_iter().filter(|name| now.get(*name) != then.get(*name)).map(|name| format!("{kind}: {name}")));
    }
    found
}

#[test]
fn the_app_that_the_program_holds_is_current_and_small() {
    let found = differences(&top());
    assert!(found.is_empty(), "run npm run build:app, since these differ: {found:?}");
    let mut files = Vec::new();
    below(&top().join(APP), "", &mut files);
    let size: u64 = files.iter().map(|name| top().join(APP).join(name).metadata().unwrap().len()).sum();
    assert!(0 < size && size <= MOST_BYTES, "the built app has {size} bytes, more than {MOST_BYTES}");
}

#[test]
fn a_build_older_than_its_sources_is_found() {
    let copy = Folder::with_git("built");
    let rules = r#"{"input_folders": ["web"], "input_files": ["package.json"], "left_out_folder_names": ["node_modules"], "left_out_folders": ["web/look"],
        "left_out_file_names": [".DS_Store"], "text_extensions": [".ts", ".json"], "binary_extensions": [".png"]}"#;
    let sum = |text: &str| sha256::of(text.as_bytes());
    copy.write(RULES, rules);
    let record = format!(
        r#"{{"rules": "{}", "inputs": {{"web/a.ts": "{}", "web/local-app/built-from-rules.json": "{}", "package.json": "{}"}}, "outputs": {{"index.html": "{}"}}}}"#,
        sum(rules),
        sum("a\n"),
        sum(rules),
        sum("{}"),
        sum("page")
    );
    let reset = || {
        copy.write(&format!("{APP}/{RECORD}"), &record);
        copy.write("web/a.ts", "a\n");
        copy.write("package.json", "{}");
        copy.write(&format!("{APP}/index.html"), "page");
        copy.add(".");
    };
    reset();
    assert_eq!(differences(&copy.0), Vec::<String>::new());
    copy.write("web/a.ts", "a\r\n");
    copy.write("web/look/b.ts", "left out");
    copy.write("web/node_modules/c.ts", "left out");
    copy.add(".");
    copy.write("web/scratch.ts", "not tracked");
    copy.write(&format!("{APP}/.DS_Store"), "Finder's");
    assert_eq!(differences(&copy.0), Vec::<String>::new());
    let faults: [(&str, &str, &str); 5] = [
        ("web/a.ts", "b\n", "inputs: web/a.ts"),
        ("web/new.ts", "", "inputs: web/new.ts"),
        ("web/notes.xyz", "", "web/notes.xyz is of a kind"),
        ("leafpeek/host/web/app/index.html", "other", "outputs: index.html"),
        ("leafpeek/host/web/app/added.js", "", "outputs: added.js"),
    ];
    for (path, text, expected) in faults {
        reset();
        copy.write(path, text);
        copy.add(path);
        let found = differences(&copy.0);
        assert!(found.iter().any(|found| found.starts_with(expected)), "{path}: {found:?}");
        std::fs::remove_file(copy.0.join(path)).unwrap();
    }
    reset();
    std::fs::remove_file(copy.0.join("web/a.ts")).unwrap();
    assert!(differences(&copy.0).contains(&"inputs: web/a.ts".to_owned()));
}

const ITSELF: &str = "the rest of this file";

/// The sources that a built file names at its beginning and that are others now. Its lines there are `// <checksum> <path>`. A line there that is no comment is told too: no checksum counts it. Only a plugin's manifest may stand before them,
/// and that is compared with its source elsewhere.
fn changed(built: &str, source: impl Fn(&str) -> String) -> Vec<String> {
    let named = |line: &str| {
        let (checksum, name) = line.strip_prefix("// ")?.split_once(' ')?;
        (checksum.len() == 64 && checksum.bytes().all(|byte| byte.is_ascii_hexdigit())).then(|| (checksum.to_owned(), name.to_owned()))
    };
    let told: Vec<(String, String)> = built.lines().filter_map(named).collect();
    assert!(told.iter().any(|(_, name)| name == ITSELF), "the file does not say what it is built from");
    let (head, rest) = built.split_once(&format!(" {ITSELF}\n")).unwrap_or((built, ""));
    let head = head.strip_prefix("/* leafpeek-plugin\n").and_then(|its| its.split_once("*/\n")).map_or(head, |(_, head)| head);
    // For JavaScript a line ends at each of these
    let code = head.split(['\n', '\r', '\u{2028}', '\u{2029}']).filter(|line| !line.starts_with("// ")).map(|line| format!("no comment in its head: {line}"));
    let differs = |(checksum, name): &(String, String)| *checksum != sha256::of(if name == ITSELF { rest.to_owned() } else { source(name) }.as_bytes());
    code.chain(told.iter().filter(|one| differs(one)).map(|(_, name)| name.clone())).collect()
}

#[test]
fn a_line_that_somebody_put_into_the_head_of_a_built_file_is_found() {
    let sum = |text: &str| sha256::of(text.as_bytes());
    let built = |line: &str| format!("// what it is\n{line}// {} a.ts\n// {} {ITSELF}\ncode();\n", sum("a"), sum("code();\n"));
    let of = |built: &str| changed(built, |_| "a".to_owned());
    let manifest = "/* leafpeek-plugin\nname: a\n*/\n";
    for before in ["", manifest] {
        assert_eq!(of(&format!("{before}{}", built(""))), Vec::<String>::new());
        assert_eq!(of(&format!("{before}{}", built("fetch(\"/\");\n"))), ["no comment in its head: fetch(\"/\");"]);
        assert_eq!(of(&format!("{before}{}", built("// x\u{2028}fetch();\n"))), ["no comment in its head: fetch();"]);
    }
    assert_eq!(of(&format!("x();\n{manifest}{}", built(""))).first().map(String::as_str), Some("no comment in its head: x();"));
}

fn source(name: &str) -> String {
    std::fs::read_to_string(top().join(name)).unwrap_or_default().replace("\r\n", "\n")
}

#[test]
fn what_runs_a_plugin_in_node_is_built_from_its_sources() {
    let built = source("web/plugin-kit/built/node.mjs");
    assert_eq!(changed(&built, source), Vec::<String>::new(), "run npm run build:kit");
    for name in ["web/plugin-kit/vite.node.config.ts", "web/plugin-kit/src/node.ts", "web/plugin-kit/src/kit.ts", "web/library/src/read/formats.ts"] {
        assert!(built.contains(&format!(" {name}\n")), "{name}");
        assert_eq!(changed(&built, |path| source(path) + if path == name { "//" } else { "" }), [name]);
    }
    assert_eq!(changed(&format!("{built}\n"), source), [ITSELF]);
}

#[test]
fn the_reader_s_worker_is_built_from_its_sources_and_loads_only_what_lies_beside_it() {
    is_the_worker(&source("web/library/reader/worker.js"), "web/library/src/reader/worker.ts");
    is_the_worker(&source("web/library/reader-development/worker.js"), "web/local-app/reader/development/results.ts");
}

/// `own`: a source that this one alone has.
fn is_the_worker(built: &str, own: &str) {
    assert_eq!(changed(built, source), Vec::<String>::new(), "run npm run build:app, which builds the workers first");
    for name in [own, "web/library/src/reader/work.ts", "web/library/src/share/newest.ts", "web/local-app/reader/worker.config.ts"] {
        assert!(built.contains(&format!(" {name}\n")), "{name}");
        assert_eq!(changed(built, |path| source(path) + if path == name { "//" } else { "" }), [name]);
    }
    assert_eq!(changed(&format!("{built}\n"), source), [ITSELF]);
    for word in ["http://", "https://", "WebSocket", "XMLHttpRequest", "sendBeacon", "eval(", "new Function("] {
        assert!(!built.contains(word), "the worker names {word}");
    }
    assert!(!built.lines().any(|line| line.trim_start().starts_with("export ") || line.trim_start().starts_with("import ")));
}

/// The scripts by which a plugin runs shut in a web page.
#[test]
fn a_plugin_s_frame_its_guard_the_kit_and_its_database_are_built_from_their_sources_and_load_nothing() {
    let scripts = [("database", "database-script.ts"), ("frame", "frame.ts"), ("guard", "guard.ts"), ("kit", "worker.ts")];
    let names = tracked(&top(), &["web/plugin-kit/built"]);
    let there: Vec<&str> = names.iter().filter_map(|path| path.strip_prefix("web/plugin-kit/built/plugin-")?.strip_suffix(".js")).collect();
    assert_eq!(there, scripts.map(|(name, _)| name), "a script that is not looked at here could be out of date unnoticed");
    for (name, of) in scripts {
        let built = source(&format!("web/plugin-kit/built/plugin-{name}.js"));
        assert_eq!(changed(&built, source), Vec::<String>::new(), "run npm run build:app, which builds plugin-{name}.js too");
        for its in [&format!("web/plugin-kit/src/shut-in/{of}"), "web/plugin-kit/scripts/shut-in.mjs", "tools/made-of.mjs"] {
            assert_eq!(changed(&built, |path| source(path) + if path == its { "//" } else { "" }), [its.to_owned()]);
        }
        for word in ["http://", "https://", "fetch(", "WebSocket", "XMLHttpRequest", "importScripts", "RTCPeerConnection", "eval(", "new Function("] {
            assert!(!built.contains(word), "plugin-{name}.js names {word}");
        }
    }
}

/// LeafPeek's own plugins: each folder below `plugins/` with a manifest has its one file in `plugins/built/`, and nothing else lies there.
#[test]
fn leafpeek_s_own_plugins_are_built_from_their_sources_and_their_manifests() {
    let names = tracked(&top(), &["plugins"]);
    let plugins: BTreeSet<&str> = names.iter().filter_map(|path| path.strip_prefix("plugins/")?.strip_suffix("/plugin.yaml")).collect();
    let built: BTreeSet<&str> = names.iter().filter_map(|path| path.strip_prefix("plugins/built/")?.strip_suffix(".js")).collect();
    assert!(plugins.contains("party_quester"));
    assert_eq!(plugins, built, "run npm run build:plugins, and add what it writes");
    for name in plugins {
        let file = source(&format!("plugins/built/{name}.js"));
        let begins = |manifest: &str| file.starts_with(&format!("/* leafpeek-plugin\n{manifest}*/\n// "));
        let manifest = source(&format!("plugins/{name}/plugin.yaml"));
        assert!(begins(&manifest), "run npm run build:plugins: {name} has another manifest now");
        assert!(!begins(&format!("{manifest}on: false\n")));
        assert_eq!(changed(&file, source), Vec::<String>::new(), "run npm run build:plugins");
        let own = format!("plugins/{name}/");
        for path in names.iter().filter(|path| path.starts_with(&own) && path.ends_with(".ts")) {
            assert!(file.contains(&format!(" {path}\n")), "{path} is not in the built file: take it out, or run npm run build:plugins");
        }
        for its in [&format!("{own}index.ts"), "plugins/tsconfig.json", "plugins/scripts/build.mjs", "tools/made-of.mjs"] {
            assert_eq!(changed(&file, |path| source(path) + if path == its { "//" } else { "" }), [its.to_owned()]);
        }
        assert_eq!(changed(&format!("{file}\n"), source), [ITSELF]);
    }
}
