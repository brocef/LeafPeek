//! What the pictures of a recording show, by the words of `tasks/words.txt` (docs/recordings.md, "What a recording shows"). It is the field `shows` of the
//! recording's `about.json`:
//!
//! ```json
//! {"read_with": "0.5.0", "read": {"own-shop": [[1, 98]], "inventory": []}, "added": {"to-sell": [[49, 84]]}}
//! ```
//!
//! Each word that was looked for has the numbers of the pictures that show it, as ranges with both ends; none when it was not seen. LeafPeek's own words stand in
//! `read`, those that somebody said after looking in `added`. The numbers are those of the pictures' names, which a cut part keeps.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use files::Files;
use types::{Json, Object};

use crate::Problem;
use crate::cutting::change_about;
use crate::recording::{field, number, text};

const SHOWS: &str = "shows";

type Ranges = Vec<(u64, u64)>;

/// One whole picture of a recording.
#[derive(Debug, Clone, PartialEq)]
pub struct Numbered {
    pub number: u64,
    /// Seconds from the recording's beginning.
    pub time: f64,
    pub size: (u64, u64),
}

/// The pictures of a recording's entries, in their order. One whose name is no number is left out, since no word can be kept for it.
pub fn pictures<'a>(entries: impl IntoIterator<Item = &'a Json>) -> Result<Vec<Numbered>, Problem> {
    let mut found = Vec::new();
    for entry in entries {
        if text(entry, "type")? != "frame" || entry.get("file").is_none() {
            continue;
        }
        let Some(number_of) = number_of(text(entry, "file")?) else { continue };
        let drawing = field(entry, "drawing")?;
        found.push(Numbered { number: number_of, time: number(entry, "t")?, size: (number(drawing, "width")? as u64, number(drawing, "height")? as u64) });
    }
    Ok(found)
}

/// The number in a picture's name: 49 of `frames/000049.png`.
pub fn number_of(file: &str) -> Option<u64> {
    let name = file.rsplit('/').next()?.rsplit_once('.')?.0;
    name.bytes().all(|digit| digit.is_ascii_digit()).then(|| name.parse().ok()).flatten()
}

/// Numbers as ranges, such as 1 to 3 and 7 to 7 for 1, 2, 3 and 7.
pub fn ranges(numbers: &BTreeSet<u64>) -> Ranges {
    let mut found = Ranges::new();
    for &number in numbers {
        match found.last_mut() {
            Some((_, last)) if number == last.saturating_add(1) => *last = number,
            _ => found.push((number, number)),
        }
    }
    found
}

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Shown {
    /// The version of LeafPeek that read it; None when only somebody's words are there.
    pub read_with: Option<String>,
    read: BTreeMap<String, Ranges>,
    added: BTreeMap<String, Ranges>,
}

fn damaged() -> Problem {
    Problem::Recording(format!("the recording is damaged: {SHOWS} in its about.json is not as LeafPeek writes it"))
}

fn words_of(shows: &Object, name: &str) -> Result<BTreeMap<String, Ranges>, Problem> {
    let Some(words) = shows.get(name) else { return Ok(BTreeMap::new()) };
    let ends = |range: &Json| match range.list()? {
        [from, to] => Some((u64::try_from(from.whole()?).ok()?, u64::try_from(to.whole()?).ok()?)),
        _ => None,
    };
    let word = |(word, ranges): (&str, &Json)| Some((word.to_owned(), ranges.list()?.iter().map(ends).collect::<Option<_>>()?));
    words.object().and_then(|words| words.iter().map(word).collect()).ok_or_else(damaged)
}

fn written(words: &BTreeMap<String, Ranges>) -> Object {
    let range = |&(from, to): &(u64, u64)| Json::List(vec![(from as i64).into(), (to as i64).into()]);
    words.iter().fold(Object::new(), |found, (word, ranges)| found.with(word.as_str(), Json::List(ranges.iter().map(range).collect())))
}

impl Shown {
    /// What the recording's header says, as `read_entries` gives it: a cut part has it in the header itself. None when nobody has looked yet.
    pub fn of(header: &Json) -> Result<Option<Self>, Problem> {
        let Some(shows) = header.get(SHOWS) else { return Ok(None) };
        let shows = shows.object().ok_or_else(damaged)?;
        let read_with = shows.get("read_with").and_then(Json::text).map(str::to_owned);
        Ok(Some(Self { read_with, read: words_of(shows, "read")?, added: words_of(shows, "added")? }))
    }

    /// Somebody or LeafPeek has looked for the word in this recording.
    pub fn looked_for(&self, word: &str) -> bool {
        self.read.contains_key(word) || self.added.contains_key(word)
    }

    /// Whether this very picture shows the word.
    pub fn shows(&self, word: &str, picture: u64) -> bool {
        let added = self.added.get(word);
        if added.is_some_and(Vec::is_empty) {
            return false; // somebody looked and it is not there, whatever LeafPeek read
        }
        [self.read.get(word), added].into_iter().flatten().flatten().any(|&(from, to)| (from..=to).contains(&picture))
    }

    /// Somebody said of this word where it is, or that it is not there.
    pub fn is_said(&self, word: &str) -> bool {
        self.added.contains_key(word)
    }

    /// The pictures that each show all the words.
    pub fn together<'a>(&self, words: impl IntoIterator<Item = &'a str> + Clone, among: &[Numbered]) -> BTreeSet<u64> {
        among.iter().map(|picture| picture.number).filter(|picture| words.clone().into_iter().all(|word| self.shows(word, *picture))).collect()
    }

    /// Every word that was looked for, in the order of the alphabet.
    pub fn words(&self) -> BTreeSet<&str> {
        self.read.keys().chain(self.added.keys()).map(String::as_str).collect()
    }

    /// What LeafPeek has read now takes the place of what it read before. What somebody said stays.
    pub fn read_again(&mut self, version: &str, found: &BTreeMap<String, BTreeSet<u64>>) {
        self.read_with = Some(version.to_owned());
        self.read = found.iter().map(|(word, pictures)| (word.clone(), ranges(pictures))).collect();
    }

    /// Somebody saw the words in these pictures.
    pub fn add(&mut self, words: &BTreeSet<String>, pictures: &BTreeSet<u64>) {
        for word in words {
            let own = self.added.entry(word.clone()).or_default();
            let all = own.iter().flat_map(|&(from, to)| from..=to).chain(pictures.iter().copied()).collect();
            *own = ranges(&all);
        }
    }

    /// Somebody looked, and the words are in no picture. It takes back what was added before, and counts for more than what LeafPeek reads.
    pub fn not_seen(&mut self, words: &BTreeSet<String>) {
        self.added.extend(words.iter().map(|word| (word.clone(), Ranges::new())));
    }

    /// Changes what is kept with the recording, as it is at this moment: somebody may have added words since the recording was opened. Gives what is kept now.
    pub fn change(files: &dyn Files, recording: &Path, change: impl FnOnce(&mut Self)) -> Result<Self, Problem> {
        change_about(files, recording, |header, about| {
            let mut shown = Self::of(header)?.unwrap_or_default();
            change(&mut shown);
            // What a later LeafPeek keeps there too stays
            let mut shows = header.get(SHOWS).and_then(Json::object).cloned().unwrap_or_default();
            shows.set("read_with", shown.read_with.as_deref().map_or(Json::Null, Json::from));
            shows.set("read", written(&shown.read));
            shows.set("added", written(&shown.added));
            about.set(SHOWS, shows);
            Ok(shown)
        })
    }
}
