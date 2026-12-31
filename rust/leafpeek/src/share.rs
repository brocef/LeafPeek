//! `leafpeek browser-share`: keeps a browser's screen sharing of the game running on this computer, for readers that come and go. Follows
//! `leafpeek/tools/browser_share.py`; the reader is in `shared_input.rs`.
//!
//! Chrome keeps a shared window only while the page that asked for it stays open. This program serves that page and holds the latest picture it sent, and
//! nothing else, only in memory. Other computers that `--network` names may read that picture and nothing else; the page, and the pictures it sends, are
//! taken from this computer alone.

use std::io;
use std::net::Ipv4Addr;
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::{Duration, Instant};

use host::core::locked;
use host::given::Clock;
use server::http::{Answer, Request, TEXT};
use server::quiet_server::{NOT_FOUND, Place, QuietServer, Site, network_address, own_host, own_post, who};
use system::place::Target;
use types::{Json, Object};

use crate::around::{Around, Done, Ended};
use crate::desktop::{Desktop, Tell, WAIT as OPENING};

const PAGE: &str = include_str!("../../../leafpeek/tools/browser_share.html");
pub const LOOK: &str = include_str!("../../../leafpeek/look/look.css");
/// Bytes of one picture.
const LARGEST: usize = 40_000_000;
/// Seconds for which a reader's question waits for a newer picture.
pub const WAIT: f64 = 2.0;
/// Seconds after which a picture is too old to give: the page has stopped sending.
const FRESH: f64 = 5.0;
/// What the page may tell about a picture; the first two are yes or no. "again": sent again unchanged; "worker": sent from the page's worker; "visible": the
/// page's visibilityState; "surface": the kind of share, in the browser's word; the times in milliseconds: from the frame before to this one, drawing it,
/// encoding it, and sending the last picture.
const ABOUT: [&str; 11] = ["browser", "surface", "format", "color_space", "png_ms", "again", "worker", "visible", "frame_gap_ms", "draw_ms", "send_ms"];
const YES_OR_NO: [&str; 2] = ["again", "worker"];
/// The X-LeafPeek header that readers send; a web page of another site cannot send it here.
pub const READER: &str = "reader";

#[derive(Clone)]
struct Latest {
    number: i64,
    at: f64,
    png: Arc<Vec<u8>>,
    /// What the page told of it, as JSON.
    about: String,
}

pub struct Share {
    /// Tells readers that the share was started again and counts from 1.
    id: String,
    clock: Clock,
    latest: Mutex<Option<Latest>>,
    changed: Condvar,
}

impl Share {
    /// `now`: seconds since 1970.
    pub fn new(now: f64, clock: Clock) -> Self {
        Self { id: format!("{now:.6}"), clock, latest: Mutex::default(), changed: Condvar::new() }
    }

    /// The number of the latest picture.
    fn arrived(&self) -> i64 {
        locked(&self.latest).as_ref().map_or(0, |latest| latest.number)
    }

    /// Keeps a picture from the page as the latest.
    pub(crate) fn put(&self, png: Vec<u8>, told: &Object) {
        let mut about = Object::new();
        for key in ABOUT {
            let Some(value) = told.get(key) else { continue };
            let value: Json = if YES_OR_NO.contains(&key) { (*value == Json::Bool(true)).into() } else { python::start(&crate::events::said(value), 200).into() };
            about.set(key, value);
        }
        let mut latest = locked(&self.latest);
        let number = latest.as_ref().map_or(1, |latest| latest.number + 1);
        *latest = Some(Latest { number, at: (self.clock)(), png: Arc::new(png), about: Json::Object(about).written() });
        self.changed.notify_all();
    }

