//! The host's messages as it sends them: made by its own functions, from the core's own types and by the core's own rules (`seen`).

use engine::CaptureReason;
use reader::analysis::ALL;
use reader::tables::maps;
use types::protocol::{Hello, send};
use types::{
    CharacterInfo, Description, DraggedItem, EquipmentNumbers, Event, FromJson, GainLine, Inventory, Json, Map, MapTitle, Object, PlayerShop, ReadArea, Shop, Snapshot, ToJson,
    ToSell, UnreadPart, Value,
};

use super::playing::Of;
use super::seen::{Core, Looked, Whereabouts};
use super::{Beside, Click, Run, Step};

/// The version that a `hello` names. It stays the same in every book, since no plugin asks for it.
const LEAFPEEK: &str = "0.4.0";

pub fn hello(of: Of, settings: Object) -> Json {
    send::hello(&Hello { leafpeek: Some(LEAFPEEK.to_owned()), data_folder: of.folder().to_owned(), settings, ..Hello::default() })
}

/// What a picture shows.
#[derive(Debug, Clone)]
pub struct Shown {
    pub time: f64,
    pub looked: Looked,
    pub at: Whereabouts,
    pub areas: Vec<(&'static str, ReadArea)>,
    pub scale: i64,
    pub text_size: f64,
    pub unread: Vec<UnreadPart>,
}

/// The status bar, which every plugin is told of.
#[derive(Debug, Clone)]
pub struct Bar {
    pub name: &'static str,
    /// The same without what the game's letters cannot tell apart.
    pub folded: &'static str,
    /// None: it does not read.
    pub level: Option<i64>,
    /// None: it does not read.
    pub exp: Option<i64>,
    /// How much EXP the level needs.
    pub need: i64,
    pub hp: (i64, i64),
    pub mp: (i64, i64),
}

pub const HERO: Bar = Bar { name: "Hero A", folded: "HeroA", level: Some(31), exp: Some(4_200), need: 20_000, hp: (850, 850), mp: (300, 300) };

impl Shown {
    /// A picture that was taken and told at this time, with nothing in it.
    pub fn at(time: f64) -> Self {
        let (looked, at, areas, unread) = Default::default();
        Self { time, looked, at, areas, scale: 1, text_size: 1.0, unread }
    }

    /// A value that was read in this very picture.
    pub fn set(&mut self, name: &'static str, value: Value) {
        self.looked.readings.insert(name, value);
    }

    /// The status bar with all that is read in it.
    pub fn bar(&mut self, bar: &Bar) {
        if let Some(level) = bar.level {
            self.set("level", Value::Whole(level));
        }
        if let Some(exp) = bar.exp {
            self.set("exp", Value::Whole(exp));
            self.set("exp_percent", Value::Fraction((exp * 10_000 / bar.need.max(1)) as f64 / 100.0));
            self.set("exp_format", Value::Text("number_and_percent".to_owned()));
        }
        for (name, value) in [("hp", bar.hp.0), ("hp_max", bar.hp.1), ("mp", bar.mp.0), ("mp_max", bar.mp.1)] {
            self.set(name, Value::Whole(value));
        }
        for (name, value) in [("character_name", bar.name), ("character_name_folded", bar.folded), ("job", "Bandit")] {
            self.set(name, Value::Text(value.to_owned()));
        }
        self.area("level_badge", (22, 734, 40, 14), if bar.level.is_some() { "" } else { "unreadable" });
        self.area("exp_text", (560, 754, 150, 10), if bar.exp.is_some() { "" } else { "covered" });
    }

    /// `map`: what `titled` gives, or a map.
    pub fn map(&mut self, map: Value) {
        self.set("map", map);
        self.set("minimap_edge", Value::Whole(190));
        self.set("minimap_bottom", Value::Whole(160));
        self.area("minimap", (0, 0, 196, 166), "");
    }

