//! Cuts a YAML text into tokens. Follows `yaml/scanner.py`, whose functions have the same names there, and the part of `yaml/reader.py` that counts
//! lines and letters.

use std::collections::{BTreeMap, VecDeque};

use crate::error::{Error, Kind, Mark};
use crate::plain::{Tag, too_many_digits};
use python::json::repr_text as quoted;

/// Ends of lines, as YAML 1.1 has them.
pub const BREAKS: &str = "\r\n\u{85}\u{2028}\u{2029}";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum What {
    StreamStart,
    StreamEnd,
    DocumentStart,
    DocumentEnd,
    BlockSequenceStart,
    BlockMappingStart,
    BlockEnd,
    FlowSequenceStart,
    FlowMappingStart,
    FlowSequenceEnd,
    FlowMappingEnd,
    Key,
    Value,
    BlockEntry,
    FlowEntry,
    Alias(String),
    Anchor(String),
    /// A word such as `!!str`, which says what the next value is.
    Tag(Tag),
    /// A line that begins with `%`: for `%YAML` whether its version is 1.
    Directive(Option<bool>),
    /// A text, and whether it was written without quotes and not as a block.
    Scalar(String, bool),
}

impl What {
    /// PyYAML's name for it in messages.
    pub fn id(&self) -> &'static str {
        match self {
            Self::StreamStart => "<stream start>",
            Self::StreamEnd => "<stream end>",
            Self::DocumentStart => "<document start>",
            Self::DocumentEnd => "<document end>",
            Self::BlockSequenceStart => "<block sequence start>",
            Self::BlockMappingStart => "<block mapping start>",
            Self::BlockEnd => "<block end>",
            Self::FlowSequenceStart => "[",
            Self::FlowMappingStart => "{",
            Self::FlowSequenceEnd => "]",
            Self::FlowMappingEnd => "}",
            Self::Key => "?",
            Self::Value => ":",
            Self::BlockEntry => "-",
            Self::FlowEntry => ",",
            Self::Alias(_) => "<alias>",
            Self::Anchor(_) => "<anchor>",
            Self::Tag(_) => "<tag>",
            Self::Directive(_) => "<directive>",
            Self::Scalar(..) => "<scalar>",
        }
    }
}

#[derive(Debug, Clone)]
pub struct Token {
    pub what: What,
    pub start: Mark,
}

/// A place where a name without `?` may have begun.
struct SimpleKey {
    token_number: usize,
    required: bool,
    mark: Mark,
}

pub struct Scanner {
    letters: Vec<char>,
    at: Mark,
    done: bool,
    flow_level: usize,
    tokens: VecDeque<Token>,
    tokens_taken: usize,
    indent: i64,
    indents: Vec<i64>,
    allow_simple_key: bool,
    /// By the flow level.
    possible_simple_keys: BTreeMap<usize, SimpleKey>,
}

/// The letter ends a line or the text.
fn ends_line(letter: char) -> bool {
    letter == '\0' || BREAKS.contains(letter)
}

/// The letter is a space or a tab, or ends a line or the text.
pub fn blank_or_end(letter: char) -> bool {
    letter == '\t' || letter == ' ' || ends_line(letter)
}

/// What may stand in the name of an anchor.
fn in_name(letter: char) -> bool {
    letter.is_ascii_alphanumeric() || letter == '-' || letter == '_'
}

type Done<T = ()> = Result<T, Error>;

impl Scanner {
    /// `text` without the mark that some editors put in front. An error when it holds a letter that YAML does not allow.
    pub fn new(text: &str) -> Done<Self> {
        let mut letters: Vec<char> = text.chars().collect();
        let allowed = |letter: char| matches!(letter, '\t' | '\n' | '\r' | ' '..='~' | '\u{85}' | '\u{A0}'..='\u{D7FF}' | '\u{E000}'..='\u{FFFD}' | '\u{10000}'..);
        if let Some((place, &letter)) = letters.iter().enumerate().find(|&(_, &letter)| !allowed(letter)) {
            let text = format!("unacceptable character #x{:04x}: special characters are not allowed\n  in \"<unicode string>\", position {place}", u32::from(letter));
            return Err(Error { kind: Kind::Yaml, name: "ReaderError", problem: None, line: None, text });
        }
        letters.push('\0');
        let at = Mark { index: 0, line: 0, column: 0 };
        Ok(Self {
            letters,
            at,
            done: false,
            flow_level: 0,
            tokens: VecDeque::from([Token { what: What::StreamStart, start: at }]),
            tokens_taken: 0,
            indent: -1,
            indents: Vec::new(),
            allow_simple_key: true,
            possible_simple_keys: BTreeMap::new(),
        })
    }

