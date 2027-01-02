//! The evenings of `rust/books/market.jsonl.gz`, played by today's plugin. Python wrote their messages for version 0.3.0, out of its tests and by chance. Here each
//! picture is shown to the core once more, so that its state is one that a host sends now: with the time of the picture, the world and the channel that do not count
//! as visible, the event of each change of them, and all fields of a shop.

use std::path::Path;

use reader::tables::equipment;
use types::protocol::send;
use types::{Fact, Json, Object, ReadArea, UnreadPart};
use web::proof::engine::word;

use super::settings;
use crate::played::messages::{Bar, HERO, Shown, Writing, known, titled, value};
use crate::played::playing::Of;
use crate::played::seen::Whereabouts;
use crate::played::{Click, Run};

/// The one that has a price of 2 to the power of 70, which no reader gives and no whole number of Rust holds.
const LEFT_OUT: &str = "test_market_failed_write.py::test_a_visit_that_can_never_be_stored_holds_up_no_other";

/// The fields that a player's shop has now and had not then.
fn whole_shop(shop: &Json) -> Option<Json> {
    let mut whole = Object::new();
    for name in ["title", "seller", "first_row_visible", "last_row_visible", "scroll_position", "own_open", "seller_unread"] {
        whole.set(name, Json::Null);
    }
    for name in ["rows", "covered", "price_end_covered", "text_in_view", "seller_letters"] {
        whole.set(name, Json::List(Vec::new()));
    }
    for name in ["buy_item", "seller_info"] {
        whole.set(name, false);
    }
    whole.update(shop.object()?.clone());
    let rows = shop.get("rows")?.list()?.iter().map(whole_row).collect::<Option<Json>>()?;
    whole.set("rows", rows);
    let is_another_s = shop.get("own_open").is_none_or(Json::is_null) && whole.get("seller").is_some_and(|seller| !seller.is_null());
    if is_another_s && !shop.object()?.has("buy_item") {
        whole.set("buy_item", true);
        whole.set("seller_info", true);
    }
    Some(whole.into())
}

fn completed(given: &Json, missing: &[&str]) -> Option<Object> {
    let mut whole: Object = missing.iter().map(|name| (*name, Json::Null)).collect();
    whole.update(given.object()?.clone());
    Some(whole)
}

fn whole_row(row: &Json) -> Option<Json> {
    if row.is_null() { Some(Json::Null) } else { Some(completed(row, &["id", "category", "place"])?.into()) }
}

/// Python's tests left out the type of some equipment, which the game always shows beside its stats, and the number behind some names.
fn whole_description(told: &Json) -> Option<Json> {
    let mut whole = completed(told, &["gender", "id", "equipment", "place"])?;
    if whole.get("improved").is_none_or(Json::is_null) {
        whole.set("improved", 0);
    }
    let kit = told.get("equipment").and_then(Json::object).filter(|kit| !kit.is_empty());
    let kind = equipment::of(told.get("name")?.text()?, None, None).next().and_then(|one| equipment::TYPE_KINDS.iter().find(|(_, kind)| *kind == one.kind()));
    let kit = kit.map(|kit| {
        let mut kit = kit.clone();
        if kit.get("type").is_none_or(Json::is_null) {
            kit.set("type", kind.map_or("Outfit", |(word, _)| *word));
        }
        Json::from(kit)
    });
    whole.set("equipment", kit.unwrap_or_default());
    Some(whole.into())
}

fn area(told: &Json) -> Option<ReadArea> {
    let whole = |name: &str| told.get(name)?.whole();
    let reason = told.get("reason").and_then(Json::text).map(word).unwrap_or_default();
    let (x, y, width, height, scale) = (whole("x")?, whole("y")?, whole("width")?, whole("height")?, whole("scale")?);
    Some(ReadArea { x, y, width, height, reason, scale, down: 0, across: 0, browser: false, exact: true })
}

fn unread(told: &Json) -> Option<UnreadPart> {
    let word_of = |name: &str| told.get(name)?.text().map(word);
    let fact = |(name, fact): (&str, &Json)| Some((word(name), fact.whole().map(Fact::Whole).or(fact.text().map(|text| Fact::Word(word(text))))?));
    let facts = told.get("facts")?.object()?.iter().map(fact).collect::<Option<_>>()?;
    Some(UnreadPart { reader: word_of("reader")?, part: word_of("part")?, code: word_of("code")?, facts, place: None })
}

