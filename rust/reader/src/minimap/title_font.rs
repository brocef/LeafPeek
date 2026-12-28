//! The letters of the full minimap's title, and reading a line with them. Follows `TitleFont` in `leafpeek/builtin/minimap.py`.

use std::collections::{BTreeMap, BTreeSet, HashMap};

use picture::spacing::{Edge, SPACES, Spacing, solve};
use picture::{PerSet, TitleLetters};

use super::{FIRST, MOST, SHADOW, SURE};
use crate::line_ink::{self as ink, Column, FULL, Ink};

/// The letters, each with its ink. A letter can be several pieces, such as the two strokes of an H, so letters are matched as the columns from their first
/// piece to their last. The empty columns between two letters of a word are one of `letter_gaps`, and between two words one of `space_gaps`; both are as
/// measured, and may overlap.
///
/// Two letters of a word are never read when they are further apart than expected (`expected_gap`): something that is not ink can hide a narrow letter
/// between them, and "VII" would read as "VI".
pub struct TitleFont {
    letter_gaps: BTreeSet<i32>,
    space_gaps: BTreeSet<i32>,
    /// The gap measured for each pair of letters of a word.
    pair_gaps: HashMap<String, i32>,
    /// What the pairs measured say of the others.
    spacing: Option<Spacing>,
    /// Each ink, with the first of the letters that have it, such as I for l.
    alike: Vec<(String, Ink)>,
    /// That first letter for each letter.
    first_alike: HashMap<String, String>,
}

/// One way a line can be read: its letters, and the gaps between them. Spaces are not decided there: a gap can be one between letters or between words, and
/// the table decides (`fitting`). Letters with the same ink are given as the first of them. An entry can be two letters that touch, such as Windows' "Wa":
/// the gap inside it is None, as there is no space there.
pub type Read = (String, Vec<Option<i32>>);

/// The letters of a set. Follows `title_font`.
pub static TITLE_FONT: PerSet<TitleFont> = PerSet::new(|letters| TitleFont::new(picture::title(letters)));

/// What a browser's picture shows of a line: a soft edge is sometimes ink and sometimes not.
#[derive(Clone)]
pub struct Near {
    pub sure: Ink,
    /// Holds the sure ink too.
    pub may_be: Ink,
    /// Where nothing but the panel is.
    pub panel: Ink,
}

impl TitleFont {
    pub fn new(title: TitleLetters) -> Self {
        let edges = |gaps: &[(&str, i32)], space: bool| -> Vec<Edge> {
            let edge = |(pair, gap): &(&str, i32)| {
                let mut letters = pair.chars();
                Some(Edge { left: letters.next()?.to_string(), right: letters.next()?.to_string(), gap: *gap, space })
            };
            gaps.iter().filter_map(edge).collect()
        };
        let (inside, between) = (edges(title.pair_gaps, false), edges(title.word_pair_gaps, true));
        let all = [inside.clone(), between].concat();
        // Each width of the space with which some spacing of the letters gives every gap measured. When it is not settled, the gaps between words say nothing
        // about those inside one.
        let mut fitting = SPACES.filter_map(|width| solve(&all, width));
        let spacing = match (fitting.next(), fitting.next()) {
            (Some(only), None) => Some(only),
            _ => solve(&inside, 0),
        };
        let mut letters: Vec<(String, Ink)> = title.letters.iter().map(|(letter, mask)| (letter.clone(), ink::of(mask.view()))).collect();
        letters.sort();
        let (mut alike, mut first_alike): (Vec<(String, Ink)>, HashMap<String, String>) = Default::default();
        for (letter, its) in letters {
            let first = alike.iter().find(|(_, ink)| *ink == its).map(|(first, _)| first.clone());
            first_alike.insert(letter.clone(), first.clone().unwrap_or_else(|| letter.clone()));
            if first.is_none() {
                alike.push((letter, its));
            }
        }
        Self {
            letter_gaps: title.letter_gaps.iter().copied().collect(),
            space_gaps: title.space_gaps.iter().copied().collect(),
            pair_gaps: title.pair_gaps.iter().map(|(pair, gap)| ((*pair).to_owned(), *gap)).collect(),
            spacing,
            alike,
            first_alike,
        }
    }

    /// The gap between two letters inside a word: the one measured, or the one the other pairs settle; None when they do not.
    pub fn expected_gap(&self, one: char, other: char) -> Option<i32> {
        let measured = self.pair_gaps.get(&format!("{one}{other}")).copied();
        measured.or_else(|| self.spacing.as_ref()?.gap(&one.to_string(), &other.to_string()))
    }

