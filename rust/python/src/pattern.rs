//! Search patterns written as Python's `re` takes them, for the few places where LeafPeek needs what no approved package has: looking behind, repeats
//! that give nothing back (`*+`), and conditions on a group. The patterns stand in Rust word for word as in Python, so that the two can be compared.
//!
//! A pattern is turned into steps, and the steps are tried in Python's order: what comes first counts, and where it leads nowhere, the last choice is
//! taken back. What this file does not know is an error when the pattern is made, never a pattern that silently means something else.
//!
//! Known: letters, `.`, `[…]` with ranges and `\w \s \d`, `\b`, `\Z`, groups with and without a name or a number, `|`, `(?=…)`, `(?!…)`, `(?<=…)`, `(?<!…)`,
//! `(?(name)…|…)`, `? * + {n} {n,m}`, each also with `+` after it, and no regard to capitals for the whole pattern.

use std::collections::HashMap;
use std::ops::Range;

use crate::unicode::SAME_LETTERS;
use crate::{is_alphanumeric, is_digit, is_space, lower};

/// What is wrong with a pattern, and at which of its letters.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Unknown {
    pub what: &'static str,
    pub at: usize,
}

impl std::fmt::Display for Unknown {
    fn fmt(&self, to: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(to, "a search pattern has {} at its letter {}", self.what, self.at)
    }
}

impl std::error::Error for Unknown {}

/// Kinds of letters.
#[derive(Debug, Clone, Copy, PartialEq)]
enum Kind {
    Word,
    Space,
    Digit,
}

impl Kind {
    fn holds(self, letter: char) -> bool {
        match self {
            Self::Word => is_word(letter),
            Self::Space => is_space(letter),
            Self::Digit => is_digit(letter),
        }
    }
}

fn is_word(letter: char) -> bool {
    letter == '_' || is_alphanumeric(letter)
}

/// Which letters fit at one place.
#[derive(Debug, Clone, PartialEq)]
struct Letters {
    not: bool,
    /// Without regard to capitals these are small letters, and a letter is made small before it is looked for.
    ranges: Vec<(char, char)>,
    kinds: Vec<(Kind, bool)>,
    any_case: bool,
}

impl Letters {
    fn hold(&self, letter: char) -> bool {
        let letter = if self.any_case { lower(letter) } else { letter };
        let found = self.ranges.iter().any(|&(first, last)| first <= letter && letter <= last) || self.kinds.iter().any(|&(kind, not)| kind.holds(letter) != not);
        found != self.not
    }
}

/// How often something may stand: at least and at most, and whether it gives back what it took.
#[derive(Debug, Clone, Copy)]
struct Times {
    least: usize,
    /// None without an end.
    most: Option<usize>,
    keeps: bool,
}

enum Node {
    One(Letters),
    /// `\b`
    WordEdge,
    /// `\Z`
    End,
    Row(Vec<Node>),
    Either(Vec<Node>),
    Group(usize, Box<Node>),
    Repeat(Times, Box<Node>),
    Look {
        behind: bool,
        not: bool,
        what: Box<Node>,
    },
    If {
        group: usize,
        yes: Box<Node>,
        no: Box<Node>,
    },
}

/// One step. A step that names no other goes on with the next.
#[derive(Debug)]
enum Step {
    One(Letters),
    /// As many of these letters as `Times` says.
    Many(Letters, Times),
    WordEdge,
    End,
    /// Tries the next step first, and later this one.
    OrElse(usize),
    Go(usize),
    /// Notes where a group begins (an even number) or ends.
    Note(usize),
    /// The steps up to `then` must lead to `Done` from here; the search goes on where it stood before.
    Look {
        not: bool,
        back: usize,
        then: usize,
    },
    /// The same, but the search goes on where they ended, and nothing of them is tried again.
    Keep {
        then: usize,
    },
    If {
        group: usize,
        otherwise: usize,
    },
    Done,
}

