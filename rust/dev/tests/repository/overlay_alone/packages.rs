//! The packages that the overlay is built from, with the features of those that speak with the system: exactly the ones listed here. Asked of `cargo tree`, for a Mac and for Windows, whichever of the two this is.
//! (`cargo metadata` would not do: it joins the features that all packages of the repository ask for.)
//!
//! **What this cannot see:** what a package from outside does with what it is given, and a feature of any other package than `windows` and those of the `objc2` family. Some of these cannot be had without functions that
//! take pictures: `objc2-core-graphics` always has `CGWindowListCreateImage`. That nobody calls them is `source.rs`'s to show, and the finished program's.

use std::collections::{BTreeMap, BTreeSet};
use std::io::Write;
use std::path::Path;
use std::process::Command;

use super::OWN;
use crate::top;

/// From outside, on both systems.
const BOTH: &str = "block-buffer bytes cfg-if chacha20 const-oid cpufeatures crypto-common data-encoding digest getrandom http httparse hybrid-array itoa jiff jiff-core log memchr proc-macro2 quote rand rand_core serde \
                    serde_core serde_derive serde_json sha1 syn thiserror thiserror-impl tungstenite typenum unicode-ident zmij";

struct System {
    target: &'static str,
    /// LeafPeek's package that the other system lacks.
    own: &'static str,
    more: &'static str,
    /// The only packages that may be there in more than one version, each with what its versions begin with.
    twice: &'static [(&'static str, &'static [&'static str])],
    /// Of each package that speaks with the system its features.
    features: &'static [(&'static str, &'static str)],
}

const MAC: System = System {
    target: "aarch64-apple-darwin",
    own: "mac",
    more: "bitflags libc objc2 objc2-app-kit objc2-core-foundation objc2-core-graphics objc2-encode objc2-foundation",
    twice: &[],
    features: &[
        ("objc2", "alloc default std"),
        (
            "objc2-app-kit",
            "NSApplication NSAttributedString NSBezierPath NSBitmapImageRep NSColor NSColorSpace NSEvent NSFont NSFontDescriptor NSGraphics NSGraphicsContext NSImage NSImageRep NSPanel NSResponder \
             NSRunningApplication NSScreen NSStringDrawing NSView NSWindow alloc bitflags objc2-core-foundation objc2-core-graphics std",
        ),
        (
            "objc2-core-foundation",
            "CFArray CFAttributedString CFCGTypes CFCalendar CFCharacterSet CFData CFDate CFDictionary CFError CFFileSecurity CFLocale CFMachPort CFMessagePort CFRunLoop CFSet CFStream CFString CFURL alloc \
             bitflags objc2 std",
        ),
        ("objc2-core-graphics", "CGColor CGColorSpace CGContext CGDataProvider CGDirectDisplay CGError CGEventTypes CGFont CGImage CGPath CGWindow alloc bitflags objc2 std"),
        ("objc2-encode", "alloc std"),
        (
            "objc2-foundation",
            "NSAffineTransform NSArray NSAttributedString NSBundle NSCharacterSet NSCoder NSData NSDate NSDictionary NSEnumerator NSError NSException NSFileWrapper NSGeometry NSItemProvider NSLocale \
             NSNotification NSObjCRuntime NSObject NSRange NSRunLoop NSSet NSString NSURL NSUndoManager NSUserActivity NSValue alloc bitflags objc2-core-foundation std",
        ),
    ],
};

const WINDOWS: System = System {
    target: "x86_64-pc-windows-msvc",
    own: "windows",
    more: "jiff-tzdb jiff-tzdb-platform windows windows-collections windows-core windows-future windows-implement windows-interface windows-link windows-numerics windows-reference windows-result windows-strings \
           windows-threading windows-time",
    // `syn` works while LeafPeek is built, and is in no program: the older one for the package `windows`, the newer for `serde` and `thiserror`. Of `windows-link`, which holds one macro, `jiff` takes the older one
    twice: &[("syn", &["v2.", "v3."]), ("windows-link", &["v0.2.", "v0.101."])],
    features: &[(
        "windows",
        "Wdk Wdk_System Wdk_System_SystemServices Win32 Win32_Foundation Win32_Graphics Win32_Graphics_Dwm Win32_Graphics_Gdi Win32_Networking Win32_Networking_WinSock Win32_Storage Win32_Storage_FileSystem \
         Win32_System Win32_System_Com Win32_System_Console Win32_System_Registry Win32_System_SystemInformation Win32_UI Win32_UI_HiDpi Win32_UI_Input Win32_UI_Input_KeyboardAndMouse Win32_UI_Shell \
         Win32_UI_WindowsAndMessaging default std",
    )],
};

