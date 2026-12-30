//! Compares what stays on the game while a player hides groups of a plugin's drawings with the book `rust/books/hidden.jsonl.gz` (`tools/answers_hidden.py`): each
//! scene is played, and its last drawing read as the overlay reads it, for each choice of groups.

use std::path::Path;

use debugger::Debugger;
use host::plugins::Drawing;
use host::settings::Group;
use market::proof::evening::Evening;
use plugin::{Around, Runner};
use types::ui::{Read, read};
use types::{Json, Object};

use crate::plugins::without_follows;
use crate::small_plugins::plain;
use crate::through_overlay::{Way, some_went};

/// What a plugin answers to a message that comes at a time.
type Answer = Box<dyn FnMut(f64, &Json) -> Result<Option<Json>, String>>;

/// The last drawing that the plugin sends in this scene.
fn drawn(scene: &Json, way: &Way) -> Result<Json, String> {
    let steps = scene.get("steps").and_then(Json::list).ok_or("no steps")?;
    let mut answer: Answer = match scene.get("plugin").and_then(Json::text) {
        Some("market_analyzer") => {
            let mut evening = Evening::new(scene.get("evening").ok_or("no evening")?)?;
            Box::new(move |at, message| Ok(evening.answer(at, message)?.map(without_follows)))
        }
        Some("debugger") => {
            let mut runner = Runner::new(Debugger::default(), Around::for_tests());
            Box::new(move |_, message| Ok(runner.receive(message)?.pop()))
        }
        _ => return Err("a plugin that nobody knows".to_owned()),
    };
    let mut last = None;
    for step in steps {
        last = answer(step.get("at").and_then(Json::number).ok_or("no time")?, step.get("message").ok_or("no message")?)?;
    }
    let last = last.ok_or("the last message is answered by no drawing")?;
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
