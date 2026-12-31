//! `leafpeek browser-share` and `leafpeek browser-app` together: a page sends pictures, and the app reads them.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::net::{Ipv4Addr, TcpListener};
use std::sync::atomic::Ordering;
use std::time::Instant;

use common::{Folder, Given, PATIENCE, Run, TAKEN, asked, complaints, run, run_on, sent, when};
use types::Json;

fn line(run: &Run) -> String {
    run.lines.recv_timeout(PATIENCE).unwrap_or_else(|_| panic!("no line came: {}", run.errors.lock().unwrap()))
}

fn begun(folder: &Folder) -> (Run, u16) {
    begun_at(folder, 0, Given::default())
}

fn begun_at(folder: &Folder, port: u16, given: Given) -> (Run, u16) {
    let share = run_on(&folder.0, &["browser-share", "--port", &port.to_string()], given);
    let first = line(&share);
    let port = first.strip_prefix("Open http://127.0.0.1:").unwrap().split_once('/').unwrap().0.parse().unwrap();
    assert_eq!(first, format!("Open http://127.0.0.1:{port}/ in the browser, if it did not open by itself, press the button there and choose the game's window.\n"));
    assert_eq!(line(&share), "Keep that page open. Readers: leafpeek browser-check --shared, leafpeek browser-app. Ctrl+C stops sharing.\n");
    (share, port)
}

fn png() -> Vec<u8> {
    engine::png_files::encoded(&picture::Pixels::by_rows(48, 64, |_, row| row.fill([90; 3]))).unwrap()
}

fn status(head: &str) -> u16 {
    head.split(' ').nth(1).unwrap().parse().unwrap()
}

fn post(port: u16, about: &str) -> u16 {
    status(&sent(port, "POST /picture", &format!("X-About: {about}\r\n"), &png()).0)
}

fn stop(run: Run) {
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    assert_eq!(complaints(&run.errors), "");
}

