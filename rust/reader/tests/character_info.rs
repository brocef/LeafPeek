//! The game's window "Character Info" beside a player's shop, in pictures put together from the templates with made names, and in recordings where a computer has them.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

mod made;

use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::time::Instant;

use leafpeek_reader::analysis::{ALL as EVERY_PANEL, Asked, Found, Wanted, analyse_wanted};
use leafpeek_reader::character_info::{self, CharacterInfoWindow};
use leafpeek_reader::name_box::{Fit, NameBox};
use leafpeek_reader::panels::{Context, Panel, PanelPlace};
use leafpeek_reader::player_shop::PlayerShopWindow;
use leafpeek_reader::showable::showable;
use leafpeek_reader::to_sell::ToSellWindow;
use made::{ALL, COVER, Chance, Drawing, NOTHING, Parts, SHOP, SHOP_LINE, WHITE, WINDOW, WINDOW_LINE, ink, places};
use picture::{Area, LetterSet, Mask, Pixels};
use types::{Analysis, PlayerShop, Value};

const WINDOWS: LetterSet = LetterSet::Windows;
const BOTH: [LetterSet; 2] = [LetterSet::Crossover, LetterSet::Windows];
static PANELS: &[&dyn Panel] = &[&PlayerShopWindow, &CharacterInfoWindow];

fn read_from(pixels: &Pixels, letters: LetterSet, browser: bool, shop_was: Option<PanelPlace>) -> Analysis {
    let asked = Asked { browser, letters, kept: None, panels: PANELS };
    let Found { analysis, faults, undeclared, .. } = analyse_wanted(pixels, &asked, Wanted { shop_was, ..Wanted::default() }, &mut |_| ());
    assert!(faults.is_empty() && undeclared.is_empty(), "{faults:?} {undeclared:?}");
    analysis
}

/// What the window says: the seller, and the answer; "not_open" where it is not there.
fn told(analysis: &Analysis) -> (Option<String>, String) {
    match &analysis.readings["character_info"] {
        types::Reading { value: Some(Value::CharacterInfo(info)), .. } => (info.seller.clone(), info.answer.to_string()),
        reading => (None, reading.reason.to_owned()),
    }
}

fn answer(drawing: &Drawing) -> (Option<String>, String) {
    answer_in(drawing, WINDOWS)
}

fn answer_in(drawing: &Drawing, letters: LetterSet) -> (Option<String>, String) {
    told(&read_from(&drawing.pixels(), letters, false, None))
}

fn only(answer: &str) -> (Option<String>, String) {
    (None, answer.to_owned())
}

fn shop_of(analysis: &Analysis) -> &PlayerShop {
    let Some(Value::PlayerShop(shop)) = &analysis.readings["player_shop"].value else { panic!("no shop is read") };
    shop
}

/// A shop with one name and the window with another.
fn both(shop: &str, window: &str, letters: LetterSet) -> Drawing {
    let mut drawing = Drawing::new();
    drawing.shop(SHOP, shop, true, letters);
    drawing.window(WINDOW, window, ALL, letters);
    drawing
}

#[test]
fn a_cut_name_is_given_by_the_window() {
    for letters in BOTH {
        let mut chance = Chance(1);
        for _ in 0..60 {
            let name = chance.cut_name(letters);
            let mut alone = Drawing::new();
            alone.shop(SHOP, &name, true, letters);
            let analysis = read_from(&alone.pixels(), letters, false, None);
            let shop = shop_of(&analysis);
            assert_eq!((&shop.seller, shop.seller_unread.as_deref(), shop.seller_info), (&None, Some("in_view"), true), "{name}");
            assert_eq!(told(&analysis), only("not_open"));
            // As it is written where a shop's own line reads
            let written = leafpeek_reader::names::with_capital_i(&name).unwrap_or_else(|| name.clone());
            assert_eq!(answer_in(&both(&name, &name, letters), letters), (Some(written), "same".to_owned()), "{name}");
        }
    }
}

#[test]
fn a_capital_i_is_written_as_the_shop_writes_it() {
    for letters in BOTH {
        for name in ["Ironlady", "lIlIlIl", "Willow", "KIllER", "Vl"] {
            let mut shop = Drawing::new();
            shop.shop(SHOP, name, true, letters);
            let analysis = read_from(&shop.pixels(), letters, false, None);
            let seller = shop_of(&analysis).seller.clone();
            assert!(seller.is_some(), "{name}");
            let window = answer_in(&both(name, name, letters), letters);
            assert_eq!(window, if name.len() < 3 { only("not_enough") } else { (seller, "same".to_owned()) }, "{name}");
        }
    }
}

