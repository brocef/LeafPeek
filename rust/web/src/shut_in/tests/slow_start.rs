//! A plugin that keeps a database opens its records before it is ready, and has longer for that: what its page says meanwhile, and what becomes of one that is never ready. The guard's answers, one a second, are its clock.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use super::databases::{DB, all, database, path, whole};
use super::loaded::MAY_GO_ON;
use super::*;

const LINE: &str = "database: true\n";
const NOT_OPENED: &str = "Its records could not be opened in time. They are kept as they are.";

/// One plugin that has just been started and says nothing yet. `own`: it comes with LeafPeek.
fn starting(more: &str, own: bool) -> Played {
    let played = Played::with(&[file("one", more)], i64::from(own), false);
    assert_eq!(starts(&played.step()), [("one".to_owned(), 1)]);
    played
}

impl Played {
    fn still_starts(&self) -> bool {
        let entry = self.entry("one");
        assert!([None, Some(&Json::Bool(true))].contains(&entry.get("starting")));
        entry.get("starting").is_some()
    }

    /// So many seconds in which the guard answers and the plugin does not. What was ended and what was started.
    fn passes(&self, channel: i64, seconds: usize) -> (Vec<i64>, Vec<i64>) {
        let told = Told { view: false, plugins: self.guard_answers(channel, seconds) };
        self.time_is_over(); // where the view waits for another plugin
        (ends(&told), starts(&told).into_iter().map(|(_, channel)| channel).collect())
    }

    /// The channel of the next run, whether it has begun already or comes after a pause.
    fn comes_back_or_has(&self, before: i64) -> i64 {
        if self.problem("one").contains("It starts again") { self.comes_back().0 } else { before + 1 }
    }

    /// The channel of its next start, and how many seconds that took.
    fn comes_back(&self) -> (i64, usize) {
        (0..200)
            .find_map(|seconds| {
                self.later(0.8);
                starts(&self.step()).first().map(|(_, channel)| (*channel, seconds))
            })
            .unwrap()
    }
}

#[test]
fn one_that_is_ready_after_thirty_seconds_is_not_ended_and_its_page_says_from_the_third_on_that_it_still_starts() {
    for own in [true, false] {
        let played = starting(LINE, own);
        assert!(!played.still_starts());
        played.passes(1, 2);
        assert!(!played.still_starts());
        played.passes(1, 1);
        assert!(played.still_starts());
        assert_eq!((played.problem("one").as_str(), on(&played, "one")), ("", true), "it is no problem");
        assert_eq!(played.passes(1, 27), (vec![], vec![]));
        assert!(played.still_starts());
        played.says(1, READY);
        played.step();
        played.time_is_over();
        assert!(!played.still_starts());
        played.draws(1, "here");
        assert_eq!((played.panel("one").as_str(), again(&played, "one")), ("here", None));
    }
}

#[test]
fn without_the_line_it_is_ended_after_ten_seconds_as_before_and_nothing_is_said_of_its_start() {
    for more in ["", "database: false\n"] {
        let played = starting(more, true);
        for _ in 0..9 {
            assert_eq!(played.passes(1, 1), (vec![], vec![]));
            assert!(!played.still_starts());
        }
        assert_eq!(played.passes(1, 1), (vec![1], vec![2]));
        assert_eq!(played.problem("one"), "Title of one hangs");
        assert!(played.log("plugins/one").contains("crashed: hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended"));
    }
}

#[test]
fn once_it_is_ready_the_ten_seconds_hold_again_also_right_after_a_long_start() {
    let played = starting(LINE, true);
    played.passes(1, 59);
    played.says(1, READY); // a state waits for it, and it draws nothing for it
    assert_eq!(played.passes(1, 9), (vec![], vec![]));
    assert_eq!(played.passes(1, 1), (vec![1], vec![2]));
    assert_eq!(played.problem("one"), "Title of one hangs");
}

#[test]
fn one_that_is_never_ready_is_ended_after_sixty_seconds_and_stays_off_after_the_fifth_time_until_the_player_turns_it_on() {
    let played = starting(LINE, true);
    let kept = path("plugin-data/one", DB);
    played.files.make_folders(kept.parent().unwrap()).unwrap();
    played.files.write(&kept, &database(3, 7)).unwrap();
    for round in 0..2 {
        let mut channel = 1 + 5 * round;
        for pause in [0, 5, 15, 30] {
            assert_eq!(played.passes(channel, 59), (vec![], vec![]));
            let (ended, started) = played.passes(channel, 1);
            assert_eq!(ended, [channel]);
            let why = "Title of one was not ready after 60 seconds";
            let wait = if pause == 0 { String::new() } else { format!(". It starts again {pause} seconds after that.") };
            assert_eq!(played.problem("one"), format!("{why}{wait}"));
            assert!(on(&played, "one") && !played.still_starts());
            channel += 1;
            if pause == 0 {
                assert_eq!(started, [channel]);
            } else {
                let (next, took) = played.comes_back();
                assert!(next == channel && took.abs_diff(pause) <= 1, "{next} after {took}");
            }
            // While it is tried again, the page does not say that it will be
            played.time_is_over();
            assert_eq!(played.problem("one"), why);
        }
        assert_eq!(played.passes(channel, 60), (vec![channel], vec![]));
        assert_eq!((on(&played, "one"), played.problem("one").as_str(), played.still_starts()), (false, NOT_OPENED, false));
        played.later(1000.0);
        assert_eq!(starts(&played.step()), [], "it stays off");
        let begins = starts(&played.turns("one", true));
        let begins = if begins.is_empty() { starts(&played.step()) } else { begins };
        assert_eq!(begins, [("one".to_owned(), channel + 1)]);
        played.time_is_over();
        assert_eq!((on(&played, "one"), played.problem("one").as_str()), (true, ""));
    }
    let log = played.log("plugins/one");
    for line in ["LeafPeek: crashed: hangs: it was not ready after 60 seconds while its guard went on answering, so it was ended", "LeafPeek: turned off after 5 ends in a row"] {
        assert!(log.lines().any(|its| its.ends_with(line)), "{line}\n{log}");
    }
    assert!(played.files.read(&kept).unwrap() == database(3, 7));
    // And in the end it can be quick enough
    played.says(11, READY);
    played.draws(11, "here");
    played.later(11.0);
    played.step();
    played.time_is_over();
    assert_eq!((played.panel("one").as_str(), played.problem("one").as_str()), ("here", ""));
}

