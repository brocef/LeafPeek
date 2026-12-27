//! Numbers with a fraction, written as their bits.

use serde::Serializer;
use serde::ser::SerializeMap;

/// Writes `{"f64": "<16 hexadecimal digits>"}`. Decimal digits could hide a difference, or show one that is none.
pub fn f64_as_bits<S: Serializer>(value: &f64, serializer: S) -> Result<S::Ok, S::Error> {
    let mut map = serializer.serialize_map(Some(1))?;
    map.serialize_entry("f64", &format!("{:016x}", value.to_bits()))?;
    map.end()
}
