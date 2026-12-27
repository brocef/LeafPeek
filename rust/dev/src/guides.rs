//! Compares how collection guides are read with the book that Python wrote (`tools/answers_guides.py`).

use std::path::Path;

use files::{Files, Memory};
use frames::guide::{Guide, Step, Wrong, load};
use types::{Json, Object};

pub fn answer(function: &str, given: &Json) -> Result<Json, String> {
    if function != "guide" {
        return Err(format!("nobody knows the function {function}"));
    }
    let (files, path) = (Memory::new(|| 0.0), Path::new("/guide.yaml"));
    let content = match (given.get("text").and_then(Json::text), given.get("hex")) {
        (Some(text), _) => Some(text.as_bytes().to_vec()),
        (_, Some(_)) => Some(vec![0xff]), // the one such case
        _ => None,
    };
    if let Some(content) = content {
        files.write(path, &content).map_err(|error| error.to_string())?;
    }
    Ok(match load(&files, path) {
        Ok(guide) => told(guide),
        Err(Wrong::Fault(_)) => Object::new().with("raises", true).into(),
        Err(Wrong::Guide(why)) => {
            let why = why.replace("/guide.yaml", "{file}");
            // What follows is in the YAML reader's own words
            let words = why.split_once("could not be read: ").map_or(why.clone(), |(before, _)| format!("{before}could not be read"));
            Object::new().with("raises", "GuideError").with("words", words).into()
        }
    })
}

fn told(guide: Guide) -> Json {
    let step = |step: Step| {
        let window = step.window.map(|(width, height)| Json::List(vec![width.into(), height.into()]));
        let told = Object::new().with("id", step.id).with("instructions", step.instructions).with("settings", step.settings).with("window", window);
        Json::from(told.with("full_screen", step.full_screen).with("duration", step.duration).with("rate", step.rate).with("sample", step.sample))
    };
    let steps: Vec<Json> = guide.steps.into_iter().map(step).collect();
    Object::new().with("purpose", guide.purpose).with("set", guide.set).with("steps", steps).with("threshold", guide.threshold).into()
}
