//! What lines of bold letters teach, whose texts are not certain: the names of descriptions, and the values of their stats. Follows the learner of
//! `leafpeek/tools/description_font.py`.
//!
//! A line is cut at the gaps of each text that it can show: its words at the widest gaps, and each word's pieces of ink into its letters (`groups`). A text fits
//! when every letter that it already knows has the same ink and each new letter has one ink throughout. A line is taken only when exactly one text fits, in
//! exactly one way; lines left are tried again after the others have taught more letters. A letter's ink is learned only when lines of two different texts
//! agree on it, since a picture can name the wrong item, and a wrong label is rarely repeated with another name. The spacing is learned from the gaps between
//! neighbouring letters, all of them solved together. Nothing is written when a letter would get two inks, a pair two gaps, or the gaps no spacing at all.

use std::collections::{BTreeMap, BTreeSet};

use picture::Mask;
use picture::spacing::{Edge, SPACES, solve};
use python::json::repr_text;
use reader::descriptions::shown_forms;
use reader::tables::items;
use types::{Json, Object};

use super::groups::{self, Cannot, Known, Pieces, Placed, is_pair};
use super::letter_files::rows;

/// The two sizes of bold letters.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Size {
    /// The names' letters.
    Bold14,
    /// The stat values' letters.
    Bold12,
}

impl Size {
    /// The rows of its letters.
    fn height(self) -> usize {
        match self {
            Self::Bold14 => 13,
            Self::Bold12 => 11,
        }
    }

    /// The Mac's space, taken when the pictures do not settle the space's width.
    fn space(self) -> i32 {
        match self {
            Self::Bold14 => 4,
            Self::Bold12 => 3,
        }
    }
}

/// Looking further than two ways is not needed: a line is taken only with exactly one.
pub const MOST_GROUPINGS: usize = 2;
/// Ways that one text may fit a line that are compared with the lines taken; with more, the line stays unsettled.
const MOST_COMPARED: usize = 200;
const SEVERAL: &str = "several fit";
/// What the line "Attack Speed" of a description shows: one of these.
const SPEEDS: [&str; 5] = ["Average", "Fast", "Slow", "Very Fast", "Very Slow"];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Line {
    pub ink: Mask,
    /// The texts that it can show.
    pub candidates: Vec<String>,
    /// Where it came from, for the report.
    pub label: String,
    /// Of a stat's value: whether the texts came from the tables (a Type, or an unchanged stat's standard) rather than from the line's own ink.
    pub table: bool,
    /// Of a stat's value: the IDs of the item that the description names.
    pub item: Vec<i64>,
    /// Of a name: whether it may end in "(+N)", as an improved item's does. No table and no list shows the N, so only a line in the repository, whose N was typed
    /// from its picture, may have one.
    pub improved: bool,
}

impl Line {
    fn is_speed(&self) -> bool {
        !self.candidates.is_empty() && self.candidates.iter().all(|text| SPEEDS.contains(&text.as_str()))
    }
}

/// Why nothing may be written.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Stop {
    /// What the pictures teach does not agree with itself.
    Clash(String),
    /// A text has an empty word.
    Empty(String),
}

fn clash<T>(why: impl Into<String>) -> Result<T, Stop> {
    Err(Stop::Clash(why.into()))
}

/// What an improved item's name ends in: " (+N)".
pub fn improvement(name: &str) -> Option<&str> {
    let start = name.rfind(" (+")?;
    let digits = name.get(start + 3..)?.strip_suffix(')')?;
    name.get(start..).filter(|_| !digits.is_empty() && digits.chars().all(python::is_digit))
}

fn plain(name: &str) -> &str {
    improvement(name).and_then(|end| name.strip_suffix(end)).unwrap_or(name)
}

/// How the letters of a line lie: for each word, its entries.
pub type Grouping = Vec<Vec<Placed>>;

