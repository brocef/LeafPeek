//! Every place that tells a person LeafPeek's version says the same one (CONTRIBUTING.md, "Making a version"). Follows `tests/test_version.py`.

use crate::{read, top};

/// What stands behind each `before` in the text, as far as digits and points go.
fn named(text: &str, before: &str) -> Vec<String> {
    let number = |rest: &str| rest.chars().take_while(|letter| letter.is_ascii_digit() || *letter == '.').collect::<String>().trim_end_matches('.').to_owned();
    text.split(before).skip(1).map(number).filter(|number| number.split('.').count() == 3).collect()
}

/// What is wrong with a version, given the README and the version's notes, if there are any. A version that ends in `-dev` is not given out yet, and only its
/// form counts.
fn wrong(version: &str, readme: &str, notes: Option<&str>) -> Vec<String> {
    let (number, dev) = version.strip_suffix("-dev").map_or((version, false), |number| (number, true));
    let mut found = Vec::new();
    let plain = |part: &str| part == "0" || !part.starts_with('0') && !part.is_empty() && part.bytes().all(|byte| byte.is_ascii_digit());
    if number.split('.').count() != 3 || !number.split('.').all(plain) {
        found.push(format!("{version} is not three whole numbers"));
    }
    if dev {
        return found;
    }
    for (before, what) in [("version ", "version"), ("docs/release-notes/v", "notes")] {
        let names = named(readme, before);
        if names.is_empty() || names.iter().any(|name| name != number) {
            found.push(format!("the README's {what}: {names:?}"));
        }
    }
    if notes.and_then(|notes| notes.lines().next()) != Some(&format!("# LeafPeek {number}")) {
        found.push(format!("docs/release-notes/v{number}.md does not begin with its version"));
    }
    found
}

#[test]
fn every_place_says_the_same_version() {
    let version = env!("CARGO_PKG_VERSION");
    let notes = std::fs::read_to_string(top().join(format!("docs/release-notes/v{version}.md"))).ok();
    assert_eq!(wrong(version, &read(&top().join("README.md")), notes.as_deref()), Vec::<String>::new());
}

#[test]
fn a_place_with_another_version_is_found() {
    let readme = "This is version 0.4.0. See [its notes](docs/release-notes/v0.4.0.md), and version 2 of nothing.";
    assert_eq!(wrong("0.4.0", readme, Some("# LeafPeek 0.4.0\n")), Vec::<String>::new());
    assert_eq!(wrong("0.4.1", readme, None).len(), 3);
    assert_eq!(wrong("0.4.0", "", Some("# LeafPeek 0.3.0")).len(), 3);
    assert_eq!((wrong("0.4", "", None).len(), wrong("0.04.0-dev", "", None).len(), wrong("0.4.1-dev", "", None).len()), (4, 1, 0));
}
