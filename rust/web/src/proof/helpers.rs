//! The helpers' sequences and the tables of maps and equipment (`tools/answers_helpers.py`): the same steps, and after each what can be asked.

use engine::{HelperKind, Now};
use helpers::covered::{self, Memory, Rule};
use helpers::{BUILT_IN, OwnRate, Page, Presence, RateTracker, RememberedShop, ShopSlots, Silence, Stretches, presence, rates, remembered, shop_window, whereabouts};
use picture::LetterSet;
use reader::tables::equipment::{self, Equipment, Scroll};
use reader::tables::{items, maps};
use serde_json::{Map, Value, json};
use types::protocol::{self, State};
use types::{Accepted, Data, Event, FromJson, GainLine, Json, Object, PlayerShopRow, Snapshot, ToJson, Values};

use super::arrays::{fraction, number};

/// What the function of this name gives in Rust, in the book's form.
pub fn answer(function: &str, arguments: &Map<String, Value>) -> Result<Value, String> {
    let known = |found: Option<Value>| found.ok_or_else(|| "an argument has another form than Rust knows".to_owned());
    match function {
        "helper_remembered" => known(remembered_shop(arguments)),
        "helper_slots" => known(slots(arguments)),
        "helper_presence" => known(there(arguments)),
        "helper_stretches" => known(stretches(arguments)),
        "helper_rate" => known(rate(arguments)),
        "helper_events" => events(arguments),
        "helper_covered" => known(covered_list(arguments)),
        "helper_constants" => Ok(constants()),
        name => known(whereabouts_or_table(name, arguments)).map_err(|why| format!("{name}: {why}")),
    }
}

/// The book's value as a plugin gets it.
fn json_of(value: &Value) -> Option<Json> {
    Some(match value {
        Value::Null => Json::Null,
        Value::Bool(truth) => Json::Bool(*truth),
        Value::Number(one) => one.as_i64().map_or_else(|| one.as_f64().map(Json::Fraction), |whole| Some(Json::Whole(whole)))?,
        Value::String(text) => Json::Text(text.clone()),
        Value::Array(all) => Json::List(all.iter().map(json_of).collect::<Option<_>>()?),
        Value::Object(fields) if fields.contains_key("f64") => Json::Fraction(number(value)?),
        Value::Object(fields) => {
            let mut object = Object::new();
            for (name, one) in fields {
                object.set(name.as_str(), json_of(one)?);
            }
            Json::Object(object)
        }
    })
}

/// The other way round.
fn book_of(json: &Json) -> Value {
    match json {
        Json::Null => Value::Null,
        Json::Bool(truth) => json!(truth),
        Json::Whole(whole) => json!(whole),
        Json::Fraction(number) => fraction(*number),
        Json::Text(text) => json!(text),
        Json::List(all) => all.iter().map(book_of).collect(),
        Json::Object(object) => Value::Object(object.iter().map(|(name, one)| (name.to_owned(), book_of(one))).collect()),
        Json::Huge(_) | Json::HalfLetter(_) => json!("not in this book"),
    }
}

fn list<'a>(arguments: &'a Map<String, Value>, name: &str) -> Option<&'a Vec<Value>> {
    arguments.get(name)?.as_array()
}

fn step(step: &Value) -> Option<(&str, &[Value])> {
    let (what, given) = step.as_array()?.split_first()?;
    Some((what.as_str()?, given))
}

fn optional(number: Option<f64>) -> Value {
    number.map_or(Value::Null, fraction)
}

/// Of each answer what differs from the one before. Follows `differences` in the tool.
#[derive(Default)]
struct Differences {
    before: Map<String, Value>,
    found: Vec<Value>,
}

impl Differences {
    fn add(&mut self, now: Value) -> Option<()> {
        let Value::Object(now) = now else { return None };
        let changed = now.iter().filter(|(name, one)| self.before.get(*name) != Some(*one));
        self.found.push(Value::Object(changed.map(|(name, one)| (name.clone(), one.clone())).collect()));
        self.before = now;
        Some(())
    }
}

