//! Regular expressions as Python's `re` reads and matches them, as far as the rules use them: letters, classes, groups with and without a name, choices,
//! repetition, `^`, `\b`, a class looked for before or behind, and a group once more. The first way that fits wins, as in Python.
//!
//! An expression becomes a list of steps. A way that fails goes back to the newest place where another was possible; those places are on a list of their
//! own, so that a long text needs no deep calls.

use python::{is_alphanumeric, is_digit, is_space, lower};

type Made<T> = Result<T, String>;

#[derive(Debug, Clone, Copy, PartialEq)]
enum Kind {
    Range(char, char),
    Word,
    Space,
    Digit,
}

/// Some letters, or all but them.
#[derive(Debug, Clone, PartialEq, Default)]
struct Letters {
    kinds: Vec<Kind>,
    not: bool,
}

fn is_word(letter: char) -> bool {
    letter == '_' || is_alphanumeric(letter)
}

/// A letter without its capital. The three have the capital of another letter, or are one.
fn folded(letter: char) -> char {
    match lower(letter) {
        'ı' => 'i',
        'ſ' => 's',
        'ﬅ' => 'ﬆ',
        other => other,
    }
}

impl Letters {
    fn has(&self, letter: char) -> bool {
        self.not
            != self.kinds.iter().any(|kind| match *kind {
                Kind::Range(first, last) => (first..=last).contains(&letter),
                Kind::Word => is_word(letter),
                Kind::Space => is_space(letter),
                Kind::Digit => is_digit(letter),
            })
    }
}

#[derive(Debug, Clone)]
enum Part {
    Letter(char),
    One(Letters),
    Start,
    Edge,
    /// Whether the letter before (`behind`) or after is one of these, or is none of them.
    Look {
        behind: bool,
        wanted: bool,
        letters: Letters,
    },
    Group(Option<usize>, Vec<Vec<Part>>),
    Again(usize),
    Repeat {
        least: usize,
        most: Option<usize>,
        greedy: bool,
        what: Box<Part>,
    },
}

#[derive(Debug, Clone)]
enum Step {
    Letter(char),
    One(Letters),
    Start,
    Edge,
    Look {
        behind: bool,
        wanted: bool,
        letters: Letters,
    },
    Mark(usize),
    Again(usize),
    /// First on at the one, and if that fails at the other.
    Either(usize, usize),
    Go(usize),
}

pub struct Pattern {
    steps: Vec<Step>,
    names: Vec<(String, usize)>,
    groups: usize,
    any_capitals: bool,
}

/// Where a pattern fits: the whole and its groups, as places in the text's letters.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fit {
    marks: Vec<Option<usize>>,
}

impl Fit {
    pub fn group(&self, number: usize) -> Option<(usize, usize)> {
        Some(((*self.marks.get(2 * number)?)?, (*self.marks.get(2 * number + 1)?)?))
    }

    pub fn start(&self) -> usize {
        self.group(0).map_or(0, |(start, _)| start)
    }

    pub fn end(&self) -> usize {
        self.group(0).map_or(0, |(_, end)| end)
    }
}

/// Reads an expression.
struct Reading<'a> {
    left: std::iter::Peekable<std::str::Chars<'a>>,
    names: Vec<(String, usize)>,
    groups: usize,
    point_is_all: bool,
}

