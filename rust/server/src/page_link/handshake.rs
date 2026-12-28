//! The first check, before a connection becomes one: whether the page itself asks, by its address.
//! Part of `page_link`: a person reviews each change to this file.

use tungstenite::handshake::derive_accept_key;

/// Bytes in a line of the browser's request, its end included, and how many lines of headers it may have.
pub(super) const LONGEST_LINE: usize = 8192;
const MOST_HEADERS: usize = 128;

/// The line to print for an address that is none. It does not repeat what was given: somebody may have pasted an address with a code in it.
pub const NOT_A_PAGE: &str = "leafpeek overlay: --page takes the address of a page that starts with https:// (or http://localhost or http://127.0.0.1), for example \
                              https://example.org.";

/// The page's address as a browser writes it in `Origin`: scheme, name and port alone. None for anything else (`NOT_A_PAGE`).
pub fn page_address(given: &str) -> Option<String> {
    if !given.bytes().all(|letter| letter.is_ascii_graphic()) {
        return None;
    }
    let (scheme, rest) = given.split_once("://")?;
    let scheme = scheme.to_ascii_lowercase();
    let place = rest.split(['/', '?', '#']).next()?.to_ascii_lowercase();
    let (name, port) = place.split_once(':').unwrap_or((&place, ""));
    let usual = match scheme.as_str() {
        "https" => 443,
        "http" if name == "localhost" || name == "127.0.0.1" => 80,
        _ => return None,
    };
    let port = match port {
        "" => usual,
        digits if digits.bytes().all(|digit| digit.is_ascii_digit()) => digits.parse::<u16>().ok().filter(|port| *port != 0)?,
        _ => return None,
    };
    let inside = name.strip_suffix('.').unwrap_or(name);
    let fits = !inside.is_empty() && inside.bytes().all(|letter| matches!(letter, b'a'..=b'z' | b'0'..=b'9' | b'.' | b'-'));
    let fits = fits && !inside.starts_with(['.', '-']) && !inside.ends_with(['.', '-']);
    fits.then(|| if port == usual { format!("{scheme}://{name}") } else { format!("{scheme}://{name}:{port}") })
}

/// What becomes of the browser's request.
#[derive(Debug, PartialEq, Eq)]
pub enum Asked {
    /// More of it has to come.
    More,
    /// It is no request: the connection ends without an answer.
    Silent,
    /// Not from the page itself: 403, with nothing said about why.
    NotAllowed,
    /// From the page, but not for such a connection.
    Wrong,
    /// It becomes a connection. With the answer to its key, and how many bytes the request had.
    Taken(String, usize),
}

impl Asked {
    /// What is sent back, if anything.
    pub fn answer(&self) -> Option<String> {
        let (status, why) = match self {
            Self::More | Self::Silent => return None,
            Self::Taken(accept, _) => {
                return Some(format!("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {accept}\r\n\r\n"));
            }
            Self::NotAllowed => ("403 Forbidden", "Not allowed.\n"),
            Self::Wrong => ("400 Bad Request", "Not a WebSocket.\n"),
        };
        let length = why.len();
        Some(format!("HTTP/1.1 {status}\r\nConnection: close\r\nContent-Length: {length}\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n{why}"))
    }
}

/// `sent` is all that came so far, `address` the page's, and `port` the overlay's.
pub fn asked(sent: &[u8], address: &str, port: u16) -> Asked {
    let (mut lines, mut rest) = (Vec::new(), sent);
    loop {
        let end = rest.iter().take(LONGEST_LINE).position(|&byte| byte == b'\n');
        let Some((line, after)) = end.and_then(|end| rest.split_at_checked(end + 1)) else {
            let wrong = !lines.is_empty() && Request::of(&lines).is_none(); // no need to wait for the others
            return if wrong || rest.len() > LONGEST_LINE { Asked::Silent } else { Asked::More };
        };
        let Some(line) = line.strip_suffix(b"\r\n") else { return Asked::Silent };
        rest = after;
        if line.is_empty() && !lines.is_empty() {
            break;
        }
        if lines.len() > MOST_HEADERS {
            return Asked::Silent;
        }
        lines.push(line.iter().map(|&byte| char::from(byte)).collect::<String>());
    }
    let Some(request) = Request::of(&lines).filter(Request::is_bodiless) else { return Asked::Silent };
    if request.all("Host") != [format!("127.0.0.1:{port}")] || request.all("Origin") != [address] || request.path != "/" {
        return Asked::NotAllowed;
    }
    match request.key() {
        Some(key) => Asked::Taken(derive_accept_key(key.as_bytes()), sent.len() - rest.len()),
        None => Asked::Wrong,
    }
}

/// Whether HTTP allows this as the name of a header or of a protocol.
fn is_name(text: &str) -> bool {
    !text.is_empty() && text.bytes().all(|letter| letter.is_ascii_alphanumeric() || b"-!#$%&'*+.^_`|~".contains(&letter))
}

/// The browser's request, taken apart.
struct Request<'a> {
    method: &'a str,
    path: &'a str,
    protocol: &'a str,
    headers: Vec<(&'a str, &'a str)>,
}

impl<'a> Request<'a> {
    /// None for lines that begin no request.
    fn of(lines: &'a [String]) -> Option<Self> {
        let (first, others) = lines.split_first()?;
        let mut words = first.splitn(3, ' ');
        let (method, path, protocol) = (words.next()?, words.next()?, words.next()?);
        let mut headers = Vec::new();
        for line in others {
            let (name, value) = line.split_once(':')?;
            let value = value.trim_matches([' ', '\t']);
            if !is_name(name) || value.chars().any(|letter| letter != '\t' && letter.is_ascii_control()) {
                return None;
            }
            headers.push((name, value));
        }
        let fits = matches!(protocol, "HTTP/1.1" | "HTTP/1.0") && method.is_ascii() && path.is_ascii();
        fits.then_some(Self { method, path, protocol, headers })
    }

    fn is_bodiless(&self) -> bool {
        self.all("Transfer-Encoding").is_empty() && self.all("Content-Length").iter().all(|length| *length == "0")
    }

    /// Every header with this name, so that a second `Origin` cannot hide behind the first.
    fn all(&self, name: &str) -> Vec<&'a str> {
        self.headers.iter().filter(|(known, _)| known.eq_ignore_ascii_case(name)).map(|(_, value)| *value).collect()
    }

    /// The key of a request for a WebSocket of version 13; None for any other request.
    fn key(&self) -> Option<&'a str> {
        let words = |name| self.all(name).into_iter().flat_map(|value| value.split(',')).map(str::trim).filter(|word| !word.is_empty()).collect::<Vec<_>>();
        let upgrades = words("Connection").iter().any(|word| word.eq_ignore_ascii_case("upgrade"));
        let to_websocket = matches!(words("Upgrade").as_slice(), [only] if only.eq_ignore_ascii_case("websocket"));
        let [key] = self.all("Sec-WebSocket-Key")[..] else { return None };
        let sixteen_bytes = key.len() == 24 && key.strip_suffix("==").is_some_and(|key| key.bytes().all(|one| one.is_ascii_alphanumeric() || matches!(one, b'+' | b'/')));
        let fits = self.method == "GET" && self.protocol == "HTTP/1.1" && self.all("Sec-WebSocket-Version") == ["13"];
        let (asked, protocols) = (self.all("Sec-WebSocket-Protocol"), words("Sec-WebSocket-Protocol"));
        let fits = fits && protocols.iter().all(|name| is_name(name)) && (asked.is_empty() || !protocols.is_empty());
        (fits && upgrades && to_websocket && sixteen_bytes).then_some(key)
    }
}
