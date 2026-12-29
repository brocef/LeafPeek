//! A plugin that is drawn from every picture, and shapes that say what they belong to.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use leafpeek_plugin::{Around, Button, Drawn, Failure, Follows, Given, Kit, Label, Outline, Part, Plugin, Row, Runner, Shape, Text, protocol};
use types::Json;
use types::ui::check::{At, Count, check_shape};

/// Only shows something. It writes down which of its functions were asked, and with what.
#[derive(Default)]
struct Shows {
    asked: Vec<String>,
}

impl Plugin for Shows {
    type Action = ();

    fn act(&mut self, (): (), _: Given, _: &mut Kit) -> Result<(), Failure> {
        self.asked.push("act".to_owned());
        Ok(())
    }

    fn draw(&mut self, state: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        self.asked.push(format!("draw {}", state.time));
        Ok(Vec::new())
    }

    fn draw_now(&mut self, now: &protocol::Now, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        self.asked.push(format!("draw_now {} {}", now.to_show().time, now.is_look()));
        Ok(vec![Row::new(vec![Button::new("Press", ()).into()]).into()])
    }

    fn web_panel(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        self.asked.push("web_panel".to_owned());
        Ok(None)
    }

    fn overview(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Option<Vec<Part<()>>>, Failure> {
        self.asked.push("overview".to_owned());
        Ok(None)
    }
}

/// Has no `draw_now`, though its plugin.yaml asks for every picture.
struct Without;

impl Plugin for Without {
    type Action = ();

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        Ok(Vec::new())
    }
}

fn message(kind: &str, time: f64, more: &str) -> Json {
    Json::parse(&format!(r#"{{"type": "{kind}", "time": {time:?}, "values": {{}}, "areas": {{}}, "scale": 1, "text_size": 1.0{more}}}"#)).unwrap()
}

#[test]
fn a_now_is_drawn_by_draw_now_alone_and_drawn_again_after_a_click() {
    let mut runner = Runner::new(Shows::default(), Around::for_tests());
    let drawn = runner.receive(&message("now", 1.5, r#", "look": true"#)).unwrap();
    assert_eq!(drawn.len(), 1);
    runner.receive(&message("now", 2.5, r#", "look": false"#)).unwrap();
    let id = drawn[0].get("panel").and_then(Json::list).and_then(|rows| rows[0].get("parts")?.list()?[0].get("id")).cloned().unwrap();
    let click = types::Object::new().with("type", "click").with("id", id);
    assert_eq!(runner.receive(&click.into()).unwrap(), drawn);
    assert_eq!(runner.plugin().asked, ["draw_now 1.5 true", "draw_now 2.5 false", "act", "draw_now 2.5 false"]);
    // From a host that knows only states
    runner.receive(&message("state", 3.5, "")).unwrap();
    assert_eq!(runner.plugin().asked[4..], ["draw 3.5", "web_panel", "overview"]);
}

#[test]
fn a_plugin_without_draw_now_says_so_in_its_place() {
    let drawn = Runner::new(Without, Around::for_tests()).receive(&message("now", 1.5, r#", "look": true"#)).unwrap();
    assert!(drawn[0].get("panel").unwrap().written().contains("which this one does not have"), "{}", drawn[0].written());
}

struct Draws(Vec<Drawn<()>>);

impl Plugin for Draws {
    type Action = ();

    fn draw(&mut self, _: &protocol::State, _: &mut Kit) -> Result<Vec<Drawn<()>>, Failure> {
        Ok(self.0.clone())
    }
}

/// The message with these in it.
fn sent(drawn: Vec<Drawn<()>>) -> Json {
    Runner::new(Draws(drawn), Around::for_tests()).receive(&message("state", 1.5, "")).unwrap().remove(0)
}

#[test]
fn a_shape_says_what_it_follows_and_is_else_as_it_was() {
    let shapes: [Shape; 3] = [Outline::new(1, 2, 3, 4).into(), Label::new(1, 2, "+5%").into(), Text::new(1, 2, "+5%").into()];
    let follows = [
        (Follows::ShopRow { row: 2, read_at: 812.4 }, r#"{"panel": "player_shop", "row": 2, "read_at": 812.4}"#),
        (Follows::Description { read_at: 812.4 }, r#"{"panel": "descriptions", "read_at": 812.4}"#),
    ];
    for shape in shapes {
        let plain = shape.message();
        for (follows, written) in follows {
            let mut message = shape.clone().following(Follows::ShopRow { row: 0, read_at: 1.0 }).following(follows).message();
            // As the host takes it from LeafPeek's own plugins
            assert!(check_shape(&message.clone().into(), &At::NOWHERE, &mut Count { own: true, ..Count::default() }).is_ok());
            assert_eq!(message.get("follows").map(Json::written).as_deref(), Some(written));
            message.remove("follows");
            assert_eq!(message, plain);
        }
    }
}

#[test]
fn a_drawing_that_follows_has_it_on_each_shape_also_in_a_group_and_on_no_part_of_the_panel() {
    let items = || vec![Shape::from(Outline::new(1, 2, 3, 4)).into(), Row::text("words").into()];
    let group = Drawn::when(items(), "deals", true).following(Follows::Description { read_at: 3.0 });
    let message = sent(items().into_iter().map(|one: Drawn<()>| one.following(Follows::ShopRow { row: 1, read_at: 3.0 })).chain([group]).collect());
    let shapes = message.get("shapes").and_then(Json::list).unwrap();
    let panels: Vec<&str> = shapes.iter().map(|shape| shape.get("follows").unwrap().get("panel").unwrap().text().unwrap()).collect();
    assert_eq!(panels, ["player_shop", "descriptions"]);
    assert!(shapes[1].get("when").is_some());
    assert!(!message.get("panel").unwrap().written().contains("follows"));
}

#[test]
fn a_shape_that_follows_is_checked_as_any_other() {
    let wrong = Text { colour: "red".to_owned(), ..Text::new(1, 2, "x") };
    for shape in [Shape::from(wrong.clone()), Shape::from(wrong).following(Follows::Description { read_at: 3.0 })] {
        assert!(sent(vec![shape.into()]).get("panel").unwrap().written().contains("a colour must look like"));
    }
}
