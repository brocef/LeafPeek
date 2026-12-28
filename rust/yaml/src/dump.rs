//! Writes values as YAML. Follows `yaml/representer.py`, `serializer.py` and `emitter.py`, as `yaml.safe_dump(…, allow_unicode=True,
//! default_flow_style=False, sort_keys=False)` uses them: every list and mapping stands on lines of its own, but for empty ones.

use std::collections::{HashMap, HashSet};

use python::json::repr_number;

use crate::data::{Data, Id, Item};
use crate::plain::{Tag, tag};
use crate::scan::blank_or_end;

/// Ends of lines as the writer knows them, without `\r`.
const BREAKS: &str = "\n\u{85}\u{2028}\u{2029}";

/// The text of one item. `width`: letters after which a long text goes on in the next line.
pub fn dump(data: &Data, item: Id, width: usize) -> String {
    let width = if width > 4 { width } else { 80 }; // a width that leaves no room beside the indents is not taken
    let mut emitter = Emitter { data, anchors: anchors(data, item), width, out: String::new(), column: 0, indent: None, whitespace: true, indention: true, open_ended: false };
    emitter.node(item, Place::Root);
    emitter.write_indent();
    if emitter.open_ended {
        emitter.write_indicator("...", true, false, false);
        emitter.write_indent();
    }
    emitter.out
}

/// The names of what stands in several places: a number for each, in the order in which they are met a second time. False: not written yet.
fn anchors(data: &Data, root: Id) -> HashMap<Id, (usize, bool)> {
    let (mut seen, mut named, mut waiting) = (HashSet::new(), HashMap::new(), vec![root]);
    while let Some(id) = waiting.pop() {
        let children: Vec<Id> = match data.get(id) {
            Item::List(items) => items.clone(),
            Item::Map(pairs) => pairs.iter().flat_map(|&(name, value)| [name, value]).collect(),
            Item::Date(_) | Item::DateTime(_) => Vec::new(),
            _ => continue, // PyYAML writes plain values out each time
        };
        if seen.insert(id) {
            waiting.extend(children.into_iter().rev());
        } else {
            let number = named.len() + 1;
            named.entry(id).or_insert((number, false));
        }
    }
    named
}

#[derive(Clone, Copy, PartialEq)]
enum Place {
    Root,
    InList,
    /// A value in a mapping, or a name after `?`.
    InMap,
    /// A name on one line with its value.
    SimpleKey,
}

struct Emitter<'a> {
    data: &'a Data,
    anchors: HashMap<Id, (usize, bool)>,
    width: usize,
    out: String,
    column: usize,
    indent: Option<usize>,
    whitespace: bool,
    indention: bool,
    open_ended: bool,
}

/// What `analyze_scalar` finds, as far as it decides anything here.
struct Analysis {
    multiline: bool,
    plain: bool,
    single_quoted: bool,
}

/// How a plain value is written, before quotes, and PyYAML's short name of its kind, whose length counts for a name's.
fn scalar(item: &Item) -> Option<(String, usize)> {
    Some(match item {
        Item::Null => ("null".to_string(), "!!null".len()),
        Item::Bool(value) => (value.to_string(), "!!bool".len()),
        Item::Whole(value) => (value.to_string(), "!!int".len()),
        Item::Float(value) => {
            let text = if value.is_nan() {
                ".nan".to_string()
            } else if value.is_infinite() {
                if *value > 0.0 { ".inf" } else { "-.inf" }.to_string()
            } else {
                let text = repr_number(*value);
                if text.contains('.') { text } else { text.replacen('e', ".0e", 1) }
            };
            (text, "!!float".len())
        }
        Item::Text(value) => (value.clone(), "!!str".len()),
        Item::Date(value) => (value.to_string(), "!!timestamp".len()),
        Item::DateTime(value) => (value.to_string(), "!!timestamp".len()),
        Item::List(_) | Item::Map(_) => return None,
    })
}

fn analyze(text: &[char]) -> Analysis {
    let (Some(&first), Some(&last)) = (text.first(), text.last()) else {
        return Analysis { multiline: false, plain: true, single_quoted: true };
    };
    let followed = |place: usize| text.get(place + 1).is_none_or(|&letter| blank_or_end(letter));
    let mut indicators = text.starts_with(&['-'; 3]) || text.starts_with(&['.'; 3]);
    indicators |= "#,[]{}&*!|>'\"%@`".contains(first) || "?:-".contains(first) && followed(0);
    let (mut breaks, mut special, mut break_space, mut space_break) = (false, false, false, false);
    for (place, &letter) in text.iter().enumerate() {
        if let Some(&before) = place.checked_sub(1).and_then(|place| text.get(place)) {
            indicators |= letter == ':' && followed(place) || letter == '#' && blank_or_end(before);
            break_space |= letter == ' ' && BREAKS.contains(before);
            space_break |= BREAKS.contains(letter) && before == ' ';
        }
        breaks |= BREAKS.contains(letter);
        special |= !matches!(letter, '\n' | ' '..='~' | '\u{85}' | '\u{A0}'..='\u{D7FF}' | '\u{E000}'..='\u{FEFE}' | '\u{FF00}'..='\u{FFFD}' | '\u{10000}'..='\u{10FFFE}');
    }
    let at_an_end = |letter: char| letter == ' ' || BREAKS.contains(letter);
    let single_quoted = !(break_space || space_break || special);
    Analysis { multiline: breaks, plain: single_quoted && !(at_an_end(first) || at_an_end(last) || breaks || indicators), single_quoted }
}

