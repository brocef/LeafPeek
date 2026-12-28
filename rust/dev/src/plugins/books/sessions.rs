//! The book `host-process`: a player's host driven by hand, and the program itself.

use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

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
            let (states, others): (Vec<Json>, Vec<Json>) = messages.into_iter().partition(|one| one.get("type").and_then(Json::text) == Some("state"));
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

pub fn program(given: &Json) -> Result<Json, String> {
    let folder = Folder::new();
    let arguments = given.get("arguments").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text);
    let mut command = Command::new(std::env::current_exe().map_err(said)?);
    command.arg("host-process").arg(folder.0.join("player")).args(arguments);
    let mut program = command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn().map_err(said)?;
    let input: Vec<Vec<u8>> = given.get("input").and_then(Json::list).unwrap_or_default().iter().map(message).collect::<Result<_, _>>()?;
    if let Some(mut stdin) = program.stdin.take() {
        _ = stdin.write_all(&input.concat()); // it may have ended already
    }
    let ended = program.wait_with_output().map_err(said)?;
    let kind = |one: &Json| one.list().and_then(<[Json]>::first).and_then(Json::text).map(str::to_owned).unwrap_or_default();
    let out: Vec<Json> = written(&ended.stdout)?.into_iter().filter(|one| !["V", "W"].contains(&kind(one).as_str())).collect();
    Json::parse(&Json::from(Object::new().with("code", ended.status.code().map(i64::from)).with("out", out)).written().replace(VERSION, "{version}"))
}