impl Reading<'_> {
    fn next(&mut self) -> Made<char> {
        self.left.next().ok_or_else(|| "the expression ends too early".to_owned())
    }

    fn takes(&mut self, letter: char) -> bool {
        self.left.next_if_eq(&letter).is_some()
    }

    fn until(&mut self, end: char) -> Made<String> {
        let mut found = String::new();
        loop {
            match self.next()? {
                letter if letter == end => return Ok(found),
                letter => found.push(letter),
            }
        }
    }

    fn choices(&mut self) -> Made<Vec<Vec<Part>>> {
        let mut found = vec![Vec::new()];
        while let Some(&letter) = self.left.peek() {
            if letter == ')' {
                break;
            }
            if self.takes('|') {
                found.push(Vec::new());
                continue;
            }
            let part = self.part()?;
            let part = self.repeated(part);
            if let Some(choice) = found.last_mut() {
                choice.push(part);
            }
        }
        Ok(found)
    }

    fn repeated(&mut self, part: Part) -> Part {
        let (least, most) = match self.left.peek() {
            Some('*') => (0, None),
            Some('+') => (1, None),
            Some('?') => (0, Some(1)),
            _ => return part,
        };
        self.left.next();
        let greedy = !self.takes('?');
        Part::Repeat { least, most, greedy, what: Box::new(part) }
    }

    fn part(&mut self) -> Made<Part> {
        Ok(match self.next()? {
            '(' => self.group()?,
            '[' => Part::One(self.class()?),
            '^' => Part::Start,
            '.' if self.point_is_all => Part::One(Letters { kinds: Vec::new(), not: true }),
            '.' => Part::One(Letters { kinds: vec![Kind::Range('\n', '\n')], not: true }),
            '\\' => match self.next()? {
                'b' => Part::Edge,
                digit @ '1'..='9' => Part::Again(digit.to_digit(10).unwrap_or_default() as usize),
                letter => match escaped(letter)? {
                    Kind::Range(letter, _) => Part::Letter(letter),
                    kind => Part::One(Letters { kinds: vec![kind], not: false }),
                },
            },
            letter => Part::Letter(letter),
        })
    }

    fn class(&mut self) -> Made<Letters> {
        let mut found = Letters { not: self.takes('^'), kinds: Vec::new() };
        loop {
            let kind = match self.next()? {
                ']' if !found.kinds.is_empty() => return Ok(found),
                '\\' => {
                    let letter = self.next()?;
                    escaped(letter)?
                }
                letter => Kind::Range(letter, letter),
            };
            let kind = match kind {
                Kind::Range(first, _) if self.left.peek() == Some(&'-') => {
                    self.left.next();
                    match self.left.peek() {
                        Some(']') | None => {
                            found.kinds.push(Kind::Range('-', '-'));
                            kind
                        }
                        Some(_) => Kind::Range(first, self.next()?),
                    }
                }
                kind => kind,
            };
            found.kinds.push(kind);
        }
    }

    fn group(&mut self) -> Made<Part> {
        let mut number = None;
        if self.takes('?') {
            match self.next()? {
                ':' => {}
                'P' if self.takes('=') => {
                    let name = self.until(')')?;
                    return self.names.iter().find(|(own, _)| *own == name).map(|(_, number)| Part::Again(*number)).ok_or(format!("no group {name}"));
                }
                'P' if self.takes('<') => {
                    let name = self.until('>')?;
                    self.groups += 1;
                    number = Some(self.groups);
                    self.names.push((name, self.groups));
                }
                kind @ ('<' | '!' | '=') => {
                    let behind = kind == '<';
                    let wanted = if behind { self.next()? } else { kind } == '=';
                    let part = self.part()?;
                    let letters = match part {
                        Part::One(letters) => letters,
                        Part::Letter(letter) => Letters { kinds: vec![Kind::Range(letter, letter)], not: false },
                        _ => return Err("only one letter can be looked for before or behind".to_owned()),
                    };
                    return if self.takes(')') { Ok(Part::Look { behind, wanted, letters }) } else { Err("a group does not end".to_owned()) };
                }
                other => return Err(format!("a group of the kind {other} is not known")),
            }
        } else {
            self.groups += 1;
            number = Some(self.groups);
        }
        let choices = self.choices()?;
        if self.takes(')') { Ok(Part::Group(number, choices)) } else { Err("a group does not end".to_owned()) }
    }
}

fn escaped(letter: char) -> Made<Kind> {
    Ok(match letter {
        'w' => Kind::Word,
        's' => Kind::Space,
        'd' => Kind::Digit,
        'n' => Kind::Range('\n', '\n'),
        letter if letter.is_ascii_alphanumeric() => return Err(format!("\\{letter} is not known")),
        letter => Kind::Range(letter, letter),
    })
}