#[test]
fn a_picture_from_the_page_is_given_to_readers_alone() {
    let folder = Folder::new();
    let (share, port) = begun(&folder);
    let long = "B".repeat(500);
    assert_eq!(post(port, &format!(r#"{{"format": "NV12", "browser": "{long}", "secret": "x", "again": "yes", "draw_ms": 3}}"#)), 204);
    assert_eq!(line(&share), "Pictures are arriving.\n");
    let (head, body) = sent(port, "GET /latest?after=0", "X-LeafPeek: reader\r\n", b"");
    assert_eq!((status(&head), body), (200, png()));
    assert!(head.contains("\r\nX-Number: 1\r\n") && head.contains("\r\nX-Share: 1800000000.000000"), "{head}");
    assert!(head.contains(&format!(r#"X-About: {{"browser": "{}", "format": "NV12", "again": false, "draw_ms": "3"}}"#, "B".repeat(200))), "{head}");
    assert!(head.contains("\r\nContent-Security-Policy: frame-ancestors 'none'"), "{head}");
    // What is not its own is refused
    assert_eq!(status(&sent(port, "GET /latest?after=0", "", b"").0), 403);
    assert_eq!(status(&sent(port, "GET /latest?after=x", "X-LeafPeek: reader\r\n", b"").0), 400);
    assert_eq!(status(&sent(port, "GET /other", "", b"").0), 404);
    assert_eq!(status(&sent(port, "POST /picture", "", b"").0), 413);
    assert_eq!(status(&sent(port, "POST /picture", "", b"no picture").0), 400);
    assert_eq!(status(&sent(port, "POST /other", "", &png()).0), 400);
    assert_eq!(status(&sent(port, "PUT /picture", "", &png()).0), 501);
    assert!(asked(port, "GET /", "").1.contains("getDisplayMedia"));
    assert!(asked(port, "GET /look.css", "").1.contains("--"));
    stop(share);
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0, "the share writes nothing");
}

#[test]
fn the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder() {
    let (folder, elsewhere) = (Folder::new(), Folder::new());
    let (share, port) = begun(&elsewhere);
    let address = format!("127.0.0.1:{port}");
    let app = run(&folder.0, &["browser-app", "--port", "0", "--share", &address]);
    let page: u16 = line(&app).trim().strip_prefix("The plugins are at http://127.0.0.1:").unwrap().parse().unwrap();
    assert_eq!(line(&app), format!("Reading the game from leafpeek browser-share at {address}. Ctrl+C stops; start it again at any time.\n"));
    assert_eq!(post(port, r#"{"browser": "Google Chrome 159 on Win32", "surface": "window"}"#), 204);
    assert_eq!(line(&app), "The shared pictures come from a browser on Windows (Google Chrome 159 on Win32).\n");
    let begun = Instant::now();
    loop {
        let view = Json::parse(&asked(page, "GET /view", "").1).unwrap();
        if view.get("share").and_then(|share| share.get("surface")).and_then(Json::text) == Some("window") {
            break;
        }
        assert!(begun.elapsed() < PATIENCE, "the picture is not in the view: {}", view.written());
        std::thread::yield_now();
    }
    stop(share);
    let mut said = line(&app);
    if said == format!("Reading the share at {address}: the share closed the connection without answering: it was stopped.\n") {
        said = line(&app); // the share ended while the app was asking it
    }
    assert_eq!(said, format!("Reading the share at {address}: nothing answers on that port. Is leafpeek browser-share running?\n"));
    stop(app);
    let made: Vec<_> = std::fs::read_dir(&folder.0).unwrap().map(|entry| entry.unwrap().file_name()).collect();
    assert_eq!(made, ["browser-app"]);
}

#[test]
fn the_check_reads_what_its_page_sends_until_the_page_is_done() {
    let folder = Folder::new();
    let check = run(&folder.0, &["browser-check", "--port", "0", "--seconds", "5"]);
    let first = line(&check);
    let port: u16 = first.strip_prefix("Open http://127.0.0.1:").unwrap().split_once("/?seconds=5 in the browser").unwrap().0.parse().unwrap();
    line(&check);
    assert!(asked(port, "GET /?seconds=5", "").1.contains("getDisplayMedia"));
    let (head, body) = sent(port, "POST /picture", "X-About: {\"format\": \"NV12\"}\r\n", &png());
    let found = Json::parse_bytes(&body).unwrap();
    assert_eq!((status(&head), found.get("level").and_then(Json::text), found.get("format").and_then(Json::text)), (200, Some("not read: display_mode_unknown"), Some("NV12")));
    assert_eq!(status(&sent(port, "POST /picture", "", b"GIF89a").0), 400);
    let (first, told) = asked(port, "POST /done", "{}");
    assert!(first.contains("200") && told.contains("pixel format: NV12") && told.contains("pictures read: 1\n"), "{told}");
    assert_eq!(check.ended.join().unwrap(), 0);
    let kept = std::fs::read_dir(folder.0.join("browser-check")).unwrap().next().unwrap().unwrap().path();
    assert_eq!(kept.file_name().unwrap(), "20270115-090000");
    assert_eq!(std::fs::read(kept.join("001.png")).unwrap(), png());
    assert!(kept.join("001.json").is_file());
}

#[test]
fn the_check_reads_the_share_and_opens_no_port() {
    let (folder, elsewhere) = (Folder::new(), Folder::new());
    let (share, port) = begun(&elsewhere);
    assert_eq!(post(port, "{}"), 204);
    let check = run(&folder.0, &["browser-check", "--shared", "--share", &format!("127.0.0.1:{port}"), "--seconds", "1", "--port", "70000"]);
    assert_eq!(check.ended.join().unwrap(), 0);
    let told: String = check.lines.try_iter().collect();
    assert!(told.contains("\npictures read: 1\n"), "{told}");
    stop(share);
    let check = run(&folder.0, &["browser-check", "--shared", "--share", &format!("127.0.0.1:{port}"), "--seconds", "1"]);
    assert_eq!(check.ended.join().unwrap(), 1);
    let told: String = check.lines.try_iter().collect();
    assert!(told.ends_with(&format!("Nothing answers at 127.0.0.1:{port}. Start leafpeek browser-share first, and share the game's window on its page.\n")), "{told}");
}

#[test]
fn what_cannot_start_is_one_line() {
    let folder = Folder::new();
    let taken = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let port = taken.local_addr().unwrap().port().to_string();
    for (words, says) in [
        (vec!["browser-share", "--port", &port], format!("browser-share cannot show its page on port {port}: {TAKEN}.")),
        (vec!["browser-app", "--port", &port], format!("browser-app cannot show the plugins' page on port {port}: {TAKEN}.")),
        (vec!["browser-share", "--port", "0", "--network", "8.8.8.8"], "browser-share cannot start: ".to_owned()),
    ] {
        let run = run(&folder.0, &words);
        assert_eq!(run.ended.join().unwrap(), 1);
        let errors = run.errors.lock().unwrap();
        assert!(errors.starts_with(&says) && errors.lines().count() == 1, "{errors}");
    }
    assert_eq!(std::fs::read_dir(&folder.0).unwrap().count(), 0);
}

#[test]
fn a_share_that_refuses_the_check_ends_it() {
    use std::io::{Read, Write};
    let folder = Folder::new();
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let address = format!("127.0.0.1:{}", listener.local_addr().unwrap().port());
    let answers = std::thread::spawn(move || {
        let (mut stream, _) = listener.accept().unwrap();
        // All of it: closing with a part unread would take the answer back on Windows
        let (mut asked, mut byte) = (Vec::new(), [0]);
        while !asked.ends_with(b"\r\n\r\n") {
            stream.read_exact(&mut byte).unwrap();
            asked.push(byte[0]);
        }
        stream.write_all(b"HTTP/1.0 403 Forbidden\r\nContent-Length: 0\r\n\r\n").unwrap();
    });
    let check = run(&folder.0, &["browser-check", "--shared", "--share", &address, "--seconds", "5"]);
    assert_eq!(check.ended.join().unwrap(), 1);
    answers.join().unwrap();
    let told: String = check.lines.iter().collect();
    assert!(told.contains(&format!("Reading the share at {address}: it refused this reader (403).")) && !told.contains("Nothing answers"), "{told}");
}

#[test]
fn the_apps_page_shuts_it_down() {
    let folder = Folder::new();
    let app = run(&folder.0, &["browser-app", "--port", "0", "--share", "127.0.0.1:9"]);
    let port: u16 = loop {
        let line = line(&app);
        if let Some((_, rest)) = line.split_once("http://127.0.0.1:") {
            break rest.chars().take_while(char::is_ascii_digit).collect::<String>().parse().unwrap();
        }
    };
    assert_eq!(status(&asked(port, "POST /send", r#"{"type": "control", "do": "shut_down"}"#).0), 204);
    assert_eq!(app.ended.join().unwrap(), 0);
}

/// The app, and the port of its page.
fn following(folder: &Folder, address: &str) -> (Run, u16) {
    let app = run(&folder.0, &["browser-app", "--port", "0", "--share", address]);
    let (page, reading) = (line(&app), line(&app));
    // The share's thread can say that nothing answers before the page is there
    let page = [page, reading].iter().find_map(|line| line.trim().strip_prefix("The plugins are at http://127.0.0.1:")?.parse().ok());
    (app, page.unwrap())
}

/// Sends a grey picture of this width as the page does.
fn shown(port: u16, width: usize) {
    let picture = engine::png_files::encoded(&picture::Pixels::by_rows(48, width, |_, row| row.fill([90; 3]))).unwrap();
    assert_eq!(status(&sent(port, "POST /picture", "X-About: {\"browser\": \"Chrome on MacIntel\"}\r\n", &picture).0), 204);
}

/// Waits until the app has read a picture of this width.
fn read(page: u16, width: i64) {
    when("the picture is not read", || {
        let view = Json::parse(&asked(page, "GET /view", "").1).unwrap();
        (view.get("picture").and_then(Json::list)?.first()?.whole() == Some(width)).then_some(())
    });
}

#[test]
fn the_app_follows_a_share_that_is_stopped_and_started_again() {
    let (folder, elsewhere) = (Folder::new(), Folder::new());
    let (share, port) = begun(&elsewhere);
    let address = format!("127.0.0.1:{port}");
    let (app, page) = following(&folder, &address);
    for width in [64, 66, 68] {
        shown(port, width);
    }
    read(page, 68);
    let mut told = vec![line(&app)];
    stop(share);
    told.push(line(&app));
    let (share, _) = begun_at(&elsewhere, port, Given { now: 1_800_000_100.0, ..Given::default() }); // a later one, by which a reader knows it
    shown(port, 72); // number 1 again, below the last one read
    read(page, 72);
    told.push(line(&app));
    assert!(told[0].starts_with("The shared pictures come from a browser on a Mac"), "{told:?}");
    // The share can stop while it holds a question of the app's, and the app then says that instead
    let stopped = ["nothing answers on that port. Is leafpeek browser-share running?", "the share closed the connection without answering: it was stopped."];
    assert!(stopped.iter().any(|why| told[1] == format!("Reading the share at {address}: {why}\n")), "{told:?}");
    assert_eq!(told[2..], [format!("Reading the share at {address}: it answers again.\n")]);
    stop(share);
    stop(app);
}

#[test]
fn an_app_that_the_share_refuses_says_so_once_and_asks_no_more() {
    use std::io::{Read, Write};
    let folder = Folder::new();
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let address = format!("127.0.0.1:{}", listener.local_addr().unwrap().port());
    let app = run(&folder.0, &["browser-app", "--port", "0", "--share", &address]);
    let (mut stream, _) = listener.accept().unwrap();
    _ = stream.read(&mut [0; 4096]).unwrap();
    stream.write_all(b"HTTP/1.0 403 Forbidden\r\nContent-Length: 0\r\n\r\n").unwrap();
    drop(stream);
    let said = when("the refusal is not told", || Some(line(&app)).filter(|line| line.contains("(403)")));
    assert_eq!(
        said,
        format!(
            "Reading the share at {address}: it refused this reader (403). Give --share the number address that browser-share printed, not a name. It is not asked again until this program is started again.\n"
        )
    );
    app.asked.store(true, Ordering::SeqCst);
    assert_eq!(app.ended.join().unwrap(), 0);
    listener.set_nonblocking(true).unwrap();
    assert_eq!(listener.accept().unwrap_err().kind(), std::io::ErrorKind::WouldBlock);
    assert!(!app.lines.iter().any(|line| line.contains("(403)")));
}

#[test]
fn a_picture_that_is_cut_off_on_its_way_is_not_kept() {
    use std::io::{Read, Write};
    let folder = Folder::new();
    let (share, port) = begun(&folder);
    assert_eq!(post(port, "{}"), 204);
    let png = png();
    let mut page = std::net::TcpStream::connect((Ipv4Addr::LOCALHOST, port)).unwrap();
    write!(page, "POST /picture HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nOrigin: http://127.0.0.1:{port}\r\nContent-Length: {}\r\n\r\n", png.len()).unwrap();
    page.write_all(&png[..png.len() / 2]).unwrap();
    page.shutdown(std::net::Shutdown::Write).unwrap();
    let mut answer = Vec::new();
    page.read_to_end(&mut answer).unwrap();
    assert!(answer.is_empty());
    let (head, body) = sent(port, "GET /latest?after=0", "X-LeafPeek: reader\r\n", b"");
    assert!(head.contains("\r\nX-Number: 1\r\n") && body == png, "{head}");
    stop(share);
}

/// Gives a reader these answers, one to each question: the lines after the status line, and the body. Then nobody answers any more.
fn answering(answers: Vec<(&'static str, Vec<u8>)>) -> (String, std::thread::JoinHandle<()>) {
    use std::io::{Read, Write};
    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
    let address = listener.local_addr().unwrap().to_string();
    let thread = std::thread::spawn(move || {
        for (head, body) in answers {
            let (mut stream, _) = listener.accept().unwrap();
            let (mut asked, mut byte) = (Vec::new(), [0]);
            while !asked.ends_with(b"\r\n\r\n") {
                stream.read_exact(&mut byte).unwrap();
                asked.push(byte[0]);
            }
            write!(stream, "HTTP/1.0 {head}\r\nX-Share: one\r\nContent-Length: {}\r\n\r\n", body.len()).unwrap();
            stream.write_all(&body).unwrap();
        }
    });
    (address, thread)
}

/// Another error is waited out, a refusal is not, and what was read is told.
#[test]
fn a_refusal_after_pictures_ends_the_check_and_keeps_what_was_read() {
    let folder = Folder::new();
    let (address, answers) =
        answering(vec![("200 OK\r\nX-Number: 1", png()), ("500 Internal Server Error", Vec::new()), ("200 OK\r\nX-Number: 2", png()), ("403 Forbidden", Vec::new())]);
    let check = run(&folder.0, &["browser-check", "--shared", "--share", &address, "--seconds", "600"]);
    assert_eq!(check.ended.join().unwrap(), 0);
    answers.join().unwrap();
    let told: String = check.lines.iter().collect();
    assert!(told.contains(&format!("Reading the share at {address}: it refused this reader (403).")) && !told.contains("it answered 500"), "{told}");
    assert!(told.contains("\npictures read: 2\n") && told.contains("Pictures and readings kept in"), "{told}");
    let kept = std::fs::read_dir(folder.0.join("browser-check")).unwrap().next().unwrap().unwrap().path();
    assert!(kept.join("001.png").is_file());
}

#[test]
fn a_refusal_after_an_answer_without_a_picture_gives_only_the_reason() {
    let folder = Folder::new();
    let (address, answers) = answering(vec![("204 No Content", Vec::new()), ("403 Forbidden", Vec::new())]);
    let check = run(&folder.0, &["browser-check", "--shared", "--share", &address, "--seconds", "600"]);
    assert_eq!(check.ended.join().unwrap(), 1);
    answers.join().unwrap();
    let told: String = check.lines.iter().collect();
    assert!(told.contains("it refused this reader (403).") && !told.contains("No pictures arrived"), "{told}");
}

/// One is gone while it waits for a picture, and one in the middle of an answer that is too long to be sent at once.
#[test]
fn readers_that_go_away_do_not_trouble_the_share() {
    use std::io::{Read, Write};
    let folder = Folder::new();
    let (share, port) = begun(&folder);
    let asks = |after: u32| {
        let mut reader = std::net::TcpStream::connect((Ipv4Addr::LOCALHOST, port)).unwrap();
        write!(reader, "GET /latest?after={after} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nX-LeafPeek: reader\r\n\r\n").unwrap();
        reader
    };
    drop(asks(0));
    let mut dots = 1_u32;
    let noise = picture::Pixels::by_rows(1500, 2000, |_, row| {
        for pixel in row {
            dots = dots.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            *pixel = [(dots >> 8) as u8, (dots >> 16) as u8, (dots >> 24) as u8];
        }
    });
    let long = engine::png_files::encoded(&noise).unwrap();
    assert!(long.len() > 5_000_000);
    assert_eq!(status(&sent(port, "POST /picture", "", &long).0), 204);
    let mut reader = asks(0);
    assert_eq!(reader.read(&mut [0; 100]).unwrap(), 100);
    drop(reader); // with something unread in it, which the system answers with a reset
    assert_eq!(post(port, "{}"), 204);
    let (head, body) = sent(port, "GET /latest?after=1", "X-LeafPeek: reader\r\n", b"");
    assert!(head.contains("\r\nX-Number: 2\r\n") && body == png(), "{head}");
    stop(share); // and nothing was printed as an error
}

/// Opens nothing, and says what it was asked for.
struct Asks(std::sync::Mutex<std::sync::mpsc::Sender<std::path::PathBuf>>);

impl system::Opener for Asks {
    fn open(
        &self,
        _: system::Place,
        at: &str,
        _: &mut dyn FnMut(system::CommandLine) -> Result<Box<dyn system::Child>, system::OpenError>,
    ) -> Result<Option<system::Started>, system::OpenError> {
        self.0.lock().unwrap().send(at.into()).unwrap();
        Ok(None)
    }
}

#[test]
fn the_apps_page_opens_its_own_log_and_settings() {
    let (folder, (send, asked_for)) = (Folder::new(), std::sync::mpsc::channel());
    let given = Given { opener: Some(std::sync::Arc::new(Asks(std::sync::Mutex::new(send)))), ..Given::default() };
    let app = run_on(&folder.0, &["browser-app", "--port", "0", "--share", "127.0.0.1:9"], given);
    let page: u16 = when("the page is not told", || line(&app).trim().strip_prefix("The plugins are at http://127.0.0.1:")?.parse().ok());
    let own = folder.0.join("browser-app");
    when("the settings are not written", || own.join("settings/core.yaml").is_file().then_some(()));
    for what in ["logs", "configure"] {
        assert_eq!(status(&asked(page, "POST /send", &format!(r#"{{"type": "control", "do": "open", "what": "{what}", "owner": "core"}}"#)).0), 204);
        let opened = asked_for.recv_timeout(PATIENCE).unwrap();
        assert!(opened.starts_with(&own), "{what}: {}", opened.display());
    }
    stop(app);
}
