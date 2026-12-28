//! Asks for the items' icons over https, with Windows' own WinHTTP. Follows `_download` and `_opener` in `leafpeek/host/item_icons.py`; what it must keep to
//! is said at `system::web::Web`.
//!
//! Each download has a session of its own, as Python makes an opener for each, so that a changed proxy is seen and nothing stays behind. It runs on a thread
//! of its own that tells of each step, since Windows keeps to its limits only roughly: when they are over, nobody waits for it any more. The thread
//! then ends with the call that it is in, a few seconds later where nothing arrives, and starts no other. No call of WinHTTP's may be broken off from another
//! thread, so a site or a proxy that sends its part of the secure connection, a head or the size of a chunk byte by byte can hold it for as long as it does so.
//!
//! WinHTTP tells nothing while a head arrives, so the head has to be whole within the time for one step. Python begins again with each part of it.

use std::ffi::c_void;
use std::ptr::{null, null_mut};
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::mpsc;
use std::time::{Duration, Instant};

use system::web::{ANSWER, Answer, HEADERS, MOST, SITE, WHOLE, Web};
use windows::Win32::Networking::WinHttp::{
    ERROR_WINHTTP_CONNECTION_ERROR, ERROR_WINHTTP_HEADER_NOT_FOUND, ERROR_WINHTTP_SECURE_FAILURE, ERROR_WINHTTP_TIMEOUT, INTERNET_DEFAULT_HTTP_PORT, INTERNET_DEFAULT_HTTPS_PORT,
    WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, WINHTTP_ACCESS_TYPE_NAMED_PROXY, WINHTTP_AUTOLOGON_SECURITY_LEVEL_HIGH, WINHTTP_CALLBACK_FLAG_SECURE_FAILURE,
    WINHTTP_CALLBACK_STATUS_CONNECTED_TO_SERVER, WINHTTP_CALLBACK_STATUS_CONNECTING_TO_SERVER, WINHTTP_CALLBACK_STATUS_FLAG_CERT_CN_INVALID,
    WINHTTP_CALLBACK_STATUS_FLAG_CERT_DATE_INVALID, WINHTTP_CALLBACK_STATUS_FLAG_CERT_REVOKED, WINHTTP_CALLBACK_STATUS_FLAG_INVALID_CA, WINHTTP_CALLBACK_STATUS_FLAG_INVALID_CERT,
    WINHTTP_CALLBACK_STATUS_RESOLVING_NAME, WINHTTP_CALLBACK_STATUS_SECURE_FAILURE, WINHTTP_CALLBACK_STATUS_SENDING_REQUEST, WINHTTP_DISABLE_AUTHENTICATION,
    WINHTTP_DISABLE_COOKIES, WINHTTP_DISABLE_KEEP_ALIVE, WINHTTP_DISABLE_REDIRECTS, WINHTTP_FLAG_SECURE, WINHTTP_OPEN_REQUEST_FLAGS, WINHTTP_OPTION_AUTOLOGON_POLICY,
    WINHTTP_OPTION_DISABLE_FEATURE, WINHTTP_OPTION_RECEIVE_RESPONSE_TIMEOUT, WINHTTP_OPTION_RECEIVE_TIMEOUT, WINHTTP_OPTION_SECURITY_KEY_BITNESS, WINHTTP_QUERY_CONTENT_ENCODING,
    WINHTTP_QUERY_CONTENT_LENGTH, WINHTTP_QUERY_FLAG_NUMBER, WINHTTP_QUERY_FLAG_NUMBER64, WINHTTP_QUERY_STATUS_CODE, WinHttpCloseHandle, WinHttpConnect, WinHttpOpen,
    WinHttpOpenRequest, WinHttpQueryDataAvailable, WinHttpQueryHeaders, WinHttpQueryOption, WinHttpReadData, WinHttpReceiveResponse, WinHttpSendRequest, WinHttpSetOption,
    WinHttpSetStatusCallback, WinHttpSetTimeouts,
};
use windows::core::{Error, HSTRING, PCWSTR, w};

const TOO_LONG: &str = "no answer in time";
const EARLY: &str = "the connection ended early";
const NO_WAY: &str = "the proxy made no connection to the site";
const ENCODED: &str = "the answer is packed, which was not asked for";

