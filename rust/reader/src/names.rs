//! Names in Arial at 12 pixels, as the messages at the lower right and the shops draw them. This is the part of `leafpeek/builtin/gain_messages.py` that
//! other readers use too.

use picture::{Font, FontFile, Glyph, LetterError, LetterSet, Mask, PerSet, SPACE, View};

use crate::tables::items::{self, Category};

/// The height of a line of text.
pub const ROWS: usize = 11;

/// The letters with a space, and without the capital I, which looks exactly like a small l. Follows `font`.
pub static FONT: PerSet<Font> = PerSet::new(|letters| {
    let mut font = Font::load(FontFile::Names, letters);
    let nothing = Mask::new(ROWS, 0, Vec::new()).unwrap_or_default();
    font.insert(" ".to_owned(), Glyph { ink: nothing, before: 0, after: SPACE });
    font.remove("I");
    font
});

/// The same letters with the curly apostrophe in the straight one's place.
static CURLY: PerSet<Font> = PerSet::new(|letters| with_curly(FONT.of(letters)));

/// The curly apostrophe has the same ink as the straight one and one more empty column after it. Follows `with_curly`.
pub fn with_curly(letters: &Font) -> Font {
    let mut font = letters.clone();
    if let Some(straight) = letters.glyph("'") {
        font.insert("'".to_owned(), Glyph { after: straight.after + 1, ..straight.clone() });
    }
    font
}

/// The texts of a shop's line, at most two, since one more than one already says that it cannot be told. `start` is the column at which the first letter's
/// space begins. Where the letters read nothing, its apostrophes may be curly ones; they are given as straight ones. Follows `shop_texts`.
pub fn shop_texts(ink: View<1>, start: Option<i32>, letters: LetterSet) -> Result<Vec<String>, LetterError> {
    let found = FONT.of(letters).texts(ink, start, Some(2))?;
    if found.is_empty() { CURLY.of(letters).texts(ink, start, Some(2)) } else { Ok(found) }
}

/// The text with the capital I's that were read as l, which looks the same. None when a word could be either, such as "VI" and "Vl". Words are taken to
/// begin with a capital, as the game's item names do. Follows `with_capital_i`.
pub fn with_capital_i(text: &str) -> Option<String> {
    let mut found = String::with_capacity(text.len());
    let mut rest = text;
    while !rest.is_empty() {
        let word_end = rest.find(|c: char| !c.is_ascii_alphabetic()).unwrap_or(rest.len());
        let (word, after) = rest.split_at(word_end);
        let next = after.find(|c: char| c.is_ascii_alphabetic()).unwrap_or(after.len());
        let (between, after) = after.split_at(next);
        found.push_str(&word_with_capital_i(word)?);
        found.push_str(between);
        rest = after;
    }
    Some(found)
}

fn word_with_capital_i(word: &str) -> Option<String> {
    let others = word.chars().filter(|c| *c != 'l').count();
    let all_capitals = word.chars().all(|c| c == 'l' || c.is_ascii_uppercase());
    if all_capitals && word.contains('l') && others != 1 {
        return Some(word.replace('l', "I"));
    }
    if all_capitals && word.len() > 1 && others == 1 && !word.starts_with('l') && word != "All" {
        return None;
    }
    Some(word.strip_prefix('l').map_or_else(|| word.to_owned(), |rest| format!("I{rest}")))
}

/// A name with more l's than this is left to `with_capital_i` alone: the ways to read it double with each.
const MOST_L: usize = 8;

/// The name that a message or a shop's row shows, with each l that could be a capital I tried both ways against the table of the game's items, in the
/// category (any, when None), whole or shortened with "...". The one reading that the table has; None when it has several, since either could be wrong;
/// and the guess of `with_capital_i` when it has none, so that others can say that the name is not in the table. Follows `item_name`.
pub fn item_name(text: &str, category: Option<Category>) -> Option<String> {
    item_name_among(text, |name| items::known(name, category))
}

/// `item_name`, where `known` says whether the table has a name.
pub fn item_name_among(text: &str, known: impl Fn(&str) -> bool) -> Option<String> {
    let mut found = known_readings_among(text, known);
    if found.len() > 1 {
        return None;
    }
    found.pop().or_else(|| with_capital_i(text))
}

/// Whether the table has this name in the category that a message names. It has none in a category that the game does not have, which a message read
/// wrongly can name.
pub fn known_in(name: &str, category: &str) -> bool {
    Category::named(category).is_some_and(|category| items::known(name, Some(category)))
}

/// The names that the table has among those the text can be. Follows `_known_readings`.
pub fn known_readings_among(text: &str, known: impl Fn(&str) -> bool) -> Vec<String> {
    let many = text.matches('l').count();
    if many > MOST_L {
        return with_capital_i(text).filter(|guess| known(guess)).into_iter().collect();
    }
    let reading = |capitals: u32| {
        let mut number = 0;
        let letter = |c: char| {
            if c != 'l' {
                return c;
            }
            number += 1;
            if capitals >> (number - 1) & 1 == 1 { 'I' } else { 'l' }
        };
        text.chars().map(letter).collect::<String>()
    };
    (0..1_u32 << many).map(reading).filter(|name| known(name)).collect()
}

// For the comparison with Python only (`constants.rs`).
crate::constants::constants! {
    "gain_messages:ROWS" => ROWS,
    "gain_messages:MOST_READINGS" => 2_i32.pow(MOST_L as u32),
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_small_l_is_a_capital_where_the_word_says_so() {
        let cases = [("lron Ore", Some("Iron Ore")), ("Part lll", Some("Part III")), ("All Cure", Some("All Cure")), ("Vl", None), ("Blue Snail", Some("Blue Snail"))];
        for (read, meant) in cases {
            assert_eq!(with_capital_i(read).as_deref(), meant, "{read}");
        }
        assert_eq!(item_name("lron Ore", None).as_deref(), Some("Iron Ore"));
    }
}
