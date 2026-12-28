//! The book's part `folder`: files, and what is done with them one step after another.

use std::path::Path;
use std::sync::Arc;
use std::time::Duration;

use engine::Picture;
use frames::cutting::{self, Purpose};
use frames::keeping::{Keeper, counted_captures, counted_pictures};
use frames::labelling::{Field, Fields, Labelling, State, Wrong, fields_of};
use frames::recording::{Folder, Writer, read_entries};
use frames::replay::Replay;
use frames::{Problem, debug, labels, pictures};
use host::data_folder;
use host::held::Shelf;
use system::{CaptureReason, FrameSource, GameWindow, Rect, Size, WindowFinder};
use types::{Json, Object, ReadArea};

use super::world::{World, or_nothing, raised, time_of, told_window, window};
use super::{get, held, list, number, pixels, text, told_pixels, whole};

/// What a step gives, or how it failed. The outer error is one of the book.
type Said = Result<Result<Json, Problem>, String>;

fn nothing((): ()) -> Json {
    Json::Null
}

fn object(given: &Json, name: &str) -> Result<Object, String> {
    get(given, name).object().cloned().ok_or_else(|| format!("{name} is no object"))
}

pub fn answer(given: &Json) -> Result<Json, String> {
    let mut world = World::new(given)?;
    let (mut writer, mut answers) = (None, Vec::new());
    for step in list(given, "steps")? {
        world.tick(step);
        let said = done(&world, &mut writer, step)?.map_or_else(|why| raised(&why).into(), held);
        let (mut answer, log) = (world.with_files(Object::new().with("said", said))?, world.lines());
        if !log.is_empty() {
            answer.set("log", log);
        }
        answers.push(answer.into());
    }
    Ok(world.placed(Json::List(answers)))
}

fn done(world: &World, writer: &mut Option<Writer>, step: &Json) -> Said {
    let files = &*world.tools.files;
    let path = |name: &str| text(step, name).map(|path| world.at(path));
    let notes = |name: &str| get(step, name).text();
    let kept = |name: &str| whole::<usize>(step, name);
    Ok(match text(step, "do")? {
        "open" => {
            let folder = if get(step, "made").truth() == Some(true) { Folder::Made } else { Folder::New };
            let start = get(step, "start").number();
            Writer::new(&world.tools, &path("path")?, or_nothing(step, "notes")?, start, folder).map(|made| {
                let start = made.start();
                *writer = Some(made);
                Object::new().with("start", start).into()
            })
        }
        "close" => writer.take().map_or(Ok(()), Writer::close).map(nothing),
        what @ ("frame" | "capture_failure" | "window_found" | "window_lost" | "note" | "entry") => written(writer.as_mut().ok_or("nothing is open")?, what, step)?,
        "entries" => {
            let mut found = Vec::new();
            let mut answer = Object::new();
            for entry in read_entries(files, &path("path")?) {
                match entry {
                    Ok(entry) => found.push(held(entry)),
                    Err(why) => answer = raised(&why),
                }
            }
            Ok(answer.with("entries", found).into())
        }
        "replay" => played(world, &path("path")?, list(step, "calls")?),
        "cut" => {
            let purpose = Purpose { category: text(step, "category")?, notes: text(step, "notes")? };
            let (source, target, times) = (path("source")?, path("target")?, (number(step, "start")?, number(step, "end")?));
            cutting::cut(files, &source, &target, times, purpose).map(|count| (count as i64).into())
        }
        "describe" => cutting::describe(files, &path("path")?, text(step, "category")?, notes("notes")).map(nothing),
        "listing" => listing(world),
        "labels" => labels::read(files, &path("path")?).map(|found| found.into_iter().map(|(frame, label)| Json::List(vec![frame.into(), held(label)])).collect()),
        "save_label" => labels::save(files, &path("path")?, &object(step, "label")?).map(nothing),
        "mark_checked" => labels::mark_checked(files, &path("path")?, text(step, "frame")?, text(step, "who")?).map(nothing),
        "prefill" => {
            let frames: Vec<&str> = list(step, "frames")?.iter().filter_map(Json::text).collect();
            labels::prefill(files, &path("path")?, &frames, &object(step, "display")?, text(step, "drafted_by")?).map(|added| (added as i64).into())
        }
        "labelling" => match Labelling::new(world.tools.files.clone(), &path("path")?, text(step, "who")?) {
            Ok(form) => labelled(form, list(step, "acts")?)?,
            Err(why) => Err(why),
        },
        "counted_captures" => counted_captures(files, &path("path")?).map(Json::from),
        "counted_pictures" => Ok(counted_pictures(files, &path("path")?).into()),
        what @ ("captures" | "debug_pictures" | "leftovers" | "at_start") => {
            let keeper = Keeper::new(world.tools.files.clone(), world.tools.log.clone());
            match what {
                "captures" => keeper.captures(&path("path")?, kept("kept")?, notes("just")).map(Json::from),
                "debug_pictures" => keeper.debug_pictures(&path("path")?, kept("kept")?, notes("just")).map(Json::from),
                "leftovers" => keeper.leftovers(&path("path")?).map(nothing),
                _ => {
                    keeper.at_start(&world.folder, kept("captures_kept")?, kept("pictures_kept")?);
                    Ok(Json::Null)
                }
            }
        }
        "picture" => Ok(pictures::read(files, &path("path")?).as_ref().map(told_pixels).into()),
        "write_picture" => pictures::write(files, &path("path")?, &pixels(get(step, "pixels"))?).map(nothing),
        "debug_picture" => {
            let window = GameWindow {
                id: 0,
                owner: String::new(),
                title: String::new(),
                screen: Rect { x: 0.0, y: 0.0, width: 0.0, height: 0.0 },
                drawing: Size { width: 0, height: 0 },
                frame: None,
            };
            let seen = Picture { window, pixels: Arc::new(pixels(get(step, "pixels"))?), again: false, parts: None, surface: None };
            let failed = object(step, "failed")?.into_iter().filter_map(|(name, why)| Some((name, why.text()?.to_owned()))).collect::<Vec<_>>();
            let area = match get(step, "area").list() {
                Some([Json::Whole(x), Json::Whole(y), Json::Whole(width), Json::Whole(height)]) => {
                    Some(ReadArea { x: *x, y: *y, width: *width, height: *height, reason: "", scale: 1, down: 0, across: 0, browser: false, exact: false })
                }
                _ => None,
            };
            debug::save(&world.tools, &seen, area.as_ref(), &failed, &world.at("debug")).map(|path| (*path.to_string_lossy()).into())
        }
        what @ ("recording_path" | "chosen_data_folder" | "data_folder") => Ok(places(world, what, step)?),
        "put" => world.place(&Object::new().with(text(step, "path")?, get(step, "file").clone()).into()).map(|()| Ok(Json::Null))?,
        "delete" => {
            let path = path("path")?;
            let gone = if files.is_folder(&path) { files.remove_all(&path) } else { files.remove(&path) };
            gone.map(nothing).map_err(Problem::with(&path))
        }
        "link" => {
            let (path, to) = (path("path")?, path("to")?);
            let folder = path.parent().map_or(Ok(()), |folder| files.make_folders(folder));
            folder.and_then(|()| files.link(&to, &path)).map(nothing).map_err(Problem::with(&path))
        }
        other => return Err(format!("nobody knows the step {other}")),
    })
}

