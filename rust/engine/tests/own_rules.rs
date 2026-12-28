//! Values with rules that no panel of LeafPeek has: a group with a value that stays unknown, a value of two panels, values that are never told. Follows
//! the tests of `tests/test_state.py` that bring extensions of their own. The rules that LeafPeek has are compared with Python by f:engine_state.

use std::collections::BTreeMap;
use std::sync::{Mutex, PoisonError};

use leafpeek_engine::state::{Beside, GameState};
use leafpeek_engine::{Data, Event, GameWindow};
use picture::View;
use reader::analysis::ALL;
use reader::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader};
use system::{Rect, Size};
use types::rules::{GroupCheck, Resolved, ValueDefinition};
use types::{Reading, Value, Values};

/// The names that a test's reader gives. It is never asked to read: the tests hand its readings to the state.
struct Gives(&'static [&'static str]);

impl Reader for Gives {
    fn name(&self) -> &'static str {
        "x"
    }

    fn area(&self) -> AreaSpec {
        AreaSpec { x: 0, y: 0, width: 1, height: 1, cut: false }
    }

    fn produces(&self) -> &'static [&'static str] {
        self.0
    }

    fn read(&self, _area: View, _context: &Context) -> Result<Vec<Reading>, Fault> {
        Ok(Vec::new())
    }
}

struct Own {
    readers: &'static [&'static dyn Reader],
    checks: &'static [&'static dyn GroupCheck],
    values: &'static [ValueDefinition],
}

impl Panel for Own {
    fn name(&self) -> &'static str {
        "x"
    }

    fn locate(&self, _context: &Context) -> Result<PanelPlace, NotFound> {
        Err(NotFound::because("not_open"))
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        self.readers
    }

    fn checks(&self) -> &'static [&'static dyn GroupCheck] {
        self.checks
    }

    fn values(&self) -> &'static [ValueDefinition] {
        self.values
    }
}

/// Feeds a state four pictures a second.
struct Player {
    state: GameState,
    time: f64,
}

impl Player {
    fn new(own: &[&dyn Panel]) -> Self {
        let panels: Vec<&dyn Panel> = ALL.iter().map(|panel| *panel as &dyn Panel).chain(own.iter().copied()).collect();
        Self { state: GameState::new(&panels), time: 0.0 }
    }

    fn see(&mut self, read: &[(&'static str, i64)]) -> Vec<Event> {
        self.time += 0.25;
        let screen = Rect { x: 0.0, y: 0.0, width: 1366.0, height: 768.0 };
        let window = GameWindow { id: 7, owner: String::new(), title: String::new(), screen, drawing: Size { width: 1366, height: 768 }, frame: None };
        let readings: BTreeMap<_, _> = read.iter().map(|(name, value)| (*name, Reading::of(Value::Whole(*value)))).collect();
        self.state.observe(self.time, &window, &readings, Beside::default())
    }
}

/// The new values of each change, by name.
fn changes(events: &[Event]) -> Vec<Vec<(&'static str, Option<Value>)>> {
    events.iter().filter(|event| event.kind == "value_changed").filter_map(|event| event.get("new").and_then(Data::values)).map(|new| new.0.clone()).collect()
}

fn whole(value: i64) -> Option<Value> {
    Some(Value::Whole(value))
}

/// Its completion leaves "x.b" unknown.
struct Unknown;

static ASKED: Mutex<Vec<Values>> = Mutex::new(Vec::new());

impl GroupCheck for Unknown {
    fn values(&self) -> &'static [&'static str] {
        &["x.a", "x.b"]
    }

    fn agrees(&self, _values: &Values) -> bool {
        true
    }

    fn complete(&self, _old: Option<&Values>, read: &Values) -> Option<Values> {
        Some(Values(vec![("x.b", None), ("x.a", read.get("x.a").cloned())])) // the order of the names does not count
    }

    fn identity_signal(&self, _old: &Values, new: &Values) -> bool {
        ASKED.lock().unwrap_or_else(PoisonError::into_inner).push(new.clone());
        false
    }
}

static PAIR: Own = Own { readers: &[&Gives(&["x.a", "x.b"])], checks: &[&Unknown], values: &[] };

#[test]
fn a_group_can_be_accepted_with_a_value_that_is_not_known() {
    let mut player = Player::new(&[&PAIR]);
    assert_eq!(changes(&player.see(&[("x.a", 1)])), [vec![("x.a", whole(1)), ("x.b", None)]]);
    let state = player.state.snapshot();
    assert!(state.get("x.a").is_some() && state.get("x.b").is_none());
    // The identity rules get None for a value that was not read.
    player.see(&[("x.a", 2)]);
    assert!(ASKED.lock().unwrap_or_else(PoisonError::into_inner).contains(&Values(vec![("x.a", whole(2)), ("x.b", None)])));
}

static ONE: Own = Own { readers: &[&Gives(&["x.patch"])], checks: &[], values: &[] };

#[test]
fn a_value_that_two_panels_read_is_told_once() {
    assert_eq!(changes(&Player::new(&[&ONE, &ONE]).see(&[("x.patch", 1)])), [vec![("x.patch", whole(1))]]);
}

#[test]
fn the_values_of_leafpeek_are_told_before_those_of_others() {
    let events = Player::new(&[&ONE]).see(&[("x.patch", 1), ("hp", 5), ("hp_max", 10)]);
    assert_eq!(changes(&events).last(), Some(&vec![("x.patch", whole(1))]));
}

/// A rise by more than 10 waits for a second reading that is as high.
const CAREFUL: ValueDefinition = ValueDefinition {
    is_unusual: |old, new| matches!((old, new), (Value::Whole(old), Value::Whole(new)) if new - old > 10),
    resolve: |_, held, later| if held == later { Resolved::Confirm } else { Resolved::Undecided },
    frequent: true,
    ..ValueDefinition::new("x.careful")
};

static RULED: Own = Own { readers: &[&Gives(&["x.careful", "x.quiet"])], checks: &[], values: &[CAREFUL, ValueDefinition::quiet("x.quiet")] };

#[test]
fn a_single_value_can_have_rules_of_its_own() {
    let mut player = Player::new(&[&RULED]);
    let first = player.see(&[("x.careful", 1), ("x.quiet", 1)]);
    assert_eq!(changes(&first), [vec![("x.careful", whole(1))]]); // the quiet one is accepted and not told
    assert!(player.state.snapshot().get("x.quiet").is_some());
    assert_eq!(first.iter().filter(|event| event.kind == "value_changed").map(|event| event.frequent).collect::<Vec<_>>(), [true]);
    let careful = |player: &mut Player, value| changes(&player.see(&[("x.careful", value)]));
    assert!(careful(&mut player, 50).is_empty());
    assert_eq!(careful(&mut player, 50), [vec![("x.careful", whole(50))]]);
    assert_eq!(careful(&mut player, 60), [vec![("x.careful", whole(60))]]);
    // Undecided three times: thrown away, so that the next one is held anew.
    for value in [100, 101, 102, 103, 103] {
        assert!(careful(&mut player, value).is_empty(), "{value}");
    }
    assert_eq!(careful(&mut player, 103), [vec![("x.careful", whole(103))]]);
}
