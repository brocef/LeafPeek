//! LeafPeek for development in a web page: the Development plugin's requests go out to the page's worker, with the picture that was read last, and the answers come back in
//! (`web/local-app/reader/development/`). Nothing is saved here: the page's files are the player's own. The program `leafpeek-keeper` saves (`rust/keeper/src/speaks.rs`, which also says how a request is written).
//!
//! Only the feature `development` builds this. No player's program has it.

use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, OnceLock};

use engine::inputs::{FrameInput, PushInput};
use engine::view::KeptPicture;
use files::{Files, Memory};
use host::collecting::tasks::Sort;
use host::collecting::{Answer, Asked};
use host::core::{Reporting, Reports, locked};
use host::given::Log;
use host::joining::Reader;
use host::plugins::{Collector, Manifest, find};
use picture::Pixels;
use types::{Json, Object};

/// Where the host finds the Development plugin. Its plugin.yaml alone is held here, and only for that.
const PLUGINS: &str = "/development";
const NAME: &str = "development";
const YAML: &str = include_str!("../../../leafpeek/devtools/development/plugin.yaml");

/// The folder that the plugin's manifest lies in, for the host, and the manifest itself. The host lets what it finds in that folder collect; said here too, since the plugin starts from this manifest
/// again after a file stood in for it.
pub fn plugin(log: &Log) -> Result<(PathBuf, Manifest), String> {
    let (files, folder) = (Memory::new(|| 0.0), PathBuf::from(PLUGINS));
    let its = folder.join(NAME);
    files.make_folders(&its).and_then(|()| files.write(&its.join("plugin.yaml"), YAML.as_bytes())).map_err(|error| error.to_string())?;
    let found = find(&files, std::slice::from_ref(&folder), Path::new("python"), log).pop().ok_or("the Development plugin has no manifest")?;
    Ok((folder, Manifest { own: true, collects: true, ..found }))
}

/// A request that nobody has fetched yet.
struct Request {
    head: String,
    /// The engine's own, so the pixels are copied only when the request is fetched.
    picture: Option<Arc<Pixels>>,
}

impl Request {
    fn bytes(&self) -> Vec<u8> {
        let size = self.picture.as_ref().map_or(0, |pixels| pixels.width() * pixels.height() * 3);
        let mut bytes = Vec::with_capacity(4 + self.head.len() + size);
        bytes.extend_from_slice(&(self.head.len() as u32).to_le_bytes());
        bytes.extend_from_slice(self.head.as_bytes());
        if let Some(pixels) = &self.picture {
            pixels.view().rows().for_each(|row| bytes.extend_from_slice(row.as_flattened()));
        }
        bytes
    }
}

/// The page's collector. It writes nothing and waits for nothing.
pub struct Collects {
    /// The present time with its zone (`Moment::iso`).
    written: Arc<dyn Fn() -> String + Send + Sync>,
    version: &'static str,
    reader: OnceLock<Arc<Reader<PushInput>>>,
    plugins_say: Mutex<Option<Reports>>,
    waiting: Mutex<VecDeque<Request>>,
    /// Gives an answer to the plugin as it runs then: also one that comes late, or to a request of an earlier run.
    answer: Mutex<Option<Answer>>,
}

impl Collects {
    pub fn new(written: Arc<dyn Fn() -> String + Send + Sync>, version: &'static str) -> Self {
        Self { written, version, reader: OnceLock::new(), plugins_say: Mutex::default(), waiting: Mutex::default(), answer: Mutex::default() }
    }

    /// Whose newest picture goes out.
    pub fn read_from(&self, reader: Arc<Reader<PushInput>>) {
        _ = self.reader.set(reader);
    }

    /// The oldest request that waits, as the keeper takes it. Each is given once.
    pub fn fetched(&self) -> Option<Vec<u8>> {
        let request = locked(&self.waiting).pop_front()?;
        Some(request.bytes())
    }

