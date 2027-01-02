//! One run of a plugin's program. Follows `_Process`.
//!
//! Reading and writing have their own threads, so a plugin that does neither holds up nobody. Its standard error is read by a thread of its own too, line by
//! line, into its log, even when the log cannot be written. What it writes is read as it arrives, and checked on a thread of its own.

use std::collections::VecDeque;
use std::ffi::OsString;
use std::io::{BufRead, BufReader, Read, Write};
use std::path::Path;
use std::sync::{Arc, Mutex};
use std::thread::{self, JoinHandle};
use std::time::Duration;

use files::{Files, said};
use system::{Child, CommandLine, Input, Output, Processes, Program};
use types::Json;
use types::protocol::send;

use super::flag::Flag;
use super::{Intake, LONGEST, Manifest, PART, Run, Start, Starts, locked, threads, write_whole};
use crate::given::{Clock, Level, Log, PluginLog, say};

/// Seconds for which a plugin may read nothing.
const STUCK: f64 = 10.0;
/// Bytes of one line of a plugin's standard error that are kept; the rest of a longer line is read and dropped.
const LINE_BYTES: usize = 8_000;
/// Seconds for which a run that was ended is waited for, before LeafPeek goes on without it.
const ENDED_WAIT: f64 = 5.0;

/// The words that start a plugin. The error says why it cannot be started.
pub type OwnCommand = Arc<dyn Fn(&Manifest) -> Result<Option<Vec<OsString>>, String> + Send + Sync>;

/// Why a plugin may not run here (`Starts::barred`).
pub type Barred = Arc<dyn Fn(&Manifest) -> Option<String> + Send + Sync>;

/// Whether that is known by now (`Starts::ready`).
pub type Ready = Arc<dyn Fn(&Manifest) -> bool + Send + Sync>;

/// Starts each plugin as a program of its own.
pub struct Programs {
    pub processes: Arc<dyn Processes>,
    pub files: Arc<dyn Files>,
    /// The environment that they get, LeafPeek's own.
    pub environment: Vec<(OsString, OsString)>,
    /// How LeafPeek itself starts a plugin: one that comes with it, which is this same program with another command, and one that is a file in JavaScript. None for
    /// any other, whose plugin.yaml says it.
    pub own: OwnCommand,
    pub barred: Barred,
    pub ready: Ready,
}

impl Starts for Programs {
    fn barred(&self, manifest: &Manifest) -> Option<String> {
        (self.barred)(manifest)
    }

    fn ready(&self, manifest: &Manifest) -> bool {
        (self.ready)(manifest)
    }

