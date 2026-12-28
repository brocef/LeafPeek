//! Whole pictures with the status bar, made as Python's tests make them (`frame_with` in `tests/test_status_bar.py`) and from the same small
//! pictures. What is expected is what Python reads. Many more pictures were compared with Python itself; these stay as a quick check.

use std::error::Error;
use std::fs::File;
use std::io::BufReader;
use std::path::Path;

use leafpeek_reader::{Kept, analyse};
use picture::{Area, Font, FontFile, LetterSet, Pixels, View, resized};
use serde_json::{Value, json};

type Tested = Result<(), Box<dyn Error>>;

/// A piece of the status bar that lies in `tests/fixtures/status_bar`.
fn piece(name: &str) -> Result<Pixels, Box<dyn Error>> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/status_bar").join(name).with_extension("png");
    let mut reader = png::Decoder::new(BufReader::new(File::open(path)?)).read_info()?;
    let mut values = vec![0; reader.output_buffer_size().ok_or("too large")?];
    let info = reader.next_frame(&mut values)?;
    assert_eq!(info.color_type, png::ColorType::Rgb);
    let pixels = values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect();
    Ok(Pixels::new(info.height as usize, info.width as usize, pixels).ok_or("size")?)
}

/// The picture with another one laid on it.
fn with(pixels: &Pixels, laid: View, top: usize, left: usize) -> Pixels {
    changed(pixels, |row, column, pixel| {
        let place = row.checked_sub(top).zip(column.checked_sub(left));
        place.and_then(|(row, column)| laid.pixel(row, column)).unwrap_or(pixel)
    })
}

fn changed(pixels: &Pixels, mut of: impl FnMut(usize, usize, [u8; 3]) -> [u8; 3]) -> Pixels {
    Pixels::by_rows(pixels.height(), pixels.width(), |row, values| {
        for (column, (value, pixel)) in values.iter_mut().zip(pixels.view().row(row)).enumerate() {
            *value = of(row, column, *pixel);
        }
    })
}

fn plain(height: usize, width: usize) -> Pixels {
    Pixels::by_rows(height, width, |_, values| values.fill([90; 3]))
}

/// The bar where the game draws it in a window of this size.
fn window(name: &str, width: usize, height: usize) -> Result<Pixels, Box<dyn Error>> {
    Ok(with(&plain(height, width), piece(name)?.view(), height - 34, (width - 1024) / 2 + 119))
}

/// The badge's corner in such a window.
fn badge(pixels: &Pixels) -> (usize, usize) {
    (pixels.height() - 24, (pixels.width() - 1024) / 2 + 125)
}

fn doubled(pixels: &Pixels, down: usize) -> Pixels {
    Pixels::by_rows(2 * pixels.height() + 2 * down, 2 * pixels.width(), |row, values| {
        let from = pixels.view().row((row.saturating_sub(down) / 2).min(pixels.height() - 1));
        for (column, value) in values.iter_mut().enumerate() {
            *value = from.get(column / 2).copied().unwrap_or_default();
        }
    })
}

fn read(pixels: &Pixels, browser: bool) -> Result<Value, Box<dyn Error>> {
    Ok(serde_json::to_value(analyse(pixels, browser, LetterSet::Crossover, None))?)
}

/// Each value of the status bar, or the reason why it was not read.
fn readings(found: &Value) -> Value {
    let one = |(name, reading): (&String, &Value)| {
        let field = |name: &str| reading.get(name).cloned().unwrap_or_default();
        (name.clone(), if field("value").is_null() { field("reason") } else { field("value") })
    };
    found.get("readings").and_then(Value::as_object).map(|all| Value::Object(all.iter().filter(|(name, _)| *name != "shop").map(one).collect())).unwrap_or_default()
}

fn reading(found: &Value, name: &str) -> Value {
    readings(found).get(name).cloned().unwrap_or_default()
}

fn level_41() -> Value {
    json!({
        "level": 41, "exp": 244913, "exp_percent": {"f64": format!("{:016x}", 75.53_f64.to_bits())}, "exp_format": "number_and_percent",
        "hp": 1381, "hp_max": 1381, "mp": 985, "mp_max": 1140, "job": "Bandit",
        "character_name": "unreadable", "character_name_folded": "unreadable", // painted out in the small picture
    })
}

