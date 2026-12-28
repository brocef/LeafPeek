//! Asks for the items' icons over https, with macOS' own NSURLSession. Follows `_download` and `_opener` in `leafpeek/host/item_icons.py`; what it must
//! keep to is said at `system::web::Web`.
//!
//! Each download has a session of its own, as Python makes an opener for each, so that a changed proxy is seen and nothing stays behind.
//!
//! Two limits remain, found by trying. Both need the one site that is asked to turn hostile, and nothing simple in NSURLSession ends them:
//!
//! - **An answer whose headers never end:** `get` gives up after `ANSWER` seconds, but macOS may keep the connection, go on reading headers from it, with up
//!   to about half a processor and with memory for each new header, and hold up the next `get` until its time is over too. This lasts until the site stops or
//!   LeafPeek ends. Cancelling the task before the session, suspending it, or giving up before macOS' own limit changes nothing.
//! - **A packed answer** is refused at its head, but macOS unpacks what came together with the head before it asks. That was mostly about 40 MB of memory,
//!   and once in a while several hundred, for zeros sent without a pause by a server on the same computer.

use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::{Mutex, PoisonError};
use std::time::Duration;

use block2::DynBlock;
use objc2::rc::{Retained, autoreleasepool};
use objc2::runtime::{NSObject, NSObjectProtocol, ProtocolObject};
use objc2::{AnyThread, DefinedClass, define_class, msg_send};
use objc2_foundation::{
    NSData, NSError, NSHTTPCookieAcceptPolicy, NSHTTPURLResponse, NSMutableURLRequest, NSString, NSURL, NSURLAuthenticationChallenge, NSURLAuthenticationMethodServerTrust,
    NSURLCredential, NSURLErrorDomain, NSURLErrorNetworkConnectionLost, NSURLErrorServerCertificateHasBadDate, NSURLErrorServerCertificateHasUnknownRoot,
    NSURLErrorServerCertificateNotYetValid, NSURLErrorServerCertificateUntrusted, NSURLErrorTimedOut, NSURLRequest, NSURLRequestCachePolicy, NSURLResponse, NSURLSession,
    NSURLSessionAuthChallengeDisposition, NSURLSessionConfiguration, NSURLSessionDataDelegate, NSURLSessionDataTask, NSURLSessionDelegate, NSURLSessionResponseDisposition,
    NSURLSessionTask, NSURLSessionTaskDelegate,
};
use system::web::{ANSWER, Answer, HEADERS, MOST, SITE, WHOLE, Web};

const TOO_LONG: &str = "no answer in time";
const PACKED: &str = "the answer is packed, which was not asked for";
const MANY: &str = "more than one answer came";
/// Beside `HEADERS`: what Python's own library says, and an empty line where macOS would by itself name the player's language.
const PLAIN: [(&str, &str); 2] = [("Accept-Encoding", "identity"), ("Accept-Language", "")];

/// The site's icons, by macOS.
pub struct SystemWeb {
    /// How every address must begin.
    site: String,
    answer: f64,
    whole: f64,
}

impl SystemWeb {
    pub fn new() -> Self {
        Self { site: SITE.to_owned(), answer: ANSWER, whole: WHOLE }
    }
}

impl Default for SystemWeb {
    fn default() -> Self {
        Self::new()
    }
}

impl Web for SystemWeb {
    fn get(&self, address: &str) -> Result<Answer, String> {
        if !address.starts_with(&self.site) {
            return Err("the address is not one that LeafPeek may ask".to_owned());
        }
        system::keep_out::ask(address)?;
        autoreleasepool(|_| {
            let url = NSURL::URLWithString(&NSString::from_str(address)).ok_or("the address cannot be read")?;
            let (sender, came) = mpsc::channel();
            let listener = Listener::new(sender);
            let session = self.session(&listener);
            session.dataTaskWithRequest(&request(&url)).resume();
            let got = self.wait(&came);
            session.invalidateAndCancel(); // hangs up, and lets go of the listener
            got
        })
    }
}

impl SystemWeb {
    /// macOS keeps to the limits itself; this holds should it not.
    fn wait(&self, came: &Receiver<Result<Answer, String>>) -> Result<Answer, String> {
        came.recv_timeout(Duration::from_secs_f64(self.whole)).unwrap_or_else(|_| Err(TOO_LONG.to_owned()))
    }

