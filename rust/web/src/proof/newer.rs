//! What Rust says of a player's shop and Python never did: whether the button "BUY ITEM" is seen. The books are Python's, so it is put into their shops where Rust
//! reads them, and taken out of Rust's answers before the two are compared. That the button is read rightly, the reader's own tests show.

use serde_json::Value;
use types::Json;

pub const NAME: &str = "buy_item";
/// Beside it in every shop that Python tells of.
const BESIDE: &str = "own_open";

/// A shop as Python has it, with the button not seen.
pub fn with_button(shop: &Json) -> Json {
    let mut shop = shop.clone();
    if let Json::Object(fields) = &mut shop
        && fields.has(BESIDE)
        && !fields.has(NAME)
    {
        fields.set(NAME, false);
    }
    shop
}

/// An answer without the button, wherever a shop stands in it.
pub fn without_button(answer: &mut Value) {
    match answer {
        Value::Array(all) => all.iter_mut().for_each(without_button),
        Value::Object(fields) => {
            if fields.contains_key(BESIDE) {
                fields.remove(NAME);
            }
            fields.values_mut().for_each(without_button);
        }
        _ => {}
    }
}
