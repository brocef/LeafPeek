//! What pictures between two looks show, and that they change nothing else. Most pictures here are made: each of their first pixels is a number that a made panel
//! reads, so that a test can say in one line what the game shows.

use std::collections::{BTreeMap, VecDeque};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, PoisonError, Weak};
use std::time::Duration;

use files::{Files, Memory};
use leafpeek_engine::inputs::{FrameInput, Stopped};
use leafpeek_engine::learning::{Learner, Readings};
use leafpeek_engine::now::{Between, Showing};
use leafpeek_engine::reading_status::ReadingStatus;
use leafpeek_engine::seen::{Around, SeenItems};
use leafpeek_engine::state::{Beside, GameState};
use leafpeek_engine::view::Shown;
use leafpeek_engine::{Engine, Event, GameWindow, Level, Log, Look, Observation, Options, Picture, png_files};
use picture::{Area, LetterSet, Pixels, View};
use reader::analysis::{ALL, Asked, analyse_in_steps};
use reader::descriptions::hovered_points;
use reader::kept::while_alike;
use reader::level_and_exp::{AtMost, LevelAndExp};
use reader::panels::{AreaSpec, Context, Fault, NotFound, Panel, PanelPlace, Reader, Reasons};
use reader::tables::item_pictures::{Fingerprint, SIZE};
use system::{CaptureReason, Rect, Size};
use types::rules::{GroupCheck, Resolved, ValueDefinition};
use types::{Description, Inventory, ReadArea, Reading, Unread, Value, Values};

type Done = Result<(), String>;

/// Longer than anything here takes; only a fault lets it pass.
const PATIENCE: f64 = 20.0;

// The made panels

/// What a made picture shows. None does not read.
#[derive(Clone, Copy)]
struct Made {
    level: Option<u32>,
    exp: Option<u32>,
    /// In hundredths.
    percent: Option<u32>,
    hp: Option<u32>,
    /// The character, by a number.
    name: Option<u32>,
    /// Where the window is that can be open, and what it shows.
    window: Option<(u32, Option<u32>)>,
    /// Read by a step that takes a picture for the one before while they are nearly alike.
    shade: u8,
    breaks: Breaks,
}

#[derive(Clone, Copy, PartialEq)]
enum Breaks {
    Nothing = 0,
    Reader = 1,
    Search = 2,
    Fault = 3,
}

/// The usual picture: level 40, 5000 EXP, which are 50 percent, and 800 HP.
const USUAL: Made = Made { level: Some(40), exp: Some(5000), percent: Some(5000), hp: Some(800), name: Some(1), window: None, shade: 100, breaks: Breaks::Nothing };
const DARK: Made = Made { level: None, exp: None, percent: None, hp: None, name: None, window: None, ..USUAL };
const WIDTH: usize = 64;

impl Made {
    fn numbers(&self) -> [u32; 9] {
        let of = |number: Option<u32>| number.map_or(0, |number| number + 1);
        let (at, held) = self.window.map_or((0, None), |(at, held)| (at + 1, held));
        [of(self.level), of(self.exp), of(self.percent), of(self.hp), of(self.name), at, of(held), self.shade.into(), self.breaks as u32]
    }

    fn drawn(&self, height: usize) -> Arc<Pixels> {
        let numbers = self.numbers();
        Arc::new(Pixels::by_rows(height, WIDTH, |at, row| {
            for (pixel, number) in row.iter_mut().zip(numbers).filter(|_| at == 0) {
                let [a, b, c, _] = number.to_le_bytes();
                *pixel = [a, b, c];
            }
        }))
    }
}

/// The number that a made picture has in this place; None when it does not read.
fn number(whole: View, at: usize) -> Option<u32> {
    let [a, b, c] = whole.pixel(0, at)?;
    u32::from_le_bytes([a, b, c, 0]).checked_sub(1)
}

fn whole(number: Option<u32>) -> Reading {
    number.map_or(Reading::none("unreadable"), |number| Reading::of(Value::Whole(number.into())))
}

struct Bar;
struct BarText;
struct Shade;

impl Panel for Bar {
    fn name(&self) -> &'static str {
        "bar"
    }

    fn locate(&self, _context: &Context) -> Result<PanelPlace, NotFound> {
        Ok(PanelPlace { x: 0, y: 0 })
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&BarText, &Shade]
    }

    fn checks(&self) -> &'static [&'static dyn GroupCheck] {
        &[&LevelAndExp, &AtMost(&["hp", "hp_max"])]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition { identity: true, ..ValueDefinition::new("character_name") }] }
    }
}

const ROW: AreaSpec = AreaSpec { x: 0, y: 0, width: 16, height: 1, cut: false };

impl Reader for BarText {
    fn name(&self) -> &'static str {
        "bar_text"
    }

    fn area(&self) -> AreaSpec {
        ROW
    }

    fn produces(&self) -> &'static [&'static str] {
        &["level", "exp", "exp_percent", "exp_format", "hp", "hp_max", "character_name"]
    }

    fn read(&self, area: View, _context: &Context) -> Result<Vec<Reading>, Fault> {
        assert_ne!(number(area, 8), Some(Breaks::Reader as u32 - 1), "on purpose");
        if number(area, 8) == Some(Breaks::Fault as u32 - 1) {
            return Err(Fault("on purpose"));
        }
        let of = |value: Option<Value>| value.map_or(Reading::none("unreadable"), Reading::of);
        let (exp, hp) = (number(area, 1), number(area, 3));
        Ok(vec![
            whole(number(area, 0)),
            whole(exp),
            of(number(area, 2).map(|percent| Value::Fraction(f64::from(percent) / 100.0))),
            of(exp.map(|_| Value::Text("plain".to_owned()))),
            whole(hp),
            whole(hp.map(|_| 1000)),
            of(number(area, 4).map(|name| Value::Text(format!("Somebody{name}")))),
        ])
    }
}