    /// The latest picture if its number is above `number` and it is fresh, waiting up to `wait` seconds for one.
    fn after(&self, number: i64, wait: f64) -> Option<Latest> {
        let end = Instant::now() + Duration::from_secs_f64(wait);
        let mut latest = locked(&self.latest);
        loop {
            if let Some(found) = latest.as_ref().filter(|latest| latest.number > number && (self.clock)() - latest.at <= FRESH) {
                return Some(found.clone());
            }
            let left = end.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return None;
            }
            latest = self.changed.wait_timeout(latest, left).unwrap_or_else(PoisonError::into_inner).0;
        }
    }

    fn get(&self, request: &Request, place: Place) -> Answer {
        let (path, query) = request.path.split_once('#').map_or(request.path.as_str(), |(path, _)| path).split_once('?').unwrap_or((&request.path, ""));
        let another_way_in = !place.here && path != "/latest"; // another computer may only read the pictures
        if !own_host(request.header("Host"), place.port, place.also) || another_way_in {
            return Answer::empty(403);
        }
        match path {
            "/" => Answer::new(200, PAGE, "text/html; charset=utf-8"),
            "/look.css" => Answer::new(200, LOOK, "text/css; charset=utf-8"),
            "/latest" if request.header("X-LeafPeek") != Some(READER) => Answer::empty(403),
            "/latest" => {
                let after = query.split('&').find_map(|pair| pair.strip_prefix("after=")).filter(|after| !after.is_empty()).unwrap_or("0");
                let Ok(after) = after.parse() else { return Answer::empty(400) };
                self.after(after, WAIT).map_or_else(
                    || Answer::empty(204),
                    |found| Answer::new(200, found.png.to_vec(), "image/png").with("X-Number", found.number.to_string()).with("X-About", found.about),
                )
            }
            _ => Answer::empty(404),
        }
    }

    fn post(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Answer> {
        // Only this computer may send a picture, whatever Host and Origin say
        if !place.here || !own_post(request.header("Host"), request.header("Origin"), place.port, place.also) {
            return Ok(Answer::empty(403));
        }
        let body = match sent(request, body)? {
            Ok(body) => body,
            Err(refused) => return Ok(refused),
        };
        if request.path != "/picture" || !is_png(&body) {
            return Ok(Answer::new(400, "a PNG picture is needed", TEXT));
        }
        let told = request.header("X-About").and_then(|about| Json::parse(about).ok());
        self.put(body, told.as_ref().and_then(Json::object).unwrap_or(&Object::new()));
        Ok(Answer::empty(204))
    }
}

