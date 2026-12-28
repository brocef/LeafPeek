//! LeafPeek's web app on this computer (docs/displays.md): the built app, the view at `/view`, what the app sends at `/send`, the look, the items'
//! icons, and each plugin's own page. Follows `leafpeek/host/web_page.py`.
//!
//! No other web site can use it through your browser: every request must name one of the server's own addresses, and a message must come from the
//! server's own page (`quiet_server::own_host`, `own_post`). That is asked before anything else.

use std::borrow::Cow;
use std::io;
use std::net::Ipv4Addr;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use types::{Json, Object};

use crate::http::{Answer, Request, TEXT};
use crate::quiet_server::{NOT_FOUND, Place, Site, own_host, own_post, who};

/// The build's list of its files, written last by the build.
const RECORD: &str = "built-from.json";
const MISSING: &str = "The web app is missing from this copy of LeafPeek; reinstall it, or rebuild it with npm run build:app.";
const CSP: &str = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self'; frame-ancestors 'none'; \
                   base-uri 'none'; object-src 'none'; form-action 'none'";
const JSON: &str = "application/json; charset=utf-8";
/// The answer to a body that cannot be read.
pub const UNDERSTOOD: &str = "Not a message LeafPeek understands.";
/// Bytes; a longer body is refused unread.
const LONGEST_BODY: usize = 10_000;

/// Why a message was not taken.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Refused {
    /// With this sentence, which the page shows.
    Because(String),
    NotUnderstood,
}

/// What the page needs of the host.
pub trait Host: Send + Sync {
    fn view(&self) -> Json;

    /// An icon's file, or None when this version of it is not here.
    fn icon(&self, item: i64, version: &str) -> Option<Arc<[u8]>>;

    /// The page that a plugin has of its own; None without one, for a name that is no plugin's, and when nobody can tell.
    fn page(&self, plugin: &str) -> Option<PathBuf>;

    fn send(&self, message: Json) -> Result<(), Refused>;
}

impl Host for host::core::Host {
    fn view(&self) -> Json {
        self.view().into()
    }

    fn icon(&self, item: i64, version: &str) -> Option<Arc<[u8]>> {
        self.icon(item, version)
    }

    fn page(&self, plugin: &str) -> Option<PathBuf> {
        if let Some(Ok(host::core::Page::Own(page))) = self.page(plugin) { Some(page) } else { None }
    }

    fn send(&self, message: Json) -> Result<(), Refused> {
        self.send(&message).map_err(Refused::Because)
    }
}

/// LeafPeek's own controls, where the program has them. `here`: whether the page is on this computer, which alone may use them.
pub trait Controls: Send + Sync {
    fn view(&self, here: bool) -> Json;

    fn ask(&self, message: Json, here: bool) -> Result<(), Refused>;

    /// Hands on a message for the host, unless LeafPeek is shutting down.
    fn pass_on(&self, host: &dyn Host, message: Json) -> Result<(), Refused>;
}

pub struct WebPage {
    pub host: Arc<dyn Host>,
    pub controls: Option<Arc<dyn Controls>>,
    pub app: App,
}

/// Where the built app is.
pub enum App {
    /// While LeafPeek is worked on: read anew for each request, so a rebuild shows with the next load.
    Folder(PathBuf),
    /// In a release: each file by its path in that folder, the build's list among them.
    Inside(&'static [(&'static str, &'static [u8])]),
}

impl App {
    /// The build's list or a file that it lists; None when it cannot be read.
    fn read(&self, path: &str) -> Option<Cow<'static, [u8]>> {
        match self {
            Self::Folder(folder) => std::fs::read(folder.join(path)).ok().map(Cow::Owned),
            Self::Inside(files) => files.iter().find(|(name, _)| *name == path).map(|(_, data)| Cow::Borrowed(*data)),
        }
    }

    /// Whether a path can only name a file of the app; what is inside the program has no other.
    fn holds(&self, path: &str) -> bool {
        match self {
            Self::Folder(folder) => is_inside(folder, path),
            Self::Inside(_) => true,
        }
    }

    /// The build's files; None when the list is missing, cannot be read, or is no such list.
    fn outputs(&self) -> Option<Object> {
        let record = Json::parse(std::str::from_utf8(&self.read(RECORD)?).ok()?).ok()?;
        let outputs = record.get("outputs")?.object()?;
        outputs.iter().all(|(_, hashed)| matches!(hashed, Json::Text(_) | Json::HalfLetter(_))).then(|| outputs.clone())
    }
}

