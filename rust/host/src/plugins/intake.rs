//! What reads a plugin's lines, checks its drawings and refuses them: the same for a program and for a direct call. Follows the part of `_Process`
//! that its reading and its checking thread share.
//!
//! A `draw` waits in a box of one place until it is checked; a newer one replaces it unchecked, so the newest drawing never waits behind older ones.
//! Between two of the host's steps (`stepped`) a program's reader reads at most `MOST_LINES` lines, or stops once it has read `LONGEST` bytes, and at
//! most `MOST_CHECKS` drawings are checked. A step renews those limits only within `MOST_SHARE` of the host's time. That keeps a plugin that writes
//! without end from taking the computer from the engine (design section 12.5).

use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError};
use std::time::Duration;

use types::Json;
use types::ui::check::{MOST_COLUMNS, MOST_DATA, MOST_DRAWN, MOST_GROUPS, MOST_PANEL, MOST_POINTS};

use super::run::OnCollect;
use super::{Drawing, LONGEST, Manifest, PART, VERSION, locked};
use crate::given::{Clock, Hide, Level, Log, say};
use crate::settings::Group;

/// Lines read and parsed; a plugin that writes more waits on its full pipe until the next renewal.
const MOST_LINES: i64 = 1_000;
/// Drawings checked. Two, not one: a click wakes the host, and that one step passes the click and sends the state, so a plugin answering both writes two
/// drawings in it; with one check the second would wait a step, and the plugin stay a step behind.
const MOST_CHECKS: usize = 2;
/// The share of the host's time that a run's reading and checking may take: about a fifth of a core.
pub const MOST_SHARE: f64 = 0.2;

/// Signs that a line of JSON may have outside of its texts: each `[`, `{` and `,`. A line with more has more values than any message that LeafPeek takes. It is refused before it is taken apart, since every value
/// is a piece of memory of its own, and half a million of them hold everything up for longer than a plugin may.
///
/// It is the sum of what the limits of a drawing let through, each part taken larger than it can be:
/// - `data`, and `report` once more: written as JSON each value needs two letters or more, an empty list being the shortest. The length is that of `written_in_letters`, which puts a space behind each comma: `[], ` has two
///   signs in four letters, though a plugin may send it as `[],`. 2 x 100,000
/// - an entry of a panel: its own sign and those between its fields, those of its value (18 fields, with a list or a button in them), its `when` and its table's columns. 1,500 x 58
/// - a shape, or a piece of a row without a `type`: 13 fields, what it follows, and its `when`. 2,000 x 28
/// - a point: at most three numbers in a list. 4,000 x 4
/// - the message's own fields, and the lists that they hold
///
/// A `collect` has a few fields and at most 20 names, and so far fewer. Three kinds of line are refused by this that no limit named before: a drawing with that many values in a field that LeafPeek does not know, a
/// message of an unknown type with as many, and an object that has the same name again and again. They cost the same time.
const MOST_SIGNS: usize = 2 * (MOST_DATA / 2) + MOST_PANEL * (18 + 20 + MOST_GROUPS + MOST_COLUMNS) + MOST_DRAWN * (20 + MOST_GROUPS) + MOST_POINTS * 4 + 100;

/// Whether a line has more signs than `MOST_SIGNS`. It looks at bytes alone, and ends as soon as it knows.
fn too_many_values(line: &[u8]) -> bool {
    let (mut signs, mut in_text, mut escaped) = (0, false, false);
    for byte in line {
        match (in_text, byte) {
            (true, _) if escaped => escaped = false,
            (true, b'\\') => escaped = true,
            (_, b'"') => in_text = !in_text,
            (false, b'[' | b'{' | b',') => {
                signs += 1;
                if signs > MOST_SIGNS {
                    return true;
                }
            }
            _ => {}
        }
    }
    false
}

pub struct Intake {
    title: String,
    name: String,
    groups: Vec<Group>,
    on_collect: OnCollect,
    hide: Option<Hide>,
    log: Log,
    clock: Clock,
    shared: Mutex<Shared>,
    /// Every thread of a run waits on this one, each for its own test, and every change wakes all of them.
    changed: Condvar,
}

