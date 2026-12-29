//! What LeafPeek says of a picture, and how it is written down in an answer book.
//!
//! An answer book holds, for each picture, what Python read from it (docs/work, the item "Rust trial"). The types here turn into the same JSON:
//! an object by the names of its fields, a list where Python has a tuple, and a number with a fraction as the 16 hexadecimal digits of its bits,
//! so that "equal" in a book means equal to the last bit.

mod bits;
pub mod broke;
mod channel;
mod character_info;
mod descriptions;
pub mod dragged_item;
mod events;
mod gains;
mod inventory;
mod json;
mod json_reader;
mod maps;
mod player_shop;
pub mod protocol;
mod readings;
mod record;
mod repr;
pub mod rules;
mod shop;
mod to_sell;
pub mod ui;

pub use channel::ChannelWindow;
pub use character_info::CharacterInfo;
pub use descriptions::{Description, Equipment, EquipmentNumbers, Gender, Stat};
pub use dragged_item::{DraggedItem, Fitting};
pub use events::{Accepted, Data, Event, Snapshot, Values};
pub use gains::{GainKind, GainLine};
pub use inventory::{Inventory, Slot};
pub use json::{Json, Object};
pub use maps::{Map, MapTitle};
pub use player_shop::{PlayerShop, PlayerShopRow};
pub use python::json::fraction_text;
pub use readings::{Analysis, Fact, Place, ReadArea, Reading, Unread, UnreadPart, Value};
pub use record::{FromJson, Known, ToJson, Word};
pub use shop::{Shop, ShopItem};
pub use to_sell::ToSell;