/// Makes the states again from what changed. Follows `Held`.
struct Held<'a> {
    rows: &'a [Value],
    now: Vec<(&'a str, &'a Value)>,
}

impl<'a> Held<'a> {
    fn new(rows: &'a [Value]) -> Self {
        Self { rows, now: Vec::new() }
    }

    /// The numbers of the rows in a player's shop become the rows.
    fn value(&self, name: &str, value: &Value) -> Option<Json> {
        let mut value = value.clone();
        if name == "player_shop" && value.get("own_open").is_some() {
            for row in value.get_mut("rows")?.as_array_mut()? {
                if let Some(at) = row.as_u64() {
                    *row = self.rows.get(usize::try_from(at).ok()?)?.clone();
                }
            }
        }
        json_of(&value)
    }

    fn take(&mut self, what: &str, changed: &'a [Value]) -> Option<State> {
        if what == "anew" {
            self.now.clear();
        }
        for pair in changed {
            let pair = pair.as_array()?;
            let key = pair.first()?.as_str()?;
            let place = self.now.iter().position(|(own, _)| *own == key);
            match (pair.get(1), place) {
                (Some(one), Some(place)) => self.now.get_mut(place)?.1 = one,
                (Some(one), None) => self.now.push((key, one)),
                (None, Some(place)) => drop(self.now.remove(place)),
                (None, None) => {}
            }
        }
        let of = |key: &str| self.now.iter().find(|(own, _)| *own == key).map(|(_, one)| *one);
        let time = |key| of(key).and_then(number);
        let mut state = State::at(time("time")?);
        (state.picture_time, state.new_picture_time) = (time("picture"), time("new"));
        for (key, one) in &self.now {
            if let Some(name) = key.strip_prefix("v:") {
                let seen = of(&format!("r:{name}"))?;
                let read_at = seen.get(0).and_then(number).or(state.picture_time)?;
                state.values.0.push((name.to_owned(), protocol::Current { value: self.value(name, one)?, read_at, visible: seen.get(1)?.as_bool()? }));
            } else if let Some(name) = key.strip_prefix("a:") {
                let (x, y) = (one.get(0).and_then(number)?, one.get(1).and_then(number)?);
                let area = protocol::Area { x, y, width: 0.0, height: 0.0, reason: one.get(2)?.as_str()?.to_owned(), scale: one.get(3)?.as_i64()? };
                state.areas.0.push((name.to_owned(), area));
            }
        }
        Some(state)
    }
}

/// Python has the page as a text, also where it is the bar's position.
fn page(page: Option<Page>) -> Value {
    json!(page.map(|page| page.to_string()))
}

fn remembered_shop(arguments: &Map<String, Value>) -> Option<Value> {
    let given = list(arguments, "rows")?;
    let rows: Vec<PlayerShopRow> = given.iter().map(|row| PlayerShopRow::from_json(&json_of(row)?)).collect::<Option<_>>()?;
    let (mut shop, mut held, mut told) = (RememberedShop::new(), Held::new(given), Differences::default());
    for (what, given) in list(arguments, "steps")?.iter().map(step).collect::<Option<Vec<_>>>()? {
        let mut looked = None;
        if what == "forget" {
            shop.forget();
        } else {
            let state = held.take(what, given)?;
            looked = state.looked_at("player_shop");
            shop.follow(&state);
        }
        let mut now = json!({"places": shop.rows.len(), "page": page(shop.page), "pages": shop.pages(), "under": shop.under_mouse, "moved": shop.moved_from});
        for (at, one) in shop.rows.iter().enumerate() {
            let row = one.entry.as_ref().map(|entry| {
                let read_at = if one.read_at == looked { json!("now") } else { optional(one.read_at) };
                json!([place_of(&rows, entry), read_at, optional(one.covered_since), one.left, one.by_bar, one.remembered()])
            });
            now.as_object_mut()?.insert(at.to_string(), row.unwrap_or(Value::Null));
        }
        told.add(now)?;
    }
    Some(Value::Array(told.found))
}