impl Emitter<'_> {
    /// `increase_indent`, some work, and back.
    fn deeper(&mut self, first: usize, by: usize, work: impl FnOnce(&mut Self)) {
        let before = self.indent;
        self.indent = Some(before.map_or(first, |indent| indent + by));
        work(self);
        self.indent = before;
    }

    fn node(&mut self, id: Id, place: Place) {
        if let Some((number, written)) = self.anchors.get_mut(&id) {
            let (number, before) = (*number, std::mem::replace(written, true));
            self.write_indicator(&format!("{}id{number:03}", if before { '*' } else { '&' }), true, false, false);
            if before {
                return;
            }
        }
        let data = self.data;
        match data.get(id) {
            Item::List(items) if items.is_empty() => self.empty("[", "]"),
            Item::Map(pairs) if pairs.is_empty() => self.empty("{", "}"),
            Item::List(items) => {
                let by = if place == Place::InMap && !self.indention { 0 } else { 2 };
                self.deeper(0, by, |emitter| {
                    for &item in items {
                        emitter.write_indent();
                        emitter.write_indicator("-", true, false, true);
                        emitter.node(item, Place::InList);
                    }
                });
            }
            Item::Map(pairs) => self.deeper(0, 2, |emitter| {
                for &(name, value) in pairs {
                    emitter.write_indent();
                    if emitter.is_simple_key(name) {
                        emitter.node(name, Place::SimpleKey);
                        emitter.write_indicator(":", false, false, false);
                    } else {
                        emitter.write_indicator("?", true, false, true);
                        emitter.node(name, Place::InMap);
                        emitter.write_indent();
                        emitter.write_indicator(":", true, false, true);
                    }
                    emitter.node(value, Place::InMap);
                }
            }),
            item => {
                let text = scalar(item).unwrap_or_default().0;
                // A text that would be read as something else needs quotes.
                let implicit = !matches!(item, Item::Text(_)) || tag(&text) == Tag::Text;
                let letters: Vec<char> = text.chars().collect();
                self.deeper(2, 2, |emitter| emitter.scalar(&letters, implicit, place));
            }
        }
    }

    fn empty(&mut self, start: &str, end: &str) {
        self.write_indicator(start, true, true, false);
        self.write_indicator(end, false, false, false);
    }

    /// `check_simple_key` for a name: short, not empty, and on one line.
    fn is_simple_key(&self, id: Id) -> bool {
        let anchor = self.anchors.get(&id).map(|&(number, written)| (format!("id{number:03}").len(), written));
        if let Some((_, true)) = anchor {
            return true;
        }
        let Some((text, kind)) = scalar(self.data.get(id)) else { return false };
        anchor.map_or(0, |(length, _)| length) + kind + text.chars().count() < 128 && !text.is_empty() && !text.contains(|letter| BREAKS.contains(letter))
    }

    /// `choose_scalar_style` and `process_scalar`. `implicit`: without quotes it is read as what it is.
    fn scalar(&mut self, text: &[char], implicit: bool, place: Place) {
        let analysis = analyze(text);
        let key = place == Place::SimpleKey;
        if implicit && analysis.plain && !(key && text.is_empty()) {
            self.write_plain(text, !key, place == Place::Root);
        } else if analysis.single_quoted && !(key && analysis.multiline) {
            self.write_single_quoted(text, !key);
        } else {
            self.write_double_quoted(text, !key);
        }
    }

    // Writers

    fn write(&mut self, text: &str) {
        self.column += text.chars().count();
        self.out += text;
    }

    fn write_letters(&mut self, text: &[char], start: usize, end: usize) {
        let piece: String = text.get(start..end).unwrap_or_default().iter().collect();
        self.write(&piece);
    }

    fn write_indicator(&mut self, indicator: &str, need_whitespace: bool, whitespace: bool, indention: bool) {
        if !self.whitespace && need_whitespace {
            self.write(" ");
        }
        self.write(indicator);
        self.whitespace = whitespace;
        self.indention &= indention;
        self.open_ended = false;
    }

    fn write_indent(&mut self) {
        let indent = self.indent.unwrap_or(0);
        if !self.indention || self.column > indent || self.column == indent && !self.whitespace {
            self.write_line_break('\n');
        }
        if self.column < indent {
            self.whitespace = true;
            self.write(&" ".repeat(indent - self.column));
        }
    }

    fn write_line_break(&mut self, sign: char) {
        self.whitespace = true;
        self.indention = true;
        self.column = 0;
        self.out.push(sign);
    }

    /// The ends of lines in the middle of a text: one more than there are, since a single one is read as a space.
    fn write_breaks(&mut self, breaks: &[char]) {
        if breaks.first() == Some(&'\n') {
            self.write_line_break('\n');
        }
        for &sign in breaks {
            self.write_line_break(sign);
        }
        self.write_indent();
    }

    /// Never of several lines: `analyze` allows none for a text without quotes.
    fn write_plain(&mut self, text: &[char], split: bool, root: bool) {
        self.open_ended |= root;
        if text.is_empty() {
            return;
        }
        if !self.whitespace {
            self.write(" ");
        }
        (self.whitespace, self.indention) = (false, false);
        let (mut start, mut spaces) = (0, false);
        for end in 0..=text.len() {
            let letter = text.get(end).copied();
            if spaces && letter != Some(' ') {
                if start + 1 == end && self.column > self.width && split {
                    self.write_indent();
                    (self.whitespace, self.indention) = (false, false);
                } else {
                    self.write_letters(text, start, end);
                }
                start = end;
            } else if !spaces && matches!(letter, None | Some(' ')) {
                self.write_letters(text, start, end);
                start = end;
            }
            spaces = letter == Some(' ');
        }
    }

    fn write_single_quoted(&mut self, text: &[char], split: bool) {
        self.write_indicator("'", true, false, false);
        let (mut start, mut spaces, mut breaks) = (0, false, false);
        for end in 0..=text.len() {
            let letter = text.get(end).copied();
            let is_break = letter.is_some_and(|letter| BREAKS.contains(letter));
            if spaces {
                if letter != Some(' ') {
                    if start + 1 == end && self.column > self.width && split && start != 0 && end != text.len() {
                        self.write_indent();
                    } else {
                        self.write_letters(text, start, end);
                    }
                    start = end;
                }
            } else if breaks {
                if !is_break {
                    self.write_breaks(text.get(start..end).unwrap_or_default());
                    start = end;
                }
            } else if (is_break || matches!(letter, None | Some(' ' | '\''))) && start < end {
                self.write_letters(text, start, end);
                start = end;
            }
            if letter == Some('\'') {
                self.write("''");
                start = end + 1;
            }
            (spaces, breaks) = (letter == Some(' '), is_break);
        }
        self.write_indicator("'", false, false, false);
    }

    fn write_double_quoted(&mut self, text: &[char], split: bool) {
        self.write_indicator("\"", true, false, false);
        let mut start = 0;
        for end in 0..=text.len() {
            let letter = text.get(end).copied();
            let as_it_is = |letter: char| !"\"\\\u{85}\u{2028}\u{2029}\u{FEFF}".contains(letter) && matches!(letter, ' '..='~' | '\u{A0}'..='\u{D7FF}' | '\u{E000}'..='\u{FFFD}');
            if !letter.is_some_and(as_it_is) {
                if start < end {
                    self.write_letters(text, start, end);
                    start = end;
                }
                if let Some(letter) = letter {
                    self.write(&escape(letter));
                    start = end + 1;
                }
            }
            if 0 < end && end + 1 < text.len() && (letter == Some(' ') || start >= end) && (self.column + end).saturating_sub(start) > self.width && split {
                if start < end {
                    self.write_letters(text, start, end);
                    start = end;
                }
                self.write("\\");
                self.write_indent();
                (self.whitespace, self.indention) = (false, false);
                if text.get(start) == Some(&' ') {
                    self.write("\\");
                }
            }
        }
        self.write_indicator("\"", false, false, false);
    }
}

/// A letter between double quotes that cannot stand there as it is.
fn escape(letter: char) -> String {
    let short = match letter {
        '\0' => '0',
        '\u{7}' => 'a',
        '\u{8}' => 'b',
        '\t' => 't',
        '\n' => 'n',
        '\u{B}' => 'v',
        '\u{C}' => 'f',
        '\r' => 'r',
        '\u{1B}' => 'e',
        '"' | '\\' => letter,
        '\u{85}' => 'N',
        '\u{A0}' => '_',
        '\u{2028}' => 'L',
        '\u{2029}' => 'P',
        _ => {
            return match u32::from(letter) {
                code @ 0..=0xFF => format!("\\x{code:02X}"),
                code @ 0x100..=0xFFFF => format!("\\u{code:04X}"),
                code => format!("\\U{code:08X}"),
            };
        }
    };
    format!("\\{short}")
}