    fn start(&self, start: Start) -> Result<Arc<dyn Run>, String> {
        let manifest = start.manifest;
        self.files.make_folders(start.data_folder).map_err(|error| said(&error, start.data_folder))?;
        let own = (self.own)(manifest)?;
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
        let hello = start.hello();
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
        run.send(&hello);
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
    /// The newest state, which waits behind everything else. For a plugin that asked for every picture, the newest look.
    state: Option<Arc<Vec<u8>>>,
    /// For such a plugin alone: what is shown since that look, which waits behind it.
    showing: Option<Arc<Vec<u8>>>,
}

impl ToWrite {
    fn is_empty(&self) -> bool {
        self.waiting.is_empty() && self.state.is_none() && self.showing.is_none()
    }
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

/// Reads and drops the rest of a line that was cut.
fn drop_rest(from: &mut impl BufRead, longest: usize) -> std::io::Result<()> {
    loop {
        let rest = read_line(from, longest)?;
        if rest.is_empty() || rest.ends_with(b"\n") {
            return Ok(());
        }
    }
}

/// `_read`: each line as it arrives, within the limits of the last renewal; past them it waits for the next, and the plugin on its full pipe. Once the run is
/// ending, what it still writes is read and dropped, so that it can read its goodbye.
fn read(intake: &Intake, clock: &Clock, mut output: impl BufRead) -> std::io::Result<()> {
    loop {
        drop(intake.wait_until(|shared| shared.ending || shared.room()));
        let line = read_line(&mut output, LONGEST)?;
        if line.is_empty() {
            return Ok(());
        }
        if intake.shared().ending {
            continue;
        }
        intake.read_line(&line);
        // Reading the rest of a line that is too long is work like any other, piece by piece, so that also one that never ends stays within its share
        let mut goes_on = is_cut(&line, LONGEST);
        while goes_on {
            drop(intake.wait_until(|shared| shared.ending || shared.room()));
            let start = clock();
            let rest = read_line(&mut output, LONGEST)?;
            goes_on = is_cut(&rest, LONGEST);
            intake.dropped_rest(clock() - start, rest.len());
        }
    }
}

impl Running {
    fn start_threads(self: &Arc<Self>) -> std::io::Result<()> {
        let (input, output, errors) = (self.child.take_input(), self.child.take_output(), self.child.take_errors());
        let start = |work: Box<dyn FnOnce(&Self) + Send>| {
            let run = self.clone();
            threads::started(Box::new(move || work(&run)), format!("leafpeek plugin {}", self.name)).map(drop).map_err(|(error, _)| error)
        };
        start(Box::new(|run| run.write(input)))?;
        start(Box::new(|run| {
            if let Some(output) = output {
                let _ = read(&run.intake, &run.clock, BufReader::with_capacity(65_536, output)); // a pipe that breaks is one that has ended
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

    /// `_write`: the messages in their order, then the newest state, then what is shown since. Its goodbye is still written once the run is ending, and then its input is closed.
    fn write(&self, input: Option<impl Write>) {
        let Some(mut input) = input else { return };
        loop {
            // The queue is looked at with the lock of `intake` held, under which every change is told, so none is missed
            let message = {
                let shared = self.intake.wait_until(|shared| shared.ending || !locked(&self.to_write).is_empty());
                let mut queue = locked(&self.to_write);
                match queue.waiting.pop_front() {
                    Some(message) => Arc::new(message),
                    None if shared.ending => return,
                    None => queue.state.take().or_else(|| queue.showing.take()).unwrap_or_default(),
                }
            };
            *locked(&self.writing_since) = Some((self.clock)());
            if write_whole(&mut input, &message).is_err() {
                return; // it has ended. `writing_since` stays, as in Python; whether it runs is asked too
            }
            *locked(&self.writing_since) = None;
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
            let rest = if cut { drop_rest(&mut errors, LINE_BYTES) } else { Ok(()) };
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

    fn send_look(&self, look: &Arc<Vec<u8>>, showing: Option<&Arc<Vec<u8>>>) {
        self.intake.change(|_| {
            let mut queue = locked(&self.to_write);
            (queue.state, queue.showing) = (Some(look.clone()), showing.cloned());
        });
    }

    fn send_showing(&self, line: &Arc<Vec<u8>>) {
        self.intake.change(|_| locked(&self.to_write).showing = Some(line.clone()));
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
        threads::aside(work, name)
    }
}

#[cfg(test)]
mod tests_of_writing {
    use std::fs::File;

    use super::super::writing::taking::Takes;
    use super::*;
    use crate::given::{CoreLog, Line};

    struct Quiet;

    impl CoreLog for Quiet {
        fn take(&self, _: Line) {}
    }

    /// No program at all: only what is written for it is looked at.
    struct Nobody;

    impl Child for Nobody {
        fn id(&self) -> u32 {
            0
        }
        fn take_input(&self) -> Option<File> {
            None
        }
        fn take_output(&self) -> Option<File> {
            None
        }
        fn take_errors(&self) -> Option<File> {
            None
        }
        fn returncode(&self) -> Option<i32> {
            None
        }
        fn running(&self) -> bool {
            true
        }
        fn wait(&self, _: Duration) -> std::io::Result<Option<i32>> {
            Ok(None)
        }
        fn end_all(&self) -> std::io::Result<bool> {
            Ok(true)
        }
        fn ask_to_stop(&self) -> std::io::Result<()> {
            Ok(())
        }
    }

    #[test]
    fn a_plugin_gets_its_messages_whole_through_a_pipe_that_takes_nothing_now_and_then() {
        let (log, clock): (Log, Clock) = (Arc::new(Quiet), Arc::new(|| 0.0));
        let manifest = Manifest::of(b"title: One\ncommand: [x]", Path::new("one"), Path::new("python"), &log);
        assert!(manifest.is_ok());
        let Ok(manifest) = manifest else { return };
        let run = Running {
            name: "one".to_owned(),
            intake: Intake::new(&manifest, Arc::new(|_| ()), None, log.clone(), clock.clone()),
            child: Box::new(Nobody),
            to_write: Mutex::default(),
            writing_since: Mutex::new(None),
            log: Mutex::new(None),
            output_ended: Flag::default(),
            unended: Mutex::new(false),
            core_log: log,
            clock,
        };
        let (first, second) = (send::click("the first"), send::click("the second"));
        run.send(&first);
        run.send(&second);
        run.intake.change(|shared| shared.ending = true); // what waits is still written, and then `write` comes back

        let mut input = Takes { nothing: 2, ..Takes::default() };
        run.write(Some(&mut input));

        assert_eq!(String::from_utf8_lossy(&input.came), format!("{}\n{}\n", first.written(), second.written()));
        assert!(locked(&run.writing_since).is_none(), "it does not count as one that reads nothing");
    }
}

#[cfg(all(test, unix))]
mod tests {
    use std::fs::File;
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicU64, Ordering};
    use std::sync::mpsc::{Sender, channel};

    use super::super::VERSION;
    use super::*;
    use crate::given::{CoreLog, Line};
    use crate::settings::Value;

    /// Seconds after which a test fails: nothing here takes a tenth of it.
    const PATIENCE: f64 = 20.0;

    #[derive(Default)]
    struct Told(Mutex<Vec<String>>);

    impl CoreLog for Told {
        fn take(&self, line: Line) {
            locked(&self.0).push(line.text);
        }
    }

    impl PluginLog for Told {
        fn line(&self, text: &str, _theirs: bool, cut: bool) {
            locked(&self.0).push(if cut { format!("{} cut at {}", text.get(..5).unwrap_or(text), text.len()) } else { text.to_string() });
        }
        fn path(&self) -> PathBuf {
            PathBuf::new()
        }
        fn close(&self) {}
    }

    struct Tried {
        folder: PathBuf,
        log: Arc<Told>,
        core: Arc<Told>,
        run: Result<Arc<dyn Run>, String>,
    }

    impl Drop for Tried {
        fn drop(&mut self) {
            if let Ok(run) = &self.run {
                run.end(0.0);
            }
            let _ = std::fs::remove_dir_all(&self.folder);
        }
    }

    impl Tried {
        /// A run of these words, in a folder of its own. `clock` is what it takes for the time.
        fn new(command: &[&str], clock: Clock) -> Self {
            Self::with(Arc::new(mac_dev::posix::PosixProcesses), command, clock)
        }

        fn with(processes: Arc<dyn Processes>, command: &[&str], clock: Clock) -> Self {
            static NUMBER: AtomicU64 = AtomicU64::new(0);
            let folder = std::env::temp_dir().join(format!("leafpeek-host-{}-{}", std::process::id(), NUMBER.fetch_add(1, Ordering::Relaxed)));
            let (log, core) = (Arc::new(Told::default()), Arc::new(Told::default()));
            let core_log: Log = core.clone();
            let _ = std::fs::create_dir_all(folder.join("one"));
            let mut manifest = Manifest::of(b"title: One\ncommand: [x]", &folder.join("one"), Path::new("python"), &core_log).ok();
            if let Some(manifest) = &mut manifest {
                manifest.command = command.iter().map(|&word| word.to_string()).collect();
            }
            let programs = Programs {
                processes,
                files: Arc::new(files::Disk),
                environment: std::env::vars_os().collect(),
                own: Arc::new(|_| Ok(None)),
                barred: Arc::new(|_| None),
                ready: Arc::new(|_| true),
            };
            let data = folder.join("data").join("one");
            let run = manifest.ok_or("no manifest".to_string()).and_then(|manifest| {
                programs.start(Start {
                    manifest: &manifest,
                    data_folder: &data,
                    settings: vec![("rows".to_string(), Value::Whole(7.into()))],
                    log: Some(log.clone()),
                    started: &|| log.line("started", false, false),
                    tasks_folder: None,
                    on_collect: Arc::new(|_| ()),
                    pictures_from: Some("mac".to_string()),
                    development: false,
                    hide: None,
                    was_anew: false,
                    core_log,
                    clock,
                })
            });
            Self { folder, log, core, run }
        }

        /// A shell that runs this script.
        fn script(script: &str) -> Self {
            Self::new(&["/bin/sh", "-c", script], real())
        }

        fn run(&self) -> &Arc<dyn Run> {
            match &self.run {
                Ok(run) => run,
                Err(why) => unreachable!("{why}"),
            }
        }

        /// What the plugin wrote on standard error, once that is closed.
        fn log(&self) -> Vec<String> {
            assert!(self.run().output_ended(PATIENCE));
            locked(&self.log.0).clone()
        }

        /// Steps until its last drawing, or refusal, is this one.
        fn shows(&self, data: &str) {
            let begun = std::time::Instant::now();
            let mut now = 0.0;
            while self.run().intake().drawing().data != Json::from(data) && !self.run().intake().refused().contains(data) {
                assert!(begun.elapsed().as_secs_f64() < PATIENCE, "never {data}: {:?}", self.run().intake().refused());
                now += 100.0;
                self.run().stepped(now);
                thread::yield_now();
            }
        }
    }

    /// Starts programs of which it is told, once nobody holds them any more, whether they still ran.
    struct Watched(Mutex<Sender<bool>>);

    struct Program(Box<dyn Child>, Sender<bool>);

    impl Drop for Program {
        fn drop(&mut self) {
            let _ = self.1.send(self.0.running());
            let _ = self.0.end_all();
        }
    }

    impl Child for Program {
        fn id(&self) -> u32 {
            self.0.id()
        }
        fn take_input(&self) -> Option<File> {
            self.0.take_input()
        }
        fn take_output(&self) -> Option<File> {
            self.0.take_output()
        }
        fn take_errors(&self) -> Option<File> {
            self.0.take_errors()
        }
        fn returncode(&self) -> Option<i32> {
            self.0.returncode()
        }
        fn running(&self) -> bool {
            self.0.running()
        }
        fn wait(&self, timeout: Duration) -> std::io::Result<Option<i32>> {
            self.0.wait(timeout)
        }
        fn end_all(&self) -> std::io::Result<bool> {
            self.0.end_all()
        }
        fn ask_to_stop(&self) -> std::io::Result<()> {
            self.0.ask_to_stop()
        }
    }

    impl Processes for Watched {
        fn start(&self, program: system::Program) -> std::io::Result<Box<dyn Child>> {
            let child = mac_dev::posix::PosixProcesses.start(program)?;
            Ok(Box::new(Program(child, locked(&self.0).clone())))
        }
    }

    /// It ends neither when its input closes nor when it is asked to.
    const STAYS: [&str; 3] = ["/bin/sh", "-c", "trap '' TERM HUP; while :; do sleep 1000; done"];

    fn real() -> Clock {
        let begun = std::time::Instant::now();
        Arc::new(move || begun.elapsed().as_secs_f64())
    }

    const DRAW: &str = r#"draw() { echo "{\"type\": \"draw\", \"shapes\": [], \"panel\": [], \"data\": \"$1\"}"; }; "#;

    #[test]
    fn a_plugin_is_greeted_draws_is_told_goodbye_and_ends_by_itself() {
        let tried = Tried::script(&format!("{DRAW} read hello; echo \"$hello\" >&2; draw first; read bye; echo \"$bye $PYTHONUTF8 ${{PWD##*/}}\" >&2; exit 3"));
        tried.shows("first");
        assert!(tried.run().running() && !tried.run().stuck());
        tried.run().ask_to_end();
        assert!(!tried.run().end(PATIENCE));
        assert_eq!(tried.run().how_it_ended(), "stopped with exit code 3");
        let folder = tried.folder.join("data").join("one");
        let hello = format!(r#"| {{"type": "hello", "protocol": 1, "leafpeek": "{VERSION}", "data_folder": "{}", "settings": {{"rows": 7}}}}"#, folder.display());
        assert_eq!(tried.log(), ["started".to_string(), hello, r#"| {"type": "goodbye"} 1 one"#.to_string()]);
        assert!(folder.is_dir());
    }

    #[test]
    fn a_program_that_does_not_end_is_ended_with_what_it_started() {
        let tried = Tried::script(&format!("{DRAW} trap '' TERM; sleep 1000 & draw $!; while :; do sleep 1000; done"));
        let begun = std::time::Instant::now();
        let child = loop {
            tried.run().stepped(begun.elapsed().as_secs_f64() * 1000.0);
            if let Json::Text(child) = &tried.run().intake().drawing().data {
                break child.clone();
            }
            assert!(begun.elapsed().as_secs_f64() < PATIENCE);
            thread::yield_now();
        };
        assert!(tried.run().end(0.0));
        assert_eq!(tried.run().how_it_ended(), "ended by signal 9");
        // Its child held its output open, so that this ends only once the child is gone too
        assert!(tried.run().output_ended(PATIENCE), "{child} still runs");
        assert!(locked(&tried.core.0).is_empty(), "{:?}", locked(&tried.core.0));
    }

    #[test]
    fn a_program_whose_threads_cannot_start_is_not_left_running() {
        for started in 0..4 {
            let (tell, told) = channel();
            threads::refusing::after(Some(started));
            let tried = Tried::with(Arc::new(Watched(Mutex::new(tell))), &STAYS, real());
            threads::refusing::after(None);
            assert!(tried.run.as_ref().err().is_some_and(|why| why.starts_with("can't start new thread: ")), "{started}");
            assert_eq!(told.recv_timeout(Duration::from_secs_f64(PATIENCE)), Ok(false), "with {started} threads it still ran");
        }
    }

    #[test]
    fn work_for_a_run_is_done_at_once_when_no_thread_can_start() {
        let tried = Tried::new(&STAYS, real());
        let run = tried.run().clone();
        threads::refusing::after(Some(0));
        let thread = tried.run().aside(Box::new(move || assert!(run.end(0.0))), "end".to_owned());
        threads::refusing::after(None);
        assert!(thread.is_none() && !tried.run().running());
    }

    /// Each look at the clock takes a second here, so each piece of the line costs one. After each step one piece is read.
    #[test]
    fn a_line_that_never_ends_is_told_at_once_and_counts_as_work_while_it_is_read() {
        let now = Arc::new(AtomicU64::new(0));
        let clock = now.clone();
        let tried = Tried::new(
            &["/bin/sh", "-c", "head -c 2500000 /dev/zero | tr '\\0' a; read hello; read more; read bye"],
            Arc::new(move || clock.fetch_add(1, Ordering::SeqCst) as f64),
        );
        let read = |step: f64| {
            tried.run().stepped(step);
            let begun = std::time::Instant::now();
            while tried.run().intake().shared().room() {
                assert!(begun.elapsed().as_secs_f64() < PATIENCE, "nothing more was read");
                thread::yield_now();
            }
        };
        read(100.0);
        assert!(tried.run().intake().refused().contains("too long"), "{}", tried.run().intake().refused());
        read(200.0);
        assert_eq!(tried.run().intake().shared().spent(), 1.0);
        tried.run().stepped(204.9);
        assert!(!tried.run().intake().shared().room(), "a second is more than a fifth of 4.9");
        tried.run().stepped(205.0);
        assert!(tried.run().intake().shared().room());
    }

    /// One line of so many bytes, which notes how often it is read while the plugin's share is used up.
    struct OneLine<'a> {
        intake: &'a Intake,
        left: usize,
        greedy: usize,
    }

    impl Read for OneLine<'_> {
        fn read(&mut self, _: &mut [u8]) -> std::io::Result<usize> {
            Err(std::io::ErrorKind::Unsupported.into()) // a line is read by `fill_buf`
        }
    }

    impl BufRead for OneLine<'_> {
        fn fill_buf(&mut self) -> std::io::Result<&[u8]> {
            static LETTERS: [u8; 50_000] = [b'a'; 50_000];
            self.greedy += usize::from(self.left > 0 && !self.intake.shared().room());
            Ok(LETTERS.get(..self.left.min(LETTERS.len())).unwrap_or_default())
        }
        fn consume(&mut self, amount: usize) {
            self.left -= amount;
        }
    }

    #[test]
    fn each_piece_of_a_long_line_waits_until_the_plugin_may_be_read_again() -> Result<(), &'static str> {
        let log: Log = Arc::new(Told::default());
        let manifest = Manifest::of(b"title: One\ncommand: [x]", Path::new("/one"), Path::new("python"), &log).map_err(|(kind, _)| kind)?;
        let clock: Clock = Arc::new(|| 0.0);
        let intake = Intake::new(&manifest, Arc::new(|_| ()), None, log, clock.clone());
        let mut line = OneLine { intake: &intake, left: 20 * LONGEST, greedy: 0 };
        let begun = std::time::Instant::now();
        thread::scope(|scope| {
            let reading = scope.spawn(|| read(&intake, &clock, &mut line));
            let mut now = 0.0;
            while !reading.is_finished() && begun.elapsed().as_secs_f64() < PATIENCE {
                if !intake.shared().room() {
                    now += 1.0;
                    intake.stepped(now);
                }
                thread::yield_now();
            }
            intake.change(|shared| shared.ending = true);
        });
        assert_eq!((line.left, line.greedy), (0, 0));
        Ok(())
    }

    #[test]
    fn a_long_line_on_standard_error_is_cut_and_a_silenced_run_says_nothing_more() {
        let tried = Tried::script(
            "head -c 8000 /dev/zero | tr '\\0' a >&2; echo >&2; head -c 20000 /dev/zero | tr '\\0' b >&2; echo >&2; printf 'x\\377y\\r\\n' >&2; echo {; read hello; read more; echo late >&2",
        );
        tried.shows("not readable");
        while tried.log.0.lock().map_or(0, |told| told.len()) < 4 {
            thread::yield_now();
        }
        tried.run().silence();
        tried.run().ask_to_end();
        assert!(!tried.run().end(PATIENCE));
        assert_eq!(tried.log(), ["started", "| aaa cut at 8002", "| bbb cut at 8002", "| x\u{fffd}y"]);
    }

    #[test]
    fn a_line_that_is_too_long_is_refused_and_the_next_one_is_read() {
        let tried = Tried::script(&format!("{DRAW} read hello; head -c 3500000 /dev/zero | tr '\\0' a; echo; read go; draw after; read bye"));
        tried.shows("too long");
        tried.run().send(&send::click("go"));
        tried.shows("after");
        assert_eq!(tried.run().intake().refused(), "");
        assert_eq!(locked(&tried.core.0).len(), 1);
    }

    #[test]
    fn of_a_flood_of_drawings_the_newest_is_shown() {
        let tried = Tried::script(&format!("{DRAW} read hello; n=0; while [ $n -lt 3000 ]; do n=$((n+1)); draw $n; done; read bye"));
        tried.shows("3000");
        tried.run().ask_to_end();
        assert!(!tried.run().end(PATIENCE));
        assert!(locked(&tried.core.0).iter().any(|line| line.contains("that a newer one replaced")));
    }

    #[test]
    fn a_drawing_that_was_written_just_before_the_end_is_still_checked() {
        let tried = Tried::script(&format!("{DRAW} draw last"));
        tried.run().stepped(1.0);
        assert!(tried.run().output_ended(PATIENCE));
        tried.shows("last");
    }

    #[test]
    fn a_plugin_that_reads_nothing_hangs_after_ten_seconds() {
        let now = Arc::new(Mutex::new(0.0));
        let clock = now.clone();
        let tried = Tried::new(&["/bin/sh", "-c", "while :; do sleep 1000; done"], Arc::new(move || *locked(&clock)));
        let long = "x".repeat(2_000_000); // more than any pipe holds
        tried.run().send(&send::click(&long));
        tried.run().send(&send::click(&long));
        let begun = std::time::Instant::now();
        while tried.run().waiting() > 1 {
            assert!(begun.elapsed().as_secs_f64() < PATIENCE);
            thread::yield_now();
        }
        assert!(!tried.run().stuck());
        *locked(&now) = 10.0;
        assert!(!tried.run().stuck());
        *locked(&now) = 10.5;
        while !tried.run().stuck() {
            assert!(begun.elapsed().as_secs_f64() < PATIENCE);
            thread::yield_now();
        }
    }

    /// The first so many lines that come to a program which reads nothing while `sends` is done.
    fn came(count: usize, sends: impl Fn(&dyn Run)) -> Vec<String> {
        // More than a pipe holds, so that all that follows waits here until the click is read
        let tried = Tried::script("read hello; while [ ! -e ../go ]; do :; done; read click; while read line; do echo \"$line\" >&2; done");
        tried.run().send(&send::click(&"x".repeat(200_000)));
        let begun = std::time::Instant::now();
        while tried.run().waiting() > 0 {
            assert!(begun.elapsed().as_secs_f64() < PATIENCE);
            thread::yield_now();
        }
        sends(&**tried.run());
        assert!(std::fs::write(tried.folder.join("go"), "").is_ok());
        let theirs = || -> Vec<String> { locked(&tried.log.0).iter().filter_map(|line| line.strip_prefix("| ")).map(str::to_owned).collect() };
        while theirs().len() < count {
            assert!(begun.elapsed().as_secs_f64() < PATIENCE, "only {:?}", theirs());
            thread::yield_now();
        }
        tried.run().ask_to_end();
        assert!(!tried.run().end(PATIENCE));
        assert_eq!(tried.log().last().map(String::as_str), Some(r#"| {"type": "goodbye"}"#));
        theirs().into_iter().filter(|line| !line.contains("goodbye")).collect()
    }

    fn line(text: &str) -> Arc<Vec<u8>> {
        Arc::new(format!("{text}\n").into_bytes())
    }

    #[test]
    fn a_slow_plugin_loses_no_look_to_what_is_shown_later() {
        let found = came(2, |run| {
            run.send_look(&line("look 1"), Some(&line("shown 1")));
            run.send_showing(&line("shown 2"));
            run.send_showing(&line("shown 3"));
        });
        assert_eq!(found, ["look 1", "shown 3"]);
    }

    #[test]
    fn a_newer_look_takes_the_place_of_one_that_waits_and_of_what_was_to_follow_it() {
        let found = came(2, |run| {
            run.send_look(&line("look 1"), Some(&line("shown 1")));
            run.send_look(&line("look 2"), None);
            run.send(&Json::from("an event")); // what must not be lost goes first, as before a state
        });
        assert_eq!(found, [r#""an event""#, "look 2"]);
        let found = came(2, |run| {
            run.send_look(&line("look 1"), None);
            run.send_look(&line("look 2"), Some(&line("shown 2")));
        });
        assert_eq!(found, ["look 2", "shown 2"]);
    }

    /// As it was before there was anything else to send.
    #[test]
    fn of_the_states_that_wait_a_plugin_gets_the_newest_behind_all_else() {
        let found = came(2, |run| {
            run.send_state(&line("state 1"));
            run.send_state(&line("state 2"));
            run.send(&Json::from("an event"));
            run.send_state(&line("state 3"));
        });
        assert_eq!(found, [r#""an event""#, "state 3"]);
    }

    #[test]
    fn a_program_that_is_not_there_is_named() {
        let tried = Tried::new(&["/no/such/program"], real());
        assert_eq!(tried.run.as_ref().err().map(String::as_str), Some("[Errno 2] No such file or directory: '/no/such/program'"));
        assert!(locked(&tried.log.0).is_empty());
    }
}
