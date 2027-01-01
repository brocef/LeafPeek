//! A plugin that is one file in JavaScript: finds the manifest in the comment at its head, and refuses one with anything wrong in it.
//!
//! The kit's function for tests looks at a manifest by the same rules and says the same words (`web/plugin-kit/src/declared.ts`). `tests/plugin-manifests.json` holds both to
//! that. Where a plugin.yaml loses a setting or a group that is wrong and still starts, such a file is refused: who writes it learns of it at once.

use std::path::Path;
use std::sync::Arc;

use types::protocol::RENAMED;
use types::ui::check::{LONGEST_GROUP, LONGEST_NAME, LONGEST_TITLE, MOST_GROUPS, SHORT_TITLE, is_plugin_name, is_title};
use yaml::{Data, Id, Item};

use super::manifest::{told_from, word};
use super::{CORE, Manifest, PANELS, announced};
use crate::settings::{self, ADDED, KEPT_BACK, LONGEST_DESCRIPTION, YAML_WORDS};

/// The number of the kit's contract, as `kit` in a manifest names it: `KIT` in `web/plugin-kit/src/manifest.ts`. It grows only when something is taken away or changes its
/// meaning, and not when something is added.
pub const KIT: i64 = 1;
/// Bytes of such a file.
pub const LONGEST_FILE: usize = 2_000_000;
/// How many settings such a plugin may declare, and how many letters a text among their defaults may have. Each step and each view carries them all: 30,000 settings took 320 ms a step.
const MOST_SETTINGS: usize = 200;
const LONGEST_DEFAULT: usize = 10_000;
/// The game's tables that a manifest can name. Which files belong to each is said in `web/plugin-kit/src/tables.ts`.
const TABLES: [&str; 3] = ["items", "equipment", "maps"];
/// The kinds of events, in the order in which the kit lists them.
const EVENTS: [&str; 23] = [
    "stint_started",
    "stint_ended",
    "game_window_found",
    "game_window_lost",
    "capture_paused",
    "capture_resumed",
    "identity_check_started",
    "identity_check_ended",
    "problem",
    "problem_ended",
    "events_dropped",
    "value_changed",
    "whereabouts_changed",
    "level_up",
    "exp_progress",
    "died",
    "death_updated",
    "revived",
    "exp_received",
    "mesos_gained",
    "item_gained",
    "item_not_in_table",
    "new_item",
];
const FIELDS: [&str; 13] = ["name", "title", "short_title", "version", "kit", "events", "reads", "tables", "on", "settings", "groups", "every_picture", "database"];
const OF_A_SETTING: [&str; 6] = ["type", "default", "description", "minimum", "maximum", "local"];
const OF_A_GROUP: [&str; 2] = ["description", "shown"];
const TYPES: [&str; 4] = ["text", "integer", "number", "boolean"];

/// What only such a plugin has.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Package {
    /// Three numbers.
    pub version: String,
    /// The game's tables that the kit hands it.
    pub tables: Vec<String>,
    /// It keeps a database, which it opens while it starts.
    pub database: bool,
    /// The checksum of the manifest's text. The file is read anew at each start of the plugin, and the manifest only when LeafPeek starts.
    pub checksum: String,
}

/// The text of the manifest; None where the file does not begin with one. As `manifestOf` in the kit.
fn manifest_of(file: &str) -> Option<&str> {
    let blank = |letter: char| letter.is_whitespace() || letter == '\u{feff}';
    let line = |letter| matches!(letter, ' ' | '\t');
    let rest = file.trim_start_matches(blank).strip_prefix("/*")?.trim_start_matches(line).strip_prefix("leafpeek-plugin")?.trim_start_matches(line);
    let rest = rest.strip_prefix("\r\n").or_else(|| rest.strip_prefix('\n'))?;
    rest.split_once("*/").map(|(manifest, _)| manifest)
}

