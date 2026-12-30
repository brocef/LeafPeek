//! `leafpeek-dev kit-states`: writes what the plugin kit has to know of the messages, from the code that sends them. `panels.ts` says which panel each value belongs
//! to. `states.ts` holds one message of each kind, with every value and every field in it once filled and once empty, and TypeScript holds the kit's types to
//! them. So a field that is new, gone, renamed or of another kind is noticed: here by the compiler or by `filled`, and there by `npm test`.

use std::path::PathBuf;

use host::core::ALWAYS_READ;
use host::plugins::{OF_THE_ENGINE, PANELS};
use reader::analysis::ALL;
use types::protocol::Hello;
use types::protocol::send::{self, Everything};
use types::{
    Accepted, ChannelWindow, CharacterInfo, Data, Description, DraggedItem, Equipment, EquipmentNumbers, Event, Fact, Fitting, GainKind, GainLine, Gender, Inventory, Json, Map,
    MapTitle, Object, PlayerShop, PlayerShopRow, ReadArea, Shop, ShopItem, Slot, Snapshot, Stat, ToSell, UnreadPart, Value,
};

use crate::look_files::{words_of, write_or_check};

pub const HELP: &str = "leafpeek-dev kit-states [--copy <repository>] [--check]
    Writes web/plugin-kit/src/panels.ts and web/plugin-kit/test/answers/states.ts: which panel each value belongs to, and messages with every value, by which the
    kit's types are checked. Run it after a change of what a plugin is sent. With --check it writes nothing, and fails when a file is not what it would write.";

const NOTICE: &str = "// Written by `cargo dev kit-states` from what LeafPeek sends. Never edit this by hand: run the command.";

fn text(text: &str) -> String {
    text.to_owned()
}

fn stats() -> Vec<Stat> {
    vec![Stat { name: text("Weapon Attack"), total: 12, added: 2 }]
}

