//! LeafPeek's reader in a web page (docs/displays.md, "LeafPeek's reader in a page of your own"): what the worker in `web/library/src/reader/` calls.
//! Follows `leafpeek/host/in_browser.py`. Everything goes in and out as plain values and JSON text.

use std::cell::RefCell;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use engine::engine::{Engine, Options as Reading};
use engine::inputs::{Given, PushInput, system_of};
use engine::schedule::LOOKS;
use engine::seen::{Around as Seen, HasRoom};
use files::{Files, Found, Memory, said};
use picture::{LetterSet, Pixels};
use reader::panels::{Context, Fault, PanelPlace};
use reader::{plain_view, showable};
use telling::logs::Moment;
use types::{Json, Object};

use crate::core::{Host, Options, Reads, Refused, Reporting, Wanted, locked};
use crate::driven::{Driven, Either, InProgram, Makes, Outside, Steps};
use crate::given::{Clock, Level, Log, say};
use crate::held::Shelf;
use crate::joining::{Console, CoreLogs, Places, Prints, Reader, Sentences, for_engine};
use crate::plugins::loaded::{Copying, NOT_APART, Now};
use crate::plugins::room::{EACH, Room};
use crate::plugins::{Loaded, Manifest, Starts};

/// For the player, who can reach the page for plugins from files while LeafPeek only looks at what is kept.
const ONLY_LOOKS: &str = "Share the game first. Until then no plugin from a file can be loaded, changed or removed.";

/// The number of what lies in the folder once a browser keeps it (web/library/src/reader/keeping.ts). A LeafPeek that finds a higher one than its own
/// changes nothing there. Raise it when an older LeafPeek could no longer read what this one writes, in the host or in a plugin that comes with it.
/// Something added that an older one passes over does not count.
/// 2: files above 64 KB lie in parts (web/library/src/reader/store.ts), which version 0.4 and before would take for damaged ones. They all have 1.
pub const KEPT_FORMAT: i64 = 2;

/// Which parts of a picture may be shown to somebody else, in its own pixels (x, y, width, height), and the red, green and blue of what is covered.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Showable {
    pub shown: Vec<[i64; 4]>,
    pub hidden: Vec<[i64; 4]>,
    pub cover: [u8; 3],
}

/// Tells of a picture what may be shown: `leafpeek.host.showable.showable`. None when it cannot be said; an error where Python raises one, with why.
pub type Tells = Box<dyn Fn(&Pixels, LetterSet) -> Result<Option<Showable>, String> + Send + Sync>;

/// What of a picture may be shown to somebody else, for `Within::showable`. The error is for a panel whose pieces cannot be told.
pub fn what_may_be_shown(pixels: &Pixels, letters: LetterSet) -> Result<Option<Showable>, String> {
    shown_with(pixels, letters, &plain_view::pieces)
}

/// The pictures a second that the page is told of, for the number that the player chose: here every picture is a look, so more than 5 or no limit gives 5.
fn in_a_browser(chosen: i64) -> i64 {
    let most = LOOKS as i64;
    if chosen < 0 { most } else { chosen.min(most) }
}

/// The pieces of a panel in plain view: `plain_view::pieces`, but in tests.
type InPlainView<'a> = &'a dyn Fn(&Context, &str, PanelPlace) -> Option<Result<Vec<showable::Rect>, Fault>>;

/// When the pieces of one panel cannot be told, nothing of the whole picture is shown.
fn shown_with(pixels: &Pixels, letters: LetterSet, in_plain_view: InPlainView) -> Result<Option<Showable>, String> {
    let failed = RefCell::new(None);
    let pieces = |panel: &str, place: PanelPlace, context: &Context<'_>| {
        let why = match in_plain_view(context, panel, place) {
            Some(Ok(found)) => return found,
            Some(Err(fault)) => fault.0.to_owned(),
            None => "it has no pieces of its own".to_owned(),
        };
        failed.borrow_mut().get_or_insert(format!("the panel {panel}: {why}"));
        Vec::new()
    };
    let found = showable::showable(pixels, letters, &pieces);
    if let Some(why) = failed.into_inner() {
        return Err(why);
    }
    let Some(found) = found else { return Ok(None) };
    let places = |given: Vec<showable::Rect>| given.into_iter().map(|(x, y, width, height)| [x, y, width, height]).collect();
    Ok(Some(Showable { shown: places(found.shown), hidden: places(found.hidden), cover: showable::COVER }))
}