    pub fn letters(&self) -> &[char] {
        &self.letters
    }

    /// The next token, which stays.
    pub fn peek_token(&mut self) -> Done<&Token> {
        while self.need_more_tokens()? {
            self.fetch_more_tokens()?;
        }
        if self.tokens.is_empty() {
            self.push(What::StreamEnd, self.at); // not reached: nobody asks after the end
        }
        self.tokens.front().ok_or_else(|| Error::value("no token is left"))
    }

    pub fn get_token(&mut self) -> Done<Token> {
        let token = self.peek_token()?.clone();
        self.tokens.pop_front();
        self.tokens_taken += 1;
        Ok(token)
    }

    // The reader

    fn peek(&self) -> char {
        self.ahead(0)
    }

    fn ahead(&self, letters: usize) -> char {
        self.letters.get(self.at.index + letters).copied().unwrap_or('\0')
    }

    fn prefix(&self, length: usize) -> String {
        self.letters.iter().skip(self.at.index).take(length).collect()
    }

    fn forward(&mut self, length: usize) {
        for _ in 0..length {
            let letter = self.peek();
            self.at.index += 1;
            if "\n\u{85}\u{2028}\u{2029}".contains(letter) || letter == '\r' && self.peek() != '\n' {
                self.at.line += 1;
                self.at.column = 0;
            } else if letter != '\u{FEFF}' {
                self.at.column += 1;
            }
        }
    }

    fn take(&mut self, length: usize) -> String {
        let taken = self.prefix(length);
        self.forward(length);
        taken
    }

    fn column(&self) -> i64 {
        i64::try_from(self.at.column).unwrap_or(i64::MAX)
    }

    fn skip_spaces(&mut self) {
        while self.peek() == ' ' {
            self.forward(1);
        }
    }

    fn skip_comment(&mut self) {
        if self.peek() == '#' {
            while !ends_line(self.peek()) {
                self.forward(1);
            }
        }
    }

    fn wrong<T>(&self, context: Option<(&str, Mark)>, problem: impl Into<String>) -> Done<T> {
        Err(Error::marked("ScannerError", &self.letters, context.map(|(text, mark)| (text.to_string(), mark)), problem.into(), self.at))
    }

    fn found(&self) -> String {
        quoted(&self.peek().to_string())
    }

    // Fetching

    fn need_more_tokens(&mut self) -> Done<bool> {
        if self.done {
            return Ok(false);
        }
        if self.tokens.is_empty() {
            return Ok(true);
        }
        self.stale_possible_simple_keys()?;
        Ok(self.possible_simple_keys.values().map(|key| key.token_number).min() == Some(self.tokens_taken))
    }

    fn fetch_more_tokens(&mut self) -> Done {
        self.scan_to_next_token();
        self.stale_possible_simple_keys()?;
        self.unwind_indent(self.column());
        let (letter, first, flow) = (self.peek(), self.at.column == 0, self.flow_level > 0);
        let alone = blank_or_end(self.ahead(1));
        match letter {
            '\0' => self.fetch_stream_end(),
            '%' if first => self.fetch_directive(),
            '-' if first && self.separator("---") => self.fetch_document_indicator(What::DocumentStart),
            '.' if first && self.separator("...") => self.fetch_document_indicator(What::DocumentEnd),
            '[' => self.fetch_flow_start(What::FlowSequenceStart),
            '{' => self.fetch_flow_start(What::FlowMappingStart),
            ']' => self.fetch_flow_end(What::FlowSequenceEnd),
            '}' => self.fetch_flow_end(What::FlowMappingEnd),
            ',' => self.fetch_flow_entry(),
            '-' if alone => self.fetch_block_entry(),
            '?' if flow || alone => self.fetch_key(),
            ':' if flow || alone => self.fetch_value(),
            '*' | '&' => self.fetch_simple(Self::scan_anchor),
            '!' => self.fetch_simple(Self::scan_tag),
            '|' | '>' if !flow => self.fetch_block_scalar(letter == '>'),
            '\'' | '"' => self.fetch_simple(Self::scan_flow_scalar),
            _ if !"-?:,[]{}#&*!|>'\"%@`\t".contains(letter) || !alone && (letter == '-' || !flow && matches!(letter, '?' | ':')) => self.fetch_simple(Self::scan_plain),
            _ => {
                let problem = format!("found character {} that cannot start any token", self.found());
                Err(Error::marked("ScannerError", &self.letters, Some(("while scanning for the next token".to_string(), self.at)), problem, self.at))
            }
        }
    }

