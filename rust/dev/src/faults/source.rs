//! Finds the places in Rust's source where a small fault can be planted, and says of the others why none can. Follows `Source` and `Plan` of
//! `tools/rust_faults.py`, which finds the same places.

use std::collections::{BTreeMap, BTreeSet, HashMap};

use python::json::repr_number;

use super::tokens::{FLOATS, Kind, Token, WHOLE, begins, closes, opens, part, tokens};

/// The kinds of faults, in the order in which they are told of.
pub const KINDS: [&str; 5] = ["number", "constant", "comparison", "None", "condition"];

const KEYWORDS: [&str; 16] = ["if", "while", "match", "return", "in", "else", "break", "move", "let", "as", "mut", "ref", "for", "loop", "unsafe", "\0"];
/// Where an operand of a comparison, of `&&` or of `||` ends at the latest.
const ENDS: [&str; 26] =
    [",", ";", "=", "=>", "..", "..=", ":", "+=", "-=", "*=", "/=", "%=", "^=", "&=", "|=", "<<=", ">>=", "||", "return", "in", "if", "while", "match", "else", "break", "move"];
const FIRST_OF_A_BLOCK: [&str; 8] = ["if", "match", "unsafe", "loop", "{", "return", "while", "for"];

fn turned(sign: &str) -> Option<&'static str> {
    [("<", "<="), ("<=", "<"), (">", ">="), (">=", ">")].into_iter().find(|(one, _)| *one == sign).map(|(_, other)| other)
}

