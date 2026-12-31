//! `look.json` as data: checked, and what is written from it (`look.css`, the mark, the tables of docs/look.md).
//!
//! Follows `check`, `resolve`, `css_declarations` and what belongs to them in `leafpeek/look/__init__.py`, and the texts of
//! `leafpeek/look/build.py`. The package's build.rs uses this file too, so a look with a mistake in it never becomes a program.

use python::json::{Json, Object, quoted, repr_number, repr_text};

/// The only theme for now.
pub const THEME: &str = "dark";
const COLOURS: [&str; 8] = ["canopy", "understory", "bark", "vellum", "lichen", "moss", "lantern", "loam"];
const TONES: [&str; 7] = ["good", "bad", "warning", "unknown", "remembered", "info", "neutral"];
const WITH_STRENGTH: [&str; 2] = ["good", "bad"];
const STEPS: [&str; 9] = ["caption", "small", "body", "label", "chip", "title", "figure", "display", "mono"];
const FACES: [&str; 2] = ["system", "mono"];
const CORNERS: [&str; 4] = ["surface", "button", "chip", "mark"];
const SIZES: [&str; 6] = ["border", "outline-1", "outline-2", "focus-width", "focus-offset", "hit-target"];

const COMMAND: &str = "cargo dev look";

type Checked<T = ()> = Result<T, String>;

/// The error for one value, shown as look.json writes it, so that "12" (text) and 12 look different.
fn wrong<T>(path: &str, value: &Json, wanted: &str) -> Checked<T> {
    Err(format!("look.json: {path} is {}, not {wanted}", value.dumps(false)))
}

/// The object, which has every one of `names`. `path` is its key, or "" for the whole file.
fn need<'a>(found: &'a Json, names: &[&str], path: &str) -> Checked<&'a Object> {
    let Some(object) = found.object() else {
        return Err(format!("look.json: {} is not an object", if path.is_empty() { "the file" } else { path }));
    };
    let missing: Vec<String> =
        names.iter().filter(|name| object.get(name).is_none()).map(|name| if path.is_empty() { name.to_string() } else { format!("{path}.{name}") }).collect();
    if missing.is_empty() {
        return Ok(object);
    }
    Err(format!("look.json: {} {} missing", missing.join(", "), if missing.len() == 1 { "is" } else { "are" }))
}

/// The value of a key that `need` has asked for.
fn at<'a>(object: &'a Object, key: &str) -> &'a Json {
    object.get(key).unwrap_or(&Json::Null)
}

/// What a number must keep to.
enum Limit {
    None,
    Above(f64),
    AtLeast(f64),
    From0To1,
}

fn check_number(value: &Json, path: &str, limit: Limit) -> Checked {
    let Some(number) = value.number().filter(|number| number.is_finite()) else {
        return wrong(path, value, "a number");
    };
    match limit {
        Limit::Above(least) if number <= least => wrong(path, value, &format!("a number above {least}")),
        Limit::AtLeast(least) if number < least => wrong(path, value, &format!("a number of {least} or more")),
        Limit::From0To1 if number < 0.0 => wrong(path, value, "a number of 0 or more"),
        Limit::From0To1 if number > 1.0 => wrong(path, value, "a number of 1 or less"),
        _ => Ok(()),
    }
}

/// Text that fits in one cell of docs/look.md's tables.
fn check_text(value: &Json, path: &str) -> Checked {
    let breaks = |letter| matches!(letter, '\n'..='\r' | '\u{1c}'..='\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}' | '|');
    match value.text() {
        Some(text) if !text.contains(breaks) => Ok(()),
        _ => wrong(path, value, "text on one line without |"),
    }
}

/// "#RRGGBB" in capitals.
fn is_hex(text: &str) -> bool {
    text.len() == 7 && text.starts_with('#') && text.bytes().skip(1).all(|byte| matches!(byte, b'0'..=b'9' | b'A'..=b'F'))
}