    /// Where a reader looked: its left, top, width and height in the interface's pixels, and why nothing reads there.
    pub fn area(&mut self, name: &'static str, (x, y, width, height): types::Place, reason: &'static str) {
        let scale = self.scale;
        let area = ReadArea { x: x * scale, y: y * scale, width: width * scale, height: height * scale, reason, scale, down: 0, across: 0, browser: false, exact: true };
        self.areas.push((name, area));
    }
}

/// As the minimap's reader gives a title: the one map that has it, or all that share it.
pub fn titled(street: &str, name: &str) -> Value {
    let found: Vec<_> = maps::titled(street, name).collect();
    match found.as_slice() {
        [map] => Value::Map(Map { id: map.id.into(), name: map.name.to_owned(), street: map.street.to_owned(), region: map.region.to_owned(), town: map.town }),
        several => Value::MapTitle(MapTitle { street: street.to_owned(), name: name.to_owned(), ids: several.iter().map(|map| map.id.into()).collect(), id: () }),
    }
}

/// The name of a value or a reader, as the core has it.
pub fn known(name: &str) -> Option<&'static str> {
    let readers = || ALL.iter().flat_map(|panel| panel.readers());
    readers().flat_map(|reader| reader.produces().iter().copied().chain([reader.name()])).find(|one| *one == name)
}

/// The value of this name out of a state; None where the core has no such value.
pub fn value(name: &str, value: &Json) -> Option<Value> {
    fn of<T: FromJson>(value: &Json, kind: fn(T) -> Value) -> Option<Value> {
        T::from_json(value).map(kind)
    }
    match name {
        "exp" | "hp" | "mp" | "hp_max" | "mp_max" | "level" | "channel" | "minimap_edge" | "minimap_bottom" => of(value, Value::Whole),
        "exp_percent" => value.number().map(Value::Fraction),
        "inventory_part" => value.text().map(|text| Value::Text(text.to_owned())).or(value.whole().map(Value::Whole)),
        "character_name" | "character_name_folded" | "job" | "server" | "exp_format" => of(value, Value::Text),
        "gain_unread" => of::<Vec<i64>>(value, Value::Places),
        "gain_lines" => of::<Vec<Option<GainLine>>>(value, Value::Gains),
        "map" => of::<Map>(value, Value::Map).or_else(|| of::<MapTitle>(value, Value::MapTitle)),
        "inventory" => of::<Inventory>(value, Value::Inventory),
        "shop" => of::<Shop>(value, Value::Shop),
        "player_shop" => of::<PlayerShop>(value, Value::PlayerShop),
        "descriptions" => of::<Vec<Description>>(value, Value::Descriptions),
        "equipment_numbers" => of::<Vec<EquipmentNumbers>>(value, Value::EquipmentNumbers),
        "to_sell" => of::<ToSell>(value, Value::ToSell),
        "dragged_item" => of::<DraggedItem>(value, Value::DraggedItem),
        "character_info" => of::<CharacterInfo>(value, Value::CharacterInfo),
        "channel_window" => {
            let (server, channel) = (value.get("server")?.text()?.to_owned(), value.get("channel")?.whole()?);
            Some(Value::ChannelWindow(types::ChannelWindow { server: server.into(), channel }))
        }
        _ => None,
    }
}

/// The value as the host sends one of this name; None for one that it never sends.
pub fn as_sent(name: &str, given: &Json) -> Option<Json> {
    value(name, given).map(|value| value.to_json())
}

/// The last state that was sent, but for its time and what of it is of the core.
#[derive(Clone)]
struct Last {
    shown: Shown,
    values: Snapshot,
    picture_time: Option<f64>,
    new_picture_time: Option<f64>,
}

impl Last {
    fn message(&self, time: f64) -> Json {
        let Self { shown, values, picture_time, new_picture_time } = self;
        let Shown { areas, scale, text_size, unread, .. } = shown;
        let state = send::State { time, picture_time: *picture_time, new_picture_time: *new_picture_time, values, areas, scale: *scale, text_size: *text_size, unread };
        send::state(&state, &send::Everything) // `Step` leaves out what the plugin does not name
    }
}

/// Puts a run together, message by message.
pub struct Writing {
    of: Of,
    run: Run,
    beside: Beside,
    core: Result<Core, String>,
    last: Option<Last>,
}

impl Writing {
    pub fn new(of: Of, name: impl Into<String>) -> Self {
        let run = Run { name: name.into(), web: false, steps: Vec::new() };
        Self { of, run, beside: Beside::default(), core: Err("nothing is played before a hello".to_owned()), last: None }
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
        let step = Step::new(self.of, std::mem::take(&mut self.beside), &message);
        self.run.steps.push(step);
    }

