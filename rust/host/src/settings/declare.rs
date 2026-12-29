//! What a plugin's `settings:` and `groups:` declare, and why a declaration is left out.

use std::cmp::Ordering;

use yaml::{Data, Id, Item};

use super::write::{digits, excerpt, shape, too_long};
use super::{ADDED, Group, Setting, Type, Value};

const TYPES: [(&str, Type); 4] = [("boolean", Type::Boolean), ("integer", Type::Integer), ("number", Type::Number), ("text", Type::Text)];
const KEYS: [&str; 7] = ["type", "default", "description", "minimum", "maximum", "restart", "local"];
/// Letters.
const LONGEST_NAME: usize = 40;
const LONGEST_DESCRIPTION: usize = 200;
/// Groups of a plugin, which is what the overlay's settings window has room for, and letters of a group's description.
const MOST_GROUPS: usize = 8;
const LONGEST_GROUP: usize = 120;
/// YAML reads these as true, false or nothing.
const YAML_WORDS: [&str; 9] = ["y", "n", "yes", "no", "on", "off", "true", "false", "null"];
/// Was one that every plugin had, until the overlay kept its own settings; no plugin may have it, as old files still hold the overlay's.
const KEPT_BACK: &str = "shown";

/// The settings an owner declares, in the order declared, and why any were left out. `block` is None where there is none.
pub fn declarations(data: &Data, block: Option<Id>, owner: &str, core: bool) -> (Vec<Setting>, Vec<String>) {
    each(data, block, owner, "setting", |name, entry, _| declaration(data, name, entry, core))
}

/// The groups that a plugin's `groups:` declares, and why any were left out.
pub fn groups(data: &Data, block: Option<Id>, owner: &str) -> (Vec<Group>, Vec<String>) {
    each(data, block, owner, "group", |name, entry, before| {
        let name = named(data, name)?;
        if !matches!(data.get(entry), Item::Map(_)) {
            return Err("its declaration is not a list of names and values".to_string());
        }
        if data.pairs(entry).iter().any(|&(key, _)| !is_one_of(data.get(key), &["description", "shown"])) {
            return Err("a group has only a description and shown".to_string());
        }
        let description = described(data, entry, LONGEST_GROUP)?;
        let shown = truth(data, entry, "shown", true)?;
        if before == MOST_GROUPS {
            return Err(format!("a plugin has at most {MOST_GROUPS}"));
        }
        Ok(Group { name, description, shown })
    })
}

/// The setting for how many pictures are read each second, and what it takes and says here. Python's LeafPeek 0.3 reads the same `settings.yaml` and would run
/// without a pause at -1, so its own limits stay in that file until Python is gone. Then these move there.
const PACE: &str = "pictures_per_second";
const FASTEST: i64 = 20;
const NO_LIMIT: i64 = -1;
const PACE_SAYS: &str = "The most pictures read each second. -1 reads as many as the computer can, and a higher number uses more of the processor. \
                         Without a choice: 10, or 2 in a browser, where 5 is the most.";

/// The core's own, from its `settings.yaml`.
pub fn core_declarations() -> (Vec<Setting>, Vec<String>) {
    let (mut found, problems) = declared_in_the_file();
    if let Some(pace) = found.iter_mut().find(|one| one.name == PACE) {
        (pace.maximum, pace.no_limit) = (Some(Value::Whole(FASTEST.into())), Some(Value::Whole(NO_LIMIT.into())));
        pace.description = PACE_SAYS.to_string();
    }
    (found, problems)
}

/// The same with the limits and the words of the file, as Python's LeafPeek has them: for comparing with Python alone.
pub fn declared_in_the_file() -> (Vec<Setting>, Vec<String>) {
    match yaml::load(include_str!("../../../../leafpeek/host/settings.yaml")) {
        Ok(data) => declarations(&data, Some(data.root), "core", true),
        Err(error) => (Vec::new(), vec![error.to_string()]), // a test sees that this never is
    }
}