#[derive(Debug)]
pub struct Pattern {
    text: String,
    steps: Vec<Step>,
    groups: usize,
    names: HashMap<String, usize>,
}

/// Where a pattern was found.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Match {
    /// Where the whole and each group begin and end, by twos.
    places: Vec<Option<usize>>,
    names: Vec<(String, usize)>,
}

impl Match {
    pub fn start(&self) -> usize {
        self.group(0).map_or(0, |place| place.start)
    }

    pub fn end(&self) -> usize {
        self.group(0).map_or(0, |place| place.end)
    }

    /// Where a group stands, by its number; None when it is not in what was found.
    pub fn group(&self, number: usize) -> Option<Range<usize>> {
        let at = |place: usize| self.places.get(place).copied().flatten();
        Some(at(2 * number)?..at(2 * number + 1)?)
    }

    /// Where a group stands, by its name.
    pub fn named(&self, name: &str) -> Option<Range<usize>> {
        self.group(self.names.iter().find(|(one, _)| one == name)?.1)
    }
}

impl Pattern {
    /// As `re.compile(pattern)`, or with `any_case` as `re.compile(pattern, re.IGNORECASE)`.
    pub fn new(pattern: &str, any_case: bool) -> Result<Self, Unknown> {
        let mut reader = Reader { letters: pattern.chars().collect(), at: 0, groups: 0, names: HashMap::new(), any_case };
        let node = reader.either()?;
        if reader.at < reader.letters.len() {
            return reader.fail("a bracket that nothing opened");
        }
        let mut steps = Vec::new();
        write(&node, &mut steps)?;
        steps.push(Step::Done);
        Ok(Self { text: pattern.to_string(), steps, groups: reader.groups, names: reader.names })
    }

    /// The pattern as it was given, as `pattern.pattern`.
    pub fn text(&self) -> &str {
        &self.text
    }

    /// The first place from `from` on, as `pattern.search(text, from)`. What stands before `from` can be looked at.
    pub fn search(&self, text: &[char], from: usize) -> Option<Match> {
        (from..=text.len()).find_map(|at| self.match_at(text, at))
    }

    /// Only at this place, as `pattern.match(text, at)`.
    pub fn match_at(&self, text: &[char], at: usize) -> Option<Match> {
        let mut run = Run { steps: &self.steps, text, places: vec![None; 2 * (self.groups + 1)], back: Vec::new() };
        let end = run.go(0, at)?;
        let mut places = run.places;
        if let [start, stop, ..] = places.as_mut_slice() {
            (*start, *stop) = (Some(at), Some(end));
        }
        Some(Match { places, names: self.names.iter().map(|(name, &number)| (name.clone(), number)).collect() })
    }

    /// Every place, one after the other, as `pattern.finditer(text)`. A pattern that finds an empty place goes on a
    /// letter later; none that is asked for every place does.
    pub fn all<'a>(&'a self, text: &'a [char]) -> impl Iterator<Item = Match> + 'a {
        let mut at = 0;
        std::iter::from_fn(move || {
            let found = self.search(text, at)?;
            at = if found.end() > found.start() { found.end() } else { found.end() + 1 };
            Some(found)
        })
        .take_while(|found| found.start() <= text.len())
    }

    /// The text with something else in each place, as `pattern.sub(change, text)`.
    pub fn replace(&self, text: &[char], change: impl Fn(&Match) -> Vec<char>) -> Vec<char> {
        let (mut done, mut at) = (Vec::with_capacity(text.len()), 0);
        for found in self.all(text) {
            done.extend_from_slice(text.get(at..found.start()).unwrap_or(&[]));
            done.extend(change(&found));
            at = found.end();
        }
        done.extend_from_slice(text.get(at..).unwrap_or(&[]));
        done
    }
}

// ------------------------------------------------------------------------------------------------------------------ reading a pattern

struct Reader {
    letters: Vec<char>,
    at: usize,
    groups: usize,
    names: HashMap<String, usize>,
    any_case: bool,
}

