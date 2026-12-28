//! `leafpeek host-process`: one player's host, driven through standard input and output (docs/displays.md). Follows `leafpeek/host/process.py`.
//!
//! Every message, both ways, is 4 bytes with the length of the rest (the highest byte first), 1 byte for its kind, then its content. In: `P` a PNG
//! picture, `R` the last picture again, `M` a display's message as JSON (or one with an `ask` number, to be answered), `S` Start, which ends the
//! checking, `G` a request for a plugin's page, `B` what the share page says about the player's browser. Out: `V` the view as JSON, `G` a page, `D` the
//! answer to a message with an `ask`, `E` a problem and the kind it is about. With an `Asking` (`--less`) also, in: `H` what changed in the picture since
//! the last one (the package `frames`), and out: `W` what it asks for (`engine::asking`); `P` and `R` then begin with a head that holds the number of
//! their picture. It opens no port.
//!
//! It ends when its input closes, when asked to stop, and by itself within a few seconds when nobody reads its output any more. Who runs it stops the
//! host then, so that the plugins have their time to save, and ends the program. A write that is stuck because nobody reads ends with the program: unlike
//! Python, Rust waits for no thread then, so nothing has to be closed before (`close_output`).

use std::io::{self, Read, Write};
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::atomic::{AtomicBool, AtomicI32, Ordering};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::thread;
use std::time::Duration;

use engine::asking::{AGREES, AT_MOST, Asking, EVERY, NORMAL_SIZE, STRIP_EVERY, Taken, UNDECIDED, UNDER, Wanted, check_strip, strip_place};
use engine::inputs::{Given, PushInput, system_of};
use files::Files;
use frames::parts::{Head, Held, numbered, pixels_of};
use picture::Pixels;
use python::json::repr_text;
use reader::analysis::Parts;
use types::{Json, Object};

use crate::core::{Host, Page, Signal, locked};
use crate::given::{Clock, Level, Log, say};

/// Bytes in one message.
pub const LONGEST: usize = 64 * 1024 * 1024;
/// Seconds between two views at most.
const INTERVAL: f64 = 0.1;
/// Seconds after which the view is written again even if unchanged, so that a reader that has gone is noticed.
const KEEP_ALIVE: f64 = 2.0;
/// Seconds that `run` waits at a time before it looks again whether it was asked to stop.
const STEP: f64 = 0.2;
/// Seconds that `run` waits at the end for the message being handled, and for the views.
const HANDLING_WAIT: f64 = 5.0;
const VIEWS_WAIT: f64 = 1.0;
/// The largest whole number that JavaScript holds exactly.
const LARGEST_ASK: i64 = (1 << 53) - 1;
/// Letters of a refusal, which may quote what was sent.
const LONGEST_REASON: usize = 1000;
/// The deepest nesting of lists and objects accepted in a message; LeafPeek's own messages go three or four deep.
const DEEPEST: usize = 100;
const PART: &str = "host.process";

const PANEL: &str = include_str!("../../../leafpeek/host/web/panel.html");
const LOOK: &str = include_str!("../../../leafpeek/look/look.css");
/// `panel.html`'s, which a program elsewhere cannot fetch.
const LOOK_LINK: &str = r#"<link rel="stylesheet" href="/look.css">"#;

/// Why nothing more is read.
#[derive(Debug)]
pub enum Over {
    /// What came in can no longer be trusted.
    Broken(String),
    /// The input broke, or an answer could not be written because nobody reads any more.
    Gone,
}

impl From<io::Error> for Over {
    fn from(_: io::Error) -> Self {
        Self::Gone
    }
}

fn broken<T>(why: impl Into<String>) -> Result<T, Over> {
    Err(Over::Broken(why.into()))
}

/// Why a message was not taken. `ask` is its number, when it had a valid one.
struct Refused {
    why: String,
    ask: Option<i64>,
}

impl From<String> for Refused {
    fn from(why: String) -> Self {
        Self { why, ask: None }
    }
}