/// A theme's colour value as a hex: a hex itself, or the name of one of its colours or tones.
pub fn resolve(theme: &Json, value: &Json, place: &str) -> Checked<String> {
    let (mut value, mut followed) = (value, Vec::new());
    loop {
        let Some(name) = value.text() else {
            return Err(format!("look.json: {place} is {}, not a colour", value.repr()));
        };
        if is_hex(name) {
            return Ok(name.to_string());
        }
        if let Some(colour) = theme.get("colours").and_then(|all| all.get(name)) {
            return Ok(colour.get("hex").and_then(Json::text).unwrap_or_default().to_string());
        }
        if followed.contains(&name) {
            followed.push(name);
            return Err(format!("look.json: {place} leads to a loop of names: {}", followed.join(" → ")));
        }
        let Some(tone) = theme.get("tones").and_then(|all| all.get(name)) else {
            return Err(format!("look.json: {place} is {}, neither a hex in capitals (#RRGGBB) nor a colour's name", repr_text(name)));
        };
        followed.push(name);
        value = tone.get("colour").unwrap_or(&Json::Null);
    }
}

/// The error names, by its key, the first thing wrong in the look's data. Keys that the look does not know are allowed.
pub fn check(data: &Json) -> Checked {
    let all = need(data, &["themes", "faces", "steps", "spacing", "corners", "sizes", "opacities"], "")?;
    let themes = need(at(all, "themes"), &[THEME], "themes")?;
    for (name, theme) in themes.iter() {
        check_theme(theme, &format!("themes.{name}"))?;
    }
    let faces = need(at(all, "faces"), &FACES, "faces")?;
    for (name, entry) in faces.iter() {
        let keys = ["web", "mac", "windows"];
        let entry = need(entry, &keys, &format!("faces.{name}"))?;
        for key in keys {
            check_text(at(entry, key), &format!("faces.{name}.{key}"))?;
        }
    }
    for (name, entry) in need(at(all, "steps"), &STEPS, "steps")?.iter() {
        check_step(entry, &format!("steps.{name}"), faces)?;
    }
    let Some(spacing) = at(all, "spacing").list() else {
        return Err("look.json: spacing is not a list of numbers".to_string());
    };
    for (number, value) in spacing.iter().enumerate() {
        check_number(value, &format!("spacing.{number}"), Limit::Above(0.0))?;
    }
    for (name, entry) in need(at(all, "corners"), &CORNERS, "corners")?.iter() {
        let path = format!("corners.{name}");
        let entry = need(entry, &["large", "small", "css", "use"], &path)?;
        for key in ["large", "small"] {
            check_number(at(entry, key), &format!("{path}.{key}"), Limit::AtLeast(0.0))?;
        }
        for key in ["css", "use"] {
            check_text(at(entry, key), &format!("{path}.{key}"))?;
        }
    }
    for (name, entry) in need(at(all, "sizes"), &SIZES, "sizes")?.iter() {
        let path = format!("sizes.{name}");
        let entry = need(entry, &["value", "css", "use"], &path)?;
        check_number(at(entry, "value"), &format!("{path}.value"), Limit::AtLeast(0.0))?;
        if *at(entry, "css") != Json::Null {
            check_text(at(entry, "css"), &format!("{path}.css"))?; // null: the web has no variable for it
        }
        check_text(at(entry, "use"), &format!("{path}.use"))?;
    }
    for (name, entry) in need(at(all, "opacities"), &["dimmed"], "opacities")?.iter() {
        let path = format!("opacities.{name}");
        let entry = need(entry, &["value", "use"], &path)?;
        check_number(at(entry, "value"), &format!("{path}.value"), Limit::From0To1)?;
        check_text(at(entry, "use"), &format!("{path}.use"))?;
    }
    themes.iter().try_for_each(|(name, _)| check_css_names(data, name))
}

