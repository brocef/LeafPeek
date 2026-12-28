//! `leafpeek recording moments`: what happens in a recording, and an overview picture of it, for choosing what to keep (docs/recordings.md). Follows
//! `leafpeek/tools/moments.py`. The times in the picture have letters of LeafPeek's own.

use std::path::Path;
use std::sync::Arc;

use engine::inputs::PushInput;
use engine::observation::reason_named;
use engine::{Engine, Look, Observation, Options, Picture};
use files::Files;
use frames::recording::read_entries;
use frames::replay::{load_pixels, window_of};
use frames::{Problem, pictures};
use picture::Pixels;
use types::{Json, ToJson};

use crate::around::{Around, Done, Ended};
use crate::events::said;
use crate::making;
use crate::recording::{field, kind, number};
use crate::recordings::wrong;

/// The average brightness below which a picture is the black one between two maps.
const DARK: f64 = 6.0;
/// The overview's pictures, how many of them are in a row, and their size.
const COUNT: usize = 16;
const ACROSS: usize = 4;
const WIDTH: usize = 480;
const HEIGHT: usize = 270;
const RED: [u8; 3] = [0, 0, 255];
/// The digits, the "s" and the "-", 5 x 7: each row's bits from the left.
const LETTERS: [(char, [u8; 7]); 12] = [
    ('0', [0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110]),
    ('1', [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110]),
    ('2', [0b01110, 0b10001, 0b00001, 0b00010, 0b00100, 0b01000, 0b11111]),
    ('3', [0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110]),
    ('4', [0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010]),
    ('5', [0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110]),
    ('6', [0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110]),
    ('7', [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000]),
    ('8', [0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110]),
    ('9', [0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100]),
    ('s', [0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110]),
    ('-', [0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000]),
];
/// Pixels of the picture for each of a letter's.
const LARGER: usize = 3;

/// How a level-up is named, with ? for a level that LeafPeek counted without reading it.
fn level_up_text(old: &Json, new: &Json) -> String {
    let level = |level: &Json| if level.is_null() { "?".to_owned() } else { said(level) };
    format!("level-up, {} to {}", level(old), level(new))
}

fn is_dark(pixels: &Pixels) -> bool {
    let sum: u64 = pixels.view().rows().flat_map(|row| row.as_flattened()).map(|value| u64::from(*value)).sum();
    (sum as f64) < DARK * (pixels.height() * pixels.width() * 3) as f64
}

/// Tells map changes, level-ups, deaths, and times without pictures.
fn moments(path: &Path, engine: &Engine, around: &Around) -> Result<(), Problem> {
    let files = &*around.shelf.files;
    let tell = |at: f64, what: &str| around.out.line(format!("{at:7.1} s  {what}"));
    let (mut dark, mut away) = (false, false);
    for entry in read_entries(files, path) {
        let entry = entry?;
        let look = match kind(&entry)? {
            "frame" => {
                let (pixels, at) = (load_pixels(files, path, &entry)?, number(&entry, "t")?);
                let was = std::mem::replace(&mut dark, is_dark(&pixels));
                if dark && !was {
                    tell(at, "map change, or another black picture");
                }
                away = false;
                Look::Picture(Picture { window: window_of(&entry, "", "")?, pixels: Arc::new(pixels), again: false, parts: None, surface: None })
            }
            "capture_failure" => {
                let word = said(field(&entry, "reason")?);
                let reason = reason_named(&word).ok_or_else(|| Problem::Value(format!("{} is not a reason that this version knows", python::json::repr_text(&word))))?;
                if !std::mem::replace(&mut away, true) {
                    tell(number(&entry, "t")?, &format!("no pictures: {word}"));
                }
                Look::Nothing { reason, window: None }
            }
            _ => continue,
        };
        for event in engine.process(&Observation { time: number(&entry, "t")?, look }, None) {
            let value = |name: &str| event.get(name).map_or(Json::Null, ToJson::to_json);
            match event.kind {
                "level_up" => tell(event.time, &level_up_text(&value("old"), &value("new"))),
                "died" => tell(event.time, "death"),
                _ => {}
            }
        }
    }
    Ok(())
}

