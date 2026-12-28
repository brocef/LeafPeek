//! The functions of the book `before-play.jsonl`: the screens before play, the window "Change Channel" and the Cash Shop.
//!
//! Whole pictures would make the book very large. So a case tells how its picture is drawn, step by step, mostly from the pieces that LeafPeek compares
//! with, and Python (`tools/answers_before_play.py`) and this file draw it in the same way. The cases of `drawn` compare the drawing itself.

use picture::{Area, LetterSet, Pixels, View, halved, resized};
use reader::before_play::{self, Mark};
use reader::change_channel::ChannelPanel;
use reader::tables::templates::{self, Picture};
use reader::world_channel::{self, Seen};
use reader::{Asked, analyse_in_steps, cash_shop, proof};
use serde_json::{Value, json};

use super::arrays::{Array, fraction};
use super::{Arguments, Rule};

type Answer = Result<Value, String>;

/// NumPy adds up numbers of 32 bits for a likeness, in an order that depends on the computer. Where a mark is enlarged, single values are one step apart
/// too, since OpenCV rounds otherwise on a Mac.
pub(super) fn rule(function: &str) -> Option<Rule> {
    match function {
        "alike" => Some(Rule::Within(0.000_01)),
        "scores" => Some(Rule::Within(0.000_5)),
        _ => None,
    }
}

/// What Rust gives for a function of this book; None for a function that is none of them.
pub(super) fn answer(function: &str, given: &Arguments) -> Option<Answer> {
    Some(match function {
        "drawn" => picture_of(given).map(|pixels| told(&pixels)),
        "alike" => alike(given),
        "scores" => picture_of(given).map(|pixels| json!([numbers(proof::book_scores(&pixels)), numbers(proof::shop_scores(&pixels))])),
        "measured" => measured(given),
        "red" => given.pixels("pixels").map(|pixels| Array::from_marks(&proof::red(pixels.view())).written()),
        "box_over" => given.whole("channel").map(|channel: i64| json!(world_channel::box_over(channel))),
        "screen" => picture_of(given).map(|pixels| screen(&pixels)),
        "channel_window" => channel_window(given),
        _ => return None,
    })
}

fn numbers(scores: Option<[f64; 4]>) -> Value {
    scores.map_or(Value::Null, |scores| scores.into_iter().map(fraction).collect())
}

fn alike(given: &Arguments) -> Answer {
    Ok(fraction(Mark::new(given.pixels("mark")?).like(given.pixels("piece")?.view())))
}

fn measured(given: &Arguments) -> Answer {
    let (width, height) = (given.whole("width")?, given.whole("height")?);
    let pixels = Pixels::by_rows(height, width, |_, _| ());
    let size = before_play::measured(width, height).map(|((wide, high), scale)| [wide, high, scale]);
    Ok(json!([size, before_play::book_known(&pixels), before_play::grid_known(&pixels)]))
}

/// Everything that is told of a picture before play: whether it shows the book, and with which size it is given on; what the reader of the channels says of
/// that, and of the picture as it came; and whether it shows the Cash Shop.
pub fn screen(pixels: &Pixels) -> Value {
    let book = before_play::book_at(pixels);
    json!({
        "book": book.as_deref().map(|book| [book.height(), book.width()]),
        "seen": book.as_deref().map(|book| seen(&world_channel::read(book))),
        "as_it_came": seen(&world_channel::read(pixels)),
        "cash_shop": cash_shop::in_sight(pixels),
    })
}

fn seen(seen: &Seen) -> Value {
    let Seen { screen, scroll, world, connecting, grid, ring } = seen;
    json!({"screen": screen.map(|screen| screen.name()), "scroll": scroll, "world": world, "connecting": connecting, "grid": grid, "ring": ring})
}

fn channel_window(given: &Arguments) -> Answer {
    window(&picture_of(given)?, given.truth("browser")?)
}

/// What the whole analysis gives for the window "Change Channel" alone.
pub fn window(pixels: &Pixels, browser: bool) -> Answer {
    let asked = Asked { browser, letters: LetterSet::Crossover, kept: None, panels: &[&ChannelPanel] };
    serde_json::to_value(analyse_in_steps(pixels, &asked, &mut |_| ())).map_err(|error| error.to_string())
}

/// A picture's size, and the beginning of a checksum of its values.
fn told(pixels: &Pixels) -> Value {
    let values: Vec<u8> = pixels.view().rows().flatten().flatten().copied().collect();
    json!([pixels.height(), pixels.width(), format!("{:016x}", proof::first_eight(&values))])
}

fn picture_of(given: &Arguments) -> Result<Pixels, String> {
    let steps = given.get("picture", |value| value.as_array().cloned())?;
    steps.iter().try_fold(Pixels::default(), |pixels, step| drawn(&pixels, step).ok_or_else(|| format!("no such step of a drawing: {step}")))
}

