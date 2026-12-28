//! Which item the window "To sell" is for, in the owner's recordings of it: read by the readers and followed as the plugin does. The recordings show players' names,
//! so they are on the owner's computers alone, and these tests are left out unless they are asked for:
//! `cargo test --release -p leafpeek-market --test to_sell_recordings -- --ignored --nocapture`.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::collections::{BTreeMap, BTreeSet};
use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::time::Instant;

use leafpeek_market::to_sell::{Following, Picture};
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
}

fn recording(name: &str) -> PathBuf {
    let data = std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from);
    data.join("recordings").join(name)
}

fn opened(path: &Path) -> Pixels {
    let mut reader = png::Decoder::new(BufReader::new(File::open(path).unwrap())).read_info().unwrap();
    let mut values = vec![0; reader.output_buffer_size().unwrap()];
    let info = reader.next_frame(&mut values).unwrap();
    assert_eq!(info.color_type, png::ColorType::Rgb);
    let pixels = values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect();
    Pixels::new(info.height as usize, info.width as usize, pixels).unwrap()
}

/// The state that the plugin gets after this picture. `times` gets how long the dragged item took to read, by the hand's form.
fn state(pixels: &Pixels, time: f64, times: &mut BTreeMap<String, Vec<f64>>) -> State {
    let needed: BTreeSet<&'static str> = NEEDED.into();
    let (mut last, mut took) = (Instant::now(), 0.0);
    let asked = Asked { browser: false, letters: LetterSet::Crossover, kept: None, panels: ALL };
    let found = analyse_wanted(pixels, &asked, Wanted { parts: None, needed: Some(&needed) }, &mut |step| {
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

fn read(name: &str, times: &mut BTreeMap<String, Vec<f64>>) -> Vec<Seen> {
    let folder = recording(name);
    let lines = std::fs::read_to_string(folder.join("recording.jsonl")).unwrap_or_else(|why| panic!("{name}: {why}"));
    let mut found = Vec::new();
    for line in lines.lines().map(|line| Json::parse(line).unwrap()) {
        let (Some(file), Some(time)) = (line.get("file").and_then(Json::text), line.get("t").and_then(Json::number)) else { continue };
        let file = folder.join("frames").join(Path::new(file).file_name().unwrap());
        let state = state(&opened(&file), time, times);
        let rows = state.value("player_shop").and_then(|shop| shop.get("rows")).and_then(Json::list);
        let rows = rows.and_then(|rows| rows.iter().map(|row| Some(row.get("name")?.text()?.to_owned())).collect());
        found.push(Seen { number: file.file_stem().unwrap().to_str().unwrap().parse().unwrap(), picture: Picture::of(&state).unwrap(), rows });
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

/// A recording of the Mac: the first picture of each opening, and what the owner dragged then.
struct Known {
    name: &'static str,
    openings: &'static [(usize, &'static str)],
    pictures: Vec<Seen>,
}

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

#[test]
#[ignore = "it needs the owner's recordings to-sell-items, to-sell-bundle and to-sell-equipment"]
fn the_owner_s_drags_are_known_and_never_taken_for_another_item() {
    let mut times = BTreeMap::new();
    let mut of = |name, openings| Known { name, openings, pictures: read(name, &mut times) };
    let recordings = [
        of("to-sell-items", &[(13, "Scimitar"), (47, "Lupin Doll"), (132, "Scimitar")]),
        of("to-sell-bundle", &[(16, "Lupin Doll")]),
        of("to-sell-equipment", &[(45, "Bazlud (+7)"), (141, "Bazlud")]),
    ];
    // At every picture, every second one and so on, from each first picture
    for (step, least) in [(1, 6), (2, 11), (3, 0), (4, 0)] {
        let mut sum = [[0; 3]; 2];
        for one in &recordings {
            (0..step).for_each(|start| add(&mut sum, one.counts(&play(one.pictures.iter().skip(start).step_by(step)))));
        }
        println!("every {step}: right, none and wrong of the openings {:?}, of the pictures {:?}", sum[0], sum[1]);
        assert!(sum[0][0] >= least && sum[1][2] == 0, "every {step}");
    }
    let (mut same, mut stretches, mut runs) = (0, 0, 0);
    let mut chance = 1_u64;
    for one in &recordings {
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
    println!("one picture missed: {same} of 436 as before; {stretches} stretches and {runs} runs with pictures missed at random, none wrong");
    assert!(same >= 435);
    tell(times);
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
/// `cargo test --release -p leafpeek-market --test to_sell_recordings -- --ignored --nocapture these_recordings`.
#[test]
#[ignore = "it needs recordings, named in LEAFPEEK_TO_SELL"]
fn these_recordings_name_the_item_that_the_shop_has_more_afterwards() {
    let names = std::env::var("LEAFPEEK_TO_SELL").unwrap_or_else(|_| panic!("LEAFPEEK_TO_SELL must name the recordings"));
    let (mut openings, mut known, mut added, mut same, mut other, mut times) = (0, 0, 0, 0, 0, BTreeMap::new());
    for name in names.split(',') {
        let pictures = read(name.trim(), &mut times);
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
}
