//! What a display may send, and the words with which anything else is refused. Follows `Host.send` and `Host._check_setting`.

use python::json::repr_text;
use types::Json;
use yaml::Whole;

use super::{BIGGEST, CORE, FONT_SET_CHOICES, FONT_SETS, LONGEST_ID, LONGEST_TYPED, MOST_WANTED};
use crate::settings::{Setting, Type, Value};

/// A message that was checked, for the host's own thread.
#[derive(Debug, Clone, PartialEq)]
pub enum Sent {
    /// `begin` was called, which no display can send.
    Begin,
    /// `look` was called, which none can send either.
    Look,
    Click {
        plugin: String,
        id: String,
    },
    Input {
        plugin: String,
        id: String,
        text: String,
    },
    Page {
        plugin: String,
        id: String,
        offset: i64,
    },
    Turn {
        plugin: String,
        on: bool,
    },
    /// The player has seen what the plugin could not keep (`not_kept` in the view).
    Seen {
        plugin: String,
    },
    /// The value is None for a text with half a letter: Python takes it here too, and only fails to write it.
    Setting {
        owner: String,
        name: String,
        value: Option<Value>,
    },
    Icons(Vec<i64>),
    TextSize(Option<f64>),
}

/// Text that a display may pass to a plugin: at most so many letters, and no half a letter. Follows `_sendable`.
fn sendable(value: Option<&Json>, longest: usize) -> Option<String> {
    value.and_then(Json::text).filter(|text| text.chars().count() <= longest).map(str::to_owned)
}

fn repr(value: Option<&Json>) -> String {
    value.map_or_else(|| "None".to_owned(), Json::repr)
}

/// A setting's value as JSON.
pub fn as_json(value: &Value) -> Json {
    match value {
        Value::Bool(value) => Json::Bool(*value),
        Value::Float(value) => Json::Fraction(*value),
        Value::Text(value) => Json::Text(value.clone()),
        Value::Whole(value) => {
            let written = format!("{}{}", if value.negative { "-" } else { "" }, value.digits);
            written.parse().map_or(Json::Huge(written), Json::Whole)
        }
    }
}

/// What JSON holds, as a setting's value; None for what no setting takes.
fn of_json(value: &Json) -> Option<Value> {
    Some(match value {
        Json::Bool(value) => Value::Bool(*value),
        Json::Whole(value) => Value::Whole((*value).into()),
        Json::Huge(written) => Value::Whole(Whole { negative: written.starts_with('-'), digits: written.trim_start_matches('-').to_owned() }),
        Json::Fraction(value) => Value::Float(*value),
        Json::Text(value) => Value::Text(value.clone()),
        _ => return None,
    })
}

/// The message for the host's thread, or why it is refused. `knows`: whether there is a plugin of this name. `declared`: the settings of an owner.
pub fn check<'a>(message: &Json, knows: impl Fn(&str) -> bool, declared: impl Fn(&str) -> Option<&'a [Setting]>) -> Result<Sent, String> {
    let refused = || format!("a display cannot send {}", message.repr());
    let kind = message.get("type").and_then(Json::text).unwrap_or_default();
    match kind {
        "setting" => return setting(message, declared),
        "icons" => return icons(message),
        "text_size" => return text_size(message).ok_or_else(refused),
        "click" | "input" | "page" | "turn" | "seen" => {}
        _ => return Err(refused()),
    }
    let plugin = message.get("plugin");
    let Some(plugin) = plugin.and_then(Json::text).filter(|name| knows(name)).map(str::to_owned) else {
        return Err(format!("there is no plugin {}", repr(plugin)));
    };
    if kind == "turn" {
        return message.get("on").and_then(Json::truth).map(|on| Sent::Turn { plugin, on }).ok_or_else(refused);
    }
    if kind == "seen" {
        return Ok(Sent::Seen { plugin });
    }
    let id = sendable(message.get("id"), LONGEST_ID).ok_or_else(refused)?;
    match kind {
        "click" => Some(Sent::Click { plugin, id }),
        "input" => sendable(message.get("text"), LONGEST_TYPED).map(|text| Sent::Input { plugin, id, text }),
        _ => message.get("offset").and_then(Json::whole).filter(|offset| (0..=BIGGEST).contains(offset)).map(|offset| Sent::Page { plugin, id, offset }),
    }
    .ok_or_else(refused)
}

fn icons(message: &Json) -> Result<Sent, String> {
    let fits = |id: &Json| id.whole().filter(|id| (1..=BIGGEST).contains(id));
    let ids = message.get("ids").and_then(Json::list).filter(|ids| (1..=MOST_WANTED).contains(&ids.len()));
    let ids: Option<Vec<i64>> = ids.and_then(|ids| ids.iter().map(fits).collect());
    ids.map(Sent::Icons).ok_or_else(|| format!("icons needs ids, a list of 1 to {MOST_WANTED} whole numbers from 1"))
}

fn text_size(message: &Json) -> Option<Sent> {
    match message.get("size")? {
        Json::Null => Some(Sent::TextSize(None)),
        Json::Bool(true) => Some(Sent::TextSize(Some(1.0))), // as Python, which counts it as 1
        size @ (Json::Whole(_) | Json::Fraction(_)) => size.number().filter(|size| *size > 0.0 && *size < 1000.0).map(|size| Sent::TextSize(Some(size))),
        _ => None,
    }
}

fn setting<'a>(message: &Json, declared: impl Fn(&str) -> Option<&'a [Setting]>) -> Result<Sent, String> {
    let (owner, name, given) = (message.get("owner"), message.get("name"), message.get("value"));
    let Some((owner, settings)) = owner.and_then(Json::text).and_then(|owner| Some((owner, declared(owner)?))) else {
        return Err(format!("there are no settings of {}", repr(owner)));
    };
    // Also a `local` one on a host that is not on the player's own computer has none
    let Some(setting) = name.and_then(Json::text).and_then(|name| settings.iter().find(|one| one.name == name)) else {
        return Err(format!("{owner} has no setting {} here", repr(name)));
    };
    let name = setting.name.clone();
    let value = given.and_then(of_json).filter(|value| setting.fit(value).is_some());
    let half = setting.kind == Type::Text && matches!(given, Some(Json::HalfLetter(_)));
    if value.is_none() && !half {
        return Err(format!("{owner}'s {name} must be {}, not {}", setting.allowed(), repr(given)));
    }
    let chosen = |value: &Value| matches!(value, Value::Text(chosen) if FONT_SETS.contains(&chosen.as_str()));
    if (owner, name.as_str()) == (CORE, "font_set") && !value.as_ref().is_some_and(chosen) {
        return Err(format!("{owner}'s {name} must be {FONT_SET_CHOICES}, not {}", repr(given)));
    }
    Ok(Sent::Setting { owner: owner.to_owned(), name, value })
}

/// The core's setting `font_set` as the engine takes it, and why it is not used, if so. Follows `font_set_of`.
pub fn font_set_of(value: Option<&Value>) -> (String, Option<String>) {
    let quoted = match value {
        None => return ("auto".to_owned(), None),
        Some(Value::Text(chosen)) if FONT_SETS.contains(&chosen.as_str()) => return (chosen.clone(), None),
        Some(Value::Text(other)) => repr_text(other),
        Some(other) => as_json(other).repr(),
    };
    ("auto".to_owned(), Some(format!("settings/core.yaml: font_set must be {FONT_SET_CHOICES}, not {quoted}; auto is used")))
}
