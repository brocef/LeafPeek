//! What Rust says of a player's shop and Python never did: whether the buttons "BUY ITEM" and "SELLER INFO" are seen, and what is seen of a seller's name that does not
//! read. The books are Python's, so these fields are put into their shops where Rust reads them, and taken out of Rust's answers before the two are compared. That
//! they are right, the reader's own tests show.

use serde_json::Value;
use types::Json;

/// Each with what stands for it where nothing is known.
pub const NEWER: [(&str, Json); 4] =
    [("buy_item", Json::Bool(false)), ("seller_unread", Json::Null), ("seller_letters", Json::List(Vec::new())), ("seller_info", Json::Bool(false))];
/// Beside them in every shop that Python tells of.
const BESIDE: &str = "own_open";

/// The cases of the book `ground` in which Python takes a label whose letters are less than 4 pixels high, and what Rust says of each.
pub const SMALL_LABELS: [&str; 3] = ["check_shape: size 0", "check_shape: size -1", "check_shape: size 0.5"];
pub const TOO_SMALL: &str = r#"{"wrong": "shape 1, label: size is below 4"}"#;

/// A shop as Python has it, with the fields that it lacks.
pub fn with_newer(shop: &Json) -> Json {
    let mut shop = shop.clone();
    if let Json::Object(fields) = &mut shop
        && fields.has(BESIDE)
    {
        for (name, nothing) in NEWER {
            if !fields.has(name) {
                fields.set(name, nothing);
            }
        }
    }
    shop
}

/// An answer without them, wherever a shop stands in it.
pub fn without_newer(answer: &mut Value) {
    match answer {
        Value::Array(all) => all.iter_mut().for_each(without_newer),
        Value::Object(fields) => {
            if fields.contains_key(BESIDE) {
                NEWER.iter().for_each(|(name, _)| drop(fields.remove(*name)));
            }
            fields.values_mut().for_each(without_newer);
        }
        _ => {}
    }
}