#[test]
fn another_name_is_told_without_the_name() {
    for letters in BOTH {
        let mut chance = Chance(2);
        for _ in 0..60 {
            let (shop, window) = (chance.cut_name(letters), chance.cut_name(letters));
            assert_eq!(answer_in(&both(&shop, &window, letters), letters), only("other"), "{shop} {window}");
        }
    }
}

/// With so many letters whole on the left, and with the next one seen in part.
#[test]
fn three_whole_letters_are_enough_and_two_are_not() {
    for letters in BOTH {
        let mut chance = Chance(3);
        for _ in 0..300 {
            let name = chance.name_apart(8, letters);
            let at = places(&name, 85, letters);
            for (whole, expected) in [(3, Fit::Same), (2, Fit::NotEnough)] {
                // The first covered column is right after the column of ground that follows the letter, or in the middle of the next letter
                for end in [at[whole - 1].1 + 1, (at[whole].0 + at[whole].1 + 1) / 2].into_iter().filter(|end| *end > at[whole - 1].1) {
                    assert_eq!(line(&name, 85, letters, &(end..85)).fit(&name, letters), Some(expected), "{name}, {whole} letters, covered from {end}");
                }
            }
        }
    }
}

/// Single pixels of a cover, which touch no ink: the letter's other columns are known, and agree.
#[test]
fn a_letter_with_one_unknown_column_is_not_whole_and_white_above_a_cover_says_nothing() {
    for letters in BOTH {
        let (mut chance, mut tried) = (Chance(4), 0);
        for _ in 0..300 {
            let name = chance.name_apart(8, letters);
            let (ink, at) = (ink(&name, 85, letters), places(&name, 85, letters));
            let bare = |row: i64, column: i64| {
                let is_bare = |row: i64, column: i64| ink.get(row as usize).is_none_or(|row| !row[column as usize]);
                (-1..=1).all(|down| (-1..=1).all(|right| is_bare(row + down, column + right)))
            };
            // A pixel in the third letter with ground all round, and another in its column that does not touch it
            let columns = at[2].0..at[2].1;
            let Some((column, row, other)) = columns.clone().find_map(|column| {
                let rows: Vec<i64> = (0..11).filter(|row| bare(*row, column)).collect();
                Some((column, *rows.first()?, *rows.iter().find(|row| **row > rows[0] + 1)?))
            }) else {
                continue;
            };
            tried += 1;
            let seen = |covered: &dyn Fn(i64, i64) -> bool, white: Option<(i64, i64)>| {
                let mask = |wanted: bool| {
                    Mask::by_rows(11, 85, |row, into| {
                        for (column, pixel) in into.iter_mut().enumerate() {
                            let at = (row as i64, column as i64);
                            let is_white = ink[row][column] || white == Some(at);
                            *pixel = [if !covered(at.0, at.1) && is_white == wanted { 255 } else { 0 }];
                        }
                    })
                };
                NameBox::of(mask(true).view(), mask(false).view())
            };
            let end = at[2].1 + 1;
            let two = seen(&|its_row, its| its >= end || (its_row, its) == (row, column), None);
            assert_eq!(two.fit(&name, letters), Some(Fit::NotEnough), "{name}: the third letter is not whole");
            assert_eq!(seen(&|_, its| its >= end, None).fit(&name, letters), Some(Fit::Same), "{name}");
            let white = seen(&|its_row, its| (its_row, its) == (row, column), Some((other, column)));
            assert_eq!(white.fit(&name, letters), Some(Fit::Same), "{name}: white in the column of a covered pixel");
        }
        assert!(tried > 30, "{tried}");
    }
}

/// The box cuts a letter off, and what is left can look like another one.
#[test]
fn a_letter_that_the_box_cuts_off_is_none() {
    for letters in BOTH {
        let mut chance = Chance(8);
        for _ in 0..300 {
            let name = chance.cut_name(letters);
            let at = places(&name, 85, letters);
            for (letter, begin) in line(&name, 85, letters, &(0..0)).whole_letters(letters) {
                let place = at.iter().position(|(its, _)| *its == begin).unwrap_or_else(|| panic!("{name} has no letter at {begin}, where {letter} was read"));
                assert_eq!(letter, name.replace('I', "l").chars().nth(place).unwrap().to_string(), "{name}");
                assert!(at[place].0 > 0 && at[place].1 < 85, "{name}, {letter}");
            }
        }
    }
}

