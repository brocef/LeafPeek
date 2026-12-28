//! `leafpeek-dev label`: a page on this computer that shows a recording's pictures, and on which a person writes or checks their labels. Follows
//! `leafpeek/tools/label.py`, which opens a window of its own; what is not drawing is in `frames::labelling`.
//!
//! The page holds what is being typed, and this program everything else. Each answer names the state of `labels.jsonl`, so that the page notices a label that
//! another program wrote meanwhile. The pictures show other players' names: only this computer gets them, and nothing of another web page can put them in itself.

use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use commands::arguments::Given;
use commands::around::Around;
use commands::ports;
use commands::share::{LOOK, open, sent};
use engine::png_files::encoded;
use files::Files;
use frames::labelling::{Field, Fields, Labelling, State, Wrong, fields_of};
use frames::recording::ENTRIES_FILE;
use frames::replay::load_pixels;
use frames::{Problem, labels, sampling::bottom_eighth};
use server::http::{Answer, Request, TEXT};
use server::quiet_server::{Place, QuietServer, Site, own_host, own_post};
use types::{Json, Object};

use super::Done;

const PAGE: &str = include_str!("label.html");
const JSON: &str = "application/json; charset=utf-8";

/// The page of one recording.
struct Label {
    files: Arc<dyn Files>,
    labelling: Mutex<Labelling>,
    path: PathBuf,
    who: String,
    done: AtomicBool,
}

/// What the page sent cannot be understood.
struct Unclear;

fn display_of(form: &Json) -> Option<Object> {
    let size = form.get("ui_size")?.text()?;
    let filter = match form.get("filter")?.text()? {
        "on" => Json::Bool(true),
        "off" => Json::Bool(false),
        _ => Json::Null,
    };
    Some(Object::new().with("ui_size", if size == "unknown" { Json::Null } else { size.into() }).with("filter", filter))
}

fn form_of(form: &Json) -> Option<Fields> {
    let mut fields = fields_of(None);
    for (name, field) in &mut fields {
        let sent = form.get("fields")?.get(name)?;
        let word = sent.get("state")?.text()?;
        *field = Field { state: State::ALL.into_iter().find(|state| state.word() == word)?, text: sent.get("text")?.text()?.to_owned() };
    }
    Some(fields)
}

impl Label {
    /// The state of the file with the labels, which every write changes.
    fn written(&self) -> String {
        self.files.read(&self.path.join(labels::FILE)).map_or_else(|_| String::new(), |data| python::sha256::of(&data))
    }

    /// What the page shows, with a message of its own.
    fn shown(&self, labelling: &Labelling, message: &str) -> Result<Object, Problem> {
        let display = labelling.display();
        let filter = match display.get("filter") {
            Some(Json::Bool(true)) => "on",
            Some(Json::Bool(false)) => "off",
            _ => "unknown",
        };
        let size = display.get("ui_size").and_then(Json::text).filter(|size| !size.is_empty()).unwrap_or("unknown");
        let mut fields = Object::new();
        for (name, field) in fields_of(labelling.label()) {
            fields.set(name, Object::new().with("state", field.state.word()).with("text", field.text));
        }
        let name = |of: &Object, what: &str| of.get(what).and_then(Json::text).unwrap_or_default().to_owned();
        let drafter = labelling.label().map_or_else(
            || "no label yet".to_owned(),
            |label| {
                let checked = name(label, "checked_by");
                let checked = if checked.is_empty() { "not checked".to_owned() } else { format!("checked by {checked}") };
                format!("drafted by {}; {checked}", name(label, "drafted_by"))
            },
        );
        let (labelled, checked) = labelling.counts()?;
        let time = labelling.entry().get("t").and_then(Json::number).unwrap_or_default();
        let (number, all) = (labelling.index() + 1, labelling.frames().len());
        let notes = labelling.notes.text().filter(|notes| !notes.is_empty()).unwrap_or("(none)");
        Ok(Object::new()
            .with("index", labelling.index() as i64)
            .with("where", format!("frame {number} of {all}  ·  t = {time:.2} s  ·  {labelled} labelled, {checked} checked"))
            .with("notes", notes)
            .with("ui_size", size)
            .with("filter", filter)
            .with("fields", fields)
            .with("drafter", drafter)
            .with("written", self.written())
            .with("message", message))
    }