    /// `---` or `...` with nothing directly after it.
    fn separator(&self, sign: &str) -> bool {
        blank_or_end(self.ahead(3)) && self.prefix(3) == sign
    }

    fn any_separator(&self) -> bool {
        self.separator("---") || self.separator("...")
    }

    fn stale_possible_simple_keys(&mut self) -> Done {
        let at = self.at;
        let stale: Vec<usize> = self.possible_simple_keys.iter().filter(|(_, key)| key.mark.line != at.line || at.index - key.mark.index > 1024).map(|(&level, _)| level).collect();
        stale.into_iter().try_for_each(|level| self.remove_possible_simple_key(level))
    }

    /// Takes a possible name away, which is an error where there had to be one.
    fn remove_possible_simple_key(&mut self, level: usize) -> Done {
        match self.possible_simple_keys.remove(&level) {
            Some(key) if key.required => self.wrong(Some(("while scanning a simple key", key.mark)), "could not find expected ':'"),
            _ => Ok(()),
        }
    }

    fn save_possible_simple_key(&mut self) -> Done {
        if self.allow_simple_key {
            self.remove_possible_simple_key(self.flow_level)?;
            let required = self.flow_level == 0 && self.indent == self.column();
            let key = SimpleKey { token_number: self.tokens_taken + self.tokens.len(), required, mark: self.at };
            self.possible_simple_keys.insert(self.flow_level, key);
        }
        Ok(())
    }

    fn unwind_indent(&mut self, column: i64) {
        while self.flow_level == 0 && self.indent > column {
            self.indent = self.indents.pop().unwrap_or(-1);
            self.push(What::BlockEnd, self.at);
        }
    }

    fn add_indent(&mut self, column: i64) -> bool {
        let deeper = self.indent < column;
        if deeper {
            self.indents.push(self.indent);
            self.indent = column;
        }
        deeper
    }

    fn push(&mut self, what: What, start: Mark) {
        self.tokens.push_back(Token { what, start });
    }

    /// A token of so many letters.
    fn push_letters(&mut self, what: What, length: usize) -> Done {
        self.push(what, self.at);
        self.forward(length);
        Ok(())
    }

    fn fetch_stream_end(&mut self) -> Done {
        self.unwind_indent(-1);
        self.remove_possible_simple_key(self.flow_level)?;
        self.allow_simple_key = false;
        self.possible_simple_keys.clear();
        self.push(What::StreamEnd, self.at);
        self.done = true;
        Ok(())
    }

    fn fetch_directive(&mut self) -> Done {
        self.unwind_indent(-1);
        self.remove_possible_simple_key(self.flow_level)?;
        self.allow_simple_key = false;
        let start = self.at;
        let what = self.scan_directive()?;
        self.push(what, start);
        Ok(())
    }

    fn fetch_document_indicator(&mut self, what: What) -> Done {
        self.unwind_indent(-1);
        self.remove_possible_simple_key(self.flow_level)?;
        self.allow_simple_key = false;
        self.push_letters(what, 3)
    }

    fn fetch_flow_start(&mut self, what: What) -> Done {
        self.save_possible_simple_key()?;
        self.flow_level += 1;
        self.allow_simple_key = true;
        self.push_letters(what, 1)
    }

    /// PyYAML lets the level go below 0 for a `]` too many. The parser stops at that token, so nothing more is seen of it; here the level stays 0.
    fn fetch_flow_end(&mut self, what: What) -> Done {
        self.remove_possible_simple_key(self.flow_level)?;
        self.flow_level = self.flow_level.saturating_sub(1);
        self.allow_simple_key = false;
        self.push_letters(what, 1)
    }

