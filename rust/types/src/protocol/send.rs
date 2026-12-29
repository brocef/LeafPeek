//! The host's own messages, with their fields in the order in which Python writes them (`leafpeek/host/plugins.py`).

use super::{Hello, PROTOCOL};
use crate::{Event, Json, Object, ReadArea, Snapshot, ToJson, UnreadPart};

fn of(kind: &str) -> Object {
    Object::new().with("type", kind)
}

pub fn hello(hello: &Hello) -> Json {
    let mut found = of("hello").with("protocol", PROTOCOL).with("leafpeek", hello.leafpeek.clone()).with("data_folder", hello.data_folder.as_str());
    found.set("settings", hello.settings.clone());
    for (name, given) in [("tasks_folder", &hello.tasks_folder), ("pictures_from", &hello.pictures_from)] {
        if let Some(given) = given {
            found.set(name, given.as_str());
        }
    }
    found.into()
}

pub fn event(event: &Event) -> Json {
    of("event").with("event", event.to_json()).into()
}

pub fn click(id: &str) -> Json {
    of("click").with("id", id).into()
}

pub fn input(id: &str, text: &str) -> Json {
    of("input").with("id", id).with("text", text).into()
}

pub fn page(id: &str, offset: i64) -> Json {
    of("page").with("id", id).with("offset", offset).into()
}

pub fn handed(data: Json) -> Json {
    of("handed").with("data", data).into()
}

pub fn settings(settings: Object) -> Json {
    of("settings").with("settings", settings).into()
}

pub fn goodbye() -> Json {
    of("goodbye").into()
}

/// What the message `state` is made of.
#[derive(Debug, Clone, Copy)]
pub struct State<'a> {
    pub time: f64,
    pub picture_time: Option<f64>,
    pub new_picture_time: Option<f64>,
    pub values: &'a Snapshot,
    /// In the order in which the readers ran.
    pub areas: &'a [(&'static str, ReadArea)],
    pub scale: i64,
    pub text_size: f64,
    pub unread: &'a [UnreadPart],
}

/// Follows the end of `leafpeek.host.host.Host._one_step`, with `Plugins.step`.
pub fn state(told: &State) -> Json {
    with_state(of("state"), told).into()
}

/// What the message `now` is made of: the fields of a state, made from every picture, and whether it is a look as it is.
#[derive(Debug, Clone, Copy)]
pub struct Now<'a> {
    pub to_show: State<'a>,
    pub look: bool,
}

/// Only for a plugin that only shows something.
pub fn now(told: &Now) -> Json {
    with_state(of("now"), &told.to_show).with("look", told.look).into()
}

fn with_state(message: Object, told: &State) -> Object {
    message
        .with("time", told.time)
        .with("picture_time", told.picture_time)
        .with("new_picture_time", told.new_picture_time)
        .with("values", told.values.to_json())
        .with("areas", Json::Object(told.areas.iter().map(|(name, area)| (*name, area.to_json())).collect()))
        .with("scale", told.scale)
        .with("text_size", told.text_size)
        .with("unread", told.unread.iter().map(ToJson::to_json).collect::<Json>())
}

/// As a plugin gets it. Follows `leafpeek.host.plugins.unread_for_plugins`.
impl ToJson for UnreadPart {
    fn to_json(&self) -> Json {
        let facts = self.facts.iter().map(|(name, fact)| match fact {
            crate::Fact::Whole(number) => (*name, number.to_json()),
            crate::Fact::Word(word) => (*name, word.to_json()),
        });
        let found = Object::new().with("reader", self.reader).with("part", self.part).with("code", self.code);
        found.with("facts", Json::Object(facts.collect())).with("place", self.place.to_json()).into()
    }
}

/// An area with the fields that a plugin knows. Follows `leafpeek.host.plugins.areas_for_plugins`.
impl ToJson for ReadArea {
    fn to_json(&self) -> Json {
        let found = Object::new().with("x", self.x).with("y", self.y).with("width", self.width).with("height", self.height);
        found.with("reason", self.reason).with("scale", self.scale).into()
    }
}

#[cfg(test)]
mod tests {
    use super::{Now, State, now, state};
    use crate::protocol::{self, ToPlugin};
    use crate::{FromJson, Snapshot};

    #[test]
    fn a_now_has_the_fields_of_a_state_and_comes_as_another_type() {
        let values = Snapshot::default();
        let told = State { time: 3.0, picture_time: Some(2.5), new_picture_time: Some(2.5), values: &values, areas: &[], scale: 2, text_size: 1.0, unread: &[] };
        let expected = protocol::State { picture_time: Some(2.5), new_picture_time: Some(2.5), scale: 2, ..protocol::State::at(3.0) };
        assert_eq!(ToPlugin::from_json(&state(&told)), Some(ToPlugin::State(expected.clone())));
        for look in [true, false] {
            let message = now(&Now { to_show: told, look });
            assert_eq!(ToPlugin::from_json(&message), Some(ToPlugin::Now(protocol::Now::new(expected.clone(), look))));
        }
    }
}