/// One theme: first what each entry holds, then that every colour named leads to a hex, so that `resolve` only reads entries already checked.
fn check_theme(theme: &Json, place: &str) -> Checked {
    let all = need(theme, &["colours", "tones", "strengths", "with_opacity"], place)?;
    for (name, entry) in need(at(all, "colours"), &COLOURS, &format!("{place}.colours"))?.iter() {
        let path = format!("{place}.colours.{name}");
        let entry = need(entry, &["hex", "use"], &path)?;
        if !at(entry, "hex").text().is_some_and(is_hex) {
            return wrong(&format!("{path}.hex"), at(entry, "hex"), "a hex in capitals (#RRGGBB)");
        }
        check_text(at(entry, "use"), &format!("{path}.use"))?;
    }
    let tones = need(at(all, "tones"), &TONES, &format!("{place}.tones"))?;
    for (name, entry) in tones.iter() {
        let path = format!("{place}.tones.{name}");
        let entry = need(entry, &["colour", "chip_text", "means"], &path)?;
        check_text(at(entry, "means"), &format!("{path}.means"))?;
        for key in ["mark", "price_mark"] {
            if *at(entry, key) != Json::Null {
                check_text(at(entry, key), &format!("{path}.{key}"))?;
            }
        }
        if let Some(age) = entry.get("shows_age").filter(|age| !matches!(age, Json::Truth(_))) {
            return wrong(&format!("{path}.shows_age"), age, "true or false");
        }
    }
    let strengths = need(at(all, "strengths"), &WITH_STRENGTH, &format!("{place}.strengths"))?;
    for (name, levels) in strengths.iter() {
        let path = format!("{place}.strengths.{name}");
        if !WITH_STRENGTH.contains(&name) {
            return Err(format!("look.json: {path} is not a tone with strengths: only {} are", WITH_STRENGTH.join(" and ")));
        }
        for (level, chip) in need(levels, &["1", "2"], &path)?.iter() {
            if !["1", "2"].contains(&level) {
                return Err(format!("look.json: {path}.{level} is not a strength: only 1 and 2 are given, and 3 is the tone's own colour"));
            }
            need(chip, &["fill", "text"], &format!("{path}.{level}"))?;
        }
    }
    let with_opacity = need(at(all, "with_opacity"), &[], &format!("{place}.with_opacity"))?;
    for (name, entry) in with_opacity.iter() {
        let path = format!("{place}.with_opacity.{name}");
        let entry = need(entry, &["colour", "opacity", "use"], &path)?;
        check_number(at(entry, "opacity"), &format!("{path}.opacity"), Limit::From0To1)?;
        check_text(at(entry, "use"), &format!("{path}.use"))?;
    }
    for (name, entry) in tones.iter() {
        for key in ["colour", "chip_fill", "chip_text"] {
            if let Some(colour) = entry.get(key) {
                resolve(theme, colour, &format!("{place}.tones.{name}.{key}"))?;
            }
        }
    }
    for (name, levels) in strengths.iter() {
        for (level, chip) in levels.object().into_iter().flat_map(Object::iter) {
            for key in ["fill", "text"] {
                resolve(theme, chip.get(key).unwrap_or(&Json::Null), &format!("{place}.strengths.{name}.{level}.{key}"))?;
            }
        }
    }
    for (name, entry) in with_opacity.iter() {
        resolve(theme, entry.get("colour").unwrap_or(&Json::Null), &format!("{place}.with_opacity.{name}.colour"))?;
    }
    Ok(())
}