/// What is known of a name's line where these columns are covered.
fn line(name: &str, width: usize, letters: LetterSet, covered: &std::ops::Range<i64>) -> NameBox {
    let ink = ink(name, width, letters);
    let mask = |wanted: bool| {
        Mask::by_rows(11, width, |row, into| {
            into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = [if !covered.contains(&(column as i64)) && ink[row][column] == wanted { 255 } else { 0 }]);
        })
    };
    NameBox::of(mask(true).view(), mask(false).view())
}

/// Criterion 2 of the specification: where three letters are whole in the shop, how many windows of others pass.
#[test]
fn hardly_any_window_of_another_player_passes() {
    const PAIRS: usize = 1_000_000;
    /// The lengths of recorded names, by how many have them.
    const LENGTHS: [(usize, usize); 9] = [(4, 17), (5, 26), (6, 33), (7, 28), (8, 25), (9, 22), (10, 24), (11, 7), (12, 10)];
    for letters in BOTH {
        let passed: usize = std::thread::scope(|scope| {
            let part = |number: u64| {
                let mut chance = Chance(20_261_228 + number);
                let length = move |chance: &mut Chance| {
                    let mut at = chance.below(192);
                    LENGTHS.iter().find(|(_, many)| at.checked_sub(*many).map(|left| at = left).is_none()).unwrap().0
                };
                let (mut pairs, mut passed) = (0, 0);
                while pairs < PAIRS / 4 {
                    let long = length(&mut chance);
                    let name = chance.name(long);
                    let at = places(&name, 85, letters);
                    let whole = |from: i64, to: i64| at.iter().filter(|(begin, end)| *begin >= from + i64::from(from > 0) && *end <= to - i64::from(to < 85)).count();
                    let both_ends = pairs % 2 == 1;
                    let Some((from, to)) = (0..40).find_map(|_| {
                        let (one, other) = (1 + chance.below(83) as i64, 1 + chance.below(83) as i64);
                        let (from, to) = if both_ends {
                            (one.min(other), one.max(other))
                        } else if chance.below(2) == 0 {
                            (0, one)
                        } else {
                            (one, 85)
                        };
                        (whole(from, to) == 3).then_some((from, to))
                    }) else {
                        continue;
                    };
                    let ink = ink(&name, 85, letters);
                    let mask = |wanted: bool| {
                        Mask::by_rows(11, 85, |row, into| {
                            into.iter_mut()
                                .enumerate()
                                .for_each(|(column, pixel)| *pixel = [if (from..to).contains(&(column as i64)) && ink[row][column] == wanted { 255 } else { 0 }]);
                        })
                    };
                    let seen = NameBox::of(mask(true).view(), mask(false).view());
                    if seen.fit(&name, letters) != Some(Fit::Same) {
                        continue; // a letter touches one that is covered, so it does not count as whole
                    }
                    let other = loop {
                        let long = length(&mut chance);
                        let other = chance.name(long);
                        if other != name {
                            break other;
                        }
                    };
                    pairs += 1;
                    passed += usize::from(seen.fit(&other, letters) == Some(Fit::Same));
                }
                passed
            };
            let parts = [0, 1, 2, 3].map(|number| scope.spawn(move || part(number)));
            parts.into_iter().map(|part| part.join().unwrap()).sum()
        });
        println!("{letters:?}: {passed} of {PAIRS} pass");
        assert!(passed <= 20, "{letters:?}: {passed}");
    }
}

/// Criterion 4, the shape of case B: no name comes of two parts.
#[test]
fn a_name_that_is_whole_in_neither_window_is_not_given() {
    for letters in BOTH {
        let mut chance = Chance(4);
        for _ in 0..60 {
            let name = chance.name(6);
            let (in_shop, in_window) = (places(&name, 85, letters), places(&name, 106, letters));
            let mut drawing = both(&name, &name, letters);
            drawing.cover(SHOP, SHOP_LINE, in_shop[3].0..85);
            drawing.cover(WINDOW, WINDOW_LINE, 0..in_window[1].1);
            assert_eq!(answer_in(&drawing, letters), only("not_enough"), "{name}");
        }
    }
}

#[test]
fn a_name_covered_in_the_shop_alone_is_given() {
    for letters in BOTH {
        let mut chance = Chance(5);
        for _ in 0..60 {
            let name = chance.name_apart(7, letters);
            let at = places(&name, 85, letters);
            let mut drawing = both(&name, &name, letters);
            drawing.cover(SHOP, SHOP_LINE, at[4].0..85);
            let analysis = read_from(&drawing.pixels(), letters, false, None);
            assert_eq!(shop_of(&analysis).seller_unread.as_deref(), Some("covered"), "{name}");
            assert_eq!(told(&analysis).1, "same", "{name}");
        }
    }
}

