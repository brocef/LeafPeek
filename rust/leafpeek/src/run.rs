//! `leafpeek run`: reads the running game, runs the plugins, and shows them on a web page on this computer; with `--overlay`, also on top of the game.
//! Follows `leafpeek/tools/run.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Duration;

use engine::inputs::LocalCapture;
use files::Files;
use frames::clips::Clips;
use host::collecting::OfEngine;
use host::collecting::tasks::Sort;
use host::core::Host;
use host::joining::{CoreLogs, Reader};
use host::screen::{self, IconPixels, Opens, Screen, Tells};
use host::targets::{Answer, Targets};
use look::Tone;
use overlay::{Ask, Mistake, Overlay, Program};
use picture::Pixels;
use server::item_icons::{Decoded, ItemIcons};
use server::quiet_server::{QuietServer, network_address};
use server::web_page::{WebPage, address, started};
use system::place::Target;
use system::{Event, Shape};
use telling::logs::{Level, Record, shown};
use types::Json;

use crate::arguments::Given;
use crate::around::{Around, Done, Ended, Print};
use crate::collecting::{self, Development};
use crate::controls::Controls;
use crate::desktop::{Desktop, Tell};
use crate::ending::Ending;
use crate::making::{self, LogOpen, Running, Wants};
use crate::over_the_game;
use crate::watching::{Recorder, Watching};
use crate::web_app;

/// Pictures a second until the player chooses. `leafpeek read` and `events` keep to `engine::inputs::RATE`.
const RATE: i64 = 10;
/// The time from one drawing over the game to the next. Nobody reads more than 10 pictures a second unless the player chooses it.
const PACE: Duration = Duration::from_millis(50);
/// The same when the player set no limit.
const NO_LIMIT: Duration = Duration::from_nanos(1_000_000_000 / 30);
/// Seconds between two steps without an overlay, where nothing is drawn.
const STEP: f64 = 0.1;

/// How often the overlay draws, for the pictures a second that are set.
fn pace(rate: Option<i64>) -> Duration {
    if rate.is_some_and(|rate| rate < 0) { NO_LIMIT } else { PACE }
}

/// What the console says of the plugins at the start: those that run, and those that are off.
fn plugins(host: &Host) -> String {
    let view = host.view();
    let all = view.get("plugins").and_then(Json::list).unwrap_or_default();
    let titles = |wanted: bool| {
        let some = all.iter().filter(|plugin| plugin.get("on").and_then(Json::truth) == Some(wanted));
        some.filter_map(|plugin| plugin.get("title").and_then(Json::text)).collect::<Vec<_>>().join(", ")
    };
    let (on, off) = (titles(true), titles(false));
    let off = if off.is_empty() { String::new() } else { format!(" Turned off: {off}.") };
    format!("Running with {}.{off}", if on.is_empty() { "no plugin" } else { &on })
}

/// One step of either loop; whether LeafPeek was asked to stop.
fn step(around: &Around, watching: &mut Watching, controls: &Controls) -> bool {
    watching.step();
    controls.step();
    around.is_asked() || controls.stopping()
}

/// The buttons of the overlay's settings window, where the core runs in this program.
struct Here {
    host: Arc<Host>,
    /// The web page's address.
    page: String,
    files: Arc<dyn Files>,
    home: PathBuf,
    desktop: Desktop,
}

impl Opens for Here {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        !self.page.is_empty()
    }

    fn of(&self, what: &str, owner: &str) -> Result<Answer, String> {
        let shown = |path: &Path| shown(path, Some(&self.home));
        Targets { host: &self.host, page: &self.page, files: &*self.files, shown: &shown }.of(what, owner)
    }

    fn open(&self, target: Target, told: Tells) {
        self.desktop.open(&target, &(Arc::new(move |line: &str| told(line.to_owned())) as Tell));
    }
}

/// What the overlay's loop calls.
struct OverTheGame<'a> {
    around: &'a Around,
    watching: &'a mut Watching,
    host: Arc<Host>,
    controls: Arc<Controls>,
    logs: Arc<CoreLogs>,
    screen: Screen,
}