fn check_step(entry: &Json, path: &str, faces: &Object) -> Checked {
    let entry = need(entry, &["face", "weight", "overlay", "web", "use"], path)?;
    if at(entry, "face").text().is_none_or(|face| faces.get(face).is_none()) {
        return wrong(&format!("{path}.face"), at(entry, "face"), "a face");
    }
    if !matches!(at(entry, "weight"), Json::Whole(1..=1000)) {
        return wrong(&format!("{path}.weight"), at(entry, "weight"), "a whole number from 1 to 1000");
    }
    if *at(entry, "overlay") != Json::Null {
        need(at(entry, "overlay"), &["size", "line"], &format!("{path}.overlay"))?; // null: the step is for the web only
    }
    need(at(entry, "web"), &["size", "line", "tracking"], &format!("{path}.web"))?;
    for place in ["overlay", "web"] {
        for key in ["size", "line"] {
            if let Some(value) = at(entry, place).get(key) {
                check_number(value, &format!("{path}.{place}.{key}"), Limit::Above(0.0))?;
            }
        }
    }
    check_number(at(entry, "web").get("tracking").unwrap_or(&Json::Null), &format!("{path}.web.tracking"), Limit::None)?;
    check_text(at(entry, "use"), &format!("{path}.use"))
}

/// Every name that look.css declares is a CSS name, and none is declared twice: the second would win without a word.
fn check_css_names(data: &Json, theme: &str) -> Checked {
    let mut keys: Vec<(String, String)> = Vec::new(); // each name, and the key it came from
    for (_, declarations) in css_declarations(data, theme)? {
        for Declaration { name, key, .. } in declarations {
            let mut letters = name.chars();
            if !letters.next().is_some_and(|first| first.is_ascii_lowercase()) || !letters.all(|letter| matches!(letter, 'a'..='z' | '0'..='9' | '-')) {
                return Err(format!(
                    "look.json: {key} gives the CSS name {}, which is not one: a lowercase letter, then lowercase letters, digits and hyphens",
                    repr_text(&format!("--{name}"))
                ));
            }
            if let Some((_, first)) = keys.iter().find(|(known, _)| *known == name) {
                return Err(format!("look.json: --{name} comes from both {first} and {key}"));
            }
            keys.push((name, key));
        }
    }
    Ok(())
}

/// 1 as "1", 1.45 as "1.45": a whole number without its ".0".
fn number(value: &Json) -> String {
    match value {
        Json::Whole(number) => number.to_string(),
        _ => {
            let number = value.number().unwrap_or(f64::NAN);
            if number.fract() == 0.0 { format!("{number:.0}").replace("-0", "0") } else { repr_number(number) }
        }
    }
}

fn tracking(value: &Json) -> String {
    if value.number() == Some(0.0) { "0".to_string() } else { format!("{}em", number(value)) }
}

fn parts(hex: &str) -> [u8; 3] {
    [1..3, 3..5, 5..7].map(|place| hex.get(place).and_then(|two| u8::from_str_radix(two, 16).ok()).unwrap_or(0))
}

/// The colour's three parts, for build.rs.
pub fn rgb(hex: &str) -> [u8; 3] {
    parts(hex)
}

/// One CSS variable: its name without the `--`, the key in look.json that it comes from, and its value.
pub struct Declaration {
    name: String,
    key: String,
    value: String,
}

fn declared(name: impl Into<String>, key: impl Into<String>, value: impl Into<String>) -> Declaration {
    Declaration { name: name.into(), key: key.into(), value: value.into() }
}

fn entries<'a>(data: &'a Json, key: &str) -> Vec<(&'a str, &'a Json)> {
    data.get(key).and_then(Json::object).map(|object| object.iter().collect()).unwrap_or_default()
}

fn field<'a>(entry: &'a Json, key: &str) -> &'a Json {
    entry.get(key).unwrap_or(&Json::Null)
}

fn word<'a>(entry: &'a Json, key: &str) -> &'a str {
    field(entry, key).text().unwrap_or_default()
}