impl Reader {
    fn fail<T>(&self, what: &'static str) -> Result<T, Unknown> {
        Err(Unknown { what, at: self.at })
    }

    fn peek(&self) -> Option<char> {
        self.letters.get(self.at).copied()
    }

    fn next(&mut self) -> Option<char> {
        let letter = self.peek();
        self.at += usize::from(letter.is_some());
        letter
    }

    /// Goes past these letters when they stand here.
    fn takes(&mut self, what: &str) -> bool {
        let stands = what.chars().enumerate().all(|(number, letter)| self.letters.get(self.at + number) == Some(&letter));
        self.at += if stands { what.chars().count() } else { 0 };
        stands
    }

    fn needs(&mut self, what: &str) -> Result<(), Unknown> {
        if self.takes(what) { Ok(()) } else { self.fail("a bracket that nothing closes") }
    }

    fn either(&mut self) -> Result<Node, Unknown> {
        let mut ways = vec![self.row()?];
        while self.takes("|") {
            ways.push(self.row()?);
        }
        Ok(if ways.len() == 1 { ways.remove(0) } else { Node::Either(ways) })
    }

    fn row(&mut self) -> Result<Node, Unknown> {
        let mut row = Vec::new();
        while let Some(letter) = self.peek().filter(|letter| !matches!(letter, '|' | ')')) {
            let one = self.one(letter)?;
            row.push(self.repeated(one)?);
        }
        Ok(Node::Row(row))
    }

    fn one(&mut self, letter: char) -> Result<Node, Unknown> {
        self.at += 1;
        match letter {
            '(' => self.group(),
            '[' => self.class(),
            '.' => Ok(Node::One(Letters { not: true, ranges: vec![('\n', '\n')], kinds: Vec::new(), any_case: false })),
            '\\' => match self.peek() {
                Some('b') => {
                    self.at += 1;
                    Ok(Node::WordEdge)
                }
                Some('Z') => {
                    self.at += 1;
                    Ok(Node::End)
                }
                _ => {
                    let mut found = self.no_letters();
                    match self.escaped()? {
                        Ok(letter) => self.add(&mut found, letter, letter)?,
                        Err(kind) => found.kinds.push(kind),
                    }
                    Ok(Node::One(found))
                }
            },
            '^' | '$' | '*' | '+' | '?' | '{' | '}' | ']' => {
                self.at -= 1;
                self.fail("a sign that is not known in this place")
            }
            _ => {
                let mut found = self.no_letters();
                self.add(&mut found, letter, letter)?;
                Ok(Node::One(found))
            }
        }
    }

    fn no_letters(&self) -> Letters {
        Letters { not: false, ranges: Vec::new(), kinds: Vec::new(), any_case: self.any_case }
    }

    /// Adds a range of letters. Without regard to capitals each becomes its small letter, with those that Python counts as the same.
    fn add(&self, to: &mut Letters, first: char, last: char) -> Result<(), Unknown> {
        if !self.any_case {
            to.ranges.push((first, last));
            return Ok(());
        }
        if u32::from(last) - u32::from(first) > 0xff {
            return self.fail("a long range of letters without regard to capitals");
        }
        for letter in first..=last {
            let small = lower(letter);
            let same = SAME_LETTERS.iter().filter(|(one, _)| *one == small).flat_map(|(_, others)| others.chars());
            for letter in std::iter::once(small).chain(same) {
                match to.ranges.last_mut() {
                    Some((_, end)) if u32::from(*end) + 1 == u32::from(letter) => *end = letter,
                    _ => to.ranges.push((letter, letter)),
                }
            }
        }
        Ok(())
    }

