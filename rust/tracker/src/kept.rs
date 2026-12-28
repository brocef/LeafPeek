//! Whether a kept session holds only values of the right kind, so that one that cannot be used is refused when it is read rather than failing at a
//! later drawing. Follows `_check` in `main.py`.
//!
//! Python also takes whole numbers beyond 64 bits, a text with half a letter in it, and what is nested deeper than `types::Json` reads. LeafPeek never wrote one,
//! and here such a session is refused as a damaged one is: the file is kept.

use types::Json;

/// The first number that 64 bits cannot hold.
const BEYOND: f64 = 9_223_372_036_854_775_808.0;

/// What a kept session holds.
pub struct Kept<'a> {
    pub started: &'a str,
    /// Can be negative: sessions saved by older versions could have such a one.
    pub seconds: f64,
    /// EXP gained less lost.
    pub net: i64,
    pub exp_lost: i64,
    pub mesos: i64,
    pub items: &'a [Json],
}

/// None unless every value is of the right kind.
pub fn check(saved: &Json) -> Option<Kept<'_>> {
    let whole = |name| saved.get(name).and_then(Json::whole);
    let seconds = saved.get("seconds").and_then(Json::number).filter(|seconds| seconds.abs() < BEYOND)?;
    let exp_lost = whole("exp_lost")?;
    let items = saved.get("items").and_then(Json::list)?;
    let right = saved.get("ended").is_none_or(|ended| ended.text().is_some()) && items.iter().all(is_item);
    let started = saved.get("started").and_then(Json::text).filter(|_| right)?;
    Some(Kept { started, seconds, net: whole("exp")?.checked_sub(exp_lost)?, exp_lost, mesos: whole("mesos")?, items })
}

fn is_whole(value: &Json) -> bool {
    value.whole().is_some()
}

fn is_item(item: &Json) -> bool {
    let its = item.get("name").is_some_and(|name| name.text().is_some()) && item.get("count").is_some_and(is_whole);
    let id = item.get("game_id").is_none_or(|id| id.is_null() || is_whole(id));
    let parts = item.get("tabs").map_or(Some(std::slice::from_ref(item)), Json::list);
    its && id && parts.is_some_and(|parts| !parts.is_empty() && parts.iter().all(is_part))
}

fn is_part(part: &Json) -> bool {
    let whole_or_none = |name| part.get(name).is_none_or(is_whole);
    part.get("tab").is_none_or(|tab| tab.text().is_some()) && whole_or_none("used") && whole_or_none("by_messages") && part.get("count").is_some_and(is_whole)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A limit that Python does not have, so no answer book can hold it.
    #[test]
    fn seconds_that_64_bits_cannot_hold_are_refused() -> Result<(), String> {
        for (seconds, right) in [("9223372036854774784", true), ("-9.223372036854774e18", true), ("9223372036854775808", false), ("-1e19", false), ("1e300", false), ("NaN", false)]
        {
            let saved = Json::parse(&format!(r#"{{"started": "", "seconds": {seconds}, "exp": 0, "exp_lost": 0, "mesos": 0, "items": []}}"#))?;
            assert_eq!(check(&saved).is_some(), right, "{seconds}");
        }
        Ok(())
    }
}
