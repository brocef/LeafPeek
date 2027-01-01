//! What Rust answers to the cases of the book `server` (`tools/answers_server.py`): the page's server, the overlay's connection with a page, the items'
//! icons, the logs, what the view says is being read, a report's readings and the diagnostics. What is asked stands in the script, function by function.

use std::collections::HashMap;
use std::io;
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use files::Disk;
use server::diagnostics::{self, Keep, Seen, Watcher};
use server::item_icons;
use server::page_link::{self, Asked, By, Code, Hello};
use server::quiet_server::{self, Place};
use server::web_page::{App, Controls, Host, Refused, WebPage};
use telling::logs::{self, Around, Failures, Hiding, Level, Lines, LogFile, Moment, Record};
use telling::now::{self, ItemRead, Known, Looked, Now, Part, SellerRead, Told, Values};
use telling::readings_file::{self, Kept};
use types::{Data, Event, Json, Object, ReadArea, UnreadPart};

use python::sha256;

use crate::cases::Otherwise;

type Answer = Result<Json, String>;

/// The look's files name the command that writes them, and Python's is gone: it is `cargo dev look` now. Nothing else in them differs. Whoever changes the look puts the new sums here.
/// Python wrote the book on a Mac, where `\` is a letter like any other and a plugin can be called `a\b`. On Windows it stands between two folders, so there is no such plugin.
pub const OTHERWISE: &[Otherwise] = &[
    (
        "page",
        "GET /look.css",
        r#"{"first": "HTTP/1.0 200 OK", "headers": ["Content-Type: text/css; charset=utf-8", "Content-Length: 3027", "Cache-Control: no-store"], "body": {"sha256": "2fafd361aec2f330d0868a137457588f329c043e491eb68eba35860e107dd336", "length": 3027}, "taken": []}"#,
    ),
    (
        "page",
        "GET /look.json",
        r#"{"first": "HTTP/1.0 200 OK", "headers": ["Content-Type: application/json; charset=utf-8", "Content-Length: 5324", "Cache-Control: no-store"], "body": {"sha256": "ac069d2d4506c41cee4dc3d1510491bf150745f0624c1bb6fe0d50019320b02c", "length": 5324}, "taken": []}"#,
    ),
    (
        "page",
        "GET /mark.svg",
        r#"{"first": "HTTP/1.0 200 OK", "headers": ["Content-Type: image/svg+xml; charset=utf-8", "Content-Length: 590", "Cache-Control: no-store"], "body": {"sha256": "a102621e1bcc7c26de78dfb678aa31bd2d2804f4f3c96eb9ad2f6a4f1bb55e15", "length": 590}, "taken": []}"#,
    ),
    #[cfg(windows)]
    ("place", r"'a\\b'", r#"{"error": "'a\\\\b' is not the name of a plugin"}"#),
];

pub fn answer(function: &str, given: &Json) -> Answer {
    let of = Given(given);
    Ok(match function {
        "page" => page(of)?,
        "names" => names(of)?,
        "address" => {
            let home = quiet_server::home_address(of.text("text")?).map(|address| address.to_string());
            Object::new().with("home", home).with("here", quiet_server::this_computer(of.text("text")?)).into()
        }
        "network" => network(of)?,
        "link request" => link_request(of)?,
        "page address" => page_link::page_address(of.text("given")?).map_or_else(|| error(&page_link::NOT_A_PAGE.replace("leafpeek-overlay:", "leafpeek overlay:")), Json::from), // the program has a name of its own now
        "proofs" => proofs(of)?,
        "written" => of.text("given").is_ok_and(page_link::is_written).into(),
        "message" => message(of)?,
        "picture" => match item_icons::written_again(&bytes(of.text("file")?)).map(|file| item_icons::decoded(&file)) {
            Err(why) => error(why),
            Ok(None) => return Err("the picture that was written cannot be read".to_string()),
            Ok(Some(found)) => Object::new().with("height", found.height as i64).with("width", found.width as i64).with("pixels", sha256::of(&found.data)).into(),
        },
        "icon address" => item_icons::address(of.whole("item")?).into(),
        "stamp" => {
            let moment = Moment { seconds: of.number("seconds")?, offset: of.whole("offset")? as i32 };
            Object::new().with("stamp", moment.stamp()).with("iso", moment.iso()).into()
        }
        "log line" => log_line(of),
        "log file" => log_file(of)?,
        "place" => place(of)?,
        "shown" => logs::shown(Path::new(of.text("path")?), of.maybe("home").map(Path::new)).into(),
        "started" => logs::started_line(of.text("what")?, "VERSION", None).into(),
        "sentences" => {
            let parts: Vec<Part> = of.list("parts").iter().map(|one| Ok(Part::from(&unread(one)?))).collect::<Result<_, String>>()?;
            let said = |one: now::Said| Json::from(vec![one.panel.into(), one.part.into(), one.text.into(), one.todo.into(), one.short.into(), Json::Bool(one.worn)]);
            now::sentences(of.text("panel")?, &parts).into_iter().map(said).collect()
        }
        "now" => what_is_read(of)?,
        "readings" => readings(of)?,
        "watcher" => watcher(of)?,
        "notice" => {
            let (text, tone) = diagnostics::notice((of.text("told")?, of.number("ago")?), of.text("saving")?, of.text("failed")?);
            vec![text, tone.to_string()].into()
        }
        _ => return Err("Rust does not know this function".to_string()),
    })
}

/// The arguments of a case.
#[derive(Clone, Copy)]
struct Given<'a>(&'a Json);

