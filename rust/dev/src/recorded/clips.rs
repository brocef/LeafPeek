//! The book's part `clips`: the last seconds of pictures, saved after the fact.

use std::path::PathBuf;
use std::sync::atomic::Ordering;
use std::sync::{Arc, Mutex};

use engine::inputs::{FrameInput, Stopped};
use engine::observation::reason_named;
use engine::{Look, Observation, Picture};
use frames::clips::{Clips, Hears, Places, capture_state};
use frames::keeping::{CAPTURE_NOTE, Keeper};
use types::{Json, Object};

use super::world::{World, locked, window};
use super::{get, list, number, pixels, text, whole};

/// An input that gives what a step puts there.
#[derive(Default)]
struct Given(Mutex<Option<Observation>>);

impl FrameInput for Given {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(locked(&self.0).clone())
    }
}

fn observation(step: &Json) -> Result<Observation, String> {
    let window = step.get("window").filter(|given| !given.is_null()).map(window).transpose()?;
    let look = match (step.get("pixels"), window) {
        (Some(given), Some(window)) => Look::Picture(Picture { window, pixels: Arc::new(pixels(given)?), again: false, parts: None, surface: None }),
        (None, window) => Look::Nothing { reason: reason_named(text(step, "reason")?).ok_or("nobody knows this reason")?, window },
        _ => return Err("a picture without its window".to_owned()),
    };
    Ok(Observation { time: number(step, "time")?, look })
}

pub fn answer(given: &Json) -> Result<Json, String> {
    let mut world = World::new(given)?;
    let (source, told) = (Arc::new(Given::default()), Arc::new(Mutex::new(Vec::new())));
    let (recordings, kept): (PathBuf, usize) = (world.at("recordings"), whole(given, "kept")?);
    let keeper = Arc::new(Keeper::new(world.tools.files.clone(), world.tools.log.clone()));
    let places = Places { recordings: Arc::new(move || recordings.clone()), kept: Arc::new(move || kept), keeper, home: None };
    let clips = Clips::new(source.clone(), world.tools.clone(), places).lasting(number(given, "before")?, number(given, "after")?);
    if let Some(times) = get(given, "in_play").list() {
        let times: Vec<f64> = times.iter().filter_map(Json::number).collect();
        clips.set_in_play(Arc::new(move |time| times.contains(&time)));
    }
    let heard = told.clone();
    let hears: Hears = Arc::new(move |status, text| locked(&heard).push(Json::from(vec![status, text])));
    let mut answers = Vec::new();
    for step in list(given, "steps")? {
        world.tick(step);
        let mut said = Json::Null;
        let path = || text(step, "path").map(|path| world.at(path));
        match text(step, "do")? {
            what @ ("next" | "end") => {
                *locked(&source.0) = if what == "next" { Some(observation(step)?) } else { None };
                clips.next(&Stopped::default())?;
            }
            "save" => clips.save(text(step, "what")?, get(step, "until_closed").truth().unwrap_or(false)),
            "capture" => clips.capture(step.get("note").and_then(Json::text).unwrap_or(CAPTURE_NOTE)),
            "capture_to" => said = clips.capture_to(&path()?, text(step, "notes")?, hears.clone()).into(),
            "record_to" => said = clips.record_to(&path()?, text(step, "notes")?, number(step, "longest")?, hears.clone()).into(),
            "stop_recording" => said = clips.stop_recording().into(),
            "close" => clips.close(),
            what @ ("full" | "room") => world.disk.full.store(what == "full", Ordering::SeqCst),
            other => return Err(format!("nobody knows the step {other}")),
        }
        clips.settle();
        let (text, asked) = clips.captured();
        let captured: Json = vec![Json::from(text.as_str()), Some(asked).filter(|asked| asked.is_finite()).into()].into();
        let answer = Object::new().with("said", said).with("saving", clips.saving()).with("captured", captured).with("state", capture_state(&text));
        let answer = answer.with("failed", clips.failed()).with("told", std::mem::take(&mut *locked(&told)));
        answers.push(world.with_files(answer)?.into());
    }
    clips.close();
    Ok(world.placed(Json::List(answers)))
}