/// What the page's program gives the reader.
pub struct Within {
    /// Everything it writes goes in here.
    pub folder: PathBuf,
    pub files: Arc<Memory>,
    /// Who may use how much of the folder. None for as much as anybody wants.
    pub room: Option<Arc<Room>>,
    /// The plugins that a player loaded from files. Those of them that run take their places among `manifests`.
    pub loaded: Option<Arc<Loaded>>,
    /// The plugins, and what makes each of those that are in this program.
    pub manifests: Vec<Manifest>,
    pub makes: Makes,
    /// What speaks to those that the page shuts in. None when there are none: then no view ever waits.
    pub outside: Option<Arc<dyn Outside>>,
    pub console: Console,
    /// `Box::new(what_may_be_shown)`, but in tests.
    pub showable: Tells,
    /// Seconds on a clock that never goes back.
    pub clock: Clock,
    /// The time of day with its zone.
    pub now: Arc<dyn Fn() -> Moment + Send + Sync>,
    pub version: String,
    /// The browser and the system, for the log's first line.
    pub system: String,
    /// No plugin starts before `begin`, or `look`.
    pub checking: bool,
    /// None for every player.
    pub development: Option<ForDevelopment>,
}

/// What LeafPeek for development has besides.
pub struct ForDevelopment {
    /// It starts no thread.
    pub collector: Arc<dyn Reporting>,
    /// The folder in which the folder of the Development plugin's manifest lies.
    pub plugins: PathBuf,
    /// Gets the engine, whose newest picture is kept for it.
    pub reads: Box<dyn FnOnce(Arc<Reader<PushInput>>)>,
}

struct State {
    /// The share's last picture, for while its window does not change.
    last: Option<Arc<Pixels>>,
    /// The last step that read it ended without an error.
    read_well: bool,
    told: String,
}

/// The host with LeafPeek's plugins, one step at a time. Each step answers as JSON text: `view`, the new view as JSON text of its own, or null when
/// nothing changed; `refused`, why a picture was not taken, or null; `error`, with which reading it ended, or null; and `per_second`, the most pictures
/// a second that the player wants now.
///
/// Only where the page shuts plugins in there can be two more: `waits`, true while the view waits for their drawings, for which the page calls `view` when they have had
/// their time; and `plugins`, what the page has to do for them (`Outside::to_do`).
///
/// An error is what Python would raise.
pub struct BrowserReader {
    folder: PathBuf,
    files: Arc<Memory>,
    reader: Arc<Reader<PushInput>>,
    host: Driven,
    logs: Arc<CoreLogs>,
    showable: Tells,
    outside: Option<Arc<dyn Outside>>,
    loaded: Option<Arc<Loaded>>,
    state: Mutex<State>,
}