/// The next message's kind and content, or None when the input has closed.
pub fn read_message(source: &mut impl Read) -> Result<Option<(u8, Vec<u8>)>, Over> {
    // Read as far as it goes: memory is taken for what arrives, not for what the length promises
    let mut up_to = |length: usize| -> Result<Vec<u8>, Over> {
        let mut found = Vec::new();
        source.by_ref().take(length as u64).read_to_end(&mut found)?;
        Ok(found)
    };
    let head = up_to(4)?;
    if head.is_empty() {
        return Ok(None);
    }
    let Ok(head) = <[u8; 4]>::try_from(head) else { return broken("the input closed in the middle of a message") };
    let length = u32::from_be_bytes(head) as usize;
    if !(1..=LONGEST).contains(&length) {
        return broken(format!("a message of {length} bytes is not accepted"));
    }
    let mut kind = up_to(1)?;
    let content = up_to(length - 1)?;
    match kind.pop() {
        Some(kind) if content.len() == length - 1 => Ok(Some((kind, content))),
        _ => broken("the input closed in the middle of a message"),
    }
}

pub fn message(kind: u8, content: &[u8]) -> Vec<u8> {
    let length = u32::try_from(content.len() + 1).unwrap_or(u32::MAX);
    [&length.to_be_bytes()[..], &[kind], content].concat()
}

/// Whether brackets outside strings go deeper than `DEEPEST`. Asked before the content is read as JSON, which goes one call deeper with each level.
fn nested_too_deeply(content: &[u8]) -> bool {
    let (mut depth, mut in_string, mut escaped) = (0_usize, false, false);
    let mut below = 0_usize; // closed without having been opened: Python counts below zero
    for byte in content {
        if std::mem::take(&mut escaped) {
            continue;
        }
        match (byte, in_string) {
            (b'\\', true) => escaped = true,
            (b'"', _) => in_string = !in_string,
            (b'[' | b'{', false) if below > 0 => below -= 1,
            (b'[' | b'{', false) => depth += 1,
            (b']' | b'}', false) if depth == 0 => below += 1,
            (b']' | b'}', false) => depth -= 1,
            _ => {}
        }
        if depth > DEEPEST {
            return true;
        }
    }
    false
}

/// JSON sent in, without NaN or Infinity (which could not be sent back out) and without nesting deeper than `DEEPEST`.
pub fn parse(content: &[u8]) -> Result<Json, String> {
    if nested_too_deeply(content) {
        return Err(format!("the JSON is nested too deeply (more than {DEEPEST} levels)"));
    }
    Json::parse_strictly(content)
}

/// The `ask` number of a JSON message that is to be answered and has exactly these keys, sorted; any keys when None. Refused for any other.
fn asked(found: &Json, keys: Option<&[&str]>) -> Result<i64, Refused> {
    let ask = match found.get("ask") {
        Some(Json::Whole(ask)) if (0..=LARGEST_ASK).contains(ask) => *ask,
        _ => return Err(format!("its `ask` must be a whole number from 0 to {LARGEST_ASK}").into()),
    };
    let exactly = |keys: &&[&str]| found.object().is_some_and(|object| object.len() == keys.len() && keys.iter().all(|key| object.has(key)));
    match keys.filter(|keys| !exactly(keys)) {
        Some(keys) => Err(Refused { why: format!("it must have exactly these keys: {}", keys.join(", ")), ask: Some(ask) }),
        None => Ok(ask),
    }
}

fn cut(text: &str) -> String {
    match text.char_indices().nth(LONGEST_REASON) {
        Some((end, _)) => format!("{} … (cut)", text.get(..end).unwrap_or_default()),
        None => text.to_owned(),
    }
}

/// What Python says of `wanted["plugin"]` when that cannot be asked, or the value.
fn plugin_of(wanted: &Json) -> Result<&Json, String> {
    let named = |kind: &str| Err(format!("'{kind}' object is not subscriptable"));
    match wanted {
        Json::Object(fields) => fields.get("plugin").ok_or_else(|| "'plugin'".to_owned()),
        Json::List(_) => Err("list indices must be integers or slices, not str".to_owned()),
        Json::Text(_) | Json::HalfLetter(_) => Err("string indices must be integers, not 'str'".to_owned()),
        Json::Null => named("NoneType"),
        Json::Bool(_) => named("bool"),
        Json::Whole(_) | Json::Huge(_) => named("int"),
        Json::Fraction(_) => named("float"),
    }
}