    fn fetch_flow_entry(&mut self) -> Done {
        self.allow_simple_key = true;
        self.remove_possible_simple_key(self.flow_level)?;
        self.push_letters(What::FlowEntry, 1)
    }

    /// Outside brackets, a block of this kind may begin here: it begins, if this column is deeper.
    fn begin_block(&mut self, start: What, refused: &str) -> Done {
        if self.flow_level == 0 {
            if !self.allow_simple_key {
                return self.wrong(None, refused);
            }
            if self.add_indent(self.column()) {
                self.push(start, self.at);
            }
        }
        Ok(())
    }

    fn fetch_block_entry(&mut self) -> Done {
        self.begin_block(What::BlockSequenceStart, "sequence entries are not allowed here")?;
        self.allow_simple_key = true;
        self.remove_possible_simple_key(self.flow_level)?;
        self.push_letters(What::BlockEntry, 1)
    }

    fn fetch_key(&mut self) -> Done {
        self.begin_block(What::BlockMappingStart, "mapping keys are not allowed here")?;
        self.allow_simple_key = self.flow_level == 0;
        self.remove_possible_simple_key(self.flow_level)?;
        self.push_letters(What::Key, 1)
    }

    fn fetch_value(&mut self) -> Done {
        if let Some(key) = self.possible_simple_keys.remove(&self.flow_level) {
            let (place, start) = (key.token_number - self.tokens_taken, key.mark);
            self.tokens.insert(place, Token { what: What::Key, start });
            if self.flow_level == 0 && self.add_indent(i64::try_from(start.column).unwrap_or(i64::MAX)) {
                self.tokens.insert(place, Token { what: What::BlockMappingStart, start });
            }
            self.allow_simple_key = false;
        } else {
            self.begin_block(What::BlockMappingStart, "mapping values are not allowed here")?;
            self.allow_simple_key = self.flow_level == 0;
        }
        self.push_letters(What::Value, 1)
    }

    /// A token that can be a name: an alias, an anchor, or a text on one line.
    fn fetch_simple(&mut self, scan: fn(&mut Self) -> Done<What>) -> Done {
        self.save_possible_simple_key()?;
        self.allow_simple_key = false;
        let start = self.at;
        let what = scan(self)?;
        self.push(what, start);
        Ok(())
    }

    fn fetch_block_scalar(&mut self, folded: bool) -> Done {
        self.allow_simple_key = true;
        self.remove_possible_simple_key(self.flow_level)?;
        let start = self.at;
        let text = self.scan_block_scalar(folded)?;
        self.push(What::Scalar(text, false), start);
        Ok(())
    }

    // Scanning

    fn scan_to_next_token(&mut self) {
        if self.at.index == 0 && self.peek() == '\u{FEFF}' {
            self.forward(1);
        }
        loop {
            self.skip_spaces();
            self.skip_comment();
            if self.scan_line_break().is_none() {
                return;
            }
            if self.flow_level == 0 {
                self.allow_simple_key = true;
            }
        }
    }

    fn scan_anchor(&mut self) -> Done<What> {
        let (start, alias) = (self.at, self.peek() == '*');
        let doing = if alias { "while scanning an alias" } else { "while scanning an anchor" };
        self.forward(1);
        let mut length = 0;
        while in_name(self.ahead(length)) {
            length += 1;
        }
        let name = self.take(length);
        let letter = self.peek();
        if name.is_empty() || !(blank_or_end(letter) || "?:,]}%@`".contains(letter)) {
            return self.wrong(Some((doing, start)), format!("expected alphabetic or numeric character, but found {}", self.found()));
        }
        Ok(if alias { What::Alias(name) } else { What::Anchor(name) })
    }

    /// `!!str` and the four like it. PyYAML has more, and lets a text name others.
    fn scan_tag(&mut self) -> Done<What> {
        let mut length = 0;
        while !blank_or_end(self.ahead(length)) {
            length += 1;
        }
        let tag = match self.prefix(length).as_str() {
            _ if self.ahead(length) == '\t' => None,
            "!!str" => Some(Tag::Text),
            "!!null" => Some(Tag::Null),
            "!!bool" => Some(Tag::Bool),
            "!!int" => Some(Tag::Whole),
            "!!float" => Some(Tag::Float),
            _ => None,
        };
        let Some(tag) = tag else {
            return Err(Error::not_read(&self.letters, "words that begin with ! (put the text in quotes)", self.at));
        };
        self.forward(length);
        Ok(What::Tag(tag))
    }