impl BrowserReader {
    /// No plugin has started before the first step.
    pub fn new(within: Within) -> Result<Self, String> {
        let Within { folder, files, room, loaded, mut manifests, makes, outside, console, showable, clock, now, version, system, checking, development } = within;
        files.let_go(); // whoever sent a file has ended
        for from_file in loaded.iter().flat_map(|loaded| loaded.placed()) {
            match manifests.iter_mut().find(|one| one.name == from_file.name) {
                Some(place) => *place = from_file,
                None => manifests.push(from_file),
            }
        }
        let shared: Arc<dyn Files> = files.clone();
        let places = Places { files: shared.clone(), now: now.clone(), clock: clock.clone(), home: None, version: version.clone(), system, hiding: None };
        let logs = CoreLogs::new(places, Prints::Console(console));
        let log: Log = logs.clone();
        // None ever waits: each picture is read by the call that brings it
        let ticks = clock.clone();
        let input = Arc::new(PushInput::new(Arc::new(move || ticks()), 1, None));
        let made = Arc::new(Mutex::new(None));

        let (wanted_files, wanted_now, wanted_log, wanted_input, kept) = (shared.clone(), now.clone(), for_engine(&logs), input, made.clone());
        let keep_last_picture = development.is_some(); // and no samples: they would be files among the player's
        let engine = Box::new(move |wanted: &Wanted| -> Result<Arc<dyn Steps>, String> {
            let read = wanted_files.clone();
            let around = Seen { files: wanted_files, read: Arc::new(move |path| read.read(path)), now: Arc::new(move || wanted_now().iso()), log: wanted_log };
            let options = Reading {
                helpers: (helpers::BUILT_IN, &helpers::BUILT_IN.iter().map(|helper| helper.name).collect::<Vec<_>>()),
                learn: Some(wanted.learn.clone()),
                room: room.clone().map(|room| -> HasRoom { Arc::new(move |path, size| room.has(path, size as u64)) }),
                browser: true,
                font_set: wanted.font_set.clone(),
                keep_last_picture,
                ..Reading::new(around)
            };
            let reader = Arc::new(Reader { engine: Engine::new(wanted_input.clone(), options)?, input: wanted_input });
            *locked(&kept) = Some(reader.clone());
            Ok(reader)
        });
        let (stamped, plugin_logs, seconds, logs_folder) = (now.clone(), logs.clone(), now, folder.join("logs"));
        let inside = InProgram { makes, version, files: shared.clone(), time: Arc::new(move || seconds().seconds) };
        let starts: Arc<dyn Starts> = match &outside {
            Some(outside) => Arc::new(Either { inside, outside: outside.clone() }),
            None => Arc::new(inside),
        };
        let (mut collector, mut plugins, mut reads) = (None, None, None);
        if let Some(its) = development {
            (collector, plugins, reads) = (Some(its.collector), Some(its.plugins), Some(its.reads));
        }
        let options = Options {
            settings_folder: None,
            home: PathBuf::from("/"),
            manifests,
            development: plugins,
            browser: true,
            local: false,
            checking,
            usual_rate: None,
            log_file_kb: None,
            log_files_kept: None,
            font_set: None,
            reads: Some(Vec::new()),
            hide: None,
            collector,
            icons: None,
            starts,
            loaded: loaded.clone(),
            plugin_log: Box::new(move |name, sizes| Some(plugin_logs.plugin_log(&logs_folder, name, sizes))),
            saying: Arc::new(Sentences::new(reader::analysis::ALL)),
            engine: Box::new(|_| Err("the driven host puts its own here".to_owned())),
            shelf: Shelf::plain(shared, Arc::new(move || stamped().in_a_name())),
            log,
            logs: logs.clone(),
            clock,
            pause: Arc::new(|_| ()),
            opening_pause: Arc::new(|_| ()),
            folder: folder.clone(),
        };
        let host = Driven::with_everything(options, engine).map_err(|refused| match refused {
            Refused::Wrong(why) | Refused::StillHeld(_, why) => why,
        })?;
        host.start()?;
        let reader = locked(&made).take().ok_or("the host made no engine")?;
        if let Some(reads) = reads {
            reads(reader.clone());
        }
        let state = Mutex::new(State { last: None, read_well: false, told: String::new() });
        Ok(Self { folder, files, reader, host, logs, showable, outside, loaded, state })
    }

    /// A share begins. `browser` is what the page says of its browser, ending with its system, whose letters the game then has. `surface` is the kind of
    /// share in the browser's word.
    pub fn shared_from(&self, browser: &str, surface: Option<&str>) {
        locked(&self.state).last = None;
        self.reader.input.set_pictures_from(system_of(Some(browser)));
        self.reader.input.set_surface(surface);
    }

    /// A step with a new picture: its red, green, blue and alpha bytes, row by row.
    pub fn picture(&self, bytes: &[u8], width: usize, height: usize) -> Result<String, String> {
        self.new_picture(bytes, width, height, |[red, green, blue, _]| [blue, green, red])
    }