/// A byte as `repr(bytes([byte]))` in Python.
fn byte_text(byte: u8) -> String {
    match byte {
        b'\'' => "b\"'\"".to_owned(),
        b'\\' => r"b'\\'".to_owned(),
        b'\t' => r"b'\t'".to_owned(),
        b'\n' => r"b'\n'".to_owned(),
        b'\r' => r"b'\r'".to_owned(),
        b' '..=b'~' => format!("b'{}'", char::from(byte)),
        _ => format!(r"b'\x{byte:02x}'"),
    }
}

/// One of two whole numbers as a list, or null.
fn pair(of: Option<(i64, i64)>) -> Json {
    of.map_or(Json::Null, |(one, other)| vec![one, other].into())
}

/// What is asked for, as `Asking.current` in Python gives it.
fn as_json(wanted: &Wanted) -> Json {
    let mut found = Object::new();
    found.set("number", wanted.number);
    found.set("full", pair(wanted.full));
    found.set("scale", wanted.scale);
    found.set("bar", pair(wanted.bar));
    found.set("places", wanted.places.iter().map(|&(left, top, width, height)| Json::from(vec![left, top, width, height])).collect::<Json>());
    let wish = wanted.wish.map(|(number, wish)| {
        let mut one = Object::new();
        one.set("number", number);
        one.set("for", wish.word());
        Json::from(one)
    });
    found.set("wish", wish.unwrap_or(Json::Null));
    found.set("every", EVERY);
    found.set("at_most", AT_MOST);
    found.set("under", UNDER);
    found.set("strip_every", STRIP_EVERY);
    found.into()
}

/// Held while a message is handled, so that none is when the host stops: a lock that can be waited for with a limit.
#[derive(Default)]
struct Turn {
    taken: Mutex<bool>,
    free: Condvar,
}

impl Turn {
    fn take(&self, longest: Option<f64>) -> bool {
        let taken = locked(&self.taken);
        let mut taken = match longest {
            None => self.free.wait_while(taken, |taken| *taken).unwrap_or_else(PoisonError::into_inner),
            Some(longest) => {
                let longest = Duration::try_from_secs_f64(longest).unwrap_or(Duration::MAX);
                self.free.wait_timeout_while(taken, longest, |taken| *taken).unwrap_or_else(PoisonError::into_inner).0
            }
        };
        !std::mem::replace(&mut *taken, true)
    }

    fn give(&self) {
        *locked(&self.taken) = false;
        self.free.notify_one();
    }
}

/// The pictures taken so far, as far as the next message can refer to them.
#[derive(Default)]
struct Pictures {
    /// What the next `H` builds on.
    held: Held,
    /// The last `P` or `H`, if it was taken: its pixels, and how an `H`'s were made. It is what `R` repeats.
    last: Option<(Arc<Pixels>, Option<Arc<Parts>>)>,
    /// With `asking`, the number of the last picture the engine was given, by its sender.
    number: Option<u64>,
}

/// What a process is made with.
pub struct With {
    pub host: Arc<Host>,
    /// The input of the host's engine.
    pub frames: Arc<PushInput>,
    /// The same as the engine's: for a program that sends only what changed (`--less`). It can then send `H`, and is told in `W` what is needed.
    pub asking: Option<Arc<Asking>>,
    pub files: Arc<dyn Files>,
    /// The same as that of `frames`.
    pub clock: Clock,
    pub log: Log,
}

pub struct Process {
    with: With,
    /// One message is written at a time: views and answers come from two threads.
    out: Mutex<Box<dyn Write + Send>>,
    pictures: Mutex<Pictures>,
    handling: Turn,
    /// `run` stops waiting: the input closed or broke, nobody reads, or it was asked to stop.
    ended: Signal,
    /// Nothing more is handled; errors met after this are dropped.
    stopping: Signal,
    views_ended: Signal,
    reader_gone: AtomicBool,
    /// 2 when what came in is broken or an answer could not be written, 1 after a breakdown.
    code: AtomicI32,
}

impl Process {
    /// `out` carries only messages: nothing else of the program may be written there.
    pub fn new(with: With, out: Box<dyn Write + Send>) -> Arc<Self> {
        Arc::new(Self {
            with,
            out: Mutex::new(out),
            pictures: Mutex::default(),
            handling: Turn::default(),
            ended: Signal::default(),
            stopping: Signal::default(),
            views_ended: Signal::default(),
            reader_gone: AtomicBool::new(false),
            code: AtomicI32::new(0),
        })
    }

