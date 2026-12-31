//! `leafpeek run` in development mode and the keeper of the developer's site: they write the same report, and only one of them collects into a data folder.
//! Whoever is killed here is a program of its own: this test program once more, with one of the two tests that are left out.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::collections::BTreeMap;
use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::Ordering;
use std::sync::mpsc::{Receiver, channel};

use commands::computer;
use common::{Folder, PATIENCE, asked, run, when};
use types::Json;

const REPORT: &str = r#"{"type": "collect", "kind": "report", "about": "hover", "readers": []}"#;

fn port_of(line: &str) -> u16 {
    line.trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap()
}

fn text<'a>(json: &'a Json, name: &str) -> &'a str {
    json.get(name).and_then(Json::text).unwrap_or_default()
}

fn names(folder: &Path) -> Vec<String> {
    let mut names: Vec<_> = std::fs::read_dir(folder).into_iter().flatten().map(|entry| entry.unwrap().file_name().into_string().unwrap()).collect();
    names.sort();
    names
}

/// The repository's task files, which `leafpeek run` in development mode takes too.
fn task_files() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tasks")
}

/// This program once more, for one test that is left out else.
fn again(test: &str, folder: &Path) -> (Child, ChildStdin, Receiver<String>) {
    let mut command = Command::new(std::env::current_exe().unwrap());
    command.args(["--exact", test, "--ignored", "--nocapture"]).env("DATA_FOLDER", folder);
    let mut child = command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().unwrap();
    let (from, (tell, lines)) = (BufReader::new(child.stdout.take().unwrap()), channel());
    std::thread::spawn(move || from.lines().map_while(Result::ok).try_for_each(|line| tell.send(line)));
    let to = child.stdin.take().unwrap();
    (child, to, lines)
}

/// What stands after the first of these words in a line that comes: the test program writes words of its own before it.
fn after(lines: &Receiver<String>, word: &str) -> String {
    loop {
        let line = lines.recv_timeout(PATIENCE).unwrap();
        if let Some(at) = line.find(word) {
            return line[at..].to_owned();
        }
    }
}

#[test]
#[ignore = "a part of the other tests here: the keeper, as a program that can be killed"]
fn is_a_keeper() {
    let Some(data) = std::env::var_os("DATA_FOLDER") else { return };
    let words = [task_files(), data.into()].map(|folder| folder.display().to_string());
    assert_eq!(keeper::run(&words, &computer::around()), 0);
}

