//! The words behind `leafpeek`: what each command takes, its help, and what is said of a wrong word. It is the part of Python's argparse that LeafPeek's
//! commands use, with the same texts and exit codes. Follows the module `argparse` of Python 3.14.
//!
//! As there, an option may be shortened (`--over` for `--overlay`), its value may follow after `=`, and what stands behind `--` is no option.

mod help;
mod wrap;

use std::collections::BTreeMap;
use std::path::{Component, Path, PathBuf};

use python::json::repr_text;
use python::{is_digit, is_space};

pub use help::{help, usage};

/// The exit code for words that a command does not understand.
const WRONG: i32 = 2;

/// How many words an argument takes.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Count {
    /// Only an option has none: it is there or not.
    None,
    One,
    Optional,
    Any,
    Some,
    /// So many, no more and no less. An option's stand-in names them all.
    Exactly(usize),
    /// The name of a command, and everything behind it.
    Command,
}

/// What a word must be.
#[derive(Debug, Clone, Copy)]
pub enum Kind {
    Text,
    /// A file or folder, written as Python's `Path` does: without a "." or a second "/" in it, and "." when empty.
    Path,
    Whole,
    /// A whole number in which commas may stand; the text is its name in the message about a wrong one.
    WholeWithCommas(&'static str),
    Number,
    /// A whole number from one to another, whose message says so.
    Within(i64, i64),
}

/// What becomes of the words.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Act {
    Store,
    /// Given again, it adds to what is there.
    Add,
    Help,
    Version(String),
}

#[derive(Debug, Clone, PartialEq)]
pub enum Value {
    Missing,
    Yes(bool),
    Text(String),
    Whole(i128),
    Number(f64),
    Many(Vec<Self>),
}

#[derive(Debug, Clone)]
pub struct Argument {
    /// An option's names; none for an argument that goes by its place.
    pub names: Vec<&'static str>,
    pub dest: &'static str,
    pub count: Count,
    pub kind: Kind,
    pub act: Act,
    pub choices: Vec<&'static str>,
    pub metavar: Option<&'static str>,
    pub help: String,
    /// Left out of the help.
    pub hidden: bool,
    pub required: bool,
    pub default: Value,
    /// The parsers behind the name of a command.
    pub commands: Vec<Parser>,
}

/// One command, or the program itself.
#[derive(Debug, Clone)]
pub struct Parser {
    pub name: &'static str,
    /// The program with the commands before, as the usage names it.
    pub program: String,
    pub description: String,
    /// What the list of commands says of it.
    pub listed: String,
    pub arguments: Vec<Argument>,
}

impl Argument {
    fn new(names: Vec<&'static str>, dest: &'static str, count: Count, help: &str) -> Self {
        let required = names.is_empty() && !matches!(count, Count::Optional | Count::Any | Count::Command);
        Self {
            names,
            dest,
            count,
            kind: Kind::Text,
            act: Act::Store,
            choices: Vec::new(),
            metavar: None,
            help: help.to_owned(),
            hidden: false,
            required,
            default: Value::Missing,
            commands: Vec::new(),
        }
    }

    /// An argument that goes by its place.
    pub fn place(dest: &'static str, count: Count, help: &str) -> Self {
        Self::new(Vec::new(), dest, count, help)
    }

    /// An option with a value.
    pub fn option(name: &'static str, dest: &'static str, kind: Kind, help: &str) -> Self {
        Self { kind, ..Self::new(vec![name], dest, Count::One, help) }
    }

    /// An option that is given or not.
    pub fn flag(name: &'static str, dest: &'static str, help: &str) -> Self {
        Self { default: Value::Yes(false), ..Self::new(vec![name], dest, Count::None, help) }
    }

    /// The place for a command's name.
    pub fn commands(dest: &'static str, metavar: &'static str, required: bool, commands: Vec<Parser>) -> Self {
        let choices = commands.iter().map(|command| command.name).collect();
        Self { metavar: Some(metavar), required, choices, commands, ..Self::new(Vec::new(), dest, Count::Command, "") }
    }

    /// Its name in a message.
    fn said(&self) -> String {
        if self.names.is_empty() { self.metavar.unwrap_or(self.dest).to_owned() } else { self.names.join("/") }
    }
}

/// The program ends here, having printed this.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Exit {
    pub code: i32,
    pub output: String,
    pub errors: String,
}

/// What the words gave, by the arguments' `dest`.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct Given(pub BTreeMap<&'static str, Value>);

impl Given {
    pub fn is(&self, name: &str) -> bool {
        self.0.get(name) == Some(&Value::Yes(true))
    }

