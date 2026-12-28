//! `leafpeek browser-share` and `leafpeek browser-app` together: a page sends pictures, and the app reads them.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::net::{Ipv4Addr, TcpListener};
use std::sync::atomic::Ordering;
use std::time::Instant;

use common::{Folder, PATIENCE, Run, TAKEN, asked, run, sent};
use types::Json;

fn line(run: &Run) -> String {
    run.lines.recv_timeout(PATIENCE).unwrap_or_else(|_| panic!("no line came: {}", run.errors.lock().unwrap()))
}

fn begun(folder: &Folder) -> (Run, u16) {
    let share = run(&folder.0, &["browser-share", "--port", "0"]);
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
    assert_eq!(*run.errors.lock().unwrap(), "");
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
        if view.get("captures").or(view.get("shared")).is_some() || view.written().contains("\"window\"") {
            break;
        }
        assert!(begun.elapsed() < PATIENCE, "the picture is not in the view: {}", view.written());
        std::thread::yield_now();
    }
    stop(share);
    assert_eq!(line(&app), format!("Reading the share at {address}: nothing answers on that port. Is leafpeek browser-share running?\n"));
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