/// Criterion 5: a weapon has pixels as white as the ink.
#[test]
fn white_of_a_cover_is_never_a_letter() {
    for letters in BOTH {
        let mut chance = Chance(6);
        for _ in 0..400 {
            let name = chance.name(9);
            let ink = ink(&name, 85, letters);
            // 1: ink, 0: ground, 2: covered. The weapon is a slanted bar with white in it and at its edges
            let mut seen: Vec<Vec<u8>> = ink.iter().map(|row| row.iter().map(|ink| u8::from(*ink)).collect()).collect();
            let (from, wide) = (chance.below(80), 6 + chance.below(14));
            for (row, pixels) in seen.iter_mut().enumerate() {
                for pixel in pixels.iter_mut().skip(from + row / 2).take(wide) {
                    *pixel = if chance.below(5) == 0 { 1 } else { 2 };
                }
                if let Some(beside) = pixels.get_mut(from + row / 2 + wide).filter(|_| chance.below(3) == 0) {
                    *beside = 1;
                }
            }
            let mask = |wanted: u8| Mask::by_rows(11, 85, |row, into| into.iter_mut().zip(&seen[row]).for_each(|(pixel, seen)| *pixel = [if *seen == wanted { 255 } else { 0 }]));
            let line = NameBox::of(mask(1).view(), mask(0).view());
            let at = places(&name, 85, letters);
            assert!(line.is_covered());
            assert_ne!(line.fit(&name, letters), Some(Fit::Another), "{name}");
            for (letter, begin) in line.whole_letters(letters) {
                let place = at.iter().position(|(its, _)| *its == begin).unwrap_or_else(|| panic!("{name} has no letter at {begin}, where {letter} was read"));
                let own = name.replace('I', "l").chars().nth(place).unwrap().to_string();
                assert_eq!(letter, own, "{name}");
            }
        }
    }
}

#[test]
fn a_shop_tells_the_whole_letters_of_a_name_that_does_not_read() {
    let mut chance = Chance(7);
    let mut together = 0;
    for _ in 0..100 {
        let name = chance.name(8);
        let at = places(&name, 85, WINDOWS);
        let mut drawing = Drawing::new();
        drawing.shop(SHOP, &name, true, WINDOWS);
        drawing.cover(SHOP, SHOP_LINE, at[4].0 + 1..85);
        let analysis = read_from(&drawing.pixels(), WINDOWS, false, None);
        let shop = shop_of(&analysis);
        let expected: Vec<(String, i64)> = name.replace('I', "l").chars().zip(&at).take(4).map(|(letter, (begin, _))| (letter.to_string(), *begin)).collect();
        assert!(shop.seller_letters.iter().all(|one| expected.contains(one)), "{name}: {:?}", shop.seller_letters);
        together += shop.seller_letters.len();
    }
    assert!(together > 300, "{together} of 400 letters are told");
    // None beside a name that reads
    let mut drawing = Drawing::new();
    drawing.shop(SHOP, "Madeupname", false, WINDOWS);
    let analysis = read_from(&drawing.pixels(), WINDOWS, false, None);
    let shop = shop_of(&analysis);
    assert_eq!((shop.seller.as_deref(), &shop.seller_unread, shop.seller_letters.len(), shop.seller_info), (Some("Madeupname"), &None, 0, false));
}

