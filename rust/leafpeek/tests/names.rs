//! What only LeafPeek's own plugins may do is asked of where a plugin comes from, never of its name.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::sync::atomic::Ordering;

use common::{Folder, PATIENCE, asked, run};
use types::Json;

#[test]
fn a_plugin_of_somebody_else_with_a_name_or_title_of_ours_gets_nothing_that_ours_get() {
    let folder = Folder::new();
    // Two in folders with names of ours, which are left out also when they ask for nothing, one that only calls itself so, and one that asks for what only ours get
    let asks = "every_picture: true\n";
    for (name, title, more) in [("debugger", "Another", asks), ("market_analyzer", "Another", ""), ("called_so", "Debugger", asks), ("mine", "Another", asks)] {
        let its = folder.0.join("plugins").join(name);
        std::fs::create_dir_all(&its).unwrap();
        std::fs::write(its.join("plugin.yaml"), format!("title: {title}\ncommand: [no-such-program]\nreads: all\n{more}")).unwrap();
    }
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = run.lines.recv_timeout(PATIENCE).unwrap().trim().rsplit(':').next().unwrap().parse().unwrap();
    let view = Json::parse(&asked(port, "GET /view", "").1).unwrap();
    let plugins = view.get("plugins").and_then(Json::list).unwrap().iter();
    let names: Vec<_> = plugins.map(|one| ["name", "title"].map(|key| one.get(key).and_then(Json::text).unwrap())).collect();
    assert_eq!(names, [["debugger", "Debugger"], ["market_analyzer", "Market Analyzer"], ["party_quester", "Party Quester"], ["progression_tracker", "Progression Tracker"]]);
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(log.contains("mine cannot be used: its `every_picture` is something that only LeafPeek's own plugins can use in this version"), "{log}");
    assert!(log.contains("called_so cannot be used: its title is the name of LeafPeek or of a plugin that comes with it"), "{log}");
}