impl Reader for Shade {
    fn name(&self) -> &'static str {
        "shade_text"
    }

    fn area(&self) -> AreaSpec {
        ROW
    }

    fn produces(&self) -> &'static [&'static str] {
        &["shade"]
    }

    fn read(&self, area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let its = area.cut(Area { top: 0, left: 7, height: 1, width: 1 });
        Ok(vec![whole(while_alike(context, "shade", (1, 10), |_| (), its, || Ok(number(its, 0)))?)])
    }
}

struct Window;

impl Panel for Window {
    fn name(&self) -> &'static str {
        "window"
    }

    fn locate(&self, context: &Context) -> Result<PanelPlace, NotFound> {
        assert_ne!(number(context.whole, 8), Some(Breaks::Search as u32 - 1), "on purpose");
        number(context.whole, 5).map(|at| PanelPlace { x: 0, y: at.into() }).ok_or(NotFound::because("not_open"))
    }

    fn readers(&self) -> &'static [&'static dyn Reader] {
        &[&Window]
    }

    fn values(&self) -> &'static [ValueDefinition] {
        const { &[ValueDefinition::quiet("held")] }
    }

    fn reasons(&self) -> Reasons {
        Reasons { parts: &[("patch", &["dark"])], facts: &[] }
    }
}

impl Reader for Window {
    fn name(&self) -> &'static str {
        "window_text"
    }

    fn area(&self) -> AreaSpec {
        ROW
    }

    fn produces(&self) -> &'static [&'static str] {
        &["held"]
    }

    fn read(&self, _area: View, context: &Context) -> Result<Vec<Reading>, Fault> {
        let held = whole(number(context.whole, 6));
        let dark = Unread { part: "patch", code: "dark", facts: Vec::new(), place: None };
        Ok(vec![if held.value.is_some() { held } else { held.with_unread(vec![dark]) }])
    }
}

/// Every kind of event that an engine without helpers tells.
const KINDS: [&str; 13] = [
    "stint_started",
    "stint_ended",
    "game_window_found",
    "game_window_lost",
    "capture_paused",
    "capture_resumed",
    "identity_check_started",
    "identity_check_ended",
    "value_changed",
    "problem",
    "problem_ended",
    "new_item",
    "whereabouts_changed",
];

static MADE: &[&dyn Panel] = &[&Bar, &Window];

// Playing a list of pictures

#[derive(Clone)]
enum Step {
    Look(Observation),
    /// The look fails, with this error.
    Fails,
    Between(Between),
    /// It is so late by now, before the next look is given or fails.
    Clock(f64),
    /// The input itself breaks off while it is asked for a picture between two looks.
    Breaks,
}

fn game_window(id: i64, pixels: &Pixels) -> GameWindow {
    let drawing = Size { width: pixels.width() as u32, height: pixels.height() as u32 };
    let screen = Rect { x: 0.0, y: 0.0, width: drawing.width.into(), height: drawing.height.into() };
    GameWindow { id: id.try_into().unwrap_or_default(), owner: "wine".to_owned(), title: "MapleStory".to_owned(), screen, drawing, frame: None }
}

fn look_at(time: f64, pixels: Arc<Pixels>) -> Step {
    Step::Look(Observation { time, look: Look::Picture(Picture { window: game_window(7, &pixels), pixels, again: false, parts: None, surface: None }) })
}

fn between_at(time: f64, pixels: Arc<Pixels>) -> Step {
    Step::Between(Between { time, window: game_window(7, &pixels), pixels })
}

fn look(time: f64, made: Made) -> Step {
    look_at(time, made.drawn(WIDTH))
}

fn between(time: f64, made: Made) -> Step {
    between_at(time, made.drawn(WIDTH))
}

fn nothing(time: f64, reason: CaptureReason) -> Step {
    Step::Look(Observation { time, look: Look::Nothing { reason, window: None } })
}

/// Gives the steps one after the other, as the capture does: `between` gives those that lie before the next look.
struct Steps {
    left: Mutex<VecDeque<Step>>,
    /// How often a picture between two looks was asked for.
    asked: AtomicUsize,
    now: Mutex<f64>,
}

impl FrameInput for Steps {
    fn now(&self) -> f64 {
        *self.now.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        let mut left = self.left.lock().unwrap_or_else(PoisonError::into_inner);
        loop {
            match left.pop_front() {
                None => return Ok(None),
                Some(Step::Look(seen)) => return Ok(Some(seen)),
                Some(Step::Fails) => return Err("the picture was lost".to_owned()),
                Some(Step::Clock(now)) => *self.now.lock().unwrap_or_else(PoisonError::into_inner) = now,
                Some(Step::Between(_) | Step::Breaks) => {} // nobody asked for it in time
            }
        }
    }

    fn between(&self, _stopped: &Stopped) -> Option<Between> {
        self.asked.fetch_add(1, Ordering::SeqCst);
        let mut left = self.left.lock().unwrap_or_else(PoisonError::into_inner);
        let its = left.pop_front_if(|step| matches!(step, Step::Between(_) | Step::Breaks));
        drop(left);
        assert!(!matches!(its, Some(Step::Breaks)), "on purpose");
        if let Some(Step::Between(seen)) = its { Some(seen) } else { None }
    }
}

/// What came of a list of pictures.
struct Played {
    /// The look and what is shown, each time that something new was there to show.
    shown: Vec<(Shown, Showing)>,
    events: Vec<Event>,
    log: Vec<String>,
    files: BTreeMap<PathBuf, Vec<u8>>,
    kept: Option<(f64, Arc<Pixels>)>,
    error: String,
    asked: usize,
}

struct Setting {
    showing: bool,
    panels: &'static [&'static dyn Panel],
    files: Arc<Memory>,
}

impl Setting {
    fn made() -> Self {
        Self { showing: true, panels: MADE, files: Arc::new(Memory::new(|| 0.0)) }
    }

