//! What a run recorded and counted, as numbers: the events that something is made from, the sessions, and the visits to shops. Two runs are held against each other.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use market::db::Db;
use types::{Event, Json};

/// The events that sessions, visits and recordings are made from (`docs/plugins.md`). Changed values are not among them: which of them a look meets depends on
/// when it comes.
pub const KINDS: [&str; 18] = [
    "level_up",
    "died",
    "death_updated",
    "revived",
    "stint_started",
    "stint_ended",
    "identity_check_started",
    "identity_check_ended",
    "game_window_found",
    "game_window_lost",
    "capture_paused",
    "problem",
    "new_item",
    "whereabouts_changed",
    "exp_received",
    "item_not_in_table",
    "mesos_gained",
    "item_gained",
];

/// The Progression Tracker's list of ended sessions, and those that it moved when they were full: `sessions-1.jsonl` and so on.
fn lists_of_sessions(folder: &Path) -> Vec<PathBuf> {
    let is_one = |name: &str| {
        name.strip_prefix("sessions")
            .and_then(|rest| rest.strip_suffix(".jsonl"))
            .is_some_and(|number| number.is_empty() || number.strip_prefix('-').is_some_and(|number| !number.is_empty() && number.bytes().all(|digit| digit.is_ascii_digit())))
    };
    let entries = std::fs::read_dir(folder).into_iter().flatten().flatten();
    entries.filter(|entry| entry.file_name().to_str().is_some_and(is_one)).map(|entry| entry.path()).collect()
}

/// How many of each there are, by a name of LeafPeek's own.
#[derive(Debug, Default, Clone, PartialEq, Eq)]
pub struct Counted(BTreeMap<String, i64>);

impl Counted {
    fn add(&mut self, what: &str, many: i64) {
        *self.0.entry(what.to_owned()).or_default() += many;
    }

    pub fn events(&mut self, events: &[Event]) {
        events.iter().for_each(|event| self.add(&format!("event {}", event.kind), 1));
    }

    /// What the plugins and LeafPeek itself wrote into the run's folder.
    pub fn folder(&mut self, folder: &Path) -> Result<(), String> {
        for list in lists_of_sessions(&folder.join("plugin-data/progression_tracker")) {
            let unread = "the run's sessions cannot be read";
            for line in std::fs::read_to_string(list).map_err(|_| unread.to_owned())?.lines() {
                self.session(&Json::parse(line).map_err(|_| unread.to_owned())?);
            }
        }
        let market = folder.join("plugin-data/market_analyzer/scans.sqlite3");
        if market.is_file() {
            let wrong = |_| "the run's visits cannot be read".to_owned();
            let db = Db::open(&market, 1000).map_err(wrong)?;
            for (table, what) in [("visits", "shop visits"), ("listings", "rows seen in shops"), ("sales", "sales seen in shops")] {
                let count = db.rows(&format!("select count(*) from {table}"), &[], |line| line.whole(0)).map_err(wrong)?;
                self.add(what, count.first().copied().unwrap_or_default());
            }
        }
        let recordings = std::fs::read_dir(folder.join("recordings")).map_or(0, Iterator::count);
        self.add("recordings made by itself", i64::try_from(recordings).unwrap_or(i64::MAX));
        Ok(())
    }

    fn session(&mut self, session: &Json) {
        self.add("sessions", 1);
        for (name, what) in [("exp", "the sessions' EXP"), ("exp_lost", "the sessions' lost EXP"), ("mesos", "the sessions' mesos")] {
            self.add(what, session.get(name).and_then(Json::whole).unwrap_or_default());
        }
        let items = session.get("items").and_then(Json::list).unwrap_or_default();
        self.add("the sessions' items", items.iter().filter_map(|item| item.get("count")?.whole()).sum());
    }
}

/// Both side by side: what is equal in one line, and each difference in one of its own.
pub fn compared(live: &Counted, leisure: &Counted) -> String {
    let of = |counted: &Counted, name: &str| counted.0.get(name).copied().unwrap_or_default();
    let names: std::collections::BTreeSet<&String> = live.0.keys().chain(leisure.0.keys()).collect();
    let (same, other): (Vec<&String>, Vec<&String>) = names.into_iter().partition(|name| of(live, name) == of(leisure, name));
    let same: Vec<String> = same.into_iter().map(|name| (name, of(live, name))).filter(|(_, many)| *many != 0).map(|(name, many)| format!("{name} {many}")).collect();
    let mut lines = vec![format!("  The same in both: {}", if same.is_empty() { "nothing was counted".to_owned() } else { same.join(", ") })];
    if other.is_empty() {
        lines.push("  Nothing differs.".to_owned());
    }
    lines.extend(other.into_iter().map(|name| format!("  DIFFERS: {name} {}, and {} at leisure", of(live, name), of(leisure, name))));
    lines.join("\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn counted(all: &[(&str, i64)]) -> Counted {
        let mut counted = Counted::default();
        all.iter().for_each(|(what, many)| counted.add(what, *many));
        counted
    }

    #[test]
    fn each_difference_is_told_also_of_what_one_run_has_not() {
        let (live, leisure) = (counted(&[("a", 2), ("b", 3), ("only live", 1), ("zero", 0)]), counted(&[("a", 2), ("b", 4), ("only slow", 5)]));
        let told = compared(&live, &leisure);
        assert_eq!(told.lines().next(), Some("  The same in both: a 2"));
        for line in ["DIFFERS: b 3, and 4 at", "DIFFERS: only live 1, and 0 at", "DIFFERS: only slow 0, and 5 at"] {
            assert!(told.contains(line), "{told}");
        }
        assert!(compared(&live, &live).ends_with("Nothing differs."));
    }

    #[test]
    fn a_session_is_counted_without_its_names() -> Result<(), String> {
        let mut counted = Counted::default();
        let session = r#"{"started": "x", "exp": 12, "exp_lost": 3, "mesos": 40, "items": [{"name": "Red Potion", "count": 2}, {"name": "Blue Potion", "count": 5}]}"#;
        counted.session(&Json::parse(session)?);
        counted.session(&Json::parse(session)?);
        let told = compared(&counted, &counted);
        assert!(told.contains("sessions 2") && told.contains("items 14") && told.contains("EXP 24") && told.contains("mesos 80"), "{told}");
        assert!(!told.contains("Potion"));
        Ok(())
    }

    #[test]
    fn the_lists_that_were_full_count_too_and_nothing_else_does() -> Result<(), String> {
        let folder = super::super::Folder::new(super::super::Print(std::sync::Arc::new(|_| ())))?;
        for name in ["sessions.jsonl", "sessions-1.jsonl", "sessions-12.jsonl", "sessions-.jsonl", "sessions-1a.jsonl", "sessions-old.jsonl", "sessions.jsonl.new", "current.json"]
        {
            std::fs::write(folder.0.join(name), "").map_err(|why| why.to_string())?;
        }
        let mut names: Vec<String> = lists_of_sessions(&folder.0).iter().filter_map(|list| Some(list.file_name()?.to_str()?.to_owned())).collect();
        names.sort();
        assert_eq!(names, ["sessions-1.jsonl", "sessions-12.jsonl", "sessions.jsonl"]);
        assert!(lists_of_sessions(&folder.0.join("none")).is_empty());
        Ok(())
    }
}
