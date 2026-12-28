//! `leafpeek recording`: what a recording holds, what there are, and cutting out the parts worth keeping. Follows `leafpeek/tools/info.py`; its
//! `task-folders` is in `task_folders.rs`, and what happens in a recording in `moments.rs`.

use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

use files::Files;
use frames::cutting::{self, Purpose};
use frames::recording::read_entries;
use frames::{Problem, labels};
use types::Json;

use crate::arguments::Given;
use crate::around::{Around, Done};
use crate::events::{general, said};
use crate::recordings::wrong;
use crate::{moments, showing, task_folders};

/// `entry[name]`
pub fn field<'a>(entry: &'a Json, name: &str) -> Result<&'a Json, Problem> {
    entry.get(name).ok_or_else(|| Problem::Fault(format!("an entry of it has no {name}")))
}

/// `entry[name]`, a number.
pub fn number(entry: &Json, name: &str) -> Result<f64, Problem> {
    field(entry, name)?.number().ok_or_else(|| Problem::Fault(format!("in an entry of it {name} is no number")))
}

/// `entry["type"]`
pub fn kind(entry: &Json) -> Result<&str, Problem> {
    field(entry, "type")?.text().ok_or_else(|| Problem::Fault("in an entry of it type is no text".to_owned()))
}

/// The program and version that a header names. Recordings made before the project was renamed name it otherwise.
fn made_by(header: &Json) -> String {
    match (header.get("leafpeek"), header.get("maplesyrup")) {
        (Some(version), _) => format!("leafpeek {}", said(version)),
        (None, Some(version)) => format!("maplesyrup {} (LeafPeek's earlier name)", said(version)),
        (None, None) => "an unknown program".to_owned(),
    }
}

/// Whether Python takes the value for true.
fn is_something(value: &&Json) -> bool {
    match value {
        Json::Null | Json::Bool(false) => false,
        Json::Text(text) => !text.is_empty(),
        other => other.number() != Some(0.0) && other.list().is_none_or(|list| !list.is_empty()) && other.object().is_none_or(|object| !object.is_empty()),
    }
}

fn summarise(files: &dyn Files, path: &Path) -> Result<Vec<String>, Problem> {
    let entries = read_entries(files, path).collect::<Result<Vec<_>, _>>()?;
    let (header, body) = entries.split_first().ok_or_else(|| Problem::Fault("it is empty".to_owned()))?;
    let (mut kinds, mut failures) = (BTreeMap::<&str, usize>::new(), BTreeMap::<String, usize>::new());
    let (mut sizes, mut gaps, mut in_gap) = (BTreeSet::new(), 0, false);
    for entry in body {
        let kind = kind(entry)?;
        *kinds.entry(kind).or_default() += 1;
        if kind == "capture_failure" {
            *failures.entry(said(field(entry, "reason")?)).or_default() += 1;
            gaps += usize::from(!std::mem::replace(&mut in_gap, true));
        } else if kind == "frame" {
            let drawing = field(entry, "drawing")?;
            sizes.insert((number(drawing, "width")? as i64, number(drawing, "height")? as i64));
            in_gap = false;
        }
    }
    let of_kind = |kind: &str| kinds.get(kind).copied().unwrap_or_default();
    let or_unknown = |name: &str| header.get(name).map_or_else(|| "unknown".to_owned(), said);
    let listed = |texts: Vec<String>, none: &str| if texts.is_empty() { none.to_owned() } else { texts.join(", ") };
    let failed = if failures.is_empty() {
        "0".to_owned()
    } else {
        let each = failures.iter().map(|(reason, count)| format!("{reason}: {count}")).collect::<Vec<_>>();
        format!("{} ({})", failures.values().sum::<usize>(), each.join(", "))
    };
    let mut lines = vec![
        format!("recording: {}", path.display()),
        format!("created: {} by {} on {}", or_unknown("created"), made_by(header), or_unknown("platform")),
        format!("length: {:.1} s", body.last().map_or(Ok(0.0), |last| number(last, "t"))?),
        format!("frames: {}", of_kind("frame")),
        format!("capture failures: {failed}"),
        format!("gaps: {gaps}"),
        format!("drawing sizes: {}", listed(sizes.iter().map(|(width, height)| format!("{width} × {height}")).collect(), "none")),
        format!("windows found / lost: {} / {}", of_kind("window_found"), of_kind("window_lost")),
    ];
    if let Some(category) = header.get("category").filter(is_something) {
        lines.push(format!("category: {}", said(category)));
    }
    if let Some(from) = header.get("cut_from") {
        let (start, end) = (number(from, "start")?, number(from, "end")?);
        lines.push(format!("cut from: {}, {} to {} s", said(field(from, "recording")?), general(start), general(end)));
    }
    if let Some(notes) = header.get("notes").filter(is_something) {
        lines.push(format!("notes: {}", said(notes)));
    }
    let of = |wanted: &'static str| body.iter().filter(move |entry| kind(entry).is_ok_and(|kind| kind == wanted));
    let steps: Vec<_> = of("step").collect();
    if !steps.is_empty() {
        lines.push(format!("steps: {}", steps.len()));
        for step in steps {
            // Each attempt of a redone step has its own end, so ends are matched by step and attempt; the last one counts
            let attempt = |entry: &Json| entry.get("attempt").cloned().unwrap_or(Json::Null);
            let id = field(step, "id")?;
            let end = of("step_end").rfind(|end| end.get("id") == Some(id) && attempt(end) == attempt(step));
            let discarded = end.and_then(|end| end.get("discarded")).filter(is_something).is_some();
            lines.push(format!("  {:8.1} s  {}{}", number(step, "t")?, said(id), if discarded { " (discarded)" } else { "" }));
        }
    }
    for note in of("note") {
        lines.push(format!("  {:8.1} s  note: {}", number(note, "t")?, said(field(note, "text")?)));
    }
    if files.exists(&path.join(labels::FILE)) {
        let labels = labels::read(files, path)?; // one for each picture: a later line for a picture wins
        let checked = labels.iter().filter(|(_, label)| label.get("checked_by").filter(is_something).is_some()).count();
        lines.push(format!("labelled frames: {} ({checked} checked)", labels.len()));
    }
    let samples = path.join("samples.jsonl");
    if files.exists(&samples) {
        let text = files.read(&samples).map_err(Problem::with(&samples))?;
        let count = String::from_utf8_lossy(&text).lines().filter(|line| !line.trim_matches(python::is_space).is_empty()).count();
        lines.push(format!("sampled frames: {count}"));
    }
    Ok(lines)
}

