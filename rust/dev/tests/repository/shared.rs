//! The files of examples that the program and the web library both read, so that the two ends agree: `tests/ui_parts/` (a plugin's drawing), `tests/overlay_link/`
//! (the overlay's proofs), and the drawings that the web tests show in a browser. The web library's own tests read the same files. No file is a copy.
//!
//! In place of `test_ui_parts_host.py`, `test_ui_parts_display.py` and `test_page_link.py`, where they read these files. What the page's server answers,
//! `tests/web_cases/answers.json`, is asked of the whole program in `rust/leafpeek/tests/run.rs`, the marks of the tones in `rust/overlay/src/tone.rs`, and the
//! clocks, which need the zones of the system, in `rust/leafpeek/src/zone.rs`.

use host::plugins::Drawing;
use server::page_link;
use types::ui::{self, Number, format};
use types::{Json, Object, ToJson};

use crate::{read, top};

fn file(name: &str) -> Json {
    Json::parse(&read(&top().join("tests").join(name))).unwrap_or_else(|_| panic!("{name} is no JSON"))
}

fn of<'a>(json: &'a Json, name: &str) -> &'a Json {
    json.get(name).unwrap_or(&Json::Null)
}

fn cases(json: &Json, name: &str) -> Vec<Json> {
    let found = of(json, name).list().unwrap_or_default().to_vec();
    assert!(!found.is_empty(), "there are no {name}");
    found
}

fn text<'a>(json: &'a Json, name: &str) -> &'a str {
    of(json, name).text().unwrap_or_else(|| panic!("no text {name}"))
}

/// The same with these where it has none.
fn with(json: &Json, more: &[(&str, Json)]) -> Json {
    let mut all = json.object().unwrap().clone();
    for (name, value) in more {
        if all.get(name).is_none() {
            all.set(*name, value.clone());
        }
    }
    all.into()
}

/// As both sides see JSON: the order of an object's fields does not count, and 1.0 is 1.
fn alike(one: &Json, other: &Json) -> bool {
    match (one, other) {
        (Json::Object(one), Json::Object(other)) => one.len() == other.len() && one.iter().all(|(name, value)| other.get(name).is_some_and(|there| alike(value, there))),
        (Json::List(one), Json::List(other)) => one.len() == other.len() && one.iter().zip(other).all(|(one, other)| alike(one, other)),
        _ => one == other || one.number().zip(other.number()).is_some_and(|(one, other)| one == other),
    }
}

#[test]
fn the_host_makes_each_view_of_what_it_accepts() {
    let none = [("web_panel", Json::Null), ("overview", Json::Null), ("explains", Json::List(Vec::new()))];
    for case in cases(&file("ui_parts/valid.json"), "cases") {
        let made = Drawing::of(of(&case, "message"), &[]).unwrap_or_else(|why| panic!("{}: {why}", text(&case, "name"))).to_json();
        let wanted = with(of(&case, "view"), &none);
        assert!(alike(&made, &wanted), "{}:\n{}\n{}", text(&case, "name"), made.written(), wanted.written());
    }
}

#[test]
fn the_host_refuses_each_by_its_place_and_quotes_nothing() {
    for case in cases(&file("ui_parts/refused.json"), "cases") {
        let (name, place) = (text(&case, "name"), text(&case, "place"));
        let why = Drawing::of(of(&case, "message"), &[]).err().unwrap_or_else(|| panic!("{name} is taken"));
        let begins = if place.is_empty() { String::new() } else { format!("{place}: ") };
        assert!(why.starts_with(&begins), "{name}: {why}");
        match of(&case, "marker") {
            Json::Text(marker) => assert!(!why.contains(marker.as_str()), "{name}: {why}"),
            Json::HalfLetter(_) => {} // a text of Rust cannot hold it
            other => panic!("{name}: {other:?} is no marker"),
        }
    }
}

