//! What the book does not hold of the clips: their lines in the log, and recordings that end by an error. After `tests/test_clips.py`.

mod common;

use std::collections::VecDeque;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use common::{Gate, Seconds, World, locked, seen};
use engine::inputs::{FrameInput, Stopped};
use engine::log::{Level, Log};
use engine::now::Between;
use engine::{Look, Observation};
use files::{Files, Memory};
use leafpeek_frames::clips::{Clips, Places};
use leafpeek_frames::cutting::{Purpose, cut};
use leafpeek_frames::keeping::Keeper;
use leafpeek_frames::recording::read_entries;
use leafpeek_frames::replay::observations;
use system::CaptureReason;
use types::Json;

/// The player's home folder is "/data".
fn clips(world: &World, kept: usize) -> Clips {
    let keeper = Arc::new(Keeper::new(world.files.clone(), world.tools.log.clone()));
    let places = Places { recordings: Arc::new(|| PathBuf::from("/data/recordings")), kept: Arc::new(move || kept), keeper, home: Some(PathBuf::from("/data")) };
    Clips::new(Arc::new(Seconds::default()), world.tools.clone(), places).lasting(2.0, 2.0)
}

/// An input that gives these, and then the end.
struct Script(Mutex<VecDeque<Observation>>);

impl FrameInput for Script {
    fn now(&self) -> f64 {
        0.0
    }

    fn next(&self, _stopped: &Stopped) -> Result<Option<Observation>, String> {
        Ok(locked(&self.0).pop_front())
    }
}

/// Clips of these, as long before and after a moment as LeafPeek has them.
fn clips_of(world: &World, given: impl IntoIterator<Item = Observation>) -> Clips {
    let keeper = Arc::new(Keeper::new(world.files.clone(), world.tools.log.clone()));
    let places = Places { recordings: Arc::new(|| PathBuf::from("/data/recordings")), kept: Arc::new(|| 1000), keeper, home: None };
    Clips::new(Arc::new(Script(Mutex::new(given.into_iter().collect()))), world.tools.clone(), places)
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
        if is_picture && written.fetch_add(1, Ordering::SeqCst) >= pictures { Err(io::Error::new(io::ErrorKind::StorageFull, "the disk is full")) } else { Ok(()) }
    });
}

/// Two pictures between each two looks.
#[derive(Default)]
struct WithBetween {
    looks: Seconds,
    given: AtomicUsize,
}

impl FrameInput for WithBetween {
    fn now(&self) -> f64 {
        self.looks.now()
    }

    fn next(&self, stopped: &Stopped) -> Result<Option<Observation>, String> {
        self.looks.next(stopped)
    }

    fn between(&self, _: &Stopped) -> Option<Between> {
        let Look::Picture(picture) = seen(100.0).look else { return None };
        (self.given.fetch_add(1, Ordering::SeqCst) % 3 < 2).then_some(Between { time: 0.5, window: picture.window, pixels: picture.pixels })
    }
}

#[test]
fn a_recording_holds_nothing_of_the_pictures_between_the_looks() -> Result<(), String> {
    let mut written = Vec::new();
    for asks in [false, true] {
        let world = World::new();
        let keeper = Arc::new(Keeper::new(world.files.clone(), world.tools.log.clone()));
        let places = Places { recordings: Arc::new(|| PathBuf::from("/data/recordings")), kept: Arc::new(|| 1000), keeper, home: None };
        let clips = Clips::new(Arc::new(WithBetween::default()), world.tools.clone(), places).lasting(2.0, 2.0);
        let mut between = 0;
        for look in 0..6 {
            clips.next(&Stopped::default())?;
            while asks && clips.between(&Stopped::default()).is_some() {
                between += 1;
            }
            if look == 2 {
                clips.save("item", false);
            }
        }
        clips.close();
        assert_eq!(between, if asks { 12 } else { 0 });
        let folder = Path::new("/data/recordings/auto-item-20261201-201530");
        written.push((world.names(&format!("{}/frames", folder.display())), world.files.read(&folder.join("recording.jsonl")).map_err(|error| error.to_string())?));
    }
    assert!(written.first().is_some_and(|(frames, _)| !frames.is_empty()) && written.first() == written.last());
    Ok(())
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

/// `--record` begins just while the folder of a failed moment is deleted: it is a recording of its own, and loses nothing.
#[test]
fn a_recording_asked_for_while_a_failed_one_is_removed_is_kept() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    let gate = Arc::new(Gate::default());
    let (held, failed) = (gate.clone(), AtomicUsize::new(0));
    world.files.when(move |_, what, path| {
        let ending = path.extension().unwrap_or_default();
        if what == "write" && ending == "png" && failed.fetch_add(1, Ordering::SeqCst) == 0 {
            return Err(io::Error::new(io::ErrorKind::StorageFull, "the disk is full"));
        }
        if what == "remove" {
            held.come();
        }
        Ok(())
    });
    run(&clips, 2)?;
    clips.save("item", false);
    gate.wait_for_it();
    clips.save("item", true);
    assert_eq!(clips.saving(), "auto-item-20261201-201530-2");
    gate.open();
    run(&clips, 1)?;
    clips.close();
    assert_eq!(world.names("/data/recordings"), ["auto-item-20261201-201530-2"]);
    assert_eq!(world.names("/data/recordings/auto-item-20261201-201530-2/frames").len(), 3);
    Ok(())
}

