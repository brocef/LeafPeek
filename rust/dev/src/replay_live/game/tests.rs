//! On a made clock, which only goes on when somebody waits.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use files::Memory;
use frames::recording::{Folder, Writer};
use frames::{Local, Program, Tools};
use system::{Rect, Size};

use super::*;

fn window() -> GameWindow {
    let screen = Rect { x: 0.0, y: 0.0, width: 4.0, height: 3.0 };
    GameWindow { id: 7, owner: String::new(), title: String::new(), screen, drawing: Size { width: 4, height: 3 }, frame: None }
}

fn pixels(value: u8) -> Pixels {
    Pixels::new(3, 4, vec![[value, 1, 2]; 12]).unwrap()
}

/// What a recording says from a time on.
enum Says {
    /// A picture, with its age.
    Picture(u8, f64),
    Unchanged,
    Fails,
    Lost,
}

fn film(says: &[(f64, Says)]) -> Film {
    let files = Arc::new(Memory::new(|| 0.0));
    let local = || Local { written: "2026-12-28T20:15:30+09:00".to_owned(), stamp: String::new(), microsecond: 0 };
    let program = Program { version: String::new(), platform: "mac".to_owned(), os: String::new() };
    let tools = Tools { files: files.clone(), log: engine::Log::default(), clock: Arc::new(|| 0.0), local: Arc::new(local), program: Arc::new(program) };
    let path = Path::new("/r");
    let mut writer = Writer::new(&tools, path, "", Some(0.0), Folder::New).unwrap();
    for (at, says) in says {
        match says {
            Says::Picture(value, age) => writer.packed(engine::png_files::encoded(&pixels(*value)), *at, &window(), Some(*age)).unwrap(),
            Says::Unchanged => writer.unchanged(*at, None).unwrap(),
            Says::Fails => writer.capture_failure(CaptureReason::Minimized, "", Some(*at)).unwrap(),
            Says::Lost => writer.window_lost(&window(), Some(*at)).unwrap(),
        }
    }
    writer.close().unwrap();
    Film::read(&*files, path, 1 << 20).unwrap()
}

/// 60 pictures a second, whose first value is their number.
fn sixty(count: u8) -> Film {
    let says: Vec<_> = (0..count).map(|number| (f64::from(number) / 60.0, Says::Picture(number, 0.0))).collect();
    film(&says)
}

struct Played {
    game: Game,
    time: Arc<Mutex<f64>>,
}

fn played(film: Film, handover: Handover, goes: Goes) -> Played {
    let time = Arc::new(Mutex::new(500.0));
    let (clock, waits) = (time.clone(), time.clone());
    let game = Game::new(Arc::new(film), handover, goes, Arc::new(move || *clock.lock().unwrap()), Box::new(move |seconds| *waits.lock().unwrap() += seconds));
    Played { game, time }
}

impl Played {
    fn go_on(&self, seconds: f64) {
        *self.time.lock().unwrap() += seconds;
    }

    /// The first question, after which the picture stands still for a time.
    fn begin(&self) {
        assert_eq!(self.look(), Ok(0));
        let left = 500.0 + LEAD - *self.time.lock().unwrap();
        self.go_on(left);
    }

    /// A look: the first value of its picture.
    fn look(&self) -> Result<u8, CaptureReason> {
        let window = self.game.refresh(&window()).unwrap().ok_or(CaptureReason::WindowGone)?;
        self.game.grab(&window, Duration::from_secs(1)).map(|frame| frame.pixels().view().row(0)[0][0]).map_err(|failure| failure.reason)
    }

    fn peek(&self, until: Duration) -> Result<u8, &'static str> {
        match self.game.peek(&window(), Instant::now() + until) {
            Peeked::Picture(frame) => Ok(frame.pixels().view().row(0)[0][0]),
            Peeked::Same => Err("same"),
            Peeked::Failed => Err("failed"),
            Peeked::TooLate => Err("too late"),
        }
    }
}

const LONG: Duration = Duration::from_secs(3600);

#[test]
fn who_asks_gets_what_the_screen_shows_then_after_the_handover() {
    for handover in [0.0, 0.003, 0.06, 0.11] {
        let played = played(sixty(120), Handover::fixed(handover), Goes::On(1.0));
        played.begin();
        let mut last = 0;
        for _ in 0..12 {
            played.go_on(0.01);
            let asked = *played.time.lock().unwrap() - 500.0 - LEAD;
            let value = played.look().unwrap();
            let after = *played.time.lock().unwrap() - 500.0 - LEAD;
            assert_eq!(value, (asked * 60.0 + 1e-6) as u8, "asked at {asked}");
            assert!((after - asked - handover).abs() < 1e-9);
            assert!(value >= last, "an older picture");
            last = value;
        }
    }
}

#[test]
fn a_game_that_goes_twice_as_fast_shows_twice_as_many() {
    let played = played(sixty(120), Handover::none(), Goes::On(2.0));
    played.begin();
    played.go_on(0.5 + 1e-6);
    assert_eq!(played.look(), Ok(60));
}

#[test]
fn the_first_picture_stands_still_and_the_last_one_stays() {
    let played = played(sixty(3), Handover::none(), Goes::On(1.0));
    assert_eq!(played.look(), Ok(0));
    played.go_on(LEAD - 0.001);
    assert_eq!(played.look(), Ok(0));
    assert!(played.game.moment().unwrap() < 0.0);
    played.go_on(5.0);
    assert_eq!(played.look(), Ok(2));
}

