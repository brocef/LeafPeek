//! Who is to blame for a plugin's end, and what becomes of it (docs/design.md, section 16.3, "When a plugin that is shut in goes wrong"). Each test plays minutes or hours in an instant:
//! the rule has no clock of its own.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_host::plugins::{End, Ended, Past, Stands, Then, Whose, Why, judge};

const ANALYZER: usize = 0;
const TRACKER: usize = 1;
const QUESTER: usize = 2;
const COUNTER: usize = 3;
const STRANGER: usize = 4;

/// Three plugins of LeafPeek's and two from files, all shut in.
struct Played {
    all: Vec<Stands>,
}

impl Played {
    fn new() -> Self {
        let of = |whose| Stands { whose, runs: whose == Whose::LeafPeek, ran_until: f64::NEG_INFINITY, past: Past::default() };
        Self { all: [Whose::LeafPeek, Whose::LeafPeek, Whose::LeafPeek, Whose::File, Whose::File].map(of).into() }
    }

    /// With a plugin from a file that runs.
    fn with_a_file() -> Self {
        let mut played = Self::new();
        played.all[COUNTER].runs = true;
        played
    }

    /// The player stops it.
    fn stops(&mut self, plugin: usize, now: f64) {
        (self.all[plugin].runs, self.all[plugin].ran_until) = (false, now);
    }

    /// These end in this way, at one time, and it is noticed later. What was started again runs from then on.
    fn noticed(&mut self, now: f64, ended: &[(usize, End, f64)]) -> Vec<(usize, Then)> {
        let ended: Vec<Ended> = ended.iter().map(|&(plugin, how, at)| Ended { plugin, how, at }).collect();
        let found = judge(now, &mut self.all, &ended);
        for &(plugin, then) in &found {
            if matches!(then, Then::Off(_)) {
                self.stops(plugin, now);
            }
        }
        found
    }

    /// One ends, which is noticed three seconds later.
    fn ends(&mut self, plugin: usize, how: End, at: f64) -> Vec<(usize, Then)> {
        self.noticed(at + 3.0, &[(plugin, how, at)])
    }

    fn silent(&mut self, plugin: usize, at: f64) -> Vec<(usize, Then)> {
        self.ends(plugin, End::Silent, at)
    }
}

const OTHERS: Then = Then::Off(Why::OthersEnded);
const AT_ONCE: Then = Then::Again(0.0);

#[test]
fn one_of_ours_that_ends_by_itself_comes_back_with_a_pause_that_grows_and_is_never_turned_off() {
    for how in [End::Silent, End::Hangs, End::Itself] {
        let mut played = Played::new();
        let pauses: Vec<_> = (0..10).map(|number| played.ends(ANALYZER, how, 1000.0 + 100.0 * f64::from(number))).collect();
        let wanted = [0.0, 5.0, 15.0, 30.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0];
        assert_eq!(pauses, wanted.map(|pause| vec![(ANALYZER, Then::Again(pause))]), "{how:?}");
        // Another one of ours has its own pauses
        assert_eq!(played.silent(TRACKER, 2000.0), [(TRACKER, AT_ONCE)]);
    }
}

#[test]
fn after_five_minutes_without_an_end_there_is_no_pause_again() {
    for (after, pause) in [(299.9, 60.0), (300.0, 0.0)] {
        let mut played = Played::new();
        (0..5).for_each(|number| _ = played.silent(ANALYZER, 1000.0 + 100.0 * f64::from(number)));
        assert_eq!(played.silent(ANALYZER, 1400.0 + after), [(ANALYZER, Then::Again(pause))]);
        assert_eq!(played.silent(ANALYZER, 1410.0 + after), [(ANALYZER, Then::Again(if pause == 0.0 { 5.0 } else { 60.0 }))]);
    }
}

