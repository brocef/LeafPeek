//! When a look is due, and when a picture between two looks fits. It has no clock of its own.

/// Looks a second at most, whatever the player chose, but for `inputs::CHANNEL_RATE`: the rules that ask for a second look were tried up to here.
pub const LOOKS: f64 = 5.0;

/// Seconds from one look to the next, for the pictures a second that the player chose. A number below 0 is no limit.
pub fn between_looks(rate: f64) -> f64 {
    if rate < 0.0 { 1.0 / LOOKS } else { 1.0 / rate.min(LOOKS) }
}

#[cfg(test)]
mod tests {
    use super::between_looks;

    #[test]
    fn looks_are_never_closer_than_at_five_a_second() {
        assert_eq!([1.0, 4.0, 5.0, 6.0, 20.0, -1.0].map(between_looks), [1.0, 0.25, 0.2, 0.2, 0.2, 0.2]);
    }
}
