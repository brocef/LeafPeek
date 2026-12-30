//! The host's messages as it sends them: made by its own functions, from the core's own types.

use types::protocol::{Hello, send};
use types::{
    Accepted, CharacterInfo, Description, DraggedItem, EquipmentNumbers, Event, FromJson, GainLine, Inventory, Json, Map, Object, PlayerShop, ReadArea, Shop, Snapshot, ToJson,
    ToSell, UnreadPart, Value,
};

use super::playing::Of;
use super::{Beside, Run, Step};

/// The version that a `hello` names. It stays the same in every book, since no plugin asks for it.
const LEAFPEEK: &str = "0.4.0";

pub fn hello(of: Of, settings: Object) -> Json {
    send::hello(&Hello { leafpeek: Some(LEAFPEEK.to_owned()), data_folder: of.folder().to_owned(), settings, ..Hello::default() })
}

/// What a picture shows, and what the host makes of it.
#[derive(Debug, Clone)]
pub struct Shown {
    pub time: f64,
    pub picture_time: Option<f64>,
    pub new_picture_time: Option<f64>,
    pub values: Snapshot,
    pub areas: Vec<(&'static str, ReadArea)>,
    pub scale: i64,
    pub text_size: f64,
    pub unread: Vec<UnreadPart>,
}

impl Shown {
    /// A new picture that was taken and told at this time, with nothing in it.
    pub fn at(time: f64) -> Self {
        let (values, areas, unread) = Default::default();
        Self { time, picture_time: Some(time), new_picture_time: Some(time), values, areas, scale: 1, text_size: 1.0, unread }
    }

    /// A value that was read in this very picture.
    pub fn set(&mut self, name: &'static str, value: Value) {
        self.values.0.push((name, Accepted { value: Some(value), read_at: self.picture_time.unwrap_or(self.time), visible: true }));
    }

    /// One that was read then, and does not read now.
    pub fn keep(&mut self, name: &'static str, value: Value, read_at: f64) {
        self.values.0.push((name, Accepted { value: Some(value), read_at, visible: false }));
    }

    /// Where a reader looked: its left, top, width and height in the interface's pixels, and why nothing reads there.
    pub fn area(&mut self, name: &'static str, (x, y, width, height): types::Place, reason: &'static str) {
        let scale = self.scale;
        let area = ReadArea { x: x * scale, y: y * scale, width: width * scale, height: height * scale, reason, scale, down: 0, across: 0, browser: false, exact: true };
        self.areas.push((name, area));
    }

    pub fn message(&self) -> Json {
        send::state(&send::State {
            time: self.time,
            picture_time: self.picture_time,
            new_picture_time: self.new_picture_time,
            values: &self.values,
            areas: &self.areas,
            scale: self.scale,
            text_size: self.text_size,
            unread: &self.unread,
        }, &send::Everything)
    }
}

pub fn event(kind: &'static str, time: f64, sequence: i64, data: Vec<(&'static str, types::Data)>) -> Json {
    send::event(&Event { kind, stint: 1, time, sequence, data, frequent: false })
}

/// The value as the host sends one of this name; None for one that it never sends.
pub fn as_sent(name: &str, value: &Json) -> Option<Json> {
    fn of<T: FromJson + ToJson>(value: &Json) -> Option<Json> {
        T::from_json(value).map(|value| value.to_json())
    }
    match name {
        "exp" | "hp" | "mp" | "hp_max" | "mp_max" | "level" | "channel" => of::<i64>(value),
        "exp_percent" => value.number().filter(|_| matches!(value, Json::Fraction(_))).map(Json::from),
        "inventory_part" => value.text().map(Json::from).or(value.whole().map(Json::from)),
        "character_name" | "character_name_folded" | "job" | "server" => of::<String>(value),
        "gain_unread" => of::<Vec<i64>>(value),
        "gain_lines" => of::<Vec<Option<GainLine>>>(value),
        "map" => of::<Map>(value),
        "inventory" => of::<Inventory>(value),
        "shop" => of::<Shop>(value),
        "player_shop" => of::<PlayerShop>(value),
        "descriptions" => of::<Vec<Description>>(value),
        "equipment_numbers" => of::<Vec<EquipmentNumbers>>(value),
        "to_sell" => of::<ToSell>(value),
        "dragged_item" => of::<DraggedItem>(value),
        "character_info" => of::<CharacterInfo>(value),
        _ => None,
    }
}

/// Puts a run together, message by message.
pub struct Writing {
    of: Of,
    run: Run,
    beside: Beside,
    sequence: i64,
    last: Option<Shown>,
}

impl Writing {
    pub fn new(of: Of, name: impl Into<String>) -> Self {
        Self { of, run: Run { name: name.into(), web: false, steps: Vec::new() }, beside: Beside::default(), sequence: 0, last: None }
    }

    /// In a web page.
    pub fn in_a_page(mut self) -> Self {
        self.run.web = true;
        self
    }

    pub fn beside(&mut self) -> &mut Beside {
        &mut self.beside
    }

    pub fn message(&mut self, message: Json) {
        self.run.steps.push(Step { beside: std::mem::take(&mut self.beside), message });
    }

    /// What was read before and is not in this picture stays in the state, as the engine keeps it, but not as visible.
    pub fn picture(&mut self, mut shown: Shown) {
        let mut values = self.last.take().map(|last| last.values.0).unwrap_or_default();
        values.iter_mut().for_each(|(_, value)| value.visible = false);
        for (name, value) in std::mem::take(&mut shown.values.0) {
            match values.iter_mut().find(|(one, _)| *one == name) {
                Some((_, before)) => *before = value,
                None => values.push((name, value)),
            }
        }
        shown.values.0 = values;
        self.message(shown.message());
        self.last = Some(shown);
    }

    /// The host draws again before another picture comes, so what the plugin thinks of a message shows at once.
    pub fn same_picture(&mut self, time: f64) {
        if let Some(mut shown) = self.last.take() {
            shown.time = shown.time.max(time);
            self.message(shown.message());
            self.last = Some(shown);
        }
    }

    pub fn hello(&mut self, settings: Object) {
        self.message(hello(self.of, settings));
    }

    pub fn event(&mut self, kind: &'static str, time: f64, data: Vec<(&'static str, types::Data)>) {
        self.sequence += 1;
        self.message(event(kind, time, self.sequence, data));
    }

    pub fn click(&mut self, id: &str) {
        self.message(send::click(id));
    }

    pub fn done(self) -> Run {
        self.run
    }
}

/// Works out the same numbers in each run, on every system.
pub struct Chance(pub u64);

impl Chance {
    pub fn below(&mut self, most: u64) -> usize {
        self.0 = self.0.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
        ((self.0 >> 33) % most) as usize
    }

    /// One of these, or None of an empty list.
    pub fn of<T: Clone>(&mut self, all: &[T]) -> Option<T> {
        all.get(self.below(all.len().max(1) as u64)).cloned()
    }

    /// True so many times in 100.
    pub fn percent(&mut self, times: usize) -> bool {
        self.below(100) < times
    }
}