/// How many letters have to be put in, taken out, changed or turned round to make one of the other.
fn apart(one: &str, other: &str) -> usize {
    let [one, other] = [one, other].map(|text| text.to_lowercase().encode_utf16().collect::<Vec<_>>());
    let (mut older, mut before) = (Vec::new(), (0..=other.len()).collect::<Vec<_>>());
    let at = |row: &[usize], place: usize| row.get(place).copied().unwrap_or(usize::MAX / 2);
    for (row, letter) in one.iter().enumerate() {
        let mut now = vec![row + 1];
        for (place, its) in other.iter().enumerate() {
            let mut least = (at(&before, place + 1) + 1).min(at(&now, place) + 1).min(at(&before, place) + usize::from(letter != its));
            let turned = row > 0 && place > 0 && other.get(place - 1) == Some(letter) && one.get(row - 1) == Some(its);
            if turned {
                least = least.min(at(&older, place - 1) + 1);
            }
            now.push(least);
        }
        (older, before) = (before, now);
    }
    before.last().copied().unwrap_or_default()
}

/// That there is nothing of this name, with the known name that is nearest, or all of them.
fn no_such(what: &str, name: &str, known: &[&str]) -> String {
    let nearest = known.iter().map(|one| (apart(name, one), one)).min_by_key(|(apart, _)| *apart);
    match nearest.filter(|(apart, _)| *apart <= (name.encode_utf16().count() / 3).clamp(1, 3)) {
        Some((_, near)) => format!("there is no {what} \"{name}\". Did you mean \"{near}\"?"),
        None => format!("there is no {what} of this name. There are {}", known.join(", ")),
    }
}

/// Why this is no kind of event.
fn no_kind(kind: &str) -> Option<String> {
    if EVENTS.contains(&kind) {
        return None;
    }
    if let Some((old, new)) = RENAMED.iter().find(|(old, _)| *old == kind) {
        return Some(format!("the event {old} is now called {new}"));
    }
    let Some(value) = kind.strip_prefix("value_changed:") else { return Some(no_such("event", kind, &EVENTS)) };
    let known = announced();
    (!known.contains(&value)).then(|| {
        let why = no_such("value whose change is told", value, &known);
        format!("{why}{} Look at any other in state.values", if why.ends_with('?') { "" } else { "." })
    })
}

/// A name or a value as the kit writes it into an error.
fn written(item: &Item) -> String {
    match item {
        Item::Null => "null".to_owned(),
        Item::Bool(value) => value.to_string(),
        Item::Float(value) => value.to_string(),
        item => word(item).and_then(Result::ok).unwrap_or_default(),
    }
}

/// Whether Windows takes this name for a device, also with an ending. A plugin's settings, log and folder have its name.
pub fn is_of_windows(name: &str) -> bool {
    let numbered = |of: &str| name.strip_prefix(of).is_some_and(|number| matches!(number.as_bytes(), [b'1'..=b'9']));
    ["con", "prn", "aux", "nul"].contains(&name) || numbered("com") || numbered("lpt")
}

fn is_true(item: &Item) -> bool {
    matches!(item, Item::Bool(true))
}

/// A manifest with its fields by name.
struct Looked<'a>(&'a Data);

