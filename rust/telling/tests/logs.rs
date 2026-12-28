//! Which lines reach which log, and what is printed. Follows `tests/test_logs.py`; how a line looks and how the files move is compared with Python in the
//! book `server`.

#![allow(clippy::unwrap_used)]

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use files::{AsWindows, Disk, Files, Memory, Refusal};
use leafpeek_telling::logs::{Around, Core, Failures, Level, Lines, LogFile, Moment, Record, SIZES, shown, without_home};

struct Test {
    files: Arc<dyn Files>,
    printed: Arc<Mutex<Vec<String>>>,
    core: Core,
}

impl Test {
    fn new() -> Self {
        let printed = Arc::new(Mutex::new(Vec::new()));
        let prints = Arc::clone(&printed);
        Self { files: Arc::new(Memory::new(|| 0.0)), printed, core: Core::new(Box::new(move |line| prints.lock().unwrap().push(line.to_string()))) }
    }

    fn log(&self, path: &str) -> Arc<LogFile> {
        let failures = Arc::new(Failures::new(Box::new(|_| ())));
        let around = Around { files: Arc::clone(&self.files), now: Arc::new(|| Moment { seconds: 0.0, offset: 0 }), clock: Arc::new(|| 0.0), failures };
        Arc::new(LogFile::new(around, Path::new(path), SIZES, None, Lines { plain: true, hide: None, home: None }))
    }

    fn lines(&self, path: &str) -> Vec<String> {
        let data = self.files.read(Path::new(path)).unwrap_or_default();
        String::from_utf8(data).unwrap().lines().map(|line| line.rsplit(' ').next().unwrap().to_string()).collect()
    }
}

#[test]
fn a_record_goes_to_each_attached_log_from_information_on_and_warnings_are_printed() {
    let test = Test::new();
    let (one, two) = (test.log("/logs/one.log"), test.log("/logs/two.log"));
    test.core.write(&Record::new(Level::Info, "host", "nowhere"));
    test.core.attach(&one);
    test.core.attach(&two);
    for (level, text) in [(Level::Debug, "debug"), (Level::Info, "info"), (Level::Warning, "warning")] {
        test.core.write(&Record::new(level, "host", text));
    }
    test.core.write(&Record { printed: true, ..Record::new(Level::Error, "host", "printed") });
    test.core.write(&Record { trace: Some("where".to_string()), ..Record::new(Level::Error, "host", "error") });
    test.core.detach(&one);
    test.core.write(&Record::new(Level::Warning, "host", "later"));
    one.write(&Record::new(Level::Warning, "host", "closed"));
    assert_eq!(test.lines("/logs/one.log"), ["info", "warning", "printed", "error", "where"]);
    assert_eq!(test.lines("/logs/two.log"), ["info", "warning", "printed", "error", "where", "later"]);
    assert_eq!(*test.printed.lock().unwrap(), ["warning", "error\nwhere", "later"]);
}

/// A log of 1 kB with two older files, whose clock the test sets.
struct Turning {
    files: Arc<dyn Files>,
    clock: Arc<Mutex<f64>>,
    said: Arc<Mutex<Vec<String>>>,
    path: PathBuf,
    log: LogFile,
}

impl Turning {
    fn new(files: Arc<dyn Files>, folder: &Path) -> Self {
        let (clock, said, path) = (Arc::new(Mutex::new(0.0)), Arc::new(Mutex::new(Vec::new())), folder.join("core.log"));
        let (ticks, says) = (Arc::clone(&clock), Arc::clone(&said));
        let failures = Arc::new(Failures::new(Box::new(move |text| says.lock().unwrap().push(text.to_string()))));
        let around = Around { files: Arc::clone(&files), now: Arc::new(|| Moment { seconds: 0.0, offset: 0 }), clock: Arc::new(move || *ticks.lock().unwrap()), failures };
        let log = LogFile::new(around, &path, (1, 2), None, Lines { plain: true, hide: None, home: None });
        Self { files, clock, said, path, log }
    }