#[test]
fn while_a_plugin_from_a_file_runs_ours_come_back_at_once_and_it_is_stopped_first() {
    for how in [End::Silent, End::Itself] {
        let mut played = Played::with_a_file();
        // Files that do not run are left as they are
        assert_eq!(played.ends(ANALYZER, how, 1000.0), [(COUNTER, OTHERS), (ANALYZER, AT_ONCE)]);
        // Others of ours 5 and 30 seconds after it, and one that ends again
        for (plugin, at) in [(TRACKER, 1005.0), (QUESTER, 1030.0), (ANALYZER, 1031.0), (ANALYZER, 1040.0)] {
            assert_eq!(played.ends(plugin, how, at), [(plugin, AT_ONCE)], "{at}");
        }
        // None of these lengthened a pause
        assert_eq!([2000.0, 2010.0].map(|at| played.silent(ANALYZER, at)[0].1), [0.0, 5.0].map(Then::Again));
    }
}

/// Its guard answers, so the process that all share lives.
#[test]
fn a_hang_of_ours_blames_nobody_else_and_has_its_pauses() {
    let mut played = Played::with_a_file();
    let found: Vec<_> = (0..7).map(|number| played.ends(ANALYZER, End::Hangs, 1000.0 + 100.0 * f64::from(number))).collect();
    assert_eq!(found, [0.0, 5.0, 15.0, 30.0, 60.0, 60.0, 60.0].map(|pause| vec![(ANALYZER, Then::Again(pause))]));
    assert!(played.all[COUNTER].runs);
}

#[test]
fn all_that_end_at_once_are_judged_together_and_the_ones_from_files_come_first() {
    let mut played = Played::with_a_file();
    played.all[STRANGER].runs = true;
    let all = [ANALYZER, TRACKER, QUESTER, COUNTER].map(|plugin| (plugin, End::Silent, 1000.0));
    assert_eq!(played.noticed(1003.0, &all), [(COUNTER, OTHERS), (STRANGER, OTHERS), (ANALYZER, AT_ONCE), (TRACKER, AT_ONCE), (QUESTER, AT_ONCE)]);
}

#[test]
fn what_counts_is_when_a_plugin_ended_and_not_when_it_was_noticed() {
    for (after, excused) in [(0.0, true), (5.0, true), (30.0, true), (59.0, true), (61.0, false), (120.0, false)] {
        let mut played = Played::with_a_file();
        played.stops(COUNTER, 1000.0);
        // The end after 59 seconds is noticed after the minute
        assert_eq!(played.silent(ANALYZER, 1000.0 + after), [(ANALYZER, AT_ONCE)], "the first has no pause in any case");
        let pause = played.silent(ANALYZER, 1100.0 + after)[0].1;
        assert_eq!(pause, Then::Again(if excused { 0.0 } else { 5.0 }), "{after}");
    }
    // From 61 seconds on, all pauses follow
    let mut played = Played::with_a_file();
    played.stops(COUNTER, 1000.0);
    let pauses: Vec<_> = [61.0, 70.0, 85.0, 110.0, 150.0, 220.0].map(|after| played.silent(ANALYZER, 1000.0 + after)[0].1).into();
    assert_eq!(pauses, [0.0, 5.0, 15.0, 30.0, 60.0, 60.0].map(Then::Again));
}

#[test]
fn an_end_that_began_before_the_plugin_from_a_file_had_stopped_is_excused_too() {
    let mut played = Played::with_a_file();
    played.stops(COUNTER, 1000.0);
    assert_eq!([998.0, 999.0].map(|at| played.silent(ANALYZER, at)[0].1), [AT_ONCE; 2]);
}

