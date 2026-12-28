//! What the book cannot hold of the limits on saved pictures: files that somebody changes or that cannot be changed meanwhile. After `tests/test_keeping.py`.

mod common;

use std::io::{self, ErrorKind};
use std::path::Path;

use common::World;
use files::Files;
use leafpeek_frames::Problem;
use leafpeek_frames::keeping::{CAPTURE_NOTE, Change, Keeper, capture_key, change, counted_captures, counted_pictures, current, picture_key};
use types::Json;

const FOLDER: &str = "/data/recordings";

fn name(number: usize) -> String {
    format!("capture-20261201-{number:06}")
}

fn capture(world: &World, called: &str) -> io::Result<()> {
    let header = format!("{{\"type\": \"header\", \"format\": 1, \"notes\": \"{CAPTURE_NOTE}\"}}\n{{\"type\": \"frame\", \"t\": 0.0}}\n");
    world.put(&format!("{FOLDER}/{called}/recording.jsonl"), &header)?;
    world.put(&format!("{FOLDER}/{called}/frames/000001.png"), "png")
}

fn picture(world: &World, number: usize) -> io::Result<String> {
    let stem = format!("20261201-{number:06}-{number:06}-item");
    world.put(&format!("/data/debug/{stem}.png"), "png")?;
    world.put(&format!("/data/debug/{stem}.json"), "{}")?;
    Ok(stem)
}

fn keeper(world: &World) -> Keeper {
    Keeper::new(world.files.clone(), world.tools.log.clone())
}

fn refused() -> io::Error {
    ErrorKind::PermissionDenied.into()
}

#[test]
fn a_capture_is_under_its_dot_name_while_it_is_deleted() -> Result<(), Problem> {
    let world = World::new();
    for number in 1..=2 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    assert_eq!(keeper(&world).captures(Path::new(FOLDER), 1, None)?, [name(1)]);
    assert_eq!(*common::locked(&world.files.done), [format!("rename {}", name(1)), format!("remove .{}.deleting", name(1))]);
    assert_eq!(world.names(FOLDER), [name(2)]);
    assert_eq!(world.said(), [format!("Info: kept 1 captures; deleted the oldest: {}", name(1))]);
    Ok(())
}

/// Somebody sorts the capture between its new name and the second look at it.
fn sorted_meanwhile(world: &World) {
    world.files.when(|files, what, path| {
        let called = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
        if what == "rename" && !called.starts_with('.') {
            files.write(&path.join("about.json"), b"{\"category\": \"shop\"}")?;
        }
        Ok(())
    });
}

#[test]
fn a_capture_sorted_while_it_is_deleted_gets_its_name_back() -> Result<(), Problem> {
    let world = World::new();
    for number in 1..=2 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    sorted_meanwhile(&world);
    assert!(keeper(&world).captures(Path::new(FOLDER), 1, None)?.is_empty());
    assert_eq!(world.names(FOLDER), [name(1), name(2)]);
    assert!(world.files.exists(&Path::new(FOLDER).join(name(1)).join("about.json")));
    assert_eq!(world.said(), [format!("Info: the capture {} changed while it was being deleted, and is kept", name(1))]);
    Ok(())
}

#[test]
fn a_sorted_capture_that_cannot_get_its_name_back_is_left_whole() -> Result<(), Problem> {
    let world = World::new();
    for number in 1..=2 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    world.files.when(|files, what, path| {
        let called = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
        match what {
            "rename" if called.starts_with('.') => Err(refused()),
            "rename" => files.write(&path.join("about.json"), b"{\"category\": \"shop\"}"),
            _ => Ok(()),
        }
    });
    assert!(keeper(&world).captures(Path::new(FOLDER), 1, None)?.is_empty());
    let dot = format!(".{}.deleting", name(1));
    assert_eq!(world.names(&format!("{FOLDER}/{dot}")), ["about.json", "frames", "recording.jsonl"]);
    assert_eq!(world.names(&format!("{FOLDER}/{dot}/frames")), ["000001.png"]);
    let said = world.said();
    assert!(matches!(said.as_slice(), [one] if one.starts_with("Warning: ") && one.contains(&dot) && one.contains("left as it is and kept")), "{said:?}");
    Ok(())
}

