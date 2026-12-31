//! While the game's window "To sell" is open, nothing stands beside the rows of a shop: it opens over them. And whether the item of a description is the one in a slot, over
//! the pictures of real items as a browser sends them.
#![allow(clippy::unwrap_used, clippy::indexing_slicing)]

use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};

use leafpeek_market::proof::evening::Evening;
use leafpeek_market::to_sell::same_item;
use picture::colours::as_sent;
use picture::sent::{Sender, WAYS, sent};
use picture::{Area, Pixels, View, halved};
use reader::tables::item_pictures::{EMPTY, SIZE};
use reader::tables::templates::ITEM_PICTURES;
use types::Json;
use types::dragged_item::{PICTURE_COLUMNS, PICTURE_ROWS};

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

/// The items that come with LeafPeek, each as its slot shows it.
fn shipped() -> Vec<(String, Pixels)> {
    ITEM_PICTURES.iter().map(|(name, picture)| ((*name).to_owned(), picture.colours())).collect()
}

/// The items that LeafPeek learned on the owner's computer, those under a cooldown left out: such a slot is not in plain sight.
fn learned() -> Vec<(String, Pixels)> {
    let data = std::env::var_os("LEAFPEEK_DATA").map_or_else(|| std::env::home_dir().unwrap().join("LeafPeekData"), PathBuf::from);
    let files = std::fs::read_dir(data.join("items")).unwrap().map(|one| one.unwrap().path()).filter(|path| path.extension().is_some_and(|end| end == "png"));
    let mut all: Vec<_> = files.map(|path| (path.file_stem().unwrap().to_string_lossy().into_owned(), opened(&path))).collect();
    const CORNERS: [(usize, usize, [u8; 3]); 4] = [(0, 0, [190, 201, 206]), (0, 31, [190, 201, 206]), (31, 0, [190, 201, 206]), (31, 31, EMPTY)];
    all.retain(|(_, item)| CORNERS.iter().all(|(row, column, colour)| item.view().pixel(*row, *column) == Some(*colour)));
    all.sort_by(|one, other| one.0.cmp(&other.0));
    assert!(!all.is_empty());
    all
}

fn opened(path: &Path) -> Pixels {
    let mut reader = png::Decoder::new(BufReader::new(File::open(path).unwrap())).read_info().unwrap();
    let mut values = vec![0; reader.output_buffer_size().unwrap()];
    let info = reader.next_frame(&mut values).unwrap();
    assert_eq!((info.color_type, info.bit_depth), (png::ColorType::Rgb, png::BitDepth::Eight));
    Pixels::new(info.height as usize, info.width as usize, values.as_chunks().0.iter().map(|[red, green, blue]| [*blue, *green, *red]).collect()).unwrap()
}

/// The pixels that are compared, as `types::dragged_item` writes them. `own`: without those that are not the item's own, by the reader's limits for a browser.
fn written(slot: View, own: bool) -> String {
    let empty = |pixel: [u8; 3]| {
        let times = pixel.iter().zip(EMPTY).map(|(seen, empty)| f64::from(*seen) / f64::from(empty)).sum::<f64>() / 3.0;
        (0.38..=1.03).contains(&times) && pixel.iter().zip(EMPTY).all(|(seen, empty)| (f64::from(*seen) - times * f64::from(empty)).abs() <= 20.0)
    };
    let pixel = |[blue, green, red]: &[u8; 3]| if own && empty([*blue, *green, *red]) { "------".to_owned() } else { format!("{blue:02x}{green:02x}{red:02x}") };
    slot.cut(Area { top: 2, left: 2, height: PICTURE_ROWS, width: PICTURE_COLUMNS }).rows().flatten().map(pixel).collect()
}

/// This as LeafPeek has it from a browser, halved again.
fn arrived(drawn: View, sender: Sender, (down, across): (usize, usize)) -> Pixels {
    let sent = sent(drawn, sender, (down, across));
    halved(sent.view().cut(Area { top: down, left: across, height: 2 * drawn.height(), width: 2 * drawn.width() }))
}

/// Each item in a slot and, doubled, in its description, in every way of sending: each is itself where the blocks of colour begin with a column of the interface, and in
/// no way is one taken for another whose own pixels differ.
fn each_item_is_itself_and_no_other(items: &[(String, Pixels)]) {
    // As LeafPeek's own capture has them, whose pixels are compared exactly
    let exact: Vec<[String; 2]> = items.iter().map(|(_, item)| [false, true].map(|own| written(item.view(), own))).collect();
    for (sender, start) in WAYS {
        let slots: Vec<String> = items.iter().map(|(_, item)| written(arrived(item.view(), sender, start).view(), true)).collect();
        let described = items.iter().map(|(_, item)| {
            let doubled = Pixels::by_rows(2 * SIZE, 2 * SIZE, |row, into| into.iter_mut().enumerate().for_each(|(column, pixel)| *pixel = item.view().row(row / 2)[column / 2]));
            written(as_sent(halved(arrived(doubled.view(), sender, start).view()).view(), start.0, start.1).view(), false)
        });
        for (at, described) in described.enumerate() {
            for (other, slot) in slots.iter().enumerate() {
                let (same, names) = (same_item(&described, slot, true), (&items[at].0, &items[other].0));
                assert!(at != other || same || start.1 == 1, "{sender:?} {start:?}: {names:?} is not itself");
                assert!(!same || same_item(&exact[at][0], &exact[other][1], false), "{sender:?} {start:?}: {names:?} are taken for one");
            }
        }
    }
}

#[test]
fn from_a_browser_each_item_s_description_and_slot_agree_and_no_other_s() {
    let items = shipped();
    assert_eq!(items.len(), 101);
    each_item_is_itself_and_no_other(&items);
}

/// `cargo test --release -p leafpeek-market --features proof --test to_sell -- --ignored --nocapture`.
#[test]
#[ignore = "it needs the owner's learned items, items/ in the data folder"]
fn from_a_browser_the_owner_s_learned_items_agree_with_themselves_alone() {
    let learned = learned();
    println!("{} learned items", learned.len());
    each_item_is_itself_and_no_other(&[shipped(), learned].concat());
}