/// The site's icons, by Windows.
#[derive(Clone)]
pub struct SystemWeb {
    /// How every address must begin.
    site: String,
    answer: f64,
    whole: f64,
    /// A proxy in place of the one that Windows names; only a test has one.
    proxy: Option<String>,
    /// Whether a certificate that nobody vouches for will do. The program itself has no such thing: it is in no build but the tests'.
    #[cfg(test)]
    any_certificate: bool,
}

impl SystemWeb {
    pub fn new() -> Self {
        Self {
            site: SITE.to_owned(),
            answer: ANSWER,
            whole: WHOLE,
            proxy: None,
            #[cfg(test)]
            any_certificate: false,
        }
    }
}

impl Default for SystemWeb {
    fn default() -> Self {
        Self::new()
    }
}

impl Web for SystemWeb {
    fn get(&self, address: &str) -> Result<Answer, String> {
        let below = address.strip_prefix(&self.site).ok_or("the address is not one that LeafPeek may ask")?;
        system::keep_out::ask(address)?;
        let (tell, told) = mpsc::channel();
        let (web, path) = (self.clone(), format!("/{below}"));
        let asks = move || {
            let got = web.ask(&path, &tell);
            let _ = tell.send(Some(got)); // nobody waits any more: the time was over
        };
        let (began, whole) = (Instant::now(), Duration::from_secs_f64(self.whole));
        std::thread::Builder::new().name("icons".to_owned()).spawn(asks).map_err(|error| error.to_string())?;
        loop {
            let left = whole.saturating_sub(began.elapsed()).min(Duration::from_secs_f64(self.answer));
            match told.recv_timeout(left) {
                Ok(Some(got)) => return got,
                Ok(None) => {} // one step further
                Err(_) => return Err(TOO_LONG.to_owned()),
            }
        }
    }
}

/// Something that WinHTTP opened, closed when it is no longer needed.
struct Handle(*mut c_void);

impl Handle {
    fn new(opened: *mut c_void) -> Result<Self, String> {
        // SAFETY: the call reads the number of this thread's last error.
        if opened.is_null() { Err(words(&Error::from_thread(), 0)) } else { Ok(Self(opened)) }
    }

    fn set(&self, option: u32, value: u32) -> Result<(), String> {
        // SAFETY: the handle is open, and each option that is set here takes a number of 4 bytes, which lives until the call is over.
        unsafe { WinHttpSetOption(Some(self.0), option, Some(&value.to_ne_bytes())) }.map_err(|error| words(&error, 0))
    }
}

impl Drop for Handle {
    fn drop(&mut self) {
        // SAFETY: the handle is open, belongs to this value alone, and no call uses it any more: all are made on one thread, one after the other.
        let _ = unsafe { WinHttpCloseHandle(self.0) };
    }
}

/// Where each step of a download is told, and at last what came of it.
type Tell = mpsc::Sender<Option<Result<Answer, String>>>;

/// What Windows' calls to `happened` write to.
struct Steps {
    tell: Tell,
    /// Why the site's certificate is not accepted.
    reasons: AtomicU32,
}

/// The steps inside the call that sends the request. Each has its own time, as in Python: looking up the name, connecting to an address, agreeing on a secure
/// connection, sending.
const STEPS: u32 =
    WINHTTP_CALLBACK_STATUS_RESOLVING_NAME | WINHTTP_CALLBACK_STATUS_CONNECTING_TO_SERVER | WINHTTP_CALLBACK_STATUS_CONNECTED_TO_SERVER | WINHTTP_CALLBACK_STATUS_SENDING_REQUEST;

/// Windows calls it during a call of the same request: at each of `STEPS`, and when it does not accept the site's certificate, with the reasons.
unsafe extern "system" fn happened(_: *mut c_void, context: usize, what: u32, why: *mut c_void, size: u32) {
    // SAFETY: `context` is the address of the `Steps` in `ask`, which live longer than the request, or 0 before the request is sent.
    let Some(steps) = (unsafe { (context as *const Steps).as_ref() }) else { return };
    if what != WINHTTP_CALLBACK_STATUS_SECURE_FAILURE {
        let _ = steps.tell.send(None); // nobody waits any more: the thread notices it at the end of its call
    } else if size == 4 {
        // SAFETY: Windows gives the reasons as a number of these 4 bytes, or null.
        if let Some(why) = unsafe { why.cast::<u32>().as_ref() } {
            steps.reasons.store(*why, Ordering::SeqCst);
        }
    }
}

