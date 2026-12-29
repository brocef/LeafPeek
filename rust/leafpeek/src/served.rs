//! `leafpeek host-process`: one player's host, driven through standard input and output (docs/displays.md). The messages are in `host::process`; here are the
//! program's own part, its host, and what a player may not see of this computer. Follows `_run` in `leafpeek/host/process.py`.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use engine::asking::Asking;
use engine::inputs::{MOST_WAITING, PushInput};
use host::core::Hidden;
use host::data_folder::from_home;
use host::process::{Process, With};
use overlay::hide::{Computer, Hide, LONGEST};
use telling::logs::Hiding;

use crate::arguments::Given;
use crate::around::{Around, Done, Ended};
use crate::making::{self, Wants, python};

/// What only this command asks of its host.
pub struct Served {
    pub checking: bool,
    pub asking: Option<Arc<Asking>>,
    pub log_file_kb: Option<i64>,
    pub log_files_kept: Option<i64>,
    pub hide: Hidden,
}

struct Hides(Arc<Hide>);

impl Hiding for Hides {
    fn start(&self, text: &str, theirs: bool, longest: usize, cut: bool) -> (String, bool) {
        self.0.start(text, theirs, longest, cut)
    }

    fn whole(&self, text: &str, longest: usize) -> String {
        self.0.hide(text, false, longest)
    }
}

/// Why the local time cannot be told. Asked for now and each of the next 12 months, since a time zone (`TZ`) can be wrong in summer only: a zone a day or more
/// from UTC, with which Python writes no line of a log.
fn time_zone_problem(around: &Around) -> Option<String> {
    let now = (around.now)().seconds;
    let wrong = (0..13).map(|month| (around.ahead)((now + f64::from(month) * 30.5 * 86400.0) as i64)).any(|ahead| ahead.is_none_or(|ahead| ahead.abs() >= 86400));
    wrong.then(|| "the time zone cannot be used (it is a day or more from UTC); set TZ to a name such as Asia/Tokyo".to_owned())
}

/// The whole path as text. A path that is no text could not be hidden from the player, so LeafPeek does not start with it.
fn text(path: &Path) -> Result<String, Ended> {
    path.to_str().map(str::to_owned).ok_or_else(|| Ended(format!("host-process: the name of the folder {} is not valid UTF-8", path.display())))
}

fn hide(folder: &Path, plugins: &[PathBuf], around: &Around) -> Result<Hide, Ended> {
    let plugins: Vec<String> = plugins.iter().map(|place| text(place)).collect::<Result<_, _>>()?;
    let computer = Computer { package: text(around.program.parent().unwrap_or(&around.program))?, program: vec![text(&python(around))?], home: Some(text(&around.home)?) };
    let resolve = |place: &str| Path::new(place).canonicalize().ok().and_then(|found| found.to_str().map(str::to_owned));
    Hide::for_host(&text(folder)?, &plugins, &computer, &resolve).map_err(|unknown| Ended(unknown.to_string()))
}

pub fn run(given: &Given, around: &Around) -> Done {
    if let Some(problem) = time_zone_problem(around) {
        around.errors.line(format!("host-process: {problem}")); // before anything is made in the player's folder
        return Ok(2);
    }
    let whole = |name: &str| std::path::absolute(from_home(name, &around.home)).map_err(|error| Ended(files::reason(&error)));
    let folder = whole(given.text("folder").unwrap_or_default())?;
    let plugins: Vec<PathBuf> = given.texts("plugins").unwrap_or_default().into_iter().map(whole).collect::<Result<_, _>>()?;
    let hide = Arc::new(hide(&folder, &plugins, around)?);
    let logs = making::logs_hiding(around, Some(Arc::new(Hides(hide.clone()))));
    let frames = Arc::new(PushInput::new(around.clock.clone(), MOST_WAITING, None));
    let asking = given.is("less").then(|| Arc::new(Asking::default()));
    let legend = hide.legend();
    let size = |name| given.whole(name).and_then(|size| i64::try_from(size).ok()); // the words were checked against the settings' limits
    let served = Served {
        checking: given.is("checking"),
        asking: asking.clone(),
        log_file_kb: size("log_file_kb"),
        log_files_kept: size("log_files_kept"),
        hide: Hidden { clean: Arc::new(move |text, theirs| hide.hide(text, theirs, LONGEST)), legend },
    };
    let wants = Wants {
        folder,
        settings: None,
        plugins,
        input: frames.clone(),
        browser: given.is("browser"),
        local: false,
        showing: false,
        usual_rate: None,
        font_set: None,
        learned: None,
        icons: None,
        development: None,
        served: Some(served),
    };
    let (host, _, _held) = making::host(around, &logs, wants)?;
    let with = With { host: host.clone(), frames, asking, files: around.shelf.files.clone(), clock: around.clock.clone(), log: logs };
    let process = Process::new(with, (around.messages)());
    around.hear_stops(); // like closing the input: the plugins get their time to save
    host.start().map_err(Ended)?;
    let code = process.run((around.input)(), around.asked);
    host.stop_all_but_the_log(&|| around.stops.soon());
    host.close_log();
    around.ignore_stops(); // nothing is left to save
    Ok(code)
}