fn written(writer: &mut Writer, what: &str, step: &Json) -> Said {
    let time = time_of(step)?;
    Ok(match what {
        "frame" => {
            let (pixels, window) = (pixels(get(step, "pixels"))?, window(get(step, "window"))?);
            writer.frame(&pixels, time.ok_or("a picture without its time")?, &window, get(step, "took").number()).map(Json::from)
        }
        "capture_failure" => {
            let reason = CaptureReason::ALL.into_iter().find(|reason| get(step, "reason").text() == Some(reason.word())).ok_or("nobody knows this reason")?;
            writer.capture_failure(reason, or_nothing(step, "detail")?, time).map(nothing)
        }
        "window_found" => writer.window_found(&window(get(step, "window"))?, time).map(nothing),
        "window_lost" => writer.window_lost(&window(get(step, "window"))?, time).map(nothing),
        "note" => writer.note(text(step, "text")?, time).map(nothing),
        _ => {
            let mut fields = object(step, "entry")?;
            let kind = fields.remove("type");
            writer.entry(kind.as_ref().and_then(Json::text).ok_or("an entry without its type")?, fields, time).map(nothing)
        }
    })
}

fn played(world: &World, path: &Path, calls: &[Json]) -> Result<Json, Problem> {
    let replay = Replay::new(world.tools.files.clone(), path, None)?;
    let screen = Rect { x: 0.0, y: 0.0, width: 1.0, height: 1.0 };
    let mut window = GameWindow { id: 1, owner: String::new(), title: String::new(), screen, drawing: Size { width: 1, height: 1 }, frame: None };
    let mut answer = |call: &Json| -> Json {
        if call.text() == Some("grab") {
            let grabbed = replay.grab(&window, Duration::from_secs(1));
            if let Some(why) = replay.broken() {
                return raised(&why).into();
            }
            return match grabbed {
                Ok(frame) => Object::new().with("time", frame.time()).with("window", told_window(Some(frame.window()))).with("pixels", told_pixels(frame.pixels())),
                Err(why) => Object::new().with("reason", why.reason.word()).with("detail", why.detail),
            }
            .into();
        }
        let now = if call.text() == Some("find") { replay.find_game_window() } else { replay.refresh(&window) };
        match now {
            Ok(now) => {
                let told = told_window(now.as_ref());
                if let Some(now) = now {
                    window = now;
                }
                told
            }
            Err(why) => Object::new().with("raises", "Fault").with("words", why.to_string()).into(),
        }
    };
    Ok(calls.iter().map(&mut answer).collect())
}