#[test]
fn a_display_reads_each_drawing_as_the_web_library_does() {
    let none = [("web_panel", Json::Null), ("overview", Json::Null)];
    for case in cases(&file("ui_parts/display.json"), "cases") {
        let (made, wanted) = (ui::read(of(&case, "plugin"), &|_| None).to_json(), with(of(&case, "read"), &none));
        assert!(alike(&made, &wanted), "{}:\n{}\n{}", text(&case, "name"), made.written(), wanted.written());
    }
}

fn number(json: &Json) -> Number {
    json.whole().map(Number::Whole).or_else(|| json.number().map(Number::Fraction)).unwrap()
}

#[test]
fn numbers_prices_and_times_are_written_as_the_web_library_does() {
    let all = file("ui_parts/formats.json");
    for case in cases(&all, "numbers") {
        assert_eq!(format::number_text(number(of(&case, "number")), of(&case, "decimals").whole().unwrap().try_into().unwrap()), text(&case, "text"));
    }
    for case in cases(&all, "prices") {
        let price = number(of(&case, "price"));
        assert_eq!((format::short_price(price).as_str(), format::exact_price(price).as_str()), (text(&case, "text"), text(&case, "exact")));
    }
    for case in cases(&all, "price_ranges") {
        let ends = cases(&case, "price_range");
        assert_eq!(format::price_range_text(number(&ends[0]), number(&ends[1]), of(&case, "approx").truth().unwrap()), text(&case, "text"));
    }
    for case in cases(&all, "approx_prices") {
        assert_eq!(format::price_text(number(of(&case, "price")), of(&case, "approx").truth().unwrap()), text(&case, "text"));
    }
    for case in cases(&all, "ages") {
        assert_eq!(format::age_text(number(of(&case, "seconds"))), text(&case, "text"));
    }
}

#[test]
fn both_ends_of_the_overlay_s_connection_make_the_same_proofs() {
    for case in cases(&file("overlay_link/examples.json"), "examples") {
        let secret = page_link::read_back(text(&case, "secret")).unwrap();
        let port = of(&case, "port").whole().unwrap().try_into().unwrap();
        for word in ["overlay", "page", "key"] {
            assert_eq!(page_link::proof(&secret, word, text(&case, "address"), port, text(&case, "n"), text(&case, "m")), text(&case, word), "{word}");
        }
    }
}

/// Without the items of table cells, whose name the host turns into the number of an icon.
fn without_items(json: &Json) -> Json {
    match json {
        Json::Object(all) => all.iter().filter(|(name, _)| *name != "item").map(|(name, value)| (name, without_items(value))).collect::<Object>().into(),
        Json::List(all) => all.iter().map(without_items).collect(),
        other => other.clone(),
    }
}

/// The drawings that the web tests show in a browser are kept from the plugins as Python drew them, and the books hold Rust's plugins to the same. Here: the host
/// takes each one and changes nothing in it but the items, so that the browser is shown what LeafPeek could send.
#[test]
fn the_drawings_shown_to_a_browser_are_ones_that_the_host_would_send() {
    let (page, cards) = (file("data/market-page.json"), file("data/overview-cards.json"));
    let pages = page.object().unwrap().iter().map(|(name, parts)| (name.to_owned(), "web_panel", parts));
    let states = |plugin: &'static str| of(&cards, plugin).object().unwrap().iter().map(move |(name, parts)| (format!("{plugin}, {name}"), "overview", parts));
    let mut seen = 0;
    for (name, what, parts) in pages.chain(states("market_analyzer")).chain(states("progression_tracker")) {
        let message = with(&Json::parse(r#"{"type": "draw", "shapes": [], "panel": [], "data": null}"#).unwrap(), &[(what, parts.clone())]);
        let made = Drawing::of(&message, &[]).unwrap_or_else(|why| panic!("{name}: {why}")).to_json();
        let (made, sent) = (without_items(of(&made, what)), without_items(parts));
        assert!(alike(&made, &sent), "{name}:\n{}\n{}", made.written(), sent.written());
        seen += 1;
    }
    assert!(seen > 20, "{seen}");
}
