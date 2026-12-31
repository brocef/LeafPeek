//! Which item the window "To sell" is for, in the owner's recordings of it: read by the readers and followed as the plugin does. The recordings show players' names,
//! so they are on the owner's computers alone, and these tests are left out unless they are asked for:
//! `cargo test --release -p leafpeek-market --test to_sell_recordings -- --ignored --nocapture`.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::{BTreeMap, BTreeSet};
use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::time::Instant;

use leafpeek_market::to_sell::{Following, Picture, same_item};
use picture::sent::{Sender, WAYS, sent};
use picture::{LetterSet, Pixels};
use reader::analysis::{ALL, Asked, Wanted, analyse_wanted};
use types::protocol::{Area, Current, State};
use types::{FromJson, Json, ToJson};

/// What the Market Analyzer has read.
const NEEDED: [&str; 4] = ["player_shop", "descriptions", "to_sell", "dragged_item"];
/// How many of the made runs with pictures missing at random.
const RUNS: usize = 1000;

struct Seen {
    number: usize,
    picture: Picture,
    /// The names in the shop's list, None where one of them or the list does not read.
    rows: Option<Vec<String>>,
    /// Whether the shop's window was found.
    shop: bool,
}

fn recording(name: &str) -> PathBuf {
    let data = std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from);
    data.join("recordings").join(name)
}

fn opened(path: &Path) -> Pixels {
    let mut reader = png::Decoder::new(BufReader::new(File::open(path).unwrap())).read_info().unwrap();
    let mut values = vec![0; reader.output_buffer_size().unwrap()];
    let info = reader.next_frame(&mut values).unwrap();
    let pixels = match info.color_type {
        png::ColorType::Rgb => values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect(),
        png::ColorType::Rgba => values.as_chunks().0.iter().map(|[red, green, blue, _]| [*blue, *green, *red]).collect(), // from a browser
        other => panic!("{other:?}"),
    };
    Pixels::new(info.height as usize, info.width as usize, pixels).unwrap()
}

/// The state that the plugin gets after this picture. `times` gets how long the dragged item took to read, by the hand's form.
fn state(pixels: &Pixels, browser: bool, letters: LetterSet, time: f64, times: &mut BTreeMap<String, Vec<f64>>) -> State {
    let needed: BTreeSet<&'static str> = NEEDED.into();
    let (mut last, mut took) = (Instant::now(), 0.0);
    let asked = Asked { browser, letters, kept: None, panels: ALL };
    let found = analyse_wanted(pixels, &asked, Wanted { needed: Some(&needed), ..Wanted::default() }, &mut |step| {
        if step == "dragged_item" {
            took = last.elapsed().as_secs_f64() * 1000.0;
        }
        last = Instant::now();
    });
    let mut state = State { picture_time: Some(time), new_picture_time: Some(time), ..State::at(time) };
    for (name, reading) in &found.analysis.readings {
        if let Some(value) = &reading.value {
            state.values.0.push(((*name).to_owned(), Current { value: value.to_json(), read_at: time, visible: true }));
        }
    }
    for (name, area) in &found.analysis.areas {
        state.areas.0.push(((*name).to_owned(), Area::from_json(&area.to_json()).unwrap()));
    }
    if let Some(value) = state.value("dragged_item") {
        times.entry(value.get("hand").and_then(Json::text).unwrap_or("none").to_owned()).or_default().push(took);
    }
    state
}

/// The letters of the computer that a recording was made on, by its first line. With the other ones no description reads, and no item is known.
fn letters_of(first: &Json) -> LetterSet {
    if first.get("platform").and_then(Json::text) == Some("windows") { LetterSet::Windows } else { LetterSet::Crossover }
}

fn read(name: &str, times: &mut BTreeMap<String, Vec<f64>>) -> Vec<Seen> {
    read_as(name, None, times)
}

/// A way in which a browser sends a picture (`picture::sent`).
type Way = (Sender, (usize, usize));

