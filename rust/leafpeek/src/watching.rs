//! What `leafpeek run` saves: recordings of some moments, pictures of reading that fails, and the captures that the player asks for. `server::diagnostics` says
//! what is worth it, and `frames::clips` writes the recordings. Follows `build`, `tidy` and `_tell` in `leafpeek/tools/run.py`, and `leafpeek/host/diagnostics.py`.

use std::path::{Path, PathBuf};
use std::sync::{Arc, OnceLock, Weak};
use std::thread::JoinHandle;

use engine::Observation;
use engine::inputs::{FrameInput, Stopped};
use engine::subscriptions::Subscription;
use frames::clips::{Clips, Places};
use frames::keeping::{Keeper, current};
use frames::{Tools, debug};
use host::core::{CORE, Host, as_json};
use host::joining::{CoreLogs, Reader};
use host::settings::core_setting;
use look::Tone;
use server::diagnostics::{EVENTS, Keep, Seen, Watcher, notice};
use telling::logs::{Level, Record};
use types::{Json, ToJson};

use crate::around::Around;
use crate::making;
use crate::recordings;

const PART: &str = "host.diagnostics";

/// Seconds that the end may take to write what is left before the console says so.
const MOMENT: f64 = 2.0;

/// The host's settings, for what is made before the host.
#[derive(Clone, Default)]
struct Settings(Arc<OnceLock<Weak<Host>>>);

impl Settings {
    fn get(&self, name: &str) -> Option<Json> {
        let host = self.0.get()?.upgrade()?;
        host.values(CORE).iter().find(|(own, _)| own == name).map(|(_, value)| as_json(value))
    }

    /// Any value but `false` is yes, also none.
    fn is_on(&self, name: &str) -> bool {
        self.get(name) != Some(Json::Bool(false))
    }

    /// How many of something are kept: a number that the setting has, or its default.
    fn kept(&self, name: &str) -> usize {
        let default = core_setting(name).and_then(|setting| as_json(&setting.default).whole()).and_then(|number| usize::try_from(number).ok());
        current(self.get(name).as_ref(), default.unwrap_or(1))
    }
}

/// The pictures of the game with the last seconds of them, of which recordings are made.
pub struct Recorder {
    pub clips: Arc<Clips>,
    pub tools: Tools,
    keeper: Arc<Keeper>,
    settings: Settings,
    /// The data folder.
    folder: PathBuf,
}

impl Recorder {
    pub fn new(source: Arc<dyn FrameInput>, folder: &Path, around: &Around, logs: &Arc<CoreLogs>) -> Self {
        let (settings, files) = (Settings::default(), around.shelf.files.clone());
        let tools = recordings::tools(around, making::log_of(logs, "frames.clips"));
        let keeper = Arc::new(Keeper::new(files, making::log_of(logs, "frames.keeping")));
        let (recordings, asked) = (folder.join("recordings"), settings.clone());
        let places = Places {
            recordings: Arc::new(move || recordings.clone()),
            kept: Arc::new(move || asked.kept("screenshots_kept")),
            keeper: keeper.clone(),
            home: Some(around.home.clone()),
        };
        Self { clips: Arc::new(Clips::new(source, tools.clone(), places)), tools, keeper, settings, folder: folder.to_path_buf() }
    }

    /// The host that now reads these pictures. What is recorded by itself holds nothing from before play.
    pub fn joined(&self, host: &Arc<Host>, reader: &Arc<Reader<Clips>>) {
        _ = self.settings.0.set(Arc::downgrade(host));
        let reader = Arc::downgrade(reader); // the engine holds the pictures, not the other way round
        self.clips.set_in_play(Arc::new(move |time| reader.upgrade().is_some_and(|reader| reader.engine.state().now().in_play(time))));
    }

    /// Applies the limits to what already is in the data folder. After the host's start, so that what is deleted reaches the core's log.
    pub fn tidy(&self) {
        self.keeper.at_start(&self.folder, self.settings.kept("screenshots_kept"), self.settings.kept("debug_pictures_kept"));
    }
}

/// Steps with the program's loop, and saves what is saved by itself.
pub struct Watching {
    recorder: Arc<Recorder>,
    reader: Arc<Reader<Clips>>,
    events: Arc<Subscription>,
    watcher: Watcher,
    logs: Arc<CoreLogs>,
    clock: host::given::Clock,
    /// The threads that write debug pictures.
    writing: Vec<JoinHandle<()>>,
}

impl Watching {
    /// `record`: everything is recorded.
    pub fn new(recorder: Arc<Recorder>, reader: Arc<Reader<Clips>>, record: bool, around: &Around, logs: &Arc<CoreLogs>) -> Self {
        let events = reader.engine.subscribe(EVENTS);
        Self { recorder, reader, events, watcher: Watcher::new(record), logs: logs.clone(), clock: around.clock.clone(), writing: Vec::new() }
    }

