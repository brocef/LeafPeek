//! `web/plugin-kit/src/described.ts`: what stands in each field, by which the kit's function for tests checks a drawing (`web/plugin-kit/src/check.ts`).

use types::{Json, Object};

use super::NOTICE;
use super::described::{entries, fields_of, limit, text};

/// What the check asks of a field; the rest is for people.
const ASKED: [&str; 7] = ["holds", "of", "count", "above", "or_null", "needed", "figure"];

fn field(data: &Json, field: &Json) -> Json {
    let mut found: Object = ASKED.iter().filter_map(|name| Some((*name, field.get(name)?.clone()))).collect();
    if found.has("or_null") {
        found.set("or_null", true);
    }
    for name in ["least", "most"] {
        if let Some(limit) = limit(data, field, name) {
            found.set(name, limit.clone());
        }
    }
    found.into()
}

fn element(data: &Json, element: &Json) -> Json {
    for name in ["either", "numbers"] {
        if let Some(said) = element.get(name) {
            return Object::new().with(name, said.clone()).into();
        }
    }
    let fields: Object = fields_of(element).map(|(name, one)| (name, field(data, one))).collect();
    Object::new().with("fields", fields).into()
}

pub fn described(data: &Json) -> String {
    let mut found = format!("// {NOTICE}\nimport type {{ Described }} from \"./check.js\";\n\nexport const DESCRIBED: Described = {{\n");
    for group in ["parts", "objects", "shapes"] {
        found += &format!("  {group}: {{\n");
        found.extend(entries(data, &[group]).map(|(name, one)| format!("    {name}: {},\n", element(data, one).written())));
        found += "  },\n";
    }
    found += "  words: {\n";
    let fields = || ["parts", "objects", "shapes"].into_iter().flat_map(|group| entries(data, &[group])).flat_map(|(_, one)| fields_of(one));
    let is_used = |list: &str| list == "with_strength" || fields().any(|(_, field)| text(field, "holds") == "word" && text(field, "of") == list);
    for (name, list) in entries(data, &["words"]).filter(|(name, _)| is_used(name)) {
        let words: Vec<Json> = entries(list, &["words"]).map(|(word, _)| word.into()).collect();
        found += &format!("    {name}: {},\n", Json::from(words).written());
    }
    let old: Object = entries(data, &["old", "shapes"]).filter_map(|(name, one)| Some((name, one.get("becomes")?.clone()))).collect();
    found + &format!("  }},\n  /** The shapes from before there were parts, each with the one that it became. */\n  old: {},\n}};\n", Json::from(old).written())
}
