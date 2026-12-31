//! What is made from look.json is what `leafpeek-dev look` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const FILES: [&str; 8] = [
    "leafpeek/look/look.json",
    "leafpeek/look/look.css",
    "leafpeek/look/mark.svg",
    "docs/look.md",
    "web/library/look/look.json",
    "web/library/look/look.css",
    "web/library/look/mark.svg",
    "web/plugin-kit/src/look.ts",
];

fn look(words: &[&str], copy: &Folder) -> (bool, String) {
    let done = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg("look").args(words).arg("--copy").arg(&copy.0).output().unwrap();
    (done.status.success(), format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr)))
}

fn copied(name: &str) -> Folder {
    let copy = Folder::new(name);
    FILES.iter().for_each(|file| copy.write(file, read(&top().join(file))));
    copy
}

#[test]
fn every_file_made_from_the_look_is_current() {
    let (well, said) = look(&["--check"], &copied("look-now"));
    assert!(well, "{said}");
}

#[test]
fn a_changed_colour_is_found_and_the_command_writes_it_everywhere() {
    let copy = copied("look-changed");
    copy.write("leafpeek/look/look.json", read(&copy.0.join("leafpeek/look/look.json")).replacen("\"#17211E\"", "\"#102030\"", 1));
    let (well, said) = look(&["--check"], &copy);
    assert_eq!((well, said.matches("not what look.json gives").count()), (false, 7), "{said}");
    assert!(!read(&copy.0.join("leafpeek/look/look.css")).contains("#102030"), "--check has written");
    assert!(look(&[], &copy).0 && look(&["--check"], &copy).0);
    for file in FILES {
        assert!(read(&copy.0.join(file)).contains("#102030"), "{file}");
    }
}

#[test]
fn a_look_with_a_mistake_writes_nothing() {
    let copy = copied("look-wrong");
    copy.write("leafpeek/look/look.json", read(&copy.0.join("leafpeek/look/look.json")).replacen("\"#17211E\"", "\"dark\"", 1));
    let (well, said) = look(&[], &copy);
    assert!(!well && said.contains("a hex in capitals"), "{said}");
    assert_eq!(read(&copy.0.join("leafpeek/look/look.css")), read(&top().join("leafpeek/look/look.css")));
}

#[test]
fn without_the_document_or_with_a_key_written_twice_the_command_writes_nothing() {
    let copy = copied("look-no-document");
    copy.write("leafpeek/look/look.json", read(&copy.0.join("leafpeek/look/look.json")).replacen("\"#17211E\"", "\"#102030\"", 1));
    std::fs::remove_file(copy.0.join("docs/look.md")).unwrap();
    let (well, said) = look(&[], &copy);
    assert!(!well && said.contains("look.md"), "{said}");
    assert!(!copy.0.join("docs/look.md").exists() && !read(&copy.0.join("leafpeek/look/look.css")).contains("#102030"));

    let copy = copied("look-twice");
    copy.write("leafpeek/look/look.json", read(&copy.0.join("leafpeek/look/look.json")).replacen("\"canopy\":", "\"canopy\": \"#102030\", \"canopy\":", 1));
    let (well, said) = look(&[], &copy);
    assert!(!well && said.contains("look.json: ") && said.contains("canopy is written twice"), "{said}");
    assert_eq!(read(&copy.0.join("leafpeek/look/look.css")), read(&top().join("leafpeek/look/look.css")));
}

/// How much lighter one of two colours is, as the web's rules for readable text (WCAG 2) count it: from 1, the same, to 21, black on white.
fn contrast(one: look::Colour, other: look::Colour) -> f64 {
    let part = |value: u8| {
        let value = f64::from(value) / 255.0;
        if value <= 0.04045 { value / 12.92 } else { ((value + 0.055) / 1.055).powf(2.4) }
    };
    let light = |colour: look::Colour| 0.2126 * part(colour.red) + 0.7152 * part(colour.green) + 0.0722 * part(colour.blue);
    let (one, other) = (light(one) + 0.05, light(other) + 0.05);
    one.max(other) / one.min(other)
}

