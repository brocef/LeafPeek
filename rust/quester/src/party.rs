//! The party that a page hands Party Quester (docs/bundled-plugins.md, "Party Quester"): what its members hold, as a table with a total. Follows
//! `leafpeek/plugins/party_quester/party.py`.
//!
//! It comes from other players by way of whoever runs the page, so nothing in it is believed: what is not as it should be is passed over, and nothing here
//! fails for it. It lies in memory alone.

use std::collections::BTreeMap;

use plugin::{Part, Row, Table, TableRow};
use types::Json;

use crate::words::grouped;

pub const MOST: i64 = 9999;
/// How many members, and letters of a name and of a sentence of the page's.
const MEMBERS: usize = 4;
const NAME: usize = 20;
const NOTE: usize = 200;
/// How many numbers of one member are looked at.
const COUNTS: usize = 10;
/// Letters of a name on the game, as many as the game's own names have.
const SHORT: usize = 12;
/// Seconds that a party can last, and that a number can be old.
const LONGEST: i64 = 24 * 60 * 60;
/// Seconds up to which a number counts as new.
const CURRENT: f64 = 60.0;

/// How many of an item a member holds, by what their LeafPeek says.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Count {
    pub count: i64,
    /// Seconds.
    pub age: f64,
    pub typed: bool,
    pub at_least: bool,
}

/// By the item's ID.
pub type Counts = BTreeMap<i64, Count>;
/// The members' names, each with what they hold.
pub type Members = Vec<(String, Counts)>;

#[derive(Debug, Clone, PartialEq)]
struct Member {
    name: String,
    you: bool,
    counts: Counts,
}

/// What the page handed over last.
#[derive(Debug, Clone, PartialEq, Default)]
pub struct Handed {
    /// None without a party.
    members: Vec<Member>,
    /// What the page has to say of it, or nothing.
    pub note: String,
    /// When it was handed over.
    at: f64,
    /// When the party is over.
    until: f64,
}

impl Handed {
    pub fn read(data: &Json, now: f64) -> Self {
        let party = data.get("party");
        let of_party = |name| party.and_then(|party| party.get(name));
        let left = of_party("ends_in").and_then(|left| whole(left, LONGEST));
        let members = of_party("members").and_then(Json::list).filter(|_| left.is_some()).unwrap_or_default();
        let members: Vec<Member> = members.iter().take(MEMBERS).filter_map(member).collect();
        let lasts = left.filter(|_| !members.is_empty()).unwrap_or(0);
        Self { members, note: plain(data.get("note"), NOTE), at: now, until: now + lasts as f64 }
    }

    /// Each member's numbers as old as they are by now; none once the party is over. The player's own are those that LeafPeek has at this moment.
    pub fn counts(&self, now: f64, own: &Counts) -> Members {
        if now >= self.until {
            return Vec::new();
        }
        let old = (now - self.at).max(0.0);
        let aged = |counts: &Counts| counts.iter().map(|(item, count)| (*item, Count { age: count.age + old, ..*count })).collect();
        self.members.iter().map(|member| (member.name.clone(), if member.you { own.clone() } else { aged(&member.counts) })).collect()
    }
}

/// A whole number from 0 to `most`; None for anything else.
fn whole(value: &Json, most: i64) -> Option<i64> {
    value.whole().filter(|number| (0..=most).contains(number))
}

/// A text without line breaks and what nobody sees or what turns the direction of writing; nothing for what is no text.
fn plain(text: Option<&Json>, longest: usize) -> String {
    let seen = |letter: &char| python::is_shown(*letter);
    let shown: String = match text {
        Some(Json::Text(text)) => text.chars().take(4 * longest).filter(seen).collect(),
        // Nobody sees half a letter
        Some(Json::HalfLetter(text)) => text.iter().take(4 * longest).filter_map(|letter| char::from_u32(*letter)).filter(seen).collect(),
        _ => String::new(),
    };
    python::start(shown.trim(), longest).to_owned()
}