    fn write(&self, kind: u8, content: &Json) -> io::Result<()> {
        self.write_text(kind, &content.written())
    }

    fn write_text(&self, kind: u8, content: &str) -> io::Result<()> {
        let mut out = locked(&self.out);
        out.write_all(&message(kind, content.as_bytes()))?;
        out.flush()
    }

    /// Handles one message, on one thread alone. The error ends the process.
    pub fn handle(&self, kind: u8, content: &[u8]) -> Result<(), Over> {
        let done = match (kind, &self.with.asking) {
            (b'P' | b'H' | b'R', Some(asking)) => self.numbered_picture(kind, content, asking),
            (b'P', None) => self.picture(content),
            (b'R', None) => self.repeated(content),
            (b'M', _) => return self.answered(kind, parse(content).map_err(Refused::from).and_then(|found| self.displayed(&found))),
            (b'S', _) => return self.answered(kind, parse(content).map_err(Refused::from).and_then(|found| self.start(&found))),
            (b'B', _) => return self.answered(kind, parse(content).map_err(Refused::from).and_then(|found| self.browser(&found))),
            (b'G', _) => {
                self.write(b'G', &self.page_asked(content))?;
                return Ok(());
            }
            _ => return broken(format!("a message of the unknown kind {}", byte_text(kind))),
        };
        match done {
            Ok(()) => Ok(()),
            Err(why) => self.refuse(kind, &why.into()),
        }
    }

    /// Writes the answer that a message gets, if it gets one.
    fn answered(&self, kind: u8, done: Result<Option<Json>, Refused>) -> Result<(), Over> {
        match done {
            Ok(Some(answer)) => Ok(self.write(b'D', &answer)?),
            Ok(None) => Ok(()),
            Err(refused) => self.refuse(kind, &refused),
        }
    }

    /// `E`: a message of this kind was wrong, or not taken, and nothing changed.
    fn refuse(&self, kind: u8, refused: &Refused) -> Result<(), Over> {
        let mut found = Object::new();
        found.set("problem", cut(&refused.why));
        found.set("about", char::from(kind).to_string());
        if let Some(ask) = refused.ask {
            found.set("ask", ask);
        }
        Ok(self.write(b'E', &found.into())?)
    }

    /// `P` without `asking`.
    fn picture(&self, png: &[u8]) -> Result<(), String> {
        let mut pictures = locked(&self.pictures);
        pictures.last = None; // when this one is refused, an older picture is not the one its sender would mean by "again"
        let pixels = self.with.frames.submit(Given::Png(png), false, None)?;
        pictures.last = Some((pixels, None));
        Ok(())
    }

    /// `R` without `asking`.
    fn repeated(&self, content: &[u8]) -> Result<(), String> {
        if !content.is_empty() {
            return Err("it must be empty".to_owned());
        }
        self.repeat(&locked(&self.pictures))
    }

    fn repeat(&self, pictures: &Pictures) -> Result<(), String> {
        let Some((pixels, parts)) = &pictures.last else {
            return Err("there is no picture to repeat: none was sent, or the last one was refused".to_owned());
        };
        self.with.frames.submit(Given::Pixels(pixels.clone()), true, parts.clone()).map(|_| ())
    }

    /// `P`, `H` and `R` with `asking`. After a refusal nothing is held or repeated, and a new picture is wished.
    fn numbered_picture(&self, kind: u8, content: &[u8], asking: &Asking) -> Result<(), String> {
        let mut pictures = locked(&self.pictures);
        let done = match kind {
            b'P' => {
                (pictures.last, _) = (None, pictures.held.empty());
                self.full(&mut pictures, content, asking)
            }
            b'H' => {
                pictures.last = None;
                self.difference(&mut pictures, content, asking)
            }
            _ => self.again(&pictures, content),
        };
        done.inspect_err(|_| {
            pictures.last = None;
            pictures.held.empty(); // also when it was the head that was wrong
            asking.still().refused(kind == b'P', (self.with.clock)());
        })
    }