#[test]
#[ignore = "a part of the other tests here: leafpeek run, as a program that can be killed"]
fn is_leafpeek_run() {
    let Some(data) = std::env::var_os("DATA_FOLDER") else { return };
    let run = run(Path::new(&data), &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    println!("\n{}", run.lines.recv_timeout(PATIENCE).unwrap());
    _ = std::io::stdin().read_line(&mut String::new()); // until it is killed, or whoever started it is gone
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

/// The keeper with the site's part.
struct Site {
    keeper: Child,
    to: ChildStdin,
    lines: Receiver<String>,
}

impl Site {
    fn new(folder: &Path) -> Self {
        let (keeper, to, lines) = again("is_a_keeper", folder);
        assert!(after(&lines, "{").contains("task_files"));
        Self { keeper, to, lines }
    }

    /// Answers of the keeper to a request with this picture, whose pixels are all of one grey.
    fn asks(&mut self, ask: &str, more: &str, pixels: &[u8]) -> Vec<Json> {
        let head = format!(r#"{{"ask": {ask}{more}}}"#);
        let bytes = [&(head.len() as u32).to_le_bytes(), head.as_bytes(), pixels].concat();
        writeln!(self.to, r#"{{"length": {}, "free": 50000000000}}"#, bytes.len()).unwrap();
        self.to.write_all(&bytes).unwrap();
        self.to.flush().unwrap();
        let answer = Json::parse(&after(&self.lines, "{")).unwrap();
        answer.get("answers").and_then(Json::list).unwrap_or_else(|| panic!("{}", answer.written())).to_vec()
    }

    /// Asks for a report of the made game's picture.
    fn reports(&mut self, readings: &str) -> Json {
        let more = format!(r#", "picture": {{"width": 64, "height": 48, "time": 3, "age": 0}}, "readings": {}"#, Json::from(readings).written());
        self.asks(REPORT, &more, &[128; 64 * 48 * 3]).swap_remove(0)
    }

    /// Why it collects nothing, as it tells the plugin when that starts.
    fn why_not(&mut self) -> String {
        text(&self.asks(r#"{"type": "collect", "kind": "tasks"}"#, "", &[])[0], "why").to_owned()
    }
}

/// What the Development plugin's panel shows; empty until its program has started and sent its first one.
fn panel(port: u16) -> String {
    let view = Json::parse(&asked(port, "GET /view", "").1).unwrap();
    let own = view.get("plugins").and_then(Json::list).unwrap_or_default().iter().find(|plugin| text(plugin, "name") == "development");
    own.and_then(|plugin| plugin.get("panel")).map(Json::written).unwrap_or_default()
}

/// Asks for a report as a developer does, until it is saved.
fn report(port: u16) {
    for button in ["Report", "Hover not counted"] {
        when(button, || panel(port).contains(&format!("\"{button}\"")).then_some(()));
        let click = format!(r#"{{"type": "click", "plugin": "development", "id": "{button}"}}"#);
        assert_eq!(asked(port, "POST /send", &click).0, "HTTP/1.0 204 No Content");
    }
    when("the report is not told", || panel(port).contains("values read").then_some(()));
}

fn starts_the_plugin_again(port: u16) {
    for on in ["false", "true"] {
        assert!(asked(port, "POST /send", &format!(r#"{{"type": "turn", "plugin": "development", "on": {on}}}"#)).0.contains("204"));
    }
}

/// The files of the one report there, and the line of the events, without what goes by the moment and the folder.
fn the_report(folder: &Path) -> BTreeMap<String, Vec<u8>> {
    let reports = names(&folder.join("reports"));
    assert_eq!(reports.len(), 1);
    let (name, path) = (&reports[0], folder.join("reports").join(&reports[0]));
    assert_eq!(names(&path), ["frames", "readings.json", "recording.jsonl"]);
    let read = |file: &str| std::fs::read(path.join(file)).unwrap();
    let place = Json::from(path.display().to_string()).written();
    let plain = |file: String| {
        let of = |line: &str| {
            let mut line = Json::parse(line).unwrap().object().cloned().unwrap();
            // The made game's window has the number 7; a browser tells none, and a page has a clock and a computer of its own
            for name in ["created", "os", "window"].into_iter().chain((text(&Json::from(line.clone()), "event") == "report").then_some("time")) {
                if line.get(name).is_some() {
                    line.set(name, "ITS OWN");
                }
            }
            Json::from(line).written().replace(&place, "WHERE").replace(name, "NAME").replace("pictures browser", "PICTURES")
        };
        file.lines().map(of).collect::<Vec<_>>().join("\n").replace(", PICTURES", "").replace(r#""pictures": "browser""#, r#""pictures": "exact""#).into_bytes()
    };
    let as_text = |file: Vec<u8>| String::from_utf8(file).unwrap();
    BTreeMap::from([
        ("picture".to_owned(), read("frames/000001.png")),
        ("readings".to_owned(), read("readings.json")),
        ("recording".to_owned(), plain(as_text(read("recording.jsonl")))),
        ("event".to_owned(), plain(std::fs::read_to_string(folder.join("tasks/events.jsonl")).unwrap())),
    ])
}

/// The keeper gets the readings that `leafpeek run` wrote, as the page would make them.
#[test]
fn both_write_the_same_report() {
    let (own, others) = (Folder::new(), Folder::new());
    let run = run(&own.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    report(port_of(&run.lines.recv_timeout(PATIENCE).unwrap()));
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let expected = the_report(&own.0);
    let readings = files::read_text(&expected["readings"]).unwrap();
    let mut site = Site::new(&others.0);
    let collected = site.reports(&readings);
    assert_eq!(text(&collected, "status"), "saved", "{}", collected.written());
    let found = the_report(&others.0);
    for (what, expected) in &expected {
        assert_eq!(String::from_utf8_lossy(&found[what]), String::from_utf8_lossy(expected), "{what}");
    }
    drop(site.to);
    assert!(site.keeper.wait().unwrap().success());
}

#[test]
fn while_a_keeper_collects_leafpeek_run_does_not_and_once_it_was_killed_it_does() {
    let folder = Folder::new();
    let mut site = Site::new(&folder.0);
    assert_eq!(site.why_not(), "");
    let run = run(&folder.0, &["LEAFPEEK_DEVELOPMENT=1", "run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = port_of(&run.lines.recv_timeout(PATIENCE).unwrap());
    when("the panel does not say why", || panel(port).contains("Another LeafPeek collects into this folder.").then_some(()));
    assert!(!folder.0.join("reports").exists());
    site.keeper.kill().unwrap();
    site.keeper.wait().unwrap();
    starts_the_plugin_again(port);
    report(port);
    assert_eq!(names(&folder.0.join("reports")).len(), 1);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
}

#[test]
fn while_leafpeek_run_collects_a_keeper_does_not_and_once_it_was_killed_it_does() {
    let folder = Folder::new();
    let (mut first, _to, lines) = again("is_leafpeek_run", &folder.0);
    let port = port_of(&after(&lines, "The plugins are at "));
    when("it is not collecting", || panel(port).contains("\"Report\"").then_some(()));
    let mut site = Site::new(&folder.0);
    assert!(site.why_not().starts_with("Another LeafPeek collects into this folder."));
    let collected = site.reports("{}");
    assert_eq!(text(&collected, "status"), "refused", "{}", collected.written());
    assert!(!folder.0.join("reports").exists());
    first.kill().unwrap();
    first.wait().unwrap();
    assert_eq!(site.why_not(), "");
    assert_eq!(text(&site.reports("{}"), "status"), "saved");
    drop(site.to);
    assert!(site.keeper.wait().unwrap().success());
}
