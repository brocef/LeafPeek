//! One run of a plugin's program. Follows `_Process`.
//!
//! Reading and writing have their own threads, so a plugin that does neither holds up nobody. Its standard error is read by a thread of its own too, line by
//! line, into its log, even when the log cannot be written. What it writes is read as it arrives, and checked on a thread of its own.

use std::collections::VecDeque;
use std::ffi::OsString;
use std::fs::File;
use std::io::{BufRead, BufReader, Read, Write};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use files::{Files, said};
use system::{Child, CommandLine, Input, Output, Processes, Program};
use types::protocol::{Hello, send};
use types::{Json, Object};

use super::flag::Flag;
use super::{Intake, LONGEST, Manifest, PART, Run, Start, Starts, VERSION, locked};
use crate::core::as_json;
use crate::given::{Clock, Level, Log, PluginLog, say};

/// Seconds for which a plugin may read nothing.
const STUCK: f64 = 10.0;
/// Bytes of one line of a plugin's standard error that are kept; the rest of a longer line is read and dropped.
const LINE_BYTES: usize = 8_000;
/// Seconds for which a run that was ended is waited for, before LeafPeek goes on without it.
const ENDED_WAIT: f64 = 5.0;

/// The words that start a plugin.
pub type OwnCommand = Arc<dyn Fn(&Manifest) -> Option<Vec<OsString>> + Send + Sync>;

/// Starts each plugin as a program of its own.
pub struct Programs {
    pub processes: Arc<dyn Processes>,
    pub files: Arc<dyn Files>,
    /// The environment that they get, LeafPeek's own.
    pub environment: Vec<(OsString, OsString)>,
    /// How a plugin that comes with LeafPeek is started, which is this same program with another command. None for any other, whose plugin.yaml says it.
    pub own: OwnCommand,
}

impl Starts for Programs {
    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let manifest = start.manifest;
        self.files.make_folders(start.data_folder).map_err(|error| said(&error, start.data_folder))?;
        let own = (self.own)(manifest);
        let folder = if own.is_some() { None } else { Some(manifest.folder.clone()) };
        let command = CommandLine::words(own.unwrap_or_else(|| manifest.command.iter().map(OsString::from).collect()));
        let program = command.program();
        // A Python plugin writes UTF-8 on Windows too
        let mut environment = self.environment.clone();
        environment.retain(|(name, _)| name != "PYTHONUTF8");
        environment.push(("PYTHONUTF8".into(), "1".into()));
        // In a group of its own, so that Ctrl+C reaches only the host, which then says goodbye, and every program it starts ends with it
        let (input, output, errors) = (Input::Pipe, Output::Pipe, Output::Pipe);
        let asked = Program { folder: folder.clone(), environment: Some(environment), input, output, errors, ..Program::new(command) };
        let child = self.processes.start(asked).map_err(|error| {
            let missing = folder.filter(|folder| !self.files.is_folder(folder)); // the system does not say which of the two is not there
            said(&error, missing.as_deref().unwrap_or(Path::new(&program)))
        })?;
        let run = Arc::new(Running {
            name: manifest.name.clone(),
            intake: Intake::new(manifest, start.on_collect, start.hide, start.core_log.clone(), start.clock.clone()),
            child,
            to_write: Mutex::default(),
            writing_since: Mutex::new(None),
            log: Mutex::new(start.log),
            output_ended: Flag::default(),
            unended: Mutex::new(false),
            core_log: start.core_log,
            clock: start.clock,
        });
        (start.started)();
        let settings: Object = start.settings.iter().map(|(name, value)| (name.as_str(), as_json(value))).collect();
        let (tasks_folder, pictures_from) = match start.tasks_folder {
            Some(folder) => (Some(folder.to_string_lossy().into_owned()), start.pictures_from.filter(|from| from == "mac" || from == "windows")),
            None => (None, None),
        };
        let data_folder = start.data_folder.to_string_lossy().into_owned();
        run.send(&send::hello(&Hello { leafpeek: Some(VERSION.to_string()), data_folder, settings, tasks_folder, pictures_from }));
        // The program is already running, and nothing else holds it yet: if a thread cannot be started, it is ended here, with every program that it started
        run.start_threads().map_err(|error| {
            run.end(0.0);
            format!("can't start new thread: {error}")
        })?;
        Ok(run)
    }
}