/// The disk is slow, and a second moment begins while the first is still being written.
#[test]
fn whoever_ends_the_program_can_wait_for_every_recording() -> Result<(), String> {
    let world = World::new();
    let clips = Arc::new(clips(&world, 1000));
    let (gate, begun) = (Arc::new(Gate::default()), AtomicUsize::new(0));
    let held = gate.clone();
    world.files.when(move |_, what, _| {
        if what == "write" && begun.fetch_add(1, Ordering::SeqCst) == 0 {
            held.come();
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.save("first", false);
    gate.wait_for_it();
    run(&clips, 3)?; // the first one has all its pictures, and none is written yet
    clips.save("second", false);
    run(&clips, 3)?;
    let (ending, ended) = (clips.clone(), Arc::new(Mutex::new(false)));
    let done = ended.clone();
    let waits = std::thread::spawn(move || {
        ending.wait_until_written();
        *locked(&done) = true;
    });
    assert!(!*locked(&ended));
    gate.open();
    waits.join().map_err(|_| "the thread that waits broke")?;
    assert_eq!(world.names("/data/recordings/auto-first-20261201-201530/frames").len(), 3);
    assert_eq!(world.names("/data/recordings/auto-second-20261201-201530/frames").len(), 5);
    assert_eq!(world.said().len(), 2);
    Ok(())
}

const FIRST: &str = "/data/recordings/auto-item-20261201-201530";

#[test]
fn a_moment_has_ten_seconds_before_it_and_fifteen_after() -> Result<(), String> {
    let world = World::new();
    let clips = clips_of(&world, (0..200).map(|number| seen(f64::from(number) * 0.25)));
    run(&clips, 60)?;
    clips.save("item", false);
    run(&clips, 1)?;
    clips.settle();
    assert_eq!(world.names(&format!("{FIRST}/frames")).len(), 40 + 1 + 1);
    run(&clips, 58)?;
    assert_ne!(clips.saving(), "");
    run(&clips, 1)?;
    assert_eq!(clips.saving(), "");
    clips.close();
    assert_eq!(world.names(&format!("{FIRST}/frames")).len(), 40 + 1 + 60);
    Ok(())
}

#[test]
fn the_newest_picture_of_play_is_neither_an_unread_one_nor_a_failure() -> Result<(), String> {
    let world = World::new();
    let failure = Observation { time: 3.0, look: Look::Nothing { reason: CaptureReason::Minimized, window: None } };
    let clips = clips_of(&world, [seen(1.0), seen(2.0), failure, seen(4.0), seen(5.0)]);
    clips.set_in_play(Arc::new(|time| time < 4.0));
    let newest = || clips.latest_in_play().map(|seen| seen.time);
    let mut found = Vec::new();
    for _ in 0..5 {
        run(&clips, 1)?;
        found.push(newest());
    }
    // A picture is known to show play once the next one is asked for
    assert_eq!(found, [None, Some(1.0), Some(2.0), Some(2.0), Some(2.0)]);
    Ok(())
}

#[test]
fn what_the_player_asks_for_holds_every_picture_once_and_a_moment_only_those_of_play() -> Result<(), String> {
    for (asked, pictures) in [(&[true][..], 4), (&[true, true], 4), (&[false, true], 2), (&[false, true, true], 2), (&[false, false], 0)] {
        let world = World::new();
        let clips = clips(&world, 1000);
        clips.set_in_play(Arc::new(|_| false));
        run(&clips, 3)?;
        asked.iter().for_each(|&until_closed| clips.save("item", until_closed));
        run(&clips, 1)?;
        clips.close();
        assert_eq!(world.names(&format!("{FIRST}/frames")).len(), pictures, "{asked:?}");
    }
    Ok(())
}

/// The first one's folder is not made yet, since the disk is slow.
#[test]
fn a_second_moment_of_one_name_gets_another_before_the_first_has_its_folder() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    let gate = Arc::new(Gate::default());
    let held = gate.clone();
    world.files.when(move |_, what, path| {
        if what == "make" && path.ends_with("auto-item-20261201-201530") {
            held.come();
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.save("item", false);
    gate.wait_for_it();
    run(&clips, 3)?;
    clips.save("item", false);
    assert_eq!(clips.saving(), "auto-item-20261201-201530-2");
    gate.open();
    clips.close();
    assert_eq!(world.names("/data/recordings"), ["auto-item-20261201-201530", "auto-item-20261201-201530-2"]);
    Ok(())
}

#[test]
fn the_line_shown_is_the_last_capture_s_though_an_earlier_one_ends_later() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    let gate = Arc::new(Gate::default());
    let held = gate.clone();
    world.files.when(move |_, what, path| {
        if what == "write" && path.ends_with("capture-20261201-201530/frames/000001.png") {
            held.come();
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.capture_from_overlay();
    gate.wait_for_it();
    clips.capture_from_overlay();
    // Nothing tells when the line changes
    let latest = Instant::now() + Duration::from_secs(20);
    while clips.captured().0 != "saved capture-20261201-201530-2" && Instant::now() < latest {
        std::thread::yield_now();
    }
    gate.open();
    clips.settle();
    assert_eq!(clips.captured().0, "saved capture-20261201-201530-2");
    Ok(())
}

#[test]
fn a_task_s_recording_without_an_end_is_not_taken_for_the_player_s() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    run(&clips, 1)?;
    let begin = |name: &str| clips.record_to(&Path::new("/data/tasks").join(name), "", f64::INFINITY, Arc::new(|_, _| ()));
    assert_eq!(begin("t-1"), "");
    assert_eq!(begin("t-2"), "another recording is being saved (t-1); try again when it ends");
    clips.close();
    Ok(())
}

/// Another program has made a recording of this name since the name was chosen.
#[test]
fn a_moment_that_finds_its_folder_taken_leaves_it_alone_and_takes_another_name() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    world.files.when(|files, what, path| {
        if what == "make" && path.ends_with("auto-item-20261201-201530") {
            files.make_folders(&path.join("frames"))?;
            files.write(&path.join("recording.jsonl"), b"another program's\n")?;
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.save("item", false);
    clips.settle();
    assert_eq!((clips.failed(), clips.saving()), (String::new(), "auto-item-20261201-201530-2".to_owned()));
    assert_eq!(world.names("/data/recordings/auto-item-20261201-201530-2/frames"), ["000001.png"]);
    assert_eq!(world.files.read(&Path::new(FIRST).join("recording.jsonl")).ok().as_deref(), Some(&b"another program's\n"[..]));
    clips.close();
    Ok(())
}

fn refused<T>() -> io::Result<T> {
    Err(io::ErrorKind::PermissionDenied.into())
}

/// Whether this is the picture with this number.
fn is_picture(what: &str, path: &Path, number: usize) -> bool {
    what == "write" && path.ends_with(format!("{number:06}.png"))
}

/// The entries of the first moment's recording, without the header.
fn entries(world: &World) -> Vec<Json> {
    entries_of(world, FIRST)
}

fn entries_of(world: &World, path: &str) -> Vec<Json> {
    read_entries(&*world.files, Path::new(path)).skip(1).filter_map(Result::ok).collect()
}

/// Somebody describes it before the disk is full, or just while it is being removed.
#[test]
fn a_moment_that_somebody_described_is_never_removed() -> Result<(), String> {
    for (described_at, name) in [("write", "000003.png"), ("rename", "auto-item-20261201-201530")] {
        let world = World::new();
        let clips = clips(&world, 1000);
        world.files.when(move |files, what, path| {
            if what == described_at && path.ends_with(name) {
                files.write(&Path::new(FIRST).join("about.json"), b"{\"category\": \"items\"}")?;
            }
            if is_picture(what, path, 3) { Err(io::Error::new(io::ErrorKind::StorageFull, "the disk is full")) } else { Ok(()) }
        });
        run(&clips, 3)?;
        clips.save("item", false);
        clips.settle();
        assert_eq!(clips.failed(), "auto-item-20261201-201530 could not be written: the disk is full");
        assert_eq!(world.names("/data/recordings"), ["auto-item-20261201-201530"], "{described_at}");
        assert_eq!(world.names(FIRST), ["about.json", "frames", "recording.jsonl"]);
        // One that is described already is not moved aside even for a moment
        assert_eq!(locked(&world.files.done).iter().any(|done| done.starts_with("rename ")), described_at == "rename");
        assert_eq!(world.names(&format!("{FIRST}/frames")), ["000001.png", "000002.png"]);
        clips.close();
    }
    Ok(())
}

#[test]
fn one_refused_access_costs_a_moment_no_picture_that_it_has() -> Result<(), String> {
    type Refuses = fn(&str, &Path) -> bool;
    let cases: [(&str, Refuses, usize); 4] = [
        ("the first picture", |what, path| is_picture(what, path, 1), 0),
        ("the third picture", |what, path| is_picture(what, path, 3), 2),
        ("the end", |what, path| what == "sync" && path.ends_with("recording.jsonl"), 5),
        // An open file is not opened again, so nobody can be in its way
        ("a second opening", |what, path| what == "append" && path.ends_with("recording.jsonl"), 5),
    ];
    for (name, refuses, left) in cases {
        let world = World::new();
        let clips = clips(&world, 1000);
        world.files.when(move |_, what, path| if refuses(what, path) { refused() } else { Ok(()) });
        run(&clips, 3)?;
        clips.save("item", false);
        run(&clips, 2)?;
        clips.close();
        assert_eq!(world.files.exists(Path::new(FIRST)), left > 0, "{name}");
        assert_eq!(entries(&world).len(), left, "{name}");
        assert_eq!(locked(&world.files.done).iter().filter(|done| *done == "open recording.jsonl").count(), 1, "{name}");
    }
    Ok(())
}

#[test]
fn a_capture_whose_picture_is_saved_stays_though_its_end_is_refused() -> Result<(), String> {
    for (refused_at, left) in [("sync", 1), ("add", 0)] {
        let world = World::new();
        let clips = clips(&world, 1000);
        let header = AtomicUsize::new(0);
        world.files.when(move |_, what, _| if what == refused_at && (what == "sync" || header.fetch_add(1, Ordering::SeqCst) > 0) { refused() } else { Ok(()) });
        run(&clips, 1)?;
        clips.capture_from_overlay();
        clips.settle();
        assert_eq!(world.names("/data/recordings").len(), left, "{refused_at}");
        clips.close();
    }
    Ok(())
}

#[test]
fn what_a_display_shows_of_a_failure_has_no_home_folder() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    world.files.when(|_, what, path| if what == "write" && path.extension().is_some_and(|ending| ending == "png") { refused() } else { Ok(()) });
    run(&clips, 1)?;
    let told = Arc::new(Mutex::new(String::new()));
    let heard = told.clone();
    clips.capture_from_overlay();
    clips.save("item", false);
    clips.capture_to(Path::new("/data/tasks/t-1"), "", Arc::new(move |_, text| locked(&heard).push_str(text)));
    clips.settle();
    let (told, captured) = (locked(&told).clone(), clips.captured().0);
    world.files.when(|_, what, _| if what == "make" { refused() } else { Ok(()) });
    let not_begun = clips.capture_to(Path::new("/data/tasks/t-2"), "", Arc::new(|_, _| ()));
    for text in [clips.failed(), captured, told, not_begun] {
        assert!(text.contains(" could not be written: ") && text.contains("'~/") && !text.contains("/data"), "{text}");
    }
    clips.close();
    Ok(())
}

/// The disk stands still at the first picture. There is room for four more of 36 bytes, and it counts as full until half of it is free again.
#[test]
fn a_disk_that_is_too_slow_costs_pictures_and_the_recording_and_the_log_say_so() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000).with_room(4 * 36);
    let gate = Arc::new(Gate::default());
    let held = gate.clone();
    world.files.when(move |_, what, path| {
        if is_picture(what, path, 1) {
            held.come();
        }
        Ok(())
    });
    run(&clips, 3)?;
    clips.save("item", true); // seconds 1 to 3, which are in memory anyway
    gate.wait_for_it();
    run(&clips, 7)?; // 4 to 7 wait, and 8 to 10 are left out
    let line = "Warning: the disk is too slow for the recording auto-item-20261201-201530: pictures are left out of it, and it says where";
    assert_eq!(world.said(), [line], "told at once, and once");
    gate.open();
    clips.settle();
    run(&clips, 2)?;
    clips.close();
    let told: Vec<String> =
        entries(&world).iter().map(|entry| entry.get("text").and_then(Json::text).map_or_else(|| entry.get("t").map(Json::repr).unwrap_or_default(), str::to_owned)).collect();
    let gap = "3 pictures were left out from here to 9.0 seconds, because the disk was too slow; the game itself went on";
    assert_eq!(told, ["0.0", "1.0", "2.0", "3.0", "4.0", "5.0", "6.0", gap, "10.0", "11.0"]);
    // A part has seconds of its own, and so has a part of the part
    let part = |of: &str, name: &str, start: f64| -> Result<Vec<(f64, String)>, String> {
        let (of, to) = (Path::new("/data/recordings").join(of), Path::new("/data/recordings").join(name));
        cut(&*world.files, &of, &to, (start, 60.0), Purpose { category: "", notes: "" }).map_err(|why| why.to_string())?;
        let notes = read_entries(&*world.files, &to).skip(1).filter_map(Result::ok).filter(|entry| entry.get("type").and_then(Json::text) == Some("note"));
        Ok(notes.map(|note| (note.get("t").and_then(Json::number).unwrap_or(-1.0), note.get("text").and_then(Json::text).unwrap_or_default().to_owned())).collect())
    };
    let begins = |to: &str| format!("this part begins in a gap: pictures were left out up to {to} seconds, because the disk was too slow; the game itself went on");
    assert_eq!(part("auto-item-20261201-201530", "before", 5.5)?, [(1.5, gap.replace("9.0", "3.5"))]);
    assert_eq!(part("auto-item-20261201-201530", "within", 8.0)?, [(0.0, begins("1.0"))]);
    assert_eq!(part("before", "again", 2.0)?, [(0.0, begins("1.5"))]);
    assert_eq!(part("within", "same", 0.0)?, [(0.0, begins("1.0"))]);
    assert_eq!(part("within", "later", 0.5)?, [(0.0, begins("0.5"))]);
    assert_eq!(part("within", "behind", 1.5)?, []);
    let times: Vec<_> = observations(world.files.clone(), Path::new(FIRST)).map(|seen| seen.map(|seen| seen.time)).collect::<Result<_, _>>()?;
    assert_eq!(times, [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 10.0, 11.0], "it can still be played");
    assert_eq!(world.said(), ["Info: the recording auto-item-20261201-201530 was saved"]);
    Ok(())
}

/// Else each new moment would hold ten seconds more, for as long as the disk stands still.
#[test]
fn moments_one_after_the_other_share_the_room_while_the_disk_stands_still() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000).with_room(4 * 36);
    let gate = Arc::new(Gate::default());
    let held = gate.clone();
    world.files.when(move |_, what, path| {
        if is_picture(what, path, 1) {
            held.come();
        }
        Ok(())
    });
    run(&clips, 1)?;
    for name in ["one", "two", "three"] {
        clips.save(name, false);
        gate.wait_for_it();
        run(&clips, 3)?;
    }
    gate.open();
    clips.close();
    let pictures = |name: &str| world.names(&format!("/data/recordings/auto-{name}-20261201-201530/frames")).len();
    assert_eq!(pictures("one"), 3);
    // Two of the first wait. So there is room for two more, and each other writer can have taken one out of it before it stood still too. Without the
    // limit they are ten
    let others = pictures("two") + pictures("three");
    assert!((2..=4).contains(&others), "{others}");
    Ok(())
}

/// The Development plugin asks for a recording just while LeafPeek ends: nobody would end it any more.
#[test]
fn nothing_begins_once_leafpeek_ends() -> Result<(), String> {
    let world = World::new();
    let clips = Arc::new(clips(&world, 1000));
    run(&clips, 3)?;
    clips.close();
    let ending = "LeafPeek is ending, so nothing more is recorded";
    assert_eq!(clips.record_to(Path::new("/data/tasks/t-1"), "", 60.0, Arc::new(|_, _| ())), ending);
    assert_eq!(clips.capture_to(Path::new("/data/tasks/t-2"), "", Arc::new(|_, _| ())), ending);
    clips.capture_from_overlay();
    assert_eq!(clips.captured().0, ending);
    clips.save("item", false);
    clips.save("run", true);
    assert_eq!(clips.saving(), "");
    ends(&clips)?;
    assert_eq!((world.names("/data/recordings"), world.names("/data/tasks")), (vec![], vec![]));
    Ok(())
}

/// The engine that would close its input broke down, so nobody has said that the recording ends.
#[test]
fn whoever_waits_for_a_recording_that_nobody_ended_ends_it() -> Result<(), String> {
    let world = World::new();
    let clips = Arc::new(clips(&world, 1000));
    run(&clips, 2)?;
    clips.save("item", true);
    ends(&clips)?;
    assert_eq!(entries(&world).len(), 2);
    Ok(())
}

/// `wait_until_written` comes back. The minute is no pause: a test with a fault would never end without it.
fn ends(clips: &Arc<Clips>) -> Result<(), String> {
    let (clips, (tell, hear)) = (clips.clone(), std::sync::mpsc::channel());
    std::thread::spawn(move || {
        clips.wait_until_written();
        _ = tell.send(());
    });
    hear.recv_timeout(Duration::from_secs(60)).map_err(|_| "it waits for ever".to_owned())
}

/// What each entry is: its second, or the text of a note.
fn told(world: &World) -> Vec<String> {
    told_in(world, FIRST)
}

fn told_in(world: &World, path: &str) -> Vec<String> {
    let text = |entry: &Json| entry.get("text").and_then(Json::text).map(str::to_owned);
    entries_of(world, path).iter().map(|entry| text(entry).unwrap_or_else(|| entry.get("t").map(Json::repr).unwrap_or_default())).collect()
}

#[test]
fn refused_pictures_are_left_out_of_what_the_player_records_and_it_goes_on() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1000);
    world.files.when(|files, what, path| {
        if ![3, 4, 6].iter().any(|&number| is_picture(what, path, number)) {
            return Ok(());
        }
        files.write(path, b"half a pict")?;
        refused()
    });
    run(&clips, 1)?;
    clips.save("item", true);
    run(&clips, 6)?;
    clips.close();
    let gap = |pictures: &str, to: &str| format!("{pictures} left out from here to {to} seconds, because writing was refused (Permission denied); the game itself went on");
    assert_eq!(told(&world), ["0.0", "1.0", &gap("2 pictures were", "3.0"), "4.0", &gap("1 picture was", "5.0"), "6.0"]);
    assert_eq!(world.names(&format!("{FIRST}/frames")), ["000001.png", "000002.png", "000005.png", "000007.png"], "no half picture is left");
    assert_eq!(clips.failed(), "");
    let line = "Warning: a picture could not be written into the recording auto-item-20261201-201530 (Permission denied): it is left out, the recording goes on, and it says where pictures are missing";
    assert_eq!(world.said(), [line, "Info: the recording auto-item-20261201-201530 was saved"]);
    let times: Vec<_> = observations(world.files.clone(), Path::new(FIRST)).map(|seen| seen.map(|seen| seen.time)).collect::<Result<_, _>>()?;
    assert_eq!(times, [0.0, 1.0, 4.0, 6.0], "it can still be played");
    Ok(())
}

#[test]
fn what_the_player_records_ends_when_its_folder_is_gone_the_disk_is_full_or_every_picture_is_refused() -> Result<(), String> {
    type Refuses = fn(&Memory, usize) -> io::Result<()>;
    let gone: Refuses = |files, picture| {
        if picture < 3 {
            return Ok(());
        }
        files.remove_all(Path::new("/data/recordings"))?;
        Err(io::ErrorKind::NotFound.into())
    };
    let full: Refuses = |_, picture| if picture < 3 { Ok(()) } else { Err(io::Error::new(io::ErrorKind::StorageFull, "the disk is full")) };
    let always: Refuses = |_, picture| if picture < 3 { Ok(()) } else { refused() };
    for (name, refuses, tried) in [("gone", gone, 3), ("full", full, 3), ("always", always, 2 + 20)] {
        let world = World::new();
        let clips = clips(&world, 1000);
        let count = AtomicUsize::new(0);
        world.files.when(move |files, what, path| {
            let is_picture = what == "write" && path.extension().is_some_and(|ending| ending == "png");
            if is_picture { refuses(files, count.fetch_add(1, Ordering::SeqCst) + 1) } else { Ok(()) }
        });
        run(&clips, 1)?;
        clips.save("item", true);
        for _ in 0..40 {
            run(&clips, 1)?;
            clips.settle();
        }
        assert!(clips.failed().starts_with("auto-item-20261201-201530 could not be written: "), "{name}: {}", clips.failed());
        assert_eq!(clips.saving(), "", "{name}");
        let pictures = locked(&world.files.done).iter().filter(|done| done.starts_with("write ") && done.ends_with(".png")).count();
        assert_eq!(pictures, tried, "{name}");
        clips.close();
        if name == "always" {
            let gap = "20 pictures were left out from here to 21.0 seconds, because writing was refused (Permission denied); the game itself went on";
            assert_eq!(told(&world), ["0.0", "1.0", gap]);
        }
    }
    Ok(())
}

/// LeafPeek itself breaks off (a panic) at each picture for which `breaks` says so.
fn breaking(world: &World, breaks: fn(usize) -> bool) {
    let count = AtomicUsize::new(0);
    world.files.when(move |_, what, path| {
        let is_picture = what == "write" && path.extension().is_some_and(|ending| ending == "png");
        assert!(!is_picture || !breaks(count.fetch_add(1, Ordering::SeqCst) + 1), "a made break");
        Ok(())
    });
}

const BROKE: &str = "it broke at frames/tests/clips.rs:";

/// Else its pictures would wait in memory for ever, the player would hear nothing, and no moment would be recorded again.
#[test]
fn a_moment_during_which_leafpeek_breaks_fails_and_the_next_one_is_recorded() -> Result<(), String> {
    for (breaks, left) in [((|picture| picture == 1) as fn(usize) -> bool, 0), (|picture| picture == 3, 2)] {
        let world = World::new();
        let clips = Arc::new(clips(&world, 1000).with_room(4 * 36));
        breaking(&world, breaks);
        run(&clips, 3)?;
        clips.save("item", false);
        soon(&clips, Clips::settle)?;
        assert!(clips.failed().starts_with(&format!("auto-item-20261201-201530 could not be written: {BROKE}")), "{}", clips.failed());
        assert_eq!(clips.saving(), "");
        assert_eq!(world.names(&format!("{FIRST}/frames")).len(), left, "what is written stays, and an empty recording does not");
        assert!(world.said().iter().any(|line| line.starts_with("Error: the recording auto-item-20261201-201530 could not be written: it broke at ")));
        clips.save("level", false);
        for _ in 0..6 {
            run(&clips, 1)?;
            soon(&clips, Clips::settle)?;
        }
        assert_eq!(world.said(), ["Info: the recording auto-level-20261201-201530 was saved"], "no picture is left out: the room was given back");
        clips.close();
    }
    Ok(())
}

/// As after pictures that the disk refused.
#[test]
fn what_the_player_records_goes_on_after_a_break_and_ends_after_many() -> Result<(), String> {
    for (breaks, goes_on) in [((|picture| picture == 3) as fn(usize) -> bool, true), (|picture| picture >= 3, false)] {
        let world = World::new();
        let clips = Arc::new(clips(&world, 1000));
        breaking(&world, breaks);
        run(&clips, 1)?;
        clips.save("run", true);
        for _ in 0..40 {
            run(&clips, 1)?;
            soon(&clips, Clips::settle)?;
        }
        assert_eq!(!clips.saving().is_empty(), goes_on);
        assert_eq!(clips.failed().contains(&format!("auto-run-20261201-201530 could not be written: {BROKE}")), !goes_on, "{}", clips.failed());
        clips.close();
        let said = world.said();
        assert!(said.first().is_some_and(|line| line.contains(&format!("(it broke at {}", "frames/tests/clips.rs:")) && line.contains("the recording goes on")), "{said:?}");
        let pictures = world.names("/data/recordings/auto-run-20261201-201530/frames").len();
        assert_eq!(pictures, if goes_on { 40 } else { 2 });
        let notes = read_entries(&*world.files, Path::new("/data/recordings/auto-run-20261201-201530"))
            .filter_map(Result::ok)
            .filter_map(|entry| Some(entry.get("text")?.text()?.to_owned()));
        assert!(notes.last().is_some_and(|note| note.contains(BROKE)), "the recording says what is missing");
    }
    Ok(())
}

#[test]
fn a_capture_and_a_task_s_recording_that_break_are_told_too() -> Result<(), String> {
    let world = World::new();
    let clips = Arc::new(clips(&world, 1000));
    breaking(&world, |_| true);
    run(&clips, 1)?;
    let told = Arc::new(Mutex::new(Vec::new()));
    let hears = |told: &Arc<Mutex<Vec<String>>>| {
        let heard = told.clone();
        Arc::new(move |status: &str, text: &str| locked(&heard).push(format!("{status}: {text}")))
    };
    clips.capture_from_overlay();
    soon(&clips, Clips::settle)?;
    assert!(clips.captured().0.starts_with(&format!("capture-20261201-201530 could not be written: {BROKE}")), "{}", clips.captured().0);
    assert_eq!(clips.capture_to(Path::new("/data/tasks/t-1"), "", hears(&told)), "");
    soon(&clips, Clips::settle)?;
    assert_eq!(clips.record_to(Path::new("/data/tasks/t-2"), "", 60.0, hears(&told)), "");
    soon(&clips, Clips::settle)?;
    assert_eq!(clips.saving(), "");
    let told = locked(&told).clone();
    let [one, started, two] = told.as_slice() else { return Err(format!("{told:?}")) };
    assert!(one.starts_with(&format!("failed: t-1 could not be written: {BROKE}")) && started == "started: recording t-2", "{told:?}");
    assert!(two.starts_with(&format!("failed: t-2 could not be written: {BROKE}")), "{told:?}");
    // Who hears of it can break too
    assert_eq!(clips.record_to(Path::new("/data/tasks/t-3"), "", 60.0, Arc::new(|status, _| assert_ne!(status, "failed", "a made break"))), "");
    soon(&clips, Clips::settle)?;
    assert_eq!(clips.saving(), "");
    clips.close();
    Ok(())
}

/// Does this on a thread of its own, and gives what it gave. The minute is no pause: a test with a fault would never end without it.
fn soon<T: Send + 'static>(clips: &Arc<Clips>, work: impl FnOnce(&Clips) -> T + Send + 'static) -> Result<T, String> {
    let (clips, (tell, hear)) = (clips.clone(), std::sync::mpsc::channel());
    std::thread::spawn(move || _ = tell.send(work(&clips)));
    hear.recv_timeout(Duration::from_secs(20)).map_err(|_| "a disk that stands still holds it up".to_owned())
}