    /// Does what a button of the page asks for. The answer has `refused` when the form stays as it is.
    fn act(&self, asked: &Json) -> Result<Result<Object, Problem>, Unclear> {
        let mut labelling = self.labelling.lock().unwrap_or_else(PoisonError::into_inner);
        let index = asked.get("index").and_then(Json::whole).ok_or(Unclear)?;
        let act = asked.get("do").and_then(Json::text).ok_or(Unclear)?;
        // Two tabs can show the same recording, each at a picture of its own
        if let Err(problem) = labelling.go(index) {
            return Ok(Err(problem));
        }
        let mut message = String::new();
        let done = match act {
            "show" => Ok(()),
            "next unchecked" => match labelling.next_unchecked() {
                Ok(found) => {
                    message = if found { String::new() } else { "no unchecked label after this one".to_owned() };
                    Ok(())
                }
                Err(problem) => Err(problem.into()),
            },
            "save" | "save and check" => {
                let form = asked.get("form").ok_or(Unclear)?;
                let (display, fields) = (display_of(form).ok_or(Unclear)?, form_of(form).ok_or(Unclear)?);
                message = "saved".to_owned();
                let saved = labelling.save(&fields, Some(&display));
                if act == "save" { saved } else { saved.and_then(|()| labelling.mark_checked()) }
            }
            "check" => labelling.mark_checked(),
            _ => return Err(Unclear),
        };
        if act.ends_with("check") {
            message = format!("checked by {}", self.who);
        }
        Ok(match done {
            Ok(()) => self.shown(&labelling, &message),
            Err(Wrong::Form(why)) => Ok(Object::new().with("refused", why).with("written", self.written())),
            Err(Wrong::Other(problem)) => Err(problem),
        })
    }

    fn picture(&self, number: &str, bar: bool) -> Answer {
        let labelling = self.labelling.lock().unwrap_or_else(PoisonError::into_inner);
        let Some(entry) = number.parse::<usize>().ok().and_then(|index| labelling.frames().get(index)) else { return Answer::empty(404) };
        let pixels = load_pixels(&*self.files, &self.path, entry).map_err(|problem| problem.to_string());
        match pixels.and_then(|pixels| encoded(&if bar { bottom_eighth(&pixels).copied() } else { pixels })) {
            Ok(png) => Answer::new(200, png, "image/png"),
            Err(why) => Answer::new(500, why, TEXT),
        }
    }

    fn get(&self, request: &Request, place: Place) -> Answer {
        if !own_host(request.header("Host"), place.port, None) {
            return Answer::empty(403);
        }
        match request.path.as_str() {
            "/" => Answer::new(200, PAGE, "text/html; charset=utf-8"),
            "/look.css" => Answer::new(200, LOOK, "text/css; charset=utf-8"),
            "/written" => Answer::new(200, Json::from(Object::new().with("written", self.written())).written(), JSON),
            path => match (path.strip_prefix("/picture/"), path.strip_prefix("/bar/")) {
                (Some(number), _) => self.picture(number, false),
                (_, Some(number)) => self.picture(number, true),
                _ => Answer::empty(404),
            },
        }
    }

    fn post(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Answer> {
        if !own_post(request.header("Host"), request.header("Origin"), place.port, None) {
            return Ok(Answer::empty(403));
        }
        let body = match sent(request, body)? {
            Ok(body) => body,
            Err(refused) => return Ok(refused),
        };
        if request.path == "/done" {
            self.done.store(true, Ordering::SeqCst);
            return Ok(Answer::new(200, "{}", JSON));
        }
        let asked = std::str::from_utf8(&body).ok().and_then(|text| Json::parse(text).ok()).filter(|_| request.path == "/do");
        Ok(match asked.ok_or(Unclear).and_then(|asked| self.act(&asked)) {
            Ok(Ok(shown)) => Answer::new(200, Json::from(shown).written(), JSON),
            Ok(Err(problem)) => Answer::new(500, problem.to_string(), TEXT),
            Err(Unclear) => Answer::empty(400),
        })
    }
}

impl Site for Label {
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        let answer = match request.method.as_str() {
            "GET" => self.get(request, place),
            "POST" => self.post(request, place, body)?,
            _ => return Ok(None),
        };
        Ok(Some(answer.with("Content-Security-Policy", "frame-ancestors 'none'").with("Cross-Origin-Resource-Policy", "same-origin")))
    }
}

/// The name of whoever is logged in, as Python's `getpass.getuser` looks for it.
fn login(around: &Around) -> Option<String> {
    ["LOGNAME", "USER", "LNAME", "USERNAME"].into_iter().map(|name| around.variable(name)).find(|name| !name.is_empty())
}