    /// The same with the bytes as the browser copies them: blue, green, red and one without meaning.
    pub fn picture_copied(&self, bytes: &[u8], width: usize, height: usize) -> Result<String, String> {
        self.new_picture(bytes, width, height, |[blue, green, red, _]| [blue, green, red])
    }

    fn new_picture(&self, bytes: &[u8], width: usize, height: usize, colour: impl Fn([u8; 4]) -> [u8; 3]) -> Result<String, String> {
        let values = bytes.as_chunks::<4>().0.iter().map(|pixel| colour(*pixel)).collect();
        let pixels = if bytes.len().is_multiple_of(4) { Pixels::new(height, width, values) } else { None };
        let why = || format!("cannot reshape array of size {} into shape ({height},{width},4)", bytes.len()); // numpy's words
        self.picture_made(pixels.ok_or_else(why), width, height)
    }

    /// The same with the pixels themselves, or why there are none.
    pub fn picture_made(&self, pixels: Result<Pixels, String>, width: usize, height: usize) -> Result<String, String> {
        locked(&self.state).last = None;
        let taken = pixels.and_then(|pixels| self.reader.input.submit(Given::Pixels(Arc::new(pixels)), false, None));
        match taken {
            Ok(pixels) => locked(&self.state).last = Some(pixels),
            Err(why) => {
                self.host.step(true)?;
                return Ok(self.news(Some(format!("LeafPeek did not take a picture of {width} × {height}: {why}")), None));
            }
        }
        self.read()
    }

    /// A step for a window that did not change: its last picture still holds. Without one, a step alone.
    pub fn again(&self) -> Result<String, String> {
        let Some(last) = locked(&self.state).last.clone() else { return self.step() };
        self.reader.input.submit(Given::Pixels(last), true, None)?;
        self.read()
    }

    /// The last picture is forgotten. The values stand, and grow old.
    pub fn share_over(&self) {
        locked(&self.state).last = None;
    }

    /// A step without a picture: messages, ages, notices. When none came for some seconds, the host now says that they stopped.
    pub fn step(&self) -> Result<String, String> {
        self.host.step(true)?;
        Ok(self.news(None, None))
    }

    /// What was sent is handled at once, without looking for a picture: after a long reading that would find none, though the share goes on.
    pub fn handle(&self) -> Result<String, String> {
        self.host.step(false)?;
        Ok(self.news(None, None))
    }

    /// Ends the checking: the plugins start now. An error when it is not checking, or no longer.
    pub fn begin(&self) -> Result<String, String> {
        self.host.host().begin()?;
        self.handle()
    }

    /// Ends the checking in another way, for a page in which no game is shared: only the plugins start whose pages are of use without one (`Host::look`). An error as from `begin`.
    pub fn look(&self) -> Result<String, String> {
        self.host.host().look()?;
        self.handle()
    }

    /// The step that reads the picture just handed over. The engine catches an error in it and logs it, and goes on with the next picture.
    fn read(&self) -> Result<String, String> {
        locked(&self.state).read_well = false;
        self.host.step(true)?;
        let error = Some(self.reader.engine.last_error()).filter(|error| !error.is_empty());
        locked(&self.state).read_well = error.is_none();
        Ok(self.news(None, error))
    }

    /// Which parts of the last picture may be shown to somebody else, as JSON text: `shown` and `hidden`, lists of places in its own pixels (x, y, width,
    /// height), and `cover`, the red, green and blue of what is covered. Null when there is no picture, when the step that read it ended with an error,
    /// or when it cannot be said.
    pub fn showable(&self) -> String {
        let last = {
            let state = locked(&self.state);
            state.last.clone().filter(|_| state.read_well)
        };
        let letters = || self.reader.now().letters.unwrap_or_else(|| self.reader.engine.font_set());
        let found = last.map_or(Ok(None), |last| (self.showable)(&last, letters())).unwrap_or_else(|why| {
            // Then nothing is known of the picture, and nobody gets it
            let log: Log = self.logs.clone();
            say(&log, Level::Error, "host.in_browser", format!("LeafPeek could not tell which parts of the picture may be shown: {why}"));
            None
        });
        let Some(found) = found else { return "null".to_owned() };
        let places = |places: &[[i64; 4]]| -> Json { places.iter().map(|place| Json::from(place.to_vec())).collect() };
        let cover: Vec<i64> = found.cover.iter().map(|part| i64::from(*part)).collect();
        Json::from(Object::new().with("shown", places(&found.shown)).with("hidden", places(&found.hidden)).with("cover", cover)).written()
    }

