//! Whose drawing it is: a plugin that was loaded from a file has the sign on its card, on its chip, in the settings window and in what is told of its problem, and
//! LeafPeek's own have none of it.

#![allow(clippy::unwrap_used, clippy::panic, clippy::indexing_slicing)]

use std::sync::Arc;

use around::given::{CoreLog, Line};
use leafpeek_screen::{Answer, Around, Opens, Screen, Tells};
use overlay::settings::OverlaySettings;
use overlay::{Ask, Sizes};
use system::{Action, Button, Event, Shape, Target, Text, WindowAction};
use types::{Json, Object};

struct Nobody;

impl CoreLog for Nobody {
    fn take(&self, _: Line) {}
}

impl Opens for Nobody {
    fn local(&self) -> bool {
        true
    }

    fn page(&self) -> bool {
        false
    }

    fn of(&self, _: &str, _: &str) -> Result<Answer, String> {
        Err("nothing opens here".to_owned())
    }

    fn open(&self, _: system::place::Target, _: Tells) {}
}

/// 40 letters, as many as a title may have.
const LONG: &str = "A plugin whose title is as long as it is";

/// 40 letters each, as wide as they are high.
const KOREAN: &str = "가나다라마바사아자차가나다라마바사아자차가나다라마바사아자차가나다라마바사아자차";
const CHINESE: &str = "天地玄黄宇宙洪荒天地玄黄宇宙洪荒天地玄黄宇宙洪荒天地玄黄宇宙洪荒天地玄黄宇宙洪荒";
const WIDE: &str = "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW";

/// One plugin with a card, and the view round it.
struct Given {
    title: &'static str,
    short: Json,
    from: Option<&'static str>,
    numbered: bool,
    problem: &'static str,
}

const MARKET: Given = Given { title: "Market Analyzer", short: Json::Null, from: Some("file"), numbered: true, problem: "" };