struct Running {
    name: String,
    intake: Intake,
    child: Box<dyn Child>,
    to_write: Mutex<ToWrite>,
    /// When the message that is just being written was begun.
    writing_since: Mutex<Option<f64>>,
    /// None once the run is silenced, and where there is no log.
    log: Mutex<Option<Arc<dyn PluginLog>>>,
    /// Its standard error has closed: everything it wrote is in its log.
    output_ended: Flag,
    /// Ended, and still running `ENDED_WAIT` seconds later.
    unended: Mutex<bool>,
    core_log: Log,
    clock: Clock,
}

#[derive(Default)]
struct ToWrite {
    waiting: VecDeque<Vec<u8>>,
    /// The newest state, which waits behind everything else.
    state: Option<Arc<Vec<u8>>>,
}

/// As `file.readline(longest)`: a line with its end, cut at this many bytes; nothing at the end of the file.
fn read_line(from: &mut impl BufRead, longest: usize) -> std::io::Result<Vec<u8>> {
    let mut line = Vec::new();
    from.by_ref().take(longest as u64).read_until(b'\n', &mut line)?;
    Ok(line)
}

/// Whether the line was cut: it is as long as a line may be, and has no end.
fn is_cut(line: &[u8], longest: usize) -> bool {
    line.len() == longest && !line.ends_with(b"\n")
}

/// Reads and drops the rest of a line that was cut. How many bytes that were.
fn drop_rest(from: &mut impl BufRead, longest: usize) -> std::io::Result<usize> {
    let mut dropped = 0;
    loop {
        let rest = read_line(from, longest)?;
        dropped += rest.len();
        if rest.is_empty() || rest.ends_with(b"\n") {
            return Ok(dropped);
        }
    }
}

impl Running {
    fn start_threads(self: &Arc<Self>) -> std::io::Result<()> {
        let (input, output, errors) = (self.child.take_input(), self.child.take_output(), self.child.take_errors());
        let start = |work: Box<dyn FnOnce(&Self) + Send>| {
            let run = self.clone();
            thread::Builder::new().name(format!("leafpeek plugin {}", self.name)).spawn(move || work(&run)).map(drop)
        };
        start(Box::new(|run| run.write(input)))?;
        start(Box::new(|run| {
            if let Some(output) = output {
                let _ = run.read(BufReader::with_capacity(65_536, output)); // a pipe that breaks is one that has ended
            }
            run.intake.change(|shared| shared.reading_done = true);
        }))?;
        start(Box::new(|run| run.intake.check()))?;
        start(Box::new(|run| {
            if let Some(errors) = errors {
                let _ = run.read_errors(BufReader::new(errors));
            }
            run.output_ended.set();
        }))
    }

    /// `_write`: the messages in their order, then the newest state. Its goodbye is still written once the run is ending, and then its input is closed.
    fn write(&self, input: Option<File>) {
        let Some(mut input) = input else { return };
        loop {
            // The queue is looked at with the lock of `intake` held, under which every change is told, so none is missed
            let message = {
                let shared = self.intake.wait_until(|shared| {
                    let queue = locked(&self.to_write);
                    shared.ending || queue.state.is_some() || !queue.waiting.is_empty()
                });
                let mut queue = locked(&self.to_write);
                match queue.waiting.pop_front() {
                    Some(message) => Arc::new(message),
                    None if shared.ending => return,
                    None => queue.state.take().unwrap_or_default(),
                }
            };
            *locked(&self.writing_since) = Some((self.clock)());
            if input.write_all(&message).is_err() {
                return; // it has ended. `writing_since` stays, as in Python; whether it runs is asked too
            }
            *locked(&self.writing_since) = None;
        }
    }

    /// `_read`: each line as it arrives, within the limits of the last renewal; past them it waits for the next, and the plugin on its full pipe. Once the run is
    /// ending, what it still writes is read and dropped, so that it can read its goodbye.
    fn read(&self, mut output: impl BufRead) -> std::io::Result<()> {
        loop {
            drop(self.intake.wait_until(|shared| shared.ending || shared.room()));
            let line = read_line(&mut output, LONGEST)?;
            if line.is_empty() {
                return Ok(());
            }
            if self.intake.shared().ending {
                continue;
            }
            // Reading the rest of a line that is too long is work like any other, so that a plugin writing a huge line each step stays within its share
            let (mut spent, mut dropped) = (0.0, 0);
            if is_cut(&line, LONGEST) {
                let start = (self.clock)();
                dropped = drop_rest(&mut output, LONGEST)?;
                spent = (self.clock)() - start;
            }
            self.intake.read_long_line(&line, spent, dropped);
        }
    }