#[test]
fn one_that_cannot_be_deleted_does_not_stop_the_next() -> Result<(), Problem> {
    let world = World::new();
    let mut stems = Vec::new();
    for number in 1..=3 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
        stems.push(picture(&world, number).map_err(Problem::with(Path::new(FOLDER)))?);
    }
    let held = [name(1), format!("{}.png", stems.concat().get(..27).unwrap_or_default())];
    world.files.when(move |_, _, path| if held.iter().any(|held| path.ends_with(held)) { Err(refused()) } else { Ok(()) });
    let keeper = keeper(&world);
    assert_eq!(keeper.captures(Path::new(FOLDER), 1, None)?, [name(2)]);
    assert_eq!(world.names(FOLDER), [name(1), name(3)]);
    let said = world.said();
    assert!(said.iter().any(|line| line.starts_with(&format!("Warning: could not delete the oldest captures: {} (", name(1)))), "{said:?}");
    assert_eq!(keeper.debug_pictures(Path::new("/data/debug"), 1, None)?, stems.get(1..2).unwrap_or_default());
    let said = world.said();
    assert!(said.iter().any(|line| line.starts_with("Warning: could not delete the oldest debug pictures: 20261201-000001-")), "{said:?}");
    Ok(())
}

#[test]
fn a_picture_s_large_file_goes_first() -> Result<(), Problem> {
    let world = World::new();
    for number in 1..=2 {
        picture(&world, number).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    keeper(&world).debug_pictures(Path::new("/data/debug"), 1, None)?;
    assert_eq!(*common::locked(&world.files.done), ["remove 20261201-000001-000001-item.png", "remove 20261201-000001-000001-item.json"]);
    Ok(())
}

#[test]
fn only_the_three_changes_are_made() -> Result<(), Problem> {
    let world = World::new();
    let put = |path: &str| world.put(path, "x").map_err(Problem::with(Path::new(path)));
    let (plain, dot) = (name(1), format!(".{}.deleting", name(1)));
    let other = format!(".{}.deleting", name(2));
    put(&format!("{FOLDER}/{plain}/x"))?;
    put(&format!("{FOLDER}/{other}/x"))?;
    put(&format!("{FOLDER}/20261201-000001-000001-item.png"))?;
    put(&format!("{FOLDER}/my-capture/x"))?;
    put(&format!("/data/other/{other}/x"))?;
    put("/data/other/20261201-000001-000001-item.png")?;
    put("/data/debug/20261201-000001-000001-item.png")?;
    put("/data/debug/20261201-000001-000001-item.txt")?;
    put("/data/debug/notes.txt")?;
    put("/data/debug/20261201-000002-000002-item.png/x")?;
    let (long, inside) = (format!("{plain}-x"), format!("x/{other}"));
    let wrong = [
        (FOLDER, Change::DeleteFolder(&inside)),
        (FOLDER, Change::DeleteFolder(&plain)),
        ("/data/other", Change::DeleteFolder(&other)),
        (FOLDER, Change::Rename(&plain, &other)),
        (FOLDER, Change::Rename(&plain, &long)),
        (FOLDER, Change::Rename("my-capture", ".my-capture.deleting")),
        (FOLDER, Change::Rename("..", &dot)),
        ("/data/other", Change::Rename(&other, &name(2))),
        ("/data/debug", Change::DeleteFile("notes.txt")),
        ("/data/debug", Change::DeleteFile("20261201-000001-000001-item.txt")),
        ("/data/debug", Change::DeleteFile("20261201-000002-000002-item.png")),
        ("/data/other", Change::DeleteFile("20261201-000001-000001-item.png")),
        (FOLDER, Change::DeleteFile("20261201-000001-000001-item.png")),
    ];
    for (folder, what) in wrong {
        let done = change(&*world.files, Path::new(folder), what);
        assert!(matches!(done, Err(Problem::Value(_))), "{what:?} in {folder}: {done:?}");
    }
    assert!(common::locked(&world.files.done).is_empty());
    put(&format!("{FOLDER}/{dot}/x"))?;
    let taken = change(&*world.files, Path::new(FOLDER), Change::Rename(&plain, &dot));
    assert!(taken.is_err_and(|why| why.is_exists()));
    Ok(())
}

#[test]
fn an_error_in_one_limit_at_the_start_does_not_stop_the_other() -> Result<(), Problem> {
    let world = World::new();
    let keeper = keeper(&world);
    keeper.at_start(Path::new("/data"), 1, 1); // no folders yet
    assert!(world.said().is_empty() && !world.files.exists(Path::new("/data")));
    for number in 1..=3 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
        picture(&world, number).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    world.put(&format!("{FOLDER}/{}/recording.jsonl", name(1)), "[1]\n").map_err(Problem::with(Path::new(FOLDER)))?;
    keeper.at_start(Path::new("/data"), 1, 1);
    let said = world.said();
    assert!(said.first().is_some_and(|line| line.starts_with("Error: the capture limit could not be applied at start: ")), "{said:?}");
    assert_eq!((world.names(FOLDER).len(), world.names("/data/debug").len()), (3, 2));
    Ok(())
}

#[test]
fn a_limit_that_is_no_whole_number_from_1_is_the_default() {
    let given = [
        (Json::from(3), 3),
        (1.into(), 1),
        (0.into(), 1000),
        (Json::Whole(-2), 1000),
        (true.into(), 1000),
        (false.into(), 1000),
        (2.5.into(), 1000),
        ("7".into(), 1000),
        (Json::Null, 1000),
    ];
    for (value, expected) in given {
        assert_eq!(current(Some(&value), 1000), expected, "{value:?}");
    }
    assert_eq!(current(None, 1000), 1000);
}

#[test]
fn a_name_needs_a_day_and_a_time_that_exist() {
    let there =
        ["20261208-000000", "20261208-235959", "00010101-000000", "20240229-120000", "20200229-120000", "19800229-120000", "20000229-120000", "20260131-120000", "20260430-120000"];
    let not = [
        "00000101-000000",
        "20260100-120000",
        "20260132-120000",
        "20260229-120000",
        "19000229-120000",
        "20260431-120000",
        "20260001-120000",
        "20261301-120000",
        "20261208-240000",
        "20261208-006000",
        "20261208-000060",
        "20261208-000061",
    ];
    for (names, right) in [(&there[..], true), (&not[..], false)] {
        for name in names {
            assert_eq!(capture_key(&format!("capture-{name}")).is_some(), right, "{name}");
            assert_eq!(picture_key(&format!("{name}-000001-item")).is_some(), right, "{name}");
        }
    }
}

#[test]
fn a_name_that_leads_elsewhere_is_told_as_such() {
    let world = World::new();
    for name in ["x/y", "x\\y", "", ".", ".."] {
        let done = change(&*world.files, Path::new(FOLDER), Change::DeleteFolder(name));
        assert!(done.is_err_and(|why| why.to_string().ends_with(" is not a bare name")), "{name}");
    }
}

#[test]
fn only_an_unsorted_capture_with_its_one_picture_is_counted() -> Result<(), Problem> {
    let world = World::new();
    let put = |path: String, text: &str| world.put(&path, text).map_err(Problem::with(Path::new(FOLDER)));
    for number in 1..=6 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    let header = |more: &str| format!("{{\"type\": \"header\", \"format\": 1, \"notes\": \"{CAPTURE_NOTE}\"{more}}}\n");
    let frame = "{\"type\": \"frame\", \"t\": 0.0}\n";
    put(format!("{FOLDER}/{}/recording.jsonl", name(1)), &(header(", \"category\": null") + frame))?;
    put(format!("{FOLDER}/{}/recording.jsonl", name(2)), &(header(", \"category\": \"\"") + frame))?;
    put(format!("{FOLDER}/{}/recording.jsonl", name(3)), &(header(", \"category\": \"shop\"") + frame))?;
    put(format!("{FOLDER}/{}/recording.jsonl", name(4)), &header(""))?; // no picture is written there
    let frames = format!("{FOLDER}/{}/frames", name(5));
    world.files.files.replace(&Path::new(&frames).join("000001.png"), &Path::new(&frames).join("000002.png")).map_err(Problem::with(Path::new(FOLDER)))?;
    assert_eq!(counted_captures(&*world.files, Path::new(FOLDER))?, [name(1), name(2), name(6)]);
    Ok(())
}

#[test]
fn a_folder_with_a_picture_s_name_is_not_counted() -> io::Result<()> {
    let world = World::new();
    let stem = picture(&world, 1)?;
    world.put("/data/debug/20261201-000002-000002-item.png/x", "x")?;
    world.put("/data/debug/20261201-000002-000002-item.json", "{}")?;
    assert_eq!(counted_pictures(&*world.files, Path::new("/data/debug")), [stem]);
    Ok(())
}

#[test]
fn a_capture_that_is_kept_back_is_not_told_as_left_for_later() -> Result<(), Problem> {
    let world = World::new();
    for number in 1..=3 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    world.files.when(|files, what, path| if what == "rename" && path.ends_with(name(1)) { files.write(&path.join("about.json"), b"{}") } else { Ok(()) });
    assert_eq!(keeper(&world).captures(Path::new(FOLDER), 1, None)?, [name(2)]);
    assert_eq!(world.said().last(), Some(&format!("Info: kept 1 captures; deleted the oldest: {}", name(2))));
    // With one more over the limit than are deleted at once, that one is told
    let world = World::new();
    for number in 1..=13 {
        capture(&world, &name(number)).map_err(Problem::with(Path::new(FOLDER)))?;
    }
    world.files.when(|files, what, path| if what == "rename" && path.ends_with(name(1)) { files.write(&path.join("about.json"), b"{}") } else { Ok(()) });
    assert_eq!(keeper(&world).captures(Path::new(FOLDER), 1, None)?.len(), 9);
    assert!(world.said().last().is_some_and(|line| line.ends_with("; 9 deleted, 2 more over the limit are left for later")));
    Ok(())
}