/// The same, or as if a browser had sent each picture this way, with the interface doubled.
fn read_as(name: &str, way: Option<Way>, times: &mut BTreeMap<String, Vec<f64>>) -> Vec<Seen> {
    let folder = recording(name);
    let lines = std::fs::read_to_string(folder.join("recording.jsonl")).unwrap_or_else(|why| panic!("{name}: {why}"));
    let letters = letters_of(&Json::parse(lines.lines().next().unwrap()).unwrap());
    let mut found = Vec::new();
    for line in lines.lines().map(|line| Json::parse(line).unwrap()) {
        let (Some(file), Some(time)) = (line.get("file").and_then(Json::text), line.get("t").and_then(Json::number)) else { continue };
        let file = folder.join("frames").join(Path::new(file).file_name().unwrap());
        let pixels = way.map_or_else(|| opened(&file), |(sender, start)| sent(opened(&file).view(), sender, start));
        let state = state(&pixels, way.is_some(), letters, time, times);
        let rows = state.value("player_shop").and_then(|shop| shop.get("rows")).and_then(Json::list);
        let rows = rows.and_then(|rows| rows.iter().map(|row| Some(row.get("name")?.text()?.to_owned())).collect());
        found.push(Seen {
            number: file.file_stem().unwrap().to_str().unwrap().parse().unwrap(),
            picture: Picture::of(&state).unwrap(),
            rows,
            shop: state.areas.has("player_shop"),
        });
    }
    found
}

/// The item's name in each of these pictures that has the window, or None.
fn play<'a>(pictures: impl IntoIterator<Item = &'a Seen>) -> Vec<(usize, Option<String>)> {
    let mut following = Following::default();
    let mut said = Vec::new();
    for one in pictures {
        following.take(&one.picture);
        if one.picture.window.is_some() {
            said.push((one.number, following.item().map(leafpeek_market::to_sell::Item::title)));
        }
    }
    said
}

/// In these pictures the player clicks and types in the open window and drags it about, and picks nothing up. So once its item is known it stays known until the window is gone,
/// and no hand is taken for one that drags.
fn an_open_window_keeps_its_item<'a>(pictures: impl IntoIterator<Item = &'a Picture>, name: &str) {
    let (mut following, mut before) = (Following::default(), None);
    for (number, picture) in pictures.into_iter().enumerate() {
        following.take(picture);
        let item = following.item().map(leafpeek_market::to_sell::Item::title);
        if picture.window.is_some() {
            assert!(before.is_none() || item == before, "{name}, picture {number}: {before:?} is forgotten");
            let hand = picture.inventory.as_ref().and_then(|inventory| inventory.hand.as_deref());
            assert_ne!(hand, Some("closed"), "{name}, picture {number}");
        }
        before = item;
    }
}

/// A recording of the Mac: the first picture of each opening, and what the owner dragged then.
struct Known {
    name: &'static str,
    openings: &'static [(usize, &'static str)],
    pictures: Vec<Seen>,
}

/// The Mac's recordings, and in each the first picture of every opening with what was dragged.
const OPENINGS: [(&str, &[(usize, &str)]); 3] = [
    ("to-sell-items", &[(13, "Scimitar"), (47, "Lupin Doll"), (132, "Scimitar")]),
    ("to-sell-bundle", &[(16, "Lupin Doll")]),
    ("to-sell-equipment", &[(45, "Bazlud (+7)"), (141, "Bazlud")]),
];

impl Known {
    /// Right, none and wrong: of the openings, each by all its pictures, and of the pictures.
    fn counts(&self, said: &[(usize, Option<String>)]) -> [[usize; 3]; 2] {
        let mut by_opening: BTreeMap<usize, BTreeSet<usize>> = BTreeMap::new();
        let mut pictures = [0; 3];
        for (number, item) in said {
            let (first, right) = self.openings.iter().rfind(|(first, _)| first <= number).unwrap();
            let kind = item.as_deref().map_or(1, |item| if item == *right { 0 } else { 2 });
            pictures[kind] += 1;
            by_opening.entry(*first).or_default().insert(kind);
        }
        let mut openings = [0; 3];
        by_opening.values().for_each(|kinds| openings[if kinds.contains(&2) { 2 } else { usize::from(!kinds.contains(&0)) }] += 1);
        [openings, pictures]
    }
}

fn add(sum: &mut [[usize; 3]; 2], more: [[usize; 3]; 2]) {
    sum.iter_mut().flatten().zip(more.into_iter().flatten()).for_each(|(sum, more)| *sum += more);
}