    /// Those that the plugin asks for in its plugin.yaml, before the state of their picture, as the host's step has them.
    fn events(&mut self, events: Vec<Event>) {
        let plugin = self.of.plugin();
        for event in events.iter().filter(|event| web::plugins::hears(plugin, event.kind)) {
            if self.of == Of::Market {
                self.beside.clock.get_or_insert(event.time);
            }
            self.message(send::event(event));
        }
    }

    pub fn picture(&mut self, mut shown: Shown) {
        if let Some(before) = self.last.as_ref().and_then(|last| last.picture_time).filter(|before| shown.time <= *before) {
            shown.time = before + 0.01; // no two pictures are taken at the same time
        }
        self.picture_as_timed(shown);
    }

    /// The clock may have been set back since the last one.
    pub fn picture_as_timed(&mut self, shown: Shown) {
        let Ok(core) = &mut self.core else { return };
        let (events, values) = (core.picture(shown.time, &shown.looked, &shown.at), core.values());
        let again = self.last.as_ref().and_then(|last| last.new_picture_time).filter(|_| shown.looked.again);
        self.events(events);
        let last = Last { values, picture_time: Some(shown.time), new_picture_time: again.or(Some(shown.time)), shown };
        self.message(last.message(last.shown.time));
        self.last = Some(last);
    }

    /// Time passes without a picture, for this reason: the host still draws.
    pub fn no_picture(&mut self, time: f64, reason: CaptureReason) {
        let Ok(core) = &mut self.core else { return };
        let (events, values) = (core.nothing(time, reason), core.values());
        self.events(events);
        let before = self.last.take();
        let new_picture_time = before.as_ref().and_then(|last| last.new_picture_time);
        let of = |last: Option<Last>| last.map_or((1, 1.0), |last| (last.shown.scale, last.shown.text_size));
        let (scale, text_size) = of(before);
        let last = Last { shown: Shown { scale, text_size, ..Shown::at(time) }, values, picture_time: None, new_picture_time };
        self.message(last.message(time));
        self.last = Some(last);
    }

    /// The host draws again before another picture comes, so what the plugin thinks of a message shows at once.
    pub fn same_picture(&mut self, time: f64) {
        if let Some(mut last) = self.last.take() {
            last.shown.time = time;
            self.message(last.message(last.shown.time));
            self.last = Some(last);
        }
    }

    /// LeafPeek is started, and knows nothing yet.
    pub fn hello(&mut self, settings: Object) {
        (self.core, self.last) = (Core::new(), None);
        self.message(hello(self.of, settings));
    }

    /// An event of a picture of which no state is sent.
    pub fn told(&mut self, kind: &'static str, time: f64, data: Vec<(&'static str, types::Data)>) {
        let Ok(core) = &mut self.core else { return };
        let event = core.told(kind, time, data);
        self.events(vec![event]);
    }

    pub fn on_the_page(&mut self, message: Json, click: Click) {
        self.message(message);
        self.run.steps.iter_mut().last().into_iter().for_each(|step| step.click = click);
    }

    /// A click on what the last drawing has. Nothing is written if it does not.
    pub fn click(&mut self, id: &str) {
        self.on_the_page(send::click(id), Click::OnWhatIsDrawn);
    }

    /// One that comes too late, since the button was drawn a moment ago, or that comes anyway.
    pub fn click_on_nothing(&mut self, id: &str) {
        self.on_the_page(send::click(id), Click::Meant);
    }

    /// One that is left out where the last drawing has no such thing: for evenings by chance.
    pub fn click_if_drawn(&mut self, id: &str) {
        self.on_the_page(send::click(id), Click::OnlyIfDrawn);
    }

    pub fn input(&mut self, id: &str, text: &str) {
        self.on_the_page(send::input(id, text), Click::OnWhatIsDrawn);
    }

    pub fn input_if_drawn(&mut self, id: &str, text: &str) {
        self.on_the_page(send::input(id, text), Click::OnlyIfDrawn);
    }

    pub fn page(&mut self, id: &str, offset: i64) {
        self.on_the_page(send::page(id, offset), Click::OnWhatIsDrawn);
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