    pub fn text(&self, name: &str) -> Option<&str> {
        match self.0.get(name) {
            Some(Value::Text(text)) => Some(text),
            _ => None,
        }
    }

    pub fn whole(&self, name: &str) -> Option<i128> {
        match self.0.get(name) {
            Some(Value::Whole(number)) => Some(*number),
            _ => None,
        }
    }

    pub fn number(&self, name: &str) -> Option<f64> {
        match self.0.get(name) {
            Some(Value::Number(number)) => Some(*number),
            _ => None,
        }
    }

    /// None when an option was not given at all.
    pub fn texts(&self, name: &str) -> Option<Vec<&str>> {
        match self.0.get(name) {
            Some(Value::Many(many)) => Some(many.iter().filter_map(|value| if let Value::Text(text) = value { Some(text.as_str()) } else { None }).collect()),
            _ => None,
        }
    }
}

/// What is wrong with the words: the argument's name, if it is about one, and why; or the end of the program.
enum Stop {
    Wrong(Option<String>, String),
    Exit(Exit),
}

fn wrong<T>(why: impl Into<String>) -> Result<T, Stop> {
    Err(Stop::Wrong(None, why.into()))
}

fn wrong_with<T>(argument: &Argument, why: impl Into<String>) -> Result<T, Stop> {
    Err(Stop::Wrong(Some(argument.said()), why.into()))
}

/// What a word is by its look: `O` an option, `A` anything else, `-` the first `--`, behind which everything is an `A`.
type Look = u8;

/// A row of looks that an argument takes: any of these, at least and at most so many.
type Row = (&'static [Look], usize, usize);

const MANY: usize = usize::MAX;

/// What an argument takes. Follows `_get_nargs_pattern`.
fn rows(argument: &Argument) -> Vec<Row> {
    let dashes: Row = (b"-", 0, MANY);
    if !argument.names.is_empty() {
        return vec![match argument.count {
            Count::None => (b"A", 0, 0),
            Count::One => (b"A", 1, 1),
            Count::Optional => (b"A", 0, 1),
            Count::Any => (b"A", 0, MANY),
            Count::Some | Count::Command => (b"A", 1, MANY),
            Count::Exactly(count) => (b"A", count, count),
        }];
    }
    match argument.count {
        Count::None => vec![dashes],
        Count::One => vec![dashes, (b"A", 1, 1), dashes],
        Count::Optional => vec![dashes, (b"A", 0, 1), dashes],
        Count::Any => vec![dashes, (b"A-", 0, MANY)],
        Count::Some => vec![dashes, (b"A", 1, 1), (b"A-", 0, MANY)],
        Count::Exactly(count) => vec![(b"A-", count, count)],
        Count::Command => vec![dashes, (b"A", 1, 1), (b"-AO", 0, MANY)],
    }
}

/// How many looks each row takes, each as many as possible as long as the later ones still fit, as in a pattern.
fn fit(rows: &[Row], looks: &[Look]) -> Option<Vec<usize>> {
    let Some(((any, least, most), later)) = rows.split_first() else { return Some(Vec::new()) };
    let longest = looks.iter().take(*most).take_while(|look| any.contains(look)).count();
    (*least..=longest).rev().find_map(|taken| {
        let mut rest = fit(later, looks.get(taken..)?)?;
        rest.insert(0, taken);
        Some(rest)
    })
}

/// How many words an option takes of those that follow it.
fn taken_by(argument: &Argument, looks: &[Look]) -> Result<usize, Stop> {
    match fit(&rows(argument), looks) {
        Some(taken) => Ok(taken.iter().sum()),
        None if argument.count == Count::One => wrong_with(argument, "expected one argument"),
        None if let Count::Exactly(count) = argument.count => wrong_with(argument, format!("expected {count} arguments")),
        None => wrong_with(argument, "expected at least one argument"),
    }
}

/// What an option could be: the argument (None for an unknown one), its full name, whether a `=` stood there, and the value given with it.
struct Option_<'a> {
    argument: Option<&'a Argument>,
    name: String,
    equals: bool,
    value: Option<String>,
}

/// A text as Python's `int` reads it, but for the digits of other scripts.
fn whole(text: &str) -> Option<i128> {
    plain(text)?.parse().ok()
}

fn number(text: &str) -> Option<f64> {
    plain(text)?.parse().ok()
}

fn path(word: &str) -> String {
    let parts = Path::new(word).components().filter(|part| *part != Component::CurDir);
    let path = parts.collect::<PathBuf>().to_string_lossy().into_owned();
    if path.is_empty() { ".".to_owned() } else { path }
}

