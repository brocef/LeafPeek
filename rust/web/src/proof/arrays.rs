//! The arrays and numbers of a book of single functions.
//!
//! An array stands there as `{"array": <base64 of its bytes, row by row>, "shape": […], "kind": "u1"}` with NumPy's names of the kinds, low bytes
//! first, or, packed, with `"zlib": <base64 of the packed bytes>` in the place of `"array"` (`tools/answers_packed.py`); and a number with a fraction as `{"f64": <16 hexadecimal digits of its bits>}`.

use picture::{Mask, Pixels};
use serde_json::{Value, json};

const DIGITS: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

/// The bytes behind a text in base64.
pub fn from_base64(text: &str) -> Option<Vec<u8>> {
    let text = text.trim_end_matches('=').as_bytes();
    let mut bytes = Vec::with_capacity(text.len() * 3 / 4);
    let (mut held, mut bits) = (0u32, 0);
    for letter in text {
        let six = DIGITS.iter().position(|digit| digit == letter)?;
        (held, bits) = (held << 6 | six as u32, bits + 6);
        if bits >= 8 {
            bits -= 8;
            bytes.push((held >> bits) as u8);
            held &= (1 << bits) - 1;
        }
    }
    Some(bytes)
}

fn to_base64(bytes: &[u8]) -> String {
    let mut text = String::with_capacity(bytes.len().div_ceil(3) * 4);
    for three in bytes.chunks(3) {
        let held = three.iter().fold(0, |held, &byte| held << 8 | u32::from(byte)) << (8 * (3 - three.len()));
        for at in 0..4 {
            let digit = DIGITS.get((held >> (18 - 6 * at) & 63) as usize).copied().unwrap_or_default();
            text.push(if at <= three.len() { char::from(digit) } else { '=' });
        }
    }
    text
}

/// An array of a book.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Array {
    pub shape: Vec<usize>,
    pub kind: String,
    pub bytes: Vec<u8>,
}

impl Array {
    /// None when it is no array, or its bytes do not fit its shape.
    pub fn of(value: &Value) -> Option<Self> {
        let shape = value.get("shape")?.as_array()?.iter().map(|side| Some(side.as_u64()? as usize)).collect::<Option<Vec<_>>>()?;
        let kind = value.get("kind")?.as_str()?.to_string();
        let size: usize = kind.get(1..)?.parse().ok()?;
        let length = shape.iter().product::<usize>() * size;
        let bytes = match value.get("zlib") {
            Some(packed) => miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(&from_base64(packed.as_str()?)?, length).ok()?,
            None => from_base64(value.get("array")?.as_str()?)?,
        };
        (length == bytes.len()).then_some(Self { shape, kind, bytes })
    }

    /// Of one value for each pixel, such as a mask or a grey picture; and of three, such as colours.
    pub fn from_pixels<const N: usize>(pixels: &Pixels<N>) -> Self {
        let mut shape = vec![pixels.height(), pixels.width()];
        if N > 1 {
            shape.push(N);
        }
        Self { shape, kind: "u1".to_string(), bytes: pixels.view().rows().flatten().flatten().copied().collect() }
    }

    pub fn from_f32(shape: Vec<usize>, numbers: &[f32]) -> Self {
        Self { shape, kind: "f4".to_string(), bytes: numbers.iter().flat_map(|number| number.to_le_bytes()).collect() }
    }

    pub fn from_f64(shape: Vec<usize>, numbers: &[f64]) -> Self {
        Self { shape, kind: "f8".to_string(), bytes: numbers.iter().flat_map(|number| number.to_le_bytes()).collect() }
    }

    /// Of a mask, as NumPy's true and false.
    pub fn from_marks(mask: &Mask) -> Self {
        let marks = Self::from_pixels(mask);
        Self { kind: "b1".to_string(), bytes: marks.bytes.iter().map(|&value| u8::from(value != 0)).collect(), ..marks }
    }

    /// In the book's form.
    pub fn written(&self) -> Value {
        json!({"array": to_base64(&self.bytes), "shape": self.shape, "kind": self.kind})
    }

    pub fn pixels<const N: usize>(&self) -> Option<Pixels<N>> {
        let (&height, &width) = (self.shape.first()?, self.shape.get(1)?);
        let values = self.shape.get(2).copied().unwrap_or(1);
        if values != N || self.shape.len() > 3 || !matches!(self.kind.as_str(), "u1" | "b1") {
            return None;
        }
        Pixels::new(height, width, self.bytes.as_chunks::<N>().0.to_vec())
    }