#[test]
fn five_ends_by_its_guard_in_ten_minutes_turn_one_of_ours_off_whatever_runs_beside_it() {
    for mut played in [Played::new(), Played::with_a_file()] {
        let found: Vec<_> = (0..5).map(|number| played.ends(ANALYZER, End::Sent, 1000.0 + 100.0 * f64::from(number))).collect();
        // The one from a file is not stopped for it
        let wanted = [0.0, 5.0, 15.0, 30.0].map(|pause| vec![(ANALYZER, Then::Again(pause))]);
        assert_eq!((&found[..4], &found[4]), (&wanted[..], &vec![(ANALYZER, Then::Off(Why::Often(5)))]));
    }
    // Spread over more than ten minutes they do not
    let mut played = Played::new();
    assert!((0..20).all(|number| matches!(played.ends(ANALYZER, End::Sent, 1000.0 + 151.0 * f64::from(number))[0].1, Then::Again(_))));
    // And ends of another kind do not count among them
    let mut played = Played::new();
    let hows = [End::Sent, End::Silent, End::Sent, End::Hangs, End::Sent, End::Silent, End::Sent];
    assert!((0..).zip(hows).all(|(number, how)| matches!(played.ends(ANALYZER, how, 1000.0 + 10.0 * f64::from(number))[0].1, Then::Again(_))));
}

/// A busy computer has a guard that answers every few seconds, and then sixty answers take minutes.
#[test]
fn ends_for_want_of_time_to_start_are_counted_in_a_row_however_long_they_take() {
    for every in [60.0, 150.0, 1000.0] {
        for (plugin, most) in [(ANALYZER, 5), (COUNTER, 3)] {
            let mut played = Played::with_a_file();
            let found: Vec<_> = (1..=most).map(|number| played.noticed(every * number as f64, &[(plugin, End::NotInTime, every * number as f64)])[0].1).collect();
            assert!(found[..most - 1].iter().all(|then| matches!(then, Then::Again(_))), "{every}: {found:?}");
            assert_eq!(found[most - 1], Then::Off(Why::NotInTime(most)), "{every}");
            assert!(plugin == COUNTER || played.all[COUNTER].runs, "nobody else is stopped for it");
        }
    }
    // The pauses between them are those after any other end
    let mut played = Played::new();
    let pauses = [1060.0, 1120.0, 1185.0, 1260.0].map(|at| played.noticed(at, &[(ANALYZER, End::NotInTime, at)])[0].1);
    assert_eq!(pauses, [0.0, 5.0, 15.0, 30.0].map(Then::Again));
}

#[test]
fn once_it_was_ready_in_time_they_are_counted_anew_and_no_other_end_does_that() {
    for (plugin, most) in [(ANALYZER, 5), (COUNTER, 3)] {
        for ready in [true, false] {
            let mut played = Played::with_a_file();
            let mut ends = |how, at| played.ends(plugin, how, at)[0].1;
            (1..most).for_each(|number| _ = ends(End::NotInTime, 1000.0 * number as f64));
            ends(End::Hangs, 1000.0 * most as f64);
            if ready {
                played.all[plugin].past.was_ready();
            }
            let then = played.ends(plugin, End::NotInTime, 10_000.0)[0].1;
            assert_eq!(then == Then::Off(Why::NotInTime(most)), !ready, "{then:?}");
        }
    }
}

#[test]
fn a_plugin_from_a_file_waits_45_seconds_and_is_off_after_its_third_end_in_ten_minutes() {
    for how in [End::Sent, End::Itself] {
        let mut played = Played::with_a_file();
        let mut ends = |at| played.ends(COUNTER, how, at)[0].1;
        assert_eq!([1000.0, 1100.0, 1599.0].map(&mut ends), [Then::Again(45.0), Then::Again(45.0), Then::Off(Why::Often(3))], "{how:?}");
    }
    let mut played = Played::with_a_file();
    assert!((0..20).all(|number| played.ends(COUNTER, End::Sent, 1000.0 + 301.0 * f64::from(number)) == [(COUNTER, Then::Again(45.0))]));
}