/// The picture at the overview's size: each pixel is the average of what it covers.
fn small(pixels: &Pixels) -> Pixels {
    /// For each new pixel the old ones that it covers, each with its share.
    fn covered(old: usize, new: usize) -> Vec<Vec<(usize, f64)>> {
        let step = old as f64 / new as f64;
        let share = |at: usize, (from, to): (f64, f64)| (to.min(at as f64 + 1.0) - from.max(at as f64)).max(0.0) / step;
        let one = |at: usize| {
            let ends = (at as f64 * step, (at as f64 + 1.0) * step);
            (ends.0 as usize..old.min(ends.1.ceil() as usize)).map(|at| (at, share(at, ends))).collect()
        };
        (0..new).map(one).collect()
    }
    let (down, across) = (covered(pixels.height(), HEIGHT), covered(pixels.width(), WIDTH));
    Pixels::by_rows(HEIGHT, WIDTH, |row, into| {
        let mut sums = vec![[0.0_f64; 3]; WIDTH];
        for (from, share) in down.get(row).into_iter().flatten() {
            let from = pixels.view().row(*from);
            for (sum, columns) in sums.iter_mut().zip(&across) {
                for (column, part) in columns {
                    let pixel = from.get(*column).copied().unwrap_or_default();
                    sum.iter_mut().zip(pixel).for_each(|(sum, value)| *sum += share * part * f64::from(value));
                }
            }
        }
        for (into, sum) in into.iter_mut().zip(sums) {
            *into = sum.map(|value| value.round() as u8);
        }
    })
}

/// Writes the text in red into the lower left corner.
fn write(pixels: &mut Pixels, text: &str) {
    let top = pixels.height().saturating_sub(8 + 7 * LARGER);
    for (at, letter) in text.chars().enumerate() {
        let Some((_, rows)) = LETTERS.iter().find(|(known, _)| *known == letter) else { continue }; // a space
        for (row, bits) in rows.iter().enumerate() {
            for column in (0..5).filter(|column| bits >> (4 - column) & 1 == 1) {
                let left = 6 + (at * 6 + column) * LARGER;
                for line in 0..LARGER {
                    if let Some(place) = pixels.row_mut(top + row * LARGER + line).get_mut(left..left + LARGER) {
                        place.fill(RED);
                    }
                }
            }
        }
    }
}

/// Small pictures from the whole recording, with their times. It shows other players' names, so it must stay out of the repository.
fn overview(files: &dyn Files, path: &Path, target: &Path) -> Result<(), Problem> {
    let mut frames = Vec::new();
    for entry in read_entries(files, path) {
        let entry = entry?;
        if kind(&entry)? == "frame" {
            frames.push(entry);
        }
    }
    let Some(last) = frames.len().checked_sub(1) else {
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        return Err(Problem::Recording(format!("{name} has no frames")));
    };
    let step = last as f64 / (COUNT - 1) as f64;
    let mut all = Vec::new();
    for at in 0..COUNT {
        let at = if at == COUNT - 1 { last } else { (at as f64 * step) as usize };
        let Some(entry) = frames.get(at) else { continue };
        let mut one = small(&load_pixels(files, path, entry)?);
        write(&mut one, &format!("{:.0} s", number(entry, "t")?));
        all.push(one);
    }
    let whole = Pixels::by_rows(HEIGHT * COUNT.div_ceil(ACROSS), WIDTH * ACROSS, |row, into| {
        for (into, one) in into.as_chunks_mut::<WIDTH>().0.iter_mut().zip(all.iter().skip(row / HEIGHT * ACROSS)) {
            into.copy_from_slice(one.view().row(row % HEIGHT));
        }
    });
    if let Some(folder) = target.parent() {
        files.make_folders(folder).map_err(Problem::with(folder))?;
    }
    pictures::write(files, target, &whole)
}

pub fn run(path: &Path, around: &Around) -> Done {
    let logs = making::logs(around);
    let wanted = ["level_ups", "deaths"];
    let options = Options { helpers: (helpers::BUILT_IN, &wanted), ..Options::new(making::seen_around(around, &logs)) };
    let engine = Engine::new(Arc::new(PushInput::new(around.clock.clone(), 1, None)), options).map_err(Ended)?;
    if let Err(problem) = moments(path, &engine, around) {
        return wrong(problem, around);
    }
    let name = path.file_name().unwrap_or_default().to_string_lossy();
    let target = around.data_folder(true)?.join("overviews").join(format!("{name}.png"));
    if let Err(problem) = overview(&*around.shelf.files, path, &target) {
        return wrong(problem, around);
    }
    around.out.line(format!("overview: {}", target.display()));
    Ok(0)
}