/// Two rows are equal wherever they stand, so the place is compared besides, as Python does it for the rows as they were sent.
fn place_of(rows: &[PlayerShopRow], entry: &PlayerShopRow) -> Option<usize> {
    rows.iter().position(|row| row == entry && row.place == entry.place)
}

fn slots(arguments: &Map<String, Value>) -> Option<Value> {
    let (mut slots, mut held, mut told) = (ShopSlots::new(), Held::new(list(arguments, "rows")?), Differences::default());
    for (what, given) in list(arguments, "steps")?.iter().map(step).collect::<Option<Vec<_>>>()? {
        match what {
            "forget" => slots.forget(),
            "take" => slots.take(&shop_window::read_shop(&held.value("player_shop", given.first()?)?)?),
            _ => slots.follow(&held.take(what, given)?),
        }
        let rows: Vec<String> = (0..shop_window::ROWS).map(|row| slots.text(row)).collect();
        told.add(json!({"number": slots.number, "pages": slots.pages, "page": page(slots.page), "read": slots.read, "length": slots.length, "text": slots.page_text(),
                        "rows": rows.join(" ")}))?;
    }
    Some(Value::Array(told.found))
}

fn there(arguments: &Map<String, Value>) -> Option<Value> {
    let time = |name| arguments.get(name).and_then(number);
    let (mut there, mut held, mut told) = (
        time("away_after").map_or_else(|| Some(Presence::new(time("time")?)), |away_after| Some(Presence::after(time("time")?, away_after)))?,
        Held::new(&[]),
        Differences::default(),
    );
    for (what, given) in list(arguments, "steps")?.iter().map(step).collect::<Option<Vec<_>>>()? {
        let ended = match what {
            "event" => {
                let Json::Object(data) = json_of(given.get(2)?)? else { return None };
                there.hear(&protocol::Event { kind: given.first()?.as_str()?.to_owned(), stint: 1, time: number(given.get(1)?)?, sequence: 1, data })
            }
            "sign" => there.sign(number(given.first()?)?, String::leak(given.get(1)?.as_str()?.to_owned())),
            _ => there.see(&held.take(what, given)?),
        };
        let silence = ended.map(|Silence { start, end, sign, away }| json!([fraction(start), fraction(end), sign, away]));
        told.add(json!({"silence": silence, "away": optional(there.away_since())}))?;
    }
    Some(Value::Array(told.found))
}

/// A step that only `Stretches` has. None for another one.
fn stretch(left_out: &mut Stretches, what: &str, given: &[Value]) -> Option<Value> {
    let time = |at: usize| given.get(at).and_then(number);
    let reason = || given.first()?.as_str();
    match what {
        "add" | "leave_out" => left_out.add(time(0)?, time(1)?),
        "begin" => left_out.begin(reason()?, time(1)?),
        "end" => left_out.end(reason()?, time(1)?),
        "cancel" => left_out.cancel(reason()?),
        "forget" => left_out.forget(time(0)?),
        "begun" => return Some(optional(left_out.begun(reason()?))),
        "goes_on" => return Some(json!(left_out.goes_on(reason()?))),
        "seconds" => return Some(fraction(left_out.seconds(time(0)?, time(1)?))),
        _ => return None,
    }
    Some(Value::Null)
}

fn stretches(arguments: &Map<String, Value>) -> Option<Value> {
    let (mut left_out, mut found) = (Stretches::default(), Vec::new());
    for (what, given) in list(arguments, "steps")?.iter().map(step).collect::<Option<Vec<_>>>()? {
        found.push(stretch(&mut left_out, what, given)?);
        let all = left_out.all().into_iter().map(|(start, end)| json!([fraction(start), fraction(end)]));
        found.push(std::iter::once(optional(left_out.since())).chain(all).collect());
    }
    Some(Value::Array(found))
}

