//! Cutting a line of ink into its words, and grouping each word's pieces of ink into its letters: what the two commands share that learn letters from pictures
//! (`minimap-font` and `description-font`). Follows `leafpeek/tools/letter_groups.py`.
//!
//! A letter can fall apart into several pieces of ink (the two strokes of an H), so a word's pieces are grouped into its letters in every way that fits. Two
//! letters can also touch, with no empty column between them (Windows' "Wa" of Warning in the minimap's titles, the "tt" of Attack in bold names): such a
//! pair is one piece, and is learned as one entry of two characters.

use std::ops::Range;

use picture::{Mask, columns};
use python::json::repr_text;

use super::letter_files::between;

/// A letter, or two that touch, and its ink's columns.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Placed {
    pub entry: String,
    pub columns: Range<usize>,
}

impl Placed {
    pub fn ink(&self, of: &Mask) -> Mask {
        between(of, self.columns.start, self.columns.end)
    }

    pub fn is_pair(&self) -> bool {
        is_pair(&self.entry)
    }

    /// Its first and its last letter, which are one for a single letter.
    pub fn ends(&self) -> (char, char) {
        let mut letters = self.entry.chars();
        let first = letters.next().unwrap_or_default();
        (first, letters.next_back().unwrap_or(first))
    }
}

pub fn is_pair(entry: &str) -> bool {
    entry.chars().nth(1).is_some()
}

/// Entries by name, in the order in which they were learned.
#[derive(Debug, Clone, Default)]
pub struct Known(pub Vec<(String, Mask)>);

impl Known {
    pub fn get(&self, entry: &str) -> Option<&Mask> {
        self.0.iter().find(|(own, _)| own == entry).map(|(_, ink)| ink)
    }

    pub fn set(&mut self, entry: &str, ink: Mask) {
        match self.0.iter_mut().find(|(own, _)| own == entry) {
            Some((_, old)) => *old = ink,
            None => self.0.push((entry.to_owned(), ink)),
        }
    }
}

/// Why a text and a line's ink do not go together.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Cannot {
    /// The text has an empty word: two spaces in a row, or a space at its start or end.
    Empty(String),
    /// The ink cannot be cut into the text's words.
    Cut(String),
}

/// A word's pieces of ink.
pub type Pieces = Vec<Range<usize>>;

pub const WIDEST: &str = "its spaces are not the widest gaps between its letters";

pub fn refuse_empty_word(text: &str) -> Result<(), Cannot> {
    if text.split(' ').any(str::is_empty) {
        return Err(Cannot::Empty(format!("{} has an empty word (two spaces in a row, or a space at its start or end)", repr_text(text))));
    }
    Ok(())
}

/// The pieces of ink of each word of the text, and the gaps between the words. Pieces are not counted against letters here.
pub fn words(ink: &Mask, text: &str) -> Result<(Vec<Pieces>, Vec<i32>), Cannot> {
    refuse_empty_word(text)?;
    let runs = columns(ink.view());
    let spaces = text.matches(' ').count();
    let gaps: Vec<usize> = runs.iter().zip(runs.iter().skip(1)).map(|(one, next)| next.start - one.end).collect();
    if gaps.len() < spaces {
        return Err(Cannot::Cut(format!("its ink has fewer gaps ({}) than the text has spaces ({spaces})", gaps.len())));
    }
    let mut widest: Vec<(usize, usize)> = gaps.iter().copied().enumerate().collect();
    widest.sort_by_key(|(_, gap)| std::cmp::Reverse(*gap));
    if let (Some((_, last)), Some((_, next))) = (spaces.checked_sub(1).and_then(|last| widest.get(last)), widest.get(spaces))
        && last <= next
    {
        return Err(Cannot::Cut(WIDEST.to_owned()));
    }
    widest.truncate(spaces);
    widest.sort_unstable();
    let (mut found, mut left) = (Vec::new(), runs.as_slice());
    let mut start = 0;
    for (cut, _) in &widest {
        let (word, rest) = left.split_at(cut + 1 - start);
        found.push(word.to_vec());
        (left, start) = (rest, cut + 1);
    }
    found.push(left.to_vec());
    Ok((found, widest.into_iter().map(|(_, gap)| gap as i32).collect()))
}

