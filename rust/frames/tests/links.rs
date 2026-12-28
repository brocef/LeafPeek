//! Symbolic links among the captures and the debug pictures, on the computer's own disk. After `tests/test_keeping.py`.
#![cfg(unix)] // on Windows a program may make them only with a right that players do not have

use std::fs;
use std::os::unix::fs::symlink;
use std::path::Path;

use files::Disk;
use leafpeek_frames::keeping::{CAPTURE_NOTE, Change, change, counted_captures, counted_pictures};

type Done = Result<(), Box<dyn std::error::Error>>;

fn capture(path: &Path) -> Done {
    fs::create_dir_all(path.join("frames"))?;
    fs::write(path.join("frames/000001.png"), "png")?;
    let header = format!("{{\"type\": \"header\", \"format\": 1, \"notes\": \"{CAPTURE_NOTE}\"}}\n{{\"type\": \"frame\", \"t\": 0.0}}\n");
    Ok(fs::write(path.join("recording.jsonl"), header)?)
}

fn links(folder: &Path) -> Done {
    let (recordings, debug, elsewhere) = (folder.join("recordings"), folder.join("debug"), folder.join("elsewhere"));
    let target = elsewhere.join("capture-20261201-000001");
    capture(&target)?;
    capture(&recordings.join("capture-20261201-000002"))?;
    fs::create_dir_all(&debug)?;
    symlink(&target, recordings.join("capture-20261201-000003"))?;
    symlink(&target, recordings.join(".capture-20261201-000004.deleting"))?;
    // A capture that holds a link in place of its picture, and one with a link for its folder of pictures
    for (name, inside) in [("capture-20261201-000005", "frames/000001.png"), ("capture-20261201-000006", "frames")] {
        let path = recordings.join(name);
        capture(&path)?;
        fs::rename(path.join(inside), folder.join(name))?;
        symlink(folder.join(name), path.join(inside))?;
    }
    let stem = "20261201-000001-000001-item";
    fs::write(elsewhere.join("x.png"), "png")?;
    symlink(elsewhere.join("x.png"), debug.join(format!("{stem}.png")))?;
    fs::write(debug.join(format!("{stem}.json")), "{}")?;

    assert_eq!(counted_captures(&Disk, &recordings)?, ["capture-20261201-000002"]);
    assert!(counted_pictures(&Disk, &debug).is_empty());
    let refused = |folder: &Path, what: Change| assert!(change(&Disk, folder, what).is_err(), "{what:?}");
    refused(&recordings, Change::DeleteFolder(".capture-20261201-000004.deleting"));
    refused(&recordings, Change::Rename("capture-20261201-000003", ".capture-20261201-000003.deleting"));
    refused(&debug, Change::DeleteFile(&format!("{stem}.png")));
    // The folder itself is a link
    fs::create_dir_all(folder.join("linked"))?;
    symlink(&recordings, folder.join("linked/recordings"))?;
    refused(&folder.join("linked/recordings"), Change::Rename("capture-20261201-000002", ".capture-20261201-000002.deleting"));
    assert!(target.join("frames/000001.png").exists() && elsewhere.join("x.png").exists());
    assert!(recordings.join("capture-20261201-000002").is_dir());
    Ok(())
}

#[test]
fn links_are_neither_counted_nor_followed_nor_changed() -> Done {
    let folder = std::env::temp_dir().join(format!("leafpeek-links-{}", std::process::id()));
    fs::create_dir_all(&folder)?;
    let done = links(&fs::canonicalize(&folder)?);
    fs::remove_dir_all(&folder)?;
    done
}