type Begins = fn(&Clips) -> String;

/// The disk stands still while a folder is made or looked for. The overlay, the page and the engine must not wait for it.
#[test]
fn a_disk_that_stands_still_when_something_begins_holds_nobody_else_up() -> Result<(), String> {
    let cases: [(&str, bool, Begins); 4] = [
        ("capture-20261201-201530", false, |clips| {
            clips.capture_from_overlay();
            String::new()
        }),
        ("auto-item-20261201-201530", true, |clips| {
            clips.save("item", false);
            String::new()
        }),
        ("t-1", false, |clips| clips.capture_to(Path::new("/data/tasks/t-1"), "", Arc::new(|_, _| ()))),
        ("t-2", true, |clips| clips.record_to(Path::new("/data/tasks/t-2"), "", 3.0, Arc::new(|_, _| ()))),
    ];
    for (name, records, begins) in cases {
        let world = World::new();
        let clips = Arc::new(clips(&world, 1000));
        run(&clips, 2)?;
        let (gate, first) = (Arc::new(Gate::default()), AtomicUsize::new(0));
        let held = gate.clone();
        world.files.when(move |_, what, path| {
            if ["about", "make"].contains(&what) && path.ends_with(name) && first.fetch_add(1, Ordering::SeqCst) == 0 {
                held.come();
            }
            Ok(())
        });
        let of_it = clips.clone();
        let beginning = std::thread::spawn(move || begins(&of_it));
        gate.wait_for_it();
        let others = soon(&clips, |clips| (run(clips, 2), clips.captured(), clips.saving(), clips.failed()));
        gate.open();
        let refused = beginning.join().map_err(|_| "it broke")?;
        others.map_err(|why| format!("{name}: {why}"))?.0?;
        assert_eq!(refused, "", "{name}");
        run(&clips, 3)?;
        clips.close();
        let path = Path::new(if name.starts_with('t') { "/data/tasks" } else { "/data/recordings" }).join(name);
        let times: Vec<_> = read_entries(&*world.files, &path).skip(1).filter_map(|entry| entry.ok()?.get("t")?.number()).collect();
        // A recording has the pictures too that came meanwhile
        assert_eq!(times, if records { vec![0.0, 1.0, 2.0, 3.0] } else { vec![0.0] }, "{name}");
    }
    Ok(())
}