    /// Hands the plugin what came of a request: `answers`, a list of messages. Whatever else stands there is no answer of a keeper, and no plugin gets it.
    pub fn answered(&self, text: &str) -> Result<(), String> {
        let told = Json::parse(text)?;
        let answers = told.get("answers").and_then(Json::list).ok_or("the answer has no list of answers")?;
        let Some(answer) = locked(&self.answer).clone() else { return Ok(()) };
        for one in answers {
            match (one, one.get("type").and_then(Json::text)) {
                (Json::Object(tasks), Some("tasks")) => answer(match self.pictures_from() {
                    Some(system) => tasks.clone().with("pictures_from", system).into(),
                    None => one.clone(),
                }),
                (Json::Object(_), Some("collected")) => answer(one.clone()),
                _ => {}
            }
        }
        Ok(())
    }

    /// A share began, and only now is it known from which computer the pictures come: so the tasks are asked for again.
    pub fn shared(&self) {
        if locked(&self.answer).is_some() {
            self.wants(&Object::new().with("type", "collect").with("kind", "tasks").into());
        }
    }

    fn wants(&self, ask: &Json) {
        let kind = ask.get("kind").and_then(Json::text).unwrap_or_default();
        let (mut head, mut picture) = (Object::new().with("ask", ask.clone()), None);
        let engine = self.reader.get().map(|reader| &reader.engine).filter(|_| matches!(kind, "capture" | "report"));
        // Without a picture of the last 2 seconds the request goes out all the same: the keeper refuses it in its own words, and writes the line of that
        if let Some((kept, age)) = engine.and_then(|engine| Some((engine.kept_picture()?, engine.newest_picture_age()?))) {
            let its = Object::new().with("width", kept.pixels.width() as i64).with("height", kept.pixels.height() as i64);
            head.set("picture", its.with("time", kept.time).with("age", age));
            if kind == "report" {
                head.set("readings", self.readings(ask, &kept));
            }
            picture = Some(kept.pixels.clone());
        }
        locked(&self.waiting).push_back(Request { head: Json::from(head).written(), picture });
    }

    /// The text of `readings.json`. What is no name here is refused by the keeper, which gets the whole request.
    fn readings(&self, ask: &Json, picture: &KeptPicture) -> String {
        let reports = locked(&self.plugins_say).clone(); // let go of before the plugins are asked
        let plugins = reports.map(|reports| reports()).unwrap_or_default();
        let readers: Vec<String> = ask.get("readers").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(str::to_owned).collect();
        let about = ask.get("about").and_then(Json::text).unwrap_or_default();
        Asked { about, pictures: Sort::Browser, readers: &readers, plugins: &plugins, written: &(self.written)(), version: self.version }.of(picture).text
    }
}

impl Collector for Collects {
    /// Everything but a stop goes out. There is nothing to stop: a page records nothing.
    fn ask(&self, message: &Json, answer: Answer) {
        *locked(&self.answer) = Some(answer);
        if message.get("kind").and_then(Json::text) != Some("stop") {
            self.wants(message);
        }
    }

    /// Only that there is one says something to the plugin. Which one it is stands in the message `tasks`.
    fn folder(&self) -> PathBuf {
        PathBuf::from("tasks")
    }

    fn pictures_from(&self) -> Option<String> {
        self.reader.get()?.input.pictures_from()?.word().map(str::to_owned)
    }

    fn end(&self) {}
}

impl Reporting for Collects {
    fn hear(&self, reports: Reports) {
        *locked(&self.plugins_say) = Some(reports);
    }

    fn close(&self) {}

    fn join(&self, _: f64) {}
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::sync::PoisonError;

    use super::*;
    use crate::page::{Page, Surroundings, walk};

    /// A page whose clock the test sets, with what the worker knows of it.
    struct Tried {
        page: Page,
        files: Arc<Memory>,
        time: Arc<Mutex<f64>>,
        view: Json,
    }

