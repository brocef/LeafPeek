//! Every drawing that LeafPeek's own plugins make while their books are compared also goes the way to the overlay: the host checks it and puts its shapes in their
//! places, and then the overlay's check has to take it. So a check that is stricter than what the plugins draw is found before anybody uses it.

use std::cell::Cell;
use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use host::given::{CoreLog, Line, Log};
use host::plugins::Drawing;
use host::settings::Group;
use types::ui::check::{Drawn, check_view};
use types::{Json, Object};
use web::plugins::manifests;

use crate::book;

thread_local! {
    static SEEN: Cell<usize> = const { Cell::new(0) };
}

/// The plugins' manifests are good, so that there is nothing to say of them.
struct Quiet;

impl CoreLog for Quiet {
    fn take(&self, _line: Line) {}
}

/// Plugins' groups and titles, by their names.
pub struct Way(BTreeMap<String, (String, Vec<Group>)>);

impl Way {
    pub fn new() -> Result<Self, String> {
        let log: Log = Arc::new(Quiet);
        Ok(Self(manifests(&log)?.into_iter().map(|manifest| (manifest.name, (manifest.title, manifest.groups))).collect()))
    }

    /// Why the overlay would not draw what this plugin sends in a `draw` message. Any other message is no drawing.
    pub fn take(&self, plugin: &str, message: &Json) -> Result<(), String> {
        if message.get("shapes").is_none() || message.get("panel").is_none() {
            return Ok(());
        }
        let (title, groups) = self.0.get(plugin).ok_or_else(|| format!("no plugin {plugin}"))?;
        let drawing = Drawing::checked_for(message, groups, true)?.in_place(|_| Some((3, 4)), |name| name == "panel");
        let of_group = |group: &Group| Json::Object(Object::new().with("name", group.name.as_str()).with("description", group.description.as_str()).with("shown", group.shown));
        let mut entry = Object::new().with("name", plugin).with("title", title.as_str()).with("on", true).with("from", "leafpeek");
        entry.set("groups", groups.iter().map(of_group).collect::<Json>());
        entry.update(drawing.object().cloned().unwrap_or_default());
        // As the page sends it: written and read again
        let view = Object::new().with("elements", 1).with("scale", 1).with("plugins", vec![Json::from(entry)]);
        let view = Json::parse_text_strictly(&Json::from(view).written())?;
        let taken = check_view(&view).map_err(|wrong| wrong.text)?;
        SEEN.set(SEEN.get() + 1);
        match taken.drawings.as_slice() {
            [Drawn::Taken] => Ok(()),
            other => Err(format!("the overlay does not take it: {other:?}")),
        }
    }
}

/// Says how many drawings went this way since the last time; false for none, which would prove nothing.
pub fn some_went() -> bool {
    let seen = SEEN.take();
    println!("{seen} drawings went through the overlay's check");
    seen > 0
}

/// The Progression Tracker's drawings, as its book has them: after each step what differs from the one before, with each part under a key of its own.
pub fn tracker(file: &Path) -> Result<bool, String> {
    let way = Way::new()?;
    for (number, line) in (2..).zip(&book::lines(file, "functions")?) {
        let line = Json::parse(line).map_err(|why| format!("line {number}: {why}"))?;
        if line.get("function").and_then(Json::text) != Some("tracker") {
            continue;
        }
        let mut parts: BTreeMap<usize, Json> = BTreeMap::new();
        for step in line.get("answer").and_then(Json::list).ok_or("no answer")? {
            for (name, part) in step.object().ok_or("no changes")?.iter() {
                let Some(at) = name.strip_prefix("panel ").and_then(|at| at.parse().ok()) else { continue };
                if part.is_null() {
                    parts.remove(&at)
                } else {
                    parts.insert(at, part.clone())
                };
            }
            let panel: Vec<Json> = parts.values().cloned().collect();
            if !panel.is_empty() {
                let drawing = Object::new().with("type", "draw").with("shapes", Vec::<Json>::new()).with("panel", panel).with("data", Json::Null);
                way.take("progression_tracker", &drawing.into()).map_err(|why| format!("line {number}: {why}"))?;
            }
        }
    }
    Ok(some_went())
}
