//! The site's own app is no part of the library (design section 1): the library neither uses nor names it. Follows the Python test of the same rule. The app's name
//! is put together here, so that this file does not name it either.

use std::path::Path;

use types::Json;

use crate::{Folder, git, read, top};

const APP: &str = concat!("official", "-web-app");
const LIBRARY: [&str; 7] = ["leafpeek", "web", "examples", "guides", "tools", "tests", "rust"];
/// Its folder, its npm package or its name in words, in any case.
const NAMED: &str = "official[-_ ](leafpeek )?web[-_ ]app";

/// The name of the Python test of this rule, which has the app's name in it.
pub fn python_test() -> String {
    format!("test_{}_apart", APP.replace('-', "_"))
}

/// The library's files that name the app, also those not yet added to Git. The Python test, which writes its name, is left out as long as it is there.
fn naming(folder: &Path) -> Vec<String> {
    let python = format!(":!tests/{}.py", python_test());
    let (code, names) = git(folder, &[&["grep", "--untracked", "-lIiE", NAMED, "--"], &LIBRARY[..], &[python.as_str()]].concat());
    assert!(code == 0 || code == 1, "git grep ended with {code}"); // 1: nothing found
    names.lines().map(str::to_owned).collect()
}

/// What in the root's npm files would install or run the app: a workspace that is not the library's, or the app in the lock file.
fn held(package: &Json, lock: &Json) -> Vec<String> {
    let workspaces = package.get("workspaces").and_then(Json::list).unwrap_or_default().iter().filter_map(Json::text).filter(|folder| !folder.starts_with("web/"));
    let packages = lock.get("packages").and_then(Json::object).into_iter().flat_map(types::Object::iter);
    let locked = packages.filter(|(path, entry)| {
        !path.is_empty() && (path.contains(APP) || ["name", "resolved"].iter().any(|key| entry.get(key).and_then(Json::text).is_some_and(|text| text.contains(APP))))
    });
    workspaces.map(str::to_owned).chain(locked.map(|(path, _)| path.to_owned())).collect()
}

#[test]
fn nothing_in_the_library_names_the_app() {
    assert!(top().join(APP).join("package.json").is_file(), "the app has moved: this test would find nothing");
    let gone: Vec<&str> = LIBRARY.into_iter().filter(|folder| !top().join(folder).is_dir()).collect();
    assert!(gone.is_empty(), "take these out of the list, since nothing is looked at there: {gone:?}");
    assert_eq!(naming(&top()), Vec::<String>::new());
}

#[test]
fn a_file_that_names_the_app_is_found() {
    let folder = Folder::with_git("apart");
    folder.write("web/a.txt", "the local web app\n");
    assert_eq!(naming(&folder.0), Vec::<String>::new());
    let lines = [format!("import {{ log }} from \"../../{APP}/shared/log.ts\";"), format!("from \"@leafpeek/{APP}\""), format!("// as the {} LeafPeek web app does", "official")];
    for line in lines {
        folder.write("rust/b.rs", line);
        assert_eq!(naming(&folder.0), ["rust/b.rs"]);
    }
}

#[test]
fn the_roots_npm_files_hold_nothing_of_the_app() {
    let [package, lock] = ["package.json", "package-lock.json"].map(|name| Json::parse(&read(&top().join(name))).unwrap());
    assert_eq!(held(&package, &lock), Vec::<String>::new());
    assert!(!package.written().contains(APP), "a command of the root names the app");
    let package = Json::parse(&format!(r#"{{"workspaces": ["web/library", "{APP}"]}}"#)).unwrap();
    let lock = Json::parse(&format!(r#"{{"packages": {{"": {{"name": "{APP}"}}, "{APP}": {{}}, "x": {{"resolved": "{APP}"}}, "y": {{"name": "z"}}}}}}"#)).unwrap();
    assert_eq!(held(&package, &lock), [APP, APP, "x"]);
}

/// The owner's decision of 2026-12-26 (docs/game-data.md): nothing from that site is given out. A link to a page of it would be allowed, but none is used.
#[test]
fn nothing_that_leafpeek_gives_out_names_the_site_whose_data_was_removed() {
    let names = [["meow", "db"], ["nia", "db"], ["nia", "meow"]].map(|parts| parts.concat());
    let given_out = crate::tracked(&top(), &["leafpeek", "rust", "web"]).into_iter().filter(|name| !name.starts_with("rust/books/"));
    let naming = |name: &String| {
        let text = String::from_utf8_lossy(&std::fs::read(top().join(name)).unwrap_or_else(|error| panic!("{name}: {error}"))).to_lowercase();
        names.iter().any(|site| text.contains(site))
    };
    assert_eq!(given_out.filter(naming).collect::<Vec<_>>(), Vec::<String>::new());
}

/// Each table of the game says in docs/game-data.md where its content comes from.
#[test]
fn every_table_of_the_game_has_its_source() {
    let told = read(&top().join("docs/game-data.md"));
    let told = told.split_once("## Where each table's content comes from").map(|(_, rest)| rest.split("\n## ").next().unwrap_or_default().to_owned()).unwrap();
    let tables: Vec<String> = crate::tracked(&top(), &["leafpeek/tables"])
        .iter()
        .filter_map(|name| name.strip_prefix("leafpeek/tables/"))
        .filter(|name| name.ends_with(".json"))
        .map(str::to_owned)
        .collect();
    assert_eq!(tables, ["equipment.json", "items.json", "maps.json", "pictures.json", "shared-icons.json", "tier-icons.json"]);
    assert_eq!(tables.iter().filter(|name| !told.contains(&format!("`{name}`"))).collect::<Vec<_>>(), Vec::<&String>::new());
}