    /// Of these letters each file holds one line, and not two.
    fn long(&self, letter: &str) {
        self.log.write(&Record::plain(letter.repeat(600), false, false));
    }

    fn line(&self, text: &str) {
        self.log.write(&Record::plain(text, false, false));
    }

    /// The first letters of each line in the file with this ending.
    fn there(&self, end: &str) -> Vec<String> {
        let data = self.files.read(&self.path.with_extension(format!("log{end}"))).unwrap_or_default();
        String::from_utf8(data).unwrap().lines().map(|line| line.rsplit(' ').next().unwrap().chars().take(5).collect()).collect()
    }

    fn said(&self) -> usize {
        self.said.lock().unwrap().len()
    }
}

#[test]
fn a_full_log_moves_on_where_no_open_file_can_be_moved() {
    let folder = std::env::temp_dir().join(format!("leafpeek-logs-{}", std::process::id()));
    let on: [(Arc<dyn Files>, &Path); 3] = [(Arc::new(AsWindows::new(|| 0.0)), Path::new("/logs")), (Arc::new(Memory::new(|| 0.0)), Path::new("/logs")), (Arc::new(Disk), &folder)];
    for (files, folder) in on {
        let test = Turning::new(files, folder);
        for letter in ["a", "b", "c", "d"] {
            test.long(letter);
        }
        assert_eq!([test.there(""), test.there(".1"), test.there(".2"), test.there(".3")], [vec!["ddddd"], vec!["ccccc"], vec!["bbbbb"], vec![]], "{:?}", test.files);
        assert_eq!(test.said(), 0);
        test.log.close();
        test.files.remove_all(folder).unwrap(); // where a file were still open, Windows would refuse
    }
}

/// Before, the file was opened for each line, and one that met it held was lost with all of the next minute.
#[test]
fn another_program_that_wants_a_log_for_itself_costs_no_line() {
    let files = AsWindows::new(|| 0.0);
    let test = Turning::new(Arc::new(files.clone()), Path::new("/logs"));
    test.line("one");
    assert!(!files.refuse(&test.path, Some(Refusal::Held)), "Windows refuses the other program");
    test.line("two");
    assert_eq!(test.there(""), ["one", "two"]);
    test.log.close();
    assert!(files.refuse(&test.path, Some(Refusal::Held)), "a closed log is free");
    assert_eq!(test.said(), 0);
}

#[test]
fn a_log_that_failed_is_opened_again_a_minute_later() {
    let files = AsWindows::new(|| 0.0);
    let test = Turning::new(Arc::new(files.clone()), Path::new("/logs"));
    test.line("one");
    files.refuse(&test.path, Some(Refusal::Locked));
    test.line("two");
    assert!(files.refuse(&test.path, Some(Refusal::Held)), "after the failure it is closed");
    assert_eq!(test.said(), 1);
    files.refuse(&test.path, None);
    *test.clock.lock().unwrap() = 59.75;
    test.line("three");
    *test.clock.lock().unwrap() = 60.0;
    test.line("four");
    assert_eq!(test.there(""), ["one", "four"]);
}

/// Python too writes on in the full file, up to twice its size, and tries again after a minute.
#[test]
fn a_log_whose_older_file_is_held_writes_on_in_the_full_one() {
    let files = AsWindows::new(|| 0.0);
    let test = Turning::new(Arc::new(files.clone()), Path::new("/logs"));
    test.long("a");
    test.long("b");
    files.refuse(Path::new("/logs/core.log.1"), Some(Refusal::Held));
    for letter in ["c", "d", "e"] {
        test.long(letter);
    }
    assert_eq!((test.there(""), test.said()), (["bbbbb", "ccccc", "ddddd", "can"].map(String::from).to_vec(), 1), "e is past twice the size");
    files.refuse(Path::new("/logs/core.log.1"), None);
    *test.clock.lock().unwrap() = 60.0;
    test.long("f");
    assert_eq!([test.there(""), test.there(".1").into_iter().take(1).collect(), test.there(".2")], [["fffff"], ["bbbbb"], ["aaaaa"]]);
}

