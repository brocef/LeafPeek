//! What a tone looks like: its mark before a text, its word, and a value's own text. Follows the functions before `Cards` in
//! `leafpeek/host/overlay_layout.py`.

use look::Tone;
use system::Colour;
use types::ui::Shown;
use types::ui::format::{Zone, age_text, clock_text, number_text, price_range_text, price_text};

use crate::ink::ink_of;

/// The tone of this name. The parts and shapes of the view have only names that the look knows.
pub(crate) fn tone_named(name: &str) -> Tone {
    Tone::from_name(name).unwrap_or(Tone::Neutral)
}

/// Strength 0 is drawn neutral.
pub(crate) fn tone_of(tone: Tone, strength: i64) -> Tone {
    if strength == 0 && tone.has_strengths() { Tone::Neutral } else { tone }
}

/// The mark before a toned text: `down` ▼, `up` ▲, `none` nothing; `auto` the tone's own (none for info, neutral and remembered).
pub(crate) fn mark_of(tone: Tone, mark: &str) -> &'static str {
    match mark {
        "down" => "▼",
        "up" => "▲",
        "none" => "",
        _ => tone.look().mark.unwrap_or(""),
    }
}

/// The text after its mark, or alone when there is none.
pub(crate) fn marked(mark: &str, text: &str) -> String {
    if mark.is_empty() { text.to_string() } else { format!("{mark} {text}") }
}

/// What shows the tone of a whole pairs, section, table or chart beside its colour, as `Sign` in the web library's Toned.tsx: the tone's mark, or a
/// word where it has none; nothing for neutral.
pub(crate) fn sign_of(tone: Tone) -> &'static str {
    tone.look().mark.unwrap_or(match tone {
        Tone::Remembered => "remembered",
        Tone::Info => "info",
        _ => "",
    })
}

/// A tone and a mark for a value inside a toned part (a stat, pairs, a table row): the part's tone when its own is neutral, as `inPartTone` in the web
/// library's tone.ts. A value with a tone of its own keeps it. Without `own_mark` the part's mark is left off the value, for a part that draws its mark
/// once itself (pairs, a table row); a mark that the value names (up, down, none) stays.
pub(crate) fn in_part_tone(value: &Shown, part: Tone, own_mark: bool) -> (Tone, &'static str) {
    let own = tone_named(value.tone);
    if part == Tone::Neutral || own != Tone::Neutral {
        return (own, value.mark);
    }
    (part, if !own_mark && value.mark == "auto" { "none" } else { value.mark })
}

/// The colour that a plugin gave, or the tone's.
pub(crate) fn colour_of(tone: Tone, given: Option<&str>) -> Colour {
    given.and_then(|colour| colour.parse().ok()).unwrap_or_else(|| ink_of(tone))
}

/// A value as its text, without its unit; ages are counted from the wall clock `wall`.
pub(crate) fn figure_text(value: &Shown, wall: f64, zone: Zone) -> String {
    if let Some(button) = &value.button {
        button.text.clone()
    } else if let Some(text) = &value.text {
        text.clone()
    } else if let Some(number) = value.number {
        number_text(number, usize::try_from(value.decimals).unwrap_or(0))
    } else if let Some(price) = value.price {
        price_text(price, value.approx)
    } else if let Some((low, high)) = value.price_range {
        price_range_text(low, high, value.approx)
    } else if let Some(time) = value.time {
        if value.time_form == "age" { age_text(wall - time.value()) } else { clock_text(time, zone) }
    } else {
        String::new()
    }
}

/// A value as its text, with the unit after it; a button has none.
pub(crate) fn value_text(value: &Shown, wall: f64, zone: Zone) -> String {
    let found = figure_text(value, wall, zone);
    match value.unit.as_deref() {
        Some(unit) if value.button.is_none() && !unit.is_empty() && !found.is_empty() => format!("{found} {unit}"),
        _ => found,
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use types::Json;

    use super::*;

    /// The web library's `tones.test.tsx` reads the same file.
    #[test]
    fn a_whole_part_s_sign_is_that_of_the_cases_shared_with_the_web_library() {
        let file = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/ui_parts/tones.json");
        let shared = Json::parse(&std::fs::read_to_string(file).unwrap()).unwrap();
        let cases = shared.get("cases").and_then(Json::list).unwrap();
        let text = |case: &Json, name: &str| case.get(name).and_then(Json::text).unwrap().to_owned();
        assert_eq!(cases.len(), Tone::ALL.len());
        for &tone in Tone::ALL {
            let case = cases.iter().find(|case| Tone::from_name(&text(case, "tone")) == Some(tone)).unwrap();
            assert_eq!(sign_of(tone), text(case, "sign"), "{tone:?}");
        }
    }
}