/// One of the core's declared settings, so that its limits are written in one place only.
pub fn core_setting(name: &str) -> Option<Setting> {
    core_declarations().0.into_iter().find(|one| one.name == name)
}

/// The entries of a block of declarations that `read` can use, and why the others are left out. `read` is also told how many were found before.
fn each<T>(data: &Data, block: Option<Id>, owner: &str, what: &str, read: impl Fn(Id, Id, usize) -> Result<T, String>) -> (Vec<T>, Vec<String>) {
    let Some(block) = block.filter(|&block| !is_empty(data.get(block))) else { return (Vec::new(), Vec::new()) };
    let Item::Map(pairs) = data.get(block) else {
        return (Vec::new(), vec![format!("{owner}: its {what}s are left out: they are not a list of names, each with its declaration")]);
    };
    let (mut found, mut problems) = (Vec::new(), Vec::new());
    for &(name, entry) in pairs {
        if too_long(data, name) {
            problems.push(format!("{owner}: a {what} is left out: its name is {}", digits()));
            continue;
        }
        match read(name, entry, found.len()) {
            Ok(one) => found.push(one),
            Err(why) => problems.push(format!("{owner}: the {what} {} is left out: {why}", name_told(data.get(name)))),
        }
    }
    (found, problems)
}

/// What Python counts as false: nothing, false, 0, and an empty text, list or mapping.
fn is_empty(item: &Item) -> bool {
    match item {
        Item::Null | Item::Bool(false) => true,
        Item::Text(text) => text.is_empty(),
        Item::List(items) => items.is_empty(),
        Item::Map(pairs) => pairs.is_empty(),
        item => item.same(&Item::Whole(0.into())),
    }
}

/// A name in a message. What YAML reads as true, false or nothing is told as the player may have written it; 1 and 0 too, which are equal to those.
fn name_told(name: &Item) -> String {
    if name.same(&Item::Bool(true)) {
        "on, yes or true".to_string()
    } else if name.same(&Item::Bool(false)) {
        "off, no or false".to_string()
    } else if *name == Item::Null {
        "null".to_string()
    } else {
        text_of(name)
    }
}

/// Python's `str` of a plain value.
fn text_of(item: &Item) -> String {
    match item {
        Item::Null => "None".to_string(),
        Item::Bool(value) => if *value { "True" } else { "False" }.to_string(),
        Item::Whole(value) => value.to_string(),
        Item::Float(value) => python::json::repr_number(*value),
        Item::Text(value) => value.clone(),
        Item::Date(value) => value.to_string(),
        Item::DateTime(value) => value.to_string(),
        Item::List(_) | Item::Map(_) => String::new(), // never a name
    }
}

fn is_one_of(item: &Item, names: &[&str]) -> bool {
    matches!(item, Item::Text(text) if names.contains(&text.as_str()))
}

/// `_named`.
fn named(data: &Data, name: Id) -> Result<String, String> {
    let name = match data.get(name) {
        Item::Text(name) if !YAML_WORDS.contains(&name.to_lowercase().as_str()) => name,
        _ => return Err("its name is a word that YAML reads as true, false or nothing".to_string()),
    };
    let fits = name.starts_with(|letter: char| letter.is_ascii_lowercase()) && name.chars().all(|letter| matches!(letter, 'a'..='z' | '0'..='9' | '_'));
    if !fits || name.len() > LONGEST_NAME {
        return Err(format!("a name has lowercase letters, digits and _, starts with a letter, and has at most {LONGEST_NAME} letters"));
    }
    Ok(name.clone())
}

/// `_described`.
fn described(data: &Data, entry: Id, longest: usize) -> Result<String, String> {
    let description = match data.value(entry, "description").map(|item| data.get(item)) {
        Some(Item::Text(text)) => text.trim_matches(python::is_space),
        _ => "",
    };
    if description.is_empty() {
        return Err("it has no description".to_string());
    }
    if description.contains('\n') {
        return Err("its description must be one line".to_string());
    }
    if description.chars().count() > longest {
        return Err(format!("its description has more than {longest} letters"));
    }
    Ok(description.to_string())
}