/// The same on the disk of a real Windows: another program is refused, and can read the log meanwhile.
#[test]
#[cfg(windows)]
fn on_windows_no_line_is_lost_to_another_program() {
    use std::os::windows::fs::OpenOptionsExt;

    let folder = std::env::temp_dir().join(format!("leafpeek-log-open-{}", std::process::id()));
    let test = Turning::new(Arc::new(Disk), &folder);
    test.line("one");
    let alone = std::fs::OpenOptions::new().read(true).share_mode(0).open(&test.path).map(drop);
    assert_eq!(alone.unwrap_err().raw_os_error(), Some(32));
    test.line("two");
    assert_eq!((test.there(""), test.said()), (vec!["one".to_string(), "two".to_string()], 0));
    test.log.close();
    std::fs::OpenOptions::new().read(true).share_mode(0).open(&test.path).map(drop).unwrap();
    std::fs::remove_dir_all(folder).unwrap();
}

#[test]
fn no_line_has_the_home_folder_in_it_however_windows_writes_it() {
    let home = Some(Path::new(r"C:\Users\Zoë"));
    let lines = Lines { plain: true, hide: None, home: home.map(Path::to_path_buf) };
    for (text, clean) in [
        (r"at C:\Users\Zoë\a", r"at ~\a"),
        (r"'C:\\Users\\Zoë\\LeafPeekData\\a'", r"'~\\LeafPeekData\\a'"),
        (r#""{\"at\": \"C:\\\\Users\\\\Zoë\\\\a\"}""#, r#""{\"at\": \"~\\\\a\"}""#),
        (r"C:\\\\\\\\Users\\\\\\\\Zoë", "~"),
        ("C:/Users/Zoë/a and file:///C:/Users/Zoë", "~/a and file:///~"),
        (r"c:\users\zoë\a, C:\USERS\ZOË", r"~\a, ~"),
        (r"c:/USERS\\zoë/a", "~/a"),
        (r"\\?\C:\Users\Zoë\a", r"\\?\~\a"),
        // Other folders, and only a part of it
        (r"C:\\Users\\Zoë-two\\a, C:\Users\Zoë2, D:\Users\Zoë", r"C:\\Users\\Zoë-two\\a, C:\Users\Zoë2, D:\Users\Zoë"),
        (r"C:\Users", r"C:\Users"),
        (r"C:UsersZoë", r"C:UsersZoë"),
    ] {
        assert_eq!(without_home(text, home), clean);
        assert!(lines.format(&Record::plain(text, false, false), Moment { seconds: 0.0, offset: 0 }).ends_with(&format!(" {clean}")), "{text}");
    }
    assert_eq!(without_home(r"C:\Users\Zoë\a", Some(Path::new(r"C:\Users\Zoë\"))), r"~\a");
    assert_eq!(shown(Path::new(r"c:\users\zoë\a"), home), r"~\a");
}

#[test]
fn elsewhere_only_the_very_home_folder_is_left_out() {
    let home = Some(Path::new("/home/one"));
    assert_eq!(without_home("/home/one/a, /home/one2, /Home/One", home), "~/a, /home/one2, /Home/One");
    assert_eq!((without_home("/a", None), without_home("/a", Some(Path::new("/")))), ("/a".to_owned(), "/a".to_owned()));
    assert_eq!(
        (shown(Path::new("/home/one/a"), home), shown(Path::new("/mnt/home/one"), home)),
        (format!("~{}a", std::path::MAIN_SEPARATOR), "/mnt/home/one".replace('/', std::path::MAIN_SEPARATOR_STR))
    );
}
