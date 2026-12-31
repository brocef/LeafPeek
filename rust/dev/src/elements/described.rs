//! Reading the description, and the mistakes in it that nothing would find later.

use types::{Json, Object};

use super::{constants, older, typescript};

/// The groups of elements that have fields, with the words before an element's name in a message.
const GROUPS: [&[&str]; 6] = [&["at_the_top"], &["parts"], &["objects"], &["shapes"], &["old", "parts"], &["old", "shapes"]];
/// What a field can say of itself.
const OF_A_FIELD: [&str; 18] = [
    "from_the_core",
    "holds",
    "of",
    "keys",
    "count",
    "least",
    "most",
    "above",
    "or_null",
    "needed",
    "default",
    "missing",
    "beyond",
    "figure",
    "beside",
    "since",
    "without",
    "says",
];
const BEYOND: [&str; 4] = ["refused", "cut", "first", "passed over"];

pub fn entries<'a>(whole: &'a Json, path: &[&str]) -> impl Iterator<Item = (&'a str, &'a Json)> + use<'a> {
    let found = path.iter().try_fold(whole, |inner, name| inner.get(name));
    found.and_then(Json::object).into_iter().flat_map(Object::iter)
}

pub fn text<'a>(entry: &'a Json, name: &str) -> &'a str {
    entry.get(name).and_then(Json::text).unwrap_or_default()
}

pub fn is(entry: &Json, name: &str) -> bool {
    entry.get(name) == Some(&Json::Bool(true))
}

/// The fields that a plugin may give an element.
pub fn fields_of(element: &Json) -> impl Iterator<Item = (&str, &Json)> {
    entries(element, &["fields"]).filter(|(_, field)| !is(field, "from_the_core"))
}

/// A limit of a field: a number, or the name of one.
pub fn limit<'a>(data: &'a Json, field: &'a Json, name: &str) -> Option<&'a Json> {
    let said = field.get(name)?;
    match said.text() {
        None => Some(said),
        Some("version") => data.get("version"),
        Some(name) => data.get("limits")?.get(name)?.get("is"),
    }
}

pub fn words<'a>(data: &'a Json, list: &'a str) -> impl Iterator<Item = &'a str> {
    entries(data, &["words", list, "words"]).map(|(word, _)| word)
}

/// Every element that has fields, with where it stands.
fn with_fields(data: &Json) -> Vec<(String, &Json)> {
    let mut found = Vec::new();
    for group in GROUPS.into_iter().chain([&["view"][..]]) {
        if group == ["at_the_top"] {
            found.extend(data.get("at_the_top").map(|entry| ("at_the_top".to_owned(), entry)));
        } else {
            found.extend(entries(data, group).map(|(name, entry)| (format!("{}.{name}", group.join(".")), entry)));
        }
    }
    found
}

/// Whether this can be a name in Rust and in TypeScript: small letters, digits and `_`, a letter first.
fn is_a_name(name: &str) -> bool {
    name.starts_with(|letter: char| letter.is_ascii_lowercase()) && name.chars().all(|letter| letter.is_ascii_lowercase() || letter.is_ascii_digit() || letter == '_')
}

/// Whether this can be the name of a type.
fn is_a_type(name: &str) -> bool {
    name.starts_with(|letter: char| letter.is_ascii_uppercase()) && name.chars().all(|letter| letter.is_ascii_alphanumeric())
}

/// Each name that is written into Rust or TypeScript as it stands has to be one there.
fn check_names(data: &Json) -> Result<(), String> {
    let elements = with_fields(data);
    let fields = elements.iter().flat_map(|(place, element)| entries(element, &["fields"]).map(move |(name, _)| (place.as_str(), name)));
    let lists = ["limits", "words", "old_colours"].into_iter().flat_map(|group| entries(data, &[group]).map(move |(name, _)| (group, name)));
    let own = elements.iter().filter_map(|(place, _)| place.rsplit_once('.'));
    if let Some((place, name)) = fields.chain(lists).chain(own).find(|(_, name)| !is_a_name(name)) {
        return Err(format!("{place}: \"{name}\" cannot be a name in Rust and TypeScript"));
    }
    for (list, entry) in entries(data, &["words"]) {
        if let Some((word, _)) = entries(entry, &["words"]).find(|(word, _)| !is_a_name(&word.replace('-', "_"))) {
            return Err(format!("words.{list}: \"{word}\" is no word of small letters, digits, _ and -"));
        }
    }
    let mut types: Vec<String> = Vec::new();
    let of_words = entries(data, &["words"]).filter(|(_, list)| list.get("type").is_some()).map(|(name, list)| (name, text(list, "type").to_owned()));
    let of_objects = entries(data, &["objects"]).map(|(name, object)| (name, text(object, "type").to_owned()));
    let ending = |group, ending: &'static str| {
        entries(data, &[group]).map(move |(name, one)| (name, Some(text(one, "kit")).filter(|kit| !kit.is_empty()).map_or_else(String::new, |kit| format!("{kit}{ending}"))))
    };
    for (name, kind) in of_words.chain(of_objects).chain(ending("parts", "Part")).chain(ending("shapes", "Shape")) {
        if !is_a_type(&kind) || types.contains(&kind) {
            return Err(format!("{name}: \"{kind}\" is no name of a type, or that of another one"));
        }
        types.push(kind);
    }
    Ok(())
}