#[test]
fn text_can_be_read_on_what_lies_behind_it() {
    use look::{Named, Tone};
    let canopy = Named::Canopy.look();
    for (name, least) in [(Named::Vellum, 4.5), (Named::Lichen, 4.5), (Named::Lantern, 4.5), (Named::Moss, 3.0)] {
        assert!(contrast(name.look(), canopy) >= least, "{name:?}");
    }
    for tone in Tone::ALL {
        assert!(contrast(tone.look().colour, canopy) >= 6.0, "{tone:?}");
        for chip in (1..=3).filter_map(|strength| tone.chip(strength)) {
            assert!(contrast(chip.fill, chip.text) >= 4.5, "{tone:?}");
        }
    }
}

/// LeafPeek's own pages that take their colours from look.css.
const PAGES: [&str; 3] = ["leafpeek/tools/browser_check.html", "leafpeek/tools/browser_share.html", "leafpeek/host/web/panel.html"];
const LINK: &str = "<link rel=\"stylesheet\" href=\"/look.css\">";

/// The colours that a page writes itself: `#` and 3, 4, 6 or 8 hex digits, or one of CSS's functions for a colour.
fn own_colours(page: &str) -> Vec<String> {
    let mut found: Vec<String> = Vec::new();
    for (at, _) in page.match_indices('#') {
        let word: String = page[at + 1..].chars().take_while(|letter| letter.is_alphanumeric() || *letter == '_').collect();
        if [3, 4, 6, 8].contains(&word.len()) && word.chars().all(|letter| letter.is_ascii_hexdigit()) {
            found.push(format!("#{word}"));
        }
    }
    let small = page.to_ascii_lowercase();
    found.extend(["rgb(", "rgba(", "hsl(", "hsla("].into_iter().filter(|function| small.contains(function)).map(str::to_owned));
    found
}

/// The names of the look that a page asks for with `var(…)`, but for those that its script puts together.
fn asked_for(page: &str) -> Vec<&str> {
    page.split("var(").skip(1).filter_map(|rest| rest.split([')', ',']).next()).map(str::trim).filter(|name| !name.contains('$')).collect()
}

#[test]
fn the_pages_have_the_look_and_no_colour_of_their_own() {
    let css = read(&top().join("leafpeek/look/look.css"));
    let defined: Vec<&str> = css.lines().filter_map(|line| line.trim().split_once(':')).map(|(name, _)| name).filter(|name| name.starts_with("--")).collect();
    for file in PAGES {
        let page = read(&top().join(file));
        assert_eq!(page.matches(LINK).count(), 1, "{file}");
        assert!(page.find(LINK) < page.find("<style>"), "{file}");
        assert_eq!(own_colours(&page), Vec::<String>::new(), "{file}");
        let own: Vec<&str> = page.lines().filter_map(|line| line.trim().split_once(':')).map(|(name, _)| name).filter(|name| name.starts_with("--")).collect();
        let asked = asked_for(&page);
        assert!(!asked.is_empty(), "{file}");
        assert_eq!(asked.into_iter().filter(|name| !defined.contains(name) && !own.contains(name)).collect::<Vec<_>>(), Vec::<&str>::new(), "{file}");
    }
    assert_eq!(own_colours("a { color: #FFF; b: #12345678; c: RGBA(1, 2, 3, 0.5) } #view #12 #abcdefg"), ["#FFF", "#12345678", "rgba("]);
}

/// As the browser says it, by both ways of sending; and Chrome makes no large window smaller.
#[test]
fn the_share_s_page_sends_the_kind_of_share_and_asks_for_a_large_picture() {
    let page = read(&top().join("leafpeek/tools/browser_share.html"));
    for part in [
        "getDisplayMedia({video: {displaySurface: \"window\", width: {max: 8192}, height: {max: 8192}}, audio: false})",
        "const surface = track.getSettings().displaySurface;",
        "browser, surface, worker: true",
        "about.surface = surface;",
        "surface, pace: PACE_MS",
        "({origin, browser, surface, pace, again, visible} = m);",
    ] {
        assert!(page.contains(part), "{part}");
    }
}
