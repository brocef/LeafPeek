//! The letters that LeafPeek stores, for pictures from a Mac and from Windows. `build.rs` puts them into the program.

use std::sync::OnceLock;

use crate::Mask;
use crate::glyphs::{Font, Glyph};

/// Which computer's way of drawing text the letters are of. Text that the operating system draws looks different there.
/// Python: `FONT_SETS` in `leafpeek/engine/glyphs.py`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum LetterSet {
    /// A Mac's, where the game runs by CrossOver. Also every letter that is the same everywhere.
    Crossover,
    Windows,
}

/// Something made from letters, once for each set of them, when it is first asked for. It takes the place of Python's `per_set`:
///
/// ```
/// use leafpeek_picture::{Font, FontFile, LetterSet, PerSet};
/// static DIGITS: PerSet<Font> = PerSet::new(|set| Font::load(FontFile::Mesos, set));
/// assert!(DIGITS.of(LetterSet::Windows).can_draw("1,234"));
/// ```
pub struct PerSet<T> {
    make: fn(LetterSet) -> T,
    crossover: OnceLock<T>,
    windows: OnceLock<T>,
}

impl<T> PerSet<T> {
    pub const fn new(make: fn(LetterSet) -> T) -> Self {
        Self { make, crossover: OnceLock::new(), windows: OnceLock::new() }
    }

    pub fn of(&self, set: LetterSet) -> &T {
        let place = match set {
            LetterSet::Crossover => &self.crossover,
            LetterSet::Windows => &self.windows,
        };
        place.get_or_init(|| (self.make)(set))
    }
}

/// The files with letters that say how far apart they stand, so that a text can be read with them.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum FontFile {
    Bold12,
    Bold14,
    Changes,
    Mesos,
    Names,
    Numbers,
}

/// The files with nothing but each digit's picture.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum DigitFile {
    Counts,
    Level,
    Requirements,
}

/// The letters of the minimap's title, with the gaps that were measured between them (Python: `TitleFont` in `leafpeek/builtin/minimap.py`).
#[derive(Debug, Clone)]
pub struct TitleLetters {
    pub letters: Vec<(String, Mask)>,
    /// The empty columns that can be between two letters of a word, and between two words.
    pub letter_gaps: &'static [i32],
    pub space_gaps: &'static [i32],
    /// The gap measured for two neighbours, such as "An", inside a word, and with a space between them.
    pub pair_gaps: &'static [(&'static str, i32)],
    pub word_pair_gaps: &'static [(&'static str, i32)],
}

impl Font {
    /// A file's letters for a set. Python: `Font.load`.
    pub fn load(file: FontFile, set: LetterSet) -> Self {
        let stored = match file {
            FontFile::Bold12 => &data::BOLD12,
            FontFile::Bold14 => &data::BOLD14,
            FontFile::Changes => &data::CHANGES,
            FontFile::Mesos => &data::MESOS,
            FontFile::Names => &data::NAMES,
            FontFile::Numbers => &data::NUMBERS,
        };
        let glyph = |one: &data::Stored| Some((one.letter.to_owned(), Glyph { ink: one.ink()?, before: one.before, after: one.after }));
        Self::new(stored.of(set).iter().filter_map(glyph))
    }
}

/// The digits of a file, in its order, each with its picture. Python: `overlaid` for the files without spacing.
pub fn digits(file: DigitFile, set: LetterSet) -> Vec<(String, Mask)> {
    let stored = match file {
        DigitFile::Counts => &data::COUNTS,
        DigitFile::Level => &data::LEVEL,
        DigitFile::Requirements => &data::REQUIREMENTS,
    };
    pictures(stored.of(set))
}

/// Python: `title_font` in `leafpeek/builtin/minimap.py`, before anything is worked out from the gaps.
pub fn title(set: LetterSet) -> TitleLetters {
    let gaps = data::MINIMAP_GAPS.of(set);
    TitleLetters { letters: pictures(data::MINIMAP.of(set)), letter_gaps: gaps.letters, space_gaps: gaps.spaces, pair_gaps: gaps.pairs, word_pair_gaps: gaps.word_pairs }
}

fn pictures(stored: &[data::Stored]) -> Vec<(String, Mask)> {
    stored.iter().filter_map(|one| Some((one.letter.to_owned(), one.ink()?))).collect()
}

/// What `build.rs` wrote.
mod data {
    use super::{LetterSet, Mask};

    pub struct BothSets<T> {
        crossover: T,
        windows: T,
    }

    impl<T> BothSets<T> {
        pub fn of(&self, set: LetterSet) -> &T {
            match set {
                LetterSet::Crossover => &self.crossover,
                LetterSet::Windows => &self.windows,
            }
        }
    }

    pub struct Stored {
        pub letter: &'static str,
        rows: usize,
        columns: usize,
        /// Row by row, `#` for ink and `.` for none.
        ink: &'static str,
        pub before: i32,
        pub after: i32,
    }

    impl Stored {
        /// Never None: `build.rs` writes only letters whose size fits their pixels.
        pub fn ink(&self) -> Option<Mask> {
            Mask::new(self.rows, self.columns, self.ink.bytes().map(|pixel| [if pixel == b'#' { 255 } else { 0 }]).collect())
        }
    }

    pub struct StoredGaps {
        pub letters: &'static [i32],
        pub spaces: &'static [i32],
        pub pairs: &'static [(&'static str, i32)],
        pub word_pairs: &'static [(&'static str, i32)],
    }

    include!(concat!(env!("OUT_DIR"), "/letters.rs"));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn windows_letters_lie_over_the_shared_ones() {
        let (shared, windows) = (Font::load(FontFile::Names, LetterSet::Crossover), Font::load(FontFile::Names, LetterSet::Windows));
        assert_eq!((shared.letters().count(), windows.letters().count()), (76, 81));
        assert_ne!(shared.glyph("m"), windows.glyph("m"));
        assert_eq!(shared.glyph("B"), windows.glyph("B"));
        // "I" is one of the letters that Windows leaves out here.
        let bold = |set| Font::load(FontFile::Bold12, set).glyph("I").is_some();
        assert_eq!((bold(LetterSet::Crossover), bold(LetterSet::Windows)), (true, false));
    }

    #[test]
    fn every_file_gives_its_letters() {
        for set in [LetterSet::Crossover, LetterSet::Windows] {
            for file in [DigitFile::Counts, DigitFile::Level, DigitFile::Requirements] {
                assert_eq!(digits(file, set).iter().map(|(c, _)| c.as_str()).collect::<String>(), "0123456789");
            }
        }
        let gaps = |set| (title(set).letters.len(), title(set).letter_gaps.len(), title(set).pair_gaps.len(), title(set).word_pair_gaps.len());
        assert_eq!((gaps(LetterSet::Crossover).0, gaps(LetterSet::Crossover).2), (60, 175));
        assert_eq!((gaps(LetterSet::Windows).1, gaps(LetterSet::Windows).2, gaps(LetterSet::Windows).3), (3, 152, 36));
    }
}
