//! Which lines reach which log, and what is printed. Follows `tests/test_logs.py`; how a line looks and how the files move is compared with Python in the
//! book `server`.

#![allow(clippy::unwrap_used)]

use std::path::Path;
use std::sync::{Arc, Mutex};

use files::{Files, Memory};
use leafpeek_telling::logs::{Around, Core, Failures, Level, Lines, LogFile, Moment, Record, SIZES};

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
