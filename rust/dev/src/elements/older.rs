//! What a page needs to know for an overlay that is older than itself (`web/library/src/overlay/older.ts`), and that nothing which an older overlay has is changed.

use types::Json;

use super::described::{entries, is, text};

/// What the absence of something newer can mean to an overlay that does not know it (`without` in elements.json).
const HARMLESS: &str = "harmless";
const PART_GOES: &str = "the part goes";
/// The groups that an older overlay checks by. `old` is not among them: the core turns those forms into new ones, whatever the overlay's version is.
const CHECKED: [&str; 7] = ["limits", "words", "at_the_top", "parts", "objects", "shapes", "view"];
/// What an entry says that changes nothing for an overlay.
const FOR_PEOPLE: [&str; 9] = ["says", "called", "name", "unit", "kit", "type", "since", "without", "beside"];

/// The version in which something came. A word says it as a number, or with its `without`.
pub fn since(entry: &Json) -> i64 {
    entry.whole().or_else(|| entry.get("since")?.whole()).unwrap_or(1)
}

/// Whether a page may leave this out and send the rest.
pub fn is_harmless(entry: &Json) -> bool {
    text(entry, "without") == HARMLESS
}

/// `without` has to be there exactly where it is asked for.
fn check_without(entry: &Json, asked: bool, place: &str) -> Result<(), String> {
    match entry.get("without").map(|said| said.text().unwrap_or_default()) {
        Some(HARMLESS | PART_GOES) if asked => Ok(()),
        None if !asked => Ok(()),
        Some(_) if !asked => Err(format!("{place}: `without` is only for what came later than that in which it stands")),
        _ => Err(format!(
            "{place}: say what it means to an older overlay that this is not there: \"without\": \"{HARMLESS}\", when all that stays says the same as before, or \"without\": \"{PART_GOES}\" (a shape goes \
             whole too). When in doubt, the part goes"
        )),
    }
}

/// The first thing that a page could not send to an older overlay without a wrong meaning, or without its view or drawing being refused.
pub fn check(data: &Json) -> Result<(), String> {
    let elements = || ["parts", "objects", "shapes"].into_iter().flat_map(|group| entries(data, &[group]).map(move |(name, one)| (format!("{group}.{name}"), one)));
    let top = data.get("at_the_top").map(|top| ("at_the_top".to_owned(), top));
    for (place, element) in elements().chain(top) {
        for (name, field) in entries(element, &["fields"]) {
            let place = format!("{place}.{name}");
            check_without(field, since(field) > since(element), &place)?;
            if is_harmless(field) && (is(field, "needed") || is(field, "figure")) {
                return Err(format!("{place}: what is needed, or a value's figure, is not harmless to leave out"));
            }
            if let Some(beside) = field.get("beside") {
                let other = beside.text().and_then(|other| element.get("fields")?.get(other));
                if other.is_none_or(|other| other.get("beside").is_some()) {
                    return Err(format!("{place}: beside names no field of the same element that stands by itself"));
                }
            }
        }
    }
    let frame = || entries(data, &["view"]).flat_map(|(place, object)| entries(object, &["fields"]).map(move |(name, field)| (format!("view.{place}.{name}"), object, field)));
    for (place, object, field) in frame() {
        check_without(field, since(field) > since(object), &place)?;
        if field.get("without").is_some() && !is_harmless(field) {
            return Err(format!(
                "{place}: an older overlay drops this unread and draws the view without it. If that is not harmless, web/library/src/overlay/older.ts has to handle it first"
            ));
        }
    }
    for (list, entry) in entries(data, &["words"]) {
        for (word, came) in entries(entry, &["words"]) {
            let place = format!("words.{list}.{word}");
            let holds = |field: &Json| text(field, "holds") == "word" && text(field, "of") == list && since(field) < since(came);
            if let Some((frame, ..)) = frame().find(|(_, _, field)| holds(field) && text(field, "beyond") == "refused") {
                return Err(format!(
                    "{place}: it stands in the frame of a view ({frame}), and an older overlay refuses a whole view with a word that it does not know. web/library/src/overlay/older.ts has to handle it \
                     first; then this check can let it through"
                ));
            }
            if list == "with_strength" && data.get("words").and_then(|all| all.get("tones")?.get("words")?.get(word)).map(since) != Some(since(came)) {
                return Err(format!("{place}: a tone has a strength from its first version on, or never: older.ts leaves a strength out only together with its tone"));
            }
            let all = || elements().flat_map(|(_, element)| entries(element, &["fields"])).map(|(_, field)| field).filter(|field| holds(field));
            check_without(came, all().next().is_some(), &place)?;
            if is_harmless(came) && all().any(|field| is(field, "needed")) {
                return Err(format!("{place}: a field that is needed holds it, so it is not harmless to leave out"));
            }
        }
    }
    check_prints(data)
}

/// Each version of the description has its print in elements.json, so that nobody changes by mistake what an older overlay goes by.
fn check_prints(data: &Json) -> Result<(), String> {
    for version in 1..=since(data.get("version").unwrap_or(&Json::Null)) {
        let print = print(data, version);
        if data.get("prints").map(|prints| text(prints, &version.to_string())) != Some(print.as_str()) {
            return Err(format!(
                "version {version} is not what its print in `prints` says; it would be {print}.\n- If no release has version {version} yet, write \"{version}\": \"{print}\" there.\n- If one has it, take the \
                 change back: overlays with that version are with players. Something new gets the next version as its `since`. A limit cannot rise, since an older overlay refuses a whole drawing beyond its own \
                 number: give the new element a limit of its own, or let web/library/src/overlay/older.ts handle the older number first"
            ));
        }
    }
    Ok(())
}

/// A short sum over all that an overlay of this version checks by, in any order.
fn print(data: &Json, version: i64) -> String {
    let mut lines = Vec::new();
    for group in CHECKED {
        say(data, data.get(group).unwrap_or(&Json::Null), group, version, &mut lines);
    }
    lines.extend(entries(data, &["rules"]).filter(|(_, rule)| since(rule) <= version).map(|(name, rule)| format!("rules.{name}: {}", text(rule, "of"))));
    lines.sort();
    // FNV-1a, whose two numbers these are. It guards against mistakes, not against people
    let sum = lines.join("\n").bytes().fold(0xcbf2_9ce4_8422_2325_u64, |sum, byte| (sum ^ u64::from(byte)).wrapping_mul(0x0100_0000_01b3));
    format!("{sum:016x}")
}

/// Every line that an entry gives, with those inside it. What came after this version gives none.
fn say(data: &Json, entry: &Json, place: &str, version: i64, lines: &mut Vec<String>) {
    let is_a_word = place.starts_with("words.") && place.contains(".words.");
    if (is_a_word || entry.object().is_some()) && since(entry) > version {
        return;
    }
    match entry {
        _ if is_a_word => lines.push(place.to_owned()),
        Json::Object(inner) => {
            lines.push(place.to_owned());
            // A field can have such a name too, and is an object
            for (name, one) in inner.iter().filter(|(name, one)| one.object().is_some() || !FOR_PEOPLE.contains(name)) {
                say(data, one, &format!("{place}.{name}"), version, lines);
            }
        }
        Json::List(forms) if place.ends_with(".either") => {
            let there = |form: &&Json| form.text().and_then(|form| data.get("objects")?.get(form)).is_none_or(|form| since(form) <= version);
            lines.extend(forms.iter().filter(there).map(|form| format!("{place}: {}", form.written())));
        }
        // A limit by its name, too: so `version`, the most that a view's `elements` may be, stays the same line in each version
        other => lines.push(format!("{place}: {}", other.written())),
    }
}