    /// A session that keeps nothing: no cookies, no passwords, no answers.
    fn session(&self, listener: &Listener) -> Retained<NSURLSession> {
        let how = off_the_disk();
        how.setHTTPCookieStorage(None);
        how.setHTTPShouldSetCookies(false);
        how.setHTTPCookieAcceptPolicy(NSHTTPCookieAcceptPolicy::Never);
        how.setURLCredentialStorage(None);
        how.setURLCache(None);
        how.setRequestCachePolicy(NSURLRequestCachePolicy::ReloadIgnoringLocalCacheData);
        how.setWaitsForConnectivity(false);
        how.setTimeoutIntervalForRequest(self.answer);
        how.setTimeoutIntervalForResource(self.whole);
        // SAFETY: without a queue macOS makes one that calls the listener once at a time, on a thread of its own; the listener may be used on any.
        unsafe { NSURLSession::sessionWithConfiguration_delegate_delegateQueue(&how, Some(ProtocolObject::from_ref(listener)), None) }
    }
}

/// What a session begins with: macOS' kind that writes nothing to the disk. The ordinary kind makes folders in the player's Library, whatever is set later.
fn off_the_disk() -> Retained<NSURLSessionConfiguration> {
    NSURLSessionConfiguration::ephemeralSessionConfiguration()
}

fn request(url: &NSURL) -> Retained<NSMutableURLRequest> {
    let request = NSMutableURLRequest::requestWithURL(url);
    for (name, value) in HEADERS.into_iter().chain(PLAIN) {
        request.setValue_forHTTPHeaderField(Some(&NSString::from_str(value)), &NSString::from_str(name));
    }
    request.setHTTPShouldHandleCookies(false);
    request
}

/// What came so far.
struct Heard {
    answer: Mutex<Option<Answer>>,
    done: Sender<Result<Answer, String>>,
}

impl Heard {
    /// The first thing that is told counts; whoever waits hears nothing after it.
    fn tell(&self, got: Result<Answer, String>) {
        let _ = self.done.send(got); // nobody waits any more: the time was over
    }

    /// The head of the answer came. Whether what follows it is wanted.
    ///
    /// macOS unpacks a packed answer whether or not it was asked for, and one that is small on its way can fill the memory; so none is taken. Of another status than 200
    /// nothing is taken anyway, and a packed 404 still means that there is no icon. An answer of
    /// many parts (`multipart/x-mixed-replace`) comes with a head for each part, and each would have the whole size to itself; so a second head ends it.
    fn head(&self, answer: Answer, packed: bool) -> bool {
        let mut heard = self.answer.lock().unwrap_or_else(PoisonError::into_inner);
        let refused = if packed && answer.status == 200 { Some(PACKED) } else { heard.is_some().then_some(MANY) };
        if let Some(why) = refused {
            self.tell(Err(why.to_owned()));
            return false;
        }
        let wanted = answer.status == 200 && answer.length.is_none_or(|length| length <= MOST as u64);
        if !wanted {
            self.tell(Ok(answer.clone()));
        }
        *heard = Some(answer);
        wanted
    }

    fn more(&self, data: &[u8]) {
        if let Some(answer) = self.answer.lock().unwrap_or_else(PoisonError::into_inner).as_mut() {
            answer.data.extend(data.iter().take(MOST + 1 - answer.data.len()));
            if answer.data.len() > MOST {
                self.tell(Ok(answer.clone()));
            }
        }
    }

    fn end(&self, error: Option<&NSError>) {
        let answer = self.answer.lock().unwrap_or_else(PoisonError::into_inner).take();
        self.tell(error.map_or_else(|| answer.ok_or_else(|| "no answer".to_owned()), |error| Err(words(error))));
    }
}

/// 0 for one that is no number of an answer, which counts as a failure.
fn status(response: &NSURLResponse) -> u16 {
    response.downcast_ref::<NSHTTPURLResponse>().and_then(|response| u16::try_from(response.statusCode()).ok()).unwrap_or_default()
}