    fn play(&self, steps: Vec<Step>) -> Result<Played, String> {
        let (log, shown) = (Arc::new(Mutex::new(Vec::new())), Arc::new(Mutex::new(Vec::new())));
        let input = Arc::new(Steps { left: Mutex::new(steps.into()), asked: AtomicUsize::new(0), now: Mutex::default() });
        let around = around(&self.files, log.clone());
        let options = Options { panels: self.panels, learn: Some(PathBuf::from("/learned")), keep_last_picture: true, showing: self.showing, ..Options::new(around) };
        let engine = Arc::new(Engine::new(input.clone(), options)?);
        let events = engine.subscribe(KINDS);
        let (view, told): (Weak<Engine>, _) = (Arc::downgrade(&engine), shown.clone());
        engine.state().wake(Arc::new(move || {
            if let Some(engine) = view.upgrade() {
                told.lock().unwrap_or_else(PoisonError::into_inner).push(engine.state().both());
            }
        }));
        engine.start()?;
        if !engine.wait(Some(PATIENCE)) {
            return Err("the engine did not end".to_owned());
        }
        let folder = Path::new("/learned");
        let files =
            self.files.walk(folder).into_iter().map(|file| folder.join(file.path)).map(|path| (path.clone(), Files::read(&*self.files, &path).unwrap_or_default())).collect();
        let kept = engine.kept_picture().map(|kept| (kept.time, kept.pixels.clone()));
        let (error, events) = (engine.last_error(), events.poll());
        engine.stop();
        let taken = |all: &Mutex<Vec<String>>| all.lock().unwrap_or_else(PoisonError::into_inner).clone();
        let shown = std::mem::take(&mut *shown.lock().unwrap_or_else(PoisonError::into_inner));
        Ok(Played { shown, events, log: taken(&log), files, kept, error, asked: input.asked.load(Ordering::SeqCst) })
    }
}

fn around(files: &Arc<Memory>, log: Arc<Mutex<Vec<String>>>) -> Around {
    let read = files.clone();
    let write = move |level: Level, line: &str| log.lock().unwrap_or_else(PoisonError::into_inner).push(format!("{level:?}: {line}"));
    Around { files: files.clone(), read: Arc::new(move |path| read.read(path)), now: Arc::new(String::new), log: Log::to(write) }
}

fn play(steps: Vec<Step>) -> Result<Played, String> {
    Setting::made().play(steps)
}

fn number_of(showing: &Showing, name: &str) -> Option<i64> {
    if let Some(Value::Whole(number)) = showing.values.get(name)?.value { Some(number) } else { None }
}

impl Played {
    /// This value, each time that something new was there to show.
    fn all(&self, name: &str) -> Vec<Option<i64>> {
        self.shown.iter().map(|(_, showing)| number_of(showing, name)).collect()
    }

    /// The looks as they were given, without what lies between.
    fn looks(&self) -> Vec<String> {
        let mut looks: Vec<String> = self.shown.iter().map(|(look, _)| format!("{look:?}")).collect();
        looks.dedup();
        looks
    }

    /// All that is stored, counted, told or read later.
    fn stored(&self) -> Stored<'_> {
        Stored { looks: self.looks(), events: format!("{:?}", self.events), files: &self.files, kept: &self.kept, error: &self.error }
    }
}

/// All that is stored, counted, told or read later.
#[derive(Debug, PartialEq)]
struct Stored<'a> {
    looks: Vec<String>,
    events: String,
    files: &'a BTreeMap<PathBuf, Vec<u8>>,
    kept: &'a Option<(f64, Arc<Pixels>)>,
    error: &'a str,
}

fn hp(number: u32) -> Made {
    Made { hp: Some(number), ..USUAL }
}

const NO_HP: Made = Made { hp: None, ..USUAL };

// What is shown

#[test]
fn a_value_follows_each_picture_and_starts_anew_with_a_look_that_reads_it() -> Done {
    let played = play(vec![look(0.0, hp(800)), between(0.0625, hp(500)), between(0.125, hp(450)), look(0.25, hp(700))])?;
    assert_eq!(played.all("hp"), [800, 500, 450, 700].map(Some));
    let times: Vec<_> = played.shown.iter().map(|(look, showing)| (look.picture_time, showing.picture_time, showing.new_picture_time, showing.looked.time, showing.look)).collect();
    let at = |look, now, is_look| (Some(look), Some(now), Some(now), Some(now), is_look);
    assert_eq!(times, [at(0.0, 0.0, true), at(0.0, 0.0625, false), at(0.0, 0.125, false), at(0.25, 0.25, true)]);
    let read_at: Vec<_> = played.shown.iter().filter_map(|(_, showing)| showing.values.get("hp")).map(|hp| (hp.read_at, hp.visible)).collect();
    assert_eq!(read_at, [(0.0, true), (0.0625, true), (0.125, true), (0.25, true)]);
    Ok(())
}

#[test]
fn a_value_does_not_jump_back_when_the_next_look_does_not_read_it() -> Done {
    let steps = vec![look(0.0, hp(800)), between(0.125, hp(500)), look(0.25, NO_HP), look(1.0, NO_HP), look(1.125, NO_HP), look(1.25, hp(490))];
    let played = play(steps)?;
    // From 1 second after the look whose value it replaced, that look's value stands again.
    assert_eq!(played.all("hp"), [800, 500, 500, 800, 800, 490].map(Some));
    let last: Vec<_> = played.shown.iter().filter_map(|(_, showing)| Some((showing.values.get("hp")?.read_at, showing.values.get("hp")?.visible, showing.look))).collect();
    assert_eq!(last, [(0.0, true, true), (0.125, true, false), (0.125, false, false), (0.0, false, true), (0.0, false, true), (1.25, true, true)]);
    // What the looks gave stays the looks'.
    assert!(played.shown.iter().all(|(look, _)| look.values.get("hp").is_some_and(|hp| hp.value != Some(Value::Whole(500)))));
    Ok(())
}