/// The ways to cut the word into its entries: its letters, or with `pairs` its letters with one adjacent pair as one entry.
fn units(word: &str, pairs: bool) -> Vec<Vec<String>> {
    let letters: Vec<String> = word.chars().map(String::from).collect();
    if !pairs {
        return vec![letters];
    }
    let joined = |at: usize| {
        let mut entries = letters.clone();
        let second = entries.remove(at + 1);
        if let Some(first) = entries.get_mut(at) {
            first.push_str(&second);
        }
        entries
    };
    (1..letters.len()).map(|second| joined(second - 1)).collect()
}

/// Looks for groupings, and hands each to `tell`, which says whether to go on.
struct Search<'a> {
    ink: &'a Mask,
    runs: &'a [Range<usize>],
    /// What is known: all of these together. An entry that several have has one ink in all.
    known: &'a [&'a Known],
    tell: &'a mut dyn FnMut(Vec<Placed>) -> bool,
}

impl Search<'_> {
    fn known(&self) -> impl Iterator<Item = &(String, Mask)> {
        self.known.iter().flat_map(|known| &known.0)
    }

    /// Whether this ink can be the entry, which takes `pieces` pieces.
    fn fits(&self, entry: &str, piece: &Mask, pieces: usize, inks: &Known) -> bool {
        let of = |entry: &str| self.known.iter().find_map(|known| known.get(entry));
        let pair = is_pair(entry);
        if pair {
            let taken = self.known().any(|(own, ink)| own != entry && ink == piece);
            let no_wider = entry.chars().any(|letter| of(letter.encode_utf8(&mut [0; 4])).is_some_and(|ink| piece.width() <= ink.width()));
            if pieces != 1 || taken || no_wider {
                return false;
            }
        }
        match of(entry).or_else(|| inks.get(entry)) {
            Some(ink) => ink == piece,
            // A new letter with a pair's ink: the other way round of a pair with a letter's ink.
            None => pair || !self.known().any(|(own, ink)| is_pair(own) && ink == piece),
        }
    }

    /// Every way to go on from the pieces from `at` with the entries left. False when it is to stop. A way that cannot be is left at its first wrong entry, so the
    /// ways come in the order in which Python tries them.
    fn follow(&mut self, entries: &[String], at: usize, inks: &Known, placed: &[Placed]) -> bool {
        let Some((entry, later)) = entries.split_first() else { return (self.tell)(placed.to_vec()) };
        let most = self.runs.len().saturating_sub(later.len());
        // The last entry takes all that is left.
        let ends = if later.is_empty() { most.max(at + 1)..=most } else { at + 1..=most };
        for end in ends {
            let (Some(first), Some(last)) = (self.runs.get(at), self.runs.get(end - 1)) else { return true };
            let one = Placed { entry: entry.clone(), columns: first.start..last.end };
            let piece = one.ink(self.ink);
            if !self.fits(entry, &piece, end - at, inks) {
                continue;
            }
            let mut inks = inks.clone();
            inks.set(entry, piece);
            if !self.follow(later, end, &inks, &[placed, &[one]].concat()) {
                return false;
            }
        }
        true
    }
}

/// Tells every way to group the word's pieces into its letters that fits the known entries and gives an entry one ink, until `tell` says that it is enough.
/// With `pairs`, one adjacent pair of letters is one entry instead: it must be exactly one piece, must not have the ink of any known entry, and must be wider
/// than each of its letters that is known. A new letter never has a known pair's ink. A word with no pieces of ink has no grouping.
pub fn groupings(ink: &Mask, runs: &[Range<usize>], word: &str, known: &[&Known], pairs: bool, tell: &mut dyn FnMut(Vec<Placed>) -> bool) {
    if runs.is_empty() {
        return;
    }
    let mut search = Search { ink, runs, known, tell };
    for entries in units(word, pairs) {
        if !search.follow(&entries, 0, &Known::default(), &[]) {
            return;
        }
    }
}

/// Tells every grouping of the word into single letters; only when there is none, every grouping with one pair of touching letters as one entry.
pub fn settled(ink: &Mask, runs: &[Range<usize>], word: &str, known: &[&Known], tell: &mut dyn FnMut(Vec<Placed>) -> bool) {
    let mut found = false;
    groupings(ink, runs, word, known, false, &mut |placed| {
        found = true;
        tell(placed)
    });
    if !found {
        groupings(ink, runs, word, known, true, tell);
    }
}