/// Whether the answer says that it is packed in any way.
fn packed(response: &NSURLResponse) -> bool {
    let how = response.downcast_ref::<NSHTTPURLResponse>().and_then(|response| response.valueForHTTPHeaderField(&NSString::from_str("Content-Encoding")));
    how.is_some_and(|how| !how.to_string().trim().eq_ignore_ascii_case("identity"))
}

/// An error in words that hold nothing of what the site or a proxy sent.
fn words(error: &NSError) -> String {
    const CERTIFICATE: [isize; 4] =
        [NSURLErrorServerCertificateHasBadDate, NSURLErrorServerCertificateUntrusted, NSURLErrorServerCertificateHasUnknownRoot, NSURLErrorServerCertificateNotYetValid];
    // SAFETY: a text that macOS never changes.
    let ours = error.domain().isEqualToString(unsafe { NSURLErrorDomain });
    match error.code() {
        code if ours && code == NSURLErrorTimedOut => TOO_LONG.to_owned(),
        code if ours && code == NSURLErrorNetworkConnectionLost => "the connection ended early".to_owned(),
        code if ours && CERTIFICATE.contains(&code) => format!("the site's certificate is not accepted: {}", error.localizedDescription()),
        code => format!("{} {code}", error.domain()),
    }
}

define_class!(
    // SAFETY: NSObject asks nothing of a class made from it, and this one has no `Drop`.
    #[unsafe(super(NSObject))]
    #[ivars = Heard]
    struct Listener;

    // SAFETY: it asks nothing.
    unsafe impl NSObjectProtocol for Listener {}

    // SAFETY: the methods have the types that macOS says, and `Heard` may be used on every thread.
    unsafe impl NSURLSessionDelegate for Listener {}

    // SAFETY: as above. Each handler is called once, before the method ends.
    unsafe impl NSURLSessionTaskDelegate for Listener {
        /// No redirect is followed: the redirect itself is then the answer.
        #[unsafe(method(URLSession:task:willPerformHTTPRedirection:newRequest:completionHandler:))]
        fn redirected(&self, _: &NSURLSession, _: &NSURLSessionTask, _: &NSHTTPURLResponse, _: &NSURLRequest, go_on: &DynBlock<dyn Fn(*mut NSURLRequest)>) {
            go_on.call((std::ptr::null_mut(),));
        }

        /// macOS checks the site's certificate as it always does. Whoever asks for a password or a certificate of the player gets none, and nothing is
        /// looked for among those that macOS keeps. The question for a password is itself the answer: macOS would ask the site a second time.
        #[unsafe(method(URLSession:task:didReceiveChallenge:completionHandler:))]
        fn challenged(
            &self,
            _: &NSURLSession,
            _: &NSURLSessionTask,
            asked: &NSURLAuthenticationChallenge,
            answer: &DynBlock<dyn Fn(NSURLSessionAuthChallengeDisposition, *mut NSURLCredential)>,
        ) {
            // SAFETY: a text that macOS never changes.
            let certificate = asked.protectionSpace().authenticationMethod().isEqualToString(unsafe { NSURLAuthenticationMethodServerTrust });
            if let Some(question) = asked.failureResponse().filter(|_| !certificate) {
                self.ivars().tell(Ok(Answer { status: status(&question), length: None, data: Vec::new() }));
                return answer.call((NSURLSessionAuthChallengeDisposition::CancelAuthenticationChallenge, std::ptr::null_mut()));
            }
            let how = if certificate { NSURLSessionAuthChallengeDisposition::PerformDefaultHandling } else { NSURLSessionAuthChallengeDisposition::RejectProtectionSpace };
            answer.call((how, std::ptr::null_mut()));
        }

        #[unsafe(method(URLSession:task:didCompleteWithError:))]
        fn ended(&self, _: &NSURLSession, _: &NSURLSessionTask, error: Option<&NSError>) {
            self.ivars().end(error);
        }
    }

    // SAFETY: as above.
    unsafe impl NSURLSessionDataDelegate for Listener {
        #[unsafe(method(URLSession:dataTask:didReceiveResponse:completionHandler:))]
        fn answered(&self, _: &NSURLSession, _: &NSURLSessionDataTask, response: &NSURLResponse, go_on: &DynBlock<dyn Fn(NSURLSessionResponseDisposition)>) {
            let length = u64::try_from(response.expectedContentLength()).ok(); // -1 when it does not say
            let wanted = self.ivars().head(Answer { status: status(response), length, data: Vec::new() }, packed(response));
            go_on.call((if wanted { NSURLSessionResponseDisposition::Allow } else { NSURLSessionResponseDisposition::Cancel },));
        }

        #[unsafe(method(URLSession:dataTask:didReceiveData:))]
        fn received(&self, _: &NSURLSession, _: &NSURLSessionDataTask, data: &NSData) {
            self.ivars().more(&data.to_vec());
        }
    }
);