pub fn run(given: &Given, around: &Around) -> Done {
    let files = around.shelf.files.clone();
    let name = given.text("recording").unwrap_or_default();
    let own = Path::new(name);
    let path = if files.exists(&own.join(ENTRIES_FILE)) { own.to_owned() } else { around.recording_path(name).map_err(|ended| ended.0)? };
    if !files.exists(&path.join(ENTRIES_FILE)) {
        around.out.line(format!("error: no recording at {}", path.display()));
        return Ok(1);
    }
    let who = given.text("who").map(str::to_owned).or_else(|| login(around)).ok_or("label: say with --who who labels: the login name is not known")?;
    let labelling = match Labelling::new(files.clone(), &path, &who) {
        Ok(labelling) => labelling,
        Err(problem @ Problem::Recording(_)) => {
            around.out.line(format!("error: {problem}"));
            return Ok(1);
        }
        Err(problem) => return Err(problem.to_string()),
    };
    let what = "label cannot show its page";
    let server = QuietServer::bound(&*around.ports, 0, Vec::new()).map_err(|error| ports::in_use(0, what, &error))?;
    let address = format!("http://127.0.0.1:{}/", server.port());
    let label = Arc::new(Label { files, labelling: Mutex::new(labelling), path, who, done: AtomicBool::new(false) });
    around.hear_stops();
    let serving = server.start(label.clone()).map_err(|error| files::reason(&error))?;
    if given.is("no_browser") {
        around.out.line(format!("Open {address} in a browser to label. The page's Close button or Ctrl+C ends."));
    } else {
        around.out.line(format!("Open {address} in the browser to label, if it did not open by itself. The page's Close button or Ctrl+C ends."));
        open(around, address);
    }
    while !(label.done.load(Ordering::SeqCst) || around.is_asked()) {
        (around.pause)(0.2);
    }
    (around.pause)(0.2); // the page's last answer
    serving.stop();
    Ok(0)
}

/// Follows `tests/test_label_window.py`, whose window is this page.
#[cfg(test)]
#[allow(clippy::unwrap_used, clippy::indexing_slicing)]
mod tests {
    use std::io::Cursor;

    use files::Disk;
    use picture::Pixels;
    use server::quiet_server::answered;

    use super::super::tables::Temporary;
    use super::*;

    const HOST: &str = "Host: 127.0.0.1:8000\r\nOrigin: http://127.0.0.1:8000\r\n";

    fn recording(name: &str) -> (Temporary, Label) {
        let folder = Temporary::new(name).unwrap();
        std::fs::create_dir(folder.0.join("frames")).unwrap();
        let mut lines = String::from("{\"type\": \"header\", \"format\": 1, \"notes\": \"window test\"}\n");
        for number in 1..=3 {
            let file = format!("frames/{number:06}.png");
            std::fs::write(folder.0.join(&file), encoded(&Pixels::by_rows(48, 64, |row, pixels| pixels.fill([number, row as u8, 7]))).unwrap()).unwrap();
            lines += &format!("{{\"type\": \"frame\", \"t\": {number}.5, \"file\": \"{file}\"}}\n");
        }
        std::fs::write(folder.0.join(ENTRIES_FILE), lines).unwrap();
        let files: Arc<dyn Files> = Arc::new(Disk);
        let labelling = Mutex::new(Labelling::new(files.clone(), &folder.0, "owner").unwrap());
        let label = Label { files, labelling, path: folder.0.clone(), who: "owner".to_owned(), done: AtomicBool::new(false) };
        (folder, label)
    }

    /// The status and the body of the answer to a request that looks like this.
    fn answer(label: &Label, method: &str, path: &str, headers: &str, body: &str) -> (String, Vec<u8>) {
        let request = format!("{method} {path} HTTP/1.1\r\n{headers}Content-Length: {}\r\n\r\n{body}", body.len());
        let sent = answered(&mut Cursor::new(request.into_bytes()), Place { port: 8000, here: true, also: None }, label).unwrap().unwrap();
        let end = sent.windows(4).position(|four| four == b"\r\n\r\n").unwrap();
        let head = String::from_utf8(sent[..end].to_vec()).unwrap();
        assert!(head.contains("Content-Security-Policy: frame-ancestors 'none'") && head.contains("Cross-Origin-Resource-Policy: same-origin"), "{head}");
        (head.split(' ').nth(1).unwrap().to_owned(), sent[end + 4..].to_vec())
    }

    fn act(label: &Label, act: &str, index: i64, form: Json) -> Json {
        let asked = Json::from(Object::new().with("do", act).with("index", index).with("form", form)).written();
        let (status, body) = answer(label, "POST", "/do", HOST, &asked);
        assert_eq!(status, "200", "{}", String::from_utf8_lossy(&body));
        Json::parse_bytes(&body).unwrap()
    }

    fn form(size: &str, filter: &str, name: &str, state: &str, text: &str) -> Json {
        let mut fields = Object::new();
        for (own, _) in fields_of(None) {
            let (state, text) = if own == name { (state, text) } else { ("unset", "") };
            fields.set(own, Object::new().with("state", state).with("text", text));
        }
        Object::new().with("ui_size", size).with("filter", filter).with("fields", fields).into()
    }