fn put(part: &Part, steps: &mut Vec<Step>) {
    match part {
        Part::Letter(letter) => steps.push(Step::Letter(*letter)),
        Part::One(letters) => steps.push(Step::One(letters.clone())),
        Part::Start => steps.push(Step::Start),
        Part::Edge => steps.push(Step::Edge),
        Part::Look { behind, wanted, letters } => steps.push(Step::Look { behind: *behind, wanted: *wanted, letters: letters.clone() }),
        Part::Again(group) => steps.push(Step::Again(*group)),
        Part::Group(number, choices) => {
            if let Some(number) = number {
                steps.push(Step::Mark(2 * number));
            }
            put_choices(choices, steps);
            if let Some(number) = number {
                steps.push(Step::Mark(2 * number + 1));
            }
        }
        Part::Repeat { least, most, greedy, what } => {
            (0..*least).for_each(|_| put(what, steps));
            let either = steps.len();
            steps.push(Step::Go(either + 1)); // replaced below, once its end is known
            put(what, steps);
            if most.is_none() {
                steps.push(Step::Go(either));
            }
            let end = steps.len();
            if let Some(step) = steps.get_mut(either) {
                *step = if *greedy { Step::Either(either + 1, end) } else { Step::Either(end, either + 1) };
            }
        }
    }
}

fn put_choices(choices: &[Vec<Part>], steps: &mut Vec<Step>) {
    let mut ends = Vec::new();
    for (number, choice) in (1..).zip(choices) {
        let either = steps.len();
        if number < choices.len() {
            steps.push(Step::Go(0));
        }
        choice.iter().for_each(|part| put(part, steps));
        if number < choices.len() {
            ends.push(steps.len());
            steps.push(Step::Go(0));
            let next = steps.len();
            if let Some(step) = steps.get_mut(either) {
                *step = Step::Either(either + 1, next);
            }
        }
    }
    let end = steps.len();
    for at in ends {
        if let Some(step) = steps.get_mut(at) {
            *step = Step::Go(end);
        }
    }
}

/// What to do once a way has failed.
enum Back {
    To(usize, usize),
    Mark(usize, Option<usize>),
}

impl Pattern {
    /// `any_capitals`: capitals make no difference. `point_is_all`: a point stands for the end of a line as well.
    pub fn new(text: &str, any_capitals: bool, point_is_all: bool) -> Made<Self> {
        let mut reading = Reading { left: text.chars().peekable(), names: Vec::new(), groups: 0, point_is_all };
        let choices = reading.choices().map_err(|why| format!("{text}: {why}"))?;
        if reading.left.next().is_some() {
            return Err(format!("{text}: a group ends that did not begin"));
        }
        let mut steps = Vec::new();
        put_choices(&choices, &mut steps);
        Ok(Self { steps, names: reading.names, groups: reading.groups, any_capitals })
    }

    pub fn groups(&self) -> usize {
        self.groups
    }

    /// The group of this name in a fit.
    pub fn named(&self, fit: &Fit, name: &str) -> Option<(usize, usize)> {
        fit.group(self.names.iter().find(|(own, _)| own == name)?.1)
    }

    fn one_of(&self, letters: &Letters, letter: char) -> bool {
        letters.has(letter) || self.any_capitals && !letters.not && letters.has(folded(letter))
    }

    fn same(&self, one: char, other: char) -> bool {
        one == other || self.any_capitals && folded(one) == folded(other)
    }