/// The browser may go on working on it after its end, so each new run could keep one more processor core busy.
#[test]
fn a_plugin_from_a_file_that_hangs_is_off_at_the_first_time_whatever_ended_it_before() {
    for before in [vec![], vec![End::Sent], vec![End::Sent, End::Itself], vec![End::NotInTime, End::NotInTime]] {
        let mut played = Played::with_a_file();
        for &how in &before {
            assert_eq!(played.ends(COUNTER, how, 1000.0), [(COUNTER, Then::Again(45.0))]);
        }
        assert_eq!(played.ends(COUNTER, End::Hangs, 1100.0), [(COUNTER, Then::Off(Why::Hangs))], "{before:?}");
    }
    // It is not counted among the others
    let mut played = Played::with_a_file();
    played.ends(COUNTER, End::Hangs, 1000.0);
    assert_eq!([1100.0, 1200.0, 1300.0].map(|at| played.ends(COUNTER, End::Sent, at)[0].1), [Then::Again(45.0), Then::Again(45.0), Then::Off(Why::Often(3))]);
}

#[test]
fn a_plugin_from_a_file_whose_guard_is_silent_too_stays_off_at_once() {
    let mut played = Played::with_a_file();
    assert_eq!(played.silent(COUNTER, 1000.0), [(COUNTER, Then::Off(Why::Silent))]);
    // It ended first, and ours are noticed a moment later
    assert_eq!(played.silent(ANALYZER, 1000.0), [(ANALYZER, AT_ONCE)]);
    assert_eq!(played.silent(ANALYZER, 1010.0), [(ANALYZER, AT_ONCE)]);
}

#[test]
fn one_from_a_file_that_hangs_or_floods_while_one_of_ours_ends_is_stopped_for_that() {
    for how in [End::Hangs, End::Sent, End::Itself] {
        let mut played = Played::with_a_file();
        assert_eq!(played.noticed(1003.0, &[(ANALYZER, End::Silent, 1000.0), (COUNTER, how, 1000.0)]), [(COUNTER, OTHERS), (ANALYZER, AT_ONCE)]);
    }
}

/// Nobody else can have made it late, made it send too much or broken its start.
#[test]
fn what_is_our_own_fault_stops_no_plugin_from_a_file() {
    for (how, then) in [(End::NotInTime, AT_ONCE), (End::Sent, AT_ONCE), (End::Hangs, AT_ONCE), (End::DidNotStart, Then::Off(Why::DidNotStart))] {
        let mut played = Played::with_a_file();
        assert_eq!(played.ends(ANALYZER, how, 1000.0), [(ANALYZER, then)], "{how:?}");
    }
}

#[test]
fn one_from_a_file_that_fails_at_its_start_while_one_of_ours_ends_is_off_for_its_own_error() {
    let mut played = Played::with_a_file();
    let ended = [(ANALYZER, End::Silent, 1000.0), (COUNTER, End::DidNotStart, 1000.0)];
    assert_eq!(played.noticed(1003.0, &ended), [(COUNTER, Then::Off(Why::DidNotStart)), (ANALYZER, AT_ONCE)]);
}

#[test]
fn an_error_while_it_starts_turns_every_shut_in_plugin_off() {
    for plugin in [ANALYZER, COUNTER] {
        let mut played = Played::with_a_file();
        assert_eq!(played.ends(plugin, End::DidNotStart, 1000.0), [(plugin, Then::Off(Why::DidNotStart))]);
    }
}

#[test]
fn a_program_is_started_again_as_ever_whatever_runs_beside_it() {
    let mut played = Played::with_a_file();
    played.all[ANALYZER].whose = Whose::Program;
    let found: Vec<_> = (0..5).map(|number| played.ends(ANALYZER, End::Itself, 1000.0 + 100.0 * f64::from(number))[0].1).collect();
    assert_eq!(found, [Then::Again(1.0), Then::Again(2.0), Then::Again(4.0), Then::Again(8.0), Then::Off(Why::Often(5))]);
}

#[test]
fn a_program_that_ends_says_nothing_of_the_shut_in_ones() {
    let mut played = Played::new();
    (played.all[COUNTER].whose, played.all[COUNTER].runs) = (Whose::Program, true);
    played.silent(ANALYZER, 1000.0);
    assert_eq!(played.silent(ANALYZER, 1010.0), [(ANALYZER, Then::Again(5.0))], "a program from a folder is no plugin from a file");
}