/// The first mistake: a name that leads nowhere, a word that is none of the description's, or a version that is not there yet.
pub fn check(data: &Json) -> Result<(), String> {
    let version = data.get("version").and_then(Json::whole).filter(|&version| version >= 1).ok_or("version is not a whole number from 1")?;
    let since = |entry: &Json, place: &str| match entry.get("since").and_then(Json::whole) {
        Some(since) if (1..=version).contains(&since) => Ok(()),
        _ => Err(format!("{place}: since is not a version from 1 to {version}")),
    };
    check_names(data)?;
    for (name, entry) in entries(data, &["limits"]) {
        let place = format!("limits.{name}");
        since(entry, &place)?;
        entry.get("is").and_then(Json::whole).ok_or_else(|| format!("{place}: is no whole number"))?;
        says(entry, &place)?;
    }
    for (list, entry) in entries(data, &["words"]) {
        for (word, came) in entries(entry, &["words"]) {
            let place = format!("words.{list}.{word}");
            if entries(came, &[]).any(|(name, _)| !["since", "without"].contains(&name)) {
                return Err(format!("{place}: a word says only since and without"));
            }
            since(&if came.object().is_some() { came.clone() } else { Object::new().with("since", came.clone()).into() }, &place)?;
        }
    }
    for (place, element) in with_fields(data) {
        if place != "at_the_top" {
            since(element, &place)?;
        }
        says(element, &place)?;
        for (name, field) in entries(element, &["fields"]) {
            let place = format!("{place}.{name}");
            since(field, &place)?;
            says(field, &place)?;
            check_field(data, field, place.starts_with("view.")).map_err(|why| format!("{place}: {why}"))?;
        }
        for one in element.get("either").and_then(Json::list).unwrap_or_default() {
            one.text().and_then(|one| data.get("objects")?.get(one)).ok_or_else(|| format!("{place}: either names no object"))?;
        }
    }
    for (name, rule) in entries(data, &["rules"]) {
        since(rule, name)?;
        says(rule, name)?;
        let of = text(rule, "of");
        if !["parts", "objects", "shapes"].iter().any(|group| data.get(group).and_then(|group| group.get(of)).is_some()) {
            return Err(format!("the rule \"{name}\" is of no element"));
        }
    }
    older::check(data)
}

/// What is said must fit into a cell of a table.
fn says(entry: &Json, place: &str) -> Result<(), String> {
    let said = text(entry, "says");
    if said.contains(['\n', '|']) || said.contains("*/") { Err(format!("{place}: says must be one line without | and */")) } else { Ok(()) }
}

fn check_field(data: &Json, field: &Json, in_a_view: bool) -> Result<(), String> {
    if let Some((unknown, _)) = entries(field, &[]).find(|(name, _)| !OF_A_FIELD.contains(name)) {
        return Err(format!("{unknown} is nothing that a field says"));
    }
    let (holds, of) = (text(field, "holds"), text(field, "of"));
    if data.get("kinds").and_then(|kinds| kinds.get(holds)).is_none() {
        return Err(format!("holds is \"{holds}\", which is not among the kinds"));
    }
    let there = |group: &str, name: &str| data.get(group).and_then(|group| group.get(name)).is_some();
    let group = if in_a_view { "view" } else { "objects" };
    let known = match holds {
        "exactly" => !of.is_empty(),
        "word" => there("words", of),
        "object" | "lists by name" | "in order" => there(group, of),
        "list" => there(group, of) || !in_a_view && there("kinds", of),
        _ => of.is_empty(),
    };
    if !known {
        return Err(format!("of is \"{of}\", which is not there"));
    }
    if let Some(name) = ["needed", "figure", "from_the_core"].into_iter().find(|name| field.get(name).is_some() && !is(field, name)) {
        return Err(format!("{name} is said with true, or not at all"));
    }
    let written = if in_a_view { constants::holds(data, field) } else { typescript::holds(data, field, holds) };
    if written.is_none() {
        return Err(format!("\"{holds}\" with \"{of}\" cannot be written in {}", if in_a_view { "Rust" } else { "TypeScript" }));
    }
    for name in ["least", "most"] {
        if field.get(name).is_some() && limit(data, field, name).and_then(Json::number).is_none() {
            return Err(format!("{name} is neither a number nor the name of a limit"));
        }
    }
    if let Some(word) = ["default", "missing"].iter().find_map(|name| field.get(name)).filter(|_| holds == "word")
        && !words(data, of).any(|one| Some(one) == word.text())
    {
        return Err("what counts without it is not one of its words".to_owned());
    }
    if in_a_view != BEYOND.contains(&text(field, "beyond")) {
        return Err("beyond is said in a view, and only there: refused, cut, first or passed over".to_owned());
    }
    Ok(())
}
