//! The overlay's check of a view, before anything of it is kept, logged or written (docs/plugins.md, "What the overlay takes").
//!
//! `words.rs` has the lines, written from elements.json. What no line can say stands here: that no two plugins have one name, where a plugin comes from when the
//! page does not say, that a title is seen and steers nothing (`titles.rs`), what stands in `earlier`, and the drawings themselves, which are checked by the core's own code.
//!
//! What it says of a mistake names the place by position and by LeafPeek's own field names, never a text or a name that was sent.

use super::fields::{At, colour, field, is_text, list};
use super::parts::check_part;
use super::shapes::check_shape;
use super::titles::{is_title, steers};
use super::words::{FROM_THE_CORE, LARGEST_LABEL, LONGEST_NAME, MOST_CHOICES, MOST_ENTRIES_TOGETHER, MOST_LETTERS_TOGETHER, MOST_SHAPES_TOGETHER, VIEW, VIEW_EARLIER_CORE};
use super::{Checked, Count, Wrong, check_grouped, check_limits};
use crate::{Json, Object};

/// One field of a view: what it holds, and what happens to anything else.
#[derive(Debug)]
pub(super) struct Line {
    pub name: &'static str,
    pub holds: Holds,
    pub null: bool,
    pub needed: bool,
    pub missing: Missing,
    pub beyond: Beyond,
}

