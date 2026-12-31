//! What the plugin asks of the host when it starts. The comparison with Python's plugin takes its question for the tasks out, so it is looked at here.

#![allow(clippy::unwrap_used)]

use leafpeek_development::Development;
use plugin::{Around, Runner};
use types::Json;

/// What it sends at a start: each message's kind and number.
fn asks(plugin: &mut Runner<Development>, folder: &str) -> Vec<(String, Option<i64>)> {
    let hello = format!(r#"{{"type": "hello", "protocol": 1, "data_folder": "/own", "leafpeek": "0", "settings": {{}}{folder}}}"#);
    let sent = plugin.receive(&Json::parse(&hello).unwrap()).unwrap();
    sent.iter().map(|one| (one.get("kind").and_then(Json::text).unwrap_or_default().to_owned(), one.get("number").and_then(Json::whole))).collect()
}

#[test]
fn at_each_start_it_ends_what_was_left_and_asks_for_the_tasks() {
    let mut plugin = Runner::new(Development::new(7), Around::for_tests());
    for _ in 0..2 {
        assert_eq!(asks(&mut plugin, r#", "tasks_folder": "/data/tasks""#), [("stop".to_owned(), None), ("tasks".to_owned(), None)]);
    }
}

#[test]
fn a_host_that_lets_it_collect_nothing_is_asked_for_nothing() {
    assert!(asks(&mut Runner::new(Development::new(7), Around::for_tests()), "").is_empty());
}