/// What a run's threads share.
#[derive(Default)]
pub(super) struct Shared {
    pub ending: bool,
    /// The program's output has ended.
    pub reading_done: bool,
    drawing: Arc<Drawing>,
    /// A drawing was accepted, be it one of nothing.
    has_drawn: bool,
    refused: String,
    /// The newest `draw` not checked yet.
    newest: Option<Json>,
    // How much may still be done until the next renewal: nothing until the first
    checks_left: usize,
    lines_left: i64,
    bytes_left: i64,
    /// Seconds spent parsing, handling `collect` and checking since the last renewal.
    work: f64,
    /// The step's `now` at the last renewal.
    renewed_at: Option<f64>,
    /// Over the run.
    lines_read: usize,
    /// It has taken a drawing and is checking it.
    checking: bool,
    /// Drawings replaced in the box before they were checked, over the run.
    pub dropped: usize,
}

impl Shared {
    pub fn room(&self) -> bool {
        self.lines_left > 0 && self.bytes_left > 0
    }

    #[cfg(all(test, unix))]
    pub fn spent(&self) -> f64 {
        self.work
    }

    fn can_check(&self) -> bool {
        self.newest.is_some() && self.checks_left > 0
    }
}

impl Intake {
    pub fn new(manifest: &Manifest, on_collect: OnCollect, hide: Option<Hide>, log: Log, clock: Clock) -> Self {
        Self {
            title: manifest.title.clone(),
            name: manifest.name.clone(),
            groups: manifest.groups.clone(),
            on_collect,
            hide,
            log,
            clock,
            shared: Mutex::default(),
            changed: Condvar::new(),
        }
    }

    pub fn drawing(&self) -> Arc<Drawing> {
        locked(&self.shared).drawing.clone()
    }

    /// Whether it has drawn, be it nothing: a drawing of nothing is the same as none.
    pub fn has_drawn(&self) -> bool {
        locked(&self.shared).has_drawn
    }

    /// Why its last drawing was refused, until one is accepted.
    pub fn refused(&self) -> String {
        locked(&self.shared).refused.clone()
    }