/// A value that must be true or false, where it is given.
fn truth(data: &Data, entry: Id, name: &str, usual: bool) -> Result<bool, String> {
    match data.value(entry, name).map(|item| data.get(item)) {
        None => Ok(usual),
        Some(Item::Bool(value)) => Ok(*value),
        Some(_) => Err(format!("its {name} must be true or false")),
    }
}

/// `_declaration`.
fn declaration(data: &Data, name: Id, entry: Id, core: bool) -> Result<Setting, String> {
    if is_one_of(data.get(name), &[ADDED]) {
        return Err(format!("the core gives every plugin a setting called {ADDED}"));
    }
    if is_one_of(data.get(name), &[KEPT_BACK]) {
        return Err(format!("no plugin can have a setting called {KEPT_BACK}: whether its drawings are shown is chosen on each display"));
    }
    let name = named(data, name)?;
    if !matches!(data.get(entry), Item::Map(_)) {
        return Err("its declaration is not a list of names and values".to_string());
    }
    // Before anything below writes a part of it into a message, or a comment writes a limit
    if too_long(data, entry) {
        return Err(format!("it holds {}", digits()));
    }
    if let Some(reason) = shape(data, entry) {
        return Err(format!("it holds {reason}"));
    }
    let mut unknown: Vec<String> = data.pairs(entry).iter().map(|&(key, _)| data.get(key)).filter(|key| !is_one_of(key, &KEYS)).map(text_of).collect();
    if !unknown.is_empty() {
        unknown.sort();
        return Err(format!("no setting has {}", unknown.join(", ")));
    }
    let kind = data.value(entry, "type");
    let Some(kind) = TYPES.iter().find(|(name, _)| kind.is_some_and(|kind| is_one_of(data.get(kind), &[name]))).map(|&(_, kind)| kind) else {
        let given = kind.map_or_else(|| "null".to_string(), |kind| excerpt(data, kind));
        return Err(format!("its type must be one of {}, not {given}", TYPES.map(|(name, _)| name).join(", ")));
    };
    let default = data.value(entry, "default").ok_or("it has no default")?;
    let description = described(data, entry, LONGEST_DESCRIPTION)?;
    let limit = |name: &str| {
        let Some(item) = data.value(entry, name) else { return Ok(None) };
        let value = Value::of(data.get(item));
        match (kind, value) {
            (Type::Boolean | Type::Text, _) => Err(format!("only a whole number or a number has a {name}")),
            (Type::Integer, Some(value @ Value::Whole(_))) => Ok(Some(value)),
            (Type::Integer, _) => Err(format!("its {name} must be a whole number")),
            (Type::Number, Some(value)) if value.fraction().is_some() => Ok(Some(value)),
            (Type::Number, _) => Err(format!("its {name} must be a number")),
        }
    };
    let (minimum, maximum) = (limit("minimum")?, limit("maximum")?);
    if let (Some(low), Some(high)) = (&minimum, &maximum)
        && low.compare(high) == Some(Ordering::Greater)
    {
        return Err("its minimum is above its maximum".to_string());
    }
    let (restart, local) = (truth(data, entry, "restart", false)?, truth(data, entry, "local", false)?);
    if restart && !core {
        return Err("only the core's settings may have restart: a plugin is given every change at once".to_string());
    }
    let setting = Setting { name, kind, default: Value::Bool(false), description, minimum, maximum, no_limit: None, restart, local, automatic: false };
    match setting.fit_item(data.get(default)) {
        Some(default) => Ok(Setting { default, ..setting }),
        None => Err(format!("its default {} is not {}", excerpt(data, default), setting.allowed())),
    }
}
