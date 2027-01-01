//! LeafPeek's own plugins say what they use. Follows `test_the_plugins_of_leafpeek_name_what_they_use` in `tests/test_needed.py`. That no number of the Progression Tracker becomes wrong because
//! something else is turned on and off, or the Tracker itself, is held by `tests/browser/progression-tracker-in-a-page.test.mjs`.

use std::collections::BTreeSet;
use std::path::Path;
use std::sync::Arc;

use files::Disk;
use host::given::{CoreLog, Line, Log};
use host::plugins::{Manifest, find};

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

fn manifests(folder: &str) -> Vec<Manifest> {
    let nobody: Log = Arc::new(Nobody);
    if folder == "plugins" {
        return crate::process::own_manifests(&nobody);
    }
    let found = find(&Disk, &[Path::new(env!("CARGO_MANIFEST_DIR")).join("../../leafpeek").join(folder)], Path::new("python"), &nobody);
    found.into_iter().map(|one| Manifest { own: true, ..one }).collect()
}

#[test]
fn the_plugins_of_leafpeek_name_what_they_use() {
    let not_always = BTreeSet::from(["gain_messages", "shop", "player_shop", "inventory", "descriptions", "to_sell", "dragged_item", "character_info"]);
    let uses = |folder: &str| -> Vec<(String, Option<BTreeSet<String>>)> {
        let of = |one: Manifest| (one.name, one.reads.map(|reads| reads.into_iter().filter(|panel| not_always.contains(panel.as_str())).collect()));
        manifests(folder).into_iter().map(of).collect()
    };
    let named = |name: &str, panels: &[&str]| (name.to_owned(), Some(panels.iter().map(|panel| (*panel).to_owned()).collect()));
    let mut found = uses("plugins");
    found.sort();
    assert_eq!(
        found,
        [
            named("debugger", &["gain_messages", "shop", "player_shop", "inventory", "descriptions", "to_sell", "dragged_item", "character_info"]),
            named("market_analyzer", &["player_shop", "descriptions", "to_sell", "dragged_item", "character_info"]),
            named("party_quester", &["inventory", "shop", "descriptions"]),
            named("progression_tracker", &["gain_messages", "inventory", "shop", "descriptions"]),
        ]
    );
    assert_eq!(uses("devtools"), [named("development", &[])]);
}
