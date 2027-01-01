//! LeafPeek's own plugins say what they use, and no number of the Progression Tracker becomes wrong because something else is turned on and off, or the Tracker
//! itself. Follows `test_the_plugins_of_leafpeek_name_what_they_use`, `test_the_tracker_shows_the_same_whatever_else_is_turned_on_and_off` and
//! `test_a_message_from_while_the_tracker_was_off_is_never_counted` in `tests/test_needed.py`.

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::png_files;
use files::{Disk, Memory};
use host::given::{CoreLog, Line, Log};
use host::in_browser::{BrowserReader, Within};
use host::plugins::{Manifest, find};
use plugin::Runner;
use telling::logs::Moment;
use tracker::{Outside, Progression};
use types::Json;

use crate::plugins::locked;
use crate::shows_everything::{self, ShowsEverything};

type Tried = Result<(), Box<dyn std::error::Error>>;
type Found<T> = Result<T, Box<dyn std::error::Error>>;

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

fn manifests(folder: &str) -> Vec<Manifest> {
    let nobody: Log = Arc::new(Nobody);
    if folder == "plugins" {
        return crate::process::own_manifests(&nobody);
    }
    let found = find(&Disk, &[Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek").join(folder)], Path::new("python"), &nobody);
    found.into_iter().map(|one| Manifest { own: true, ..one }).collect()
}

#[test]
fn the_plugins_of_leafpeek_name_what_they_use() {
    let not_always = BTreeSet::from(["gain_messages", "shop", "player_shop", "inventory", "descriptions", "to_sell", "dragged_item", "character_info"]);
    let uses = |folder: &str| -> Vec<(String, Option<BTreeSet<String>>)> {
        let of = |one: Manifest| (one.name, one.reads.map(|reads| reads.into_iter().filter(|panel| not_always.contains(panel.as_str())).collect()));
        manifests(folder).into_iter().map(of).collect()
    };
    let named = |name: &str, panels: &[&str]| (name.to_owned(), Some(panels.iter().map(|panel| (*panel).to_owned()).collect()));
    let mut found = uses("plugins");
    found.sort();
    assert_eq!(
        found,
        [
            named("debugger", &["gain_messages", "shop", "player_shop", "inventory", "descriptions", "to_sell", "dragged_item", "character_info"]),
            named("market_analyzer", &["player_shop", "descriptions", "to_sell", "dragged_item", "character_info"]),
            named("party_quester", &["inventory", "shop", "descriptions"]),
            named("progression_tracker", &["gain_messages", "inventory", "shop", "descriptions"]),
        ]
    );
    assert_eq!(uses("devtools"), [named("development", &[])]);
}

/// A page in whose worker the Tracker runs, and a plugin that reads everything, each picture half a second after the last.
struct Page {
    reader: BrowserReader,
    now: Arc<Mutex<f64>>,
    view: Json,
}

impl Page {
    fn new() -> Found<Self> {
        let now = Arc::new(Mutex::new(1000.0));
        let clock = now.clone();
        let nobody: Log = Arc::new(Nobody);
        let reader = BrowserReader::new(Within {
            loaded: None,
            folder: PathBuf::from("/data"),
            files: Arc::new(Memory::new(|| 0.0)),
            room: None,
            manifests: manifests("plugins").into_iter().filter(|one| one.name == "progression_tracker").chain([shows_everything::manifest(&nobody)?]).collect(),
            makes: Box::new(|manifest, around| {
                Some(match manifest.name.as_str() {
                    shows_everything::NAME => Box::new(Runner::new(ShowsEverything, around)),
                    _ => Box::new(Runner::new(Progression::new(Outside { date: Arc::new(String::new), web_page: true }), around)),
                })
            }),
            outside: None,
            console: Arc::new(|_, _| ()),
            showable: Box::new(|_, _| Ok(None)),
            clock: Arc::new(move || *locked(&clock)),
            now: Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }),
            version: "0".to_owned(),
            system: "a test".to_owned(),
            checking: false,
            development: None,
        })?;
        reader.shared_from("Google Chrome 159 on MacIntel", Some("window"));
        let mut page = Self { reader, now, view: Json::Null };
        page.turn(shows_everything::NAME, false)?;
        page.turn("progression_tracker", true)?;
        Ok(page)
    }

    fn told(&mut self, news: &str) -> Tried {
        if let Some(view) = Json::parse(news)?.get("view").and_then(Json::text) {
            self.view = Json::parse(view)?;
        }
        Ok(())
    }

    fn send(&mut self, message: &str) -> Tried {
        assert_eq!(self.reader.send(message), "null");
        let news = self.reader.handle()?;
        self.told(&news)
    }

    fn turn(&mut self, plugin: &str, on: bool) -> Tried {
        self.send(&format!(r#"{{"type": "turn", "plugin": "{plugin}", "on": {on}}}"#))
    }

    fn click(&mut self, button: &str) -> Tried {
        self.send(&format!(r#"{{"type": "click", "plugin": "progression_tracker", "id": "{button}"}}"#))
    }

    fn show(&mut self, story: usize) -> Tried {
        *locked(&self.now) += 0.5;
        let path = Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("../books/pictures/story-panels-{story:03}-own-mac.png"));
        let pixels = png_files::decoded(&std::fs::read(path)?).ok_or("this is no picture")?;
        let bytes: Vec<u8> = pixels.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue, 255]).collect();
        let news = self.reader.picture(&bytes, pixels.width(), pixels.height())?;
        self.told(&news)
    }

    /// The Tracker's rows, each as one text.
    fn rows(&self) -> Vec<String> {
        let plugins = self.view.get("plugins").and_then(Json::list).unwrap_or_default();
        let panel = plugins.iter().find(|one| one.get("name").and_then(Json::text) == Some("progression_tracker")).and_then(|one| one.get("panel")?.list());
        let row = |part: &Json| Some(part.get("pieces")?.list()?.iter().filter_map(|piece| piece.get("text")?.text()).collect::<Vec<_>>().join(" "));
        panel.unwrap_or_default().iter().filter_map(row).collect()
    }

    fn mesos(&self) -> Option<i64> {
        self.rows().iter().find(|row| row.starts_with("mesos  "))?.split_whitespace().last()?.replace(',', "").parse().ok()
    }

    fn unread(&self) -> usize {
        self.view.get("not_needed").and_then(Json::list).map_or(0, <[Json]>::len)
    }
}

#[test]
fn the_tracker_shows_the_same_whatever_else_is_turned_on_and_off() -> Tried {
    let mut found = Vec::new();
    for turns in [&[][..], &[1, 3, 4, 7][..]] {
        let (mut page, mut on, mut unread) = (Page::new()?, false, BTreeSet::new());
        page.show(0)?;
        page.click("Start session")?;
        let mut rows = Vec::new();
        for (number, story) in [0, 1, 2, 3, 4, 5, 6, 2, 1].into_iter().enumerate() {
            if turns.contains(&number) {
                on = !on;
                page.turn(shows_everything::NAME, on)?;
            }
            page.show(story)?;
            rows.push(page.rows());
            unread.insert(page.unread());
        }
        assert_eq!(
            unread.into_iter().collect::<Vec<_>>(),
            if turns.is_empty() { vec![4] } else { vec![0, 4] },
            "a player's shop, the dragged item and the windows \"To sell\" and \"Character Info\" are read only with the plugin that reads everything"
        );
        assert!(page.mesos().is_some_and(|mesos| mesos >= 1380));
        found.push(rows);
    }
    let [alone, beside] = found.as_slice() else { return Err("not two".into()) };
    assert_eq!(alone, beside);
    Ok(())
}

#[test]
fn a_message_from_while_the_tracker_was_off_is_never_counted() -> Tried {
    for (off, counted) in [(false, 1380), (true, 0)] {
        let mut page = Page::new()?;
        page.show(1)?;
        page.click("Start session")?;
        page.show(1)?;
        assert_eq!(page.mesos(), Some(0));
        if off {
            page.turn("progression_tracker", false)?;
        }
        page.show(2)?; // a message of mesos comes
        if off {
            page.turn("progression_tracker", true)?;
            page.click("Resume")?;
        }
        page.show(2)?; // it is still on the screen
        page.show(2)?;
        assert_eq!(page.mesos(), Some(counted), "the Tracker was off: {off}");
    }
    Ok(())
}