/// A chip's fill and its text at each strength of a tone, 1 to 3, and the key each comes from.
fn strengths<'a>(theme: &'a Json, place: &str, name: &str) -> Vec<(&'a str, &'a Json, &'a Json, String)> {
    let mut found: Vec<_> = theme
        .get("strengths")
        .map(|all| entries(all, name))
        .unwrap_or_default()
        .into_iter()
        .map(|(level, chip)| (level, field(chip, "fill"), field(chip, "text"), format!("{place}.strengths.{name}.{level}")))
        .collect();
    found.sort_by_key(|(level, ..)| *level);
    let tone = theme.get("tones").and_then(|all| all.get(name)).unwrap_or(&Json::Null);
    found.push(("3", chip_fill(tone), field(tone, "chip_text"), format!("{place}.tones.{name}")));
    found
}

fn chip_fill(tone: &Json) -> &Json {
    tone.get("chip_fill").unwrap_or_else(|| field(tone, "colour"))
}

/// What look.css declares, in its order: each section's comment, and its variables.
pub fn css_declarations(data: &Json, theme_name: &str) -> Checked<Vec<(&'static str, Vec<Declaration>)>> {
    let theme = field(field(data, "themes"), theme_name);
    let place = format!("themes.{theme_name}");
    let colours = entries(theme, "colours").into_iter().map(|(name, entry)| declared(name, format!("{place}.colours.{name}"), word(entry, "hex"))).collect();
    let mut tones = Vec::new();
    for (name, tone) in entries(theme, "tones") {
        let key = format!("{place}.tones.{name}");
        for (end, colour) in [("", field(tone, "colour")), ("-chip", chip_fill(tone)), ("-chip-text", field(tone, "chip_text"))] {
            tones.push(declared(format!("{name}{end}"), &key, resolve(theme, colour, &key)?));
        }
    }
    let mut levels = Vec::new();
    for (name, _) in entries(theme, "strengths") {
        for (level, fill, text, key) in strengths(theme, &place, name) {
            levels.push(declared(format!("{name}-{level}"), &key, resolve(theme, fill, &key)?));
            levels.push(declared(format!("{name}-{level}-text"), &key, resolve(theme, text, &key)?));
        }
    }
    let mut opacities = Vec::new();
    for (name, entry) in entries(theme, "with_opacity") {
        let key = format!("{place}.with_opacity.{name}");
        let [red, green, blue] = parts(&resolve(theme, field(entry, "colour"), &key)?);
        opacities.push(declared(name, key, format!("rgba({red}, {green}, {blue}, {})", number(field(entry, "opacity")))));
    }
    opacities.extend(entries(data, "opacities").into_iter().map(|(name, entry)| declared(name, format!("opacities.{name}"), number(field(entry, "value")))));
    let corners = entries(data, "corners").into_iter().map(|(name, entry)| {
        let (large, small) = (number(field(entry, "large")), number(field(entry, "small")));
        declared(word(entry, "css"), format!("corners.{name}.css"), format!("{large}px {small}px {large}px {small}px"))
    });
    let spacing = field(data, "spacing").list().unwrap_or_default().iter().enumerate();
    let sizes = entries(data, "sizes").into_iter().filter_map(|(name, entry)| {
        let css = field(entry, "css").text()?;
        Some(declared(css, format!("sizes.{name}.css"), format!("{}px", number(field(entry, "value")))))
    });
    let face = |name| word(field(field(data, "faces"), name), "web");
    let mut types = vec![declared("face", "faces.system.web", face("system")), declared("mono", "faces.mono.web", face("mono"))];
    for (name, entry) in entries(data, "steps") {
        let (key, web) = (format!("steps.{name}"), field(entry, "web"));
        types.push(declared(format!("type-{name}-size"), &key, format!("{}px", number(field(web, "size")))));
        types.push(declared(format!("type-{name}-weight"), &key, number(field(entry, "weight"))));
        types.push(declared(format!("type-{name}-line"), &key, number(field(web, "line"))));
        types.push(declared(format!("type-{name}-tracking"), &key, tracking(field(web, "tracking"))));
    }
    Ok(vec![
        ("colours", colours),
        ("tones: the colour, a chip's fill and the chip's text", tones),
        ("strengths: deal scales, 3 is the tone's own colour", levels),
        ("colours with opacity, and opacities", opacities),
        ("corners: top-left, top-right, bottom-right, bottom-left", corners.collect()),
        ("spacing", spacing.map(|(at, value)| declared(format!("s{}", at + 1), format!("spacing.{at}"), format!("{}px", number(value)))).collect()),
        ("sizes", sizes.collect()),
        ("type", types),
    ])
}

