//! Who is to blame when a plugin ends, and what becomes of it: started again, after which pause, stopped, or off. It is one function without a clock and without a browser. What it is told are the
//! ends, each with the time of the plugin's last answer: noticing one takes seconds, and that must not decide.
//!
//! **Why the plugins that a page shuts in have a rule of their own.** The browser runs all of them in one process, so one that fills its memory ends every other with it, and nobody can see which one it
//! was. A plugin from a file is a stranger's, so it is the suspect: it is stopped, and LeafPeek's own come back at once. LeafPeek's own are never turned off for an end that somebody else can have caused.

use std::collections::VecDeque;

/// Seconds in which ends are counted.
const PERIOD: f64 = 600.0;
/// A program that ends this often in that time is turned off, and so is one of LeafPeek's own that its guard ended this often, or that was not ready in time this often in a row.
pub const OFTEN: usize = 5;
/// The same for a plugin from a file.
const OFTEN_FROM_A_FILE: usize = 3;
/// Seconds until one of LeafPeek's own is started again: after the first end, the second and so on. The last one holds from there on.
const PAUSES: [f64; 5] = [0.0, 5.0, 15.0, 30.0, 60.0];
/// Seconds without an end after which the pauses begin anew.
const QUIET: f64 = 300.0;
/// Seconds until a plugin from a file is started again. The browser may go on working on a run that was ended, and no page can see that. In Chromium most loops that were tried had ended after 2 to 13 seconds,
/// and a sort of 30 million numbers after 40 at most. So mostly the old run is gone by then, and two do not work at once. It is no promise: calls made to last went on for more than a minute, in Firefox too
/// (measured on 1 January 2027, `tests/browser/measure/loops.mjs`).
pub const REST: f64 = 45.0;
/// For so many seconds after a plugin from a file has stopped, it can still have caused another one's end.
const AFTERWARDS: f64 = 60.0;

/// Whose a plugin is, as far as it counts here.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Whose {
    /// It has a process of its own, or is a part of the host's program. Nobody else can have ended it.
    Program,
    /// LeafPeek's own, which a page shuts in.
    LeafPeek,
    /// From a file, which a page shuts in.
    File,
}

/// How a plugin ended.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum End {
    /// By itself, or nothing more is known of it.
    #[default]
    Itself,
    /// Neither it nor its guard answers any more, and a new guard does.
    Silent,
    /// It does not answer, though its guard does.
    Hangs,
    /// Its guard, or the page's worker, ended it for what it sent.
    Sent,
    /// An error while it started.
    DidNotStart,
    /// It keeps a database, had longer to start for that (`OPENS_WITHIN`), and was not ready in that time.
    NotInTime,
}

/// A plugin that has just ended, by its place in the list of all.
#[derive(Debug, Clone, Copy)]
pub struct Ended {
    pub plugin: usize,
    pub how: End,
    /// When it gave its last answer, on the host's clock.
    pub at: f64,
}

/// What is kept of a plugin's earlier ends. A new one is made when the player turns it on or off.
#[derive(Debug, Clone, Default)]
pub struct Past {
    /// The ends that can turn it off.
    counted: VecDeque<f64>,
    /// How often in a row it was not ready in time (`End::NotInTime`). Never by the clock: on a busy computer one try can take so long that a few of them never fall into `PERIOD`, and it would start again for ever.
    late: usize,
    /// How many of `PAUSES` it has had.
    pauses: usize,
    /// The last end that brought one.
    last: Option<f64>,
}

impl Past {
    /// It was ready in time, so what came before that is over.
    pub fn was_ready(&mut self) {
        self.late = 0;
    }

    /// It was not ready in time once more.
    fn is_late(&mut self, most: usize, pause: f64) -> Then {
        self.late += 1;
        if self.late >= most { Then::Off(Why::NotInTime(self.late)) } else { Then::Again(pause) }
    }

    /// Counts an end. How many there were in the last ten minutes.
    fn count(&mut self, at: f64) -> usize {
        self.counted.push_back(at);
        while self.counted.front().is_some_and(|&first| first < at - PERIOD) {
            self.counted.pop_front();
        }
        self.counted.len()
    }

    fn pause(&mut self, at: f64) -> f64 {
        if self.last.is_some_and(|last| at - last >= QUIET) {
            self.pauses = 0;
        }
        let pause = PAUSES.get(self.pauses).or(PAUSES.last()).copied().unwrap_or_default();
        (self.pauses, self.last) = (self.pauses + 1, Some(at));
        pause
    }
}

