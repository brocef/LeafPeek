//! LeafPeek in a web page: the host with its plugins, as the page's worker calls it (`web/library/src/reader/`). The functions that JavaScript sees are in
//! `page_exports`; everything here also runs on a computer, for the tests.
//!
//! The files that LeafPeek writes are held apart from the reader. After a fault in the reader the worker can still take them and keep them.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use files::{Files, Memory};
use host::driven::Outside;
use host::given::{CoreLog, Line, Log};
#[cfg(feature = "development")]
use host::in_browser::ForDevelopment;
use host::in_browser::{BrowserReader, Within, put_back, what_may_be_shown};
use host::joining::Console;
use host::plugins::room::Room;
use host::plugins::{Loaded, NAMES_OF_OTHERS, NamesOfOthers};
use picture::video::{Form, Matrix, Plane, Spread, Video, differences};
use telling::logs::Moment;
use types::{Json, Object};

#[cfg(feature = "development")]
use crate::development::{self, Collects};
use crate::plugins;
use crate::shut_in::{Gone, ShutIn, Then};

/// Where LeafPeek writes everything. The worker names files by their path below it.
const FOLDER: &str = "/leafpeek-data";

/// What the worker gives: its clocks and its console.
#[derive(Clone)]
pub struct Surroundings {
    /// Seconds on a clock that never goes back.
    pub steady: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Milliseconds since 1970.
    pub date: Arc<dyn Fn() -> f64 + Send + Sync>,
    /// Minutes that the wall clock is ahead of UTC at a moment, in milliseconds since 1970.
    pub ahead: Arc<dyn Fn(f64) -> i32 + Send + Sync>,
    pub console: Console,
}

/// What a plugin.yaml of our own has to complain of. The tests see that there is nothing.
struct ToConsole(Console);

impl CoreLog for ToConsole {
    fn take(&self, line: Line) {
        (self.0)("error", &line.text);
    }
}

pub struct Page {
    files: Arc<Memory>,
    /// Who may use how much of them.
    room: Arc<Room>,
    around: Surroundings,
    reader: Option<BrowserReader>,
    /// Whether plugins from files get other players' names. Always `NAMES_OF_OTHERS`, but in tests.
    pub names: NamesOfOthers,
    pub(crate) shut_in: Option<Arc<ShutIn>>,
    #[cfg(feature = "development")]
    develops: bool,
    #[cfg(feature = "development")]
    pub(crate) collects: Option<Arc<Collects>>,
}

fn text(given: &[Json], at: usize) -> Result<&str, String> {
    given.get(at).and_then(Json::text).ok_or_else(|| format!("the call needs a text as number {}", at + 1))
}

impl Page {
    pub fn new(files: Arc<Memory>, around: Surroundings) -> Self {
        let room = Arc::new(Room::new(files.clone(), Path::new(FOLDER)));
        Self {
            files,
            room,
            around,
            reader: None,
            names: NAMES_OF_OTHERS,
            shut_in: None,
            #[cfg(feature = "development")]
            develops: false,
            #[cfg(feature = "development")]
            collects: None,
        }
    }

    /// One with the Development plugin.
    #[cfg(feature = "development")]
    pub fn for_development(files: Arc<Memory>, around: Surroundings) -> Self {
        Self { develops: true, ..Self::new(files, around) }
    }

    /// The next request of the Development plugin, as `Collects::fetched` gives it. Empty when none waits.
    #[cfg(feature = "development")]
    pub fn handed_out(&self) -> Vec<u8> {
        self.collects.as_ref().and_then(|collects| collects.fetched()).unwrap_or_default()
    }

    /// What came of one. The answer is a step's.
    #[cfg(feature = "development")]
    fn handed_in(&self, text: &str) -> Result<String, String> {
        let reader = self.started()?;
        self.collects.as_ref().ok_or("nothing was handed out")?.answered(text)?;
        reader.handle()
    }

    fn started(&self) -> Result<&BrowserReader, String> {
        self.reader.as_ref().ok_or_else(|| "LeafPeek has not been started".to_owned())
    }

    /// Makes the reader. What the browser kept must be back in its folder before (`file_back`). `plugins`: the files of those that the page shuts in. `ours`: the numbers of those among them that come with
    /// LeafPeek. `anew`: it takes the place of one that broke.
    fn start(&mut self, system: &str, checking: bool, plugins: &[&str], ours: &[i64], anew: bool) -> Result<(), String> {
        if self.reader.is_some() {
            return Err("LeafPeek was started before".to_owned());
        }
        let Surroundings { steady, date, ahead, console } = self.around.clone();
        let ahead_of = ahead.clone();
        let log: Log = Arc::new(ToConsole(console.clone()));
        let now: Arc<dyn Fn() -> Moment + Send + Sync> = {
            let date = date.clone();
            Arc::new(move || {
                let moment = date();
                Moment { seconds: moment / 1000.0, offset: ahead(moment) }
            })
        };
        let clocks = plugins::Clocks { seconds: Arc::new(move || date() / 1000.0) };
        #[cfg_attr(not(feature = "development"), expect(unused_mut, reason = "only the Development plugin is added"))]
        let mut found = plugins::with_files(plugins, ours, &log)?;
        #[cfg(not(feature = "development"))]
        let development = None;
        #[cfg(feature = "development")]
        let development = if self.develops {
            let (folder, its) = development::plugin(&log)?;
            // One of LeafPeek's own like the others: a file that the player loads can stand in for it, and may then not collect
            found.all.retain(|one| one.name != its.name);
            found.all.push(its.clone());
            found.own.push(its);
            let written = now.clone();
            let collects = Arc::new(Collects::new(Arc::new(move || written().iso()), env!("CARGO_PKG_VERSION")));
            self.collects = Some(collects.clone());
            Some(ForDevelopment { collector: collects.clone(), plugins: folder, reads: Box::new(move |reader| collects.read_from(reader)) })
        } else {
            None
        };
        let moment_text: crate::shut_in::Written = Arc::new(move |moment| Moment { seconds: moment / 1000.0, offset: ahead_of(moment) }.iso());
        let loaded = Arc::new(Loaded::new(self.files.clone(), Path::new(FOLDER), self.room.clone(), self.names, found.own));
        self.shut_in = Some(Arc::new(ShutIn::new(found.numbers, loaded.clone(), self.files.clone(), self.room.clone(), steady.clone(), moment_text)));
        self.reader = Some(BrowserReader::new(Within {
            folder: PathBuf::from(FOLDER),
            files: self.files.clone(),
            room: Some(self.room.clone()),
            loaded: Some(loaded),
            manifests: found.all,
            outside: self.shut_in.clone().map(|shut_in| shut_in as Arc<dyn Outside>),
            makes: Box::new(move |manifest, around| plugins::made(&manifest.name, around, &clocks)),
            console,
            showable: Box::new(what_may_be_shown),
            clock: steady,
            now,
            version: env!("CARGO_PKG_VERSION").to_owned(),
            system: system.to_owned(),
            checking,
            development,
        })?);
        if let Some(reader) = self.reader.as_ref().filter(|_| anew) {
            reader.rest_plugins();
        }
        Ok(())
    }