#[test]
fn a_value_that_the_next_picture_between_does_not_read_stays_for_a_second() -> Done {
    let unread = [0.25, 0.5, 1.0, 1.0625, 1.125].map(|time| between(time, NO_HP));
    let played = play([look(0.0, hp(800)), between(0.0625, hp(3))].into_iter().chain(unread).collect())?;
    assert_eq!(played.all("hp"), [800, 3, 3, 3, 800, 800, 800].map(Some)); // a wrong reading that nothing corrects
    Ok(())
}

#[test]
fn a_wrong_number_that_only_pictures_between_read_ends_however_often_they_read_it() -> Done {
    // A look every 0.25 seconds that does not read it, and a picture between that misreads it
    let misread = (0..12).flat_map(|at| [between(f64::from(at) * 0.25 + 0.125, hp(3)), look(f64::from(at) * 0.25 + 0.25, NO_HP)]);
    // A look that reads it starts anew
    let after = [look(3.25, hp(790)), between(3.375, hp(3)), look(3.5, hp(780))];
    let played = play([look(0.0, hp(800))].into_iter().chain(misread).chain(after).collect())?;
    let shown = played.all("hp");
    assert_eq!(shown, [vec![800], vec![3; 7], vec![800; 17], vec![790, 3, 780]].concat().into_iter().map(Some).collect::<Vec<_>>());
    // A value that is shown again says how old it is, whatever the picture read
    let again: Vec<_> = played.shown.iter().skip(8).take(17).filter_map(|(_, showing)| showing.values.get("hp")).map(|hp| (hp.read_at, hp.visible)).collect();
    assert_eq!(again, [(0.0, false); 17]);
    Ok(())
}

#[test]
fn a_value_that_looks_read_now_and_then_never_goes_back() -> Done {
    for every in [2, 3, 4] {
        // It falls by 1 with each picture, eight a second for 10 seconds
        let picture = |at: u32| {
            let (time, made) = (f64::from(at) * 0.125, hp(800 - at));
            if at % 2 == 1 { between(time, made) } else { look(time, if at.is_multiple_of(2 * every) { made } else { NO_HP }) }
        };
        let shown: Vec<i64> = play((0..80).map(picture).collect())?.all("hp").into_iter().flatten().collect();
        assert_eq!(shown.len(), 80);
        // A look without it leaves the number of the picture before
        assert!(shown.iter().zip(0..).all(|(hp, at)| (800 - at..=801 - at).contains(hp)), "{every}: {shown:?}");
    }
    Ok(())
}

#[test]
fn a_window_that_opens_after_long_shows_its_contents_at_once() -> Done {
    let open = |held| Made { window: Some((4, Some(held))), ..USUAL };
    let closed = (1..=12).map(|at| look(f64::from(at) * 0.25, USUAL));
    let played = play([look(0.0, open(1))].into_iter().chain(closed).chain([between(3.125, open(5)), look(3.25, open(5))]).collect())?;
    assert_eq!(played.all("held").into_iter().skip(12).collect::<Vec<_>>(), [1, 5, 5].map(Some));
    Ok(())
}

#[test]
fn while_no_picture_comes_what_is_shown_is_the_state_itself() -> Done {
    // The next search for the window is 2 seconds away
    for reason in [CaptureReason::WindowGone, CaptureReason::Minimized] {
        let played = play(vec![look(0.0, hp(800)), between(0.125, hp(500)), nothing(0.25, reason)])?;
        assert_eq!(played.all("hp"), [800, 500, 800].map(Some));
        assert!(played.shown.last().is_some_and(|(look, showing)| showing.look && showing.values == look.values));
    }
    Ok(())
}

#[test]
fn a_value_from_between_ends_also_while_looks_break_off_or_wait_long() -> Done {
    let played = play(vec![look(0.0, hp(800)), between(0.125, hp(500)), Step::Clock(0.5), Step::Fails, Step::Clock(1.0), Step::Fails, Step::Clock(1.5), Step::Fails])?;
    assert_eq!(played.all("hp"), [800, 500, 800].map(Some)); // told once, and not before its time
    // A look that was asked for in time, but waited in vain until its time was over
    let played = play(vec![look(0.0, hp(800)), between(0.125, hp(500)), Step::Clock(1.25), nothing(0.25, CaptureReason::TimedOut)])?;
    assert_eq!(played.all("hp"), [800, 500, 800].map(Some));
    Ok(())
}

#[test]
fn a_failed_look_does_not_bring_an_older_value_back() -> Done {
    let failed = |time| nothing(time, CaptureReason::TimedOut);
    let played = play(vec![look(0.0, hp(800)), between(0.125, hp(500)), failed(0.25), failed(1.25)])?;
    assert_eq!(played.all("hp"), [800, 500, 500, 800].map(Some));
    Ok(())
}

#[test]
fn a_change_that_has_to_wait_is_shown_only_once_the_looks_confirm_it() -> Done {
    let level_up = Made { level: Some(41), exp: Some(10), percent: Some(8), hp: Some(900), ..USUAL };
    let fall = Made { exp: Some(500), percent: Some(500), hp: Some(900), ..USUAL };
    let rise = Made { exp: Some(6600), percent: Some(6600), hp: Some(900), ..USUAL };
    for change in [level_up, fall, rise] {
        let seen = change.exp.map(i64::from);
        // However often a picture between shows it, also after a look that holds it back
        let steps = vec![look(0.0, USUAL), between(0.05, change), between(0.1, change), look(0.2, change), between(0.25, change), between(0.3, change), look(0.4, change)];
        let played = play(steps)?;
        assert_eq!(played.all("exp"), [Some(5000), Some(5000), Some(5000), Some(5000), Some(5000), Some(5000), seen]);
        assert_eq!(played.all("hp"), [800, 900, 900, 900, 900, 900, 900].map(Some)); // the others follow
    }
    let usual = Made { exp: Some(5100), percent: Some(5100), ..USUAL };
    assert_eq!(play(vec![look(0.0, USUAL), between(0.1, usual)])?.all("exp"), [Some(5000), Some(5100)]);
    Ok(())
}