/// The pieces of ink of each word; None when the spaces are not the widest gaps, or a word has fewer pieces than letters. With `pairs`, a word may have one piece
/// less: two of its letters may touch. Follows `_words`.
fn words(ink: &Mask, text: &str, pairs: bool) -> Result<Option<Vec<Pieces>>, Stop> {
    let found = match groups::words(ink, text) {
        Ok((found, _)) => found,
        Err(Cannot::Empty(why)) => return Err(Stop::Empty(why)),
        Err(Cannot::Cut(_)) => return Ok(None),
    };
    let short = found.iter().zip(text.split(' ')).any(|(pieces, word)| pieces.len() + usize::from(pairs) < word.chars().count());
    Ok((!short).then_some(found))
}

/// Looks for the ways in which a line's words can lie.
struct Ways<'a> {
    ink: &'a Mask,
    known: &'a Known,
    pairs: bool,
    most: usize,
    found: Vec<Grouping>,
}

impl Ways<'_> {
    fn extend(&mut self, left: &[(Pieces, &str)], inks: &Known, done: &[Vec<Placed>]) {
        let Some(((pieces, word), rest)) = left.split_first() else { return self.found.push(done.to_vec()) };
        let (ink, known, pairs) = (self.ink, self.known, self.pairs);
        let mut tell = |placed: Vec<Placed>| {
            let mut inks = inks.clone();
            placed.iter().for_each(|one| inks.set(&one.entry, one.ink(ink)));
            self.extend(rest, &inks, &[done, &[placed]].concat());
            self.found.len() < self.most
        };
        if pairs {
            groups::settled(ink, pieces, word, &[known, inks], &mut tell);
        } else {
            groups::groupings(ink, pieces, word, &[known, inks], false, &mut tell);
        }
    }
}

/// Up to `most` ways in which the text fits the line, or None when it cannot be cut so at all. With `pairs`, a word that no grouping of single letters fits may
/// have two letters that touch. Follows `_fits`.
pub fn fits(ink: &Mask, text: &str, known: &Known, pairs: bool, most: usize) -> Result<Option<Vec<Grouping>>, Stop> {
    let Some(pieces) = words(ink, text, pairs)? else { return Ok(None) };
    let left: Vec<_> = pieces.into_iter().zip(text.split(' ')).collect();
    let mut ways = Ways { ink, known, pairs, most, found: Vec::new() };
    ways.extend(&left, &Known::default(), &[]);
    Ok(Some(ways.found))
}

/// Each text once, in the order of the first ones.
fn once(all: impl IntoIterator<Item = String>) -> Vec<String> {
    let mut found = Vec::new();
    for one in all {
        if !found.contains(&one) {
            found.push(one);
        }
    }
    found
}

/// The texts that the line can show, or why it has none. Follows `_names`.
fn names(line: &Line, size: Size) -> Result<Vec<String>, &'static str> {
    let candidates = once(line.candidates.iter().cloned());
    if size == Size::Bold12 {
        return if candidates.is_empty() { Err("no label") } else { Ok(candidates) };
    }
    let mut forms = Vec::new();
    for name in &candidates {
        // An improved item's name is looked up, and its gender found, without the "(+N)", which is put back after both
        let end = improvement(name).filter(|_| line.improved).unwrap_or_default();
        let bare = name.strip_suffix(end).unwrap_or(name);
        if items::known(bare, None) && !name.ends_with("...") {
            // The line shows "(M)" or "(F)" after the name of equipment that only one gender can wear, though the row does not
            forms.extend(shown_forms(bare).into_iter().map(|form| form + end));
        }
    }
    if forms.is_empty() { Err("not in the table") } else { Ok(once(forms)) }
}

