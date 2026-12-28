//! `leafpeek-dev minimap-font`: learns the letters of the full minimap's title from recordings whose titles a person names. Follows
//! `leafpeek/tools/minimap_font.py`.
//!
//! Each `--title RECORDING "Street" "Name"` says that every picture of the recording that shows the full minimap shows that title. A recording whose pictures
//! show more than one title is refused; a range of its pictures is given as `RECORDING:FIRST-LAST`. A title that is not in the table of the game's maps is
//! refused too.
//!
//! A grouping of a word's pieces into its letters (`groups`) is taken only when exactly one fits the letters already known. Words that cannot be settled yet
//! are tried again after the others have taught more letters, and those still unsettled at the end are told. A word that nothing fits stops the run, and
//! nothing is written: the title was named wrongly, or a letter's ink is unlike the one known. So does a line whose spaces are not its widest gaps.
//!
//! The gap of each pair of letters is kept too, inside words and across a space, so that the reader can tell when something hidden has widened one. Every pair
//! has one gap, and one spacing of the letters gives them all; gaps that disagree stop the run.

use std::collections::{BTreeMap, BTreeSet};

use commands::arguments::Given;
use commands::around::Around;
use picture::spacing::{Edge, SPACES, solve};
use picture::{LetterSet, Mask, columns};
use python::json::repr_text;
use reader::tables::{maps, straight};
use types::{Json, Object};

use super::Done;
use super::groups::{self, Cannot, Known, Pieces, Placed};
use super::letter_files::{self, LetterFile, rows, set_of};
use super::repository::Repository;
use super::sources::{frames, picture};

/// A line's ink, and its text.
pub type Line = (Mask, String);

/// The title's letters, and how far apart they stand. Follows `TitleFont`.
#[derive(Debug, Clone, Default)]
pub struct Title {
    pub letters: Known,
    pub letter_gaps: BTreeSet<i32>,
    pub space_gaps: BTreeSet<i32>,
    pub pair_gaps: BTreeMap<String, i32>,
    pub word_pair_gaps: BTreeMap<String, i32>,
}

impl Title {
    pub fn parse(data: &Object) -> Option<Self> {
        let whole = |value: &Json| i32::try_from(value.whole()?).ok();
        let some = |name: &str| data.get(name)?.list()?.iter().map(whole).collect::<Option<BTreeSet<i32>>>();
        let pairs = |name: &str| -> Option<BTreeMap<String, i32>> {
            let Some(pairs) = data.get(name) else { return Some(BTreeMap::new()) };
            pairs.object()?.iter().map(|(pair, gap)| Some((pair.to_owned(), whole(gap)?))).collect()
        };
        let letters = data.get("letters")?.object()?.iter().map(|(letter, rows)| Some((letter.to_owned(), letter_files::ink(rows)?)));
        Some(Self {
            letters: Known(letters.collect::<Option<_>>()?),
            letter_gaps: some("letter_gaps")?,
            space_gaps: some("space_gaps")?,
            pair_gaps: pairs("pair_gaps")?,
            word_pair_gaps: pairs("word_pair_gaps")?,
        })
    }

    pub fn dump(&self) -> Object {
        let some = |gaps: &BTreeSet<i32>| gaps.iter().map(|gap| Json::from(i64::from(*gap))).collect::<Json>();
        let pairs = |gaps: &BTreeMap<String, i32>| gaps.iter().map(|(pair, gap)| (pair.clone(), Json::from(i64::from(*gap)))).collect::<Object>();
        let letters: BTreeMap<String, Json> = self.letters.0.iter().map(|(letter, ink)| (letter.clone(), rows(ink).into())).collect();
        let dumped = Object::new().with("letter_gaps", some(&self.letter_gaps)).with("space_gaps", some(&self.space_gaps));
        let dumped = dumped.with("pair_gaps", pairs(&self.pair_gaps)).with("word_pair_gaps", pairs(&self.word_pair_gaps));
        dumped.with("letters", letters.into_iter().collect::<Object>())
    }