    pub fn step(&mut self) {
        let (now, events, shown) = ((self.clock)(), self.events.poll(), self.reader.engine.state().now());
        let (looked, settings, clips) = (&shown.looked, &self.recorder.settings, &self.recorder.clips);
        let areas: Vec<(&str, &str)> = looked.areas.iter().map(|(name, area)| (*name, area.reason)).collect();
        let unread = shown.values.0.iter().find(|(name, value)| *name == "gain_unread" && value.visible).map(|(_, value)| value.value.to_json());
        let lines: Vec<String> = unread.as_ref().and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(str::to_owned).collect();
        let pictured = clips.latest().is_some_and(|seen| seen.picture().is_some());
        let keeps = self.watcher.step(&Seen {
            now,
            events: &events,
            areas: &areas,
            gain_unread: &lines,
            in_play: pictured && looked.played && !looked.before_play,
            picture: clips.latest_in_play().is_some(),
            messages: looked.area("gain_lines").is_some(),
            debug_pictures: settings.is_on("debug_pictures"),
            record_moments: settings.is_on("record_moments"),
            recording: !clips.saving().is_empty() || !clips.failed().is_empty(),
        });
        for keep in keeps {
            match &keep {
                Keep::Recording { what, all } => self.recorder.clips.save(what, *all),
                Keep::Picture { messages, .. } => {
                    let area = looked.area("gain_lines").filter(|_| *messages).cloned();
                    self.picture(keep, area);
                }
            }
        }
    }

    /// Writes a debug picture on a thread of its own, since that takes longer than the overlay may wait, and then keeps at most as many as the player wants.
    fn picture(&mut self, keep: Keep, area: Option<types::ReadArea>) {
        self.writing.retain(|thread| !thread.is_finished());
        let Some(seen) = self.recorder.clips.latest_in_play() else { return };
        let (recorder, logs) = (self.recorder.clone(), self.logs.clone());
        let write = move || write(&recorder, &seen, &keep, area.as_ref(), &logs);
        match std::thread::Builder::new().name("leafpeek debug picture".to_owned()).spawn(write) {
            Ok(thread) => self.writing.push(thread),
            Err(error) => self.logs.write(&Record::new(Level::Error, PART, format!("a debug picture could not be saved: {}", files::reason(&error)))),
        }
    }

    /// What there is to say of what is saved; empty when nothing is.
    pub fn notice(&self) -> (String, Tone) {
        let clips = &self.recorder.clips;
        let (text, at) = clips.captured();
        let (text, tone) = notice((&text, (self.clock)() - at), &clips.saving(), &clips.failed());
        (text, if tone == "bad" { Tone::Bad } else { Tone::Info })
    }

    /// Waits until everything is written, however long it takes: the program's end would cut it off. When it takes longer than a moment, the console says so,
    /// and Ctrl+C then ends LeafPeek at once, by the system's own way: a disk that hangs can hold up LeafPeek's own code anywhere.
    pub fn finish(self, around: &Around) {
        let written = Arc::new(Stopped::default());
        let (waits, stops, errors) = (written.clone(), around.stops.clone(), around.errors.clone());
        let says = move || {
            // A closed window of Windows ends the program soon anyway, and nobody would read it
            if !waits.wait(MOMENT) && !stops.soon() {
                _ = stops.leave();
                errors.line("LeafPeek is still writing recordings to the disk, and ends when that is done. Ctrl+C ends it now and cuts them off.");
            }
        };
        let telling = std::thread::Builder::new().name("leafpeek end".to_owned()).spawn(says); // without a thread it ends the same, and says nothing
        self.recorder.clips.wait_until_written();
        for thread in self.writing {
            _ = thread.join();
        }
        written.set();
        if let Ok(telling) = telling {
            _ = telling.join();
        }
    }
}

fn write(recorder: &Recorder, seen: &Observation, keep: &Keep, area: Option<&types::ReadArea>, logs: &Arc<CoreLogs>) {
    let (Keep::Picture { failed, .. }, Some(picture)) = (keep, seen.picture()) else { return };
    let folder = recorder.folder.join("debug");
    let says = |level, line: String| logs.write(&Record::new(level, PART, line));
    match debug::save(&recorder.tools, picture, area, failed, &folder) {
        Ok(path) => {
            says(Level::Info, keep.line(&path.file_name().unwrap_or_default().to_string_lossy()));
            let just = path.file_stem().unwrap_or_default().to_string_lossy();
            if let Err(why) = recorder.keeper.debug_pictures(&folder, recorder.settings.kept("debug_pictures_kept"), Some(&just)) {
                says(Level::Error, format!("the debug picture limit could not be applied: {why}"));
            }
        }
        Err(why) => says(Level::Error, format!("a debug picture could not be saved: {why}")),
    }
}
