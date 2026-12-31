//! Pictures from `leafpeek browser-share`, as a browser sends them. Follows `SharedInput` in `leafpeek/tools/browser_share.py`.
//!
//! It follows the share when that is stopped and started again, and says why it cannot read it: the first time, again when the reason changes, and once when
//! it reads again. A share that refuses it is not asked again until the input is opened again.

use std::io::{self, BufRead, BufReader, ErrorKind, Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::sync::{Arc, Mutex};
use std::time::Duration;

use engine::Observation;
use engine::inputs::{FrameInput, Given, PushInput, Stopped, system_of};
use engine::png_files::handed_over;
use host::core::locked;
use host::given::Clock;
use server::quiet_server::this_computer;
use system::System;
use types::Json;

use crate::around::Print;
use crate::share::{READER, WAIT};

/// Seconds to wait after a question that failed.
const RETRY: f64 = 1.0;
/// Seconds for which a question waits for its answer.
const PATIENCE: f64 = WAIT + 2.0;
/// The share's answer to a reader that it does not let read.
pub const REFUSED: u16 = 403;
/// Letters of the answer's head, and bytes of a picture.
const LONGEST_HEAD: u64 = 65_536;
const LARGEST: u64 = 40_000_000;

/// Why the share gave no picture.
#[derive(Debug)]
pub enum Failure {
    /// It answered with this status, which is neither 200 nor 204.
    Answered(u16),
    /// The name in the address could not be found.
    NoName,
    /// It closed the connection without an answer.
    Closed,
    Other(io::Error),
}

impl From<io::Error> for Failure {
    fn from(error: io::Error) -> Self {
        Self::Other(error)
    }
}

/// A picture of the share, or that none came: its number is then 0.
pub struct Found {
    pub share: String,
    pub number: i64,
    pub png: Vec<u8>,
    /// What the page told of it.
    pub about: Json,
}

/// Asks the share for a picture newer than `after`. `patience`: the seconds for which an answer is waited for.
pub fn latest(address: &str, after: i64, patience: f64) -> Result<Found, Failure> {
    let with_port = if address.rsplit_once(':').is_some_and(|(_, port)| port.parse::<u16>().is_ok()) { address.to_owned() } else { format!("{address}:80") };
    let place = with_port.to_socket_addrs().map_err(|_| Failure::NoName)?.next().ok_or(Failure::NoName)?;
    let patience = Duration::from_secs_f64(patience);
    let mut stream = TcpStream::connect_timeout(&place, patience)?;
    stream.set_read_timeout(Some(patience))?;
    stream.set_write_timeout(Some(patience))?;
    // In one piece: a share that answers and closes after the first of several would, on Windows, take its answer back
    let asked = format!("GET /latest?after={after} HTTP/1.1\r\nHost: {address}\r\nAccept-Encoding: identity\r\nX-LeafPeek: {READER}\r\n\r\n");
    stream.write_all(asked.as_bytes())?;
    let mut from = BufReader::new(stream);
    let mut head = Vec::new();
    loop {
        let before = head.len();
        from.by_ref().take(LONGEST_HEAD).read_until(b'\n', &mut head)?;
        if head.len() == before {
            return Err(if head.is_empty() { Failure::Closed } else { io::Error::from(ErrorKind::UnexpectedEof).into() });
        }
        if matches!(head.get(before..), Some(b"\r\n" | b"\n")) || head.len() as u64 > LONGEST_HEAD {
            break;
        }
    }
    let head: String = head.into_iter().map(char::from).collect();
    let mut lines = head.lines();
    let unreadable = || io::Error::other("the share's answer could not be read");
    let status = lines.next().and_then(|line| line.split(' ').nth(1)?.parse().ok()).ok_or_else(unreadable)?;
    let headers: Vec<(&str, &str)> = lines.filter_map(|line| line.split_once(':')).map(|(name, value)| (name, value.trim())).collect();
    let header = |name: &str| headers.iter().find(|(known, _)| known.eq_ignore_ascii_case(name)).map(|(_, value)| *value);
    let share = header("X-Share").unwrap_or_default().to_owned();
    match status {
        204 => Ok(Found { share, number: 0, png: Vec::new(), about: Json::Null }),
        200 => {
            let length = header("Content-Length").and_then(|length| length.parse().ok()).unwrap_or(LARGEST).min(LARGEST);
            let mut png = Vec::new();
            from.take(length).read_to_end(&mut png)?;
            if header("Content-Length").is_some() && (png.len() as u64) < length {
                return Err(unreadable().into());
            }
            let number = header("X-Number").unwrap_or("0").parse().map_err(|_| unreadable())?;
            let about = Json::parse(header("X-About").unwrap_or("{}")).map_err(|_| unreadable())?;
            Ok(Found { share, number, png, about })
        }
        status => Err(Failure::Answered(status)),
    }
}

/// The line that says why reading the share failed.
pub fn why(failure: &Failure, address: &str) -> String {
    let host = address.rsplit_once(':').map_or(address, |(host, _)| host);
    let there = !(this_computer(host) || host.eq_ignore_ascii_case("localhost"));
    let closed = if there {
        "the share closed the connection without answering: it was stopped, or it does not let this computer in (start it with --network and this computer's \
         address)."
    } else {
        "the share closed the connection without answering: it was stopped."
    };
    let reason = match failure {
        Failure::Answered(REFUSED) => "it refused this reader (403). Give --share the number address that browser-share printed, not a name.".to_owned(),
        Failure::Answered(status) => format!("it answered {status}."),
        Failure::NoName => "the name could not be found. Give the number address that browser-share printed.".to_owned(),
        Failure::Closed => closed.to_owned(),
        Failure::Other(error) => match error.kind() {
            ErrorKind::ConnectionRefused if there => "nothing answers on that port. Is leafpeek browser-share running there, with --network naming this computer?".to_owned(),
            ErrorKind::ConnectionRefused => "nothing answers on that port. Is leafpeek browser-share running?".to_owned(),
            ErrorKind::ConnectionReset | ErrorKind::ConnectionAborted | ErrorKind::BrokenPipe => closed.to_owned(),
            ErrorKind::TimedOut | ErrorKind::WouldBlock => format!(
                "no answer in {PATIENCE:.0} seconds. The address may be wrong, or that computer's firewall keeps the connection out (on Windows the network \
                 must be Private and LeafPeek allowed; docs/displays.md)."
            ),
            ErrorKind::HostUnreachable | ErrorKind::NetworkUnreachable => "this computer finds no way to that address. It may be wrong or on another network; \
                                                                           on a Mac, allow Local Network for the terminal (docs/displays.md)."
                .to_owned(),
            _ => format!("{}.", files::reason(error)),
        },
    };
    format!("Reading the share at {address}: {reason}")
}

fn named(system: Option<System>) -> &'static str {
    match system {
        Some(System::Mac) => "a Mac",
        Some(System::Windows) => "Windows",
        _ => "a system LeafPeek does not know",
    }
}

