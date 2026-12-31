//! The book `host-process`: a player's host driven by hand, and the program itself.

use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::{Duration, Instant};

use host::plugins::VERSION;
use types::{Json, Object};

use super::protocol::AllSilent;
use super::{as_book, content, root};
use crate::plugins::settings::truth;
use crate::plugins::{locked, text};
use crate::process::Stepped;

fn said(error: std::io::Error) -> String {
    error.to_string()
}

/// The bytes of a message to standard input.
fn message(step: &Json) -> Result<Vec<u8>, String> {
    if let Some(raw) = step.get("raw") {
        return content(raw);
    }
    let data = if let Some(json) = step.get("json") {
        json.written().into_bytes()
    } else if let Some(picture) = step.get("picture").and_then(Json::text) {
        let picture = std::fs::read(root().join(picture)).map_err(said)?;
        let head = step.get("head").map(Json::written).unwrap_or_default();
        let length = u32::try_from(head.len()).unwrap_or_default().to_be_bytes();
        if head.is_empty() { picture } else { [&length[..], head.as_bytes(), &picture].concat() }
    } else {
        step.get("content").map(content).transpose()?.unwrap_or_default()
    };
    Ok(host::process::message(text(step, "kind")?.bytes().next().ok_or("no kind")?, &data))
}

/// The word that stands for a page in the book.
fn page(html: &str) -> Result<String, String> {
    let read = |path: &str| std::fs::read_to_string(root().join(path)).map_err(said);
    let look = format!("<style>\n{}</style>", read("leafpeek/look/look.css")?);
    if read("leafpeek/host/web/panel.html")?.replace(r#"<link rel="stylesheet" href="/look.css">"#, &look) == html {
        return Ok("{panel page}".to_string());
    }
    let folders = std::fs::read_dir(root().join("leafpeek/plugins")).map_err(said)?;
    let own = folders.filter_map(Result::ok).find(|one| std::fs::read_to_string(one.path().join("web/index.html")).is_ok_and(|page| page == html));
    own.map(|one| format!("{{page of {}}}", one.file_name().to_string_lossy())).ok_or("a page that nobody has".to_string())
}

/// The messages written, with a word in place of each page.
fn written(mut data: &[u8]) -> Result<Vec<Json>, String> {
    let mut found = Vec::new();
    while let Some((kind, content)) = host::process::read_message(&mut data).map_err(|over| format!("{over:?}"))? {
        let mut said = Json::parse_bytes(&content)?;
        if let Json::Object(said) = &mut said
            && let Some(word) = said.get("html").and_then(Json::text).map(page).transpose()?
        {
            said.set("html", word);
        }
        found.push(Json::List(vec![char::from(kind).to_string().into(), as_book(said)]));
    }
    Ok(found)
}

/// Windows' strokes in the paths behind `{folder}` as the book has them. Follows the end of `_placed`.
fn with_plain_strokes(answer: Json) -> Json {
    match answer {
        Json::Text(text) => {
            let mut parts = text.split("{folder}");
            let mut found = parts.next().unwrap_or_default().to_owned();
            for part in parts {
                let end = part.find(|letter: char| letter.is_whitespace() || [':', ',', '"'].contains(&letter)).unwrap_or(part.len());
                let (path, rest) = part.split_at(end);
                found.extend(["{folder}", &path.replace('\\', "/"), rest]);
            }
            found.into()
        }
        Json::List(items) => items.into_iter().map(with_plain_strokes).collect(),
        Json::Object(fields) => fields.iter().map(|(name, value)| (name, with_plain_strokes(value.clone()))).collect::<Object>().into(),
        other => other,
    }
}

/// A folder of a case, which goes with it.
struct Folder(PathBuf);

