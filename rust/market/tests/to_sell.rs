//! While the game's window "To sell" is open, nothing stands beside the rows of a shop: it opens over them.
#![allow(clippy::unwrap_used)]

use leafpeek_market::proof::evening::Evening;
use types::Json;

/// Three rows with prices below 10,000, which are read wholly though the window lies over their right end: `covered` tells nothing then.
const ROWS: &str = r#"[
    {"name": "Garnet", "id": null, "category": "Etc", "count": 9, "per_bundle": 1, "price": 760, "sold": false, "place": [5, 168, 199, 36]},
    {"name": "Opal", "id": null, "category": "Etc", "count": 1, "per_bundle": 1, "price": 902, "sold": false, "place": [5, 208, 199, 36]},
    {"name": "Topaz", "id": null, "category": "Etc", "count": 1, "per_bundle": 1, "price": 910, "sold": false, "place": [5, 248, 199, 36]}]"#;

/// The host's message for a picture with a shop. `window`: the reason of the area `to_sell`, empty when it was read; None without the window.
fn picture(time: f64, player: Option<&str>, seller: Option<&str>, window: Option<&str>) -> Json {
    let name = |name: Option<&str>| name.map_or("null".to_owned(), |name| format!("\"{name}\""));
    let own = player.map_or(String::new(), |player| format!(r#""character_name_folded": {{"value": "{player}", "read_at": {time}, "visible": true}},"#));
    let area = window.map_or(String::new(), |reason| format!(r#", "to_sell": {{"x": 200, "y": 180, "width": 232, "height": 142, "reason": "{reason}", "scale": 1}}"#));
    let text = format!(
        r#"{{"type": "state", "time": {time}, "scale": 1, "text_size": 1.0, "picture_time": {time}, "new_picture_time": {time}, "unread": [],
            "areas": {{"player_shop": {{"x": 100, "y": 50, "width": 543, "height": 400, "reason": "", "scale": 1}}{area}}},
            "values": {{{own} "server": {{"value": "Windia", "read_at": {time}, "visible": true}},
                "player_shop": {{"read_at": {time}, "visible": true, "value": {{"title": "Made-up wares", "seller": {}, "rows": {ROWS},
                    "first_row_visible": true, "last_row_visible": true, "scroll_position": 0, "covered": [false, false, false],
                    "price_end_covered": [false, false, false], "text_in_view": [true, true, true], "own_open": null}}}}}}}}"#,
        name(seller)
    );
    Json::parse(&text).unwrap()
}

fn no_shop(time: f64) -> Json {
    let text = format!(
        r#"{{"type": "state", "time": {time}, "scale": 1, "text_size": 1.0, "picture_time": {time}, "new_picture_time": {time}, "unread": [], "areas": {{}},
            "values": {{"server": {{"value": "Windia", "read_at": {time}, "visible": true}}}}}}"#
    );
    Json::parse(&text).unwrap()
}

/// What a drawing says of this part, where it changed since the last one.
fn part(draw: &Json, name: &str, last: &mut Json) {
    if let Some(now) = draw.get(name) {
        *last = now.clone();
    }
}

#[test]
fn nothing_stands_beside_the_rows_while_the_window_is_open() {
    let shops = [
        ("the own shop", Some("Hero A"), Some("Hero A"), "Your shop"),
        ("its seller does not read", Some("Hero A"), None, "Seller's name not read"),
        ("the player's name does not read", None, Some("Hero A"), "Hero A's shop"),
    ];
    for (which, player, seller, line) in shops {
        let mut evening = Evening::new(&Json::parse(r#"{"database": null, "notice": ""}"#).unwrap()).unwrap();
        // Others ask prices for the same items, so that there is something to say beside a row
        for number in 0..10 {
            let (seller, start) = (format!("Seller {number}"), 990_000.0 + 100.0 * f64::from(number));
            for step in 0..8 {
                let at = start + 0.25 * f64::from(step);
                evening.answer(at, &picture(at, Some("Hero A"), Some(&seller), None)).unwrap();
            }
        }
        for at in [995_000.0, 995_010.0] {
            evening.answer(at, &no_shop(at)).unwrap(); // so the next one is another shop
        }
        let (mut at, mut shapes, mut panel) = (1_000_000.0, Json::Null, Json::Null);
        // How many shapes stand beside the rows
        let mut beside = |window: Option<&str>| {
            at += 0.25;
            let draw = evening.answer(at, &picture(at, player, seller, window)).unwrap().unwrap();
            part(&draw, "shapes", &mut shapes);
            part(&draw, "panel", &mut panel);
            assert!(panel.written().contains(line), "{which}: {line} is missing: {}", panel.written());
            shapes.list().unwrap().len()
        };
        for _ in 0..8 {
            beside(None); // until the shop's rows were seen often enough
        }
        let before = beside(None);
        assert!(before > 0, "{which}: nothing stood beside the rows before");
        assert_eq!(beside(Some("")), 0, "{which}");
        assert_eq!(beside(Some("off_screen")), 0, "{which}: partly outside the picture");
        assert_eq!(beside(None), before, "{which}: they are back at once");
    }
}