/// The text that the line shows and how its letters lie, or why it cannot be taken (yet). With `pairs`, when no text fits with single letters, two letters of a
/// word may touch. Follows `_settle`.
fn settle(line: &Line, known: &Known, pairs: bool, size: Size) -> Result<Result<(String, Grouping), String>, Stop> {
    let names = match names(line, size) {
        Ok(names) => names,
        Err(why) => return Ok(Err(why.to_owned())),
    };
    let (mut touching, mut fitting) = (true, Vec::new());
    for name in &names {
        let found = fits(&line.ink, name, known, false, MOST_GROUPINGS)?;
        touching &= found.is_none();
        fitting.extend(found.filter(|found| !found.is_empty()).map(|found| (name, found)));
    }
    if fitting.is_empty() && pairs {
        for name in &names {
            fitting.extend(fits(&line.ink, name, known, true, MOST_GROUPINGS)?.filter(|found| !found.is_empty()).map(|found| (name, found)));
        }
    }
    Ok(match fitting.as_slice() {
        [] => Err(if touching { "touching letters" } else { "none fits" }.to_owned()),
        [(name, found)] if let [only] = found.as_slice() => Ok(((*name).clone(), only.clone())),
        _ => Err(SEVERAL.to_owned()),
    })
}

/// The lines taken, by their numbers, in the order in which they were taken: the text of each, and how its letters lie.
#[derive(Debug, Clone, Default)]
struct Taken(Vec<(usize, String, Grouping)>);

impl Taken {
    fn has(&self, line: usize) -> bool {
        self.0.iter().any(|(own, ..)| *own == line)
    }
}

/// How far the learning has come.
#[derive(Debug, Clone)]
struct Progress {
    known: Known,
    taken: Taken,
    /// Why each other line was not taken.
    why: BTreeMap<usize, String>,
}

/// One entry of a letters file.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    pub rows: Vec<String>,
    pub before: i32,
    pub after: i32,
    /// No gap measured its spacing. Reading never looks at it.
    pub predicted: bool,
}

/// The letters file in its order.
pub type Written = Vec<(String, Entry)>;

pub fn entry_of<'a>(written: &'a Written, entry: &str) -> Option<&'a Entry> {
    written.iter().find(|(own, _)| own == entry).map(|(_, found)| found)
}

pub fn dumped(written: &Written) -> Object {
    let one = |(name, entry): &(String, Entry)| {
        let found = Object::new().with("rows", entry.rows.clone()).with("before", i64::from(entry.before)).with("after", i64::from(entry.after));
        (name.clone(), Json::from(if entry.predicted { found.with("predicted", true) } else { found }))
    };
    written.iter().map(one).collect()
}

/// A side of a letter, whose empty columns a gap shows together with the neighbour's.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Side {
    Before,
    After,
}

type Sides = Vec<BTreeSet<(Side, String)>>;

/// What the taken lines give.
#[derive(Debug, Clone)]
struct Outcome {
    written: Written,
    /// The groups of sides that the gaps link.
    sides: Sides,
    /// Whether a gap between words settled the space's width.
    settled: bool,
    /// What the report says of the space.
    note: Option<&'static str>,
}

pub struct Learned {
    pub written: Written,
    /// What became of each line: where it came from, and "taken: NAME" or why not.
    pub report: Vec<(String, String)>,
    pub note: Option<&'static str>,
    /// What the report says of letters learned from one text.
    pub one_text: Vec<String>,
}