/// look.json's text as data. A key written twice in one object is an error that names it: JSON would keep the second and drop the first without
/// a word.
pub fn parse(content: &str) -> Checked<Json> {
    let data = Json::parse(content)?;
    match data.twice() {
        Some(way) => Err(format!("look.json: {} is written twice", way.join("."))),
        None => Ok(data),
    }
}

fn notice() -> String {
    format!("generated from leafpeek/look/look.json by {COMMAND}; do not edit")
}

/// The CSS variables, one `:root` block in a fixed order. Follows `build.css_text`.
pub fn css_text(data: &Json) -> Checked<String> {
    check(data)?;
    let mut found = format!("/* {}. */\n:root {{\n", notice());
    for (comment, declarations) in css_declarations(data, THEME)? {
        found += &format!("  /* {comment} */\n");
        for Declaration { name, value, .. } in declarations {
            found += &format!("  --{name}: {value};\n");
        }
    }
    Ok(found + "}\n")
}

/// The plain mark, in the look's colours. Follows `build.mark_text`.
pub fn mark_text(data: &Json) -> Checked<String> {
    check(data)?;
    let theme = field(field(data, "themes"), THEME);
    let colour = |name: &str| resolve(theme, &Json::Text(name.to_string()), "the mark");
    let (canopy, good, vellum, lantern) = (colour("canopy")?, colour("good")?, colour("vellum")?, colour("lantern")?);
    Ok(format!(
        r#"<!-- {}. It is LeafPeek's plain mark, from docs/brand/leafpeek-icon.svg -->
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <title>LeafPeek</title>
  <path d="M15.5 2H27.5C28.9 2 30 3.1 30 4.5V15.5C30 23.5 23.5 30 15.5 30H4.5C3.1 30 2 28.9 2 27.5V16.5C2 8.5 8.5 2 15.5 2Z" fill="{canopy}" stroke="{good}" stroke-width="2"/>
  <circle cx="16" cy="16" r="7.5" fill="{vellum}"/>
  <circle cx="16" cy="16" r="4.75" fill="{canopy}"/>
  <circle cx="17.5" cy="17" r="2" fill="{lantern}"/>
</svg>
"#,
        notice()
    ))
}