#[test]
fn a_first_level_comes_from_the_looks_alone() -> Done {
    let without = Made { level: None, ..USUAL };
    let played = play(vec![look(0.0, without), between(0.05, USUAL), between(0.1, USUAL), look(0.2, USUAL), between(0.25, USUAL), look(0.4, USUAL)])?;
    assert_eq!(played.all("level"), [None, None, None, None, None, Some(40)]);
    // Before any look read the bar, a picture between names no character and no value of it.
    let played = play(vec![look(0.0, DARK), between(0.1, USUAL)])?;
    assert_eq!((played.all("level"), played.all("hp")), (vec![None, None], vec![None, None]));
    assert!(played.shown.iter().all(|(_, showing)| showing.values.get("character_name").is_none()));
    Ok(())
}

#[test]
fn nothing_is_shown_of_a_picture_that_may_be_of_another_character() -> Done {
    let another = Made { name: Some(2), hp: Some(5), window: Some((9, Some(3))), ..USUAL };
    let lower = Made { name: None, level: Some(12), hp: Some(5), ..USUAL };
    let open = Made { window: Some((4, Some(1))), ..USUAL };
    for other in [another, lower] {
        let played = play(vec![look(0.0, open), between(0.05, hp(700)), between(0.1, other), between(0.15, other), between(1.0625, other)])?;
        assert_eq!(played.all("hp"), [800, 700, 700, 700, 800].map(Some)); // also here nothing lasts for more than a second
        assert_eq!(played.shown.iter().map(|(_, showing)| showing.picture_time).collect::<Vec<_>>(), [Some(0.0), Some(0.05), Some(0.05), Some(0.05), Some(0.05)]);
        assert!(played.shown.iter().skip(1).all(|(_, showing)| showing.looked.area("window_text").is_none()));
        assert!(played.shown.iter().skip(1).all(|(_, showing)| showing.values.get("held").is_some_and(|held| held.value == Some(Value::Whole(1)))));
    }
    // While the looks find out who plays, only they show something.
    let played = play(vec![look(0.0, USUAL), look(0.2, another), between(0.3, hp(700)), look(0.4, hp(690)), between(0.5, hp(680))])?;
    assert_eq!(played.all("hp"), [800, 800, 800, 690, 680].map(Some));
    // The bar comes back after more than 10 seconds: it can be yet another one.
    let nameless = Made { name: None, hp: Some(700), ..USUAL };
    let played = play(vec![look(0.0, USUAL), look(10.5, DARK), between(10.6, nameless)])?;
    assert_eq!(played.all("hp"), [Some(800); 3]);
    Ok(())
}

#[test]
fn a_value_of_the_character_before_ends_with_it() -> Done {
    let another = Made { name: Some(2), hp: None, ..USUAL };
    let played = play(vec![look(0.0, USUAL), between(0.05, hp(500)), look(0.2, another), look(0.4, another), between(0.5, another)])?;
    assert_eq!(played.all("hp"), [Some(800), Some(500), Some(500), None, None]);
    Ok(())
}

#[test]
fn a_reading_against_a_change_that_was_worked_out_waits_for_the_looks() {
    /// `y` can be worked out from `x`, and a rise of `x` by more than 10 has to wait; a fall need not.
    struct Pair;
    impl GroupCheck for Pair {
        fn values(&self) -> &'static [&'static str] {
            &["x", "y"]
        }

        fn agrees(&self, _values: &Values) -> bool {
            true
        }

        fn is_unusual(&self, old: &Values, new: &Values) -> bool {
            let of = |values: &Values| if let Some(Value::Whole(x)) = values.get("x") { *x } else { 0 };
            of(new) > of(old) + 10
        }

        fn complete(&self, _old: Option<&Values>, read: &Values) -> Option<Values> {
            let x = read.get("x")?.clone();
            Some(Values(vec![("x", Some(x.clone())), ("y", Some(x))]))
        }
    }
    struct Pairs;
    impl Panel for Pairs {
        fn name(&self) -> &'static str {
            "pairs"
        }

        fn locate(&self, _context: &Context) -> Result<PanelPlace, NotFound> {
            Err(NotFound::because("not_open"))
        }

        fn readers(&self) -> &'static [&'static dyn Reader] {
            &[]
        }

        fn checks(&self) -> &'static [&'static dyn GroupCheck] {
            &[&Pair]
        }
    }
    let mut state = GameState::new(&[&Pairs]);
    let window = game_window(7, &USUAL.drawn(WIDTH));
    let x = |x: i64| BTreeMap::from([("x", Reading::of(Value::Whole(x))), ("y", Reading::none("covered"))]);
    for (time, seen) in [(0.0, 1), (0.2, 50), (0.4, 50)] {
        state.observe(time, &window, &x(seen), Beside::default());
    }
    let shows = |seen| state.glance(0.5, &window, &x(seen)).map(|all| all.iter().filter_map(|values| values.get("x").cloned()).collect::<Vec<_>>());
    assert_eq!((shows(1), shows(51)), (Some(vec![]), Some(vec![Value::Whole(51)])));
    assert_eq!(state.glance(0.5, &game_window(8, &USUAL.drawn(WIDTH)), &x(51)), None); // another window
    assert_eq!(Pair.resolve(&Values(vec![]), &Values(vec![]), &Values(vec![])), Resolved::Confirm);
}

