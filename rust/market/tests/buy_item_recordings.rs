//! How often the button "BUY ITEM" is seen in the owner's stored pictures of shops, and how many pages of a list are lost where a row counts only from a picture that
//! shows it. The pictures show players' names, so they are on the owner's computers alone, and only counts are told. Left out unless it is asked for:
//! `cargo test --release -p leafpeek-market --test buy_item_recordings -- --ignored --nocapture`.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::BTreeSet;
use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::sync::atomic::{AtomicUsize, Ordering};

use picture::{LetterSet, Pixels};
use reader::analysis::{ALL, Asked, Wanted, analyse_wanted};
use types::{Json, PlayerShop, PlayerShopRow, Value};

fn data() -> PathBuf {
    std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from)
}

fn opened(path: &Path) -> Option<Pixels> {
    let mut reader = png::Decoder::new(BufReader::new(File::open(path).ok()?)).read_info().ok()?;
    let mut values = vec![0; reader.output_buffer_size()?];
    let info = reader.next_frame(&mut values).ok()?;
    let pixels: Vec<[u8; 3]> = match info.color_type {
        png::ColorType::Rgb => values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect(),
        png::ColorType::Rgba => values.as_chunks().0.iter().map(|[red, green, blue, _]| [*blue, *green, *red]).collect(),
        _ => return None,
    };
    Pixels::new(info.height as usize, info.width as usize, pixels)
}

/// The shop in a picture, or None where none is in sight.
fn shop(path: &Path, browser: bool, letters: LetterSet) -> Option<PlayerShop> {
    let pixels = opened(path)?;
    let needed: BTreeSet<&'static str> = ["player_shop"].into();
    let asked = Asked { browser, letters, kept: None, panels: ALL };
    let mut found = analyse_wanted(&pixels, &asked, Wanted { needed: Some(&needed), ..Wanted::default() }, &mut |_| {});
    match found.analysis.readings.remove("player_shop")?.value? {
        Value::PlayerShop(shop) => Some(shop),
        _ => None,
    }
}

/// Pictures in the order in which they were taken.
struct Series {
    files: Vec<PathBuf>,
    browser: bool,
    letters: LetterSet,
}

fn recordings() -> Vec<Series> {
    let mut found = Vec::new();
    let Ok(folders) = std::fs::read_dir(data().join("recordings")) else { return found };
    for folder in folders.map(|folder| folder.unwrap().path()) {
        let Ok(lines) = std::fs::read_to_string(folder.join("recording.jsonl")) else { continue };
        let lines: Vec<Json> = lines.lines().filter_map(|line| Json::parse(line).ok()).collect();
        let windows = lines.first().and_then(|first| first.get("platform")).and_then(Json::text) == Some("windows");
        let files = lines.iter().filter_map(|line| line.get("file").and_then(Json::text)).map(|file| folder.join(file)).collect();
        found.push(Series { files, browser: false, letters: if windows { LetterSet::Windows } else { LetterSet::Crossover } });
    }
    found
}

/// Pictures that a browser sent, in folders of their own.
fn from_a_browser() -> Vec<Series> {
    let Ok(folders) = std::fs::read_dir(data().join("browser-check")) else { return Vec::new() };
    let pictures = |folder: PathBuf| {
        let mut files: Vec<PathBuf> = std::fs::read_dir(folder).into_iter().flatten().map(|file| file.unwrap().path()).collect();
        files.retain(|file| file.extension().is_some_and(|end| end == "png"));
        files.sort();
        Series { files, browser: true, letters: LetterSet::Windows } // with the other letters hardly a row reads
    };
    folders.map(|folder| folder.unwrap().path()).filter(|folder| folder.is_dir()).map(pictures).collect()
}

fn read(series: &[Series]) -> Vec<Vec<Option<PlayerShop>>> {
    let every: Vec<(usize, usize)> = series.iter().enumerate().flat_map(|(one, its)| (0..its.files.len()).map(move |file| (one, file))).collect();
    let found = Mutex::new(series.iter().map(|its| vec![None; its.files.len()]).collect::<Vec<_>>());
    let next = AtomicUsize::new(0);
    std::thread::scope(|scope| {
        for _ in 0..6 {
            scope.spawn(|| {
                while let Some((one, file)) = every.get(next.fetch_add(1, Ordering::Relaxed)) {
                    let its = &series[*one];
                    let shop = shop(&its.files[*file], its.browser, its.letters);
                    found.lock().unwrap()[*one][*file] = shop;
                }
            });
        }
    });
    found.into_inner().unwrap()
}

