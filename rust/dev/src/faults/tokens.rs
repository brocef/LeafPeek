//! Rust's source as a list of words and signs. It knows as much of Rust as the planting of faults needs, and is no whole parser.

/// What a token is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    /// A text or a letter between quotes.
    Text,
    /// `'a`.
    Life,
    Number,
    Name,
    Sign,
    /// The 0 of `pair.0`.
    Field,
    /// The bars of a closure.
    Pipe,
}

#[derive(Debug, Clone, Copy)]
pub struct Token<'a> {
    pub kind: Kind,
    pub text: &'a str,
    /// In bytes, as the compiler tells places.
    pub start: usize,
    pub end: usize,
}

pub const WHOLE: [&str; 12] = ["u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16", "i32", "i64", "i128", "isize"];
pub const FLOATS: [&str; 2] = ["f32", "f64"];

/// After these an expression begins, so that `|` opens a closure there and `&&` borrows twice.
pub const BEGINS: [&str; 28] =
    ["(", "[", "{", ",", ";", "=", "=>", "&&", "||", ":", "<", "->", "&", "|", "!", "==", "!=", "+=", "&=", "|=", "return", "move", "in", "if", "while", "match", "else", "break"];
const LONG_SIGNS: [&str; 24] = ["..=", "...", "<<=", ">>=", "->", "=>", "==", "!=", "<=", ">=", "&&", "||", "-=", "+=", "*=", "/=", "%=", "^=", "&=", "|=", "::", "..", "<<", ">>"];

pub fn opens(text: &str) -> bool {
    matches!(text, "(" | "[" | "{")
}

pub fn closes(text: &str) -> bool {
    matches!(text, ")" | "]" | "}")
}

/// A part of the text, by its places in bytes; empty when it is no whole part.
pub fn part(text: &str, start: usize, end: usize) -> &str {
    text.get(start..end).unwrap_or_default()
}

fn is_word(byte: u8) -> bool {
    byte.is_ascii_alphanumeric() || byte == b'_'
}

/// The bytes from a place on, and how far something reaches in them.
struct Rest<'a>(&'a [u8]);

