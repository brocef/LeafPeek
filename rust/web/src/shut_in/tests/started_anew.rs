//! A plugin whose database took much memory says so, and LeafPeek starts it anew, once. Here stand LeafPeek's own list of plugins and the real channels, and the test plays the plugin and what happens in the game.
#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::sync::MutexGuard;

use super::databases::{DB, all, database, path, piece};
use super::*;
use host::plugins::{Events, Given, News, Plugins, Running};

const LINE: &str = "started anew, to give back memory after a large change or question";

/// One subscription to what happens. Like the engine's it keeps what nobody has asked for yet, and gets nothing more once it was ended.
#[derive(Default)]
struct Subscribed(Mutex<(Vec<i64>, bool)>);

impl Events for Subscribed {
    fn poll(&self) -> Vec<News> {
        let event = |number| News { kind: "died".to_owned(), message: Object::new().with("kind", "died").with("number", number).into() };
        std::mem::take(&mut locked(&self.0).0).into_iter().map(event).collect()
    }
    fn end(&self) {
        locked(&self.0).1 = true;
    }
}

struct Here {
    shut_in: Arc<ShutIn>,
    plugins: Plugins,
    files: Arc<Memory>,
    subscribed: Arc<Mutex<Vec<Arc<Subscribed>>>>,
    time: Arc<Mutex<f64>>,
    log: Arc<Lines>,
}

/// A plugin with a database that has begun on channel 1, which comes with LeafPeek or not.
fn begun(own: bool) -> Here {
    let here = starting(own);
    here.says(READY);
    here
}

fn starting(own: bool) -> Here {
    let (time, log, subscribed) = (Arc::new(Mutex::new(100.0)), Arc::new(Lines::default()), Arc::<Mutex<Vec<Arc<Subscribed>>>>::default());
    let source = Memory::new(|| 0.0);
    source.make_folders(Path::new("/files")).unwrap();
    source.write(Path::new("/files/0.js"), file("one", "database: true\nevents: [died]\n").as_bytes()).unwrap();
    let quiet: Log = Arc::new(Nobody);
    let mut manifest = host::plugins::find(&source, &["/files".into()], Path::new("python"), &quiet).remove(0);
    manifest.own = own;
    let files = Arc::new(Memory::new(|| 0.0));
    let room = Arc::new(AllRoom::new(files.clone(), Path::new("/")));
    let loaded = Arc::new(Loaded::new(files.clone(), Path::new("/"), room.clone(), NAMES_OF_OTHERS, Vec::new()));
    let (steady, writes, subscribes) = (time.clone(), log.clone(), subscribed.clone());
    let clock: Clock = Arc::new(move || *locked(&steady));
    let shut_in = Arc::new(ShutIn::new([(("one".to_owned(), own), 0)].into(), loaded, files.clone(), room, clock.clone(), Arc::new(|moment| moment.to_string())));
    let given = Given {
        subscribe: Arc::new(move |_| {
            let new = Arc::new(Subscribed::default());
            locked(&subscribes).push(new.clone());
            new
        }),
        settings: Arc::new(|_| Vec::new()),
        plugin_log: Arc::new(move |_| Some(writes.clone())),
        collector: None,
        hide: None,
        starts: shut_in.clone(),
        files: files.clone(),
        loaded: None,
        log: quiet,
        clock,
        shown: Arc::new(|path| path.display().to_string()),
    };
    let here = Here { shut_in, plugins: Plugins::new(vec![manifest], Path::new("/data"), given, false), files, subscribed, time, log };
    if !own {
        *locked(&here.time) += 10.0; // those from files wait for LeafPeek's own, of which there is none
    }
    assert_eq!(starts(&here.step()), [("one".to_owned(), 1)]);
    here
}

impl Here {
    fn given_out(&self) -> Told {
        Told { view: false, plugins: self.shut_in.to_do().and_then(|list| list.list().map(<[Json]>::to_vec)).unwrap_or_default() }
    }

    fn step(&self) -> Told {
        let now = {
            let mut time = locked(&self.time);
            *time += 0.5;
            *time
        };
        self.plugins.step(now, Object::new().with("time", now));
        self.shut_in.stepped();
        self.given_out()
    }

    fn says(&self, text: &str) {
        self.says_on(1, text);
    }

    fn says_on(&self, channel: i64, text: &str) {
        self.shut_in.heard(channel, text.as_bytes());
    }