/// Its guard answers every two and a half seconds, so that each try takes two and a half minutes and five of them more than ten.
#[test]
fn on_a_busy_computer_it_stays_off_after_the_fifth_time_too_unless_it_was_ready_in_between() {
    for ready in [false, true] {
        let played = starting(LINE, true);
        let mut channel = 1;
        for number in 1..=5 {
            if ready && number == 3 {
                played.says(channel, READY);
                played.step();
                assert_eq!(played.passes(channel, 10).0, [channel], "it hangs once it was ready");
                channel = played.comes_back_or_has(channel);
            }
            let ended: Vec<i64> = (0..60)
                .flat_map(|_| {
                    played.later(1.5);
                    played.passes(channel, 1).0
                })
                .collect();
            assert_eq!(ended, [channel]);
            if number < 5 {
                channel = played.comes_back_or_has(channel);
            }
        }
        assert_eq!(on(&played, "one"), ready);
        assert_eq!(played.log("plugins/one").contains("turned off after 5 ends in a row"), !ready);
    }
}

#[test]
fn a_long_start_does_not_count_as_time_for_drawing() {
    let played = starting(LINE, true);
    played.passes(1, 30);
    played.says(1, READY);
    for drawing in 0..10 {
        if drawing > 1 {
            played.step(); // the first two states were there already: one that it was sent while it started, and the newest, which waited
        }
        played.later(0.004);
        played.draws(1, "drawn");
    }
    played.time_is_over();
    assert_eq!(played.entry("one").get("takes"), Some(&Json::Whole(4)));
}

#[test]
fn one_from_a_file_stays_off_after_the_third_time_and_nobody_else_is_ended_for_it() {
    let played = Played::with(&[file("ours", ""), file("one", LINE)], 1, false);
    played.step();
    played.says(1, READY);
    played.draws(1, "drawn");
    let mut channel = starts(&played.step()).first().map_or(2, |(_, channel)| *channel);
    for _ in 0..2 {
        assert_eq!(played.passes(channel, 60).0, [channel]);
        assert_eq!(played.problem("one"), "Title of one was not ready after 60 seconds. It starts again 45 seconds after that.");
        let (next, took) = played.comes_back();
        assert!(next == channel + 1 && took.abs_diff(45) <= 1, "{next} after {took}");
        channel = next;
    }
    assert_eq!(played.passes(channel, 60).0, [channel]);
    assert_eq!((on(&played, "one"), played.problem("one").as_str()), (false, format!("{NOT_OPENED} {MAY_GO_ON}").as_str()));
    assert!(on(&played, "ours") && again(&played, "ours").is_none());
}

/// That the browser does not start it is another matter, and the page says that in its place.
#[test]
fn what_has_not_been_started_or_has_ended_is_not_said_to_be_starting() {
    let played = starting(LINE, true);
    played.passes(1, 5);
    played.unstarted(1, true);
    assert!(!played.still_starts() && played.problem("one") == UNSTARTED);
    played.unstarted(1, false);
    assert!(played.still_starts());
    played.turns("one", false);
    played.step();
    assert!(!played.still_starts());
    // Turned on again, it has its three seconds anew. The one before it was not ready to say goodbye, and had its two seconds
    played.turns("one", true);
    played.later(1.0);
    assert_eq!(starts(&played.step()), []);
    assert_eq!(played.comes_back().0, 2);
    assert!(!played.still_starts());
    played.passes(2, 4);
    assert!(played.still_starts());
}

/// It may ask for its files while it starts, and that is no sign that it is ready. What it had begun to hand over goes with its end.
#[test]
fn what_it_asks_for_while_it_starts_does_not_count_as_ready() {
    let played = starting(LINE, true);
    let kept = database(2, 1);
    let version = played.changed(1, 1, None, &kept, &all(2));
    for _ in 0..59 {
        assert_eq!(whole(&played.stands(1, DB, None), "version"), Some(version));
        assert_eq!(played.passes(1, 1), (vec![], vec![]));
    }
    assert_eq!(played.passes(1, 1).0, [1]);
    assert!(played.files.read(&path("plugin-data/one", DB)).unwrap() == kept);
}