/// Without the spaces around it, and without the `_` that may stand between two digits.
fn plain(text: &str) -> Option<String> {
    let text = text.trim_matches(is_space);
    let digit = |letter: Option<char>| letter.is_some_and(|letter| letter.is_ascii_digit());
    let stands_well =
        |(at, _): (usize, &str)| digit(text.get(..at).and_then(|before| before.chars().next_back())) && digit(text.get(at + 1..).and_then(|after| after.chars().next()));
    text.match_indices('_').all(stands_well).then(|| text.replace('_', ""))
}

fn value_of(argument: &Argument, word: &str) -> Result<Value, Stop> {
    let (found, kind) = match argument.kind {
        Kind::Text => (Some(Value::Text(word.to_owned())), "str"),
        Kind::Path => (Some(Value::Text(path(word))), "Path"),
        Kind::Whole => (whole(word).map(Value::Whole), "int"),
        Kind::WholeWithCommas(name) => (whole(&word.replace(',', "")).map(Value::Whole), name),
        Kind::Number => (number(word).map(Value::Number), "float"),
        Kind::Within(low, high) => {
            let said = match whole(word) {
                Some(number) if (low.into()..=high.into()).contains(&number) => return Ok(Value::Whole(number)),
                Some(number) => number.to_string(),
                None => repr_text(word),
            };
            return wrong_with(argument, format!("must be a whole number from {low} to {high}, not {said}"));
        }
    };
    match found {
        Some(value) => Ok(value),
        None => wrong_with(argument, format!("invalid {kind} value: {}", repr_text(word))),
    }
}

fn check(argument: &Argument, word: &str) -> Result<(), Stop> {
    if argument.choices.is_empty() || argument.choices.contains(&word) {
        return Ok(());
    }
    let choices: Vec<String> = argument.choices.iter().map(|choice| repr_text(choice)).collect();
    wrong_with(argument, format!("invalid choice: {} (choose from {})", repr_text(word), choices.join(", ")))
}

impl Parser {
    pub fn new(program: &str, name: &'static str, description: &str, arguments: Vec<Argument>) -> Self {
        let help = Argument { act: Act::Help, ..Argument::new(vec!["-h", "--help"], "help", Count::None, "show this help message and exit") };
        Self { name, program: program.to_owned(), description: description.to_owned(), listed: description.to_owned(), arguments: std::iter::once(help).chain(arguments).collect() }
    }

    /// What the words mean. `width` is the terminal's, for the help. The error is the end of the program, with what it prints. Follows `parse_args`.
    pub fn parse(&self, words: &[String], width: usize) -> Result<Given, Exit> {
        let (given, unknown) = self.known(words, width)?;
        if unknown.is_empty() { Ok(given) } else { Err(self.error(&format!("unrecognized arguments: {}", unknown.join(" ")), width)) }
    }

    fn error(&self, why: &str, width: usize) -> Exit {
        Exit { code: WRONG, output: String::new(), errors: format!("{}{}: error: {why}\n", usage(self, width), self.program) }
    }

    /// What the words mean, and those that nothing here takes. Follows `parse_known_args`.
    fn known(&self, words: &[String], width: usize) -> Result<(Given, Vec<String>), Exit> {
        Reading::new(self, words, width).read().map_err(|stop| match stop {
            Stop::Exit(exit) => exit,
            Stop::Wrong(None, why) => self.error(&why, width),
            Stop::Wrong(Some(name), why) => self.error(&format!("argument {name}: {why}"), width),
        })
    }

    fn options(&self) -> impl Iterator<Item = (&'static str, &Argument)> {
        self.arguments.iter().flat_map(|argument| argument.names.iter().map(move |name| (*name, argument)))
    }