/// What `cargo tree` prints of the overlay for this system. None when a package was never fetched to this computer, which `--offline` does not do.
fn tree(system: &System) -> Option<String> {
    let mut cargo = Command::new(std::env::var_os("CARGO").unwrap_or_else(|| "cargo".into()));
    cargo.args(["tree", "--locked", "--offline", "-p", "leafpeek-overlay-program", "-e", "normal,build", "--target", system.target, "--prefix", "none", "-f", "{p} [{f}]"]);
    let done = cargo.current_dir(top().join("rust")).output().unwrap_or_else(|error| panic!("cargo cannot be started: {error}"));
    if done.status.success() {
        return Some(String::from_utf8(done.stdout).unwrap());
    }
    let why = String::from_utf8_lossy(&done.stderr);
    assert!(why.contains("offline") && !why.contains("--locked"), "cargo tree: {why}");
    None
}

/// What is in the tree and not in the list, and the other way round. A line is "name v1.2.3 (its folder, or proc-macro) [feature,feature]", and may end in "(*)".
fn wrong(tree: &str, system: &System) -> Vec<String> {
    let (mut own, mut outside, mut features) = (BTreeSet::new(), BTreeMap::<&str, BTreeSet<&str>>::new(), BTreeMap::<(&str, &str), BTreeSet<&str>>::new());
    let mut found = Vec::new();
    for line in tree.lines() {
        let line = line.strip_suffix(" (*)").unwrap_or(line);
        let Some((what, its)) = line.strip_suffix(']').and_then(|line| line.rsplit_once(" [")) else {
            found.push(format!("not understood: {line}"));
            continue;
        };
        let mut words = what.split(' ');
        let (name, version) = (words.next().unwrap_or_default(), words.next().unwrap_or_default());
        let folder = what.split_once(" (").map(|(_, rest)| rest.trim_end_matches(')')).filter(|folder| *folder != "proc-macro");
        if let Some(folder) = folder {
            // Its whole folder has to be the one that is read for its name, and not another that ends alike
            match name.strip_prefix("leafpeek-").filter(|its| Path::new(folder).canonicalize().is_ok_and(|folder| folder == top().join("rust").join(its))) {
                Some(its) => _ = own.insert(its),
                None => found.push(format!("{name} is new, from {folder}")),
            }
        } else {
            outside.entry(name).or_default().insert(version);
        }
        if name == "windows" || name.starts_with("objc2") {
            features.entry((name, version)).or_default().extend(its.split(',').filter(|one| !one.is_empty()));
        }
    }
    for (name, versions) in &outside {
        let begins = system.twice.iter().find(|(its, _)| its == name).map_or(&[][..], |(_, begins)| *begins);
        // One is enough for a package that is not listed as there twice. For the others each version has its place, and each place its version
        let right = if begins.is_empty() {
            versions.len() == 1
        } else {
            versions.len() == begins.len() && begins.iter().all(|begin| versions.iter().any(|version| version.starts_with(begin)))
        };
        if !right {
            found.push(format!("{name} is there as {}", versions.iter().copied().collect::<Vec<_>>().join(" and ")));
        }
    }
    let mut compare = |what: &str, is: &BTreeSet<&str>, wanted: BTreeSet<&str>| {
        found.extend(is.difference(&wanted).map(|one| format!("{what}{one} is new")));
        found.extend(wanted.difference(is).map(|one| format!("{what}{one} is not there any more")));
    };
    compare("LeafPeek's ", &own, OWN.into_iter().filter(|name| !["mac", "windows"].contains(name) || *name == system.own).collect());
    compare("", &outside.keys().copied().collect(), BOTH.split_whitespace().chain(system.more.split_whitespace()).collect());
    let listed: BTreeMap<&str, &str> = system.features.iter().copied().collect();
    // Each version by itself. One that is gone altogether is told above
    for ((name, _), its) in &features {
        compare(&format!("{name}'s feature "), its, listed.get(name).copied().unwrap_or_default().split_whitespace().collect());
    }
    found
}

#[test]
fn the_overlay_is_built_from_the_listed_packages_alone() {
    let mut looked = Vec::new();
    for system in [&MAC, &WINDOWS] {
        let Some(tree) = tree(system) else {
            // Written past the test program, as `cargo dev test` looks for it
            let line = format!("LOOKED AT NOTHING: the overlay's packages for {}, since cargo has not fetched them all on this computer (cargo fetch, in rust/)\n", system.target);
            std::io::stderr().write_all(line.as_bytes()).unwrap();
            continue;
        };
        let found = wrong(&tree, system);
        assert!(found.is_empty(), "{}: the overlay's packages changed, and with them what players were promised (docs/design.md, section 2):\n{}", system.target, found.join("\n"));
        looked.push(system.own);
    }
    // This computer's own were needed to build this test
    assert!(!looked.is_empty() && (!cfg!(target_os = "macos") || looked.contains(&"mac")) && (!cfg!(windows) || looked.contains(&"windows")), "looked at {looked:?} alone");
}

