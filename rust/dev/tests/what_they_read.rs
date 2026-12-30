//! LeafPeek's own plugins get of a state only what their `reads` names (`host::plugins::Portion`). Here is what that means for the Progression Tracker, which goes by a
//! player's shop without naming it: with the real plugins in a host, and a stand-in for what the engine shows. The names are made up.
#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

#[allow(dead_code)]
mod hosted;

use std::sync::Arc;

use engine::now::Showing;
use engine::reading_status::ReadingStatus;
use engine::view::{Looked, Shown};
use hosted::Played;
use types::{Accepted, Description, Inventory, Json, PlayerShop, ReadArea, Slot, Snapshot, Value};

const SLOTS: usize = 30;

/// A player's shop without a row that reads, whose list stands here.
fn shop(scrolled: i64) -> PlayerShop {
    PlayerShop {
        title: Some("Made-up wares".to_owned()),
        seller: Some("Seller X".to_owned()),
        rows: vec![None; 5],
        first_row_visible: Some(scrolled == 0),
        last_row_visible: Some(false),
        scroll_position: Some(scrolled),
        covered: vec![None; 5],
        price_end_covered: vec![false; 5],
        text_in_view: vec![true; 5],
        own_open: None,
        buy_item: false,
        seller_unread: None,
        seller_letters: Vec::new(),
        seller_info: false,
    }
}

/// So many potions in the open inventory, and beside it perhaps a shop, scrolled so far, with the mouse on an item of it. `read`: somebody needs what stands in the shop.
fn look(time: f64, potions: i64, scrolled: Option<i64>, item: Option<&str>, read: bool) -> Shown {
    let slot = |at: usize| match at {
        3 => Slot { name: Some("Red Potion".to_owned()), count: Some(potions), id: Some(2_000_000), ..Slot::default() },
        _ => Slot { empty: true, ..Slot::default() },
    };
    let inventory = Inventory { tab: Some("use".into()), slots: (0..SLOTS).map(slot).collect(), mesos: Some(1000) };
    let value = |name, value| (name, Accepted { value: Some(value), read_at: time, visible: true });
    let area = |x, reason| ReadArea { x, y: 50, width: 190, height: 280, reason, scale: 1, down: 0, across: 0, browser: false, exact: true };
    let mut values = vec![value("inventory", Value::Inventory(inventory)), value("inventory_part", Value::Text("whole".to_owned()))];
    let mut areas = vec![("inventory", area(10, "")), ("inventory_part", area(190, ""))];
    if let Some(scrolled) = scrolled {
        areas.push(("player_shop", area(300, if read { "" } else { "not_needed" })));
        values.extend(read.then(|| value("player_shop", Value::PlayerShop(shop(scrolled)))));
    }
    if let Some(name) = item {
        areas.push(("descriptions", area(500, "")));
        let one = Description { name: name.to_owned(), improved: 0, gender: None, id: None, equipment: None, place: None, at_edge: false };
        values.push(value("descriptions", Value::Descriptions(vec![one])));
    }
    let looked = Looked { areas, picture: Some((1366, 768)), time: Some(time), ..Looked::default() };
    let reading = ReadingStatus::Reading { per_second: Some(4) };
    Shown { values: Arc::new(Snapshot(values)), looked: Arc::new(looked), reading, picture_time: Some(time), new_picture_time: Some(time), letters: None }
}

/// The Tracker with a session that has just begun, alone or beside the Market Analyzer.
struct Evening {
    played: Played,
    time: f64,
    market: bool,
    /// What the mouse is on.
    item: Option<&'static str>,
}

