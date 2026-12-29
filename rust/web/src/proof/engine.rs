//! The parts of the engine that remember something (`tools/answers_engine.py`): after each step what they say.

use std::borrow::Cow;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

use engine::asking::{AT_MOST, EVERY, STRIP_EVERY, Taken, UNDER, Wanted, Wishes};
use engine::before_play::BeforePlay;
use engine::observation::reason_named;
use engine::reading_status::PictureRate;
use engine::state::{Beside, GameState};
use engine::whereabouts::{InPlay, Shows, Whereabouts, bright};
use engine::{Data, Event, GameWindow, Look, Observation, Picture, Snapshot, Values};
use picture::Pixels;
use reader::analysis::{ALL, Parts};
use reader::display_mode::DisplayModeCount;
use reader::exp_need::{self, Relation};
use reader::level_and_exp::LevelAndExp;
use reader::panels::{GroupCheck, Panel};
use reader::status_bar::StatusBar;
use reader::world_channel::{self, Screen};
use serde_json::{Map, Value, json};
use system::{Rect, Size};
use types::rules::Resolved;
use types::{ChannelWindow, FromJson, Json, Place, ReadArea, Reading};

use super::arrays::{fraction, number};
use super::engine_learning as learning;

/// What the function of this name gives in Rust, in the book's form.
pub fn answer(function: &str, arguments: &Map<String, Value>) -> Result<Value, String> {
    let steps = || arguments.get("steps").and_then(Value::as_array).map(Vec::as_slice);
    let found = match function {
        "engine_state" => steps().and_then(|steps| state(arguments.get("panels")?.as_str()?, steps)),
        "engine_group" => group(arguments),
        "engine_need" => need(arguments),
        "engine_whereabouts" => steps().and_then(|steps| whereabouts(arguments.get("twice")?.as_bool()?, steps)),
        "engine_before_play" => steps().and_then(before_play),
        "engine_asking" => steps().and_then(asking),
        "engine_rate" => steps().and_then(rate),
        "engine_display" => steps().and_then(display),
        "engine_bright" => play_shows(arguments),
        "engine_learner" => learning::learner(arguments),
        "engine_learned" => learning::learned(arguments),
        "engine_pointing" => learning::pointing(arguments),
        "engine_samples" => learning::samples(arguments),
        _ => return Err(format!("Rust has no function {function} for the book")),
    };
    found.ok_or_else(|| "a step has another form than Rust knows".to_owned())
}

// What the book has

/// A text that lives as long as the program: the engine has its own words only as such. Each one once.
pub fn word(text: &str) -> &'static str {
    use std::sync::{LazyLock, Mutex, PoisonError};
    static WORDS: LazyLock<Mutex<BTreeSet<&'static str>>> = LazyLock::new(Mutex::default);
    let mut words = WORDS.lock().unwrap_or_else(PoisonError::into_inner);
    match words.get(text) {
        Some(known) => known,
        None => {
            let new: &'static str = Box::leak(text.to_owned().into_boxed_str());
            words.insert(new);
            new
        }
    }
}

/// As LeafPeek's own JSON, a number with a fraction as that number.
pub fn plain(told: &Value) -> Option<Json> {
    if let Value::Object(fields) = told {
        if fields.contains_key("f64") {
            return number(told).map(Json::Fraction);
        }
        return fields.iter().map(|(name, value)| Some((name.as_str(), plain(value)?))).collect::<Option<_>>().map(Json::Object);
    }
    Some(match told {
        Value::Null | Value::Object(_) => Json::Null,
        Value::Bool(truth) => Json::Bool(*truth),
        Value::Number(whole) => Json::Whole(whole.as_i64()?),
        Value::String(text) => Json::Text(text.clone()),
        Value::Array(all) => all.iter().map(plain).collect::<Option<_>>()?,
    })
}

pub fn read<T: FromJson>(told: &Value) -> Option<T> {
    T::from_json(&plain(told)?)
}

