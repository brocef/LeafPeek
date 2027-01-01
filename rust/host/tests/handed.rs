//! What a page hands a plugin to show may be of other people: it reaches the plugin and is written nowhere. Follows `tests/test_handed.py`; what is refused, and
//! that a plugin which does not run gets nothing, is in the book `host-loop.jsonl`.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, PoisonError};

use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Line, Log};
use leafpeek_host::in_browser::{BrowserReader, Within};
use leafpeek_host::plugins::find;
use plugin::{Around, Drawn, Failure, Given, Kit, Plugin, Row, Runner, protocol};
use telling::logs::Moment;
use types::Json;

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Shows what it is handed, and fails for one word after it took it.
#[derive(Default)]
struct Shows(Vec<String>);

impl Plugin for Shows {
    type Action = ();

    fn act(&mut self, (): (), _: Given, _: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    fn handed(&mut self, data: &Json, _: &mut Kit) -> Result<(), Failure> {
        self.0.push(data.written());
        if data.text() == Some("break") { Err(Failure::new("ValueError", "why")) } else { Ok(()) }
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        let last: String = self.0.last().map_or("nothing", String::as_str).chars().take(200).collect();
        Ok(vec![Row::text(last).into(), Row::text(format!("{} times", self.0.len())).into()])
    }
}

/// Has no function for what it is handed.
struct TakesNothing;

impl Plugin for TakesNothing {
    type Action = ();

    fn act(&mut self, (): (), _: Given, _: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        Ok(vec![Row::text("as before").into()])
    }
}

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

struct Page {
    reader: BrowserReader,
    console: Arc<Mutex<Vec<String>>>,
    /// The last view: the reader tells it only when it changed.
    view: Json,
}

/// The view in what the reader tells of a step, where it changed: JSON as a text within JSON.
fn news(told: &str) -> Result<Option<Json>, String> {
    Json::parse(told)?.get("view").and_then(Json::text).map(Json::parse).transpose()
}

impl Page {
    fn new() -> Result<Self, Box<dyn std::error::Error>> {
        let files = Arc::new(Memory::new(|| 0.0));
        for name in ["shows", "takes_nothing"] {
            let folder = Path::new("/plugins").join(name);
            files.make_folders(&folder)?;
            files.write(&folder.join("plugin.yaml"), format!("title: {name}\ncommand: [python, main.py]\nevents: []\n").as_bytes())?;
        }
        let nobody: Log = Arc::new(Nobody);
        let console: Arc<Mutex<Vec<String>>> = Arc::default();
        let lines = console.clone();
        let reader = BrowserReader::new(Within {
            folder: PathBuf::from("/data"),
            files: files.clone(),
            room: None,
            loaded: None,
            manifests: find(files.as_ref(), &[PathBuf::from("/plugins")], Path::new("python"), &nobody),
            makes: Box::new(|manifest, around: Around| {
                Some(if manifest.name == "shows" { Box::new(Runner::new(Shows::default(), around)) } else { Box::new(Runner::new(TakesNothing, around)) })
            }),
            outside: None,
            console: Arc::new(move |_, line| lines.lock().unwrap_or_else(PoisonError::into_inner).push(line.to_owned())),
            showable: Box::new(|_, _| Ok(None)),
            clock: Arc::new(|| 1000.0),
            now: Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }),
            version: "0".to_owned(),
            system: "a test".to_owned(),
            checking: false,
            development: None,
        })?;
        let view = news(&reader.step()?)?.ok_or("no view")?;
        Ok(Self { reader, console, view })
    }

    fn handle(&mut self) -> Result<(), String> {
        if let Some(view) = news(&self.reader.handle()?)? {
            self.view = view;
        }
        Ok(())
    }

    /// The lines of a plugin's panel, after it was given what waits.
    fn panel(&mut self, name: &str) -> Result<Vec<String>, Box<dyn std::error::Error>> {
        self.handle()?;
        let plugins = self.view.get("plugins").and_then(Json::list).ok_or("no plugins")?;
        let shown = plugins.iter().find(|one| one.get("name").and_then(Json::text) == Some(name)).ok_or("no such plugin")?;
        let line = |part: &Json| Some(part.get("pieces")?.list()?.first()?.get("text")?.text()?.to_owned());
        Ok(shown.get("panel").and_then(Json::list).ok_or("no panel")?.iter().filter_map(line).collect())
    }

    /// The files in which these words stand.
    fn with(&self, words: &str) -> Result<Vec<String>, String> {
        let mut found = Vec::new();
        for file in self.reader.walk() {
            if String::from_utf8_lossy(&self.reader.read_file(&file.path)?).contains(words) {
                found.push(file.path);
            }
        }
        Ok(found)
    }
}

#[test]
fn leafpeek_writes_it_into_no_log_and_no_file() -> Tried {
    let mut page = Page::new()?;
    let long = format!("\"{}\"", "MARKER".repeat(1000));
    for (plugin, data, taken) in [("shows", "\"MARKER\"", true), ("shows", "{\"MARKER", false), ("nobody", "\"MARKER\"", false), ("shows", &long, false)] {
        assert_eq!(page.reader.hand(plugin, data), taken);
        page.handle()?;
    }
    assert_eq!(page.panel("shows")?, ["\"MARKER\"", "1 times"]);
    page.reader.close();
    assert!(!page.reader.walk().is_empty() && !page.with("host.")?.is_empty(), "nothing was written at all, so this would show nothing");
    assert_eq!(page.with("MARKER")?, [""; 0]);
    let console = page.console.lock().unwrap_or_else(PoisonError::into_inner);
    assert!(!console.iter().any(|line| line.contains("MARKER")));
    Ok(())
}

#[test]
fn a_plugin_that_asks_for_nothing_passes_it_over() -> Tried {
    let mut page = Page::new()?;
    assert!(page.reader.hand("takes_nothing", "\"MARKER\""));
    assert_eq!(page.panel("takes_nothing")?, ["as before"]);
    assert!(page.with("MARKER")?.is_empty());
    Ok(())
}

#[test]
fn an_error_in_the_plugin_stands_in_its_log_and_it_goes_on() -> Tried {
    let mut page = Page::new()?;
    assert!(page.reader.hand("shows", "\"break\"") && page.reader.hand("shows", "2"));
    assert_eq!(page.panel("shows")?, ["2", "2 times"]);
    assert_eq!(page.with("ValueError: why")?, ["logs/plugins/shows.log"]);
    Ok(())
}