/// Plays the recordings without any one picture, without any one stretch and without many at random, and fails where another item is named. How many single ones changed no
/// opening, and how many stretches and runs that were.
fn none_is_wrong_with_pictures_missed(recordings: &[Known]) -> (usize, usize, usize) {
    let (mut same, mut stretches, mut runs) = (0, 0, 0);
    let mut chance = 1_u64;
    for one in recordings {
        let (all, count) = (&one.pictures, one.pictures.len());
        let whole = one.counts(&play(all))[0];
        for first in 1..count {
            for last in first + 1..count {
                stretches += 1;
                let said = play(all[..first].iter().chain(&all[last..]));
                assert_eq!(one.counts(&said)[1][2], 0, "{} without the pictures from {first} to {last}", one.name);
            }
        }
        for gone in 0..count {
            let counts = one.counts(&play(all[..gone].iter().chain(&all[gone + 1..])));
            assert_eq!(counts[1][2], 0, "{} without picture {gone}", one.name);
            same += usize::from(counts[0] == whole);
        }
        for run in 0..3 * RUNS {
            // A quarter, half and three quarters missed. The numbers are Knuth's, for the same runs each time
            let left = play(all.iter().filter(|_| {
                chance = chance.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
                (chance >> 33) % 4 > (run % 3) as u64
            }));
            runs += 1;
            assert_eq!(one.counts(&left)[1][2], 0, "{} in run {run}", one.name);
        }
    }
    (same, stretches, runs)
}

/// A number from 0 to 1, the same ones each time. The numbers are Knuth's.
fn by_chance(chance: &mut u64) -> f64 {
    *chance = chance.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
    (*chance >> 33) as f64 / f64::from(1_u32 << 31)
}

/// The recording at so many pictures a second, each up to `off` seconds early or late, and showing what the recording had last. It begins at any moment.
fn unevenly(one: &Known, rate: f64, off: f64, chance: &mut u64) -> Vec<Seen> {
    let (first, end) = (one.pictures[0].picture.time, one.pictures.last().unwrap().picture.time);
    let begin = first + by_chance(chance) / rate;
    let times = (0..).map(|n| begin + f64::from(n) / rate).take_while(|time| *time <= end);
    let mut taken = Vec::new();
    for time in times {
        let time = time + (2.0 * by_chance(chance) - 1.0) * off;
        if let Some(seen) = one.pictures.iter().rfind(|seen| seen.picture.time <= time) {
            taken.push(Seen { number: seen.number, picture: Picture { time, ..seen.picture.clone() }, rows: None, shop: seen.shop });
        }
    }
    taken
}

/// Each slot that fits in LeafPeek's own capture fits from a browser too, or is unknown: one ruled out wrongly could give another item's prices. How many pictures of a drag
/// the two have, and in how many the browser's has no hand.
fn no_slot_is_ruled_out(own: &[Known], sent: &[Known], way: Way) -> (usize, usize) {
    let (mut drags, mut without) = (0, 0);
    for (own, sent) in own.iter().zip(sent) {
        for (exact, near) in own.pictures.iter().zip(&sent.pictures) {
            let at = format!("{way:?} {} {}", own.name, exact.number);
            assert_eq!(exact.picture.window, near.picture.window, "{at}: the window");
            let Some(exact) = exact.picture.inventory.as_ref().filter(|one| !one.fits.is_empty()) else { continue };
            drags += 1;
            let Some(near) = near.picture.inventory.as_ref().filter(|one| one.hand.is_some()) else {
                without += 1;
                continue;
            };
            let there = |slot: i64| near.unknown.contains(&slot) || near.fits.iter().any(|one| one.slot == slot);
            assert!(exact.fits.iter().map(|one| one.slot).chain(exact.unknown.iter().copied()).all(there), "{at}: {:?} and {:?}", exact.unknown, near.unknown);
        }
    }
    (drags, without)
}