    pub fn last(&self) -> Option<Arc<Pixels>> {
        locked(&self.state).last.clone()
    }

    /// The share's last picture: red, green, blue and full opacity, row by row, at the places of `showable`. None when there is none.
    pub fn last_picture(&self) -> Option<Vec<u8>> {
        let last = self.last()?;
        Some(last.view().rows().flatten().flat_map(|&[blue, green, red]| [red, green, blue, u8::MAX]).collect())
    }

    /// What a step has to tell.
    fn news(&self, refused: Option<String>, error: Option<String>) -> String {
        if let Some(outside) = &self.outside {
            outside.stepped();
        }
        self.told(self.outside.as_ref().is_none_or(|outside| !outside.waits()), refused, error)
    }

    /// The view as it is now. For a page that shuts plugins in: the ones that the view waited for have all answered, or have had their time.
    pub fn view(&self) -> String {
        self.told(true, None, None)
    }

    /// What there is to do for the plugins that the page shuts in, without a view.
    pub fn without_a_view(&self) -> String {
        self.told(false, None, None)
    }

    fn told(&self, with_view: bool, refused: Option<String>, error: Option<String>) -> String {
        if let Some(outside) = self.outside.as_ref().filter(|_| with_view) {
            outside.shown();
        }
        let view = with_view.then(|| Json::Object(self.host.host().view()).written_in_letters());
        let new = view.filter(|view| *view != locked(&self.state).told);
        if let Some(view) = &new {
            locked(&self.state).told.clone_from(view);
        }
        let mut found = Object::new().with("view", new).with("refused", refused).with("error", error).with("per_second", self.host.host().rate().map(in_a_browser));
        if let Some(outside) = &self.outside {
            if outside.waits() {
                found.set("waits", true);
            }
            if let Some(list) = outside.to_do() {
                found.set("plugins", list);
            }
        }
        Json::from(found).written()
    }

    /// What was clicked or typed on the page. The answer as JSON text: null, or why the host refused it. What it does shows after `handle`, or the next
    /// step.
    pub fn send(&self, message: &str) -> String {
        match Json::parse(message).and_then(|message| self.host.host().send(&message)) {
            Ok(()) => "null".to_owned(),
            Err(why) => Json::from(why).written(),
        }
    }

    /// What the page hands a plugin to show (`Driven::hand`). It shows after `handle`, or the next step.
    pub fn hand(&self, plugin: &str, data: &str) -> bool {
        self.host.hand(plugin, data)
    }

    /// Whether a page may hand a plugin of this name anything at all, whether it runs or not. One that is not there counts as one that may.
    pub fn may_be_handed(&self, plugin: &str) -> bool {
        self.host.may_be_handed(plugin)
    }

    // Plugins from files. What each of these changes shows after `handle`, or the next step

    fn loaded(&self) -> Result<&Arc<Loaded>, String> {
        self.loaded.as_ref().ok_or_else(|| "this LeafPeek takes no plugins from files".to_owned())
    }

    /// The same, where they may run.
    fn loaded_apart(&self) -> Result<&Arc<Loaded>, String> {
        let loaded = self.loaded_to_change()?;
        match loaded.apart() {
            Some(true) => Ok(loaded),
            Some(false) => Err(format!("LeafPeek takes no plugin from a file here: {NOT_APART}")),
            None => Err("LeafPeek has not found out yet whether this browser keeps plugins from files apart.".to_owned()),
        }
    }

