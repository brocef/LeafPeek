//! What LeafPeek says of a picture, and how it is written down in an answer book.
//!
//! An answer book holds, for each picture, what Python read from it (docs/work, the item "Rust trial"). The types here turn into the same JSON:
//! an object by the names of its fields, a list where Python has a tuple, and a number with a fraction as the 16 hexadecimal digits of its bits,
//! so that "equal" in a book means equal to the last bit.

mod bits;
mod channel;
mod readings;
mod repr;
mod shop;

pub use channel::ChannelWindow;
pub use readings::{Analysis, Fact, Place, ReadArea, Reading, Unread, UnreadPart, Value};
pub use repr::{repr_of, repr_of_fraction, repr_of_letters};
pub use shop::{Shop, ShopItem};