fn listing(world: &World) -> Result<Json, Problem> {
    let found = cutting::listing(&*world.tools.files, &world.at("recordings"))?;
    let one = |one: cutting::Listed| {
        let told = Object::new().with("category", one.category).with("name", one.name).with("seconds", one.seconds).with("frames", one.frames as i64);
        Json::from(told.with("bytes", one.bytes as i64).with("notes", one.notes))
    };
    let mut all: Vec<Json> = found.found.into_iter().map(one).collect();
    all.extend(found.odd.into_iter().map(|(name, _)| Json::from(Object::new().with("cannot be read", name))));
    Ok(all.into())
}

fn labelled(mut form: Labelling, acts: &[Json]) -> Said {
    let mut found = Vec::new();
    for act in std::iter::once(&Json::Null).chain(acts) {
        let mut said = Object::new();
        let done: Result<(), Wrong> = match get(act, "act").text() {
            None => Ok(()),
            Some("go") => form.go(whole(act, "index")?).map_err(Wrong::from),
            Some("next_unchecked") => form.next_unchecked().map(|found| said.set("found", found)).map_err(Wrong::from),
            Some("mark_checked") => form.mark_checked(),
            Some("save") => {
                let display = get(act, "display").object();
                form.save(&fields(get(act, "fields"))?, display)
            }
            Some(other) => return Err(format!("nobody knows the act {other}")),
        };
        match done {
            Ok(()) => {}
            Err(Wrong::Form(why)) => said.update(Object::new().with("raises", "FormError").with("words", why)),
            Err(Wrong::Other(why)) => said.update(raised(&why)),
        }
        let shown = fields_of(form.label()).into_iter().filter(|(_, field)| field.state != State::Unset);
        let shown: Object = shown.map(|(name, field)| (name, Json::from(Object::new().with(field.state.word(), field.text)))).collect();
        let (name, counts) = match form.name().and_then(|name| Ok((name.to_owned(), form.counts()?))) {
            Ok(found) => found,
            Err(why) => return Ok(Err(why)),
        };
        let said = said.with("index", form.index() as i64).with("name", name).with("fields", shown).with("display", form.display());
        found.push(Json::from(said.with("counts", vec![counts.0 as i64, counts.1 as i64])));
    }
    Ok(Ok(Object::new().with("notes", form.notes.clone()).with("acts", found).into()))
}

/// The form with these fields: {name: {state: text}}. Python takes any state, and the form then says that nobody knows it.
fn fields(given: &Json) -> Result<Fields, String> {
    let mut found = Vec::new();
    for (name, field) in given.object().into_iter().flat_map(Object::iter) {
        let name = labels::VALUE_NAMES.into_iter().find(|own| *own == name).ok_or("the form has no such field")?;
        for (state, text) in field.object().into_iter().flat_map(Object::iter) {
            // The form offers only these states; `differences` says what Python answers to another
            let Some(state) = State::ALL.into_iter().find(|one| one.word() == state) else { continue };
            found.push((name, Field { state, text: text.text().unwrap_or_default().to_owned() }));
        }
    }
    Ok(found)
}

fn places(world: &World, what: &str, step: &Json) -> Result<Json, String> {
    let (home, folder, files) = (world.at("home"), &world.folder, &*world.tools.files);
    let meant = |name: &str| get(step, name).text().map(|text| text.replace("{folder}", &folder.to_string_lossy()));
    let make = get(step, "make").truth().unwrap_or(true);
    let told = |path: &Path| path.to_string_lossy().into_owned();
    Ok(match what {
        "recording_path" => told(&data_folder::recording_path(&meant("name").unwrap_or_default(), folder, &home)).into(),
        "chosen_data_folder" => {
            if !matches!(get(step, "value"), Json::Null | Json::Text(_)) {
                return Ok("the settings give no such value".into());
            }
            let (found, why) = data_folder::chosen(&meant("value").unwrap_or_default(), folder, &home, files, make);
            vec![told(&found), why].into()
        }
        _ => {
            let named = if step.get("environment").is_some() { meant("environment") } else { Some(told(folder)) };
            let leafpeek = data_folder::leafpeek_folder(named.as_deref(), &home);
            let pause: host::given::Pause = Arc::new(|_| ());
            let found =
                data_folder::data_folder(&leafpeek, &home, &Shelf::plain(world.tools.files.clone(), Arc::new(String::new)), &pause, make).map_err(|_| "the settings are held")?;
            let mut all = vec![told(&leafpeek), told(&found)];
            if make {
                all.push(told(&found.join("recordings")));
            }
            all.into()
        }
    })
}
