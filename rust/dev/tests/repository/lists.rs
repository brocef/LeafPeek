//! Every file of Python tests is named in one of the lists `rust/books/tests-*.md`, which say what holds each of its tests in Rust, or why nothing has to. So none
//! is forgotten when Python is deleted. Python has no such test.

use crate::apart::python_test;
use crate::{Folder, read, top, tracked};

/// The files among these that no list names. A name counts only as a whole: `test_find` does not stand in `test_find_more`. A list may leave out the folder and `.py`.
fn forgotten<'a>(files: &'a [String], lists: &str) -> Vec<&'a str> {
    let named: std::collections::HashSet<&str> = lists.split(|letter: char| !letter.is_ascii_alphanumeric() && letter != '_').collect();
    files.iter().filter_map(|file| file.rsplit('/').next()?.strip_suffix(".py")).filter(|name| name.starts_with("test_") && !named.contains(name)).collect()
}

/// The text of all lists in this folder.
fn lists(folder: &std::path::Path) -> String {
    let lists = tracked(folder, &["rust/books"]).into_iter().filter(|name| name.starts_with("rust/books/tests-") && name.ends_with(".md"));
    lists.map(|name| read(&folder.join(name)) + "\n").collect()
}

/// One file has the name of the site's own app in its own, which no list may write (`apart.rs`). The rule holds without
/// any file too, since Python goes in the end.
#[test]
fn every_file_of_python_tests_stands_on_a_list() {
    let files: Vec<String> = tracked(&top(), &["tests"]).into_iter().filter(|name| name.ends_with(".py") && !name.contains(&python_test())).collect();
    let lists = lists(&top());
    assert!(!lists.is_empty(), "there are no lists");
    assert_eq!(forgotten(&files, &lists), Vec::<&str>::new(), "say in rust/books/tests-*.md what holds their tests in Rust, or why nothing has to");
}

#[test]
fn a_file_that_no_list_names_is_found() {
    let folder = Folder::with_git("lists");
    for (name, text) in [("tests-one.md", "## tests/test_find.py, test_glyphs and `test_items.py::test_one`"), ("other.md", "tests/test_kept.py"), ("tests-two.md", "test_ports")] {
        folder.write(&format!("rust/books/{name}"), text);
        folder.add(&format!("rust/books/{name}"));
    }
    let files = ["find", "glyphs", "items", "ports", "kept", "find_more", "fin"].map(|name| format!("tests/test_{name}.py"));
    assert_eq!(forgotten(&files, &lists(&folder.0)), ["test_kept", "test_find_more", "test_fin"]);
    assert_eq!(forgotten(&["tests/conftest.py".to_owned()], ""), Vec::<&str>::new());
}