/// The letters that the lines teach, with those known before. The lines are learned first with single letters only. Then the lines left may take two touching
/// letters as one entry, and what they teach is kept only when it leaves what reading depends on as it was (`changed`); otherwise these lines are set aside, and
/// the rest is written as learned without them. Last, a line that still fits several ways is taken when all but one of them contradict a line already taken.
/// What that teaches is kept under the same condition. Follows `learn`.
pub fn learn(lines: &[Line], known: Known, size: Size) -> Result<Learned, Stop> {
    let learner = Learner { lines, size };
    let before: BTreeSet<String> = known.0.iter().map(|(entry, _)| entry.clone()).collect();
    let mut best = Progress { known, taken: Taken::default(), why: BTreeMap::new() };
    learner.rounds(&mut best, false)?;
    let mut outcome = learner.outcome(&best)?;
    if best.taken.0.len() < lines.len() {
        let mut more = best.clone();
        match learner.rounds(&mut more, true).and_then(|()| learner.unchanged(&more, &outcome)) {
            Ok(found) => (outcome, best) = (found, more),
            Err(Stop::Clash(why)) => {
                // A line that single letters fitted, once a line with a pair had taught a letter, keeps its reason
                let said = format!("touching letters (taken with two letters as one entry, it disagrees with the other lines: {why})");
                let with_pair = more.taken.0.iter().filter(|(line, _, grouping)| !best.taken.has(*line) && grouping.iter().flatten().any(Placed::is_pair));
                best.why.extend(with_pair.map(|(line, ..)| (*line, said.clone())));
            }
            Err(empty) => return Err(empty),
        }
    }
    if best.why.values().any(|why| why == SEVERAL) {
        let (mut more, mut settled_by) = (best.clone(), BTreeSet::new());
        match learner.by_held(&mut more, &mut settled_by, &outcome) {
            Ok(Some(found)) => (outcome, best) = (found, more),
            Ok(None) => {}
            Err(Stop::Clash(why)) => {
                let said = format!("{SEVERAL} (taken as the one way no other line contradicts, it disagrees with the other lines: {why})");
                best.why.extend(settled_by.into_iter().map(|line| (line, said.clone())));
            }
            Err(empty) => return Err(empty),
        }
    }
    let new: BTreeSet<&str> = outcome.written.iter().map(|(entry, _)| entry.as_str()).filter(|entry| *entry != " " && !before.contains(*entry)).collect();
    let one_text = if size == Size::Bold12 { learner.one_text(&best.taken, &new) } else { Vec::new() };
    let became = |(number, line): (usize, &Line)| {
        let text = best.taken.0.iter().find(|(own, ..)| *own == number).map(|(_, text, _)| format!("taken: {text}"));
        (line.label.clone(), text.or_else(|| best.why.get(&number).cloned()).unwrap_or_default())
    };
    let report = lines.iter().enumerate().map(became).collect();
    Ok(Learned { written: outcome.written, report, note: outcome.note, one_text })
}

/// What a letter's ink was seen with.
#[derive(Default)]
struct Shown<'a> {
    texts: BTreeSet<&'a str>,
    /// Where it was seen.
    labels: Vec<&'a str>,
    /// The items that vouch for each text.
    vouched: BTreeMap<&'a str, BTreeSet<&'a [i64]>>,
}

/// The gaps seen between two neighbours.
struct Neighbours<'a> {
    pair: (&'a str, &'a str),
    /// Whether a space is between them.
    space: bool,
    gaps: BTreeSet<i32>,
    labels: Vec<&'a str>,
}

/// The one of these that fits, or a new one at the end.
fn place<T>(all: &mut Vec<T>, is: impl FnMut(&T) -> bool, new: impl FnOnce() -> T) -> Option<&mut T> {
    let at = all.iter().position(is).unwrap_or_else(|| {
        all.push(new());
        all.len() - 1
    });
    all.get_mut(at)
}

struct Learner<'a> {
    lines: &'a [Line],
    size: Size,
}