    fn full(&self, pictures: &mut Pictures, content: &[u8], asking: &Asking) -> Result<(), String> {
        let (number, png) = numbered(content).map_err(|why| why.0)?;
        let mut still = asking.still();
        let pixels = self.with.frames.submit(Given::Png(png), pictures.number == Some(number), None)?;
        still.taken(Taken::Full((pixels.width() as i64, pixels.height() as i64)));
        drop(still);
        pictures.held.full(pixels.clone());
        (pictures.last, pictures.number) = (Some((pixels, None)), Some(number));
        Ok(())
    }

    /// The picture taken last, once more, for a sender that names it. One that means another picture sent it, and it was lost on the way: repeating the
    /// last one would then show old values as read now.
    fn again(&self, pictures: &Pictures, content: &[u8]) -> Result<(), String> {
        let (number, rest) = numbered(content).map_err(|why| why.0)?;
        if !rest.is_empty() {
            return Err("nothing may follow its head".to_owned());
        }
        if pictures.last.is_some() && pictures.number != Some(number) {
            return Err("it is not about the last picture taken".to_owned());
        }
        self.repeat(pictures)
    }

    /// What changed since the last picture: the engine gets the picture it makes.
    fn difference(&self, pictures: &mut Pictures, content: &[u8], asking: &Asking) -> Result<(), String> {
        let (head, png, strip_png) = Head::read(content).map_err(|why| why.0)?;
        let (places, scale) = {
            let still = asking.still();
            let named = |number: u64| i64::try_from(number).ok().and_then(|number| still.named(number));
            (head.places.and_then(named), still.scale().and_then(|scale| usize::try_from(scale).ok()))
        };
        let size = pictures.held.size();
        let mut strip = None;
        // Without a size or a scale the picture is refused, whatever the strip is
        if let (false, Some((width, height)), Some(_)) = (strip_png.is_empty(), size, scale) {
            let full = (width as i64, height as i64);
            let (_, _, across, down) = strip_place(full);
            let side = |length: i64| usize::try_from(length).unwrap_or_default();
            let pixels = pixels_of(strip_png, side(across), side(down)).map_err(|why| format!("its check strip cannot be used: {why}"))?;
            strip = Some((pixels, full));
        }
        let (pixels, made) = pictures.held.take(&head, png, places.as_deref(), scale).map_err(|why| why.0)?;
        if let (Some((strip, full)), Some(held), Some(start)) = (strip, pictures.held.pixels(), head.start) {
            let found = check_strip(&strip, held, start, head.exact, full);
            let mut still = asking.still();
            if found == NORMAL_SIZE && still.resized((self.with.clock)()) {
                return Err(format!("its check strip shows {found}: a full-size picture is needed"));
            }
            if found == AGREES {
                still.agreed();
            } else if found != UNDECIDED {
                still.disagreed((self.with.clock)());
                drop(still);
                let text = format!("the check strip of a halved picture shows {found}; only full-size pictures are asked for from now on");
                say(&self.with.log, Level::Warning, PART, text);
                return Err(format!("its check strip shows {found}"));
            }
        }
        let made = Arc::new(made);
        let mut still = asking.still();
        self.with.frames.submit(Given::Pixels(pixels.clone()), pictures.number == Some(head.picture), Some(made.clone()))?;
        still.taken(match (head.on, &places) {
            (None, _) => Taken::First,
            (_, None) => Taken::Whole,
            _ => Taken::Part,
        });
        drop(still);
        (pictures.last, pictures.number) = (Some((pixels, Some(made))), Some(head.picture));
        Ok(())
    }

    /// The answer to a request for a plugin's page.
    fn page_asked(&self, content: &[u8]) -> Json {
        let wanted = parse(content);
        let named = wanted.as_ref().map_err(Clone::clone).and_then(plugin_of);
        // A name that no plugin has is Python's KeyError, which says its text in quotes. Only what was sent is in these, of any length
        let known = named.and_then(|plugin| plugin.text().filter(|name| self.with.host.knows(name)).ok_or_else(|| plugin.repr()));
        let found = match known {
            Ok(plugin) => self.page(plugin).map_err(|why| self.with.host.for_player(&format!("there is no such page: {why}"))),
            Err(why) => Err(cut(&format!("there is no such page: {why}"))),
        };
        let sent = |key: &str| wanted.as_ref().ok().and_then(|wanted| wanted.get(key)).cloned().unwrap_or(Json::Null);
        let mut answer = Object::new();
        answer.set("id", sent("id"));
        answer.set("plugin", sent("plugin"));
        match found {
            Ok(html) => answer.set("html", html),
            Err(problem) => answer.set("problem", problem),
        };
        answer.into()
    }