    fn text<'a>(answer: &'a Json, name: &str) -> &'a str {
        answer.get(name).and_then(Json::text).unwrap()
    }

    #[test]
    fn save_check_move_and_pick_up_a_draft() {
        let (folder, label) = recording("test-label");
        let first = act(&label, "show", 0, Json::Null);
        assert_eq!((text(&first, "where"), text(&first, "notes")), ("frame 1 of 3  ·  t = 1.50 s  ·  0 labelled, 0 checked", "window test"));
        assert_eq!((text(&first, "ui_size"), text(&first, "filter"), text(&first, "drafter"), text(&first, "written")), ("unknown", "unknown", "no label yet", ""));

        let none = act(&label, "check", 0, Json::Null);
        assert_eq!(text(&none, "refused"), "save a label for this frame before marking it checked");
        let wrong = act(&label, "save and check", 0, form("ideal", "on", "level", "value", "forty"));
        assert_eq!(text(&wrong, "refused"), "level: 'forty' is not a number");
        assert!(!folder.0.join(labels::FILE).exists());

        let saved = act(&label, "save", 0, form("ideal", "on", "level", "value", "40"));
        assert_eq!((text(&saved, "message"), text(&saved, "drafter")), ("saved", "drafted by owner; not checked"));
        let checked = act(&label, "save and check", 0, form("ideal", "on", "level", "value", "41"));
        assert_eq!((text(&checked, "message"), text(&checked, "drafter")), ("checked by owner", "drafted by owner; checked by owner"));
        let found = labels::read(&Disk, &folder.0).unwrap();
        let found = found.get("frames/000001.png").unwrap();
        assert_eq!(found.get("values").unwrap().written(), "{\"level\": 41}");
        assert_eq!(found.get("display").unwrap().written(), "{\"ui_size\": \"ideal\", \"filter\": true}");
        assert_eq!(found.get("checked_by").and_then(Json::text), Some("owner"));

        // A draft that another program writes for the picture on the page
        let second = act(&label, "show", 1, Json::Null);
        let display = Object::new().with("ui_size", "default").with("filter", false);
        labels::save(&Disk, &folder.0, &labels::new("frames/000002.png", &display, "somebody").with("values", Object::new().with("hp", 7))).unwrap();
        let written = Json::parse_bytes(&answer(&label, "GET", "/written", HOST, "").1).unwrap();
        assert_ne!(text(&written, "written"), text(&second, "written"));
        let draft = act(&label, "show", 1, Json::Null);
        assert_eq!((text(&draft, "ui_size"), text(&draft, "filter"), text(&draft, "written")), ("default", "off", text(&written, "written")));
        assert_eq!(draft.get("fields").unwrap().get("hp").unwrap().written(), "{\"state\": \"value\", \"text\": \"7\"}");

        // Picture 1 is checked and picture 3 has no label, so the draft of picture 2 is next
        let next = act(&label, "next unchecked", 0, Json::Null);
        assert_eq!((next.get("index").and_then(Json::whole), text(&next, "message")), (Some(1), ""));
        let last = act(&label, "next unchecked", 1, Json::Null);
        assert_eq!((last.get("index").and_then(Json::whole), text(&last, "message")), (Some(1), "no unchecked label after this one"));
        assert_eq!(act(&label, "show", 9, Json::Null).get("index").and_then(Json::whole), Some(2));
    }

    #[test]
    fn the_pictures_are_whole_and_only_for_this_page() {
        let (_folder, label) = recording("test-label-pictures");
        let size = |path: &str| engine::png_files::decoded(&answer(&label, "GET", path, HOST, "").1).map(|pixels| (pixels.width(), pixels.height()));
        assert_eq!((size("/picture/2"), size("/bar/2")), (Some((64, 48)), Some((64, 6))));
        for (method, path, headers, status) in [
            ("GET", "/picture/3", HOST, "404"),
            ("GET", "/picture/../labels.jsonl", HOST, "404"),
            ("GET", "/picture/0", "Host: evil.example:8000\r\n", "403"),
            ("POST", "/do", "Host: 127.0.0.1:8000\r\nOrigin: http://evil.example\r\n", "403"),
            ("POST", "/done", "Host: 127.0.0.1:8000\r\n", "403"),
            ("POST", "/do", HOST, "400"),
            ("DELETE", "/do", HOST, "501"),
        ] {
            if method == "DELETE" {
                let request = format!("DELETE {path} HTTP/1.1\r\n{headers}\r\n");
                assert!(answered(&mut Cursor::new(request.into_bytes()), Place { port: 8000, here: true, also: None }, &label).unwrap().unwrap().starts_with(b"HTTP/1.0 501"));
                continue;
            }
            assert_eq!(answer(&label, method, path, headers, "{}").0, status, "{method} {path}");
        }
        assert!(!label.done.load(Ordering::SeqCst));
        assert_eq!(answer(&label, "POST", "/done", HOST, "{}").0, "200");
        assert!(label.done.load(Ordering::SeqCst));
    }
}