/// A reading's value: numbers and texts as they are, and every other kind under its name.
pub fn value(told: &Value) -> Option<types::Value> {
    Some(match told {
        Value::Number(whole) => types::Value::Whole(whole.as_i64()?),
        Value::String(text) => types::Value::Text(text.clone()),
        Value::Object(fields) => {
            let (kind, told) = fields.iter().next()?;
            match kind.as_str() {
                "f64" => types::Value::Fraction(number(&Value::Object(fields.clone()))?),
                "Places" => types::Value::Places(read(told)?),
                "ChannelWindow" => types::Value::ChannelWindow(channel_window(told.get("server")?, told.get("channel")?)?),
                "Descriptions" => types::Value::Descriptions(read(told)?),
                "EquipmentNumbers" => types::Value::EquipmentNumbers(read(told)?),
                "Gains" => types::Value::Gains(read(told)?),
                "Inventory" => types::Value::Inventory(read(told)?),
                "Map" => types::Value::Map(read(told)?),
                "MapTitle" => types::Value::MapTitle(read(told)?),
                "PlayerShop" => types::Value::PlayerShop(FromJson::from_json(&super::newer::with_button(&plain(told)?))?),
                "Shop" => types::Value::Shop(read(told)?),
                _ => return None,
            }
        }
        _ => return None,
    })
}

fn channel_window(server: &Value, channel: &Value) -> Option<ChannelWindow> {
    Some(ChannelWindow { server: word(server.as_str()?).into(), channel: channel.as_i64()? })
}

/// A reading: its value and its reason.
pub fn reading(told: &Value) -> Option<Reading> {
    let (its, reason) = (told.get(0)?, told.get(1)?.as_str()?);
    if its.is_null() { Some(Reading::none(word(reason))) } else { value(its).map(Reading::of) }
}

fn wholes<const N: usize>(told: &Value) -> Option<[i64; N]> {
    told.as_array()?.iter().map(Value::as_i64).collect::<Option<Vec<_>>>()?.try_into().ok()
}

fn place(told: &Value) -> Option<Place> {
    let [x, y, width, height] = wholes(told)?;
    Some((x, y, width, height))
}

/// `Some(None)` for null.
pub fn maybe<T>(told: &Value, read: impl FnOnce(&Value) -> Option<T>) -> Option<Option<T>> {
    if told.is_null() { Some(None) } else { read(told).map(Some) }
}

pub fn window(told: &Value) -> Option<GameWindow> {
    let [id, width, height] = wholes(told)?;
    let drawing = Size { width: width as _, height: height as _ };
    let screen = Rect { x: 0.0, y: 0.0, width: width as f64, height: height as f64 };
    Some(GameWindow { id: id as u64, owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None })
}

pub fn parts(told: &Value) -> Option<Parts> {
    let start = maybe(told.get("start")?, |start| wholes(start).map(|[down, across]| (down as usize, across as usize)))?;
    let places = maybe(told.get("places")?, |places| places.as_object()?.iter().map(|(name, at)| Some((word(name), place(at)?))).collect())?;
    Some(Parts { start, exact: told.get("exact")?.as_bool()?, places })
}

/// An observation, whose picture is this one, if it has any.
pub fn seen(told: &Value, pixels: &Arc<Pixels>) -> Option<Observation> {
    let window = maybe(told.get("window")?, window)?;
    let look = match maybe(told.get("reason")?, |reason| reason_named(reason.as_str()?))? {
        Some(reason) => Look::Nothing { reason, window },
        // The tests have pictures without a window, which no input gives. Python then goes on as with the window of before, so one window stands for all of them.
        None => {
            let window = window.or_else(|| self::window(&json!([0, 1, 1])));
            let parts = maybe(told.get("parts")?, parts)?.map(Arc::new);
            Look::Picture(Picture { window: window?, pixels: pixels.clone(), again: told.get("again")?.as_bool()?, parts, surface: None })
        }
    };
    Some(Observation { time: number(told.get("time")?)?, look })
}

fn names(told: &Value) -> Option<BTreeSet<&'static str>> {
    told.as_array()?.iter().map(|name| Some(word(name.as_str()?))).collect()
}

/// Takes what changed from the step before: null is gone.
pub fn changed(all: &mut BTreeMap<&'static str, Reading>, told: &Value) -> Option<()> {
    for (name, told) in told.as_object()? {
        if told.is_null() {
            all.remove(name.as_str());
        } else {
            all.insert(word(name), reading(told)?);
        }
    }
    Some(())
}