/// Gate 12 of the plan, in made pictures: what counts as the window being there.
#[test]
fn any_part_that_is_its_own_says_that_the_window_is_there() {
    let name = "Madeupseller";
    let with = |parts: &[(Parts, (i64, i64))]| {
        let mut drawing = Drawing::new();
        drawing.shop(SHOP, name, true, WINDOWS);
        parts.iter().for_each(|(parts, at)| drawing.window(*at, name, *parts, WINDOWS));
        drawing
    };
    let one = |parts: Parts| answer(&with(&[(parts, WINDOW)]));
    assert_eq!(one(NOTHING), only("not_open"));
    assert_eq!(one(Parts { title: true, ..NOTHING }), only("in_part"));
    assert_eq!(one(Parts { left: true, ..NOTHING }), only("in_part"));
    assert_eq!(one(Parts { right: true, ..NOTHING }), only("in_part"));
    assert_eq!(one(Parts { corners: [false, false, false, true], ..NOTHING }), only("in_part"));
    // The button SHOW PET INFO reaches into that corner, and has another colour while it can be clicked
    let mut lit = with(&[(Parts { corners: [false, false, false, true], ..NOTHING }, WINDOW)]);
    lit.fill((WINDOW.0 + 308, WINDOW.1 + 171, 1, 2), [255, 153, 51]);
    assert_eq!(answer(&lit), only("in_part"));
    // Other windows have these three corners too, so one alone says nothing
    for which in 0..3 {
        let mut corners = [false; 4];
        corners[which] = true;
        assert_eq!(one(Parts { corners, ..NOTHING }), only("not_open"), "corner {which}");
    }
    // Two corners, or one and the title, say where it is: then the name is read
    let same = (Some(name.to_owned()), "same".to_owned());
    for (first, second) in [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)] {
        let mut corners = [false; 4];
        (corners[first], corners[second]) = (true, true);
        assert_eq!(one(Parts { corners, inside: true, ..NOTHING }), same, "corners {first} and {second}");
    }
    for which in 0..4 {
        let mut corners = [false; 4];
        corners[which] = true;
        assert_eq!(one(Parts { corners, title: true, inside: true, ..NOTHING }), same, "the title and corner {which}");
    }
    assert_eq!(one(Parts { title: true, inside: true, ..NOTHING }), only("in_part"));
    // Two of them, or one and a part of another
    let below = (WINDOW.0, WINDOW.1 + 250);
    assert_eq!(answer(&with(&[(ALL, WINDOW), (ALL, below)])), only("in_part"));
    for part in [Parts { title: true, ..NOTHING }, Parts { left: true, ..NOTHING }, Parts { right: true, ..NOTHING }, Parts { corners: [false, false, false, true], ..NOTHING }] {
        assert_eq!(answer(&with(&[(ALL, WINDOW), (part, below)])), only("in_part"));
        assert_eq!(answer(&with(&[(ALL, WINDOW), (part, (WINDOW.0 + 90, WINDOW.1 + 3))])), only("in_part"));
    }
    // Partly outside the picture: 1,100 x 720
    for at in [(1100 - 200, 50), (610, 720 - 100), (1100 - 315, 50), (610, 720 - 178), (610, -20)] {
        assert_eq!(answer(&with(&[(ALL, at)])), only("in_part"), "{at:?}");
    }
    assert_eq!(answer(&with(&[(ALL, (1100 - 316, 720 - 179))])), same);
}

#[test]
fn it_is_looked_for_beside_a_shop_alone() {
    let mut drawing = Drawing::new();
    drawing.window(WINDOW, "Madeupseller", ALL, WINDOWS);
    assert_eq!(answer(&drawing), only("not_open"));
}

/// Criterion 17: the window looks the same on both systems, and until it is measured there a browser's pictures give no name, and say that no button would help.
#[test]
fn it_is_read_from_the_game_s_own_pictures_alone() {
    for letters in BOTH {
        let name = Chance(9).cut_name(letters);
        for browser in [false, true] {
            let analysis = read_from(&both(&name, &name, letters).pixels(), letters, browser, None);
            let expected = if browser { ("not_open", false) } else { ("same", true) };
            assert_eq!((told(&analysis).1.as_str(), shop_of(&analysis).seller_info), expected, "{letters:?} {browser}");
            assert_eq!(shop_of(&analysis).seller_unread.as_deref(), Some("in_view"));
        }
    }
}

/// The two windows as two captures from a Mac have them, at 1366 x 768: the window left of the shop, its title 7 columns and 7 rows from its corner.
#[test]
fn it_is_read_where_a_mac_showed_it() {
    let letters = LetterSet::Crossover;
    let title = leafpeek_reader::tables::templates::CHARACTER_INFO.colours();
    for left in [102, 103] {
        let name = Chance(left as u64).cut_name(letters);
        let (shop, window) = ((422, 152), (left, 175));
        let mut drawing = Drawing::new();
        drawing.shop(shop, &name, true, letters);
        drawing.window(window, &name, Parts { title: false, ..ALL }, letters);
        drawing.lay((window.0 + 7, window.1 + 7), title.view().cut(Area { top: 0, left: 0, height: 9, width: 80 }));
        let written = leafpeek_reader::names::with_capital_i(&name).unwrap_or_else(|| name.clone());
        assert_eq!(answer_in(&drawing, letters), (Some(written), "same".to_owned()), "{name}");
        // With the letters of the other system, which draws them otherwise, there is no name
        assert_eq!(answer_in(&drawing, WINDOWS).0, None, "{name}");
    }
}

