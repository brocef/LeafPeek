//! LeafPeek's look: what is written from a look.json, and every value by its name; and what the package `python` says of each letter.

use look::source::{check, css_text, mark_text, parse, tables_text, with_tables};
use look::{Colour, Corners, Face, Named, Step, Tone, Weight, weight_name};
use python::sha256;

use super::{Json, Object, list, numbers, text, whole};

pub fn file(given: &Json) -> Result<Json, String> {
    let write = |content: &str| -> Result<Object, String> {
        let data = parse(content)?;
        check(&data)?;
        Ok(Object::new().with("css", css_text(&data)?).with("mark", mark_text(&data)?).with("tables", tables_text(&data)?))
    };
    Ok(write(text(given, "content")?).unwrap_or_else(|wrong| Object::new().with("wrong", wrong)).into())
}

pub fn tables(given: &Json) -> Result<Json, String> {
    Ok(with_tables(text(given, "document")?, text(given, "tables")?).unwrap_or_else(|wrong| format!("wrong: {wrong}")).into())
}

fn colour(it: Colour) -> Json {
    Json::List(vec![it.hex.into(), i64::from(it.red).into(), i64::from(it.green).into(), i64::from(it.blue).into(), it.opacity.into()])
}

fn weight(it: u16) -> Json {
    match weight_name(it) {
        Weight::Regular => "regular",
        Weight::Medium => "medium",
        Weight::Semibold => "semibold",
        Weight::Bold => "bold",
    }
    .into()
}

/// The rows in the order of their names, which stand first in each.
fn by_name(mut rows: Vec<Vec<Json>>) -> Json {
    rows.sort_by(|one, other| one.first().and_then(Json::text).cmp(&other.first().and_then(Json::text)));
    rows.into_iter().map(Json::List).collect()
}

pub fn values() -> Json {
    let tone = |it: &Tone| {
        let look = it.look();
        let chips = (1..=3).filter_map(|strength| it.chip(strength)).map(|chip| Json::List(vec![colour(chip.fill), colour(chip.text)]));
        vec![it.name().into(), colour(look.colour), chips.collect(), look.mark.into(), look.price_mark.into(), look.shows_age.into()]
    };
    let step = |it: &Step| {
        let look = it.look();
        vec![it.name().into(), look.size.into(), look.line.into(), i64::from(look.weight).into(), look.face.name().into(), weight(look.weight)]
    };
    let face = |it: &Face| vec![it.name().into(), it.look().web.into(), it.look().mac.into(), it.look().windows.into()];
    Json::List(vec![
        by_name(Named::ALL.iter().map(|it| vec![it.name().into(), colour(it.look())]).collect()),
        by_name(Tone::ALL.iter().map(tone).collect()),
        by_name(Step::ALL.iter().map(step).collect()),
        by_name(Face::ALL.iter().map(face).collect()),
        by_name(Corners::ALL.iter().map(|it| vec![it.name().into(), it.look().large.into(), it.look().small.into()]).collect()),
        [look::BORDER, look::OUTLINE_1, look::OUTLINE_2, look::HIT_TARGET, look::DIMMED].into_iter().map(Json::from).collect(),
        [1, 499, 500, 599, 600, 650, 699, 700, 900].into_iter().map(weight).collect(),
    ])
}

pub fn letters(given: &Json) -> Result<Json, String> {
    let code = |name: &str| given.get(name).and_then(Json::whole).and_then(|code| u32::try_from(code).ok()).ok_or("no code of a letter");
    let letters: Vec<char> = (code("first")?..=code("last")?).filter_map(char::from_u32).collect();
    let truth = |said: bool| if said { "True" } else { "False" }.to_string();
    let said = |ask: &dyn Fn(char) -> String| Json::from(sha256::of(letters.iter().map(|&letter| ask(letter)).collect::<Vec<_>>().join("\n").as_bytes()));
    Ok(Json::List(vec![
        said(&|one| truth(python::is_shown(one))),
        said(&|one| truth(python::is_alphanumeric(one))),
        said(&|one| truth(python::is_digit(one))),
        said(&|one| truth(python::is_space(one))),
        said(&|one| python::lower(one).to_string()),
        said(&|one| python::case_folded(&one.to_string())),
        said(&|one| python::apart(&one.to_string())),
        said(&|one| python::together(&one.to_string())),
    ]))
}

pub fn of_a_text(given: &Json) -> Result<Json, String> {
    let its = text(given, "text")?;
    let words = python::words(its).map(Json::from).collect();
    Ok(Json::List(vec![
        python::apart(its).into(),
        python::together(its).into(),
        python::case_folded(its).into(),
        words,
        whole(python::count(its)),
        python::start(its, 3).into(),
        python::json::repr_text(its).into(),
    ]))
}

/// Each number is a whole one times a power of two.
pub fn fractions(given: &Json) -> Result<Json, String> {
    let of = |pair: &Json| {
        let [whole, power] = numbers(Some(pair)).ok_or("no number and power")?;
        // In two steps, since the smallest powers of two are no whole powers of their own accuracy.
        let (first, second) = (power.max(-1000.0), (power + 1000.0).min(0.0));
        Ok(Json::from(python::json::repr_number(whole * first.exp2() * second.exp2())))
    };
    list(given, "powers").iter().map(of).collect::<Result<Vec<Json>, String>>().map(Json::List)
}