    fn scan_directive(&mut self) -> Done<What> {
        let start = self.at;
        let doing = Some(("while scanning a directive", start));
        self.forward(1);
        let mut length = 0;
        while in_name(self.ahead(length)) {
            length += 1;
        }
        let name = self.take(length);
        if name == "TAG" {
            return Err(Error::not_read(&self.letters, "lines that begin with %TAG", start));
        }
        if name.is_empty() || !self.space_or_end() {
            return self.wrong(doing, format!("expected alphabetic or numeric character, but found {}", self.found()));
        }
        let mut version = None;
        if name == "YAML" {
            self.skip_spaces();
            let major = self.scan_yaml_directive_number(start)?;
            if self.peek() != '.' {
                return self.wrong(doing, format!("expected a digit or '.', but found {}", self.found()));
            }
            self.forward(1);
            self.scan_yaml_directive_number(start)?;
            if !self.space_or_end() {
                return self.wrong(doing, format!("expected a digit or ' ', but found {}", self.found()));
            }
            version = Some(major.trim_start_matches('0') == "1");
        } else {
            while !ends_line(self.peek()) {
                self.forward(1);
            }
        }
        self.skip_spaces();
        self.skip_comment();
        if !ends_line(self.peek()) {
            return self.wrong(doing, format!("expected a comment or a line break, but found {}", self.found()));
        }
        self.scan_line_break();
        Ok(What::Directive(version))
    }

    fn space_or_end(&self) -> bool {
        self.peek() != '\t' && blank_or_end(self.peek())
    }

    fn scan_yaml_directive_number(&mut self, start: Mark) -> Done<String> {
        let mut length = 0;
        while self.ahead(length).is_ascii_digit() {
            length += 1;
        }
        if length == 0 {
            return self.wrong(Some(("while scanning a directive", start)), format!("expected a digit, but found {}", self.found()));
        }
        too_many_digits(length)?;
        Ok(self.take(length))
    }

    fn scan_block_scalar(&mut self, folded: bool) -> Done<String> {
        const DOING: &str = "while scanning a block scalar";
        let start = self.at;
        self.forward(1);
        let (chomping, increment) = self.scan_block_scalar_indicators(start)?;
        self.skip_spaces();
        self.skip_comment();
        if !ends_line(self.peek()) {
            return self.wrong(Some((DOING, start)), format!("expected a comment or a line break, but found {}", self.found()));
        }
        self.scan_line_break();
        let least = (self.indent + 1).max(1);
        let (mut breaks, indent) = match increment {
            None => {
                let (breaks, deepest) = self.scan_block_scalar_indentation();
                (breaks, least.max(deepest))
            }
            Some(increment) => (self.scan_block_scalar_breaks(least + increment - 1), least + increment - 1),
        };
        let (mut text, mut line_break) = (String::new(), None);
        while self.column() == indent && self.peek() != '\0' {
            text += &breaks;
            let leading_non_space = !matches!(self.peek(), ' ' | '\t');
            let mut length = 0;
            while !ends_line(self.ahead(length)) {
                length += 1;
            }
            text += &self.take(length);
            line_break = self.scan_line_break();
            breaks = self.scan_block_scalar_breaks(indent);
            if self.column() != indent || self.peek() == '\0' {
                break;
            }
            if folded && line_break == Some('\n') && leading_non_space && !matches!(self.peek(), ' ' | '\t') {
                if breaks.is_empty() {
                    text.push(' ');
                }
            } else {
                text.extend(line_break);
            }
        }
        if chomping != Some(false) {
            text.extend(line_break);
        }
        if chomping == Some(true) {
            text += &breaks;
        }
        Ok(text)
    }