impl<'a> Given<'a> {
    fn maybe(self, name: &str) -> Option<&'a str> {
        self.0.get(name).and_then(Json::text)
    }

    fn text(self, name: &str) -> Result<&'a str, String> {
        self.maybe(name).ok_or_else(|| format!("no text {name}"))
    }

    fn whole(self, name: &str) -> Result<i64, String> {
        self.0.get(name).and_then(Json::whole).ok_or_else(|| format!("no whole number {name}"))
    }

    fn number(self, name: &str) -> Result<f64, String> {
        self.0.get(name).and_then(Json::number).ok_or_else(|| format!("no number {name}"))
    }

    /// False also without it.
    fn is(self, name: &str) -> bool {
        self.0.get(name) == Some(&Json::Bool(true))
    }

    /// Empty also without it.
    fn list(self, name: &str) -> &'a [Json] {
        self.0.get(name).and_then(Json::list).unwrap_or_default()
    }

    /// The names and values of an object; none also without it.
    fn fields(self, name: &str) -> Vec<(&'a str, &'a Json)> {
        self.0.get(name).and_then(Json::object).map(|object| object.iter().collect()).unwrap_or_default()
    }
}

fn error(why: &str) -> Json {
    Object::new().with("error", why).into()
}

/// The bytes that a text of the book stands for, one for each letter.
fn bytes(text: &str) -> Vec<u8> {
    text.chars().filter_map(|letter| u8::try_from(u32::from(letter)).ok()).collect()
}

fn letters(data: &[u8]) -> String {
    data.iter().map(|&byte| char::from(byte)).collect()
}

/// Long bytes by their checksum.
fn short(data: &[u8]) -> Json {
    if data.len() <= 300 { letters(data).into() } else { Object::new().with("sha256", sha256::of(data)).with("length", data.len() as i64).into() }
}

/// For what the program has as constants, such as a reader's name.
fn constant(text: &str) -> &'static str {
    Box::leak(text.to_string().into_boxed_str())
}

/// A folder of a case, which goes with it.
struct Folder(PathBuf);