    /// The same, where one may be loaded, started or changed: not while LeafPeek only looks at what is kept. None from a file runs then, and what they keep stays as it is.
    fn loaded_to_change(&self) -> Result<&Arc<Loaded>, String> {
        if self.host.host().is_looking() { Err(ONLY_LOOKS.to_owned()) } else { self.loaded() }
    }

    /// Whether this browser keeps strangers' plugins apart (`web/library/src/reader/plugins/keeps-apart.ts`). None from a file runs before this was said, and none where it does not: there LeafPeek's own run in their places.
    pub fn apart(&self, apart: bool) -> Result<(), String> {
        let (loaded, host) = (self.loaded()?, self.host.host());
        let before = loaded.apart();
        loaded.found_out(apart);
        for manifest in if apart { loaded.placed() } else { Vec::new() } {
            if before == Some(false) || !host.is_from_a_file(&manifest.name) {
                host.put(manifest, None);
            }
        }
        for own in loaded.all_own().iter().filter(|own| !apart && host.is_from_a_file(&own.name)) {
            host.put(own.clone(), None);
        }
        Ok(())
    }

    /// What a file holds, as JSON, for what the player is asked: `{"name", "title", "version", "checksum", "stands_in_for", "reads", "events", "every_picture", "sees_names", "database", "keeps", "before", "left_by", "new", "copy", "why_no_copy"}`. Nothing
    /// is changed. `stands_in_for`: the title of LeafPeek's own plugin whose place it takes, or null. `reads`: the panels. `keeps`: bytes. `sees_names`: whether it gets other players' names. `database`: whether it keeps one. `before`: title and
    /// version of the one that is there, or null, and `new` then what this one asks for beyond that (`Look::new`). `left_by`: the title of an earlier plugin of this name, whose data are still there, or null. `copy`: whether what LeafPeek's own has kept can be copied for it. An error says why it is not taken.
    pub fn look_at_plugin(&self, content: &[u8]) -> Result<String, String> {
        let loaded = self.loaded_apart()?;
        let look = loaded.look(content)?;
        let manifest = &look.manifest;
        let list = |all: &mut dyn Iterator<Item = &String>| all.map(|one| Json::from(one.as_str())).collect::<Json>();
        let found = Object::new()
            .with("name", manifest.name.as_str())
            .with("title", look.title.as_str())
            .with("version", manifest.package.as_ref().map(|package| package.version.clone()))
            .with("checksum", look.checksum.as_str())
            .with("stands_in_for", look.stands_in_for.clone())
            .with("reads", list(&mut manifest.names.iter().flatten()))
            .with("events", list(&mut manifest.events.iter()))
            .with("every_picture", manifest.every_picture())
            .with("sees_names", loaded.sees_names(manifest))
            .with("database", manifest.keeps_a_database())
            .with("keeps", EACH.bytes as i64)
            .with("before", look.before.as_ref().map(|(title, version)| Object::new().with("title", title.as_str()).with("version", version.as_str())))
            .with("left_by", look.left_by.as_deref())
            .with("new", list(&mut look.new.iter()))
            .with("copy", look.copying == Copying::Offered)
            .with("why_no_copy", if let Copying::Refused(why) = &look.copying { Some(why.as_str()) } else { None });
        Ok(Json::from(found).written())
    }

