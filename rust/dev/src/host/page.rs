//! The reader in a web page, called as the page's worker calls it. Follows `page` in `tools/answers_host_evenings.py`.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{Files, Memory};
use host::core::locked;
use host::in_browser::{BrowserReader, Within, what_may_be_shown};
use host::plugins::find;
use picture::Pixels;
use telling::logs::Moment;
use types::{Json, Object};

use super::evenings::{Echo, Heard, VERSION, put, without_the_changing, without_the_rest};

/// A plain picture with a status bar where the game draws it, as the page gives it: red, green, blue and alpha.
pub fn made_picture(given: &[Json]) -> Result<(Vec<u8>, usize, usize), String> {
    let [size, grey, bar, times] = given else { return Err("a picture has four parts".to_owned()) };
    let whole = |json: &Json| json.whole().and_then(|number| usize::try_from(number).ok()).ok_or("not a size");
    let Some([width, height]) = size.list() else { return Err("no size".to_owned()) };
    let (width, height, times, grey) = (whole(width)?, whole(height)?, whole(times)?, u8::try_from(whole(grey)?).map_err(|error| error.to_string())?);
    let bar = match bar.text() {
        None => Pixels::by_rows(0, 0, |_, _| ()),
        Some(name) => {
            let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/status_bar").join(format!("{name}.png"));
            crate::pictures::decoded(&std::fs::read(&path).map_err(|error| format!("{}: {error}", path.display()))?)?
        }
    };
    let (left, top) = ((width.saturating_sub(1024)) / 2 + 119, height.saturating_sub(34));
    let mut bytes = Vec::with_capacity(width * height * times * times * 4);
    for row in 0..height * times {
        for column in 0..width * times {
            let (y, x) = ((row / times).checked_sub(top), (column / times).checked_sub(left));
            let [blue, green, red] = y.zip(x).and_then(|(y, x)| bar.view().pixel(y, x)).unwrap_or([grey; 3]);
            bytes.extend([red, green, blue, 255]);
        }
    }
    Ok((bytes, width * times, height * times))
}

fn called(reader: &BrowserReader, call: &str, given: &[Json]) -> Result<Json, String> {
    let text = |at: usize| given.get(at).and_then(Json::text);
    let answer = match call {
        "shared_from" => {
            reader.shared_from(text(0).unwrap_or_default(), text(1));
            return Ok(Json::Null);
        }
        "share_over" => {
            reader.share_over();
            return Ok(Json::Null);
        }
        "close" => {
            reader.close();
            return Ok(Json::Null);
        }
        "showable" => {
            let told = reader.showable();
            return if told.starts_with('{') { Json::parse(&told) } else { Ok(told.into()) };
        }
        "send" => return Ok(reader.send(text(0).unwrap_or_default()).into()),
        "hand" => return Ok(reader.hand(text(0).unwrap_or_default(), text(1).unwrap_or_default()).into()),
        "picture" => {
            let (bytes, width, height) = made_picture(given)?;
            reader.picture(&bytes, width, height)
        }
        "bytes" => {
            let sizes: Vec<usize> = given.iter().filter_map(|number| usize::try_from(number.whole()?).ok()).collect();
            let [count, width, height] = sizes.as_slice() else { return Err("bytes need three numbers".to_owned()) };
            reader.picture(&vec![7; *count], *width, *height)
        }
        "again" => reader.again(),
        "step" => reader.step(),
        "handle" => reader.handle(),
        "begin" => reader.begin(),
        _ => return Err(format!("no call is named {call}")),
    };
    let answer = match answer {
        Err(why) => return Ok(format!("ValueError: {why}").into()),
        Ok(answer) => Json::parse(&answer)?,
    };
    let fields = answer.object().cloned().unwrap_or_default();
    let view = |value: &Json| value.text().map_or(Ok(Json::Null), Json::parse);
    let fields: Result<Object, String> = fields.iter().map(|(name, value)| Ok((name.to_owned(), if name == "view" { view(value)? } else { value.clone() }))).collect();
    fields.map(Json::Object)
}

pub fn run(given: &Json) -> Result<Json, String> {
    let top = PathBuf::from("/data");
    let time = Arc::new(Mutex::new(1000.0));
    let (ticks, changed) = (time.clone(), time.clone());
    let files = Arc::new(Memory::new(move || *locked(&changed)));
    files.make_folders(&top).map_err(|error| error.to_string())?;
    put(&files, &top, given.get("files"))?;
    let heard = Heard::default();
    let console: Arc<Mutex<Vec<Json>>> = Arc::default();
    let (echoes, lines) = (heard.clone(), console.clone());
    let nobody: host::given::Log = Arc::new(super::collecting::Lines::default());
    let reader = BrowserReader::new(Within {
        loaded: None,
        folder: top.join("host"),
        files: files.clone(),
        room: None,
        manifests: find(files.as_ref(), &[top.join("plugins")], Path::new("python"), &nobody),
        makes: Box::new(move |manifest, around| Some(Box::new(Echo::new(&manifest.name, &echoes, around)))),
        outside: None,
        console: Arc::new(move |how, line| {
            let line = without_the_rest(line.lines().next().and_then(|line| line.get(30..)).unwrap_or_default());
            locked(&lines).push(vec![Json::from(how), line.into()].into());
        }),
        showable: Box::new(what_may_be_shown),
        clock: Arc::new(move || *locked(&ticks)),
        now: Arc::new(|| Moment { seconds: 1.8e9, offset: -300 }),
        version: VERSION.to_owned(),
        system: "a book".to_owned(),
        checking: given.get("checking") == Some(&Json::Bool(true)),
        development: None,
    })?;
    let mut outcome = Vec::new();
    for step in given.get("steps").and_then(Json::list).ok_or("no steps")? {
        let Some([call, rest @ ..]) = step.list() else { return Err("a step is a list".to_owned()) };
        *locked(&time) += 0.25;
        let answer = if call.text() == Some("later") {
            *locked(&time) += rest.first().and_then(Json::number).unwrap_or_default();
            Json::Null
        } else {
            called(&reader, call.text().unwrap_or_default(), rest)?
        };
        let size = |file: &files::Found| if file.path.ends_with(".yaml") { file.size as i64 } else { 0 };
        let mut there: Vec<(String, i64)> = reader.walk().iter().map(|file| (file.path.clone(), size(file))).collect();
        there.sort();
        let there: Json = there.into_iter().map(|(path, size)| Json::from(vec![Json::from(path), size.into()])).collect();
        let taken = |from: &Mutex<Vec<Json>>| Json::List(std::mem::take(&mut *locked(from)));
        outcome.push(Object::new().with("answer", answer).with("console", taken(&console)).with("heard", taken(&heard)).with("files", there).into());
    }
    reader.close();
    // The moment that this file gives the reader, where the book has another
    let written = Json::List(outcome).written().replace("broken-20270115-030000", "broken-20261208-140312");
    Json::parse(&written)?.list().map(<[Json]>::to_vec).ok_or("no list".to_owned()).and_then(without_the_changing)
}