/// The colours and tones for plugins in JavaScript, `web/plugin-kit/src/look.ts`.
pub fn kit_text(data: &Json) -> Checked<String> {
    check(data)?;
    let theme = field(field(data, "themes"), THEME);
    // Between quotes only where JavaScript needs them
    let key = |name: &str| if name.bytes().all(|letter| letter.is_ascii_lowercase()) { name.to_string() } else { quoted(name, false) };
    let says = |entry: &Json, key: &str| format!("/** {} */", word(entry, key).replace("*/", "* /"));
    let chip = |fill: &Json, text: &Json, place: &str| -> Checked<String> {
        Ok(format!("{{ fill: {}, text: {} }}", quoted(&resolve(theme, fill, place)?, false), quoted(&resolve(theme, text, place)?, false)))
    };
    let mark = |tone: &Json, key: &str| field(tone, key).text().map_or("null".to_string(), |mark| quoted(mark, false));
    let mut found = format!(
        "// Written by `{COMMAND}` from leafpeek/look/look.json. Never edit this by hand: change that file and run the command.\n\n/** The colours of LeafPeek's look. */\nexport const LOOK = {{\n  colours: {{\n"
    );
    for (name, entry) in entries(theme, "colours") {
        found += &format!("    {}\n    {}: {},\n", says(entry, "use"), key(name), quoted(word(entry, "hex"), false));
    }
    found += "  },\n  /** What LeafPeek draws for each `tone`: its colour on a dark surface, its marks, and its chip, a label with a colour behind the text. `strengths` are the chips for `strength` 1 to 3. */\n  tones: {\n";
    for (name, tone) in entries(theme, "tones") {
        let levels: Vec<String> = match theme.get("strengths").and_then(|all| all.get(name)) {
            None => Vec::new(),
            Some(_) => strengths(theme, "", name).into_iter().map(|(level, fill, text, _)| Ok(format!("{level}: {}", chip(fill, text, name)?))).collect::<Checked<_>>()?,
        };
        found += &format!(
            "    {}\n    {}: {{\n      colour: {},\n      mark: {},\n      price_mark: {},\n      chip: {},\n      strengths: {},\n    }},\n",
            says(tone, "means"),
            key(name),
            quoted(&resolve(theme, field(tone, "colour"), name)?, false),
            mark(tone, "mark"),
            mark(tone, "price_mark"),
            chip(chip_fill(tone), field(tone, "chip_text"), name)?,
            if levels.is_empty() { "null".to_string() } else { format!("{{ {} }}", levels.join(", ")) },
        );
    }
    Ok(found + "  },\n} as const;\n")
}

fn code(theme: &Json, value: &Json) -> Checked<String> {
    let name = value.text().unwrap_or_default();
    let hex = resolve(theme, value, name)?;
    Ok(if name == hex { format!("`{hex}`") } else { format!("{name} (`{hex}`)") })
}

fn table(head: &[&str], rows: Vec<Vec<String>>) -> String {
    let rows: String = rows.into_iter().map(|row| format!("| {} |\n", row.join(" | "))).collect();
    format!("| {} |\n|{}\n{rows}\n", head.join(" | "), "---|".repeat(head.len()))
}

