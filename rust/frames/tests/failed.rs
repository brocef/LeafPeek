//! A moment's recording whose removal broke off, on the computer's own disk, where a file can be held.

mod common;

use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use common::{Seconds, Watched, World};
use engine::inputs::{FrameInput, Stopped};
use files::{Disk, Files};
use leafpeek_frames::Tools;
use leafpeek_frames::clips::{Clips, Places};
use leafpeek_frames::keeping::Keeper;

type Done = Result<(), Box<dyn std::error::Error>>;

/// A folder of a test's own, which goes with it.
struct Folder(PathBuf);

impl Folder {
    fn new() -> io::Result<Self> {
        static MADE: AtomicUsize = AtomicUsize::new(0);
        let folder = std::env::temp_dir().join(format!("leafpeek-failed-{}-{}", std::process::id(), MADE.fetch_add(1, Ordering::SeqCst)));
        fs::create_dir_all(folder.join("recordings"))?;
        Ok(Self(folder))
    }

    fn at(&self, name: &str) -> PathBuf {
        self.0.join("recordings").join(name)
    }

    fn names(&self) -> io::Result<Vec<String>> {
        Ok(Disk.list(&self.0.join("recordings"))?.iter().map(|path| path.file_name().unwrap_or_default().to_string_lossy().into_owned()).collect())
    }

    /// A recording with one picture under this name.
    fn put(&self, name: &str) -> io::Result<PathBuf> {
        let path = self.at(name);
        fs::create_dir_all(path.join("frames"))?;
        fs::write(path.join("recording.jsonl"), "{}\n")?;
        fs::write(path.join("frames/000001.png"), "a picture")?;
        Ok(path)
    }

    /// What LeafPeek does at its start.
    fn start(&self, world: &World) {
        Keeper::new(Arc::new(Disk), world.tools.log.clone()).at_start(&self.0, 10, 10);
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        _ = fs::remove_dir_all(&self.0);
    }
}

const LEFT: &str = ".auto-item-20261201-201530.deleting";

/// A moment fails on a full disk, and the disk refuses to delete it too.
fn fail(folder: &Folder, world: &World, refuses: bool) -> Result<(), String> {
    let files = Watched::of(Disk);
    files.when(move |_, what, path| match what {
        "write" if path.extension().is_some_and(|ending| ending == "png") => Err(io::ErrorKind::StorageFull.into()),
        "remove" if refuses => Err(io::ErrorKind::PermissionDenied.into()),
        _ => Ok(()),
    });
    let tools = Tools { files: Arc::new(files), ..world.tools.clone() };
    let (recordings, keeper) = (folder.0.join("recordings"), Arc::new(Keeper::new(tools.files.clone(), tools.log.clone())));
    let places = Places { recordings: Arc::new(move || recordings.clone()), kept: Arc::new(|| 10), keeper, home: None };
    let clips = Clips::new(Arc::new(Seconds::default()), tools, places);
    clips.next(&Stopped::default())?;
    clips.save("item", false);
    clips.settle();
    clips.close();
    Ok(())
}

#[test]
fn what_a_removal_left_is_removed_by_the_next_start() -> Done {
    let (folder, world) = (Folder::new()?, World::new());
    fail(&folder, &world, true)?;
    assert_eq!(folder.names()?, [LEFT]);
    world.said();
    folder.start(&world);
    assert!(folder.names()?.is_empty(), "{:?}", folder.names()?);
    assert_eq!(world.said(), [format!("Info: deleted the leftover {LEFT} of a deletion that stopped")]);
    Ok(())
}

#[test]
fn what_a_removal_left_is_removed_by_the_next_removal() -> Done {
    let (folder, world) = (Folder::new()?, World::new());
    folder.put(".auto-older-20261201-201500-2.deleting")?;
    fs::remove_file(folder.put(".auto-half-20261201-201500.deleting")?.join("recording.jsonl"))?; // it had begun
    fail(&folder, &world, false)?;
    assert!(folder.names()?.is_empty(), "{:?}", folder.names()?);
    Ok(())
}

/// Another LeafPeek is removing it, or the disk knows no locks and nobody can tell.
#[test]
fn a_folder_in_which_somebody_may_be_at_work_stays() -> Done {
    let (folder, world) = (Folder::new()?, World::new());
    let held = Disk.hold(&folder.put(LEFT)?.join("recording.jsonl"), false)?;
    folder.start(&world);
    assert_eq!(folder.names()?, [LEFT]);
    drop(held);
    let files = Watched::of(Disk);
    files.when(|_, what, _| if what == "held" { Err(io::ErrorKind::Unsupported.into()) } else { Ok(()) });
    Keeper::new(Arc::new(files), world.tools.log.clone()).at_start(&folder.0, 10, 10);
    assert_eq!(folder.names()?, [LEFT]);
    assert!(world.said().is_empty());
    folder.start(&world);
    assert!(folder.names()?.is_empty());
    Ok(())
}

#[test]
fn what_somebody_added_to_comes_back_and_what_is_not_leafpeek_s_stays() -> Done {
    let (folder, world) = (Folder::new()?, World::new());
    fs::write(folder.put(LEFT)?.join("about.json"), "{\"category\": \"items\"}")?;
    fs::write(folder.put(".auto-taken-20261201-201530.deleting")?.join("frames/mine.txt"), "mine")?;
    folder.put("auto-taken-20261201-201530")?;
    folder.put(".mine.deleting")?;
    folder.start(&world);
    assert_eq!(folder.names()?, [".auto-taken-20261201-201530.deleting", ".mine.deleting", "auto-item-20261201-201530", "auto-taken-20261201-201530"]);
    assert!(Path::new(&folder.at("auto-item-20261201-201530")).join("frames/000001.png").exists());
    assert_eq!(world.said(), [format!("Info: renamed {LEFT} back to auto-item-20261201-201530: it holds more than a recording")]);
    Ok(())
}