fn is_keyword(text: &str) -> bool {
    KEYWORDS.contains(&text)
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Number {
    Whole(i128),
    Float(f64),
}

impl Number {
    fn float(self) -> f64 {
        match self {
            Self::Whole(number) => number as f64,
            Self::Float(number) => number,
        }
    }

    fn negative(self) -> Self {
        match self {
            Self::Whole(number) => Self::Whole(-number),
            Self::Float(number) => Self::Float(-number),
        }
    }

    /// As Rust and a reader of the list can take it: a float with as many digits as matter to a step.
    fn written(self) -> String {
        match self {
            Self::Whole(number) => number.to_string(),
            Self::Float(number) => repr_number(format!("{number:.11e}").parse().unwrap_or(number)),
        }
    }

    fn told(self) -> String {
        match self {
            Self::Whole(number) => number.to_string(),
            Self::Float(number) => repr_number(number),
        }
    }

    /// A step down and a step up: 1 for a whole number, about a twenty-fifth for others. A twenty-fifth of nothing is nothing, so 0.0 is moved by 0.04, and a
    /// share or a score that cannot pass 1 stays below it.
    fn stepped(self) -> [Self; 2] {
        match self {
            Self::Whole(number) => [Self::Whole(number - 1), Self::Whole(number + 1)],
            Self::Float(0.0) => [Self::Float(-0.04), Self::Float(0.04)],
            Self::Float(number) if number > 0.9 && number < 1.0 => [Self::Float(number - (1.0 - number) / 2.0), Self::Float(number + (1.0 - number) / 2.0)],
            Self::Float(number) => [Self::Float(number * 0.96), Self::Float(number * 1.04)],
        }
    }
}

/// A number as Rust writes it, and its type behind it (`_f32`).
pub fn value_of(number: &str) -> (Number, &str) {
    let radix = [("0x", 16), ("0o", 8), ("0b", 2)].into_iter().find(|(start, _)| number.starts_with(start)).map(|(_, radix)| radix);
    let mut types: Vec<&str> = WHOLE.to_vec();
    if radix.is_none() {
        types.extend(FLOATS);
    }
    let end = types.iter().find_map(|one| number.strip_suffix(one)).map_or(number.len(), |rest| rest.strip_suffix('_').unwrap_or(rest).len());
    let (digits, suffix) = number.split_at_checked(end).unwrap_or((number, ""));
    let plain = digits.replace('_', "");
    if let Some(radix) = radix {
        return (Number::Whole(i128::from_str_radix(part(&plain, 2, plain.len()), radix).unwrap_or_default()), suffix);
    }
    let float = plain.contains(['.', 'e', 'E']) || FLOATS.iter().any(|one| suffix.ends_with(one));
    let value = if float { Number::Float(plain.parse().unwrap_or_default()) } else { Number::Whole(plain.parse().unwrap_or_default()) };
    (value, suffix)
}

/// A part of the source that is rewritten.
#[derive(Debug, Clone)]
pub struct Place {
    pub kind: &'static str,
    pub start: usize,
    pub end: usize,
    pub shown: String,
    /// What stands there instead, one for each fault, as Rust's source and as the list shows it: in place of the whole, or, for a comparison, of its sign, which
    /// lies at `sign`. For a condition it is `&&` or `||`, the sign beside it.
    pub others: Vec<(String, String)>,
    pub sign: Option<(usize, usize)>,
    pub numbers: Vec<u32>,
    pub inner: Vec<Place>,
}

impl Place {
    fn new(kind: &'static str, (start, end): (usize, usize), shown: impl Into<String>, others: Vec<(String, String)>) -> Self {
        Self { kind, start, end, shown: shown.into(), others, sign: None, numbers: Vec::new(), inner: Vec::new() }
    }

    /// Where the list says that it is.
    fn told_at(&self) -> usize {
        self.sign.map_or(self.start, |sign| sign.0)
    }
}

#[derive(Debug, Clone, PartialEq)]
struct Constant {
    file: String,
    /// "" for one that is no single number.
    kind: String,
    /// None for one worked out from others.
    value: Option<Number>,
}

type Known = HashMap<String, Vec<Constant>>;

/// What a name or a sign is for the planting of faults.
enum Found {
    /// Nothing of ours.
    Nothing,
    Place(Box<Place>),
    /// No fault can stand there, and this is why.
    Impossible(&'static str),
}

/// Whether a fault can stand at a token.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Where {
    /// Not in a function, or in a test: nothing is planted there, and nothing is said of it.
    Outside,
    Here,
    /// In a function, but not there, and this is why.
    Not(&'static str),
}

/// One file taken apart.
struct Source<'a> {
    name: &'a str,
    text: &'a str,
    tokens: Vec<Token<'a>>,
    partner: Vec<Option<usize>>,
    opener: Vec<Option<usize>>,
    places: Vec<Where>,
    /// The `=` after which stands what a pattern of `if let` must fit.
    of_let: BTreeSet<usize>,
    /// The module that each name of a `use` comes from: `use crate::slots::{self, EDGE}` gives EDGE from `slots`.
    imported: HashMap<&'a str, &'a str>,
    /// Why, and in which line.
    left_out: Vec<(&'static str, usize)>,
}

impl<'a> Source<'a> {
    fn new(name: &'a str, text: &'a str) -> Self {
        let tokens = tokens(text);
        let count = tokens.len();
        let mut one = Self {
            name,
            text,
            tokens,
            partner: vec![None; count],
            opener: Vec::with_capacity(count),
            places: vec![Where::Outside; count],
            of_let: BTreeSet::new(),
            imported: HashMap::new(),
            left_out: Vec::new(),
        };
        one.pair();
        one.functions();
        one.closures_in_statics();
        one.patterns();
        one.other_places();
        one.no_part();
        one.imports();
        one
    }

    fn said(&self, at: usize) -> &'a str {
        self.tokens.get(at).map_or("", |token| token.text)
    }

    /// The word so many places before this one.
    fn before(&self, at: usize, steps: usize) -> &'a str {
        at.checked_sub(steps).map_or("", |at| self.said(at))
    }

    fn is(&self, at: usize, kind: Kind) -> bool {
        self.tokens.get(at).is_some_and(|token| token.kind == kind)
    }

    fn was(&self, at: usize, kind: Kind) -> bool {
        at.checked_sub(1).is_some_and(|before| self.is(before, kind))
    }

    fn partner(&self, at: usize) -> Option<usize> {
        self.partner.get(at).copied().flatten()
    }

    fn opener(&self, at: usize) -> Option<usize> {
        self.opener.get(at).copied().flatten()
    }

    fn place(&self, at: usize) -> Where {
        self.places.get(at).copied().unwrap_or(Where::Outside)
    }

    fn line(&self, start: usize) -> usize {
        line(self.text, start)
    }

    fn pair_up(&mut self, one: usize, other: usize) {
        for (at, partner) in [(one, other), (other, one)] {
            self.partner.get_mut(at).into_iter().for_each(|place| *place = Some(partner));
        }
    }

    fn pair(&mut self) {
        let mut stack: Vec<usize> = Vec::new();
        for at in 0..self.tokens.len() {
            if self.is(at, Kind::Sign)
                && closes(self.said(at))
                && let Some(begin) = stack.pop()
            {
                self.pair_up(begin, at);
            }
            self.opener.push(stack.last().copied());
            if self.is(at, Kind::Sign) && opens(self.said(at)) {
                stack.push(at);
            }
        }
        for at in 1..self.tokens.len() {
            if self.said(at) != "<" || self.before(at, 1) != "::" {
                continue; // `::<…>`
            }
            let mut depth = 0;
            for last in at..self.tokens.len() {
                depth += match self.said(last) {
                    "<" => 1,
                    ">" => -1,
                    ">>" => -2,
                    _ => 0,
                };
                if depth <= 0 {
                    self.pair_up(at, last);
                    break;
                }
            }
        }
    }

    /// The first of these at or after `at`, outside every bracket that opens later.
    fn until(&self, mut at: usize, wanted: &[&str]) -> usize {
        while at < self.tokens.len() {
            if wanted.contains(&self.said(at)) && !self.is(at, Kind::Text) {
                return at;
            }
            at = if opens(self.said(at)) { self.partner(at).unwrap_or(at) + 1 } else { at + 1 };
        }
        at
    }

    /// Behind an `if … {} else {}`, `match … {}` or other value with blocks of its own that begins here; here, if none does. What is matched may be such a value,
    /// and its `{` does not begin the arms.
    fn after_blocks(&self, at: usize) -> usize {
        let word = self.said(at);
        if !self.is(at, Kind::Name) || !matches!(word, "if" | "match" | "unsafe" | "loop") {
            return at;
        }
        let after = |block: usize| self.partner(block).unwrap_or(block) + 1;
        let end = after(self.until(self.after_blocks(at + 1), &["{", ";"]));
        if word != "if" || self.said(end) != "else" {
            return end;
        }
        if self.said(end + 1) == "if" { self.after_blocks(end + 1) } else { after(end + 1) }
    }

    /// Both ends too.
    fn mark_everywhere(&mut self, first: usize, last: usize, why: Where) {
        self.places.iter_mut().take(last + 1).skip(first).for_each(|place| *place = why);
    }

    /// The same, but what lies outside functions stays outside.
    fn mark(&mut self, first: usize, last: usize, why: Where) {
        self.places.iter_mut().take(last + 1).skip(first).filter(|place| **place != Where::Outside).for_each(|place| *place = why);
    }

    fn functions(&mut self) {
        for at in 0..self.tokens.len() {
            if !self.is(at, Kind::Name) || self.said(at) != "fn" || !self.is(at + 1, Kind::Name) {
                continue;
            }
            let body = self.until(at, &["{", ";"]);
            self.mark(at, body, Where::Outside);
            if self.said(body) == "{" {
                let constant = self.before(at, 1) == "const" || self.before(at, 2) == "const";
                self.mark_everywhere(body, self.partner(body).unwrap_or(body), if constant { Where::Not("in a const fn") } else { Where::Here });
            }
        }
    }

    /// The value of a const or static is worked out by the compiler, but a closure in it (`LazyLock::new(|| …)`) runs with the program.
    fn closures_in_statics(&mut self) {
        for at in 0..self.tokens.len().saturating_sub(2) {
            let declares = matches!(self.said(at), "const" | "static") && self.is(at + 1, Kind::Name) && self.said(at + 2) == ":";
            if !declares || matches!(self.before(at, 1), "<" | "," | "*") {
                continue;
            }
            let end = self.until(at, &[";"]);
            self.mark(at, end, Where::Not("in a value that the compiler works out"));
            let mut inside = at;
            while inside < end {
                if self.said(inside) == "new"
                    && self.said(inside + 1) == "("
                    && self.is(inside + 2, Kind::Pipe)
                    && let Some(close) = self.partner(inside + 1)
                {
                    self.mark_everywhere(inside + 2, close.saturating_sub(1), Where::Here);
                    inside = close;
                }
                inside += 1;
            }
        }
    }

    fn patterns(&mut self) {
        let why = Where::Not("in a pattern");
        for at in 0..self.tokens.len() {
            let word = self.said(at);
            if self.is(at, Kind::Pipe) && word == "|" && self.place(at) != Where::Outside {
                let last = (at + 1..self.tokens.len()).find(|one| self.is(*one, Kind::Pipe)).unwrap_or(at);
                if at == 0 || begins(self.before(at, 1)) {
                    self.mark(at, last, why); // the first of the two bars
                }
            }
            if !self.is(at, Kind::Name) {
                continue;
            }
            match word {
                "let" => {
                    let end = self.until(at, &["=", ";"]);
                    self.mark(at, end, why);
                    if matches!(self.before(at, 1), "if" | "while" | "&&") {
                        self.of_let.insert(end);
                    }
                }
                "for" if self.place(at) != Where::Outside && self.said(at + 1) != "<" => self.mark(at, self.until(at, &["in", "{"]), why),
                "match" => {
                    let body = self.until(self.after_blocks(at + 1), &["{", ";"]);
                    if self.said(body) == "{" {
                        self.arms(body + 1, self.partner(body).unwrap_or(body), why);
                    }
                }
                "matches" if self.said(at + 1) == "!" => {
                    let end = self.partner(at + 2).unwrap_or(at);
                    let comma = self.until(at + 3, &[","]);
                    self.mark(comma, self.until(comma, &["if"]).min(end), why);
                }
                _ => {}
            }
        }
    }

    fn arms(&mut self, mut at: usize, end: usize, why: Where) {
        while at < end {
            let arrow = self.until(at, &["=>"]);
            self.mark(at, self.until(at, &["if"]).min(arrow), why);
            at = arrow + 1;
            if self.said(at) == "{" {
                at = self.partner(at).unwrap_or(at) + 1;
                at += usize::from(self.said(at) == ",");
            } else {
                at = self.until(at, &[","]) + 1;
            }
        }
    }

    fn other_places(&mut self) {
        for at in 0..self.tokens.len() {
            let word = self.said(at);
            if word == ";"
                && let Some(opener) = self.opener(at)
                && self.said(opener) == "["
                && self.before(opener, 1) != "!"
            {
                self.mark(at, self.partner(opener).unwrap_or(at), Where::Not("in an array's length"));
            }
            let Some(partner) = self.partner(if word == "!" { at + 1 } else { at }) else { continue };
            if word == "<" {
                self.mark(at, partner, Where::Not("in a generic argument"));
            }
            let macros_name = self.before(at, 1);
            if word == "!" && opens(self.said(at + 1)) && self.was(at, Kind::Name) && !is_keyword(macros_name) && !matches!(macros_name, "vec" | "matches") {
                self.mark(at, partner, Where::Not("in a macro"));
            }
        }
    }

    /// Tests, macros' own rules, attributes and `use`.
    fn no_part(&mut self) {
        for at in 0..self.tokens.len() {
            let bracket = at + 1 + usize::from(self.said(at + 1) == "!");
            if self.said(at) == "#" && self.said(bracket) == "[" {
                let end = self.partner(bracket).unwrap_or(bracket);
                self.mark(at, end, Where::Outside);
                let words: Vec<&str> = (bracket + 1..end).map(|one| self.said(one)).collect();
                if words == ["cfg", "(", "test", ")"] || words == ["test"] {
                    let last = self.until(end + 1, &["{", ";"]);
                    self.mark(at, self.partner(last).unwrap_or(last), Where::Outside);
                }
            } else if self.said(at) == "macro_rules" && self.said(at + 1) == "!" {
                self.mark(at, self.partner(at + 3).unwrap_or(at), Where::Outside);
            } else if self.is(at, Kind::Name) && self.said(at) == "use" {
                self.mark(at, self.until(at, &[";"]), Where::Outside);
            }
        }
    }

    fn imports(&mut self) {
        for at in 0..self.tokens.len() {
            if self.said(at) != "use" || !self.is(at, Kind::Name) {
                continue;
            }
            for one in at..self.until(at, &[";"]) {
                let before = if self.before(one, 1) == "::" { Some(one) } else { self.opener(one) };
                if self.is(one, Kind::Name)
                    && let Some(before) = before.filter(|before| *before > at + 1 && self.before(*before, 1) == "::")
                {
                    self.imported.insert(self.said(one), self.before(before, 2));
                }
            }
        }
    }

    // What stands there.

    /// The named values of the file, with those that a type has (`Self::SIZE`).
    fn constants(&self) -> Vec<(&'a str, Constant)> {
        let mut found = Vec::new();
        let constant = |kind: &str, value| Constant { file: self.name.to_owned(), kind: kind.to_owned(), value };
        for at in 0..self.tokens.len().saturating_sub(3) {
            if self.said(at + 2) != ":" {
                continue;
            }
            if self.said(at) == "static" {
                found.push((self.said(at + 1), constant("", None)));
            }
            let equals = self.until(at, &["=", ";", ">", ","]);
            if self.said(at) != "const" || self.said(equals) != "=" {
                continue;
            }
            let kind = self.said(at + 3);
            let one_word = equals == at + 4 && (WHOLE.contains(&kind) || FLOATS.contains(&kind));
            let end = self.until(equals, &[";"]);
            let number = |at: usize| self.is(at, Kind::Number).then(|| value_of(self.said(at)).0);
            let value = match end - equals {
                2 => number(equals + 1),
                3 if self.said(equals + 1) == "-" => number(equals + 2).map(Number::negative),
                _ => None,
            };
            found.push((self.said(at + 1), constant(if one_word { kind } else { "" }, value.filter(|_| one_word))));
        }
        found
    }

    /// Every place for a fault, those inside another within it. What the text alone shows to be impossible goes to `left_out`.
    fn find(&mut self, known: &Known) -> Vec<Place> {
        let mut found: Vec<Place> = Vec::new();
        let mut taken = BTreeSet::new();
        for at in 0..self.tokens.len() {
            let Some(&Token { kind, text, start, .. }) = self.tokens.get(at) else { break };
            let place = self.place(at);
            if place == Where::Outside {
                continue;
            }
            let made = match kind {
                Kind::Number => vec![self.number(at)],
                Kind::Name if known.contains_key(text) => vec![self.constant(at, known)],
                Kind::Name if text == "Some" => vec![self.some(at, known)],
                Kind::Sign if self.compares(at) => vec![self.comparison(at)],
                Kind::Sign if matches!(text, "&&" | "||") && !begins(self.before(at, 1)) && !self.was(at, Kind::Pipe) => vec![self.condition(at, true), self.condition(at, false)],
                _ => Vec::new(),
            };
            for one in made {
                match (one, place) {
                    (Found::Nothing, _) => {}
                    (_, Where::Not(why)) | (Found::Impossible(why), _) => self.left_out.push((why, self.line(start))),
                    (Found::Place(one), _) => {
                        if taken.insert((one.start, one.end, one.kind)) {
                            found.push(*one);
                        }
                    }
                }
            }
        }
        self.nested(found)
    }

    fn nested(&mut self, mut places: Vec<Place>) -> Vec<Place> {
        let rank = |kind: &str| KINDS.iter().position(|one| *one == kind).unwrap_or_default();
        places.sort_by_key(|one| (one.start, std::cmp::Reverse(one.end), std::cmp::Reverse(rank(one.kind))));
        let mut outer: Vec<Place> = Vec::new();
        let mut stack: Vec<Place> = Vec::new();
        // The last one of the stack is done with, and goes into the one that holds it
        fn close(stack: &mut Vec<Place>, outer: &mut Vec<Place>) {
            if let Some(done) = stack.pop() {
                stack.last_mut().map_or(outer, |holds| &mut holds.inner).push(done);
            }
        }
        for place in places {
            while stack.last().is_some_and(|last| last.end <= place.start) {
                close(&mut stack, &mut outer);
            }
            if stack.last().is_some_and(|last| place.end > last.end) {
                self.left_out.push(("across another fault's place", self.line(place.start)));
                continue;
            }
            stack.push(place);
        }
        while !stack.is_empty() {
            close(&mut stack, &mut outer);
        }
        outer
    }

    /// From the beginning of one token to the end of another.
    fn reach(&self, first: usize, last: usize) -> (usize, usize) {
        (self.tokens.get(first).map_or(0, |token| token.start), self.tokens.get(last).map_or(0, |token| token.end))
    }

    fn text_of(&self, (start, end): (usize, usize)) -> &'a str {
        part(self.text, start, end)
    }

    fn number(&self, at: usize) -> Found {
        let (value, suffix) = value_of(self.said(at));
        let others = value.stepped().map(|to| (to.written() + suffix, to.written())).to_vec();
        Found::Place(Box::new(Place::new("number", self.reach(at, at), self.said(at), others)))
    }

    /// Where the path that ends with this name begins: `colours` of `colours::LIGHT`.
    fn path(&self, mut at: usize) -> usize {
        while at >= 2 && self.before(at, 1) == "::" && self.is(at - 2, Kind::Name) {
            at -= 2;
        }
        at
    }

    /// The constant that is meant by the name here, or why that cannot be told; nothing for one that is no single number.
    fn meant(&self, at: usize, known: &Known) -> Result<Constant, Found> {
        if matches!(self.said(at + 1), "::" | "(" | "!") || matches!(self.before(at, 1), "const" | "static") {
            return Err(Found::Nothing);
        }
        let name = self.said(at);
        let every: Vec<&Constant> = known.get(name).into_iter().flatten().collect();
        let beside = if self.before(at, 1) == "::" { self.before(at, 2) } else { "" };
        let of_a_type = beside.chars().next().is_some_and(char::is_uppercase); // a type's own, too
        let own: Vec<&Constant> = every.iter().copied().filter(|one| one.file == self.name && (matches!(beside, "" | "self") || of_a_type)).collect();
        let module = if beside.is_empty() { self.imported.get(name).copied().unwrap_or_default() } else { beside };
        let of_module = |one: &&Constant| one.file.ends_with(&format!("/{module}.rs")) || one.file.ends_with(&format!("/{module}/mod.rs"));
        let named: Vec<&Constant> = every.iter().copied().filter(of_module).collect();
        let these = [own, named, every].into_iter().find(|some| !some.is_empty()).unwrap_or_default();
        let Some(first) = these.first() else { return Err(Found::Nothing) };
        if these.iter().any(|one| one.kind != first.kind) {
            return Err(Found::Impossible("a name with several meanings"));
        }
        if first.kind.is_empty() {
            return Err(Found::Nothing);
        }
        Ok(Constant { value: first.value.filter(|_| these.len() == 1), ..(*first).clone() })
    }

    fn constant(&self, at: usize, known: &Known) -> Found {
        let meant = match self.meant(at, known) {
            Ok(meant) => meant,
            Err(found) => return found,
        };
        let place = self.reach(self.path(at), at);
        let name = self.text_of(place);
        let same = |code: String| (code.clone(), code);
        let others = if FLOATS.contains(&meant.kind.as_str()) {
            let codes = match meant.value.map(Number::float) {
                None => ["0.96", "1.04", "3.0"].map(|times| format!("{name} * {times}")),
                Some(value) => {
                    let [down, up] = Number::Float(value).stepped();
                    [down, up, Number::Float(if value == 0.0 { 1.0 } else { value * 3.0 })].map(Number::written)
                }
            };
            codes.map(same).to_vec()
        } else {
            let far = (format!("{name}.saturating_mul(3).saturating_add(5)"), format!("{name} * 3 + 5"));
            vec![same(format!("{name} - 1")), same(format!("{name} + 1")), far]
        };
        let value = meant.value.map(|value| format!(" ({})", value.told())).unwrap_or_default();
        Found::Place(Box::new(Place::new("constant", place, format!("{name}{value}"), others)))
    }

    fn some(&self, at: usize, known: &Known) -> Found {
        let Some(call) = self.opener(at).filter(|call| self.said(*call) == "(") else { return Found::Nothing };
        if self.said(at + 1) != "(" || !matches!(self.before(at, 1), "(" | ",") {
            return Found::Nothing;
        }
        let called = self.before(call, 1);
        let generic = matches!(called, ">" | ">>") && self.partner(call.saturating_sub(1)).is_some();
        if !self.was(call, Kind::Name) && !generic || is_keyword(called) {
            return Found::Nothing; // a pair or a bracket, and no call
        }
        let Some(end) = self.partner(at + 1) else { return Found::Nothing };
        let inside = at + 2 + usize::from(self.said(at + 2) == "-");
        let number = self.is(inside, Kind::Number) && inside == end - 1;
        let name = known.contains_key(self.said(end - 1)) && self.path(end - 1) == inside && self.meant(end - 1, known).is_ok();
        if !(number || name) || !matches!(self.said(end + 1), "," | ")") {
            return Found::Nothing;
        }
        let place = self.reach(at, end);
        Found::Place(Box::new(Place::new("None", place, self.text_of(place), vec![("None".to_owned(), "None".to_owned())])))
    }

    /// `<` and `>` have a space on both sides where they compare, and none where they hold a type.
    fn compares(&self, at: usize) -> bool {
        let Some(token) = self.tokens.get(at) else { return false };
        let space = |at: Option<usize>| at.and_then(|at| self.text.as_bytes().get(at)).is_some_and(u8::is_ascii_whitespace);
        turned(token.text).is_some() && space(token.start.checked_sub(1)) && space(Some(token.end)) && self.partner(at).is_none()
    }

    /// The first and the last token of what stands before the sign at `at`; None where that is not simple. `more`: ends beside `ENDS`.
    fn operand_before(&self, at: usize, more: &[&str]) -> Option<(usize, usize)> {
        let ends = |at: usize| ENDS.contains(&self.said(at)) || more.contains(&self.said(at)) || self.is(at, Kind::Pipe);
        let mut first = at;
        while let Some(one) = first.checked_sub(1).filter(|one| !ends(*one)) {
            let partner = self.partner(one);
            if opens(self.said(one)) && partner.is_some() {
                break;
            }
            if self.said(one) == "}" {
                if one + 1 == at || matches!(self.said(one + 1), "." | "?") {
                    return None;
                }
                break; // the end of the statement before
            }
            first = partner.unwrap_or(one);
        }
        (first < at).then(|| (first, at - 1))
    }

    /// The same for what stands after it.
    fn operand_after(&self, at: usize, more: &[&str]) -> Option<(usize, usize)> {
        if FIRST_OF_A_BLOCK.contains(&self.said(at + 1)) || self.is(at + 1, Kind::Pipe) {
            return None;
        }
        let ends = |at: usize| ENDS.contains(&self.said(at)) || more.contains(&self.said(at)) || self.is(at, Kind::Pipe);
        let mut one = at + 1;
        while one < self.tokens.len() && !ends(one) && !closes(self.said(one)) && self.said(one) != "{" {
            one = self.partner(one).unwrap_or(one) + 1;
        }
        (one > at + 1).then(|| (at + 1, one - 1))
    }

    fn comparison(&self, at: usize) -> Found {
        const MORE: [&str; 3] = ["&&", "==", "!="];
        let sides = (self.operand_before(at, &MORE), self.operand_after(at, &MORE), turned(self.said(at)));
        let (Some(left), Some(right), Some(other)) = sides else { return Found::Impossible("a side that is not simple") };
        let other = (other.to_owned(), other.to_owned());
        Found::Place(Box::new(Place { sign: Some(self.reach(at, at)), ..Place::new("comparison", self.reach(left.0, right.1), self.said(at), vec![other]) }))
    }

    fn condition(&self, at: usize, left: bool) -> Found {
        let sign = self.said(at);
        let more: &[&str] = if sign == "&&" { &["&&"] } else { &[] };
        let side = if left { self.operand_before(at, more) } else { self.operand_after(at, more) };
        let Some((first, last)) = side else { return Found::Impossible("a side that is not simple") };
        if (first..=last).any(|one| self.said(one) == "let") || first.checked_sub(1).is_some_and(|before| self.of_let.contains(&before)) {
            return Found::Impossible("a side with `let`");
        }
        let place = self.reach(first, last);
        let whole = self.text_of(place).split_ascii_whitespace().collect::<Vec<_>>().join(" ");
        let shown = if left { format!("{whole} {sign}") } else { format!("{sign} {whole}") };
        Found::Place(Box::new(Place::new("condition", place, shown, vec![(sign.to_owned(), "left out".to_owned())])))
    }
}