fn list(around: &Around) -> Done {
    let found = match cutting::listing(&*around.shelf.files, &around.data_folder(true)?.join("recordings")) {
        Ok(found) => found,
        Err(problem) => return wrong(problem, around),
    };
    for one in &found.found {
        let category = if one.category.is_empty() { "-" } else { &one.category };
        let megabytes = one.bytes as f64 / 1e6;
        let needed = match &one.needed_by {
            Ok(by) if by.is_empty() => String::new(),
            Ok(by) => format!("  (needed by {})", by.join(", ")),
            Err(why) => format!("  ({why})"),
        };
        around.out.line(format!("{category:14} {:38} {:6.0} s {:5} frames {megabytes:6.0} MB  {}{needed}", one.name, one.seconds, one.frames, one.notes));
    }
    // Python stops at the first of these
    found.odd.iter().for_each(|(name, why)| around.errors.line(format!("{name} is left out, since it holds something that no LeafPeek writes: {why}")));
    Ok(i32::from(!found.odd.is_empty() || found.found.iter().any(|one| one.needed_by.is_err())))
}

pub fn run(given: &Given, around: &Around) -> Done {
    let action = given.text("action").unwrap_or_default();
    match action {
        "task-folders" => return task_folders::run(given.text("task_files").map(Path::new), around),
        "list" => return list(around),
        "shows" => return showing::shows(given, around),
        "find" => return showing::find(given, around),
        _ => {}
    }
    let (files, path) = (&*around.shelf.files, around.recording_path(given.text("name").unwrap_or_default())?);
    let (category, notes) = (given.text("category").unwrap_or_default(), given.text("notes"));
    let done = match action {
        "info" => summarise(files, &path).map(|lines| around.out.line(lines.join("\n"))),
        "moments" => return moments::run(&path, around),
        "cut" => {
            let new = given.text("new").unwrap_or_default();
            let time = |name| given.number(name).unwrap_or_default();
            let purpose = Purpose { category, notes: notes.unwrap_or_default() };
            let cut = cutting::cut(files, &path, &around.recording_path(new)?, (time("start"), time("end")), purpose);
            cut.map(|frames| around.out.line(format!("{new}: {frames} frames")))
        }
        _ => {
            let needed_by = given.text("needed_by");
            let not_needed = given.is("not_needed");
            let wrongly = if given.text("category").is_none() && ((needed_by.is_none() && !not_needed) || notes.is_some()) {
                Some("--category is required, except with --needed-by or --not-needed alone")
            } else if needed_by.is_some_and(|by| by.trim().is_empty()) {
                Some("--needed-by must name a work item or a test; --not-needed says that nothing rests on the recording any more")
            } else if needed_by.is_some() && not_needed {
                Some("give either --needed-by or --not-needed")
            } else {
                None
            };
            if let Some(why) = wrongly {
                around.errors.line(format!("error: {why}"));
                return Ok(2);
            }
            let described = given.text("category").map_or(Ok(()), |category| cutting::describe(files, &path, category, notes));
            let removed = || {
                let removed = cutting::not_needed(files, &path)?;
                let what = if removed.is_empty() { "nothing rested on it".to_owned() } else { format!("no longer needed by {}", removed.join(", ")) };
                around.out.line(format!("{}: {what}", given.text("name").unwrap_or_default()));
                Ok(())
            };
            described.and_then(|()| needed_by.map_or(Ok(()), |by| cutting::needed(files, &path, by))).and_then(|()| if not_needed { removed() } else { Ok(()) })
        }
    };
    done.map_or_else(|problem| wrong(problem, around), |()| Ok(0))
}
