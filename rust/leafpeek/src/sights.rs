//! What a picture of the game can show, by the words of `tasks/words.txt` (docs/recordings.md, "What a recording shows").

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use files::Files;
use picture::{LetterSet, Pixels};
use reader::analysis::{Asked, analyse_in_steps};
use reader::before_play;
use reader::descriptions::DescriptionPanel;
use reader::inventory::InventoryWindow;
use reader::panels::Panel;
use reader::player_shop::PlayerShopWindow;
use reader::status_bar::StatusBar;
use types::{Description, PlayerShop, Reading, Value};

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

/// The words that `read` can find. The list marks these with `read`.
pub const FOUND: [&str; 8] = ["own-shop", "player-shop", "inventory", "description", "equipment", "bundles", "long-list", "before-play"];

/// What this picture surely shows, of the words in `FOUND`.
pub fn read(pixels: &Pixels, letters: LetterSet) -> BTreeSet<&'static str> {
    let panels: [&dyn Panel; 4] = [&StatusBar, &PlayerShopWindow, &InventoryWindow, &DescriptionPanel];
    let readings = analyse_in_steps(pixels, &Asked { browser: false, letters, kept: None, panels: &panels }, &mut |_| ()).readings;
    let mut found = seen(&readings);
    if !readings.contains_key("level") || value(&readings, "level").is_none() {
        // The book stands behind the screens before play, where there is no status bar
        found.extend(before_play::book_at(pixels).map(|_| "before-play"));
    }
    found
}

fn value<'a>(readings: &'a BTreeMap<&'static str, Reading>, name: &str) -> Option<&'a Value> {
    readings.get(name)?.value.as_ref()
}

/// The words that the readings of one picture tell.
fn seen(readings: &BTreeMap<&'static str, Reading>) -> BTreeSet<&'static str> {
    let mut found = BTreeSet::new();
    if let Some(Value::PlayerShop(shop)) = value(readings, "player_shop") {
        let character = if let Some(Value::Text(name)) = value(readings, "character_name") { Some(name.as_str()) } else { None };
        found.extend(of_shop(shop, character));
    }
    if value(readings, "inventory").is_some() {
        found.insert("inventory");
    }
    // The first is that of the item under the mouse; the worn one's stands beside it
    if let Some(Value::Descriptions(all)) = value(readings, "descriptions")
        && let Some(first) = all.first()
    {
        found.insert("description");
        found.extend(is_equipment(first).then_some("equipment"));
    }
    found
}

/// The first digit of an equipment's ID is 1, and it has seven.
fn is_equipment(description: &Description) -> bool {
    description.equipment.is_some() || description.id.is_some_and(|id| id / 1_000_000 == 1)
}

fn of_shop(shop: &PlayerShop, character: Option<&str>) -> Vec<&'static str> {
    let rows = || shop.rows.iter().flatten();
    let own = match (shop.own_open, shop.seller.as_deref(), character) {
        (Some(_), ..) => Some(true), // only the player's own shop has that button
        (None, Some(seller), Some(character)) => Some(seller == character),
        _ => None,
    };
    let mut found = Vec::new();
    match own {
        Some(true) if rows().next().is_some() => found.push("own-shop"),
        Some(false) => found.push("player-shop"),
        _ => {}
    }
    if rows().any(|row| row.count > 1 && row.per_bundle > 1) {
        found.push("bundles");
    }
    if shop.first_row_visible == Some(false) || shop.last_row_visible == Some(false) {
        found.push("long-list");
    }
    found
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
    fn leafpeek_finds_each_word_that_the_list_calls_read_and_no_other() {
        let words = words(&files::Disk, &Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tasks")).unwrap();
        let read: BTreeSet<&str> = words.iter().filter(|word| word.read).map(|word| word.name.as_str()).collect();
        assert_eq!(read, BTreeSet::from(FOUND));
    }

    /// What is found in a picture of the repository.
    fn found(name: &str) -> Vec<&'static str> {
        let pixels = frames::pictures::read(&files::Disk, &Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(name)).unwrap();
        read(&pixels, LetterSet::Crossover).into_iter().collect()
    }

    #[test]
    fn pictures_of_the_repository_show_what_they_show() {
        assert_eq!(found("rust/books/pictures/story-entering-000-own-mac.png"), ["before-play"]);
        assert_eq!(found("rust/books/pictures/story-panels-008-own-mac.png"), ["inventory"]);
        assert_eq!(found("rust/books/pictures/story-panels-005-own-mac.png"), ["description"]);
        assert_eq!(found("tests/fixtures/bold_edge/721-box.png"), ["description", "equipment"]);
        // A shop stands beside it, but the character's name does not read there, so that nobody knows whose shop it is
        assert_eq!(found("rust/books/pictures/story-panels-003-own-mac.png"), ["inventory"]);
        // The window Change Channel, and a shop of the game
        assert_eq!(found("rust/books/pictures/story-panels-006-own-mac.png"), Vec::<&str>::new());
        assert_eq!(found("rust/books/pictures/shop-043-own-windows.png"), Vec::<&str>::new());
    }

    /// The repository has no whole picture of the own shop, of bundles or of a long list, so these readings are made by hand.
    #[test]
    fn a_shop_is_the_player_s_own_by_its_button_or_its_seller() {
        let row = |count, per_bundle| {
            let (name, price) = ("Lupin Doll".to_owned(), 350);
            Some(types::PlayerShopRow { name, id: Some(4_000_039), category: None, count, per_bundle, price, sold: count == 0, place: None })
        };
        let shop = |seller: Option<&str>, own_open, rows: Vec<Option<types::PlayerShopRow>>| PlayerShop {
            title: None,
            seller: seller.map(str::to_owned),
            covered: vec![None; rows.len()],
            price_end_covered: vec![false; rows.len()],
            text_in_view: vec![true; rows.len()],
            rows,
            first_row_visible: Some(true),
            last_row_visible: Some(true),
            scroll_position: None,
            own_open,
        };
        let of = |shop: &PlayerShop| of_shop(shop, Some("Leaf"));
        assert_eq!(of(&shop(None, Some(false), vec![row(1, 3)])), ["own-shop"]);
        assert_eq!(of(&shop(Some("Leaf"), None, vec![row(1, 1)])), ["own-shop"]);
        assert_eq!(of(&shop(Some("Leaf"), None, vec![None, None])), Vec::<&str>::new(), "no item in its list");
        assert_eq!(of(&shop(Some("Twig"), None, vec![None])), ["player-shop"]);
        assert_eq!(of(&shop(None, None, vec![row(1, 1)])), Vec::<&str>::new(), "a seller that does not read");
        assert_eq!(of_shop(&shop(Some("Leaf"), None, vec![row(1, 1)]), None), Vec::<&str>::new(), "a character that does not read");
        assert_eq!(of(&shop(Some("Leaf"), None, vec![row(3, 1), row(2, 3)])), ["own-shop", "bundles"]);
        assert_eq!(of(&shop(Some("Twig"), None, vec![row(3, 1), row(1, 3), row(0, 3)])), ["player-shop"]);
        for end in [Some(false), None] {
            let list = PlayerShop { last_row_visible: end, ..shop(Some("Twig"), None, vec![row(1, 1)]) };
            assert_eq!(of(&list).contains(&"long-list"), end.is_some());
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
