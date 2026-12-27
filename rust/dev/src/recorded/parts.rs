//! The book's part `parts`: pictures that a browser sends as differences.

use std::sync::Arc;

use frames::parts::{Head, Held, Refused, numbered, pixels_of};
use types::{Json, Object, Place};

use super::{bytes, get, hexadecimal, list, pixels, text, told_pixels, whole};

fn pair(pair: (usize, usize)) -> Json {
    vec![pair.0 as i64, pair.1 as i64].into()
}

fn places_of(given: &Json) -> Result<Option<Vec<(&'static str, Place)>>, String> {
    let place = |(name, place): (&str, &Json)| match place.list().unwrap_or_default() {
        [Json::Whole(left), Json::Whole(top), Json::Whole(width), Json::Whole(height)] => {
            Ok((&*String::leak(name.to_owned()), (*left, *top, *width, *height))) // the panels' names are fixed in the program, and here the book's are
        }
        _ => Err("a place has another form".to_owned()),
    };
    given.object().map(|places| places.iter().map(place).collect()).transpose()
}

fn told_places(places: Option<&[(&'static str, Place)]>) -> Json {
    let place = |(name, (left, top, width, height)): &(&'static str, Place)| (*name, Json::from(vec![*left, *top, *width, *height]));
    places.map(|places| Json::from(places.iter().map(place).collect::<Object>())).into()
}

fn told_head(head: &Head) -> Object {
    let told = Object::new().with("picture", head.picture as i64).with("on", head.on.map(i64::from)).with("start", head.start.map(pair));
    let places = head.places.map(|places| i64::try_from(places).map_or_else(|_| Json::Huge(places.to_string()), Json::Whole));
    told.with("exact", head.exact).with("places", places).with("strip", head.strip as i64)
}

/// What a step gives, added to `said` as far as it comes.
fn done(held: &mut Held, step: &Json, said: &mut Object) -> Result<Result<(), Refused>, String> {
    match text(step, "do")? {
        "full" => held.full(Arc::new(pixels(get(step, "pixels"))?)),
        "empty" => held.empty(),
        "numbered" => match numbered(&bytes(text(step, "message")?)?) {
            Ok((picture, rest)) => said.update(Object::new().with("picture", picture as i64).with("rest", hexadecimal(rest))),
            Err(why) => return Ok(Err(why)),
        },
        "decode" => match pixels_of(&bytes(text(step, "png")?)?, whole(step, "width")?, whole(step, "height")?) {
            Ok(pixels) => said.set("pixels", told_pixels(&pixels)),
            Err(why) => return Ok(Err(why)),
        },
        "take" => {
            let message = bytes(text(step, "message")?)?;
            let (head, png, strip) = match Head::read(&message) {
                Ok(read) => read,
                Err(why) => return Ok(Err(why)),
            };
            said.update(Object::new().with("head", told_head(&head)).with("strip", hexadecimal(strip)));
            let (places, scale) = (places_of(get(step, "places"))?, get(step, "scale").whole().map(|scale| scale as usize));
            match held.take(&head, png, places.as_deref(), scale) {
                Ok((shown, how)) => {
                    let how = Object::new().with("start", how.start.map(pair)).with("exact", how.exact).with("places", told_places(how.places.as_deref()));
                    said.set("pixels", told_pixels(&shown));
                    said.update(how);
                }
                Err(why) => return Ok(Err(why)),
            }
        }
        other => return Err(format!("nobody knows the step {other}")),
    }
    Ok(Ok(()))
}

pub fn answer(given: &Json) -> Result<Json, String> {
    let mut held = Held::default();
    let step = |step: &Json| {
        let mut said = Object::new();
        if let Err(why) = done(&mut held, step, &mut said)? {
            said.set("refused", why.to_string());
        }
        Ok(said.with("held", held.pixels().map(|pixels| told_pixels(pixels))).into())
    };
    list(given, "steps")?.iter().map(step).collect()
}
