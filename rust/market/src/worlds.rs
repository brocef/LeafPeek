//! Which of the game's worlds a visit counts for. Each world has its own market, and a player cannot buy in another one. Follows
//! `leafpeek/plugins/market_analyzer/worlds.py`.
//!
//! A visit can lack its world: all those from before LeafPeek read it do, and those of a day on which LeafPeek was started after the game. Such a visit
//! counts for the only world in which its seller was ever seen. Where the seller was seen in none, or in two, it stays unknown.

use std::collections::{BTreeMap, BTreeSet};

/// The world a visit counts for: its own, `server`, or else the only one of those in which its seller is `known`. None: nobody knows.
pub fn counts_for<'a>(server: Option<&'a str>, known: &'a BTreeSet<String>) -> Option<&'a str> {
    match server {
        None if known.len() == 1 => known.first().map(String::as_str),
        _ => server,
    }
}

/// In which worlds each seller was seen, from the visits that have one.
#[derive(Debug, Clone, Default)]
pub struct Worlds {
    known: BTreeMap<String, BTreeSet<String>>,
    last: i64,
    /// The world of the last visit that has one, by its number.
    pub newest: Option<String>,
    /// All worlds that a visit has.
    pub every: BTreeSet<String>,
}

impl Worlds {
    /// `visits`: each seller with a world, and the number of a visit of theirs in it, the last one at least.
    pub fn new(visits: impl IntoIterator<Item = (String, String, i64)>) -> Self {
        let mut worlds = Self::default();
        for (seller, server, number) in visits {
            worlds.add(&seller, &server, number);
        }
        worlds
    }

    pub fn add(&mut self, seller: &str, server: &str, number: i64) {
        self.known.entry(seller.to_owned()).or_default().insert(server.to_owned());
        self.every.insert(server.to_owned());
        if number >= self.last {
            self.last = number;
            self.newest = Some(server.to_owned());
        }
    }

    pub fn of(&self, seller: &str) -> BTreeSet<String> {
        self.known.get(seller).cloned().unwrap_or_default()
    }

    /// Whether a visit counts for the prices of a world: it does too where its seller was never seen in a known one. No `world`: every visit does.
    pub fn within(&self, world: Option<&str>, seller: &str, server: Option<&str>) -> bool {
        let Some(world) = world else { return true };
        let none = BTreeSet::new();
        let known = self.known.get(seller).unwrap_or(&none);
        counts_for(server, known) == Some(world) || (server.is_none() && known.is_empty())
    }
}
