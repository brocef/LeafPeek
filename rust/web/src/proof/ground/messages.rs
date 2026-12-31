//! The host's messages to a plugin, made from the book's cases with the types that the engine and the host use.

use types::protocol::{Hello, send};
use types::{Accepted, Data, Event, Fact, Json, Object, ReadArea, Snapshot, UnreadPart, Value, Values};

/// The engine's own names are fixed in the program; a case's are kept for good, which only this comparison does.
fn name(text: &str) -> &'static str {
    text.to_owned().leak()
}

fn value(json: &Json) -> Option<Value> {
    json.whole().map(Value::Whole).or_else(|| json.text().map(|text| Value::Text(text.to_owned())))
}

fn data(json: &Json) -> Option<Data> {
    Some(match json {
        Json::Null => Data::Nothing,
        Json::Bool(truth) => Data::Truth(*truth),
        Json::Whole(number) => Data::Whole(*number),
        Json::Fraction(number) => Data::Fraction(*number),
        Json::Text(text) => Data::Text(text.clone()),
        Json::List(numbers) => Data::Numbers(numbers.iter().map(Json::whole).collect::<Option<_>>()?),
        // The engine has neither.
        Json::Huge(_) | Json::HalfLetter(_) => return None,
        Json::Object(object) => match object.iter().map(|(own, count)| Some((name(own), count.whole()?))).collect() {
            Some(counts) => Data::Counts(counts),
            None => Data::Values(Values(object.iter().map(|(own, one)| (name(own), value(one))).collect())),
        },
    })
}

fn event(json: &Json) -> Option<Event> {
    Some(Event {
        kind: name(json.get("kind")?.text()?),
        stint: json.get("stint")?.whole()?,
        time: json.get("time")?.number()?,
        sequence: json.get("sequence")?.whole()?,
        data: json.get("data")?.object()?.iter().map(|(own, one)| Some((name(own), data(one)?))).collect::<Option<_>>()?,
        frequent: json.get("frequent").and_then(Json::truth).unwrap_or_default(),
    })
}

fn whole<const COUNT: usize>(json: &Json) -> Option<[i64; COUNT]> {
    json.list()?.iter().map(Json::whole).collect::<Option<Vec<_>>>()?.try_into().ok()
}

fn area(json: &Json) -> Option<ReadArea> {
    let list = json.list()?;
    let [x, y, width, height] = whole(&Json::List(list.get(..4)?.to_vec()))?;
    let or = |at: usize, otherwise| list.get(at).and_then(Json::whole).unwrap_or(otherwise);
    Some(ReadArea { x, y, width, height, reason: name(list.get(4)?.text()?), scale: or(5, 1), down: or(6, 0), across: or(7, 0), browser: false, exact: true })
}

fn unread(json: &Json) -> Option<UnreadPart> {
    let text = |own| json.get(own).and_then(Json::text).map(name);
    let fact = |pair: &Json| {
        let [own, fact] = pair.list()? else { return None };
        Some((name(own.text()?), fact.whole().map(Fact::Whole).or_else(|| fact.text().map(|word| Fact::Word(name(word))))?))
    };
    let facts = json.get("facts")?.list()?.iter().map(fact).collect::<Option<_>>()?;
    let place = json.get("place").and_then(whole).map(|[x, y, width, height]| (x, y, width, height));
    Some(UnreadPart { reader: text("reader")?, part: text("part")?, code: text("code")?, facts, place })
}

fn state(given: &Json) -> Option<Json> {
    let number = |own| given.get(own).and_then(Json::number);
    let accepted = |(own, one): (&str, &Json)| {
        let [found, read_at, visible] = one.list()? else { return None };
        Some((name(own), Accepted { value: value(found), read_at: read_at.number()?, visible: visible.truth()? }))
    };
    let values = Snapshot(given.get("values")?.object()?.iter().map(accepted).collect::<Option<_>>()?);
    let areas = given.get("areas")?.object()?.iter().map(|(own, one)| Some((name(own), area(one)?))).collect::<Option<Vec<_>>>()?;
    let unread = given.get("unread")?.list()?.iter().map(unread).collect::<Option<Vec<_>>>()?;
    let told = send::State {
        time: number("time")?,
        picture_time: number("picture_time"),
        new_picture_time: number("new_picture_time"),
        values: &values,
        areas: &areas,
        scale: given.get("scale")?.whole()?,
        text_size: number("text_size")?,
        unread: &unread,
    };
    Some(send::state(&told, &send::Everything))
}

fn made(given: &Json) -> Option<Json> {
    let text = |own| given.get(own).and_then(Json::text);
    let settings = || given.get("settings").and_then(Json::object).cloned().unwrap_or_else(Object::new);
    let owned = |own| text(own).map(str::to_owned);
    Some(match text("kind")? {
        "hello" => send::hello(&Hello {
            leafpeek: owned("leafpeek"),
            data_folder: owned("data_folder")?,
            settings: settings(),
            tasks_folder: owned("tasks_folder"),
            pictures_from: owned("pictures_from"),
            development: false,
        }),
        "click" => send::click(text("id")?),
        "input" => send::input(text("id")?, text("text")?),
        "page" => send::page(text("id")?, given.get("offset")?.whole()?),
        "handed" => send::handed(given.get("data")?.clone()),
        "settings" => send::settings(settings()),
        "goodbye" => send::goodbye(),
        "event" => send::event(&event(given.get("event")?)?),
        "state" => state(given)?,
        _ => return None,
    })
}

pub fn message(given: &Json) -> Result<Json, String> {
    made(given).ok_or_else(|| "the message cannot be made of the book's case".to_owned())
}