/// Every value in the file as Markdown tables, for docs/look.md. Follows `build.tables_text`.
pub fn tables_text(data: &Json) -> Checked<String> {
    check(data)?;
    let theme = field(field(data, "themes"), THEME);
    let own = |entry: &Json, key: &str| word(entry, key).to_string();
    let mut out = "### Colours\n\n".to_string();
    out += &table(
        &["Name", "Hex", "Use"],
        entries(theme, "colours").into_iter().map(|(name, entry)| vec![name.to_string(), format!("`{}`", word(entry, "hex")), own(entry, "use")]).collect(),
    );
    out += "### Tones\n\n";
    let mut rows = Vec::new();
    for (name, tone) in entries(theme, "tones") {
        let marks: Vec<String> =
            [word(tone, "mark").to_string(), Some(word(tone, "price_mark")).filter(|mark| !mark.is_empty()).map(|mark| format!("{mark} for a price")).unwrap_or_default()]
                .into_iter()
                .filter(|mark| !mark.is_empty())
                .collect();
        let mark = if *field(tone, "shows_age") == Json::Truth(true) {
            "an age".to_string()
        } else if marks.is_empty() {
            "none".to_string()
        } else {
            marks.join(" or ")
        };
        rows.push(vec![format!("`{name}`"), code(theme, field(tone, "colour"))?, mark, code(theme, chip_fill(tone))?, code(theme, field(tone, "chip_text"))?, own(tone, "means")]);
    }
    out += &table(&["Tone", "Colour", "Mark", "Chip fill", "Chip text", "Means"], rows);
    out += "### Strengths\n\nFor `good` and `bad` on a scale, such as a deal. Each is a chip's fill and its text; 3 is the tone's own colour.\n\n";
    let mut rows = Vec::new();
    for (name, _) in entries(theme, "strengths") {
        let mut row = vec![format!("`{name}`")];
        for (_, fill, text, _) in strengths(theme, "", name) {
            row.push(format!("`{}`, {} text", resolve(theme, fill, name)?, code(theme, &Json::Text(resolve(theme, text, name)?))?));
        }
        rows.push(row);
    }
    out += &table(&["Tone", "1", "2", "3"], rows);
    out += "### Colours with opacity\n\n";
    out += &table(
        &["Name", "Is", "Use"],
        entries(theme, "with_opacity")
            .into_iter()
            .map(|(name, entry)| vec![name.to_string(), format!("{} at {}", word(entry, "colour"), number(field(entry, "opacity"))), own(entry, "use")])
            .collect(),
    );
    out += &table(
        &["Opacity", "Value", "Use"],
        entries(data, "opacities").into_iter().map(|(name, entry)| vec![name.to_string(), number(field(entry, "value")), own(entry, "use")]).collect(),
    );
    out += "### Type\n\n";
    out += &table(
        &["Face", "Web", "Mac", "Windows"],
        entries(data, "faces").into_iter().map(|(name, face)| vec![name.to_string(), format!("`{}`", word(face, "web")), own(face, "mac"), own(face, "windows")]).collect(),
    );
    let sizes = |place: &Json| format!("{} / {}", number(field(place, "size")), number(field(place, "line")));
    let steps = entries(data, "steps").into_iter().map(|(name, step)| {
        let (overlay, web) = (field(step, "overlay"), field(step, "web"));
        let overlay = if *overlay == Json::Null { "none (web only)".to_string() } else { sizes(overlay) };
        vec![name.to_string(), overlay, sizes(web), number(field(step, "weight")), tracking(field(web, "tracking")).replace('-', "−"), own(step, "face"), own(step, "use")]
    });
    out += &table(&["Step", "Overlay size / line", "Web size / line", "Weight", "Tracking (web)", "Face", "Use"], steps.collect());
    let spacing: Vec<String> = field(data, "spacing").list().unwrap_or_default().iter().map(number).collect();
    out += &format!("### Spacing, corners and sizes\n\nSpacing steps: {}.\n\n", spacing.join(", "));
    let corners = entries(data, "corners").into_iter().map(|(name, entry)| {
        vec![name.to_string(), format!("{} / {}", number(field(entry, "large")), number(field(entry, "small"))), format!("`--{}`", word(entry, "css")), own(entry, "use")]
    });
    out += &table(&["Corners", "Large / small", "CSS", "Use"], corners.collect());
    let sizes = entries(data, "sizes").into_iter().map(|(name, entry)| {
        let css = if word(entry, "css").is_empty() { "none".to_string() } else { format!("`--{}`", word(entry, "css")) };
        vec![name.to_string(), number(field(entry, "value")), css, own(entry, "use")]
    });
    out += &table(&["Size", "Value", "CSS", "Use"], sizes.collect());
    Ok(out.trim_end_matches('\n').to_string() + "\n")
}

/// The document with the text between its two marker lines replaced by the tables. Follows `build.with_tables`.
pub fn with_tables(document: &str, tables: &str) -> Checked<String> {
    let begin = format!("<!-- The tables below are {}. -->", notice());
    let end = "<!-- End of the generated tables. -->";
    let once = document.matches(&begin).count() == 1 && document.matches(end).count() == 1;
    match document.split_once(&begin).and_then(|(head, rest)| Some((head, rest.split_once(end)?.1))) {
        Some((head, tail)) if once => Ok(format!("{head}{begin}\n\n{tables}\n{end}{tail}")),
        _ => Err(format!("docs/look.md needs one line {} and, after it, one line {}", repr_text(&begin), repr_text(end))),
    }
}

/// A Rust text with this content, for build.rs.
pub fn rust_text(text: &str) -> String {
    quoted(text, false)
}
