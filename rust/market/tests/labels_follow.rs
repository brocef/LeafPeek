//! What each label beside a shop's row, and each line beside the item's description, belongs to: the host moves and hides them by that.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

mod folder;

use std::rc::Rc;
use std::sync::Arc;

use files::Disk;
use folder::Folder;
use leafpeek_market::analyzer::Analyzer;
use leafpeek_market::store::{Outside, Store, USUAL_WAIT};
use plugin::{Around, Runner};
use types::Json;

const START: f64 = 1_000_000.0;
/// The shop's window begins this far down, and its first row this far below that; the rows are 40 pixels apart.
const FIRST_ROW: f64 = 50.0 + 156.0;

fn row(number: usize, name: &str, category: &str, price: i64) -> String {
    let top = 156 + 40 * number;
    format!(r#"{{"name": "{name}", "id": null, "category": "{category}", "count": 1, "per_bundle": 1, "price": {price}, "sold": false, "place": [5, {top}, 199, 36]}}"#)
}

/// A shop with three rows and the description of the second one's item. The shop was read at `shop_read`, and the description at `time`.
fn state(time: f64, shop_read: f64, seller: &str) -> Json {
    let rows = [row(0, "Red Potion", "Use", 50), row(1, "Blue Avenger", "Equip", 2_300_000), row(2, "Leaf", "Etc", 70)].join(", ");
    let shop = format!(r#"{{"title": "Made-up wares", "seller": {seller}, "rows": [{rows}], "first_row_visible": true, "last_row_visible": true, "scroll_position": 0}}"#);
    let stats = r#"[{"name": "DEX", "total": 9, "added": 3}, {"name": "LUK", "total": 10, "added": 10}, {"name": "MaxMP", "total": 5, "added": 0}, {"name": "Weapon Def.", "total": 83, "added": 0}]"#;
    let equipment = format!(r#"{{"type": "Outfit", "attack_speed": null, "requirements": [], "jobs": [], "stats": {stats}, "enhancements": 0}}"#);
    let description = format!(r#"[{{"name": "Blue Avenger", "improved": 6, "gender": "F", "id": null, "equipment": {equipment}, "place": [0, 0, 224, 250], "at_edge": false}}]"#);
    let area = |x: i64, y: i64| format!(r#"{{"x": {x}, "y": {y}, "width": 700, "height": 500, "reason": "", "scale": 1}}"#);
    let text = format!(
        r#"{{"type": "state", "time": {time:?}, "values": {{"player_shop": {{"value": {shop}, "read_at": {shop_read:?}, "visible": true}},
        "descriptions": {{"value": {description}, "read_at": {time:?}, "visible": true}}}},
        "areas": {{"player_shop": {}, "descriptions": {}}}, "scale": 1, "text_size": 1.0, "picture_time": {time:?}, "new_picture_time": {time:?}, "unread": []}}"#,
        area(100, 50),
        area(250, 312)
    );
    Json::parse(&text).unwrap()
}

/// A shape's place from the left and from the top, and what it follows.
type Shape = (f64, f64, Json);

fn shapes(drawing: &Json) -> Vec<Shape> {
    let number = |shape: &Json, name: &str| shape.get(name).and_then(Json::number).unwrap();
    let list = drawing.get("shapes").and_then(Json::list).unwrap();
    list.iter().map(|shape| (number(shape, "x"), number(shape, "y"), shape.get("follows").unwrap().clone())).collect()
}

fn whole(json: &Json, name: &str) -> Option<i64> {
    json.get(name).and_then(Json::whole)
}

#[test]
fn each_label_follows_its_row_and_the_verdict_its_description() {
    for seller in [r#""Seller X""#, "null"] {
        let folder = Folder::new("labels-follow");
        let store = Store::open(&folder.database(), USUAL_WAIT, Outside::new(Rc::new(|| START), Arc::new(Disk))).map_err(|error| format!("{error:?}")).unwrap();
        let mut runner = Runner::new(Analyzer::new(Rc::new(|| START)), Around::for_tests());
        runner.plugin().open(Rc::new(store), String::new()).unwrap();
        runner.receive(&state(START, START - 0.125, seller)).unwrap();
        let time = START + 0.5;
        let drawing = runner.receive(&state(time, time - 0.125, seller)).unwrap().pop().unwrap();
        let (mut rows, mut lines) = (Vec::new(), 0);
        for (left, top, follows) in shapes(&drawing) {
            let read_at = follows.get("read_at").and_then(Json::number);
            if follows.get("panel").and_then(Json::text) == Some("descriptions") {
                assert_eq!((read_at, whole(&follows, "row")), (Some(time), None));
                assert!(left > 250.0 + 224.0 && top >= 312.0, "{left}, {top}");
                lines += 1;
                continue;
            }
            assert_eq!((follows.get("panel").and_then(Json::text), read_at), (Some("player_shop"), Some(time - 0.125)));
            let row = whole(&follows, "row").unwrap();
            let begins = FIRST_ROW + 40.0 * row as f64;
            assert!((begins..begins + 36.0).contains(&top), "row {row}, and the label at {top}");
            rows.push(row);
        }
        rows.dedup();
        assert_eq!(rows, [0, 1, 2]);
        // Without the seller there is no verdict
        assert_eq!(lines > 0, seller != "null", "{}", drawing.get("shapes").unwrap().written());
    }
}