    /// Loads the file that was looked at. `asked`, as JSON: `{"checksum", "agreed", "copy"}`: the checksum that `look_at_plugin` told; all of its `new`, which the player has seen; and whether to copy what LeafPeek's own
    /// has kept. It starts once the one before it has ended. An error says why nothing was changed.
    pub fn load_plugin(&self, asked: &str, content: &[u8]) -> Result<(), String> {
        let loaded = self.loaded_apart()?;
        let asked = Json::parse(asked)?;
        let checksum = asked.get("checksum").and_then(Json::text).ok_or("the call needs the checksum of the file that was looked at")?;
        let agreed: Vec<&str> = asked.get("agreed").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).collect();
        let copy = asked.get("copy") == Some(&Json::Bool(true));
        let look = loaded.take(content, checksum, &agreed, copy)?;
        // One whose copy was never made can have settings already, which the player may have changed since
        let from = loaded.own(&look.manifest.name).filter(|own| copy && !loaded.has_settings(&own.name));
        let (host, name) = (self.host.host(), look.manifest.name.clone());
        host.put(look.manifest, from);
        if look.before.is_none() {
            turned_on(host, &name)?; // the player has just said that they want it, also when its file says "on: false". An update stays as they have it
        }
        Ok(())
    }

    /// LeafPeek's own plugin runs again in the place of the one from a file, which keeps all it has. It is back when its file is loaded again.
    pub fn go_back(&self, name: &str) -> Result<(), String> {
        self.loaded_to_change()?;
        if self.host.host().go_back(name, "") { Ok(()) } else { Err("No plugin from a file runs in the place of one of LeafPeek's own under this name.".to_owned()) }
    }

    /// The player starts the plugin that is kept under this name, without its file: one that LeafPeek's own runs in the place of, that was stopped, or that would get more than was agreed to. `agreed`, a JSON list: what of `asks`
    /// in `plugins_from_files` the player has seen. Nothing happens to one that is on.
    pub fn start_kept(&self, name: &str, agreed: &Json) -> Result<(), String> {
        let (loaded, host) = (self.loaded_apart()?, self.host.host());
        let agreed: Vec<&str> = agreed.list().unwrap_or_default().iter().filter_map(Json::text).collect();
        let manifest = loaded.take_again(name, &agreed)?;
        if !host.plugin(name).is_some_and(|plugin| !plugin.manifest().own && plugin.on()) {
            host.put(manifest, None);
            turned_on(host, name)?; // also when the player had turned it off
        }
        Ok(())
    }

    /// Takes a plugin from a file away. With `data`, all that it has kept goes too, and then it cannot save any more. LeafPeek's own, if there is one, runs again.
    pub fn remove_plugin(&self, name: &str, data: bool) -> Result<(), String> {
        let (loaded, host) = (self.loaded_to_change()?, self.host.host());
        if !loaded.knows(name) {
            return Err("There is no such plugin from a file.".to_owned());
        }
        if data {
            host.end_at_once(name); // also one that has left its place and still saves
        }
        if host.is_from_a_file(name) {
            match loaded.own(name) {
                Some(own) => host.put(own.clone(), None),
                None => _ = host.take_away(name),
            }
        }
        loaded.remove(name, data)
    }

    /// What is kept of plugins from files (`Loaded::list`), and with it `own`, LeafPeek's own plugins: `[{"name", "title", "on", "replaced", "problem", "starting", "takes"}]`. `replaced`: one from a file has its place.
    pub fn plugins_from_files(&self) -> Result<String, String> {
        let (loaded, host) = (self.loaded()?, self.host.host());
        let now = |name: &str, own: bool| {
            let plugin = host.plugin(name).filter(|plugin| plugin.manifest().own == own)?;
            Some(Now { on: plugin.on(), called: plugin.titles().0, problem: plugin.shown_problem(), starting: plugin.still_starting(), takes: plugin.takes() })
        };
        let own = loaded.all_own().iter().map(|own| {
            let (now, replaced) = (now(&own.name, true).unwrap_or_default(), host.is_from_a_file(&own.name));
            let found = Object::new().with("name", own.name.as_str()).with("title", own.title.as_str()).with("on", now.on).with("replaced", replaced);
            Json::from(found.with("problem", now.problem).with("starting", now.starting).with("takes", now.takes.map(i64::from)))
        });
        let own = own.collect::<Json>();
        let mut list = loaded.list(|name| now(name, false));
        if let Json::Object(list) = &mut list {
            list.set("own", own);
        }
        Ok(list.written())
    }

    /// This reader takes the place of one that broke, whose plugins were ended just now (`Plugins::rest`).
    pub fn rest_plugins(&self) {
        self.host.host().rest_plugins();
    }

    /// Each plugin saves, and nothing goes to the console any more.
    pub fn close(&self) {
        self.host.stop();
        self.logs.silence();
    }

    /// Every file of the folder, for the worker that keeps them in the browser. Follows `folderOf` in `web/library/src/reader/worker.ts`.
    pub fn walk(&self) -> Vec<Found> {
        self.files.walk(&self.folder)
    }

    /// A copy of a file's bytes, by its path below the folder.
    pub fn read_file(&self, path: &str) -> Result<Vec<u8>, String> {
        let path = self.folder.join(path);
        self.files.read(&path).map_err(|error| said(&error, &path))
    }
}