    /// Calls a method of `BrowserReader` with texts: a JSON list with its name and what it is given. The answer is text; an error says why in words.
    pub fn call(&mut self, asked: &[u8]) -> Result<String, String> {
        let asked = Json::parse_bytes(asked)?;
        let [name, given @ ..] = asked.list().unwrap_or_default() else { return Err("a call is a list that begins with a name".to_owned()) };
        let nothing = || Ok(String::new());
        match name.text().unwrap_or_default() {
            "start" => {
                let plugins: Vec<&str> = given.get(2).and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).collect();
                let ours: Vec<i64> = given.get(3).and_then(Json::list).unwrap_or_default().iter().filter_map(Json::whole).collect();
                let is = |at: usize| given.get(at) == Some(&Json::Bool(true));
                self.start(text(given, 0)?, is(1), &plugins, &ours, is(4)).and_then(|()| nothing())
            }
            "shared_from" => {
                self.started()?.shared_from(text(given, 0)?, given.get(1).and_then(Json::text));
                #[cfg(feature = "development")]
                self.collects.iter().for_each(|collects| collects.shared());
                nothing()
            }
            "again" => self.started()?.again(),
            "step" => self.started()?.step(),
            "handle" => self.started()?.handle(),
            "begin" => self.started()?.begin(),
            "look" => self.started()?.look(),
            "share_over" => {
                self.started()?.share_over();
                nothing()
            }
            "showable" => Ok(self.started()?.showable()),
            #[cfg(feature = "development")]
            "handed_in" => self.handed_in(text(given, 0)?),
            "send" => Ok(self.started()?.send(text(given, 0)?)),
            "hand" => Ok(self.started()?.hand(text(given, 0)?, text(given, 1)?).to_string()),
            "may_be_handed" => Ok(self.started()?.may_be_handed(text(given, 0)?).to_string()),
            // Plugins from files
            "apart" => self.started()?.apart(given.first() == Some(&Json::Bool(true))).and_then(|()| nothing()),
            "go_back" => self.started()?.go_back(text(given, 0)?).and_then(|()| nothing()),
            "remove_plugin" => self.started()?.remove_plugin(text(given, 0)?, given.get(1) == Some(&Json::Bool(true))).and_then(|()| nothing()),
            "start_kept" => self.started()?.start_kept(text(given, 0)?, given.get(1).unwrap_or(&Json::Null)).and_then(|()| nothing()),
            "plugins_from_files" => self.started()?.plugins_from_files(),
            "view" => Ok(self.started()?.view()),
            "plugin_gone" => self.plugin_gone(given),
            "guard_answered" => self.guard_answered(given),
            "plugin_unstarted" => self.plugin_unstarted(given),
            "room_asked" => {
                let channel = given.first().and_then(Json::whole).ok_or("the call needs a channel's number")?;
                let wanted = text(given, 1)?;
                self.after(|shut_in| shut_in.room_asked(channel, wanted.as_bytes()))
            }
            "hold_back" => {
                self.room.hold_back(given);
                nothing()
            }
            "goodbye" => {
                if let Some(shut_in) = &self.shut_in {
                    shut_in.goodbye();
                }
                Ok(self.started()?.without_a_view())
            }
            "close" => {
                self.started()?.close();
                nothing()
            }
            other => Err(format!("LeafPeek knows no call {other:?}")),
        }
    }

    /// What a plugin that is shut in said, on the channel with this number. The answer is as that of a step, or empty when nothing follows for the page.
    pub fn heard(&self, channel: i64, text: &[u8]) -> Result<String, String> {
        self.after(|shut_in| shut_in.heard(channel, text))
    }

    /// What such a plugin wants of its files: a text of so many bytes, and right after it what is to be written. The answer is as that of `heard`.
    pub fn file_heard(&self, channel: i64, given: &[u8], length: usize) -> Result<String, String> {
        let (text, bytes) = given.split_at_checked(length).ok_or("the text is longer than what was given")?;
        self.after(|shut_in| shut_in.file_heard(channel, text, bytes))
    }

    /// A plugin's file, right after a text of so many bytes. Without a text it is only looked at (`BrowserReader::look_at_plugin`). Else the text says what the player agreed to, and it is loaded (`load_plugin`).
    pub fn plugin_file(&self, given: &[u8], length: usize) -> Result<String, String> {
        let (asked, content) = given.split_at_checked(length).ok_or("the text is longer than what was given")?;
        let reader = self.started()?;
        if asked.is_empty() {
            return reader.look_at_plugin(content);
        }
        let asked = std::str::from_utf8(asked).map_err(|_| "the text is no text")?;
        reader.load_plugin(asked, content).map(|()| "null".to_owned())
    }

    /// The guard of such a plugin has answered since it was last asked: the number of its channel.
    fn guard_answered(&self, given: &[Json]) -> Result<String, String> {
        let channel = given.first().and_then(Json::whole).ok_or("the call needs a channel's number")?;
        if let Some(shut_in) = &self.shut_in {
            shut_in.guard_answered(channel);
        }
        Ok(String::new())
    }

    /// The browser does not seem to start such a plugin's frame, or does so after all: the number of its channel, and which of the two.
    fn plugin_unstarted(&self, given: &[Json]) -> Result<String, String> {
        let channel = given.first().and_then(Json::whole).ok_or("the call needs a channel's number")?;
        if let Some(shut_in) = &self.shut_in {
            shut_in.unstarted(channel, given.get(1) == Some(&Json::Bool(true)));
        }
        Ok(String::new())
    }

    /// Such a plugin does not run any more: the number of its channel, how it went, why, and what it had written before it was ready. The last two can be the plugin's
    /// own words. For one that is silent, for how many seconds, as the fifth. Whatever is in them, this never fails over them: the plugin would count as running for ever.
    fn plugin_gone(&self, given: &[Json]) -> Result<String, String> {
        let channel = given.first().and_then(Json::whole).ok_or("the call needs a channel's number")?;
        let why = given.get(2).and_then(Json::mended_text).unwrap_or("LeafPeek was not told why".into());
        let gone = match text(given, 1)? {
            "could not start" => Gone::CouldNotStart(&why, given.get(3).and_then(Json::list).unwrap_or_default().iter().filter_map(Json::mended_text).collect()),
            "not loaded" => Gone::NotLoaded(&why),
            "ended" => Gone::Ended(&why),
            "silent" => Gone::Silent(given.get(4).and_then(Json::number).filter(|seconds| *seconds >= 0.0).unwrap_or_default()),
            other => return Err(format!("LeafPeek knows no end {other:?} of a plugin")),
        };
        self.after(|shut_in| shut_in.gone(channel, &gone))
    }

    fn after(&self, comes: impl FnOnce(&ShutIn) -> Then) -> Result<String, String> {
        let reader = self.started()?;
        Ok(match self.shut_in.as_deref().map_or(Then::Nothing, comes) {
            Then::Nothing => String::new(),
            Then::News => reader.without_a_view(),
            Then::View => reader.view(),
        })
    }

    /// A step with a new picture: red, green, blue and opacity of each pixel, row by row.
    pub fn picture(&self, bytes: &[u8], width: usize, height: usize) -> Result<String, String> {
        self.started()?.picture(bytes, width, height)
    }

    /// The same with blue, green, red and a byte without meaning.
    pub fn picture_copied(&self, bytes: &[u8], width: usize, height: usize) -> Result<String, String> {
        self.started()?.picture_copied(bytes, width, height)
    }

    /// The same with the bytes as the browser holds them. `described` says how they lie (`described`, below).
    pub fn picture_as_it_is(&self, how: &[u8], bytes: &[u8]) -> Result<String, String> {
        let video = described(how)?;
        let (.., width, height) = video.shown;
        self.started()?.picture_made(video.pixels(bytes).ok_or_else(|| "the bytes do not hold it".to_owned()), width, height)
    }

    /// How far the same bytes would be off the picture that was read last: a JSON list of the pixels that differ, and the most that one value does.
    pub fn off_the_last(&self, how: &[u8], bytes: &[u8]) -> Result<String, String> {
        let last = self.started()?.last().ok_or_else(|| "there is no picture".to_owned())?;
        let made = described(how)?.pixels(bytes).ok_or("the bytes do not hold it")?;
        let (count, most) = differences(&last, &made).ok_or("the picture has another size")?;
        Ok(format!("[{count}, {most}]"))
    }

    /// The last picture's pixels, as `picture` takes them.
    pub fn last_picture(&self) -> Result<Vec<u8>, String> {
        self.started()?.last_picture().ok_or_else(|| "there is no picture".to_owned())
    }
}