/// The value of each name, with everything in it.
fn full() -> Vec<(&'static str, Value)> {
    let place = Some((5, 156, 199, 36));
    let item = ShopItem { name: text("Red Potion"), price: 50, count: Some(3), id: Some(2_000_000), place };
    let row = PlayerShopRow { name: text("Red Potion"), id: Some(2_000_000), category: Some("Use".into()), count: 2, per_bundle: 100, price: 5000, sold: false, place };
    let shop = PlayerShop {
        title: Some(text("a made-up shop")),
        seller: Some(text("MadeUp")),
        rows: vec![Some(row), None],
        first_row_visible: Some(true),
        last_row_visible: Some(false),
        scroll_position: Some(4),
        covered: vec![None, Some(true)],
        price_end_covered: vec![false, false],
        text_in_view: vec![true, false],
        own_open: Some(true),
        buy_item: true,
        seller_unread: Some("covered".into()),
        seller_letters: vec![(text("M"), 7)],
        seller_info: true,
    };
    let slot = Slot {
        name: Some(text("Red Potion")),
        count: Some(3),
        id: Some(2_000_000),
        empty: false,
        place,
        covered: Some(false),
        could_be: vec![text("Red Potion"), text("Orange Potion")],
    };
    let requirements = ["level", "str", "dex", "int", "luk", "fame"].map(|name| (text(name), 10)).into();
    let equipment = Equipment { kind: text("One-handed Sword"), attack_speed: Some(text("Fast")), requirements, jobs: vec![text("Warrior")], stats: stats(), enhancements: 7 };
    let description = Description { name: text("Sword"), improved: 1, gender: Some(Gender::M.into()), id: Some(1_302_000), equipment: Some(equipment), place, at_edge: false };
    let numbers = EquipmentNumbers {
        stats: Some(stats()),
        enhancements: Some(7),
        kind: Some(text("One-handed Sword")),
        name: Some(text("Sword")),
        improved: Some(1),
        gender: Some(Gender::F.into()),
        place: (1, 2, 3, 4),
        at_edge: true,
        mouse: Some((8, 9)),
    };
    let line = |kind: GainKind| Some(GainLine { kind: kind.into(), amount: 1, item: text("Red Potion"), category: text("use"), strength: 0.5, drawn: true });
    let dragged = DraggedItem {
        hand: Some("closed".into()),
        mouse: Some(3),
        tab: Some("use".into()),
        part: Some(text("whole")),
        description: false,
        described: Some(text("------0a0b0c")),
        fits: vec![Fitting { slot: 3, picture: text("------0a0b0c") }],
        unknown: vec![4],
    };
    vec![
        ("level", Value::Whole(12)),
        ("exp", Value::Whole(345)),
        ("exp_percent", Value::Fraction(41.25)),
        ("exp_format", Value::Text(text("number_and_percent"))),
        ("hp", Value::Whole(50)),
        ("hp_max", Value::Whole(60)),
        ("mp", Value::Whole(70)),
        ("mp_max", Value::Whole(80)),
        ("job", Value::Text(text("Fighter"))),
        ("character_name", Value::Text(text("MadeUpI"))),
        ("character_name_folded", Value::Text(text("MadeUpl"))),
        ("server", Value::Text(text("Windia"))),
        ("channel", Value::Whole(4)),
        ("channel_window", Value::ChannelWindow(ChannelWindow { server: "Windia".into(), channel: 4 })),
        ("map", Value::Map(Map { id: 100_000_000, name: text("Henesys"), street: text("Victoria Road"), region: text("Victoria Island"), town: true })),
        ("minimap_edge", Value::Whole(150)),
        ("minimap_bottom", Value::Whole(160)),
        ("gain_lines", Value::Gains(vec![line(GainKind::Exp), line(GainKind::PartyExp), line(GainKind::Mesos), line(GainKind::Item), None])),
        ("gain_unread", Value::Places(vec![4])),
        (
            "shop",
            Value::Shop(Shop {
                stock: vec![Some(item.clone()), None],
                own: vec![Some(item)],
                own_tab: Some("use".into()),
                buy_back: Some(false),
                mesos: Some(900),
                covered: vec![None, Some(true), None],
            }),
        ),
        ("player_shop", Value::PlayerShop(shop)),
        ("to_sell", Value::ToSell(ToSell { bundle: Some(true), room: (30, 40) })),
        ("character_info", Value::CharacterInfo(CharacterInfo { seller: Some(text("MadeUp")), answer: "same".into() })),
        ("dragged_item", Value::DraggedItem(dragged)),
        ("inventory", Value::Inventory(Inventory { tab: Some("use".into()), slots: vec![slot], mesos: Some(900) })),
        ("inventory_part", Value::Text(text("whole"))),
        ("descriptions", Value::Descriptions(vec![description])),
        ("equipment_numbers", Value::EquipmentNumbers(vec![numbers])),
    ]
}