    /// Whether two letters can be neighbours in a word with this gap. A narrower gap than expected is allowed, since something hidden only widens one, and a
    /// gap of 1 always is, since it is the narrowest there is between two pieces of ink.
    fn joined(&self, one: char, other: char, gap: i32) -> bool {
        self.letter_gaps.contains(&gap) && self.expected_gap(one, other).is_none_or(|expected| gap <= expected.max(1))
    }

    /// Every way the line's ink can be letters. None when there are more than MOST: the true one may be among those left out.
    pub fn readings(&self, ink: &[Column]) -> Option<Vec<Read>> {
        let runs = ink::runs(ink);
        let mut search = Search::default();
        let found = if runs.is_empty() { Vec::new() } else { self.rest(ink, &runs, 0, &mut search) };
        (!search.too_many).then_some(found)
    }

    /// Every reading from the run of ink `at` to the end, each worked out once.
    fn rest(&self, ink: &[Column], runs: &[std::ops::Range<usize>], at: usize, search: &mut Search) -> Vec<Read> {
        if let Some(known) = search.rests.get(&at) {
            return known.clone();
        }
        let mut found = Vec::new();
        let start = runs.get(at).map_or(0, |run| run.start);
        for (number, run) in runs.iter().enumerate().skip(at) {
            let part = ink.get(start..run.end).unwrap_or(&[]);
            for (letter, _) in self.alike.iter().filter(|(_, its)| its == part) {
                match runs.get(number + 1) {
                    None => found.push((letter.clone(), inside(letter))),
                    Some(next) => {
                        let gap = (next.start - run.end) as i32;
                        if self.letter_gaps.contains(&gap) || self.space_gaps.contains(&gap) {
                            found.extend(self.rest(ink, runs, number + 1, search).iter().map(|rest| before(letter, gap, rest)));
                        }
                    }
                }
            }
        }
        search.keep(at, found)
    }

    /// `readings` for a browser's picture. A letter fits when all the sure ink in its columns is its own, all its ink may be ink, and most of it is sure, since
    /// a cover can be as bright as a soft edge. Nothing between two letters is sure ink. Each reading must begin where the game puts a line, with only the
    /// panel before it, and have only the panel after its last letter and its shadow, as `title_lines` asks of the own capture.
    pub fn near_readings(&self, line: &Near) -> Option<Vec<Read>> {
        let gaps: BTreeSet<i32> = self.letter_gaps.union(&self.space_gaps).copied().collect();
        let mut search = Search::default();
        let mut found = Vec::new();
        for start in FIRST {
            if is_panel(line.panel.get(..start - 1).unwrap_or(&line.panel)) && !ink::any(line.sure.get(..start).unwrap_or(&line.sure)) {
                found.extend(self.near_rest(line, &gaps, start, &mut search));
            }
        }
        (!search.too_many && found.len() <= MOST).then_some(found)
    }

    fn near_rest(&self, line: &Near, gaps: &BTreeSet<i32>, start: usize, search: &mut Search) -> Vec<Read> {
        if let Some(known) = search.rests.get(&start) {
            return known.clone();
        }
        let mut found = Vec::new();
        for (letter, its) in &self.alike {
            let end = start + its.len();
            let (Some(sure), Some(may_be)) = (line.sure.get(start..end), line.may_be.get(start..end)) else { continue };
            let fits = its.iter().zip(sure).zip(may_be).all(|((its, sure), may_be)| sure & !its == 0 && its & !may_be == 0);
            if !fits || f64::from(ink::count(sure.iter().copied())) < SURE * f64::from(ink::count(its.iter().copied())) {
                continue;
            }
            let after = line.sure.get(end..).unwrap_or(&[]);
            if is_panel(line.panel.get(end - 1 + SHADOW..).unwrap_or(&[])) && !ink::any(after) {
                found.push((letter.clone(), inside(letter)));
            }
            for gap in gaps {
                let next = end + *gap as usize;
                if ink::any(line.sure.get(end..next).unwrap_or(after)) || next >= line.sure.len() {
                    break;
                }
                found.extend(self.near_rest(line, gaps, next, search).iter().map(|rest| before(letter, *gap, rest)));
            }
        }
        search.keep(start, found)
    }

    /// The letters of a text without its spaces, each as the first with the same ink.
    fn letters_of(&self, text: &str) -> String {
        text.chars().filter(|c| *c != ' ').map(|c| c.to_string()).map(|c| self.first_alike.get(&c).cloned().unwrap_or(c)).collect()
    }

