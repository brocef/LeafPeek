//! What the buttons of the settings window open. Follows `tests/test_targets.py`, and the tests of `logs.where` in `tests/test_logs.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, Memory};
use leafpeek_host::core::{Host, Options, Reads, Subscribed};
use leafpeek_host::driven::InProgram;
use leafpeek_host::given::CoreLog;
use leafpeek_host::held::Shelf;
use leafpeek_host::joining::{CoreLogs, Places, Prints, Sentences};
use leafpeek_host::plugins::find;
use leafpeek_host::targets::{Answer, ISSUES, Targets};
use system::Place;
use system::desktop::Target;
use telling::logs::Moment;

type Tried = Result<(), Box<dyn std::error::Error>>;

struct Nothing;

impl Reads for Nothing {
    fn now(&self) -> engine::view::Shown {
        Default::default()
    }
    fn subscribe(&self, kinds: &[String]) -> Arc<dyn Subscribed> {
        engine::subscriptions::Subscriptions::new(engine::Log::default()).subscribe(kinds.iter().cloned())
    }
    fn need(&self, _: Option<std::collections::BTreeSet<String>>) {}
    fn set_rate(&self, _: i64) {}
    fn start(&self) -> Result<(), String> {
        Ok(())
    }
    fn stop(&self) {}
}

/// A host with one plugin, "rows", that was never started.
fn host(files: &Arc<Memory>) -> Result<Arc<Host>, Box<dyn std::error::Error>> {
    files.make_folders(Path::new("/plugins/rows"))?;
    files.write(Path::new("/plugins/rows/plugin.yaml"), b"title: Rows\ncommand: [python, rows.py]\n")?;
    let shared: Arc<dyn Files> = files.clone();
    let now = Arc::new(|| Moment { seconds: 1.8e9, offset: 0 });
    let places = Places { files: shared.clone(), now, clock: Arc::new(|| 0.0), home: None, version: "0".to_owned(), system: "a test".to_owned(), hiding: None };
    let logs = CoreLogs::new(places, Prints::OnError(Arc::new(|_| ())));
    let core = logs.clone() as Arc<dyn CoreLog>;
    let host = Host::new(Options {
        folder: PathBuf::from("/data"),
        settings_folder: Some(PathBuf::from("/settings")),
        home: PathBuf::from("/home"),
        manifests: find(files.as_ref(), &[PathBuf::from("/plugins")], Path::new("python"), &core),
        development: None,
        browser: false,
        local: true,
        checking: false,
        usual_rate: None,
        log_file_kb: None,
        log_files_kept: None,
        font_set: None,
        reads: None,
        hide: None,
        collector: None,
        icons: None,
        starts: Arc::new(InProgram { makes: Box::new(|_, _| None), version: "0".to_owned(), files: shared.clone(), time: Arc::new(|| 0.0) }),
        plugin_log: Box::new(|_, _| None),
        saying: Arc::new(Sentences::new(reader::analysis::ALL)),
        engine: Box::new(|_| Ok(Arc::new(Nothing))),
        shelf: Shelf::plain(shared, Arc::new(String::new)),
        log: core,
        logs,
        clock: Arc::new(|| 0.0),
        pause: Arc::new(|_| ()),
        opening_pause: Arc::new(|_| ()),
    });
    Ok(host.map_err(|why| format!("{why:?}"))?)
}

fn shown(path: &Path) -> String {
    format!("~{}", path.display())
}

fn asked(host: &Host, files: &Memory, page: &str, what: &str, owner: &str) -> Result<Answer, String> {
    Targets::Local { host, page, files, shown: &shown }.of(what, owner)
}

fn opens(place: Place, at: &str) -> Result<Answer, String> {
    Ok(Answer::Open(Target::new(place, at)))
}

