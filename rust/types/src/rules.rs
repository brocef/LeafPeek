//! How changes of values are accepted, and which reasons a reader may give: the parts of `leafpeek/extend.py` that readers declare and the engine
//! asks. Panels and readers themselves are in the package `reader`.
//!
//! Python also checks, when an extension is made, that its names are texts and its words plain (`Extension.__post_init__`, `Reasons.__post_init__`).
//! Here a wrong one does not compile, or a test over a list finds it (`Reasons::fault`). The engine in Rust asks no `Reasons` while it runs, where Python leaves out
//! what was not declared: a part, a code and a fact are words of the program itself by their type, so no text of the game can stand there. LeafPeek's own readers
//! say in Rust only what `REASONS` in their Python files declares; a reader written later has to keep to that by itself.

use crate::{Fact, Unread, Value, Values};

/// What a later reading says of a change that was held back.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Resolved {
    Confirm,
    /// The old value is read again.
    Back,
    Undecided,
}

/// Confirms a held change that is read again, and drops it when the old value is. Follows `leafpeek.extend.same_or_back`.
pub fn same_or_back<T: PartialEq + ?Sized>(old: &T, held: &T, later: &T) -> Resolved {
    if later == held {
        Resolved::Confirm
    } else if later == old {
        Resolved::Back
    } else {
        Resolved::Undecided
    }
}

/// How changes of one value are accepted. Follows `leafpeek.extend.ValueDefinition`. A value without a definition is accepted at once.
#[derive(Debug, Clone, Copy)]
pub struct ValueDefinition {
    pub name: &'static str,
    /// It tells characters apart. Only the first value marked so counts.
    pub identity: bool,
    /// It changes many times a minute.
    pub frequent: bool,
    /// Its changes are events; otherwise only helpers and snapshots see it.
    pub announced: bool,
    /// Whether a change must wait for a later reading: from the old value to the new one.
    pub is_unusual: fn(&Value, &Value) -> bool,
    /// From the old value, the held one and the later one.
    pub resolve: fn(&Value, &Value, &Value) -> Resolved,
}

impl ValueDefinition {
    /// One whose changes are accepted at once and told.
    pub const fn new(name: &'static str) -> Self {
        Self { name, identity: false, frequent: false, announced: true, is_unusual: |_, _| false, resolve: |old, held, later| same_or_back(old, held, later) }
    }

    /// One whose changes are no events: only helpers and snapshots see it.
    pub const fn quiet(name: &'static str) -> Self {
        Self { announced: false, ..Self::new(name) }
    }
}

/// Values from one picture that must agree, and that are accepted together. When they do not agree, none of them is taken. Follows
/// `leafpeek.extend.GroupCheck`.
pub trait GroupCheck: Sync {
    fn values(&self) -> &'static [&'static str];

    /// They change many times a minute.
    fn frequent(&self) -> bool {
        false
    }

    /// Asked only when every value was read.
    fn agrees(&self, values: &Values) -> bool;

    fn is_unusual(&self, _old: &Values, _new: &Values) -> bool {
        false
    }

    fn resolve(&self, old: &Values, held: &Values, later: &Values) -> Resolved {
        same_or_back(old, held, later)
    }

    /// All the values, worked out from the accepted ones and those that were read, when some were not. None when that is not certain enough. `old` is
    /// None when nothing of the group is accepted yet. A value in the answer may be None when it is not known; the snapshot then leaves it out.
    fn complete(&self, _old: Option<&Values>, _read: &Values) -> Option<Values> {
        None
    }

    /// Whether this may be a different character. A value not read in this picture is None in `new`.
    fn identity_signal(&self, _old: &Values, _new: &Values) -> bool {
        false
    }

    /// Whether this looks like the same character, or None when the values do not tell. A value not read in this picture is None in `new`.
    fn continuity(&self, _old: &Values, _new: &Values) -> Option<bool> {
        None
    }
}