    /// The texts that one of the readings can be: the same letters, a gap between words wherever a text has a space, and a gap its two letters can have
    /// everywhere else. The gap inside an entry of two letters (None) fits only where the text has no space.
    pub fn fitting<'a>(&self, readings: &[Read], texts: impl IntoIterator<Item = &'a str>) -> Vec<&'a str> {
        let mut by_letters: BTreeMap<String, Vec<&'a str>> = BTreeMap::new();
        for text in texts {
            by_letters.entry(self.letters_of(text)).or_default().push(text);
        }
        let mut found = Vec::new();
        for (letters, gaps) in readings {
            for text in by_letters.get(&self.letters_of(letters)).into_iter().flatten() {
                let plain: Vec<char> = text.chars().filter(|c| *c != ' ').collect();
                let spaced = text.chars().zip(text.chars().skip(1)).filter(|(c, _)| *c != ' ').map(|(_, next)| next == ' ');
                let fits = |(((one, other), gap), space): (((&char, &char), &Option<i32>), bool)| match gap {
                    None => !space,
                    Some(gap) if space => self.space_gaps.contains(gap),
                    Some(gap) => self.joined(*one, *other, *gap),
                };
                if plain.iter().zip(plain.iter().skip(1)).zip(gaps).zip(spaced).all(fits) {
                    found.push(*text);
                }
            }
        }
        found
    }
}

/// The readings from each place on to the end, and whether some place had more than MOST.
#[derive(Default)]
struct Search {
    rests: HashMap<usize, Vec<Read>>,
    too_many: bool,
}

impl Search {
    fn keep(&mut self, place: usize, mut found: Vec<Read>) -> Vec<Read> {
        self.too_many |= found.len() > MOST;
        found.truncate(MOST);
        self.rests.insert(place, found.clone());
        found
    }
}

/// The gaps inside an entry: none in one letter, one that is no gap in two that touch.
fn inside(letter: &str) -> Vec<Option<i32>> {
    vec![None; letter.chars().count().saturating_sub(1)]
}

/// A letter, a gap and what follows.
fn before(letter: &str, gap: i32, (text, gaps): &Read) -> Read {
    (format!("{letter}{text}"), inside(letter).into_iter().chain([Some(gap)]).chain(gaps.iter().copied()).collect())
}