    /// The plugin's page as a program that shows it elsewhere gets it: its own unchanged, and the shared one with the look put inside it in place of its
    /// link. The operator is told of one that cannot be read, once until that changes. Follows `_page` and `standalone`.
    fn page(&self, plugin: &str) -> Result<String, String> {
        let host = &self.with.host;
        let own = match host.page(plugin) {
            None => return Err(repr_text(plugin)),
            Some(Ok(Page::Panel)) => {
                host.page_read(plugin);
                return Ok(PANEL.replace(LOOK_LINK, &format!("<style>\n{LOOK}</style>")));
            }
            Some(Ok(Page::Own(own))) => own,
            Some(Err(error)) => {
                let own = host.plugin(plugin).map(|one| one.manifest().folder.join("web").join("index.html")).unwrap_or_default();
                return Err(files::said(&error, &own));
            }
        };
        let html = self.with.files.read(&own).and_then(|data| match files::decoded(&data) {
            Ok(html) => Ok(html.replace("\r\n", "\n").replace('\r', "\n")), // as Python reads a text
            Err(why) => Err(io::Error::new(io::ErrorKind::InvalidData, why)),
        });
        match html {
            Ok(html) => {
                host.page_read(plugin);
                Ok(html)
            }
            Err(error) => {
                host.page_unread(plugin, &error, &own);
                Err(files::said(&error, &own))
            }
        }
    }

    /// What somebody did at a display. One with a `type` is the message itself, as ever, and only a refusal is answered. One without that has an `ask` or a
    /// `message` asks for an answer, and gets one whether the host takes its message or not.
    fn displayed(&self, found: &Json) -> Result<Option<Json>, Refused> {
        if found.get("type").is_some() || found.get("ask").or(found.get("message")).is_none() {
            return self.with.host.send(found).map(|()| None).map_err(Refused::from);
        }
        let ask = asked(found, Some(&["ask", "message"]))?;
        let sent = self.with.host.send(found.get("message").unwrap_or(&Json::Null));
        Ok(Some(answer(ask, sent.err())))
    }

    /// Ends the checking. The answer says that this was taken, in order; the plugins then start on the host's own thread.
    fn start(&self, found: &Json) -> Result<Option<Json>, Refused> {
        let ask = asked(found, Some(&["ask"]))?;
        self.with.host.begin().map_err(|why| Refused { why, ask: Some(ask) })?;
        Ok(Some(answer(ask, None)))
    }

    /// What the share page says about the player's browser: the pictures come from the system it runs on, or from none that is known. Each message replaces
    /// the last one whole, and keys that are not known are ignored. The browser's text comes from a stranger, so no answer and no log quotes it.
    fn browser(&self, found: &Json) -> Result<Option<Json>, Refused> {
        let Some(fields) = found.object() else { return Err("it must be a JSON object".to_owned().into()) };
        let ask = fields.has("ask").then(|| asked(found, None)).transpose()?;
        let system = match fields.get("browser") {
            None => None,
            Some(Json::Text(browser)) => system_of(Some(browser)),
            Some(Json::HalfLetter(letters)) => {
                let text: String = letters.iter().map(|&letter| char::from_u32(letter).unwrap_or(char::REPLACEMENT_CHARACTER)).collect();
                system_of(Some(&text))
            }
            Some(_) => return Err(Refused { why: "its `browser` must be text".to_owned(), ask }),
        };
        self.with.frames.set_pictures_from(system);
        Ok(ask.map(|ask| answer(ask, None)))
    }

    /// Writes what is asked for (`W`), when that has changed.
    pub fn ask(&self) -> io::Result<()> {
        let Some(asking) = &self.with.asking else { return Ok(()) };
        let wanted = asking.still().current((self.with.clock)());
        wanted.map_or(Ok(()), |wanted| self.write(b'W', &as_json(&wanted)))
    }