impl Folder {
    /// With these files in it; null is a folder.
    fn with(files: Vec<(&str, &Json)>, links: Vec<(&str, &Json)>) -> io::Result<Self> {
        static NUMBER: AtomicU64 = AtomicU64::new(0);
        let made = std::env::temp_dir().join(format!("leafpeek-dev-server-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
        std::fs::create_dir_all(&made)?;
        let made = Self(made.canonicalize()?);
        for (name, content) in files {
            let path = made.0.join(name);
            std::fs::create_dir_all(path.parent().unwrap_or(&made.0))?;
            if let Some(content) = content.text() { std::fs::write(path, bytes(content))? } else { std::fs::create_dir(path)? }
        }
        for (name, target) in links {
            link(target.text().unwrap_or_default(), &made.0.join(name))?;
        }
        Ok(made)
    }

    /// A message without the folder's own name, which is another one each time; within an error Python doubles each `\\`.
    fn hidden(&self, text: &str) -> String {
        let own = self.0.display().to_string();
        text.replace(&own.replace('\\', r"\\"), "<folder>").replace(&own, "<folder>")
    }

    fn below(&self, path: &Path) -> String {
        path.strip_prefix(&self.0).unwrap_or(path).display().to_string()
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0); // in the system's folder for what is not kept
    }
}

#[cfg(unix)]
fn link(target: &str, path: &Path) -> io::Result<()> {
    std::os::unix::fs::symlink(target, path)
}

/// Windows lets only few users make a link. Without it the page's cases are asked all the same; the few that ask for a link then differ, and only they.
#[cfg(windows)]
fn link(target: &str, path: &Path) -> io::Result<()> {
    const NOT_ALLOWED: i32 = 1314;
    match std::os::windows::fs::symlink_file(target.replace('/', "\\"), path) {
        Err(error) if error.raw_os_error() == Some(NOT_ALLOWED) => Ok(()),
        made => made,
    }
}

fn told<E: std::fmt::Display>(error: E) -> String {
    error.to_string()
}

// ------------------------------------------------------------------------------------------------------------- the page's server

/// A host, and LeafPeek's own controls, that only keep what they are given.
#[derive(Default)]
struct Keeps {
    view: Json,
    icons: HashMap<String, Vec<u8>>,
    pages: HashMap<String, PathBuf>,
    taken: Mutex<Vec<Json>>,
}

impl Keeps {
    fn keep(&self, what: Json) {
        self.taken.lock().unwrap_or_else(PoisonError::into_inner).push(what);
    }

    fn take(&self, by: &str, message: Json) -> Result<(), Refused> {
        match message.get("type").and_then(Json::text) {
            Some("refuse") => return Err(Refused::Because("core's sm\u{f8}r must be 1".to_string())),
            Some("break") => return Err(Refused::NotUnderstood),
            _ => self.keep(vec![by.into(), message].into()),
        }
        Ok(())
    }
}

impl Host for Keeps {
    fn view(&self) -> Json {
        self.view.clone()
    }

    fn icon(&self, item: i64, version: &str) -> Option<Arc<[u8]>> {
        self.icons.get(&format!("{item}-{version}")).map(|icon| icon.as_slice().into())
    }

    fn page(&self, plugin: &str) -> Option<PathBuf> {
        self.pages.get(plugin).cloned()
    }

    fn send(&self, message: Json) -> Result<(), Refused> {
        self.take("send", message)
    }
}

impl Controls for Keeps {
    fn view(&self, here: bool) -> Json {
        Object::new().with("here", here).into()
    }

    fn ask(&self, message: Json, here: bool) -> Result<(), Refused> {
        self.keep(vec!["ask".into(), here.into(), message].into());
        Ok(())
    }

