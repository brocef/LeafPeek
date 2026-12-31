//! What a reader gives is the player's own or the game's, or it is another player's words, which a report must not hold as text (`telling::readings_file`, design
//! section 14.5). Whoever adds a value or a field has to choose here. Follows `tests/test_reading_privacy.py`.

use std::collections::BTreeSet;

use reader::analysis;
use types::{
    ChannelWindow, CharacterInfo, Description, DraggedItem, Equipment, EquipmentNumbers, Fitting, GainLine, Inventory, Map, MapTitle, PlayerShop, PlayerShopRow, Shop, ShopItem,
    Slot, Stat, ToSell, Value,
};

/// Every value of LeafPeek's readers. None is another player's word as a whole; `player_shop` and `character_info` have such fields, below.
const VALUES: [&str; 26] = [
    "channel_window",
    "character_info",
    "character_name",
    "character_name_folded",
    "descriptions",
    "dragged_item",
    "equipment_numbers",
    "exp",
    "exp_format",
    "exp_percent",
    "gain_lines",
    "gain_unread",
    "hp",
    "hp_max",
    "inventory",
    "inventory_part",
    "job",
    "level",
    "map",
    "minimap_bottom",
    "minimap_edge",
    "mp",
    "mp_max",
    "player_shop",
    "shop",
    "to_sell",
];

/// The fields that hold another player's words. Every pattern names all fields of its kind of value, so a new one does not compile until somebody has looked at
/// it: add it to the pattern when it is the player's own or the game's, and otherwise to what `readings_file.rs` withholds, too.
fn another_player_s(value: &Value) -> Vec<&'static str> {
    match value {
        Value::Whole(_) | Value::Fraction(_) | Value::Text(_) | Value::Places(_) => {}
        Value::ChannelWindow(ChannelWindow { server: _, channel: _ }) => {}
        Value::Descriptions(all) => {
            for Description { name: _, improved: _, gender: _, id: _, equipment, place: _, at_edge: _ } in all {
                if let Some(Equipment { kind: _, attack_speed: _, requirements: _, jobs: _, stats, enhancements: _ }) = equipment {
                    stats.iter().for_each(|Stat { name: _, total: _, added: _ }| ());
                }
            }
        }
        Value::EquipmentNumbers(all) => for EquipmentNumbers { stats: _, enhancements: _, kind: _, name: _, improved: _, gender: _, place: _, at_edge: _, mouse: _ } in all {},
        Value::Gains(all) => for GainLine { kind: _, amount: _, item: _, category: _, strength: _, drawn: _ } in all.iter().flatten() {},
        Value::Inventory(Inventory { tab: _, slots, mesos: _ }) => for Slot { name: _, count: _, id: _, empty: _, place: _, covered: _, could_be: _ } in slots {},
        Value::Map(Map { id: _, name: _, street: _, region: _, town: _ }) => {}
        Value::MapTitle(MapTitle { street: _, name: _, ids: _, id: _ }) => {}
        Value::Shop(Shop { stock, own, own_tab: _, buy_back: _, mesos: _, covered: _ }) => {
            for ShopItem { name: _, price: _, count: _, id: _, place: _ } in stock.iter().chain(own).flatten() {}
        }
        // The slots' pictures are the player's own items
        Value::DraggedItem(DraggedItem { hand: _, mouse: _, tab: _, part: _, description: _, described: _, fits, unknown: _, near: _, at_description: _ }) => {
            for Fitting { slot: _, picture: _ } in fits {}
        }
        Value::ToSell(ToSell { bundle: _, room: _ }) => {}
        Value::CharacterInfo(CharacterInfo { seller: _, answer: _ }) => return vec!["seller"],
        Value::PlayerShop(shop) => {
            let PlayerShop {
                title: _,
                seller: _,
                rows,
                first_row_visible: _,
                last_row_visible: _,
                scroll_position: _,
                covered: _,
                price_end_covered: _,
                text_in_view: _,
                own_open: _,
                buy_item: _,
                seller_unread: _,
                seller_letters: _,
                seller_info: _,
            } = shop;
            for PlayerShopRow { name: _, id: _, category: _, count: _, per_bundle: _, price: _, sold: _, place: _ } in rows.iter().flatten() {}
            return vec!["title", "seller", "seller_letters"];
        }
    }
    Vec::new()
}

#[test]
fn every_value_of_every_reader_is_sorted() {
    let given: BTreeSet<&str> = analysis::ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied().collect();
    assert_eq!(given, BTreeSet::from(VALUES));
}

#[test]
fn a_report_withholds_another_player_s_words_and_nothing_else() {
    let shop = PlayerShop {
        title: Some("a made-up title".to_owned()),
        seller: Some("Madeupseller".to_owned()),
        rows: Vec::new(),
        first_row_visible: None,
        last_row_visible: None,
        scroll_position: None,
        covered: Vec::new(),
        price_end_covered: Vec::new(),
        text_in_view: Vec::new(),
        own_open: None,
        buy_item: false,
        seller_unread: None,
        seller_letters: vec![("Q".to_owned(), 3)],
        seller_info: false,
    };
    let window = CharacterInfo { seller: Some("Anotherseller".to_owned()), answer: "same".into() };
    let values = [("player_shop", Value::PlayerShop(shop)), ("character_info", Value::CharacterInfo(window))];
    let kept = telling::readings_file::Kept { readings: values.iter().map(|(name, value)| (*name, types::ToJson::to_json(value), "")).collect(), ..Default::default() };
    let file = telling::readings_file::readings_file(&kept, "a made-up report", &[], "", "", &[]);
    let told: Vec<String> = values.iter().flat_map(|(name, value)| another_player_s(value).into_iter().map(move |field| format!("{name}.{field}"))).collect();
    let withheld: Vec<&str> = file.get("withheld").and_then(types::Json::list).unwrap().iter().filter_map(types::Json::text).collect();
    assert_eq!(withheld, told);
    let text = file.written();
    assert!(!text.contains("Madeupseller") && !text.contains("Anotherseller") && !text.contains("\"Q\"") && !text.contains("a made-up title"), "{text}");
}
