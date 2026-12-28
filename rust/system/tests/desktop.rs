//! Opening a place for the player. Nothing is ever opened: made-up programs stand in for the real ones. The tests of `tests/test_desktop.py`, written again,
//! but for the commands of each system, which are in its own package.

use std::error::Error;
use std::fs::File;
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Arc, Condvar, Mutex, PoisonError};
use std::time::Duration;

use leafpeek_system as system;
use system::desktop::{Desktop, Target, WAIT};
use system::{Child, CommandLine, OpenError, Opener, Output, Place, Processes, Program, Started};

type Done = Result<(), Box<dyn Error>>;

const LIMIT: Duration = Duration::from_secs(10);

/// A made-up program: it printed `output`, and ends with `code`, or when `gate` is opened.
struct Process {
    output: Mutex<Option<File>>,
    code: i32,
    gate: Option<Arc<Gate>>,
}

/// Opened by a test. Tells when somebody gave up waiting for it.
#[derive(Default)]
struct Gate {
    open: Mutex<bool>,
    changed: Condvar,
}

impl Gate {
    fn open(&self) {
        *self.open.lock().unwrap_or_else(PoisonError::into_inner) = true;
        self.changed.notify_all();
    }

    fn wait(&self, time: Duration) -> bool {
        let open = self.open.lock().unwrap_or_else(PoisonError::into_inner);
        *self.changed.wait_timeout_while(open, time, |open| !*open).unwrap_or_else(PoisonError::into_inner).0
    }
}

impl Child for Process {
    fn id(&self) -> u32 {
        1
    }
    fn take_input(&self) -> Option<File> {
        None
    }
    fn take_output(&self) -> Option<File> {
        self.output.lock().unwrap_or_else(PoisonError::into_inner).take()
    }
    fn take_errors(&self) -> Option<File> {
        None
    }
    fn returncode(&self) -> Option<i32> {
        None
    }
    fn running(&self) -> bool {
        false
    }
    fn wait(&self, timeout: Duration) -> io::Result<Option<i32>> {
        Ok(self.gate.as_ref().is_none_or(|gate| gate.wait(timeout)).then_some(self.code))
    }
    fn end_all(&self) -> io::Result<bool> {
        Err(io::Error::other("the player's program was ended"))
    }
    fn ask_to_stop(&self) -> io::Result<()> {
        Err(io::Error::other("the player's program was asked to stop"))
    }
}

/// Keeps what would have been started, and gives the made-up program.
struct Starter {
    asked: Mutex<Vec<Program>>,
    printed: &'static str,
    code: i32,
    gate: Option<Arc<Gate>>,
    refuses: bool,
}

impl Processes for Starter {
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>> {
        self.asked.lock().unwrap_or_else(PoisonError::into_inner).push(program);
        if self.refuses {
            return Err(io::Error::from_raw_os_error(2)); // no such file, on every system
        }
        let (reader, mut writer) = io::pipe()?;
        writer.write_all(self.printed.as_bytes())?;
        #[cfg(unix)]
        let output = std::os::fd::OwnedFd::from(reader).into();
        #[cfg(windows)]
        let output = std::os::windows::io::OwnedHandle::from(reader).into();
        Ok(Box::new(Process { output: Mutex::new(Some(output)), code: self.code, gate: self.gate.clone() }))
    }
}

/// How the made-up system opens a place.
#[derive(Clone, Copy)]
enum Way {
    /// With a program whose exit code counts, or does not.
    Program(bool),
    ByItself,
    Fails,
}

struct Opens(Way);

impl Opener for Opens {
    fn open(&self, place: Place, at: &str, start: &mut dyn FnMut(CommandLine) -> Result<Box<dyn Child>, OpenError>) -> Result<Option<Started>, OpenError> {
        match self.0 {
            Way::Program(checked) => Ok(Some(Started { process: start(CommandLine::words(["opener", place.word(), at]))?, checked })),
            Way::ByItself => Ok(None),
            Way::Fails => Err(OpenError::System(io::Error::other("Access is denied"))),
        }
    }
}

struct Bench {
    desktop: Desktop,
    starter: Arc<Starter>,
    report: system::desktop::Tell,
    said: Receiver<String>,
    warned: Receiver<String>,
}

fn tell() -> (system::desktop::Tell, Receiver<String>) {
    let (sender, receiver) = mpsc::channel();
    let sender = Mutex::new(sender);
    let tell = move |text: &str| {
        let _ = sender.lock().unwrap_or_else(PoisonError::into_inner).send(text.to_owned());
    };
    (Arc::new(tell), receiver)
}