/// Turns a plugin on as the player's own switch does, so that it is kept.
fn turned_on(host: &Host, name: &str) -> Result<(), String> {
    host.send(&Object::new().with("type", "turn").with("plugin", name).with("on", true).into())
}

/// Puts a piece of a file into the folder (`Memory::take`), which then has the folders that the file lies in. The file is there with its last piece. This is no part of `BrowserReader`: what a
/// browser kept must be there before the reader is made, which reads and writes there from its first moment on.
pub fn put_back(files: &Memory, folder: &Path, path: &str, size: usize, at: usize, bytes: &[u8]) -> Result<(), String> {
    let path = folder.join(path);
    let within = path.parent().unwrap_or(folder);
    files.make_folders(within).map_err(|error| said(&error, within))?;
    files.take(&path, size, at, bytes).map_err(|error| said(&error, &path))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A made picture with a status bar and a shop.
    fn pixels() -> Result<Pixels, String> {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../books/showable/games-windows.png");
        engine::png_files::decoded(&std::fs::read(path).map_err(|error| error.to_string())?).ok_or_else(|| "it is no picture".to_owned())
    }

    #[test]
    fn a_page_in_a_browser_reads_5_a_second_at_most() -> Result<(), String> {
        let reader = BrowserReader::new(Within {
            folder: PathBuf::from("/data"),
            files: Arc::new(Memory::new(|| 0.0)),
            room: None,
            loaded: None,
            manifests: Vec::new(),
            makes: Box::new(|_, _| None),
            outside: None,
            console: Arc::new(|_, _| ()),
            showable: Box::new(|_, _| Ok(None)),
            clock: Arc::new(|| 1000.0),
            now: Arc::new(|| Moment { seconds: 1.8e9, offset: 0 }),
            version: "0".to_owned(),
            system: "a test".to_owned(),
            checking: false,
            development: None,
        })?;
        let told = |told: String| Ok::<_, String>(Json::parse(&told)?.get("per_second").and_then(Json::whole));
        assert_eq!(told(reader.step()?)?, Some(2), "until the player chooses");
        for (chosen, reads) in [(20, 5), (-1, 5), (6, 5), (5, 5), (4, 4), (1, 1)] {
            let message = format!(r#"{{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": {chosen}}}"#);
            assert_eq!(reader.send(&message), "null", "{chosen}");
            assert_eq!(told(reader.handle()?)?, Some(reads), "{chosen}");
        }
        Ok(())
    }

    #[test]
    fn nothing_is_shown_when_the_pieces_of_one_panel_cannot_be_told() -> Result<(), String> {
        let pixels = pixels()?;
        let shown = |of: InPlainView| shown_with(&pixels, LetterSet::Windows, of);
        let whole = what_may_be_shown(&pixels, LetterSet::Windows)?.ok_or("nothing was found")?;
        assert!(whole.shown.len() > 10);
        let fault = |context: &Context, panel: &str, place| if panel == "shop" { Some(Err(Fault("no letters"))) } else { plain_view::pieces(context, panel, place) };
        assert_eq!(shown(&fault), Err("the panel shop: no letters".to_owned()));
        assert_eq!(shown(&|_, _, _| None), Err("the panel status_bar: it has no pieces of its own".to_owned()));
        // None in plain view is no fault: what is hidden stays the same
        assert_eq!(shown(&|_, _, _| Some(Ok(Vec::new())))?, Some(Showable { shown: Vec::new(), ..whole }));
        Ok(())
    }
}