/// Why a certificate is not accepted.
fn against(reasons: u32) -> &'static str {
    match reasons {
        _ if reasons & WINHTTP_CALLBACK_STATUS_FLAG_CERT_REVOKED != 0 => "it was withdrawn",
        _ if reasons & WINHTTP_CALLBACK_STATUS_FLAG_INVALID_CA != 0 => "nobody whom Windows trusts vouches for it",
        _ if reasons & WINHTTP_CALLBACK_STATUS_FLAG_CERT_CN_INVALID != 0 => "it is for another name",
        _ if reasons & WINHTTP_CALLBACK_STATUS_FLAG_CERT_DATE_INVALID != 0 => "it is no longer valid, or not yet, by this computer's clock",
        _ if reasons & WINHTTP_CALLBACK_STATUS_FLAG_INVALID_CERT != 0 => "it is broken",
        _ => "no secure connection could be made",
    }
}

impl SystemWeb {
    fn ask(&self, path: &str, tell: &Tell) -> Result<Answer, String> {
        let end = Instant::now() + Duration::from_secs_f64(self.whole);
        let steps = Steps { tell: tell.clone(), reasons: AtomicU32::new(0) }; // before the handles, so that it goes after them
        let further = || tell.send(None).map_err(|_| TOO_LONG.to_owned());
        let words = |error: &Error| words(error, steps.reasons.load(Ordering::SeqCst));
        let secure = self.site.starts_with("https://");
        let place = self.site.split("://").nth(1).unwrap_or_default().trim_end_matches('/');
        let (host, port) = match place.split_once(':') {
            Some((host, port)) => (host, port.parse().map_err(|_| "the address cannot be read")?),
            None => (place, if secure { INTERNET_DEFAULT_HTTPS_PORT } else { INTERNET_DEFAULT_HTTP_PORT }),
        };
        let agent = HEADERS.iter().find(|(name, _)| *name == "User-Agent").map_or("", |(_, value)| value);
        let others = HEADERS.iter().filter(|(name, _)| *name != "User-Agent").chain(&[("Accept-Encoding", "identity")]); // the last as Python's own library says
        let headers: Vec<u16> = others.map(|(name, value)| format!("{name}: {value}\r\n")).collect::<String>().encode_utf16().collect();
        let (host, path, agent) = (HSTRING::from(host), HSTRING::from(path), HSTRING::from(agent));
        let named = self.proxy.as_ref().map(HSTRING::from);
        let (how, proxy) = match &named {
            Some(proxy) => (WINHTTP_ACCESS_TYPE_NAMED_PROXY, PCWSTR(proxy.as_ptr())),
            None => (WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, PCWSTR::null()),
        };
        // SAFETY: the texts end in 0 and live until the call is over; the session is open until `session` goes, after all that was opened from it.
        let session = Handle::new(unsafe { WinHttpOpen(&agent, how, proxy, PCWSTR::null(), 0) })?;
        let step = milliseconds(Duration::from_secs_f64(self.answer.min(self.whole)));
        // SAFETY: the session is open; the limits are numbers, for looking up the name, connecting, sending and receiving.
        unsafe { WinHttpSetTimeouts(session.0, step, step, step, step) }.map_err(|error| words(&error))?;
        // SAFETY: as above.
        let connection = Handle::new(unsafe { WinHttpConnect(session.0, &host, port, 0) })?;
        let flags = if secure { WINHTTP_FLAG_SECURE } else { WINHTTP_OPEN_REQUEST_FLAGS(0) };
        // SAFETY: as above; there is no list of kinds that are accepted, as the headers name them.
        let request = Handle::new(unsafe { WinHttpOpenRequest(connection.0, w!("GET"), &path, PCWSTR::null(), PCWSTR::null(), null(), flags) })?;
        // SAFETY: the request is open, and `happened` has the type that Windows asks for and is there as long as the program.
        unsafe { WinHttpSetStatusCallback(request.0, Some(happened), STEPS | WINHTTP_CALLBACK_FLAG_SECURE_FAILURE, 0) };
        // Without authentication nobody, neither site nor proxy, gets the player's name at this computer
        request.set(WINHTTP_OPTION_DISABLE_FEATURE, WINHTTP_DISABLE_COOKIES | WINHTTP_DISABLE_REDIRECTS | WINHTTP_DISABLE_AUTHENTICATION | WINHTTP_DISABLE_KEEP_ALIVE)?;
        request.set(WINHTTP_OPTION_AUTOLOGON_POLICY, WINHTTP_AUTOLOGON_SECURITY_LEVEL_HIGH)?; // a second guard, for proxies
        request.set(WINHTTP_OPTION_RECEIVE_RESPONSE_TIMEOUT, step.unsigned_abs())?;
        #[cfg(test)]
        if self.any_certificate {
            use windows::Win32::Networking::WinHttp::{SECURITY_FLAG_IGNORE_UNKNOWN_CA, WINHTTP_OPTION_SECURITY_FLAGS};
            request.set(WINHTTP_OPTION_SECURITY_FLAGS, SECURITY_FLAG_IGNORE_UNKNOWN_CA)?;
        }
        // SAFETY: the request is open, and the headers live until the call is over; nothing is sent behind them. `steps` lives longer than the request.
        unsafe { WinHttpSendRequest(request.0, Some(&headers), None, 0, 0, (&raw const steps) as usize) }.map_err(|error| words(&error))?;
        further()?;
        // SAFETY: the request is open and was sent.
        unsafe { WinHttpReceiveResponse(request.0, null_mut()) }.map_err(|error| words(&error))?;
        further()?;
        if secure && !is_secure(&request) {
            return Err(NO_WAY.to_owned());
        }
        // 0 for one that is no number of an answer, which counts as a failure
        let status = number(&request, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER).and_then(|status| status.try_into().ok()).unwrap_or_default();
        if status == 200 && encoded(&request) {
            return Err(ENCODED.to_owned()); // of any other status nothing is read, and a packed 404 is a 404
        }
        let mut answer = Answer { status, length: number(&request, WINHTTP_QUERY_CONTENT_LENGTH | WINHTTP_QUERY_FLAG_NUMBER64), data: Vec::new() };
        if status != 200 || answer.length.is_some_and(|length| length > MOST as u64) {
            return Ok(answer);
        }
        let mut part = [0; 8192];
        while answer.data.len() <= MOST {
            let left = end.saturating_duration_since(Instant::now());
            if left.is_zero() {
                return Err(TOO_LONG.to_owned());
            }
            request.set(WINHTTP_OPTION_RECEIVE_TIMEOUT, step.min(milliseconds(left)).unsigned_abs())?;
            let (mut there, mut came) = (0, 0);
            // SAFETY: the request is open, and `there` lives until the call is over. It waits until something has come, where the reading waits for all.
            unsafe { WinHttpQueryDataAvailable(request.0, &mut there) }.map_err(|error| words(&error))?;
            if there == 0 {
                break;
            }
            let wanted = part.len().min(MOST + 1 - answer.data.len()).min(there as usize);
            // SAFETY: the request is open, `part` has room for `wanted` bytes, and both places live until the call is over.
            unsafe { WinHttpReadData(request.0, part.as_mut_ptr().cast(), wanted as u32, &mut came) }.map_err(|error| words(&error))?;
            if came == 0 {
                break;
            }
            further()?;
            answer.data.extend(part.iter().take(came as usize));
        }
        if answer.length.is_some_and(|length| length > answer.data.len() as u64) { Err(EARLY.to_owned()) } else { Ok(answer) }
    }
}