fn rows(shop: &PlayerShop) -> impl Iterator<Item = (usize, &PlayerShopRow)> {
    shop.rows.iter().enumerate().filter_map(|(place, row)| Some((place, row.as_ref()?)))
}

/// Whether the two show one page as far as both read: no place has another row, and one at least has the same.
fn one_page(one: &PlayerShop, other: &PlayerShop) -> bool {
    let both: Vec<bool> = one.rows.iter().zip(&other.rows).filter_map(|(one, other)| Some(one.as_ref()? == other.as_ref()?)).collect();
    both.contains(&true) && !both.contains(&false)
}

#[derive(Default)]
struct Counts {
    pictures: usize,
    with_button: usize,
    shops: usize,
    shops_with_button: usize,
    /// Pages of which a row reads; those of which no picture has the button; and those whose rows some picture with the button does not have, all of them.
    pages: usize,
    without_button: usize,
    /// Different rows; those never read in a picture with the button; and those not even in a picture beside one that has it and shows the same page.
    rows: usize,
    lost: usize,
    lost_beside_too: usize,
    own_pictures: usize,
    own_with_button: usize,
}

/// One shop for as long as it is in sight under one title.
fn count(shop: &[&PlayerShop], into: &mut Counts) {
    if shop.iter().any(|one| one.own_open.is_some()) {
        into.own_pictures += shop.len();
        into.own_with_button += shop.iter().filter(|one| one.buy_item).count();
        return;
    }
    into.pictures += shop.len();
    into.with_button += shop.iter().filter(|one| one.buy_item).count();
    into.shops += 1;
    into.shops_with_button += usize::from(shop.iter().any(|one| one.buy_item));
    for page in shop.chunk_by(|one, next| one_page(one, next)).filter(|page| page.iter().any(|one| rows(one).next().is_some())) {
        into.pages += 1;
        into.without_button += usize::from(!page.iter().any(|one| one.buy_item));
    }
    let has = |found: &[(usize, PlayerShopRow)], row: &(usize, PlayerShopRow)| found.iter().any(|one| one.1 == row.1);
    let (mut every, mut same, mut beside) = (Vec::new(), Vec::new(), Vec::new());
    for (at, one) in shop.iter().enumerate() {
        let near = [at.checked_sub(1), Some(at + 1)].into_iter().flatten().filter_map(|at| shop.get(at));
        let shown = near.into_iter().any(|other| other.buy_item && one_page(one, other));
        for row in rows(one).map(|(place, row)| (place, row.clone())) {
            for (counts, list) in [(true, &mut every), (one.buy_item, &mut same), (one.buy_item || shown, &mut beside)] {
                if counts && !has(list, &row) {
                    list.push(row.clone());
                }
            }
        }
    }
    into.rows += every.len();
    into.lost += every.len() - same.len();
    into.lost_beside_too += every.len() - beside.len();
}

fn told(what: &str, series: &[Series]) {
    let mut counts = Counts::default();
    for its in read(series) {
        for in_sight in its.split(Option::is_none) {
            let shops: Vec<&PlayerShop> = in_sight.iter().flatten().collect();
            let whose = |shop: &PlayerShop| if shop.buy_item { Some(false) } else { shop.own_open.map(|_| true) };
            let agree = |one: Option<bool>, next: Option<bool>| one == next || one.is_none() || next.is_none();
            let one_shop = |one: &&PlayerShop, next: &&PlayerShop| (one.title == next.title || one.title.is_none() || next.title.is_none()) && agree(whose(one), whose(next));
            for shop in shops.chunk_by(one_shop) {
                count(shop, &mut counts);
            }
        }
    }
    let Counts { pictures, with_button, shops, shops_with_button, pages, without_button, rows, lost, lost_beside_too, own_pictures, own_with_button } = counts;
    println!(
        "{what}: another player's shop: BUY ITEM in {shops_with_button} of {shops} shops and {with_button} of {pictures} pictures; the own one: in {own_with_button} of {own_pictures} pictures"
    );
    println!("  {without_button} of {pages} pages without it; of {rows} rows {lost} are in no picture with it, {lost_beside_too} also in none beside such a one");
    assert_eq!(own_with_button, 0);
}

#[test]
#[ignore = "needs the owner's pictures"]
fn buy_item_in_the_stored_pictures() {
    told("recordings", &recordings());
    told("from a browser", &from_a_browser());
}