fn rate(arguments: &Map<String, Value>) -> Option<Value> {
    let window = arguments.get("window").and_then(number);
    let own = arguments.get("own")?.as_bool()?;
    let (mut its, mut rate, mut left_out, mut found) =
        (window.map_or_else(OwnRate::default, OwnRate::new), window.map_or_else(RateTracker::default, RateTracker::new), Stretches::default(), Vec::new());
    for (what, given) in list(arguments, "steps")?.iter().map(step).collect::<Option<Vec<_>>>()? {
        let time = |at: usize| given.get(at).and_then(number);
        found.push(match what {
            "add" if own => {
                its.add(time(0)?, time(1)?);
                Value::Null
            }
            "add" => {
                rate.add(time(0)?, time(1)?, &left_out); // the stretches belong to somebody else, so none is forgotten
                Value::Null
            }
            "skip" => {
                its.skip(time(0)?, time(1)?);
                Value::Null
            }
            "per_hour" if own => optional(its.per_hour(time(0)?)),
            "per_hour" => optional(rate.per_hour(time(0)?, &left_out)),
            _ => stretch(&mut left_out, what, given)?,
        });
    }
    Some(Value::Array(found))
}

/// The kinds of events that the helpers hear, and the names in them.
const KINDS: [&str; 5] = ["value_changed", "stint_started", "identity_check_started", "identity_check_ended", "exp_progress"];
const SAID: [&str; 12] = ["old", "new", "first", "across_gap", "outcome", "amount", "estimated", "reason", "gained", "lost", "net", "count"];
const HEARD: [&str; 4] = ["level", "exp", "exp_percent", "hp"];

