//! What LeafPeek's own log says in a page of a browser when something in it breaks: where a plugin broke, and that nobody could tell what may be shown.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_host::given::{CoreLog, Line, Log};
use leafpeek_host::in_browser::{BrowserReader, Tells, Within};
use leafpeek_host::plugins::find;
use plugin::{Drawn, Failure, Given, Kit, Plugin, Row, Runner, protocol};
use telling::logs::Moment;

type Tried = Result<(), Box<dyn std::error::Error>>;

/// Breaks at each click, with a text that must not leave its own log.
struct Says;

impl Plugin for Says {
    type Action = ();

    fn act(&mut self, (): (), _: Given, _: &mut Kit) -> Result<(), Failure> {
        Ok(())
    }

    fn clicked(&mut self, id: &str, _: &mut Kit) -> Result<(), Failure> {
        Err(Failure::new("ValueError", format!("{id} read Quarmby")))
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        Ok(vec![Row::text("x").into()])
    }
}

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

struct Page {
    files: Arc<Memory>,
    reader: BrowserReader,
}

impl Page {
    fn new(showable: Tells) -> Result<Self, Box<dyn std::error::Error>> {
        let files = Arc::new(Memory::new(|| 0.0));
        files.make_folders(Path::new("/plugins/says"))?;
        files.write(Path::new("/plugins/says/plugin.yaml"), b"title: Says\ncommand: [python, main.py]\n")?;
        let nobody: Log = Arc::new(Nobody);
        let reader = BrowserReader::new(Within {
            folder: PathBuf::from("/data"),
            files: files.clone(),
            room: None,
            loaded: None,
            manifests: find(files.as_ref(), &[PathBuf::from("/plugins")], Path::new("python"), &nobody),
            makes: Box::new(|_, around| Some(Box::new(Runner::new(Says, around)))),
            outside: None,
            console: Arc::new(|_, _| ()),
            showable,
            clock: Arc::new(|| 1000.0),
            now: Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }),
            version: "0".to_owned(),
            system: "a test".to_owned(),
            checking: false,
            development: None,
        })?;
        Ok(Self { files, reader })
    }

    /// The lines of a log with this text in them.
    fn lines(&self, log: &str, with: &str) -> io::Result<Vec<String>> {
        let data = self.files.read(&Path::new("/data/logs").join(log))?;
        Ok(String::from_utf8_lossy(&data).lines().filter(|line| line.contains(with)).map(str::to_owned).collect())
    }
}

/// Python's `test_the_log_names_the_places_in_leafpeek_where_a_plugin_broke_and_nothing_that_it_read`.
#[test]
fn the_core_s_log_names_the_place_where_a_plugin_broke_and_nothing_that_it_read() -> Tried {
    let page = Page::new(Box::new(|_, _| Ok(None)))?;
    page.reader.step()?;
    for _ in 0..2 {
        assert_eq!(page.reader.send(r#"{"type": "click", "plugin": "says", "id": "break"}"#), "null");
        page.reader.handle()?;
    }
    let told = page.lines("core.log", " broke at ")?;
    let [told] = told.as_slice() else { return Err(format!("{told:?}").into()) };
    // A page that reports a problem looks for this form
    let (before, line) = told.rsplit_once(':').ok_or("no line")?;
    assert!(before.ends_with(" WARNING host.driven: the plugin says broke at host/tests/breaks.rs") && line.parse::<u32>().is_ok(), "{told}");
    assert!(page.lines("core.log", "Quarmby")?.is_empty());
    assert_eq!(page.lines("plugins/says.log", "ValueError: break read Quarmby")?.len(), 1);
    Ok(())
}

/// Python's `test_when_a_search_fails_nothing_may_be_shown`.
#[test]
fn when_nobody_can_tell_what_may_be_shown_the_log_says_so() -> Tried {
    let page = Page::new(Box::new(|_, _| Err("a search failed".to_owned())))?;
    page.reader.shared_from("a browser, macOS", Some("window"));
    assert_eq!(page.reader.showable(), "null");
    assert!(page.lines("core.log", "could not tell")?.is_empty(), "there is no picture yet");
    page.reader.picture(&[7; 64 * 48 * 4], 64, 48)?;
    assert_eq!(page.reader.showable(), "null");
    let told = page.lines("core.log", " ERROR host.in_browser: LeafPeek could not tell which parts of the picture may be shown: a search failed")?;
    assert_eq!(told.len(), 1);
    Ok(())
}
