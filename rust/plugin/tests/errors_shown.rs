//! What stands in place of a part of a drawing that failed. Follows `tests/test_overview_parts.py` and `tests/test_web_panel.py`.

use leafpeek_plugin::{Around, Drawn, Failure, Given, Input, Kit, Part, Plugin, Row, Runner, protocol};
use types::Json;

const STATE: &str = r#"{"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}"#;

/// Draws a line for each place, and a field to type in on the page. It fails with these words in the place that is named.
#[derive(Default)]
struct Three {
    fails: Option<(&'static str, String)>,
    asked: Vec<&'static str>,
    typed: Vec<String>,
}

impl Three {
    fn drawn(&mut self, place: &'static str) -> Result<Vec<Part<()>>, Failure> {
        self.asked.push(place);
        match &self.fails {
            Some((there, words)) if *there == place => Err(Failure::new("RuntimeError", words.clone())),
            _ => Ok(vec![Row::text(format!("in the {place}")).into()]),
        }
    }
}

impl Plugin for Three {
    type Action = ();

    fn act(&mut self, (): (), given: Given, _: &mut Kit) -> Result<(), Failure> {
        self.typed.push(format!("{given:?}"));
        Ok(())
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        Ok(self.drawn("panel")?.into_iter().map(Drawn::Part).collect())
    }

    fn web_panel(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        let mut parts = self.drawn("web_panel")?;
        parts.push(Input::new("search", "Search", ()).into());
        Ok(Some(parts))
    }

    fn has_overview(&self) -> bool {
        true
    }

    fn overview(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        self.drawn("overview").map(Some)
    }
}

fn started(fails: Option<(&'static str, String)>) -> Result<(Runner<Three>, Json), String> {
    let mut runner = Runner::new(Three { fails, ..Three::default() }, Around::for_tests());
    let message = runner.receive(&Json::parse(STATE)?)?.pop().ok_or("no drawing")?;
    Ok((runner, message))
}

/// The words of the first row in a place, which today's rows have as `parts`.
fn first<'a>(message: &'a Json, place: &str) -> Option<&'a str> {
    message.get(place)?.list()?.first()?.get("parts")?.list()?.first()?.get("text")?.text()
}

#[test]
fn the_card_is_asked_last_so_that_it_can_show_what_the_drawing_found() -> Result<(), String> {
    let (mut runner, message) = started(None)?;
    assert_eq!(runner.plugin().asked, ["panel", "web_panel", "overview"]);
    assert_eq!(first(&message, "overview"), Some("in the overview"));
    Ok(())
}

/// The card would show the figures of the last good drawing as if they were current. What the page has goes on, and can still be typed in.
#[test]
fn after_an_error_in_the_drawing_the_card_shows_it_and_is_not_asked() -> Result<(), String> {
    let (mut runner, message) = started(Some(("panel", "no card today".to_owned())))?;
    assert_eq!(runner.plugin().asked, ["panel", "web_panel"]);
    assert_eq!(first(&message, "panel"), Some("RuntimeError: no card today"));
    assert_eq!(message.get("overview"), message.get("panel"));
    assert_eq!(first(&message, "web_panel"), Some("in the web_panel"));
    runner.receive(&Json::parse(r#"{"type": "input", "id": "search", "text": "Opal"}"#)?)?;
    assert!(matches!(runner.plugin().typed.as_slice(), [one] if one.contains("Opal")));
    Ok(())
}

/// One text may have 500 letters, and the host refuses a drawing with a longer one whole.
#[test]
fn a_long_error_is_cut_in_its_place_and_the_others_stay() -> Result<(), String> {
    for place in ["panel", "web_panel", "overview"] {
        let (_, message) = started(Some((place, "wrong ".repeat(200))))?;
        let said = first(&message, place).ok_or("no error")?;
        let letters = said.chars().count();
        assert!(said.starts_with("RuntimeError: wrong wrong") && said.ends_with('…') && 490 < letters && letters <= 500, "{place}: {said}");
        for other in ["panel", "web_panel", "overview"] {
            if other != place && (place, other) != ("panel", "overview") {
                assert_eq!(first(&message, other), Some(format!("in the {other}").as_str()));
            }
        }
    }
    Ok(())
}

/// The host writes a folder of the computer by its name, and would not know half of one.
#[test]
fn an_error_is_cut_only_beyond_the_limit_and_never_within_a_path() -> Result<(), String> {
    let said = |words: String| started(Some(("panel", words))).map(|(_, message)| first(&message, "panel").unwrap_or_default().to_owned());
    let most = 500 - "RuntimeError: ".len();
    assert_eq!(said("x".repeat(most))?, format!("RuntimeError: {}", "x".repeat(most)));
    assert_eq!(said("é".repeat(most + 1))?, format!("RuntimeError: {}…", "é".repeat(most - 1)), "letters are counted, not bytes");
    for path in ["/Users/somebody/data/file", r"C:\Users\somebody\file"] {
        let before = "x".repeat(most - 12);
        assert_eq!(said(format!("{before} '{path}' is not there"))?, format!("RuntimeError: {before} …"));
    }
    Ok(())
}
