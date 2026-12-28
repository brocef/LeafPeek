//! What is made from look.json is what `leafpeek-dev look` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const FILES: [&str; 7] = [
    "leafpeek/look/look.json",
    "leafpeek/look/look.css",
    "leafpeek/look/mark.svg",
    "docs/look.md",
    "web/library/look/look.json",
    "web/library/look/look.css",
    "web/library/look/mark.svg",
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
    assert_eq!((well, said.matches("not what look.json gives").count()), (false, 6), "{said}");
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