impl Listener {
    fn new(done: Sender<Result<Answer, String>>) -> Retained<Self> {
        let this = Self::alloc().set_ivars(Heard { answer: Mutex::default(), done });
        // SAFETY: NSObject's `init` takes nothing and always gives the object.
        unsafe { msg_send![super(this), init] }
    }
}

/// These ask a small server on this computer, never the internet.
#[cfg(test)]
mod tests {
    use std::io::{Read, Write};
    use std::net::{TcpListener, TcpStream};
    use std::thread::{self, JoinHandle};
    use std::time::Instant;

    use block2::RcBlock;
    use objc2_foundation::{NSURLAuthenticationChallengeSender, NSURLAuthenticationMethodClientCertificate, NSURLAuthenticationMethodNTLM, NSURLProtectionSpace};

    use super::*;

    type Done = Result<(), Box<dyn std::error::Error>>;

    fn head_of(connection: &mut TcpStream) -> String {
        let (mut head, mut byte) = (Vec::new(), [0]);
        while !head.ends_with(b"\r\n\r\n") && connection.read(&mut byte).is_ok_and(|count| count > 0) {
            head.extend(byte);
        }
        String::from_utf8_lossy(&head).into_owned()
    }

    /// A server that takes one connection, says `parts`, and then listens until LeafPeek hangs up, or hangs up itself. It gives what it was asked.
    fn server(parts: Vec<Vec<u8>>, hangs_up: bool) -> std::io::Result<(SystemWeb, JoinHandle<String>)> {
        let listening = TcpListener::bind("127.0.0.1:0")?;
        let web = SystemWeb { site: format!("http://{}/", listening.local_addr()?), answer: 5.0, whole: 10.0 };
        let run = move || {
            let Ok((mut connection, _)) = listening.accept() else { return String::new() };
            let asked = head_of(&mut connection);
            for part in parts {
                let _ = connection.write_all(&part); // LeafPeek may hang up first
            }
            if !hangs_up {
                let _ = connection.read(&mut [0]);
            }
            asked
        };
        Ok((web, thread::spawn(run)))
    }

    /// What LeafPeek gets, and what the server was asked.
    fn asked(parts: &[&[u8]], hangs_up: bool) -> Result<(Result<Answer, String>, String), Box<dyn std::error::Error>> {
        let (web, server) = server(parts.iter().map(|part| part.to_vec()).collect(), hangs_up)?;
        let got = web.get(&format!("{}icons/02000000.png", web.site));
        Ok((got, server.join().map_err(|_| "the server broke")?))
    }

    fn answer(status: u16, length: Option<u64>, data: &[u8]) -> Result<Answer, String> {
        Ok(Answer { status, length, data: data.to_vec() })
    }

    #[test]
    fn no_other_address_is_asked() {
        for address in [
            "http://osmsdataexplorer.com/a.png",
            "https://osmsdataexplorer.com.example/a.png",
            "https://osmsdataexplorer.com:444/",
            "https://a@osmsdataexplorer.com/",
            "file:///etc/hosts",
        ] {
            assert_eq!(SystemWeb::new().get(address), Err("the address is not one that LeafPeek may ask".to_owned()));
        }
    }

    /// The other tests hand in shorter ones.
    #[test]
    fn the_limits_are_those_that_are_written() {
        let web = SystemWeb::new();
        assert_eq!((web.site.as_str(), web.answer, web.whole, MOST), ("https://osmsdataexplorer.com/", 5.0, 10.0, 65_536));
    }

