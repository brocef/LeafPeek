//! JSON that somebody else sent.

use serde_json::Value;

const REPLACEMENT: &[u8] = b"\\ufffd";

/// What a text in JSON holds, or None when it is none. As Python's `json.loads`, but for half a letter: JavaScript and Python can hold the first or
/// the second half of a letter that takes two (`\ud83d` alone), and Rust's texts cannot. It becomes U+FFFD, the sign for a letter that is lost.
///
/// Stricter than Python, where no browser's `JSON.stringify` sends such a thing: `NaN` and `Infinity`, numbers past the largest, more than 127 lists
/// or objects in each other, and texts that are not UTF-8 are no JSON here.
pub fn read(sent: &[u8]) -> Option<Value> {
    serde_json::from_slice(&whole_letters(sent)).ok()
}

/// The same JSON, with `\ufffd` for each escaped half of a letter whose other half is not beside it.
fn whole_letters(sent: &[u8]) -> Vec<u8> {
    let (mut made, mut rest) = (Vec::with_capacity(sent.len()), sent);
    while let Some((&byte, after)) = rest.split_first() {
        let taken = match (byte, after.first()) {
            (b'\\', Some(b'u')) => match (escaped(rest), rest.get(6..).and_then(escaped)) {
                (Some(0xD800..=0xDBFF), Some(0xDC00..=0xDFFF)) => 12,
                (Some(0xD800..=0xDFFF), _) => {
                    made.extend_from_slice(REPLACEMENT);
                    rest = rest.get(6..).unwrap_or_default();
                    continue;
                }
                _ => 2,
            },
            (b'\\', Some(_)) => 2, // so that the second of two backslashes begins nothing
            _ => 1,
        };
        let (now, later) = rest.split_at(taken);
        made.extend_from_slice(now);
        rest = later;
    }
    made
}

/// The number of an escape such as `\ud83d` at the beginning of `text`.
fn escaped(text: &[u8]) -> Option<u16> {
    let digits = text.strip_prefix(b"\\u")?.get(..4)?;
    digits.iter().try_fold(0, |number, &digit| Some(number * 16 + u16::try_from(char::from(digit).to_digit(16)?).ok()?))
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::read;

    #[test]
    fn half_a_letter_is_replaced_and_a_whole_one_stays() {
        assert_eq!(
            read(br#"["\ud83d\ude00", "\ud83d", "\ude00x", "\ud83d\ud83d\ude00", "\\ud83d", "\u00e9", "\ud83d\n"]"#),
            Some(json!(["😀", "\u{fffd}", "\u{fffd}x", "\u{fffd}😀", "\\ud83d", "é", "\u{fffd}\n"]))
        );
    }

    #[test]
    fn what_is_cut_short_is_none() {
        for sent in [&br#""\ud8"#[..], br#""\"#, br#""\u"#, br#""\ud83"#, b"", b"[1", b"\xff\xfe", b"NaN", b"[Infinity]", b"1e999"] {
            assert_eq!(read(sent), None);
        }
    }
}