#[test]
fn a_window_follows_each_picture_and_why_it_does_not_read_follows_the_looks() -> Done {
    let open = |at, held| Made { window: Some((at, held)), ..USUAL };
    let steps = vec![
        look(0.0, open(4, Some(1))),
        between(0.05, open(9, Some(2))),
        between(0.1, open(9, None)),
        between(0.15, USUAL),
        look(0.2, open(9, None)),
        between(0.25, open(8, Some(3))),
    ];
    let played = play(steps)?;
    let area = |showing: &Showing| showing.looked.area("window_text").map(|area| (area.y, area.reason));
    let areas: Vec<_> = played.shown.iter().map(|(_, showing)| area(showing)).collect();
    assert_eq!(areas, [Some((4, "")), Some((9, "")), Some((9, "")), None, Some((9, "unreadable")), Some((8, "unreadable"))]);
    let held: Vec<_> = played.shown.iter().filter_map(|(_, showing)| showing.values.get("held")).map(|held| (held.value.clone(), held.visible)).collect();
    let of = |held, visible| (Some(Value::Whole(held)), visible);
    assert_eq!(held, [of(1, true), of(2, true), of(2, false), of(2, false), of(2, false), of(3, true)]);
    assert_eq!(played.shown.iter().map(|(_, showing)| showing.looked.unread.len()).collect::<Vec<_>>(), [0, 0, 0, 0, 1, 1]);
    Ok(())
}

#[test]
fn the_pictures_a_second_count_all_that_are_read() -> Done {
    let steps = (0..60).map(|at| (f64::from(at) * 0.125, at % 2 == 0)).map(|(time, is_look)| if is_look { look(time, USUAL) } else { between(time, USUAL) }).collect();
    let played = play(steps)?;
    let (last, showing) = played.shown.last().ok_or("nothing was shown")?;
    let reads = |per_second| ReadingStatus::Reading { per_second: Some(per_second) };
    assert_eq!((last.reading, showing.reading), (reads(4), reads(8)));
    // Without pictures between it is as the looks say it, whatever comes.
    let failed = |time| nothing(time, CaptureReason::Failed);
    let looks = (0..30).map(|at| look(f64::from(at) * 0.25, USUAL)).chain([failed(7.5), look(7.75, USUAL), failed(8.0), failed(12.0), look(12.25, USUAL)]).collect();
    let played = play(looks)?;
    assert!(played.shown.iter().all(|(look, showing)| look.reading == showing.reading && showing.look));
    Ok(())
}

// The names of items, in a picture of an open inventory

/// The slot of an item that LeafPeek has no picture of, and another one, from the inventory's corner.
const SLOTS: [(i64, i64); 2] = [(72, 112), (108, 112)];
const CORNER: (i64, i64) = (1000, 60);

fn inventory() -> Result<Arc<Pixels>, String> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../books/pictures/story-panels-008-own-mac.png");
    let data = std::fs::read(&path).map_err(|error| error.to_string())?;
    png_files::decoded(&data).map(Arc::new).ok_or_else(|| "it is no picture".to_owned())
}

/// All of the picture, so far to the left and down.
fn moved(pixels: &Pixels, (left, down): (usize, usize)) -> Arc<Pixels> {
    Arc::new(Pixels::by_rows(pixels.height(), pixels.width(), |at, row| {
        if let Some(from) = at.checked_sub(down) {
            row.iter_mut().zip(pixels.view().row(from).iter().skip(left)).for_each(|(to, from)| *to = *from);
        }
    }))
}

fn slot_of(pixels: &Pixels, (x, y): (i64, i64)) -> View<'_> {
    let at = |number: i64| usize::try_from(number).unwrap_or_default();
    pixels.view().cut(Area { top: at(CORNER.1 + y), left: at(CORNER.0 + x), height: SIZE, width: SIZE })
}

fn name_in(reading: Option<&Value>, (x, y): (i64, i64)) -> Option<String> {
    let Some(Value::Inventory(Inventory { slots, .. })) = reading else { return None };
    slots.iter().find(|slot| slot.place.is_some_and(|(left, top, ..)| (left, top) == (x, y)))?.name.clone()
}

#[test]
fn an_items_slot_follows_a_picture_between_with_the_name_that_was_learned() -> Done {
    let (open, setting) = (inventory()?, Setting { panels: ALL, ..Setting::made() });
    let [known, other] = SLOTS;
    let mut seen = SeenItems::new(Path::new("/learned"), around(&setting.files, Arc::default())).map_err(|error| error.to_string())?;
    let art = slot_of(&open, known);
    seen.picture(Fingerprint::of_slot(art), Some(art), Some("Made Shell"), false);
    seen.save()?;
    // Seen in three looks the other item would be learned; pictures between do not count.
    let between = (1..6).map(|at| between_at(f64::from(at) * 0.0625, moved(&open, (100, 40))));
    let played = setting.play([look_at(0.0, open.clone())].into_iter().chain(between).chain([look_at(0.5, open.clone())]).collect())?;
    let shown = |(_, showing): &(Shown, Showing)| {
        let value = showing.values.get("inventory").and_then(|inventory| inventory.value.as_ref());
        (showing.looked.area("inventory").map(|area| (area.x, area.y)), name_in(value, known), name_in(value, other))
    };
    let of = |at| (Some(at), Some("Made Shell".to_owned()), None);
    let all: Vec<_> = played.shown.iter().map(shown).collect();
    assert_eq!(all, [vec![of(CORNER)], vec![of((900, 100)); 5], vec![of(CORNER)]].concat());
    let alone = Setting { panels: ALL, files: setting.files.clone(), showing: true }.play(vec![look_at(0.0, open.clone()), look_at(0.5, open.clone())])?;
    assert_eq!((played.files.len(), played.stored()), (2, alone.stored())); // the list and the one picture
    let learned = setting.play([0.0, 0.25, 0.5].map(|time| look_at(time, open.clone())).into())?;
    assert_eq!(learned.files.len(), 3);
    Ok(())
}

