//! A recording replayed at the pace at which it was made. After `Replay` of `leafpeek/frames/replay.py` with `paced`.

mod common;

use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::Duration;

use common::{World, locked, pixels, window};
use leafpeek_frames::Problem;
use leafpeek_frames::recording::{Folder, Writer};
use leafpeek_frames::replay::{Pace, Replay, made_on};
use system::{CaptureReason, FrameSource, GameWindow, System, WindowFinder};

#[test]
fn a_paced_replay_waits_for_each_entry_s_time_from_the_first_on() -> Result<(), Problem> {
    let world = World::new();
    let path = Path::new("/r");
    let mut writer = Writer::new(&world.tools, path, "", Some(100.0), Folder::New)?;
    writer.frame(&pixels(1), 102.0, &window(), None)?;
    writer.capture_failure(CaptureReason::Minimized, "", Some(102.5))?;
    writer.frame(&pixels(2), 104.0, &window(), None)?;
    writer.frame(&pixels(3), 104.5, &window(), None)?;
    writer.frame(&pixels(4), 104.52, &window(), None)?;
    writer.frame(&pixels(5), 104.54, &window(), None)?;
    writer.frame(&pixels(6), 105.0, &window(), None)?;
    writer.close()?;

    let (now, waits) = (Arc::new(Mutex::new(50.0)), Arc::new(Mutex::new(Vec::new())));
    let (clock, waiting, waited) = (now.clone(), now.clone(), waits.clone());
    let wait = move |seconds: f64| {
        locked(&waited).push(seconds);
        *locked(&waiting) += seconds;
    };
    let replay = Replay::new(world.files.clone(), path, Some(Pace { clock: Arc::new(move || *locked(&clock)), wait: Box::new(wait) }))?;
    let window = replay.find_game_window().ok().flatten().unwrap_or_else(window);
    let grab = || replay.grab(&window, Duration::ZERO).map(|frame| frame.time()).map_err(|why| why.reason);
    assert_eq!(grab(), Ok(2.0)); // the first one comes at once, whatever its time is
    assert_eq!(grab(), Err(CaptureReason::Minimized)); // a failure takes its time too
    *locked(&now) += 1.0; // whoever reads took a second
    assert_eq!(grab(), Ok(4.0));
    *locked(&now) += 2.0; // and now longer than there was time: no wait
    assert_eq!(grab(), Ok(4.5));
    // Two hundredths of a second are waited for, and nothing when the time is just past or just now
    for (reads, time) in [(52.5, 4.52), (52.56, 4.54), (53.0, 5.0)] {
        *locked(&now) = reads;
        assert_eq!(grab(), Ok(time));
    }
    assert_eq!(grab(), Err(CaptureReason::WindowGone));
    let waits: Vec<_> = locked(&waits).iter().map(|wait| (wait * 1000.0).round()).collect();
    assert_eq!(waits, [500.0, 500.0, 20.0]);
    Ok(())
}

#[test]
fn a_recording_tells_the_computer_it_was_made_on() -> std::io::Result<()> {
    let world = World::new();
    for (platform, system) in [("\"mac\"", Some(System::Mac)), ("\"windows\"", Some(System::Windows)), ("\"linux\"", None), ("null", None)] {
        world.put("/r/recording.jsonl", &format!("{{\"type\": \"header\", \"format\": 1, \"platform\": {platform}}}\n"))?;
        assert_eq!(made_on(&*world.files, Path::new("/r")).ok(), Some(system), "{platform}");
    }
    world.put("/r/recording.jsonl", "{\"type\": \"header\", \"format\": 1}\n")?;
    assert_eq!(made_on(&*world.files, Path::new("/r")).ok(), Some(None));
    Ok(())
}

#[test]
fn the_window_that_was_found_counts_before_the_next_picture_s() -> Result<(), Problem> {
    let world = World::new();
    let mut writer = Writer::new(&world.tools, Path::new("/r"), "", Some(0.0), Folder::New)?;
    writer.window_found(&GameWindow { id: 5, ..window() }, Some(0.0))?;
    writer.frame(&pixels(1), 1.0, &window(), None)?;
    writer.close()?;
    let replay = Replay::new(world.files.clone(), Path::new("/r"), None)?;
    assert_eq!(replay.find_game_window().ok().flatten().map(|window| window.id), Some(5));
    Ok(())
}