#[cfg(unix)] // on Windows the same paths are written with other strokes
#[test]
fn here_each_button_opens_the_owner_s_own_place() -> Tried {
    let files = Arc::new(Memory::new(|| 0.0));
    let host = host(&files)?;
    let of = |what, owner| asked(&host, &files, "", what, owner);
    for (owner, file) in [("core", "/settings/core.yaml"), ("rows", "/settings/plugins/rows.yaml")] {
        let missing = format!("~{file} does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot");
        assert_eq!(of("configure", owner), Ok(Answer::Open(Target { missing, ..Target::new(Place::Edit, file) })));
    }
    assert_eq!(of("screenshots", "core"), Ok(Answer::Open(Target { make: true, ..Target::new(Place::Folder, "/data/recordings") })));
    // The logs folder until the log is there; a folder with the log's name is opened itself
    files.remove_all(Path::new("/data/logs")).or_else(|error| if error.kind() == std::io::ErrorKind::NotFound { Ok(()) } else { Err(error) })?;
    assert_eq!(of("logs", "core"), opens(Place::Folder, "/data/logs"));
    assert_eq!(of("logs", "rows"), opens(Place::Folder, "/data/logs"));
    files.make_folders(Path::new("/data/logs/plugins/other.log"))?;
    files.write(Path::new("/data/logs/core.log"), b"")?;
    files.write(Path::new("/data/logs/plugins/rows.log"), b"")?;
    assert_eq!(of("logs", "core"), opens(Place::Show, "/data/logs/core.log"));
    assert_eq!(of("logs", "rows"), opens(Place::Show, "/data/logs/plugins/rows.log"));
    assert_eq!(of("logs", "other"), opens(Place::Folder, "/data/logs/plugins/other.log"));
    Ok(())
}

#[test]
fn a_name_that_is_no_plugin_s_leads_nowhere() -> Tried {
    let files = Arc::new(Memory::new(|| 0.0));
    let host = host(&files)?;
    for owner in ["", ".", "..", "../core", "a/b", "/a", "a/", "c:x", "x:y"] {
        assert!(asked(&host, &files, "", "logs", owner).is_err(), "{owner:?}");
    }
    assert!(asked(&host, &files, "", "configure", "nobody").is_err());
    Ok(())
}

#[test]
fn elsewhere_only_the_web_opens_and_no_answer_holds_a_path() -> Tried {
    let files = Arc::new(Memory::new(|| 0.0));
    let host = host(&files)?;
    let say = |text| Ok(Answer::Say(text));
    for owner in ["core", "rows"] {
        assert_eq!(Targets::Remote.of("configure", owner), say("The settings are on the computer that runs LeafPeek's core."));
        assert_eq!(Targets::Remote.of("logs", owner), say("The logs are on the computer that runs LeafPeek's core."));
        assert_eq!(Targets::Remote.of("screenshots", owner), say("The captures are on the computer that runs LeafPeek's core."));
        assert_eq!(Targets::Page.of("configure", owner), say("The settings are on LeafPeek's page in your browser, under Settings."));
        assert_eq!(Targets::Page.of("logs", owner), say("LeafPeek's log is on its page in your browser: Save the log."));
        assert_eq!(Targets::Page.of("screenshots", owner), say("LeafPeek's page in your browser keeps no captures."));
        for found in [asked(&host, &files, "", "report", owner), Targets::Remote.of("report", owner), Targets::Page.of("report", owner)] {
            assert_eq!(found, opens(Place::Web, "https://github.com/brocef/LeafPeek/issues"));
        }
    }
    assert_eq!(ISSUES, "https://github.com/brocef/LeafPeek/issues");
    assert_eq!(asked(&host, &files, "http://127.0.0.1:9000", "page", "core"), opens(Place::Web, "http://127.0.0.1:9000"));
    for found in [asked(&host, &files, "", "page", "core"), Targets::Remote.of("page", "core"), Targets::Page.of("page", "core")] {
        assert_eq!(found, say("LeafPeek's web page is not on this computer."));
    }
    for found in [asked(&host, &files, "", "delete", "core"), Targets::Remote.of("delete", "core"), Targets::Page.of("delete", "core")] {
        assert!(found.is_err());
    }
    assert!(Targets::Local { host: &host, page: "", files: files.as_ref(), shown: &shown }.local() && !Targets::Remote.local() && !Targets::Page.local());
    Ok(())
}
