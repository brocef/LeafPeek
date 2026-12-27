//! What the book does not hold of the clips: their lines in the log, and recordings that end by an error. After `tests/test_clips.py`.

mod common;

use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

use common::{Seconds, World, locked};
use engine::inputs::{FrameInput, Stopped};
use files::Files;
use leafpeek_frames::clips::{Clips, Places};
use leafpeek_frames::keeping::Keeper;

fn clips(world: &World, kept: usize) -> Clips {
    let keeper = Arc::new(Keeper::new(world.files.clone(), world.tools.log.clone()));
    let places = Places { recordings: Arc::new(|| PathBuf::from("/data/recordings")), kept: Arc::new(move || kept), keeper };
    Clips::new(Arc::new(Seconds::default()), world.tools.clone(), places).lasting(2.0, 2.0)
}

fn run(clips: &Clips, pictures: usize) -> Result<(), String> {
    for _ in 0..pictures {
        clips.next(&Stopped::default())?;
    }
    Ok(())
}

/// The disk is full once so many pictures were written.
fn full_after(world: &World, pictures: usize) {
    let written = AtomicUsize::new(0);
    world.files.when(move |_, what, path| {
        let is_picture = what == "write" && path.extension().is_some_and(|ending| ending == "png");
        if is_picture && written.fetch_add(1, Ordering::SeqCst) >= pictures { Err(io::Error::other("the disk is full")) } else { Ok(()) }
    });
}

#[test]
fn the_log_says_what_became_of_each_recording_and_capture() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    run(&clips, 3)?;
    clips.save("item", false);
    run(&clips, 3)?;
    clips.capture_from_overlay();
    clips.settle();
    let mut said = world.said();
    said.sort();
    assert_eq!(said, ["Info: the capture capture-20261201-201530 was saved", "Info: the recording auto-item-20261201-201530 was saved"]);

    clips.set_in_play(Arc::new(|_| false));
    run(&clips, 6)?;
    clips.save("item", false);
    run(&clips, 3)?;
    clips.close();
    assert_eq!(world.said(), ["Info: the recording auto-item-20261201-201530-2 was not made: it would have held no picture of play"]);
    Ok(())
}

#[test]
fn a_moment_that_fails_leaves_nothing_and_what_was_asked_for_keeps_its_pictures() -> Result<(), String> {
    let folder = "/data/recordings/auto-item-20261201-201530";
    for (until_closed, left) in [(false, vec![]), (true, vec!["000001.png", "000002.png"])] {
        let world = World::new();
        let clips = clips(&world, 1000);
        full_after(&world, 2);
        run(&clips, 3)?;
        clips.save("item", until_closed);
        clips.settle();
        assert_eq!(clips.failed(), "auto-item-20261201-201530 could not be written: the disk is full");
        assert_eq!(clips.saving(), "");
        assert_eq!(world.names(&format!("{folder}/frames")), left);
        assert_eq!(world.files.exists(Path::new(folder)), until_closed);
        assert_eq!(world.said(), ["Error: the recording auto-item-20261201-201530 could not be written: the disk is full"]);
        clips.close();
    }
    Ok(())
}

/// The player starts `--record` while a moment is being saved: from then on the recording is theirs.
#[test]
fn a_moment_that_became_the_player_s_recording_keeps_its_pictures_too() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    run(&clips, 1)?;
    clips.save("item", false);
    clips.save("run", true);
    clips.settle();
    full_after(&world, 0);
    run(&clips, 1)?;
    clips.settle();
    assert_eq!(world.names("/data/recordings/auto-item-20261201-201530/frames"), ["000001.png"]);
    clips.close();
    Ok(())
}

#[test]
fn a_task_s_recording_that_fails_part_way_is_kept_and_the_log_names_its_folder() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    run(&clips, 1)?;
    full_after(&world, 2);
    let told = Arc::new(Mutex::new(Vec::new()));
    let heard = told.clone();
    assert_eq!(clips.record_to(Path::new("/data/tasks/t-1"), "task t", 60.0, Arc::new(move |status, text| locked(&heard).push(format!("{status}: {text}")))), "");
    run(&clips, 3)?;
    clips.settle();
    assert_eq!(*locked(&told), ["started: recording t-1", "failed: t-1 could not be written: the disk is full"]);
    assert_eq!(world.names("/data/tasks/t-1/frames"), ["000001.png", "000002.png"]);
    let said = world.said();
    assert_eq!(said.get(1).map(String::as_str), Some("Warning: the task recording t-1 failed part way; what was written before is kept in /data/tasks/t-1"), "{said:?}");
    assert_eq!((clips.failed(), clips.saving()), (String::new(), String::new()));
    clips.save("item", false); // moments are recorded again
    assert_eq!(clips.saving(), "auto-item-20261201-201530");
    clips.close();
    Ok(())
}

#[test]
fn a_capture_is_saved_though_an_old_one_cannot_be_deleted() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1);
    run(&clips, 1)?;
    clips.capture_from_overlay();
    clips.settle();
    world.said();
    world.files.when(|_, what, _| if what == "rename" { Err(io::ErrorKind::PermissionDenied.into()) } else { Ok(()) });
    clips.capture_from_overlay();
    clips.settle();
    assert_eq!(clips.captured(), ("saved capture-20261201-201530-2".to_owned(), 5.0));
    assert_eq!(world.names("/data/recordings"), ["capture-20261201-201530", "capture-20261201-201530-2"]);
    let said = world.said();
    assert!(said.iter().any(|line| line.starts_with("Warning: could not delete the oldest captures: capture-20261201-201530 (")), "{said:?}");
    clips.close();
    Ok(())
}