/// LeafPeek ends, or a moment is recorded, while the folder of a task's recording is made.
#[test]
fn a_task_s_recording_that_comes_too_late_is_refused_and_leaves_nothing() -> Result<(), String> {
    for ends in [true, false] {
        for name in ["t-1", "t-2"] {
            let world = World::new();
            let clips = Arc::new(clips(&world, 1000));
            run(&clips, 2)?;
            let gate = Arc::new(Gate::default());
            let held = gate.clone();
            world.files.when(move |_, what, path| {
                if what == "make" && path.ends_with(name) {
                    held.come();
                }
                Ok(())
            });
            let of_it = clips.clone();
            let beginning = std::thread::spawn(move || {
                let (path, told) = (Path::new("/data/tasks").join(name), Arc::new(|_: &str, _: &str| ()));
                if name == "t-1" { of_it.capture_to(&path, "", told) } else { of_it.record_to(&path, "", 60.0, told) }
            });
            gate.wait_for_it();
            let done = soon(&clips, move |clips| if ends { clips.close() } else { clips.save("item", false) });
            gate.open();
            let refused = beginning.join().map_err(|_| "it broke")?;
            done?;
            let expected = match (ends, name) {
                (true, _) => "LeafPeek is ending, so nothing more is recorded",
                (false, "t-1") => "",
                (false, _) => "another recording is being saved (auto-item-20261201-201530); try again when it ends",
            };
            assert_eq!(refused, expected);
            clips.close();
            assert_eq!(world.names("/data/tasks").is_empty(), !expected.is_empty(), "{name}");
        }
    }
    Ok(())
}

