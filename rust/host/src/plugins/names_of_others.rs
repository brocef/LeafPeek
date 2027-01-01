//! What LeafPeek reads that holds other players' names, and the one switch that says whether a plugin from a file gets it (docs/design.md, section on plugins).
//!
//! **Two values hold such names:** a player's shop, with its seller and its title, and the window "Character Info". **They reach a plugin by three ways,** and whoever turns the switch turns all three:
//!
//! 1. What is read: the state and the event `value_changed`. Whatever goes to a plugin from a file passes `NamesOfOthers::keep_out_of_a_state` or `keep_out_of_an_event` first (`running.rs`).
//! 2. What LeafPeek's own plugin has kept, of which one that stands in for it can get a copy: a store of the Market Analyzer's holds sellers. No copy is offered then (`Loaded::copying`), which goes by the panels that the own plugin reads.
//! 3. What a page hands a plugin (`reader.hand`): LeafPeek does not know what is in it, and the official site hands Party Quester the names of the party. Nothing of it is passed on then. The page is told so, and so is the plugin's own log.
//!
//! **Looked at and without names** (2026-12-31): the texts of `problem`, which are LeafPeek's own; the settings that a stand-in takes over; places, the parts that do not read, and the game's tables. LeafPeek reads no chat and no guild, tells
//! no plugin the title of a window or a share, and none what another one draws. A new value of a reader has to be sorted in `rust/host/tests/names_of_others.rs`. A plugin of LeafPeek's own must keep nothing of what a page handed it: the second way
//! would not notice, since no panel tells of it.

use std::collections::BTreeSet;

use types::{Json, Object};

/// Whether plugins from files get them.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NamesOfOthers {
    /// Such a plugin gets the shop's rows, items and prices, with seller and title as if they did not read, and never "Character Info".
    Hidden,
    /// It gets both whole when it reads them. The list that the player sees before loading says so, and pressing "Load" is their leave.
    Shown,
}

/// The switch. `Hidden` until the project's owner has decided.
///
/// Whoever turns it to `Shown` gives nobody a name yet: what the player agreed to is kept with each plugin and compared at each start (`Loaded::not_agreed`). One that was loaded while this stood at `Hidden`, and that would now get names,
/// stays off until the player has agreed. One that never asks for them (`Loaded::sees_names`) goes on as with `Hidden`, also with what a page hands over.
pub const NAMES_OF_OTHERS: NamesOfOthers = NamesOfOthers::Hidden;

/// The values that hold a name, each with its panel's name, which is the same. `None`: nothing of it is passed on. Else the fields that hold one, and what stands there when they do not read.
const HOLD_NAMES: [(&str, Option<Fields>); 2] = [
    ("player_shop", Some(&[("title", Instead::Nothing), ("seller", Instead::Nothing), ("seller_unread", Instead::Reason), ("seller_letters", Instead::NoLetters)])),
    ("character_info", None),
];

/// The fields of a value that hold one, by their names.
type Fields = &'static [(&'static str, Instead)];

/// What a field says in place of a name.
#[derive(Debug, Clone, Copy)]
enum Instead {
    Nothing,
    NoLetters,
    /// Why the seller does not read. One that did read is said to be in view and unread, as a name that the game cuts off.
    Reason,
}

fn fields_of(value: &mut Json) -> Option<&mut Object> {
    if let Json::Object(fields) = value { Some(fields) } else { None }
}

/// Leaves the names out of values by their names. An entry can be the value itself, as in an event, or have it as `value`, as in a state.
fn without_names(values: &mut Object, in_a_state: bool) {
    for (name, fields) in HOLD_NAMES {
        let Some(fields) = fields else {
            _ = values.remove(name);
            continue;
        };
        let value = values.get_mut(name).and_then(|one| if in_a_state { fields_of(one)?.get_mut("value") } else { Some(one) });
        let Some(value) = value.and_then(fields_of) else { continue };
        for (field, instead) in fields {
            let Some(said) = value.get_mut(field) else { continue };
            match instead {
                Instead::Nothing => *said = Json::Null,
                Instead::NoLetters => *said = Json::List(Vec::new()),
                Instead::Reason if said.is_null() => *said = "in_view".into(),
                Instead::Reason => {}
            }
        }
    }
}

impl NamesOfOthers {
    /// Leaves them out of a message with a state. What does not read has no name in it, but nothing at all is said of "Character Info".
    pub fn keep_out_of_a_state(self, state: &mut Object) {
        if self == Self::Shown {
            return;
        }
        if let Some(values) = state.get_mut("values").and_then(fields_of) {
            without_names(values, true);
        }
        if let Some(Json::List(unread)) = state.get_mut("unread") {
            let whole = |reader: &str| HOLD_NAMES.iter().any(|(name, fields)| fields.is_none() && *name == reader);
            unread.retain(|part| part.get("reader").and_then(Json::text).is_some_and(|reader| !whole(reader)));
        }
    }

    /// Leaves them out of an event, as its message holds it. False when nothing is left to tell.
    pub fn keep_out_of_an_event(self, event: &mut Json) -> bool {
        if self == Self::Shown || event.get("kind").and_then(Json::text) != Some("value_changed") {
            return true;
        }
        let Some(data) = fields_of(event).and_then(|event| event.get_mut("data")).and_then(fields_of) else { return true };
        for side in ["old", "new"] {
            if let Some(values) = data.get_mut(side).and_then(fields_of) {
                without_names(values, false);
            }
        }
        data.get("new").and_then(Json::object).is_none_or(|new| !new.is_empty())
    }

    /// Whether a page may hand such a plugin anything.
    pub fn may_be_handed(self) -> bool {
        self == Self::Shown
    }

    /// Whether a plugin that names these panels and events gets to see such names.
    pub fn seen_with(self, reads: Option<&BTreeSet<String>>, events: &[String]) -> bool {
        self == Self::Shown
            && (may_keep_names(reads)
                || events.iter().any(|event| event == "value_changed" || HOLD_NAMES.iter().any(|(name, _)| event.strip_prefix("value_changed:") == Some(name))))
    }
}

/// Whether one of these panels tells such names. What a plugin of LeafPeek's own keeps can hold them then. None: it reads everything.
pub fn may_keep_names(reads: Option<&BTreeSet<String>>) -> bool {
    reads.is_none_or(holds_names)
}

fn holds_names(reads: &BTreeSet<String>) -> bool {
    HOLD_NAMES.iter().any(|(name, _)| reads.contains(*name))
}