    /// Its values as numbers, whatever their kind.
    pub fn numbers(&self) -> Option<Vec<f64>> {
        fn each<const N: usize>(bytes: &[u8], number: fn([u8; N]) -> f64) -> Vec<f64> {
            bytes.as_chunks::<N>().0.iter().map(|&bytes| number(bytes)).collect()
        }
        Some(match self.kind.as_str() {
            "u1" | "b1" => self.bytes.iter().map(|&byte| f64::from(byte)).collect(),
            "i4" => each(&self.bytes, |bytes| f64::from(i32::from_le_bytes(bytes))),
            "i8" => each(&self.bytes, |bytes| i64::from_le_bytes(bytes) as f64),
            "f4" => each(&self.bytes, |bytes| f64::from(f32::from_le_bytes(bytes))),
            "f8" => each(&self.bytes, f64::from_le_bytes),
            _ => return None,
        })
    }
}

/// The same value with every packed array in the plain form. How bytes are packed differs by the version of zlib, so only what is unpacked is compared. One
/// that cannot be unpacked stays as it is.
pub fn plain(value: Value) -> Value {
    match value {
        Value::Object(fields) if fields.contains_key("zlib") => {
            let packed = Value::Object(fields);
            Array::of(&packed).map_or(packed, |array| array.written())
        }
        Value::Object(fields) => fields.into_iter().map(|(name, one)| (name, plain(one))).collect(),
        Value::Array(all) => all.into_iter().map(plain).collect(),
        other => other,
    }
}

/// A number with a fraction, as a book writes it.
pub fn fraction(number: f64) -> Value {
    json!({ "f64": format!("{:016x}", number.to_bits()) })
}

/// A single number of a book: a whole one, or one with a fraction.
pub fn number(value: &Value) -> Option<f64> {
    match value.get("f64") {
        Some(bits) => Some(f64::from_bits(u64::from_str_radix(bits.as_str()?, 16).ok()?)),
        None => value.as_f64(),
    }
}

#[cfg(test)]
mod tests {
    use picture::Pixels;
    use serde_json::json;

    use super::{Array, fraction, from_base64, number, plain, to_base64};

    #[test]
    fn an_array_is_read_as_python_wrote_it() {
        // base64.b64encode(np.array([[1, -2, 300]], "<i4").tobytes())
        let array = Array::of(&json!({"array": "AQAAAP7///8sAQAA", "shape": [1, 3], "kind": "i4"}));
        assert_eq!(array.and_then(|array| array.numbers()), Some(vec![1.0, -2.0, 300.0]));
        assert_eq!(Array::of(&json!({"array": "AQAAAP7///8sAQAA", "shape": [1, 4], "kind": "i4"})), None);
        assert_eq!((from_base64("TQ=="), from_base64("TWE="), from_base64("T?")), (Some(b"M".to_vec()), Some(b"Ma".to_vec()), None));
        assert_eq!([&b"Man"[..], b"M", b"Ma", b""].map(to_base64), ["TWFu", "TQ==", "TWE=", ""]);
    }

    #[test]
    fn a_packed_array_is_the_same_array() {
        // base64.b64encode(zlib.compress(np.array([[1, -2, 300]], "<i4").tobytes()))
        let packed = |shape: [usize; 2]| json!({"zlib": "eJxjZGBg+Pf//38dRgYGABqpBCo=", "shape": shape, "kind": "i4"});
        assert_eq!(Array::of(&packed([1, 3])).and_then(|array| array.numbers()), Some(vec![1.0, -2.0, 300.0]));
        assert_eq!((Array::of(&packed([1, 4])), Array::of(&packed([1, 2]))), (None, None));
        let found = plain(json!({"a": [1, packed([1, 3])]}));
        assert_eq!(found, json!({"a": [1, {"array": "AQAAAP7///8sAQAA", "shape": [1, 3], "kind": "i4"}]}));
    }

    #[test]
    fn colours_and_masks_keep_their_order() {
        let array = Array { shape: vec![1, 2, 3], kind: "u1".to_string(), bytes: vec![1, 2, 3, 4, 5, 6] };
        assert_eq!(array.pixels::<3>(), Pixels::new(1, 2, vec![[1, 2, 3], [4, 5, 6]]));
        assert_eq!(array.pixels::<1>(), None);
        assert_eq!(array.pixels::<3>().map(|pixels| Array::from_pixels(&pixels)), Some(array));
    }

    #[test]
    fn a_fraction_keeps_every_bit() {
        assert_eq!(fraction(75.53), json!({"f64": "4052e1eb851eb852"}));
        assert_eq!((number(&fraction(0.1 + 0.2)), number(&json!(7))), (Some(0.1 + 0.2), Some(7.0)));
    }
}