/// At least 1, since 0 is no limit at all for Windows.
fn milliseconds(time: Duration) -> i32 {
    i32::try_from(time.as_millis()).unwrap_or(i32::MAX).max(1)
}

/// A header that is a number; `None` where the answer has none such. `which` says how many bytes Windows writes.
fn number(request: &Handle, which: u32) -> Option<u64> {
    let (mut value, mut size) = (0_u64, if which & WINHTTP_QUERY_FLAG_NUMBER64 == 0 { 4 } else { 8 });
    // SAFETY: the request is open and answered; `value` has room for the 4 or 8 bytes that `size` names. Windows' processors all write the low bytes first.
    unsafe { WinHttpQueryHeaders(request.0, which, PCWSTR::null(), Some((&raw mut value).cast()), &mut size, null_mut()) }.ok().map(|()| value)
}

/// Whether the answer came over a secure connection, and so from the site. Windows gives the refusal of a proxy as if the site had answered.
fn is_secure(request: &Handle) -> bool {
    let (mut bits, mut size) = (0_u32, 4);
    // SAFETY: the request is open and answered, and `bits` has room for the 4 bytes that `size` names.
    unsafe { WinHttpQueryOption(request.0, WINHTTP_OPTION_SECURITY_KEY_BITNESS, Some((&raw mut bits).cast()), &mut size) }.is_ok() && bits != 0
}

