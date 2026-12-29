//! One line of a character's name, in a player's shop or in the game's window "Character Info", where something may lie over a part of it.
//!
//! Of each pixel one of three things is known: it is ink, it is ground, or **nothing**. A seller's weapon can hang over the name, and it has pixels as white as the
//! ink. So white counts for nothing where its column has a covered pixel, and where it touches a pixel of which nothing is known, also cornerwise, and so on
//! from pixel to pixel. Ground stays known everywhere.
//!
//! A letter is **whole** when all its columns are known and are exactly that letter. One seen in part never counts as whole, whatever fits.

use std::ops::Range;

use picture::{LetterSet, PerSet, View};

use crate::line_ink::{self, Column, FULL, Ink};
use crate::names::FONT;

/// So many letters of a name must be whole in the shop, or the window can be another player's: with 3, about 1 in 169,000 others passes, and with 2, 1 in 12,000
/// (docs/design.md, 6.5).
pub const ENOUGH: usize = 3;
/// A letter that is seen, and the column of the box in which its ink begins.
pub type Seen = (String, i64);

struct Letter {
    character: char,
    /// How far it moves the pen, and where its ink begins from there.
    advance: i32,
    before: i32,
    /// Its ink, without empty columns at its ends.
    ink: Ink,
}

/// The letters and digits, which are all that a name can have. There is no capital I: it looks exactly like a small l.
static LETTERS: PerSet<Vec<Letter>> = PerSet::new(|set| {
    let font = FONT.of(set);
    let one = |(name, glyph): (&str, &picture::Glyph)| {
        let character = name.chars().next().filter(|character| name.len() == 1 && character.is_ascii_alphanumeric())?;
        let all = line_ink::of(glyph.ink.view());
        let (first, last) = (all.iter().position(|column| *column != 0)?, all.iter().rposition(|column| *column != 0)?);
        Some(Letter { character, advance: font.advance(name).ok()?, before: glyph.before + first as i32, ink: all.get(first..=last)?.to_vec() })
    };
    font.letters().filter_map(one).collect()
});

fn letter(character: char, set: LetterSet) -> Option<&'static Letter> {
    let character = if character == 'I' { 'l' } else { character };
    LETTERS.of(set).iter().find(|letter| letter.character == character)
}

/// A name as the game draws it in a box: centred, and cut off at both ends where it is too wide.
struct Drawn {
    ink: Ink,
    /// Each letter with the columns of its ink, which can lie outside the box.
    letters: Vec<(char, Range<i64>)>,
}

/// None for a name with a character that no name has.
fn drawn(name: &str, width: usize, set: LetterSet) -> Option<Drawn> {
    let its: Vec<&Letter> = name.chars().map(|character| letter(character, set)).collect::<Option<_>>()?;
    let mut pen = (width as i32 - its.iter().map(|letter| letter.advance).sum::<i32>()).div_euclid(2);
    let mut found = Drawn { ink: vec![0; width], letters: Vec::with_capacity(its.len()) };
    for letter in its {
        let begin = i64::from(pen + letter.before);
        for (at, column) in (begin..).zip(&letter.ink) {
            if let Some(into) = usize::try_from(at).ok().and_then(|at| found.ink.get_mut(at)) {
                *into |= column;
            }
        }
        found.letters.push((letter.character, begin..begin + letter.ink.len() as i64));
        pen += letter.advance;
    }
    Some(found)
}

/// What is known of a name's line.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NameBox {
    ink: Ink,
    ground: Ink,
    covered: bool,
}

/// What a name in another box says of this one.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fit {
    /// It agrees with every pixel that is known, and enough of its letters are whole.
    Same,
    /// A pixel speaks against it.
    Another,
    /// Nothing speaks against it, and too little for it.
    NotEnough,
}

impl NameBox {
    /// `white`: the pixels of the ink's colour. `ground`: those of the ground's. What is neither is covered.
    pub fn of(white: View<1>, ground: View<1>) -> Self {
        let (white, ground) = (line_ink::of(white), line_ink::of(ground));
        let covered: Vec<Column> = white.iter().zip(&ground).map(|(white, ground)| FULL & !(white | ground)).collect();
        let mut unknown: Vec<Column> = covered.iter().zip(&white).map(|(covered, white)| if *covered == 0 { 0 } else { covered | white }).collect();
        loop {
            let spread = |column: Option<&Column>| column.map_or(0, |column| column | column << 1 | column >> 1);
            let grown: Vec<Column> = (0..unknown.len())
                .map(|at| {
                    let near = spread(at.checked_sub(1).and_then(|before| unknown.get(before))) | spread(unknown.get(at)) | spread(unknown.get(at + 1));
                    unknown.get(at).copied().unwrap_or(0) | near & white.get(at).copied().unwrap_or(0)
                })
                .collect();
            if grown == unknown {
                break;
            }
            unknown = grown;
        }
        let ink = white.iter().zip(&unknown).map(|(white, unknown)| white & !unknown).collect();
        Self { ink, ground, covered: covered.iter().any(|column| *column != 0) }
    }

