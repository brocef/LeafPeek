//! How many rows of an item the page says were seen, in a shop whose pages show the same wares: page by page through the whole plugin.
//! A page is written as letters, one for each row; a small letter is a sold row, "Á" is A at another price, and "?" a row that does not read.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod folder;

use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use files::Disk;
use folder::{Chance, Folder};
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::page::{Page, Told};
use leafpeek_market::prices;
use leafpeek_market::store::{Outside, Store, USUAL_WAIT};
use plugin::{Around, Runner};
use types::Json;

const START: f64 = 1_000_000.0;
type Way<'a> = &'a [(i64, &'a str)];
/// The shop recorded on 2026-12-21, whose last two pages are the same.
const RECORDED: Way = &[(0, "aabcbc"), (62, "BCBCBc"), (124, "BCBCBC"), (186, "BCBCBC")];

fn row(number: usize, letter: char) -> String {
    if letter == '?' {
        return "null".to_owned();
    }
    let (sold, price) = (letter.is_lowercase(), if letter == 'Á' { 110 } else { 100 });
    let name = letter.to_uppercase().next().unwrap().to_string().replace('Á', "A");
    let (count, top) = (i64::from(!sold), 156 + 40 * number);
    format!(r#"{{"name": "Item {name}", "id": null, "category": "Etc", "count": {count}, "per_bundle": 1, "price": {price}, "sold": {sold}, "place": [5, {top}, 199, 36]}}"#)
}

/// The thumb at -1: it does not read. A first page of fewer than six rows is the whole list.
fn state(time: f64, thumb: i64, letters: &str) -> Json {
    let rows = letters.chars().enumerate().map(|(k, letter)| row(k, letter)).collect::<Vec<_>>().join(", ");
    let (first, last, at) = if thumb < 0 {
        ("null".into(), "null".into(), "null".into())
    } else {
        ((thumb == 0).to_string(), (thumb == 186 || (thumb == 0 && letters.chars().count() < 6)).to_string(), thumb.to_string())
    };
    let shop =
        format!(r#"{{"title": "Made-up wares", "seller": "Seller X", "rows": [{rows}], "first_row_visible": {first}, "last_row_visible": {last}, "scroll_position": {at}}}"#);
    let text = format!(
        r#"{{"type": "state", "time": {time:?}, "values": {{"player_shop": {{"value": {shop}, "read_at": {time:?}, "visible": true}}}},
        "areas": {{"player_shop": {{"x": 100, "y": 50, "width": 700, "height": 500, "reason": "", "scale": 1}}}}, "scale": 1, "text_size": 1.0,
        "picture_time": {time:?}, "new_picture_time": {time:?}, "unread": []}}"#
    );
    Json::parse(&text).unwrap()
}

/// The store after the shop was seen in these pictures, half a second apart, and closed.
fn after(pictures: &[(i64, String)]) -> (Folder, Store) {
    static MADE: AtomicUsize = AtomicUsize::new(0); // the tests run at the same time, each with folders of its own
    let folder = Folder::new(&format!("pages-{}", MADE.fetch_add(1, Ordering::Relaxed)));
    let open = || Store::open(&folder.database(), USUAL_WAIT, Outside::new(Rc::new(|| START), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap();
    let mut runner = Runner::new(Analyzer::new(Rc::new(|| START)), Around::for_tests());
    runner.plugin().open(Rc::new(open()), String::new()).unwrap();
    for (k, (thumb, letters)) in pictures.iter().enumerate() {
        runner.receive(&state(START + k as f64 / 2.0, *thumb, letters)).unwrap();
    }
    runner.plugin().close().unwrap();
    let store = open();
    (folder, store)
}

/// Each page in two pictures.
fn twice(pages: Way) -> Vec<(i64, String)> {
    pages.iter().flat_map(|(at, rows)| [(*at, (*rows).to_owned()), (*at, (*rows).to_owned())]).collect()
}

/// How many rows were seen for sale, and how many sold.
fn seen(store: &Store, letter: char) -> (i64, i64) {
    let summary = prices::item(store, &format!("Item {letter}"), START, None).unwrap().summary;
    (summary.seen_listed, summary.seen_sold)
}

fn seen_after(pages: Way) -> Vec<(char, i64, i64)> {
    let (_folder, store) = after(&twice(pages));
    ('A'..='Z').map(|letter| (letter, seen(&store, letter))).filter(|(_, seen)| *seen != (0, 0)).map(|(letter, (listed, sold))| (letter, listed, sold)).collect()
}

#[test]
fn the_recorded_shop_has_24_rows_whichever_way_its_pages_are_turned() {
    let up: Vec<(i64, &str)> = RECORDED.iter().rev().copied().collect();
    let as_it_was: Vec<(i64, &str)> = RECORDED.iter().chain(up.iter().skip(1)).chain(&RECORDED[1..2]).copied().collect();
    for way in [RECORDED, &up, &as_it_was] {
        assert_eq!(seen_after(way), [('A', 0, 2), ('B', 9, 2), ('C', 8, 3)], "{way:?}");
    }
    let (_folder, store) = after(&twice(RECORDED));
    assert_eq!(store.counts().unwrap(), (1, 12)); // what is stored of the listings, and the sales are compared by, is as in 0.3
    assert!(store.tables().unwrap()["sales"].is_empty());
}

#[test]
fn rows_alike_on_several_pages_are_each_counted_and_a_page_seen_again_is_not() {
    assert_eq!(seen_after(&[(0, "AAAAAA"), (93, "AAAAAA"), (186, "AAAAAA")]), [('A', 18, 0)]);
    assert_eq!(seen_after(&[(0, "AAAAAA"), (93, "AAAAAA"), (186, "AA"), (93, "AAAAAA"), (0, "AAAAAA")]), [('A', 14, 0)]);
    assert_eq!(seen_after(&[(0, "AABCDE"), (186, "AA")]), [('A', 4, 0), ('B', 1, 0), ('C', 1, 0), ('D', 1, 0), ('E', 1, 0)]);
    assert_eq!(seen_after(&[(0, "AAAAAA"), (93, "ÁÁÁÁÁÁ"), (186, "ÁÁÁÁÁÁ")]), [('A', 18, 0)]); // at two prices
    assert_eq!(seen_after(&[(0, "AAAAAA"), (93, "AAAAAA")]), [('A', 12, 0)]); // the third page was not seen
}

#[test]
fn a_picture_whose_thumb_does_not_read_adds_no_page() {
    assert_eq!(seen_after(&[(0, "AAAAAA"), (-1, "AAAAAA")]), [('A', 6, 0)]);
    assert_eq!(seen_after(&[(0, "AAAAAA"), (-1, "AAAAAA"), (186, "AAA")]), [('A', 9, 0)]);
}

#[test]
fn a_shop_seen_by_one_page_has_the_rows_of_it() {
    assert_eq!(seen_after(&[(0, "AAbBCD")]), [('A', 2, 0), ('B', 1, 1), ('C', 1, 0), ('D', 1, 0)]);
}

/// The page's list of items counts by itself, apart from the item in full that the other tests ask.
#[test]
fn the_list_of_items_counts_all_pages_too() {
    let (_folder, store) = after(&twice(&[(0, "AAAAAA"), (93, "AAAAAA"), (186, "AAAAAA")]));
    let parts = Page::new(Rc::new(store), Rc::new(|| START)).parts(&Told::default(), -10, 10).unwrap();
    let written: String = parts.iter().map(|part| Json::from(part.message()).written()).collect();
    assert!(written.contains("\"seen listed 18 times\""), "{written}");
}

/// A known limit (docs/design.md, "Seen sold"): what is stored of a place is only what it showed last, so a row that sells during the visit leaves the count
/// where the places tell of more rows than one picture did.
#[test]
fn a_row_that_sells_during_the_visit_is_no_longer_seen_listed_in_a_shop_of_several_pages() {
    assert_eq!(seen_after(&[(0, "AAAAAA"), (186, "AAAAAA"), (0, "aAAAAA")]), [('A', 11, 1)]);
    assert_eq!(seen_after(&[(0, "AAAAAA"), (0, "aAAAAA")]), [('A', 6, 1)]); // one page: the picture before the sale counts
}

/// A known limit (docs/design.md, `ShopSlots`): a page full of the wares of another one, each there once, is taken for that page in a list of another length.
#[test]
fn full_pages_of_the_same_different_wares_count_too_few_and_never_too_many() {
    let ways: [(Way, &str); 4] = [
        (&[(0, "ABCDEF"), (93, "ABCDEF"), (186, "ABCDEF")], "ABCDEF"),
        (&[(0, "ABCDEF"), (93, "ABCDEF"), (186, "ABCDEF"), (93, "ABCDEF"), (0, "ABCDEF")], "ABCDEF"),
        (&[(0, "ABCDEF"), (93, "GHIJKL"), (186, "ABCDEF")], "ABCDEFGHIJKL"),
        (&[(0, "ABCDEF"), (93, "ABCDEG"), (186, "ABCDEH")], "ABCDEFGH"),
    ];
    for (way, wares) in ways {
        let counted = seen_after(way);
        assert_eq!(counted.iter().map(|(letter, ..)| *letter).collect::<String>(), wares, "{way:?}");
        assert!(counted.iter().all(|(_, listed, sold)| (1..=3).contains(listed) && *sold == 0), "{way:?}: {counted:?}");
    }
}

/// Made-up shops of 1 to 5 pages and few wares, whose visitor turns the pages at will while rows sell, and are covered, and the thumb does not always read.
#[test]
fn no_item_is_counted_more_often_than_the_shop_has_it() {
    let mut chance = Chance(20_261_228);
    let mut more_than_a_page = 0;
    for shop in 0..150 {
        let wares = 1 + chance.below(5) as u64;
        let mut list: Vec<char> = (0..1 + chance.below(30)).map(|_| (b'A' + chance.below(wares) as u8) as char).collect();
        let pages = list.len().div_ceil(6);
        let mut pictures = Vec::new();
        for _ in 0..3 + chance.below(8) {
            let page = chance.below(pages as u64);
            for _ in 0..1 + chance.below(3) {
                let thumb = if chance.below(8) == 0 {
                    -1
                } else if pages == 1 {
                    0
                } else {
                    (186.0 * page as f64 / (pages - 1) as f64).round() as i64
                };
                let rows = list.iter().skip(6 * page).take(6).map(|row| if chance.below(12) == 0 { '?' } else { *row }).collect();
                pictures.push((thumb, rows));
            }
            if chance.below(3) == 0 {
                let sells = chance.below(list.len() as u64);
                list[sells] = list[sells].to_ascii_lowercase();
            }
        }
        let (_folder, store) = after(&pictures);
        for letter in ('A'..='E').filter(|letter| list.iter().any(|row| row.eq_ignore_ascii_case(letter))) {
            let of = |wanted: char| list.iter().filter(|row| **row == wanted).count() as i64;
            let (sold, all) = (of(letter.to_ascii_lowercase()), of(letter) + of(letter.to_ascii_lowercase()));
            let counted = seen(&store, letter);
            assert!(counted.0 <= all && counted.1 <= sold, "shop {shop}, {letter}: {counted:?} of {all}, {sold} sold; {pictures:?}");
            more_than_a_page += usize::from(counted.0 > 6);
        }
    }
    assert!(more_than_a_page > 50, "{more_than_a_page}");
}

#[test]
fn a_row_that_moved_up_to_the_page_before_is_one_row() {
    assert_eq!(seen_after(&[(0, "ABCDEF"), (186, "GHI"), (0, "BCDEFG")]).iter().find(|one| one.0 == 'G'), Some(&('G', 1, 0)));
    assert_eq!(seen_after(&[(0, "ABCDEF"), (93, "GHIJKL"), (186, "MN"), (0, "BCDEFG")]).iter().find(|one| one.0 == 'G'), Some(&('G', 1, 0)));
}

/// The seller takes rows out while the visitor looks at other pages. Nobody can tell then that a row moved up to a page seen later, so it can count
/// twice, and a whole page where the list lost one.
#[test]
fn rows_taken_out_unseen_make_at_most_a_page_too_many_and_seldom() {
    let mut chance = Chance(7);
    let mut wrong = 0;
    for shop in 0..200 {
        let wares = 1 + chance.below(12) as u64;
        let mut list: Vec<char> = (0..7 + chance.below(20)).map(|_| (b'A' + chance.below(wares) as u8) as char).collect();
        let (had, mut out, mut pictures) = (list.clone(), 0, Vec::new());
        for turn in 0..3 + chance.below(6) {
            let pages = list.len().div_ceil(6).max(1);
            let page = chance.below(pages as u64);
            let thumb = if pages == 1 { 0 } else { (186.0 * page as f64 / (pages - 1) as f64).round() as i64 };
            for _ in 0..2 {
                pictures.push((thumb, list.iter().skip(6 * page).take(6).collect::<String>()));
            }
            if turn > 0 && chance.below(3) == 0 && list.len() > 2 {
                list.remove(chance.below(list.len() as u64));
                out += 1;
            }
        }
        let (_folder, store) = after(&pictures);
        for letter in 'A'..='L' {
            let over = seen(&store, letter).0 - had.iter().filter(|row| **row == letter).count() as i64;
            assert!(over <= if out == 0 { 0 } else { 6 }, "shop {shop}, {letter}: {over} too many, {out} taken out; {pictures:?}");
            wrong += i64::from(over > 0);
        }
    }
    assert!(wrong <= 10, "{wrong}");
}