/// The clock says that the time is over at the second look at it.
#[test]
fn the_end_of_reading_waits_once_for_all_recordings_and_not_for_each() -> Result<(), String> {
    let mut world = World::new();
    let looks = AtomicUsize::new(0);
    world.tools.clock = Arc::new(move || 20.0 * looks.fetch_add(1, Ordering::SeqCst) as f64);
    let clips = clips(&world, 1000);
    let gate = Arc::new(Gate::default());
    let held = gate.clone();
    world.files.when(move |_, what, path| {
        if is_picture(what, path, 1) {
            held.come();
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.save("item", false);
    clips.capture_from_overlay();
    gate.wait_for_it();
    let begun = Instant::now();
    clips.close();
    let took = begun.elapsed();
    assert!(clips.is_writing());
    gate.open();
    clips.wait_until_written();
    assert!(!clips.is_writing() && took < Duration::from_secs(5), "{took:?}");
    assert_eq!(world.names("/data/recordings").len(), 2);
    Ok(())
}

/// The capture is there and whole, so the player must not read that it could not be written.
#[test]
fn a_capture_is_saved_though_leafpeek_breaks_while_it_clears_old_ones() -> Result<(), String> {
    let world = World::new();
    let clips = clips(&world, 1);
    run(&clips, 1)?;
    clips.capture_from_overlay();
    clips.settle();
    world.said();
    world.files.when(|_, what, _| {
        assert_ne!(what, "rename", "a made break");
        Ok(())
    });
    clips.capture_from_overlay();
    clips.settle();
    assert_eq!(clips.captured().0, "saved capture-20261201-201530-2");
    let said = world.said();
    let line = format!("Error: the screenshot limit could not be applied after the capture capture-20261201-201530-2: {BROKE}");
    assert!(said.iter().any(|said| said.starts_with(&line)), "{said:?}");
    clips.close();
    Ok(())
}

/// There is room for three pictures. Two wait for a recording that then fails, and the log stands still when it is told so.
#[test]
fn a_recording_that_failed_gives_its_room_back_before_the_log_has_answered() -> Result<(), String> {
    let mut world = World::new();
    let (disk, log) = (Arc::new(Gate::default()), Arc::new(Gate::default()));
    let (lines, held) = (world.lines.clone(), log.clone());
    world.tools.log = Log::to(move |level: Level, line: &str| {
        locked(&lines).push(format!("{level:?}: {line}"));
        if line.starts_with("the recording auto-item-") {
            held.come();
        }
    });
    let clips = clips(&world, 1000).with_room(3 * 36);
    let held = disk.clone();
    world.files.when(move |_, what, path| {
        if is_picture(what, path, 1) && path.starts_with(FIRST) {
            held.come();
            return refused();
        }
        Ok(())
    });
    run(&clips, 1)?;
    clips.save("item", false);
    disk.wait_for_it();
    run(&clips, 2)?;
    disk.open();
    log.wait_for_it();
    clips.save("level", false);
    log.open();
    clips.close();
    assert_eq!(world.names("/data/recordings/auto-level-20261201-201530/frames").len(), 3);
    let said = world.said();
    assert!(!said.iter().any(|line| line.contains("too slow")), "{said:?}");
    Ok(())
}

/// Two seconds are kept, and the folder is made only after five more. What came after the longest time is not missing: the recording ends at the next picture.
#[test]
fn a_task_s_recording_says_which_pictures_fell_out_of_memory_while_its_folder_was_made() -> Result<(), String> {
    for (longest, expected) in [
        (60.0, vec!["0.0", "2 pictures were left out from here to 2.0 seconds, because the disk was too slow; the game itself went on", "3.0", "4.0", "5.0", "6.0"]),
        (1.0, vec!["0.0", "1 picture was left out from here to 1.0 seconds, because the disk was too slow; the game itself went on", "6.0"]),
    ] {
        let world = World::new();
        let clips = Arc::new(clips(&world, 1000));
        run(&clips, 3)?; // the first two fall out too, and are not the recording's
        let gate = Arc::new(Gate::default());
        let held = gate.clone();
        world.files.when(move |_, what, path| {
            if what == "make" && path.ends_with("t-1") {
                held.come();
            }
            Ok(())
        });
        let of_it = clips.clone();
        let beginning = std::thread::spawn(move || of_it.record_to(Path::new("/data/tasks/t-1"), "", longest, Arc::new(|_, _| ())));
        gate.wait_for_it();
        run(&clips, 5)?;
        gate.open();
        assert_eq!(beginning.join().map_err(|_| "it broke")?, "");
        run(&clips, 1)?;
        clips.close();
        assert_eq!(told_in(&world, "/data/tasks/t-1"), expected);
        let line = "Warning: the disk is too slow for the recording t-1: pictures are left out of it, and it says where";
        assert_eq!(world.said().iter().filter(|said| *said == line).count(), 1, "told once");
    }
    Ok(())
}