#[test]
fn seller_info_is_seen_only_as_a_whole() {
    let info = |change: &dyn Fn(&mut Drawing)| {
        let mut drawing = Drawing::new();
        drawing.shop(SHOP, "Madeupseller", true, WINDOWS);
        change(&mut drawing);
        shop_of(&read_from(&drawing.pixels(), WINDOWS, false, None)).seller_info
    };
    assert!(info(&|_| ()));
    assert!(!info(&|drawing| drawing.set(SHOP.0 + 142, SHOP.1 + 60, COVER)));
    assert!(!info(&|drawing| drawing.set(SHOP.0 + 142 + 79, SHOP.1 + 60 + 17, COVER)));
}

/// Criterion 8, the reader's side: what stands where it was while the coin is hidden.
#[test]
fn a_shop_whose_coin_alone_is_hidden_is_still_there() {
    let hidden = |change: &dyn Fn(&mut Drawing), was: Option<(i64, i64)>, browser: bool| {
        let mut drawing = Drawing::new();
        drawing.shop(SHOP, "Madeupseller", true, WINDOWS);
        drawing.fill((SHOP.0 + 105, SHOP.1 + 128, 30, 26), COVER);
        change(&mut drawing);
        let analysis = read_from(&drawing.pixels(), WINDOWS, browser, was.map(|(x, y)| PanelPlace { x, y }));
        let reading = &analysis.readings["player_shop"];
        assert!(reading.value.is_none());
        let said: Vec<_> = analysis.unread.iter().map(|one| (one.reader, one.part, one.code)).collect();
        assert_eq!(said, if reading.reason == "coin_hidden" { vec![("player_shop", "window", "coin_hidden")] } else { vec![] });
        reading.reason
    };
    let cover = |drawing: &mut Drawing, (x, y, width, height): (i64, i64, i64, i64)| drawing.fill((SHOP.0 + x, SHOP.1 + y, width, height), COVER);
    let (button, upper, lower) = ((142, 60, 80, 18), (204, 154, 25, 13), (204, 380, 25, 13));
    for browser in [false, true] {
        assert_eq!(hidden(&|_| (), Some(SHOP), browser), "coin_hidden");
        // Each mark alone is enough, and without any of them the shop is gone
        for two in [[button, upper], [button, lower], [upper, lower]] {
            assert_eq!(hidden(&|drawing| two.iter().for_each(|one| cover(drawing, *one)), Some(SHOP), browser), "coin_hidden");
        }
        assert_eq!(hidden(&|drawing| [button, upper, lower].iter().for_each(|one| cover(drawing, *one)), Some(SHOP), browser), "not_open");
        assert_eq!(hidden(&|_| (), None, browser), "not_open");
        for (x, y) in [(1, 0), (0, 1), (-1, 0), (30, 40)] {
            assert_eq!(hidden(&|_| (), Some((SHOP.0 + x, SHOP.1 + y)), browser), "not_open", "{x} {y}");
        }
    }
    // Two coins are no hidden one
    let mut two = Drawing::new();
    two.shop(SHOP, "Madeupseller", true, WINDOWS);
    two.lay((SHOP.0 + 600, SHOP.1 + 300), leafpeek_reader::tables::templates::PLAYER_SHOP.colours().view());
    assert_eq!(read_from(&two.pixels(), WINDOWS, false, Some(PanelPlace { x: SHOP.0, y: SHOP.1 })).readings["player_shop"].reason, "not_open");
}