    /// Whether the line ends after the text are kept (true), taken away (false) or shortened to one, and how much deeper the text stands.
    fn scan_block_scalar_indicators(&mut self, start: Mark) -> Done<(Option<bool>, Option<i64>)> {
        const DOING: &str = "while scanning a block scalar";
        let (mut chomping, mut increment) = (None, None);
        loop {
            match self.peek() {
                sign @ ('+' | '-') if chomping.is_none() => chomping = Some(sign == '+'),
                '0' if increment.is_none() => return self.wrong(Some((DOING, start)), "expected indentation indicator in the range 1-9, but found 0"),
                digit @ '1'..='9' if increment.is_none() => increment = digit.to_digit(10).map(i64::from),
                _ => break,
            }
            self.forward(1);
        }
        if self.peek() == '\t' || !blank_or_end(self.peek()) {
            return self.wrong(Some((DOING, start)), format!("expected chomping or indentation indicators, but found {}", self.found()));
        }
        Ok((chomping, increment))
    }

    fn scan_block_scalar_indentation(&mut self) -> (String, i64) {
        let (mut breaks, mut deepest) = (String::new(), 0);
        loop {
            if self.peek() == ' ' {
                self.forward(1);
                deepest = deepest.max(self.column());
            } else if let Some(line_break) = self.scan_line_break() {
                breaks.push(line_break);
            } else {
                return (breaks, deepest);
            }
        }
    }

    fn scan_block_scalar_breaks(&mut self, indent: i64) -> String {
        let mut breaks = String::new();
        loop {
            while self.column() < indent && self.peek() == ' ' {
                self.forward(1);
            }
            match self.scan_line_break() {
                Some(line_break) => breaks.push(line_break),
                None => return breaks,
            }
        }
    }

    fn scan_flow_scalar(&mut self) -> Done<What> {
        let (start, quote, mut text) = (self.at, self.peek(), String::new());
        self.forward(1);
        self.scan_flow_scalar_non_spaces(quote == '"', start, &mut text)?;
        while self.peek() != quote {
            self.scan_flow_scalar_spaces(start, &mut text)?;
            self.scan_flow_scalar_non_spaces(quote == '"', start, &mut text)?;
        }
        self.forward(1);
        Ok(What::Scalar(text, false))
    }

    fn scan_flow_scalar_non_spaces(&mut self, double: bool, start: Mark, text: &mut String) -> Done {
        const DOING: &str = "while scanning a double-quoted scalar";
        // The first half of a pair of codes, and the length of the text when it stood at its end
        let mut half: Option<(u32, usize)> = None;
        loop {
            match self.peek() {
                '\'' if !double && self.ahead(1) == '\'' => {
                    text.push('\'');
                    self.forward(2);
                }
                '\'' if !double => return Ok(()),
                '"' if double => return Ok(()),
                '\\' if double => {
                    self.forward(1);
                    let letter = self.peek();
                    if let Some(meant) = escaped(letter) {
                        text.push(meant);
                        self.forward(1);
                    } else if let Some(length) = code_length(letter) {
                        self.forward(1);
                        if let Some(wrong) = (0..length).map(|k| self.ahead(k)).find(|letter| !letter.is_ascii_hexdigit()) {
                            let problem = format!("expected escape sequence of {length} hexadecimal numbers, but found {}", quoted(&wrong.to_string()));
                            return self.wrong(Some((DOING, start)), problem);
                        }
                        let code = u32::from_str_radix(&self.take(length), 16).unwrap_or(u32::MAX);
                        if code > 0x10FFFF {
                            return Err(Error::value("chr() arg not in range(0x110000)"));
                        }
                        // JSON writes an emoji as a pair of codes. Python keeps each as half a letter; no text in Rust can hold one, so a whole pair is
                        // joined, and a half without its other becomes the sign for "unknown".
                        let first = half.take().filter(|&(_, end)| end == text.len()).map(|(first, _)| first);
                        if let (Some(first), 0xDC00..=0xDFFF) = (first, code) {
                            text.pop();
                            text.extend(char::from_u32(0x10000 + ((first - 0xD800) << 10) + (code - 0xDC00)));
                        } else {
                            text.push(char::from_u32(code).unwrap_or(char::REPLACEMENT_CHARACTER));
                            half = (0xD800..=0xDBFF).contains(&code).then_some((code, text.len()));
                        }
                    } else if self.scan_line_break().is_some() {
                        text.push_str(&self.scan_flow_scalar_breaks(start)?);
                    } else {
                        return self.wrong(Some((DOING, start)), format!("found unknown escape character {}", self.found()));
                    }
                }
                letter if blank_or_end(letter) => return Ok(()),
                letter => {
                    text.push(letter);
                    self.forward(1);
                }
            }
        }
    }