    /// What the word could be as an option; None when it is none. Follows `_parse_optional`.
    fn option(&self, word: &str) -> Option<Vec<Option_<'_>>> {
        if !word.starts_with('-') {
            return None;
        }
        let found = |name: &str, argument, equals, value: Option<&str>| Option_ { argument, name: name.to_owned(), equals, value: value.map(str::to_owned) };
        if let Some((name, argument)) = self.options().find(|(name, _)| *name == word) {
            return Some(vec![found(name, Some(argument), false, None)]);
        }
        if word.len() == 1 {
            return None;
        }
        let (before, value) = word.split_once('=').map_or((word, None), |(before, value)| (before, Some(value)));
        if let Some((name, argument)) = self.options().find(|(name, _)| value.is_some() && *name == before) {
            return Some(vec![found(name, Some(argument), true, value)]);
        }
        let (short, behind) = python::split_at(word, 2);
        let could = |(name, argument): (&'static str, _)| {
            if !word.starts_with("--") && name == short {
                return Some(found(name, Some(argument), false, Some(behind)));
            }
            name.starts_with(before).then(|| found(name, Some(argument), value.is_some(), value))
        };
        let options: Vec<_> = self.options().filter_map(could).collect();
        if !options.is_empty() {
            return Some(options);
        }
        let rest = word.get(1..).unwrap_or_default();
        let negative = rest.strip_prefix('.').unwrap_or(rest).starts_with(is_digit);
        // What has a space in it was meant as a text; else it is an option that is not known here
        (!negative && !word.contains(' ')).then(|| vec![found(word, None, false, None)])
    }
}

/// One reading of the words by one parser. Follows `_parse_known_args`.
struct Reading<'a> {
    parser: &'a Parser,
    words: &'a [String],
    width: usize,
    looks: Vec<Look>,
    options: BTreeMap<usize, Vec<Option_<'a>>>,
    /// The arguments by place that still wait for their words.
    places: Vec<&'a Argument>,
    /// The `dest` of those that had their turn.
    seen: Vec<&'static str>,
    given: Given,
    unknown: Vec<String>,
    /// What a command behind this one did not know. It is told after `unknown`.
    unknown_later: Vec<String>,
}

impl<'a> Reading<'a> {
    fn new(parser: &'a Parser, words: &'a [String], width: usize) -> Self {
        let (mut looks, mut options) = (Vec::new(), BTreeMap::new());
        for (at, word) in words.iter().enumerate() {
            looks.push(if looks.contains(&b'-') {
                b'A'
            } else if word == "--" {
                b'-'
            } else if let Some(could) = parser.option(word) {
                options.insert(at, could);
                b'O'
            } else {
                b'A'
            });
        }
        let defaults = parser.arguments.iter().filter(|argument| argument.act == Act::Store || argument.act == Act::Add);
        Self {
            places: parser.arguments.iter().filter(|argument| argument.names.is_empty()).collect(),
            given: Given(defaults.map(|argument| (argument.dest, argument.default.clone())).collect()),
            seen: Vec::new(),
            unknown: Vec::new(),
            unknown_later: Vec::new(),
            parser,
            words,
            width,
            looks,
            options,
        }
    }

    fn read(mut self) -> Result<(Given, Vec<String>), Stop> {
        let mut at = 0;
        while let Some(next) = self.options.range(at..).next().map(|(next, _)| *next) {
            if at != next {
                let end = self.take_places(at)?;
                if end > at {
                    at = end;
                    continue;
                }
            }
            self.unknown.extend(self.words.iter().take(next).skip(at).cloned());
            at = self.take_option(next)?;
        }
        let end = self.take_places(at)?;
        self.unknown.extend(self.words.iter().skip(end).cloned());
        let missing: Vec<String> = self.parser.arguments.iter().filter(|argument| argument.required && !self.seen.contains(&argument.dest)).map(Argument::said).collect();
        if !missing.is_empty() {
            return wrong(format!("the following arguments are required: {}", missing.join(", ")));
        }
        self.unknown.append(&mut self.unknown_later);
        Ok((self.given, self.unknown))
    }

    /// Gives the words from here on to as many of the waiting arguments as possible. Where that ends.
    fn take_places(&mut self, from: usize) -> Result<usize, Stop> {
        let looks = self.looks.get(from..).unwrap_or_default();
        let fitting = (1..=self.places.len()).rev().find_map(|number| {
            let each: Vec<Vec<Row>> = self.places.iter().take(number).map(|argument| rows(argument)).collect();
            let mut taken = fit(&each.concat(), looks)?.into_iter();
            let mut counts: Vec<usize> = each.iter().map(|rows| taken.by_ref().take(rows.len()).sum()).collect();
            // Before an option, an argument that got nothing waits: its words may stand behind the option
            if looks.get(counts.iter().sum::<usize>()) == Some(&b'O') {
                while counts.pop_if(|count| *count == 0).is_some() {}
            }
            Some(counts)
        });
        let mut at = from;
        for count in fitting.unwrap_or_default() {
            let argument = self.places.remove(0);
            let mut own: Vec<String> = self.words.iter().skip(at).take(count).cloned().collect();
            let looks = self.looks.iter().skip(at).take(count);
            let dashes = if argument.count == Count::Command { looks.take(1).position(|look| *look == b'-') } else { looks.clone().position(|look| *look == b'-') };
            if dashes.is_some()
                && let Some(first) = own.iter().position(|word| word == "--")
            {
                own.remove(first);
            }
            at += count;
            self.act(argument, &own)?;
        }
        Ok(at)
    }