    fn pass_on(&self, _: &dyn Host, message: Json) -> Result<(), Refused> {
        self.take("pass on", message)
    }
}

fn page(of: Given) -> Answer {
    let folder = Folder::with(of.fields("files"), of.fields("links")).map_err(told)?;
    let keeps = Arc::new(Keeps {
        view: of.0.get("view").cloned().unwrap_or(Json::Null),
        icons: of.fields("icons").into_iter().map(|(name, icon)| (name.to_string(), bytes(icon.text().unwrap_or_default()))).collect(),
        pages: of.fields("pages").into_iter().filter_map(|(name, page)| Some((name.to_string(), folder.0.join(page.text()?)))).collect(),
        taken: Mutex::default(),
    });
    let controls = of.is("controls").then(|| Arc::clone(&keeps) as Arc<dyn Controls>);
    let site = WebPage { host: Arc::clone(&keeps) as Arc<dyn Host>, controls, app: App::Folder(folder.0.join("app")) };
    let place = Place { port: 8770, here: of.0.get("here") != Some(&Json::Bool(false)), also: of.maybe("also").and_then(|also| also.parse().ok()) };
    let sent = quiet_server::answered(&mut bytes(of.text("request")?).as_slice(), place, &site).map_err(told)?.unwrap_or_default();
    let taken = std::mem::take(&mut *keeps.taken.lock().unwrap_or_else(PoisonError::into_inner));
    Ok(answer_of(&sent).with("taken", taken).into())
}

fn answer_of(sent: &[u8]) -> Object {
    let text = letters(sent);
    let Some((head, body)) = text.split_once("\r\n\r\n").filter(|(head, _)| head.starts_with("HTTP/")) else { return Object::new().with("bare", short(sent)) };
    let (first, headers) = head.split_once("\r\n").unwrap_or((head, ""));
    let headers: Vec<_> = headers.split("\r\n").collect();
    if headers.contains(&"Connection: close") {
        return Object::new().with("refused", first.split(' ').nth(1).and_then(|status| status.parse::<i64>().ok()));
    }
    Object::new().with("first", first).with("headers", headers).with("body", short(&bytes(body)))
}

fn names(of: Given) -> Answer {
    let (host, origin, port) = (of.maybe("host"), of.maybe("origin"), of.whole("port")? as u16);
    let also: Option<Ipv4Addr> = of.maybe("also").and_then(|also| also.parse().ok());
    Ok(Object::new().with("host", quiet_server::own_host(host, port, also)).with("post", quiet_server::own_post(host, origin, port, also)).into())
}

fn network(of: Given) -> Answer {
    let given: Vec<_> = of.list("given").iter().filter_map(Json::text).map(str::to_string).collect();
    Ok(match quiet_server::network_list(&given, "leafpeek run", of.maybe("share")) {
        Err(why) => error(&why),
        Ok(found) => {
            let (listed, them) = quiet_server::who(&found);
            let addresses: Vec<_> = found.iter().map(ToString::to_string).collect();
            Object::new().with("listed", addresses).with("who", vec![listed, them.to_string()]).into()
        }
    })
}

// ------------------------------------------------------------------------------------------------------------- the overlay's connection

fn link_request(of: Given) -> Answer {
    let found = page_link::asked(&bytes(of.text("sent")?), of.text("address")?, of.whole("port")? as u16);
    let became = |what: Json| Object::new().with("became", what);
    Ok(match found {
        Asked::More => became("more".into()),
        Asked::Silent => became("silent".into()),
        Asked::NotAllowed => became(403.into()),
        Asked::Wrong => became(400.into()),
        Asked::Taken(accept, length) => became(101.into()).with("accept", accept).with("length", length as i64),
    }
    .into())
}

fn proofs(of: Given) -> Answer {
    let secret = page_link::read_back(of.text("secret")?).ok_or("no secret")?;
    let (address, port, n, m) = (of.text("address")?, of.whole("port")? as u16, of.text("n")?, of.text("m")?);
    let mut made = Object::new();
    for word in ["overlay", "page", "key"] {
        made.set(word, page_link::proof(&secret, word, address, port, n, m));
    }
    Ok(made.with("written", page_link::written(&secret)).with("address", Code::of(secret, 0.0).address(address)).into())
}

fn message(of: Given) -> Answer {
    let found = page_link::message(of.text("text")?);
    let hello = found.as_ref().and_then(Hello::of).map(|hello| {
        let by = if hello.by == By::Code { "code" } else { "key" };
        Object::new().with("by", by).with("n", hello.n).with("link", hello.link.cmp(&1) as i64)
    });
    let proof = found.as_ref().and_then(page_link::proof_in).map(str::to_string);
    let found = found.map(Json::Object);
    let fits = found.as_ref().map(page_link::fits);
    Ok(Object::new().with("message", found.map(|found| found.written())).with("hello", hello).with("proof", proof).with("fits", fits).into())
}

// ------------------------------------------------------------------------------------------------------------- the logs

struct Hide;

impl Hiding for Hide {
    fn start(&self, text: &str, theirs: bool, longest: usize, cut: bool) -> (String, bool) {
        let start: String = text.chars().take(longest).collect();
        (start.replace("secret", if theirs { "theirs" } else { "ours" }), cut || text.chars().count() > longest)
    }