    /// What stands after a backslash: a letter, or a kind of letters and whether all others are meant.
    fn escaped(&mut self) -> Result<Result<char, (Kind, bool)>, Unknown> {
        let Some(letter) = self.next() else { return self.fail("a backslash at its end") };
        Ok(match letter {
            'w' => Err((Kind::Word, false)),
            'W' => Err((Kind::Word, true)),
            's' => Err((Kind::Space, false)),
            'S' => Err((Kind::Space, true)),
            'd' => Err((Kind::Digit, false)),
            'D' => Err((Kind::Digit, true)),
            'n' => Ok('\n'),
            'r' => Ok('\r'),
            't' => Ok('\t'),
            'v' => Ok('\u{b}'),
            'f' => Ok('\u{c}'),
            'x' => {
                let digits: String = self.letters.get(self.at..self.at + 2).unwrap_or(&[]).iter().collect();
                let Some(letter) = u8::from_str_radix(&digits, 16).ok().filter(|_| digits.len() == 2) else { return self.fail("a code that cannot be read") };
                self.at += 2;
                Ok(char::from(letter))
            }
            _ if letter.is_ascii_alphanumeric() => return self.fail("a letter after a backslash that is not known"),
            _ => Ok(letter),
        })
    }

    fn class(&mut self) -> Result<Node, Unknown> {
        let mut found = self.no_letters();
        found.not = self.takes("^");
        let begins = self.at;
        loop {
            let Some(letter) = self.next() else { return self.fail("a [ that nothing closes") };
            let first = match letter {
                ']' if self.at - 1 > begins => break,
                '\\' => match self.escaped()? {
                    Ok(letter) => letter,
                    Err(kind) => {
                        found.kinds.push(kind);
                        continue;
                    }
                },
                letter => letter,
            };
            let ranges = self.peek() == Some('-') && self.letters.get(self.at + 1).is_some_and(|&after| after != ']');
            let mut last = first;
            if ranges {
                self.at += 1;
                last = match self.next() {
                    Some('\\') => match self.escaped()? {
                        Ok(letter) => letter,
                        Err(_) => return self.fail("a range that ends in a kind of letters"),
                    },
                    Some(letter) => letter,
                    None => return self.fail("a [ that nothing closes"),
                };
                if last < first {
                    return self.fail("a range that ends before it begins");
                }
            }
            self.add(&mut found, first, last)?;
        }
        Ok(Node::One(found))
    }

    fn group(&mut self) -> Result<Node, Unknown> {
        let mut number = None;
        let mut look = None;
        if self.takes("?P<") {
            self.groups += 1;
            let name = self.name('>')?;
            self.names.insert(name, self.groups);
            number = Some(self.groups);
        } else if self.takes("?(") {
            let name = self.name(')')?;
            let Some(&group) = self.names.get(&name) else { return self.fail("a condition on a group that is not there") };
            let yes = self.row()?;
            let no = if self.takes("|") { self.row()? } else { Node::Row(Vec::new()) };
            self.needs(")")?;
            return Ok(Node::If { group, yes: Box::new(yes), no: Box::new(no) });
        } else if self.takes("?=") {
            look = Some((false, false));
        } else if self.takes("?!") {
            look = Some((false, true));
        } else if self.takes("?<=") {
            look = Some((true, false));
        } else if self.takes("?<!") {
            look = Some((true, true));
        } else if self.peek() == Some('?') && !self.takes("?:") {
            return self.fail("a kind of group that is not known");
        } else if self.letters.get(self.at - 1) == Some(&'(') {
            self.groups += 1;
            number = Some(self.groups);
        }
        let what = Box::new(self.either()?);
        self.needs(")")?;
        Ok(match (look, number) {
            (Some((behind, not)), _) => Node::Look { behind, not, what },
            (None, Some(number)) => Node::Group(number, what),
            (None, None) => *what,
        })
    }

    fn name(&mut self, end: char) -> Result<String, Unknown> {
        let name: String = self.letters.iter().skip(self.at).take_while(|&&letter| letter != end).collect();
        if name.is_empty() || !name.chars().all(is_word) {
            return self.fail("a name that is none");
        }
        self.at += name.chars().count() + 1;
        Ok(name)
    }