struct Inner {
    address: String,
    tell: Print,
    frames: PushInput,
    /// The newest opening's: set when it is closed. Held while a picture is handed on, so that none comes after the closing.
    closed: Mutex<Arc<Stopped>>,
    /// The system last told, once one has been.
    told_from: Mutex<Option<Option<System>>>,
}

pub struct SharedInput(Arc<Inner>);

impl SharedInput {
    pub fn new(address: &str, clock: Clock, tell: Print) -> Self {
        // An engine slower than the share reads the newest picture
        let frames = PushInput::new(clock, 1, None);
        Self(Arc::new(Inner { address: address.to_owned(), tell, frames, closed: Mutex::default(), told_from: Mutex::default() }))
    }
}

impl Inner {
    fn follow(&self, closed: &Arc<Stopped>) {
        let (mut share, mut number) = (None, 0);
        // The reason last told, until the share answers again; and the PNG handed on last, to know a picture that the page sends again
        let (mut told, mut handed) = (None, None);
        while !closed.is_set() {
            let found = match latest(&self.address, number, PATIENCE) {
                Ok(found) => found,
                Err(failure) => {
                    let line = why(&failure, &self.address);
                    if closed.is_set() {
                        break; // closing cut the question off: nothing to tell
                    }
                    if matches!(failure, Failure::Answered(REFUSED)) {
                        self.tell.line(format!("{line} It is not asked again until this program is started again.")); // the same address would be refused again
                        break;
                    }
                    if told.as_ref() != Some(&line) {
                        self.tell.line(&line);
                        told = Some(line);
                    }
                    closed.wait(RETRY);
                    continue;
                }
            };
            if closed.is_set() {
                break;
            }
            if told.take().is_some() {
                self.tell.line(format!("Reading the share at {}: it answers again.", self.address));
            }
            if share.as_ref() != Some(&found.share) || (found.number != 0 && found.number < number) {
                (share, number, handed) = (Some(found.share.clone()), 0, None); // a share started again counts from 1
            }
            if found.number == 0 {
                continue;
            }
            number = found.number;
            match self.hand_on(&found, handed.as_ref() == Some(&found.png), closed) {
                Some(true) => handed = Some(found.png),
                Some(false) => {
                    closed.wait(RETRY); // no picture that can be read; the next one may be
                }
                None => break,
            }
        }
    }

