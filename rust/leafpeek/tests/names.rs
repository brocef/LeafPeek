//! What only LeafPeek's own plugins may do is asked of where a plugin comes from, never of its name.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod common;

use std::sync::atomic::Ordering;

use common::{Folder, PATIENCE, asked, run};
use types::Json;

#[test]
fn a_plugin_of_somebody_else_with_a_name_or_title_of_ours_gets_nothing_that_ours_get() {
    let folder = Folder::new();
    // Two in folders with names of ours, one that only calls itself so, and one with a name of its own
    for (name, title) in [("debugger", "Another"), ("market_analyzer", "Another"), ("called_so", "Debugger"), ("mine", "Another")] {
        let its = folder.0.join("plugins").join(name);
        std::fs::create_dir_all(&its).unwrap();
        std::fs::write(its.join("plugin.yaml"), format!("title: {title}\ncommand: [no-such-program]\nreads: all\nevery_picture: true\n")).unwrap();
    }
    let run = run(&folder.0, &["run", "--port", "0"]);
    run.lines.recv_timeout(PATIENCE).unwrap();
    let port = run.lines.recv_timeout(PATIENCE).unwrap().trim().rsplit(':').next().unwrap().parse().unwrap();
    let view = Json::parse(&asked(port, "GET /view", "").1).unwrap();
    let plugins = view.get("plugins").and_then(Json::list).unwrap().iter();
    let names: Vec<_> = plugins.map(|one| ["name", "title", "from"].map(|key| one.get(key).and_then(Json::text).unwrap())).collect();
    let own = |name, title| [name, title, "leafpeek"];
    assert_eq!(
        names,
        [
            own("debugger", "Debugger"),
            own("market_analyzer", "Market Analyzer"),
            own("party_quester", "Party Quester"),
            own("progression_tracker", "Progression Tracker"),
            ["mine", "Another", "file"],
        ]
    );
    run.asked.store(true, Ordering::SeqCst);
    assert_eq!(run.ended.join().unwrap(), 0);
    let log = std::fs::read_to_string(folder.0.join("logs/core.log")).unwrap();
    assert!(!log.contains("mine cannot be used"), "{log}");
    assert!(log.contains("called_so cannot be used: its title is the name of LeafPeek or of a plugin that comes with it"), "{log}");
}