impl Evening {
    fn begun(market: bool) -> Self {
        let mut evening = Self { played: Played::beside(&[], Some(Vec::new())), time: 1000.0, market, item: None };
        for (plugin, on) in [("debugger", false), ("party_quester", false), ("market_analyzer", market), ("progression_tracker", true)] {
            evening.send(&format!(r#"{{"type": "turn", "plugin": "{plugin}", "on": {on}}}"#));
        }
        evening.show(20, Some(0), 1);
        evening.send(r#"{"type": "click", "plugin": "progression_tracker", "id": "Start session"}"#);
        evening
    }

    fn send(&self, message: &str) {
        self.played.host.send(&Json::parse(message).unwrap()).unwrap();
    }

    fn show(&mut self, potions: i64, scrolled: Option<i64>, times: usize) {
        for _ in 0..times {
            self.time += 0.5;
            let look = look(self.time, potions, scrolled, self.item, self.market);
            self.played.step(self.time, look.clone(), Showing::of_look(&look));
        }
    }

    /// The Tracker's panel, once it is sure that nothing is wrong with it.
    fn panel(&self) -> String {
        let view = self.played.host.view();
        let tracker = view.get("plugins").and_then(Json::list).unwrap().iter().find(|one| one.get("name").and_then(Json::text) == Some("progression_tracker")).unwrap();
        assert_eq!(tracker.get("problem").and_then(Json::text), Some(""));
        tracker.get("panel").unwrap().written()
    }
}

/// Follows `test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing` in `tests/test_progression_tracker.py`. The Tracker never gets what stands in
/// the shop, whether or not it is read for the Market Analyzer, and knows by the shop's place alone that one is open.
#[test]
fn what_is_bought_in_a_player_s_shop_counts_for_nothing_whoever_reads_the_shop() {
    for market in [false, true] {
        for (scrolled, counted) in [(Some(0), false), (None, true)] {
            let mut evening = Evening::begun(market);
            evening.show(20, scrolled, 8);
            evening.show(20, scrolled, 8 + if scrolled.is_none() { 12 } else { 0 }); // where none is open, the one before must be long closed
            evening.show(63, scrolled, 8);
            evening.show(63, None, 20);
            assert_eq!(evening.panel().contains("Red Potion"), counted, "Market Analyzer {market}, a shop open {scrolled:?}");
        }
    }
}

/// Turning the pages of one player's shop is no sign that the player is there (docs/design.md, section 7.7 and "Only what somebody needs is read"): the Tracker says the
/// same beside the Market Analyzer and without it.
#[test]
fn the_tracker_says_the_same_of_a_player_who_turns_a_shop_s_pages_with_and_without_the_market_analyzer() {
    let panels = [false, true].map(|market| {
        let mut evening = Evening::begun(market);
        (1..=65).for_each(|page| evening.show(20, Some(page * 10), 4));
        let while_there = evening.panel();
        evening.show(20, None, 1); // a window that closes is a sign
        [while_there, evening.panel()]
    });
    assert_eq!(panels[0], panels[1]);
    assert_ne!(panels[0][0], panels[0][1]);
}

const AWAY: &str = "You seem to be away.";

/// What keeps small what the Tracker loses with the shop's pages: the item under the mouse is told by the descriptions, which it names.
#[test]
fn the_mouse_on_another_item_of_a_player_s_shop_is_a_sign_of_the_player() {
    for market in [false, true] {
        for (items, away) in [(["Blue Hat", "Red Hat"], false), (["Blue Hat", "Blue Hat"], true)] {
            let mut evening = Evening::begun(market);
            for item in items.repeat(3) {
                evening.item = Some(item);
                evening.show(20, Some(0), 120); // a minute on each; two without a sign are too long
            }
            assert_eq!(evening.panel().contains(AWAY), away, "Market Analyzer {market}, the mouse on {items:?}");
        }
    }
}

/// While somebody only turns pages for too long the session waits. The mouse on another item is the next sign: the session goes on by itself, and counts.
#[test]
fn a_session_that_waits_while_a_shop_s_pages_are_turned_goes_on_by_itself_at_the_next_sign() {
    for market in [false, true] {
        let mut evening = Evening::begun(market);
        evening.item = Some("Blue Hat");
        (1..=65).for_each(|page| evening.show(20, Some(page * 10), 4));
        assert!(evening.panel().contains(AWAY), "Market Analyzer {market}: {}", evening.panel());
        evening.item = Some("Red Hat");
        evening.show(20, Some(650), 1);
        assert!(!evening.panel().contains(AWAY), "Market Analyzer {market}: {}", evening.panel());
        let on_return = evening.panel();
        evening.show(20, Some(650), 60);
        assert_ne!(evening.panel(), on_return, "the time does not run");
        evening.item = None;
        evening.show(20, None, 20);
        evening.show(63, None, 8);
        assert!(evening.panel().contains("Red Potion"), "Market Analyzer {market}: {}", evening.panel());
        assert!(!evening.panel().contains(AWAY));
    }
}
