//! For the owner alone, with the game open: `cargo test -p leafpeek-mac-dev --test live -- --ignored --test-threads=1`. It takes pictures of the game's window,
//! which needs the permission to record the screen. Nothing is sent to the game. Follows `tests/platform_contract/test_contract.py`.
#![cfg(target_os = "macos")]

use std::error::Error;
use std::sync::Arc;
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

use leafpeek_mac_dev as mac;
use system::{CaptureReason, GameWindow, Platform};

type Done = Result<(), Box<dyn Error>>;

const LIMIT: Duration = Duration::from_secs(5);

fn open() -> Result<(Platform, GameWindow), Box<dyn Error>> {
    let begun = Instant::now();
    let found = mac::platform(Arc::new(move || begun.elapsed().as_secs_f64()));
    if let Some(missing) = found.permissions.missing() {
        return Err(missing.into());
    }
    let window = found.windows.find_game_window()?.ok_or("open the game first")?;
    Ok((found, window))
}

#[test]
#[ignore = "takes a picture of the game: needs the game open and the permission to record the screen"]
fn a_picture_has_the_size_and_the_colours_of_the_game() -> Done {
    let (found, window) = open()?;
    let frame = found.frames.grab(&window, LIMIT).map_err(|failure| format!("{failure:?}"))?;
    assert_eq!((frame.pixels().height(), frame.pixels().width()), (window.drawing.height as usize, window.drawing.width as usize));
    if (window.drawing.width, window.drawing.height) != (1366, 768) {
        println!("the colours are only checked at 1366 x 768");
        return Ok(());
    }
    // The left end of the HP bar, which is red unless HP is 0.
    let patch = frame.pixels().view().cut(picture::Area { top: 754, left: 504, height: 8, width: 8 }).copied();
    let sum = |at: usize| patch.view().rows().flatten().filter_map(|pixel| pixel.get(at)).map(|&value| f64::from(value)).sum::<f64>() / 64.0;
    let [blue, green, red] = [0, 1, 2].map(sum);
    assert!(red > blue + 100.0 && red > green + 100.0, "blue {blue:.0}, green {green:.0}, red {red:.0}");
    Ok(())
}

#[test]
#[ignore = "takes pictures of the game: needs the game open and the permission to record the screen"]
fn closing_ends_a_picture_under_way_within_a_second() -> Done {
    let (found, window) = open()?;
    let (ended, ending) = mpsc::channel();
    let (begun, beginning) = mpsc::channel();
    let frames = found.frames.clone();
    thread::spawn(move || {
        loop {
            let _ = begun.send(());
            if let Err(failure) = frames.grab(&window, Duration::from_secs(10)) {
                let _ = ended.send(failure.reason);
                return;
            }
        }
    });
    for _ in 0..3 {
        beginning.recv_timeout(LIMIT)?; // the third is under way after two whole ones
    }
    found.frames.close();
    let reason = ending.recv_timeout(Duration::from_secs(1))?;
    assert!(matches!(reason, CaptureReason::Failed | CaptureReason::TimedOut), "{reason:?}");
    Ok(())
}

#[test]
#[ignore = "takes pictures of the game: needs the game open and the permission to record the screen"]
fn three_sources_one_after_another_each_give_a_picture() -> Done {
    for _ in 0..3 {
        let (found, window) = open()?;
        found.frames.grab(&window, LIMIT).map_err(|failure| format!("{failure:?}"))?;
        found.frames.close();
    }
    Ok(())
}

#[test]
#[ignore = "takes pictures of the game: needs the game open and the permission to record the screen"]
fn the_probe_tells_how_the_game_looks_to_macos() {
    let (text, pictures) = mac::probe::told(Arc::new(|| 0.0));
    println!("{text}");
    assert_eq!(pictures.len(), 2);
}

#[test]
#[ignore = "macOS may ask for the permission to record the screen"]
fn asking_for_the_permission_shows_the_system_s_own_question() {
    let found = mac::platform(Arc::new(|| 0.0));
    found.permissions.request();
    println!("{}", found.permissions.missing().unwrap_or_else(|| "The permission is given.".to_owned()));
}
