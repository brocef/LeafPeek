//! The invented markets of the README's pictures, as the Market Analyzer keeps them.

use std::path::Path;
use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use market::checks::Check;
use market::groups::type_name;
use market::proof::hold;
use market::rows::Row;
use market::small::{Counted, Small};
use market::store::{Outside, Store};
use market::visit::Visit;
use python::random::Random;
use reader::tables::equipment;

use super::scenes::TITLE;

const DAY: f64 = 86_400.0;

/// What an item usually goes for in the market of the web page's pictures.
const USUAL: [(&str, f64); 12] = [
    ("Screw", 1_450.0),
    ("Drake Skull", 2_300.0),
    ("Leather", 900.0),
    ("Mithril Ore", 3_800.0),
    ("Power Crystal Ore", 21_000.0),
    ("Dragon Skin", 8_600.0),
    ("White Potion", 310.0),
    ("Orange Potion", 160.0),
    ("Garnet Ore", 2_900.0),
    ("Sapphire Ore", 3_400.0),
    ("Stiff Feather", 520.0),
    ("Processed Wood", 750.0),
];
pub const SELLERS: [&str; 9] = ["ShopOne", "ShopTwo", "ShopThree", "ShopFour", "ShopFive", "ShopSix", "ShopEight", "ShopNine", "ShopTen"];

/// What the market of the overlay's pictures knows: an item, what it usually goes for, and in how many shops it was sold.
const KNOWN: [(&str, f64, usize); 9] = [
    ("Moon Rock", 41_000.0, 6),
    ("Black Crystal", 9_800.0, 7),
    ("Diamond", 3_300.0, 5),
    ("Drake's Blood", 3_450.0, 4),
    ("Dragon Skin", 1_050.0, 8),
    ("Mystery Hair Coupon", 262_000.0, 5),
    ("Cape LUK Scroll: Lesser", 95_000.0, 4),
    ("Cape LUK Scroll: Intermediate", 640_000.0, 5),
    ("Cape LUK Scroll: Greater", 210_000.0, 4),
];
/// Equipment that was held under the mouse in those shops: what a scroll added to its LUK, the enhancements left, the price, and in how many shops it was sold.
const PIECES: [(&str, i64, i64, f64, usize); 4] =
    [("Black Napoleon", 0, 5, 340_000.0, 4), ("Black Napoleon", 8, 0, 5_300_000.0, 4), ("Shinkita", 0, 7, 8_100_000.0, 3), ("Dark Cleave", 0, 5, 900_000.0, 3)];

/// To the nearest 10 or 1,000.
fn round_to(price: f64, step: f64) -> i64 {
    ((price / step).round_ties_even() * step) as i64
}

fn row(name: &str, category: &str, price: i64, count: i64) -> Row {
    Row { name: name.to_owned(), id: None, category: category.to_owned(), price, per_bundle: 1, count, sold: count == 0 }
}

fn opened(file: &Path, now: f64) -> Result<Store, String> {
    let folder = file.parent().ok_or("the market has no folder")?;
    std::fs::create_dir_all(folder).map_err(|error| files::said(&error, folder))?;
    Store::open(file, 5000, Outside::new(Rc::new(move || now), Arc::new(Disk))).map_err(|error| format!("the invented market cannot be made: {error:?}"))
}

/// Writes a shop that was seen once.
fn visited(store: &Store, (seller, when, channel): (&str, f64, i64), rows: Vec<Row>, checks: Vec<Check>) -> Result<(), String> {
    let mut visit = Visit { title: TITLE.to_owned(), channel: Some(channel), map: Some("Free Market <1>".to_owned()), rows: Counted::of(rows), ..Visit::new(seller, when) };
    checks.into_iter().for_each(|check| hold(&mut visit, check));
    store.write(&mut visit, true, Vec::new(), &Small::default()).map_err(|error| format!("the invented market cannot be written: {error}"))
}

/// Two weeks of the market that the web page's pictures show.
pub fn two_weeks(file: &Path, now: f64) -> Result<(), String> {
    let (store, mut chance) = (opened(file, now)?, Random::new(4));
    for day in (0..14).rev() {
        for seller in chance.sample(&SELLERS, 6) {
            let mut rows = Vec::new();
            for (n, (name, usual)) in chance.sample(&USUAL, 5).into_iter().enumerate() {
                let price = round_to(usual * chance.uniform(0.88, 1.14), 10.0);
                let count = if n < 2 { 0 } else { chance.whole(1, 90) };
                rows.push(row(name, if name.contains("Potion") { "Use" } else { "Etc" }, price, count));
            }
            let when = now - f64::from(day) * DAY - chance.uniform(600.0, 40_000.0);
            let channel = chance.whole(1, 9);
            visited(&store, (seller, when, channel), rows, Vec::new())?;
        }
    }
    store.close();
    Ok(())
}

/// The shops of the last week in the market behind the overlay's pictures, each seen once with things for sale and sold.
pub fn last_week(file: &Path, now: f64) -> Result<(), String> {
    let (store, mut chance) = (opened(file, now)?, Random::new(7));
    let sellers = || SELLERS.iter().take(8);
    for (n, seller) in sellers().enumerate() {
        let mut rows = Vec::new();
        for (name, usual, shops) in KNOWN {
            if (n + name.len()) % 8 < shops {
                for sold in [true, false] {
                    let price = round_to(usual * chance.uniform(0.95, 1.06), 10.0);
                    rows.push(row(name, "Etc", price, if sold { 0 } else { chance.whole(1, 40) }));
                }
            }
        }
        let channel = chance.whole(1, 9);
        visited(&store, (seller, now - (n as f64 * 0.8 + 0.2) * DAY, channel), rows, Vec::new())?;
    }
    for (n, (name, added, left, usual, shops)) in PIECES.into_iter().enumerate() {
        for (at, seller) in sellers().take(shops).enumerate() {
            let when = now - (n as f64 + at as f64 * 0.7 + 0.1) * DAY;
            let (mut rows, mut checks) = (Vec::new(), Vec::new());
            for sold in [true, false] {
                let price = round_to(usual * chance.uniform(0.96, 1.05), 1000.0) + if sold { 0 } else { 1_000 };
                rows.push(row(name, "Equip", price, i64::from(!sold)));
                checks.push(piece(name, added, left, price, when, sold)?);
            }
            visited(&store, (seller, when, 4), rows, checks)?;
        }
    }
    store.close();
    Ok(())
}

/// What a hover reads of a piece: the standard one's stats, with what a scroll added to its LUK.
fn piece(name: &str, luk: i64, slots: i64, price: i64, read: f64, sold: bool) -> Result<Check, String> {
    let piece = equipment::of(name, None, None).next().ok_or_else(|| format!("the table has no {name}"))?;
    let mut stats: Vec<_> = piece.stats.iter().map(|(stat, value)| ((*stat).to_owned(), *value, 0)).collect();
    if luk > 0 {
        match stats.iter_mut().find(|(stat, ..)| stat == "LUK") {
            Some((_, total, added)) => (*total, *added) = (*total + luk, luk),
            None => stats.push(("LUK".to_owned(), luk, luk)),
        }
    }
    Ok(Check {
        name: name.to_owned(),
        id: None,
        price,
        per_bundle: 1,
        stats,
        slots,
        improved: None,
        gender: piece.gender.map(str::to_owned),
        type_shown: Some(type_name(piece.kind()).to_owned()),
        read,
        sold,
        ended: None,
        spot: None,
        sold_here: false,
    })
}
