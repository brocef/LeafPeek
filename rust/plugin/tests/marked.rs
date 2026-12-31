//! A part of the panel that tells the player what does not read. How it is sent is in the book `ground.jsonl`, function `plugin`, cases "explains …". Follows
//! `test_buttons_in_a_marked_part_work` and `test_a_drawing_that_fails_tells_nothing` in `tests/test_now.py`.

use leafpeek_plugin::{About, Around, Button, Drawn, Failure, Given, Kit, Plugin, Row, Runner, protocol};
use types::Json;

const STATE: &str = r#"{"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}"#;

/// Draws a marked row with a button, and fails after it when told to.
#[derive(Default)]
struct Marked {
    fails: bool,
    pressed: usize,
}

impl Plugin for Marked {
    type Action = ();

    fn act(&mut self, (): (), _: Given, _: &mut Kit) -> Result<(), Failure> {
        self.pressed += 1;
        Ok(())
    }

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        let row = Drawn::explains(Row::new(vec![Button::new("Do", ()).into()]), [About::all("descriptions", "stat", "value_unread")]);
        // The same place twice is an error that only the whole drawing has
        let twice = Row::new(vec![Button::new("Do", ()).into()]).into();
        Ok(if self.fails { vec![row, twice] } else { vec![row] })
    }
}

#[test]
fn a_button_in_a_marked_part_works() -> Result<(), String> {
    let mut runner = Runner::new(Marked::default(), Around::for_tests());
    let message = runner.receive(&Json::parse(STATE)?)?.pop().ok_or("no drawing")?;
    assert_eq!(message.get("explains").map(Json::written).as_deref(), Some(r#"[{"at": 0, "of": [["descriptions", "stat", "value_unread"]]}]"#));
    runner.receive(&Json::parse(r#"{"type": "click", "id": "Do"}"#)?)?;
    assert_eq!(runner.plugin().pressed, 1);
    Ok(())
}

#[test]
fn a_drawing_that_fails_tells_nothing() -> Result<(), String> {
    let mut runner = Runner::new(Marked { fails: true, ..Marked::default() }, Around::for_tests());
    let message = runner.receive(&Json::parse(STATE)?)?.pop().ok_or("no drawing")?;
    assert!(message.get("panel").map(Json::written).is_some_and(|panel| panel.contains("two things have the id")), "{}", message.written());
    assert!(message.get("explains").is_none());
    Ok(())
}