/// The age counts from when it came to when the screen showed it.
#[test]
fn a_picture_is_there_from_when_the_screen_showed_it() {
    let film = film(&[(1.0, Says::Picture(1, 0.1)), (1.2, Says::Picture(2, 0.05)), (1.25, Says::Picture(3, 0.2))]);
    let times: Vec<_> = film.shows.iter().map(|(time, _)| (1000.0 * time).round()).collect();
    assert_eq!(times, [0.0, 250.0, 250.0]); // and never before the one before it
}

#[test]
fn between_two_looks_the_same_picture_is_no_new_one() {
    let film = film(&[(0.0, Says::Picture(1, 0.0)), (0.1, Says::Unchanged), (0.2, Says::Picture(2, 0.0))]);
    let played = played(film, Handover::fixed(0.01), Goes::On(1.0));
    assert_eq!(played.look(), Ok(1));
    played.go_on(LEAD + 0.14);
    assert_eq!(played.peek(LONG), Err("same"));
    let asked = *played.game.asked().last().unwrap();
    assert_eq!((asked.gave, played.game.film.shown(asked.place)), (Gave::Same, (0.1, Shows::Picture(0)))); // the screen showed it again since
    played.go_on(0.05);
    assert_eq!(played.peek(LONG), Ok(2));
    assert_eq!(played.peek(LONG), Err("same"));
}

#[test]
fn one_between_that_does_not_come_in_time_holds_up_the_next() {
    let played = played(sixty(120), Handover::fixed(0.1), Goes::On(1.0));
    played.begin();
    assert_eq!(played.peek(Duration::ZERO), Err("too late"));
    assert_eq!(played.peek(LONG), Err("failed")); // the system is still at work
    let before = *played.time.lock().unwrap();
    played.look().unwrap();
    assert!((*played.time.lock().unwrap() - before - 0.2).abs() < 1e-9); // the rest of that one, and its own
}

#[test]
fn a_window_that_goes_and_a_capture_that_fails_come_back() {
    let film = film(&[(0.0, Says::Picture(1, 0.0)), (0.1, Says::Fails), (0.2, Says::Lost), (0.3, Says::Picture(2, 0.0))]);
    let played = played(film, Handover::none(), Goes::On(1.0));
    assert_eq!(played.look(), Ok(1));
    played.go_on(LEAD + 0.15);
    assert_eq!((played.peek(LONG), played.look()), (Err("failed"), Err(CaptureReason::Minimized)));
    played.go_on(0.1);
    assert_eq!(played.look(), Err(CaptureReason::WindowGone));
    played.go_on(0.1);
    assert_eq!(played.look(), Ok(2));
}

/// However late it looks, each look at leisure is a fifth of a second of the game after the one before.
#[test]
fn at_leisure_every_run_sees_the_same_pictures() {
    let seen = |late: &[f64]| {
        let played = played(sixty(200), Handover::none(), Goes::AtLeisure);
        (0..20)
            .map(|number| {
                let value = played.look().unwrap();
                played.go_on(0.2 + late[number % late.len()]);
                value
            })
            .collect::<Vec<_>>()
    };
    let steady = seen(&[0.0]);
    assert_eq!(steady, seen(&[0.001, 0.03, 2.0]));
    assert_eq!(steady[..11], [0; 11]); // two seconds that stand still
    assert_eq!(steady[11..14], [12, 24, 36]);
}

/// While the channels before play are shown, looks come eight times a second.
#[test]
fn at_leisure_hurried_looks_are_nearer() {
    let played = played(sixty(200), Handover::none(), Goes::AtLeisure);
    for _ in 0..11 {
        played.look().unwrap();
        played.go_on(0.2);
    }
    played.look().unwrap();
    played.go_on(0.126);
    played.look().unwrap();
    let asked = played.game.asked();
    let [.., one, two] = asked.as_slice() else { unreachable!("there are thirteen") };
    assert!((two.moment - one.moment - 0.125).abs() < 1e-9);
}

#[test]
fn a_recording_that_needs_too_much_memory_is_refused() {
    let files = Memory::new(|| 0.0);
    let entry = |number: u32| format!("{{\"type\": \"frame\", \"t\": {number}, \"drawing\": {{\"width\": 1000, \"height\": 1000}}}}\n");
    let text = "{\"type\": \"header\", \"format\": 1}\n".to_owned() + &entry(1) + &entry(2);
    files.make_folders(Path::new("/r")).unwrap();
    files.write(Path::new("/r/recording.jsonl"), text.as_bytes()).unwrap();
    assert!(Film::read(&files, Path::new("/r"), 5_999_999).err().unwrap().contains("half of what is free"));
    assert!(!Film::read(&files, Path::new("/r"), 6_000_000).err().unwrap().contains("half of what is free"));
}

#[test]
fn a_mac_s_handover_is_spread_between_60_and_110_ms_unless_the_recording_says() {
    let mut film = sixty(2);
    let Handover(all) = Handover::measured(&film);
    let mean = all.iter().sum::<f64>() / all.len() as f64;
    assert!((all.iter().copied().fold(1.0, f64::min) - 0.06).abs() < 1e-9 && (all.iter().copied().fold(0.0, f64::max) - 0.11).abs() < 1e-9);
    assert!((mean - 0.085).abs() < 1e-9);
    film.took = vec![0.05, 0.07];
    assert_eq!(Handover::measured(&film).text(), "50 to 70 ms");
}
