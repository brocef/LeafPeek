//! The steps of the reader of a player's shop, for the book that `tools/answers_player_shop.py` writes.

use std::cell::Cell;

use picture::{Area, LetterSet, Mask, Pixels};
use reader::panels::{Context, Fault, Panel};
use reader::player_shop::{self, PlayerShopWindow, Refused, proof};
use reader::shop_bar;
use serde_json::{Value, json};

use super::Arguments;
use super::arrays::{Array, fraction};

/// The answer of the function of this name, which begins with `player_shop` or `shop_bar`.
pub fn answer(function: &str, given: &Arguments) -> Result<Value, String> {
    match function {
        "player_shop" => asked(given, |pixels, context| {
            let (top, left) = (given.whole("top")?, given.whole("left")?);
            let window = pixels.view().cut(Area { top, left, height: 400, width: 512 });
            let Ok(seen) = player_shop::read_window(window, context) else { return Ok(json!("failed")) };
            let unread: Vec<Value> = seen.unread.iter().map(|one| json!([one.part, one.code, one.facts, one.place])).collect();
            Ok(json!([seen.shop, unread]))
        }),
        "player_shop_place" => asked(given, |_, context| {
            Ok(match PlayerShopWindow.locate(context) {
                Ok(place) => json!([place.x, place.y]),
                Err(missing) => json!(missing.reason),
            })
        }),
        "player_shop_row" => asked(given, |pixels, context| {
            let over = given.get("over", |value| if value.is_null() { Some(None) } else { Some(Some(Array::of(value)?.pixels::<1>()?)) })?;
            let found = told(proof::whole_row(pixels.view(), over.as_ref().map(Mask::view), context))?;
            Ok(json!(found))
        }),
        "player_shop_title" => asked(given, |pixels, context| Ok(json!(told(proof::title(pixels.view(), context))?))),
        "player_shop_seller" => asked(given, |pixels, context| {
            let (seller, refused) = told(proof::seller(pixels.view(), context))?;
            let why = refused.map(|why| match why {
                Refused::Centring => "centring",
                Refused::Unmatched => "unmatched",
            });
            Ok(json!([seller, why]))
        }),
        "player_shop_button" => asked(given, |pixels, context| Ok(json!(proof::own_open(pixels.view(), context.browser)))),
        "player_shop_scrolled" => asked(given, |pixels, context| Ok(json!(told(proof::scrolled(pixels.view(), context))?))),
        "player_shop_price" => given.get("text", |text| Some(json!(proof::price_of(text.as_str()?)))),
        "shop_bar" => asked(given, |pixels, context| {
            let steps = shop_bar::steps(pixels.view(), context.browser).map(|(arrow, numbers, share)| json!([arrow, numbers, fraction(share)]));
            Ok(json!([told(shop_bar::place(pixels.view(), context))?, steps]))
        }),
        "shop_bar_limits" => asked(given, |pixels, context| {
            let values = if context.browser { 4 } else { 3 };
            let all: Vec<_> = pixels.view().rows().flatten().map(|colour| shop_bar::limits(*colour, context.browser)).collect();
            // as NumPy has them: by the ways, the lowest and the highest, the colours, and their values
            let side = |way: usize, high: bool| {
                let of = move |one: &[([f32; 4], [f32; 4]); 3]| one.get(way).map(|(low, highest)| if high { *highest } else { *low }).unwrap_or_default();
                all.iter().flat_map(move |one| of(one).into_iter().take(values)).collect::<Vec<f32>>()
            };
            let numbers: Vec<f32> = (0..3).flat_map(|way| [side(way, false), side(way, true)]).flatten().collect();
            Ok(Array::from_f32(vec![3, 2, all.len(), values], &numbers).written())
        }),
        _ => Err(format!("Rust has no function {function} for the book")),
    }
}

fn told<T>(found: Result<T, Fault>) -> Result<T, String> {
    found.map_err(|fault| format!("{fault:?}"))
}

/// Asks about the case's `pixels`, as the whole picture, with nothing remembered.
fn asked(given: &Arguments, ask: impl FnOnce(&Pixels, &Context) -> Result<Value, String>) -> Result<Value, String> {
    let pixels = given.pixels::<3>("pixels")?;
    let letters = if given.truth("windows")? { LetterSet::Windows } else { LetterSet::Crossover };
    ask(
        &pixels,
        &Context {
            browser: given.truth("browser")?,
            letters,
            whole: pixels.view(),
            start: None,
            kept: None,
            pointer: &Cell::new(None),
            refused: &Cell::new(None),
            shop: &Cell::default(),
        },
    )
}
