//! What needs Windows and shows nothing: ports, files, and the questions about windows.

#![cfg(windows)]
#![allow(clippy::unwrap_used)]

use std::io::{ErrorKind, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpListener, TcpStream};
use std::path::PathBuf;

use leafpeek_windows::WinWindowFinder;
use leafpeek_windows::disk::{free, names};
use leafpeek_windows::open::{Ready, open_address};
use leafpeek_windows::ports::listen_alone;
use leafpeek_windows::scaling::PhysicalPixels;
use system::{GameWindow, Rect, Size, WindowFinder};

/// A folder that goes when the test ends.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let folder = std::env::temp_dir().join(format!("leafpeek-windows-{}-{name}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        Self(folder)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

#[test]
fn a_port_is_taken_by_one_program_alone() {
    let own = |port| SocketAddrV4::new(Ipv4Addr::LOCALHOST, port);
    let first = listen_alone(own(0)).unwrap();
    let port = first.local_addr().unwrap().port();
    for address in [own(port), SocketAddrV4::new(Ipv4Addr::UNSPECIFIED, port)] {
        assert!(matches!(listen_alone(address).unwrap_err().kind(), ErrorKind::AddrInUse | ErrorKind::PermissionDenied), "{address}");
    }
    let mut asks = TcpStream::connect(own(port)).unwrap();
    let (mut answers, from) = first.accept().unwrap();
    assert_eq!(from, asks.local_addr().unwrap());
    answers.write_all(b"x").unwrap();
    drop((answers, first));
    asks.read_to_end(&mut Vec::new()).unwrap();
    listen_alone(own(port)).unwrap(); // at once, though the connection is only closing
    let plain = TcpListener::bind(own(0)).unwrap();
    assert_eq!(listen_alone(own(plain.local_addr().unwrap().port())).unwrap_err().kind(), ErrorKind::AddrInUse);
}

#[test]
fn how_many_names_a_file_has() {
    let folder = Folder::new("names");
    let (one, two) = (folder.0.join("one"), folder.0.join("two \u{fc}"));
    assert_eq!(names(&one).unwrap_err().kind(), ErrorKind::NotFound);
    std::fs::write(&one, "x").unwrap();
    assert_eq!(names(&one).unwrap(), 1);
    std::fs::hard_link(&one, &two).unwrap();
    let _open = std::fs::File::open(&one).unwrap(); // nobody is in the way
    assert_eq!((names(&one).unwrap(), names(&two).unwrap(), names(&folder.0).unwrap()), (2, 2, 1));
}

#[test]
fn a_folder_s_disk_has_some_room_and_a_missing_one_has_none() {
    let folder = Folder::new("room \u{fc}");
    assert!(free(&folder.0).is_some_and(|bytes| (1 << 20..1 << 60).contains(&bytes)));
    assert_eq!(free(&folder.0.join("no such folder")), None);
}

/// A file that is not there, as Windows shows a window of its own for an address in a form that no program has.
#[test]
fn what_windows_cannot_open_gives_its_reason() {
    let folder = Folder::new("open \u{fc}");
    let why = open_address(&folder.0.join("no such file").to_string_lossy()).unwrap_err();
    assert_eq!((why.kind(), why.to_string().is_empty()), (ErrorKind::NotFound, false));
    // The same on a thread that is set up for it, and set up twice
    let (_first, _second) = (Ready::new(), Ready::new());
    assert_eq!(open_address(&folder.0.join("no such file").to_string_lossy()).unwrap_err().kind(), ErrorKind::NotFound);
}

#[test]
fn windows_answers_the_questions_about_windows() {
    let finder = WinWindowFinder { class: "LeafPeekHasNoSuchClass".to_owned() };
    assert_eq!(finder.find_game_window().unwrap(), None);
    let (screen, drawing) = (Rect { x: 0.0, y: 0.0, width: 800.0, height: 600.0 }, Size { width: 800, height: 600 });
    let gone = GameWindow { id: 1, owner: finder.class.clone(), title: String::new(), screen, drawing, frame: None };
    assert_eq!((finder.refresh(&gone).unwrap(), finder.backing_scale(&gone)), (None, Some(1.0)));
    drop((PhysicalPixels::new().unwrap(), PhysicalPixels::new().unwrap()));
}