pub fn areas(told: &Value) -> Option<BTreeMap<&'static str, ReadArea>> {
    let area = |told: &Value| {
        let whole = |name| told.get(name)?.as_i64();
        let truth = |name| told.get(name)?.as_bool();
        let reason = word(told.get("reason")?.as_str()?);
        let ((x, y), (width, height)) = ((whole("x")?, whole("y")?), (whole("width")?, whole("height")?));
        Some(ReadArea { x, y, width, height, reason, scale: whole("scale")?, down: whole("down")?, across: whole("across")?, browser: truth("browser")?, exact: truth("exact")? })
    };
    told.as_object()?.iter().map(|(name, told)| Some((word(name), area(told)?))).collect()
}

// What Rust says

fn said(value: &Option<types::Value>) -> Value {
    json!(value)
}

fn values(all: &Values) -> Value {
    all.0.iter().map(|(name, value)| json!([name, said(value)])).collect()
}

fn data(one: &Data) -> Value {
    match one {
        Data::Nothing => Value::Null,
        Data::Truth(truth) => json!(truth),
        Data::Whole(number) => json!(number),
        Data::Fraction(number) => fraction(*number),
        Data::Text(text) => json!(text),
        Data::Numbers(numbers) => json!(numbers),
        Data::Counts(counts) => counts.iter().map(|(name, count)| ((*name).to_owned(), json!(count))).collect::<Map<_, _>>().into(),
        Data::Values(all) => all.0.iter().map(|(name, value)| ((*name).to_owned(), said(value))).collect::<Map<_, _>>().into(),
        Data::Value(value) => json!(value),
    }
}

pub fn events(all: &[Event]) -> Value {
    let one = |event: &Event| {
        let told: Value = event.data.iter().map(|(name, one)| json!([name, data(one)])).collect();
        json!([event.kind, event.stint, fraction(event.time), event.sequence, event.frequent, told])
    };
    all.iter().map(one).collect()
}

