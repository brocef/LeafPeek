//! Breaks a text into lines, at the same places as Python's `textwrap.wrap`: at spaces, and after the hyphen in a word like "read-only".

use python::{count, is_alphanumeric, is_digit};

fn in_a_word(letter: Option<&char>) -> bool {
    letter.is_some_and(|&letter| letter == '_' || is_alphanumeric(letter))
}

fn is_letter(letter: Option<&char>) -> bool {
    in_a_word(letter) && !letter.is_some_and(|&letter| is_digit(letter))
}

/// Letters after which two hyphens are a dash.
fn before_a_dash(letter: Option<&char>) -> bool {
    in_a_word(letter) || letter.is_some_and(|letter| "!\"'&.,?".contains(*letter))
}

/// The pieces between which a line may end: spaces, words, parts of hyphenated words, and dashes. Follows the pattern `wordsep_re`.
fn pieces(text: &str) -> Vec<String> {
    let letters: Vec<char> = text.chars().collect();
    let at = |place: usize, back: usize| place.checked_sub(back).and_then(|place| letters.get(place));
    let is = |place: usize, wanted: char| letters.get(place) == Some(&wanted);
    // Where a row of at least two hyphens ends that begins here, with a letter behind it
    let dash = |from: usize| {
        let end = from + letters.iter().skip(from).take_while(|letter| **letter == '-').count();
        (end >= from + 2 && before_a_dash(at(from, 1)) && in_a_word(letters.get(end))).then_some(end)
    };
    let (mut found, mut from) = (Vec::new(), 0);
    while from < letters.len() {
        let spaces = letters.iter().skip(from).take_while(|letter| **letter == ' ').count();
        let end = if spaces > 0 {
            from + spaces
        } else if let Some(end) = dash(from) {
            end
        } else {
            let ends = |place: usize| {
                let hyphen = is(place, '-')
                    && is_letter(at(place, 1))
                    && (is_letter(at(place, 2)) || at(place, 2) == Some(&'-') && is_letter(at(place, 3)))
                    && is_letter(letters.get(place + 1))
                    && (is_letter(letters.get(place + 2)) || is(place + 2, '-') && is_letter(letters.get(place + 3)));
                if hyphen {
                    return Some(place + 1);
                }
                (place >= letters.len() || is(place, ' ') || dash(place).is_some()).then_some(place)
            };
            (from + 1..=letters.len()).find_map(ends).unwrap_or(letters.len())
        };
        found.push(letters.iter().skip(from).take(end - from).collect());
        from = end;
    }
    found
}

/// The text in lines of at most so many letters. Every white space counts as one space, and there is none at either end, as argparse prepares its texts.
pub fn wrap(text: &str, width: usize) -> Vec<String> {
    let text = text.split(['\t', '\n', '\x0b', '\x0c', '\r', ' ']).filter(|word| !word.is_empty()).collect::<Vec<_>>().join(" ");
    let mut waiting = pieces(&text);
    waiting.reverse();
    let mut lines: Vec<String> = Vec::new();
    while !waiting.is_empty() {
        let (mut line, mut length) = (String::new(), 0);
        if !lines.is_empty() && waiting.last().is_some_and(|piece| piece.trim().is_empty()) {
            waiting.pop();
        }
        while let Some(piece) = waiting.pop_if(|piece| length + count(piece) <= width) {
            length += count(&piece);
            line.push_str(&piece);
        }
        // A word longer than a whole line is cut, after its last hyphen if it has one that fits
        if let Some(long) = waiting.pop_if(|piece| count(piece) > width) {
            let left = width.saturating_sub(length);
            let start = python::start(&long, left);
            let hyphen = start.char_indices().filter(|(at, letter)| *letter == '-' && start.get(..*at).is_some_and(|before| before.contains(|one| one != '-'))).next_back();
            let end = hyphen.map_or(start.len(), |(at, _)| at + 1);
            let (first, rest) = long.split_at(end);
            line.push_str(first);
            waiting.push(rest.to_owned());
        }
        let line = line.trim_end_matches(' ');
        if !line.is_empty() {
            lines.push(line.to_owned());
        }
    }
    lines
}

#[cfg(test)]
mod tests {
    use super::{pieces, wrap};

    #[test]
    fn a_line_may_end_after_a_hyphen_between_letters_but_not_in_an_option() {
        assert_eq!(pieces("Look, goof-ball -- use the -b option!"), ["Look,", " ", "goof-", "ball", " ", "--", " ", "use", " ", "the", " ", "-b", " ", "option!"]);
        assert_eq!(pieces("with --page: x--y"), ["with", " ", "--page:", " ", "x", "--", "y"]);
    }

    #[test]
    fn a_word_longer_than_the_line_is_cut() {
        assert_eq!(wrap("a abcdefghij", 4), ["a ab", "cdef", "ghij"]);
        assert_eq!(wrap("  a\n b  ", 11), ["a b"]);
    }
}