fn line(text: &str, start: usize) -> usize {
    part(text, 0, start).matches('\n').count() + 1
}

/// `reader/src/tables/items.rs` is meant by `items`, `tables/items`, `reader/tables/items`, and with a line by `items:95`.
pub fn wanted(file: &str, line: usize, asked: &[String]) -> bool {
    let module = format!("/{}", file.strip_suffix(".rs").unwrap_or(file).replace("/src/", "/"));
    let meant = |one: &String| {
        let one = one.replace('\\', "/");
        let (name, its) = one.split_once(':').unwrap_or((&one, ""));
        (its.is_empty() || its.parse() == Ok(line)) && module.ends_with(&format!("/{name}"))
    };
    asked.is_empty() || asked.iter().any(meant)
}

/// Only the places that are asked for.
fn chosen(name: &str, text: &str, places: Vec<Place>, asked: &[String]) -> Vec<Place> {
    let mut found = Vec::new();
    for mut place in places {
        let inner = chosen(name, text, std::mem::take(&mut place.inner), asked);
        if wanted(name, line(text, place.told_at()), asked) {
            found.push(Place { inner, ..place });
        } else {
            found.extend(inner);
        }
    }
    found
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fault {
    /// From 1 on, over all files.
    pub number: u32,
    pub file: String,
    pub line: usize,
    pub column: usize,
    pub kind: &'static str,
    pub shown: String,
    pub to: String,
    /// The whole line of the source.
    pub text: String,
}

impl Fault {
    pub fn place(&self) -> String {
        format!("rust/{}:{}:{}", self.file, self.line, self.column)
    }
}

/// One file with its places.
pub struct Planted {
    pub name: String,
    pub text: String,
    pub places: Vec<Place>,
}

/// All files with their places, and the faults.
pub struct Plan {
    pub files: Vec<Planted>,
    pub faults: Vec<Fault>,
    /// Why no fault can stand somewhere, and where.
    pub left_out: Vec<(&'static str, Vec<String>)>,
}

impl Plan {
    /// Of these files, each by its name and with its text; only at the places asked for, or at all of them.
    pub fn new(texts: Vec<(String, String)>, asked: &[String]) -> Self {
        let mut sources: Vec<Source> = texts.iter().map(|(name, text)| Source::new(name, text)).collect();
        let mut known = Known::new();
        for (name, constant) in sources.iter().flat_map(Source::constants) {
            known.entry(name.to_owned()).or_default().push(constant);
        }
        let mut left_out: Vec<(&'static str, Vec<String>)> = Vec::new();
        let (mut faults, mut all) = (Vec::new(), Vec::new());
        for source in &mut sources {
            let places = source.find(&known);
            let mut places = chosen(source.name, source.text, places, asked);
            places.iter_mut().for_each(|place| number(place, source.name, source.text, &mut faults));
            all.push(places);
            for (why, line) in source.left_out.iter().filter(|(_, line)| wanted(source.name, *line, asked)) {
                let place = format!("{}:{line}", source.name);
                match left_out.iter_mut().find(|(one, _)| one == why) {
                    Some((_, places)) => places.push(place),
                    None => left_out.push((why, vec![place])),
                }
            }
        }
        let files = texts.into_iter().zip(all).map(|((name, text), places)| Planted { name, text, places }).collect();
        Self { files, faults, left_out }
    }

    pub fn fault(&self, number: u32) -> Option<&Fault> {
        self.faults.get((number as usize).checked_sub(1)?)
    }

    /// How many faults there are of each kind.
    pub fn counts(&self) -> BTreeMap<&'static str, usize> {
        self.faults.iter().fold(BTreeMap::new(), |mut counts, fault| {
            *counts.entry(fault.kind).or_default() += 1;
            counts
        })
    }
}

/// Gives the faults of a place, and of those inside it, their numbers.
fn number(place: &mut Place, file: &str, text: &str, faults: &mut Vec<Fault>) {
    let at = place.told_at();
    let begin = part(text, 0, at).rfind('\n').map_or(0, |end| end + 1);
    let whole = part(text, begin, text.len()).split('\n').next().unwrap_or_default().trim();
    for (_, to) in &place.others {
        let number = faults.len() as u32 + 1;
        place.numbers.push(number);
        let (file, line, column) = (file.to_owned(), line(text, at), at - begin + 1);
        faults.push(Fault { number, file, line, column, kind: place.kind, shown: place.shown.clone(), to: to.clone(), text: whole.to_owned() });
    }
    place.inner.iter_mut().for_each(|inner| self::number(inner, file, text, faults));
}
