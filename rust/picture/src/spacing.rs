//! How far apart letters stand, worked out from the gaps seen between pairs of them. Python: `leafpeek/engine/spacing.py`.
//!
//! Each letter keeps some empty columns on its left (`before`) and on its right (`after`), and a space moves the next letter on by its width. A
//! picture shows only the sums: the `after` of one letter plus the `before` of the next, plus the space's width between two words. So all the gaps
//! seen are solved together.

use std::collections::{BTreeMap, BTreeSet};
use std::ops::Range;

/// The widths of the space that are tried. One of 0 would not move the pen, and reading would go round without end.
pub const SPACES: Range<i32> = 1..16;

/// One side of a letter. The order, `After` first, is that of Python's names for them.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
enum Side {
    After(String),
    Before(String),
}

/// Two neighbours, and the gap seen between them.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Edge {
    pub left: String,
    pub right: String,
    pub gap: i32,
    /// Whether a space is in the gap.
    pub space: bool,
}

/// Every letter's `before` and `after`. A side that no gap showed is 0.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Spacing {
    pub before: BTreeMap<String, i32>,
    pub after: BTreeMap<String, i32>,
    /// Which sides the gaps link to each other: a sum of two sides of one group is settled, and one across two groups means nothing.
    group: BTreeMap<Side, usize>,
}

impl Spacing {
    /// The gap between two letters inside a word, or None when the gaps seen do not settle it.
    pub fn gap(&self, left: &str, right: &str) -> Option<i32> {
        let group = self.group.get(&Side::After(left.to_owned()))?;
        (group == self.group.get(&Side::Before(right.to_owned()))?).then_some(self.after.get(left)? + self.before.get(right)?)
    }
}

/// The spacing for a space this wide, or None when none gives every gap. Within a group, all `before`s could be larger and all `after`s smaller by
/// the same amount; they are chosen so that the smallest `before` is 0.
pub fn solve(edges: &[Edge], width: i32) -> Option<Spacing> {
    let mut links: BTreeMap<Side, Vec<(Side, i32)>> = BTreeMap::new();
    for edge in edges {
        let total = if edge.space { edge.gap - width } else { edge.gap };
        let (after, before) = (Side::After(edge.left.clone()), Side::Before(edge.right.clone()));
        links.entry(after.clone()).or_default().push((before.clone(), total));
        links.entry(before).or_default().push((after, total));
    }
    let mut values: BTreeMap<Side, i32> = BTreeMap::new();
    let mut groups = BTreeMap::new();
    for (number, start) in links.keys().enumerate() {
        if values.contains_key(start) {
            continue;
        }
        values.insert(start.clone(), 0);
        let (mut group, mut todo) = (vec![start], vec![(start, 0)]);
        while let Some((side, value)) = todo.pop() {
            for (other, total) in links.get(side).into_iter().flatten() {
                match values.get(other) {
                    Some(known) if *known != total - value => return None,
                    Some(_) => {}
                    None => {
                        values.insert(other.clone(), total - value);
                        group.push(other);
                        todo.push((other, total - value));
                    }
                }
            }
        }
        let shift = group.iter().filter(|side| matches!(side, Side::Before(_))).filter_map(|side| values.get(*side)).min().copied().unwrap_or(0);
        for side in group {
            if let Some(value) = values.get_mut(side) {
                *value += if matches!(side, Side::Before(_)) { -shift } else { shift };
            }
            groups.insert(side.clone(), number);
        }
    }
    let letters: BTreeSet<&String> = values.keys().map(|(Side::After(letter) | Side::Before(letter))| letter).collect();
    let all = |side: fn(String) -> Side| letters.iter().map(|&letter| (letter.clone(), values.get(&side(letter.clone())).copied().unwrap_or(0))).collect();
    Some(Spacing { before: all(Side::Before), after: all(Side::After), group: groups })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn edge(pair: &str, gap: i32, space: bool) -> Edge {
        let (left, right) = pair.split_at(1);
        Edge { left: left.to_owned(), right: right.to_owned(), gap, space }
    }

    #[test]
    fn gaps_seen_settle_the_sides_and_other_gaps_with_them() {
        let edges = [edge("ab", 3, false), edge("ac", 1, false), edge("bc", 2, false), edge("bb", 7, true)];
        let solved = solve(&edges, 3);
        let gap = |left, right| solved.as_ref().and_then(|spacing| spacing.gap(left, right));
        assert_eq!((gap("a", "b"), gap("b", "c"), gap("b", "b")), (Some(3), Some(2), Some(4)));
        // Nothing was seen before an "a", nor after a "c".
        assert_eq!((gap("b", "a"), gap("c", "b")), (None, None));
        assert_eq!(solved.as_ref().and_then(|spacing| Some((*spacing.before.get("c")?, *spacing.before.get("b")?, *spacing.after.get("a")?))), Some((0, 2, 1)));
        // With another width of the space the gaps contradict each other.
        assert_eq!(solve(&edges, 4), None);
    }

    #[test]
    fn sides_that_no_gap_links_say_nothing_about_each_other() {
        let solved = solve(&[edge("ab", 3, false), edge("cd", 1, false)], 3);
        assert_eq!(solved.map(|spacing| (spacing.gap("a", "b"), spacing.gap("a", "d"))), Some((Some(3), None)));
    }
}