#[test]
fn the_item_under_the_mouse_keeps_its_name_while_its_slot_reads_the_same() -> Done {
    // A description that shows the slot's item at double size, with the mouse in the middle of the slot
    let (plain, [_, slot]) = (inventory()?, SLOTS);
    let [(x, y), _] = hovered_points((0, 0, 0, 0));
    let place = (CORNER.0 + slot.0 + 16 - x, CORNER.1 + slot.1 + 16 - y);
    let (top, left) = (usize::try_from(place.1 + 20).unwrap_or_default(), usize::try_from(place.0 + 4).unwrap_or_default());
    let mut pixels = (*plain).clone();
    let item = slot_of(&plain, slot);
    for row in 0..2 * SIZE {
        pixels.row_mut(top + row).iter_mut().skip(left).take(2 * SIZE).enumerate().for_each(|(at, to)| *to = item.pixel(row / 2, at / 2).unwrap_or_default());
    }
    let pixels = Arc::new(pixels);
    let analysis = analyse_in_steps(&plain, &Asked { browser: false, letters: LetterSet::Crossover, kept: None, panels: ALL }, &mut |_| ());
    let (mut readings, mut areas) = (analysis.readings, analysis.areas);
    let area = areas.get("inventory").cloned().ok_or("the inventory is open")?;
    areas.insert("descriptions", ReadArea { x: 0, y: 0, ..area });
    let of_it = Description { name: "Made Leaf".to_owned(), improved: 0, gender: None, id: None, equipment: None, place: Some((place.0, place.1, 100, 100)), at_edge: false };
    readings.insert("descriptions", Reading::of(Value::Descriptions(vec![of_it])));

    let seen = SeenItems::new(Path::new("/learned"), around(&Arc::new(Memory::new(|| 0.0)), Arc::default())).map_err(|error| error.to_string())?;
    let mut learner = Learner::new(seen);
    let fault = |Fault(why): Fault| why.to_owned();
    let name = |learner: &Learner, readings: &Readings| {
        Ok::<_, String>(name_in(learner.known(&pixels, readings, &areas).map_err(fault)?.and_then(|reading| reading.value).as_ref(), slot))
    };
    learner.complete(&pixels, &readings, &areas, false).map_err(fault)?;
    assert_eq!(name(&learner, &readings)?, None); // one look is not enough, and a picture between is no second one
    assert_eq!(name(&learner, &readings)?, None);
    let (looked, _) = learner.complete(&pixels, &readings, &areas, false).map_err(fault)?;
    assert_eq!(name_in(looked.and_then(|reading| reading.value).as_ref(), slot).as_deref(), Some("Made Leaf"));
    assert_eq!(name(&learner, &readings)?.as_deref(), Some("Made Leaf"));
    // Also without the description; but not once its slot, or the tab, reads otherwise.
    let mut other = readings.clone();
    other.insert("descriptions", Reading::none("not_open"));
    assert_eq!(name(&learner, &other)?.as_deref(), Some("Made Leaf"));
    let Some(Value::Inventory(inventory)) = readings.get("inventory").and_then(|reading| reading.value.clone()) else { return Err("it is open".to_owned()) };
    let mut hidden = inventory.clone();
    hidden.slots.iter_mut().filter(|one| one.place.is_some_and(|(x, y, ..)| (x, y) == slot)).for_each(|one| one.covered = Some(true));
    for changed in [hidden, Inventory { tab: None, ..inventory }] {
        other.insert("inventory", Reading::of(Value::Inventory(changed)));
        assert_eq!(name(&learner, &other)?, None);
    }
    // The next look without it ends it.
    readings.insert("descriptions", Reading::none("not_open"));
    learner.complete(&pixels, &readings, &areas, false).map_err(fault)?;
    assert_eq!(name(&learner, &readings)?, None);
    Ok(())
}

// Which pictures are read

#[test]
fn only_a_picture_like_the_last_look_is_read() -> Done {
    let of_another_window = Step::Between(Between { time: 0.1, window: game_window(8, &hp(5).drawn(WIDTH)), pixels: hp(5).drawn(WIDTH) });
    let dropped = [between_at(0.1, hp(5).drawn(WIDTH + 2)), between(0.0, hp(5))];
    for step in dropped {
        assert_eq!(play(vec![look(0.0, USUAL), step])?.all("hp"), [Some(800)]);
    }
    assert_eq!(play(vec![look(0.0, USUAL), of_another_window])?.all("hp"), [Some(800); 2]);
    assert_eq!(play(vec![look(0.0, USUAL), nothing(0.2, CaptureReason::Minimized), between(0.3, hp(5))])?.all("hp"), [Some(800); 2]);
    assert!(play(vec![between(0.1, hp(5))])?.shown.is_empty());
    Ok(())
}

#[test]
fn an_engine_that_shows_nothing_asks_for_none() -> Done {
    let played = Setting { showing: false, ..Setting::made() }.play(vec![look(0.0, USUAL), between(0.1, hp(5)), look(0.2, USUAL)])?;
    assert_eq!((played.asked, played.all("hp")), (0, vec![Some(800); 2]));
    Ok(())
}

// That nothing else changes

/// Pictures as wrong as can be, which are to lie between two looks.
fn disturbances() -> Vec<Made> {
    let another = Made { name: Some(2), level: Some(12), exp: Some(3), percent: Some(100), hp: Some(0), ..USUAL };
    let level_up = Made { level: Some(41), exp: Some(1), percent: Some(1), ..USUAL };
    vec![another, another, level_up, level_up, DARK, Made { hp: Some(0), window: Some((3, Some(77))), shade: 111, ..USUAL }]
}

fn evening() -> Vec<Made> {
    let gains = |exp: u32| Made { exp: Some(5000 + exp), percent: Some(5000 + exp), ..USUAL };
    let level_up = Made { level: Some(41), exp: Some(20), percent: Some(15), ..USUAL };
    vec![USUAL, gains(10), Made { shade: 105, ..gains(20) }, NO_HP, gains(30), DARK, level_up, level_up, Made { window: Some((5, Some(1))), ..level_up }, level_up]
}

