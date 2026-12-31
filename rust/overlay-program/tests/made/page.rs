//! A page that joins the overlay and sends it views, as a browser's does (docs/displays.md, "Who gets in"). It connects to this computer alone.

use std::io::ErrorKind;
use std::net::{Ipv4Addr, TcpStream};

use link::page_link::{proof, read_back, written};
use tungstenite::client::IntoClientRequest;
use tungstenite::{Message, WebSocket};
use types::{Json, Object};

use super::PATIENCE;

pub const PAGE: &str = "https://example.org";
const N: [u8; 32] = [1; 32];

pub struct Page(WebSocket<TcpStream>);

/// The code in what the overlay printed.
#[track_caller]
pub fn code_in(printed: &str) -> [u8; 32] {
    read_back(printed.trim_end().rsplit_once("/#/overlay/").expect("there is no code").1).expect("the code is none")
}

impl Page {
    /// Joins by the one-time code ("code") or the lasting key ("key").
    #[track_caller]
    pub fn joins(port: u16, by: &str, secret: &[u8; 32]) -> Self {
        let stream = TcpStream::connect((Ipv4Addr::LOCALHOST, port)).unwrap();
        stream.set_read_timeout(Some(PATIENCE)).unwrap();
        let mut request = format!("ws://127.0.0.1:{port}/").into_client_request().unwrap();
        request.headers_mut().insert("Origin", PAGE.parse().unwrap());
        let mut page = Self(tungstenite::client(request, stream).unwrap().0);
        page.says(Object::new().with("type", "hello").with("link", 1).with("by", by).with("n", written(&N)));
        let hello = page.next().expect("no greeting");
        let m = hello.get("m").and_then(Json::text).unwrap();
        assert_eq!(hello.get("proof").and_then(Json::text), Some(proof(secret, "overlay", PAGE, port, &written(&N), m).as_str()), "the overlay does not know the secret");
        page.says(Object::new().with("type", "proof").with("proof", proof(secret, "page", PAGE, port, &written(&N), m)));
        assert_eq!(page.next().and_then(|told| told.get("type")?.text().map(str::to_owned)).as_deref(), Some("joined"));
        page
    }

    fn says(&mut self, what: Object) {
        self.sends(&Json::from(what).written());
    }

    /// Sends this text, whatever it is.
    pub fn sends(&mut self, text: &str) {
        self.0.send(Message::text(text)).unwrap();
    }

    pub fn views(&mut self, view: &str) {
        self.sends(&format!(r#"{{"type": "view", "view": {view}}}"#));
    }

    /// The next message; None once the connection has ended.
    fn next(&mut self) -> Option<Json> {
        loop {
            match self.0.read() {
                Ok(Message::Text(text)) => return Some(Json::parse(&text).unwrap()),
                Ok(_) => {}
                Err(tungstenite::Error::Io(error)) if matches!(error.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => panic!("nothing comes from the overlay"),
                Err(_) => return None,
            }
        }
    }

    /// The next message that the overlay hands to the page's host.
    #[track_caller]
    pub fn hears(&mut self) -> Json {
        let told = self.next().expect("the connection ended");
        assert_eq!(told.get("type").and_then(Json::text), Some("send"), "{}", told.written());
        told.get("message").unwrap().clone()
    }

    /// What the overlay still says, until it ends the connection.
    pub fn rest(mut self) -> Vec<String> {
        std::iter::from_fn(|| self.next()).map(|told| told.written()).collect()
    }
}
