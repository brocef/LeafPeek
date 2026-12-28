//! The site's own app is no part of the library (design section 1): the library neither uses nor names it. Follows the Python test of the same rule. The app's name
//! is put together here, so that this file does not name it either.

use std::path::Path;

use types::Json;

use crate::{Folder, git, read, top};

const APP: &str = concat!("official", "-web-app");
const LIBRARY: [&str; 7] = ["leafpeek", "web", "examples", "guides", "tools", "tests", "rust"];
/// Its folder, its npm package or its name in words, in any case.
const NAMED: &str = "official[-_ ](leafpeek )?web[-_ ]app";

/// The library's files that name the app, also those not yet added to Git. The Python test, which writes its name, is left out as long as it is there.
fn naming(folder: &Path) -> Vec<String> {
    let python = format!(":!tests/test_{}_apart.py", APP.replace('-', "_"));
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