    /// Whether it fits from this place on, as Python's `match`.
    pub fn at(&self, text: &[char], start: usize) -> Option<Fit> {
        let mut marks = vec![None; 2 * (self.groups + 1)];
        let mut back = Vec::new();
        let (mut step, mut at) = (0, start);
        loop {
            let before = at.checked_sub(1).and_then(|before| text.get(before)).copied();
            let next = text.get(at).copied();
            let goes = match self.steps.get(step) {
                None => {
                    if let [first, last, ..] = marks.as_mut_slice() {
                        (*first, *last) = (Some(start), Some(at));
                    }
                    return Some(Fit { marks });
                }
                Some(Step::Letter(letter)) => next.filter(|next| self.same(*next, *letter)).map(|_| (step + 1, at + 1)),
                Some(Step::One(letters)) => next.filter(|next| self.one_of(letters, *next)).map(|_| (step + 1, at + 1)),
                Some(Step::Start) => (at == 0).then_some((step + 1, at)),
                Some(Step::Edge) => (before.is_some_and(is_word) != next.is_some_and(is_word)).then_some((step + 1, at)),
                Some(Step::Look { behind, wanted, letters }) => {
                    let found = if *behind { before } else { next }.is_some_and(|letter| self.one_of(letters, letter));
                    (found == *wanted).then_some((step + 1, at))
                }
                Some(Step::Mark(mark)) => {
                    if let Some(place) = marks.get_mut(*mark) {
                        back.push(Back::Mark(*mark, place.replace(at)));
                    }
                    Some((step + 1, at))
                }
                Some(Step::Again(group)) => {
                    let was = |mark: usize| marks.get(mark).copied().flatten();
                    was(2 * group).zip(was(2 * group + 1)).and_then(|(first, last)| {
                        let again = text.get(first..last)?;
                        let here = text.get(at..at + again.len())?;
                        here.iter().zip(again).all(|(one, other)| self.same(*one, *other)).then_some((step + 1, at + again.len()))
                    })
                }
                Some(Step::Either(first, second)) => {
                    back.push(Back::To(*second, at));
                    Some((*first, at))
                }
                Some(Step::Go(to)) => Some((*to, at)),
            };
            if let Some(on) = goes {
                (step, at) = on;
                continue;
            }
            loop {
                match back.pop()? {
                    Back::To(earlier, place) => {
                        (step, at) = (earlier, place);
                        break;
                    }
                    Back::Mark(mark, old) => {
                        if let Some(place) = marks.get_mut(mark) {
                            *place = old;
                        }
                    }
                }
            }
        }
    }

    /// Everywhere that it fits, from the start on, as Python's `finditer`. No expression of the rules fits nothing at all.
    pub fn all(&self, text: &[char]) -> Vec<Fit> {
        let (mut found, mut at) = (Vec::new(), 0);
        while at <= text.len() {
            match self.at(text, at) {
                Some(fit) => {
                    at = fit.end().max(at + 1);
                    found.push(fit);
                }
                None => at += 1,
            }
        }
        found
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::Pattern;

    fn found(pattern: &str, text: &str) -> Vec<Vec<Option<String>>> {
        let pattern = Pattern::new(pattern, false, false).unwrap();
        let letters: Vec<char> = text.chars().collect();
        let cut = |(first, last): (usize, usize)| letters.get(first..last).unwrap_or_default().iter().collect();
        pattern.all(&letters).iter().map(|fit| (0..=pattern.groups()).map(|group| fit.group(group).map(cut)).collect()).collect()
    }

    #[test]
    fn the_first_way_that_fits_wins() {
        let some = |words: &[&str]| words.iter().map(|word| Some((*word).to_owned())).collect::<Vec<_>>();
        assert_eq!(found("(a|ab)(c|bcd)?", "abcd"), [some(&["abcd", "a", "bcd"])]);
        assert_eq!(found("<.*?>", "<a><b>"), [some(&["<a>"]), some(&["<b>"])]);
        assert_eq!(found("<.*>", "<a><b>"), [some(&["<a><b>"])]);
        assert_eq!(found(r#"(?P<q>["'])(\w+)(?P=q)"#, r#""a' 'b'"#), [some(&["'b'", "'", "b"])]);
    }

    #[test]
    fn a_group_of_a_way_that_failed_is_forgotten() {
        assert_eq!(found("(a)?b|ac", "ac"), [[Some("ac".to_owned()), None]]);
    }

    #[test]
    fn what_stands_before_and_behind_is_looked_at_and_not_taken() {
        assert_eq!(found(r"(?<!\w)ab(?![0-9_])", "ab ab1 xab ab").len(), 2);
        assert_eq!(found(r"\bab\b", "ab-ab xab").len(), 2);
    }
}