    fn repeated(&mut self, one: Node) -> Result<Node, Unknown> {
        let (least, most) = match self.peek() {
            Some('*') => (0, None),
            Some('+') => (1, None),
            Some('?') => (0, Some(1)),
            Some('{') => {
                self.at += 1;
                let Some(least) = self.number() else { return self.fail("a { that stands for itself") };
                let most = if self.takes(",") { self.number() } else { Some(least) };
                if self.peek() != Some('}') || most.is_some_and(|most| most < least) {
                    return self.fail("a number of times that cannot be read");
                }
                (least, most)
            }
            _ => return Ok(one),
        };
        self.at += 1;
        let keeps = self.takes("+");
        if self.peek().is_some_and(|next| matches!(next, '*' | '+' | '?' | '{')) {
            return self.fail("a repeat of a repeat, or one that takes as few as it can");
        }
        Ok(Node::Repeat(Times { least, most, keeps }, Box::new(one)))
    }

    fn number(&mut self) -> Option<usize> {
        let digits: String = self.letters.iter().skip(self.at).take_while(|letter| letter.is_ascii_digit()).collect();
        self.at += digits.len();
        digits.parse().ok()
    }
}

// ------------------------------------------------------------------------------------------------------------------ its steps

/// The fewest and the most letters that something takes; None without an end.
fn lengths(node: &Node) -> (usize, Option<usize>) {
    match node {
        Node::One(_) => (1, Some(1)),
        Node::WordEdge | Node::End | Node::Look { .. } => (0, Some(0)),
        Node::Row(row) => row.iter().map(lengths).fold((0, Some(0)), |(a, b), (c, d)| (a + c, b.zip(d).map(|(b, d)| b + d))),
        Node::Either(ways) => wider(ways.iter().map(lengths)),
        Node::Group(_, what) => lengths(what),
        Node::Repeat(times, what) => {
            let (least, most) = lengths(what);
            (least * times.least, most.zip(times.most).map(|(most, times)| most * times))
        }
        Node::If { yes, no, .. } => wider([lengths(yes), lengths(no)].into_iter()),
    }
}

fn wider(mut ways: impl Iterator<Item = (usize, Option<usize>)>) -> (usize, Option<usize>) {
    let first = ways.next().unwrap_or((0, Some(0)));
    ways.fold(first, |(a, b), (c, d)| (a.min(c), b.zip(d).map(|(b, d)| b.max(d))))
}

/// Puts the right place into a step that was written before it was known.
fn aim(steps: &mut [Step], at: usize) {
    let end = steps.len();
    if let Some(Step::OrElse(to) | Step::Go(to) | Step::Look { then: to, .. } | Step::Keep { then: to } | Step::If { otherwise: to, .. }) = steps.get_mut(at) {
        *to = end;
    }
}

