//! Texts by which a player knows whose something is: a plugin's title, its short title, and what its groups are for. A letter that nobody sees, or one that turns
//! the writing direction, could make such a text name nobody, or read as another one.

use python::{case_folded, is_shown, is_space};

/// Letters that Python's table calls shown and that leave nothing on the screen: blanks among other letters, and signs that only choose another form of the letter before.
const LEAVE_NOTHING: [(char, char); 11] = [
    ('\u{34f}', '\u{34f}'),
    ('\u{115f}', '\u{1160}'),
    ('\u{17b4}', '\u{17b5}'),
    ('\u{180b}', '\u{180d}'),
    ('\u{180f}', '\u{180f}'),
    ('\u{2800}', '\u{2800}'),
    ('\u{3164}', '\u{3164}'),
    ('\u{fe00}', '\u{fe0f}'),
    ('\u{ffa0}', '\u{ffa0}'),
    ('\u{1d159}', '\u{1d159}'),
    ('\u{e0100}', '\u{e01ef}'),
];

fn is_seen(letter: char) -> bool {
    is_shown(letter) && !is_space(letter) && !LEAVE_NOTHING.iter().any(|&(first, last)| (first..=last).contains(&letter))
}

/// Whether a text can be a plugin's title or short title: something of it is seen, and it has no line break and no sign that steers the writing. How long it may be
/// is said elsewhere.
pub fn is_title(text: &str) -> bool {
    text.chars().all(is_shown) && text.chars().any(is_seen)
}

/// Whether a sentence has a sign in it that steers the writing. A space of any kind and a line break are none: a sentence is drawn word by word.
pub fn steers(text: &str) -> bool {
    text.chars().any(|letter| !is_shown(letter) && !is_space(letter))
}

/// Whether two titles read the same but for capitals, spaces, and letters that nobody sees. Different letters that look alike are not found.
pub fn same_title(one: &str, other: &str) -> bool {
    let plain = |title: &str| case_folded(&title.chars().filter(|&letter| is_seen(letter)).collect::<String>());
    plain(one) == plain(other)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_title_is_seen_and_steers_nothing() {
        for good in ["Kill Counter", "7", "Zähler", "数える", "עוזר", "Leaf ❤\u{fe0f}"] {
            assert!(is_title(good), "{good:?}");
        }
        for wrong in
            ["", " ", "\u{3164}", "\u{2800} ", "\u{fe0f}", "a\nb", "a\tb", "a\u{a0}b", "a\u{200b}b", "\u{202e}kaePfaeL", "a\u{2066}b", "\u{feff}a", "a\u{2028}b", "\u{7f}a"]
        {
            assert!(!is_title(wrong), "{wrong:?}");
        }
    }

    #[test]
    fn a_sentence_may_have_spaces_of_any_kind() {
        assert!(!steers("the prices\u{a0}of a shop\nand more"));
        assert!(steers("the \u{202e}prices") && steers("the\u{200b}prices"));
    }

    #[test]
    fn the_same_title_is_found_through_capitals_spaces_and_letters_nobody_sees() {
        for same in ["LeafPeek", "leaf peek", "LEAFPEEK ", "Leaf\u{3164}Peek", "Leaf\u{200b}Peek", "LeafPeek\u{fe0f}"] {
            assert!(same_title(same, "LeafPeek"), "{same:?}");
        }
        assert!(!same_title("LeafPeek 2", "LeafPeek") && !same_title("LеafPeek", "LeafPeek")); // the second one has a Cyrillic letter
    }
}