impl Given {
    fn view(&self) -> Json {
        let part = Json::parse(r#"{"type": "row", "pieces": [{"text": "some EXP"}]}"#).unwrap();
        let mut plugin = Object::new().with("name", "market_analyzer").with("title", self.title).with("short_title", self.short.clone()).with("on", self.problem.is_empty());
        if let Some(from) = self.from {
            plugin.set("from", from);
        }
        let plugin = plugin.with("problem", self.problem).with("groups", Vec::<Json>::new()).with("panel", vec![part]).with("shapes", Vec::<Json>::new());
        let mut view = Object::new().with("picture", vec![Json::from(1366), 768.into()]).with("scale", 1);
        if self.numbered {
            view.set("elements", 1);
        }
        view.with("plugins", vec![Json::from(plugin)]).into()
    }
}

struct Seen {
    card: Option<Button>,
    chip: Button,
    /// Everything in the settings window: its texts, and its buttons.
    window: (Vec<Text>, Vec<Button>),
    /// The texts outside of buttons and of the window.
    told: Vec<String>,
}

/// A W is as wide as it is high.
fn width(text: &str, size: f64) -> f64 {
    text.chars()
        .map(|letter| {
            if letter == 'W' || letter >= '\u{1100}' && letter != '…' && letter != '▸' {
                1.0
            } else if letter.is_uppercase() {
                0.75
            } else {
                0.6
            }
        })
        .sum::<f64>()
        * size
}

fn seen(given: &Given) -> Seen {
    let around = Around {
        send: Box::new(|_| ()),
        capture: None,
        opens: Box::new(Nobody),
        pixels: None,
        log: Arc::new(Nobody),
        clock: Arc::new(|| 0.0),
        time: Arc::new(|| 0.0),
        ahead: Box::new(|_| Some(0)),
    };
    let mut screen = Screen::new(around, OverlaySettings::unkept());
    screen.act(&Event::Pressed(Action::OpenSettings));
    let ask = Ask { measure: &|text, size, _, _| width(text, size), pointer: &|| None };
    let mut seen = Seen { card: None, chip: Button::new(0.0, 0.0, 0.0, 0.0, "", Action::Nothing), window: Default::default(), told: Vec::new() };
    for shape in screen.shapes(&given.view(), &[], &ask).unwrap() {
        match shape {
            Shape::Button(button) if matches!(button.action, Action::Fold(_)) => seen.card = Some(button),
            Shape::Button(button) if matches!(button.action, Action::ShowOrHide(_) | Action::SettingsAt(_)) => seen.chip = button,
            Shape::Text(text) => seen.told.push(text.text),
            Shape::Dialog(dialog) => {
                for shape in dialog.contents {
                    match shape {
                        Shape::Button(button) => seen.window.1.push(button),
                        Shape::Text(text) => seen.window.0.push(text),
                        _ => {}
                    }
                }
            }
            _ => {}
        }
    }
    seen
}

fn texts(button: &Button) -> Vec<&Text> {
    button.drawn.iter().filter_map(|shape| if let Shape::Text(text) = shape { Some(text) } else { None }).collect()
}

/// How often the sign, the words in the settings window, and Report issue are there.
fn signs(seen: &Seen) -> [usize; 5] {
    let sign = |button: Option<&Button>| button.map_or(0, |button| texts(button).iter().filter(|text| text.text == "file").count());
    let row = seen.window.1.iter().filter(|button| button.text.contains("file · ")).count();
    let loaded = seen.window.0.iter().filter(|text| text.text == "Loaded from a file").count();
    let report = |button: &&Button| matches!(&button.action, Action::Window(WindowAction::Open { what: Target::Report, owner }) if owner != "core");
    [sign(seen.card.as_ref()), sign(Some(&seen.chip)), row, loaded, seen.window.1.iter().filter(report).count()]
}

const STRANGER: [usize; 5] = [1, 1, 1, 1, 0];
const OWN: [usize; 5] = [0, 0, 0, 0, 1];

#[test]
fn one_from_a_file_has_the_words_and_no_report_and_leafpeek_s_own_the_other_way_round() {
    // The same plugin each time, so only `from` makes the difference. A view that says its number and not this is taken for the worse; one of 0.4.0 says neither
    for (from, numbered, wanted) in [
        (Some("file"), true, STRANGER),
        (Some("leafpeek"), true, OWN),
        (Some("elsewhere"), true, STRANGER),
        (Some("file"), false, STRANGER),
        (None, true, STRANGER),
        (None, false, OWN),
    ] {
        let seen = seen(&Given { from, numbered, ..MARKET });
        assert_eq!(signs(&seen), wanted, "{from:?}, {numbered}");
        // LeafPeek's own Report issue stays
        assert!(seen.window.1.iter().any(|button| matches!(&button.action, Action::Window(WindowAction::Open { what: Target::Report, owner }) if owner == "core")));
    }
}

/// The sign stands first, whole, and beside the title, however long that is and whatever is in it.
#[test]
fn no_title_pushes_the_sign_out_or_lies_on_it() {
    assert_eq!(LONG.chars().count(), 40);
    // The last one is wider than a card may be
    for title in ["M", "Market Analyzer", LONG, "A PLUGIN IN CAPITALS THAT GOES ON AND ON", "file", "עוזר", WIDE, KOREAN, CHINESE] {
        let seen = seen(&Given { title, ..MARKET });
        if title != "file" {
            assert_eq!(signs(&seen), STRANGER, "{title}"); // that one has the word twice on each
        }
        let card = seen.card.unwrap();
        for button in [&card, &seen.chip] {
            let mut all = texts(button);
            all.sort_by(|one, next| one.x.total_cmp(&next.x));
            assert_eq!(all[0].text, "file", "{title}");
            let ends = |text: &Text| text.x + width(&text.text, text.size);
            assert!(button.x < all[0].x && all.windows(2).all(|two| ends(two[0]) < two[1].x), "{title}: {all:?}");
            assert!(all.iter().all(|text| ends(text) <= button.x + button.width), "{title}: {all:?}");
            assert!(button.text.starts_with("file · "), "{title}"); // where a canvas or a log has only the text
        }
        let row = seen.window.1.iter().find(|button| button.text.contains("file · ")).unwrap();
        assert!(row.text.starts_with("▸ file · "), "{row:?}");
        assert!(width(&row.text, row.size) + width(&row.detail, row.size) < row.width, "{row:?}");
    }
}

#[test]
fn the_sign_is_smaller_and_quieter_than_the_title() {
    let seen = seen(&MARKET);
    let card = seen.card.unwrap();
    let [name, sign] = ["Market Analyzer", "file"].map(|words| *texts(&card).iter().find(|text| text.text == words).unwrap());
    let quiet = look::Named::Lichen.look();
    assert_eq!((sign.colour.red, sign.colour.green, sign.colour.blue), (quiet.red, quiet.green, quiet.blue));
    assert!(sign.size < name.size && sign.colour != name.colour);
    assert_eq!(sign.size, Sizes::new(1.0, 1.0).font(look::Step::Caption).size);
}

/// As the settings window names it, in the notice too.
#[test]
fn what_is_told_of_a_problem_says_that_the_plugin_is_from_a_file() {
    for (problem, told) in [("Market Analyzer stopped", "file · Market Analyzer stopped"), ("it stopped", "file · Market Analyzer: it stopped")] {
        let stranger = seen(&Given { problem, ..MARKET });
        assert!(stranger.told.contains(&told.to_owned()), "{:?}", stranger.told);
        assert!(stranger.window.0.iter().any(|text| text.text == told), "{:?}", stranger.window.0);
        let own = seen(&Given { problem, from: Some("leafpeek"), ..MARKET });
        assert!(own.told.contains(&problem.to_owned()), "{:?}", own.told);
        assert!(own.window.0.iter().any(|text| text.text == format!("Market Analyzer: {problem}")));
    }
}

/// In the settings window's list, for a plugin that is on and for one that is off with a problem: the title and what stands at the right have the row to themselves, with room between.
#[test]
fn a_row_of_the_list_holds_its_title_and_its_state_whatever_the_letters() {
    for title in ["M", LONG, "A PLUGIN IN CAPITALS THAT GOES ON AND ON", WIDE, KOREAN, CHINESE] {
        for problem in ["", "it stopped", "A LONG PROBLEM IN CAPITALS THAT GOES ON AND ON", WIDE, KOREAN, CHINESE] {
            let seen = seen(&Given { title, problem, ..MARKET });
            let row = seen.window.1.iter().find(|button| button.text.starts_with("▸ file · ")).unwrap();
            let [name, state] = [&row.text, &row.detail].map(|text| width(text, row.size));
            // 4 pixels at each side, and 13 between
            assert!(name + state + 8.0 + 13.0 <= row.width, "{row:?}");
            assert!(if problem.is_empty() { row.detail == "on" } else { row.detail.starts_with("off: ") }, "{row:?}");
            assert_eq!(row.text.ends_with('…'), title != "M" && width(&format!("▸ file · {title}"), row.size) + state + 21.0 > row.width, "{row:?}");
        }
    }
}