/// Criterion 18: wherever the window lies, also over the rows of a shop, which are shown.
#[test]
fn a_picture_for_somebody_else_shows_no_pixel_of_the_window() {
    let everything = |_: &str, _: PanelPlace, _: &Context| vec![(0, 0, 1100, 720)];
    let shows = |drawing: &Drawing, (x, y): (i64, i64)| {
        let found = showable(&drawing.pixels(), WINDOWS, &everything).unwrap();
        let inside = |(left, top, width, height): &(i64, i64, i64, i64), x: i64, y: i64| (*left..left + width).contains(&x) && (*top..top + height).contains(&y);
        (0..179)
            .flat_map(|row| (0..316).map(move |column| (x + column, y + row)))
            .filter(|(x, y)| (0..1100).contains(x) && (0..720).contains(y))
            .any(|(x, y)| found.shown.iter().any(|part| inside(part, x, y)) && !found.hidden.iter().any(|part| inside(part, x, y)))
    };
    // A browser's colours are off by some steps
    let mut chance = Chance(10);
    let mut made = |at: (i64, i64), parts: Parts| {
        let mut drawing = Drawing::new();
        drawing.shop(SHOP, "Madeupseller", true, WINDOWS);
        drawing.window(at, "Madeupseller", parts, WINDOWS);
        drawing.0.iter_mut().flatten().for_each(|pixel| *pixel = pixel.map(|value| value.saturating_add(chance.below(9) as u8).saturating_sub(chance.below(9) as u8)));
        drawing
    };
    // The test itself sees what is shown
    assert!(shows(&made(WINDOW, NOTHING), (SHOP.0, SHOP.1 + 150)));
    // A window whose place is known hides nothing beside it: the shop's rows end 28 columns before its margin
    let beside = showable(&made(WINDOW, ALL).pixels(), WINDOWS, &everything).unwrap();
    let in_the_rows = |(x, y, ..): &(i64, i64, i64, i64)| (SHOP.0 + 10..SHOP.0 + 220).contains(x) && (SHOP.1 + 160..SHOP.1 + 380).contains(y);
    assert!(!beside.hidden.iter().any(in_the_rows), "{:?}", beside.hidden);
    for at in [WINDOW, (SHOP.0 + 20, SHOP.1 + 190), (SHOP.0 - 40, SHOP.1 + 100), (1100 - 200, 300), (610, 720 - 60), (-30, 420)] {
        for parts in [
            ALL,
            Parts { title: false, ..ALL },
            Parts { corners: [false; 4], ..ALL },
            Parts { left: false, right: false, ..ALL },
            Parts { corners: [false; 4], left: false, right: false, ..ALL },
        ] {
            let drawing = made(at, parts);
            // Off the picture's edge some of its parts are too
            if parts.title && (at.0 + 118 < 0 || at.0 + 198 > 1100) || !parts.title && at.0 + 316 > 1100 {
                continue;
            }
            assert!(!shows(&drawing, at), "{at:?} {} {:?} {}", parts.title, parts.corners, parts.left);
        }
    }
}

// The recordings. Counts only: names stay on their computer.

fn data_folder() -> PathBuf {
    std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from)
}

fn opened(path: &Path) -> Pixels {
    let mut reader = png::Decoder::new(std::io::BufReader::new(std::fs::File::open(path).unwrap())).read_info().unwrap();
    let mut values = vec![0; reader.output_buffer_size().unwrap()];
    let info = reader.next_frame(&mut values).unwrap();
    assert_eq!((info.color_type, info.bit_depth), (png::ColorType::Rgb, png::BitDepth::Eight));
    Pixels::new(info.height as usize, info.width as usize, values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect()).unwrap()
}

fn pictures(folder: &Path) -> Vec<PathBuf> {
    let Ok(files) = std::fs::read_dir(folder.join("frames")) else { return Vec::new() };
    let mut found: Vec<_> = files.map(|one| one.unwrap().path()).filter(|path| path.extension().is_some_and(|end| end == "png")).collect();
    found.sort();
    found
}

