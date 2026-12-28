//! The time of day where the player lives.

use jiff::Timestamp;
use jiff::tz::TimeZone;
use telling::logs::Moment;

/// How many seconds the zone's clocks are ahead of UTC at this moment, in seconds since 1970; None far outside of the calendar.
pub fn ahead(zone: &TimeZone, time: i64) -> Option<i64> {
    Some(zone.to_offset(Timestamp::from_second(time).ok()?).seconds().into())
}

pub fn moment(zone: &TimeZone, seconds: f64) -> Moment {
    Moment { seconds, offset: (ahead(zone, seconds.floor() as i64).unwrap_or(0) / 60) as i32 }
}

#[cfg(all(test, unix))]
#[allow(clippy::unwrap_used)]
mod tests {
    use super::*;

    /// Python's own answers of `datetime.now().astimezone().isoformat(timespec="seconds")`.
    #[test]
    fn a_time_is_written_as_python_writes_it() {
        for (zone, seconds, written) in [
            ("Asia/Kolkata", 1_798_376_287.9, "2026-12-27T18:28:07+05:30"),
            ("America/St_Johns", 1_798_376_287.5, "2026-12-27T09:28:07-03:30"),
            ("UTC", 1_798_376_287.0, "2026-12-27T12:58:07+00:00"),
            ("America/New_York", 1_772_953_199.0, "2026-03-08T01:59:59-05:00"),
            ("America/New_York", 1_772_953_200.0, "2026-03-08T03:00:00-04:00"),
            ("America/New_York", 1_793_511_000.0, "2026-11-01T01:30:00-04:00"),
            ("America/New_York", 1_793_514_600.0, "2026-11-01T01:30:00-05:00"),
            ("Australia/Lord_Howe", 1_775_314_799.0, "2026-04-05T01:59:59+11:00"),
            ("Australia/Lord_Howe", 1_775_314_800.0, "2026-04-05T01:30:00+10:30"),
        ] {
            assert_eq!(moment(&TimeZone::get(zone).unwrap(), seconds).iso(), written);
        }
    }
}