/// What a state of then showed: None where no picture came.
fn shown(state: &Json, before: &Whereabouts, last_picture: Option<f64>) -> Option<Option<Shown>> {
    let (values, areas) = (state.get("values")?.object()?, state.get("areas")?.object()?);
    let of = |name: &str| values.get(name).filter(|value| value.get("visible").and_then(Json::truth) == Some(true)).and_then(|value| value.get("value"));
    let time = state.get("time")?.number()?;
    let picture_time = state.get("picture_time").and_then(Json::number);
    // Most of those tests leave out when the picture was taken, which then was at this time
    if picture_time.is_none() && !values.names().any(|name| of(name).is_some()) && areas.is_empty() {
        return Some(None);
    }
    let taken = picture_time.unwrap_or(time);
    let mut shown = Shown::at(taken);
    let is_new = state.get("new_picture_time").and_then(Json::number) == Some(taken) || picture_time.is_none();
    shown.looked.again = !is_new && last_picture.is_some();
    (shown.scale, shown.text_size) = (state.get("scale")?.whole()?, state.get("text_size")?.number()?);
    if let Some(name) = of("character_name_folded").and_then(Json::text) {
        shown.bar(&Bar { name: word(name), folded: word(name), ..HERO });
    }
    let kept = |name: &str| values.get(name).and_then(|value| value.get("value"));
    shown.at =
        Whereabouts { server: kept("server").and_then(Json::text).map(str::to_owned), channel: kept("channel").and_then(Json::whole), in_window: false, since: before.since };
    for name in values.names().filter(|name| !["character_name_folded", "server", "channel"].contains(name)) {
        let Some(told) = of(name) else { continue };
        let read = match name {
            "map" => titled(told.get("street")?.text()?, told.get("name")?.text()?),
            "player_shop" => value(name, &whole_shop(told)?)?,
            "descriptions" => value(name, &told.list()?.iter().map(whole_description).collect::<Option<Json>>()?)?,
            "equipment_numbers" => {
                let fields = ["stats", "enhancements", "type", "name", "improved", "gender", "mouse"];
                value(name, &told.list()?.iter().map(|one| completed(one, &fields).map(Json::from)).collect::<Option<Json>>()?)?
            }
            _ => value(name, told)?,
        };
        let name = known(name)?;
        // Read before this picture and visible all the same: it was not looked for in this one
        if values.get(name)?.get("read_at").and_then(Json::number).is_some_and(|read_at| read_at < taken) && name != "map" && last_picture.is_some() {
            shown.looked.unseen.insert(name);
        } else {
            shown.set(name, read);
        }
    }
    for (name, told) in areas.iter() {
        shown.areas.push((known(name)?, area(told)?));
    }
    shown.unread = state.get("unread")?.list()?.iter().map(unread).collect::<Option<_>>()?;
    Some(Some(shown))
}

/// The settings as a host hands them over. It takes none beyond the limits of plugin.yaml, where some of those tests chose one: the nearest that it takes is in its place.
fn allowed(settings: &Object) -> Object {
    let within = |name: &str, value: i64| match name {
        "good_deal_percent" => value.clamp(-100, 0),
        "bad_deal_percent" => value.clamp(0, 1000),
        "lookback_days" => value.clamp(1, 30),
        _ => value,
    };
    settings.iter().map(|(name, value)| (name, value.whole().map_or_else(|| value.clone(), |whole| within(name, whole).into()))).collect()
}

/// One evening while it is put together.
struct Making {
    writing: Writing,
    at: Whereabouts,
    last_picture: Option<f64>,
    /// The time of the last message.
    now: f64,
}

impl Making {
    fn step(&mut self, line: &Json) -> Option<()> {
        let (at, message) = (line.get("at")?.number()?, line.get("message")?);
        let text = |name: &str| message.get(name).and_then(Json::text);
        self.now = at;
        match message.get("type")?.text()? {
            "state" => match shown(message, &self.at, self.last_picture)? {
                None => self.writing.no_picture(at, engine::CaptureReason::Minimized),
                Some(shown) if self.last_picture == Some(shown.time) => self.writing.same_picture(at),
                Some(shown) => {
                    (self.at, self.last_picture) = (shown.at.clone(), Some(shown.time));
                    self.writing.picture_as_timed(shown);
                }
            },
            // The core tells of the change with the next picture. Only since when it holds is told nowhere else
            "event" => self.at.since = message.get("event")?.get("data")?.get("since").and_then(Json::number),
            "settings" => {
                let mut all = settings(-10, 10, 7);
                all.update(allowed(message.get("settings")?.object()?));
                self.writing.beside().clock = Some(at);
                self.writing.message(send::settings(all));
            }
            // Some of those tests turn a page or click what is not drawn, or not any more
            "click" => self.writing.click_on_nothing(text("id")?),
            "input" => self.writing.on_the_page(send::input(text("id")?, text("text")?), Click::Meant),
            "page" => self.writing.on_the_page(send::page(text("id")?, message.get("offset")?.whole()?), Click::Meant),
            _ => return None,
        }
        Some(())
    }
}

pub fn run(name: &str, begun: &Json, lines: &[Json]) -> Option<Run> {
    let start = lines.first()?.get("at")?.number()?;
    let mut writing = Writing::new(Of::Market, name);
    writing.beside().clock = Some(start);
    if let Some(database) = begun.get("database").filter(|database| !database.is_null()) {
        writing.beside().laid.set(crate::played::playing::DATABASE, Object::new().with("database", database.clone()));
    }
    writing.hello(settings(-10, 10, 7));
    let mut making = Making { writing, at: Whereabouts::default(), last_picture: None, now: start };
    lines.iter().try_for_each(|line| making.step(line))?;
    // What a last click did shows at the next drawing
    if lines.last()?.get("message")?.get("type")?.text()? != "state" {
        making.writing.same_picture(making.now + 0.25);
    }
    making.writing.message(send::goodbye());
    Some(making.writing.done())
}

/// The evenings of such a book of Python's, each with its name, its first line and its messages.
pub fn evenings(file: &Path, kind: &str) -> Result<Vec<(String, Json, Vec<Json>)>, String> {
    let lines = crate::book::lines(file, kind)?.iter().map(|line| Json::parse(line)).collect::<Result<Vec<_>, _>>()?;
    let evenings = lines.chunk_by(|_, next| next.get("evening").is_none()).filter_map(<[Json]>::split_first);
    Ok(evenings.map(|(begun, steps)| (begun.get("evening").and_then(Json::text).unwrap_or_default().to_owned(), begun.clone(), steps.to_vec())).collect())
}

pub fn runs() -> Result<Vec<Run>, String> {
    let file = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/market.jsonl.gz");
    let evenings = evenings(&file, "market")?.into_iter().filter(|(name, ..)| name != LEFT_OUT);
    evenings.map(|(name, begun, steps)| run(&format!("before: {name}"), &begun, &steps).ok_or(format!("{name}: a message has another form than is known here"))).collect()
}