/// The same with nothing in each field that can hold nothing, and in the other form of a value that has two.
fn empty() -> Vec<(&'static str, Value)> {
    let row = PlayerShopRow { name: text("Leaf"), id: None, category: None, count: 0, per_bundle: 1, price: 1, sold: true, place: None };
    let shop = PlayerShop {
        title: None,
        seller: None,
        rows: vec![Some(row)],
        first_row_visible: None,
        last_row_visible: None,
        scroll_position: None,
        covered: vec![None],
        price_end_covered: vec![true],
        text_in_view: vec![true],
        own_open: None,
        buy_item: false,
        seller_unread: None,
        seller_letters: Vec::new(),
        seller_info: false,
    };
    let equipment = Equipment { kind: text("Hat"), attack_speed: None, requirements: Vec::new(), jobs: Vec::new(), stats: Vec::new(), enhancements: 0 };
    let described = |equipment| Description { name: text("Leaf"), improved: 0, gender: None, id: None, equipment, place: None, at_edge: true };
    let numbers = EquipmentNumbers { stats: None, enhancements: None, kind: None, name: None, improved: None, gender: None, place: (1, 2, 3, 4), at_edge: false, mouse: None };
    let item = ShopItem { name: text("Leaf"), price: 1, count: None, id: None, place: None };
    let info = |answer: &'static str| Value::CharacterInfo(CharacterInfo { seller: None, answer: answer.into() });
    vec![
        ("map", Value::MapTitle(MapTitle { street: text("Hidden Street"), name: text("A Cave"), ids: vec![1, 2], id: () })),
        ("shop", Value::Shop(Shop { stock: Vec::new(), own: vec![Some(item)], own_tab: None, buy_back: None, mesos: None, covered: vec![None] })),
        ("player_shop", Value::PlayerShop(shop)),
        ("to_sell", Value::ToSell(ToSell { bundle: None, room: (0, 0) })),
        ("character_info", info("not_enough")),
        ("dragged_item", Value::DraggedItem(DraggedItem::default())),
        ("inventory", Value::Inventory(Inventory { tab: None, slots: vec![Slot { empty: true, ..Slot::default() }], mesos: None })),
        ("inventory_part", Value::Whole(15)),
        ("descriptions", Value::Descriptions(vec![described(None), described(Some(equipment))])),
        ("equipment_numbers", Value::EquipmentNumbers(vec![numbers])),
    ]
}