    /// What the plugin gets for something that it wants of its files.
    fn wants(&self, channel: i64, text: &str, bytes: &[u8]) -> String {
        self.shut_in.file_heard(channel, text.as_bytes(), bytes);
        self.given_out().plugins.iter().find_map(|one| one.get("answers").and(one.get("text"))?.text().map(str::to_owned)).unwrap()
    }

    fn wishes(&self, channel: i64) -> String {
        self.wants(channel, &format!(r#"{{"type":"file","does":"start_anew","name":"{DB}"}}"#), b"")
    }

    /// Hands over all of a database of two pages.
    fn hands_over(&self, number: i64, version: &str, fill: u8) -> String {
        let (new, its) = (database(2, fill), piece(&database(2, fill), &all(2)));
        let text =
            format!(r#"{{"type":"file","does":"change","name":"{DB}","number":{number},"version":{version},"size":{},"parts":2,"before":0,"bytes":{}}}"#, new.len(), its.len());
        self.wants(1, &text, &its)
    }

    /// Something happens in the game.
    fn happens(&self, number: i64) {
        for one in locked(&self.subscribed).iter() {
            let mut its: MutexGuard<(Vec<i64>, bool)> = locked(&one.0);
            if !its.1 {
                its.0.push(number);
            }
        }
    }

    fn one(&self) -> Arc<Running> {
        self.plugins.all()[0].clone()
    }

    fn lines(&self, of: &str) -> usize {
        locked(&self.log.0).iter().filter(|line| line.contains(of)).count()
    }
}

/// The numbers of the events that go to this channel.
fn events(told: &Told, channel: i64) -> Vec<i64> {
    let text = |one: &Json| one.get("text").filter(|_| one.get("to") == Some(&Json::Whole(channel))).and_then(Json::text).map(|text| Json::parse(text).unwrap());
    told.plugins.iter().filter_map(text).filter_map(|message| message.get("event")?.get("number")?.whole()).collect()
}

#[test]
fn it_is_told_goodbye_saves_and_runs_again_and_nobody_counts_it_as_a_crash() {
    for own in [true, false] {
        let here = begun(own);
        assert!(here.hands_over(1, "null", 1).contains("version"));
        assert_eq!(here.wishes(1), r#"{"will": true}"#);
        assert_eq!(sent(&here.step(), 1), ["goodbye"]);
        // What changed between its word and the goodbye is taken
        assert!(here.hands_over(2, "1", 2).contains("version"), "{own}");
        let waits = here.step();
        assert_eq!((starts(&waits), ends(&waits)), (vec![], vec![]), "never two of them");
        here.says(BYE);
        assert_eq!(ends(&here.given_out()), [1]);
        let again = here.step();
        assert_eq!((starts(&again), sent(&again, 2)[0].as_str()), (vec![("one".to_owned(), 2)], "hello"));
        assert_eq!(here.files.read(Path::new("/data/one").join(DB).as_path()).unwrap(), database(2, 2));
        here.says_on(2, READY);
        here.step();
        assert_eq!((here.one().on(), here.one().shown_problem().as_str(), here.one().started_again()), (true, "", 0), "{own}");
        assert_eq!((here.lines(LINE), here.lines("crashed"), here.lines("ended forcibly")), (1, 0, 0));
    }
}

#[test]
fn what_happens_between_the_goodbye_and_the_new_start_reaches_the_new_run_and_so_does_what_a_page_had_handed_over() {
    let here = begun(true);
    assert!(here.one().hand("a list".into()));
    here.given_out();
    here.wishes(1);
    here.happens(1); // before the goodbye: the old one is told of it
    let goodbye = here.step();
    assert_eq!((events(&goodbye, 1), sent(&goodbye, 1)), (vec![1], vec!["event".to_owned(), "goodbye".to_owned()]));
    here.happens(2);
    assert!(events(&here.step(), 1).is_empty());
    here.happens(3);
    here.says(BYE);
    here.happens(4);
    let again = here.step();
    assert_eq!((starts(&again).len(), events(&again, 2)), (1, vec![2, 3, 4]));
    assert_eq!(sent(&again, 2).iter().filter(|kind| *kind == "handed").count(), 1);
}

#[test]
fn with_too_much_on_its_way_to_the_plugin_the_new_start_waits_and_no_event_is_lost() {
    let here = begun(true);
    (0..101).for_each(|number| here.happens(number));
    assert_eq!(events(&here.step(), 1).len(), 101);
    here.wishes(1);
    here.happens(101);
    for _ in 0..3 {
        let waits = here.step();
        assert_eq!((events(&waits, 1), sent(&waits, 1)), (vec![], vec![]));
    }
    // The first drawing answers the state from before the events, and by the second it shows that it has taken them
    here.says(&drawing("for the first state"));
    here.given_out();
    here.says(&drawing("has all"));
    let goodbye = here.step();
    assert_eq!((events(&goodbye, 1), sent(&goodbye, 1).last().map(String::as_str)), (vec![101], Some("goodbye")));
}

#[test]
fn it_does_not_happen_before_the_plugin_is_ready() {
    let here = starting(true);
    assert_eq!(here.wishes(1), r#"{"will": true}"#);
    assert!(!sent(&here.step(), 1).contains(&"goodbye".to_owned()));
    here.says(READY);
    assert!(sent(&here.step(), 1).contains(&"goodbye".to_owned()));
}

#[test]
fn a_change_that_is_handed_over_takes_the_wish_back_and_a_small_file_does_not() {
    let here = begun(true);
    here.wishes(1);
    assert!(here.hands_over(1, "null", 1).contains("version"));
    assert!(!sent(&here.step(), 1).contains(&"goodbye".to_owned()));
    here.wishes(1);
    here.wants(1, r#"{"type":"file","does":"write","name":"a.txt","bytes":1}"#, b"x");
    assert!(sent(&here.step(), 1).contains(&"goodbye".to_owned()));
}

#[test]
fn it_happens_once_also_when_the_player_turned_the_plugin_off_and_on() {
    let here = begun(true);
    here.wishes(1);
    here.step();
    here.says(BYE);
    here.step();
    here.says_on(2, READY);
    assert_eq!(here.wishes(2), r#"{"will": false}"#);
    assert!(!sent(&here.step(), 2).contains(&"goodbye".to_owned()));
    here.one().turn(false);
    here.says_on(2, BYE);
    here.one().turn(true);
    assert_eq!(starts(&here.step()), [("one".to_owned(), 3)]);
    here.says_on(3, READY);
    assert_eq!(here.wishes(3), r#"{"will": false}"#);
    assert!(!sent(&here.step(), 3).contains(&"goodbye".to_owned()));
    assert_eq!(here.lines(LINE), 1);
}

#[test]
fn one_that_the_player_turns_off_after_its_word_stays_off() {
    for after_the_goodbye in [false, true] {
        let here = begun(true);
        here.wishes(1);
        if after_the_goodbye {
            here.step();
        }
        here.one().turn(false);
        here.says(BYE);
        for _ in 0..5 {
            assert_eq!(starts(&here.step()), [], "{after_the_goodbye}");
        }
        assert!(!here.one().on());
    }
}

#[test]
fn one_from_a_file_that_does_not_say_bye_is_ended_and_rests() {
    for own in [true, false] {
        let here = begun(own);
        here.wishes(1);
        here.step();
        let after: Vec<usize> = (0..120).filter(|_| !starts(&here.step()).is_empty()).collect();
        let (first, should) = (after[0], if own { 3..6 } else { 90..96 }); // steps of half a second, the first of them 2 seconds
        assert!(after.len() == 1 && should.contains(&first), "{own}: {after:?}");
        assert_eq!((here.one().started_again(), here.lines("ended forcibly")), (0, 1));
    }
}

/// Through the whole page: the view that the player sees.
#[test]
fn its_page_shows_no_problem_and_no_count() {
    let played = Played::with(&[file("one", "database: true\n")], 1, false);
    played.step();
    played.says(1, READY);
    played.draws(1, "first");
    played.wants(1, &format!(r#"{{"type":"file","does":"start_anew","name":"{DB}"}}"#), b"");
    assert!(sent(&played.step(), 1).contains(&"goodbye".to_owned()));
    played.says(1, BYE);
    for _ in 0..3 {
        played.step();
        played.time_is_over();
        assert_eq!((played.problem("one").as_str(), on(&played, "one"), again(&played, "one"), played.entry("one").get("starting")), ("", true, None, None));
    }
    played.says(2, READY);
    played.draws(2, "again");
    assert_eq!(played.panel("one"), "again");
    assert!(played.log("plugins/one").contains(LINE) && played.log("core").contains(LINE));
    assert!(!played.files.is_file(&path("plugin-data", "one.not-kept.json")));
}