impl Rest<'_> {
    fn at(&self, at: usize) -> u8 {
        self.0.get(at).copied().unwrap_or_default()
    }

    fn from(&self, at: usize) -> &[u8] {
        self.0.get(at..).unwrap_or_default()
    }

    /// How many bytes from here on are of this kind.
    fn run(&self, at: usize, is: impl Fn(u8) -> bool) -> usize {
        self.from(at).iter().take_while(|byte| is(**byte)).count()
    }

    fn find(&self, at: usize, wanted: &[u8]) -> Option<usize> {
        self.from(at).windows(wanted.len()).position(|window| window == wanted).map(|found| at + found)
    }

    /// The end of the spaces or of the comment here.
    fn skipped(&self) -> Option<usize> {
        match (self.at(0), self.at(1)) {
            (b'/', b'/') => Some(self.run(0, |byte| byte != b'\n')),
            (b'/', b'*') => self.find(2, b"*/").map(|end| end + 2),
            (space, _) if space.is_ascii_whitespace() || space == 0x0b => Some(self.run(0, |byte| byte.is_ascii_whitespace() || byte == 0x0b)),
            _ => None,
        }
    }

    /// The end of the text or of the letter here.
    fn quoted(&self) -> Option<usize> {
        let letter = usize::from(matches!(self.at(0), b'b' | b'c'));
        if self.at(letter) == b'r' {
            let fence = self.run(letter + 1, |byte| byte == b'#');
            if self.at(letter + 1 + fence) == b'"' {
                let close = [&b"\""[..], &vec![b'#'; fence]].concat();
                return self.find(letter + 2 + fence, &close).map(|end| end + close.len());
            }
        }
        if self.at(letter) == b'"' {
            let mut at = letter + 1;
            while at < self.0.len() {
                match self.at(at) {
                    b'"' => return Some(at + 1),
                    b'\\' => at += 2,
                    _ => at += 1,
                }
            }
            return None;
        }
        let quote = usize::from(self.at(0) == b'b');
        if self.at(quote) != b'\'' {
            return None;
        }
        let first = quote + 1;
        let end = match (self.at(first), self.at(first + 1)) {
            (b'\\', b'u') if self.at(first + 2) == b'{' => self.find(first + 3, b"}")? + 1,
            (b'\\', b'x') => first + 4,
            (b'\\', _) => first + 2,
            (0x80.., _) => first + self.run(first, |byte| byte >= 0x80).min(4),
            (b'\'' | b'\n' | 0, _) => return None,
            _ => first + 1,
        };
        (self.at(end) == b'\'').then_some(end + 1)
    }

    /// The end of a number's type here, such as `u8`.
    fn suffix(&self, at: usize) -> usize {
        let one = WHOLE.iter().chain(&FLOATS).find(|one| self.from(at).starts_with(one.as_bytes()));
        at + one.map_or(0, |one| one.len())
    }

    fn number(&self) -> Option<usize> {
        if !self.at(0).is_ascii_digit() {
            return None;
        }
        if self.at(0) == b'0' && matches!(self.at(1), b'x' | b'o' | b'b') {
            let digits = self.run(2, |byte| byte.is_ascii_hexdigit() || byte == b'_');
            if digits > 0 {
                return Some(self.suffix(2 + digits));
            }
        }
        let digits = |at: usize| self.run(at, |byte| byte.is_ascii_digit() || byte == b'_');
        let mut end = digits(0);
        if self.at(end) == b'.' {
            let next = self.at(end + 1);
            if next.is_ascii_digit() {
                end += 1 + digits(end + 1);
            } else if next != b'.' && !is_word(next) && next < 0x80 {
                end += 1;
            }
        }
        if matches!(self.at(end), b'e' | b'E') {
            let sign = usize::from(matches!(self.at(end + 1), b'+' | b'-'));
            let power = self.run(end + 1 + sign, |byte| byte.is_ascii_digit());
            if power > 0 {
                end += 1 + sign + power;
            }
        }
        Some(self.suffix(end))
    }

    /// What stands here: its kind, None for spaces and comments, and its end.
    fn next(&self) -> (Option<Kind>, usize) {
        if let Some(end) = self.skipped() {
            return (None, end);
        }
        if let Some(end) = self.quoted() {
            return (Some(Kind::Text), end);
        }
        let word = self.run(1, is_word);
        if self.at(0) == b'\'' && word > 0 {
            return (Some(Kind::Life), 1 + word);
        }
        if let Some(end) = self.number() {
            return (Some(Kind::Number), end);
        }
        if is_word(self.at(0)) {
            return (Some(Kind::Name), 1 + word);
        }
        let long = LONG_SIGNS.iter().find(|sign| self.0.starts_with(sign.as_bytes()));
        (Some(Kind::Sign), long.map_or(1, |sign| sign.len()))
    }
}

/// The source without its spaces and comments.
pub fn tokens(text: &str) -> Vec<Token<'_>> {
    let mut found: Vec<Token> = Vec::new();
    let mut at = 0;
    while at < text.len() {
        let rest = Rest(text.as_bytes().get(at..).unwrap_or_default());
        let digits = rest.run(0, |byte| byte.is_ascii_digit());
        let (kind, length) = if digits > 0 && found.last().is_some_and(|last| last.text == ".") { (Some(Kind::Field), digits) } else { rest.next() };
        let mut end = (at + length.max(1)).min(text.len());
        while !text.is_char_boundary(end) {
            end += 1;
        }
        if let Some(kind) = kind {
            found.push(Token { kind, text: part(text, at, end), start: at, end });
        }
        at = end;
    }
    closures(&mut found);
    found
}

/// Tells the bars of closures from those that mean "or".
fn closures(found: &mut [Token]) {
    let mut at = 0;
    while let Some(&Token { text, .. }) = found.get(at) {
        let begins = at.checked_sub(1).and_then(|before| found.get(before)).is_none_or(|before| before.kind == Kind::Pipe || begins(before.text));
        if (text == "|" || text == "||") && begins {
            let mut last = at;
            if text == "|" {
                let mut depth = 0;
                for (number, token) in found.iter().enumerate().skip(at + 1) {
                    last = number;
                    depth += i32::from(opens(token.text)) - i32::from(closes(token.text));
                    if token.text == "|" && depth == 0 {
                        break;
                    }
                }
            }
            for place in [at, last] {
                found.get_mut(place).into_iter().for_each(|token| token.kind = Kind::Pipe);
            }
            at = last;
        }
        at += 1;
    }
}

pub fn begins(text: &str) -> bool {
    BEGINS.contains(&text)
}