/// Whether the answer says that it is packed, or says something of that kind that cannot be read. "identity" means that it is not.
fn encoded(request: &Handle) -> bool {
    let (mut text, mut size) = ([0_u16; 16], 32);
    // SAFETY: the request is open and answered, and `text` has room for the 32 bytes that `size` names.
    let read = unsafe { WinHttpQueryHeaders(request.0, WINHTTP_QUERY_CONTENT_ENCODING, PCWSTR::null(), Some(text.as_mut_ptr().cast()), &mut size, null_mut()) };
    match read {
        Ok(()) => !String::from_utf16_lossy(text.get(..size as usize / 2).unwrap_or_default()).trim().eq_ignore_ascii_case("identity"),
        Err(error) => number_of(&error) != ERROR_WINHTTP_HEADER_NOT_FOUND,
    }
}

/// Windows' own number, which every error of WinHTTP's holds.
fn number_of(error: &Error) -> u32 {
    error.code().0 as u32 & 0xFFFF
}

/// An error in words that hold nothing of what the site or a proxy sent.
fn words(error: &Error, reasons: u32) -> String {
    match number_of(error) {
        ERROR_WINHTTP_TIMEOUT => TOO_LONG.to_owned(),
        ERROR_WINHTTP_CONNECTION_ERROR => EARLY.to_owned(),
        ERROR_WINHTTP_SECURE_FAILURE => format!("the site's certificate is not accepted: {}", against(reasons)),
        other => format!("WinHTTP {other}"),
    }
}