/// The looks of an evening, each with these behind it.
fn evening_with(behind: impl Fn(f64) -> Vec<Step>) -> Vec<Step> {
    let mut steps = Vec::new();
    for (at, made) in evening().into_iter().enumerate() {
        let time = at as f64 * 0.25;
        steps.push(if at == 4 { nothing(time, CaptureReason::TimedOut) } else { look(time, made) });
        steps.extend(behind(time));
    }
    steps
}

#[test]
fn nothing_that_is_stored_counted_or_told_changes_by_pictures_between() -> Done {
    let disturbed = |time: f64| disturbances().into_iter().zip(1..).map(move |(made, at)| (time + f64::from(at) * 0.03125, made));
    let alone = play(evening_with(|_| Vec::new()))?;
    let with = play(evening_with(|time| disturbed(time).map(|(time, made)| between(time, made)).collect()))?;
    assert_eq!(with.shown.len(), alone.shown.len() + 9 * disturbances().len()); // all were read, but for those behind the look without a picture
    assert_eq!((with.stored(), &with.log), (alone.stored(), &alone.log));
    // The same pictures as looks do change it, so the comparison can fail.
    let as_looks = play(evening_with(|time| disturbed(time).map(|(time, made)| look(time, made)).collect()))?;
    assert_ne!(format!("{:?}", as_looks.events), format!("{:?}", alone.events));
    Ok(())
}

#[test]
fn a_look_and_what_is_shown_are_always_of_one_moment() -> Done {
    let played = play(evening_with(|time| vec![between(time + 0.1, hp(500))]))?;
    for (look, showing) in &played.shown {
        let newest = |shown: &Shown| shown.looked.time;
        assert!(showing.looked.time >= newest(look), "what is shown is older than the look");
        if showing.look {
            assert_eq!((&showing.values, &showing.looked), (&look.values, &look.looked));
        }
    }
    Ok(())
}

#[test]
fn an_error_of_a_look_stays_until_the_next_look() -> Done {
    let played = play(vec![look(0.0, USUAL), between(0.1, hp(700)), Step::Fails, between(0.3, hp(5))])?;
    assert_eq!((played.error.as_str(), played.asked, played.all("hp")), ("the picture was lost", 2, vec![Some(800), Some(700)]));
    assert_eq!(played.events.iter().filter(|event| event.kind == "problem").count(), 1);
    Ok(())
}

#[test]
fn once_something_breaks_down_between_looks_only_looks_are_read() -> Done {
    let broken = |breaks| between(0.1, Made { hp: Some(5), breaks, ..USUAL });
    let steps = |broken: Option<Step>| {
        let behind = |step: Option<Step>| step.into_iter().chain([between(0.15, hp(6))]);
        [look(0.0, USUAL)]
            .into_iter()
            .chain(broken.into_iter().flat_map(|step| behind(Some(step))))
            .chain([look(0.2, hp(700)), between(0.3, hp(7)), look(0.4, hp(690))])
            .collect::<Vec<_>>()
    };
    let alone = play(vec![look(0.0, USUAL), look(0.2, hp(700)), look(0.4, hp(690))])?;
    for step in [broken(Breaks::Reader), broken(Breaks::Search), broken(Breaks::Fault), Step::Breaks] {
        let played = play(steps(Some(step)))?;
        assert_eq!((played.all("hp"), played.asked), (vec![Some(800), Some(700), Some(690)], 1));
        assert_eq!(played.stored(), alone.stored());
        assert!(matches!(played.log.as_slice(), [one] if one.starts_with("Error: a picture between two looks could not be handled")), "{:?}", played.log);
    }
    assert_eq!(play(steps(None))?.all("hp"), [800, 700, 7, 690].map(Some));
    // It is no error of the engine, also with no look after it that would clear one, and the log names the reader.
    let played = play(vec![look(0.0, USUAL), broken(Breaks::Fault)])?;
    assert_eq!((played.error.as_str(), played.events.iter().any(|event| event.kind == "problem")), ("", false));
    assert!(played.log.iter().any(|line| line.contains("the reader bar_text failed (on purpose)")), "{:?}", played.log);
    Ok(())
}

/// Waits in `between` until it is stopped.
struct Waits {
    first: Mutex<Option<Observation>>,
    waits: std::sync::mpsc::Sender<()>,
}

impl FrameInput for Waits {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(self.first.lock().unwrap_or_else(PoisonError::into_inner).take())
    }

    fn between(&self, stopped: &Stopped) -> Option<Between> {
        let _ = self.waits.send(());
        stopped.wait(PATIENCE);
        let pixels = hp(5).drawn(WIDTH);
        Some(Between { time: 0.1, window: game_window(7, &pixels), pixels })
    }
}

#[test]
fn a_stop_ends_the_wait_for_a_picture_between_and_shows_nothing_of_it() -> Done {
    let (waits, waiting) = std::sync::mpsc::channel();
    let Step::Look(first) = look(0.0, USUAL) else { return Err("it is a look".to_owned()) };
    let log = Arc::new(Mutex::new(Vec::new()));
    let options = Options { panels: MADE, showing: true, ..Options::new(around(&Arc::new(Memory::new(|| 0.0)), log.clone())) };
    let engine = Engine::new(Arc::new(Waits { first: Mutex::new(Some(first)), waits }), options)?;
    engine.start()?;
    waiting.recv_timeout(Duration::from_secs_f64(PATIENCE)).map_err(|error| error.to_string())?;
    engine.stop();
    assert!(engine.wait(Some(PATIENCE)));
    assert_eq!(number_of(&engine.state().both().1, "hp"), Some(800));
    assert!(log.lock().unwrap_or_else(PoisonError::into_inner).is_empty());
    Ok(())
}