    /// 5 across and 3 down, none like another: blue, green and red. The keeper's test has the same picture (`rust/keeper/tests/keeper.rs`), so neither side is only compared with the other.
    const PIXELS: [u8; 45] = [
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, //
        101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, //
        201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215,
    ];

    const TASKS: &str = r#"{"answers": [{"type": "tasks", "folder": "/t", "missing": false, "pictures": "browser", "collects": true, "why": "", "tasks": [
        {"id": "shops", "title": "A shop", "kind": "capture", "amount": 3, "seconds": 0, "delay": 0, "instructions": "Open one.", "platform": null, "pictures": "browser", "count": 1,
         "newest": {"name": "shops-1", "about": "(1 picture, from a browser)"}},
        {"id": "other", "title": "Another", "kind": "capture", "amount": 1, "seconds": 0, "delay": 0, "instructions": "Do.", "platform": "mac", "pictures": "any", "count": 0, "newest": null}],
        "problems": [], "leftovers": 0}]}"#;

    impl Tried {
        fn new() -> Self {
            let files = Arc::new(Memory::new(|| 1.8e12));
            let time = Arc::new(Mutex::new(100.0));
            let (steady, date) = (time.clone(), time.clone());
            let read = |time: &Mutex<f64>| *time.lock().unwrap_or_else(PoisonError::into_inner);
            let around = Surroundings {
                steady: Arc::new(move || read(&steady)),
                date: Arc::new(move || 1.8e12 + 1000.0 * read(&date)),
                ahead: Arc::new(|_| -300),
                console: Arc::new(|_, _| ()),
            };
            let mut tried = Self { page: Page::for_development(files.clone(), around), files, time, view: Json::Null };
            tried.call(r#"["start", "a test", false]"#);
            tried
        }

        fn step(&mut self, told: &str) {
            if let Some(view) = Json::parse(told).ok().and_then(|told| told.get("view").and_then(Json::text).map(str::to_owned)) {
                self.view = Json::parse(&view).unwrap();
            }
        }

        fn call(&mut self, call: &str) {
            let told = self.page.call(call.as_bytes()).unwrap();
            self.step(&told);
        }

        fn picture(&mut self) {
            // As a browser copies it, with a byte that means nothing after each three
            let copied: Vec<u8> = PIXELS.as_chunks::<3>().0.iter().flat_map(|&[blue, green, red]| [blue, green, red, 77]).collect();
            let told = self.page.picture_copied(&copied, 5, 3).unwrap();
            self.step(&told);
        }

        fn after(&mut self, seconds: f64, call: &str) {
            *locked(&self.time) += seconds;
            self.call(call);
        }

        fn answer(&mut self, answers: &str) {
            let call = Json::List(vec!["handed_in".into(), answers.into()]).written();
            self.call(&call);
        }

        /// All that waits: each head, and the bytes after it.
        fn out(&self) -> Vec<(Json, Vec<u8>)> {
            let one = |bytes: Vec<u8>| {
                let (length, rest) = bytes.split_first_chunk::<4>().unwrap();
                let (head, pixels) = rest.split_at(u32::from_le_bytes(*length) as usize);
                (Json::parse_bytes(head).unwrap(), pixels.to_vec())
            };
            std::iter::from_fn(|| Some(self.page.handed_out()).filter(|bytes| !bytes.is_empty())).map(one).collect()
        }

        fn kinds(&self) -> Vec<String> {
            self.out().iter().map(|(head, _)| head.get("ask").and_then(|ask| ask.get("kind")).and_then(Json::text).unwrap().to_owned()).collect()
        }

        fn shown(&self) -> String {
            let plugins = self.view.get("plugins").and_then(Json::list).unwrap();
            plugins.iter().find(|one| one.get("name").and_then(Json::text) == Some("development")).unwrap().written()
        }

        /// Presses the button with these words.
        fn press(&mut self, words: &str) {
            let button = Json::from(Object::new().with("button", words).with("id", words)).written();
            assert!(self.shown().contains(&button), "there is no button {words}: {}", self.shown());
            let message = Object::new().with("type", "click").with("plugin", "development").with("id", words);
            let call = Json::List(vec!["send".into(), Json::from(message).written().into()]).written();
            assert_eq!(self.page.call(call.as_bytes()), Ok("null".to_owned()));
            self.call(r#"["handle"]"#);
        }

        /// A share of Windows with one picture, whose tasks are known.
        fn sharing() -> Self {
            let mut tried = Self::new();
            tried.call(r#"["shared_from", "Edge 140 on Windows", "window"]"#);
            tried.picture();
            assert_eq!(tried.kinds(), ["tasks"]);
            tried.answer(TASKS);
            tried
        }
    }

    fn text<'a>(json: &'a Json, name: &str) -> &'a str {
        json.get(name).and_then(Json::text).unwrap_or_default()
    }

    /// The one request that waits, whose picture was looked at so many seconds ago.
    fn with_the_picture(tried: &Tried, age: f64) -> Json {
        let [(head, pixels)]: [_; 1] = tried.out().try_into().unwrap();
        assert_eq!(pixels, PIXELS);
        let about = head.get("picture").unwrap();
        let number = |name| about.get(name).and_then(Json::number).unwrap();
        assert_eq!((number("width"), number("height"), number("age")), (5.0, 3.0, age));
        assert!(number("time") >= 100.0);
        head
    }

    #[test]
    fn a_capture_goes_out_with_the_pixels_as_they_were_read_and_its_answer_is_shown() {
        let mut tried = Tried::sharing();
        assert!(tried.shown().contains("A shop: 1 of 3") && tried.shown().contains("Not shown: 1 task for Mac"), "{}", tried.shown());
        tried.press("Capture");
        let head = with_the_picture(&tried, 0.0);
        let ask = head.get("ask").unwrap();
        assert_eq!([text(ask, "type"), text(ask, "kind"), text(ask, "task"), text(ask, "pictures")], ["collect", "capture", "shops", "browser"]);
        assert_eq!((ask.get("amount").and_then(Json::whole), head.get("readings")), (Some(3), None));
        let number = ask.get("number").and_then(Json::whole).unwrap();
        assert!(tried.out().is_empty(), "each is given once");
        let collected = format!(
            r#"{{"answers": [{{"type": "collected", "task": "shops", "kind": "capture", "status": "saved", "name": "shops-2", "text": "saved shops-2", "number": {number}}}]}}"#
        );
        tried.answer(&collected);
        assert!(tried.shown().contains("saved shops-2"));
        tried.answer(&TASKS.replace(r#""count": 1"#, r#""count": 2"#));
        assert!(tried.shown().contains("A shop: 2 of 3"));
    }

    #[test]
    fn a_report_also_has_the_readings_and_a_discard_has_no_picture() {
        let mut tried = Tried::sharing();
        let said = Object::new().with("mouse", "hand");
        tried.page.collects.as_ref().unwrap().hear(Arc::new(move || vec![("market_analyzer".to_owned(), said.clone().into())]));
        tried.press("Report");
        tried.press("Hover not counted");
        assert!(tried.out().is_empty());
        for _ in 0..6 {
            tried.after(1.0, r#"["again"]"#);
        }
        let head = with_the_picture(&tried, 0.0); // the step that found the countdown over had looked first
        let ask = head.get("ask").unwrap();
        assert_eq!(text(ask, "kind"), "report");
        let readings = Json::parse(text(&head, "readings")).unwrap();
        assert_eq!([text(&readings, "pictures"), text(&readings, "pictures_from"), text(&readings, "about")], ["browser", "windows", text(ask, "about")]);
        assert_eq!(readings.get("readers"), ask.get("readers"));
        assert!(text(&readings, "leafpeek").starts_with(env!("CARGO_PKG_VERSION")), "{}", readings.written());
        assert_eq!(readings.get("plugins").map(Json::written).as_deref(), Some(r#"{"market_analyzer": {"mouse": "hand"}}"#), "what the plugins say for a report");

        let number = ask.get("number").and_then(Json::whole).unwrap();
        let collected = format!(r#"{{"type": "collected", "task": "", "kind": "report", "status": "saved", "name": "report-1", "text": "saved report-1", "number": {number}}}"#);
        tried.answer(&TASKS.replace(r#"{"answers": ["#, &format!(r#"{{"answers": [{collected}, "#)));
        tried.press("Discard Last");
        tried.press("Yes, Discard");
        let [(head, pixels)]: [_; 1] = tried.out().try_into().unwrap();
        let ask = head.get("ask").unwrap();
        assert_eq!((text(ask, "kind"), text(ask, "name"), pixels.len(), head.get("picture")), ("discard", "shops-1", 0, None));
    }

    /// A browser sends nothing new while the window stands still, and LeafPeek looks at the last picture again.
    #[test]
    fn a_window_that_stood_still_can_be_captured_and_one_whose_share_ended_cannot() {
        let mut tried = Tried::sharing();
        for _ in 0..10 {
            tried.after(1.0, r#"["again"]"#);
        }
        tried.press("Capture");
        with_the_picture(&tried, 0.0);
        tried.call(r#"["share_over"]"#);
        tried.after(1.5, r#"["step"]"#);
        tried.press("Capture");
        with_the_picture(&tried, 1.5);
        tried.after(1.0, r#"["step"]"#);
        tried.press("Capture");
        let [(head, pixels)]: [_; 1] = tried.out().try_into().unwrap();
        assert_eq!((head.get("picture"), pixels.len()), (None, 0), "older than 2 seconds: the keeper refuses it");
    }

    #[test]
    fn a_plugin_that_was_started_again_asks_anew_and_takes_the_answer_to_an_old_request_for_none_of_its_own() {
        let mut tried = Tried::sharing();
        tried.press("Capture");
        let number = |tried: &Tried| tried.out().pop().and_then(|(head, _)| head.get("ask")?.get("number")?.whole()).unwrap();
        let first = number(&tried);
        for on in [false, true] {
            tried.after(1.0, &format!(r#"["send", "{{\"type\": \"setting\", \"owner\": \"development\", \"name\": \"started\", \"value\": {on}}}"]"#));
            tried.after(1.0, r#"["again"]"#);
        }
        assert_eq!(tried.kinds(), ["tasks"]);
        tried.answer(TASKS);
        tried.press("Capture");
        let second = number(&tried);
        assert!(second > first + 1000, "{first}, {second}");
        let collected = |number: i64| {
            format!(
                r#"{{"answers": [{{"type": "collected", "task": "shops", "kind": "capture", "status": "saved", "name": "shops-2", "text": "came late", "number": {number}}}]}}"#
            )
        };
        tried.answer(&collected(first));
        assert!(tried.shown().contains("came late") && !tried.shown().contains("Discard Last"), "it is shown, and the other capture is still waited for");
        tried.answer(TASKS);
        assert!(!tried.shown().contains("Discard Last"));
        tried.answer(&collected(second));
        tried.answer(TASKS);
        assert!(tried.shown().contains("Discard Last"));
    }

    #[test]
    fn nothing_that_goes_out_or_comes_in_adds_a_file_for_the_player_or_reaches_a_plugin_as_something_else() {
        let mut tried = Tried::sharing();
        let kept = |tried: &Tried| -> Vec<(String, i64)> {
            let all = Json::parse(&walk(&tried.files)).unwrap();
            let files = all.get("files").and_then(Json::list).unwrap().iter().map(|file| (text(file, "path").to_owned(), file.get("size").and_then(Json::whole).unwrap()));
            files.filter(|(path, _)| !path.starts_with("logs/")).collect()
        };
        let before = kept(&tried);
        assert!(!before.is_empty() && !before.iter().any(|(path, _)| path.contains("samples")), "{before:?}");
        tried.press("Capture");
        with_the_picture(&tried, 0.0);
        for wrong in [r#"{"answers": [{"type": "goodbye"}, 5, {"type": "state"}, {}]}"#, r#"{"answers": []}"#] {
            tried.answer(wrong);
        }
        for wrong in ["", "{}", r#"{"answers": 5}"#] {
            assert!(tried.page.call(Json::List(vec!["handed_in".into(), wrong.into()]).written().as_bytes()).is_err(), "{wrong}");
        }
        tried.call(r#"["step"]"#);
        assert!(tried.shown().contains("A shop: 1 of 3"), "the plugin still runs");
        assert_eq!(kept(&tried), before);
    }

    #[test]
    fn a_page_for_players_has_no_such_plugin_and_hands_nothing_out() {
        let around = Surroundings { steady: Arc::new(|| 1.0), date: Arc::new(|| 1.8e12), ahead: Arc::new(|_| 0), console: Arc::new(|_, _| ()) };
        let mut page = Page::new(Arc::new(Memory::new(|| 0.0)), around);
        page.call(br#"["start", "a test", false]"#).unwrap();
        assert!(!page.call(br#"["step"]"#).unwrap().contains("Development"));
        assert_eq!((page.handed_out(), page.call(br#"["handed_in", "{\"answers\": []}"]"#)), (Vec::new(), Err("nothing was handed out".to_owned())));
    }

    /// A file with the plugin's name takes its place as it would any other's, but never the right to have something saved. That comes back with LeafPeek's own.
    #[test]
    fn a_file_that_stands_in_for_the_plugin_may_not_collect_and_after_it_leafpeek_s_own_may_again() {
        let mut tried = Tried::sharing();
        tried.call(r#"["apart", true]"#);
        let file = "/* leafpeek-plugin\nname: development\ntitle: Mine\nversion: 1.0.0\nkit: 1\nreads: []\n*/\n";
        let look = Json::parse(&tried.page.plugin_file(file.as_bytes(), 0).unwrap()).unwrap();
        let agreed = Object::new().with("checksum", look.get("checksum").unwrap().clone()).with("agreed", look.get("new").unwrap().clone()).with("copy", false);
        let asked = Json::from(agreed).written();
        tried.page.plugin_file(format!("{asked}{file}").as_bytes(), asked.len()).unwrap();
        let told = Json::parse(&tried.page.call(br#"["handle"]"#).unwrap()).unwrap();
        let does = told.get("plugins").and_then(Json::list).unwrap();
        let channel = does.iter().find_map(|one| one.get("start")?.whole()).unwrap();
        tried.page.heard(channel, br#"{"type": "ready", "protocol": 1}"#).unwrap();
        let hello = does.iter().find_map(|one| one.get("text")?.text().filter(|text| text.contains("hello"))).unwrap();
        assert!(!hello.contains("tasks_folder") && !hello.contains("pictures_from"), "{hello}");
        for kind in ["capture", "report", "tasks"] {
            tried.page.heard(channel, format!(r#"{{"type": "collect", "kind": "{kind}", "task": "shops", "amount": 3, "number": 1}}"#).as_bytes()).unwrap();
        }
        assert_eq!(tried.kinds(), Vec::<String>::new());

        tried.call(r#"["go_back", "development"]"#);
        tried.call(r#"["handle"]"#);
        tried.after(3.0, r#"["again"]"#); // it had 2 seconds to save
        tried.picture();
        assert_eq!(tried.kinds(), ["tasks"]);
        tried.answer(TASKS);
        tried.press("Capture");
        assert_eq!(text(with_the_picture(&tried, 0.0).get("ask").unwrap(), "kind"), "capture");
    }
}