impl Site for WebPage {
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        let host = request.header("Host");
        Ok(match request.method.as_str() {
            "GET" if own_host(host, place.port, place.also) => Some(self.get(request, place.here)),
            "POST" if own_post(host, request.header("Origin"), place.port, place.also) => Some(self.post(request, place.here, body)?),
            "GET" | "POST" => Some(Answer::empty(403)),
            _ => None,
        })
    }
}

impl WebPage {
    /// By the path exactly as it was sent: nothing is decoded or joined, so neither `..` nor `%2e%2e` can name a file. Only a plugin's name is decoded,
    /// and then only looked up.
    fn get(&self, request: &Request, here: bool) -> Answer {
        let path = request.path.as_str();
        match path {
            "/view" => self.view(here),
            "/look.css" => Answer::new(200, include_str!("../../../leafpeek/look/look.css"), "text/css; charset=utf-8"),
            "/look.json" => Answer::new(200, include_str!("../../../leafpeek/look/look.json"), JSON),
            "/mark.svg" => Answer::new(200, include_str!("../../../leafpeek/look/mark.svg"), "image/svg+xml; charset=utf-8"),
            "/" => self.app_file("index.html", true),
            _ if path.starts_with("/item-icons/") => self.icon(request),
            _ => match path.strip_prefix("/plugins/") {
                Some(name) => self.own_page(name),
                None => self.app_file(path.strip_prefix('/').unwrap_or(path), false),
            },
        }
    }

    fn view(&self, here: bool) -> Answer {
        let mut view = self.host.view();
        if let (Some(controls), Json::Object(view)) = (&self.controls, &mut view) {
            view.set("controls", controls.view(here));
        }
        Answer::new(200, view.written(), JSON)
    }

    /// An icon, or 404 for anything but the address of one that is here. A changed icon has another address, so a browser may keep this one for good.
    /// Another web site is told nothing, or it could learn which icons are kept: a browser says in `Sec-Fetch-Site` which site asks.
    fn icon(&self, request: &Request) -> Answer {
        let own = matches!(request.header("Sec-Fetch-Site"), None | Some("same-origin" | "none"));
        let icon = icon_asked(&request.path).filter(|_| own).and_then(|(item, version)| self.host.icon(item, version));
        match icon {
            Some(icon) => Answer::new(200, &*icon, "image/png").with("Cache-Control", "private, max-age=31536000, immutable"),
            None => Answer::empty(404),
        }
        .with("Cross-Origin-Resource-Policy", "same-origin")
    }

    /// One of the build's files, or 404 for a path that the build did not list; 500 when the list or the file cannot be read, and when the list lacks a
    /// file that is `needed`.
    fn app_file(&self, path: &str, needed: bool) -> Answer {
        let missing = || Answer::new(500, MISSING, TEXT);
        let Some(outputs) = self.app.outputs() else { return missing() };
        if !outputs.has(path) {
            return if needed { missing() } else { Answer::empty(404) };
        }
        if !self.app.holds(path) {
            return Answer::empty(404);
        }
        self.app.read(path).map_or_else(missing, |body| Answer::new(200, body, kind(path)).with("Content-Security-Policy", CSP))
    }

    /// A plugin's own page, shut off from everything but its scripts; 404 for a name that does not decode or that nobody has, for a plugin without a page
    /// of its own, and for a page that cannot be read.
    fn own_page(&self, sent: &str) -> Answer {
        let page = unquoted(sent).and_then(|name| self.host.page(&name)).and_then(|page| std::fs::read(page).ok());
        page.map_or_else(|| Answer::empty(404), |page| Answer::new(200, page, "text/html; charset=utf-8").with("Content-Security-Policy", "sandbox allow-scripts"))
    }

