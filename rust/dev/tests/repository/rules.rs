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

/// Written in two parts, so that the check does not find them here.
#[test]
fn moving_the_mouse_on_a_mac_and_its_other_ways_to_send_input_are_found() {
    let names = [
        concat!("CGWarpMouse", "CursorPosition"),
        concat!("CGDisplayMoveCursor", "ToPoint"),
        concat!("CGAssociateMouseAndMouse", "CursorPosition"),
        concat!("IOHIDSetMouse", "Location"),
        concat!("IOHIDPost", "Event"),
        concat!("CGPostMouse", "Event"),
        concat!("CGPostKeyboard", "Event"),
        concat!("CGPostScrollWheel", "Event"),
        concat!("CGEventTapPost", "Event"),
        concat!("AXUIElementPostKeyboard", "Event"),
        concat!("CGEvent::tap", "_post_event"), // as Rust's own package calls it
    ];
    let folder = Folder::new("rules-mac");
    folder.write("approved.toml", read(&top().join("rust/approved.toml")));
    folder.write("a/src/lib.rs", names.map(|name| format!("    unsafe {{ {name}(point) }};\n")).concat());
    let found: Vec<(usize, String)> = scan(&folder.0, &Rules::new().unwrap()).unwrap().into_iter().map(|(_, found)| (found.line, found.name)).collect();
    assert_eq!(found, (1..).zip(names.map(str::to_owned)).collect::<Vec<_>>());
}

/// The four packages that speak with the system.
const SYSTEMS: [&str; 4] = ["rust/mac/", "rust/mac-dev/", "rust/windows/", "rust/windows-dev/"];
/// Of all other packages, the files that JavaScript calls: two for a web page, and one for the plugin kit.
const CALLED: [&str; 3] = ["rust/web/src/exports.rs", "rust/web/src/page_exports.rs", "rust/kit-store/src/exports.rs"];

/// `unsafe` is denied for the whole workspace, and a package can allow it for itself. Only the four that speak with the system may, and the files that
/// JavaScript calls.
#[test]
fn only_the_systems_packages_have_unsafe_code() {
    let files = crate::tracked(&top(), &["rust"]).into_iter().filter(|name| name.ends_with(".rs") || name.ends_with(".toml"));
    let elsewhere = files.filter(|name| !SYSTEMS.iter().chain(&CALLED).chain(&["rust/dev/tests/repository/"]).any(|folder| name.starts_with(folder)));
    let allowing: Vec<String> = elsewhere.filter(|name| read(&top().join(name)).lines().any(|line| line.contains("unsafe_code") && !line.contains("\"deny\""))).collect();
    assert_eq!(allowing, Vec::<String>::new());
}

/// Whether a package takes the workspace's rules for its code. Without that nothing is denied in it, and nothing in its files shows that.
fn takes_the_rules(manifest: &str) -> bool {
    let mut lines = manifest.lines().map(|line| line.split('#').next().unwrap_or_default().trim()).skip_while(|line| *line != "[lints]").skip(1);
    lines.by_ref().take_while(|line| !line.starts_with('[')).any(|line| line.split('=').map(str::trim).eq(["workspace", "true"]))
}

#[test]
fn every_other_package_takes_the_workspaces_rules() {
    let packages = crate::tracked(&top(), &["rust"]).into_iter().filter(|name| name.ends_with("/Cargo.toml") && name != "rust/Cargo.toml");
    let (systems, others): (Vec<String>, Vec<String>) = packages.partition(|name| SYSTEMS.iter().any(|folder| name.starts_with(folder)));
    assert_eq!(systems.len(), SYSTEMS.len());
    let without: Vec<String> = others.into_iter().filter(|name| !takes_the_rules(&read(&top().join(name)))).collect();
    assert_eq!(without, Vec::<String>::new());
}

#[test]
fn a_package_without_the_workspaces_rules_is_found() {
    assert!(takes_the_rules("[package]\nname = \"a\"\n\n[lints]\nworkspace = true\n\n[dependencies]\n"));
    for without in [
        "[package]\nname = \"a\"\n",
        "[lints]\n# workspace = true\n",
        "[lints]\n\n[dependencies.b]\nworkspace = true\n",
        "[lints.rust]\nunsafe_code = \"deny\"\n",
        "[lints]\nworkspace = false\n",
    ] {
        assert!(!takes_the_rules(without), "{without}");
    }
}