    /// `_read_errors`: each line of its standard error into its log. Bytes that are not UTF-8 become replacement marks. It reads on whatever happens, so the plugin
    /// never waits. Once the run is silenced it writes nothing more, and goes on reading until the pipe closes.
    fn read_errors(&self, mut errors: impl BufRead) -> std::io::Result<()> {
        loop {
            let line = read_line(&mut errors, LINE_BYTES)?;
            if line.is_empty() {
                return Ok(());
            }
            let cut = is_cut(&line, LINE_BYTES);
            let rest = if cut { drop_rest(&mut errors, LINE_BYTES).map(drop) } else { Ok(()) };
            let text = String::from_utf8_lossy(&line);
            if let Some(log) = locked(&self.log).as_ref() {
                log.line(&format!("| {}", text.trim_end_matches(['\r', '\n'])), true, cut);
            }
            rest?;
        }
    }

    fn warn(&self, text: &str) {
        say(&self.core_log, Level::Warning, PART, format!("the plugin {} {text}", self.name));
    }
}

impl Run for Running {
    fn intake(&self) -> &Intake {
        &self.intake
    }

    /// Asked without collecting its exit code, so that `end` can still end its group.
    fn running(&self) -> bool {
        self.child.running()
    }

    fn stuck(&self) -> bool {
        locked(&self.writing_since).is_some_and(|since| (self.clock)() - since > STUCK)
    }

    fn waiting(&self) -> usize {
        locked(&self.to_write).waiting.len()
    }

    fn send(&self, message: &Json) {
        let mut line = message.written().into_bytes();
        line.push(b'\n');
        self.intake.change(|_| locked(&self.to_write).waiting.push_back(line));
    }

    fn send_state(&self, line: &Arc<Vec<u8>>) {
        self.intake.change(|_| locked(&self.to_write).state = Some(line.clone()));
    }

    fn stepped(&self, now: f64) {
        self.intake.stepped(now);
    }

    /// What it writes is still read, so no program waits on a full pipe.
    fn silence(&self) {
        *locked(&self.log) = None;
    }

    fn output_ended(&self, longest: f64) -> bool {
        self.output_ended.wait(longest)
    }

    fn how_it_ended(&self) -> String {
        match self.child.returncode() {
            None if *locked(&self.unended) => format!("could not be ended: still running {ENDED_WAIT} seconds after it was ended"),
            None => "stopped with exit code None".to_string(),
            Some(code) if code < 0 => format!("ended by signal {}", code.unsigned_abs()),
            Some(code) => format!("stopped with exit code {code}"),
        }
    }

    fn ask_to_end(&self) {
        self.send(&send::goodbye());
        self.intake.change(|shared| shared.ending = true);
    }

    /// Every run, however it ends (turned off, crashed, hung, too slow, shut down, failing to finish starting), ends here: its writer is woken so that it closes the
    /// program's standard input and ends; once the program has ended, or been ended, every program still in its group is ended, before its exit code is collected, for
    /// at most `ENDED_WAIT` seconds: a program the system could not end is left, with a warning, and the host goes on.
    fn end(&self, until: f64) -> bool {
        self.intake.change(|shared| shared.ending = true); // a goodbye already waiting is still written first
        while self.running() {
            let left = until - (self.clock)();
            if left <= 0.0 {
                break;
            }
            thread::sleep(Duration::from_secs_f64(left.min(0.02)));
        }
        let forced = self.running();
        if !self.child.end_all().unwrap_or(false) {
            self.warn("had already been collected by something else, or the system refused to end its programs, so the programs it started may not have been ended");
        }
        let ended = matches!(self.child.wait(Duration::from_secs_f64(ENDED_WAIT)), Ok(Some(_)));
        if !ended && !std::mem::replace(&mut *locked(&self.unended), true) {
            self.warn(&format!("could not be ended: it was still running {ENDED_WAIT} seconds after it was ended; LeafPeek goes on without it"));
        }
        let dropped = self.intake.shared().dropped;
        if dropped > 0 {
            let text = format!("the plugin {} wrote {dropped} drawings that a newer one replaced before they were checked", self.name);
            say(&self.core_log, Level::Debug, PART, text);
        }
        forced
    }

    fn aside(&self, work: Box<dyn FnOnce() + Send>, name: String) -> Option<JoinHandle<()>> {
        thread::Builder::new().name(name).spawn(work).ok()
    }
}