    /// Hands a picture to the engine. Whether it could be read; None once the input is closed. `same`: it is the very picture handed on last. One that this
    /// reader skipped may lie between, so the page's own mark alone does not say so.
    fn hand_on(&self, found: &Found, same: bool, closed: &Arc<Stopped>) -> Option<bool> {
        let Ok(pixels) = handed_over(&found.png) else { return Some(false) }; // first, so that a picture that cannot be read changes nothing
        let system = system_of(found.about.get("browser").and_then(Json::text));
        let handing = locked(&self.closed);
        if closed.is_set() {
            return None;
        }
        self.frames.set_pictures_from(system); // before the picture is handed on: it is read with its own system's letters
        self.frames.set_surface(found.about.get("surface").and_then(Json::text));
        let again = same && found.about.get("again").and_then(Json::truth) == Some(true);
        let taken = self.frames.submit(Given::Pixels(Arc::new(pixels)), again, None).is_ok();
        drop(handing);
        let mut told = locked(&self.told_from);
        if taken && *told != Some(system) {
            let browser = found.about.get("browser").and_then(Json::text).filter(|browser| !browser.is_empty()).unwrap_or("not told");
            self.tell.line(format!("The shared pictures come from a browser on {} ({browser}).", named(system)));
            *told = Some(system);
        }
        Some(taken)
    }

    fn close(&self) {
        locked(&self.closed).set(); // the thread ends after its question; nobody waits for it
    }
}

impl FrameInput for SharedInput {
    fn pictures_from(&self) -> Option<System> {
        self.0.frames.pictures_from()
    }

    fn open(&self) -> Result<(), String> {
        self.0.close(); // an input opened twice has one thread too
        let closed = Arc::new(Stopped::default());
        *locked(&self.0.closed) = closed.clone();
        let inner = self.0.clone();
        let started = std::thread::Builder::new().name("leafpeek-shared-input".to_owned()).spawn(move || inner.follow(&closed));
        started.map(drop).map_err(|error| files::reason(&error))
    }

    fn now(&self) -> f64 {
        self.0.frames.now()
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        self.0.frames.next(stopped)
    }

