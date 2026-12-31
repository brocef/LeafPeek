//! Price groups of equipment: which pieces of one name are alike enough that the price of one says something of the other's. A group is the item, the total of
//! each of its primary stats, and the enhancements left; however a piece came to its totals, it is in the same one. Only a piece whose stats were read under the
//! mouse has a group (`checks::Check`), and nothing of it is stored: a changed list regroups everything already read. Follows
//! `leafpeek/plugins/market_analyzer/groups.py`.

use std::cmp::Reverse;

use reader::tables::equipment::{self, Equipment};

use crate::checks::Check;

const ALL_ARMOR: &[&str] = &["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage"];
const WEAPON: &[&str] = &["Weapon Attack"];
const MAGIC: &[&str] = &["Magic Attack"];

/// The primary stats by the Type a description shows: the owner's list, as they gave it on 2026-12-22, with both attacks for gloves since their decision of 2026-12-31.
/// The enhancements left are primary for every kind, and every other stat is secondary: it is kept with the check, and changes no price. Each kind has a line, so that
/// a stat can be added to one of them alone.
const PRIMARY: [(&str, &[&str]); 23] = [
    ("Hat", &["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Accuracy"]),
    ("Earrings", ALL_ARMOR),
    ("Top", ALL_ARMOR),
    ("Outfit", ALL_ARMOR),
    ("Bottom", ALL_ARMOR),
    ("Shoes", &["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Speed", "Jump"]),
    // The attacks first: "4 attack, crit 1" is clearer than "crit 1, 4 attack"
    ("Gloves", &["Weapon Attack", "Magic Attack", "STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage"]),
    ("Shield", &["STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage", "Weapon Def.", "Accuracy"]),
    ("Cape", ALL_ARMOR),
    ("One-handed Sword", WEAPON),
    ("One-handed Axe", WEAPON),
    ("One-handed Blunt Weapon", WEAPON),
    ("Dagger", WEAPON),
    ("Wand", MAGIC),
    ("Staff", MAGIC),
    ("Two-handed Sword", WEAPON),
    ("Two-handed Axe", WEAPON),
    ("Two-handed Blunt Weapon", WEAPON),
    ("Spear", WEAPON),
    ("Polearm", WEAPON),
    ("Bow", WEAPON),
    ("Crossbow", WEAPON),
    ("Claw", WEAPON),
];

pub const CLEAN_AVERAGE: &str = "clean, average";
/// Description lines that the equipment table leaves out on purpose, as the game names them: a bow's "Knockback Chance: 20%". No scroll changes them, so
/// `misfit` and the verdict skip them when nothing was added; with something added they still don't match.
pub const LEFT_OUT: [&str; 1] = ["Knockback Chance"];

/// The Type that a description shows of a kind; empty for one that has none.
pub fn type_name(kind: u32) -> &'static str {
    equipment::TYPE_KINDS.iter().rev().find(|(_, its)| *its == kind).map_or("", |(name, _)| name)
}

/// How far a clean item's stat can differ from its standard, by the assumed drop rule.
pub fn variation(standard: i64) -> i64 {
    if standard > 0 { ((standard + 9) / 10).min(5) } else { 0 }
}

fn standard_of(record: &Equipment, stat: &str) -> i64 {
    record.stats.iter().find(|(name, _)| *name == stat).map_or(0, |(_, standard)| *standard)
}