/// Criteria 4 and 6. The eight ways are read side by side, since each reads 436 pictures.
#[test]
#[ignore = "it needs the owner's recordings to-sell-items, to-sell-bundle and to-sell-equipment"]
fn as_a_browser_sends_them_the_owner_s_drags_are_known_and_never_taken_for_another_item() {
    let all = |way| OPENINGS.map(|(name, openings)| Known { name, openings, pictures: read_as(name, way, &mut BTreeMap::new()) });
    let own = all(None);
    own.iter().for_each(|one| an_open_window_keeps_its_item(one.pictures.iter().map(|seen| &seen.picture), one.name));
    std::thread::scope(|scope| {
        for way in WAYS {
            let (own, all) = (&own, &all);
            scope.spawn(move || {
                let recordings = all(Some(way));
                let (drags, without) = no_slot_is_ruled_out(own, &recordings, way);
                recordings.iter().for_each(|one| an_open_window_keeps_its_item(one.pictures.iter().map(|seen| &seen.picture), &format!("{way:?}, {}", one.name)));
                let lined_up = way.1 == (0, 0);
                let mut said = format!("{way:?}: {drags} pictures of a drag, {without} without a hand from a browser");
                for (step, least) in [(1, if lined_up { 6 } else { 5 }), (2, if lined_up { 6 } else { 4 }), (3, 0), (4, 0)] {
                    let mut sum = [[0; 3]; 2];
                    for one in &recordings {
                        (0..step).for_each(|start| add(&mut sum, one.counts(&play(one.pictures.iter().skip(start).step_by(step)))));
                    }
                    said += &format!("; every {step}: {:?}", sum[0]);
                    assert!(sum[0][0] >= least && sum[1][2] == 0, "{said}");
                }
                let mut chance = 7;
                for (rate, off, least) in [(4.0, 0.05, 0.95), (4.0, 0.1, 0.0), (3.0, 0.1, 0.0), (2.0, 0.0, 0.0), (2.0, 0.1, 0.0)] {
                    let mut sum = [[0; 3]; 2];
                    for one in &recordings {
                        (0..200).for_each(|_| add(&mut sum, one.counts(&play(&unevenly(one, rate, off, &mut chance)))));
                    }
                    let share = sum[0][0] as f64 / sum[0].iter().sum::<usize>() as f64;
                    said += &format!("; {rate} a second, up to {off} s off: {:.0} %", 100.0 * share);
                    assert!(sum[1][2] == 0 && (share >= least || !lined_up), "{said}");
                }
                let (same, stretches, runs) = none_is_wrong_with_pictures_missed(&recordings);
                println!("{said}; one picture missed: {same} of 436 as before; {stretches} stretches and {runs} runs, none wrong");
            });
        }
    });
}

/// Criterion 7. The pictures of a player's own shop that `leafpeek browser-check` kept, from Chrome on Windows. They came every 2 seconds, and each description is given
/// twice, as it would be in play. Of these openings the item is known from the row that the shop had more afterwards.
#[test]
#[ignore = "it needs the owner's pictures from a browser, player-shops-20261219-123426"]
fn in_the_owner_s_pictures_from_a_browser_the_item_is_the_one_that_the_shop_got() {
    let folder = recording("").join("../browser-check/player-shops-20261219-123426");
    let (mut following, mut before, mut openings, mut known, mut all) = (Following::default(), false, 0, Vec::new(), Vec::new());
    for number in 236..=400_u32 {
        let time = f64::from(number) / 4.0;
        let picture = Picture::of(&state(&opened(&folder.join(format!("{number:03}.png"))), true, LetterSet::Windows, time, &mut BTreeMap::new())).unwrap();
        following.take(&picture);
        if picture.description {
            all.push(picture.clone());
            following.take(&Picture { time: time + 0.1, ..picture.clone() });
        }
        if picture.window.is_some() && !before {
            openings += 1;
            known.extend(following.item().map(leafpeek_market::to_sell::Item::title));
        }
        before = picture.window.is_some();
        all.push(Picture { time: time + if picture.description { 0.1 } else { 0.0 }, ..picture });
    }
    an_open_window_keeps_its_item(&all, "from Chrome on Windows");
    println!("{openings} openings, known: {known:?}");
    known.sort();
    assert_eq!(known, ["Black Justice Cape", "Eagle Crow", "Emerald Earrings (+1)", "Steel Missel", "Stolen Fence", "Stolen Fence", "Titan"]);
}