impl<'a> Looked<'a> {
    fn field(&self, of: Id, name: &str) -> Option<&'a Item> {
        self.0.value(of, name).map(|value| self.0.get(value))
    }

    /// The names of an entry. YAML reads the name `on` as true, which a 1 is not.
    fn names(&self, of: Id) -> Vec<String> {
        self.0.pairs(of).iter().map(|&(name, _)| if is_true(self.0.get(name)) { "on".to_owned() } else { written(self.0.get(name)) }).collect()
    }

    fn known_fields(&self, of: Id, known: &[&str], place: &str) -> Result<(), String> {
        match self.names(of).iter().find(|name| !known.contains(&name.as_str())) {
            Some(strange) => Err(format!("{place}{}", no_such("field", strange, known))),
            None => Ok(()),
        }
    }

    fn truth(&self, given: Option<&Item>, field: &str, usual: bool, place: &str) -> Result<bool, String> {
        match given {
            None => Ok(usual),
            Some(Item::Bool(value)) => Ok(*value),
            Some(_) => Err(format!("{place}\"{field}\" has to be true or false")),
        }
    }

    /// A list of names, each looked at by `why`, which says what is wrong with it.
    fn list(&self, field: &str, given: &Item, example: &str, why: impl Fn(&str) -> Option<String>) -> Result<Vec<String>, String> {
        let text = |one: &Id| if let Item::Text(text) = self.0.get(*one) { Some(text.clone()) } else { None };
        let names = if let Item::List(items) = given { items.iter().map(text).collect::<Option<Vec<_>>>() } else { None };
        let names = names.ok_or_else(|| format!("its \"{field}\" has to be a list of names, such as {example}"))?;
        match names.iter().find_map(|name| why(name)) {
            Some(why) => Err(format!("its \"{field}\": {why}")),
            None => Ok(names),
        }
    }

    /// The entries of `settings` or `groups`, each with its place in words.
    fn declarations(&self, root: Id, field: &str, known: &[&str], longest: usize) -> Result<Vec<(String, Id, String)>, String> {
        let Some(block) = self.0.value(root, field).filter(|&block| !matches!(self.0.get(block), Item::Null)) else { return Ok(Vec::new()) };
        if !matches!(self.0.get(block), Item::Map(_)) {
            return Err(format!("its \"{field}\" has to be names, each with its declaration"));
        }
        let one = |&(name, its): &(Id, Id)| {
            let name = written(self.0.get(name));
            let place = format!("under \"{field}\", {name}: ");
            if YAML_WORDS.contains(&name.to_lowercase().as_str()) {
                return Err(format!("{place}YAML reads this name as true, false or nothing"));
            }
            let plain = |letter: char| matches!(letter, 'a'..='z' | '0'..='9' | '_');
            if !name.starts_with(|letter: char| letter.is_ascii_lowercase()) || !name.chars().all(plain) || name.len() > LONGEST_NAME {
                return Err(format!("{place}a name has lowercase letters, digits and _, starts with a letter, and has at most {LONGEST_NAME} letters"));
            }
            if !matches!(self.0.get(its), Item::Map(_)) {
                return Err(format!("{place}its declaration has to be names and values, as in {{description: \"…\"}}"));
            }
            self.known_fields(its, known, &place)?;
            let description = if let Some(Item::Text(text)) = self.field(its, "description") { text.trim() } else { "" };
            if description.is_empty() {
                return Err(format!("{place}it needs a \"description\""));
            }
            if description.contains('\n') || description.chars().count() > longest {
                return Err(format!("{place}its description has to be one line of at most {longest} letters"));
            }
            Ok((name, its, place))
        };
        self.0.pairs(block).iter().map(one).collect()
    }

    fn setting(&self, name: &str, its: Id, place: &str) -> Result<(), String> {
        if [ADDED, KEPT_BACK].contains(&name) {
            return Err(format!("{place}LeafPeek keeps this name for itself"));
        }
        let given = self.field(its, "type");
        let kind = if let Some(Item::Text(kind)) = given { kind.as_str() } else { "" };
        if !TYPES.contains(&kind) {
            let not = if let Some(Item::Text(kind)) = given { format!(", and not {kind}") } else { String::new() };
            return Err(format!("{place}its \"type\" has to be one of {}{not}", TYPES.join(", ")));
        }
        let number = |item: &Item| match item {
            Item::Whole(value) => value.to_float(),
            Item::Float(value) if kind == "number" => Some(*value).filter(|value| value.is_finite()),
            _ => None,
        };
        let limit = |field: &str| {
            let Some(value) = self.field(its, field) else { return Ok(None) };
            if !matches!(kind, "integer" | "number") {
                return Err(format!("{place}only an integer or a number has a \"{field}\""));
            }
            number(value).map(Some).ok_or_else(|| format!("{place}its \"{field}\" has to be {}", if kind == "integer" { "a whole number" } else { "a number" }))
        };
        let (minimum, maximum) = (limit("minimum")?, limit("maximum")?);
        if minimum.zip(maximum).is_some_and(|(low, high)| low > high) {
            return Err(format!("{place}its \"minimum\" is above its \"maximum\""));
        }
        let Some(usual) = self.field(its, "default") else { return Err(format!("{place}it needs a \"default\"")) };
        let (fits, takes) = match kind {
            "text" => (matches!(usual, Item::Text(_)), "a text".to_owned()),
            "boolean" => (matches!(usual, Item::Bool(_)), "true or false".to_owned()),
            _ => {
                let within = |value: f64| minimum.is_none_or(|low| low <= value) && maximum.is_none_or(|high| value <= high);
                let kind = if kind == "integer" { "a whole number" } else { "a number" };
                let takes = match (minimum, maximum) {
                    (Some(low), Some(high)) => format!("{kind} from {low} to {high}"),
                    (Some(low), None) => format!("{kind} of at least {low}"),
                    (None, Some(high)) => format!("{kind} of at most {high}"),
                    (None, None) => kind.to_owned(),
                };
                (number(usual).is_some_and(within), takes)
            }
        };
        if !fits {
            return Err(format!("{place}its \"default\" has to be {takes}"));
        }
        if matches!(usual, Item::Text(text) if text.chars().count() > LONGEST_DEFAULT) {
            return Err(format!("{place}its \"default\" has to have at most {LONGEST_DEFAULT} letters"));
        }
        self.truth(self.field(its, "local"), "local", false, place).map(drop)
    }
}