impl Program for OverTheGame<'_> {
    fn now(&self) -> f64 {
        (self.around.clock)()
    }

    fn ends(&mut self) -> bool {
        step(self.around, self.watching, &self.controls) || self.screen.shut_down()
    }

    fn pace(&self) -> Duration {
        pace(self.host.rate())
    }

    fn shapes(&mut self, ask: &Ask) -> Result<Vec<Shape>, Mistake> {
        self.screen.shapes(&self.host.view_to_draw().into(), &[self.watching.notice()], ask)
    }

    fn act(&mut self, event: Event) {
        self.screen.act(&event);
    }

    fn log(&mut self, text: &str) {
        self.logs.write(&Record::new(Level::Error, "overlay", text));
    }
}

/// An icon as the overlay draws it.
fn pixels(icon: &Decoded) -> Option<Pixels<4>> {
    Pixels::new(icon.height, icon.width, icon.data.as_chunks().0.to_vec())
}

/// Draws on top of the game what the plugins draw, until LeafPeek is to stop.
#[allow(clippy::too_many_arguments)] // each is a part of the program that the drawing needs, and it is called once
fn over_the_game(
    around: &Around,
    mut drawn: Overlay,
    host: &Arc<Host>,
    controls: &Arc<Controls>,
    logs: &Arc<CoreLogs>,
    icons: Arc<ItemIcons>,
    page: String,
    clips: &Arc<Clips>,
    watching: &mut Watching,
) -> Result<(), Ended> {
    let (sends, captures) = (host.clone(), clips.clone());
    let opens = Here { host: host.clone(), page, files: around.shelf.files.clone(), home: around.home.clone(), desktop: making::desktop(around, logs) };
    let drawn_icons: IconPixels = Box::new(move |item| pixels(&*icons.pixels(item)?).map(Arc::new));
    let send = Box::new(move |message: Json| _ = sends.send(&message));
    let with = screen::Around {
        pixels: Some(drawn_icons),
        capture: Some(Box::new(move || captures.capture_from_overlay())),
        ..over_the_game::screen_around(around, logs, send, Box::new(opens))
    };
    let screen = Screen::new(with, over_the_game::settings(around)?);
    let mut program = OverTheGame { around, watching, host: host.clone(), controls: controls.clone(), logs: logs.clone(), screen };
    drawn.run(&mut program).map_err(|error| Ended(files::reason(&error)))
}

/// Prints a save that failed once on the console, where there is no overlay to show it. Gives what is now told.
fn tell((text, tone): (String, Tone), told: String, errors: &Print) -> String {
    if tone != Tone::Bad {
        return String::new();
    }
    if text != told {
        errors.line(format!("LeafPeek: {text}"));
    }
    text
}

/// The overlay's canvas, if one is wanted. Who asked for it by name is told why there is none, and nothing starts; after a double click (`clicked`) LeafPeek runs
/// without one and says so.
fn canvas(wanted: bool, clicked: bool, make: impl FnOnce() -> Result<Overlay, Ended>, out: &Print) -> Result<Option<Overlay>, Ended> {
    match wanted.then(make).transpose() {
        Err(Ended(why)) if clicked => {
            out.line(format!("LeafPeek draws nothing over the game here, and shows everything on its page: {why}."));
            Ok(None)
        }
        found => found,
    }
}

pub fn run(given: &Given, around: &Around, server: QuietServer, clicked: bool) -> Done {
    run_told(given, around, server, clicked, |_, _| ())
}