    /// The option at this place, with the words that belong to it. Where that ends.
    fn take_option(&mut self, at: usize) -> Result<usize, Stop> {
        let word = self.words.get(at).cloned().unwrap_or_default();
        let mut could = self.options.remove(&at).unwrap_or_default();
        if could.len() > 1 {
            let names: Vec<&str> = could.iter().map(|option| option.name.as_str()).collect();
            return wrong(format!("ambiguous option: {word} could match {}", names.join(", ")));
        }
        let Some(Option_ { argument: Some(mut argument), name, mut equals, mut value }) = could.pop() else {
            self.unknown.push(word);
            return Ok(at + 1);
        };
        let mut before = Vec::new();
        let (own, end) = loop {
            let Some(with) = &value else {
                let looks = self.looks.get(at + 1..).unwrap_or_default();
                let end = at + 1 + taken_by(argument, looks)?;
                break (self.words.iter().take(end).skip(at + 1).cloned().collect(), end);
            };
            if taken_by(argument, b"A")? == 1 {
                break (vec![with.clone()], at + 1);
            }
            // Short options that take no value may stand together: -ab is -a -b
            let Some(first) = with.chars().next().filter(|first| !name.starts_with("--") && !equals && *first != '-') else {
                return wrong_with(argument, format!("ignored explicit argument {}", repr_text(with)));
            };
            let next = format!("-{first}");
            let Some((_, following)) = self.parser.options().find(|(name, _)| *name == next) else {
                self.unknown.push(format!("-{with}"));
                break (Vec::new(), at + 1);
            };
            before.push(argument);
            argument = following;
            let rest = with.get(first.len_utf8()..).unwrap_or_default().to_owned();
            equals = rest.starts_with('=');
            value = (!rest.is_empty()).then(|| rest.strip_prefix('=').unwrap_or(&rest).to_owned());
        };
        before.into_iter().try_for_each(|argument| self.act(argument, &[]))?;
        self.act(argument, &own)?;
        Ok(end)
    }

    /// Does what the argument is there for with its words. Follows `take_action` and `_get_values`.
    fn act(&mut self, argument: &'a Argument, words: &[String]) -> Result<(), Stop> {
        self.seen.push(argument.dest);
        let output = match &argument.act {
            Act::Help => help(self.parser, self.width),
            Act::Version(version) => format!("{version}\n"),
            Act::Store | Act::Add => return self.keep(argument, words),
        };
        Err(Stop::Exit(Exit { code: 0, output, errors: String::new() }))
    }

    fn keep(&mut self, argument: &'a Argument, words: &[String]) -> Result<(), Stop> {
        let value = match (argument.count, words) {
            (Count::None, _) => Value::Yes(true),
            (Count::Command, [name, behind @ ..]) => {
                check(argument, name)?;
                if let Some(command) = argument.commands.iter().find(|command| command.name == name) {
                    let (given, unknown) = command.known(behind, self.width).map_err(Stop::Exit)?;
                    self.given.0.extend(given.0);
                    self.unknown_later.extend(unknown);
                }
                Value::Text(name.clone())
            }
            (Count::One | Count::Optional, [word]) => {
                let value = value_of(argument, word)?;
                check(argument, word)?;
                value
            }
            (Count::Any, []) if argument.names.is_empty() => Value::Many(Vec::new()),
            (Count::Any | Count::Some | Count::Exactly(_), words) => {
                let many = words.iter().map(|word| value_of(argument, word)).collect::<Result<Vec<_>, _>>()?;
                words.iter().try_for_each(|word| check(argument, word))?;
                Value::Many(many)
            }
            _ => argument.default.clone(),
        };
        let before = self.given.0.remove(argument.dest);
        let value = match (&argument.act, before, value) {
            (Act::Add, Some(Value::Many(mut before)), Value::Many(more)) => {
                before.extend(more);
                Value::Many(before)
            }
            (Act::Add, Some(Value::Many(mut before)), one) => {
                before.push(one);
                Value::Many(before)
            }
            (Act::Add, _, Value::Many(more)) => Value::Many(more),
            (Act::Add, _, one) => Value::Many(vec![one]),
            (_, _, value) => value,
        };
        self.given.0.insert(argument.dest, value);
        Ok(())
    }
}
