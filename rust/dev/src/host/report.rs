//! A report of a drawn picture that an engine read, with nothing stood in for. Follows `tools/answers_host_report.py`.

use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use engine::inputs::PushInput;
use engine::observation::{Look, Observation, Picture};
use engine::seen::Around;
use engine::{Engine, Options};
use files::{Files, Memory};
use frames::clips::{Clips, Places};
use frames::keeping::Keeper;
use host::collecting::tasks::Sort;
use host::collecting::{Local, OfEngine, TaskCollector, Tools};
use host::core::{Reporting, locked};
use host::joining::Reader;
use picture::Pixels;
use system::{GameWindow, Rect, Size};
use types::{Json, Object};

use super::collecting::{Lines, below};
use super::page::made_picture;

pub fn run(given: &Json) -> Result<Json, String> {
    let top = PathBuf::from("/data");
    let time = Arc::new(Mutex::new(1000.0));
    let (changed, pushed, ticks) = (time.clone(), time.clone(), time.clone());
    let files: Arc<dyn Files> = Arc::new(Memory::new(move || *locked(&changed)));
    files.make_folders(&top).map_err(|error| error.to_string())?;
    let input = Arc::new(PushInput::new(Arc::new(move || *locked(&pushed)), 1, None));
    let read = files.clone();
    let around = Around { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(String::new), log: engine::Log::default() };
    let engine = Engine::new(input.clone(), Options { keep_last_picture: true, ..Options::new(around) })?;
    let reader = Arc::new(Reader { engine, input: input.clone() });
    let mut last = None;
    for one in given.get("pictures").and_then(Json::list).ok_or("no pictures")? {
        *locked(&time) += 1.0;
        let (bytes, width, height) = made_picture(one.list().ok_or("no picture")?)?;
        let (pixels, _) = bytes.as_chunks::<4>();
        let colour = |row: usize, column: usize| pixels.get(row * width + column).map_or([0; 3], |[red, green, blue, _]| [*blue, *green, *red]);
        let pixels = Arc::new(Pixels::by_rows(height, width, |row, line| line.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = colour(row, column))));
        let window = GameWindow {
            id: 7,
            owner: "game".to_owned(),
            title: "game".to_owned(),
            screen: Rect { x: 10.0, y: 20.0, width: width as f64, height: height as f64 },
            drawing: Size { width: width as u32, height: height as u32 },
            frame: None,
        };
        let look = Look::Picture(Picture { window, pixels: pixels.clone(), again: false, parts: None, surface: None });
        let now = *locked(&time); // not in the call, which would hold the clock while the engine asks for the time
        reader.engine.process(&Observation { time: now, look }, None);
        last = Some(pixels);
    }
    let program = frames::Program { version: "VERSION".to_owned(), platform: "mac".to_owned(), os: String::new() };
    let local = || frames::Local { written: String::new(), stamp: "20261208-140312".to_owned(), microsecond: 0 };
    let tools = frames::Tools { files: files.clone(), log: engine::Log::default(), clock: Arc::new(move || *locked(&ticks)), local: Arc::new(local), program: Arc::new(program) };
    let recordings = top.join("recordings");
    let clips = Clips::new(
        input,
        tools.clone(),
        Places { recordings: Arc::new(move || recordings.clone()), kept: Arc::new(|| 10), keeper: Arc::new(Keeper::new(files.clone(), engine::Log::default())), home: None },
    );
    let collector = TaskCollector::new(
        &top.join("tasks"),
        Tools {
            clips: Arc::new(clips),
            files: files.clone(),
            log: Arc::new(Lines::default()),
            clock: tools.clock.clone(),
            local: Arc::new(|| Local { written: String::new(), stamp: "20261208-140312".to_owned() }),
            pictures: Sort::Exact,
            alone: host::collecting::Alone::Assumed,
            pause: Arc::new(|_| ()),
        },
    );
    collector.read_from(Arc::new(OfEngine { reader, tools, pictures: Sort::Exact }));
    let answers: Arc<Mutex<Vec<Json>>> = Arc::default();
    let heard = answers.clone();
    let of = |name: &str| given.get(name).cloned().unwrap_or(Json::Null);
    let message = Object::new().with("type", "collect").with("kind", "report").with("about", of("about")).with("readers", of("readers"));
    collector.ask(&message.into(), Arc::new(move |answer| locked(&heard).push(answer)));
    collector.join(30.0);
    let folders = files.list(&top.join("reports")).map_err(|error| format!("no report was written: {error}; {:?}", locked(&answers)))?;
    let [folder] = folders.as_slice() else { return Err(format!("{} reports", folders.len())) };
    let read = |name: &str| files.read(&folder.join(name)).map_err(|error| format!("{name}: {error}"));
    let text = |name: &str| read(name).and_then(|data| String::from_utf8(data).map_err(|error| error.to_string()));
    let entries: Result<Vec<Json>, String> = text("recording.jsonl")?.lines().map(Json::parse).collect();
    let mut entries = entries?.into_iter();
    let mut header = entries.next().and_then(|header| header.object().cloned()).ok_or("no header")?;
    header.set("platform", "");
    let named = |path: &PathBuf| path.strip_prefix(folder).unwrap_or(path).display().to_string();
    let mut names: Vec<String> = below(files.as_ref(), folder).iter().map(named).collect();
    names.sort();
    let saved = crate::pictures::decoded(&read("frames/000001.png")?)?;
    let found = Object::new().with("answers", std::mem::take(&mut *locked(&answers))).with("files", names).with("header", header);
    let found = found.with("entries", entries.collect::<Vec<_>>()).with("readings", text("readings.json")?).with("same picture", last.is_some_and(|last| *last == saved));
    let name = folder.file_name().unwrap_or_default().to_string_lossy();
    Json::parse(&Json::from(found).written().replace(&*name, "FOLDER"))
}