    pub(super) fn shared(&self) -> MutexGuard<'_, Shared> {
        locked(&self.shared)
    }

    pub(super) fn change(&self, change: impl FnOnce(&mut Shared)) {
        change(&mut locked(&self.shared));
        self.changed.notify_all();
    }

    pub(super) fn wait_until(&self, test: impl Fn(&Shared) -> bool) -> MutexGuard<'_, Shared> {
        self.changed.wait_while(locked(&self.shared), |shared| !test(shared)).unwrap_or_else(PoisonError::into_inner)
    }

    /// For comparing hosts: waits until the plugin has written so many lines over the run and the newest drawing among them is checked, at most so many seconds.
    pub fn answered(&self, lines: usize, longest: f64) -> bool {
        let longest = Duration::try_from_secs_f64(longest).unwrap_or(Duration::MAX);
        let waiting = |shared: &mut Shared| shared.lines_read < lines || shared.newest.is_some() || shared.checking;
        !waiting(&mut self.changed.wait_timeout_while(locked(&self.shared), longest, waiting).unwrap_or_else(PoisonError::into_inner).0)
    }

    /// The host has stepped, at `now` on its clock: renews the limits, unless the work since the last renewal took more than `MOST_SHARE` of the time
    /// since then; a later step renews them then. It never waits.
    pub fn stepped(&self, now: f64) {
        self.change(|shared| {
            if shared.renewed_at.is_none_or(|before| shared.work <= MOST_SHARE * (now - before)) {
                (shared.checks_left, shared.lines_left, shared.bytes_left) = (MOST_CHECKS, MOST_LINES, LONGEST as i64);
                (shared.work, shared.renewed_at) = (0.0, Some(now));
            }
        });
    }

    /// Whether another line may be read before the next renewal, for one that nobody reads as it comes.
    pub fn has_room(&self) -> bool {
        self.shared().room()
    }

    /// One line from the plugin (cut at `LONGEST` bytes). A `draw` goes in the box, replacing one not checked yet; a `collect` is handled at once; a line that is
    /// too long or not readable is refused at once and leaves the box alone; a message of a type the host does not know is ignored (a later plugin may
    /// send more).
    pub fn read_line(&self, line: &[u8]) {
        let start = (self.clock)();
        let message = if line.len() == LONGEST && !line.ends_with(b"\n") {
            Err("the drawing was too long")
        } else if too_many_values(line) {
            Err("too much data")
        } else {
            let message = Json::parse_bytes(line).ok().filter(|message| message.get("type").is_some_and(|kind| matches!(kind, Json::Text(_) | Json::HalfLetter(_))));
            message.ok_or("the drawing was not readable")
        };
        let kind = message.as_ref().ok().and_then(|message| message.get("type")).and_then(Json::text);
        if let (Some("collect"), Ok(message)) = (kind, &message) {
            (self.on_collect)(message);
        }
        let (draws, spent) = (kind == Some("draw"), (self.clock)() - start);
        let why = message.as_ref().err().copied();
        {
            let mut shared = locked(&self.shared);
            shared.work += spent;
            shared.lines_left -= 1;
            shared.lines_read += 1;
            shared.bytes_left -= line.len() as i64;
            if let (true, Ok(message)) = (draws, message) {
                if shared.newest.replace(message).is_some() {
                    shared.dropped += 1;
                } else {
                    self.changed.notify_all(); // only then: a flood wakes the others once a check, not once a line
                }
            }
        }
        if let Some(why) = why {
            let news = self.refusal(&mut locked(&self.shared), why);
            self.tell(news);
        }
    }

    /// A piece of the rest of a line that is too long was read and dropped: its time and its bytes count like a line's own.
    pub(super) fn dropped_rest(&self, seconds: f64, bytes: usize) {
        let mut shared = locked(&self.shared);
        shared.work += seconds;
        shared.bytes_left -= bytes as i64;
    }

    /// For a thread of its own: checks the drawing in the box whenever there is one and a check is left. Once the output has ended, a drawing still in the
    /// box is checked even with no check left (no renewal may come for a run whose program has ended). It stops when the run ends.
    pub(super) fn check(&self) {
        loop {
            let last = {
                let shared = self.wait_until(|shared| shared.ending || shared.reading_done || shared.can_check());
                if shared.ending {
                    return;
                }
                !shared.can_check()
            };
            self.check_once(last);
            if last {
                return;
            }
        }
    }

    /// Checks the drawing in the box, if there is one and a check is left, or `last`. Whether there was one.
    pub fn check_once(&self, last: bool) -> bool {
        let message = {
            let mut shared = locked(&self.shared);
            if shared.checks_left == 0 && !last {
                return false;
            }
            let Some(message) = shared.newest.take() else { return false };
            shared.checks_left = shared.checks_left.saturating_sub(1);
            shared.checking = true;
            message
        };
        let start = (self.clock)();
        let mut drawing = Drawing::of(&message, &self.groups);
        if let Some(hide) = &self.hide {
            drawing = drawing.map(|drawing| drawing.with_texts(&|text| hide(text, true)));
        }
        let news = {
            let mut shared = locked(&self.shared);
            shared.work += (self.clock)() - start;
            shared.checking = false;
            match drawing {
                Ok(drawing) => {
                    (shared.drawing, shared.has_drawn, shared.refused) = (Arc::new(drawing), true, String::new());
                    None
                }
                Err(why) => self.refusal(&mut shared, &why),
            }
        };
        self.changed.notify_all(); // for who waits in `answered`
        self.tell(news);
        true
    }

    /// Keeps the last good drawing, and says why this one was refused, in the plugin's problem. `why` never quotes what the plugin sent. The text for the core's
    /// log, once each time it goes from an accepted drawing (or its start) to a refused one.
    fn refusal(&self, shared: &mut Shared, why: &str) -> Option<String> {
        let text = format!("{}'s drawing was refused: {why} (LeafPeek {VERSION})", self.title);
        std::mem::replace(&mut shared.refused, text.clone()).is_empty().then_some(text)
    }

    fn tell(&self, news: Option<String>) {
        if let Some(news) = news {
            say(&self.log, Level::Warning, PART, format!("the plugin {}: {news}", self.name));
        }
    }
}