impl<'a> Learner<'a> {
    /// The taken lines with their texts and groupings.
    fn taken<'b>(&self, taken: &'b Taken) -> impl Iterator<Item = (usize, &'b Line, &'b str, &'b Grouping)> + use<'a, 'b>
    where
        'a: 'b,
    {
        let lines = self.lines;
        taken.0.iter().filter_map(move |(number, text, grouping)| Some((*number, lines.get(*number)?, text.as_str(), grouping)))
    }

    /// Settles the lines not taken yet, and learns what the taken lines agree on, again until nothing more is taken or learned. Follows `_rounds`.
    fn rounds(&self, so_far: &mut Progress, pairs: bool) -> Result<(), Stop> {
        loop {
            let before = (so_far.taken.0.len(), so_far.known.0.len());
            for (number, line) in self.lines.iter().enumerate() {
                if so_far.taken.has(number) {
                    continue;
                }
                match settle(line, &so_far.known, pairs, self.size)? {
                    Err(why) => _ = so_far.why.insert(number, why),
                    Ok((text, grouping)) => {
                        so_far.taken.0.push((number, text, grouping));
                        so_far.why.remove(&number);
                    }
                }
            }
            self.agree(so_far)?;
            if (so_far.taken.0.len(), so_far.known.0.len()) == before {
                return Ok(());
            }
        }
    }

    fn agree(&self, so_far: &mut Progress) -> Result<(), Stop> {
        let agreed = self.agreed(&so_far.taken, &so_far.known)?;
        agreed.0.into_iter().for_each(|(entry, ink)| so_far.known.set(&entry, ink));
        Ok(())
    }

    /// What was learned, when it leaves what reading depends on as it was.
    fn unchanged(&self, more: &Progress, before: &Outcome) -> Result<Outcome, Stop> {
        let found = self.outcome(more)?;
        let changed: Vec<String> = changed(before, &found.written).iter().map(|entry| repr_text(entry)).collect();
        if changed.is_empty() { Ok(found) } else { clash(format!("it changes {}", changed.join(", "))) }
    }

    /// The last step of `learn`. Each round looks at every line before any is taken, so the order of the lines does not matter. None when nothing was taken.
    fn by_held(&self, more: &mut Progress, settled_by: &mut BTreeSet<usize>, before: &Outcome) -> Result<Option<Outcome>, Stop> {
        loop {
            let held = self.held(&more.taken, &more.known, settled_by);
            if held.0.is_empty() {
                break;
            }
            let mut found = Vec::new();
            for number in more.why.iter().filter(|(_, why)| *why == SEVERAL).map(|(number, _)| *number) {
                let Some(line) = self.lines.get(number) else { continue };
                found.extend(self.settle_by_held(line, &more.known, &held)?.map(|(text, grouping)| (number, text, grouping)));
            }
            if found.is_empty() {
                break;
            }
            for (number, ..) in &found {
                settled_by.insert(*number);
                more.why.remove(number);
            }
            more.taken.0.extend(found);
            self.agree(more)?;
            self.rounds(more, true)?;
        }
        if settled_by.is_empty() { Ok(None) } else { self.unchanged(more, before).map(Some) }
    }

    /// The letters that a taken line shows and that are not known yet, for want of a second text: only where it is the one letter of the line not known, so that
    /// all the others check the line's label. Not from the lines that were settled by these. Follows `_held`.
    fn held(&self, taken: &Taken, known: &Known, settled_by: &BTreeSet<usize>) -> Known {
        let mut held = Known::default();
        for (_, line, _, grouping) in self.taken(taken).filter(|(number, ..)| !settled_by.contains(number)) {
            let mut new = Known::default();
            grouping.iter().flatten().filter(|one| known.get(&one.entry).is_none()).for_each(|one| new.set(&one.entry, one.ink(&line.ink)));
            if let [(entry, ink)] = new.0.as_slice() {
                held.set(entry, ink.clone());
            }
        }
        held
    }

    /// The one way in which a line that fits several ways can lie, when every other way contradicts a taken line: it gives a held letter a wider ink, so the letter
    /// swallowed its neighbour. None when not exactly one way is left. A way that makes the letter narrower, or as wide with other ink, still counts: then the
    /// taken line may be the one that is wrong. Follows `_settle_by_held`.
    fn settle_by_held(&self, line: &Line, known: &Known, held: &Known) -> Result<Option<(String, Grouping)>, Stop> {
        let mut left = Vec::new();
        for name in names(line, self.size).unwrap_or_default() {
            let ways = fits(&line.ink, &name, known, false, MOST_COMPARED)?.unwrap_or_default();
            if ways.len() == MOST_COMPARED {
                return Ok(None);
            }
            let wider = |one: &Placed| held.get(&one.entry).is_some_and(|ink| one.columns.len() > ink.width());
            left.extend(ways.into_iter().filter(|way| !way.iter().flatten().any(wider)).map(|way| (name.clone(), way)));
            if left.len() > 1 {
                return Ok(None);
            }
        }
        Ok(left.pop())
    }

    /// Whether this is the one Attack Speed that fits the line's ink with the letters known, in one way. All five are tried also for a line whose text was typed:
    /// the ink has to say it. Follows `_one_speed`.
    fn is_the_one_speed(&self, line: &Line, text: &str, known: &Known) -> Result<bool, Stop> {
        let mut fitting = Vec::new();
        for speed in SPEEDS {
            let ways = fits(&line.ink, speed, known, false, MOST_GROUPINGS)?.map_or(0, |ways| ways.len());
            fitting.extend((ways > 0).then_some((speed, ways)));
        }
        Ok(fitting == [(text, 1)])
    }

    /// The letters that the taken lines agree on: the ink of each letter that lines of two different texts show. Stat values also agree on a letter when
    /// descriptions of two different items show it in the same text, and that text came from the tables: the two items vouch for the label each on its own. So
    /// do two items for an Attack Speed's line, once the letters known leave only one of the five texts. The error: lines show two inks for one letter. Follows
    /// `_agreed`.
    fn agreed(&self, taken: &Taken, known: &Known) -> Result<Known, Stop> {
        let mut shown: Vec<(&str, Vec<(Mask, Shown)>)> = Vec::new();
        for (_, line, text, grouping) in self.taken(taken) {
            let named = self.size == Size::Bold12 && !line.item.is_empty();
            let vouches = named && (line.table || line.is_speed() && self.is_the_one_speed(line, text, known)?);
            for one in grouping.iter().flatten() {
                let ink = one.ink(&line.ink);
                let Some((_, inks)) = place(&mut shown, |(entry, _)| *entry == one.entry, || (&one.entry, Vec::new())) else { continue };
                let Some((_, seen)) = place(inks, |(own, _)| *own == ink, || (ink.clone(), Shown::default())) else { continue };
                seen.texts.insert(plain(text)); // one item's name with two N is one witness, not two
                if !seen.labels.contains(&line.label.as_str()) {
                    seen.labels.push(&line.label);
                }
                if vouches {
                    seen.vouched.entry(text).or_default().insert(&line.item);
                }
            }
        }
        let mut agreed = Known::default();
        for (entry, inks) in shown {
            if let Some(ink) = known.get(entry) {
                let others: Vec<&str> = inks.iter().filter(|(own, _)| own != ink).flat_map(|(_, seen)| seen.labels.iter().copied()).collect();
                if !others.is_empty() {
                    return clash(format!("the letter {} has another ink than the one known in {}", repr_text(entry), others.join(", ")));
                }
                continue;
            }
            if inks.len() > 1 {
                let places: Vec<String> = inks.iter().map(|(_, seen)| seen.labels.join(", ")).collect();
                return clash(format!("the letter {} has {} inks: {}", repr_text(entry), inks.len(), places.join("; ")));
            }
            for (ink, seen) in inks {
                if seen.texts.len() >= 2 || seen.vouched.values().any(|items| items.len() >= 2) {
                    agreed.set(entry, ink);
                }
            }
        }
        // A grouping never gives a new letter a known pair's ink, nor a new pair a known letter's; a pair and a letter agreed in the same round are both new to it,
        // so they are compared here
        for (entry, ink) in &agreed.0 {
            if let Some((other, _)) = known.0.iter().chain(&agreed.0).find(|(other, own)| is_pair(entry) != is_pair(other) && own == ink) {
                let (pair, letter) = if is_pair(entry) { (entry, other) } else { (other, entry) };
                return clash(format!("the pair {} has the ink of the letter {}", repr_text(pair), repr_text(letter)));
            }
        }
        Ok(agreed)
    }

    /// The gaps between neighbouring known letters in the taken lines, within words and across a space, each pair once. The error: a pair shows two gaps. Follows
    /// `_gaps`.
    fn gaps(&self, taken: &Taken, known: &Known) -> Result<Vec<Edge>, Stop> {
        let mut seen: Vec<Neighbours> = Vec::new();
        for (_, line, _, grouping) in self.taken(taken) {
            let inside = grouping.iter().flat_map(|word| word.iter().zip(word.iter().skip(1))).map(|pair| (pair, false));
            let across = grouping.iter().zip(grouping.iter().skip(1)).filter_map(|(one, next)| Some(((one.last()?, next.first()?), true)));
            for ((one, next), space) in inside.chain(across) {
                if known.get(&one.entry).is_none() || known.get(&next.entry).is_none() {
                    continue;
                }
                let pair = (one.entry.as_str(), next.entry.as_str());
                let new = || Neighbours { pair, space, gaps: BTreeSet::new(), labels: Vec::new() };
                let Some(own) = place(&mut seen, |seen| (seen.pair, seen.space) == (pair, space), new) else { continue };
                own.gaps.insert(next.columns.start as i32 - one.columns.end as i32);
                if !own.labels.contains(&line.label.as_str()) {
                    own.labels.push(&line.label);
                }
            }
        }
        seen.sort_by_key(|seen| seen.space);
        let edge = |seen: Neighbours| {
            let (left, right) = seen.pair;
            let gaps: Vec<i32> = seen.gaps.into_iter().collect();
            if let [gap] = *gaps.as_slice() {
                return Ok(Edge { left: left.to_owned(), right: right.to_owned(), gap, space: seen.space });
            }
            let pair = repr_text(&format!("{left}{}{right}", if seen.space { " " } else { "" }));
            let told: Vec<String> = gaps.iter().map(ToString::to_string).collect();
            clash(format!("the pair {pair} shows {} gaps ({}) in {}", gaps.len(), told.join(", "), seen.labels.join(", ")))
        };
        seen.into_iter().map(edge).collect()
    }

    /// The letters file of what was learned, with the spacing solved from the taken lines' gaps. The gaps fix only sums, so each group of letters that they link has
    /// one free offset; it is chosen so that the group's smallest `before` is 0. Follows `_written` and `spacing`.
    fn outcome(&self, so_far: &Progress) -> Result<Outcome, Stop> {
        let edges = self.gaps(&so_far.taken, &so_far.known)?;
        let mut solutions: Vec<_> = SPACES.into_iter().filter_map(|width| Some((width, solve(&edges, width)?))).collect();
        if solutions.is_empty() {
            return clash("no spacing of the letters gives every gap seen");
        }
        let (usual, several) = (self.size.space(), solutions.len() > 1);
        let (width, spacing) = solutions.swap_remove(solutions.iter().position(|(width, _)| *width == usual).unwrap_or(0));
        let note = several.then_some(if width == usual { "the Mac's: no word gap settles it" } else { "the narrowest: no word gap settles it" });
        let sides = linked(&edges);
        let measured = |side: Side, entry: &str| sides.iter().any(|group| group.contains(&(side, entry.to_owned())));
        let settled = !several && edges.iter().any(|edge| edge.space);
        let mut known: Vec<&(String, Mask)> = so_far.known.0.iter().collect();
        known.sort_unstable_by_key(|(entry, _)| entry);
        let of = |sides: &BTreeMap<String, i32>, entry: &str| sides.get(entry).copied().unwrap_or(0);
        let written = |(entry, ink): &(String, Mask)| {
            let predicted = !measured(Side::Before, entry) || !measured(Side::After, entry);
            (entry.clone(), Entry { rows: rows(ink), before: of(&spacing.before, entry), after: of(&spacing.after, entry), predicted })
        };
        let mut written: Written = known.into_iter().map(written).collect();
        if !written.is_empty() {
            written.push((" ".to_owned(), Entry { rows: vec![String::new(); self.size.height()], before: 0, after: width, predicted: !settled }));
        }
        Ok(Outcome { written, sides, settled, note })
    }

    /// What the report says of the letters learned that only one text shows, an Attack Speed's, each time by two items or more. Follows `_one_text_letters`.
    fn one_text(&self, taken: &Taken, letters: &BTreeSet<&str>) -> Vec<String> {
        let mut texts: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
        let mut shown_by: BTreeMap<&str, BTreeSet<&[i64]>> = BTreeMap::new();
        for (_, line, text, grouping) in self.taken(taken) {
            grouping.iter().flatten().for_each(|one| _ = texts.entry(&one.entry).or_default().insert(text));
            if !line.item.is_empty() {
                shown_by.entry(text).or_default().insert(&line.item);
            }
        }
        let mut alone: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
        for (letter, own) in texts.iter().filter(|(letter, own)| letters.contains(*letter) && own.len() == 1) {
            own.iter().filter(|text| SPEEDS.contains(text)).for_each(|text| alone.entry(text).or_default().push(letter));
        }
        let said = |(text, found): (&str, Vec<&str>)| {
            let items = shown_by.get(text).map_or(0, BTreeSet::len);
            format!("learned from one text, the Attack Speed {}, on {items} different items: {}", repr_text(text), shown(found))
        };
        alone.into_iter().map(said).collect()
    }
}