/// The body of what the page sent, or the answer that refuses it unread.
pub fn sent(request: &Request, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Result<Vec<u8>, Answer>> {
    let Some(length) = request.header("Content-Length").and_then(|length| length.trim().parse::<i64>().ok()) else { return Ok(Err(Answer::empty(411))) };
    let Some(length) = usize::try_from(length).ok().filter(|length| (1..=LARGEST).contains(length)) else { return Ok(Err(Answer::empty(413))) };
    let body = body(length)?;
    if body.len() < length {
        return Err(io::ErrorKind::UnexpectedEof.into()); // the page gave it up on its way, as it does when sharing stops
    }
    Ok(Ok(body))
}

/// Whether these are the first bytes of a PNG file.
pub fn is_png(body: &[u8]) -> bool {
    body.starts_with(b"\x89PNG\r\n\x1a\n")
}

/// Opens the address in the player's browser. The command has printed it, so nothing is said when that fails.
pub fn open(around: &Around, address: String) {
    let (opener, processes, home) = (around.opener.clone(), around.processes.clone(), Some(around.home.clone()));
    let desktop = Desktop { opener, processes, home, wait: OPENING, warn: Arc::new(|_| ()) };
    desktop.open(&Target::new(system::Place::Web, address), &(Arc::new(|_: &str| ()) as Tell));
}

impl Site for Share {
    fn answer(&self, request: &Request, place: Place, body: &mut dyn FnMut(usize) -> io::Result<Vec<u8>>) -> io::Result<Option<Answer>> {
        let answer = match request.method.as_str() {
            "GET" => self.get(request, place),
            "POST" => self.post(request, place, body)?,
            _ => return Ok(None),
        };
        Ok(Some(answer.with("Content-Security-Policy", "frame-ancestors 'none'").with("X-Share", self.id.clone())))
    }
}

/// What `--network` adds to the printout. `own`: this computer's address on the home network, when it is known.
fn network_line(peers: &[Ipv4Addr], own: Option<Ipv4Addr>, port: u16) -> String {
    let (listed, them) = who(peers);
    let run = match own {
        Some(found) => format!("leafpeek browser-app --share {found}:{port} --network."),
        None => format!("leafpeek browser-app --share ADDRESS:{port} --network, with {NOT_FOUND} as ADDRESS."),
    };
    format!(
        "Also on the home network, with no password, for {listed} only: any program on {them} can read the game's pictures. There, run: {run} The share page \
         still opens only at http://127.0.0.1:{port}/ on this computer."
    )
}

pub fn run(around: &Around, server: QuietServer) -> Done {
    let (port, peers) = (server.port(), server.peers().to_vec());
    around.hear_stops(); // before the share answers, so that a reader that sees it can also stop it
    let share = Arc::new(Share::new((around.now)().seconds, around.clock.clone()));
    let serving = server.start(share.clone()).map_err(|error| Ended(files::reason(&error)))?;
    let url = format!("http://127.0.0.1:{port}/");
    around.out.line(format!("Open {url} in the browser, if it did not open by itself, press the button there and choose the game's window."));
    around.out.line("Keep that page open. Readers: leafpeek browser-check --shared, leafpeek browser-app. Ctrl+C stops sharing.");
    if !peers.is_empty() {
        around.out.line(network_line(&peers, network_address(), port));
    }
    open(around, url);
    let (mut told, mut arriving, mut counted) = (0, false, (around.clock)());
    while !around.is_asked() {
        (around.pause)(1.0);
        let (now, fresh) = ((around.clock)(), share.after(0, 0.0).is_some());
        if fresh != arriving {
            let gone = "No pictures are arriving: the page was closed, or the game's window is not shared.";
            around.out.line(if fresh { "Pictures are arriving." } else { gone });
            arriving = fresh;
        }
        if arriving && now - counted >= 10.0 {
            let arrived = share.arrived();
            around.out.line(format!("{} pictures in the last {:.0} seconds.", arrived - told, now - counted));
            (told, counted) = (arrived, now);
        }
    }
    serving.stop();
    around.ignore_stops();
    Ok(0)
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn a_reader_gets_the_newest_picture_and_never_an_old_one() {
        let time = Arc::new(Mutex::new(1000.0));
        let clock = time.clone();
        let share = Share::new(1.5, Arc::new(move || *locked(&clock)));
        assert_eq!(share.id, "1.500000");
        assert!(share.after(0, 0.0).is_none());
        for shade in 1..=5 {
            share.put(vec![shade], &Object::new());
        }
        assert_eq!(share.after(1, 0.0).map(|found| (found.number, found.png.to_vec())), Some((5, vec![5])));
        assert!(share.after(5, 0.0).is_none());
        *locked(&time) += FRESH;
        assert!(share.after(0, 0.0).is_some());
        *locked(&time) += 0.1;
        assert!(share.after(0, 0.0).is_none());
    }

    #[test]
    fn a_waiting_reader_gets_a_picture_when_it_comes() {
        let share = Arc::new(Share::new(0.0, Arc::new(|| 0.0)));
        let asked = share.clone();
        let reader = std::thread::spawn(move || asked.after(0, 60.0).map(|found| found.number));
        share.put(vec![1], &Object::new());
        assert_eq!(reader.join().ok().flatten(), Some(1));
    }

    #[test]
    fn a_listed_computer_reads_the_pictures_and_can_neither_open_the_page_nor_send() {
        let share = Share::new(0.0, Arc::new(|| 0.0));
        let arrived = Ipv4Addr::new(192, 168, 1, 20);
        let there = Place { port: 8772, here: false, also: Some(arrived) };
        let asks = |method: &str, path: &str, host: &str, reader: bool, place: Place| {
            let reader = if reader { "X-LeafPeek: reader\r\n" } else { "" };
            let text = format!("{method} {path} HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\nContent-Length: 8\r\n{reader}\r\n");
            let request = server::http::request(&mut text.as_bytes()).unwrap();
            let mut body = |_| {
                assert!(place.here, "what another computer sends is refused unread");
                Ok(b"\x89PNG\r\n\x1a\n".to_vec())
            };
            share.answer(&request, place, &mut body).ok().flatten().map(|answer| answer.status)
        };
        let here = Place { port: 8772, here: true, also: Some(Ipv4Addr::LOCALHOST) };
        assert_eq!(asks("POST", "/picture", "127.0.0.1:8772", false, here), Some(204));
        assert_eq!(asks("GET", "/latest?after=0", "192.168.1.20:8772", true, there), Some(200));
        assert_eq!(asks("GET", "/latest?after=0", "192.168.1.20:8772", false, there), Some(403));
        for host in ["192.168.1.99:8772", "evil.example:8772", "0.0.0.0:8772"] {
            assert_eq!(asks("GET", "/latest?after=0", host, true, there), Some(403), "{host}");
        }
        for host in ["192.168.1.20:8772", "127.0.0.1:8772"] {
            for path in ["/", "/look.css", "/elsewhere"] {
                assert_eq!(asks("GET", path, host, true, there), Some(403), "{path}");
            }
            assert_eq!(asks("POST", "/picture", host, true, there), Some(403));
        }
        assert_eq!((share.arrived(), asks("GET", "/", "127.0.0.1:8772", false, here)), (1, Some(200)));
    }

    #[test]
    fn the_share_says_who_else_it_is_for() {
        let [own, one, two] = [20, 30, 31].map(|last| Ipv4Addr::new(192, 168, 1, last));
        let line = |listed: &str, them: &str, there: &str| {
            format!(
                "Also on the home network, with no password, for {listed} only: any program on {them} can read the game's pictures. There, run: leafpeek browser-app \
                 --share {there} The share page still opens only at http://127.0.0.1:8772/ on this computer."
            )
        };
        let found = "192.168.1.20:8772 --network.";
        assert_eq!(network_line(&[one], Some(own), 8772), line("192.168.1.30", "that computer", found));
        assert_eq!(network_line(&[one, two], Some(own), 8772), line("192.168.1.30, 192.168.1.31", "those computers", found));
        let unknown = "ADDRESS:8772 --network, with this computer's network address (not found: see docs/displays.md) as ADDRESS.";
        assert_eq!(network_line(&[one], None, 8772), line("192.168.1.30", "that computer", unknown));
    }
}