    fn scan_flow_scalar_spaces(&mut self, start: Mark, text: &mut String) -> Done {
        let mut length = 0;
        while matches!(self.ahead(length), ' ' | '\t') {
            length += 1;
        }
        let spaces = self.take(length);
        if self.peek() == '\0' {
            return self.wrong(Some(("while scanning a quoted scalar", start)), "found unexpected end of stream");
        }
        match self.scan_line_break() {
            Some(line_break) => *text += &folded(line_break, self.scan_flow_scalar_breaks(start)?),
            None => *text += &spaces,
        }
        Ok(())
    }

    fn scan_flow_scalar_breaks(&mut self, start: Mark) -> Done<String> {
        let mut breaks = String::new();
        loop {
            if self.any_separator() {
                return self.wrong(Some(("while scanning a quoted scalar", start)), "found unexpected document separator");
            }
            while matches!(self.peek(), ' ' | '\t') {
                self.forward(1);
            }
            match self.scan_line_break() {
                Some(line_break) => breaks.push(line_break),
                None => return Ok(breaks),
            }
        }
    }

    fn scan_plain(&mut self) -> Done<What> {
        let (mut text, mut spaces, indent, flow) = (String::new(), String::new(), self.indent + 1, self.flow_level > 0);
        while self.peek() != '#' {
            let mut length = 0;
            loop {
                let (letter, next) = (self.ahead(length), self.ahead(length + 1));
                if blank_or_end(letter) || letter == ':' && (blank_or_end(next) || flow && ",[]{}".contains(next)) || flow && ",?[]{}".contains(letter) {
                    break;
                }
                length += 1;
            }
            if length == 0 {
                break;
            }
            self.allow_simple_key = false;
            text += &spaces;
            text += &self.take(length);
            spaces = self.scan_plain_spaces();
            if spaces.is_empty() || !flow && self.column() < indent {
                break;
            }
        }
        Ok(What::Scalar(text, true))
    }

    fn scan_plain_spaces(&mut self) -> String {
        let mut length = 0;
        while self.ahead(length) == ' ' {
            length += 1;
        }
        let spaces = self.take(length);
        let Some(line_break) = self.scan_line_break() else { return spaces };
        self.allow_simple_key = true;
        let mut breaks = String::new();
        if self.any_separator() {
            return breaks;
        }
        loop {
            if self.peek() == ' ' {
                self.forward(1);
            } else if let Some(another) = self.scan_line_break() {
                breaks.push(another);
                if self.any_separator() {
                    return String::new();
                }
            } else {
                return folded(line_break, breaks);
            }
        }
    }

    /// One end of a line: `\r\n`, `\r`, `\n` and U+0085 count as `\n`, and the two others stay what they are.
    fn scan_line_break(&mut self) -> Option<char> {
        let letter = self.peek();
        match letter {
            '\r' | '\n' | '\u{85}' => {
                self.forward(if letter == '\r' && self.ahead(1) == '\n' { 2 } else { 1 });
                Some('\n')
            }
            '\u{2028}' | '\u{2029}' => {
                self.forward(1);
                Some(letter)
            }
            _ => None,
        }
    }
}

/// How ends of lines inside a text are taken: a single one is a space, and of several the first goes.
fn folded(first: char, breaks: String) -> String {
    if first != '\n' {
        format!("{first}{breaks}")
    } else if breaks.is_empty() {
        " ".to_string()
    } else {
        breaks
    }
}

/// How many digits follow this letter after `\`.
fn code_length(letter: char) -> Option<usize> {
    match letter {
        'x' => Some(2),
        'u' => Some(4),
        'U' => Some(8),
        _ => None,
    }
}

/// What a letter after `\` stands for between double quotes.
fn escaped(letter: char) -> Option<char> {
    Some(match letter {
        '0' => '\0',
        'a' => '\u{7}',
        'b' => '\u{8}',
        't' | '\t' => '\t',
        'n' => '\n',
        'v' => '\u{B}',
        'f' => '\u{C}',
        'r' => '\r',
        'e' => '\u{1B}',
        ' ' | '"' | '\\' | '/' => letter,
        'N' => '\u{85}',
        '_' => '\u{A0}',
        'L' => '\u{2028}',
        'P' => '\u{2029}',
        _ => return None,
    })
}