    /// Whether some spacing of the letters gives every gap measured, with some width of the space.
    fn has_a_spacing(&self) -> bool {
        let edges = |gaps: &BTreeMap<String, i32>, space: bool| -> Vec<Edge> {
            let edge = |(pair, gap): (&String, &i32)| {
                let mut letters = pair.chars();
                Some(Edge { left: letters.next()?.to_string(), right: letters.next()?.to_string(), gap: *gap, space })
            };
            gaps.iter().filter_map(edge).collect()
        };
        let all = [edges(&self.pair_gaps, false), edges(&self.word_pair_gaps, true)].concat();
        SPACES.into_iter().any(|width| solve(&all, width).is_some())
    }
}

/// The title's two lines and their texts, with straight apostrophes: a curly one, learned as a letter of its own, would have the straight one's ink.
fn titled_lines(source: &str, street: &str, name: &str, around: &Around) -> Result<[Line; 2], String> {
    if maps::titled(street, name).next().is_none() {
        return Err(format!("{street}: {name} is not a title in the table of the game's maps"));
    }
    let mut seen: Vec<[Mask; 2]> = Vec::new();
    for path in frames(source, around)? {
        let pixels = picture(&path).ok_or_else(|| format!("{} cannot be read", path.display()))?;
        let found = reader::minimap::full_title(&pixels).map_err(|fault| format!("{}: {}", path.display(), fault.0))?;
        if let Some(found) = found.filter(|found| !seen.contains(found)) {
            seen.push(found);
        }
    }
    let titles = seen.len();
    match (seen.pop(), titles) {
        (None, _) => Err(format!("{source}: no frame shows the full minimap")),
        (Some([first, second]), 1) => Ok([(first, straight(street)), (second, straight(name))]),
        _ => Err(format!("{source}: its frames show {titles} different titles; give a range of frames, as {source}:FIRST-LAST")),
    }
}

/// The pieces of ink of each word, and the gaps between the words. The allowance for two letters that touch, one piece less than letters, is checked over the
/// whole line and not word by word: one word may be short by more than one piece if another is not short; the groupings decide.
pub fn words(ink: &Mask, text: &str) -> Result<(Vec<Pieces>, Vec<i32>), Cannot> {
    groups::refuse_empty_word(text)?;
    let (spaces, letters) = (text.matches(' ').count(), text.chars().filter(|letter| *letter != ' ').count());
    if columns(ink.view()).len() + spaces + 1 < letters {
        return Err(Cannot::Cut(groups::WIDEST.to_owned()));
    }
    groups::words(ink, text)
}

/// Keeps the gap between two letters. The error: another was measured before.
fn measured(gaps: &mut BTreeMap<String, i32>, one: char, other: char, gap: i32, space: &str) -> Result<(), String> {
    let before = *gaps.entry(format!("{one}{other}")).or_insert(gap);
    if before == gap {
        return Ok(());
    }
    let pair = repr_text(&format!("{one}{space}{other}"));
    Err(format!("the pair {pair} shows two gaps ({}, {}); nothing was written", gap.min(before), gap.max(before)))
}

