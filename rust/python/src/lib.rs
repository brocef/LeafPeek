//! What Python does differently from Rust, where an answer of LeafPeek depends on it: how it writes numbers, texts and JSON, how it adds up, and what
//! it knows of letters. Nothing here is about the game.

pub mod json;
mod letters;
mod numbers;
pub mod pattern;
pub mod random;
pub mod sha256;
mod sums;
mod unicode;

pub use json::{Json, Object};
pub use letters::{apart, case_folded, count, digit, is_alphanumeric, is_digit, is_shown, is_space, lower, split_at, start, together, words};
pub use numbers::{float, general, int, rounded};
pub use sums::sum;
pub use unicode::VERSION as UNICODE;
