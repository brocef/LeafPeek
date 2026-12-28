//! Recordings that meet something of another program's, and how a window on a Mac is written. After `tests/test_recording.py` and `tests/test_cutting.py`.

mod common;

use std::io::ErrorKind;
use std::path::Path;
use std::sync::Arc;

use common::{World, pixels, window};
use files::Files;
use leafpeek_frames::cutting::{Purpose, cut, listing};
use leafpeek_frames::recording::{Folder, Writer};
use leafpeek_frames::{Problem, Program, replay};
use system::{GameWindow, Rect};
use types::Json;

fn recording(world: &World, path: &str, value: u8) -> Result<(), Problem> {
    let mut writer = Writer::new(&world.tools, Path::new(path), "", Some(0.0), Folder::New)?;
    writer.frame(&pixels(value), 0.0, &window(), None)?;
    writer.close()
}

#[test]
fn two_programs_never_write_into_one_recording() -> Result<(), Problem> {
    let world = World::new();
    // The other program makes its recording just after this one looked whether there is one
    world.files.when(|files, what, path| {
        if what == "make" && path.ends_with("r") {
            files.make_folders(&path.join("frames"))?;
            files.write(&path.join("recording.jsonl"), b"another program's\n")?;
        }
        Ok(())
    });
    let begun = Writer::new(&world.tools, Path::new("/data/r"), "", None, Folder::New);
    assert!(begun.err().is_some_and(|why| why.is_exists()));
    assert_eq!(world.files.read(Path::new("/data/r/recording.jsonl")).ok().as_deref(), Some(&b"another program's\n"[..]));
    Ok(())
}

#[test]
fn a_part_is_never_built_in_a_folder_that_could_not_be_removed() -> Result<(), Problem> {
    let world = World::new();
    recording(&world, "/data/r", 200)?;
    world.put("/data/.part.unfinished/frames/000001.png", "a picture of another recording").map_err(Problem::with(Path::new("/data")))?;
    world.files.when(|_, what, path| if what == "remove" && path.ends_with(".part.unfinished") { Err(ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    let done = cut(&*world.files, Path::new("/data/r"), Path::new("/data/part"), (0.0, 1.0), Purpose { category: "checking", notes: "" });
    assert!(done.is_err_and(|why| why.is_exists()));
    let left = world.files.read(Path::new("/data/.part.unfinished/frames/000001.png"));
    assert_eq!(left.ok().as_deref(), Some(&b"a picture of another recording"[..]));
    Ok(())
}

#[test]
fn a_window_on_a_mac_is_written_with_a_fraction_as_macos_tells_it() -> Result<(), Problem> {
    let mut world = World::new();
    let place = Rect { x: 100.0, y: 48.0, width: 4.0, height: 3.0 };
    let (whole, fractions) = ("\"x\": 100, \"y\": 48, \"width\": 4, \"height\": 3", "\"x\": 100.0, \"y\": 48.0, \"width\": 4, \"height\": 3");
    for (path, platform, frame, written) in [("/mac", "mac", Some(place), fractions), ("/browser", "mac", None, whole), ("/pc", "windows", Some(place), whole)] {
        world.tools.program = Arc::new(Program { platform: platform.to_owned(), ..(*world.tools.program).clone() });
        let mut writer = Writer::new(&world.tools, Path::new(path), "", Some(0.0), Folder::New)?;
        writer.frame(&pixels(1), 0.0, &GameWindow { screen: place, frame, ..window() }, None)?;
        let text = world.files.read(&Path::new(path).join("recording.jsonl")).unwrap_or_default();
        assert!(String::from_utf8_lossy(&text).contains(written), "{path}");
        writer.close()?;
    }
    Ok(())
}

#[test]
fn a_recording_deleted_before_it_is_closed_is_no_error() -> Result<(), Problem> {
    let world = World::new();
    let path = Path::new("/data/r");
    let mut writer = Writer::new(&world.tools, path, "", Some(0.0), Folder::New)?;
    writer.frame(&pixels(1), 0.0, &window(), None)?;
    world.files.remove_all(path).map_err(Problem::with(path))?;
    writer.close()
}

#[test]
fn cut_outs_for_a_picture_of_an_absurd_size_are_refused() {
    let world = World::new();
    let entry = Json::parse("{\"type\": \"frame\", \"drawing\": {\"width\": 4000000000, \"height\": 4000000000}, \"crops\": []}");
    let read = entry.map(|entry| replay::load_pixels(&*world.files, Path::new("/r"), &entry));
    assert!(matches!(read, Ok(Err(Problem::Value(_)))));
}

/// Without `PermissionError` for all of the list, as in Python.
#[cfg(unix)]
#[test]
fn a_folder_that_may_not_be_read_does_not_end_the_list() -> Result<(), Box<dyn std::error::Error>> {
    use std::fs::{Permissions, create_dir_all, remove_dir_all, set_permissions, write};
    use std::os::unix::fs::PermissionsExt;

    let folder = std::env::temp_dir().join(format!("leafpeek-list-{}", std::process::id()));
    for name in ["one", "two"] {
        create_dir_all(folder.join(name).join("frames"))?;
        write(folder.join(name).join("recording.jsonl"), "{\"type\": \"header\", \"format\": 1}\n")?;
    }
    set_permissions(folder.join("one/frames"), Permissions::from_mode(0o000))?;
    let found = listing(&files::Disk, &folder);
    set_permissions(folder.join("one/frames"), Permissions::from_mode(0o755))?;
    remove_dir_all(&folder)?;
    assert_eq!(found?.found.iter().map(|one| one.name.as_str()).collect::<Vec<_>>(), ["one", "two"]);
    Ok(())
}