    fn post(&self, request: &Request, here: bool, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Answer> {
        let message = match length(request.header("Content-Length")) {
            Some(length) => Json::parse_bytes(&body(length)?).ok(),
            None => None, // unread, so that nothing waits for a body that does not come
        };
        Ok(match message.map_or(Err(Refused::NotUnderstood), |message| self.take(message, here)) {
            Ok(()) => Answer::empty(204),
            Err(Refused::Because(why)) => Answer::new(400, why, TEXT),
            Err(Refused::NotUnderstood) => Answer::new(400, UNDERSTOOD, TEXT),
        })
    }

    fn take(&self, message: Json, here: bool) -> Result<(), Refused> {
        match &self.controls {
            None => self.host.send(message),
            Some(controls) if message.get("type").and_then(Json::text) == Some("control") => controls.ask(message, here),
            Some(controls) => controls.pass_on(&*self.host, message),
        }
    }
}

/// A body's length, or None for one that is not read: not plain digits, more digits than the longest has, or above it. Reading only the start of a
/// longer one would carry out a message that spaces had pushed past the limit.
fn length(sent: Option<&str>) -> Option<usize> {
    let sent = sent.filter(|sent| sent.len() <= LONGEST_BODY.to_string().len() && sent.bytes().all(|digit| digit.is_ascii_digit()))?;
    sent.parse().ok().filter(|length| *length <= LONGEST_BODY)
}

/// The item and the version in `/item-icons/<item>-<version>.png`: at most 16 digits, the first not 0, and 8 hexadecimal digits in small letters. There
/// is no other way to write an icon's address.
fn icon_asked(path: &str) -> Option<(i64, &str)> {
    let (item, version) = path.strip_prefix("/item-icons/")?.strip_suffix(".png")?.split_once('-')?;
    let fits = !item.starts_with('0') && item.len() <= 16 && item.bytes().all(|digit| digit.is_ascii_digit());
    let fits = fits && version.len() == 8 && version.bytes().all(|digit| matches!(digit, b'0'..=b'9' | b'a'..=b'f'));
    Some((item.parse().ok().filter(|_| fits)?, version))
}

/// Whether a listed path names a file inside `app`: relative, with no `..`, `.` or empty part, no backslash and no colon (on Windows `C:` names a drive,
/// and `name:stream` a file's hidden stream), and whose real place, links followed, is in `app`. A file that is not there is let through: reading it
/// then fails. A link to nothing is refused, wherever it leads (Python answers 500 for one that leads into `app`).
fn is_inside(app: &Path, path: &str) -> bool {
    if path.contains(['\\', ':']) || path.split('/').any(|part| matches!(part, "" | "." | "..")) {
        return false;
    }
    let Ok(folder) = app.canonicalize() else { return false };
    match app.join(path).canonicalize() {
        Ok(place) => place.starts_with(folder),
        Err(error) => files::meant(&error) == io::ErrorKind::NotFound && !app.join(path).is_symlink(),
    }
}

fn kind(path: &str) -> &'static str {
    match Path::new(path).extension().and_then(|end| end.to_str()).map(str::to_lowercase).as_deref() {
        Some("html") => "text/html; charset=utf-8",
        Some("js") => "text/javascript; charset=utf-8",
        Some("css") => "text/css; charset=utf-8",
        Some("svg") => "image/svg+xml; charset=utf-8",
        Some("json") => JSON,
        Some("png") => "image/png",
        _ => "application/octet-stream",
    }
}

/// A text without its `%20`, as Python's `unquote`: a `%` without two digits stays. None when what comes out is not UTF-8.
fn unquoted(sent: &str) -> Option<String> {
    let (mut made, mut rest) = (Vec::new(), sent.as_bytes());
    while let Some((&byte, after)) = rest.split_first() {
        let decoded = after.first_chunk::<2>().filter(|_| byte == b'%').and_then(|digits| {
            let [high, low] = digits.map(|digit| char::from(digit).to_digit(16));
            u8::try_from(high? * 16 + low?).ok()
        });
        made.push(decoded.unwrap_or(byte));
        rest = if decoded.is_some() { after.get(2..).unwrap_or_default() } else { after };
    }
    String::from_utf8(made).ok()
}

/// Where a browser on this computer finds the page.
pub fn address(port: u16) -> String {
    format!("http://127.0.0.1:{port}")
}

/// What is printed once the page is there: where the app is, and who else it is for. `network` is what `network_address` found.
pub fn started(port: u16, peers: &[Ipv4Addr], network: Option<Ipv4Addr>) -> Vec<String> {
    let mut said = vec![format!("The plugins are at {}", address(port))];
    if !peers.is_empty() {
        let place = network.map_or_else(|| format!("{NOT_FOUND} on port {port},"), |found| format!("http://{found}:{port}"));
        let (listed, them) = who(peers);
        said.push(format!(
            "Also on the home network, with no password, at {place} for {listed} only: anyone using {them} can open the plugins' pages and use them, including \
             turning plugins on or off and changing settings."
        ));
    }
    said
}