    fn close(&self) {
        self.0.close();
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use picture::LetterSet;
    use server::quiet_server::QuietServer;

    use super::*;

    const THERE: &str = "192.168.1.20:8772";
    const HERE: &str = "127.0.0.1:8772";

    #[test]
    fn each_reason_has_its_line() {
        let other = |kind: ErrorKind| Failure::Other(kind.into());
        for (failure, address, part) in [
            (Failure::Answered(403), HERE, "it refused this reader (403). Give --share the number address"),
            (Failure::Answered(500), HERE, "it answered 500."),
            (Failure::NoName, THERE, "the name could not be found."),
            (Failure::Closed, HERE, "the share closed the connection without answering: it was stopped."),
            (Failure::Closed, THERE, "it was stopped, or it does not let this computer in"),
            (other(ErrorKind::ConnectionRefused), HERE, "nothing answers on that port. Is leafpeek browser-share running?"),
            (other(ErrorKind::ConnectionRefused), "localhost:8772", "Is leafpeek browser-share running?"),
            (other(ErrorKind::ConnectionRefused), THERE, "running there, with --network naming this computer?"),
            (other(ErrorKind::ConnectionReset), THERE, "it does not let this computer in"),
            (other(ErrorKind::TimedOut), THERE, "no answer in 4 seconds."),
            (other(ErrorKind::WouldBlock), THERE, "no answer in 4 seconds."),
            (other(ErrorKind::HostUnreachable), THERE, "this computer finds no way to that address."),
        ] {
            let line = why(&failure, address);
            assert!(line.starts_with(&format!("Reading the share at {address}: ")) && line.contains(part), "{line}");
        }
    }

    /// Which letters a picture is read with. What the letters themselves read is in the readers' books.
    #[test]
    fn a_shared_picture_from_windows_is_read_with_windows_letters_unless_the_player_chose_others() {
        use std::sync::mpsc::channel;

        use crate::share::Share;

        let clock: Clock = Arc::new(|| 1.0);
        for (setting, letters) in [("auto", LetterSet::Windows), ("crossover", LetterSet::Crossover)] {
            let share = Arc::new(Share::new(1.0, clock.clone()));
            let server = QuietServer::bound(&crate::ports::Own, 0, Vec::new()).unwrap();
            let address = format!("127.0.0.1:{}", server.port());
            let serving = server.start(share.clone()).unwrap();
            let picture = picture::Pixels::by_rows(48, 64, |_, row| row.fill([90; 3]));
            let told = Json::parse(r#"{"browser": "Google Chrome 159 on Win32"}"#).unwrap();
            share.put(engine::png_files::encoded(&picture).unwrap(), told.object().unwrap());
            let (send, tells) = channel();
            let input = Arc::new(SharedInput::new(&address, clock.clone(), Print(Arc::new(move |line| _ = send.send(line.to_owned())))));
            let around = engine::seen::Around {
                files: Arc::new(files::Memory::new(|| 0.0)),
                read: Arc::new(|_| Err(ErrorKind::NotFound.into())),
                now: Arc::new(String::new),
                log: engine::Log::default(),
            };
            let options = engine::Options { browser: true, font_set: setting.to_owned(), keep_last_picture: true, ..engine::Options::new(around) };
            let engine = engine::Engine::new(input.clone(), options).unwrap();
            input.open().unwrap();
            let line = tells.recv_timeout(Duration::from_secs(60)).unwrap(); // once a picture was handed on
            assert_eq!(line, "The shared pictures come from a browser on Windows (Google Chrome 159 on Win32).\n");
            engine.take(|| input.next(&Stopped::default()));
            let kept = engine.kept_picture().unwrap();
            assert_eq!((kept.letters, kept.pictures_from), (letters, Some(System::Windows)));
            input.close();
            serving.stop();
        }
    }

    /// A question of the reader's: the number after which it wants a picture, and where the answer goes.
    struct Question {
        after: i64,
        to: TcpStream,
    }

    impl Question {
        fn picture(mut self, number: i64, png: &[u8], about: &str) {
            let head = format!("HTTP/1.0 200 OK\r\nX-Share: one\r\nX-Number: {number}\r\nX-About: {about}\r\nContent-Length: {}\r\n\r\n", png.len());
            self.to.write_all(&[head.as_bytes(), png].concat()).unwrap();
        }
    }

    const LONG: Duration = Duration::from_secs(60);

    /// A share whose questions wait until the test answers them.
    fn asked_share() -> (String, std::sync::mpsc::Receiver<Question>) {
        let listener = std::net::TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let address = listener.local_addr().unwrap().to_string();
        let (send, questions) = std::sync::mpsc::channel();
        std::thread::spawn(move || {
            for to in listener.incoming() {
                let to = to.unwrap();
                let mut lines = BufReader::new(to.try_clone().unwrap()).lines().map(Result::unwrap);
                let after = lines.next().unwrap().split_once("after=").unwrap().1.split(' ').next().unwrap().parse().unwrap();
                assert!(lines.any(|line| line.is_empty()));
                if send.send(Question { after, to }).is_err() {
                    return;
                }
            }
        });
        (address, questions)
    }

    fn shade(shade: u8) -> Vec<u8> {
        engine::png_files::encoded(&picture::Pixels::by_rows(4, 6, |_, row| row.fill([shade; 3]))).unwrap()
    }

    /// The input, and the lines that it tells.
    fn input(address: &str) -> (SharedInput, std::sync::mpsc::Receiver<String>) {
        let (send, told) = std::sync::mpsc::channel();
        (SharedInput::new(address, Arc::new(|| 1.0), Print(Arc::new(move |line| _ = send.send(line.to_owned())))), told)
    }

    /// The next picture: its shade, whether it is the last one sent again, and the kind of share.
    fn seen(input: &SharedInput) -> (u8, bool, Option<String>) {
        let begun = std::time::Instant::now();
        loop {
            if let Some(seen) = input.next(&Stopped::default()).unwrap() {
                let picture = seen.picture().unwrap();
                return (picture.pixels.view().pixel(0, 0).unwrap().into_iter().max().unwrap(), picture.again, picture.surface.as_deref().map(str::to_owned));
            }
            assert!(begun.elapsed() < LONG, "no picture came");
        }
    }

    /// Waits until so many threads and hands hold the input's inside.
    fn holders(input: &SharedInput, count: usize) {
        let begun = std::time::Instant::now();
        while Arc::strong_count(&input.0) != count {
            assert!(begun.elapsed() < LONG, "a thread still reads the share");
            std::thread::yield_now();
        }
    }

    #[test]
    fn a_picture_counts_as_sent_again_only_when_it_is_the_one_handed_on_last() {
        let (address, questions) = asked_share();
        let (input, _told) = input(&address);
        input.open().unwrap();
        let (again, new) = (r#"{"again": true}"#, "{}");
        // The first was sent before this reader came; the third is a new picture that happens to be alike; the last is marked, but another
        for (number, of, about, expected) in [(2, 1, again, false), (3, 1, again, true), (4, 1, new, false), (5, 2, again, false)] {
            questions.recv_timeout(LONG).unwrap().picture(number, &shade(of), about);
            assert_eq!(seen(&input), (of, expected, None), "{number}");
        }
        input.close();
    }

    #[test]
    fn each_picture_has_the_kind_of_share_that_it_came_from() {
        let (address, questions) = asked_share();
        let (input, _told) = input(&address);
        input.open().unwrap();
        for (number, about, kind) in [(1, r#"{"surface": "window"}"#, Some("window")), (2, r#"{"surface": "monitor"}"#, Some("monitor")), (3, "{}", None)] {
            questions.recv_timeout(LONG).unwrap().picture(number, &shade(number as u8), about);
            assert_eq!(seen(&input), (number as u8, false, kind.map(str::to_owned)));
        }
        input.close();
    }

    #[test]
    fn a_picture_that_cannot_be_read_leaves_the_system_as_it_was() {
        let (address, questions) = asked_share();
        let (input, told) = input(&address);
        input.open().unwrap();
        let (windows, mac) = (r#"{"browser": "Google Chrome 159 on Win32"}"#, r#"{"browser": "Google Chrome 159 on MacIntel"}"#);
        questions.recv_timeout(LONG).unwrap().picture(1, &shade(1), windows);
        assert_eq!(seen(&input).0, 1);
        questions.recv_timeout(LONG).unwrap().picture(2, b"\x89PNG\r\n\x1a\nnot a picture", mac);
        let next = questions.recv_timeout(LONG).unwrap(); // the broken one was looked at
        assert_eq!((next.after, input.pictures_from()), (2, Some(System::Windows)));
        next.picture(3, &shade(3), windows);
        assert_eq!(seen(&input).0, 3);
        input.close();
        assert_eq!(told.try_iter().collect::<Vec<_>>(), ["The shared pictures come from a browser on Windows (Google Chrome 159 on Win32).\n"]);
    }

    #[test]
    fn a_question_that_fails_once_the_input_is_closed_tells_nothing() {
        let (address, questions) = asked_share();
        let (input, told) = input(&address);
        input.open().unwrap();
        let question = questions.recv_timeout(LONG).unwrap();
        input.close();
        drop(question); // closed without an answer, which is a reason to tell while the input is open
        holders(&input, 1);
        assert!(told.try_recv().is_err() && questions.try_recv().is_err());
    }

    /// Else two threads would hand pictures to the engine for as long as the input is open.
    #[test]
    fn a_question_from_before_the_input_was_opened_again_hands_nothing_on() {
        for closed in [false, true] {
            let (address, questions) = asked_share();
            let (input, told) = input(&address);
            input.open().unwrap();
            let old = questions.recv_timeout(LONG).unwrap();
            if closed {
                input.close();
            }
            input.open().unwrap();
            let new = questions.recv_timeout(LONG).unwrap();
            old.picture(7, &shade(70), r#"{"browser": "Chrome on MacIntel"}"#);
            holders(&input, 2); // the thread from before has ended
            assert!(input.0.frames.poll().is_none() && input.pictures_from().is_none() && told.try_recv().is_err());
            new.picture(8, &shade(80), r#"{"browser": "Chrome on Win32"}"#);
            assert_eq!((seen(&input).0, input.pictures_from()), (80, Some(System::Windows)));
            input.close();
        }
    }

    /// `close` and the handing on take turns, so a picture's system, its kind of share and its pixels always belong together.
    #[test]
    fn a_picture_that_waits_while_the_input_closes_is_not_handed_on() {
        let (input, told) = input(HERE);
        let found = Found { share: "one".to_owned(), number: 1, png: shade(70), about: Json::parse(r#"{"browser": "Chrome on Win32", "surface": "window"}"#).unwrap() };
        let closed = locked(&input.0.closed).clone();
        std::thread::scope(|threads| {
            let turn = locked(&input.0.closed); // as `close` has it
            let handing = threads.spawn(|| input.0.hand_on(&found, false, &closed));
            turn.set();
            drop(turn);
            assert_eq!(handing.join().unwrap(), None);
        });
        assert!(input.0.frames.poll().is_none() && input.pictures_from().is_none() && told.try_recv().is_err());
        assert_eq!(input.0.hand_on(&found, false, &Arc::default()), Some(true));
        assert_eq!((seen(&input), input.pictures_from()), ((70, false, Some("window".to_owned())), Some(System::Windows)));
    }
}