/// How a browser's bytes lie, as JSON: `format` in the browser's word; `layout`, `[offset, stride]` of each plane; `size`, width and height of the piece
/// that was copied; `shown`, left, top, width and height of the picture in it; `matrix` in the browser's word; `full`, for the full range; and `smooth`,
/// when the colour is smoothed between the blocks.
fn described(how: &[u8]) -> Result<Video, String> {
    let how = Json::parse_bytes(how)?;
    let numbers = |list: &Json| -> Option<Vec<usize>> { list.list()?.iter().map(|one| usize::try_from(one.whole()?).ok()).collect() };
    let of = |name: &str| how.get(name).and_then(numbers);
    let is = |name: &str| how.get(name) == Some(&Json::Bool(true));
    let wrong = |what: &str| format!("a picture needs {what} that LeafPeek knows");
    let planes: Vec<Vec<usize>> = how.get("layout").and_then(Json::list).and_then(|all| all.iter().map(numbers).collect()).ok_or_else(|| wrong("a layout"))?;
    let planes: Vec<Plane> = planes.iter().filter_map(|plane| if let [offset, stride] = **plane { Some(Plane { offset, stride }) } else { None }).collect();
    let form = match (how.get("format").and_then(Json::text).unwrap_or_default(), planes.as_slice()) {
        ("NV12", &[light, colour]) => Form::Nv12(light, colour),
        ("I420", &[light, blue, red]) => Form::I420(light, blue, red),
        ("BGRA" | "BGRX", &[plane]) => Form::BlueFirst(plane),
        ("RGBA" | "RGBX", &[plane]) => Form::RedFirst(plane),
        _ => return Err(wrong("a format")),
    };
    let matrix = match (how.get("matrix").and_then(Json::text).unwrap_or_default(), form) {
        ("bt709", _) | (_, Form::BlueFirst(_) | Form::RedFirst(_)) => Matrix::Bt709,
        ("smpte170m" | "bt470bg", _) => Matrix::Bt601,
        _ => return Err(wrong("a matrix")),
    };
    let (Some(&[wide, high]), Some(&[left, top, width, height])) = (of("size").as_deref(), of("shown").as_deref()) else { return Err(wrong("a size")) };
    let spread = if is("smooth") { Spread::Smooth } else { Spread::Blocks };
    Ok(Video { form, matrix, full: is("full"), spread, size: (wide, high), shown: (left, top, width, height) })
}