/// The same. `told` is given the host and the engine before they start, for a developer's command that measures the real run (`cargo dev replay-live`).
pub fn run_told(given: &Given, around: &Around, server: QuietServer, clicked: bool, told: impl FnOnce(&Arc<Host>, &Arc<Reader<Clips>>)) -> Done {
    let (page, port) = (address(server.port()), server.port());
    let logs = making::logs(around);
    let folder = around.data_folder(true)?;
    let platform = (around.platform)().map_err(Ended)?;
    if let Some(why) = around.not_allowed(&platform) {
        return Err(Ended(why));
    }
    let icons = making::icons(around, &logs, folder.join("item-icons"));
    let drawn = canvas(given.is("overlay"), clicked, || over_the_game::over_the_game(&platform), &around.out)?;
    // Without a number of its own, so that the pace comes through `set_rate` alone, which never makes looks faster than 5 a second
    let recorder = Arc::new(Recorder::new(Arc::new(LocalCapture::new(platform, None, around.clock.clone())), &folder, around, &logs));
    let clips = recorder.clips.clone();
    let tasks = collecting::asked(around, &logs);
    let development = tasks.as_deref().map(|tasks| Development::new(tasks, &folder, &clips, around, &logs));
    let collector = development.as_ref().map(|development| development.collector.clone());
    let wants = Wants {
        settings: Some(around.leafpeek.join("settings")),
        plugins: vec![around.leafpeek.join("plugins")],
        input: clips.clone(),
        browser: false,
        local: true,
        showing: true,
        usual_rate: Some(RATE),
        font_set: given.text("font_set").map(str::to_owned),
        learned: None,
        icons: Some(icons.clone()),
        folder,
        development,
        served: None,
    };
    let written = clips.clone();
    let ending = Ending::new(around, move || written.is_writing()); // before the rest, so that it is over last
    let _settings = around.hold_settings()?; // `making::host` holds the data folder, which can be another one
    let (host, reader, _held) = making::host(around, &logs, wants)?;
    recorder.joined(&host, &reader);
    told(&host, &reader);
    if let Some(collector) = &collector {
        collector.read_from(Arc::new(OfEngine { reader: reader.clone(), tools: recorder.tools.clone(), pictures: Sort::Exact }));
    }
    let mut watching = Watching::new(recorder.clone(), reader, given.is("record"), around, &logs);
    let controls = Controls::new("leafpeek run", page.clone(), &host, Some(clips.clone()), &logs, around);
    around.hear_stops(); // before the plugins start, and before Ctrl+C is named: every way of being asked to stop lets them save
    host.start().map_err(Ended)?;
    let how = if drawn.is_some() { "in the settings window (the Settings button at the top of the game)" } else { "on the page's Controls" };
    around.out.line(format!("{} Ctrl+C, or Shut down {how}, stops it.", plugins(&host)));
    let _log = LogOpen(host.clone());
    let running = Running { around, host: host.clone(), controls: controls.clone(), ending: &ending };
    recorder.tidy(); // before the loop, which saves captures and debug pictures
    let peers = server.peers().to_vec();
    let app = web_app::app(around.variable("LEAFPEEK_DEVELOPMENT") == "1");
    let site = WebPage { host: host.clone(), controls: Some(controls.clone()), app };
    let serving = server.start(Arc::new(site)).map_err(|error| Ended(files::reason(&error)))?;
    started(port, &peers, if peers.is_empty() { None } else { network_address() }).iter().for_each(|line| around.out.line(line));
    let done = making::to_its_end(&logs, || match drawn {
        Some(drawn) => over_the_game(around, drawn, &host, &controls, &logs, icons, page, &clips, &mut watching),
        None => {
            let mut told = String::new();
            while !step(around, &mut watching, &controls) {
                told = tell(watching.notice(), told, &around.errors);
                (around.pause)(STEP);
            }
            Ok(())
        }
    });
    drop(running);
    serving.stop();
    watching.finish();
    done.map(|()| 0)
}

#[cfg(test)]
mod tests {
    use std::sync::Mutex;

    use host::core::locked;

    use super::*;

    #[test]
    fn the_overlay_draws_20_times_a_second_and_30_without_a_limit() {
        let per_second = |rate| (1.0 / pace(rate).as_secs_f64()).round();
        assert_eq!([Some(1), Some(4), Some(20), None, Some(-1)].map(per_second), [20.0, 20.0, 20.0, 20.0, 30.0]);
    }

    #[test]
    fn a_failed_save_is_printed_once_until_another_notice_came() {
        let printed = Arc::new(Mutex::new(String::new()));
        let to = printed.clone();
        let errors = Print(Arc::new(move |line| locked(&to).push_str(line)));
        let (bad, info) = (|text: &str| (text.to_owned(), Tone::Bad), |text: &str| (text.to_owned(), Tone::Info));
        let mut told = String::new();
        for notice in [info(""), info("saved capture-1"), bad("could not save X"), bad("could not save X"), bad("could not save Y"), info(""), bad("could not save Y")] {
            told = tell(notice, told, &errors);
        }
        assert_eq!(*locked(&printed), "LeafPeek: could not save X\nLeafPeek: could not save Y\nLeafPeek: could not save Y\n");
    }
}
