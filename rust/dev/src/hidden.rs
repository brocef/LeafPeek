//! Compares what stays on the game while a player hides groups of a plugin's drawings with the book `rust/books/hidden.jsonl.gz` (`tools/answers_hidden.py`): each
//! scene is played, and its last drawing read as the overlay reads it, for each choice of groups. The Debugger is no program in Rust: what it draws in its scene is the last answer of a run
//! in its own book, `debugger-pictures.jsonl.gz`, which `npm test` holds it to.

use std::path::Path;

use host::plugins::Drawing;
use host::settings::Group;
use market::proof::evening::Evening;
use types::ui::{Read, read};
use types::{Json, Object};

use crate::changes::{changed, plain};
use crate::plugins::without_follows;
use crate::through_overlay::{Way, some_went};

/// The run of the Debugger's book that has the messages of its scene.
const OF_THE_DEBUGGER: &str = "hidden groups: the debugger";

/// What the Debugger draws at the end of its scene, by its own book.
fn by_its_book() -> Result<Json, String> {
    let text = crate::gzip::text(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/debugger-pictures.jsonl.gz"))?;
    let (mut last, mut found) = (Json::Null, None);
    for line in text.lines().skip(1) {
        let line = Json::parse(line)?;
        let answer = line.get("answer").ok_or("a line without an answer")?;
        if !answer.is_null() {
            last = changed(&last, answer)?;
            if line.get("run").and_then(Json::text) == Some(OF_THE_DEBUGGER) {
                found = Some(last.clone());
            }
        }
    }
    found.ok_or_else(|| format!("the Debugger's book has no run \"{OF_THE_DEBUGGER}\""))
}

/// The last drawing that the plugin sends in this scene.
fn drawn(scene: &Json, way: &Way) -> Result<Json, String> {
    let steps = scene.get("steps").and_then(Json::list).ok_or("no steps")?;
    let last = match scene.get("plugin").and_then(Json::text) {
        Some("market_analyzer") => {
            let (mut evening, mut last) = (Evening::new(scene.get("evening").ok_or("no evening")?)?, None);
            for step in steps {
                last = evening.answer(step.get("at").and_then(Json::number).ok_or("no time")?, step.get("message").ok_or("no message")?)?;
            }
            last.map(without_follows).ok_or("the last message is answered by no drawing")?
        }
        Some("debugger") => by_its_book()?,
        _ => return Err("a plugin that nobody knows".to_owned()),
    };
    way.take(scene.get("plugin").and_then(Json::text).unwrap_or_default(), &last)?;
    Ok(last)
}

/// A plugin's drawing, in which 5.0 is 5 as in Python, on its way over the host to a display that shows these groups, with the shapes in an order that depends on nothing but themselves.
fn told(drawing: &Json, groups: &[Group], shown: &[&str]) -> Result<(Vec<String>, String), String> {
    let view = Drawing::of(&plain(drawing, false), groups)?.to_json();
    let Read { panel, shapes, .. } = read(&view, &|group| Some(shown.contains(&group)));
    let mut shapes: Vec<String> = shapes.iter().map(|shape| format!("{shape:?}")).collect();
    shapes.sort();
    Ok((shapes, format!("{panel:?}")))
}

/// What the book says is left, as a drawing without groups.
fn left(entries: &[Json], numbers: &Json) -> Result<Json, String> {
    let [shapes, panel] = numbers.list().unwrap_or_default() else { return Err("no numbers".to_owned()) };
    let those = |numbers: &Json| -> Option<Json> {
        let one = |number: &Json| entries.get(usize::try_from(number.whole()?).ok()?).cloned();
        numbers.list()?.iter().map(one).collect::<Option<Vec<_>>>().map(Json::List)
    };
    let (Some(shapes), Some(panel)) = (those(shapes), those(panel)) else { return Err("a number without an entry".to_owned()) };
    Ok(Object::new().with("shapes", shapes).with("panel", panel).into())
}

/// The choices of a scene for which something else stays than the book says, and how many choices it has.
fn different(scene: &Json, way: &Way) -> Result<(Vec<String>, usize), String> {
    let kept = scene.get("left").ok_or("nothing is left")?;
    let (entries, choices) = (kept.get("entries").and_then(Json::list).ok_or("no entries")?, kept.get("drawings").and_then(Json::object).ok_or("no drawings")?);
    let drawing = drawn(scene, way)?;
    // The first choice shows them all
    let group = |name: &str| Group { name: name.to_owned(), description: String::new(), shown: true };
    let groups: Vec<Group> = choices.names().next().unwrap_or_default().split(' ').map(group).collect();
    let mut found = Vec::new();
    for (choice, numbers) in choices.iter() {
        let left = left(entries, numbers)?;
        let many = |name| left.get(name).and_then(Json::list).map_or(0, <[Json]>::len);
        let (shapes, panel) = told(&left, &[], &[])?;
        if shapes.len() != many("shapes") {
            return Err("the display knows not every shape of the book".to_owned());
        }
        if told(&drawing, &groups, &choice.split(' ').collect::<Vec<_>>())? != (shapes, panel) {
            found.push(choice.to_owned());
        }
    }
    Ok((found, choices.len()))
}

pub fn compare(file: &Path, show: bool, first: bool) -> Result<bool, String> {
    let text = crate::gzip::text(file)?;
    let mut lines = text.lines();
    let head = Json::parse(lines.next().unwrap_or_default())?;
    if (head.get("book").and_then(Json::text), head.get("format").and_then(Json::whole)) != (Some("hidden"), Some(1)) {
        return Err("this is no book \"hidden\" of format 1".to_owned());
    }
    let way = Way::new()?;
    let (mut scenes, mut all, mut others) = (0, 0, 0);
    for line in lines {
        let scene = Json::parse(line)?;
        let name = scene.get("scene").and_then(Json::text).unwrap_or_default();
        let (found, choices) = different(&scene, &way).map_err(|why| format!("{name}: {why}"))?;
        (scenes, all, others) = (scenes + 1, all + choices, others + found.len());
        if show {
            found.iter().for_each(|choice| println!("{name}, with {choice} shown: something else stays"));
        }
        if first && others > 0 {
            break;
        }
    }
    println!("{scenes} scenes, {all} choices of groups, {others} of them DIFFERENT");
    Ok(some_went() && all > 0 && others == 0)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The numbers that a book has by their bits, as numbers again.
    fn with_numbers(value: &Json) -> Json {
        let bits = value.object().filter(|fields| fields.len() == 1).and_then(|fields| u64::from_str_radix(fields.get("f64")?.text()?, 16).ok());
        match value {
            _ if bits.is_some() => Json::Fraction(bits.map(f64::from_bits).unwrap_or_default()),
            Json::List(values) => values.iter().map(with_numbers).collect(),
            Json::Object(fields) => Json::Object(fields.iter().map(|(name, value)| (name, with_numbers(value))).collect()),
            other => other.clone(),
        }
    }

    /// How many drawings of this book LeafPeek's core and the overlay take, and of how many the book has the checksum alone.
    fn taken(way: &Way, text: &str) -> Result<(usize, usize), String> {
        let (mut last, mut taken, mut sums) = (Json::Null, 0, 0);
        for (number, line) in (2..).zip(text.lines().skip(1)) {
            let line = Json::parse(line)?;
            let answer = line.get("answer").ok_or("a line without an answer")?;
            if answer.get("sha256").is_some() {
                sums += 1;
            } else if !answer.is_null() {
                last = changed(&last, answer)?;
                let drawing = with_numbers(&last);
                if drawing.get("shapes").is_none() || drawing.get("panel").is_none() {
                    return Err(format!("line {number} is no drawing"));
                }
                way.take("debugger", &drawing).map_err(|why| format!("line {number}: {why}"))?;
                taken += 1;
            }
        }
        Ok((taken, sums))
    }

    /// `npm test` holds the Debugger to its books, and nothing there asks the core. The older one has the forms of LeafPeek 0.3, which the core still takes. Where it has a checksum there is no drawing to hand over:
    /// the newer one plays all runs of the older one too, and has every drawing whole.
    #[test]
    fn every_drawing_in_the_debugger_s_books_is_taken_by_the_core_and_the_overlay() -> Result<(), String> {
        let (way, books) = (Way::new()?, Path::new(env!("CARGO_MANIFEST_DIR")).join("../books"));
        let older = std::fs::read_to_string(books.join("debugger.jsonl")).map_err(|why| why.to_string())?;
        assert_eq!(taken(&way, &older)?, (809, 842));
        assert_eq!(taken(&way, &crate::gzip::text(&books.join("debugger-pictures.jsonl.gz"))?)?, (3232, 0));
        Ok(())
    }
}
