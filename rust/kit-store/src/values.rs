//! A statement with its values, as they stand in the room. They are read where they stand, so this needs no memory.
//!
//! Every number has its lowest byte first. The length of the statement in four bytes, the statement in UTF-8, how many values in four bytes. Then each value: one byte that says what it is, and
//! - 0, `null`: nothing more
//! - 1, a number: eight bytes, as JavaScript has every number
//! - 2, a text: its length in four bytes, and the text in UTF-8

use rusqlite::{Statement, types::Null};

use crate::trouble::{Answered, Trouble};

/// The largest whole number up to which JavaScript has every one: `Number.MAX_SAFE_INTEGER`, 2^53 - 1.
pub const LARGEST_WHOLE: i64 = 9_007_199_254_740_991;
/// Bytes of a text that is given or that SQLite makes, and of a statement.
pub const LONGEST: usize = 1_000_000;

const FORM: Trouble = Trouble::refused("The question does not have the form that is agreed.");

pub struct Question<'a> {
    pub sql: &'a str,
    count: usize,
    values: &'a [u8],
}

fn four(from: &mut &[u8]) -> Answered<usize> {
    let (number, rest) = from.split_first_chunk().ok_or(FORM)?;
    *from = rest;
    Ok(u32::from_le_bytes(*number) as usize)
}

fn text<'a>(from: &mut &'a [u8]) -> Answered<&'a str> {
    let length = four(from)?;
    let (text, rest) = from.split_at_checked(length).ok_or(FORM)?;
    *from = rest;
    Ok(std::str::from_utf8(text)?)
}

/// A statement as it may be. SQLite would stop at a zero byte without a word.
pub fn statement(sql: &str) -> Answered<&str> {
    if sql.len() > LONGEST {
        return Err(Trouble::refused("The statement is longer than 1,000,000 bytes."));
    }
    if sql.contains('\0') { Err(Trouble::refused("There is a zero byte in the statement.")) } else { Ok(sql) }
}

impl<'a> Question<'a> {
    pub fn read(mut room: &'a [u8]) -> Answered<Self> {
        let sql = statement(text(&mut room)?)?;
        Ok(Self { sql, count: four(&mut room)?, values: room })
    }

    /// Gives the statement its values. There have to be as many as it asks for.
    pub fn give(&self, to: &mut Statement<'_>) -> Answered<()> {
        if to.parameter_count() != self.count {
            return Err(Trouble::refused("The statement asks for another number of values than were given."));
        }
        let mut left = self.values;
        for at in 1..=self.count {
            let (what, rest) = left.split_first().ok_or(FORM)?;
            left = rest;
            match what {
                0 => to.raw_bind_parameter(at, Null)?,
                1 => {
                    let (number, rest) = left.split_first_chunk().ok_or(FORM)?;
                    left = rest;
                    give_number(to, at, f64::from_le_bytes(*number))?;
                }
                2 => {
                    let text = text(&mut left)?;
                    if text.len() > LONGEST {
                        return Err(Trouble::refused("A text is longer than 1,000,000 bytes."));
                    }
                    to.raw_bind_parameter(at, text)?;
                }
                _ => return Err(FORM),
            }
        }
        if left.is_empty() { Ok(()) } else { Err(FORM) }
    }
}

/// A whole number goes in as a whole one, and -0 as 0. Any other goes in as `real`. One that JavaScript may already have rounded is refused.
fn give_number(to: &mut Statement<'_>, at: usize, number: f64) -> Answered<()> {
    if !number.is_finite() {
        return Err(Trouble::refused("NaN and infinity cannot be kept."));
    }
    if number.fract() != 0.0 {
        return Ok(to.raw_bind_parameter(at, number)?);
    }
    if number.abs() > LARGEST_WHOLE as f64 {
        return Err(Trouble::refused("A whole number is beyond Number.MAX_SAFE_INTEGER."));
    }
    Ok(to.raw_bind_parameter(at, number as i64)?)
}