impl Bench {
    fn new(way: Way, printed: &'static str, code: i32) -> Self {
        Self::with(way, Starter { asked: Mutex::default(), printed, code, gate: None, refuses: false })
    }

    fn with(way: Way, starter: Starter) -> Self {
        let (starter, (report, said), (warn, warned)) = (Arc::new(starter), tell(), tell());
        let desktop = Desktop { opener: Some(Arc::new(Opens(way))), processes: starter.clone(), home: Some("/home/of the player".into()), wait: WAIT, warn };
        Self { desktop, starter, report, said, warned }
    }

    fn open(&self, target: &Target) {
        self.desktop.open(target, &self.report);
    }

    /// Everything that is said from now until nobody can say anything more: all waiting threads have ended by then.
    fn all_said(self) -> Vec<String> {
        drop((self.desktop, self.report));
        self.said.iter().collect()
    }

    fn started(&self) -> Vec<CommandLine> {
        self.starter.asked.lock().unwrap_or_else(PoisonError::into_inner).iter().map(|program| program.command.clone()).collect()
    }
}

/// A folder of the test's own, taken away at its end.
struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> io::Result<Self> {
        let folder = std::env::temp_dir().join(format!("leafpeek-desktop-{}-{name}", std::process::id()));
        std::fs::create_dir_all(&folder)?;
        Ok(Self(folder))
    }

    fn at(&self, name: &str) -> String {
        self.0.join(name).to_string_lossy().into_owned()
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn web() -> Target {
    Target::new(Place::Web, "https://example.com/a?b=c")
}

#[test]
fn a_program_is_started_for_the_player_with_its_output_kept_apart() -> Done {
    let folder = Folder::new("started")?;
    std::fs::write(folder.at("it's $HOME and more"), "")?;
    let bench = Bench::new(Way::Program(true), "", 0);
    let file = folder.at("it's $HOME and more");
    for target in [Target::new(Place::Show, &file), Target::new(Place::Edit, &file), Target::new(Place::Folder, folder.at("")), web()] {
        bench.open(&target);
    }
    let words = |place: &str, at: &str| CommandLine::words(["opener", place, at]);
    assert_eq!(bench.started(), [words("show", &file), words("edit", &file), words("folder", &folder.at("")), words("web", &web().at)]);
    for program in bench.starter.asked.lock().unwrap_or_else(PoisonError::into_inner).iter() {
        assert!(program.detached && !program.stoppable && program.folder.is_none() && program.environment.is_none());
        assert!(matches!((&program.input, &program.output, &program.errors), (system::Input::Nothing, Output::Pipe, Output::WithOutput)));
    }
    assert!(bench.all_said().is_empty());
    Ok(())
}

#[test]
fn a_program_that_fails_is_told_by_its_first_line_or_its_code() {
    let said = |checked, printed, code| {
        let bench = Bench::new(Way::Program(checked), printed, code);
        bench.open(&web());
        bench.all_said()
    };
    assert_eq!(said(true, "\n \u{1c} The file /x does not exist. \u{85}more\n", 1), ["The file /x does not exist."]);
    assert_eq!(said(true, " \n", 3), ["open stopped with code 3"]);
    assert_eq!(said(true, "fine", 0), [""; 0]);
    assert_eq!(said(false, "Explorer always gives 1", 1), [""; 0]);
}

#[test]
fn what_is_told_is_logged_as_a_warning_too() -> Done {
    let bench = Bench::new(Way::Program(true), "wrong", 1);
    bench.open(&web());
    assert_eq!(bench.warned.recv_timeout(LIMIT)?, "could not open a place: wrong");
    assert_eq!(bench.said.recv_timeout(LIMIT)?, "wrong");
    Ok(())
}

#[test]
fn what_does_not_exist_is_told_and_nothing_is_started() -> Done {
    let folder = Folder::new("missing")?;
    std::fs::write(folder.at("file"), "")?;
    let bench = Bench::new(Way::Program(true), "", 0);
    let gone = Target::new(Place::Show, folder.at("gone.log"));
    bench.open(&gone);
    bench.open(&Target { missing: "LeafPeek writes it soon".to_owned(), ..gone.clone() });
    bench.open(&Target::new(Place::Folder, folder.at("file"))); // a file is no folder
    bench.open(&Target::new(Place::Edit, folder.at(""))); // nor the other way
    assert!(bench.started().is_empty());
    let expected = [
        format!("{} does not exist", gone.at),
        "LeafPeek writes it soon".to_owned(),
        format!("{} does not exist", folder.at("file")),
        format!("{} does not exist", shown(&folder.at(""))),
    ];
    assert_eq!(bench.all_said(), expected);
    Ok(())
}

/// With the separators of the system.
fn shown(path: &str) -> String {
    Path::new(path).components().collect::<PathBuf>().to_string_lossy().into_owned()
}

#[test]
fn a_folder_of_leafpeek_s_own_is_made_first() -> Done {
    let folder = Folder::new("made")?;
    std::fs::write(folder.at("file"), "")?;
    let bench = Bench::new(Way::Program(true), "", 0);
    let (new, impossible) = (folder.at("data/recordings"), folder.at("file/recordings"));
    bench.open(&Target { make: true, ..Target::new(Place::Folder, &new) });
    bench.open(&Target { make: true, ..Target::new(Place::Folder, &new) }); // it exists now, which is fine
    assert!(Path::new(&new).is_dir());
    assert_eq!(bench.started().len(), 2);
    bench.open(&Target { make: true, ..Target::new(Place::Folder, &impossible) });
    let said = bench.all_said();
    assert!(said.len() == 1 && said.iter().all(|text| text.starts_with(&format!("{} could not be made: ", shown(&impossible))) && !text.contains("os error")), "{said:?}");
    Ok(())
}

#[test]
fn a_path_in_the_home_folder_is_told_with_a_tilde() {
    let said = |home: &str, at: &str| {
        let mut bench = Bench::new(Way::Program(true), "", 0);
        bench.desktop.home = Some(home.into());
        bench.open(&Target::new(Place::Edit, at));
        bench.all_said().concat().replace('\\', "/")
    };
    assert_eq!(said("/no/home", "/no/home/settings//core.yaml"), "~/settings/core.yaml does not exist");
    assert_eq!(said("/no/home/", "/no/home"), "~ does not exist");
    // Windows takes a home folder in any of these spellings, and an address in LEAFPEEK_DATA can have another one than Windows itself
    for at in [r"c:\users\zoë\a", r"C:\USERS\ZOË\a", "C:/Users/Zoë/a", r"C:\\Users\\Zoë\\a"] {
        assert_eq!(said(r"C:\Users\Zoë", at).replace("//", "/"), "~/a does not exist", "{at}");
    }
    assert_eq!(said(r"C:\Users\Zoë", r"C:\Users\Zoë2\a"), "C:/Users/Zoë2/a does not exist");
    assert_eq!(said("/no/home", "/no/homes/x"), "/no/homes/x does not exist");
    assert_eq!(said("/no/home", ""), ". does not exist");
}

#[test]
fn a_program_that_does_not_end_holds_nobody_up_and_nothing_is_said() {
    let gate = Arc::<Gate>::default();
    let starter = Starter { asked: Mutex::default(), printed: "still here", code: 1, gate: Some(gate.clone()), refuses: false };
    let bench = Bench::with(Way::Program(true), starter);
    bench.open(&web()); // comes back although the program runs
    gate.open();
    assert_eq!(bench.all_said(), ["still here"]);

    let starter = Starter { asked: Mutex::default(), printed: "", code: 1, gate: Some(Arc::default()), refuses: false };
    let mut bench = Bench::with(Way::Program(true), starter);
    bench.desktop.wait = Duration::from_millis(20);
    bench.open(&web());
    assert!(bench.all_said().is_empty()); // the wait was given up without a word
}

#[test]
fn a_program_that_cannot_be_started_is_told_apart_from_a_place_that_cannot_be_opened() {
    let starter = Starter { asked: Mutex::default(), printed: "", code: 0, gate: None, refuses: true };
    let bench = Bench::with(Way::Program(true), starter);
    bench.open(&web());
    let said = bench.all_said();
    assert!(said.len() == 1 && said.iter().all(|text| text.starts_with("opener could not be started: ") && !text.contains("os error")), "{said:?}");
    let bench = Bench::new(Way::Fails, "", 0);
    bench.open(&web());
    assert_eq!(bench.all_said(), ["https://example.com/a?b=c could not be opened: Access is denied"]);
}

#[test]
fn nothing_is_waited_for_when_the_system_opened_the_place_and_other_systems_say_so() {
    let bench = Bench::new(Way::ByItself, "", 0);
    bench.open(&web());
    assert!(bench.started().is_empty() && bench.all_said().is_empty());
    let mut bench = Bench::new(Way::ByItself, "", 0);
    bench.desktop.opener = None;
    bench.open(&web());
    assert_eq!(bench.all_said(), ["Opening files is not supported on this system yet."]);
}
