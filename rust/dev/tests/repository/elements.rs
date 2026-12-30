//! What is written from elements.json is what `leafpeek-dev elements` would write now.

use std::process::Command;

use crate::{Folder, read, top};

const SOURCE: &str = "rust/types/src/ui/elements.json";
const WRITTEN: [&str; 6] = [
    "rust/types/src/ui/check/words.rs",
    "web/plugin-kit/src/elements.d.ts",
    "web/library/src/overlay/elements.ts",
    "docs/plugins.md",
    "web/plugin-kit/src/limits.ts",
    "web/plugin-kit/src/described.ts",
];

fn elements(words: &[&str], copy: &Folder) -> (bool, String) {
    let done = Command::new(env!("CARGO_BIN_EXE_leafpeek-dev")).envs(system::keep_out::for_a_program()).arg("elements").args(words).arg("--copy").arg(&copy.0).output().unwrap();
    (done.status.success(), format!("{}{}", String::from_utf8_lossy(&done.stdout), String::from_utf8_lossy(&done.stderr)))
}

fn copied(name: &str) -> Folder {
    let copy = Folder::new(name);
    [SOURCE].iter().chain(&WRITTEN).for_each(|file| copy.write(file, read(&top().join(file))));
    copy
}

/// A copy in which this text of a file, which stands there once, is another.
fn changed(name: &str, file: &str, from: &str, to: &str) -> Folder {
    let copy = copied(name);
    let text = read(&copy.0.join(file));
    assert_eq!(text.matches(from).count(), 1, "{file}: {from}");
    copy.write(file, text.replace(from, to));
    copy
}

#[test]
fn every_file_written_from_the_description_is_current() {
    let (well, said) = elements(&["--check"], &copied("elements-now"));
    assert!(well, "{said}");
}

#[test]
fn a_changed_letter_in_a_written_file_is_found() {
    let changes = [
        ("rust/types/src/ui/check/words.rs", "\"remembered\", \"info\", \"neutral\"", "\"remembered\", \"info\", \"neutrel\""),
        ("web/plugin-kit/src/elements.d.ts", "pieces: Piece[]", "pieces: Piece[ ]"),
        ("web/library/src/overlay/elements.ts", "wrap: { since: 1 }", "wrap: { since: 2 }"),
        ("docs/plugins.md", "| panel entries, `entries` | 1,500 |", "| panel entries, `entries` | 1,501 |"),
        ("web/plugin-kit/src/limits.ts", "entries: 1500", "entries: 1501"),
        ("web/plugin-kit/src/described.ts", "old: {\"box\": \"outline\"", "old: {\"box\": \"outlines\""),
    ];
    for (number, (file, from, to)) in changes.into_iter().enumerate() {
        let (well, said) = elements(&["--check"], &changed(&format!("elements-letter-{number}"), file, from, to));
        assert_eq!((well, said.matches("not what elements.json gives").count(), said.contains(file.rsplit('/').next().unwrap())), (false, 1, true), "{said}");
    }
}

#[test]
fn a_changed_limit_goes_where_it_is_named() {
    let copy = changed("elements-limit", SOURCE, "\"most_columns\": {\"is\": 12", "\"most_columns\": {\"is\": 14");
    let (well, said) = elements(&["--check"], &copy);
    assert_eq!((well, said.matches("not what elements.json gives").count()), (false, 5), "{said}"); // the list of versions holds no limits
    assert!(elements(&[], &copy).0);
    for (file, says) in [(WRITTEN[0], "MOST_COLUMNS: usize = 14"), (WRITTEN[1], "1 to 14 of them"), (WRITTEN[3], "1 to 14 texts"), (WRITTEN[4], "most_columns: 14")] {
        assert!(read(&copy.0.join(file)).contains(says), "{file}");
    }
}

#[test]
fn a_new_word_goes_to_every_list_of_words() {
    let copy = changed("elements-word", SOURCE, "\"info\": 1, \"neutral\": 1}", "\"info\": 1, \"neutral\": 1, \"purple\": 1}");
    let (well, said) = elements(&["--check"], &copy);
    assert_eq!((well, said.matches("not what elements.json gives").count()), (false, 4), "{said}"); // the guide's own table of tones is kept by hand
    assert!(!read(&copy.0.join(WRITTEN[0])).contains("purple"), "--check has written");
    assert!(elements(&[], &copy).0 && elements(&["--check"], &copy).0);
    for file in WRITTEN[..3].iter().chain(&WRITTEN[5..]) {
        assert!(read(&copy.0.join(file)).contains("\"purple\""), "{file}");
    }
}

#[test]
fn a_description_with_a_mistake_writes_nothing() {
    let mistakes = [
        ("\"of\": \"anchors\"", "\"of\": \"anchor\"", "shapes.label.anchor: of is \"anchor\""),
        ("\"most\": \"most_spark\"", "\"most\": \"most_sparks\"", "objects.value.spark: most is neither"),
        ("\"holds\": \"item\"", "\"holds\": \"thing\"", "objects.value.item: holds is \"thing\""),
        ("\"wrap\": {\"holds\": \"truth\", \"default\"", "\"wrap\": {\"holds\": \"truth\", \"defalt\"", "parts.row.wrap: defalt is nothing"),
        ("\"clip\": {\"since\": 1, \"type\"", "\"clip\": {\"since\": 2, \"type\"", "objects.clip: since is not a version from 1 to 1"),
        ("\"of\": \"clip\", \"since\": 1, \"says\": \"`low`", "\"of\": \"clop\", \"since\": 1, \"says\": \"`low`", "the rule \"a reversed clip\" is of no element"),
        ("\"default\": \"plain\"", "\"default\": \"plane\"", "not one of its words"),
        ("\"type\": \"Anchor\", ", "", "shapes.label.anchor: \"word\" with \"anchors\" cannot be written in TypeScript"),
        ("\"type\": \"Clip\", ", "", "clip: \"\" is no name of a type"),
        ("\"type\": \"Clip\"", "\"type\": \"Sort\"", "or that of another one"),
        ("\"type\": \"TimeForm\", ", "\"type\": \"time form\", ", "\"time form\" is no name of a type"),
        ("\"or_null\": \"when not known\", \"needed\": true", "\"or_null\": \"when not known\", \"needed\": \"true\"", "parts.progress.fraction: needed is said with true"),
        ("\"fraction\": {", "\"a fraction\": {", "\"a fraction\" cannot be a name"),
        ("\"longest_group\": {\"is\"", "\"longest-group\": {\"is\"", "\"longest-group\" cannot be a name"),
        ("\"top-left\": 1", "\"top left\": 1", "\"top left\" is no word"),
        ("\"holds\": \"item\"", "\"holds\": \"places\"", "cannot be written in TypeScript"),
        ("\"scale\": {\"holds\": \"number\"", "\"scale\": {\"holds\": \"place\"", "cannot be written in Rust"),
        ("\"scale\": {\"holds\": \"number\", \"least\": 0.25, ", "\"scale\": {\"holds\": \"number\", ", "cannot be written in Rust"),
    ];
    for (number, (from, to, why)) in mistakes.into_iter().enumerate() {
        let copy = changed(&format!("elements-wrong-{number}"), SOURCE, from, to);
        let (well, said) = elements(&[], &copy);
        assert!(!well && said.contains(why), "{said}");
        for file in WRITTEN {
            assert_eq!(read(&copy.0.join(file)), read(&top().join(file)));
        }
    }
}