fn folder(name: &str) -> String {
    top().join("rust").join(name).display().to_string()
}

/// The tree as it should be, made from the lists.
fn made(system: &System) -> String {
    let own = OWN.iter().filter(|name| !["mac", "windows"].contains(name) || **name == system.own).map(|name| format!("leafpeek-{name} v1.0.0 ({}) []", folder(name)));
    let features = |name: &str| system.features.iter().find(|(its, _)| *its == name).map_or(String::new(), |(_, its)| its.split_whitespace().collect::<Vec<_>>().join(","));
    let versions =
        |name: &str| system.twice.iter().find(|(its, _)| *its == name).map_or(vec!["v1.0.0".to_owned()], |(_, begins)| begins.iter().map(|begin| format!("{begin}0.1")).collect());
    let outside = BOTH.split_whitespace().chain(system.more.split_whitespace()).flat_map(|name| versions(name).into_iter().map(move |version| (name, version)));
    let outside = outside.map(|(name, version)| format!("{name} {version} [{}] (*)", features(name)));
    own.chain(outside).collect::<Vec<_>>().join("\n")
}

#[test]
fn a_package_or_a_feature_that_nobody_listed_is_found() {
    for system in [&MAC, &WINDOWS] {
        let right = made(system);
        assert_eq!(wrong(&right, system), Vec::<String>::new());
        let with = |line: &str| wrong(&format!("{right}\n{line}"), system);
        for name in ["host", "mac-dev"] {
            assert_eq!(with(&format!("leafpeek-{name} v1.0.0 ({}) []", folder(name))), [format!("LeafPeek's {name} is new")]);
        }
        // The right folder's name in another place, a right folder under another name, and a package that is changed on its way from outside
        for (name, from) in [
            ("leafpeek-link", folder("extra/link")),
            ("leafpeek-other", folder("link")),
            ("leafpeek-link", "/link".into()),
            ("libc", folder("libc")),
            ("http", "https://example.org/http#1".into()),
        ] {
            assert_eq!(with(&format!("{name} v1.0.0 ({from}) []")), [format!("{name} is new, from {from}")]);
        }
        assert_eq!(with("curl v1.0.0 [default]"), ["curl is new"]);
        // A second version of a listed package, and one more of a package that may be there twice
        assert_eq!(with("bytes v0.1.0 []"), ["bytes is there as v0.1.0 and v1.0.0"]);
        assert_eq!(with("a line of another form"), ["not understood: a line of another form"]);
        assert!(wrong("", system).len() > 50, "an empty answer is no right one");
    }
    let changed = |system: &System, from: &str, to: &str| {
        let right = made(system);
        assert!(right.contains(from));
        wrong(&right.replace(from, to), system)
    };
    assert_eq!(changed(&WINDOWS, "Win32_Graphics_Gdi,", "Graphics_Capture,Win32_Graphics_Gdi,"), ["windows's feature Graphics_Capture is new"]);
    assert_eq!(changed(&WINDOWS, "Win32_Networking_WinSock,", "Win32_Networking_WinHttp,Win32_Networking_WinSock,"), ["windows's feature Win32_Networking_WinHttp is new"]);
    assert_eq!(changed(&MAC, "CGWindow,", "CGDisplayStream,CGWindow,"), ["objc2-core-graphics's feature CGDisplayStream is new"]);
    // The features of a second version are its own, and do not hide behind those of the first
    let second = format!("{}\nwindows v0.99.0 [Graphics_Capture]", made(&WINDOWS));
    let found = wrong(&second, &WINDOWS);
    assert!(found.contains(&"windows is there as v0.99.0 and v1.0.0".to_owned()) && found.contains(&"windows's feature Graphics_Capture is new".to_owned()), "{found:?}");
    assert_eq!(wrong(&format!("{}\nsyn v4.0.0 []", made(&WINDOWS)), &WINDOWS), ["syn is there as v2.0.1 and v3.0.1 and v4.0.0"]);
    assert_eq!(changed(&WINDOWS, "syn v2.0.1", "syn v1.0.1"), ["syn is there as v1.0.1 and v3.0.1"]);
    let kit = format!("{}\nobjc2-screen-capture-kit v0.3.2 [SCStream]", made(&MAC));
    assert_eq!(wrong(&kit, &MAC), ["objc2-screen-capture-kit is new", "objc2-screen-capture-kit's feature SCStream is new"]);
}
