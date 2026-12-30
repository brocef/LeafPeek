//! The rules that cannot be broken (design section 2), over LeafPeek's own Rust code: what `leafpeek check-rules rust/` says.

use commands::rules::{Rules, scan};

use crate::{Folder, read, top};

#[test]
fn leafpeek_s_own_code_names_nothing_forbidden() {
    let found = scan(&top().join("rust"), &Rules::new().unwrap()).unwrap();
    let found: Vec<String> = found.iter().map(|(path, found)| format!("{}:{} {}, {}", path.display(), found.line, found.name, found.wrong)).collect();
    assert!(found.is_empty(), "{}", found.join("\n"));
}

#[test]
fn a_forbidden_call_and_a_package_that_nobody_approved_are_found() {
    let folder = Folder::new("rules");
    folder.write("approved.toml", read(&top().join("rust/approved.toml")));
    folder.write("a/Cargo.toml", "[package]\nname = \"a\"\n\n[dependencies]\nenigo = \"1\"\n");
    folder.write("a/src/lib.rs", concat!("pub fn f() {\n    unsafe { Send", "Input(1, 2, 3) };\n}\n"));
    let found = scan(&folder.0, &Rules::new().unwrap()).unwrap();
    let ends = |end: &str| found.iter().any(|(path, _)| path.ends_with(end));
    assert!(ends("Cargo.toml") && ends("lib.rs"), "{} found", found.len());
}

/// `unsafe` is denied for the whole workspace, and a package can allow it for itself. Only the four that speak with the system may, and the two files that
/// a web page calls.
#[test]
fn only_the_systems_packages_have_unsafe_code() {
    let files = crate::tracked(&top(), &["rust"]).into_iter().filter(|name| name.ends_with(".rs") || name.ends_with(".toml"));
    let elsewhere = files.filter(|name| {
        !["rust/mac/", "rust/mac-dev/", "rust/windows/", "rust/windows-dev/", "rust/web/src/exports.rs", "rust/web/src/page_exports.rs", "rust/dev/tests/repository/"]
            .iter()
            .any(|folder| name.starts_with(folder))
    });
    let allowing: Vec<String> = elsewhere.filter(|name| read(&top().join(name)).lines().any(|line| line.contains("unsafe_code") && !line.contains("\"deny\""))).collect();
    assert_eq!(allowing, Vec::<String>::new());
}
