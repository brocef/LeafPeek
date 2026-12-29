//! What of the web library can be asked from its files alone. Follows `tests/test_web_library.py`.

use reader::analysis;
use types::Json;

use crate::{git, read, top, tracked};

/// The panels in the order in which the Overview lists them.
const ORDER: [&str; 11] =
    ["status_bar", "minimap", "change_channel", "gain_messages", "inventory", "shop", "player_shop", "character_info", "to_sell", "descriptions", "dragged_item"];

fn problems(panels: &Json, readers: &[(&str, &str)]) -> Vec<String> {
    let entries = panels.list().unwrap_or_default();
    let panel = |entry: &Json| entry.get("panel").and_then(Json::text).unwrap_or_default().to_owned();
    let listed: Vec<(String, String)> = entries
        .iter()
        .flat_map(|entry| entry.get("keys").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).map(|key| (panel(entry), key.to_owned())).collect::<Vec<_>>())
        .collect();
    let has = |found: &(String, String)| readers.iter().any(|(panel, name)| (*panel, *name) == (&found.0, &found.1));
    let missing = readers.iter().filter(|(panel, name)| !listed.contains(&((*panel).to_owned(), (*name).to_owned())));
    let mut found: Vec<String> = missing.map(|(panel, name)| format!("the reader {name} ({panel}) is missing")).collect();
    found.extend(listed.iter().filter(|one| !has(one)).map(|(panel, name)| format!("{name} ({panel}) is no reader")));
    if entries.iter().map(panel).collect::<Vec<_>>() != ORDER {
        found.push("the panels are not in the Overview's order".to_owned());
    }
    found
}

#[test]
fn panels_json_names_every_reader_under_its_panel() {
    let panels = Json::parse(&read(&top().join("web/library/src/read/panels.json"))).unwrap();
    let mut readers: Vec<(&str, &str)> = analysis::ALL.iter().flat_map(|panel| panel.readers().iter().map(|reader| (panel.name(), reader.name()))).collect();
    assert_eq!(problems(&panels, &readers), Vec::<String>::new());
    readers.push(("status_bar", "made_up"));
    assert_eq!(problems(&panels, &readers), ["the reader made_up (status_bar) is missing"]);
    assert_eq!(problems(&panels, &readers[1..]).len(), 2);
}

/// Colours written as `#17211E` or in a shorter or longer form of it.
fn colours(text: &str) -> Vec<&str> {
    let one = |rest: &'_ str| {
        let digits = rest.bytes().take_while(u8::is_ascii_hexdigit).count();
        let ends = !rest.chars().nth(digits).is_some_and(|next| next.is_alphanumeric() || next == '_');
        ([3, 4, 6, 8].contains(&digits) && ends).then_some(digits)
    };
    text.split('#').skip(1).filter_map(|rest| rest.get(..one(rest)?)).collect()
}

/// Colours come only from look.css or from what the host sends. The library's own copies of the look are left out.
#[test]
fn no_colour_is_written_out_under_web() {
    assert_eq!(colours("a #17211E, #fff; #12345 #abcdefg #1234_ &#8202 #12345678"), ["17211E", "fff", "8202", "12345678"]);
    let files: Vec<String> = tracked(&top(), &["web/library", "web/local-app"]).into_iter().filter(|name| !name.starts_with("web/library/look/")).collect();
    assert!(files.len() > 50, "only {} files", files.len());
    let text = |name: &str| String::from_utf8_lossy(&std::fs::read(top().join(name)).unwrap_or_else(|error| panic!("{name}: {error}"))).into_owned();
    let found: Vec<String> = files.iter().flat_map(|name| colours(&text(name)).into_iter().map(|colour| format!("{name}: #{colour}")).collect::<Vec<_>>()).collect();
    assert_eq!(found, Vec::<String>::new());
}

#[test]
fn the_workspace_is_the_library_s_alone() {
    let json = |name: &str| Json::parse(&read(&top().join(name))).unwrap();
    let (root, library) = (json("package.json"), json("web/library/package.json"));
    let text = |found: &Json, name: &str| found.get(name).and_then(Json::text).map(str::to_owned);
    assert_eq!(root.get("private").and_then(Json::truth), Some(true));
    assert_eq!(root.get("engines").and_then(|engines| text(engines, "node")).as_deref(), Some("24.x"));
    assert_eq!((text(&library, "name").as_deref(), library.get("private").and_then(Json::truth)), (Some("@leafpeek/web"), Some(true)));
    let names = |field: &str| library.get(field).and_then(Json::object).map(|all| all.names().map(str::to_owned).collect::<Vec<_>>()).unwrap_or_default();
    for name in ["react", "react-dom"] {
        assert!(names("peerDependencies").iter().any(|found| found == name) && !names("dependencies").iter().any(|found| found == name), "{name}");
    }
    let mut exports = names("exports");
    exports.sort();
    assert_eq!(exports, [".", "./look.css", "./look.json", "./mark.svg", "./overlay", "./reader", "./share", "./styles.css"]);
    let locks = ["package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml"];
    let other = tracked(&top(), &[]).into_iter().filter(|name| name != "package-lock.json" && (!name.contains('/') || name.starts_with("web/")));
    assert_eq!(other.filter(|name| locks.iter().any(|lock| name.rsplit('/').next() == Some(lock))).collect::<Vec<_>>(), Vec::<String>::new());
    for path in ["node_modules/x", "web/library/dist/x", "web/next-check/.next/x", "web/next-check/next-env.d.ts"] {
        assert_eq!(git(&top(), &["check-ignore", "-q", "--no-index", path]).0, 0, "{path} is not ignored by Git");
    }
}
