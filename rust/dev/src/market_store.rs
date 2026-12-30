//! Compares the Market Analyzer's store, prices and page with a book of `tools/answers_market_store.py`, step by step.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use market::proof::store::{Run, answer, opening};
use types::Json;

use crate::book;
use crate::shops_left::ShopsLeft;
use crate::visits::differences;

/// The bytes of a text in base64.
pub fn bytes(text: &str) -> Option<Vec<u8>> {
    const LETTERS: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut found = Vec::new();
    let (mut held, mut bits) = (0_u32, 0);
    for letter in text.bytes().filter(|letter| *letter != b'=') {
        held = (held << 6) | u32::try_from(LETTERS.iter().position(|one| *one == letter)?).ok()?;
        bits += 6;
        if bits >= 8 {
            bits -= 8;
            found.push(u8::try_from((held >> bits) & 0xFF).ok()?);
            held &= (1 << bits) - 1;
        }
    }
    Some(found)
}

/// The steps of a run that Rust answers otherwise, by the beginning of their kind, and why that is right.
const SPOTS: [(&str, &str, &str); 2] = [
    (
        "test_market_page.py::test_a_wrong_field_in_the_store_refuses_no_drawing[update listings set price = 9007199254740993] (1)",
        "page: parts",
        "every item is an ore or a jewel at so high a price that it is for the shop's spot",
    ),
    ("hovered by chance 5017", "item", "some shops ask 1,000 times what an NPC shop pays for the item, which is for their spot"),
];

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let folder = std::env::temp_dir().join(format!("leafpeek-market-store-{}", std::process::id()));
    std::fs::create_dir_all(&folder).map_err(|error| error.to_string())?;
    let found = compared(file, &folder, show, first);
    std::fs::remove_dir_all(&folder).map_err(|error| error.to_string())?;
    found
}

fn compared(file: &Path, folder: &Path, show: bool, first: bool) -> Result<bool, String> {
    let mut told: BTreeMap<String, (usize, Vec<usize>)> = BTreeMap::new();
    let (mut run, mut name, mut good) = (None, String::new(), true);
    let (null, shops_left) = (Json::Null, ShopsLeft::in_the_store());
    let mut spots = [0; SPOTS.len()];
    for (number, text) in (2..).zip(&book::lines(file, "market-store")?) {
        let at = |why: String| format!("line {number}, {name}: {why}");
        let line = Json::parse(text).map_err(at)?;
        let word = |name: &str| line.get(name).and_then(Json::text).unwrap_or_default().to_owned();
        if line.get("run").is_some() {
            name = word("run");
            run = Some(Run::new(&line, folder).map_err(|why| format!("line {number}, {name}: {why}"))?);
            continue;
        }
        let mut found = Vec::new();
        let expected = line.get("answer").unwrap_or(&null);
        let kind = if line.get("function").is_some() {
            let ours = answer(&word("function"), line.get("arguments").unwrap_or(&null)).map_err(at)?;
            differences(expected, &ours, "answer", &mut found);
            word("function")
        } else if line.get("opening").is_some() {
            let data = bytes(&word("file")).ok_or_else(|| at("a file that is none".to_owned()))?;
            let (only_read, ours) = opening(&data, &folder.join("opened"), Arc::new(files::Disk)).map_err(at)?;
            differences(line.get("read_only").unwrap_or(&null), &only_read, "read_only", &mut found);
            differences(expected, &ours, "answer", &mut found);
            format!("opening {}", word("opening"))
        } else {
            let run = run.as_mut().ok_or("a step without a run")?;
            let ours = run.play(&line).map_err(at)?;
            if line.get("answer").is_none() {
                continue;
            }
            differences(expected, &ours, "answer", &mut found);
            let what = word("do");
            if what.is_empty() { word("ask") } else { format!("page: {what}") }
        };
        crate::newer::but_for_nothing_yet(&mut found);
        shops_left.taken_out(&name, &mut found);
        let of_spots = SPOTS.iter().zip(&mut spots).find(|((run, step, _), _)| *run == name && kind.starts_with(step));
        if let Some(((_, _, why), seen)) = of_spots.filter(|_| !found.is_empty()) {
            if *seen == 0 {
                println!("otherwise on purpose, {name}: {why}");
            }
            *seen += 1;
            found.clear();
        }
        let (equal, different) = told.entry(kind.clone()).or_default();
        if found.is_empty() {
            *equal += 1;
            continue;
        }
        different.push(number);
        good = false;
        if show {
            println!("line {number}, {kind}, {name}");
            for (at, why) in found.iter().take(6) {
                println!("    {at}: {why}");
            }
        }
        if first {
            break;
        }
    }
    for (kind, (equal, different)) in &told {
        println!("{kind}: {equal} equal");
        if !different.is_empty() {
            println!("  DIFFERENT: {} lines, {}", different.len(), book::first_ten(different.iter()));
        }
    }
    if good && !first {
        if let Some(((run, ..), _)) = SPOTS.iter().zip(spots).find(|(_, seen)| *seen == 0) {
            return Err(format!("{run} was to differ from Python, and does not"));
        }
        shops_left.told()?;
    }
    Ok(good && !told.is_empty())
}