fn write(node: &Node, steps: &mut Vec<Step>) -> Result<(), Unknown> {
    let fail = |what| Err(Unknown { what, at: 0 });
    match node {
        Node::One(letters) => steps.push(Step::One(letters.clone())),
        Node::WordEdge => steps.push(Step::WordEdge),
        Node::End => steps.push(Step::End),
        Node::Row(row) => row.iter().try_for_each(|one| write(one, steps))?,
        Node::Either(ways) => {
            let mut ends = Vec::new();
            let last = ways.len() - 1;
            for (number, way) in ways.iter().enumerate() {
                let choice = steps.len();
                if number < last {
                    steps.push(Step::OrElse(0));
                }
                write(way, steps)?;
                if number < last {
                    ends.push(steps.len());
                    steps.push(Step::Go(0));
                    aim(steps, choice);
                }
            }
            ends.into_iter().for_each(|end| aim(steps, end));
        }
        Node::Group(number, what) => {
            steps.push(Step::Note(2 * number));
            write(what, steps)?;
            steps.push(Step::Note(2 * number + 1));
        }
        Node::Repeat(times, what) => {
            // A row of one is that one.
            let mut single = &**what;
            while let Node::Row(row) = single
                && let [one] = row.as_slice()
            {
                single = one;
            }
            if let Node::One(letters) = single {
                steps.push(Step::Many(letters.clone(), *times));
                return Ok(());
            }
            let keep = steps.len();
            if times.keeps {
                steps.push(Step::Keep { then: 0 });
            }
            for _ in 0..times.least {
                write(what, steps)?;
            }
            match times.most {
                Some(most) => {
                    let mut choices = Vec::new();
                    for _ in times.least..most {
                        choices.push(steps.len());
                        steps.push(Step::OrElse(0));
                        write(what, steps)?;
                    }
                    choices.into_iter().for_each(|choice| aim(steps, choice));
                }
                None if lengths(what).0 == 0 => return fail("an endless repeat of what can be nothing"),
                None => {
                    let again = steps.len();
                    steps.push(Step::OrElse(0));
                    write(what, steps)?;
                    steps.push(Step::Go(again));
                    aim(steps, again);
                }
            }
            if times.keeps {
                steps.push(Step::Done);
                aim(steps, keep);
            }
        }
        Node::Look { behind, not, what } => {
            let back = match lengths(what) {
                (least, Some(most)) if least == most || !behind => least,
                _ if !behind => 0,
                _ => return fail("a look behind at something that is not always equally long"),
            };
            let look = steps.len();
            steps.push(Step::Look { not: *not, back: if *behind { back } else { 0 }, then: 0 });
            write(what, steps)?;
            steps.push(Step::Done);
            aim(steps, look);
        }
        Node::If { group, yes, no } => {
            let choice = steps.len();
            steps.push(Step::If { group: *group, otherwise: 0 });
            write(yes, steps)?;
            let end = steps.len();
            steps.push(Step::Go(0));
            aim(steps, choice);
            write(no, steps)?;
            aim(steps, end);
        }
    }
    Ok(())
}

// ------------------------------------------------------------------------------------------------------------------ searching

/// What is to be done when a way leads nowhere.
enum Back {
    /// Try from this step at this place.
    Try { step: usize, at: usize },
    /// The same at each place down to `least`, the farthest first.
    Fewer { step: usize, least: usize, at: usize },
    /// Note a group's old place again.
    Old { place: usize, was: Option<usize> },
}

struct Run<'a> {
    steps: &'a [Step],
    text: &'a [char],
    places: Vec<Option<usize>>,
    back: Vec<Back>,
}