impl Folder {
    fn new() -> Self {
        static NUMBER: AtomicUsize = AtomicUsize::new(0);
        Self(std::env::temp_dir().join(format!("leafpeek-books-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed))))
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = std::fs::remove_dir_all(&self.0);
    }
}

pub fn session(given: &Json) -> Result<Json, String> {
    let folder = Folder::new();
    let player = folder.0.join("player");
    for (name, file) in given.get("settings").and_then(Json::object).iter().flat_map(|files| files.iter()) {
        let path = player.join("settings").join(name);
        std::fs::create_dir_all(path.parent().unwrap_or(&player)).map_err(said)?;
        std::fs::write(&path, content(file)?).map_err(said)?;
    }
    let options = given.get("options").ok_or("no options")?;
    let words = ["browser", "checking", "less"].into_iter().filter(|name| truth(options, name)).map(|name| format!("--{name}"));
    let words: Vec<String> = words.chain([player.display().to_string()]).collect();
    let runs = AllSilent::default();
    let stepped = Stepped::new(&words, Arc::new(runs.clone()))?;
    let newest = |plugin: &str| locked(&runs.0).iter().rev().find(|run| run.name == plugin).cloned();
    let (mut before, mut answers) = (Object::new(), Vec::new());
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        stepped.set_time(step.get("at").and_then(Json::number).ok_or("no time")?);
        match step.get("do").and_then(Json::text) {
            None => stepped.process.read(message(step)?.as_slice()),
            Some("step") => stepped.step(),
            Some("line") => {
                let line = [content(step.get("line").ok_or("no line")?)?, b"\n".to_vec()].concat();
                let run = newest(text(step, "plugin")?).ok_or("no such run")?;
                run.intake.read_line(&line);
                run.intake.check_once(false);
            }
            Some(what) => return Err(format!("no step {what}")),
        }
        stepped.process.ask().map_err(said)?;
        let (view, mut answer) = (stepped.view(), Object::new());
        crate::through_overlay::take_view(&view.clone().into())?;
        let out = written(&stepped.out())?;
        if !out.is_empty() {
            answer.set("out", out);
        }
        let other: Object = view.iter().filter(|(name, value)| before.get(name) != Some(*value)).map(|(name, value)| (name, value.clone())).collect();
        if !other.is_empty() {
            answer.set("view", other);
        }
        let (mut sent, mut state) = (Object::new(), None);
        let plugins = view.get("plugins").and_then(Json::list).unwrap_or_default().iter().filter_map(|one| one.get("name")?.text());
        for plugin in plugins {
            let messages = newest(plugin).filter(|run| host::plugins::Run::running(run.as_ref())).map(|run| run.taken()).unwrap_or_default();
            let messages = messages.into_iter().map(as_a_state);
            let (states, others): (Vec<Json>, Vec<Json>) = messages.partition(|one| one.get("type").and_then(Json::text) == Some("state"));
            if !others.is_empty() {
                sent.set(plugin, others);
            }
            if let Some(one) = states.into_iter().next() {
                // Python sets the field again for each plugin, and it keeps its first place
                sent.set("state", one.clone());
                state = Some(one);
            }
        }
        if state.is_some() || !sent.is_empty() {
            answer.set("sent", sent);
        }
        if stepped.process.code() != 0 {
            answer.set("ends", i64::from(stepped.process.code()));
        }
        before = view;
        answers.push(Json::from(answer));
    }
    stepped.stop();
    let player = Json::from(player.display().to_string()).written(); // on Windows each stroke in it is doubled
    let answers = Json::from(answers).written().replace(VERSION, "{version}").replace(player.trim_matches('"'), "{folder}");
    Ok(with_plain_strokes(Json::parse(&answers)?))
}

/// A `now` as the state that Python's LeafPeek sent in its place: it has the same fields, and says besides whether it is a look.
fn as_a_state(message: Json) -> Json {
    match message {
        Json::Object(mut now) if now.get("type").and_then(Json::text) == Some("now") => {
            now.remove("look");
            now.set("type", "state");
            now.into()
        }
        other => other,
    }
}

/// Seconds within which a host's plugins have to draw something. They need less than one; it only ends a comparison that would wait for ever.
const DRAWN: f64 = 60.0;

/// Whether every plugin that is on runs and has drawn. With none that is on there is nothing to see, which counts as no.
fn all_drew(view: &Json) -> bool {
    let plugins = view.get("plugins").and_then(Json::list).unwrap_or_default();
    let mut on = plugins.iter().filter(|one| truth(one, "on")).peekable();
    let drew = |one: &Json| one.get("problem").and_then(Json::text) == Some("") && one.get("overview").is_some_and(|overview| !overview.is_null());
    on.peek().is_some() && on.all(drew)
}

/// The program itself. Where it is given no words, its plugins start, and its input stays open until all have drawn: the answers in the book
/// are the same whether a plugin starts or not, so without this a host that starts none would pass.
pub fn program(given: &Json) -> Result<Json, String> {
    let folder = Folder::new();
    let arguments: Vec<&str> = given.get("arguments").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).collect();
    let input: Vec<Vec<u8>> = given.get("input").and_then(Json::list).unwrap_or_default().iter().map(message).collect::<Result<_, _>>()?;
    let mut command = Command::new(std::env::current_exe().map_err(said)?);
    command.arg("host-process").arg(folder.0.join("player")).args(&arguments);
    let mut program = command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().map_err(said)?;
    let (mut stdin, stdout) = (program.stdin.take(), program.stdout.take());
    let (sender, came) = std::sync::mpsc::channel();
    let reading = std::thread::spawn(move || {
        let mut stdout = std::io::BufReader::new(stdout.ok_or("no output")?);
        while let Some(one) = host::process::read_message(&mut stdout).map_err(|over| format!("{over:?}"))? {
            _ = sender.send(one); // nobody waits any more where the plugins did not draw
        }
        Ok::<(), String>(())
    });
    if let Some(stdin) = &mut stdin {
        _ = stdin.write_all(&input.concat()); // it may have ended already
    }
    let (mut messages, mut drew) = (Vec::new(), !arguments.is_empty());
    let end = Instant::now() + Duration::from_secs_f64(DRAWN);
    while !drew {
        let Ok(one) = came.recv_timeout(end.saturating_duration_since(Instant::now())) else { break };
        drew = one.0 == b'V' && all_drew(&Json::parse_bytes(&one.1)?);
        messages.push(one);
    }
    drop(stdin);
    let code = program.wait().map_err(said)?.code();
    reading.join().map_err(|_| "the reading broke")??;
    if !drew {
        return Err("not every plugin that is on has started and drawn".to_owned());
    }
    let mut out = Vec::new();
    for (kind, content) in messages.into_iter().chain(came).filter(|(kind, _)| !b"VW".contains(kind)) {
        out.extend(written(&host::process::message(kind, &content))?);
    }
    Json::parse(&Json::from(Object::new().with("code", code.map(i64::from)).with("out", out)).written().replace(VERSION, "{version}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn plugins_that_did_not_start_are_seen() -> Result<(), String> {
        let view = |plugins: &str| Json::parse(&format!(r#"{{"plugins": [{plugins}]}}"#)).map(|view| all_drew(&view));
        let (off, drew) = (r#"{"on": false, "problem": "", "overview": null}"#, r#"{"on": true, "problem": "", "overview": {}}"#);
        assert!(view(&format!("{off}, {drew}"))? && !view(off)? && !view("")?);
        for not in [r#"{"on": true, "problem": "", "overview": null}"#, r#"{"on": true, "problem": "it stopped", "overview": {}}"#] {
            assert!(!view(&format!("{drew}, {not}"))?, "{not}");
        }
        Ok(())
    }
}