fn member(one: &Json) -> Option<Member> {
    let mut counts = Counts::new();
    for count in one.get("counts")?.list()?.iter().take(COUNTS) {
        let number = |name, most| whole(count.get(name)?, most);
        if let (Some(item), Some(held), Some(age)) = (number("item", 1 << 31), number("count", MOST), number("age", LONGEST)) {
            let typed = count.get("how").and_then(Json::text) == Some("typed");
            let at_least = count.get("at_least").and_then(Json::truth) != Some(false);
            counts.insert(item, Count { count: held, age: age as f64, typed, at_least });
        }
    }
    let name = plain(one.get("name"), NAME);
    Some(Member { name: if name.is_empty() { "?".to_owned() } else { name }, you: one.get("you").and_then(Json::truth) == Some(true), counts })
}

/// How long ago that was, in words.
pub fn ago(seconds: f64) -> String {
    if seconds < 1.0 {
        "just now".to_owned()
    } else if seconds < 60.0 {
        format!("{} s ago", seconds as i64)
    } else {
        format!("{} min ago", ((seconds - seconds % 60.0) / 60.0).round() as i64)
    }
}

fn said(count: Option<&Count>) -> String {
    let Some(count) = count else { return "no number yet".to_owned() };
    let number = format!("{}{}", if count.at_least { "at least " } else { "" }, grouped(count.count));
    if count.typed {
        format!("{number}, typed {}", ago(count.age))
    } else if count.age > CURRENT {
        format!("{number}, {}", ago(count.age))
    } else {
        number
    }
}

/// `Ann`, `Ann and Ben`, `Ann, Ben and Cem`.
fn listed(names: &[String]) -> String {
    match names {
        [first @ .., last] if !first.is_empty() => format!("{} and {last}", first.join(", ")),
        few => few.concat(),
    }
}

fn short(name: &str, narrow: bool) -> String {
    if narrow && python::count(name) > SHORT + 1 { format!("{}…", python::start(name, SHORT)) } else { name.to_owned() }
}

/// The sum, and all that speaks against it: a plain number only when every member has a new and certain one.
fn total(members: &Members, item: i64, narrow: bool) -> String {
    let known: Vec<&Count> = members.iter().filter_map(|(_, counts)| counts.get(&item)).collect();
    if known.is_empty() {
        return "no number yet".to_owned();
    }
    let sum = grouped(known.iter().map(|one| one.count).sum());
    let mut found = if known.iter().any(|one| one.at_least) { format!("at least {sum}") } else { sum };
    if known.iter().any(|one| one.age > CURRENT) {
        found += ", not all of it new";
    }
    let without: Vec<String> = members.iter().filter(|(_, counts)| !counts.contains_key(&item)).map(|(name, _)| short(name, narrow)).collect();
    if !without.is_empty() {
        found += &format!(", no number from {}", listed(&without));
    }
    found
}

/// Whether some of it can stand in two members' numbers, as after handing it over: when at least two of them have some.
pub fn can_count_twice(members: &Members, item: i64) -> bool {
    members.iter().filter(|(_, counts)| counts.get(&item).is_some_and(|count| count.count > 0)).count() > 1
}

/// The members with a column for each item (its ID and name), and below it a total of each but `no_total`. The totals are rows of text, since they can be
/// long, and a table cuts what does not fit. `narrow`, for the card on the game: a table for each item, and long names cut, so that there is room for the
/// numbers.
pub fn table<A>(members: &Members, items: &[(i64, &str)], no_total: i64, narrow: bool) -> Vec<Part<A>> {
    if members.is_empty() {
        return Vec::new();
    }
    let mut found: Vec<Part<A>> = Vec::new();
    for columns in items.chunks(if narrow { 1 } else { items.len().max(1) }) {
        let titles = std::iter::once("Member").chain(columns.iter().map(|(_, name)| *name)).map(str::to_owned).collect();
        let row = |(name, counts): &(String, Counts)| {
            let numbers = columns.iter().map(|(item, _)| said(counts.get(item)));
            TableRow::new(std::iter::once(short(name, narrow)).chain(numbers).map(Into::into).collect())
        };
        found.push(Table::new(titles, members.iter().map(row).collect()).into());
        for (item, name) in columns.iter().filter(|(item, _)| *item != no_total) {
            found.push(Row::text(format!("Total {name}: {}", total(members, *item, narrow))).wrap().into());
        }
    }
    found
}