    #[test]
    fn the_request_holds_nothing_of_the_player() -> Done {
        let (got, asked) = asked(&[b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\nSet-Cookie: a=b\r\n\r\nabc"], false)?;
        assert_eq!(got, answer(200, Some(3), b"abc"));
        let mut lines: Vec<&str> = asked.trim_end().lines().filter(|line| !line.starts_with("Host: 127.0.0.1:")).collect();
        lines.sort_unstable();
        assert_eq!(
            lines,
            ["Accept-Encoding: identity", "Accept-Language: ", "Accept: image/png", "Connection: keep-alive", "GET /icons/02000000.png HTTP/1.1", "User-Agent: LeafPeek"]
        );
        Ok(())
    }

    #[test]
    fn a_redirect_is_the_answer_and_is_not_followed() -> Done {
        let elsewhere = TcpListener::bind("127.0.0.1:0")?;
        elsewhere.set_nonblocking(true)?;
        for status in [301, 302, 303, 307, 308] {
            let head = format!("HTTP/1.1 {status} x\r\nLocation: http://{}/\r\nContent-Length: 0\r\n\r\n", elsewhere.local_addr()?);
            assert_eq!(asked(&[head.as_bytes()], false)?.0, answer(status, Some(0), b""));
        }
        assert!(elsewhere.accept().is_err_and(|error| error.kind() == std::io::ErrorKind::WouldBlock)); // nobody came
        Ok(())
    }

    /// macOS tells of the answer only once some of the file has come, so the first of these sends a beginning.
    #[test]
    fn what_is_too_large_is_left_without_waiting_for_the_rest() -> Done {
        let said = format!("HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Length: {}\r\n\r\n", MOST + 1);
        assert_eq!(asked(&[said.as_bytes(), &[b'x'; 600]], false)?.0, answer(200, Some(MOST as u64 + 1), b""));
        let (got, _) = asked(&[b"HTTP/1.1 200 OK\r\n\r\n", &vec![b'x'; MOST + 100]], false)?;
        assert_eq!(got.map(|answer| (answer.length, answer.data.len())), Ok((None, MOST + 1)));
        let (got, _) = asked(&[b"HTTP/1.1 200 OK\r\n\r\n", &vec![b'x'; MOST]], true)?;
        assert_eq!(got.map(|answer| (answer.length, answer.data.len())), Ok((None, MOST)));
        Ok(())
    }

    /// "icon", packed by gzip. macOS would unpack it.
    const GZIP: [u8; 24] = [31, 139, 8, 0, 0, 0, 0, 0, 0, 3, 203, 76, 206, 207, 3, 0, 219, 41, 148, 101, 4, 0, 0, 0];

    #[test]
    fn a_packed_answer_is_refused() -> Done {
        for how in ["gzip", "GZIP", "x-gzip", "gzip, gzip", "identity, gzip", "identity\r\nContent-Encoding: gzip", "unknown"] {
            let head = format!("HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Encoding: {how}\r\nContent-Length: {}\r\n\r\n", GZIP.len());
            assert_eq!(asked(&[head.as_bytes(), &GZIP], false)?.0, Err("the answer is packed, which was not asked for".to_owned()), "{how}");
        }
        for (status, line) in [(404, "404 x"), (401, "401 x\r\nWWW-Authenticate: Basic realm=\"a\"")] {
            let head = format!("HTTP/1.1 {line}\r\nContent-Encoding: gzip\r\nContent-Length: {}\r\n\r\n", GZIP.len());
            let got = asked(&[head.as_bytes(), &GZIP], false)?.0;
            assert_eq!(got.map(|answer| (answer.status, answer.data)), Ok((status, Vec::new())), "what is not wanted needs no refusal");
        }
        for how in ["identity", "Identity"] {
            let head = format!("HTTP/1.1 200 OK\r\nContent-Encoding: {how}\r\nContent-Length: 3\r\n\r\nabc");
            assert_eq!(asked(&[head.as_bytes()], false)?.0, answer(200, Some(3), b"abc"), "{how}");
        }
        Ok(())
    }

    #[test]
    fn an_answer_of_many_parts_is_refused() -> Done {
        let head = b"HTTP/1.1 200 OK\r\nContent-Type: multipart/x-mixed-replace; boundary=B\r\n\r\n";
        let part = b"--B\r\nContent-Type: image/png\r\n\r\nabc\r\n";
        assert_eq!(asked(&[head, part, part, b"--B--\r\n"], true)?.0, Err("more than one answer came".to_owned()));
        Ok(())
    }

    /// No download is made here. Asking an ordinary session would write into the Library folder of whoever runs the tests.
    #[test]
    fn the_session_keeps_nothing_and_knows_the_limits() {
        assert!(off_the_disk().URLCache().is_none_or(|cache| cache.diskCapacity() == 0)); // the ordinary kind has room on the disk
        let session = SystemWeb::new().session(&Listener::new(mpsc::channel().0));
        let how = session.configuration();
        session.invalidateAndCancel();
        assert!(how.HTTPCookieStorage().is_none() && !how.HTTPShouldSetCookies());
        assert_eq!(how.HTTPCookieAcceptPolicy(), NSHTTPCookieAcceptPolicy::Never);
        assert!(how.URLCredentialStorage().is_none());
        assert!(how.URLCache().is_none());
        assert_eq!(how.requestCachePolicy(), NSURLRequestCachePolicy::ReloadIgnoringLocalCacheData);
        assert_eq!((how.timeoutIntervalForRequest(), how.timeoutIntervalForResource()), (ANSWER, WHOLE));
    }

    /// macOS' own limits are held by the test above.
    #[test]
    fn leafpeek_itself_gives_up_should_macos_say_nothing() {
        let (_sender, came) = mpsc::channel(); // held, so that it is the time that ends it
        let began = Instant::now();
        assert_eq!(SystemWeb { whole: 0.05, ..SystemWeb::new() }.wait(&came), Err(TOO_LONG.to_owned()));
        assert!(began.elapsed() < Duration::from_secs_f64(WHOLE));
    }

    /// What the listener answers to a question of this kind that came without an answer of the site.
    fn answered(kind: &NSString) -> Option<(NSURLSessionAuthChallengeDisposition, bool)> {
        let space = NSURLProtectionSpace::initWithHost_port_protocol_realm_authenticationMethod(
            NSURLProtectionSpace::alloc(),
            &NSString::from_str("127.0.0.1"),
            443,
            Some(&NSString::from_str("https")),
            None,
            Some(kind),
        );
        let nobody: Option<&ProtocolObject<dyn NSURLAuthenticationChallengeSender>> = None;
        // SAFETY: the types are those of the method. A session's questions are answered through the handler, so nobody asks for the sender.
        let question: Retained<NSURLAuthenticationChallenge> = unsafe {
            msg_send![
                NSURLAuthenticationChallenge::alloc(),
                initWithProtectionSpace: &*space,
                proposedCredential: None::<&NSURLCredential>,
                previousFailureCount: 0_isize,
                failureResponse: None::<&NSURLResponse>,
                error: None::<&NSError>,
                sender: nobody
            ]
        };
        let listener = Listener::new(mpsc::channel().0);
        let session = SystemWeb::new().session(&listener);
        let url = NSURL::URLWithString(&NSString::from_str("https://127.0.0.1/"))?;
        let task = session.dataTaskWithURL(&url); // never begun
        let (said, says) = mpsc::channel();
        let answer = RcBlock::new(move |how, credential: *mut NSURLCredential| {
            let _ = said.send((how, credential.is_null()));
        });
        // SAFETY: all of them live until the method ends, and the handler takes what the method gives it.
        unsafe { listener.URLSession_task_didReceiveChallenge_completionHandler(&session, &task, &question, &answer) };
        session.invalidateAndCancel();
        says.try_recv().ok()
    }

    /// With macOS' own handling it would look for a certificate or a password of the player's.
    #[test]
    fn only_the_site_s_certificate_is_left_to_macos() {
        // SAFETY: texts that macOS never changes.
        let (site, player, password) = unsafe { (NSURLAuthenticationMethodServerTrust, NSURLAuthenticationMethodClientCertificate, NSURLAuthenticationMethodNTLM) };
        assert_eq!(answered(site), Some((NSURLSessionAuthChallengeDisposition::PerformDefaultHandling, true)));
        for kind in [player, password] {
            assert_eq!(answered(kind), Some((NSURLSessionAuthChallengeDisposition::RejectProtectionSpace, true)));
        }
    }

    #[test]
    fn a_connection_that_ends_early_says_so() -> Done {
        for head in [&b"HTTP/1.1 200 OK\r\nContent-Length: 500\r\n\r\nabc"[..], b"HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Length: 500\r\n\r\nabc"] {
            assert_eq!(asked(&[head], true)?.0, Err("the connection ended early".to_owned()));
        }
        // When nothing at all came, macOS asks once more by itself, which Python does not. Here nobody listens any more by then.
        assert!(asked(&[], true)?.0.is_err());
        Ok(())
    }

    #[test]
    fn other_answers_and_a_question_for_a_password_are_given_as_they_are() -> Done {
        assert_eq!(asked(&[b"HTTP/1.1 404 x\r\nContent-Length: 2\r\n\r\nno"], false)?.0, answer(404, Some(2), b""));
        let password = b"HTTP/1.1 401 x\r\nWWW-Authenticate: Basic realm=\"MARKER\"\r\nContent-Length: 0\r\n\r\n";
        assert_eq!(asked(&[password], false)?.0, answer(401, None, b""));
        Ok(())
    }

    #[test]
    fn silence_and_a_slow_answer_are_given_up() -> Done {
        for (parts, answer, whole) in [(vec![], 0.2, 10.0), (vec![b"HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\nabc".to_vec()], 10.0, 0.3)] {
            let (mut web, server) = server(parts, false)?;
            (web.answer, web.whole) = (answer, whole);
            assert_eq!(web.get(&web.site), Err(TOO_LONG.to_owned()));
            assert!(server.join().is_ok()); // LeafPeek has hung up
        }
        Ok(())
    }

    #[test]
    fn an_error_s_words_hold_nothing_that_was_sent() -> Done {
        for sent in [&b"MARKER\n\n"[..], b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\nzzMARKER\r\n", b""] {
            let (got, _) = asked(&[sent], true)?;
            assert!(!format!("{got:?}").contains("MARKER") || got.is_ok(), "{got:?}");
        }
        let nobody = TcpListener::bind("127.0.0.1:0")?.local_addr()?; // closed again at once
        let web = SystemWeb { site: format!("http://{nobody}/"), answer: 5.0, whole: 10.0 };
        assert_eq!(web.get(&web.site), Err("NSURLErrorDomain -1004".to_owned()));
        Ok(())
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

    /// The site is macOS' own `openssl`, with a certificate made here, which nobody has vouched for.
    #[test]
    fn a_certificate_that_nobody_vouches_for_is_not_accepted() -> Done {
        use std::io::{BufRead, BufReader};
        use std::process::{Command, Stdio};

        let folder = std::env::temp_dir().join(format!("leafpeek-web-{}", std::process::id()));
        std::fs::create_dir_all(&folder)?;
        let openssl = |words: &str| {
            let mut command = Command::new("/usr/bin/openssl");
            command.args(words.split(' ')).current_dir(&folder).stdin(Stdio::null()).stderr(Stdio::null());
            command
        };
        assert!(openssl("req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=127.0.0.1 -keyout key.pem -out site.pem").stdout(Stdio::null()).status()?.success());
        let port = TcpListener::bind("127.0.0.1:0")?.local_addr()?.port(); // free again at once
        let mut site = Site(openssl(&format!("s_server -accept {port} -key key.pem -cert site.pem -www")).stdout(Stdio::piped()).spawn()?, folder.clone());
        let output = BufReader::new(site.0.stdout.take().ok_or("no output")?);
        assert!(output.lines().map_while(Result::ok).any(|line| line == "ACCEPT")); // it listens now
        let web = SystemWeb { site: format!("https://127.0.0.1:{port}/"), answer: 5.0, whole: 10.0 };
        let got = web.get(&web.site);
        assert!(got.as_ref().is_err_and(|why| why.starts_with("the site's certificate is not accepted: ")), "{got:?}");
        Ok(())
    }
}
