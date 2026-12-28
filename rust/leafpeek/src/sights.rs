//! What a picture of the game can show, by the words of `tasks/words.txt` (docs/recordings.md, "What a recording shows").

use std::path::Path;

use files::Files;

/// The file of the words, beside the task files.
pub const WORDS: &str = "words.txt";

/// One word of the list.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Word {
    pub name: String,
    /// LeafPeek finds it in a picture. Else an agent says it after looking.
    pub read: bool,
}

/// The words in the folder of the task files, or what is wrong with their file.
pub fn words(files: &dyn Files, folder: &Path) -> Result<Vec<Word>, String> {
    let data = files.read(&folder.join(WORDS)).map_err(|error| format!("{WORDS} cannot be read: {}", files::kind(&error)))?;
    let text = files::read_text(&data).map_err(|_| format!("{WORDS} cannot be read: it is no text"))?;
    let word = |line: &str| {
        let mut parts = line.splitn(3, " | ").map(str::trim);
        let (name, who, meaning) = (parts.next()?, parts.next()?, parts.next()?);
        let plain = !name.is_empty() && name.split('-').all(|part| !part.is_empty() && part.bytes().all(|letter| letter.is_ascii_lowercase()));
        (plain && matches!(who, "read" | "added") && !meaning.is_empty()).then(|| Word { name: name.to_owned(), read: who == "read" })
    };
    let lines = text.lines().filter(|line| !line.trim().is_empty() && !line.starts_with('#'));
    lines.map(|line| word(line).ok_or_else(|| format!("{WORDS}: this is no word, `read` or `added`, and a meaning: {line}"))).collect()
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use reader::tables::{items, maps};

    use super::*;

    /// The most words that the list may have. A longer one is somebody's decision.
    const MOST: usize = 12;

    #[test]
    fn the_words_are_few_and_none_is_the_name_of_an_item_or_a_map() {
        let words = words(&files::Disk, &Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tasks")).unwrap();
        assert!((1..=MOST).contains(&words.len()), "{} words", words.len());
        for word in words {
            let name = word.name.replace('-', " ");
            assert!(!items::table().iter().any(|item| item.name.eq_ignore_ascii_case(&name)), "{name} is an item");
            assert!(!maps::table().iter().any(|map| map.name.eq_ignore_ascii_case(&name) || map.street.eq_ignore_ascii_case(&name)), "{name} is a map");
        }
    }

    #[test]
    fn a_line_that_is_no_word_is_told() {
        let (files, folder) = (files::Memory::new(|| 0.0), Path::new("/tasks"));
        files.make_folders(folder).unwrap();
        assert!(words(&files, folder).unwrap_err().starts_with("words.txt cannot be read"));
        for line in ["own shop | read | a shop", "shop | seen | a shop", "shop | read | ", "shop"] {
            files.write(&folder.join(WORDS), format!("# A list\n\n{line}\n").as_bytes()).unwrap();
            assert_eq!(words(&files, folder), Err(format!("words.txt: this is no word, `read` or `added`, and a meaning: {line}")));
        }
    }
}