/// Letters run together, as "Sab"; two letters that touch (one entry) after them, quoted, as "Sab 'tt'". Follows `_shown`.
pub fn shown<'a>(entries: impl IntoIterator<Item = &'a str>) -> String {
    let mut entries: Vec<&str> = entries.into_iter().collect();
    entries.sort_unstable();
    let (pairs, letters): (Vec<&str>, Vec<&str>) = entries.into_iter().partition(|entry| is_pair(entry));
    let parts = std::iter::once(letters.concat()).chain(pairs.into_iter().map(repr_text));
    parts.filter(|part| !part.is_empty()).collect::<Vec<_>>().join(" ")
}

/// The groups of sides that gaps link: a gap between two letters links the side after the first with the side before the second. Follows `_linked`.
fn linked(edges: &[Edge]) -> Sides {
    let mut groups: Sides = Vec::new();
    for edge in edges {
        let ends = [(Side::After, edge.left.clone()), (Side::Before, edge.right.clone())];
        let (touched, apart): (Sides, Sides) = groups.into_iter().partition(|group| ends.iter().any(|end| group.contains(end)));
        groups = apart;
        groups.push(touched.into_iter().flatten().chain(ends).collect());
    }
    groups
}

/// The entries learned without lines with pairs that learning with them changes, as reading sees them: an entry's ink; a group of sides that the gaps linked,
/// unless it moved as one, which keeps every gap inside it; and the space's width, when a gap between words settled it. A side that no gap set may be set, and
/// groups may join: both only settle what was chosen for want of a gap. Follows `_changed`.
fn changed(before: &Outcome, after: &Written) -> BTreeSet<String> {
    let both = |entry: &str| Some((entry_of(&before.written, entry)?, entry_of(after, entry)?));
    let inks = before.written.iter().filter(|(name, _)| both(name).is_none_or(|(old, new)| old.rows != new.rows));
    let mut changed: BTreeSet<String> = inks.map(|(name, _)| name.clone()).collect();
    for group in &before.sides {
        let moved = |(side, name): &(Side, String)| {
            let (old, new) = both(name)?;
            Some(if *side == Side::After { new.after - old.after } else { old.before - new.before })
        };
        if group.iter().map(moved).collect::<BTreeSet<_>>().len() > 1 {
            changed.extend(group.iter().filter(|side| moved(side) != Some(0)).map(|(_, name)| name.clone()));
        }
    }
    if before.settled && both(" ").is_some_and(|(old, new)| old != new) {
        changed.insert(" ".to_owned());
    }
    changed
}