/// The limits between two steps. Follows the tests of the same in `tests/test_plugins.py` ("a step renews only within the share" and those after it). What a
/// program does with them is asked in `program.rs`.
#[cfg(test)]
mod tests {
    use super::*;
    use crate::given::{CoreLog, Line};

    struct Quiet;

    impl CoreLog for Quiet {
        fn take(&self, _: Line) {}
    }

    /// An intake for whose clock each look at it takes so many seconds. So each line that is read costs that much, and each check too.
    fn intake(costs: f64) -> Intake {
        intake_hiding(costs, None)
    }

    fn intake_hiding(costs: f64, hide: Option<Hide>) -> Intake {
        let manifest = Manifest {
            name: "one".to_owned(),
            title: "One".to_owned(),
            command: Vec::new(),
            folder: Default::default(),
            events: Vec::new(),
            on: true,
            settings: Default::default(),
            collects: false,
            own: false,
            short_title: None,
            groups: Vec::new(),
            group_problems: Vec::new(),
            reads: None,
            names: None,
            says_reads: true,
            package: None,
        };
        let time = Mutex::new(0.0);
        let clock = move || {
            let mut time = locked(&time);
            *time += costs;
            *time
        };
        Intake::new(&manifest, Arc::new(|_| ()), hide, Arc::new(Quiet), Arc::new(clock))
    }

    fn room(intake: &Intake) -> bool {
        intake.shared().room()
    }

    fn can_check(intake: &Intake) -> bool {
        intake.shared().can_check()
    }

    const DRAW: &[u8] = b"{\"type\": \"draw\", \"shapes\": [], \"panel\": [], \"data\": null}\n";

    #[test]
    fn nothing_is_read_or_checked_before_the_first_step() {
        let intake = intake(0.0);
        assert!(!room(&intake));
        intake.read_line(DRAW);
        assert!(!can_check(&intake) && !intake.check_once(false));
        intake.stepped(0.0);
        assert!(room(&intake) && can_check(&intake));
    }

    /// Other people can see the panels, on a stream or a shared page.
    #[test]
    fn what_a_plugin_draws_shows_no_folder_of_this_computer() {
        let hide: Hide = Arc::new(|text, theirs| if theirs { text.replace("/Users/somebody", "~") } else { text.to_owned() });
        let intake = intake_hiding(0.0, Some(hide));
        intake.stepped(0.0);
        intake.read_line(
            br#"{"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": "/Users/somebody/a"}], "web_panel": [{"type": "notice", "text": "/Users/somebody/b"}], "overview": [{"type": "notice", "text": "/Users/somebody/c"}]}"#,
        );
        assert!(intake.check_once(false));
        assert_eq!(intake.refused(), "");
        let shown = format!("{:?}", intake.drawing());
        assert!(!shown.contains("somebody") && ["~/a", "~/b", "~/c"].iter().all(|path| shown.contains(path)), "{shown}");
    }

    #[test]
    fn a_thousand_lines_are_read_between_two_steps() {
        let intake = intake(0.0);
        intake.stepped(1.0);
        (1..MOST_LINES).for_each(|_| intake.read_line(b"{\"type\": \"later\"}\n"));
        assert!(room(&intake));
        intake.read_line(b"{\"type\": \"later\"}\n");
        assert!(!room(&intake));
        intake.stepped(2.0);
        assert!(room(&intake));
        assert_eq!(intake.shared().lines_read, 1000);
    }

    /// A line with so many signs outside of texts: a list of empty lists, and what stands around it.
    fn with_signs(signs: usize, before: &str, after: &str) -> Vec<u8> {
        let around = [before, after].concat().bytes().filter(|byte| b"[{,".contains(byte)).count();
        let left = signs - around - 1; // without the list's own; the first value in it is one or none, and each other one two
        let line = format!("{before}[{}{}]{after}\n", if left % 2 == 1 { "[]" } else { "0" }, ",[]".repeat(left / 2));
        assert!(line.len() < LONGEST, "{}", line.len());
        line.into_bytes()
    }