#[derive(Debug)]
pub(super) enum Holds {
    Number(f64, f64),
    Whole(i64, i64),
    Truth,
    Word(&'static [&'static str]),
    /// So many letters.
    Text(usize, usize),
    /// A name of a plugin or a group; false: of an area, which has no `-`.
    Name(bool),
    Object(&'static [Line]),
    /// A list with these in their order.
    InOrder(&'static [Line]),
    List(&'static [Line], usize, usize),
    /// An object whose keys are names of areas, each with a list in order.
    ListsByName(&'static [Line], usize, usize),
    /// Lists of numbers from 0 to this, at most so many together.
    Places(usize),
    Earlier,
}

/// What counts where a field is not there.
#[derive(Debug)]
pub(super) enum Missing {
    LeftOut,
    Whole(i64),
    Truth(bool),
    Text(&'static str),
}

/// What happens to what a field may not hold.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(super) enum Beyond {
    Refused,
    /// A text's first letters are taken.
    Cut,
    /// A list's first entries are taken.
    First,
    PassedOver,
}

/// Why something is not taken.
enum Out {
    /// Nothing of the view is.
    Refused(Wrong),
    /// Only the entry of a list that it stands in is not.
    PassedOver,
}

/// What became of one plugin's drawing.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Drawn {
    Taken,
    /// It is not what the description allows: the place of the mistake.
    Refused(Wrong),
    /// All drawings before it and this one are too much together.
    TooMuch,
}

/// A view that may be drawn.
#[derive(Debug, Clone, PartialEq)]
pub struct Taken {
    /// Only the keys that the description lists, each within its limits. Each plugin has a `panel` and `shapes`, which are empty where its drawing was not taken.
    pub view: Json,
    /// For each of the view's plugins, in their order.
    pub drawings: Vec<Drawn>,
}

/// The core's own name among the owners of settings. In `earlier` and in the overlay's file it stands beside the plugins' names, so no plugin may have it.
pub const CORE: &str = "core";

/// The view as it may be drawn, or the place of the mistake for which nothing of it is taken.
pub fn check_view(view: &Json) -> Checked<Taken> {
    let Some(fields) = view.object() else { return Err(Wrong::new("Wrong", "the view is not an object")) };
    let mut taken = match lines(fields, VIEW, &At::NOWHERE) {
        Ok(taken) => taken,
        Err(Out::Refused(wrong)) => return Err(wrong),
        Err(Out::PassedOver) => return Err(Wrong::new("Wrong", "the view lacks a field")),
    };
    let scale = field(&taken, "scale").number().unwrap_or(1.0);
    let sent = field(fields, "plugins").list().unwrap_or_default();
    let checked: Vec<Json> = taken.remove("plugins").and_then(|plugins| plugins.list().map(<[Json]>::to_vec)).unwrap_or_default();
    let mut names = Vec::new();
    let (mut plugins, mut drawings, mut together, mut full) = (Vec::new(), Vec::new(), Count::default(), false);
    for (number, (plugin, sent)) in (1..).zip(checked.into_iter().zip(sent)) {
        let place = At::top("plugin", number);
        let Json::Object(mut plugin) = plugin else { continue };
        let name = field(&plugin, "name").text().unwrap_or_default().to_owned();
        if name == CORE {
            return Err(place.wrong("a plugin with the name of the core's own settings"));
        }
        if names.contains(&name) {
            return Err(place.wrong("two plugins with one name"));
        }
        names.push(name);
        if !plugin.has("from") {
            if fields.has("elements") {
                return Err(place.wrong("no from"));
            }
            plugin.set("from", "leafpeek"); // a page of 0.4.0, which has no others
        }
        if !field(&plugin, "title").text().is_some_and(is_title) {
            return Err(place.wrong("a title that nobody sees, or with a sign that steers the writing"));
        }
        if field(&plugin, "short_title").text().is_some_and(|short| !short.is_empty() && !is_title(short)) {
            plugin.set("short_title", Json::Null); // the title then stands in its place
        }
        if field(&plugin, "groups").list().unwrap_or_default().iter().any(|group| group.get("description").and_then(Json::text).is_some_and(steers)) {
            return Err(place.wrong("a group's description with a sign that steers the writing"));
        }
        let (mut panel, mut shapes, mut drawn) = (Vec::new(), Vec::new(), Drawn::Taken);
        match check_drawing(sent, &plugin, scale) {
            Err(wrong) => drawn = Drawn::Refused(wrong),
            Ok((count, ..)) if count == Count::default() => {} // it draws nothing, so nothing of it is missing
            Ok((count, its_panel, its_shapes)) => {
                let all = Count {
                    shapes: together.shapes + count.shapes + count.today,
                    entries: together.entries + count.entries,
                    letters: together.letters + count.letters,
                    ..together
                };
                full |= all.shapes > MOST_SHAPES_TOGETHER || all.entries > MOST_ENTRIES_TOGETHER || all.letters > MOST_LETTERS_TOGETHER;
                if full {
                    drawn = Drawn::TooMuch;
                } else {
                    (together, panel, shapes) = (all, its_panel, its_shapes);
                }
            }
        }
        drawings.push(drawn);
        plugins.push(Json::Object(plugin.with("panel", panel).with("shapes", shapes)));
    }
    if let Some(earlier) = fields.get("earlier").and_then(Json::object) {
        taken.set("earlier", check_earlier(earlier, &names));
    }
    Ok(Taken { view: taken.with("plugins", plugins).into(), drawings })
}

/// A plugin's panel and shapes, in the new forms alone: the core has turned the others into these, but for a row inside another part, and put what follows
/// something in its place.
fn check_drawing(sent: &Json, plugin: &Object, scale: f64) -> Checked<(Count, Vec<Json>, Vec<Json>)> {
    let groups: Vec<&str> = field(plugin, "groups").list().unwrap_or_default().iter().filter_map(|group| group.get("name")?.text()).collect();
    let all = |name: &str| sent.get(name).map_or(Ok(&[][..]), |all| list(all, &At::NOWHERE, &format!("the drawing's {name}")));
    let (mut count, mut panel, mut shapes) = (Count::default(), Vec::new(), Vec::new());
    for (number, shape) in (1..).zip(all("shapes")?) {
        let place = At::top("shape", number);
        let old = matches!(shape.get("shape").and_then(Json::text), Some("box" | "text"));
        if old || shape.get("follows").is_some() {
            return Err(place.wrong("a form that only the core takes"));
        }
        let mut shape = check_grouped(shape, &place, &mut count, Some(&groups), |shape, count| check_shape(shape, &place, count))?;
        // It can have been made for the scale of a moment ago, so it is drawn smaller and not refused
        let largest = LARGEST_LABEL as f64 * scale;
        if shape.get("size").and_then(Json::number).is_some_and(|size| size > largest) {
            shape.set("size", largest);
        }
        shapes.push(shape.into());
    }
    for (number, part) in (1..).zip(all("panel")?) {
        let place = At::top("panel", number);
        if part.object().is_some_and(|part| !part.has("type")) {
            return Err(place.wrong("a row without a type, which only the core takes")); // inside another part the core passes it on, and `read` has a line for it
        }
        let kind = part.get("type").and_then(Json::text).unwrap_or_default();
        let (mut rest, mut kept) = (part.object().cloned().unwrap_or_default(), Object::new());
        for (_, name) in FROM_THE_CORE.iter().filter(|(own, name)| *own == kind && part.get(name).is_some() && part.get("tone").is_none()) {
            kept.set(*name, colour(field(&rest, name), &place, name)?);
            rest.remove(name);
        }
        let part = if kept.is_empty() { part } else { &Json::from(rest) };
        let mut found = check_grouped(part, &place, &mut count, Some(&groups), |part, count| check_part(part, &place, count))?;
        found.update(kept);
        panel.push(found.into());
    }
    check_limits(&count)?;
    Ok((count, panel, shapes))
}

/// What the player chose before the overlay kept its own settings. It comes from old files, so a wrong entry costs only itself.
fn check_earlier(earlier: &Object, plugins: &[String]) -> Object {
    let mut found = Object::new();
    if let Some(Ok(core)) = earlier.get(CORE).and_then(Json::object).map(|core| lines(core, VIEW_EARLIER_CORE, &At::NOWHERE)) {
        found.set(CORE, core);
    }
    let mut room = MOST_CHOICES;
    for plugin in plugins {
        let known = |name: &str| name == "shown" || name.strip_prefix("show_").is_some_and(|group| group.chars().count() <= LONGEST_NAME);
        let choices = earlier.get(plugin).and_then(Json::object).into_iter().flat_map(Object::iter).filter(|(name, value)| known(name) && value.truth().is_some());
        let choices: Object = choices.take(room).map(|(name, value)| (name, value.clone())).collect();
        room -= choices.len();
        if !choices.is_empty() {
            found.set(plugin.as_str(), choices);
        }
    }
    found
}

/// What of an object the lines take. Any other key is dropped unread, since a newer page may send more.
fn lines(fields: &Object, lines: &[Line], place: &At) -> Result<Object, Out> {
    let mut found = Object::new();
    for line in lines {
        let place = place.part(line.name);
        let value = match fields.get(line.name) {
            Some(value) => held(value, line, &place)?,
            None => None,
        };
        match (value, &line.missing) {
            (Some(value), _) => found.set(line.name, value),
            (None, Missing::Whole(number)) => found.set(line.name, *number),
            (None, Missing::Truth(truth)) => found.set(line.name, *truth),
            (None, Missing::Text(text)) => found.set(line.name, *text),
            (None, Missing::LeftOut) if !line.needed => {}
            (None, Missing::LeftOut) if line.beyond == Beyond::Refused => return Err(Out::Refused(place.wrong("it is not there"))),
            (None, Missing::LeftOut) => return Err(Out::PassedOver),
        }
    }
    Ok(found)
}

/// Whether a plugin or a group can have this name: 1 to 40 of `a` to `z`, digits, `_` and `-`.
pub fn is_plugin_name(name: &str) -> bool {
    (1..=LONGEST_NAME).contains(&name.len()) && name.bytes().all(|letter| matches!(letter, b'a'..=b'z' | b'0'..=b'9' | b'_' | b'-'))
}

fn is_name(value: &Json, with_dash: bool) -> bool {
    value.text().is_some_and(|name| is_plugin_name(name) && (with_dash || !name.contains('-')))
}

/// What is taken of a field's value; None where it counts as not there.
fn held(value: &Json, line: &Line, place: &At) -> Result<Option<Json>, Out> {
    if line.null && value.is_null() {
        return Ok(Some(Json::Null));
    }
    let refuses = line.beyond == Beyond::Refused;
    let refused = |what: &str| if refuses { Err(Out::Refused(place.wrong(what))) } else { Ok(None) };
    let fits = match &line.holds {
        Holds::Number(least, most) => value.number().is_some_and(|number| (*least..=*most).contains(&number)),
        Holds::Whole(least, most) => value.whole().is_some_and(|number| (*least..=*most).contains(&number)),
        Holds::Truth => value.truth().is_some(),
        Holds::Word(words) => value.text().is_some_and(|word| words.contains(&word)),
        Holds::Name(with_dash) => is_name(value, *with_dash),
        Holds::Places(most) => value.list().is_some_and(|all| {
            let numbers = || all.iter().flat_map(|one| one.list().unwrap_or_default());
            let known = |number: &Json| number.whole().and_then(|number| usize::try_from(number).ok()).is_some_and(|number| number <= *most);
            all.len() <= *most && all.iter().all(|one| one.list().is_some()) && numbers().count() <= *most && numbers().all(known)
        }),
        Holds::Text(least, most) => {
            if !is_text(value) {
                return refused("it is not text");
            }
            let Some(text) = value.text() else { return refused("it has half a letter in it") };
            let letters = text.chars().count();
            if letters > *most && line.beyond == Beyond::Cut {
                return Ok(Some(text.chars().take(*most).collect::<String>().into()));
            }
            (*least..=*most).contains(&letters)
        }
        Holds::Object(inner) => return value.object().map_or_else(|| refused("it is not an object"), |fields| lines(fields, inner, place).map(|found| Some(found.into()))),
        Holds::InOrder(inner) => return in_order(value, inner, place).map_or_else(|| refused("it is not a list of so many numbers within their limits"), |found| Ok(Some(found))),
        Holds::ListsByName(inner, least, most) => {
            let Some(fields) = value.object().filter(|fields| (*least..=*most).contains(&fields.len())) else { return refused("it is not an object, or has too many entries") };
            let mut found = Object::new();
            for (number, (name, one)) in (1..).zip(fields.iter()) {
                let place = place.numbered("entry", number);
                match in_order(one, inner, &place).filter(|_| is_name(&name.into(), false)) {
                    Some(one) => found.set(name, one),
                    None if refuses => return Err(Out::Refused(place.wrong("its name or its numbers are beyond their limits"))),
                    None => {}
                }
            }
            return Ok(Some(found.into()));
        }
        Holds::List(inner, least, most) => {
            let Some(all) = value.list() else { return refused("it is not a list") };
            if refuses && !(*least..=*most).contains(&all.len()) {
                return refused("it has too many or too few entries");
            }
            let mut found = Vec::new();
            for (number, one) in (1..).zip(all.iter().take(*most)) {
                let place = place.numbered("entry", number);
                match one.object().map(|fields| lines(fields, inner, &place)) {
                    Some(Ok(one)) => found.push(Json::Object(one)),
                    Some(Err(Out::Refused(wrong))) => return Err(Out::Refused(wrong)),
                    None if refuses => return Err(Out::Refused(place.wrong("it is not an object"))),
                    None | Some(Err(Out::PassedOver)) => {}
                }
            }
            return Ok(Some(found.into()));
        }
        Holds::Earlier => return Ok(None), // it is looked at once the plugins are known
    };
    if fits { Ok(Some(value.clone())) } else { refused("it is beyond its limits, or of another kind") }
}

/// A list with a value for each of these lines; None where one does not fit.
fn in_order(value: &Json, inner: &[Line], place: &At) -> Option<Json> {
    let all = value.list().filter(|all| all.len() == inner.len())?;
    all.iter().zip(inner).map(|(one, line)| held(one, line, place).ok().flatten()).collect::<Option<Vec<_>>>().map(Json::from)
}