/// An error for a value that LeafPeek gives and `full` does not have, or the other way round.
fn filled(values: &[(&'static str, Value)]) -> Result<(), String> {
    let given: Vec<&str> = ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces().iter().copied()).chain(OF_THE_ENGINE).collect();
    let has = |name: &str| values.iter().any(|(own, _)| *own == name);
    match given.iter().find(|name| !has(name)).or_else(|| values.iter().map(|(name, _)| name).find(|name| !given.contains(name))) {
        Some(name) => Err(format!("the value {name} is only in LeafPeek, or only in rust/dev/src/kit_states.rs: `full` there has to have each")),
        None => Ok(()),
    }
}

fn snapshot(values: Vec<(&'static str, Value)>, visible: bool) -> Snapshot {
    Snapshot(values.into_iter().map(|(name, value)| (name, Accepted { value: Some(value), read_at: 7.5, visible })).collect())
}

fn messages() -> Result<Vec<Json>, String> {
    let all = full();
    filled(&all)?;
    let area = ReadArea { x: 1, y: 2, width: 3, height: 4, reason: "covered", scale: 2, down: 0, across: 0, browser: false, exact: true };
    let facts = vec![("box", Fact::Whole(1)), ("stat", Fact::Word("STR"))];
    let unread = [
        UnreadPart { reader: "descriptions", part: "stat", code: "value_unread", facts, place: Some((1, 2, 3, 4)) },
        UnreadPart { reader: "level_badge", part: "bar", code: "another_scale", facts: Vec::new(), place: None },
    ];
    let (all, empty) = (snapshot(all, true), snapshot(empty(), false));
    let state =
        send::State { time: 8.25, picture_time: Some(8.0), new_picture_time: Some(7.5), values: &all, areas: &[("shop", area)], scale: 2, text_size: 1.25, unread: &unread };
    let old = send::State { picture_time: None, new_picture_time: None, values: &empty, areas: &[], unread: &[], ..state };
    let settings = Object::new().with("a_text", "x").with("a_number", 1.5).with("a_choice", true);
    let hello = |settings: Object, leafpeek: Option<String>, development| Hello { leafpeek, data_folder: text("/made/up"), settings, development, ..Hello::default() };
    let event =
        Event { kind: "level_up", stint: 1, time: 8.25, sequence: 3, data: vec![("old", Data::Whole(12)), ("new", Data::Whole(13)), ("across_gap", true.into())], frequent: false };
    Ok(vec![
        send::hello(&hello(settings.clone(), Some(text("0.5.0")), true)),
        send::hello(&hello(Object::new(), None, false)),
        send::event(&event),
        send::state(&state, &Everything),
        send::state(&old, &Everything),
        send::now(&send::Now { to_show: state, look: true }, &Everything),
        send::click("a"),
        send::input("a", "typed"),
        send::page("a", 5),
        send::handed(Json::Null),
        send::settings(settings),
        send::goodbye(),
    ])
}

type Named = (&'static str, Vec<&'static str>);

/// Each of these names once, with the panels that it belongs to. A panel that every plugin gets does not count.
fn by_panel(names: impl Iterator<Item = (&'static str, &'static str)>) -> Vec<Named> {
    let mut found: Vec<Named> = Vec::new();
    for (panel, name) in names {
        let counts = (!ALWAYS_READ.contains(&panel)).then_some(panel);
        match found.iter_mut().find(|(own, _)| *own == name) {
            Some((_, panels)) => panels.extend(counts.filter(|panel| !panels.contains(panel))),
            None => found.push((name, counts.into_iter().collect())),
        }
    }
    found
}

/// The values of which a change is an event, as `engine::state` goes through them: all that are accepted together, and each other one whose definition does not say no.
fn announced() -> Vec<&'static str> {
    let together: Vec<&str> = ALL.iter().flat_map(|panel| panel.checks()).flat_map(|group| group.values()).copied().collect();
    let quiet: Vec<&str> = ALL.iter().flat_map(|panel| panel.values()).filter(|one| !one.announced).map(|one| one.name).collect();
    let mut found = Vec::new();
    for name in ALL.iter().flat_map(|panel| panel.readers()).flat_map(|reader| reader.produces()).copied() {
        if !found.contains(&name) && (together.contains(&name) || !quiet.contains(&name)) {
            found.push(name);
        }
    }
    found
}

fn panels() -> String {
    let list = |names: &[&str]| Json::from(names.iter().map(|&name| name.into()).collect::<Vec<Json>>()).written();
    let table = |what: Vec<Named>| what.into_iter().map(|(name, panels)| format!("  {name}: {},\n", list(&panels))).collect::<String>();
    let readers = || ALL.iter().flat_map(|panel| panel.readers().iter().map(|reader| (panel.name(), *reader)));
    let mut values = by_panel(readers().flat_map(|(panel, reader)| reader.produces().iter().map(move |value| (panel, *value))));
    values.extend(OF_THE_ENGINE.map(|name| (name, Vec::new())));
    let mut found = format!(
        "{NOTICE}\nimport type {{ Values }} from \"./values.js\";\n\n/** What a manifest can name under `reads`. */\nexport const PANELS: readonly string[] = {};\n",
        list(&PANELS)
    );
    found += &format!(
        "\n/** The panels to which each value belongs; none for what every plugin gets. */\nexport const PANELS_OF_VALUES: Readonly<Record<keyof Values, readonly string[]>> = {{\n{}}};\n",
        table(values)
    );
    found += &format!("\n/** The values of which a change is told, as `value_changed`. */\nexport const ANNOUNCED: readonly string[] = {};\n", list(&announced()));
    found
        + &format!(
            "\n/** The same for each reader that says what does not read. */\nexport const PANELS_OF_READERS: Readonly<Record<string, readonly string[]>> = {{\n{}}};\n",
            table(by_panel(readers().map(|(panel, reader)| (panel, reader.name()))))
        )
}

/// True when both were written, or with `--check` when nothing has to be.
pub fn run(words: &[String]) -> Result<bool, String> {
    let (top, check) = words_of(words, "kit-states", HELP)?;
    let messages: String = messages()?.iter().map(|message| format!("  {},\n", message.written())).collect();
    let states = format!("{NOTICE}\nimport type {{ ToPlugin }} from \"../../src/protocol.js\";\n\nexport const MESSAGES: ToPlugin[] = [\n{messages}];\n");
    let made: Vec<(PathBuf, String)> = vec![("web/plugin-kit/src/panels.ts".into(), panels()), ("web/plugin-kit/test/answers/states.ts".into(), states)];
    write_or_check(&top, made, check, "LeafPeek", "kit-states")
}