impl Run<'_> {
    /// Follows the steps from `step` at the place `at` to `Done`, and gives the place there. When nothing leads there, everything noted since is as it was.
    fn go(&mut self, mut step: usize, mut at: usize) -> Option<usize> {
        let base = self.back.len();
        loop {
            let fits = match self.steps.get(step)? {
                Step::Done => {
                    // Nothing before this is tried again, but what was noted must be taken back when a later way fails.
                    let kept: Vec<Back> = self.back.drain(base..).filter(|one| matches!(one, Back::Old { .. })).collect();
                    self.back.extend(kept);
                    return Some(at);
                }
                Step::One(letters) => {
                    let fits = self.text.get(at).is_some_and(|&letter| letters.hold(letter));
                    at += 1;
                    fits
                }
                Step::Many(letters, times) => {
                    let room = self.text.get(at..).unwrap_or(&[]);
                    let most = times.most.unwrap_or(usize::MAX);
                    let count = room.iter().take(most).take_while(|&&letter| letters.hold(letter)).count();
                    if count > times.least && !times.keeps {
                        self.back.push(Back::Fewer { step: step + 1, least: at + times.least, at: at + count - 1 });
                    }
                    at += count;
                    count >= times.least
                }
                Step::WordEdge => {
                    let word = |place: Option<usize>| place.and_then(|place| self.text.get(place)).is_some_and(|&letter| is_word(letter));
                    word(at.checked_sub(1)) != word(Some(at))
                }
                Step::End => at == self.text.len(),
                Step::OrElse(other) => {
                    self.back.push(Back::Try { step: *other, at });
                    true
                }
                Step::Go(to) => {
                    step = *to;
                    continue;
                }
                Step::Note(place) => {
                    if let Some(noted) = self.places.get_mut(*place) {
                        self.back.push(Back::Old { place: *place, was: *noted });
                        *noted = Some(at);
                    }
                    true
                }
                &Step::Look { not, back, then } => {
                    let found = at.checked_sub(back).and_then(|from| self.go(step + 1, from));
                    step = then - 1;
                    found.is_some() != not
                }
                &Step::Keep { then } => {
                    let found = self.go(step + 1, at);
                    step = then - 1;
                    at = found.unwrap_or(at);
                    found.is_some()
                }
                &Step::If { group, otherwise } => {
                    if self.places.get(2 * group + 1).copied().flatten().is_none() {
                        step = otherwise;
                        continue;
                    }
                    true
                }
            };
            step += 1;
            if !fits {
                (step, at) = self.other_way(base)?;
            }
        }
    }

    /// The last choice that is still open, down to `base`.
    fn other_way(&mut self, base: usize) -> Option<(usize, usize)> {
        while self.back.len() > base {
            match self.back.pop()? {
                Back::Try { step, at } => return Some((step, at)),
                Back::Fewer { step, least, at } => {
                    if at > least {
                        self.back.push(Back::Fewer { step, least, at: at - 1 });
                    }
                    return Some((step, at));
                }
                Back::Old { place, was } => {
                    if let Some(noted) = self.places.get_mut(place) {
                        *noted = was;
                    }
                }
            }
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn found(pattern: &str, any_case: bool, text: &str) -> Result<Vec<(usize, usize)>, Unknown> {
        let letters: Vec<char> = text.chars().collect();
        Ok(Pattern::new(pattern, any_case)?.all(&letters).map(|one| (one.start(), one.end())).collect())
    }

    #[test]
    fn what_a_pattern_means_is_what_it_means_in_python() -> Result<(), Unknown> {
        for (pattern, any_case, text, places) in [
            ("a|ab", false, "ab", vec![(0, 1)]),
            ("a*+a", false, "aaa", vec![]),
            ("a*a", false, "aaa", vec![(0, 3)]),
            ("(?:ab|a)+b", false, "aabab", vec![(0, 5)]),
            ("(?:ab|a){1,2}+b", false, "abb ab", vec![(0, 3)]),
            (r"(?<!(?<!\\)\\)'", false, r"\' \\' '", vec![(5, 6), (7, 8)]),
            (r"(?<=[\s,]-[A-Z])/x", true, "a-i/x -i/X", vec![(8, 10)]),
            (r"(?P<n>n)?(?(n)a|b)", false, "na a b", vec![(0, 2), (5, 6)]),
            (r"\bend\Z", false, "end bend end", vec![(9, 12)]),
            (r"[^\s'-]{2,3}", false, "abcd-e'fg", vec![(0, 3), (7, 9)]),
            ("[a-k]s", true, "Kſ \u{212a}S", vec![(0, 2), (3, 5)]),
            (r"[]x]", false, "]", vec![(0, 1)]),
        ] {
            assert_eq!(found(pattern, any_case, text)?, places, "{pattern} in {text}");
        }
        Ok(())
    }

    #[test]
    fn what_is_not_known_is_an_error() {
        for pattern in ["a+?", "(?>a)", "^a", "a$", r"\1", "(?i)a", "(a", "a)", "[a", "(?:a?)*", "(?<=a+)b", "a{", "a**", r"\B", "(?#x)", "(?(x)a)", "a{,3}"] {
            assert!(Pattern::new(pattern, false).is_err(), "{pattern}");
        }
    }

    #[test]
    fn a_long_text_takes_no_long_time() -> Result<(), Unknown> {
        let text: Vec<char> = "a/".repeat(100_000).chars().collect();
        assert_eq!(Pattern::new(r"(?:[a-z]++/)++x", true)?.match_at(&text, 0), None);
        assert_eq!(Pattern::new(r"(?:a|/)*x", false)?.match_at(&text, 0), None);
        Ok(())
    }
}
