//! The overlay's log keeps no player's name, no shop's title and no chat, whatever the page sends. It has a file of its own, since it hears what breaks off anywhere in
//! the program.

#![allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing)]

mod made;

use made::page::{PAGE, Page, code_in};
use made::{Folder, Given, flat, run_on, words};
use system::{Action, Shape};

// All made up. No other text has the first four letters of any of these words, and some of them are written otherwise where a text is escaped.
const SELLER: &str = "Qwörmby Vexqrell";
const BUYER: &str = "Dqünstoke Okkwavim";
const TITLE: &str = "Zqörblatt Trjinkorium";
const CHAT: &str = "Wjuzzlefen frqobnicates Hjéxagloom";
const PARTY: [&str; 2] = ["Mjïrthagon", "Pljinkettsby"];

/// The words of all that is told here that stand in this text, however they are written: a name can be cut to its first four letters, in capitals, without its second
/// word, or with its letters beyond ASCII escaped, as in JSON, in Rust, as bytes or in an address.
fn names_in(text: &str) -> Vec<&'static str> {
    let plain = |text: &str| text.to_lowercase().replace('\\', ""); // what is escaped twice has more of them
    let text = plain(text);
    let words = [SELLER, BUYER, TITLE, CHAT].into_iter().chain(PARTY).flat_map(str::split_whitespace);
    words.filter(|word| starts_of(word).iter().any(|start| text.contains(&plain(start)))).collect()
}

/// The first four letters of a word, in each way in which they can be written.
fn starts_of(word: &str) -> [String; 5] {
    let start: String = word.chars().take(4).collect();
    let in_an_address = start.bytes().map(|byte| if byte.is_ascii() { char::from(byte).to_string() } else { format!("%{byte:02x}") }).collect();
    let in_json = python::json::quoted(&start, true).trim_matches('"').to_owned();
    [in_json, start.escape_default().to_string(), start.as_bytes().escape_ascii().to_string(), in_an_address, start]
}

/// A view with the names wherever a page can put them, also where they cannot be drawn. Without `title`, which every page sends, the overlay refuses it.
fn view(title: &str) -> String {
    let row = |piece: String| format!(r#"{{"type": "row", "pieces": [{piece}]}}"#);
    let panel = [
        row(format!(r#"{{"text": "{SELLER}"}}"#)),
        row(format!(r#"{{"button": "{BUYER}", "id": "{BUYER}"}}"#)),
        row(format!(r#"{{"text": "{TITLE}", "{SELLER}": 1}}"#)),
        format!(r#"{{"type": "{SELLER}", "text": "{SELLER}"}}"#),
        format!(r#"{{"type": "notice", "text": "{CHAT}", "tone": "{SELLER}"}}"#),
    ];
    let shapes = [
        format!(r#"{{"shape": "label", "x": 9, "y": 9, "text": "{}", "colour": "{SELLER}"}}"#, PARTY[0]),
        format!(r#"{{"shape": "{SELLER}", "x": 9}}"#),
        format!(r#"{{"shape": "outline", "x": "{SELLER}", "y": 9, "width": 9, "height": 9}}"#),
    ];
    let (panel, shapes) = (panel.join(", "), shapes.join(", "));
    let plugin = format!(r#"{{"name": "market_analyzer", "{title}": "Market Analyzer", "on": true, "problem": "", "panel": [{panel}], "shapes": [{shapes}]}}"#);
    let notices = format!(r#"[{{"text": "{} left", "tone": "warning"}}]"#, PARTY[1]);
    format!(r#"{{"scale": 1, "picture": [1366, 768], "text_size": 1.0, "notices": {notices}, "plugins": [{plugin}]}}"#)
}

/// The page sends drawings with the names: one that is drawn, one that is refused, one at which the canvas breaks, and a message that breaks off within a name.
#[test]
fn the_log_keeps_no_names_shop_titles_or_chat() {
    let folder = Folder::new();
    let run = run_on(&folder.0, &["--page", PAGE, "--port", "0"], Given { hear_breaks: |say| types::broke::hear(say), ..Given::default() });
    let everything = |shapes: &[Shape]| names_in(&words(shapes)).len() == 11;
    let mut page = Page::joins(run.port(), "code", &code_in(&run.line()));
    page.views(&view("title"));
    let shapes = run.screen.until("not every name is drawn", everything);
    let click = |shape: &Shape| if let Shape::Button(button) = shape { Some(button.action.clone()) } else { None };
    let click = flat(&shapes).into_iter().filter_map(click).find(|action| matches!(action, Action::FromPlugin(_))).unwrap();
    run.screen.act(click);
    while !page.hears().written().contains(python::json::quoted(BUYER, true).trim_matches('"')) {} // the click reaches the page

    page.views(&view("no title"));
    run.screen.sees("KeyError: 'title'");
    page.views(&view("title"));
    run.screen.until("not every name is drawn again", everything);
    *run.screen.breaks.lock().unwrap() = Some(|text| !names_in(text).is_empty());
    run.screen.sees("LeafPeek: it broke at overlay-program/tests/made/mod.rs:");
    *run.screen.breaks.lock().unwrap() = None;
    run.screen.until("not every name is drawn after the failure", everything);
    let whole = view("title");
    page.sends(&format!(r#"{{"type": "view", "view": {}"#, &whole[..whole.find("mby").unwrap()]));
    run.screen.sees("The page in your browser says nothing.");
    page.rest();
    let errors = run.errors.clone();
    run.stop();

    let (log, errors) = (folder.text("logs/overlay.log"), errors.lock().unwrap().clone());
    for told in ["could not be made: KeyError at Screen::shapes", "could not be made: it broke at overlay-program/tests/made/mod.rs:"] {
        assert!(log.contains(told) && errors.contains(told), "{told:?} is not told:\n{log}\n{errors}");
    }
    assert_eq!(std::fs::read_dir(folder.0.join("logs")).unwrap().count(), 1);
    assert!(names_in(&log).is_empty(), "overlay.log names {:?}:\n{log}", names_in(&log));
    assert!(names_in(&errors).is_empty(), "{errors}");
}