fn fixed(among: &[&'static str], name: &str) -> Result<&'static str, String> {
    among.iter().copied().find(|own| *own == name).ok_or_else(|| format!("Rust has no name {name} for the helpers"))
}

fn data_of(said: &Value) -> Result<Data, String> {
    Ok(match said {
        Value::Null => Data::Nothing,
        Value::Bool(truth) => Data::Truth(*truth),
        Value::String(text) => Data::Text(text.clone()),
        Value::Object(values) if !values.contains_key("f64") => {
            let value = |name: &str, one: &Value| match name {
                "exp_percent" => number(one).map(types::Value::Fraction),
                _ => one.as_i64().map(types::Value::Whole),
            };
            Data::Values(Values(values.iter().map(|(name, one)| Ok((fixed(&HEARD, name)?, value(name, one)))).collect::<Result<_, String>>()?))
        }
        said => said.as_i64().map(Data::Whole).or_else(|| number(said).map(Data::Fraction)).ok_or("an event says something of another form")?,
    })
}

fn event_of(told: &Value) -> Result<Event, String> {
    let form = "an event of another form";
    let kind = fixed(&KINDS, told.get(0).and_then(Value::as_str).ok_or(form)?)?;
    let said = told.get(2).and_then(Value::as_object).ok_or(form)?;
    let data = said.iter().map(|(name, one)| Ok((fixed(&SAID, name)?, data_of(one)?))).collect::<Result<_, String>>()?;
    Ok(Event { kind, stint: 1, time: told.get(1).and_then(number).ok_or(form)?, sequence: 1, data, frequent: false })
}

fn accepted(name: &str, told: &Value) -> Option<Accepted> {
    let value = told.get(0)?;
    let value = match name {
        "hp" => value.as_i64().map(types::Value::Whole),
        _ => Some(types::Value::Gains(value.as_array()?.iter().map(line).collect::<Option<_>>()?)),
    };
    Some(Accepted { value, read_at: number(told.get(1)?)?, visible: told.get(2)?.as_bool()? })
}

/// A line of the messages, or null where none was read.
fn line(told: &Value) -> Option<Option<GainLine>> {
    let Some(fields) = told.as_array() else { return Some(None) };
    let names = ["kind", "amount", "item", "category", "strength", "drawn"];
    let mut object = Object::new();
    for (name, one) in names.into_iter().zip(fields) {
        object.set(name, json_of(one)?);
    }
    GainLine::from_json(&Json::Object(object)).map(Some)
}

/// What a helper of the engine makes of each observation.
fn events(arguments: &Map<String, Value>) -> Result<Value, String> {
    let form = "a step has another form than Rust knows";
    let word = |name: &str| arguments.get(name).and_then(Value::as_str);
    let kind = BUILT_IN.iter().find(|kind| Some(kind.name) == word("helper")).ok_or("Rust has no such helper")?;
    let letters = if word("letters") == Some("windows") { LetterSet::Windows } else { LetterSet::Crossover };
    let (mut helper, mut found) = ((kind.make)(), Vec::new());
    for step in list(arguments, "steps").ok_or(form)? {
        let events = step.get(0).and_then(Value::as_array).ok_or(form)?.iter().map(event_of).collect::<Result<Vec<_>, _>>()?;
        let mut state = Snapshot::default();
        for (name, told) in step.get(1).and_then(Value::as_object).ok_or(form)? {
            state.0.push((fixed(&["hp", "gain_lines"], name)?, accepted(name, told).ok_or(form)?));
        }
        let mut made = Vec::new();
        let mut emit = |kind: &'static str, said: engine::Said| {
            let said = said.iter().map(|(name, one)| ((*name).to_owned(), book_of(&one.to_json()))).collect();
            made.push(json!([kind, Value::Object(said)]));
        };
        helper.on_observation(&Now { events: &events, state: &state, letters, browser: false }, &mut emit)?;
        found.push(Value::Array(made));
    }
    Ok(Value::Array(found))
}

/// An entry is a list of fields. With "known", one that is null is unknown, and is filled from the memory.
fn covered_list(arguments: &Map<String, Value>) -> Option<Value> {
    type Entry = Vec<Json>;
    let entry =
        |told: &Value| -> Option<Option<Entry>> { told.as_array().map(|fields| fields.iter().map(json_of).collect::<Option<Entry>>()).map_or(Some(None), |entry| entry.map(Some)) };
    let key = |told: &Value| -> Option<Vec<Option<Json>>> { told.as_array()?.iter().map(|one| Some(json_of(one).filter(|one| !one.is_null()))).collect() };
    let memory = match arguments.get("memory")? {
        Value::Null => None,
        told => {
            let places = told.get(1)?.as_array()?.iter();
            let places = places.map(|one| Some(covered::Place { entry: entry(one.get(0)?)?, place: json_of(one.get(1)?)?, read_at: number(one.get(2)?)? }));
            Some(Memory { key: key(told.get(0)?)?, places: places.collect::<Option<_>>()? })
        }
    };
    let picture = list(arguments, "picture")?.iter().map(|one| Some((entry(one.get(0)?)?, json_of(one.get(1)?)?))).collect::<Option<Vec<_>>>()?;
    let shifts = match arguments.get("shifts")? {
        Value::Null => None,
        told => Some(told.as_array()?.iter().map(|one| isize::try_from(one.as_i64()?).ok()).collect::<Option<Vec<_>>>()?),
    };
    let equal = |now: &Entry, then: &Entry| now == then;
    let known = |now: &Entry, then: &Entry| now.iter().zip(then).all(|(now, then)| now.is_null() || then.is_null() || now == then);
    let filled = |now: &Entry, then: &Entry| {
        let whole: Entry = now.iter().zip(then).map(|(now, then)| if now.is_null() { then } else { now }.clone()).collect();
        (whole != *now).then_some(whole)
    };
    let by_fields = arguments.get("same")?.as_str()? == "known";
    let rule = Rule {
        same: if by_fields { &known } else { &equal },
        complete: if by_fields { &filled } else { &|_, _| None },
        shifts: shifts.as_deref(),
        unknown_differs: arguments.get("unknown_differs")?.as_bool()?,
    };
    let (key, read_at) = (key(arguments.get("key")?)?, number(arguments.get("read_at")?)?);
    let still = covered::unmoved(memory.as_ref(), &key, &picture, &rule);
    let (taken, kept) = covered::remember(memory.as_ref(), &key, &picture, read_at, &rule);
    let said = |entry: &Option<Entry>| entry.as_ref().map_or(Value::Null, |fields| fields.iter().map(book_of).collect());
    let key: Value = taken.key.iter().map(|one| one.as_ref().map_or(Value::Null, book_of)).collect();
    let places: Vec<Value> = taken.places.iter().map(|one| json!([said(&one.entry), book_of(&one.place), fraction(one.read_at)])).collect();
    let kept: Vec<Value> = kept.iter().map(|one| json!([said(&one.entry), book_of(&one.place), fraction(one.read_at), one.remembered])).collect();
    Some(json!([still, key, places, kept]))
}

fn constants() -> Value {
    let (x, y, width, height) = shop_window::ROW_PLACE;
    let hovered = shop_window::hovered_points((100, 200, 0, 0)).map(|(x, y)| json!([x, y]));
    let built_in = |kind: &HelperKind| json!([kind.name, kind.requires, kind.produces.iter().map(|(name, often)| json!([name, often])).collect::<Value>()]);
    json!({
        "rows": shop_window::ROWS, "pitch": fraction(shop_window::PITCH), "row_place": [fraction(x), fraction(y), fraction(width), fraction(height)],
        "scroll_end": shop_window::SCROLL_END, "hovered": hovered, "gone": fraction(remembered::GONE), "trusted": fraction(remembered::TRUSTED),
        "away_after": fraction(presence::AWAY_AFTER), "gap": fraction(presence::GAP), "shortest": fraction(rates::SHORTEST),
        "built_in": BUILT_IN.iter().map(built_in).collect::<Value>(),
    })
}

fn map_told(map: &maps::Map) -> Value {
    json!([map.id, map.name, map.street, map.region, map.town])
}

fn equipment_told(one: &Equipment) -> Value {
    json!([one.id, one.name, one.gender, one.slots, one.stats, one.kind()])
}

fn scroll_told(one: &Scroll) -> Value {
    json!([one.name, one.kind, one.tier, fraction(one.success), fraction(one.destroy), one.adds])
}

/// None for a function that Rust does not know, or an argument of another form.
fn whereabouts_or_table(function: &str, arguments: &Map<String, Value>) -> Option<Value> {
    let text = |name: &str| arguments.get(name).and_then(Value::as_str);
    let whole = |name: &str| arguments.get(name).and_then(Value::as_u64).and_then(|whole| u32::try_from(whole).ok());
    Some(match function {
        "helper_said" => json!(whereabouts::said(text("server"), arguments.get("channel").and_then(Value::as_i64), text("world"))),
        "table_maps" => maps::table().iter().map(map_told).collect(),
        "table_map" => json!([maps::by_id(whole("id")?).map(map_told), maps::osms_url(whole("id")?)]),
        "table_titled" => maps::titled(text("street")?, text("name")?).map(|map| json!(map.id)).collect(),
        "table_equipment" => equipment::every().iter().map(equipment_told).collect(),
        "table_equipment_of" => equipment::of(text("name")?, text("gender"), whole("kind")).map(|one| json!(one.id)).collect(),
        "table_equipment_by_id" => json!(equipment::by_id(whole("id")?).map(equipment_told)),
        "table_equipment_named" => json!(equipment::named(text("text")?)),
        "table_scrolls_for" => equipment::scrolls_for(whole("kind")?).iter().map(scroll_told).collect(),
        "table_kind_of_type" => json!(equipment::kind_of_type(text("type"))),
        "table_stat_names" => json!(equipment::stat_names()),
        "table_shared" => {
            let mut names: Vec<&str> = items::table().iter().map(|item| item.name).collect();
            names.sort_unstable();
            names.dedup();
            let shown = names.iter().filter_map(|name| Some(json!([name, equipment::shared(name)?.text()])));
            json!([names.len(), shown.collect::<Value>()])
        }
        "table_same_builds" => {
            let pairs = equipment::every().iter().flat_map(|one| equipment::every().iter().map(move |other| (one, other)));
            pairs.filter(|(one, other)| one.id < other.id && one.same_build(other)).map(|(one, other)| json!([one.id, other.id])).collect()
        }
        _ => return None,
    })
}