#[test]
fn every_value_is_read_at_normal_size() -> Tested {
    for (width, height) in [(1366, 768), (1024, 768), (1280, 720)] {
        let pixels = window("level-41", width, height)?;
        assert_eq!(readings(&read(&pixels, false)?), level_41());
        let kept = Kept::default();
        for _ in 0..2 {
            assert_eq!(analyse(&pixels, false, LetterSet::Crossover, Some(&kept)), analyse(&pixels, false, LetterSet::Crossover, None));
        }
    }
    for (name, level, exp) in [("level-40", 40, 40848), ("level-42", 42, 574), ("level-43", 43, 92), ("level-49", 49, 510569)] {
        let found = read(&window(name, 1366, 768)?, false)?;
        assert_eq!((reading(&found, "level"), reading(&found, "exp")), (json!(level), json!(exp)));
    }
    Ok(())
}

#[test]
fn a_doubled_interface_is_read_and_its_areas_are_the_picture_s_own() -> Tested {
    let small = window("level-41", 1280, 720)?;
    let area = |found: &Value| found.pointer("/areas/level_badge").cloned().unwrap_or_default();
    let (y, x) = badge(&small);
    let exact = read(&doubled(&small, 0), false)?;
    assert_eq!((readings(&exact), exact.get("scale")), (level_41(), Some(&json!(2))));
    let its = |down: usize, exact: bool, browser: bool| json!({"x": 2 * (x + 33), "y": 2 * y + down, "width": 68, "height": 26, "reason": "", "scale": 2, "down": down, "across": 0, "browser": browser, "exact": exact});
    assert_eq!(area(&exact), its(0, true, false));
    // Every other row a little darker, so that nothing is an exact copy, and one row lower: only the search for the bar tells where the blocks start.
    let near = changed(&doubled(&small, 1), |row, _, pixel| if row % 2 == 0 { pixel.map(|value| value.saturating_sub(1)) } else { pixel });
    let near = read(&near, true)?;
    assert_eq!((reading(&near, "level"), reading(&near, "hp"), area(&near)), (json!(41), json!(1381), its(1, false, true)));
    Ok(())
}

/// Follows `tests/test_halved_pieces.py::test_the_size_and_the_bar_are_found_as_before`: with a little noise at each of the four starts, for the bar alone, for its
/// badge covered, for a bar above the black bars of full screen, and for no bar at all.
#[test]
fn a_nearly_doubled_bar_is_found_at_each_start() -> Tested {
    let clean = window("level-41", 1280, 720)?;
    let (y, x) = badge(&clean);
    let covered = with(&clean, plain(30, 50).view(), 690, 240);
    let high = with(&Pixels::by_rows(720, 1280, |_, _| ()), clean.view().cut(Area { top: 80, left: 0, height: 640, width: 1280 }), 0, 0);
    for (name, one, bar) in [("clean", &clean, Some(y)), ("covered", &covered, None), ("high", &high, Some(y - 80)), ("none", &plain(720, 1280), None)] {
        for (down, across) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
            let mut random = 2_u32;
            let shown = Pixels::by_rows(1442, 2562, |row, values| {
                let from = one.view().row((row.saturating_sub(down) / 2).min(719));
                for (column, value) in values.iter_mut().enumerate() {
                    let pixel = from.get((column.saturating_sub(across) / 2).min(1279)).copied().unwrap_or_default();
                    *value = pixel.map(|value| {
                        random = random.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                        (i32::from(value) + (random >> 16) as i32 % 5 - 2).clamp(0, 255) as u8
                    });
                }
            });
            let found = read(&shown, true)?;
            let area = found.pointer("/areas/level_badge");
            let place = |area: &Value| ["x", "y", "down", "across"].map(|name| area.get(name).and_then(Value::as_u64));
            let its = bar.map(|y| [2 * (x + 33) + across, 2 * y + down, down, across].map(|number| Some(number as u64)));
            assert_eq!((found.get("scale"), area.map(place)), (Some(&json!(if bar.is_some() { 2 } else { 1 })), its), "{name} {down} {across}");
        }
    }
    Ok(())
}