fn is_panel(columns: &[Column]) -> bool {
    columns.iter().all(|column| *column == FULL)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Four letters, each one column wide and unlike the others, that may be 1 to 4 columns apart.
    fn strokes(pair_gaps: &'static [(&'static str, i32)], word_pair_gaps: &'static [(&'static str, i32)]) -> TitleFont {
        let letters = [("a", 0b1), ("b", 0b11), ("c", 0b111), ("d", 0b1111)].map(|(letter, column)| (letter.to_owned(), ink::mask(&[column])));
        TitleFont::new(TitleLetters { letters: letters.to_vec(), letter_gaps: &[1, 2, 3, 4], space_gaps: &[5, 6], pair_gaps, word_pair_gaps })
    }

    /// The widest gap with which a line with these two columns of ink is read as this word.
    fn widest(font: &TitleFont, columns: [Column; 2], word: &str) -> Option<usize> {
        let [first, second] = columns;
        let line = |gap: usize| [vec![first], vec![0; gap], vec![second]].concat();
        (1..=4).filter(|gap| font.readings(&line(*gap)).is_some_and(|read| font.fitting(&read, [word]) == [word])).max()
    }

    #[test]
    fn a_pair_is_read_up_to_its_gap_and_no_wider() {
        // Something hidden only ever widens a gap, so a narrower one is read.
        assert_eq!(widest(&strokes(&[("ab", 2)], &[]), [0b1, 0b11], "ab"), Some(2));
        // a-d is a-b less c-b plus c-d; b-a is settled by nothing, so any gap that letters can have is allowed.
        let settled = strokes(&[("ab", 3), ("cb", 2), ("cd", 1)], &[]);
        assert_eq!((settled.expected_gap('a', 'd'), widest(&settled, [0b1, 0b1111], "ad")), (Some(2), Some(2)));
        assert_eq!((settled.expected_gap('b', 'a'), widest(&settled, [0b11, 0b1], "ba")), (None, Some(4)));
        // Nothing links these two pairs.
        assert_eq!(strokes(&[("ab", 3), ("cd", 1)], &[]).expected_gap('a', 'd'), None);
    }

    #[test]
    fn gaps_between_words_settle_pairs_only_when_they_settle_the_space() {
        assert_eq!(strokes(&[("ab", 2), ("cb", 2), ("cd", 2)], &[("ad", 5)]).expected_gap('a', 'd'), Some(2));
        let linked = strokes(&[("ab", 2), ("cb", 2), ("cd", 2), ("da", 1)], &[("ad", 5), ("bd", 6)]);
        assert_eq!((linked.expected_gap('b', 'd'), linked.expected_gap('b', 'a')), (Some(3), None));
        let unsettled = strokes(&[("ab", 2)], &[("cb", 5)]);
        assert_eq!((unsettled.expected_gap('c', 'b'), unsettled.expected_gap('a', 'b')), (None, Some(2)));
    }

    #[test]
    fn more_than_64_readings_are_none() {
        // A letter in two pieces that each read as another letter too: each doubles the readings.
        let letters = vec![("H".to_owned(), ink::mask(&[FULL, 0, 0, FULL])), ("l".to_owned(), ink::mask(&[FULL]))];
        let font = TitleFont::new(TitleLetters { letters, letter_gaps: &[2], space_gaps: &[5], pair_gaps: &[], word_pair_gaps: &[] });
        let line = |letters: usize| [[FULL, 0, 0]; 32].as_flattened().iter().copied().take(6 * letters - 2).collect::<Ink>();
        assert_eq!(font.readings(&line(4)).map(|read| read.len()), Some(34));
        assert_eq!(font.readings(&line(7)), None);
        assert_eq!(font.readings(&[0, 0]), Some(vec![]));
    }

    #[test]
    fn two_letters_that_touch_are_read_only_as_themselves() {
        let part = |letter: &str, columns: &[Column]| (letter.to_owned(), ink::mask(columns));
        let letters = vec![part("W", &[7, 1, 7]), part("Wa", &[7, 1, 7, 9, 9]), part("a", &[9, 9]), part("I", &[FULL]), part("l", &[FULL])];
        let font = TitleFont::new(TitleLetters { letters, letter_gaps: &[1, 2], space_gaps: &[4], pair_gaps: &[], word_pair_gaps: &[] });
        let touching = font.readings(&[7, 1, 7, 9, 9, 0, FULL]).unwrap_or_default();
        assert_eq!(touching, [("WaI".to_owned(), vec![None, Some(1)])]);
        // I and l have the same ink, so I stands for both. No space can be inside the pair.
        assert_eq!(font.fitting(&touching, ["Wal", "W al", "Wa l"]), ["Wal"]);
        let apart = font.readings(&[7, 1, 7, 0, 9, 9]).unwrap_or_default();
        assert_eq!(apart, [("Wa".to_owned(), vec![Some(1)])]);
        assert_eq!(font.fitting(&apart, ["Wa"]), ["Wa"]);
    }

    #[test]
    fn a_soft_pixel_may_be_ink_or_not_but_sure_ink_must_be_a_letter_s() {
        let font = strokes(&[], &[]);
        let bare = |ink: &[Column]| ink.iter().map(|column| if *column == 0 { FULL } else { 0 }).collect::<Ink>();
        let read = |sure: &[Column], may_be: &[Column]| font.near_readings(&Near { sure: sure.to_vec(), may_be: may_be.to_vec(), panel: bare(may_be) });
        let line = |first: Column, second: Column| vec![0, 0, 0, 0, 0, 0, first, 0, second, 0, 0, 0];
        let names = |found: Option<Vec<Read>>| found.map(|read| read.into_iter().map(|(text, _)| text).collect::<Vec<_>>());
        assert_eq!(names(read(&line(0b111, 0b1), &line(0b111, 0b1))), Some(vec!["ca".to_owned()]));
        // Two thirds of the third letter is sure and the rest soft: it can be that, or the second.
        assert_eq!(names(read(&line(0b11, 0b1), &line(0b111, 0b1))), Some(vec!["ba".to_owned(), "ca".to_owned()]));
        assert_eq!(names(read(&line(0b1, 0b1), &line(0b111, 0b1))), Some(vec!["aa".to_owned()]));
        assert_eq!(names(read(&line(0b111, 0b1), &line(0b1111, 0b1))), Some(vec!["ca".to_owned(), "da".to_owned()]));
        assert_eq!(names(read(&line(0b111, 0b10), &line(0b111, 0b10))), Some(vec![]));
    }
}