/// Why a description's numbers, its stats as (name, total, added) and its remaining slots, cannot be this piece of equipment's; None when they can. Each stat
/// less what was added is the standard one, and a standard stat may be missing only when a clean one's can have fallen to 0, as `variation` assumes.
pub fn misfit(record: &Equipment, stats: &[(String, i64, i64)], left: i64) -> Option<String> {
    let counts = |(stat, _, added): &&(String, i64, i64)| *added != 0 || !LEFT_OUT.contains(&stat.as_str());
    // A name that stands there twice counts as it was read last, in the first one's place
    let last = |stat: &str| stats.iter().filter(counts).rfind(|(name, ..)| name == stat).map(|(_, total, added)| total - added);
    for (stat, ..) in stats.iter().filter(counts) {
        if last(stat) != Some(standard_of(record, stat)) {
            return Some(format!("{stat} is not the item's"));
        }
    }
    for (stat, standard) in record.stats {
        if last(stat).is_none() && variation(*standard) < *standard {
            return Some(format!("{stat} is missing"));
        }
    }
    record.slots.is_some_and(|slots| left > slots).then(|| "more slots than the item has".to_owned())
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct Group {
    pub name: String,
    /// The first three digits of the item's ID: Blue Moon is a top and an earring.
    pub kind: u32,
    /// Each primary stat and its total, in the list's order; 0 where the piece does not have it.
    pub totals: Vec<(&'static str, i64)>,
    /// The enhancements left.
    pub left: i64,
}

/// The one piece that all of these are, or None when there is none or they differ in what a price depends on.
fn one(mut pieces: impl Iterator<Item = &'static Equipment>) -> Option<&'static Equipment> {
    let first = pieces.next()?;
    pieces.all(|other| first.same_build(other)).then_some(first)
}

/// The piece of equipment that a check was read of, by its gender, Type and numbers. None when they fit none, or two that differ.
pub fn record(name: &str, check: &Check) -> Option<&'static Equipment> {
    let kind = equipment::kind_of_type(check.type_shown.as_deref());
    one(equipment::of(name, check.gender.as_deref(), kind).filter(|piece| misfit(piece, &check.stats, check.slots).is_none()))
}

/// None for a kind without a line, or all its pieces would be alike.
fn group(piece: &Equipment, totals: impl Fn(&str) -> i64, left: i64) -> Option<Group> {
    let shown = type_name(piece.kind());
    let (_, primary) = PRIMARY.iter().find(|(name, _)| *name == shown)?;
    Some(Group { name: piece.name.to_owned(), kind: piece.kind(), totals: primary.iter().map(|stat| (*stat, totals(stat))).collect(), left })
}

/// The group of a piece that was read. A stat that its description does not show is 0: the reader gives numbers only when every line was read.
pub fn group_of(name: &str, check: &Check) -> Option<Group> {
    let shown = |stat: &str| check.stats.iter().rfind(|(name, ..)| name == stat).map_or(0, |(_, total, _)| *total);
    group(record(name, check)?, shown, check.slots)
}

fn standard(name: &str, kind: Option<u32>) -> Option<&'static Equipment> {
    one(equipment::of(name, None, kind))
}

/// The group of an item's clean, average piece: every primary stat is the standard one and every enhancement is left. None when nobody knows how many a clean
/// one has, and for a name of pieces that differ, unless `kind` says which.
pub fn average(name: &str, kind: Option<u32>) -> Option<Group> {
    let piece = standard(name, kind)?;
    group(piece, |stat| standard_of(piece, stat), piece.slots?)
}

pub fn is_average(group: &Group) -> bool {
    average(&group.name, Some(group.kind)).as_ref() == Some(group)
}

/// The primary stats that a piece of this group has, or that a standard one has, with whether the total is another than that one's. Follows `_shown`.
fn shown(group: &Group) -> Vec<(&'static str, i64, bool)> {
    let piece = standard(&group.name, Some(group.kind));
    let of = |stat: &str| piece.map_or(0, |piece| standard_of(piece, stat));
    group.totals.iter().filter(|(stat, total)| *total != 0 || of(stat) != 0).map(|(stat, total)| (*stat, *total, *total != of(stat))).collect()
}

/// A stat beside a row on the game, where there is little room. An attack is said after its number, as players say it: "71 attack".
fn stat_words(stat: &str, total: i64) -> String {
    let short = match stat {
        "Weapon Attack" => return format!("{total} attack"),
        "Magic Attack" => return format!("{total} magic"),
        "Critical Rate" => "crit",
        "Critical Damage" => "crit dmg",
        "Weapon Def." => "def",
        "Accuracy" => "acc",
        "Speed" => "speed",
        "Jump" => "jump",
        stat => stat,
    };
    format!("{short} {total}")
}

fn words(stats: &[(&'static str, i64, bool)], left: i64) -> String {
    let mut found: Vec<String> = stats.iter().map(|(stat, total, _)| stat_words(stat, *total)).collect();
    found.push(format!("{left} left"));
    found.join(", ")
}

/// What a group is called beside a row: "clean, average", or its primary totals and what is left, as the owner says it: "71 attack, 0 left". One without any
/// primary total, as a standard one of its item has none, is "average, 0 left": "0 left" alone would read as the shop's stock.
pub fn named(group: &Group) -> String {
    let stats = shown(group);
    if is_average(group) {
        CLEAN_AVERAGE.to_owned()
    } else if stats.is_empty() {
        format!("average, {} left", group.left)
    } else {
        words(&stats, group.left)
    }
}

/// The same where there is less room, with only the totals that are not the standard ones, if there are any. So no two groups of an item have the same words.
pub fn short(group: &Group) -> String {
    let others: Vec<_> = shown(group).into_iter().filter(|(_, _, other)| *other).collect();
    if others.is_empty() { named(group) } else { words(&others, group.left) }
}

/// Every primary total in full words, for the web page: "DEX 5, Accuracy 5, 7 enhancements left".
pub fn full(group: &Group) -> String {
    let mut found: Vec<String> = shown(group).iter().map(|(stat, total, _)| format!("{stat} {total}")).collect();
    found.push(format!("{} enhancement{} left", group.left, if group.left == 1 { "" } else { "s" }));
    found.join(", ")
}

/// Sorts an item's groups: the clean, average one, then those with the most enhancements left, then by each total. So neighbours stand beside each other.
pub fn order(group: &Group) -> (bool, Reverse<i64>, u32, Vec<i64>) {
    (!is_average(group), Reverse(group.left), group.kind, group.totals.iter().map(|(_, total)| *total).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Work Gloves with these stats, each with its total and what was added, and so many enhancements left.
    fn gloves(added: &[(&str, i64)], left: i64) -> Option<Group> {
        let mut stats = vec![("Weapon Def.".to_owned(), 6, 0), ("Critical Rate".to_owned(), 1, 0)];
        for (name, more) in added {
            match stats.iter_mut().find(|(stat, ..)| stat == name) {
                Some((_, total, of_it)) => (*total, *of_it) = (*total + more, *more),
                None => stats.push(((*name).to_owned(), *more, *more)),
            }
        }
        let check = Check {
            name: "Work Gloves".to_owned(),
            id: None,
            price: 0,
            per_bundle: 1,
            stats,
            slots: left,
            improved: None,
            gender: None,
            type_shown: Some("Gloves".to_owned()),
            read: 0.0,
            sold: false,
            ended: None,
            spot: None,
            sold_here: false,
        };
        group_of("Work Gloves", &check)
    }

    #[test]
    fn gloves_that_differ_in_one_attack_alone_are_in_two_groups() {
        for attack in ["Weapon Attack", "Magic Attack"] {
            let groups = [gloves(&[], 0), gloves(&[(attack, 8)], 0), gloves(&[(attack, 10)], 0)];
            assert!(groups.iter().all(Option::is_some), "{attack}");
            let [none, eight, ten] = groups;
            assert!(none != eight && eight != ten && none != ten, "{attack}");
        }
        assert_ne!(gloves(&[("Weapon Attack", 10)], 0), gloves(&[("Magic Attack", 10)], 0));
    }

    #[test]
    fn gloves_alike_in_all_that_counts_share_a_group() {
        let one = gloves(&[("Weapon Attack", 4)], 1);
        assert!(one.is_some());
        assert_eq!(one, gloves(&[("Weapon Attack", 4), ("Accuracy", 2)], 1));
        assert_eq!(one, gloves(&[("Weapon Def.", 3), ("Weapon Attack", 4)], 1));
        assert_ne!(one, gloves(&[("Weapon Attack", 4)], 0));
    }

    #[test]
    fn the_attack_of_gloves_stands_first_in_their_words() {
        let said = |added, left| gloves(added, left).map(|group| [named(&group), short(&group), full(&group)]);
        let words = |words: [&str; 3]| Some(words.map(str::to_owned));
        assert_eq!(said(&[("Weapon Attack", 10)], 0), words(["10 attack, crit 1, 0 left", "10 attack, 0 left", "Weapon Attack 10, Critical Rate 1, 0 enhancements left"]));
        assert_eq!(said(&[("Magic Attack", 6)], 2), words(["6 magic, crit 1, 2 left", "6 magic, 2 left", "Magic Attack 6, Critical Rate 1, 2 enhancements left"]));
        assert_eq!(said(&[], 5), words([CLEAN_AVERAGE, CLEAN_AVERAGE, "Critical Rate 1, 5 enhancements left"]));
    }

    /// So `clean, average` gloves are the same piece as before both attacks counted.
    #[test]
    fn no_gloves_have_an_attack_of_their_own() {
        let gloves: Vec<_> = equipment::every().iter().filter(|piece| type_name(piece.kind()) == "Gloves").collect();
        assert!(!gloves.is_empty());
        for piece in gloves {
            assert!(standard_of(piece, "Weapon Attack") == 0 && standard_of(piece, "Magic Attack") == 0, "{}", piece.name);
        }
    }
}