    /// Writes the view whenever it changes, and at least every `KEEP_ALIVE` seconds, until the process ends. A write that fails means that nobody reads any
    /// more: the process then ends without waiting for its input to close.
    fn views(&self) {
        let (mut last, mut written) = (String::new(), f64::NEG_INFINITY);
        while !self.ended.wait(INTERVAL) {
            let view = Json::from(self.with.host.view()).written();
            let now = (self.with.clock)();
            let done = self.ask().and_then(|()| {
                if view != last || now - written >= KEEP_ALIVE {
                    self.write_text(b'V', &view)?;
                    (last, written) = (view, now);
                }
                Ok(())
            });
            if done.is_err() {
                self.reader_gone.store(true, Ordering::Relaxed);
                self.ended.set();
            }
        }
        self.views_ended.set();
    }

    /// The exit code so far: 0 while nothing went wrong.
    pub fn code(&self) -> i32 {
        self.code.load(Ordering::Relaxed)
    }

    /// Reads and handles messages until the input closes or breaks, or the host stops.
    pub fn read(&self, mut source: impl Read) {
        let done = loop {
            match read_message(&mut source) {
                Ok(None) => break Ok(()),
                Err(over) => break Err(over),
                Ok(Some((kind, content))) => {
                    self.handling.take(None);
                    let dropped = self.stopping.is_set(); // read after the host began to stop
                    let done = catch_unwind(AssertUnwindSafe(|| if dropped { Ok(()) } else { self.handle(kind, &content) }));
                    self.handling.give();
                    match done {
                        Ok(Ok(())) if !dropped => {}
                        Ok(done) => break done,
                        Err(_) => {
                            // The program's own hook has told what broke down
                            self.code.store(1, Ordering::Relaxed);
                            break Ok(());
                        }
                    }
                }
            }
        };
        if let (Err(over), false) = (done, self.stopping.is_set()) {
            self.code.store(2, Ordering::Relaxed);
            if let Over::Broken(why) = over {
                let mut found = Object::new();
                found.set("problem", why);
                _ = self.write(b'E', &found.into()); // nobody may read any more
            }
        }
        self.ended.set();
    }

    /// Reads messages and writes views until it is over, and gives the program's exit code. The host must have been started, and must be stopped after.
    /// `asked_to_stop` is set by the system's ways to ask for that (`system::StopRequests`), which may touch nothing else.
    pub fn run(self: &Arc<Self>, source: impl Read + Send + 'static, asked_to_stop: &AtomicBool) -> i32 {
        if self.ask().is_err() {
            // Before any picture is read, and nobody reads it
            self.reader_gone.store(true, Ordering::Relaxed);
            self.ended.set();
        }
        let (views, reader) = (self.clone(), self.clone());
        let started = thread::Builder::new().name("leafpeek views".to_owned()).spawn(move || views.views());
        let started = started.and_then(|_| thread::Builder::new().name("leafpeek input".to_owned()).spawn(move || reader.read(source)));
        if let Err(error) = started {
            say(&self.with.log, Level::Error, PART, format!("a thread could not be started: {error}"));
            self.code.store(1, Ordering::Relaxed);
            self.ended.set();
        }
        while !asked_to_stop.load(Ordering::SeqCst) && !self.ended.wait(STEP) {}
        self.stopping.set();
        self.ended.set();
        if self.handling.take(Some(HANDLING_WAIT)) {
            self.handling.give();
        } else {
            say(&self.with.log, Level::Warning, PART, format!("a message was still being handled after {HANDLING_WAIT} seconds; stopping anyway"));
        }
        self.views_ended.wait(VIEWS_WAIT);
        match self.code.load(Ordering::Relaxed) {
            1 => 1,
            _ if self.reader_gone.load(Ordering::Relaxed) => 2,
            _ if asked_to_stop.load(Ordering::SeqCst) => 130,
            code => code,
        }
    }
}

/// `D`: the message with this `ask` was taken, or refused for a reason.
fn answer(ask: i64, refused: Option<String>) -> Json {
    let mut found = Object::new();
    found.set("ask", ask);
    found.set("taken", refused.is_none());
    if let Some(why) = refused {
        found.set("reason", cut(&why));
    }
    found.into()
}
