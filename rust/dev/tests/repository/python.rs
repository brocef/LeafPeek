//! LeafPeek's Python is at the tag `last-python`, once it is set, and none of it comes back unseen. What people did for a work item once, in `docs/work/`, stays as it was.

use crate::{Folder, top, tracked};

fn found(folder: &std::path::Path) -> Vec<String> {
    tracked(folder, &["."]).into_iter().filter(|name| name.ends_with(".py") && !name.starts_with("docs/work/")).collect()
}

#[test]
fn no_file_of_the_repository_is_in_python() {
    assert_eq!(found(&top()), Vec::<String>::new());
}

#[test]
fn a_file_in_python_is_found() {
    let folder = Folder::with_git("python");
    for name in ["tools/one.py", "docs/work/an-item/resources/two.py", "tools/three.mjs"] {
        folder.write(name, "x");
        folder.add(name);
    }
    assert_eq!(found(&folder.0), ["tools/one.py"]);
}