#[test]
fn a_covered_bar_and_no_bar_are_told_apart() -> Tested {
    let pixels = window("level-41", 1366, 768)?;
    let (y, x) = badge(&pixels);
    let covered = read(&with(&pixels, plain(13, 27).view(), y, x), false)?;
    assert_eq!((reading(&covered, "level"), reading(&covered, "hp")), (json!("covered"), json!("covered")));
    assert_eq!((covered.get("areas"), covered.get("unread")), (Some(&json!({})), Some(&json!([]))));
    let nothing = read(&plain(768, 1366), false)?;
    assert_eq!(reading(&nothing, "job"), json!("display_mode_unknown"));
    // A picture smaller than the badge, and one with nothing in it at all.
    for (height, width) in [(5, 5), (0, 0)] {
        assert_eq!(reading(&read(&plain(height, width), true)?, "exp"), json!("display_mode_unknown"));
    }
    Ok(())
}

#[test]
fn a_bar_at_a_scale_that_is_not_read_is_told() -> Tested {
    // UI Size Default enlarges the interface by the window's height / 768.
    let small = window("level-41", 1024, 768)?;
    let (y, x) = badge(&small);
    let scale = 1080.0 / 768.0;
    let large = resized(small.view().cut(Area { top: y, left: x, height: 13, width: 27 }), (13.0_f64 * scale).round() as usize, (27.0_f64 * scale).round() as usize);
    let left = (960.0 - 387.0 * scale).round() as usize;
    let found = read(&with(&plain(1080, 1920), large.view(), (1080.0 - 24.0 * scale).round() as usize, left), false)?;
    assert_eq!(reading(&found, "level"), json!("another_scale"));
    assert_eq!(found.get("unread"), Some(&json!([{"reader": "level_badge", "part": "bar", "code": "another_scale", "facts": [], "place": null}])));
    Ok(())
}

/// The window with a text on a part of the bar: white ink on the colours that `behind` gives for a row, and for a pixel beside the ink.
fn written(pixels: &Pixels, ink: &Pixels<1>, (top, left): (usize, usize), behind: impl Fn(usize, bool) -> [u8; 3]) -> Pixels {
    let ink = |row: usize, column: usize| ink.view().pixel(row, column).is_some_and(|[value]| value != 0);
    let area = Pixels::by_rows(11, 128, |row, values| {
        for (column, value) in values.iter_mut().enumerate() {
            let beside = [(row.wrapping_sub(1), column), (row + 1, column), (row, column.wrapping_sub(1)), (row, column + 1)].iter().any(|(row, column)| ink(*row, *column));
            *value = if ink(row, column) { [255; 3] } else { behind(row, beside) };
        }
    });
    with(pixels, area.view(), top, left)
}

#[test]
fn a_name_is_read_and_one_with_two_readings_is_not_guessed() -> Tested {
    let pixels = window("level-41", 1366, 768)?;
    let (y, x) = badge(&pixels);
    let letters = Font::load(FontFile::Names, LetterSet::Crossover);
    let bar = |row: usize, beside: bool| match (row, beside) {
        (_, true) => [69, 62, 56],
        (0 | 9 | 10, _) => [62, 57, 49],
        (7 | 8, _) => [63, 58, 50],
        _ => [63, 58, 49],
    };
    for (name, its, folded) in [("Maker42", "Maker42", "Maker42"), ("Ivy", "ambiguous", "lvy")] {
        let shown = written(&pixels, &letters.draw(name, Some(128), Some(4))?, (y + 8, x + 67), bar);
        for browser in [false, true] {
            let found = read(&shown, browser)?;
            assert_eq!((reading(&found, "character_name"), reading(&found, "character_name_folded")), (json!(its), json!(folded)), "{name} {browser}");
        }
        let hidden = with(&shown, plain(2, 9).view(), y + 8, x + 80);
        assert_eq!(reading(&read(&hidden, false)?, "character_name"), json!("covered"));
    }
    Ok(())
}

#[test]
fn more_hp_than_there_can_be_is_not_believed() -> Tested {
    let pixels = window("level-41", 1366, 768)?;
    let (y, x) = badge(&pixels);
    let numbers = Font::load(FontFile::Numbers, LetterSet::Crossover);
    let ink = numbers.draw("[52/51]", Some(90), Some(-1))?;
    let area = Pixels::by_rows(12, 90, |row, values| {
        for (value, [ink]) in values.iter_mut().zip(ink.view().row(row)) {
            *value = if *ink == 0 { [60; 3] } else { [255; 3] };
        }
    });
    let found = read(&with(&pixels, area.view(), y - 7, x + 224), false)?;
    assert_eq!((reading(&found, "hp"), reading(&found, "hp_max"), reading(&found, "mp")), (json!("disagree"), json!("disagree"), json!(985)));
    Ok(())
}