    fn whole(&self, text: &str, longest: usize) -> String {
        text.chars().take(longest).collect::<String>().replace("secret", "trace")
    }
}

const BEGAN: Moment = Moment { seconds: 0.0, offset: 0 };

fn log_line(of: Given) -> Json {
    let level = [Level::Debug, Level::Info, Level::Warning, Level::Error, Level::Critical];
    let level = level.into_iter().find(|level| of.maybe("level").is_some_and(|name| format!("{level:?}").to_uppercase() == name)).unwrap_or(Level::Info);
    let mut record = Record::new(level, of.maybe("part").unwrap_or("host.host"), of.maybe("text").unwrap_or_default());
    (record.trace, record.theirs, record.cut) = (of.maybe("trace").map(str::to_string), of.is("theirs"), of.is("cut"));
    let hide = of.is("hide").then(|| Arc::new(Hide) as Arc<dyn Hiding>);
    let lines = Lines { plain: of.is("plain"), hide, home: Some(of.maybe("home").unwrap_or("/home/player").into()) };
    short(lines.format(&record, BEGAN).as_bytes())
}

fn log_file(of: Given) -> Answer {
    let folder = Folder::with(of.fields("files"), Vec::new()).map_err(told)?;
    let (clock, said) = (Arc::new(Mutex::new(0.0)), Arc::new(Mutex::new(Vec::new())));
    let (reads, says) = (Arc::clone(&clock), Arc::clone(&said));
    let failures = Failures::new(Box::new(move |text| says.lock().unwrap_or_else(PoisonError::into_inner).push(text.to_string())));
    let clock_now = Arc::new(move || *reads.lock().unwrap_or_else(PoisonError::into_inner));
    let around = Around { files: Arc::new(Disk), now: Arc::new(|| BEGAN), clock: clock_now, failures: Arc::new(failures) };
    let lines = Lines { plain: of.0.get("plain") != Some(&Json::Bool(false)), hide: None, home: Some("/home/player".into()) };
    let log = LogFile::new(around, &folder.0.join("logs/core.log"), (of.whole("kb")? as u64, of.whole("kept")? as usize), None, lines);
    for step in of.list("steps") {
        match step.list().unwrap_or_default() {
            [what, at, text] if what.text() == Some("write") => {
                *clock.lock().unwrap_or_else(PoisonError::into_inner) = at.number().unwrap_or_default();
                log.write(&Record { part: "host.logs".to_string(), ..Record::plain(text.text().unwrap_or_default(), false, false) });
            }
            [what, name] => {
                let path = folder.0.join(name.text().unwrap_or_default());
                let done = match what.text() {
                    Some("folder") => std::fs::create_dir_all(path.join("full")),
                    _ => std::fs::remove_dir_all(path),
                };
                done.map_err(told)?;
            }
            _ => log.close(),
        }
    }
    let mut there = Object::new();
    for path in all_files(&folder.0).map_err(told)? {
        there.set(folder.below(&path), short(&std::fs::read(&path).map_err(told)?));
    }
    let said: Vec<_> = said.lock().unwrap_or_else(PoisonError::into_inner).iter().map(|text| folder.hidden(text)).collect();
    Ok(Object::new().with("files", there).with("said", said).into())
}

fn all_files(folder: &Path) -> io::Result<Vec<PathBuf>> {
    let mut found = Vec::new();
    for entry in std::fs::read_dir(folder)? {
        let path = entry?.path();
        if path.is_dir() { found.extend(all_files(&path)?) } else { found.push(path) }
    }
    Ok(found)
}

fn place(of: Given) -> Answer {
    let folder = Folder::with(of.fields("files"), Vec::new()).map_err(told)?;
    Ok(match logs::place(of.text("owner")?, (!of.is("away")).then_some(&*folder.0), &Disk) {
        Err(why) => error(&why),
        Ok((path, text)) => Object::new().with("path", path.map(|path| folder.below(&path))).with("text", text).into(),
    })
}

// ------------------------------------------------------------------------------------------------------------- what is being read

fn known(value: &Json) -> Known {
    match value {
        Json::Whole(number) => Known::Whole(*number),
        _ => Known::Word(value.text().unwrap_or_default().to_string()),
    }
}

fn facts(given: &Json) -> Vec<(String, Known)> {
    let one = |fact: &Json| if let Some([name, value]) = fact.list() { Some((name.text()?.to_string(), known(value))) } else { None };
    given.list().unwrap_or_default().iter().filter_map(one).collect()
}

fn unread(given: &Json) -> Result<UnreadPart, String> {
    let Some([reader, part, code, its]) = given.list() else { return Err("no part".to_string()) };
    let [reader, part, code] = [reader, part, code].map(|name| constant(name.text().unwrap_or_default()));
    let fact = |known: Known| match known {
        Known::Whole(number) => types::Fact::Whole(number),
        Known::Word(word) => types::Fact::Word(constant(&word)),
    };
    Ok(UnreadPart { reader, part, code, facts: facts(its).into_iter().map(|(name, value)| (constant(&name), fact(value))).collect(), place: None })
}

fn what_is_read(of: Given) -> Answer {
    let panels = [("level_badge", "status_bar"), ("exp_text", "status_bar"), ("somebody.names", "descriptions")];
    let mut now = Now::new(panels.into_iter().map(|(reader, panel)| (reader.to_string(), panel.to_string())).collect());
    let mark = |mark: &Json| {
        let its = mark.list()?;
        let [reader, part, code] = [0, 1, 2].map(|at| its.get(at).and_then(Json::text).unwrap_or_default().to_string());
        Some(Told { code: (reader, part, code), facts: its.get(3).map(facts) })
    };
    let tells = |(plugin, its): (&str, &Json)| {
        let its = its.object().into_iter().flat_map(Object::iter);
        let its = its.map(|(at, marks)| (at.parse().unwrap_or_default(), marks.list().unwrap_or_default().iter().filter_map(mark).collect()));
        (plugin.to_string(), its.collect())
    };
    let telling: Vec<_> = of.fields("telling").into_iter().map(tells).collect();
    let (mut looked, mut answers) = (Looked::default(), Vec::new());
    for step in of.list("steps") {
        let step = Given(step);
        let time = step.0.get("time").and_then(Json::number);
        let parts = |name| step.list(name).iter().map(unread).collect::<Result<Vec<_>, _>>();
        if !step.is("again") {
            looked = Looked {
                number: looked.number + 1,
                time,
                taken: !step.is("untaken"),
                over: step.is("over"),
                areas: step.list("areas").iter().filter_map(area).collect(),
                unread: parts("unread")?,
                perhaps: parts("perhaps")?,
            };
        }
        let seen = !step.is("unseen");
        let (seller, item) = (step.0.get("seller").and_then(Json::truth), step.maybe("item"));
        let some = step.0.get("newest").is_some() || seller.is_some() || item.is_some();
        let item = match item {
            Some("name") => Some(ItemRead::Name),
            Some("stats") => Some(ItemRead::Stats),
            _ => None,
        };
        let newest = step.0.get("newest").and_then(Json::number).or(time).filter(|_| some);
        now.see(
            &looked,
            Values { newest, seller: seller.filter(|_| seen).map(|read| if read { SellerRead::Read } else { SellerRead::Unread { covered: None } }), item: item.filter(|_| seen) },
        );
        let entries: Json = now.entries(&telling).iter().map(Json::from).collect();
        answers.push(Object::new().with("missed", now.missed()).with("entries", entries));
    }
    Ok(answers.into())
}

/// A reader with an area, and the reason why it read nothing.
fn area(given: &Json) -> Option<(&'static str, &'static str)> {
    if let Some([name, reason]) = given.list() { Some((constant(name.text()?), constant(reason.text()?))) } else { None }
}

// ------------------------------------------------------------------------------------------------------------- a report's readings

fn readings(of: Given) -> Answer {
    let given = Given(of.0.get("kept").ok_or("nothing kept")?);
    let mut kept = Kept { time: given.number("time")?, width: given.whole("width")?, height: given.whole("height")?, pictures: "exact", ..Kept::default() };
    (kept.font_set, kept.pictures_from) = (given.text("font_set")?, given.maybe("pictures_from"));
    for one in given.list("readings").iter().filter_map(Json::list) {
        let [name, value, reason] = one else { return Err("no reading".to_string()) };
        kept.readings.push((name.text().unwrap_or_default(), value.clone(), reason.text().unwrap_or_default()));
    }
    for one in given.list("completed").iter().filter_map(Json::list) {
        let [name, value] = one else { return Err("no completed reading".to_string()) };
        kept.completed.push((name.text().unwrap_or_default(), value.clone()));
    }
    for one in given.list("areas").iter().filter_map(Json::list) {
        let [name, numbers, reason] = one else { return Err("no area".to_string()) };
        let numbers: Vec<_> = numbers.list().unwrap_or_default().iter().filter_map(Json::whole).collect();
        let [x, y, width, height, scale] = numbers[..] else { return Err("no numbers of an area".to_string()) };
        kept.areas.push((
            name.text().unwrap_or_default(),
            ReadArea { x, y, width, height, reason: constant(reason.text().unwrap_or_default()), scale, down: 0, across: 0, browser: false, exact: false },
        ));
    }
    for one in given.list("values").iter().filter_map(Json::list) {
        let [name, value, read_at, visible] = one else { return Err("no value".to_string()) };
        let (name, read_at) = (name.text().unwrap_or_default(), read_at.number().unwrap_or_default());
        kept.accepted.push(readings_file::Accepted { name, value: value.clone(), read_at, visible: *visible == Json::Bool(true) });
    }
    let readers: Vec<_> = of.list("readers").iter().filter_map(Json::text).collect();
    let plugins: Vec<_> = of.fields("plugins").into_iter().map(|(name, one)| (name, one.clone())).collect();
    let file = readings_file::readings_file(&kept, of.text("about")?, &readers, "NOW", "VERSION", &plugins);
    let (read, not) = readings_file::counted(&file);
    Ok(crate::newer::taken_out(Object::new().with("file", file.written()).with("counted", vec![read as i64, not as i64]).into()))
}

// ------------------------------------------------------------------------------------------------------------- the diagnostics

fn watcher(of: Given) -> Answer {
    let (mut watcher, mut answers) = (Watcher::new(of.is("record")), Vec::new());
    for step in of.list("steps") {
        let step = Given(step);
        let event = |one: &Json| {
            let Some([kind, data]) = one.list() else { return None };
            let data = data.object()?.iter().map(|(name, value)| (constant(name), Data::Text(value.text().unwrap_or_default().to_string()))).collect();
            Some(Event { kind: constant(kind.text()?), stint: 1, time: 0.0, sequence: 1, data, frequent: false })
        };
        let events: Vec<_> = step.list("events").iter().filter_map(event).collect();
        let areas: Vec<_> = step.list("areas").iter().filter_map(area).collect();
        let lines: Vec<_> = step.list("gain_unread").iter().filter(|_| !step.is("unseen")).map(Json::written).collect();
        let setting = |name| step.0.get("settings").and_then(|settings| settings.get(name)) != Some(&Json::Bool(false));
        let keep = watcher.step(&Seen {
            now: step.number("now")?,
            events: &events,
            areas: &areas,
            gain_unread: &lines,
            in_play: !(step.is("no_picture") || step.is("not_played") || step.is("before_play")),
            picture: !step.is("none_in_play"),
            messages: areas.iter().any(|(name, _)| *name == "gain_lines"),
            debug_pictures: setting("debug_pictures"),
            record_moments: setting("record_moments"),
            recording: step.is("recording"),
        });
        answers.push(keep.into_iter().map(kept).collect::<Json>());
    }
    Ok(answers.into())
}

fn kept(keep: Keep) -> Json {
    match keep {
        Keep::Recording { what, all } => Object::new().with("recording", what).with("all", all).into(),
        Keep::Picture { failed, messages, said } => {
            let failed: Vec<_> = failed.into_iter().map(|(name, reason)| Json::from(vec![name, reason])).collect();
            Object::new().with("failed", failed).with("messages", messages).with("said", said.unwrap_or_default()).into()
        }
    }
}