/// The picture after one step: a list with the step's name and what it needs. None when the step is not known, or has another form.
fn drawn(pixels: &Pixels, step: &Value) -> Option<Pixels> {
    let whole = |at: usize| step.get(at)?.as_u64()?.try_into().ok();
    let wide = |at: usize| step.get(at)?.as_u64();
    let colour = |at: usize| serde_json::from_value::<[u8; 3]>(step.get(at)?.clone()).ok();
    let area = |at: usize| Some(Area { left: whole(at)?, top: whole(at + 1)?, width: whole(at + 2)?, height: whole(at + 3)? });
    Some(match step.get(0)?.as_str()? {
        "ground" => {
            let colour = colour(3)?;
            Pixels::by_rows(whole(2)?, whole(1)?, |_, into| into.fill(colour))
        }
        "fill" => {
            let colour = colour(5)?;
            changed(pixels, area(1)?, |_, _| colour)
        }
        // Boxes of one size and colour side by side and one below the other
        "fills" => {
            let (first, colour, step_across, step_down) = (area(1)?, colour(5)?, whole(8)?, whole(9)?);
            let (across, down): (usize, usize) = (whole(6)?, whole(7)?);
            let places = (0..across * down).map(|n| Area { left: first.left + n % across * step_across, top: first.top + n / across * step_down, ..first });
            places.fold(pixels.clone(), |pixels, place| changed(&pixels, place, |_, _| colour))
        }
        "piece" => {
            let from = step.get(2)?.as_array()?.iter().map(|side| Some(side.as_u64()? as usize)).collect::<Option<Vec<_>>>()?;
            let &[left, top, width, height] = from.as_slice() else { return None };
            pasted(pixels, template(step.get(1)?.as_str()?)?.colours().view().cut(Area { top, left, height, width }), (whole(3)?, whole(4)?))
        }
        "array" => {
            let array = Array::of(step.get(3)?)?;
            let piece = array.pixels::<3>().or_else(|| in_colours(&array.pixels::<1>()?))?;
            pasted(pixels, piece.view(), (whole(1)?, whole(2)?))
        }
        "ring" => {
            let (ring, colour) = (templates::WORLD_CHANNEL_RING.grey(), colour(3)?);
            let place = Area { left: whole(1)?, top: whole(2)?, height: ring.height(), width: ring.width() };
            changed(pixels, place, |at, pixel| if ring.view().pixel(at / ring.width(), at % ring.width()) == Some([0]) { pixel } else { colour })
        }
        "chance" => {
            let (seed, low, span) = (wide(5)?, wide(6)?, wide(7)?);
            changed(pixels, area(1)?, |at, _| [0, 1, 2].map(|channel| (low + chance(3 * at as u64 + channel, seed) % span) as u8))
        }
        "shake" => {
            let (seed, by) = (wide(1)?, wide(2)?);
            let moved = |value: u8, at: u64| (u64::from(value) + chance(at, seed) % (2 * by + 1)).saturating_sub(by).min(255) as u8;
            let all = Area { top: 0, left: 0, height: pixels.height(), width: pixels.width() };
            changed(pixels, all, |at, [blue, green, red]| [moved(blue, 3 * at as u64), moved(green, 3 * at as u64 + 1), moved(red, 3 * at as u64 + 2)])
        }
        "percent" => {
            let percent = wide(1)?;
            let all = Area { top: 0, left: 0, height: pixels.height(), width: pixels.width() };
            changed(pixels, all, |_, pixel| pixel.map(|value| (u64::from(value) * percent / 100) as u8))
        }
        "enlarged" => resized(pixels.view(), whole(2)?, whole(1)?),
        "halved" => halved(pixels.view()),
        "doubled" => Pixels::by_rows(2 * pixels.height(), 2 * pixels.width(), |row, into| {
            into.chunks_mut(2).zip(pixels.view().row(row / 2)).for_each(|(two, pixel)| two.fill(*pixel));
        }),
        // The picture inside a larger one of one colour
        "placed" => {
            let colour = colour(5)?;
            let larger = Pixels::by_rows(whole(2)?, whole(1)?, |_, into| into.fill(colour));
            pasted(&larger, pixels.view(), (whole(3)?, whole(4)?))
        }
        "framed" => {
            let (rows, colour): (usize, _) = (whole(1)?, colour(2)?);
            Pixels::by_rows(rows + pixels.height(), pixels.width(), |row, into| match row.checked_sub(rows) {
                Some(row) => into.copy_from_slice(pixels.view().row(row)),
                None => into.fill(colour),
            })
        }
        "cut" => pixels.view().cut(area(1)?).copied(),
        _ => return None,
    })
}

fn template(name: &str) -> Option<&'static Picture> {
    Some(match name {
        "before-play" => &templates::BEFORE_PLAY,
        "cash-shop" => &templates::CASH_SHOP,
        "change-channel" => &templates::CHANGE_CHANNEL,
        "world-channel" => &templates::WORLD_CHANNEL,
        _ => return None,
    })
}

fn in_colours(grey: &Pixels<1>) -> Option<Pixels> {
    Pixels::new(grey.height(), grey.width(), grey.view().rows().flatten().map(|[value]| [*value; 3]).collect())
}

/// A number that looks like chance and is the same in both languages: of 32 bits, from a place and a seed.
fn chance(place: u64, seed: u64) -> u64 {
    let mixed = (place as u32).wrapping_add(seed as u32).wrapping_mul(2_654_435_761);
    let mixed = (mixed ^ (mixed >> 15)).wrapping_mul(2_246_822_519);
    u64::from(mixed ^ (mixed >> 13))
}

/// The picture with each pixel in the area changed: `change` gets its number in the area, row by row, and its colour. What lies outside the picture is left out.
fn changed(pixels: &Pixels, area: Area, change: impl Fn(usize, [u8; 3]) -> [u8; 3]) -> Pixels {
    Pixels::by_rows(pixels.height(), pixels.width(), |row, into| {
        into.copy_from_slice(pixels.view().row(row));
        let Some(down) = row.checked_sub(area.top).filter(|down| *down < area.height) else { return };
        for (across, pixel) in into.iter_mut().skip(area.left).take(area.width).enumerate() {
            *pixel = change(down * area.width + across, *pixel);
        }
    })
}

fn pasted(pixels: &Pixels, piece: View, (left, top): (usize, usize)) -> Pixels {
    let place = Area { top, left, height: piece.height(), width: piece.width() };
    changed(pixels, place, |at, pixel| piece.pixel(at / piece.width(), at % piece.width()).unwrap_or(pixel))
}
