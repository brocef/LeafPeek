//! What the program is handed in place of asking for it, and its way from the words to its end. A test hands in others.

use std::collections::BTreeSet;
use std::fmt::Display;
use std::io::BufRead;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use around::given::Clock;
use around::locked;
use files::Files;
use link::port::Ports;
use system::{Canvas, StopRequests, WindowFinder};
use telling::logs::{Moment, Record};

use crate::opens::OpenAddress;
use crate::page;
use crate::words::{self, Asked};

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// Where the program prints. Each text goes out at once. When nobody reads any more, as after the terminal was closed, the text is lost and the program goes on:
/// it has to end in order, and its log has what it says.
#[derive(Clone)]
pub struct Print(pub Arc<dyn Fn(&str) + Send + Sync>);

impl Print {
    pub fn line(&self, text: impl Display) {
        (self.0)(&format!("{text}\n"));
    }
}

/// How the game's window is found on this computer, and the canvas over it.
pub type OnTheGame = (Arc<dyn WindowFinder>, Box<dyn Canvas>);

pub struct Around {
    pub out: Print,
    pub errors: Print,
    /// From now on this is given the place in the code at which the overlay breaks off, on any thread (`types::broke`).
    pub hear_breaks: fn(types::broke::Say),
    /// The page that this copy was built for, if any.
    pub site: Option<&'static str>,
    /// The LeafPeek folder. All that the overlay keeps lies here, its log too.
    pub folder: PathBuf,
    pub home: PathBuf,
    pub files: Arc<dyn Files>,
    /// Seconds that only go forward.
    pub clock: Clock,
    /// The time of day where the player lives.
    pub now: Arc<dyn Fn() -> Moment + Send + Sync>,
    /// How many seconds this computer's clocks are ahead of UTC at a moment (seconds since 1970); None where the system cannot tell.
    pub ahead: Arc<dyn Fn(i64) -> Option<i64> + Send + Sync>,
    /// Standard input, for the Return that closes the window after an error.
    pub input: Box<dyn Fn() -> Box<dyn BufRead>>,
    /// The error says why this system has none.
    pub on_the_game: Box<dyn Fn() -> Result<OnTheGame, String>>,
    /// Whether the system names no program at all, so that the game's window cannot be told from others.
    pub nameless: Arc<dyn Fn() -> bool + Send + Sync>,
    /// Only `opens` calls it.
    pub open_address: OpenAddress,
    /// The system as a person reads it, for the log.
    pub details: String,
    /// How this system gives a port.
    pub ports: Arc<dyn Ports>,
    pub stops: Arc<dyn StopRequests>,
    /// Nobody else is in the console window, and the player can type into it, as after a double click on Windows: it closes when the overlay ends. Never so on a Mac,
    /// whose Terminal stays open.
    pub alone: bool,
    /// Set when the player asks the overlay to stop. It lives as long as the program, since the system sets it in the middle of anything.
    pub asked: &'static AtomicBool,
}

/// Why the overlay ends early: what it says on standard error. The exit code is 1.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Ended(pub String);

impl Around {
    /// Gives each place at which the overlay breaks off to `say`, once: what breaks with every drawing would else fill the log.
    pub fn say_breaks(&self, say: impl Fn(&str) + Send + Sync + 'static) {
        let told = Mutex::new(BTreeSet::new());
        (self.hear_breaks)(Box::new(move |place| {
            let new = locked(&told).insert(place.to_owned());
            if new {
                say(place);
            }
        }));
    }

    /// Whether the player asked the overlay to stop.
    pub fn is_asked(&self) -> bool {
        self.asked.load(Ordering::SeqCst)
    }

    /// From now on Ctrl+C and the system's own ways of asking are noted in `asked`.
    pub fn hear_stops(&self) {
        if let Err(error) = self.stops.handle(self.asked) {
            self.errors.line(format!("The overlay cannot notice that it is asked to stop: {}", files::reason(&error)));
        }
    }

    /// Stopping is under way, or done: another request changes nothing.
    pub fn ignore_stops(&self) {
        _ = self.stops.ignore(); // whoever cannot ignore a request ends at it, which is what is happening anyway
    }

    /// Leaves what was printed to be read, until the player presses Return or closes the window.
    pub fn wait_for_return(&self) {
        _ = self.stops.leave(); // closing the window then ends the program at once; where that is refused, stopping goes on as before
        self.errors.line("Press Return to close this window.");
        _ = (self.input)().read_line(&mut String::new());
    }
}

/// Whether the window stays open until the player presses Return: after an error in a window that would close with the overlay, since nobody could read why it ended.
pub fn waits_for_return(code: i32, asked: bool, alone: bool) -> bool {
    code != 0 && !asked && alone
}

/// Does what the words ask for, and gives the exit code.
pub fn main(given: &[String], around: &Around) -> i32 {
    let errors = around.errors.clone();
    around.say_breaks(move |place| errors.line(Record::broke(place, None).text)); // until there is a log
    let done = match words::read(given, around.site) {
        Ok(Asked::Print(text)) => {
            (around.out.0)(&text);
            return 0;
        }
        Ok(Asked::Draw { page, join, port }) => page::run(&page, join, port, around),
        Err(why) => {
            (around.errors.0)(&why);
            return 2;
        }
    };
    done.map_or_else(
        |Ended(why)| {
            around.errors.line(why);
            1
        },
        |()| 0,
    )
}

#[cfg(test)]
mod tests {
    use super::waits_for_return;

    #[test]
    fn only_an_error_in_a_window_of_its_own_waits_for_return() {
        assert!(waits_for_return(1, false, true) && waits_for_return(2, false, true));
        assert!(!waits_for_return(0, false, true) && !waits_for_return(1, true, true) && !waits_for_return(1, false, false));
    }
}