/// The values as they are now, by name, and the names in their order.
pub type Told = (Map<String, Value>, Vec<&'static str>);

/// What changed since the last time, and the order of the names where that did.
pub fn since(before: &mut Told, now: &Snapshot) -> Vec<Value> {
    let written = now.0.iter().map(|(name, one)| ((*name).to_owned(), json!([said(&one.value), fraction(one.read_at), one.visible]))).collect();
    let now: Told = (written, now.0.iter().map(|(name, _)| *name).collect());
    let mut changes: Map<String, Value> = now.0.iter().filter(|(name, value)| before.0.get(*name) != Some(value)).map(|(name, value)| (name.clone(), value.clone())).collect();
    changes.extend(before.0.keys().filter(|name| !now.0.contains_key(*name)).map(|name| (name.clone(), Value::Null)));
    let order = (now.1 != before.1).then(|| json!(now.1));
    *before = now;
    [Value::Object(changes)].into_iter().chain(order).collect()
}

// The parts

fn state(panels: &str, steps: &[Value]) -> Option<Value> {
    static BAR: &[&dyn Panel] = &[&StatusBar];
    let mut state = GameState::new(if panels == "status_bar" { BAR } else { ALL });
    let (mut readings, mut before, mut answers) = (BTreeMap::new(), Told::default(), Vec::new());
    for step in steps {
        let at = |place: usize| step.get(place);
        let time = |place: usize| number(step.get(place)?);
        let events_now = match at(0)?.as_str()? {
            "observe" => {
                changed(&mut readings, at(3)?)?;
                let (unseen, unneeded) = (names(at(5)?)?, names(at(6)?)?);
                state.observe(time(1)?, &window(at(2)?)?, &readings, Beside { again: at(4)?.as_bool()?, unseen: Some(&unseen), unneeded: Some(&unneeded) })
            }
            "no_picture" => state.no_picture(time(1)?, reason_named(at(2)?.as_str()?)?),
            "report" => state.report(time(1)?, at(2)?.as_str()?),
            "make" => vec![state.make(word(at(1)?.as_str()?), time(2)?, at(3)?.as_bool()?, [])],
            _ => return None,
        };
        let mut answer = vec![events(&events_now)];
        answer.extend(since(&mut before, &state.snapshot()));
        answers.push(Value::Array(answer));
    }
    Some(Value::Array(answers))
}

fn group(arguments: &Map<String, Value>) -> Option<Value> {
    let group = LevelAndExp;
    let read = |name: &str| {
        let told = arguments.get(name)?;
        let one = |name: &&'static str| Some((*name, maybe(told.get(name)?, value)?));
        group.values().iter().map(one).collect::<Option<Vec<_>>>().map(Values)
    };
    let (old, held, later) = (read("old")?, read("held")?, read("later")?);
    let resolved = match group.resolve(&old, &held, &later) {
        Resolved::Undecided => "undecided",
        Resolved::Back => "back",
        Resolved::Confirm => "confirm",
    };
    let missing = names(arguments.get("missing")?)?;
    let found = Values(later.0.iter().map(|(name, value)| (*name, value.clone().filter(|_| !missing.contains(name)))).collect());
    let completed = group.complete((!arguments.get("first")?.as_bool()?).then_some(&old), &found);
    Some(json!([group.is_unusual(&old, &later), resolved, completed.map(|all| values(&all)), group.identity_signal(&old, &later), group.continuity(&old, &later)]))
}

fn need(arguments: &Map<String, Value>) -> Option<Value> {
    let read = |name: &str| {
        let told = arguments.get(name)?;
        Some(exp_need::Told { level: maybe(told.get("level")?, Value::as_i64)?, exp: maybe(told.get("exp")?, Value::as_i64)?, percent: maybe(told.get("exp_percent")?, number)? })
    };
    let (old, new) = (read("old")?, read("new")?);
    let relation = match exp_need::relation(old, new) {
        Relation::Same => "same",
        Relation::Next => "next",
        Relation::Lower => "lower",
        Relation::Jump => "jump",
        Relation::NotTold => "not_told",
        Relation::NeedFell => "need_fell",
        Relation::Unexplained => "unexplained",
    };
    Some(json!([exp_need::need(old).map(fraction), exp_need::need(new).map(fraction), exp_need::may_be_same(old, new), relation]))
}

fn screen(told: &Value) -> Option<world_channel::Seen> {
    let screen = maybe(told.get("screen")?, |screen| {
        let screen = screen.as_str()?;
        [Screen::Login, Screen::Channels, Screen::Characters].into_iter().find(|one| one.name() == screen)
    })?;
    let scroll = maybe(told.get("scroll")?, Value::as_bool)?;
    let world = maybe(told.get("world")?, |world| world.as_str().map(word))?;
    let truth = |name| told.get(name)?.as_bool();
    Some(world_channel::Seen { screen, scroll, world, connecting: truth("connecting")?, grid: truth("grid")?, ring: maybe(told.get("ring")?, Value::as_i64)? })
}

/// Whether a black picture with these spots shows the game as in play.
fn play_shows(arguments: &Map<String, Value>) -> Option<Value> {
    let [height, width] = wholes(arguments.get("size")?)?;
    let spots: Vec<[i64; 5]> = arguments.get("spots")?.as_array()?.iter().map(wholes).collect::<Option<_>>()?;
    let inside = |at: usize, from: i64, length: i64| (from..from + length).contains(&(at as i64));
    let pixels = Pixels::by_rows(height as usize, width as usize, |row, into| {
        for &[_, left, _, wide, grey] in spots.iter().filter(|[top, _, high, ..]| inside(row, *top, *high)) {
            into.iter_mut().enumerate().filter(|(column, _)| inside(*column, left, wide)).for_each(|(_, pixel)| *pixel = [grey as u8; 3]);
        }
    });
    let parts = maybe(arguments.get("parts")?, parts)?;
    Some(json!(bright(&pixels, parts.as_ref())))
}

fn play(told: &Value) -> Option<InPlay> {
    let text = |told: &Value| told.as_str().map(str::to_owned);
    // Some tests give a map one name alone; only whether two are the same counts.
    let map = maybe(told.get(1)?, |map| Some((text(map.get(0)?)?, map.get(1).map_or(Some(String::new()), text)?)))?;
    Some(InPlay { bright: told.get(0)?.as_bool()?, map, window: maybe(told.get(2)?, |window| channel_window(window.get(0)?, window.get(1)?))? })
}

fn no_pixels() -> Arc<Pixels> {
    Arc::new(Pixels::by_rows(1, 1, |_, _| ()))
}

fn whereabouts(twice: bool, steps: &[Value]) -> Option<Value> {
    let (mut place, pixels) = (Whereabouts::new(twice), no_pixels());
    let step = |step: &Value| {
        let truth = |at: usize| step.get(at)?.as_bool();
        let screen = maybe(step.get(1)?, screen)?;
        let shows = Shows { screen, game: truth(2)?, known: truth(3)?, fills: truth(4)?, play: maybe(step.get(5)?, play)?, cash_shop: truth(6)? };
        let entered = place.see(&seen(step.get(0)?, &pixels)?, &shows);
        let world = place.server().map(|server| json!([server, fraction(place.read_at())]));
        let channel = place.channel().map(|channel| json!([channel, fraction(place.channel_at()), place.in_window()]));
        Some(json!([entered, world, channel, place.since().map(fraction)]))
    };
    steps.iter().map(step).collect()
}

fn before_play(steps: &[Value]) -> Option<Value> {
    let (mut before, pixels) = (BeforePlay::default(), no_pixels());
    let step = |step: &Value| {
        let shows_book = step.get(2)?.as_bool()?;
        let seen = seen(step.get(0)?, &pixels)?;
        let found = before.follow(&seen, step.get(1)?.as_bool()?, |pixels| shows_book.then_some(Cow::Borrowed(pixels))).is_some();
        Some(json!([found, before.on, before.played]))
    };
    steps.iter().map(step).collect()
}

fn asking(steps: &[Value]) -> Option<Value> {
    let mut asking = Wishes::default();
    let size = |told: &Value| wholes(told).map(|[width, height]| (width, height));
    let step = |step: &Value| {
        let at = |place: usize| step.get(place);
        let time = |place: usize| number(step.get(place)?);
        let mut said = Value::Null;
        match at(0)?.as_str()? {
            "taken" => asking.taken(match at(1)?.as_str()? {
                "P" => Taken::Full(size(at(2)?)?),
                "first" => Taken::First,
                "whole" => Taken::Whole,
                "part" => Taken::Part,
                _ => return None,
            }),
            "seen" => {
                let parts = maybe(at(3)?, parts)?;
                asking.seen(time(1)?, size(at(2)?)?, parts.as_ref(), (&areas(at(4)?)?, &names(at(5)?)?), ALL);
            }
            "refused" => asking.refused(at(1)?.as_str()? == "P", time(2)?),
            "agreed" => asking.agreed(),
            "disagreed" => asking.disagreed(time(1)?),
            "resized" => said = json!(asking.resized(time(1)?)),
            "named" => said = asking.named(at(1)?.as_i64()?).map_or(Value::Null, |places| places.iter().map(|(name, at)| json!([name, at])).collect()),
            "current" => said = asking.current(time(1)?).map_or(Value::Null, |wanted| wanted_as(&wanted)),
            _ => return None,
        }
        Some(json!([said, asking.scale()]))
    };
    steps.iter().map(step).collect()
}

/// As the message to the sender has it.
pub fn wanted_as(wanted: &Wanted) -> Value {
    let Wanted { number, full, scale, bar, places, wish } = wanted;
    let wish = wish.map(|(number, wish)| json!({"number": number, "for": wish.word()}));
    json!({"number": number, "full": full, "scale": scale, "bar": bar, "places": places, "wish": wish, "every": EVERY, "at_most": AT_MOST, "under": fraction(UNDER), "strip_every": STRIP_EVERY})
}

fn rate(steps: &[Value]) -> Option<Value> {
    let mut rate = PictureRate::default();
    let step = |time: &Value| match maybe(time, number)? {
        Some(time) => Some(json!(rate.picture(time))),
        None => {
            rate.end();
            Some(Value::Null)
        }
    };
    steps.iter().map(step).collect()
}

fn display(steps: &[Value]) -> Option<Value> {
    let mut count = DisplayModeCount::default();
    let step = |step: &Value| {
        let Some([height, width]) = maybe(step.get(0)?, |_| wholes(&json!([step.get(0)?, step.get(1)?])))? else { return Some(json!([count.clear(), count.notice()])) };
        let mut readings = BTreeMap::new();
        if let Some(reason) = maybe(step.get(2)?, |reason| reason.as_str().map(word))? {
            readings.insert("level", if reason.is_empty() { Reading::of(types::Value::Whole(41)) } else { Reading::none(reason) });
            readings.insert("hp", Reading::none(if reason.is_empty() { "covered" } else { reason }));
        }
        let found = count.seen(&mut readings, (height as usize, width as usize));
        let scales: Value = found.scales.iter().map(|scale| fraction(*scale)).collect();
        let reasons: BTreeMap<_, _> = readings.iter().map(|(name, reading)| (*name, reading.reason)).collect();
        Some(json!([found.began, found.ended, scales, count.notice(), reasons]))
    };
    steps.iter().map(step).collect()
}