/// These ask a small server on this computer, never the internet.
#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use std::io::{Read, Write};
    use std::net::{TcpListener, TcpStream};
    use std::thread::{self, JoinHandle};

    use super::*;

    fn head_of(connection: &mut TcpStream) -> String {
        let (mut head, mut byte) = (Vec::new(), [0]);
        while !head.ends_with(b"\r\n\r\n") && connection.read(&mut byte).is_ok_and(|count| count > 0) {
            head.extend(byte);
        }
        String::from_utf8_lossy(&head).into_owned()
    }

    /// A server that takes one connection, says `parts`, and then listens until LeafPeek hangs up, or hangs up itself. It gives what it was asked.
    fn server(parts: Vec<Vec<u8>>, hangs_up: bool) -> (SystemWeb, JoinHandle<String>) {
        let listening = TcpListener::bind("127.0.0.1:0").unwrap();
        let web = SystemWeb { site: format!("http://{}/", listening.local_addr().unwrap()), answer: 5.0, whole: 10.0, proxy: None, any_certificate: false };
        let run = move || {
            let (mut connection, _) = listening.accept().unwrap();
            let asked = head_of(&mut connection);
            for part in parts {
                let _ = connection.write_all(&part); // LeafPeek may hang up first
            }
            if !hangs_up {
                let _ = connection.read(&mut [0]);
            }
            asked
        };
        (web, thread::spawn(run))
    }

    /// What LeafPeek gets, and what the server was asked.
    fn asked(parts: &[&[u8]], hangs_up: bool) -> (Result<Answer, String>, String) {
        let (web, server) = server(parts.iter().map(|part| part.to_vec()).collect(), hangs_up);
        let got = web.get(&format!("{}icons/02000000.png", web.site));
        (got, server.join().unwrap())
    }

    fn answer(status: u16, length: Option<u64>, data: &[u8]) -> Result<Answer, String> {
        Ok(Answer { status, length, data: data.to_vec() })
    }

    #[test]
    fn the_limits_are_those_that_are_written() {
        let web = SystemWeb::new();
        assert_eq!((web.site.as_str(), web.answer, web.whole, web.proxy, MOST), ("https://osmsdataexplorer.com/", 5.0, 10.0, None, 65_536));
    }

    #[test]
    fn a_proxy_that_refuses_is_not_the_site_s_answer() {
        for status in [403, 404, 407, 502] {
            let (mut web, server) = server(vec![format!("HTTP/1.1 {status} x\r\nContent-Length: 6\r\n\r\nMARKER").into_bytes()], true);
            web.proxy = Some(web.site.trim_start_matches("http://").trim_end_matches('/').to_owned());
            web.site = "https://site.invalid/".to_owned();
            assert_eq!(web.get("https://site.invalid/a.png"), Err(NO_WAY.to_owned()));
            assert!(server.join().unwrap().starts_with("CONNECT site.invalid:443 ")); // the proxy is not told which icon
        }
        for status in [200, 301] {
            let (mut web, server) = server(vec![format!("HTTP/1.1 {status} x\r\nLocation: https://site.invalid/\r\nContent-Length: 6\r\n\r\nMARKER").into_bytes()], true);
            web.proxy = Some(web.site.trim_start_matches("http://").trim_end_matches('/').to_owned());
            web.site = "https://site.invalid/".to_owned();
            assert!(web.get("https://site.invalid/a.png").is_err());
            server.join().unwrap();
        }
    }

    #[test]
    fn a_slow_answer_counts_as_long_as_something_arrives() {
        let listening = TcpListener::bind("127.0.0.1:0").unwrap();
        let web = SystemWeb { site: format!("http://{}/", listening.local_addr().unwrap()), answer: 1.0, whole: 10.0, proxy: None, any_certificate: false };
        let site = thread::spawn(move || {
            let (mut connection, _) = listening.accept().unwrap();
            head_of(&mut connection);
            connection.write_all(b"HTTP/1.1 200 OK\r\nContent-Length: 15\r\n\r\n").unwrap();
            // Between two bytes it listens for a while whether LeafPeek has hung up
            connection.set_read_timeout(Some(Duration::from_millis(100))).unwrap();
            for byte in b"abcdefghijklmno" {
                assert!(connection.read(&mut [0]).is_err());
                connection.write_all(&[*byte]).unwrap();
            }
        });
        let began = Instant::now();
        assert_eq!(web.get(&web.site), answer(200, Some(15), b"abcdefghijklmno"));
        assert!(began.elapsed() > Duration::from_secs(1)); // longer than `answer`
        site.join().unwrap();
    }

    #[test]
    fn a_packed_answer_is_refused_before_it_is_read() {
        for how in ["gzip", "GZIP", "br", "gzip, identity", "a-very-long-name-of-a-way-to-pack"] {
            let head = format!("HTTP/1.1 200 OK\r\nContent-Encoding: {how}\r\nContent-Length: 3\r\n\r\n");
            assert_eq!(asked(&[head.as_bytes()], false).0, Err(ENCODED.to_owned())); // the site never sends the rest
        }
        assert_eq!(asked(&[b"HTTP/1.1 404 x\r\nContent-Encoding: gzip\r\nContent-Length: 3\r\n\r\n"], false).0, answer(404, Some(3), b""));
        for how in ["identity", "Identity"] {
            let head = format!("HTTP/1.1 200 OK\r\nContent-Encoding: {how}\r\nContent-Length: 3\r\n\r\nabc");
            assert_eq!(asked(&[head.as_bytes()], false).0, answer(200, Some(3), b"abc"));
        }
    }

    /// Windows would otherwise answer such a question by itself, with who is signed in at this computer.
    #[test]
    fn a_proxy_that_asks_who_the_player_is_hears_nothing() {
        for how in ["Negotiate", "NTLM"] {
            let listening = TcpListener::bind("127.0.0.1:0").unwrap();
            let place = listening.local_addr().unwrap();
            let proxy = thread::spawn(move || {
                let mut heads = Vec::new();
                loop {
                    let (mut connection, _) = listening.accept().unwrap();
                    loop {
                        let head = head_of(&mut connection);
                        if head == "the end\r\n\r\n" {
                            return heads;
                        } else if head.is_empty() {
                            break;
                        }
                        heads.push(head);
                        let _ = connection.write_all(format!("HTTP/1.1 407 x\r\nProxy-Authenticate: {how}\r\nContent-Length: 0\r\n\r\n").as_bytes());
                    }
                }
            });
            let site = "http://site.invalid/".to_owned();
            let web = SystemWeb { site: site.clone(), answer: 5.0, whole: 10.0, proxy: Some(place.to_string()), any_certificate: false };
            assert_eq!(web.get(&site), answer(407, Some(0), b""));
            TcpStream::connect(place).unwrap().write_all(b"the end\r\n\r\n").unwrap();
            let heads = proxy.join().unwrap();
            assert!(heads.len() == 1 && !heads.concat().to_lowercase().contains("authorization"), "{heads:?}");
        }
    }

    /// Each step has its own time. The proxy's name stands for two addresses, and Windows needs about two seconds to give up the first, where nobody listens;
    /// the proxy then waits for one more. Both lie within one call of WinHTTP's, and together they take longer than `answer`.
    #[test]
    fn a_connection_that_is_slow_at_two_steps_is_waited_for() {
        let listening = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = listening.local_addr().unwrap().port();
        let proxy = thread::spawn(move || {
            let (mut connection, _) = listening.accept().unwrap();
            head_of(&mut connection);
            connection.set_read_timeout(Some(Duration::from_secs(1))).unwrap();
            let waits = connection.read(&mut [0]).is_err(); // for a second LeafPeek says nothing, and does not hang up
            let _ = connection.write_all(b"HTTP/1.1 502 x\r\nContent-Length: 0\r\n\r\n");
            waits
        });
        let web = SystemWeb { site: "https://site.invalid/".to_owned(), answer: 2.5, whole: 10.0, proxy: Some(format!("localhost:{port}")), any_certificate: false };
        assert_eq!(web.get(&web.site), Err(NO_WAY.to_owned()));
        assert!(proxy.join().unwrap());
    }

    /// Heads that only announce another one are passed over; behind the answer's own head everything is its body.
    #[test]
    fn one_head_is_taken_for_an_answer() {
        for first in ["100 Continue", "102 x", "103 Early Hints"] {
            let sent = format!("HTTP/1.1 {first}\r\nContent-Length: 9\r\n\r\nHTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc");
            assert_eq!(asked(&[sent.as_bytes()], false).0, answer(200, Some(3), b"abc"));
        }
        assert_eq!(asked(&[b"HTTP/1.1 200 OK\r\n\r\nHTTP/1.1 404 x\r\n\r\n"], true).0, answer(200, None, b"HTTP/1.1 404 x\r\n\r\n"));
    }

    #[test]
    fn no_other_address_is_asked() {
        for address in [
            "http://osmsdataexplorer.com/a.png",
            "https://osmsdataexplorer.com.example/a.png",
            "https://osmsdataexplorer.com:444/",
            "https://a@osmsdataexplorer.com/",
            "file:///C:/Windows/win.ini",
        ] {
            assert_eq!(SystemWeb::new().get(address), Err("the address is not one that LeafPeek may ask".to_owned()));
        }
    }

    #[test]
    fn the_request_holds_nothing_of_the_player() {
        let (got, asked) = asked(&[b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\nSet-Cookie: a=b\r\n\r\nabc"], false);
        assert_eq!(got, answer(200, Some(3), b"abc"));
        let mut lines: Vec<&str> = asked.trim_end().lines().filter(|line| !line.starts_with("Host: 127.0.0.1:")).collect();
        lines.sort_unstable();
        assert_eq!(lines, ["Accept-Encoding: identity", "Accept: image/png", "Connection: Close", "GET /icons/02000000.png HTTP/1.1", "User-Agent: LeafPeek"]);
    }

    #[test]
    fn a_redirect_is_the_answer_and_is_not_followed() {
        let elsewhere = TcpListener::bind("127.0.0.1:0").unwrap();
        elsewhere.set_nonblocking(true).unwrap();
        for status in [301, 302, 303, 307, 308] {
            let head = format!("HTTP/1.1 {status} x\r\nLocation: http://{}/\r\nContent-Length: 0\r\n\r\n", elsewhere.local_addr().unwrap());
            assert_eq!(asked(&[head.as_bytes()], false).0, answer(status, Some(0), b""));
        }
        assert!(elsewhere.accept().is_err_and(|error| error.kind() == std::io::ErrorKind::WouldBlock)); // nobody came
    }

    #[test]
    fn what_is_too_large_is_left_without_waiting_for_the_rest() {
        let said = format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n", MOST + 1);
        assert_eq!(asked(&[said.as_bytes()], false).0, answer(200, Some(MOST as u64 + 1), b""));
        for (sent, hangs_up, kept) in [(MOST + 100, false, MOST + 1), (MOST, true, MOST)] {
            let (got, _) = asked(&[b"HTTP/1.1 200 OK\r\n\r\n", &vec![b'x'; sent]], hangs_up);
            assert_eq!(got.map(|answer| (answer.length, answer.data.len())), Ok((None, kept)));
        }
    }

    #[test]
    fn a_connection_that_ends_early_says_so() {
        assert_eq!(asked(&[b"HTTP/1.1 200 OK\r\nContent-Length: 500\r\n\r\nabc"], true).0, Err(EARLY.to_owned()));
        assert!(asked(&[], true).0.is_err());
    }

    #[test]
    fn other_answers_and_a_question_for_a_password_are_given_as_they_are() {
        assert_eq!(asked(&[b"HTTP/1.1 404 x\r\nContent-Length: 2\r\n\r\nno"], false).0, answer(404, Some(2), b""));
        for how in ["Basic realm=\"MARKER\"", "Negotiate", "NTLM"] {
            let password = format!("HTTP/1.1 401 x\r\nWWW-Authenticate: {how}\r\nContent-Length: 0\r\n\r\n");
            assert_eq!(asked(&[password.as_bytes()], false).0, answer(401, Some(0), b""));
        }
    }

    #[test]
    fn silence_and_a_slow_answer_are_given_up() {
        for (parts, answer, whole) in [(vec![], 0.2, 10.0), (vec![b"HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\nabc".to_vec()], 10.0, 0.3)] {
            let (mut web, server) = server(parts, false);
            (web.answer, web.whole) = (answer, whole);
            let began = Instant::now();
            assert_eq!(web.get(&web.site), Err(TOO_LONG.to_owned()));
            assert!(began.elapsed() < Duration::from_secs(3)); // for limits below half a second
            server.join().unwrap(); // LeafPeek has hung up
        }
    }

    #[test]
    fn an_error_s_words_hold_nothing_that_was_sent() {
        for sent in [&b"MARKER\n\n"[..], b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzzMARKER\r\n", b""] {
            let (got, _) = asked(&[sent], true);
            assert!(!format!("{got:?}").contains("MARKER") || got.is_ok(), "{got:?}");
        }
        let nobody = TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap(); // closed again at once
        let web = SystemWeb { site: format!("http://{nobody}/"), answer: 5.0, whole: 10.0, proxy: None, any_certificate: false };
        assert_eq!(web.get(&web.site), Err("WinHTTP 12029".to_owned()));
    }

    /// Ends the program and takes away the folder, also when the test fails.
    struct Site(std::process::Child, std::path::PathBuf);

    impl Drop for Site {
        fn drop(&mut self) {
            let _ = self.0.kill();
            let _ = self.0.wait();
            let _ = std::fs::remove_dir_all(&self.1);
        }
    }

    /// The site is `openssl`, which Git for Windows brings, with a certificate made here, which nobody has vouched for.
    #[test]
    fn a_certificate_that_nobody_vouches_for_is_not_accepted() {
        use std::io::{BufRead, BufReader};
        use std::process::{Command, Stdio};

        let of_git = r"C:\Program Files\Git\usr\bin\openssl.exe";
        if !std::path::Path::new(of_git).exists() {
            eprintln!("left out: it needs the openssl of Git for Windows");
            return;
        }
        let folder = std::env::temp_dir().join(format!("leafpeek-web-{}", std::process::id()));
        std::fs::create_dir_all(&folder).unwrap();
        let openssl = |words: &str| {
            let mut command = Command::new(of_git);
            command.args(words.split(' ')).current_dir(&folder).stdin(Stdio::null()).stderr(Stdio::null());
            command
        };
        assert!(openssl("req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=127.0.0.1 -keyout key.pem -out site.pem").stdout(Stdio::null()).status().unwrap().success());
        let port = TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap().port(); // free again at once
        let mut site = Site(openssl(&format!("s_server -accept {port} -key key.pem -cert site.pem -www")).stdout(Stdio::piped()).spawn().unwrap(), folder.clone());
        let output = BufReader::new(site.0.stdout.take().unwrap());
        assert!(output.lines().map_while(Result::ok).any(|line| line == "ACCEPT")); // it listens now
        let mut web = SystemWeb { site: format!("https://127.0.0.1:{port}/"), answer: 5.0, whole: 10.0, proxy: None, any_certificate: false };
        assert_eq!(web.get(&web.site), Err("the site's certificate is not accepted: nobody whom Windows trusts vouches for it".to_owned()));
        // With a certificate that will do, the answer over the secure connection is the site's
        web.any_certificate = true;
        let got = web.get(&web.site).unwrap();
        assert!(got.status == 200 && String::from_utf8_lossy(&got.data).contains("s_server"), "{got:?}");
    }
}
