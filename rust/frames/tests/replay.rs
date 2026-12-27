//! A recording replayed at the pace at which it was made. After `Replay` of `leafpeek/frames/replay.py` with `paced`.

mod common;

use std::path::Path;
use std::sync::{Arc, Mutex};
use std::time::Duration;

use common::{World, locked, pixels, window};
use leafpeek_frames::Problem;
use leafpeek_frames::recording::{Folder, Writer};
use leafpeek_frames::replay::{Pace, Replay};
use system::{CaptureReason, FrameSource, WindowFinder};

#[test]
fn a_paced_replay_waits_for_each_entry_s_time_from_the_first_on() -> Result<(), Problem> {
    let world = World::new();
    let path = Path::new("/r");
    let mut writer = Writer::new(&world.tools, path, "", Some(100.0), Folder::New)?;
    writer.frame(&pixels(1), 102.0, &window(), None)?;
    writer.capture_failure(CaptureReason::Minimized, "", Some(102.5))?;
    writer.frame(&pixels(2), 104.0, &window(), None)?;
    writer.frame(&pixels(3), 104.5, &window(), None)?;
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
    assert_eq!(grab(), Err(CaptureReason::WindowGone));
    assert_eq!(*locked(&waits), [0.5, 0.5]);
    Ok(())
}