/// Every file with the number of its last change, and the folder's own, as JSON: `{"version", "files": [{"path", "size", "changed", "version"}]}`. `changed` is a time.
pub fn walk(files: &Memory) -> String {
    let one = |file: files::Found| {
        let found = Object::new().with("path", file.path).with("size", file.size as i64).with("changed", file.changed);
        Json::from(found.with("version", file.version as i64))
    };
    let (version, found) = files.state(Path::new(FOLDER));
    Json::from(Object::new().with("version", version as i64).with("files", found.into_iter().map(one).collect::<Json>())).written()
}

/// Which parts of a file have changed since the folder had this number (`Memory::changed_since`), as JSON: `{"all", "parts"}`.
pub fn changed_since(files: &Memory, path: &str, version: u64) -> Result<String, String> {
    let path = Path::new(FOLDER).join(path);
    let changed = files.changed_since(&path, version).map_err(|error| files::said(&error, &path))?;
    let parts: Json = changed.parts.into_iter().map(|part| Json::from(part as i64)).collect();
    Ok(Json::from(Object::new().with("all", changed.all).with("parts", parts)).written())
}

/// What `look` finds in a file from `at` to the end of its piece of 64 KB. The bytes are not copied: after a fault there may be no memory for it.
pub fn look_at_file<T>(files: &Memory, path: &str, at: usize, look: impl FnOnce(&[u8]) -> T) -> Result<T, String> {
    let path = Path::new(FOLDER).join(path);
    files.look_at(&path, at, look).map_err(|error| files::said(&error, &path))
}

/// Takes in a piece of a file of this size, from `at` on. `given` is the file's path in UTF-8, `length` bytes long, and right after it the piece.
pub fn file_back(files: &Memory, given: &[u8], length: usize, size: usize, at: usize) -> Result<(), String> {
    let (path, bytes) = given.split_at_checked(length).ok_or("the path is longer than what was given")?;
    put_back(files, Path::new(FOLDER), std::str::from_utf8(path).map_err(|error| error.to_string())?, size, at, bytes)
}

/// One change of a file, for the test of what is kept in a browser: 0 writes it anew, 1 appends, 2 gives it another name, also that of a file which is there, and 3 deletes it. Whoever writes a
/// shorter one cuts it. The folders are made. `given` is the path, `length` bytes long, and then the bytes or the new name.
#[cfg(feature = "tried")]
pub fn tried(files: &Memory, how: u32, given: &[u8], length: usize) -> Result<(), String> {
    let (path, rest) = given.split_at_checked(length).ok_or("the path is longer than what was given")?;
    let within = |path: &[u8]| std::str::from_utf8(path).map(|path| Path::new(FOLDER).join(path)).map_err(|error| error.to_string());
    let path = within(path)?;
    let to = if how == 2 { within(rest)? } else { path.clone() };
    files.make_folders(to.parent().unwrap_or(&to)).map_err(|error| files::said(&error, &to))?;
    let done = match how {
        0 => files.write(&path, rest),
        1 => files.append(&path, rest),
        2 => files.replace(&path, &to),
        3 => files.remove(&path),
        _ => return Err(format!("there is no change {how}")),
    };
    done.map_err(|error| files::said(&error, &path))
}

/// Empties the folder, also of a file that is not finished.
pub fn clear(files: &Memory) -> Result<(), String> {
    let folder = Path::new(FOLDER);
    files.let_go();
    if !files.is_folder(folder) {
        return Ok(());
    }
    files.remove_all(folder).map_err(|error| files::said(&error, folder))
}

#[cfg(test)]
mod tests {
    use std::collections::{BTreeMap, BTreeSet};
    use std::path::Path;
    use std::sync::{Arc, Mutex, PoisonError};

    use files::{Files, Memory};
    use types::{Json, Object};

    use super::{FOLDER, Page, Surroundings, changed_since, clear, file_back, look_at_file, walk};

    type Heard = Arc<Mutex<Vec<String>>>;

    fn page() -> (Page, Heard) {
        let heard = Heard::default();
        let lines = heard.clone();
        let around = Surroundings {
            steady: Arc::new(|| 5.0),
            date: Arc::new(|| 1.8e12),
            ahead: Arc::new(|_| -300),
            console: Arc::new(move |how, line| lines.lock().unwrap_or_else(PoisonError::into_inner).push(format!("{how}: {line}"))),
        };
        (Page::new(Arc::new(Memory::new(|| 1.8e12)), around), heard)
    }

    fn asked(page: &mut Page, call: &str) -> Result<String, String> {
        page.call(call.as_bytes())
    }