/// How one plugin stands when an end is noticed.
#[derive(Debug, Clone)]
pub struct Stands {
    pub whose: Whose,
    /// It runs, or has just ended and nobody has looked at that yet.
    pub runs: bool,
    /// When its last run ended. Before all times for one that never ran.
    pub ran_until: f64,
    pub past: Past,
}

/// What becomes of a plugin.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Then {
    /// It is started again so many seconds from now.
    Again(f64),
    /// It is off until the player turns it on.
    Off(Why),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Why {
    DidNotStart,
    /// It ended so often within ten minutes.
    Often(usize),
    /// It keeps a database, and was not ready in time so often in a row.
    NotInTime(usize),
    /// It is from a file, and one of LeafPeek's own ended with its guard while it ran.
    OthersEnded,
    /// It is from a file, and its process has ended.
    Silent,
    /// It is from a file, and did not answer.
    Hangs,
}

/// What becomes of the plugins that have ended, and of those from files that run beside them, in the order in which it is to be done: those from files are stopped before anything starts again.
/// `ended` are those that were noticed together.
pub fn judge(now: f64, all: &mut [Stands], ended: &[Ended]) -> Vec<(usize, Then)> {
    let of = |plugin: usize, whose: Whose| all.get(plugin).is_some_and(|its| its.whose == whose);
    // By its own fault: nobody else can have made it send something. And while its guard answers, the process that they share lives, and each plugin has a worker of its own in it. So no way is known by which another one makes it hang
    let own_fault = |how: End| matches!(how, End::Sent | End::DidNotStart | End::Hangs | End::NotInTime);
    let can_be_a_file_s = |at: f64| all.iter().any(|its| its.whose == Whose::File && (its.runs || at - its.ran_until < AFTERWARDS));
    let excused: Vec<usize> = ended.iter().filter(|one| of(one.plugin, Whose::LeafPeek) && !own_fault(one.how) && can_be_a_file_s(one.at)).map(|one| one.plugin).collect();
    let how_of = |plugin: usize| ended.iter().find(|one| one.plugin == plugin);

    let mut found = Vec::new();
    for (plugin, its) in all.iter_mut().enumerate().filter(|(_, its)| its.whose == Whose::File) {
        let then = match how_of(plugin) {
            Some(Ended { how: End::DidNotStart, .. }) => Then::Off(Why::DidNotStart),
            _ if its.runs && !excused.is_empty() => Then::Off(Why::OthersEnded),
            None => continue,
            Some(Ended { how: End::Silent, .. }) => Then::Off(Why::Silent),
            // Each new run could leave the browser one more thing to work on
            Some(Ended { how: End::Hangs, .. }) => Then::Off(Why::Hangs),
            Some(Ended { how: End::NotInTime, .. }) => its.past.is_late(OFTEN_FROM_A_FILE, REST),
            Some(_) => counted(its.past.count(now), OFTEN_FROM_A_FILE, REST),
        };
        found.push((plugin, then));
    }
    for one in ended {
        let Some(its) = all.get_mut(one.plugin) else { continue };
        let then = match (its.whose, one.how) {
            (Whose::File, _) => continue,
            (Whose::Program, _) => {
                let count = its.past.count(now);
                counted(count, OFTEN, f64::from(1u32 << (count - 1).min(OFTEN)))
            }
            (Whose::LeafPeek, End::DidNotStart) => Then::Off(Why::DidNotStart),
            (Whose::LeafPeek, End::Sent) => counted(its.past.count(now), OFTEN, its.past.pause(one.at)),
            // A check of its records that always needs longer would else keep a processor core busy for ever
            (Whose::LeafPeek, End::NotInTime) => {
                let pause = its.past.pause(one.at);
                its.past.is_late(OFTEN, pause)
            }
            (Whose::LeafPeek, _) if excused.contains(&one.plugin) => Then::Again(0.0),
            (Whose::LeafPeek, _) => Then::Again(its.past.pause(one.at)),
        };
        found.push((one.plugin, then));
    }
    found
}

fn counted(count: usize, most: usize, pause: f64) -> Then {
    if count >= most { Then::Off(Why::Often(count)) } else { Then::Again(pause) }
}