/// Which system a recording is from, by its first line: the letters are that system's.
fn letters_of(folder: &Path) -> LetterSet {
    let text = std::fs::read_to_string(folder.join("recording.jsonl")).unwrap();
    if text.lines().next().unwrap().contains(r#""platform": "mac""#) { LetterSet::Crossover } else { WINDOWS }
}

/// Gates 2, 8, 10 and 12 of the plan and criterion 19, with the names of the recordings in `LEAFPEEK_CHARACTER_INFO` and commas between. A collection task's capture
/// is named from there too, as `../tasks/seller-info-mac/seller-info-mac-1`:
/// `cargo test --release -p leafpeek-reader --test character_info -- --ignored --nocapture these_recordings`.
/// It prints how often each answer came, how many different names were given, and what is known of the name in the two windows; never a name.
#[test]
#[ignore = "it needs recordings, named in LEAFPEEK_CHARACTER_INFO"]
fn these_recordings_show_it() {
    let names = std::env::var("LEAFPEEK_CHARACTER_INFO").unwrap_or_else(|_| panic!("LEAFPEEK_CHARACTER_INFO must name the recordings"));
    for name in names.split(',') {
        let (mut answers, mut sellers, mut own_line) = (std::collections::BTreeMap::<String, usize>::new(), BTreeSet::new(), BTreeSet::new());
        let mut order = Vec::<(String, usize)>::new();
        let folder = data_folder().join("recordings").join(name.trim());
        let letters = letters_of(&folder);
        for path in pictures(&folder) {
            let pixels = opened(&path);
            let analysis = read_from(&pixels, letters, false, None);
            let (seller, mut answer) = told(&analysis);
            sellers.extend(seller);
            if let Some(Value::PlayerShop(shop)) = &analysis.readings["player_shop"].value {
                own_line.extend(shop.seller.clone());
                answer += match (shop.seller_unread.as_deref(), shop.seller_info) {
                    (None, _) => ", the shop's line reads",
                    (Some("covered"), true) => ", the shop's line covered, SELLER INFO seen",
                    (Some("covered"), false) => ", the shop's line covered, SELLER INFO not seen",
                    (_, true) => ", the shop's line in view, SELLER INFO seen",
                    (_, false) => ", the shop's line in view, SELLER INFO not seen",
                };
            } else {
                answer += ", no shop";
            }
            *answers.entry(answer.clone()).or_default() += 1;
            match order.last_mut() {
                Some((last, many)) if *last == answer => *many += 1,
                _ => order.push((answer, 1)),
            }
            let normal = leafpeek_reader::scale::decided_start(&pixels, true).pixels;
            let context = Context {
                browser: false,
                letters,
                whole: normal.view(),
                start: None,
                kept: None,
                pointer: &std::cell::Cell::new(None),
                refused: &std::cell::Cell::new(None),
                shop: &std::cell::Cell::default(),
            };
            if let Some([shop, window]) = character_info::proof::known(normal.view(), &context).unwrap() {
                println!("  whole letters and known pixels in each column, in the shop {shop:?}, in the window {window:?}");
            }
        }
        println!("{}: {answers:?}", name.trim());
        println!("  one after the other: {order:?}");
        println!("  {} different names from the window, {} from the shop's own line, {} in both", sellers.len(), own_line.len(), sellers.intersection(&own_line).count());
    }
}

/// On any computer: the window and its own parts are in no picture that lacks it, and what the search costs beside the one for "To sell".
/// `cargo test --release -p leafpeek-reader --test character_info -- --ignored --nocapture no_stored_picture`.
#[test]
#[ignore = "it reads the owner's recordings, and measures"]
fn no_stored_picture_without_it_shows_it() {
    let folder = data_folder().join("recordings");
    let mut files: Vec<PathBuf> = std::fs::read_dir(folder).unwrap().flat_map(|one| pictures(&one.unwrap().path())).collect();
    let mut chance = Chance(8);
    let some: Vec<PathBuf> = (0..1500.min(files.len())).map(|_| files.swap_remove(chance.below(files.len()))).collect();
    let (mut shops, mut shown, mut hidden, mut times) = (0, 0, 0, Vec::new());
    for path in &some {
        let pixels = opened(path);
        let normal = leafpeek_reader::scale::decided_start(&pixels, true).pixels;
        let start = Instant::now();
        hidden += usize::from(!character_info::proof::near_windows(normal.view()).is_empty());
        times.push(start.elapsed().as_secs_f64() * 1000.0);
        let analysis = read_from(&pixels, WINDOWS, false, None);
        shops += usize::from(analysis.areas.contains_key("player_shop"));
        shown += usize::from(told(&analysis).1 != "not_open");
    }
    times.sort_by(f64::total_cmp);
    println!("{} pictures, {shops} with a shop, {shown} with the window; {hidden} would hide a place for it, sought in {:.1} ms", some.len(), times[times.len() / 2]);
    assert_eq!((shown, hidden), (0, 0));
}

/// `cargo test --release -p leafpeek-reader --test character_info -- --ignored --nocapture how_long`.
#[test]
#[ignore = "it measures"]
fn how_long_the_search_takes() {
    let median = |pixels: &Pixels, panels: &[&dyn Panel]| {
        let asked = Asked { browser: false, letters: WINDOWS, kept: None, panels };
        let mut times: Vec<f64> = (0..200)
            .map(|_| {
                let start = Instant::now();
                std::hint::black_box(analyse_wanted(pixels, &asked, Wanted::default(), &mut |_| ()).analysis.readings.len());
                start.elapsed().as_secs_f64() * 1000.0
            })
            .collect();
        times.sort_by(f64::total_cmp);
        times[100]
    };
    let (mut nothing, mut shop) = (Drawing::new(), Drawing::new());
    nothing.fill((0, 0, 1, 1), WHITE);
    shop.shop(SHOP, "Madeupseller", true, WINDOWS);
    for (name, pixels) in [("no shop", nothing.pixels()), ("a shop, no window", shop.pixels()), ("both", both("Madeupseller", "Madeupseller", WINDOWS).pixels())] {
        let alone = median(&pixels, &[&PlayerShopWindow]);
        println!(
            "{name}: To sell {:.2} ms, Character Info {:.2} ms, every panel {:.2} ms",
            median(&pixels, &[&PlayerShopWindow, &ToSellWindow]) - alone,
            median(&pixels, PANELS) - alone,
            median(&pixels, EVERY_PANEL)
        );
    }
}