    #[test]
    fn every_plugin_yaml_is_understood_and_the_plugins_start() -> Result<(), String> {
        let (mut page, heard) = page();
        asked(&mut page, r#"["start", "a test", false]"#)?;
        let step = Json::parse(&asked(&mut page, r#"["step"]"#)?)?;
        let view = Json::parse(step.get("view").and_then(Json::text).ok_or("no view")?)?;
        let names: Vec<_> = view.get("plugins").and_then(Json::list).ok_or("no plugins")?.iter().filter_map(|one| one.get("name").and_then(Json::text)).collect();
        assert_eq!(names, ["market_analyzer"]);
        let heard = heard.lock().unwrap_or_else(PoisonError::into_inner).join("\n");
        assert!(!heard.contains("error:"), "{heard}");
        Ok(())
    }

    #[test]
    fn a_call_at_the_wrong_time_or_an_unknown_one_says_why() {
        let (mut page, _) = page();
        assert_eq!(asked(&mut page, r#"["step"]"#), Err("LeafPeek has not been started".to_owned()));
        assert_eq!(page.picture(&[0; 4], 1, 1), Err("LeafPeek has not been started".to_owned()));
        assert!(asked(&mut page, "[").is_err() && asked(&mut page, "[]").is_err() && asked(&mut page, r#"["start"]"#).is_err());
        assert_eq!(asked(&mut page, r#"["start", "a test", true]"#), Ok(String::new()));
        assert_eq!(asked(&mut page, r#"["start", "a test", true]"#), Err("LeafPeek was started before".to_owned()));
        assert_eq!(asked(&mut page, r#"["fly"]"#), Err("LeafPeek knows no call \"fly\"".to_owned()));
        assert_eq!(asked(&mut page, r#"["hand", "nobody", "1"]"#), Ok("false".to_owned()));
        assert_eq!(asked(&mut page, r#"["showable"]"#), Ok("null".to_owned()));
    }

    #[test]
    fn a_picture_is_the_same_in_either_order_of_its_bytes_until_the_share_ends() -> Result<(), String> {
        let drawn: Vec<u8> = (0..64 * 48).flat_map(|n: usize| [n as u8, (n / 7) as u8, (n / 64) as u8, 255]).collect();
        let copied: Vec<u8> = drawn.as_chunks::<4>().0.iter().flat_map(|&[red, green, blue, _]| [blue, green, red, 3]).collect();
        let read = |copy: bool| {
            let (mut page, _) = page();
            asked(&mut page, r#"["start", "a test", false]"#)?;
            let step = if copy { page.picture_copied(&copied, 64, 48) } else { page.picture(&drawn, 64, 48) }?;
            assert_eq!(page.last_picture().as_ref(), Ok(&drawn), "{copy}");
            asked(&mut page, r#"["share_over"]"#)?;
            assert_eq!(page.last_picture(), Err("there is no picture".to_owned()));
            Ok::<_, String>(step)
        };
        assert_eq!(read(true)?, read(false)?);
        Ok(())
    }

    #[test]
    fn a_picture_as_the_browser_holds_it_is_read_and_compared() -> Result<(), String> {
        let (mut page, _) = page();
        asked(&mut page, r#"["start", "a test", false]"#)?;
        // 66 x 50 bytes of brightness, then the colours. The last row and column are not shown
        let bytes: Vec<u8> = (0..66 * 75).map(|n: usize| 40 + (n * n % 150) as u8).collect();
        let how = |more: &str| format!(r#"{{"format": "NV12", "layout": [[0, 66], [3300, 66]], "size": [66, 50], "shown": [1, 1, 64, 48], "matrix": "bt709"{more}}}"#).into_bytes();
        let blocks = how("");
        assert_eq!(page.off_the_last(&blocks, &bytes), Err("there is no picture".to_owned()));
        let step = Json::parse(&page.picture_as_it_is(&blocks, &bytes)?)?;
        assert_eq!((step.get("refused"), step.get("error")), (Some(&Json::Null), Some(&Json::Null)));
        assert_eq!(page.last_picture()?.len(), 4 * 64 * 48);
        assert_ne!(page.off_the_last(&how(r#", "smooth": true"#), &bytes)?, "[0, 0]");
        assert_ne!(page.off_the_last(&how(r#", "full": true"#), &bytes)?, "[0, 0]");
        for wrong in ["{", "{}", r#"{"format": "NV12", "layout": [[0, 66]], "size": [2, 2], "shown": [0, 0, 2, 2], "matrix": "bt709"}"#] {
            assert!(page.off_the_last(wrong.as_bytes(), &bytes).is_err(), "{wrong}");
        }
        assert!(page.off_the_last(&blocks, bytes.get(..4900).unwrap_or_default()).is_err());
        let other = String::from_utf8_lossy(&blocks).replace("bt709", "bt2020-ncl");
        assert_eq!(page.off_the_last(other.as_bytes(), &bytes), Err("a picture needs a matrix that LeafPeek knows".to_owned()));
        // One whose bytes are missing is refused as any other
        assert!(page.picture_as_it_is(&blocks, &[])?.contains("LeafPeek did not take a picture of 64"));
        Ok(())
    }

    /// The colours are worked out by the standard's own formula, outside this program: for BT.709, red is `255 / 219 * (Y - 16) + 1.5748 * 255 / 224 * (V - 128)`,
    /// and so on. They are ones that the browser's library, which is a little off elsewhere, rounds the same way.
    #[test]
    fn the_colours_of_a_picture_as_the_browser_holds_it_are_those_of_the_standard() -> Result<(), String> {
        /// Brightness, blue and red of the video, and then red, green and blue.
        type Colour = ([u8; 3], [u8; 3]);
        const CASES: [(&str, bool, [Colour; 4]); 5] = [
            ("bt709", false, [([60, 128, 110], [19, 61, 51]), ([100, 128, 150], [137, 86, 98]), ([145, 128, 110], [118, 160, 150]), ([180, 128, 90], [123, 211, 191])]),
            ("smpte170m", false, [([60, 110, 180], [134, 16, 15]), ([81, 136, 110], [47, 87, 92]), ([81, 150, 90], [15, 98, 120]), ([100, 122, 150], [133, 82, 86])]),
            ("bt470bg", false, [([60, 110, 180], [134, 16, 15]), ([81, 136, 110], [47, 87, 92]), ([81, 150, 90], [15, 98, 120]), ([100, 122, 150], [133, 82, 86])]),
            ("bt709", true, [([60, 122, 180], [142, 37, 49]), ([81, 136, 90], [21, 97, 96]), ([81, 122, 180], [163, 58, 70]), ([100, 122, 90], [40, 119, 89])]),
            ("smpte170m", true, [([60, 110, 110], [35, 79, 28]), ([60, 128, 150], [91, 44, 60]), ([60, 136, 180], [133, 20, 74]), ([60, 110, 180], [133, 29, 28])]),
        ];
        /// 48 rows of one colour after the other, each in a stripe of 16 pixels.
        fn striped(colours: [[u8; 3]; 4]) -> Vec<u8> {
            let row: Vec<u8> = colours.iter().flat_map(|&[red, green, blue]| [red, green, blue, 255].repeat(16)).collect();
            row.repeat(48)
        }
        let how = |matrix: &str, more: &str| {
            format!(r#"{{"format": "NV12", "layout": [[0, 66], [3300, 66]], "size": [66, 50], "shown": [2, 0, 64, 48], "matrix": "{matrix}"{more}}}"#).into_bytes()
        };
        let (mut page, _) = page();
        asked(&mut page, r#"["start", "a test", false]"#)?;
        for (matrix, full, colours) in CASES {
            // The first two columns are not shown
            let light: Vec<u8> = [0; 2].into_iter().chain(colours.iter().flat_map(|([light, ..], _)| [*light; 16])).collect();
            let colour: Vec<u8> = [0; 2].into_iter().chain(colours.iter().flat_map(|([_, blue, red], _)| [*blue, *red].repeat(8))).collect();
            let bytes = [light.repeat(50), colour.repeat(25)].concat();
            let (how, wanted) = (how(matrix, if full { r#", "full": true"# } else { "" }), striped(colours.map(|(_, made)| made)));
            page.picture_as_it_is(&how, &bytes)?;
            assert_eq!(page.last_picture()?, wanted, "{matrix} {full}");
            page.picture(&wanted, 64, 48)?;
            assert_eq!(page.off_the_last(&how, &bytes)?, "[0, 0]", "{matrix} {full}");
            let mut other = wanted;
            for (value, off) in other.iter_mut().skip(4 * 100).zip([3, 0, 7, 0, 0, 2]) {
                *value += off;
            }
            page.picture(&other, 64, 48)?;
            assert_eq!(page.off_the_last(&how, &bytes)?, "[2, 7]", "{matrix} {full}");
        }
        // Smoothed, a picture of one colour keeps it, and here the library's blue is 202
        let one = [[100; 66 * 50].as_slice(), [180; 66 * 25].as_slice()].concat();
        page.picture(&striped([[191, 59, 208]; 4]), 64, 48)?;
        assert_eq!(page.off_the_last(&how("bt709", r#", "smooth": true"#), &one)?, "[0, 0]");
        assert_eq!(page.off_the_last(&how("bt709", ""), &one)?, "[3072, 6]");
        Ok(())
    }

    #[test]
    fn a_file_comes_back_as_it_was() {
        let files = Memory::new(|| 7.0);
        let (path, length) = ("settings/core.yaml", "settings/core.yaml".len());
        assert_eq!(file_back(&files, b"settings/core.yamla: ", length, 4, 0), Ok(()));
        assert_eq!(walk(&files), r#"{"version": 0, "files": []}"#);
        assert_eq!(file_back(&files, b"settings/core.yaml1", length, 4, 3), Ok(()));
        assert_eq!(walk(&files), r#"{"version": 1, "files": [{"path": "settings/core.yaml", "size": 4, "changed": 7.0, "version": 1}]}"#);
        assert_eq!(look_at_file(&files, path, 1, <[u8]>::to_vec), Ok(b": 1".to_vec()));
        assert_eq!(look_at_file(&files, path, 4, <[u8]>::len), Ok(0));
        assert!(look_at_file(&files, path, 5, <[u8]>::len).is_err() && look_at_file(&files, "none", 0, <[u8]>::len).is_err());
        assert!(file_back(&files, b"ab", 3, 1, 0).is_err() && file_back(&files, b"settings/core.yaml1", length, 4, 3).is_err());
        assert_eq!(
            [0, 1].map(|version| changed_since(&files, path, version)),
            [r#"{"all": true, "parts": [0]}"#, r#"{"all": false, "parts": []}"#].map(|told| Ok(told.to_owned()))
        );
        assert!(changed_since(&files, "none", 0).is_err());
    }

    #[test]
    fn the_folder_is_emptied_also_of_a_file_that_is_not_finished() {
        let files = Memory::new(|| 7.0);
        assert_eq!(clear(&files), Ok(()));
        assert_eq!([file_back(&files, b"a/b1", 3, 1, 0), file_back(&files, b"c1", 1, 2, 0), clear(&files)], [Ok(()), Ok(()), Ok(())]);
        assert!(file_back(&files, b"c2", 1, 2, 1).is_err());
        assert!(walk(&files).ends_with(r#""files": []}"#), "{}", walk(&files));
    }

    #[test]
    fn a_file_that_is_not_finished_when_leafpeek_starts_is_let_go() -> Result<(), String> {
        let (mut page, _) = page();
        let files = page.files.clone();
        file_back(&files, b"a1", 1, 2, 0)?;
        asked(&mut page, r#"["start", "a test", false]"#)?;
        assert!(file_back(&files, b"a2", 1, 2, 1).is_err());
        Ok(())
    }

    /// What version 0.4.0 had kept (tests/from_0_4_0/README.md).
    fn kept_by_0_4_0() -> Result<Arc<Memory>, String> {
        let (files, top) = (Arc::new(Memory::new(|| 1.8e12)), Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/from_0_4_0/folder"));
        let mut folders = vec![top.clone()];
        while let Some(folder) = folders.pop() {
            for entry in std::fs::read_dir(&folder).map_err(|error| error.to_string())? {
                let path = entry.map_err(|error| error.to_string())?.path();
                if path.is_dir() {
                    folders.push(path);
                    continue;
                }
                let to = Path::new(FOLDER).join(path.strip_prefix(&top).map_err(|error| error.to_string())?);
                files.make_folders(to.parent().unwrap_or(&to)).map_err(|error| error.to_string())?;
                files.write(&to, &std::fs::read(&path).map_err(|error| error.to_string())?).map_err(|error| error.to_string())?;
            }
        }
        Ok(files)
    }

    /// Files by their paths, with their bytes.
    type Held = Vec<(String, Vec<u8>)>;

    /// Every file that the browser keeps. It keeps no logs.
    fn all_of(files: &Memory) -> Result<Held, String> {
        let found = files.walk(Path::new(FOLDER)).into_iter().filter(|file| !file.path.starts_with("logs/"));
        found.map(|file| Ok((file.path.clone(), files.read(&Path::new(FOLDER).join(&file.path)).map_err(|error| error.to_string())?))).collect()
    }

    /// Those that belong to another plugin than the Market Analyzer.
    fn of_the_others(files: &Memory) -> Result<Held, String> {
        Ok(all_of(files)?.into_iter().filter(|(path, _)| path != "settings/core.yaml" && !path.contains("market_analyzer")).collect())
    }

    /// LeafPeek with all its own plugins, while nothing is shared. Each step comes a second after the last, as in a page.
    ///
    /// No JavaScript runs here. The test plays each plugin that the page shuts in: it is ready at once, draws, writes each click into a file of its own, and ends when it is told goodbye.
    struct Evening {
        page: Page,
        time: Arc<Mutex<f64>>,
        view: Json,
        /// The plugins that the page was told to start, by their channels.
        started: BTreeMap<i64, String>,
        /// The clicks that reached them: the plugin and the button.
        clicked: Vec<(String, String)>,
    }

    /// The file in which a played plugin keeps its clicks.
    const CLICKED: &str = "clicked.txt";

    impl Evening {
        /// `how`: the call that ends the checking, `look` or `begin`.
        fn of(files: &Arc<Memory>, how: &str) -> Result<Self, String> {
            let time = Arc::new(Mutex::new(5.0));
            let clock = time.clone();
            let around = Surroundings {
                steady: Arc::new(move || *clock.lock().unwrap_or_else(PoisonError::into_inner)),
                date: Arc::new(|| 1.8e12),
                ahead: Arc::new(|_| 0),
                console: Arc::new(|_, _| ()),
            };
            let mut new = Self { page: Page::new(files.clone(), around), time, view: Json::Null, started: BTreeMap::new(), clicked: Vec::new() };
            // Those that are in the program are there by themselves. The others the page shuts in, and hands over as files
            let files = [
                include_str!("../../../plugins/built/debugger.js"),
                include_str!("../../../plugins/built/party_quester.js"),
                include_str!("../../../plugins/built/progression_tracker.js"),
            ];
            new.call(vec!["start".into(), "a test".into(), true.into(), files.to_vec().into(), vec![0, 1, 2].into()])?;
            new.told(vec![how.into()])?;
            (0..3).try_for_each(|_| new.step())?;
            Ok(new)
        }

        fn call(&mut self, given: Vec<Json>) -> Result<String, String> {
            self.page.call(Json::List(given).written().as_bytes())
        }

        fn told(&mut self, given: Vec<Json>) -> Result<(), String> {
            let answer = self.call(given)?;
            self.follows(&answer)
        }

        /// Takes what LeafPeek told the page: the view, and what is to be done for the plugins that it shuts in.
        fn follows(&mut self, answer: &str) -> Result<(), String> {
            if answer.is_empty() {
                return Ok(());
            }
            let told = Json::parse(answer)?;
            if let Some(view) = told.get("view").and_then(Json::text) {
                self.view = Json::parse(view)?;
            }
            told.get("plugins").and_then(Json::list).unwrap_or_default().iter().try_for_each(|one| self.plays(one))
        }

        fn plays(&mut self, one: &Json) -> Result<(), String> {
            if let Some(channel) = one.get("start").and_then(Json::whole) {
                self.started.insert(channel, one.get("name").and_then(Json::text).unwrap_or_default().to_owned());
                return self.says(channel, r#"{"type":"ready"}"#);
            }
            let (Some(channel), Some(text)) = (one.get("to").and_then(Json::whole), one.get("text").and_then(Json::text)) else { return Ok(()) };
            let message = Json::parse(text)?;
            match message.get("type").and_then(Json::text).unwrap_or_default() {
                "goodbye" => return self.says(channel, r#"{"type":"bye"}"#),
                "click" => self.keeps_the_click(channel, message.get("id").and_then(Json::text).unwrap_or_default())?,
                "state" => (),
                _ => return Ok(()),
            }
            self.says(channel, r#"{"type":"draw","shapes":[],"panel":[],"data":null}"#)
        }

        fn says(&mut self, channel: i64, text: &str) -> Result<(), String> {
            let answer = self.page.heard(channel, text.as_bytes())?;
            self.follows(&answer)
        }

        fn keeps_the_click(&mut self, channel: i64, id: &str) -> Result<(), String> {
            self.clicked.push((self.started.get(&channel).cloned().unwrap_or_default(), id.to_owned()));
            let wants = Json::from(Object::new().with("type", "file").with("does", "write").with("name", CLICKED).with("bytes", id.len() as i64)).written();
            let answer = self.page.file_heard(channel, format!("{wants}{id}").as_bytes(), wants.len())?;
            self.follows(&answer)
        }

        fn step(&mut self) -> Result<(), String> {
            *self.time.lock().unwrap_or_else(PoisonError::into_inner) += 1.0;
            self.told(vec!["step".into()])
        }

        /// Sends this and lets it be handled. The answer: `null`, or why it was refused.
        fn sends(&mut self, message: Object) -> Result<String, String> {
            let answer = self.call(vec!["send".into(), Json::from(message).written().into()])?;
            self.told(vec!["handle".into()])?;
            self.step()?;
            Ok(answer)
        }

        fn clicks(&mut self, plugin: &str, id: &str) -> Result<(), String> {
            let answer = self.sends(Object::new().with("type", "click").with("plugin", plugin).with("id", id))?;
            if answer == "null" { Ok(()) } else { Err(answer) }
        }

        fn sets(&mut self, plugin: &str, name: &str, value: impl Into<Json>) -> Result<String, String> {
            self.sends(Object::new().with("type", "setting").with("owner", plugin).with("name", name).with("value", value))
        }

        fn turns(&mut self, plugin: &str, on: bool) -> Result<String, String> {
            self.sends(Object::new().with("type", "turn").with("plugin", plugin).with("on", on))
        }

        /// Each plugin: its name, whether it is on, whether its setting says so, and whether the page may draw it without a game.
        fn plugins(&self) -> Vec<(&str, bool, bool, bool)> {
            let is = |one: &Json, name: &str| one.get(name) == Some(&Json::Bool(true));
            let all = self.view.get("plugins").and_then(Json::list).unwrap_or_default().iter();
            all.map(|one| (one.get("name").and_then(Json::text).unwrap_or_default(), is(one, "on"), is(one, "started"), is(one, "without_game"))).collect()
        }

        /// What a plugin has drawn on its page, as JSON text.
        fn panel(&self, plugin: &str) -> String {
            let its = self.view.get("plugins").and_then(Json::list).unwrap_or_default().iter().find(|one| one.get("name").and_then(Json::text) == Some(plugin));
            its.and_then(|one| one.get("panel")).map(Json::written).unwrap_or_default()
        }

        fn closes(mut self) -> Result<(), String> {
            self.call(vec!["close".into()]).map(drop)
        }
    }

    /// Those that do not run while LeafPeek looks.
    const HELD: [&str; 3] = ["debugger", "party_quester", "progression_tracker"];

    const BUTTONS: [&str; 3] = ["Resume", "End", "Start session"];

    #[test]
    fn a_leafpeek_that_looks_runs_the_market_analyzer_alone() -> Result<(), String> {
        let files = kept_by_0_4_0()?;
        let mut evening = Evening::of(&files, "look")?;
        let all = [("debugger", false, true, false), ("market_analyzer", true, true, true), ("party_quester", false, true, false), ("progression_tracker", false, true, false)];
        assert_eq!(evening.plugins(), all);
        // Only in a browser do the records lie in memory, so what it draws of them is asked of the compiled program (tests/browser/looking.test.mjs)
        assert!(evening.panel("market_analyzer").contains("visits"), "{}", evening.panel("market_analyzer"));
        assert_eq!(HELD.map(|name| evening.panel(name)), ["[]"; 3]);
        // Its own switch works, and its page is still there
        for on in [false, true] {
            assert_eq!(evening.turns("market_analyzer", on)?, "null");
            assert_eq!(evening.plugins().get(1), Some(&("market_analyzer", on, on, true)));
        }
        assert_eq!(evening.sets("market_analyzer", "lookback_days", 9)?, "null");
        assert!(evening.view.written().contains(r#""lookback_days": 9"#));
        // It looks once, and never begins
        assert_eq!(["look", "begin"].map(|call| evening.call(vec![call.into()])), ["this host is not checking"; 2].map(|why| Err(why.to_owned())));
        evening.closes()
    }

    #[test]
    fn only_a_leafpeek_that_looks_says_which_pages_need_no_game() -> Result<(), String> {
        let evening = Evening::of(&kept_by_0_4_0()?, "begin")?;
        assert_eq!(evening.plugins().get(1), Some(&("market_analyzer", true, true, false)));
        assert!(!evening.view.written().contains("without_game"));
        evening.closes()
    }

    /// Clicks in each of `HELD` and changes its settings, as a player could. The answers: `null`, or why it was refused.
    fn clicks_and_changes(evening: &mut Evening) -> Result<Vec<String>, String> {
        let mut answers = Vec::new();
        for plugin in HELD {
            BUTTONS.into_iter().try_for_each(|id| evening.clicks(plugin, id))?;
            answers.extend([evening.turns(plugin, false)?, evening.turns(plugin, true)?, evening.sets(plugin, "started", false)?]);
        }
        answers.push(evening.sets("progression_tracker", "only_while_fighting", false)?);
        Ok(answers)
    }

    /// Whatever is clicked or changed while LeafPeek looks: what the others keep stays as it is, to the last byte. In a LeafPeek that begins the same clicks and changes reach each of them and change its files. So the
    /// test would notice if they reached one while LeafPeek looks.
    #[test]
    fn nothing_that_the_other_plugins_keep_changes_while_leafpeek_looks() -> Result<(), String> {
        // What an evening did: the answers, which of the others were started, which clicks reached them, and which of their files are not as before
        let does = |how: &str, clicks: bool| -> Result<_, String> {
            let files = kept_by_0_4_0()?;
            Evening::of(&files, "look")?.closes()?; // opened once by this version, which adds what the files lack
            let before = of_the_others(&files)?;
            assert!(before.len() >= 5, "{before:?}");
            let mut evening = Evening::of(&files, how)?;
            let answers = if clicks { clicks_and_changes(&mut evening)? } else { (0..20).try_for_each(|_| evening.step()).map(|()| Vec::new())? };
            let started: BTreeSet<String> = evening.started.values().filter(|name| HELD.contains(&name.as_str())).cloned().collect();
            let clicked = std::mem::take(&mut evening.clicked);
            evening.closes()?;
            let after = of_the_others(&files)?;
            let one_sided = before.iter().filter(|file| !after.contains(file)).chain(after.iter().filter(|file| !before.contains(file)));
            let changed: BTreeSet<String> = one_sided.map(|(path, _)| path.clone()).collect();
            Ok((answers, started, clicked, changed))
        };
        let (answers, started, clicked, changed) = does("look", true)?;
        assert!(answers.len() == 10 && answers.iter().all(|why| why.contains("does not run while no game is shared")), "{answers:?}");
        assert_eq!((started, clicked, changed), (BTreeSet::new(), Vec::new(), BTreeSet::new()));

        let all: BTreeSet<String> = HELD.map(str::to_owned).into();
        let (answers, started, clicked, changed) = does("begin", true)?;
        assert_eq!((answers, &started), (vec!["null".to_owned(); 10], &all));
        assert_eq!(clicked, HELD.into_iter().flat_map(|plugin| BUTTONS.map(|id| (plugin.to_owned(), id.to_owned()))).collect::<Vec<_>>());
        assert_eq!(changed, HELD.into_iter().flat_map(|plugin| [format!("plugin-data/{plugin}/{CLICKED}"), format!("settings/plugins/{plugin}.yaml")]).collect());
        // They run there without a click too, and then nothing changes: it was the clicks and the changes of settings
        assert_eq!(does("begin", false)?, (Vec::new(), all, Vec::new(), BTreeSet::new()));
        Ok(())
    }

    #[test]
    fn to_look_a_second_time_changes_no_kept_file() -> Result<(), String> {
        let files = kept_by_0_4_0()?;
        Evening::of(&files, "look")?.closes()?;
        let before = all_of(&files)?;
        let mut evening = Evening::of(&files, "look")?;
        (0..5).try_for_each(|_| evening.step())?;
        evening.closes()?;
        let changed: Vec<String> = all_of(&files)?.into_iter().filter(|file| !before.contains(file)).map(|(path, _)| path).collect();
        assert_eq!((changed, all_of(&files)?.len()), (Vec::new(), before.len()));
        Ok(())
    }
}
