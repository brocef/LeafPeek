//! The time of day where the player lives.

use jiff::Timestamp;
use jiff::tz::TimeZone;
use telling::logs::Moment;

/// How many seconds the zone's clocks are ahead of UTC at this moment, in seconds since 1970. The package's calendar ends some hours before the year 9999 does, and
/// its last moment then speaks for those hours.
pub fn ahead(zone: &TimeZone, time: i64) -> Option<i64> {
    let time = time.clamp(Timestamp::MIN.as_second(), Timestamp::MAX.as_second());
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
    /// The web library's `formats.test.ts` reads the same file.
    #[test]
    fn clocks_are_written_as_in_the_cases_shared_with_the_web_library() {
        use types::Json;
        use types::ui::Number;
        use types::ui::format::{Zone, clock_text};

        let file = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/ui_parts/formats.json");
        let shared = Json::parse(&std::fs::read_to_string(file).unwrap()).unwrap();
        let clocks = shared.get("clocks").and_then(Json::list).unwrap();
        assert!(clocks.len() >= 12);
        for case in clocks {
            let text = |name| case.get(name).and_then(Json::text).unwrap();
            let time = case.get("time").unwrap();
            let time = time.whole().map(Number::Whole).or_else(|| time.number().map(Number::Fraction)).unwrap();
            let zone = TimeZone::get(text("zone")).unwrap();
            let ahead = |time| ahead(&zone, time);
            let zone = if text("zone") == "UTC" { Zone::Utc } else { Zone::Ahead(&ahead) };
            assert_eq!(clock_text(time, zone), text("text"));
        }
    }
}