/// The first thing that is wrong in this manifest, or the plugin that it describes.
fn read(text: &str, path: &Path) -> Result<Manifest, String> {
    let data = yaml::load(&text.replace("\r\n", "\n").replace('\r', "\n")).map_err(|error| error.text)?;
    let (looked, root) = (Looked(&data), data.root);
    if !matches!(data.root(), Item::Map(_)) {
        return Err("it is no list of names and values".to_owned());
    }
    if data.value(root, "command").is_some() {
        return Err("it has a \"command\", and LeafPeek starts a plugin with the kit itself".to_owned());
    }
    looked.known_fields(root, &FIELDS, "")?;
    let field = |name: &str| looked.field(root, name);
    let name = match field("name") {
        Some(Item::Text(name)) if is_plugin_name(name) => name.clone(),
        _ => return Err(format!("it needs a \"name\", of 1 to {LONGEST_NAME} of the letters a to z, digits, _ and -")),
    };
    if name == CORE {
        return Err(format!("its \"name\" cannot be {CORE}, which names the settings of LeafPeek's core"));
    }
    if is_of_windows(&name) {
        return Err(format!("its \"name\" cannot be {name}, which Windows keeps for itself"));
    }
    let title = field("title").and_then(word).and_then(Result::ok).filter(|title| (1..=LONGEST_TITLE).contains(&title.chars().count()));
    let title = title.ok_or_else(|| format!("it needs a \"title\", of 1 to {LONGEST_TITLE} letters"))?;
    // As in a plugin.yaml: such a title could name nobody or read as another one, and the overlay takes no view with it
    let unseen = |field: &str| format!("its \"{field}\" has to have letters that can be seen, and no line break or hidden sign, such as one that turns the writing direction");
    if !is_title(&title) {
        return Err(unseen("title"));
    }
    let short_title = match field("short_title") {
        None | Some(Item::Null) => None,
        Some(Item::Text(short)) if !short.is_empty() && short.chars().count() <= SHORT_TITLE && !is_title(short) => return Err(unseen("short_title")),
        Some(Item::Text(short)) if short.chars().count() <= SHORT_TITLE => Some(short.clone()),
        Some(_) => return Err(format!("its \"short_title\" has to be a text of at most {SHORT_TITLE} letters")),
    };
    let is_version = |text: &str| text.split('.').count() == 3 && text.split('.').all(|part| !part.is_empty() && part.bytes().all(|digit| digit.is_ascii_digit()));
    let version = match field("version") {
        Some(Item::Text(version)) if is_version(version) => version.clone(),
        _ => return Err("it needs a \"version\" of three numbers, such as 1.0.0".to_owned()),
    };
    match field("kit") {
        Some(Item::Whole(kit)) if kit.to_i64().is_none_or(|kit| kit > KIT) && *kit > 0.into() => {
            return Err(format!("the plugin needs a newer LeafPeek: it says \"kit: {kit}\", and this one has {KIT}"));
        }
        Some(Item::Whole(kit)) if *kit > 0.into() => {}
        _ => return Err(format!("it needs the number of the kit that the plugin is written for: \"kit: {KIT}\"")),
    }
    let on = data.pairs(root).iter().find(|&&(name, _)| is_true(data.get(name))).map(|&(_, on)| data.get(on)).or_else(|| field("on"));
    let given = |item: &&Item| !matches!(item, Item::Null); // of a plugin itself, a name without a value says nothing
    let on = looked.truth(on.filter(given), "on", true, "its ")?;
    looked.truth(field("every_picture").filter(given), "every_picture", false, "its ")?;
    let database = looked.truth(field("database").filter(given), "database", false, "its ")?;
    let Some(reads) = field("reads") else {
        return Err("it needs \"reads\": a list of the panels that the plugin reads, if only as [], or all".to_owned());
    };
    let groups = looked.declarations(root, "groups", &OF_A_GROUP, LONGEST_GROUP)?;
    if groups.len() > MOST_GROUPS {
        return Err(format!("it has more than {MOST_GROUPS} \"groups\""));
    }
    for (_, its, place) in &groups {
        looked.truth(looked.field(*its, "shown"), "shown", true, place)?;
    }
    if data.value(root, "settings").is_some_and(|settings| data.pairs(settings).len() > MOST_SETTINGS) {
        return Err(format!("it has more than {MOST_SETTINGS} \"settings\""));
    }
    for (name, its, place) in looked.declarations(root, "settings", &OF_A_SETTING, LONGEST_DESCRIPTION)? {
        looked.setting(&name, its, &place)?;
    }
    let events = field("events").map_or(Ok(Vec::new()), |events| looked.list("events", events, "[exp_received]", no_kind))?;
    let one_of = |what: &'static str, known: &'static [&'static str]| move |name: &str| (!known.contains(&name)).then(|| no_such(what, name, known));
    let names: Vec<String> = match reads {
        Item::Text(all) if all == "all" => PANELS.map(str::to_owned).into(),
        reads => looked.list("reads", reads, "[player_shop]", one_of("panel", &PANELS))?,
    };
    let tables = field("tables").map_or(Ok(Vec::new()), |tables| looked.list("tables", tables, "[items]", one_of("table", &TABLES)))?;

    // Whatever the core's own rules would leave out all the same
    let (groups, mut problems) = settings::groups(&data, data.value(root, "groups"), &name);
    problems.extend(settings::declarations(&data, data.value(root, "settings"), &name, false).1);
    if let Some(problem) = problems.into_iter().next() {
        return Err(problem);
    }
    let names = names.into_iter().collect();
    let (reads, settings) = (Some(told_from(&events, &names)), data.value(root, "settings"));
    let package = Package { version, tables, database, checksum: python::sha256::of(text.as_bytes()) };
    Ok(Manifest {
        name,
        title,
        command: Vec::new(),
        folder: path.to_path_buf(),
        events,
        on,
        settings: (Arc::new(data), settings),
        collects: false,
        own: false,
        short_title,
        groups,
        group_problems: Vec::new(),
        reads,
        names: Some(names),
        says_reads: true,
        package: Some(package),
    })
}

/// The plugin in this file, before any of its code runs; or why LeafPeek does not take it.
pub fn of(content: &[u8], path: &Path) -> Result<Manifest, String> {
    if content.len() > LONGEST_FILE {
        return Err(format!("the plugin's file has more than {} MB", LONGEST_FILE / 1_000_000));
    }
    let file = files::decoded(content).map_err(|why| format!("the plugin's file is no text in UTF-8: {why}"))?;
    let Some(manifest) = manifest_of(file) else {
        return Err("the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin".to_owned());
    };
    read(manifest, path).map_err(|why| format!("the manifest: {why}"))
}

#[cfg(test)]
mod tests {
    #![allow(clippy::unwrap_used)]

    use types::Json;

    use super::*;

    fn told(names: &[&str]) -> Json {
        Json::from(names.iter().map(|&name| name.into()).collect::<Vec<Json>>())
    }

    /// `web/plugin-kit/test/manifests.test.ts` asks the kit the same.
    #[test]
    fn the_core_and_the_kit_refuse_the_same_manifests_in_the_same_words() {
        let cases = Json::parse(include_str!("../../../../tests/plugin-manifests.json")).unwrap();
        let list = |name: &str| cases.get(name).and_then(Json::list).unwrap();
        assert_eq!(
            [told(&EVENTS), told(&FIELDS), told(&TABLES), told(&PANELS), told(&announced())],
            ["events", "fields", "tables", "panels", "announced"].map(|name| cases.get(name).unwrap().clone())
        );
        assert_eq!(cases.get("kit"), Some(&Json::Whole(KIT)));
        for case in list("files") {
            let file = case.get("file").and_then(Json::text).unwrap();
            assert_eq!(manifest_of(file), case.get("manifest").and_then(Json::text), "{file:?}");
        }
        for case in list("refused") {
            let manifest = case.get("manifest").and_then(Json::text).unwrap();
            assert_eq!(read(manifest, Path::new("/a.js")).err().as_deref(), case.get("why").and_then(Json::text), "{manifest}");
        }
        let most = |of: &str| {
            let most = cases.get("most").and_then(|most| most.get(of)).unwrap();
            (most.get("count").and_then(Json::whole).unwrap() as usize, most.get("why").and_then(Json::text).unwrap())
        };
        let looked_at = |settings: String| read(&format!("name: a\ntitle: A\nversion: 1.0.0\nkit: 1\nreads: []\nsettings:\n{settings}"), Path::new("/a.js")).map(drop);
        let many = |count: usize| looked_at((0..count).map(|number| format!("  s{number}: {{type: boolean, default: true, description: x}}\n")).collect());
        let long = |count: usize| looked_at(format!("  a: {{type: text, default: \"{}\", description: x}}\n", "\u{1d11e}".repeat(count)));
        let ((count, too_many), (letters, too_long)) = (most("settings"), most("default"));
        assert_eq!([many(count), many(count + 1)], [Ok(()), Err(too_many.to_owned())]);
        assert_eq!([long(letters), long(letters + 1)], [Ok(()), Err(too_long.to_owned())]);
        for case in list("unread") {
            assert!(read(case.text().unwrap(), Path::new("/a.js")).is_err(), "{case:?}");
        }
        for case in list("taken") {
            let manifest = case.get("manifest").and_then(Json::text).unwrap();
            let found = read(manifest, Path::new("/a.js")).map_err(|why| format!("{why}\n{manifest}")).unwrap();
            let list = |names: Vec<&String>| Json::from(names.into_iter().map(|name| name.as_str().into()).collect::<Vec<Json>>());
            let settings = settings::declarations(&found.settings.0, found.settings.1, "a", false).0;
            let gives = types::Object::new()
                .with("events", list(found.events.iter().collect()))
                .with("reads", list(found.names.iter().flatten().collect()))
                .with("tables", list(found.package.iter().flat_map(|package| &package.tables).collect()))
                .with("groups", list(found.groups.iter().map(|group| &group.name).collect()))
                .with("settings", list(settings.iter().map(|setting| &setting.name).collect()))
                .with("local", list(settings.iter().filter(|setting| setting.local).map(|setting| &setting.name).collect()))
                .with("database", found.keeps_a_database());
            assert_eq!(Some(&Json::from(gives)), case.get("gives"), "{manifest}");
        }
    }

    #[test]
    fn a_file_that_is_too_large_or_no_text_is_refused() {
        let file = |length: usize| {
            let mut file = b"/* leafpeek-plugin\nname: a\ntitle: A\nversion: 1.0.0\nkit: 1\nreads: []\n*/\n".to_vec();
            file.resize(length, b' ');
            file
        };
        let of = |content: &[u8]| of(content, Path::new("/a.js"));
        assert!(of(&file(LONGEST_FILE)).is_ok());
        assert_eq!(of(&file(LONGEST_FILE + 1)).err().as_deref(), Some("the plugin's file has more than 2 MB"));
        assert!(of(b"/* leafpeek-plugin\n\xff*/").is_err_and(|why| why.starts_with("the plugin's file is no text in UTF-8: ")));
    }
}
