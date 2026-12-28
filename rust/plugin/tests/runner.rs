//! What a book cannot hold of a plugin's run: errors counted over time, a panic, and the program's own loop.

use std::sync::{Arc, Mutex, PoisonError};

use leafpeek_plugin::{Around, Drawn, Failure, Files, Given, Kit, Part, Plugin, Row, Runner, protocol};
use types::{Json, Object};

const HELLO: &str = r#"{"type": "hello", "protocol": 1, "data_folder": "/x"}"#;
const STATE: &str = r#"{"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}"#;
const SETTINGS: &str = r#"{"type": "settings", "settings": {}}"#;

/// Fails, or breaks off, where it is told to.
#[derive(Default)]
struct Failing {
    settings: Option<&'static str>,
    draw: Option<&'static str>,
    web_panel: Option<&'static str>,
    overview: Option<&'static str>,
    breaks_off: bool,
    ended: usize,
}

/// The line at which `failing` makes its errors.
const MADE_AT: u32 = line!() + 2;
fn failing(why: Option<&'static str>) -> Result<(), Failure> {
    why.map_or(Ok(()), |why| Err(Failure::new("ValueError", why)))
}

impl Plugin for Failing {
    type Action = ();

    fn act(&mut self, _: (), _: Given, kit: &mut Kit) -> Result<(), Failure> {
        kit.log("two\nlines");
        Ok(())
    }

    fn settings_changed(&mut self, _: &mut Kit) -> Result<(), Failure> {
        failing(self.settings)
    }

    fn clicked(&mut self, _: &str, _: &mut Kit) -> Result<(), Failure> {
        #[allow(clippy::panic, reason = "the test is about a panic")]
        if self.breaks_off {
            panic!("broke off");
        }
        Ok(())
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        failing(self.draw)?;
        Ok(vec![Row::text("x").into()])
    }

    fn web_panel(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        failing(self.web_panel).map(|()| None)
    }

    fn overview(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        failing(self.overview).map(|()| None)
    }

    fn end(&mut self, _: &mut Kit) -> Result<(), Failure> {
        self.ended += 1;
        Ok(())
    }

    fn other(&mut self, message: &Object, kit: &mut Kit) -> Result<bool, Failure> {
        kit.send(message.clone().with("answered", true).into());
        Ok(message.has("draw"))
    }
}

/// A run whose clock stands where the test puts it, and the lines of its log.
struct Run {
    runner: Runner<Failing>,
    now: Arc<Mutex<f64>>,
    log: Arc<Mutex<Vec<String>>>,
}

impl Run {
    fn new(plugin: Failing) -> Self {
        let (now, log) = (Arc::new(Mutex::new(0.0)), Arc::new(Mutex::new(Vec::new())));
        let (clock, lines) = (now.clone(), log.clone());
        let steady = Box::new(move || *clock.lock().unwrap_or_else(PoisonError::into_inner));
        let log_line = Box::new(move |line: &str| lines.lock().unwrap_or_else(PoisonError::into_inner).push(line.to_owned()));
        let files: Arc<dyn Files> = Around::for_tests().files;
        Self { runner: Runner::new(plugin, Around { steady, clock: Box::new(|| 0.0), files, log: log_line }), now, log }
    }

    fn receive(&mut self, message: &str) -> Vec<String> {
        let sent = Json::parse(message).and_then(|message| self.runner.receive(&message));
        sent.map_or_else(|why| vec![why], |sent| sent.iter().map(Json::written).collect())
    }

    fn at(&self, now: f64) {
        *self.now.lock().unwrap_or_else(PoisonError::into_inner) = now;
    }

    /// The lines since the last time.
    fn log(&self) -> Vec<String> {
        std::mem::take(&mut self.log.lock().unwrap_or_else(PoisonError::into_inner))
    }
}

#[test]
fn the_same_error_again_is_counted_and_told_once_a_minute_and_at_the_end() {
    let mut run = Run::new(Failing { settings: Some("no"), ..Failing::default() });
    run.receive(SETTINGS);
    assert_eq!(run.log(), ["ValueError: no"]);
    for now in [1.0, 30.0, 59.9] {
        run.at(now);
        run.receive(SETTINGS);
    }
    assert!(run.log().is_empty());
    run.at(60.0);
    run.receive(SETTINGS);
    assert_eq!(run.log(), ["the same error again, 4 times"]);
    run.at(119.9);
    run.receive(SETTINGS);
    assert!(run.log().is_empty());
    run.runner.plugin().settings = Some("other");
    run.receive(SETTINGS);
    assert_eq!(run.log(), ["the same error again, 1 times", "ValueError: other"]);
    run.receive(SETTINGS);
    run.runner.finish();
    assert_eq!(run.log(), ["the same error again, 1 times"]);
}