/// What the panels and readers of an extension may say of a part that they could not read. Follows `leafpeek.extend.Reasons`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Reasons {
    /// Each part, with its codes.
    pub parts: &'static [(&'static str, &'static [&'static str])],
    /// Each fact, with the words that it can be; None for a whole number.
    pub facts: &'static [(&'static str, Option<&'static [&'static str]>)],
}

impl Reasons {
    /// Whether everything that this says was declared.
    pub fn allow(&self, one: &Unread) -> bool {
        let codes = self.parts.iter().find(|(part, _)| *part == one.part).map_or(&[][..], |(_, codes)| codes);
        codes.contains(&one.code)
            && one.facts.iter().all(|(name, fact)| {
                let declared = self.facts.iter().find(|(own, _)| own == name).map(|(_, words)| words);
                match (declared, fact) {
                    (Some(None), Fact::Whole(_)) => true,
                    (Some(Some(words)), Fact::Word(word)) => words.contains(word),
                    _ => false,
                }
            })
    }

    /// The first part, code or fact that is no word of small letters, digits and _, beginning with a letter and of at most 40 letters; or a fact with
    /// an empty word. For a test: Python refuses such a list when it is made.
    pub fn fault(&self) -> Option<&'static str> {
        let plain = |word: &str| {
            word.len() <= 40 && word.starts_with(|first: char| first.is_ascii_lowercase()) && word.bytes().all(|letter| matches!(letter, b'a'..=b'z' | b'0'..=b'9' | b'_'))
        };
        let words = self.parts.iter().flat_map(|(part, codes)| [&[*part], *codes].concat()).chain(self.facts.iter().map(|(name, _)| *name));
        let empty = self.facts.iter().find(|(_, words)| words.is_some_and(|words| words.contains(&""))).map(|(name, _)| *name);
        words.into_iter().find(|word| !plain(word)).or(empty)
    }
}

#[cfg(test)]
mod tests {
    use super::Reasons;
    use crate::{Fact, Unread};

    /// `test_the_reasons_of_an_extension` in Python asks the same.
    #[test]
    fn only_what_was_declared_is_allowed() {
        let reasons = Reasons { parts: &[("stat", &["value_unread"]), ("row", &[])], facts: &[("line", None), ("stat", Some(&["STR", "DEX"]))] };
        let one = |part, code, facts: &[(&'static str, Fact)]| reasons.allow(&Unread { part, code, facts: facts.to_vec(), place: None });
        assert!(one("stat", "value_unread", &[("line", Fact::Whole(4)), ("stat", Fact::Word("STR"))]));
        assert!(!one("row", "value_unread", &[]));
        assert!(!one("name", "value_unread", &[]));
        assert!(!one("stat", "value_unread", &[("line", Fact::Word("STR"))]));
        assert!(!one("stat", "value_unread", &[("stat", Fact::Word("LUK"))]));
        assert!(!one("stat", "value_unread", &[("stat", Fact::Whole(4))]));
        assert!(!one("stat", "value_unread", &[("other", Fact::Whole(4))]));
        assert_eq!(reasons.fault(), None);
        const LONGEST: &str = "a234567890123456789012345678901234567890";
        const TOO_LONG: &str = "a2345678901234567890123456789012345678901";
        assert_eq!(Reasons { parts: &[(LONGEST, &["b_2"])], facts: &[] }.fault(), None);
        for wrong in [TOO_LONG, "2a", "a b", "aB", "_a", ""] {
            let parts: [(&'static str, &'static [&'static str]); 1] = [(wrong, &[])];
            assert_eq!(Reasons { parts: Box::leak(Box::new(parts)), facts: &[] }.fault(), Some(wrong));
        }
        assert_eq!(Reasons { parts: &[("stat", &["Value"])], facts: &[] }.fault(), Some("Value"));
        assert_eq!(Reasons { parts: &[], facts: &[("stat", Some(&[""]))] }.fault(), Some("stat"));
    }
}
