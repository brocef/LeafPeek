//! What LeafPeek says of a picture, and how it is written down in an answer book.
//!
//! An answer book holds, for each picture, what Python read from it (docs/work, the item "Rust trial"). The types here turn into the same JSON:
//! an object by the names of its fields, a list where Python has a tuple, and a number with a fraction as the 16 hexadecimal digits of its bits,
//! so that "equal" in a book means equal to the last bit.

mod bits;
mod channel;
mod inventory;
mod player_shop;
mod readings;
mod shop;

pub use channel::ChannelWindow;
pub use inventory::{Inventory, Slot};
pub use player_shop::{PlayerShop, PlayerShopRow};
pub use readings::{Analysis, Fact, Place, ReadArea, Reading, Unread, UnreadPart, Value};
pub use shop::{Shop, ShopItem};