    /// Whether something lies over the line.
    pub fn is_covered(&self) -> bool {
        self.covered
    }

    fn is_known(&self, column: i64) -> bool {
        let at = usize::try_from(column).ok();
        at.and_then(|at| Some(self.ink.get(at)? | self.ground.get(at)?)) == Some(FULL)
    }

    /// How many pixels are known in each column.
    pub fn known_columns(&self) -> Vec<u32> {
        self.ink.iter().zip(&self.ground).map(|(ink, ground)| (ink | ground).count_ones()).collect()
    }

    /// Whether this name is the one that stands here, as far as can be seen. Of a letter seen in part the ground is compared too, and it never counts as whole.
    /// None for a name that cannot be drawn.
    pub fn fit(&self, name: &str, set: LetterSet) -> Option<Fit> {
        let drawn = drawn(name, self.ink.len(), set)?;
        let against = |((ink, ground), its): ((&Column, &Column), &Column)| ink & !its != 0 || ground & its != 0;
        if self.ink.iter().zip(&self.ground).zip(&drawn.ink).any(against) {
            return Some(Fit::Another);
        }
        let whole = drawn.letters.iter().filter(|(_, columns)| columns.clone().all(|at| self.is_known(at))).count();
        Some(if whole >= ENOUGH { Fit::Same } else { Fit::NotEnough })
    }

    /// The letters that are whole, whosever name it is, from left to right. Letters can touch, so they are read a stretch of ink at a time: only one with a
    /// column of bare ground at each side, since a letter that the box or a cover cuts off can look like another one, and only where it reads in one way.
    pub fn whole_letters(&self, set: LetterSet) -> Vec<Seen> {
        let mut found = Vec::new();
        let bare = |at: usize| self.ground.get(at) == Some(&FULL);
        let mut at = 0;
        while at < self.ink.len() {
            if bare(at) {
                at += 1;
                continue;
            }
            let end = (at..self.ink.len()).find(|column| bare(*column)).unwrap_or(self.ink.len());
            let apart = at > 0 && end < self.ink.len();
            if apart && (at..end).all(|column| self.is_known(column as i64)) {
                found.extend(self.stretch(at..end, set));
            }
            at = end;
        }
        found
    }

    /// The letters of this stretch of ink.
    fn stretch(&self, columns: Range<usize>, set: LetterSet) -> Vec<Seen> {
        const WAYS: usize = 8;
        // One column more, since the f is stored with an empty last one
        let ink: Ink = self.ink.get(columns.clone()).unwrap_or_default().iter().copied().chain([0]).collect();
        let texts = FONT.of(set).texts(line_ink::mask(&ink).view(), None, Some(WAYS)).unwrap_or_default();
        let [text] = texts.as_slice() else { return Vec::new() };
        let Some(letters) = text.chars().map(|character| letter(character, set).filter(|_| character != ' ')).collect::<Option<Vec<_>>>() else { return Vec::new() };
        let mut pen = columns.start as i64 - letters.first().map_or(0, |first| i64::from(first.before));
        letters
            .into_iter()
            .map(|letter| {
                let begin = pen + i64::from(letter.before);
                pen += i64::from(letter.advance);
                (letter.character.to_string(), begin)
            })
            .collect()
    }
}

/// What whole letters say of a name that is known, by the name's places, from 0. A letter where the name has none speaks against the place after its last.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Said {
    pub agree: Vec<usize>,
    pub against: Vec<usize>,
}

/// Compares the letters that are whole in a shop with a name, I and l taken as one. Nobody says here from which computer the letters are, so they are compared
/// with those of both kinds, and the kind that fits better counts. A name that cannot be drawn has nothing said against it.
pub fn said_of(name: &str, seen: &[Seen], width: usize) -> Said {
    let one = |set: LetterSet| {
        let drawn = drawn(name, width, set)?;
        let mut said = Said::default();
        for (its, begin) in seen {
            let Some(its) = its.chars().next().and_then(|its| letter(its, set)) else { continue };
            let end = begin + its.ink.len() as i64;
            if let Some(place) = drawn.letters.iter().position(|(character, columns)| *character == its.character && columns.start == *begin) {
                said.agree.push(place);
                continue;
            }
            let before = said.against.len();
            said.against.extend(drawn.letters.iter().enumerate().filter(|(_, (_, columns))| columns.start < end && *begin < columns.end).map(|(place, _)| place));
            if said.against.len() == before {
                said.against.push(drawn.letters.len());
            }
        }
        Some(said)
    };
    let both = [LetterSet::Crossover, LetterSet::Windows].into_iter().filter_map(one);
    both.min_by_key(|said| (said.against.len(), usize::MAX - said.agree.len())).unwrap_or_default()
}