    #[test]
    fn a_line_may_have_as_many_values_as_the_limits_let_through_and_not_one_more() {
        let refused = |line: &[u8]| {
            let intake = intake(0.0);
            intake.stepped(0.0);
            intake.read_line(line);
            intake.check_once(false);
            intake.refused()
        };
        let too_much = format!("One's drawing was refused: too much data (LeafPeek {VERSION})");
        // In a field that LeafPeek does not know, in a message that it does not know, whose type can stand at its end, and under a name that comes once more
        for (before, after) in [
            (r#"{"type": "draw", "shapes": [], "panel": [], "later": "#, "}"),
            (r#"{"all": "#, r#", "type": "later"}"#),
            (r#"{"type": "draw", "shapes": [], "panel": [], "data": {"a": "#, r#", "a": 0}}"#),
        ] {
            assert_eq!(refused(&with_signs(MOST_SIGNS, before, after)), "", "{before}");
            assert_eq!(refused(&with_signs(MOST_SIGNS + 1, before, after)), too_much, "{before}");
        }
    }

    #[test]
    fn signs_within_texts_are_no_values() {
        let signs = "[{,".repeat(MOST_SIGNS / 3 + 1);
        // After a quote that is written with a backslash the text goes on. After two backslashes a quote ends it
        for begins in ["", r#"\""#, r"\\", r#"\\\""#] {
            assert!(!too_many_values(format!(r#"{{"type": "later", "text": "{begins}{signs}"}}"#).as_bytes()), "{begins}");
        }
        assert!(too_many_values(format!(r#"["\\", {signs}"#).as_bytes()));
    }

    #[test]
    fn as_many_bytes_are_read_as_the_longest_line_has_and_the_rest_of_a_cut_line_counts() {
        let intake = intake(0.0);
        intake.stepped(1.0);
        intake.read_line(b"{}\n");
        intake.dropped_rest(0.0, LONGEST - 4);
        assert!(room(&intake));
        intake.read_line(b"\n");
        assert!(!room(&intake));
    }

    #[test]
    fn two_drawings_are_checked_between_two_steps_and_the_last_one_in_any_case() {
        let intake = intake(0.0);
        intake.stepped(1.0);
        for _ in 0..2 {
            intake.read_line(DRAW);
            assert!(intake.check_once(false));
        }
        assert!(!intake.check_once(false), "there is none");
        intake.read_line(DRAW);
        assert!(!can_check(&intake) && !intake.check_once(false));
        assert!(intake.check_once(true), "the output has ended");
    }

    #[test]
    fn a_newer_drawing_takes_the_place_of_one_that_waits() {
        let intake = intake(0.0);
        intake.stepped(1.0);
        (0..3).for_each(|_| intake.read_line(DRAW));
        assert_eq!(intake.shared().dropped, 2);
        assert!(intake.check_once(false) && !intake.check_once(false));
        assert!(intake.answered(3, 0.0) && !intake.answered(4, 0.0));
    }

    #[test]
    fn a_step_renews_only_within_a_fifth_of_the_time() {
        // One line and one check cost a second each: 2 seconds of work are a fifth of 10
        for (after, renews) in [(9.9, false), (10.0, true)] {
            let intake = intake(1.0);
            intake.stepped(100.0);
            intake.read_line(DRAW);
            assert!(intake.check_once(false));
            assert_eq!(intake.shared().checks_left, 1);
            intake.stepped(100.0 + after);
            assert_eq!(intake.shared().checks_left, if renews { 2 } else { 1 }, "{after}");
            // A renewal begins the count anew; without one, the time goes on from the last
            intake.stepped(110.0);
            assert_eq!(intake.shared().checks_left, 2);
            assert_eq!(intake.shared().renewed_at, Some(110.0));
            assert_eq!(intake.shared().work, 0.0);
        }
        // The time that a cut line's rest took counts too
        let intake = intake(0.0);
        intake.stepped(0.0);
        intake.read_line(b"x");
        intake.dropped_rest(1.0, 0);
        intake.stepped(4.99);
        assert_eq!(intake.shared().lines_left, MOST_LINES - 1);
        intake.stepped(5.0);
        assert_eq!(intake.shared().lines_left, MOST_LINES);
    }
}