#[test]
fn a_recording_is_read_with_the_letters_of_its_own_computer() {
    let of = |line: &str| letters_of(&Json::parse(line).unwrap());
    assert_eq!(of(r#"{"type": "about", "platform": "windows"}"#), LetterSet::Windows);
    assert_eq!([of(r#"{"type": "about", "platform": "mac"}"#), of("{}")], [LetterSet::Crossover; 2]);
}

#[test]
#[ignore = "it needs the owner's recordings to-sell-items, to-sell-bundle and to-sell-equipment"]
fn the_owner_s_drags_are_known_and_never_taken_for_another_item() {
    let mut times = BTreeMap::new();
    let mut of = |name, openings| Known { name, openings, pictures: read(name, &mut times) };
    let recordings = OPENINGS.map(|(name, openings)| of(name, openings));
    // At every picture, every second one and so on, from each first picture
    for (step, least) in [(1, 6), (2, 11), (3, 0), (4, 0)] {
        let mut sum = [[0; 3]; 2];
        for one in &recordings {
            (0..step).for_each(|start| add(&mut sum, one.counts(&play(one.pictures.iter().skip(start).step_by(step)))));
        }
        println!("every {step}: right, none and wrong of the openings {:?}, of the pictures {:?}", sum[0], sum[1]);
        assert!(sum[0][0] >= least && sum[1][2] == 0, "every {step}");
    }
    let (same, stretches, runs) = none_is_wrong_with_pictures_missed(&recordings);
    println!("one picture missed: {same} of 436 as before; {stretches} stretches and {runs} runs with pictures missed at random, none wrong");
    assert!(same >= 435);
    tell(times);
}

/// The file `facts.jsonl` of the work item, which a script made from the same pictures with Python's readers.
fn facts() -> Vec<Json> {
    let mut folders = vec![Path::new(env!("CARGO_MANIFEST_DIR")).join("../../docs/work")];
    while let Some(folder) = folders.pop() {
        if let Ok(text) = std::fs::read_to_string(folder.join("resources/facts.jsonl")) {
            return text.lines().map(|line| Json::parse(line).unwrap()).collect();
        }
        folders.extend(std::fs::read_dir(&folder).unwrap().map(|one| one.unwrap().path()).filter(|path| path.is_dir()));
    }
    panic!("facts.jsonl is nowhere under docs/work");
}

/// Two programs with nothing in common but the rules read the same of each picture. The script numbers the looks of the items, so each number must be one picture.
#[test]
#[ignore = "it needs the owner's recordings to-sell-items, to-sell-bundle and to-sell-equipment"]
fn every_picture_shows_what_the_script_wrote_down() {
    let mut pictures = Vec::new();
    for name in ["to-sell-items", "to-sell-bundle", "to-sell-equipment"] {
        pictures.extend(read(name, &mut BTreeMap::new()).into_iter().map(|one| (name, one)));
    }
    let facts = facts();
    assert_eq!((facts.len(), pictures.len()), (436, 436));
    let mut looks: BTreeMap<i64, String> = BTreeMap::new();
    let (mut fitted, mut covered, mut left_out) = (0, 0, 0);
    for (fact, (name, seen)) in facts.iter().zip(&pictures) {
        let at = format!("{name} {}", seen.number);
        let known = |field: &str| fact.get(field).filter(|value| **value != Json::Null);
        assert_eq!((known("recording").and_then(Json::text), known("picture").and_then(Json::whole)), (Some(*name), Some(seen.number as i64)));
        assert_eq!(seen.picture.window, known("window").map(|_| known("bundle").and_then(Json::truth)), "{at}: the window");
        let Some(inventory) = &seen.picture.inventory else {
            // "To sell" was moved over the coin by which the shop is found, and without a shop nothing is looked for; or the inventory is closed
            assert!(!seen.shop && seen.picture.window.is_some() || known("tab").is_none() && known("slots").is_none(), "{at}: the inventory");
            left_out += usize::from(!seen.shop);
            continue;
        };
        let text = |field: &str| known(field).and_then(Json::text).map(str::to_owned);
        assert_eq!(inventory.hand.as_deref().map(str::to_owned), text("hand"), "{at}: the hand");
        assert_eq!(inventory.mouse, known("mouse").and_then(Json::whole), "{at}: the mouse");
        assert_eq!(inventory.tab.as_deref().map(str::to_owned), text("tab"), "{at}: the tab");
        let part = known("part").map(|part| part.text().map_or_else(|| part.whole().unwrap().to_string(), str::to_owned));
        assert_eq!(inventory.part, part, "{at}: the part in sight");
        assert_eq!(seen.picture.description, known("description").is_some(), "{at}: a description");
        let slots = known("slots").and_then(Json::object);
        let of = |number: &str| number.parse::<i64>().unwrap();
        let unknown: BTreeSet<i64> = slots.iter().flat_map(|slots| slots.iter()).filter(|(_, look)| look.text().is_some()).map(|(slot, _)| of(slot)).collect();
        let fits: BTreeMap<i64, i64> = slots.iter().flat_map(|slots| slots.iter()).filter_map(|(slot, look)| Some((of(slot), look.whole()?))).collect();
        assert_eq!(inventory.unknown.iter().copied().collect::<BTreeSet<_>>(), unknown, "{at}: the slots of which it is not known");
        assert_eq!(inventory.fits.iter().map(|one| one.slot).collect::<Vec<_>>(), fits.keys().copied().collect::<Vec<_>>(), "{at}: the slots that fit");
        for one in &inventory.fits {
            assert_eq!(looks.entry(fits[&one.slot]).or_insert_with(|| one.picture.clone()), &one.picture, "{at}: the look of slot {}", one.slot);
        }
        (fitted, covered) = (fitted + fits.len(), covered + unknown.len());
    }
    let mut descriptions = 0;
    for (fact, (name, seen)) in facts.iter().zip(&pictures) {
        let Some(description) = fact.get("description").filter(|value| **value != Json::Null) else { continue };
        let at = format!("{name} {}", seen.number);
        descriptions += 1;
        let item = seen.picture.described.as_ref();
        assert_eq!(item.map(|item| item.name.as_str()), description.get("name").and_then(Json::text), "{at}");
        assert_eq!(item.map(|item| item.improved), description.get("improved").and_then(Json::whole), "{at}");
        assert_eq!(item.map(|item| item.whole), description.get("boxed").and_then(Json::truth), "{at}");
        assert_eq!(Some(seen.picture.at_edge), description.get("edge").and_then(Json::truth), "{at}");
        let inventory = seen.picture.inventory.as_ref().unwrap();
        assert_eq!(inventory.mouse, description.get("slot").and_then(Json::whole), "{at}");
        let shown = inventory.described.as_ref().unwrap();
        let shows: Vec<i64> = looks.iter().filter(|(_, look)| same_item(shown, look, false)).map(|(number, _)| *number).collect();
        assert_eq!(shows, description.get("shows").and_then(Json::list).unwrap().iter().filter_map(Json::whole).collect::<Vec<_>>(), "{at}");
    }
    assert_eq!(left_out, 2, "pictures without a shop");
    println!("436 pictures: {fitted} slots that fit, {covered} not known, {} looks, {descriptions} descriptions", looks.len());
    assert_eq!(looks.values().collect::<BTreeSet<_>>().len(), looks.len());
}

fn tell(times: BTreeMap<String, Vec<f64>>) {
    for (hand, mut times) in times {
        times.sort_by(f64::total_cmp);
        println!(
            "the hand {hand}: {:.2} ms to read the dragged item (median of {}), {:.2} ms at most in 95 of 100",
            times[times.len() / 2],
            times.len(),
            times[times.len() * 95 / 100]
        );
    }
}

/// Counts for other recordings of the window, whose names stand in `LEAFPEEK_TO_SELL` with commas between. Nobody wrote down what was dragged in them, so an item
/// is compared with the row that the shop has more once the window is gone, where exactly one was added at the list's end:
/// `cargo test --release -p leafpeek-market --test to_sell_recordings -- --ignored --nocapture these_recordings`. It fails where fewer items are known than the work
/// item asks for: 7 of the 12 openings in the eight cuts from Windows, whose other five have no picture from before.
#[test]
#[ignore = "it needs recordings, named in LEAFPEEK_TO_SELL"]
fn these_recordings_name_the_item_that_the_shop_has_more_afterwards() {
    let names = std::env::var("LEAFPEEK_TO_SELL").unwrap_or_else(|_| panic!("LEAFPEEK_TO_SELL must name the recordings"));
    let (mut openings, mut known, mut added, mut same, mut other, mut times) = (0, 0, 0, 0, 0, BTreeMap::new());
    for name in names.split(',') {
        let pictures = read(name.trim(), &mut times);
        assert!(!pictures.is_empty(), "{name} has no pictures");
        let said: BTreeMap<usize, Option<String>> = play(&pictures).into_iter().collect();
        let open = |at: usize| pictures[at].picture.window.is_some();
        for start in (0..pictures.len()).filter(|at| open(*at) && !(*at > 0 && open(at - 1))) {
            openings += 1;
            let item = said[&pictures[start].number].as_deref().map(|item| item.split(" (+").next().unwrap());
            known += usize::from(item.is_some());
            let end = (start..pictures.len()).find(|at| !open(*at)).unwrap_or(pictures.len());
            let Some(old) = pictures[..start].iter().rev().find_map(|one| one.rows.as_ref()) else { continue };
            let after = pictures[end..].iter().take(8).filter_map(|one| one.rows.as_ref()).find(|rows| rows.len() == old.len() + 1 && rows.starts_with(old));
            let Some(new) = after.and_then(|rows| rows.last()) else { continue };
            added += 1;
            same += usize::from(item == Some(new));
            other += usize::from(item.is_some_and(|item| item != new));
        }
    }
    println!("{openings} openings, the item known in {known}; a row was added after {added}: {same} have the item's name, {other} ANOTHER NAME");
    tell(times);
    assert_eq!(other, 0);
    assert!(openings > 0 && 12 * known >= 7 * openings, "only {known} of {openings} are known");
}