/// The letters with what the lines teach, and the words that could not be settled.
pub fn learn(lines: &[Line], before: &Title) -> Result<(Title, Vec<String>), String> {
    let mut title = before.clone();
    let mut pending: Vec<(&Mask, Pieces, &str)> = Vec::new();
    for (ink, text) in lines {
        let (pieces, spaces) = words(ink, text).map_err(|why| match why {
            Cannot::Empty(why) => format!("{why}; nothing was written"),
            Cannot::Cut(why) => format!("{}: {why}", repr_text(text)),
        })?;
        title.space_gaps.extend(&spaces);
        let texts: Vec<&str> = text.split(' ').collect();
        for ((first, second), gap) in texts.iter().zip(texts.iter().skip(1)).zip(spaces) {
            if let (Some(one), Some(other)) = (first.chars().next_back(), second.chars().next()) {
                measured(&mut title.word_pair_gaps, one, other, gap, " ")?;
            }
        }
        pending.extend(pieces.into_iter().zip(texts).map(|(pieces, word)| (ink, pieces, word)));
    }
    loop {
        let before = pending.len();
        let mut left = Vec::new();
        for (ink, pieces, word) in pending {
            let mut found: Vec<Vec<Placed>> = Vec::new();
            groups::settled(ink, &pieces, word, &[&title.letters], &mut |placed| {
                found.push(placed);
                found.len() < 2
            });
            match found.as_slice() {
                [] => {
                    let (word, pieces) = (repr_text(word), pieces.len());
                    return Err(format!("{word}: no grouping of its {pieces} pieces fits the letters already known, even with two letters touching; nothing was written"));
                }
                [placed] => {
                    placed.iter().for_each(|one| title.letters.set(&one.entry, one.ink(ink)));
                    for (one, next) in placed.iter().zip(placed.iter().skip(1)) {
                        let gap = next.columns.start as i32 - one.columns.end as i32;
                        title.letter_gaps.insert(gap);
                        measured(&mut title.pair_gaps, one.ends().1, next.ends().0, gap, "")?;
                    }
                }
                _ => left.push((ink, pieces, word)),
            }
        }
        pending = left;
        if pending.len() == before {
            break;
        }
    }
    if !title.has_a_spacing() {
        return Err("no spacing of the letters gives every gap seen; nothing was written".to_owned());
    }
    Ok((title, pending.into_iter().map(|(.., word)| word.to_owned()).collect()))
}

pub fn run(given: &Given, around: &Around) -> Done {
    let set = set_of(given).map_err(|refusal| format!("minimap-font: {refusal}; nothing was written"))?;
    let templates = Repository::new(given).map_err(|refusal| format!("minimap-font: {refusal}"))?.templates();
    let file = LetterFile { templates: &templates, name: "minimap", set };
    let (mut lines, mut sources) = (Vec::new(), Vec::<(String, &str)>::new());
    let titles = given.texts("title").unwrap_or_default();
    for [source, street, name] in titles.as_chunks::<3>().0 {
        for line in titled_lines(source, street, name, around)? {
            if !sources.iter().any(|(text, _)| *text == line.1) {
                sources.push((line.1.clone(), source));
            }
            lines.push(line);
        }
    }
    // Another set's letters are learned from its own pictures alone, so the shared letters are not taken to hold there. Once written, its file has every shared
    // letter that was not learned as left out, so it gives exactly what was learned.
    let before = if set != LetterSet::Crossover && !file.is_there() {
        Title::default()
    } else {
        Title::parse(&file.read()?).ok_or("the minimap's letters cannot be read; nothing was written")?
    };
    let (title, unsettled) = learn(&lines, &before)?;
    let mut new: Vec<&str> = title.letters.0.iter().map(|(entry, _)| entry.as_str()).filter(|entry| before.letters.get(entry).is_none()).collect();
    new.sort_unstable();
    println!("letters: {} ({} new: {})", title.letters.0.len(), new.len(), new.join(" "));
    for pair in new.iter().filter(|entry| groups::is_pair(entry)) {
        let texts = sources.iter().filter(|(text, _)| text.contains(pair)).map(|(text, source)| format!("{} ({source})", repr_text(text)));
        println!("two letters that touch, learned as one entry: {}, in {}", repr_text(pair), texts.collect::<Vec<_>>().join(", "));
    }
    let gaps = |gaps: &BTreeSet<i32>| gaps.iter().copied().collect::<Vec<_>>();
    println!("gaps between letters: {:?}; between words: {:?}", gaps(&title.letter_gaps), gaps(&title.space_gaps));
    println!("pairs of letters with a measured gap: {} inside words, {} across a space", title.pair_gaps.len(), title.word_pair_gaps.len());
    if !unsettled.is_empty() {
        println!("not settled yet, for want of other titles: {}", unsettled.join(", "));
    }
    if !given.is("dry_run") {
        println!("wrote {}", file.write(title.dump())?.display());
    }
    Ok(0)
}
