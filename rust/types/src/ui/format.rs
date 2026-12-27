//! How a display writes numbers, prices and times: in English (United States) style, rounding half away from zero on the number's shortest decimal form,
//! so that 2.675 counts as that and not as the binary fraction just below it. Follows the last part of `leafpeek/host/ui_parts.py`.

use super::Number;
use super::check::{EARLIEST_TIME, LATEST_TIME};

/// A number that was rounded: whether it is below 0, its digits before the point and those after it.
struct Rounded {
    below: bool,
    whole: String,
    rest: String,
}

/// Rounded half away from zero, never to −0. Follows `_rounded`.
fn rounded(number: Number, decimals: usize) -> Rounded {
    let text = match number {
        Number::Whole(number) => number.to_string(),
        Number::Fraction(number) => number.to_string(), // all digits, without an exponent, and the fewest that say this number
    };
    let (below, text) = text.strip_prefix('-').map_or((false, text.as_str()), |rest| (true, rest));
    let (whole, rest) = text.split_once('.').unwrap_or((text, ""));
    let mut digits: Vec<u8> = whole.bytes().chain(rest.bytes().chain(std::iter::repeat(b'0')).take(decimals)).collect();
    if rest.as_bytes().get(decimals).is_some_and(|&next| next >= b'5') {
        let nines = digits.iter().rev().take_while(|&&digit| digit == b'9').count();
        let from = digits.len() - nines;
        let (kept, last) = digits.split_at_mut(from);
        last.fill(b'0');
        match kept.last_mut() {
            Some(digit) => *digit += 1,
            None => digits.insert(0, b'1'),
        }
    }
    let rest = digits.split_off(digits.len().saturating_sub(decimals));
    let text = |digits: Vec<u8>| digits.into_iter().map(char::from).collect::<String>();
    let below = below && digits.iter().chain(&rest).any(|&digit| digit != b'0');
    Rounded { below, whole: text(digits), rest: text(rest) }
}

/// With a comma after every three digits, counted from the end.
fn grouped(digits: &str) -> String {
    let mut found = String::new();
    for (at, digit) in digits.char_indices() {
        if at > 0 && (digits.len() - at).is_multiple_of(3) {
            found.push(',');
        }
        found.push(digit);
    }
    found
}

/// 1234.5 is "1,235"; with 2 decimals, "1,234.50".
pub fn number_text(number: impl Into<Number>, decimals: usize) -> String {
    let found = rounded(number.into(), decimals);
    let (sign, point) = (if found.below { "-" } else { "" }, if decimals > 0 { "." } else { "" });
    format!("{sign}{}{point}{}", grouped(&found.whole), found.rest)
}

/// Whole mesos with separators: "1,380,000".
pub fn exact_price(price: impl Into<Number>) -> String {
    number_text(price, 0)
}

/// Three significant figures with K, M or B: 744K, 1.38M; under 1,000, the whole mesos. Rounded on the exact figure.
pub fn short_price(price: impl Into<Number>) -> String {
    let Rounded { below, whole, .. } = rounded(price.into(), 0);
    let sign = if below { "-" } else { "" };
    let mut figures = whole.len() - 1; // the power of ten of its first digit
    if figures < 3 {
        return format!("{sign}{whole}");
    }
    let (first, rest) = whole.split_at(3);
    let mut kept: u64 = first.parse().unwrap_or_default();
    if rest.starts_with(|next: char| next >= '5') {
        kept += 1;
    }
    if kept >= 1000 {
        // 999,500 rounds up to 1,000,000
        (figures, kept) = (figures + 1, kept / 10);
    }
    let unit = (figures / 3).min(3);
    let letter = ["", "K", "M", "B"].get(unit).copied().unwrap_or_default();
    let before = figures - 3 * unit + 1; // how many digits stand before the point
    let digits = kept.to_string();
    if before >= 3 {
        return format!("{sign}{}{letter}", grouped(&(digits + &"0".repeat(before - 3))));
    }
    let (whole, rest) = digits.split_at(before);
    format!("{sign}{whole}.{rest}{letter}")
}

pub fn price_text(price: impl Into<Number>, approx: bool) -> String {
    format!("{}{}", if approx { "~" } else { "" }, short_price(price))
}

/// "744K – 1.38M"; `approx` puts ~ before it.
pub fn price_range_text(low: impl Into<Number>, high: impl Into<Number>, approx: bool) -> String {
    format!("{} – {}", price_text(low, approx), short_price(high))
}

/// How long ago: whole seconds under a minute ("53 s ago"), then minutes, hours and days, each rounded down.
pub fn age_text(seconds: impl Into<Number>) -> String {
    let whole = floor(seconds.into()).max(0);
    let (size, unit) = [(86_400, "d"), (3_600, "h"), (60, "min")].into_iter().find(|(size, _)| whole >= *size).unwrap_or((1, "s"));
    format!("{} {unit} ago", whole / size)
}

fn floor(number: Number) -> i64 {
    match number {
        Number::Whole(number) => number,
        Number::Fraction(number) => number.floor() as i64,
    }
}

/// The time zone in which a moment is written.
#[derive(Clone, Copy)]
pub enum Zone<'a> {
    Utc,
    /// One whose name this computer does not know: the moment is then written in UTC, and says so.
    Unknown,
    /// How many seconds its clocks are ahead of UTC at a moment (seconds since 1970, UTC). None where the system cannot tell.
    Ahead(&'a dyn Fn(i64) -> Option<i64>),
}

/// A moment (seconds since 1970, UTC, in the years 1 to 9999) as date and time to the minute: "2026-12-15 14:03". Within a day of the first or last moment
/// of those years it is written in UTC followed by " UTC"; so is any moment that the system cannot put in the zone.
pub fn clock_text(time: impl Into<Number>, zone: Zone) -> String {
    let whole = floor(time.into());
    let far = !(EARLIEST_TIME + 86_400..=LATEST_TIME - 86_400).contains(&whole);
    let ahead = match zone {
        Zone::Utc => return date_and_time(whole),
        Zone::Ahead(ahead) if !far => ahead(whole),
        _ => None,
    };
    ahead.map_or_else(|| date_and_time(whole) + " UTC", |ahead| date_and_time(whole + ahead))
}

/// By the calendar that is counted back before its beginning, as Python's.
fn date_and_time(seconds: i64) -> String {
    let (days, rest) = (seconds.div_euclid(86_400), seconds.rem_euclid(86_400));
    // Years are counted from 1 March of the year 0, so that a leap day is the last of its year; 146,097 days are 400 years.
    let days = days + 719_468;
    let (era, day) = (days.div_euclid(146_097), days.rem_euclid(146_097));
    let year = (day - day / 1_460 + day / 36_524 - day / 146_096) / 365;
    let day = day - (365 * year + year / 4 - year / 100);
    let month = (5 * day + 2) / 153;
    let day = day - (153 * month + 2) / 5 + 1;
    let month = if month < 10 { month + 3 } else { month - 9 };
    let year = year + 400 * era + i64::from(month <= 2);
    format!("{year:04}-{month:02}-{day:02} {:02}:{:02}", rest / 3_600, rest / 60 % 60)
}