/// LeafPeek's own log gets the places, and nothing of what the plugin read.
#[test]
fn the_places_of_the_last_message_s_new_errors_are_told() {
    let mut run = Run::new(Failing { settings: Some("no"), draw: Some("panel"), web_panel: Some("web"), ..Failing::default() });
    let places = |run: &Run, at: &[u32]| assert_eq!(run.runner.broke(), at.iter().map(|line| format!("plugin/tests/runner.rs:{line}")).collect::<Vec<_>>());
    run.receive(SETTINGS);
    places(&run, &[MADE_AT]);
    run.receive(SETTINGS);
    places(&run, &[]); // it is only counted
    run.receive(STATE);
    places(&run, &[MADE_AT, MADE_AT]);
    run.receive(HELLO);
    places(&run, &[]);
    assert_eq!(run.receive("{}"), ["the host sent a message that cannot be read"]);
    assert!(matches!(run.runner.broke(), [one] if one.starts_with("plugin/src/runner.rs:")), "{:?}", run.runner.broke());
}

#[test]
fn an_error_of_a_wrong_part_has_the_place_where_the_plugin_met_it() {
    fn meets() -> Result<(), Failure> {
        Err(types::ui::check::Wrong::new("ValueError", "a part"))?;
        Ok(())
    }
    let shown = format!("{:?}", meets());
    let file = if cfg!(windows) { r"plugin\\tests\\runner.rs" } else { "plugin/tests/runner.rs" }; // as it stands within quotes
    assert!(shown.contains(file), "{shown}");
    assert_eq!(meets(), Err(Failure::new("ValueError", "a part")), "the place does not count");
}

#[test]
fn errors_of_the_panel_the_web_panel_and_the_card_are_counted_apart() {
    let mut run = Run::new(Failing { web_panel: Some("web"), overview: Some("card"), ..Failing::default() });
    for _ in 0..3 {
        run.receive(STATE);
    }
    assert_eq!(run.log(), ["ValueError: web", "ValueError: card"]);
    run.runner.plugin().draw = Some("panel");
    run.receive(STATE);
    run.receive(STATE);
    assert_eq!(run.log(), ["ValueError: panel"]);
    run.runner.finish();
    assert_eq!(run.log(), ["the same error again, 1 times", "the same error again, 4 times", "the same error again, 2 times"]);
}

#[test]
fn a_panic_ends_neither_the_plugin_nor_its_drawing() {
    let mut run = Run::new(Failing { breaks_off: true, ..Failing::default() });
    run.receive(STATE);
    let sent = run.receive(r#"{"type": "click", "id": "x"}"#);
    assert_eq!(sent, [r##"{"type": "draw", "shapes": [], "panel": [{"parts": [{"text": "x"}], "colour": "#ffe060"}], "data": null}"##]);
    let log = run.log();
    assert!(matches!(log.as_slice(), [one] if one.starts_with("Panic: it broke at plugin/tests/runner.rs:")), "its own words can hold what was read: {log:?}");
}

#[test]
fn finishing_twice_saves_once_and_a_goodbye_finishes() {
    let mut run = Run::new(Failing::default());
    assert!(run.receive(r#"{"type": "goodbye"}"#).is_empty());
    run.runner.finish();
    assert_eq!(run.runner.plugin().ended, 1);
}

#[test]
fn a_message_that_the_kit_does_not_know_goes_to_the_plugin_and_what_it_sends_comes_before_the_drawing() {
    let mut run = Run::new(Failing::default());
    run.receive(STATE);
    assert_eq!(run.receive(r#"{"type": "collected", "x": 1}"#), [r#"{"type": "collected", "x": 1, "answered": true}"#]);
    let sent = run.receive(r#"{"type": "collected", "draw": 1}"#);
    assert_eq!(sent.first().map(String::as_str), Some(r#"{"type": "collected", "draw": 1, "answered": true}"#));
    assert_eq!(sent.len(), 2);
}

#[test]
fn a_program_answers_line_by_line_until_a_goodbye_or_the_end() -> std::io::Result<()> {
    for (input, ended_by_goodbye) in [(format!("{HELLO}\n{STATE}\n{{\"type\": \"goodbye\"}}\n{STATE}\n"), true), (format!("{HELLO}\n{STATE}\n"), false)] {
        let (mut run, mut output) = (Run::new(Failing::default()), Vec::new());
        run.runner.serve(input.as_bytes(), &mut output)?;
        let sent = String::from_utf8_lossy(&output).into_owned();
        assert_eq!((sent.lines().count(), sent.ends_with('\n')), (1, true), "by a goodbye: {ended_by_goodbye}");
        assert_eq!(run.runner.plugin().ended, 1);
    }
    Ok(())
}

#[test]
fn a_message_that_cannot_be_read_ends_the_program() {
    for wrong in ["{\"type\": \"click\"}\n", "no JSON\n", "[]\n"] {
        assert!(Run::new(Failing::default()).runner.serve(wrong.as_bytes(), Vec::new()).is_err(), "{wrong}");
    }
}
